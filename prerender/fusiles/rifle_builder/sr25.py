"""Knight's Armament SR-25 (EE. UU., 1993). Referencias (ver la ficha): IMFDB y Wikipedia (M110 SASS / SR-25). El AR-10 de
match de Eugene Stoner y KAC: cajón superior plano con riel, cañón pesado de 24" flotante dentro de un guardamanos tubular
liso, culata A2 fija y cargador de 10 o 20 de 7,62×51. Fue el fusil de tirador de los SEAL (Mk 11) antes del M110."""
import fam_ar as F

ID = "sr_25"
NAME = "SR-25"
CATEGORY = 2
P = dict(up_len=0.23, up_w=0.038, chamber=0.16, fore="liso", fore_y1=0.57, fore_r=0.026, stock="a2", st_y1=-0.27,
         mag_y=0.105, mag_len=0.082, mag_w=0.028)
BARRELS = [("sr25_barrel_24_308", '24" pesado de match · 7,62×51 NATO', 24.0, 0.0142, 0.0118, False, False),
           ("sr25_barrel_20_308", '20" de match · 7,62×51 NATO', 20.0, 0.014, 0.0112, False, True)]
MUZZLES = []
MAGS = [("sr25_mag_20", "Cargador SR-25 de 20", 20, 0.1, "steel"), ("sr25_mag_10", "Cargador SR-25 de 10", 10, 0.06, "steel")]

def build_all():
    return F.build_all(ID, "SR-25 (AR-10 de match con guardamanos tubular y culata A2)", P, BARRELS, MUZZLES, MAGS)
