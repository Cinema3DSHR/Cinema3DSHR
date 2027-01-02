"""Accuracy International AX50 (Reino Unido, 2016). Referencias (ver la ficha): Wikipedia («Accuracy International
AX50»), IMFDB y la hoja de datos AX50 ELR del fabricante. El .50 BMG de cerrojo de AI basado en el AW50: chasis AX
plegable con rieles, culata esqueleto regulable con monópode, cañón de 27" (685,8 mm) y el freno táctico grande de dos
cámaras, cargador de 5. 12,06 kg sin mira ni bípode (12,5 kg según otra fuente)."""
import fam_chasis as F
from cal50 import P50

ID = "accuracy_international_ax50"
NAME = "Accuracy International AX50"
CATEGORY = 3
P = P50(fore_rails_lado=True, fore_y1=0.78)
BARRELS = [("ax50_barrel_27_50", '27" (685,8 mm) · .50 BMG', 27.0, 0.026, 0.0195, False, False)]
MUZZLES = [("ax50_muzzle_brake", "Freno táctico AI de dos cámaras", 0.14, 0.03, 2, "ai")]
MAGS = [("ax50_mag_5", "Cargador AX50 de 5", 5, 0.075, "steel")]

def build_all():
    return F.build_all(ID, "AI AX50 (cerrojo de .50 BMG con chasis plegable)", P, BARRELS, MUZZLES, MAGS)
