"""ORSIS T-5000 (Rusia). Referencias (ver la ficha): Wikipedia, Rosoboronexport (T-5000 M en .338), Modern Firearms y
The Firearm Blog. Cajón de acero redondo con cerrojo de dos tetones, chasis de aluminio con riel largo y guardamanos con
rieles, culata esqueleto plegable con carrillera y cantonera regulables, cañón estriado de acero inoxidable de 660 mm
(698 mm en .338 LM), paso 1:10 a 1:12 a pedido, freno de boca y cargador de 5. 6,5–6,8 kg en .338."""
import fam_chasis as F
from lib import box, cyl

ID = "orsis_t_5000"
NAME = "ORSIS T-5000"
CATEGORY = 2
P = dict(act="redondo", act_len=0.25, act_r=0.0185, act_mat="steel", port_y=0.1, rail_y1=0.27, rail_z=0.03,
         ch_z=-0.062, ch_w=0.048, fore="losa", fore_y0=0.27, fore_y1=0.6, fore_top=0.014, fore_bot=-0.048, fore_w=0.054,
         fore_slots=5, fore_rails_lado=True, grip="vertical", stock="esqueleto", st_y1=-0.31, st_top=0.002, st_bot=-0.122,
         st_w=0.034, mag_y=0.16, mag_len=0.098, mag_w=0.028, knob_r=0.012, guard_y=(0.09, 0.01), bolt_len=0.21)

BARRELS = [("t5000_barrel_698_338", '698 mm estriado inox · .338 Lapua Magnum', 27.5, 0.0168, 0.0124, True, True),
           ("t5000_barrel_660_308", '660 mm estriado inox · .308 Win', 26.0, 0.016, 0.0118, True, True)]
MUZZLES = [("t5000_muzzle_brake", "Freno de boca ORSIS", 0.09, 0.0158, 2, "lados")]
MAGS = [("t5000_mag_5", "Cargador T-5000 de 5 (.338 LM)", 5, 0.055, "steel"),
        ("t5000_mag_10", "Cargador T-5000 de 10 (.308)", 10, 0.075, "steel")]

def build_all():
    return F.build_all(ID, "ORSIS T-5000 (chasis de aluminio y culata esqueleto plegable)", P, BARRELS, MUZZLES, MAGS)
