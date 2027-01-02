"""L118A1 (Reino Unido): el AI AW en 7,62×51 de culata FIJA para tareas antiterroristas (el plegable es el L118A2).
Referencias (ver la ficha): IMFDB (AW / AW-F), Wikipedia («Accuracy International Arctic Warfare»). Cajón de acero de
lados planos, chasis de aluminio en la culata de pulgar de dos mitades, cañón de match de 660 mm (26"), paso 1:12", con
freno, cargador de 10 y mira Schmidt & Bender 3–12×50 PM II (L17A1)."""
import fam_chasis as F
import miras
import awm
from lib import box, cyl

ID = "l118a1"
NAME = "L118A1"
CATEGORY = 2
P = dict(awm.P)
P.update(act_len=0.22, act_r=0.0185, act_w=0.038, port_y=0.09, rail_y1=0.235, fore_y0=0.232, fore_y1=0.575, mag_y=0.148,
         mag_len=0.084, mag_w=0.028, bolt_len=0.18, guard_y=(0.088, 0.01))

def extra(c, M):
    o = []
    for y in (0.31, 0.41, 0.51):
        for sx in (-1, 1):
            o.append(cyl("tornillo_culata", 0.004, 0.003, (sx * 0.03, y, -0.04), c, M["steel"], axis="X", segs=10))
    o.append(box("separadores", (0.044, 0.01, 0.11), (0, -0.316, -0.06), c, M["poly"], bevel=0.0015))
    return o

BARRELS = [("l118_barrel_26_308", '26" de match · 7,62×51 NATO', 26.0, 0.0158, 0.0115, False, True)]
MUZZLES = [("l118_muzzle_brake", "Freno de boca AI", 0.075, 0.0145, 2, "ai")]
MAGS = [("l118_mag_10", "Cargador AW de 10", 10, 0.075, "steel")]

def optics(M):
    miras.variable("l118_scope_sb312", "Schmidt & Bender 3–12×50 PM II · L17A1 (de fábrica)", [3.0, 12.0], 0.015, 0.0305, 0.021, 0.36,
                   0.08, 0.047, anillos_sep=0.11)

def build_all():
    return F.build_all(ID, "L118A1 (AW 7,62: culata de pulgar fija)", P, BARRELS, MUZZLES, MAGS, extra, optics)
