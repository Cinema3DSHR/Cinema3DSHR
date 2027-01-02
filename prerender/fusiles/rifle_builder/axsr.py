"""Accuracy International AXSR (Reino Unido, 2019). Referencias (ver la ficha): Accuracy International (páginas «AXSR
Sport» y «AXSR Mil» y la hoja de datos 2024). El sucesor del AXMC: cajón con cerrojo de seis tetones y cambio de calibre
por cabeza de cerrojo, chasis plegable con guardamanos de rieles, culata esqueleto regulable con monópode, cargador
de 10 y freno de boca B&T. En .338 Lapua Magnum: cañón de 27", 1265 mm (1050 plegado), 7,39 kg sin mira."""
import fam_chasis as F
from lib import box, cyl

ID = "accuracy_international_axsr"
NAME = "Accuracy International AXSR"
CATEGORY = 3
P = dict(act="plano", act_len=0.26, act_r=0.0198, act_w=0.043, act_mat="steel", port_y=0.1, rail_y1=0.28, rail_z=0.031,
         ch_z=-0.064, ch_w=0.052, fore="tubo", fore_y0=0.28, fore_y1=0.66, fore_r=0.032, fore_zc=-0.006, fore_slots=8,
         fore_rails_lado=True, grip="vertical", stock="esqueleto", st_y1=-0.33, st_top=0.004, st_bot=-0.126, st_w=0.037,
         st_monopod=True, mag_y=0.165, mag_len=0.1, mag_w=0.032, knob_r=0.013, guard_y=(0.094, 0.012), bolt_len=0.22)

def extra(c, M):
    o = [box("tapa_quickloc", (0.052, 0.022, 0.022), (0, 0.28, -0.03), c, M["alu"], bevel=0.003)]
    for sx in (-1, 1):
        o.append(cyl("tornillo_quickloc", 0.004, 0.003, (sx * 0.027, 0.28, -0.03), c, M["steel"], axis="X", segs=10))
    return o

BARRELS = [("axsr_barrel_27_338", '27" · .338 Lapua Magnum', 27.0, 0.0172, 0.013, False, True),
           ("axsr_barrel_26_300", '26" · .300 Win Mag', 26.0, 0.0166, 0.0122, False, True),
           ("axsr_barrel_24_308", '24" · .308 Win (cambio de cabeza de cerrojo)', 24.0, 0.016, 0.0118, False, True)]
MUZZLES = [("axsr_muzzle_brake", "Freno B&T", 0.085, 0.0158, 3, "lados")]
MAGS = [("axsr_mag_10", "Cargador AX de 10 (.338 LM)", 10, 0.085, "steel")]

def build_all():
    return F.build_all(ID, "AI AXSR (cajón multicalibre y chasis plegable)", P, BARRELS, MUZZLES, MAGS, extra)
