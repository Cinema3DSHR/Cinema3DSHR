"""Remington MSR (EE. UU., 2009). Referencias (ver la ficha): Wikipedia, Athlon Outdoors e IMFDB. «Modular Sniper Rifle»: acción de TITANIO con
extensión de cañón (se cambia el calibre en minutos), guardamanos tubular largo con agujeros y rieles donde uno quiera, culata
esqueleto plegable y regulable. 5,9 kg con cañón de 22", 1168 mm."""
import math
import detalles as D
import fam_chasis as F
from lib import box, cyl, prism, cutters, cut, lathe

ID = "remington_msr"
NAME = "Remington MSR"
CATEGORY = 3
P = dict(act="redondo", act_len=0.248, act_r=0.0208, act_mat="steel_bright", port=(0.036, 0.082), port_y=0.1, rail_y0=-0.006, rail_y1=0.255, rail_z=0.0335,
         ch_z=-0.06, ch_w=0.05, ch_mat="cerakote", ch_top=-0.006, fore="tubo", fore_y0=0.258, fore_y1=0.68, fore_r=0.0315, fore_zc=-0.002, fore_segs=10,
         fore_mat="cerakote", fore_slots=8, fore_rail_top=True, grip="ar", stock="esqueleto", st_y1=-0.32, st_top=0.004, st_bot=-0.122, st_w=0.034, st_mat="cerakote",
         cheek_mat="poly", mag_y=0.162, mag_len=0.1, mag_w=0.031, knob_r=0.0125, guard_y=(0.09, 0.01), bolt_len=0.2, chamber=0.17)

def extra(c, M):
    o = [lathe("tuerca_canon", [(0.248, 0.027), (0.262, 0.027)], c, M["steel"], segs=12, loc=(0, 0, -0.001))]
    for s in (-1, 1):
        for y in (0.29, 0.33):
            o += D.tornillo(c, M, s, 0.0302, y, -0.002, r=0.0042)
        o += D.pasador(c, M, s, 0.0252, 0.23, -0.034, r=0.005) + D.pasador(c, M, s, 0.0252, 0.0, -0.034, r=0.005)
    o.append(box("tope_mano", (0.03, 0.018, 0.02), (0, 0.5, -0.044), c, M["poly"], bevel=0.004))
    o += D.selector(c, M, -1, 0.0252, 0.018, -0.03) + D.serie(c, M, -1, 0.0252, 0.14, -0.02, "BV-M21 1106")
    return o

BARRELS = [("msr_barrel_27_338", '27" (1:9,5) · .338 Lapua Magnum', 27.0, 0.0178, 0.0132, False, True),
           ("msr_barrel_24_300", '24" · .300 Win Mag', 24.0, 0.0172, 0.0128, False, True),
           ("msr_barrel_22_308", '22" · .308 Win', 22.0, 0.0168, 0.0126, False, True)]
MUZZLES = [("msr_muzzle_brake", "Freno de boca MSR (rosca rápida)", 0.07, 0.0168, 3, "lados")]
MAGS = [("msr_mag_10", "Cargador MSR de 10", 10, 0.088, "steel"), ("msr_mag_5", "Cargador MSR de 5", 5, 0.05, "steel")]

def build_all():
    return F.build_all(ID, "Remington MSR (acción de titanio y calibre cambiable)", P, BARRELS, MUZZLES, MAGS, extra)
