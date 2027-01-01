"""Noreen «Bad News» ULR (EE. UU.). Referencias (ver la ficha): Modern Firearms, IMFDB, Shooting Illustrated. El AR hecho grande: el
SEMIAUTOMÁTICO de .338 Lapua Magnum de 5,9 kg, palanca de montar al costado, riel de punta a punta, culata de precisión regulable
y cargadores de 5 y 10. Cañón de 26" con freno, 1219 mm."""
import detalles as D
import fam_ar as F
from lib import box, cyl, prism

ID = "noreen_bad_news"
NAME = "Noreen Bad News"
CATEGORY = 3
P = dict(up_len=0.275, up_w=0.043, up_top=0.027, rail_z=0.0315, fore="mlok", fore_y1=0.63, fore_r=0.0305, fore_slots=8, stock="prs", st_y1=-0.285,
         mag_y=0.14, mag_len=0.102, mag_w=0.032, chamber=0.2, st_mat="poly")

def extra(c, M):
    o = [prism("frente_inferior", [(0.264, -0.008), (0.264, -0.032), (0.24, -0.036), (0.2, -0.056), (0.19, -0.056), (0.19, -0.008)], 0.0425, c, M["alu"], bevel=0.002)]
    o += [prism("refuerzo_pozo", [(0.19, -0.014), (0.2, -0.03), (0.198, -0.064), (0.082, -0.066), (0.08, -0.03)], 0.046, c, M["alu"], bevel=0.003)]
    o.append(cyl("palanca_montar", 0.006, 0.03, (-0.034, 0.2, 0.01), c, M["steel"], axis="X", segs=14))
    o.append(box("base_palanca", (0.006, 0.05, 0.01), (-0.0225, 0.18, 0.01), c, M["steel"], bevel=0.001))
    o.append(box("tapa_gas", (0.018, 0.05, 0.014), (0, 0.605, 0.03), c, M["steel"], bevel=0.002))
    for s in (-1, 1):
        o += D.pasador(c, M, s, 0.0212, 0.012, -0.024, r=0.005) + D.pasador(c, M, s, 0.0232, 0.25, -0.024, r=0.005)
        for y in (0.3, 0.33, 0.36):
            o += D.tornillo(c, M, s, 0.0285, y, 0.014, r=0.0032)
        o += D.cordon(c, M, s, 0.0232, 0.095, 0.185, -0.05)
    o += D.selector(c, M, -1, 0.0212, 0.045, -0.026) + D.serie(c, M, -1, 0.0217, 0.13, 0.006, "BV-338S 00941")
    return o

BARRELS = [("badnews_barrel_26_338", '26" (1:10) · .338 Lapua Magnum', 26.0, 0.017, 0.0128, False, True)]
MUZZLES = [("badnews_muzzle_brake", "Freno de boca de cuatro cámaras", 0.082, 0.0165, 4, "lados")]
MAGS = [("badnews_mag_5", "Cargador de 5", 5, 0.055, "steel"), ("badnews_mag_10", "Cargador de 10", 10, 0.1, "steel")]

def build_all():
    return F.build_all(ID, "Noreen Bad News (AR agrandado, semiautomático de .338 LM)", P, BARRELS, MUZZLES, MAGS, extra)
