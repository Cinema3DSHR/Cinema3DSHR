"""VKS / VSSK «Vykhlop» (Rusia, TsKIB SOO, 2002). Referencias (ver la ficha): Wikipedia, IMFDB y Modern Firearms. BULLPUP de cerrojo de
tracción directa en 12,7×55 SUBSÓNICO con un silenciador enorme que envuelve al cañón: la bala pesa 76 g y sale a 300 m/s."""
import detalles as D
import fam_bullpup as F
import rpr
from lib import box, cyl, prism, tube, lathe, cut, cutters, join

ID = "vks_vykhlop"
NAME = "VKS Vykhlop"
CATEGORY = 2
P = dict(butt_y=-0.245, body_y1=0.23, top_z=0.014, bot_z=-0.112, w=0.046, body_mat="poly", grip_y=0.155, mag_y=0.02, mag_len=0.072,
         mag_w=0.032, chamber=0.05, accion="bolt", top="asa", asa_y=(-0.03, 0.13), rail_z=0.05, fore="tubo", fore_y1=0.4, fore_r=0.027,
         fore_mat="poly")

def extra(c, M):
    o = [prism("alza", [(0.16, 0.014), (0.19, 0.014), (0.186, 0.04), (0.17, 0.044)], 0.02, c, M["steel"], bevel=0.0015)]
    o.append(prism("codo_culata", [(-0.245, -0.03), (-0.16, -0.036), (-0.1, -0.046), (-0.1, -0.058), (-0.2, -0.1), (-0.245, -0.104)], 0.05, c, M["poly"], bevel=0.005))
    for s in (-1, 1):
        o += D.pasador(c, M, s, 0.0232, 0.2, -0.008) + D.pasador(c, M, s, 0.0232, -0.08, -0.008, r=0.005)
        for y in (-0.21, 0.08, 0.12):
            o += D.remache(c, M, s, 0.0232, y, -0.02)
        o += D.cordon(c, M, s, 0.0232, -0.05, 0.1, 0.006)
    o += D.selector(c, M, -1, 0.0232, 0.185, -0.022) + D.serie(c, M, -1, 0.0232, 0.06, -0.006, "BV-12S 0702")
    return o

BARRELS = [("vks_barrel_450_127", "450 mm · 12,7×55 subsónico", 17.7, 0.0165, 0.0145, "nada", False)]
MAGS = [("vks_mag_5", "Cargador VKS de 5", 5, 0.075, "steel")]

def optics(M):
    c = rpr.coll("vks_supresor")                       # envuelve al cañón: empieza 9 cm detrás de la boca
    s = lathe("supresor", [(-0.092, 0.0225), (-0.088, 0.0275), (-0.06, 0.029), (0.33, 0.029), (0.338, 0.026), (0.34, 0.012), (0.34, 0.0)], c, M["steel"], segs=26, angle=25)
    an = [lathe("fino_aro", [(y, 0.0296), (y + 0.006, 0.0296)], c, M["steel"], segs=26) for y in (-0.05, 0.1, 0.25, 0.318)]
    g = prism("guion", [(0.29, 0.028), (0.32, 0.028), (0.314, 0.05), (0.302, 0.05)], 0.006, c, M["steel"], bevel=0.001)
    rpr.part("vks_supresor", "muzzle", "Silenciador integral VKS", [join([s, g] + an, "vks_supresor")], frame="local", length=0.34, suppressed=True)

def build_all():
    r = F.build_all(ID, "VKS Vykhlop (bullpup silencioso de 12,7×55)", P, BARRELS, [], MAGS, extra, optics)
    rpr.MARK["Rail"].y = (P["asa_y"][0] + P["asa_y"][1]) / 2 + 0.01          # las dos patas de la mira adentro del riel del asa
    return r
