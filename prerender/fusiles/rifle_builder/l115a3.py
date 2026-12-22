"""L115A3 (Reino Unido): el AWM del Ejército británico (2008). Referencias (ver la ficha): página del L115A3 del Ejército
británico (6,8 kg, 1300 mm, cargador de 5, 936 m/s), Wikipedia («Accuracy International AWM») e IMFDB. AWM-F: culata de
pulgar PLEGABLE (verde), cañón estriado de 27" con supresor de serie y mira de fábrica Schmidt & Bender 5–25×56 PM II LP."""
import fam_chasis as F
import miras
import awm
from lib import box, cyl

ID = "l115a3"
NAME = "L115A3"
CATEGORY = 2
P = dict(awm.P)
P.update(st_hinge=True, hinge_y=-0.155, rail_y1=0.27)

def extra(c, M):
    return awm.extra(c, M)

BARRELS = [("l115_barrel_27_338", '27" estriado · .338 Lapua Magnum', 27.0, 0.0168, 0.0125, True, True)]
MUZZLES = [("l115_supp", "Supresor del L115A3 (de serie)", 0.2, 0.024, "steel", "supresor"),
           ("l115_muzzle_brake", "Freno de boca AI", 0.09, 0.0158, 2, "ai")]
MAGS = [("l115_mag_5", "Cargador L115A3 de 5", 5, 0.05, "steel")]

def optics(M):
    miras.variable("l115_scope_sb525", "Schmidt & Bender 5–25×56 PM II LP (de fábrica)", [5.0, 25.0], 0.017, 0.032, 0.022, 0.4,
                   0.085, 0.05, anillos_sep=0.12)

def build_all():
    return F.build_all(ID, "L115A3 (AWM-F: cajón magnum y culata de pulgar plegable)", P, BARRELS, MUZZLES, MAGS, extra, optics)
