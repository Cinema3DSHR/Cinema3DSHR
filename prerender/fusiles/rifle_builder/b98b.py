"""Barrett Model 98B (EE. UU.). Referencias (ver la ficha): Wikipedia («Barrett Model 98B»), IMFDB, American Rifleman
(prueba de 2009) y Athlon Outdoors. Cajón superior monolítico de aluminio con riel completo y guardamanos redondo,
cajón inferior con empuñadura tipo AR, culata fija regulable con monópode, cañón estriado de 27" de acero 4150, paso
1:10", freno de boca radial Barrett y cargador de 10. 6,1 kg con cañón de 27"; 1264 mm."""
import fam_chasis as F
from lib import box, cyl, prism

ID = "barrett_98b"
NAME = "Barrett 98B"
CATEGORY = 2
P = dict(act="plano", act_len=0.255, act_r=0.0185, act_w=0.048, act_mat="alu", port_y=0.1, rail_y0=-0.01, rail_y1=0.6,
         rail_z=0.032, ch_z=-0.058, ch_w=0.048, ch_top=-0.01, fore="tubo", fore_y0=0.26, fore_y1=0.6, fore_r=0.033,
         fore_zc=-0.003, fore_slots=5, fore_segs=14, fore_rail_abajo=True, grip="ar", stock="solida", st_hinge=False,
         st_y1=-0.31, st_top=0.006, st_bot=-0.12, st_w=0.038, st_monopod=True, mag_y=0.16, mag_len=0.098,
         mag_w=0.031, knob_r=0.0105, guard_y=(0.09, 0.01), bolt_len=0.21)

def extra(c, M):
    o = [prism("cajon_inferior", [(0.27, -0.01), (0.27, -0.05), (-0.03, -0.05), (-0.03, -0.01)], 0.05, c, M["alu"], bevel=0.003)]
    for y in (-0.12, -0.2):
        o.append(cyl("tornillo_culata", 0.004, 0.044, (0, y, -0.06), c, M["steel"], axis="X", segs=10))
    o.append(box("palanca_seguro", (0.004, 0.016, 0.006), (0.026, 0.0, -0.03), c, M["steel"], bevel=0.0008))
    return o

BARRELS = [("b98b_barrel_27_338", '27" estriado · .338 Lapua Magnum', 27.0, 0.0168, 0.0126, True, True),
           ("b98b_barrel_20_308", '20" · .308 Win (98B Tactical)', 20.0, 0.016, 0.0122, True, True)]
MUZZLES = [("b98b_muzzle_brake", "Freno radial Barrett", 0.085, 0.0162, 0, "radial")]
MAGS = [("b98b_mag_10", "Cargador 98B de 10", 10, 0.085, "steel")]

def build_all():
    return F.build_all(ID, "Barrett 98B (cajón monolítico, culata fija con monópode)", P, BARRELS, MUZZLES, MAGS, extra)
