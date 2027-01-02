"""C14 Timberwolf MRSWS (Canadá, PGW Defence Technologies). Referencias (ver la ficha): Wikipedia («C14 Timberwolf»),
Sniper Central, Modern Firearms e IMFDB. Acción de cerrojo de acero inoxidable, cañón Krieger de 26" (660 mm) en .338 LM
(paso 1:10"), culata McMillan A5 de fibra de vidrio con carrillera regulable, cargador desmontable de 5 y freno de boca.
7,1 kg sin cargar. Reemplazó al C3A1 en las Fuerzas Canadienses."""
import fam_chasis as F
from lib import box, cyl

ID = "c14_timberwolf"
NAME = "C14 Timberwolf"
CATEGORY = 2
P = dict(act="redondo", act_len=0.25, act_r=0.0186, port_y=0.1, rail_y0=0.005, rail_y1=0.25, rail_z=0.0305, stock="mcmillan",
         fore_y1=0.6, st_y1=-0.31, mag_y=0.16, mag_len=0.098, mag_w=0.028, knob_r=0.0115, bolt_len=0.2)

BARRELS = [("c14_barrel_26_338", '26" Krieger · .338 Lapua Magnum', 26.0, 0.0168, 0.0124, False, True)]
MUZZLES = [("c14_muzzle_brake", "Freno de boca PGW", 0.08, 0.0155, 3, "lados")]
MAGS = [("c14_mag_5", "Cargador C14 de 5", 5, 0.055, "steel")]

def build_all():
    return F.build_all(ID, "C14 Timberwolf (acción inoxidable y culata McMillan A5)", P, BARRELS, MUZZLES, MAGS)
