"""Retoque de la textura de Tripo antes de proyectarla al personaje nuevo (dueño 20/12/2026: «se van a ver mejores?»).

Tripo entrega un color con la luz ya pintada (sombras y brillos de su propio render), algo borroso y lavado. Se corrige en el
mismo atlas del original (sin render; numpy):
  1. QUITAR LUZ PINTADA: se divide por la luminancia de baja frecuencia (desenfoque grande) → tonos parejos; el juego pone su
     propia luz fija y la oclusión horneada de la malla nueva.
  2. NITIDEZ: máscara de enfoque suave (detalle de bolsillos, correas, costuras).
  3. COLOR: más saturación en tonos apagados (coyote, oliva, azul) sin tocar negros ni piel; negros más profundos.
  4. RELIEVE: alto sacado del detalle fino de la textura (paso alto de la luminancia) → se usa al hornear la normal, así los
     bolsillos, correas y pliegues pintados también tienen volumen.
"""
import numpy as np

def _caja(a, r):
    for eje in (0, 1):
        p = np.pad(a, [(r, r) if e == eje else (0, 0) for e in range(a.ndim)], mode="reflect")
        c = np.cumsum(p, axis=eje, dtype=np.float64)
        c = np.concatenate([np.zeros_like(np.take(c, [0], axis=eje)), c], axis=eje)
        n = a.shape[eje]
        a = ((np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=eje) - np.take(c, np.arange(0, n), axis=eje)) / (2 * r + 1)).astype(np.float32)
    return a

def _desenfoque(a, r):
    return _caja(_caja(_caja(a, r), r), r)          # tres cajas ≈ gaussiano

def _hsv(c):
    mx = c.max(-1); mn = c.min(-1); d = mx - mn + 1e-6
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60.0
    return h, d / (mx + 1e-6), mx

def recolorear(c, reglas):
    """Uniforme distinto: los píxeles de un rango de tono pasan a otro color, conservando su luz y detalle."""
    h, s, v = _hsv(c)
    L = c @ np.array([0.299, 0.587, 0.114], np.float32)
    for r in reglas or []:
        h0, h1 = r["tono"]
        m = (h >= h0) & (h <= h1) & (s >= r.get("sat_min", 0.08)) & (v >= r.get("val_min", 0.04))
        if not m.any():
            continue
        Lm = float(L[m].mean()); t = np.array(r["color"], np.float32)
        Lt = float(t @ np.array([0.299, 0.587, 0.114], np.float32))
        nuevo = t[None, :] * (L[m] / max(Lm, 1e-3) * (Lt / max(Lt, 1e-3)))[:, None]
        c = c.copy(); c[m] = np.clip(nuevo, 0, 1)
    return c

def retocar(rgb, uniforme=None):
    """rgb float32 [0,1] (H, W, 3) en sRGB → (rgb_retocado, alto [0,1]). uniforme: {"recolor": [reglas]} (uniformes.json)."""
    if uniforme and uniforme.get("recolor"):
        rgb = recolorear(rgb, uniforme["recolor"])
    S = rgb.shape[0] / 2048.0
    L = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    # 1. luz pintada: cociente con la luminancia de baja frecuencia (atenuado, para no aplanar todo)
    Lb = _desenfoque(L, max(2, int(10 * S)))
    media = float(np.median(L))
    k = np.clip((media / np.maximum(Lb, 0.02)) ** 0.45, 0.75, 1.45)
    c = rgb * k[..., None]
    # 2. nitidez
    cb = _desenfoque(c, max(1, int(1 * S)))
    c = c + (c - cb) * 0.7
    # 3. color: saturación en tonos medios apagados, negros más profundos
    Lc = c @ np.array([0.299, 0.587, 0.114], np.float32)
    sat = c.max(-1) - c.min(-1)
    piel = (c[..., 0] > c[..., 1] * 1.08) & (c[..., 1] > c[..., 2] * 1.05) & (Lc > 0.35)
    f = np.where(piel, 1.0, 1.0 + 0.35 * np.clip(1.0 - sat * 4.0, 0, 1) * np.clip(Lc * 3.0, 0, 1))
    c = Lc[..., None] + (c - Lc[..., None]) * f[..., None]
    c = np.where(Lc[..., None] < 0.12, c * (0.85 + Lc[..., None] * 1.25), c)
    c = np.clip(c, 0, 1)
    # 4. relieve: detalle fino de la textura (dos escalas: costuras/pliegues y bordes de piezas) + micro relieve por material
    alto = (L - _desenfoque(L, max(1, int(3 * S)))) * 3.0 + (L - _desenfoque(L, max(2, int(8 * S)))) * 1.5
    H, W = L.shape
    ii, jj = np.meshgrid(np.arange(W), np.arange(H))
    Lc = c @ np.array([0.299, 0.587, 0.114], np.float32)
    piel = (c[..., 0] > c[..., 1] * 1.08) & (c[..., 1] > c[..., 2] * 1.05) & (Lc > 0.30)
    oscuro = (Lc < 0.11) & ~piel                       # botas, correas, guantes, equipo de goma/cuero
    tela = ~piel & ~oscuro
    sarga = (np.sin((ii + jj) * 1.9 * S ** -1) * 0.5 + 0.5) * (np.sin((ii - jj) * 0.6 * S ** -1) * 0.25 + 0.75)
    rng = np.random.default_rng(7)
    grano = _desenfoque(rng.random((H, W)).astype(np.float32), 1) - 0.5
    alto = alto + np.where(tela, (sarga - 0.5) * 0.10, 0.0) + np.where(oscuro, grano * 0.35, 0.0)
    alto = np.clip(0.5 + alto, 0, 1)
    return c.astype(np.float32), alto.astype(np.float32)
