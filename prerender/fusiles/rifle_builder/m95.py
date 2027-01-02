"""Barrett M95 (EE. UU., 1995). Referencias (ver la ficha): Wikipedia («Barrett M95»), Barrett y all4shooters. El .50 BMG
de cerrojo en BULLPUP: cuerpo de acero con la culata atrás, cargador de 5 detrás de la empuñadura, riel largo arriba,
cañón de 29" (737 mm) con el freno Barrett en punta de flecha y bípode. 10,7 kg sin mira, 45" de largo."""
import fam_bullpup as F
import fam_chasis as FC
from lib import box

ID = "barrett_m95"
NAME = "Barrett M95"
CATEGORY = 3
P = dict(butt_y=-0.28, body_y1=0.25, top_z=0.02, bot_z=-0.15, w=0.064, body_mat="steel", grip_y=0.2, mag_y=0.05, mag_len=0.15,
         mag_w=0.036, chamber=0.13, accion="bolt", top="rail", rail_y0=-0.2, rail_y1=0.36, rail_z=0.05, fore="tubo", fore_y1=0.36,
         fore_r=0.035, fore_mat="steel", cheek=True, monopod=False)

def extra(c, M):
    return [box("bipode_base", (0.05, 0.04, 0.03), (0, 0.34, -0.045), c, M["steel"], bevel=0.003)]

BARRELS = [("m95_barrel_29_50", '29" (737 mm) · .50 BMG', 29.0, 0.026, 0.0195, "nada", False)]
MUZZLES = [("m95_muzzle_brake", "Freno de boca Barrett en flecha", 0.15, 0.031, 2, "flecha")]
MAGS = [("m95_mag_5", "Cargador M95 de 5", 5, 0.075, "steel")]

def build_all():
    return F.build_all(ID, "Barrett M95 (bullpup de cerrojo de .50 BMG)", P, BARRELS, MUZZLES, MAGS, extra)
