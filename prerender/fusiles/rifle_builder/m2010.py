"""M2010 ESR (Ejército de EE. UU.). Referencias (ver la ficha): Wikipedia («M2010 Enhanced Sniper Rifle»), PEO Soldier
(Bugler, 2011) y American Special Ops. El M24 reconvertido por Remington: acción 700 larga en un chasis de aluminio con
culata plegable regulable y rieles, .300 Win Mag, cañón de 24" con freno/base de supresor, cargador de 5, mira Leupold
Mark 4 6,5–20×50 ER/T y supresor AAC Titan-QD. 5,5 kg, 46,5"; se hicieron 2558."""
import fam_chasis as F
import miras
from lib import box, cyl

ID = "m2010_esr"
NAME = "M2010 ESR"
CATEGORY = 2
P = dict(act="redondo", act_len=0.25, act_r=0.0172, port_y=0.1, rail_y1=0.27, rail_z=0.0285, ch_z=-0.062, ch_w=0.048,
         fore="tubo", fore_y0=0.262, fore_y1=0.58, fore_r=0.03, fore_zc=-0.006, fore_slots=5, fore_segs=8, fore_rails_lado=True,
         grip="ar", stock="esqueleto", st_y1=-0.31, st_top=0.004, st_bot=-0.122, st_w=0.034, mag_y=0.16, mag_len=0.095,
         mag_w=0.026, knob_r=0.0092, knob_mat="steel", bolt_len=0.2, handle=((0.006, 0.031, 0.004), (0.03, 0.032, -0.006), (0.042, 0.031, -0.02)))

BARRELS = [("m2010_barrel_24_300", '24" · .300 Win Mag', 24.0, 0.0162, 0.0118, False, True)]
MUZZLES = [("m2010_muzzle_brake", "Freno / base de supresor AAC", 0.062, 0.0148, 2, "lados"),
           ("m2010_supp", "Supresor AAC Titan-QD (de serie)", 0.19, 0.022, "steel", "supresor")]
MAGS = [("m2010_mag_5", "Cargador M2010 de 5", 5, 0.052, "steel")]

def optics(M):
    miras.variable("m2010_scope_mk4", "Leupold Mark 4 6,5–20×50 ER/T (de fábrica)", [6.5, 20.0], 0.0152, 0.0285, 0.02, 0.37,
                   0.08, 0.047, anillos_sep=0.12)

def build_all():
    return F.build_all(ID, "M2010 ESR (acción 700 larga en chasis plegable)", P, BARRELS, MUZZLES, MAGS, None, optics)
