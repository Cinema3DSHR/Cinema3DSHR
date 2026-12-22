"""PSL (Puşcă Semiautomată cu Lunetă, Rumania; Fabrica de Arme Cugir). Referencias (ver la ficha): Wikipedia («PSL
(rifle)»), Gun Digest («Cugir PSL 54: The Romanian Military's DMR»), Firearms News y Forgotten Weapons: fusil de
tirador semiautomático derivado del sistema Kalashnikov AGRANDADO para el 7,62×54R (cajón estampado con su tapa,
palanca selectora grande y manija del cerrojo a la derecha), cañón de 620 mm con freno de boca ranurado y guion, alza de
hoja sobre el muñón, tubo de gases con guardamanos superior de madera, guardamanos inferior con nervios, culata de madera
calada con carrillera, riel lateral izquierdo para la mira, cargador de chapa de 10 con el estampado de refuerzo y la mira
de fábrica LPS 4×6° TIP2 (IOR), de la familia de la PSO-1. 4,31 kg con mira, 1150 mm. Medidas aproximadas a partir de
fotos. Marco igual que el RPR: eje del ánima z = 0, +Y hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
import miras
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "psl"
NAME = "PSL"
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
    # culata calada: marco exterior con el hueco para el pulgar (se arma de partes para que el agujero sea real)
    o.append(prism("culata_lomo", [(0.0, 0.004), (-0.07, 0.004), (-0.26, 0.012), (-0.26, -0.016), (-0.08, -0.02), (0.0, -0.022)], 0.04, c, W,
                   bevel=0.005, angle=25))
    o.append(prism("carrillera", [(-0.1, 0.004), (-0.22, 0.012), (-0.22, 0.028), (-0.12, 0.024)], 0.036, c, W, bevel=0.004, angle=25))
    o.append(prism("empunadura", [(0.0, -0.022), (-0.012, -0.12), (-0.05, -0.124), (-0.045, -0.08), (-0.032, -0.022)], 0.036, c, W,
                   bevel=0.005, angle=25))
    o.append(prism("culata_base", [(-0.045, -0.1), (-0.05, -0.124), (-0.26, -0.13), (-0.26, -0.1), (-0.1, -0.098)], 0.04, c, W, bevel=0.005, angle=25))
    o.append(prism("culata_talon", [(-0.22, -0.016), (-0.26, -0.016), (-0.26, -0.1), (-0.22, -0.1)], 0.04, c, W, bevel=0.005, angle=25))
    o.append(prism("cantonera", [(-0.26, 0.012), (-0.27, 0.012), (-0.27, -0.13), (-0.26, -0.13)], 0.042, c, M["rubber"], bevel=0.002))
    o.append(tube("guardamonte", [(0, 0.08, -0.032), (0, 0.078, -0.05), (0, 0.06, -0.058), (0, 0.02, -0.056), (0, 0.006, -0.032)],
                  0.004, c, St))
    o.append(prism("cola_disparador", [(0.04, -0.031), (0.044, -0.031), (0.0455, -0.044), (0.041, -0.053), (0.037, -0.051), (0.04, -0.042)],
                   0.0062, c, M["steel_bright"], bevel=0.0005))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "PSL (cajón Kalashnikov agrandado y madera calada)", [base, bol])
    MARK["Grip"] = Vector((0, -0.025, -0.075))
    MARK["Support"] = Vector((0, 0.38, -0.03))
    MARK["Rail"] = Vector((0, 0.11, 0.022))
    MARK["MagPos"] = Vector((0, 0.15, -0.09))
    MARK["MagWell"] = Vector((0, 0.15, -0.032))
    MARK["Ejection"] = Vector((0.016, 0.15, 0.004))
    MARK["BipodMount"] = Vector((0, 0.44, -0.038))

def barrels():
    pid, name, L = "psl_barrel_620_54r", "620 mm · 7,62×54R", 24.4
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
    c = coll("psl_mag_10")
    p = [prism("cargador", [(0.118, -0.03), (0.182, -0.03), (0.19, -0.1), (0.128, -0.104)], 0.026, c, M["steel"], bevel=0.0014)]
    for k in range(3):
        y = 0.13 + k * 0.02
        p.append(prism("refuerzo", [(y, -0.04), (y + 0.012, -0.04), (y + 0.016, -0.09), (y + 0.004, -0.092)], 0.0275, c, M["steel"], bevel=0.0008))
    p.append(prism("base_cargador", [(0.126, -0.1), (0.192, -0.097), (0.193, -0.105), (0.127, -0.108)], 0.029, c, M["steel"], bevel=0.0012))
    part("psl_mag_10", "mag", "Cargador PSL de 10", [join(p, "psl_mag_10")], rounds=10)

def optics():
    miras.pso1("psl_scope_lps", name="LPS 4×6° TIP2 (de fábrica)", height=0.05)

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
