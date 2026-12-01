"""Genera la ruta de «Hill climb»: una carretera de montaña que sube en espiral hacia la IZQUIERDA (la montaña queda a la izquierda, el valle con el río a la derecha).
Curvatura suave por tramos (coseno elevado), pendiente variable, una galería (túnel-puente) casi recta. Salida: godot/datos/colina_ruta.json  [x, z, y] cada 2 m.
Uso: python generar_ruta_colina.py SALIDA.json"""
import sys, json, math
import numpy as np
DS = 2.0; LARGO = 6600.0
# (centro m, largo m, ángulo en grados: + derecha / − izquierda)
CURVAS = [(420, 300, -28), (820, 360, 22), (1230, 300, -50), (1650, 320, -34), (2060, 380, 24), (2420, 200, -62), (2780, 220, -28),
          (3330, 360, 26), (3720, 170, -75), (4120, 340, -30), (4560, 420, 26), (4980, 260, -64), (5400, 300, -30), (5820, 360, 22), (6200, 260, -40)]
GALERIA = (2895.0, 3135.0)           # tramo recto (entre las curvas de 2780 y 3330) cubierto
n = int(LARGO / DS) + 1; s = np.arange(n) * DS; kap = np.zeros(n)
for c, l, a in CURVAS:
    a = a * 0.55 if a < 0 else a
    m = (s >= c - l / 2) & (s <= c + l / 2); u = (s[m] - (c - l / 2)) / l
    kap[m] += math.radians(a) / l * (1 - np.cos(2 * np.pi * u))
psi = np.cumsum(kap) * DS; x = np.cumsum(np.cos(psi)) * DS; z = np.cumsum(np.sin(psi)) * DS
# altura: pendiente 4–9 % (más suave en la galería)
g = 0.060 + 0.022 * np.sin(s / 650.0 + 0.7) + 0.012 * np.sin(s / 230.0)
g = np.where((s > GALERIA[0] - 120) & (s < GALERIA[1] + 120), 0.045, g)
g = np.convolve(g, np.ones(25) / 25, mode='same'); y = np.cumsum(g) * DS
y -= y[0]
# comprobaciones: sin cruces ni acercamientos entre tramos lejanos (el río y el valle necesitan espacio)
P = np.stack([x, z], 1); idx = np.arange(0, n, 5); mind = 1e9
for a in idx:
    d = np.hypot(P[idx, 0] - P[a, 0], P[idx, 1] - P[a, 1]); lej = np.abs(idx - a) * DS > 900.0
    if lej.any(): mind = min(mind, float(d[lej].min()))
print('largo %.0f m, desnivel %.0f m, pendiente máx %.1f %%, giro neto %.0f°, distancia mínima entre tramos lejanos %.0f m, curvatura máx %.4f (radio %.0f m)' % (LARGO, y[-1], g.max() * 100, math.degrees(psi[-1]), mind, np.abs(kap).max(), 1 / np.abs(kap).max()))
print('caja x[%.0f %.0f] z[%.0f %.0f]' % (x.min(), x.max(), z.min(), z.max()))
json.dump({'ds': DS, 'galeria': list(GALERIA), 'p': [[round(float(a), 3), round(float(b), 3), round(float(c), 3)] for a, b, c in zip(x, z, y)]}, open(sys.argv[1], 'w'))
