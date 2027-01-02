"""Colt Canada C20 DMR (Canadá). Referencias (ver la ficha): Ejército canadiense («C20 Semi-Automatic Sniper Weapon») y
Wikipedia («Colt Canada C20 DMR»). AR-10 de 7,62×51 con cañón de 447 mm (17,6") de 4 estrías y paso 1:10", guardamanos
M-LOK largo con riel continuo, culata regulable y la mira Schmidt & Bender 3–20×50 Ultra Short. 4,1 kg (según la fuente)
o 6,42 kg (Ejército canadiense, con equipo)."""
import fam_ar as F
import miras

ID = "colt_canada_c20"
NAME = "Colt Canada C20"
CATEGORY = 2
P = dict(up_len=0.23, up_w=0.038, chamber=0.16, fore="mlok", fore_y1=0.54, fore_r=0.028, fore_slots=7, stock="prs", st_y1=-0.29,
         mag_y=0.105, mag_len=0.082, mag_w=0.028)
BARRELS = [("c20_barrel_176_308", '17,6" (447 mm) · 7,62×51 NATO', 17.6, 0.0145, 0.0118, False, True)]
MUZZLES = [("c20_muzzle_fh", "Apagallamas / base de supresor", 0.055, 0.0122, 4, "lados")]
MAGS = [("c20_mag_10", "Cargador C20 de 10", 10, 0.06, "poly"), ("c20_mag_20", "Cargador C20 de 20", 20, 0.1, "poly")]

def optics(M):
    miras.variable("c20_scope_sb320us", "Schmidt & Bender 3–20×50 Ultra Short (de fábrica)", [3.0, 20.0], 0.017, 0.0305, 0.021, 0.31, 0.075, 0.052, anillos_sep=0.1)

def build_all():
    return F.build_all(ID, "Colt Canada C20 (AR-10 de tirador con guardamanos M-LOK)", P, BARRELS, MUZZLES, MAGS, None, optics)
