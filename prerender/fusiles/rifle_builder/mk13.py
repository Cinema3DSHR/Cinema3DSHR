"""Mk 13 (Comando de Operaciones Especiales y Marines de EE. UU.). Referencias (ver la ficha): Wikipedia («Mk 13 rifle»),
Marine Corps Systems Command (Mk13 Mod 7, 2018–2019) y UPI. Acción Remington 700 LARGA en el chasis Accuracy
International AICS 2.0 (paneles de polímero, empuñadura vertical, culata plegable), .300 Win Mag, cañón de 26,5"
(673 mm), cargador de 5 y riel largo. 5,17 kg (dato general del Mk 13)."""
import fam_chasis as F
from lib import box, cyl, prism

ID = "mk_13"
NAME = "Mk 13"
CATEGORY = 2
P = dict(act="redondo", act_len=0.25, act_r=0.0172, port_y=0.1, rail_y1=0.27, rail_z=0.0275, ch_z=-0.062, ch_w=0.05,
         fore="losa", fore_y0=0.262, fore_y1=0.57, fore_top=0.004, fore_bot=-0.054, fore_w=0.056, fore_slots=0,
         fore_rail_top=False, fore_rail_abajo=False, fore_rails_lado=False, grip="vertical", stock="solida", st_hinge=True,
         st_y1=-0.31, st_top=0.002, st_bot=-0.122, st_w=0.042, mag_y=0.16, mag_len=0.095, mag_w=0.026, knob_r=0.0092,
         knob_mat="steel", bolt_len=0.2, handle=((0.006, 0.031, 0.004), (0.03, 0.032, -0.006), (0.042, 0.031, -0.02)))

def extra(c, M):
    o = []
    for y in (0.3, 0.4, 0.5):                      # tornillos de los paneles AICS
        for sx in (-1, 1):
            o.append(cyl("tornillo_panel", 0.0038, 0.003, (sx * 0.029, y, -0.026), c, M["steel"], axis="X", segs=10))
    o.append(box("canal_panel", (0.06, 0.29, 0.006), (0, 0.42, -0.0545), c, M["alu"], bevel=0.0015))
    return o

BARRELS = [("mk13_barrel_265_300", '26,5" pesado · .300 Win Mag', 26.5, 0.0162, 0.0118, False, True)]
MUZZLES = [("mk13_muzzle_brake", "Freno / base de supresor", 0.06, 0.0148, 2, "lados")]
MAGS = [("mk13_mag_5", "Cargador AICS de 5 (.300 WM)", 5, 0.052, "steel")]

def build_all():
    return F.build_all(ID, "Mk 13 (acción 700 larga en chasis AICS 2.0)", P, BARRELS, MUZZLES, MAGS, extra)
