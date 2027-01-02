"""DSR-1 (Alemania, AMP Technical Services / DSR-Precision, 2000). Referencias (ver la ficha): Wikipedia («DSR-Precision
DSR-1»), IMFDB y Defense Review. Fusil de cerrojo BULLPUP de precisión: chasis de aluminio con riel largo de punta a
punta, cañón de 650 mm flotante con freno grande, carrillera y cantonera regulables, monópode, cargador de 5 (.308) o 4
(.338) detrás de la empuñadura y un CARGADOR DE REPUESTO delante del guardamonte. 5,9 kg sin mira."""
import fam_bullpup as F

ID = "dsr_1"
NAME = "DSR-1"
CATEGORY = 2
P = dict(butt_y=-0.24, body_y1=0.24, top_z=0.012, bot_z=-0.115, w=0.05, body_mat="poly", grip_y=0.16, mag_y=0.03, mag_len=0.08,
         mag_w=0.03, mag_repuesto=True, chamber=0.08, accion="bolt", top="rail", rail_y0=-0.2, rail_y1=0.56, rail_z=0.04, fore="mlok",
         fore_y1=0.56, fore_r=0.03, fore_mat="alu", monopod=True)
BARRELS = [("dsr1_barrel_650_308", "650 mm estriado · 7,62×51 NATO", 25.6, 0.015, 0.0125, "freno", True),
           ("dsr1_barrel_650_338", "650 mm estriado · .338 Lapua Magnum", 25.6, 0.016, 0.0135, "freno", True),
           ("dsr1_barrel_650_300", "650 mm estriado · .300 Win Mag", 25.6, 0.0155, 0.013, "freno", True)]
MUZZLES = []
MAGS = [("dsr1_mag_5", "Cargador DSR-1 de 5 (.308)", 5, 0.05, "steel"), ("dsr1_mag_4", "Cargador DSR-1 de 4 (magnum)", 4, 0.05, "steel")]

def build_all():
    return F.build_all(ID, "DSR-1 (bullpup de cerrojo con chasis de aluminio)", P, BARRELS, MUZZLES, MAGS)
