"""GEMELO: doble caño de evento (dos balas juntas). Sale del Colt Canada C20 del juego (cajón, gatillo, pozo y cargador) con
guardamanos alto de dos pisos, DOS cañones superpuestos con su freno, culata de esqueleto, mira propia y luces rojas.
Referencia de forma: la lámina que pasó el dueño (negro y rojo). Diseño y nombre propios."""
import fam_ar as F
import c20
import miras
import fantasia as X
import fam_chasis as FC
from lib import box, cyl, lathe, prism, cut, cutters, join

ID, NAME, CATEGORY = "gemelo", "GEMELO", 3
L0, Y1, W, DZ = 0.25, 0.60, 0.056, -0.046       # DZ: caño de abajo

def fore(c, P, M):
    y0, zt, zb = P["up_len"], 0.027, -0.072
    g = X.guardamanos(c, M, y0 + 0.004, Y1, zt, zb, W, m="alu")
    X.ranuras(g, c, W, [(y0 + 0.1, Y1 - 0.015, 0.008, 5, 0.009), (y0 + 0.17, Y1 - 0.015, -0.053, 4, 0.0085)])
    q = [g, FC._rail("riel_guardamanos", c, y0 + 0.006, Y1 - 0.002, zt + 0.0022), FC._rail("riel_abajo", c, y0 + 0.2, Y1 - 0.01, zb - 0.0022, side=0)]
    for sx in (-1, 1):
        q.append(prism("cuello", [(y0 - 0.004, zt - 0.002), (y0 + 0.055, zt - 0.002), (y0 + 0.055, -0.004), (y0 + 0.075, -0.02), (y0 + 0.055, -0.036), (y0 + 0.055, zb + 0.012), (y0 - 0.004, zb + 0.022)], 0.0038, c, M["stock"], x=sx * (W / 2 + 0.0014), bevel=0.0014))
        q.append(prism("franja", [(y0 + 0.036, zt - 0.001), (y0 + 0.042, zt - 0.001), (y0 + 0.042, zb + 0.013), (y0 + 0.036, zb + 0.014)], 0.0046, c, M["accent"], x=sx * (W / 2 + 0.0016), bevel=0.0004))
        q.append(box("luz_lado", (0.0016, 0.014, 0.0042), (sx * (W / 2 + 0.0038), y0 + 0.014, -0.004), c, X.luz("roja"), bevel=0.0))
        q.append(prism("canal", [(y0 + 0.1, -0.017), (Y1 - 0.01, -0.017), (Y1 - 0.01, -0.028), (y0 + 0.1, -0.028)], 0.0014, c, M["rubber"], x=sx * (W / 2 + 0.0002), bevel=0.0004))
        for y in (y0 + 0.13, y0 + 0.17):
            q.append(box("grapa", (0.003, 0.009, 0.03), (sx * (W / 2 + 0.0006), y, -0.0225), c, M["steel"], bevel=0.0008))
    for z in (0.0, DZ):          # collar de cada caño en la nariz
        q.append(lathe("collar", [(Y1 + 0.016, 0.0185), (Y1 + 0.045, 0.0185), (Y1 + 0.047, 0.015)], c, M["steel"], segs=16, loc=(0, 0, z)))
        q.append(lathe("franja_collar", [(Y1 + 0.034, 0.0192), (Y1 + 0.038, 0.0192)], c, M["accent"], segs=16, loc=(0, 0, z)))
    return q + X.nariz(c, M, Y1, zt, zb, W) + X.quilla(c, M, y0 + 0.008, y0 + 0.195, zb - 0.002, W * 0.84, m="poly") + X.alza_plegada(c, M, Y1 - 0.02, zt + 0.0045)

P = dict(c20.P, up_len=L0, up_w=0.042, fore=fore, fore_y1=Y1, fore_r=0.034, stock=X.culata(), st_y1=-0.28, mag_y=0.11, mag_len=0.088, mag_curva=-0.1)

def extra(c, M):
    q = X.corredera(c, M, P["up_w"], L0, 0.022)
    # el puente entre el cajón y el piso de abajo: por ahí se carga el segundo caño
    q.append(prism("puente", [(0.165, -0.012), (L0 + 0.006, -0.012), (L0 + 0.006, -0.062), (0.185, -0.062)], 0.04, c, M["alu"], bevel=0.002))
    for sx in (-1, 1):
        q.append(box("luz_cajon", (0.0016, 0.012, 0.0045), (sx * 0.0256, 0.02, 0.006), c, X.luz("roja"), bevel=0.0))
        q.append(box("luz_selector", (0.0016, 0.0055, 0.0055), (sx * 0.0202, 0.026, -0.026), c, X.luz("roja"), bevel=0.0))
        q.append(prism("placa_pozo", [(0.074, -0.02), (0.15, -0.02), (0.146, -0.05), (0.078, -0.05)], 0.0022, c, M["alu"], x=sx * 0.0202, bevel=0.0008))
        q.append(prism("aviso", [(0.176, -0.02), (0.2, -0.02), (0.196, -0.026), (0.176, -0.026)], 0.0012, c, M["accent"], x=sx * 0.0204, bevel=0.0))
    return q

def optics(M):
    miras.variable("gemelo_scope", "Mira 5–20×50 del GEMELO", [5.0, 20.0], 0.017, 0.031, 0.022, 0.34, 0.085, 0.052, anillos_sep=0.1)

def build_all():
    pa, mk = F.build_all(ID, "GEMELO (sobre el Colt Canada C20)", P, [], [], [("gemelo_mag_10", "Cargador del GEMELO: 5 disparos dobles", 5, 0.085, "poly")], extra, optics)
    M = F.M
    c = F.coll("gemelo_barrel")
    y1, q = 0.89, []
    for z in (0.0, DZ):
        b = lathe("canon", [(L0 + 0.012, 0.0135), (0.7, 0.0128), (0.704, 0.0112), (y1, 0.0108)], c, M["steel"], segs=18, angle=20, loc=(0, 0, z))
        q += [b] + X.freno(c, M, y1, 0.0175, z=z)
    F.part("gemelo_barrel", "barrel", 'Dos cañones de 22" con freno', [join(q, "gemelo_barrel")], length_in=22.0, muzzle=[0.0, y1 + 0.075, 0.0])
    return pa, mk
