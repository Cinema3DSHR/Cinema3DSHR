"""McMillan TAC-50 (EE. UU., 1980/2000). Referencias (ver la ficha): Wikipedia («McMillan TAC-50»), IMFDB, Gun Digest y
Athlon Outdoors. El fusil de .50 BMG de las fuerzas canadienses (C15) famoso por los tiros récord: culata McMillan de
fibra de vidrio de una pieza con carrillera y cantonera regulables, cajón de cerrojo de McMillan, cañón estriado de 29"
(737 mm) con freno grande, cargador de 5. 11,8 kg (11,3 kg sin mira según otra fuente), 1448 mm."""
import fam_chasis as F
from cal50 import P50

ID = "mcmillan_tac_50"
NAME = "McMillan TAC-50"
CATEGORY = 3
P = P50(act="redondo", act_r=0.027, stock="mcmillan", fore_y1=0.78, st_y1=-0.4)
BARRELS = [("tac50_barrel_29_50", '29" (737 mm) estriado · .50 BMG', 29.0, 0.026, 0.0195, True, False)]
MUZZLES = [("tac50_muzzle_brake", "Freno de boca McMillan", 0.13, 0.029, 3, "lados")]
MAGS = [("tac50_mag_5", "Cargador TAC-50 de 5", 5, 0.075, "steel")]

def build_all():
    return F.build_all(ID, "McMillan TAC-50 (cerrojo de .50 BMG en culata de fibra)", P, BARRELS, MUZZLES, MAGS)
