"""SVU (Rusia, KBP Tula, 1991). Referencias (ver la ficha): Wikipedia («SVU (rifle)») e IMFDB. El SVD acortado en BULLPUP
para tropas especiales del Ministerio del Interior: cañón de 520 mm (paso 1:9,6") con un moderador grande de tres
cámaras en la boca, guardamanos tubular, miras de hierro plegables, cargador de 10 de 7,62×54R detrás de la empuñadura y
la PSO-1 en el riel lateral. 3,6 kg sin mira, ≈ 900 mm."""
import fam_bullpup as F
import miras
from lib import box

ID = "svu"
NAME = "SVU"
CATEGORY = 1
P = dict(butt_y=-0.25, body_y1=0.2, top_z=0.014, bot_z=-0.12, w=0.042, body_mat="poly", grip_y=0.16, mag_y=0.02, mag_len=0.066,
         mag_curva=0.15, chamber=0.06, accion="semi", top="none", fore="tubo", fore_y1=0.42, fore_r=0.022, gas=0.44, guion=False)

def extra(c, M):
    return [box("riel_lateral", (0.006, 0.14, 0.014), (-0.024, -0.02, -0.004), c, M["steel"], bevel=0.0008),
            box("alza_plegada", (0.016, 0.03, 0.008), (0, 0.17, 0.02), c, M["steel"], bevel=0.0012),
            box("guion_plegado", (0.016, 0.03, 0.008), (0, 0.4, 0.024), c, M["steel"], bevel=0.0012)]

BARRELS = [("svu_barrel_520_54r", "520 mm (1:9,6\") con moderador · 7,62×54R", 20.5, 0.013, 0.0098, "moderador", False)]
MUZZLES = []
MAGS = [("svu_mag_10", "Cargador SVD de 10", 10, 0.075, "steel")]

def optics(M):
    miras.pso1("svu_scope_pso1", name="PSO-1 4×24 (de fábrica)", height=0.05)

def build_all():
    return F.build_all(ID, "SVU (SVD en bullpup con moderador)", P, BARRELS, MUZZLES, MAGS, extra, optics)
