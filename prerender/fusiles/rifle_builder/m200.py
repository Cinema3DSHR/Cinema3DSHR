"""CheyTac M200 Intervention (EE. UU.). Referencias (ver la ficha): Wikipedia («CheyTac Intervention»), IMFDB y Modern
Firearms. Cañón libre de 29" (737 mm) en .408 CheyTac dentro de un guardamanos tubular largo, freno de boca McArthur
PGRS-1, culata retráctil (56" abierta, 46,75" cerrada), cargador desmontable de 7 (o 5), riel alto para la mira y el
equipo de cálculo balístico. 14 kg (31 lb) sin mira."""
import fam_chasis as F
from lib import box, cyl, tube, lathe, prism

ID = "cheytac_m200_intervention"
NAME = "CheyTac M200 Intervention"
CATEGORY = 2
P = dict(act="redondo", act_len=0.3, act_r=0.0225, port_y=0.12, port=(0.03, 0.09), rail_y0=-0.01, rail_y1=0.74, rail_z=0.044,
         ch_z=-0.07, ch_w=0.056, ch_top=0.0, fore="tubo", fore_y0=0.31, fore_y1=0.74, fore_r=0.04, fore_zc=-0.002,
         fore_slots=7, fore_segs=12, fore_rail_top=False, fore_rails_lado=True, grip="vertical", stock="tubo", st_y0=-0.04,
         st_y1=-0.33, st_top=0.012, st_bot=-0.12, st_w=0.04, st_tube_r=0.018, st_cheek=True, mag_y=0.19, mag_len=0.12,
         mag_w=0.034, knob_r=0.014, bolt_len=0.26, guard_y=(0.105, 0.012),
         handle=((0.01, 0.036, 0.004), (0.04, 0.034, -0.007), (0.056, 0.03, -0.024)))

def extra(c, M):
    o = []
    for y in (0.02, 0.29):                               # pilares altos del riel (el riel va por encima del guardamanos)
        o.append(box("pilar_riel", (0.02, 0.03, 0.022), (0, y, 0.032), c, M["alu"], bevel=0.002))
    for y in (0.4, 0.55, 0.7):
        o.append(box("puente_riel", (0.022, 0.03, 0.006), (0, y, 0.039), c, M["alu"], bevel=0.0015))
    o.append(box("cabezal_bipode", (0.05, 0.03, 0.02), (0, 0.73, -0.05), c, M["alu"], bevel=0.003))
    return o

BARRELS = [("m200_barrel_29_408", '29" estriado · .408 CheyTac', 29.0, 0.02, 0.0145, True, True)]
MUZZLES = [("m200_muzzle_pgrs", "Freno McArthur PGRS-1", 0.11, 0.019, 3, "lados")]
MAGS = [("m200_mag_7", "Cargador M200 de 7", 7, 0.075, "steel"), ("m200_mag_5", "Cargador M200 de 5", 5, 0.058, "steel")]

def build_all():
    return F.build_all(ID, "CheyTac M200 (cajón .408, guardamanos tubular y culata retráctil)", P, BARRELS, MUZZLES, MAGS, extra)
