"""QBU-88 (Tipo 88; China, Norinco). Referencias (ver la ficha): Wikipedia («QBU-88»), IMFDB y The Firearm Blog. Fusil de
tirador semiautomático BULLPUP de polímero para el 5,8×42: cañón largo de 640 mm con apagallamas, guardamanos tubular,
riel en forma de asa arriba para la mira, cargador recto de 10 detrás de la empuñadura y la mira de fábrica china de
3–9×40 con retícula de caídas. 4,1 kg, 920 mm."""
import fam_bullpup as F
import miras

ID = "qbu_88"
NAME = "QBU-88"
CATEGORY = 1
P = dict(butt_y=-0.25, body_y1=0.21, top_z=0.012, bot_z=-0.115, w=0.044, body_mat="poly", grip_y=0.17, mag_y=0.035, mag_len=0.06,
         mag_w=0.024, chamber=0.06, accion="semi", top="asa", asa_y=(-0.03, 0.17), rail_z=0.052, fore="tubo", fore_y1=0.45, fore_r=0.021,
         gas=0.47, guion=True)
BARRELS = [("qbu88_barrel_640_58", "640 mm · 5,8×42", 25.2, 0.0115, 0.0085, "fh", False)]
MUZZLES = []
MAGS = [("qbu88_mag_10", "Cargador QBU-88 de 10", 10, 0.065, "poly")]

def optics(M):
    miras.variable("qbu88_scope_39", "Mira china 3–9×40 con caídas (de fábrica)", [3.0, 9.0], 0.0127, 0.024, 0.019, 0.3, 0.065, 0.036, paralaje=False)

def build_all():
    return F.build_all(ID, "QBU-88 (bullpup de tirador de 5,8 mm)", P, BARRELS, MUZZLES, MAGS, None, optics)
