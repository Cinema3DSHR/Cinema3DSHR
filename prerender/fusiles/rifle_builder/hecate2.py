"""PGM Hécate II (Francia, 1993). Referencias (ver la ficha): Wikipedia («PGM Hécate II»), IMFDB, PGM Precision y Modern
Firearms. El .50 BMG de las fuerzas francesas: armazón de aluminio esqueleto como el Ultima Ratio pero grande, viga bajo
el cañón con el bípode, culata esqueleto PLEGABLE con monópode, MANIJA de transporte sobre el cajón, cañón de 700 mm con
freno grande de muchas cámaras y cargador de 7. 13,8 kg sin mira (15,8 kg según el fabricante), 1380 mm."""
import fam_chasis as F
from cal50 import P50
from lib import box, cyl, tube

ID = "pgm_hecate_ii"
NAME = "PGM Hécate II"
CATEGORY = 3
P = P50(act_mat="alu", fore="losa", fore_y0=0.345, fore_y1=0.74, fore_top=-0.03, fore_bot=-0.08, fore_w=0.04, fore_slots=6,
        fore_rail_top=False, fore_rail_abajo=False, stock="esqueleto", st_y1=-0.38)

def extra(c, M):
    o = [tube("manija_transporte", [(0, 0.06, 0.04), (0, 0.08, 0.1), (0, 0.24, 0.1), (0, 0.26, 0.04)], 0.008, c, M["alu"], segs=10)]
    o.append(box("viga_punta", (0.04, 0.04, 0.06), (0, 0.73, -0.05), c, M["alu"], bevel=0.005))
    o.append(cyl("eje_bipode", 0.008, 0.05, (0, 0.73, -0.07), c, M["steel"], axis="X", segs=12))
    return o

BARRELS = [("hecate_barrel_700_50", "700 mm · .50 BMG", 27.6, 0.026, 0.0195, False, False)]
MUZZLES = [("hecate_muzzle_brake", "Freno de boca PGM de muchas cámaras", 0.16, 0.03, 3, "radial")]
MAGS = [("hecate_mag_7", "Cargador Hécate II de 7", 7, 0.1, "steel")]

def build_all():
    return F.build_all(ID, "PGM Hécate II (armazón esqueleto de .50 BMG con manija)", P, BARRELS, MUZZLES, MAGS, extra)
