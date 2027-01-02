"""Zastava M76 (Yugoslavia / Serbia). Referencias (ver la ficha): Wikipedia («Zastava M76»), Small Arms Survey (ficha
M76), Modern Firearms y Athlon Outdoors: fusil de tirador SEMIAUTOMÁTICO del sistema Kalashnikov agrandado para el
7,92×57 Mauser, cañón de 550 mm con apagallamas, alza tipo AKM graduada de 100 a 1000 m, guardamanos y culata de madera
con empuñadura de pistola aparte, riel lateral para la mira, cargador de 10 y la mira de fábrica ZRAK ON-M76 de 4×.
≈ 4,2–4,6 kg, 1135 mm. Medidas aproximadas a partir de fotos. Marco igual que el RPR: eje del ánima z = 0, +Y hacia la
boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
import miras
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "zastava_m76"
NAME = "Zastava M76"
CATEGORY = 1
PARTS = rpr.PARTS
MARK = rpr.MARK
M = None
coll = rpr.coll
part = rpr.part

def receiver():
    c = coll(ID + "_base")
    o = []
    St = M["steel"]
    # cajón AK estampado: cuerpo, tapa con nervio, muñón delantero, alza de hoja y riel lateral izquierdo
    o.append(box("cajon", (0.03, 0.245, 0.04), (0, 0.122, -0.012), c, St, bevel=0.002))
    tapa = prism("tapa_cajon", [(0.005, 0.008), (0.235, 0.008), (0.235, 0.014), (0.03, 0.022), (0.005, 0.018)], 0.03, c, St, bevel=0.0015)
    o.append(tapa)
    o.append(box("nervio_tapa", (0.006, 0.18, 0.003), (0, 0.11, 0.0195), c, St, bevel=0.0006))
    o.append(box("munon", (0.032, 0.05, 0.036), (0, 0.262, -0.008), c, St, bevel=0.002))
    o.append(prism("alza_hoja", [(0.25, 0.01), (0.31, 0.012), (0.31, 0.02), (0.26, 0.022), (0.25, 0.018)], 0.016, c, St, bevel=0.0008))
    o.append(box("riel_lateral", (0.006, 0.14, 0.014), (-0.018, 0.12, -0.008), c, St, bevel=0.0008))
    # palanca selectora grande (lado derecho) y retén del cargador
    o.append(prism("selector", [(0.03, 0.006), (0.15, 0.002), (0.155, -0.006), (0.12, -0.01), (0.03, -0.004)], 0.003, c, St,
                   x=0.0165, bevel=0.0005))
    o.append(box("reten_cargador", (0.014, 0.01, 0.014), (0, 0.11, -0.036), c, St, bevel=0.0008))
    bolt = [box("portacerrojo", (0.008, 0.14, 0.014), (0.0165, 0.12, 0.0), c, M["steel_bright"], bevel=0.0012)]
    bolt.append(prism("manija_cerrojo", [(0.17, -0.005), (0.19, -0.005), (0.192, 0.006), (0.18, 0.01), (0.17, 0.006)], 0.018, c, St,
                      x=0.029, bevel=0.002))
    o.extend(bolt)

    # --- madera (zona «madera»): guardamanos superior e inferior, culata calada con carrillera
    W = M["wood"]
    o.append(lathe("guardamanos_sup", [(0.3, 0.012), (0.3, 0.016), (0.46, 0.016), (0.46, 0.012)], c, W, segs=16, loc=(0, 0, 0.022)))
    low = [(0.288, -0.008), (0.288, -0.032), (0.3, -0.04), (0.47, -0.034), (0.48, -0.026), (0.48, -0.006)]
    lo = prism("guardamanos_inf", low, 0.042, c, W, bevel=0.004, angle=25)
    cut(lo, cutters("c_nervio", c, (0.05, 0.006, 0.01), [(0, 0.33 + k * 0.03, -0.036) for k in range(5)]), "FAST")
    o.append(lo)
    # empuñadura de pistola de madera aparte y culata maciza con carrillera
    o.append(prism("empunadura", [(0.02, -0.03), (0.004, -0.118), (-0.03, -0.12), (-0.02, -0.07), (-0.008, -0.03)], 0.034, c, W,
                   bevel=0.005, angle=25))
    o.append(prism("culata", [(0.0, 0.006), (-0.05, 0.002), (-0.26, -0.004), (-0.26, -0.13), (-0.24, -0.132), (-0.04, -0.05), (0.0, -0.03)],
                   0.04, c, W, bevel=0.006, angle=25))
    o.append(prism("carrillera", [(-0.08, 0.002), (-0.22, -0.002), (-0.22, 0.016), (-0.1, 0.016)], 0.034, c, W, bevel=0.004, angle=25))
    o.append(prism("cantonera", [(-0.26, -0.004), (-0.27, -0.004), (-0.27, -0.132), (-0.26, -0.132)], 0.042, c, M["rubber"], bevel=0.002))
    o.append(tube("guardamonte", [(0, 0.08, -0.032), (0, 0.078, -0.05), (0, 0.06, -0.058), (0, 0.02, -0.056), (0, 0.006, -0.032)],
                  0.004, c, St))
    o.append(prism("cola_disparador", [(0.04, -0.031), (0.044, -0.031), (0.0455, -0.044), (0.041, -0.053), (0.037, -0.051), (0.04, -0.042)],
                   0.0062, c, M["steel_bright"], bevel=0.0005))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "Zastava M76 (cajón Kalashnikov agrandado y madera)", [base, bol])
    MARK["Grip"] = Vector((0, 0.0, -0.075))
    MARK["Support"] = Vector((0, 0.38, -0.03))
    MARK["Rail"] = Vector((0, 0.11, 0.022))
    MARK["MagPos"] = Vector((0, 0.15, -0.09))
    MARK["MagWell"] = Vector((0, 0.15, -0.032))
    MARK["Ejection"] = Vector((0.016, 0.15, 0.004))
    MARK["BipodMount"] = Vector((0, 0.44, -0.038))

def barrels():
    pid, name, L = "m76_barrel_550_8mm", "550 mm · 7,92×57 Mauser", 21.7
    c = coll(pid)
    y0 = 0.285
    y1 = y0 + L * IN
    St = M["steel"]
    ob = [lathe("canon", [(y0, 0.0125), (y0 + 0.06, 0.0115), (y0 + 0.2, 0.0095), (y1, 0.0088)], c, St, segs=20, angle=20)]
    ob.append(lathe("tubo_gases", [(0.29, 0.0075), (0.5, 0.0075)], c, St, segs=14, loc=(0, 0, 0.022)))
    ob.append(box("bloque_gases", (0.022, 0.03, 0.034), (0, 0.505, 0.008), c, St, bevel=0.0015))
    ob.append(box("base_guion", (0.016, 0.03, 0.012), (0, y1 - 0.025, 0.012), c, St, bevel=0.0012))
    ob.append(box("guion", (0.0025, 0.004, 0.012), (0, y1 - 0.025, 0.024), c, St, bevel=0.0004))
    fb = lathe("freno", [(y1, 0.0105), (y1 + 0.04, 0.0105), (y1 + 0.043, 0.009), (y1 + 0.043, 0.0)], c, St, segs=18)
    cut(fb, cutters("c_puertos", c, (0.004, 0.02, 0.03), [(math.cos(a) * 0.011, y1 + 0.022, math.sin(a) * 0.011) for a in (0.4, 1.2, 1.94, 2.74)]), "FAST")
    ob.append(fb)
    part(pid, "barrel", name, [join(ob, pid)], length_in=L, muzzle=[0.0, y1 + 0.043, 0.0])

def mags():
    c = coll("m76_mag_10")
    p = [prism("cargador", [(0.115, -0.03), (0.19, -0.03), (0.194, -0.1), (0.12, -0.102)], 0.026, c, M["steel"], bevel=0.0014)]
    for k in range(3):
        y = 0.13 + k * 0.02
        p.append(prism("refuerzo", [(y, -0.04), (y + 0.012, -0.04), (y + 0.016, -0.09), (y + 0.004, -0.092)], 0.0275, c, M["steel"], bevel=0.0008))
    p.append(prism("base_cargador", [(0.126, -0.1), (0.192, -0.097), (0.193, -0.105), (0.127, -0.108)], 0.029, c, M["steel"], bevel=0.0012))
    part("m76_mag_10", "mag", "Cargador M76 de 10", [join(p, "m76_mag_10")], rounds=10)

def optics():
    miras.pso1("m76_scope_onm76", name="ZRAK ON-M76 4× (de fábrica)", height=0.05)

def build_all():
    global M
    M = rpr.M = lib.std_mats()
    PARTS.clear()
    MARK.clear()
    receiver()
    barrels()
    mags()
    optics()
    rpr.internals()
    PARTS[ID + "_internals"] = PARTS.pop("rpr_internals")
    return PARTS, MARK
