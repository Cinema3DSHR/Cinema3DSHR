"""GM6 Lynx (Hungría, SERO). Referencias (ver la ficha): Modern Firearms, All4Shooters y Athlon Outdoors. El .50 BMG SEMIAUTOMÁTICO
más corto: BULLPUP de retroceso largo del cañón, cajón de lados planos, cargador de 5 DETRÁS de la empuñadura, riel largo arriba,
asa de transporte corrida al costado, bípode plegado bajo la punta y freno de boca enorme. Cañón de 730 mm en apenas 1126 mm."""
import detalles as D
import fam_bullpup as F
from lib import box, cyl, prism, tube, cut, cutters, lathe

ID = "gm6_lynx"
NAME = "GM6 Lynx"
CATEGORY = 3
P = dict(butt_y=-0.255, body_y1=0.25, top_z=0.03, bot_z=-0.118, w=0.062, body_mat="cerakote", grip_y=0.165, mag_y=-0.045, mag_len=0.15,
         mag_w=0.036, chamber=0.05, accion="semi", top="rail", rail_y0=-0.13, rail_y1=0.36, rail_z=0.052, fore="mlok", fore_y1=0.4,
         fore_r=0.033, fore_mat="cerakote", cheek_mat="poly")

def extra(c, M):
    o = [prism("casco_bajo", [(0.25, -0.02), (0.25, -0.046), (0.12, -0.05), (0.09, -0.04), (0.09, -0.02)], 0.05, c, M["cerakote"], bevel=0.004)]
    o.append(lathe("collar_canon", [(0.4, 0.03), (0.418, 0.028), (0.436, 0.024)], c, M["steel"], segs=20))       # por acá corre el cañón al retroceder
    for s in (-1, 1):
        o.append(prism("placa_lado", [(-0.13, 0.02), (0.2, 0.02), (0.22, 0.004), (0.2, -0.014), (-0.1, -0.014), (-0.13, 0.0)], 0.003, c, M["alu"], x=s * 0.0322, bevel=0.0012))
        o += D.pasador(c, M, s, 0.0338, 0.12, 0.004, r=0.005) + D.pasador(c, M, s, 0.0338, -0.1, 0.004, r=0.005)
        for y in (-0.2, 0.05, 0.19):
            o += D.tornillo(c, M, s, 0.0312 if y < -0.15 else 0.0338, y, 0.006 if y > -0.15 else -0.03)
        o += D.cordon(c, M, s, 0.031, -0.25, -0.195, -0.05) + D.cordon(c, M, s, 0.031, -0.25, -0.2, -0.066)
    o.append(box("palanca_montar", (0.03, 0.014, 0.012), (0.043, 0.215, 0.006), c, M["steel"], bevel=0.002))
    o.append(box("base_bipode", (0.04, 0.05, 0.016), (0, 0.36, -0.04), c, M["steel"], bevel=0.003))
    o += D.selector(c, M, -1, 0.031, 0.19, -0.036) + D.serie(c, M, -1, 0.0338, 0.02, 0.003, "BV-06G 20417")
    return o

BARRELS = [("lynx_barrel_730_50", '730 mm · .50 BMG', 28.7, 0.0205, 0.0165, "nada", False)]
MUZZLES = [("lynx_muzzle_brake", "Freno de boca Lynx de tres cámaras", 0.088, 0.0265, 3, "lados"),
           ("lynx_supp_50", "Silenciador de .50", 0.27, 0.0285, "steel", "supresor")]
MAGS = [("lynx_mag_5", "Cargador Lynx de 5", 5, 0.085, "steel"), ("lynx_mag_10", "Cargador Lynx de 10", 10, 0.15, "steel")]

def build_all():
    return F.build_all(ID, "GM6 Lynx (bullpup semiautomático de .50 BMG, cañón de retroceso largo)", P, BARRELS, MUZZLES, MAGS, extra)
