"""M40A5 (Cuerpo de Marines de EE. UU.). Referencias (ver la ficha): Wikipedia («M40 rifle»), American Special Ops y
Modern Firearms. El M40A3 actualizado: acción Remington 700 corta en culata McMillan A4 (verde), cargador DESMONTABLE
Badger Ordnance M5 (5 o 10), cañón de match roscado para supresor, riel extendido adelante para el visor nocturno
(AN/PVS-22) y la mira Schmidt & Bender 3–12×50 PM II LP. ≈ 16,5 lb con todo, 44,25", cañón de 25"."""
import fam_chasis as F
import miras
from lib import box, cyl

ID = "m40a5"
NAME = "M40A5"
CATEGORY = 1
P = dict(act="redondo", act_len=0.218, act_r=0.0172, port_y=0.088, port=(0.03, 0.06), rail_y0=0.005, rail_y1=0.3, rail_z=0.0265,
         rail_mat="steel", stock="mcmillan", fore_y1=0.565, st_y1=-0.3, mag_y=0.142, mag_len=0.082, mag_w=0.026, knob_r=0.0092,
         knob_mat="steel", bolt_len=0.15, handle=((0.006, 0.031, 0.004), (0.03, 0.032, -0.006), (0.042, 0.031, -0.02)))

def extra(c, M):
    o = [box("base_mira", (0.016, 0.29, 0.008), (0, 0.15, 0.0205), c, M["steel"], bevel=0.0012)]
    for y in (0.02, 0.05, 0.16, 0.19):
        o.append(cyl("tornillo_base", 0.0021, 0.002, (0, y, 0.029), c, M["steel"], axis="Z", segs=10))
    return o

BARRELS = [("m40a5_barrel_25_308", '25" Schneider de match roscado · 7,62×51 NATO', 25.0, 0.0153, 0.0108, False, True)]
MUZZLES = []
MAGS = [("m40a5_mag_5", "Cargador Badger M5 de 5", 5, 0.042, "steel"), ("m40a5_mag_10", "Cargador Badger M5 de 10", 10, 0.075, "steel")]

def optics(M):
    miras.variable("m40a5_scope_ssds", "Schmidt & Bender 3–12×50 PM II LP (de fábrica)", [3.0, 12.0], 0.017, 0.0305, 0.021, 0.36,
                   0.08, 0.044, anillos_sep=0.12)

def build_all():
    return F.build_all(ID, "M40A5 (acción 700 corta, McMillan A4 y cargador Badger)", P, BARRELS, MUZZLES, MAGS, extra, optics)
