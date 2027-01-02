#!/usr/bin/env python3
"""PATRONES DE SKIN de los fusiles (camuflajes y temas): imágenes que REPITEN sin costura (512×512), en
game/assets/rifles/skins/<nombre>.webp. El shader las proyecta en el espacio del arma (triplanar) con «patron_escala»
repeticiones por metro. Una skin las usa con "patron": "<nombre>" (data/blackveil/skins.json; docs/SKINS_FUSILES.md).

Uso: python3 tools/rifle_builder/patrones.py [nombre ...]   (sin nombres: todos)
Para un tema nuevo (Navidad, Halloween, una temporada…): agregar una función que devuelva la imagen RGB (numpy uint8) y
registrarla en PATRONES. Usar ruido PERIÓDICO (ruido(…) de acá) para que no se vean costuras."""
import os, sys
import numpy as np
from PIL import Image

N = 512
OUT = os.path.join(os.path.dirname(__file__), "..", "..", "game", "assets", "rifles", "skins")

def ruido(seed, f0, oct=4, n=N):
    """Ruido periódico (repite en n) con frecuencias desde f0 ciclos por imagen."""
    rng = np.random.default_rng(seed)
    fx = np.fft.fftfreq(n)[:, None] * n
    fy = np.fft.fftfreq(n)[None, :] * n
    r = np.sqrt(fx ** 2 + fy ** 2)
    w = np.zeros((n, n))
    for o in range(oct):
        f = f0 * 2 ** o
        F = np.fft.fft2(rng.normal(size=(n, n))) * np.exp(-((r - f) / (f * 0.6)) ** 2)
        x = np.real(np.fft.ifft2(F))
        w += x / (x.std() + 1e-9) * 0.55 ** o
    return (w - w.min()) / (w.max() - w.min())

def hexa(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], dtype=np.uint8)

def manchas(cols, seed, f0, cortes):
    """Camuflaje de manchas: capas de ruido con umbral, una por color (la última encima)."""
    img = np.zeros((N, N, 3), dtype=np.uint8)
    img[:] = hexa(cols[0])
    for i, (c, u) in enumerate(zip(cols[1:], cortes)):
        m = ruido(seed + i * 17, f0 + i) > u
        img[m] = hexa(c)
    return img

def bosque():
    return manchas(["#5b5a3a", "#3d4a2c", "#6e5a3e", "#1d1f1a"], 11, 3, [0.5, 0.58, 0.66])

def arena_digital():
    base = manchas(["#c2ab82", "#a58b62", "#7d6a4c", "#d6c7a5"], 23, 3, [0.5, 0.6, 0.68])
    p = 16                                    # pixelado: bloques de 16 px (repite justo en 512)
    small = base[::p, ::p]
    return np.kron(small, np.ones((p, p, 1), dtype=np.uint8))

def tigre():
    y = np.linspace(0, 1, N, endpoint=False)[None, :]
    d = ruido(31, 2) * 0.35
    franjas = np.sin((y * 9 + d) * 2 * np.pi) + (ruido(37, 6) - 0.5) * 1.2
    img = np.zeros((N, N, 3), dtype=np.uint8)
    img[:] = hexa("#6b6a45")
    img[franjas > 0.35] = hexa("#2c3220")
    img[franjas > 0.95] = hexa("#141612")
    return img

def artico():
    return manchas(["#dfe3e6", "#b9c0c6", "#8d969e", "#5c656d"], 41, 3, [0.55, 0.64, 0.72])

def urbano():
    return manchas(["#7c7f83", "#4b4e52", "#a5a8ab", "#25272a"], 53, 4, [0.5, 0.6, 0.7])

def telarana_gris():
    """Moteado «telaraña» de culatas sintéticas (H-S Precision, Bergara HMR, McMillan): base oscura con vetas grises finas."""
    img = np.zeros((N, N, 3), dtype=np.uint8)
    img[:] = hexa("#2a2b2d")
    v = np.abs(ruido(61, 6, oct=3) - 0.5)
    img[v < 0.03] = hexa("#5d6064")
    img[(v >= 0.03) & (v < 0.05)] = hexa("#404246")
    return img

def telarana_verde():
    img = np.zeros((N, N, 3), dtype=np.uint8)
    img[:] = hexa("#3d4430")
    v = np.abs(ruido(67, 6, oct=3) - 0.5)
    img[v < 0.03] = hexa("#16180f")
    img[(v >= 0.03) & (v < 0.05)] = hexa("#272b1d")
    return img

def laminado(capas, seed):
    """Madera laminada: capas finas de colores alternados (horizontales en la imagen; el triplanar las pone en los lados),
    onduladas por el lijado de la forma."""
    y = np.arange(N)[:, None] / N
    onda = (ruido(seed, 2, oct=2) - 0.5) * 0.03
    k = ((y + onda) * 96).astype(int) % len(capas)          # 96 capas por repetición
    img = np.array([hexa(c) for c in capas], dtype=np.uint8)[k]
    v = (ruido(seed + 1, 24, oct=2) - 0.5)[..., None] * 10
    return np.clip(img.astype(float) + v, 0, 255).astype(np.uint8)

def laminado_gris():
    return laminado(["#66635e", "#57534e", "#6f6b65", "#5a4f45", "#625e58", "#4e4a45", "#5f5348"], 71)

