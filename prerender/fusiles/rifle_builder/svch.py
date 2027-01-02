"""SVCh (Chukavin; Rusia, Kalashnikov Concern, 2017–2023). Referencias (ver la ficha): Wikipedia («Chukavin sniper rifle»)
y Kalashnikov Concern. El sucesor del SVD: cajón de pistón con TAPA FIJA y riel continuo que sigue sobre un guardamanos
M-LOK, culata telescópica y plegable con carrillera regulable, empuñadura de pistola, freno de boca y cargador de 10.
Cañones de 410 a 620 mm; versiones en 7,62×54R, .308 y .338."""
import fam_svd as F

ID = "svch"
NAME = "SVCh"
CATEGORY = 1
P = dict(rc_len=0.25, chamber=0.2, hand="mlok", hand_y1=0.55, hand_mat="alu", stock="tubo", st_y1=-0.3, st_mat="poly", rail="arriba", gas_y1=0.56)
BARRELS = [("svch_barrel_565_54r", "565 mm · 7,62×54R", 22.2, 0.0135, 0.0105, "freno"),
           ("svch_barrel_460_308", "460 mm · 7,62×51 NATO", 18.1, 0.0135, 0.0105, "freno")]
MUZZLES = []
MAGS = [("svch_mag_10", "Cargador SVCh de 10", 10, 0.075, "poly", 0.15)]

def build_all():
    return F.build_all(ID, "SVCh (Kalashnikov de tirador con riel continuo y culata telescópica)", P, BARRELS, MUZZLES, MAGS)
