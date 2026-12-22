"""Accuracy International AWM (Reino Unido). Referencias (ver la ficha): Wikipedia («Accuracy International AWM»), IMFDB
y la página del L115A3 del Ejército británico. La versión MAGNUM del AW: cajón de acero de lados planos con cerrojo de seis
tetones adelante y perilla grande, chasis de aluminio pegado y atornillado a la culata de polímero de dos mitades con
agujero para el pulgar (verde AI), carrillera y cantonera regulables con separadores, cañón de 686 mm (27") estriado con
freno de boca AI y cargador de 5 tiros de una hilera. ≈ 6,9 kg. Calibres .338 Lapua Magnum y .300 Win Mag."""
import fam_chasis as F
from lib import box, cyl, prism, tube

ID = "accuracy_international_awm"
NAME = "Accuracy International AWM"
CATEGORY = 2
P = dict(act="plano", act_len=0.25, act_r=0.0195, act_w=0.04, act_mat="steel", port_y=0.1, rail_y1=0.25, rail_z=0.031,
         ch_z=-0.064, ch_w=0.05, fore="losa", fore_y0=0.262, fore_y1=0.6, fore_top=0.004, fore_bot=-0.058,
         fore_w=0.058, fore_slots=0, fore_rail_top=False, fore_rail_abajo=False, grip="none",
         stock="pulgar", st_y0=0.0, st_y1=-0.31, st_top=0.004, st_bot=-0.122, st_w=0.044, st_hinge=False,
         mag_y=0.16, mag_len=0.1, mag_w=0.024, knob_r=0.0125, guard_y=(0.09, 0.012), bolt_len=0.21)

def extra(c, M):
    o = []
    for y in (0.34, 0.44, 0.54):                     # tornillos de las dos mitades de la culata
        for sx in (-1, 1):
            o.append(cyl("tornillo_culata", 0.004, 0.003, (sx * 0.03, y, -0.04), c, M["steel"], axis="X", segs=10))
    o.append(box("separadores", (0.044, 0.01, 0.11), (0, -0.316, -0.06), c, M["poly"], bevel=0.0015))
    o.append(box("anclaje_frente", (0.012, 0.014, 0.008), (0, 0.52, -0.062), c, M["steel"], bevel=0.001))
    return o

BARRELS = [("awm_barrel_27_338", '27" estriado · .338 Lapua Magnum', 27.0, 0.0168, 0.0125, True, True),
           ("awm_barrel_26_300", '26" estriado · .300 Win Mag', 26.0, 0.0165, 0.0118, True, True)]
MUZZLES = [("awm_muzzle_brake", "Freno de boca AI", 0.09, 0.0158, 2, "ai")]
MAGS = [("awm_mag_5", "Cargador AWM de 5 (.338 LM)", 5, 0.05, "steel")]

def build_all():
    return F.build_all(ID, "AI AWM (cajón magnum, chasis de aluminio y culata de pulgar de dos mitades)", P, BARRELS, MUZZLES, MAGS, extra)
