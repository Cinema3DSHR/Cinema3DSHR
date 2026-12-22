"""M110 SASS (Ejército de EE. UU., 2008, Knight's Armament). Referencias (ver la ficha): Wikipedia («M110 Semi-Automatic
Sniper System»), IMFDB y la hoja de exportación de KAC (cañón de 20" de 5 estrías cortadas, 1:11). Cajón AR-10 con riel,
guardamanos KAC URX de cuatro rieles, culata fija regulable, cargador de 10 o 20, supresor KAC QD de serie y mira Leupold
de 3,5–10 aumentos. 6,27 kg tal como se muestra, sin cargador."""
import fam_ar as F
import miras
from lib import box

ID = "knights_armament_m110"
NAME = "Knight's Armament M110"
CATEGORY = 2
P = dict(up_len=0.23, up_w=0.038, chamber=0.16, fore="rieles", fore_y1=0.545, fore_r=0.029, stock="prs", st_y1=-0.29,
         mag_y=0.105, mag_len=0.082, mag_w=0.028)

def extra(c, M):
    # miras de hierro plegables sobre el riel (atrás y adelante)
    return [box("alza_plegada", (0.018, 0.03, 0.008), (0, 0.012, 0.034), c, M["alu"], bevel=0.0015),
            box("guion_plegado", (0.018, 0.03, 0.008), (0, 0.525, 0.031), c, M["alu"], bevel=0.0015)]

BARRELS = [("m110_barrel_20_308", '20" de 5 estrías (1:11) · 7,62×51 NATO', 20.0, 0.0145, 0.0114, False, True)]
MUZZLES = [("m110_supp", "Supresor KAC QD (de serie)", 0.17, 0.021, "steel", "supresor"),
           ("m110_muzzle_fh", "Apagallamas / base del supresor", 0.05, 0.0118, 4, "lados")]
MAGS = [("m110_mag_20", "Cargador M110 de 20", 20, 0.1, "steel"), ("m110_mag_10", "Cargador M110 de 10", 10, 0.06, "steel")]

def optics(M):
    miras.variable("m110_scope_mk4", "Leupold Mark 4 3,5–10×40 (de fábrica)", [3.5, 10.0], 0.0152, 0.0245, 0.02, 0.33, 0.07, 0.05, anillos_sep=0.1)

def build_all():
    return F.build_all(ID, "M110 SASS (AR-10 con guardamanos URX y culata regulable)", P, BARRELS, MUZZLES, MAGS, extra, optics)
