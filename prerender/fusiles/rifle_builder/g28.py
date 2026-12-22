"""HK G28 / M110A1 (Alemania / EE. UU.). Referencias (ver la ficha): Wikipedia («Heckler & Koch HK417», «M110A1 rifle»),
Task & Purpose y Army Recognition. Fusil de tirador del HK417 de pistón: cajón superior de ACERO (G28; el M110A1 lo tiene
de aluminio), guardamanos de rieles, culata HK de tirador regulable, cargadores de polímero translúcido de 10 y 20, cañón
de 16,3–16,5" y mira Schmidt & Bender 3–20×50 PM II (G28 E2). M110A1: 3,81 kg vacío, 6,8 kg con todo."""
import fam_ar as F
import miras
from lib import box, cyl

ID = "hk_g28_m110a1"
NAME = "HK G28 / M110A1"
CATEGORY = 2
P = dict(up_len=0.235, up_w=0.039, up_mat="steel", chamber=0.165, fore="rieles", fore_y1=0.5, fore_r=0.028, stock="hk", st_y1=-0.28,
         mag_y=0.105, mag_len=0.082, mag_w=0.028)

def extra(c, M):
    return [cyl("perilla_gases", 0.004, 0.006, (0.031, 0.49, 0.0), c, M["steel"], axis="X", segs=10),
            box("tapa_piston", (0.02, 0.03, 0.012), (0, 0.24, 0.017), c, M["steel"], bevel=0.0015)]

BARRELS = [("g28_barrel_165_308", '16,5" de martillado en frío · 7,62×51 NATO', 16.5, 0.0145, 0.0118, False, True)]
MUZZLES = [("g28_muzzle_fh", "Apagallamas HK", 0.055, 0.0122, 4, "lados"),
           ("g28_supp", "Supresor (M110A1)", 0.16, 0.021, "steel", "supresor")]
MAGS = [("g28_mag_10", "Cargador G28 de 10 (polímero translúcido)", 10, 0.06, "poly"), ("g28_mag_20", "Cargador G28 de 20", 20, 0.1, "poly")]

def optics(M):
    miras.variable("g28_scope_sb320", "Schmidt & Bender 3–20×50 PM II (de fábrica)", [3.0, 20.0], 0.017, 0.0305, 0.021, 0.36, 0.08, 0.052, anillos_sep=0.11)

def build_all():
    return F.build_all(ID, "HK G28 / M110A1 (HK417 de tirador, pistón)", P, BARRELS, MUZZLES, MAGS, extra, optics)
