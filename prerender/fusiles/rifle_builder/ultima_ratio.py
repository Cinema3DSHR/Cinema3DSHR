"""PGM Ultima Ratio (Francia, PGM Précision). Referencias (ver la ficha): PGM Précision (página Ultima Ratio), Wikipedia,
IMFDB y Modern Firearms. Cajón de aluminio 7075 de lados planos con cerrojo de tres tetones, VIGA central de metal que es
el chasis («esqueleto»: el cañón flota arriba, todo a la vista para limpiar), empuñadura vertical, culata esqueleto
plegable con carrillera y cantonera regulables y monópode, cañón estriado de 600 mm cambiable en 30 s con freno de boca
grande, cargador de acero de 10 en dos hileras y bípode integrado. ≈ 6–7,6 kg según versión."""
import math
import fam_chasis as F
from lib import box, cyl, prism, tube, lathe, cut, cutters

ID = "pgm_ultima_ratio"
NAME = "PGM Ultima Ratio"
CATEGORY = 2
P = dict(act="plano", act_len=0.21, act_r=0.019, act_w=0.04, act_mat="alu", port_y=0.085, rail_y1=0.235,
         ch_z=-0.058, ch_w=0.044, fore="losa", fore_y0=0.245, fore_y1=0.56, fore_top=-0.022, fore_bot=-0.062, fore_w=0.03,
         fore_slots=5, fore_rail_top=False, fore_rail_abajo=False, grip="vertical", stock="esqueleto", st_y1=-0.3,
         st_top=-0.002, st_bot=-0.118, st_w=0.03, st_monopod=True, mag_y=0.14, mag_len=0.086, knob_r=0.011,
         knob_mat="steel", guard_y=(0.08, 0.004))

def extra(c, M):
    o = []
    # viga: lomo que une el cajón con la punta (bajo el cañón) y cabezal del bípode integrado
    o.append(box("viga_punta", (0.03, 0.03, 0.05), (0, 0.555, -0.035), c, M["alu"], bevel=0.004))
    o.append(cyl("eje_bipode", 0.006, 0.04, (0, 0.555, -0.05), c, M["steel"], axis="X", segs=12))
    for y in (0.3, 0.38, 0.46):
        o.append(cyl("tornillo_viga", 0.003, 0.034, (0, y, -0.03), c, M["steel"], axis="X", segs=10))
    o.append(box("tope_canon", (0.024, 0.012, 0.012), (0, 0.555, -0.014), c, M["poly"], bevel=0.002))
    return o

BARRELS = [("ur_barrel_600_308", '600 mm estriado · 7,62×51 NATO', 23.6, 0.0155, 0.0112, True, True),
           ("ur_barrel_470_308", '470 mm «Commando» · 7,62×51 NATO', 18.5, 0.0155, 0.0118, True, True)]
MUZZLES = [("ur_muzzle_brake", "Freno de boca PGM", 0.085, 0.0155, 3, "lados")]
MAGS = [("ur_mag_10", "Cargador PGM de 10 (acero, 2 hileras)", 10, 0.074, "steel"),
        ("ur_mag_5", "Cargador PGM de 5 (1 hilera)", 5, 0.05, "steel")]

def build_all():
    return F.build_all(ID, "PGM Ultima Ratio (cajón de aluminio, viga central y culata esqueleto plegable)", P, BARRELS, MUZZLES, MAGS, extra)
