"""Snipex Alligator (Ucrania, XADO, 2020). Referencias (ver la ficha): Wikipedia («Snipex Alligator»), IMFDB y War History
Online. Fusil ANTIMATERIAL de cerrojo para el 14,5×114 soviético: chasis largo con riel continuo, cañón de 1200 mm con un
freno enorme, culata esqueleto con monópode, empuñadura de pistola y cargador de 5 abajo. 25 kg y 2000 mm de largo."""
import fam_chasis as F
from cal50 import P50
from lib import box, cyl

ID = "snipex_alligator"
NAME = "Snipex Alligator"
CATEGORY = 4
P = P50(act="plano", act_len=0.42, act_r=0.032, act_w=0.07, port_y=0.19, rail_y0=-0.01, rail_y1=0.9, rail_z=0.05, ch_z=-0.095, ch_w=0.074,
        fore="tubo", fore_y0=0.43, fore_y1=0.9, fore_r=0.042, fore_zc=-0.01, fore_slots=9, fore_rails_lado=True,
        grip="ar", grip_y=0.06, stock="esqueleto", st_y1=-0.46, st_top=0.008, st_bot=-0.17, st_w=0.05, st_monopod=True,
        mag_y=0.25, mag_len=0.2, mag_w=0.046, knob_r=0.02, bolt_len=0.36, chamber=0.4, guard_y=(0.07, 0.0))

def extra(c, M):
    return [box("bipode_base", (0.06, 0.05, 0.04), (0, 0.88, -0.065), c, M["steel"], bevel=0.004)]

BARRELS = [("alligator_barrel_1200_145", "1200 mm · 14,5×114", 47.2, 0.032, 0.023, False, False)]
MUZZLES = [("alligator_muzzle_brake", "Freno de boca Snipex", 0.2, 0.04, 3, "flecha")]
MAGS = [("alligator_mag_5", "Cargador Alligator de 5", 5, 0.1, "steel")]

def build_all():
    return F.build_all(ID, "Snipex Alligator (cerrojo antimaterial de 14,5×114)", P, BARRELS, MUZZLES, MAGS, extra)
