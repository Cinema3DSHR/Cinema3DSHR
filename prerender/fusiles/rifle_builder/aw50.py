"""Accuracy International AW50 (Reino Unido, 1998). Referencias (ver la ficha): Wikipedia («Accuracy International
Arctic Warfare»), IMFDB y EuroOptic. El .50 BMG del sistema Arctic Warfare: culata de polímero VERDE de pulgar con monópode
(el AW50F la tiene plegable), cajón AW agrandado, cañón estriado de 27" (686 mm) con freno grande y cargador de 5."""
import fam_chasis as F
from cal50 import P50
from lib import cyl

ID = "accuracy_international_aw50"
NAME = "Accuracy International AW50"
CATEGORY = 3
P = P50(fore="losa", fore_y0=0.345, fore_y1=0.76, fore_top=0.004, fore_bot=-0.078, fore_w=0.078, fore_slots=0, fore_rail_top=False,
        fore_rail_abajo=True, grip="none", stock="pulgar", st_y0=0.0, st_y1=-0.39, st_top=0.006, st_bot=-0.16, st_w=0.056, st_hinge=False)

def extra(c, M):
    o = []
    for y in (0.42, 0.56, 0.7):
        for sx in (-1, 1):
            o.append(cyl("tornillo_culata", 0.005, 0.003, (sx * 0.04, y, -0.05), c, M["steel"], axis="X", segs=10))
    o.append(cyl("monopode", 0.008, 0.06, (0, -0.33, -0.19), c, M["alu"], axis="Z", segs=12))
    return o

BARRELS = [("aw50_barrel_27_50", '27" (686 mm) estriado · .50 BMG', 27.0, 0.026, 0.0195, True, False)]
MUZZLES = [("aw50_muzzle_brake", "Freno de boca AW50", 0.13, 0.029, 3, "lados")]
MAGS = [("aw50_mag_5", "Cargador AW50 de 5", 5, 0.075, "steel")]

def build_all():
    return F.build_all(ID, "AI AW50 (cerrojo de .50 BMG con culata de pulgar)", P, BARRELS, MUZZLES, MAGS, extra)
