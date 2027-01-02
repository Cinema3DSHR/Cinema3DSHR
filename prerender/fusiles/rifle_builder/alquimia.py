"""ALQUIMIA: el arma química (cápsulas eléctricas, de fuego o de veneno). Sale del bullpup DSR-1 del juego (cuerpo, gatillo,
carrillera, riel) con un caño corto y gordo de 30 mm, dos tanques de vidrio con el líquido de la clase elegida (el juego les
cambia el color: material «liquido_quimico»), mangueras, manómetro y las tres cápsulas de punta redonda a la vista."""
import math
import fam_bullpup as F
import dsr1
import miras
import fantasia as X
import fam_chasis as FC
from lib import box, cyl, lathe, prism, tube, cut, cutters, join, mat

ID, NAME, CATEGORY = "alquimia", "ALQUIMIA", 4
Y1 = 0.47
P = dict(dsr1.P, body_y1=0.25, rail_y0=-0.14, rail_y1=0.3, rail_z=0.052, top_z=0.022, w=0.058, body_mat="poly", fore="mlok", fore_y1=Y1, fore_r=0.041, fore_mat="alu",
         mag_repuesto=False, mag_y=0.03, mag_len=0.09, mag_w=0.044, monopod=False, cheek_mat="rubber")

def capsula(c, M, x, y, z, s=1.0):
    """Cápsula de punta REDONDA: vaina de latón, cuerpo con el líquido y ojiva."""
    r = 0.0125 * s
    return [lathe("capsula", [(-0.03 * s, r * 0.9), (-0.027 * s, r * 1.06), (-0.008 * s, r * 1.06)], c, M["brass"], segs=12, loc=(x, y, z)),
            lathe("capsula_liquido", [(-0.008 * s, r * 0.97), (0.008 * s, r * 0.97)], c, X.luz("quimica"), segs=12, loc=(x, y, z)),
            lathe("capsula_punta", [(0.008 * s, r * 1.03), (0.014 * s, r * 0.98), (0.02 * s, r * 0.8), (0.0245 * s, r * 0.45), (0.026 * s, 0.0)], c, M["steel"], segs=12, loc=(x, y, z))]

