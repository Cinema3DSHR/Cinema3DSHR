"""McMillan TAC-338 (EE. UU.). Referencias (ver la ficha): Wikipedia, IMFDB, Guns & Ammo y la hoja técnica de McMillan. Acción larga
McMillan G30 de cerrojo estriado en culata de fibra de vidrio McMillan, cañón pesado de 26,5" (1:10) con freno y cargador de 5
desmontable, en .338 Lapua Magnum. ≈ 5 kg, 1219 mm."""
import detalles as D
import fam_chasis as F
from lib import box, cyl, prism

ID = "mcmillan_tac_338"
NAME = "McMillan TAC-338"
CATEGORY = 3
P = dict(act="redondo", act_len=0.25, act_r=0.019, port_y=0.1, port=(0.032, 0.082), rail_y0=0.0, rail_y1=0.255, rail_z=0.0295, rail_mat="steel",
         stock="mcmillan", fore_y1=0.62, st_y1=-0.315, mag_y=0.165, mag_len=0.1, mag_w=0.031, knob_r=0.0125, knob_mat="steel", bolt_len=0.19, chamber=0.14,
         handle=((0.006, 0.032, 0.004), (0.032, 0.032, -0.007), (0.046, 0.03, -0.022)))

def extra(c, M):
    o = [box("base_mira", (0.016, 0.24, 0.009), (0, 0.128, 0.0225), c, M["steel"], bevel=0.0012)]
    for y in (0.03, 0.06, 0.19, 0.22):
        o.append(cyl("tornillo_base", 0.0022, 0.002, (0, y, 0.0322), c, M["steel"], axis="Z", segs=10))
    o.append(prism("quilla", [(0.6, -0.05), (0.6, -0.066), (0.36, -0.07), (0.33, -0.062)], 0.04, c, M["stock"], bevel=0.004))
    for s in (-1, 1):
        o.append(cyl("copa_correa", 0.008, 0.003, (s * 0.0225, -0.27, -0.06), c, M["steel"], axis="X", segs=14))
        o.append(cyl("copa_correa", 0.008, 0.003, (s * 0.0295, 0.52, -0.03), c, M["steel"], axis="X", segs=14))
        o += D.cordon(c, M, s, 0.0292, 0.3, 0.58, -0.02) + D.cordon(c, M, s, 0.0292, 0.3, 0.58, -0.044)
    o += D.serie(c, M, -1, 0.0192, 0.1, 0.002, "BV-G30 3381")
    return o

BARRELS = [("tac338_barrel_265_338", '26,5" pesado de match (1:10) · .338 Lapua Magnum', 26.5, 0.0178, 0.0132, False, True),
           ("tac338_barrel_265_338f", '26,5" estriado de competición · .338 Lapua Magnum', 26.5, 0.0178, 0.0134, True, True)]
MUZZLES = [("tac338_muzzle_brake", "Freno de boca McMillan", 0.09, 0.0172, 3, "lados")]
MAGS = [("tac338_mag_5", "Cargador TAC-338 de 5", 5, 0.05, "steel"), ("tac338_mag_8", "Cargador TAC-338 de 8", 8, 0.078, "steel")]

def build_all():
    return F.build_all(ID, "McMillan TAC-338 (acción G30 y culata de fibra)", P, BARRELS, MUZZLES, MAGS, extra)
