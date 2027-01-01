"""Desert Tech HTI (EE. UU., 2012). Referencias (ver la ficha): Wikipedia, Athlon Outdoors y EuroOptic. El hermano mayor del SRS:
BULLPUP de cerrojo con cañones intercambiables en .50 BMG, .408 y .375 CheyTac; 29" de cañón estriado en 1,15 m y 9 kg."""
import detalles as D
import fam_bullpup as F
from lib import box, cyl, prism

ID = "desert_tech_hti"
NAME = "Desert Tech HTI"
CATEGORY = 3
P = dict(butt_y=-0.262, body_y1=0.25, top_z=0.022, bot_z=-0.125, w=0.056, body_mat="poly", grip_y=0.17, mag_y=-0.03, mag_len=0.145,
         mag_w=0.034, chamber=0.06, accion="bolt", top="rail", rail_y0=-0.17, rail_y1=0.52, rail_z=0.046, fore="mlok", fore_y1=0.53,
         fore_r=0.034, fore_mat="cerakote", cheek_mat="poly")

def extra(c, M):
    o = [prism("puente_inferior", [(0.27, -0.022), (0.27, -0.05), (0.13, -0.052), (0.1, -0.04), (0.1, -0.022)], 0.048, c, M["cerakote"], bevel=0.004)]
    o.append(prism("lomo", [(-0.17, 0.022), (0.25, 0.022), (0.25, 0.034), (-0.16, 0.034)], 0.034, c, M["cerakote"], bevel=0.003))
    for s in (-1, 1):
        for y in (0.235, 0.205, 0.145):                                  # los tornillos que sueltan el cañón
            o += D.tornillo(c, M, s, 0.0282, y, 0.006, r=0.005)
        o += D.pasador(c, M, s, 0.0282, -0.14, -0.01) + D.cordon(c, M, s, 0.028, -0.256, -0.195, -0.055) + D.cordon(c, M, s, 0.028, -0.256, -0.205, -0.072)
    o += D.selector(c, M, -1, 0.028, 0.2, -0.018) + D.serie(c, M, -1, 0.028, 0.03, -0.004, "BV-50H 11873")
    o += [cyl("monopode", 0.0075, 0.05, (0, -0.245, -0.145), c, M["alu"], axis="Z", segs=12), cyl("rueda_monopode", 0.0125, 0.01, (0, -0.245, -0.13), c, M["alu"], axis="Z", segs=14)]
    o.append(box("tope_mano", (0.03, 0.014, 0.026), (0, 0.5, -0.048), c, M["poly"], bevel=0.004))
    return o

BARRELS = [("hti_barrel_29_50", '29" estriado · .50 BMG', 29.0, 0.0205, 0.0168, "nada", True),
           ("hti_barrel_29_408", '29" estriado (1:13) · .408 CheyTac', 29.0, 0.0198, 0.0158, "nada", True)]
MUZZLES = [("hti_muzzle_brake", "Freno de boca HTI", 0.095, 0.0245, 3, "lados"), ("hti_supp", "Silenciador para .50 y .408", 0.26, 0.0275, "steel", "supresor")]
MAGS = [("hti_mag_5", "Cargador HTI de 5", 5, 0.082, "steel")]

def build_all():
    return F.build_all(ID, "Desert Tech HTI (bullpup de cerrojo de .50 BMG y .408, cañón cambiable)", P, BARRELS, MUZZLES, MAGS, extra)