def extra(c, M):
    q = []
    LQ = X.luz("quimica")
    # tanques: uno a cada lado del guardamanos, con tapas de acero y grapas
    for sx in (-1, 1):
        x, z, y0, y1 = sx * 0.058, 0.012, 0.285, 0.43
        q.append(lathe("tanque", [(y0, 0.0175), (y1, 0.0175)], c, LQ, segs=16, loc=(x, 0, z), cap=False))
        q.append(lathe("tapa_tanque", [(y0 - 0.02, 0.011), (y0 - 0.014, 0.0195), (y0 + 0.004, 0.0195)], c, M["steel"], segs=16, loc=(x, 0, z)))
        q.append(lathe("tapa_tanque", [(y1 - 0.004, 0.0195), (y1 + 0.014, 0.0195), (y1 + 0.022, 0.011)], c, M["steel"], segs=16, loc=(x, 0, z)))
        for k in range(3):
            a = math.pi * (0.5 + k * 2 / 3)
            q.append(box("jaula", (0.0035, y1 - y0, 0.0035), (x + math.cos(a) * 0.0185, (y0 + y1) / 2, z + math.sin(a) * 0.0185), c, M["steel"], bevel=0.0008))
        for y in (y0 + 0.045, y1 - 0.045):
            q.append(lathe("grapa_tanque", [(y - 0.004, 0.0205), (y + 0.004, 0.0205)], c, M["alu"], segs=16, loc=(x, 0, z)))
            q.append(box("brazo_tanque", (0.02, 0.008, 0.012), (sx * 0.038, y, z), c, M["alu"], bevel=0.001))
        # mangueras: del tanque a la recámara
        q.append(tube("manguera", [(x, y0 - 0.018, z), (x, y0 - 0.04, z + 0.002), (sx * 0.05, y0 - 0.07, z + 0.002), (sx * 0.036, y0 - 0.1, z - 0.006), (sx * 0.028, y0 - 0.105, z - 0.01)], 0.0052, c, M["rubber"]))
        q.append(cyl("racor", 0.0078, 0.012, (sx * 0.031, y0 - 0.105, z - 0.01), c, M["brass"], axis="X", segs=8))
        # franjas de peligro en la culata
        for k in range(4):
            y = -0.2 + k * 0.026
            q.append(prism("peligro", [(y, -0.012), (y + 0.012, -0.012), (y + 0.028, 0.012), (y + 0.016, 0.012)], 0.0014, c, M["cerakote"], x=sx * 0.0292, bevel=0.0))
        q.append(prism("placa_lado", [(0.075, -0.03), (0.24, -0.026), (0.245, 0.004), (0.23, 0.018), (0.09, 0.018), (0.075, 0.004)], 0.004, c, M["alu"], x=sx * 0.03, bevel=0.0016))
    # portacápsulas del lado izquierdo: las tres de la partida, a la vista
    q.append(box("portacapsulas", (0.008, 0.1, 0.03), (-0.034, -0.085, -0.03), c, M["steel"], bevel=0.0015))
    for k in range(3):
        q += [o for o in capsula(c, M, -0.046, -0.12 + k * 0.034, -0.03, 0.92)]
        q[-1].rotation_euler = q[-2].rotation_euler = q[-3].rotation_euler = (math.pi / 2, 0, 0)
    # manómetro
    q.append(lathe("manometro", [(0.0, 0.0145), (0.012, 0.0145), (0.013, 0.0125)], c, M["steel"], segs=16, axis="X", loc=(0.032, 0.2, 0.0)))
    q.append(lathe("cara_manometro", [(0.0131, 0.0), (0.0132, 0.0118)], c, LQ, segs=16, axis="X", loc=(0.032, 0.2, 0.0), cap=False))
    q.append(prism("puno_delantero", [(0.345, -0.044), (0.38, -0.044), (0.372, -0.115), (0.342, -0.118)], 0.03, c, M["rubber"], bevel=0.005, angle=25))
    q += X.nariz(c, M, Y1 - 0.008, 0.036, -0.036, 0.07)
    return q

def optics(M):
    miras.variable("alquimia_scope", "Mira 3–12×40 de la ALQUIMIA", [3.0, 12.0], 0.0165, 0.027, 0.021, 0.29, 0.07, 0.048, anillos_sep=0.09)

def build_all():
    pa, mk = F.build_all(ID, "ALQUIMIA (sobre el DSR-1)", P, [], [], [("alquimia_mag", "Tambor de 1 cápsula", 1, 0.05, "steel")], extra, optics)
    M = F.M
    c = F.coll("alquimia_barrel")
    y1 = 0.66
    b = lathe("canon", [(0.23, 0.026), (0.49, 0.026), (0.494, 0.0215), (y1 - 0.075, 0.0215), (y1 - 0.07, 0.0265), (y1, 0.0265), (y1 + 0.004, 0.024), (y1 + 0.004, 0.0165), (y1 - 0.06, 0.0165), (y1 - 0.06, 0.0)], c, M["steel"], segs=22, angle=25)
    cut(b, cutters("c_puertos", c, (0.08, 0.012, 0.008), [(0, y1 - 0.052 + k * 0.02, 0) for k in range(2)]), "FAST")
    q = [b]
    for y in (0.51, 0.535, 0.56):       # anillos de enfriado con luz entre medio
        q.append(lathe("anillo_frio", [(y - 0.004, 0.0265), (y + 0.004, 0.0265)], c, M["alu"], segs=18))
    q.append(lathe("luz_canon", [(0.516, 0.0228), (0.529, 0.0228)], c, X.luz("quimica"), segs=18, cap=False))
    q.append(lathe("luz_canon", [(0.541, 0.0228), (0.554, 0.0228)], c, X.luz("quimica"), segs=18, cap=False))
    F.part("alquimia_barrel", "barrel", "Caño liso de 30 mm", [join(q, "alquimia_barrel")], length_in=20.0, muzzle=[0.0, y1 + 0.004, 0.0])
    mk["Support"].y = 0.36
    mk["Support"].z = -0.06
    return pa, mk
