"""Mk 12 SPR (Armada / SOCOM de EE. UU.). Referencias (ver la ficha): Wikipedia («Mk 12 Special Purpose Rifle»), Bravo
Company y American Special Ops. AR-15 de tirador en 5,56: cañón de acero inoxidable de 18", pesado, de match, flotante, con
paso 1:7 y boca roscada; guardamanos KAC de rieles (Mod 1), culata fija y la munición Mk 262 Mod 1 de 77 gr hecha para él.
≈ 10 lb cargado con mira."""
import fam_ar as F

ID = "mk_12_spr"
NAME = "Mk 12 SPR"
CATEGORY = 1
P = dict(up_len=0.18, up_w=0.032, chamber=0.13, up_top=0.02, rail_z=0.0245, fore="rieles", fore_y1=0.43, fore_r=0.024,
         stock="a2", st_y1=-0.26, mag_y=0.085, mag_len=0.06, mag_w=0.023, mag_curva=0.18)
BARRELS = [("mk12_barrel_18_556", '18" inoxidable de match (1:7) · 5,56×45 NATO', 18.0, 0.0118, 0.0098, False, True)]
MUZZLES = [("mk12_muzzle_fh", "Apagallamas / base de supresor", 0.05, 0.0105, 4, "lados")]
MAGS = [("mk12_mag_30", "Cargador STANAG de 30", 30, 0.11, "alu"), ("mk12_mag_20", "Cargador STANAG de 20", 20, 0.075, "alu")]

def build_all():
    return F.build_all(ID, "Mk 12 SPR (AR-15 de tirador)", P, BARRELS, MUZZLES, MAGS)
