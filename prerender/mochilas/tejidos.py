"""Las diez texturas que usa taller.py (gris parejo, promedio 0,5, y relieve), hechas por cuenta: tejidos, cuero, goma, metal y rayas.   python3 tejidos.py <carpeta>
Las originales son fotos de ambientCG; a la definición de estos mapas (1 punto por milímetro) el hilo no se distingue: queda la variación grande, que es la que se ve."""
import sys, os, numpy as np
from PIL import Image
S = sys.argv[1]; os.makedirs(S, exist_ok=True); N = 1024; r = np.random.default_rng(5); y, x = np.mgrid[0:N, 0:N] / N
def ruido(f, o=4):
    s = 0
    for k in range(o):
        n = f * 2 ** k
        if n > N // 2: break
        g = r.random((n, n)); i = np.arange(N) * n / N; a = i.astype(int); t = i - a; t = t * t * (3 - 2 * t); b = (a + 1) % n
        q = g[a][:, a] * (1 - t)[None] + g[a][:, b] * t[None]; w = g[b][:, a] * (1 - t)[None] + g[b][:, b] * t[None]; s = s + (q * (1 - t)[:, None] + w * t[:, None] - .5) / 1.8 ** k
    return s
def guarda(n, h, fu, c):
    c = np.clip(c / c.mean() * .5, 0, 1); Image.fromarray((c * 255).round().astype(np.uint8)).save(S + "/%s_c.jpg" % n, quality=93)
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fu; gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * fu; v = np.stack([-gx, -gy, np.ones_like(h)], -1); v /= np.linalg.norm(v, axis=-1, keepdims=True)
    Image.fromarray(((v * .5 + .5) * 255).round().astype(np.uint8)).save(S + "/%s_n.jpg" % n, quality=93)
def trama(k, m=1):          # hilos que pasan por arriba y por abajo
    a, b = np.sin(np.pi * k * x) ** 2, np.sin(np.pi * k * y) ** 2; q = ((np.floor(k * x) + np.floor(k * y) * m) % 2) > .5; return np.where(q, a ** .5, b ** .5)
for n, k, m, q in (("cordura", 160, 1, .35), ("cincha", 96, 1, .30), ("malla", 64, 1, .45), ("sarga", 180, 2, .25)): h = trama(k, m); guarda(n, h, 2.2, .5 + q * (h - h.mean()) + .30 * ruido(6) + .22 * ruido(90, 3))
h = ruido(70, 3); guarda("cuero", h, 3, .5 + .3 * h + .2 * ruido(5)); h = ruido(160, 2); guarda("goma", h, 2, .5 + .15 * h + .1 * ruido(6)); h = ruido(200, 2); guarda("acero", h, 1, .5 + .2 * ruido(4) + .1 * h); guarda("tierra", ruido(40), 1, .5 + .5 * ruido(5, 6))
for n, k, l in (("rayas", 260, 180), ("roce", 900, 40)):
    a = np.zeros((N, N))
    for _ in range(k):
        p, t, L = r.random(2) * N, r.random() * 6.283, int(r.integers(l // 3, l)); i = np.arange(L); np.maximum.at(a, ((p[0] + i * np.sin(t)).astype(int) % N, (p[1] + i * np.cos(t)).astype(int) % N), r.uniform(.2, .9))
    Image.fromarray((a * 255).astype(np.uint8)).save(S + "/%s_c.jpg" % n, quality=92)
