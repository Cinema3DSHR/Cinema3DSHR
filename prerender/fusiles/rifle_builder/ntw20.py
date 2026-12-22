"""Denel NTW-20 (Sudáfrica, Mechem/Denel, 1990s). Referencias (ver la ficha): Wikipedia («Denel NTW-20»), IMFDB y Army
Recognition. Fusil ANTIMATERIAL de cerrojo de 20 mm: el cajón va montado en una CUNA con amortiguador hidráulico de doble
efecto, el cargador de 3 entra por el COSTADO IZQUIERDO (horizontal), cañón de 1000 mm (1220 mm en 14,5×114) con un freno
enorme de muchas cámaras, manija de transporte, empuñadura de pistola, culata con cantonera gruesa, monópode y bípode.
26–31,5 kg según la fuente, 1795 mm (20 mm). Para cambiar de calibre se cambian cerrojo, cañón, miras y cargador."""
import fam_chasis as F
import rpr
from mathutils import Vector
from cal50 import P50
from lib import box, cyl, tube, lathe, prism, join

ID = "denel_ntw_20"
NAME = "Denel NTW-20"
CATEGORY = 4
P = P50(act="redondo", act_len=0.44, act_r=0.036, act_w=0.08, port_y=0.2, rail_y0=0.0, rail_y1=0.42, rail_z=0.055, ch_z=-0.1, ch_w=0.08,
        fore="tubo", fore_y0=0.45, fore_y1=0.78, fore_r=0.046, fore_zc=-0.012, fore_slots=0, fore_rail_top=False, fore_rail_abajo=False,
        grip="ar", grip_y=0.07, stock="solida", st_y0=-0.02, st_y1=-0.46, st_top=0.03, st_bot=-0.17, st_w=0.06, st_hinge=False, st_cheek=True,
        well=False, mag_y=0.22, knob_r=0.02, bolt_len=0.36, chamber=0.42, guard_y=(0.08, 0.0))

def extra(c, M):
    o = []
    for sx in (-1, 1):   # amortiguadores hidráulicos de la cuna
        o.append(lathe("amortiguador", [(0.05, 0.016), (0.4, 0.016)], c, M["steel"], segs=14, loc=(sx * 0.05, 0, -0.04)))
    o.append(box("cuna", (0.12, 0.5, 0.03), (0, 0.22, -0.075), c, M["steel"], bevel=0.005))
    o.append(tube("manija_transporte", [(0, 0.3, 0.06), (0, 0.32, 0.12), (0, 0.52, 0.12), (0, 0.54, 0.06)], 0.011, c, M["steel"], segs=10))
    o.append(box("boca_cargador", (0.05, 0.12, 0.06), (-0.065, 0.22, 0.0), c, M["steel"], bevel=0.004))
    o.append(cyl("monopode", 0.01, 0.08, (0, -0.38, -0.21), c, M["steel"], axis="Z", segs=12))
    o.append(box("bipode_base", (0.06, 0.05, 0.04), (0, 0.76, -0.07), c, M["steel"], bevel=0.004))
    return o

BARRELS = [("ntw20_barrel_1000_20x82", "1000 mm · 20×82", 39.4, 0.034, 0.026, False, False),
           ("ntw20_barrel_1220_145", "1220 mm (NTW-14.5) · 14,5×114", 48.0, 0.032, 0.022, False, False)]
MUZZLES = [("ntw20_muzzle_brake", "Freno de boca de muchas cámaras", 0.22, 0.042, 4, "lados")]
MAGS = []

def optics(M):
    # cargador de 3 que entra horizontal por el costado izquierdo
    c = rpr.coll("ntw20_mag_3")
    p = [box("cargador", (0.16, 0.12, 0.05), (-0.16, 0.22, 0.0), c, M["steel"], bevel=0.003)]
    for k in range(3):
        p.append(box("nervio", (0.15, 0.004, 0.054), (-0.16, 0.18 + k * 0.04, 0.0), c, M["steel"], bevel=0.001))
    p.append(box("base_cargador", (0.012, 0.126, 0.056), (-0.245, 0.22, 0.0), c, M["poly"], bevel=0.003))
    rpr.part("ntw20_mag_3", "mag", "Cargador lateral de 3", [join(p, "ntw20_mag_3")], rounds=3)
    rpr.MARK["MagPos"] = Vector((-0.16, 0.22, 0.0))
    rpr.MARK["MagWell"] = Vector((-0.07, 0.22, 0.0))

def build_all():
    return F.build_all(ID, "Denel NTW-20 (antimaterial de 20 mm con cuna amortiguada y cargador lateral)", P, BARRELS, MUZZLES, MAGS, extra, optics)
