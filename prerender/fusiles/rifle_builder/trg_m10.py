"""Sako TRG M10 (Finlandia). Referencias (ver la ficha): Sako (TRG M10, «el sistema multicalibre»), IMFDB, Modern
Firearms y vendedores. Multicalibre: cambio de cañón y calibre en el campo sin herramientas especiales (.308 Win,
.300 Win Mag y .338 LM; cañones de 509, 656 o 689 mm), chasis de aluminio con riel continuo y guardamanos con ranuras,
culata plegable a cualquier lado totalmente regulable sin herramientas, cargadores de 10 (.308), 7 (.300 WM) o 5
(.338). 6,0–6,5 kg según configuración."""
import fam_chasis as F
from lib import box, cyl

ID = "sako_trg_m10"
NAME = "Sako TRG M10"
CATEGORY = 2
P = dict(act="redondo", act_len=0.25, act_r=0.0188, act_mat="steel", port_y=0.1, rail_y1=0.27, rail_z=0.031,
         ch_z=-0.064, ch_w=0.05, fore="tubo", fore_y0=0.275, fore_y1=0.63, fore_r=0.031, fore_zc=-0.006, fore_slots=7,
         fore_segs=10, grip="vertical", stock="solida", st_y1=-0.31, st_top=0.004, st_bot=-0.124, st_w=0.036,
         mag_y=0.162, mag_len=0.098, mag_w=0.03, knob_r=0.0125, guard_y=(0.092, 0.012), bolt_len=0.21)

def extra(c, M):
    o = [box("palanca_canon", (0.006, 0.05, 0.01), (0.03, 0.27, -0.03), c, M["alu"], bevel=0.0015)]
    o.append(cyl("eje_palanca", 0.005, 0.008, (0.03, 0.248, -0.03), c, M["steel"], axis="X", segs=12))
    return o

BARRELS = [("m10_barrel_27_338", '27" (689 mm) · .338 Lapua Magnum', 27.1, 0.017, 0.0126, False, True),
           ("m10_barrel_26_300", '26" (656 mm) · .300 Win Mag', 25.8, 0.0165, 0.012, False, True),
           ("m10_barrel_20_308", '20" (509 mm) · .308 Win', 20.0, 0.016, 0.012, False, True)]
MUZZLES = [("m10_muzzle_brake", "Freno de boca Sako M10", 0.082, 0.0155, 3, "lados")]
MAGS = [("m10_mag_5", "Cargador M10 de 5 (.338 LM)", 5, 0.052, "steel"),
        ("m10_mag_7", "Cargador M10 de 7 (.300 WM)", 7, 0.062, "steel"),
        ("m10_mag_10", "Cargador M10 de 10 (.308)", 10, 0.075, "steel")]

def build_all():
    return F.build_all(ID, "Sako TRG M10 (multicalibre, chasis de aluminio y culata plegable)", P, BARRELS, MUZZLES, MAGS, extra)
