"""Barrett MRAD (EE. UU.). Referencias (ver la ficha): Barrett (MRAD y Mk22), Wikipedia y reseñas de Athlon Outdoors.
Cajón superior monolítico de aluminio que sigue como guardamanos con riel continuo, cajón inferior con empuñadura tipo AR,
cerrojo de tres tetones, cañón cambiable con dos tornillos, culata plegable regulable, cargador de polímero de 10.
Cañón de 26" (660 mm) estriado, paso 1:9,4" en .338 LM. 6,3–6,9 kg según cañón."""
import fam_chasis as F
from lib import box, cyl, prism

ID = "barrett_mrad"
NAME = "Barrett MRAD"
CATEGORY = 2
P = dict(act="plano", act_len=0.255, act_r=0.0185, act_w=0.046, act_mat="alu", port_y=0.1, rail_y0=-0.01, rail_y1=0.66,
         rail_z=0.032, ch_z=-0.06, ch_w=0.048, ch_top=-0.012, fore="tubo", fore_y0=0.262, fore_y1=0.66, fore_r=0.032,
         fore_zc=-0.004, fore_slots=7, fore_segs=8, grip="ar", stock="esqueleto", st_y1=-0.31, st_top=0.006, st_bot=-0.12,
         st_w=0.036, mag_y=0.16, mag_len=0.098, mag_w=0.031, knob_r=0.011, guard_y=(0.09, 0.01), bolt_len=0.21)

def extra(c, M):
    o = [prism("cajon_inferior", [(0.27, -0.012), (0.27, -0.05), (-0.03, -0.05), (-0.03, -0.012)], 0.05, c, M["alu"], bevel=0.003)]
    for y in (0.24, 0.28):
        o.append(cyl("tornillo_canon", 0.0042, 0.004, (0.026, y, -0.004), c, M["steel"], axis="X", segs=10))
    o.append(box("palanca_seguro", (0.004, 0.016, 0.006), (0.026, 0.0, -0.03), c, M["steel"], bevel=0.0008))
    return o

BARRELS = [("mrad_barrel_26_338", '26" estriado · .338 Lapua Magnum', 26.0, 0.0168, 0.0126, True, True),
           ("mrad_barrel_24_300", '24,5" estriado · .300 Win Mag', 24.5, 0.0165, 0.012, True, True),
           ("mrad_barrel_20_308", '20" · .308 Win (cambio de cañón)', 20.0, 0.016, 0.0122, True, True)]
MUZZLES = [("mrad_muzzle_brake", "Freno de boca Barrett MRAD", 0.078, 0.0158, 3, "lados")]
MAGS = [("mrad_mag_10", "Cargador MRAD de 10 (polímero)", 10, 0.085, "poly")]

def build_all():
    return F.build_all(ID, "Barrett MRAD (cajón monolítico, inferior tipo AR y culata plegable)", P, BARRELS, MUZZLES, MAGS, extra)
