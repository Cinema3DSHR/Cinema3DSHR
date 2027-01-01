"""FN Ballista (Bélgica / EE. UU., 2012). Referencias (ver la ficha): FN America, Wikipedia e IMFDB. Cajón MONOLÍTICO de aluminio extruido de
la cola a la punta con riel corrido, empuñadura tipo AR, culata plegable a la izquierda regulable en todo y cañón cambiable
(.338 LM / .300 WM / .308). 26", 6,85 kg, 1289 mm (991 plegado)."""
import detalles as D
import fam_chasis as F
from lib import box, cyl, prism

ID = "fn_ballista"
NAME = "FN Ballista"
CATEGORY = 3
P = dict(act="plano", act_len=0.25, act_r=0.021, act_w=0.049, act_mat="cerakote", port=(0.036, 0.082), port_y=0.1, rail_y0=-0.01, rail_y1=0.6, rail_z=0.0315, rail_mat="cerakote",
         ch_z=-0.062, ch_w=0.053, ch_mat="cerakote", ch_top=-0.012, fore="losa", fore_y0=0.252, fore_y1=0.6, fore_top=0.0285, fore_bot=-0.046, fore_w=0.05,
         fore_mat="cerakote", fore_slots=6, fore_rail_top=False, fore_rails_lado=True, grip="ar", stock="solida", st_y1=-0.325, st_top=0.004, st_bot=-0.118,
         st_w=0.036, st_mat="poly", cheek_mat="poly", mag_y=0.165, mag_len=0.1, mag_w=0.031, knob_r=0.012, guard_y=(0.094, 0.012), bolt_len=0.2, chamber=0.215)

def extra(c, M):
    o = []
    for s in (-1, 1):
        o.append(prism("faldon", [(0.262, 0.016), (0.59, 0.016), (0.575, 0.004), (0.275, 0.004)], 0.0035, c, M["cerakote"], x=s * 0.0265, bevel=0.001))
        for y in (0.275, 0.305):
            o += D.tornillo(c, M, s, 0.0266, y, -0.034, r=0.005)
        o += D.pasador(c, M, s, 0.0266, 0.006, -0.044, r=0.005) + D.cordon(c, M, s, 0.018, -0.29, -0.12, -0.03) + D.cordon(c, M, s, 0.018, -0.29, -0.16, -0.07)
    o.append(box("tope_mano", (0.032, 0.016, 0.022), (0, 0.44, -0.056), c, M["poly"], bevel=0.004))
    o += D.selector(c, M, -1, 0.0266, 0.02, -0.03) + D.serie(c, M, -1, 0.025, 0.14, 0.004, "BV-BL 04438")
    return o

BARRELS = [("ballista_barrel_26_338", '26" estriado (1:9) · .338 Lapua Magnum', 26.0, 0.0175, 0.013, True, True),
           ("ballista_barrel_26_300", '26" estriado · .300 Win Mag', 26.0, 0.017, 0.0126, True, True),
           ("ballista_barrel_24_308", '24" estriado · .308 Win', 24.0, 0.0165, 0.0122, True, True)]
MUZZLES = [("ballista_muzzle_brake", "Freno de boca Ballista", 0.075, 0.0165, 3, "lados")]
MAGS = [("ballista_mag_8", "Cargador Ballista de 8", 8, 0.07, "poly"), ("ballista_mag_15", "Cargador Ballista de 15 (.308)", 15, 0.11, "poly")]

def build_all():
    return F.build_all(ID, "FN Ballista (cajón monolítico de aluminio y culata plegable)", P, BARRELS, MUZZLES, MAGS, extra)
