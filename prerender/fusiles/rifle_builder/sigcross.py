"""SIG Sauer CROSS (EE. UU., 2020). Referencias (ver la ficha): SIG Sauer, American Rifleman, Shooting Illustrated. El de MONTAÑA: cerrojo de tres
tetones en un cajón de aluminio de una pieza, guardamanos M-LOK angosto, culata esqueleto plegable y liviana. 2,8 kg y 927 mm con 16"
en .308; 18" en 6,5 Creedmoor."""
import detalles as D
import fam_chasis as F
from lib import box, cyl, prism, tube

ID = "sig_cross"
NAME = "SIG Sauer CROSS"
CATEGORY = 1
P = dict(act="plano", act_len=0.2, act_r=0.0175, act_w=0.036, act_mat="alu", port=(0.028, 0.064), port_y=0.084, rail_y0=-0.004, rail_y1=0.44, rail_z=0.0275,
         ch_z=-0.05, ch_w=0.039, ch_mat="alu", fore="tubo", fore_y0=0.205, fore_y1=0.5, fore_r=0.0235, fore_zc=0.0, fore_segs=8, fore_mat="alu", fore_slots=6,
         fore_rail_top=False, fore_rail_abajo=False, grip="ar", stock="esqueleto", st_y1=-0.265, st_top=0.002, st_bot=-0.108, st_w=0.022, st_mat="alu", cheek_mat="poly",
         mag_y=0.132, mag_len=0.08, mag_w=0.026, knob_r=0.0105, bolt_len=0.15, guard_y=(0.078, 0.004), chamber=0.17)

def extra(c, M):
    o = [box("puente_riel", (0.014, 0.2, 0.006), (0, 0.33, 0.0235), c, M["alu"], bevel=0.001)]
    for s in (-1, 1):
        o += D.tornillo(c, M, s, 0.0196, 0.185, -0.03, r=0.0042) + D.pasador(c, M, s, 0.0196, 0.0, -0.03, r=0.0045)
        o += D.cordon(c, M, s, 0.0196, 0.02, 0.08, -0.018)
    o += D.selector(c, M, -1, 0.0196, 0.018, -0.03) + D.serie(c, M, -1, 0.0196, 0.13, 0.004, "BV-X6 20118")
    return o

BARRELS = [("cross_barrel_18_65", '18" (1:8) · 6,5 Creedmoor', 18.0, 0.0145, 0.0108, False, True),
           ("cross_barrel_16_308", '16" (1:10) · .308 Win', 16.0, 0.0145, 0.011, False, True)]
MUZZLES = []
MAGS = [("cross_mag_5", "Cargador CROSS de 5", 5, 0.045, "poly"), ("cross_mag_10", "Cargador CROSS de 10", 10, 0.075, "poly")]

def build_all():
    return F.build_all(ID, "SIG CROSS (liviano de montaña, plegable)", P, BARRELS, MUZZLES, MAGS, extra)
