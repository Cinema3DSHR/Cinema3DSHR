"""Barrett M82A1 / M107 (EE. UU., 1982 / 2002). Referencias (ver la ficha): Wikipedia («Barrett M82»), Small Arms Survey,
Barrett (M107A1) e IMFDB. El .50 BMG SEMIAUTOMÁTICO de retroceso corto: cajón superior grande de chapa con la CAMISA
perforada que envuelve al cañón, freno de boca de dos cámaras en punta de flecha, manija de transporte, empuñadura AR,
cajón inferior con la culata fija y cantonera, monópode y cargador de 10 delante de la empuñadura. Cañón de 29"
(737 mm), 1448 mm, 13–14,8 kg según versión."""
import bpy
import detalles as D
import fam_chasis as F
from cal50 import P50
from lib import box, cyl, tube, cut, cutters

ID = "barrett_m82_m107"
NAME = "Barrett M82 / M107"
CATEGORY = 3
P = P50(act="plano", act_len=0.4, act_w=0.07, act_r=0.034, port_y=0.16, rail_y0=0.0, rail_y1=0.4, rail_z=0.05, ch_z=-0.1, ch_w=0.072,
        fore="tubo", fore_y0=0.41, fore_y1=0.78, fore_r=0.034, fore_zc=0.0, fore_slots=0, fore_rail_top=False, fore_rail_abajo=False,
        grip="ar", grip_y=0.03, stock="solida", st_y0=-0.02, st_y1=-0.36, st_top=0.03, st_bot=-0.16, st_w=0.05, st_hinge=False, st_cheek=False,
        mag_y=0.16, mag_len=0.15, guard_y=(0.04, -0.035), knob_r=0.012, bolt_len=0.25, chamber=0.33,
        handle=((0.03, 0.12, 0.0), (0.055, 0.12, 0.0), (0.06, 0.125, 0.004)))

def extra(c, M):
    o = []
    # camisa perforada del cañón (la marca del Barrett): ventanas ovaladas a los costados y arriba
    cam = box("camisa", (0.07, 0.34, 0.07), (0, 0.6, 0.0), c, M["steel"], bevel=0.006)
    cut(cam, cutters("c_ventanas", c, (0.1, 0.034, 0.024), [(0, 0.47 + k * 0.062, 0.0) for k in range(5)]), "FAST")
    o.append(cam)
    o.append(tube("manija_transporte", [(0, 0.12, 0.055), (0, 0.14, 0.1), (0, 0.3, 0.1), (0, 0.32, 0.055)], 0.009, c, M["poly"], segs=10))
    o.append(box("bipode_base", (0.05, 0.04, 0.03), (0, 0.74, -0.05), c, M["steel"], bevel=0.003))
    o.append(cyl("monopode", 0.008, 0.06, (0, -0.3, -0.19), c, M["steel"], axis="Z", segs=12))
    o.append(box("cantonera_amortiguada", (0.056, 0.03, 0.2), (0, -0.375, -0.065), c, M["rubber"], bevel=0.008))
    return o + detalle(c, M)

def detalle(c, M):
    """Detalle fino (sólo textura). Ubicaciones: el pasador central y el trasero (con anilla) y el seguro a la izquierda
    sobre la empuñadura son los del arma real (manual del M107, American Rifleman); la posición exacta de los tornillos y
    remaches menores es aproximada."""
    o = []
    INF, SUP, CUL, CAM = 0.036, 0.035, 0.025, 0.035   # media anchura: cajón inferior, superior, culata y camisa
    for s in (-1, 1):
        # pasadores de desarme y del grupo de disparo
        o += D.pasador(c, M, s, INF, 0.29, -0.028, anilla=s < 0)
        o += D.pasador(c, M, s, CUL, -0.318, -0.012, r=0.0058, anilla=s < 0)
        for y, z in ((0.022, -0.07), (-0.012, -0.052), (0.405, -0.05)):
            o += D.pasador(c, M, s, INF, y, z, r=0.0038)
        # remaches de la chapa: cajón superior (borde de abajo) e inferior (borde de arriba y de abajo)
        for y in (0.03, 0.09, 0.212, 0.262, 0.318, 0.372):
            o += D.remache(c, M, s, SUP, y, -0.017)
        for y in (0.055, 0.105, 0.215, 0.345, 0.38):
            o += D.remache(c, M, s, INF, y, -0.014)
        for y in (0.262, 0.335, 0.39, 0.425):
            o += D.remache(c, M, s, INF, y, -0.088)
        # camisa: tornillos del buje delantero y del asiento, y un nervio entre las ventanas y el borde
        for y in (0.446, 0.754):
            for z in (0.022, -0.022):
                o += D.tornillo(c, M, s, CAM, y, z, r=0.004)
        o += D.cordon(c, M, s, CAM, 0.462, 0.742, 0.024, 0.0018)
        o += D.cordon(c, M, s, CAM, 0.462, 0.742, -0.024, 0.0018)
        # culata y cantonera
        o += D.tornillo(c, M, s, CUL, -0.062, -0.04) + D.tornillo(c, M, s, CUL, -0.105, -0.085) + D.tornillo(c, M, s, CUL, -0.338, -0.135)
        o += D.tornillo(c, M, s, 0.028, -0.375, -0.012) + D.tornillo(c, M, s, 0.028, -0.375, -0.12)
        # bípode, pasadores del cargador, empuñadura y soporte del riel
        o += D.pasador(c, M, s, 0.025, 0.74, -0.05, r=0.0045)
        o += D.tornillo(c, M, s, 0.016, -0.004, -0.15, r=0.0048)
        for y in (0.025, 0.375):
            o += D.tornillo(c, M, s, 0.007, y, 0.042, r=0.0032)
        o += D.cordon(c, M, s, INF, 0.245, 0.43, -0.08)          # nervio prensado del cajón inferior
    # seguro (izquierda, sobre la empuñadura), número de serie propio y tope de la palanca de montar
    o += D.selector(c, M, -1, INF, -0.004, -0.02)
    o += D.serie(c, M, -1, INF, 0.335, -0.048, "BV-82A 041773")
    o += D.serie(c, M, -1, INF, 0.335, -0.065, ".50 BMG", alto=0.01)
    o += D.tornillo(c, M, 1, SUP, 0.05, 0.012, r=0.0036) + D.tornillo(c, M, 1, SUP, 0.372, 0.012, r=0.0036)
    cajon = bpy.data.objects.get("cajon")
    D.ranura(cajon, 1, SUP, 0.232, 0.36, 0.011)                    # guía de la palanca de montar (derecha)
    D.ranura(cajon, -1, SUP, 0.09, 0.2, 0.004, alto=0.004, hondo=0.0025)
    return o

BARRELS = [("m82_barrel_29_50", '29" (737 mm) · .50 BMG', 29.0, 0.026, 0.0195, False, False),
           ("m82_barrel_20_50", '20" (M82A1 CQ) · .50 BMG', 20.0, 0.026, 0.0205, False, False)]
MUZZLES = [("m82_muzzle_brake", "Freno de boca Barrett en flecha", 0.16, 0.032, 2, "flecha")]
MAGS = [("m82_mag_10", "Cargador M82 de 10", 10, 0.11, "steel")]

def build_all():
    return F.build_all(ID, "Barrett M82A1 / M107 (semiautomático de .50 BMG con camisa perforada)", P, BARRELS, MUZZLES, MAGS, extra)