def laminado_bosque():
    return laminado(["#4a5236", "#2f3524", "#6b5a3e", "#3d4430", "#56603f", "#2a2a20"], 73)

def fibras(seed, fu, fv):
    """Ruido periódico ESTIRADO: pocas ondas a lo largo (u, columnas) y muchas a lo ancho (v, filas) → fibras largas."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(N)[:, None] * N
    fx = np.fft.fftfreq(N)[None, :] * N
    F = np.fft.fft2(rng.normal(size=(N, N))) * np.exp(-(fx / fu) ** 2) * np.exp(-((np.abs(fy) - fv) / (fv * 0.7)) ** 2)
    x = np.real(np.fft.ifft2(F))
    return (x - x.min()) / (x.max() - x.min())

def veta(seed, anillos=34):
    """Veta de madera maciza (nogal, haya, abedul): anillos largos a lo LARGO del fusil (horizontales en la imagen, como el
    laminado), ondulados, con fibras finas y poros. Gris cálido (≈ 0,55–1): el color lo pone «patron_tinte» de la ficha."""
    y = np.arange(N)[:, None] / N
    onda = (ruido(seed, 1, oct=3) - 0.5) * 0.07 + (ruido(seed + 2, 3, oct=2) - 0.5) * 0.015
    t = (y + onda) * anillos
    f = t - np.floor(t)
    anillo = np.exp(-((f - 0.3) / 0.16) ** 2)                               # leño tardío: banda oscura suave
    fib = fibras(seed + 3, 3.0, 90.0)
    fib2 = fibras(seed + 5, 2.0, 30.0)
    poros = ruido(seed + 4, 60, oct=1)
    v = 0.86 - anillo * 0.2 - (fib - 0.5) * 0.22 - (fib2 - 0.5) * 0.14 - (poros - 0.5) * 0.05
    g = np.clip(v, 0, 1)
    img = np.stack([g * 255, g * 238, g * 220], -1)
    return np.clip(img, 0, 255).astype(np.uint8)

def veta_nogal():
    return veta(81, 30)

def veta_abedul():
    return veta(83, 46)

def damasco():
    """Acero DAMASCO (forjado en capas y atacado con ácido): vetas claras y oscuras muy onduladas que se pliegan sobre sí
    mismas. Gris neutro: el metal lo pone la skin (met/rug); usar patron_mezcla ≈ 0,8."""
    y = np.arange(N)[:, None] / N
    x = np.arange(N)[None, :] / N
    w1 = (ruido(91, 2, oct=3) - 0.5) * 0.35
    w2 = (ruido(92, 5, oct=2) - 0.5) * 0.08
    t = (y + w1 + w2 + 0.04 * np.sin(2 * np.pi * x * 3)) * 22
    v = 0.5 + 0.5 * np.sin(2 * np.pi * t)
    v = v ** 0.6 * 0.75 + 0.18 + (ruido(93, 50, oct=1) - 0.5) * 0.06
    g = np.clip(v, 0, 1) * 255
    return np.stack([g, g * 0.99, g * 0.97], -1).astype(np.uint8)

def fibra_carbono():
    """Fibra de carbono tejida 2×2 (sarga): 32 mechas por repetición, cada una con brillo cilíndrico."""
    n = 32
    y = np.arange(N)[:, None] / N * n
    x = np.arange(N)[None, :] / N * n
    cx, cy = np.floor(x), np.floor(y)
    arriba = ((cx + cy) // 2) % 2 == 0                      # sarga: corre de a dos
    fx, fy = x - cx, y - cy
    brillo = np.where(arriba, np.sin(np.pi * fy), np.sin(np.pi * fx)) ** 0.7
    g = 0.16 + 0.34 * brillo + (ruido(95, 80, oct=1) - 0.5) * 0.04
    g = np.clip(g, 0, 1) * 255
    return np.stack([g * 0.95, g * 0.97, g], -1).astype(np.uint8)

def nogal_selecto():
    """Nogal de grado alto (culatas de lujo): veta más ancha con «figura» atigrada (fiddleback): bandas suaves de brillo
    cruzadas a la veta, como la madera que tornasola al girarla."""
    base = veta(87, 22).astype(float)
    x = np.arange(N)[None, :] / N
    fig = 0.5 + 0.5 * np.sin(2 * np.pi * (x * 9 + (ruido(88, 2, oct=2) - 0.5) * 1.2))
    out = base * (0.93 + 0.1 * fig[..., None])
    return np.clip(out, 0, 255).astype(np.uint8)

PATRONES = {"damasco": damasco, "fibra_carbono": fibra_carbono, "nogal_selecto": nogal_selecto, "veta_nogal": veta_nogal, "veta_abedul": veta_abedul, "laminado_gris": laminado_gris, "laminado_bosque": laminado_bosque, "telarana_gris": telarana_gris, "telarana_verde": telarana_verde, "camo_bosque": bosque, "camo_arena_digital": arena_digital, "camo_tigre": tigre, "camo_artico": artico,
            "camo_urbano": urbano}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for n in (sys.argv[1:] or PATRONES):
        Image.fromarray(PATRONES[n]()).save(os.path.join(OUT, n + ".webp"), quality=92)
        print("patrón", n)
