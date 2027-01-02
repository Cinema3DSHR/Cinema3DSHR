"""Anzio 20 mm (EE. UU., Anzio Ironworks). Referencias (ver la ficha): Wikipedia («Anzio 20mm rifle»), Small Arms Review y
Athlon Outdoors. El fusil de hombro más grande en producción: cajón TUBULAR de cerrojo para el 20×102 del cañón Vulcan,
cañón de 49" estriado y lapeado a mano, freno de boca gigante, cargador de 3 abajo, culata esqueleto y bípode.
27–59 kg según la montura; ≈ 80" con freno."""
import fam_chasis as F
from cal50 import P50
from lib import box

ID = "anzio_20mm"
NAME = "Anzio 20mm"
CATEGORY = 4
P = P50(act="redondo", act_len=0.46, act_r=0.042, act_w=0.084, port_y=0.2, rail_y0=0.0, rail_y1=0.46, rail_z=0.058, ch_z=-0.1, ch_w=0.08,
        fore="tubo", fore_y0=0.47, fore_y1=0.64, fore_r=0.047, fore_zc=0.0, fore_slots=0, fore_rail_top=False, fore_rail_abajo=False,
        grip="ar", grip_y=0.07, stock="esqueleto", st_y1=-0.48, st_top=0.01, st_bot=-0.18, st_w=0.05, st_monopod=True,
        mag_y=0.26, mag_len=0.2, mag_w=0.05, knob_r=0.022, bolt_len=0.4, chamber=0.44, guard_y=(0.08, 0.0))

def extra(c, M):
    return [box("bipode_base", (0.07, 0.06, 0.04), (0, 0.6, -0.07), c, M["steel"], bevel=0.004),
            box("collar_canon", (0.1, 0.05, 0.1), (0, 0.48, 0.0), c, M["steel"], bevel=0.006)]

BARRELS = [("anzio_barrel_49_20x102", '49" estriado · 20×102', 49.0, 0.036, 0.028, True, False)]
MUZZLES = [("anzio_muzzle_brake", "Freno de boca Anzio", 0.24, 0.046, 4, "lados")]
MAGS = [("anzio_mag_3", "Cargador Anzio de 3", 3, 0.09, "steel")]

def build_all():
    return F.build_all(ID, "Anzio 20 mm (cajón tubular de cerrojo para 20×102)", P, BARRELS, MUZZLES, MAGS, extra)
