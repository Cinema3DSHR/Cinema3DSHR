"""Barrett M99 (EE. UU., 1999). Referencias (ver la ficha): Wikipedia («Barrett M99»), Barrett y Modern Firearms. El .50
BMG de TIRO A TIRO (sin cargador) en bullpup: cajón de aluminio con el cerrojo que se saca para cargar cada cartucho,
culata atrás, riel arriba y cañón de 29" o 32" con freno. Muy preciso y simple: 11,3 kg con 29" (10,4 kg con 32")."""
import fam_bullpup as F
from lib import box

ID = "barrett_m99"
NAME = "Barrett M99"
CATEGORY = 3
P = dict(butt_y=-0.28, body_y1=0.24, top_z=0.02, bot_z=-0.15, w=0.06, body_mat="alu", grip_y=0.2, mag_y=0.05, mag_len=0.09,
         mag_w=0.03, chamber=0.13, accion="bolt", top="rail", rail_y0=-0.2, rail_y1=0.3, rail_z=0.05, fore="none", fore_y1=0.3,
         fore_r=0.03, cheek=True)

def extra(c, M):
    return [box("tapa_carga", (0.064, 0.12, 0.012), (0, 0.06, -0.044), c, M["alu"], bevel=0.003)]

BARRELS = [("m99_barrel_29_50", '29" (737 mm) · .50 BMG', 29.0, 0.026, 0.0195, "nada", True),
           ("m99_barrel_32_50", '32" (813 mm) · .50 BMG', 32.0, 0.026, 0.0192, "nada", True)]
MUZZLES = [("m99_muzzle_brake", "Freno de boca Barrett", 0.13, 0.03, 3, "lados")]
MAGS = [("m99_single", "Tiro a tiro (sin cargador)", 1, 0.004, "alu")]

def build_all():
    return F.build_all(ID, "Barrett M99 (bullpup de tiro a tiro de .50 BMG)", P, BARRELS, MUZZLES, MAGS, extra)
