"""Walther WA 2000 (Alemania, 1982–1988; ≈ 176 unidades). Referencias (ver la ficha): Wikipedia («Walther WA 2000»),
IMFDB, Sniper Central y Modern Firearms. Semiautomático BULLPUP de culto: el cañón de 650 mm estriado va sostenido por un
MARCO de aluminio (viga arriba con la montura y viga abajo con el bípode) unido adelante; culata de madera con hueco para
el pulgar y carrillera regulable, cargador de 6 detrás de la empuñadura. Principalmente en .300 Win Mag. 6,95 kg vacío."""
import fam_bullpup as F

ID = "walther_wa_2000"
NAME = "Walther WA 2000"
CATEGORY = 3
P = dict(butt_y=-0.2, body_y1=0.16, top_z=0.012, bot_z=-0.12, w=0.046, body_mat="wood", grip_y=0.12, grip_mat="wood", mag_y=0.0,
         mag_len=0.085, mag_w=0.026, chamber=0.025, accion="semi", top="marco", fore="none", marco_y1=0.6, cheek_mat="wood")
BARRELS = [("wa2000_barrel_650_300", "650 mm estriado · .300 Win Mag", 25.6, 0.016, 0.0145, "fh", True),
           ("wa2000_barrel_650_308", "650 mm estriado · 7,62×51 NATO", 25.6, 0.0155, 0.014, "fh", True)]
MUZZLES = []
MAGS = [("wa2000_mag_6", "Cargador WA 2000 de 6", 6, 0.055, "steel")]

def build_all():
    return F.build_all(ID, "Walther WA 2000 (bullpup semiautomático con marco de aluminio)", P, BARRELS, MUZZLES, MAGS)
