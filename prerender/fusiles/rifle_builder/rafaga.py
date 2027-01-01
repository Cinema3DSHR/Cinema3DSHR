"""RÁFAGA: automático de evento (3 a 5 balas por disparo). Sale del HK G28 / M110A1 del juego (cajón, gatillo, pozo y
cargador) con guardamanos de fibra de carbono con ventanas, quilla, culata de esqueleto, freno de dos cámaras, mira propia y
luces azules. Referencia de forma: la lámina que pasó el dueño (negro, oliva y carbono). Diseño y nombre propios."""
import fam_ar as F
import g28
import miras
import fantasia as X
import fam_chasis as FC
from lib import box, cyl, lathe, prism, cut, cutters, join

ID, NAME, CATEGORY = "rafaga", "RÁFAGA", 2
L0, Y1, W = 0.25, 0.62, 0.054

def fore(c, P, M):
    y0, zt, zb = P["up_len"], 0.027, -0.047
    g = X.guardamanos(c, M, y0 + 0.004, Y1, zt, zb, W)
    X.ranuras(g, c, W, [(y0 + 0.07, Y1 - 0.02, 0.008, 5, 0.0085), (y0 + 0.15, Y1 - 0.02, -0.029, 4, 0.0085)])
    q = [g, FC._rail("riel_guardamanos", c, y0 + 0.006, Y1 - 0.002, zt + 0.0022), FC._rail("riel_abajo", c, y0 + 0.19, Y1 - 0.01, zb - 0.0022, side=0)]
    for sx in (-1, 1):
        q.append(prism("cuello", [(y0 - 0.004, zt - 0.002), (y0 + 0.07, zt - 0.002), (y0 + 0.045, zb + 0.02), (y0 - 0.004, zb + 0.006)], 0.0034, c, M["stock"], x=sx * (W / 2 + 0.0012), bevel=0.0014))
        q.append(prism("riel_corto", [(Y1 - 0.13, -0.004), (Y1 - 0.06, -0.004), (Y1 - 0.06, -0.018), (Y1 - 0.13, -0.018)], 0.006, c, M["alu"], x=sx * (W / 2 + 0.002), bevel=0.001))
        q.append(box("luz_lado", (0.0016, 0.016, 0.0045), (sx * (W / 2 + 0.0032), y0 + 0.02, 0.002), c, X.luz("azul"), bevel=0.0))
    return q + X.nariz(c, M, Y1, zt, zb, W) + X.quilla(c, M, y0 + 0.008, y0 + 0.185, zb - 0.002, W * 0.86) + X.alza_plegada(c, M, Y1 - 0.02, zt + 0.0045)

P = dict(g28.P, up_len=L0, up_w=0.041, up_mat="alu", low_mat="alu", fore=fore, fore_y1=Y1, fore_r=0.03, stock=X.culata(), st_y1=-0.28, mag_y=0.11, mag_len=0.088, mag_curva=-0.12)

def extra(c, M):
    q = X.corredera(c, M, P["up_w"], L0, 0.022)
    q.append(prism("puente", [(0.158, -0.012), (L0 + 0.006, -0.012), (L0 + 0.006, -0.04), (0.172, -0.046)], 0.039, c, M["alu"], bevel=0.002))
    for sx in (-1, 1):
        q.append(box("luz_cajon", (0.0016, 0.005, 0.0095), (sx * 0.0252, 0.02, 0.006), c, X.luz("azul"), bevel=0.0))
        q.append(box("luz_selector", (0.0016, 0.0055, 0.0055), (sx * 0.0202, 0.026, -0.026), c, X.luz("azul"), bevel=0.0))
        q.append(prism("placa_pozo", [(0.074, -0.02), (0.15, -0.02), (0.146, -0.05), (0.078, -0.05)], 0.0022, c, M["alu"], x=sx * 0.0202, bevel=0.0008))
    return q

def optics(M):
    miras.variable("rafaga_scope", "Mira 4–16×44 de la RÁFAGA", [4.0, 16.0], 0.017, 0.029, 0.0215, 0.33, 0.08, 0.05, anillos_sep=0.1)

def build_all():
    pa, mk = F.build_all(ID, "RÁFAGA (sobre el HK G28)", P, [], [], [("rafaga_mag_20", "Cargador de 20 de la RÁFAGA", 20, 0.098, "poly")], extra, optics)
    M = F.M
    c = F.coll("rafaga_barrel")
    y1 = 0.90
    b = lathe("canon", [(L0 + 0.012, 0.0145), (0.6, 0.0135), (0.665, 0.0125), (0.668, 0.0108), (y1, 0.0104)], c, M["steel"], segs=20, angle=20)
    F.part("rafaga_barrel", "barrel", 'Cañón pesado de 22" con freno', [join([b] + X.freno(c, M, y1, 0.0175), "rafaga_barrel")], length_in=22.0, muzzle=[0.0, y1 + 0.075, 0.0])
    return pa, mk
