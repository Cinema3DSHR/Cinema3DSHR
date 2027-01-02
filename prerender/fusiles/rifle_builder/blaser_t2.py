"""Blaser Tactical 2 (Alemania). Referencias (ver la ficha): Ejército australiano (Blaser Tactical 2: cerrojo de tiro
recto, cargador de 4 en .338), hoja técnica Tactical 2, Shooting Illustrated y Athlon Outdoors (27", 1:10", 48,4" en .338).
Cerrojo de TIRO RECTO (se tira derecho para atrás, sin girar) con cabeza de collar de expansión, cañón cambiable en
segundos, chasis de aluminio con culata fija regulable, riel continuo y guardamanos con rieles. ≈ 5,8 kg en .338 LM."""
import fam_chasis as F
from lib import box, cyl, tube, lathe

ID = "blaser_tactical_2"
NAME = "Blaser Tactical 2"
CATEGORY = 2
P = dict(act="plano", act_len=0.235, act_r=0.0185, act_w=0.044, act_mat="alu", port_y=0.095, rail_y0=-0.005, rail_y1=0.62,
         rail_z=0.031, ch_z=-0.06, ch_w=0.048, fore="losa", fore_y0=0.245, fore_y1=0.62, fore_top=0.026, fore_bot=-0.044,
         fore_w=0.054, fore_slots=6, fore_rails_lado=True, grip="vertical", stock="solida", st_hinge=False, st_y1=-0.31,
         st_top=0.004, st_bot=-0.12, st_w=0.036, st_monopod=False, mag_y=0.152, mag_len=0.098, mag_w=0.028, knob_r=0.0115,
         bolt_y=-0.005, bolt_len=0.13, handle=((0.004, 0.012, 0.0), (0.026, 0.012, -0.003), (0.036, 0.008, -0.012)))

BARRELS = [("bt2_barrel_27_338", '27" · .338 Lapua Magnum', 27.0, 0.0168, 0.0124, False, True),
           ("bt2_barrel_26_308", '26" · .308 Win (cambio de cañón)', 26.0, 0.016, 0.0118, False, True)]
MUZZLES = [("bt2_muzzle_brake", "Freno de boca Blaser", 0.075, 0.0152, 3, "lados")]
MAGS = [("bt2_mag_4", "Cargador Tactical 2 de 4 (.338 LM)", 4, 0.048, "steel"), ("bt2_mag_5", "Cargador Tactical 2 de 5 (.308)", 5, 0.05, "steel")]

def build_all():
    return F.build_all(ID, "Blaser Tactical 2 (cerrojo de tiro recto, chasis de aluminio)", P, BARRELS, MUZZLES, MAGS)
