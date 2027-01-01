"""Lobaev DVL-10 «Saboteur» (Rusia). Referencias (ver la ficha): IMFDB, The Firearm Blog, folleto de Lobaev Arms. Fusil de cerrojo LIVIANO con
SILENCIADOR INTEGRAL: el cañón de 400 mm termina adentro del tubo. Culata esqueleto plegable, guardamanos angosto. 4,1 kg, 1070 mm."""
import detalles as D
import fam_chasis as F
import rpr
from lib import box, cyl, prism, lathe, join, tube

ID = "lobaev_dvl10"
NAME = "Lobaev DVL-10 Saboteur"
CATEGORY = 2
P = dict(act="plano", act_len=0.205, act_r=0.0185, act_w=0.04, act_mat="alu", port=(0.03, 0.066), port_y=0.086, rail_y0=-0.004, rail_y1=0.215, rail_z=0.029,
         ch_z=-0.054, ch_w=0.042, fore="tubo", fore_y0=0.212, fore_y1=0.47, fore_r=0.0275, fore_zc=-0.003, fore_segs=6, fore_slots=5, fore_rail_top=False, grip="ar",
         stock="esqueleto", st_y1=-0.275, st_top=0.0, st_bot=-0.112, st_w=0.026, mag_y=0.138, mag_len=0.084, mag_w=0.027, knob_r=0.0115, bolt_len=0.16,
         guard_y=(0.08, 0.004), chamber=0.18)

def extra(c, M):
    o = []
    for s in (-1, 1):
        o.append(prism("rebaje", [(0.02, 0.006), (0.06, 0.006), (0.054, -0.006), (0.02, -0.006)], 0.002, c, M["steel"], x=s * 0.0202, bevel=0.0006))
        o += D.tornillo(c, M, s, 0.0212, 0.19, -0.03, r=0.0045) + D.tornillo(c, M, s, 0.0212, 0.0, -0.03, r=0.0045)
        o += D.cordon(c, M, s, 0.0132, -0.25, -0.12, -0.012)
    o += D.selector(c, M, -1, 0.0212, 0.02, -0.026) + D.serie(c, M, -1, 0.0202, 0.12, 0.004, "BV-10S 0311")
    return o

BARRELS = [("dvl_barrel_16_308", '400 mm flotante · .308 Win', 15.7, 0.0155, 0.0128, False, False)]
MAGS = [("dvl_mag_5", "Cargador DVL de 5", 5, 0.045, "steel"), ("dvl_mag_10", "Cargador DVL de 10", 10, 0.076, "steel")]

def optics(M):
    c = rpr.coll("dvl_supresor")                       # integral: arranca 11 cm detrás de la boca y la tapa
    s = lathe("supresor", [(-0.104, 0.0195), (-0.1, 0.0228), (0.172, 0.0228), (0.18, 0.02), (0.182, 0.01), (0.182, 0.0)], c, M["steel"], segs=24, angle=25)
    an = [lathe("fino_aro", [(y, 0.0234), (y + 0.004, 0.0234)], c, M["steel"], segs=24) for y in (-0.085, -0.075, 0.15, 0.16)]
    rpr.part("dvl_supresor", "muzzle", "Silenciador integral", [join([s] + an, "dvl_supresor")], frame="local", length=0.182, suppressed=True)

def build_all():
    return F.build_all(ID, "Lobaev DVL-10 Saboteur (liviano con silenciador integral)", P, BARRELS, [], MAGS, extra, optics)
