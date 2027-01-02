"""Accuracy International AXMC (Reino Unido). Referencias (ver la ficha): hoja técnica AXMC de AI, IMFDB y Modern
Firearms. Multicalibre: cajón largo de acero con cerrojo de seis tetones, cañón cambiable QuickLoc en menos de un minuto
con la llave que viene en la carrillera, chasis de aluminio con riel continuo, guardamanos octogonal con ranuras
KeySlot, empuñadura AI, culata esqueleto plegable con carrillera y cantonera regulables, cargador de 10 en dos hileras.
Con cañón de 27" y freno táctico: 6,8 kg y 1250 mm (1040 plegado)."""
import fam_chasis as F
from lib import box, cyl

ID = "accuracy_international_axmc"
NAME = "Accuracy International AXMC"
CATEGORY = 2
P = dict(act="plano", act_len=0.255, act_r=0.0195, act_w=0.042, act_mat="steel", port_y=0.1, rail_y1=0.27, rail_z=0.031,
         ch_z=-0.064, ch_w=0.052, fore="tubo", fore_y0=0.275, fore_y1=0.64, fore_r=0.031, fore_zc=-0.006, fore_slots=7,
         fore_rails_lado=False, grip="vertical", stock="esqueleto", st_y1=-0.32, st_top=0.004, st_bot=-0.125, st_w=0.036,
         st_monopod=True, mag_y=0.162, mag_len=0.1, mag_w=0.032, knob_r=0.0125, guard_y=(0.092, 0.012), bolt_len=0.21)

def extra(c, M):
    o = [box("tapa_quickloc", (0.05, 0.02, 0.02), (0, 0.27, -0.03), c, M["alu"], bevel=0.003)]
    for sx in (-1, 1):
        o.append(cyl("tornillo_quickloc", 0.0038, 0.003, (sx * 0.026, 0.27, -0.03), c, M["steel"], axis="X", segs=10))
    return o

BARRELS = [("axmc_barrel_27_338", '27" · .338 Lapua Magnum', 27.0, 0.017, 0.0128, False, True),
           ("axmc_barrel_26_300", '26" · .300 Win Mag', 26.0, 0.0165, 0.012, False, True),
           ("axmc_barrel_24_308", '24" · .308 Win (cambio QuickLoc)', 24.0, 0.016, 0.0118, False, True)]
MUZZLES = [("axmc_muzzle_brake", "Freno táctico AI", 0.08, 0.0155, 3, "lados")]
MAGS = [("axmc_mag_10", "Cargador AX de 10 (.338 LM)", 10, 0.085, "steel")]

def build_all():
    return F.build_all(ID, "AI AXMC (cajón largo, chasis de aluminio y culata esqueleto plegable)", P, BARRELS, MUZZLES, MAGS, extra)
