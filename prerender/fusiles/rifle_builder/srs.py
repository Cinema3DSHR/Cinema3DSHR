"""Desert Tech SRS A2 (EE. UU., Desert Tech). Referencias (ver la ficha): Guns & Ammo y Outdoor Life (reseñas del
SRS A2), EuroOptic e IMFDB. Fusil de cerrojo BULLPUP de cañón intercambiable: 26" en .338 Lapua Magnum en un largo total
de apenas 37", riel continuo arriba, guardamanos M-LOK, carrillera regulable, cargador de 5 detrás de la empuñadura y
freno de boca. 9,2 lb (.338)."""
import fam_bullpup as F

ID = "desert_tech_srs"
NAME = "Desert Tech SRS"
CATEGORY = 2
P = dict(butt_y=-0.2, body_y1=0.2, top_z=0.014, bot_z=-0.11, w=0.048, body_mat="poly", grip_y=0.15, mag_y=0.02, mag_len=0.085,
         mag_w=0.028, chamber=0.04, accion="bolt", top="rail", rail_y0=-0.16, rail_y1=0.48, rail_z=0.038, fore="mlok", fore_y1=0.48,
         fore_r=0.029, fore_mat="poly")
BARRELS = [("srs_barrel_26_338", '26" (1:10) · .338 Lapua Magnum', 26.0, 0.016, 0.0135, "freno", False),
           ("srs_barrel_26_300", '26" (1:10) · .300 Win Mag', 26.0, 0.0155, 0.013, "freno", False),
           ("srs_barrel_22_308", '22" (1:10) · .308 Win', 22.0, 0.015, 0.0125, "freno", False)]
MUZZLES = []
MAGS = [("srs_mag_5", "Cargador SRS de 5", 5, 0.05, "poly"), ("srs_mag_6", "Cargador SRS de 6 (.308)", 6, 0.05, "poly")]

def build_all():
    return F.build_all(ID, "Desert Tech SRS A2 (bullpup de cerrojo de cañón intercambiable)", P, BARRELS, MUZZLES, MAGS)
