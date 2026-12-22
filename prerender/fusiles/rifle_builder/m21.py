"""M21 Sniper Weapon System (Ejército de EE. UU., de la guerra de Vietnam en adelante). Referencias (ver la ficha):
Wikipedia («M21 Sniper Weapon System»), Sniper Central (M21 / XM21), el manual del Ejército (archive.org) y Firearms News:
un M14 National Match con mira. Semiautomático por toma de gases con cerrojo rotativo, cañón de 22" (560 mm), cajón M14
con el alza de diópter con capucha National Match, manija de la varilla de gas a la derecha, culata de MADERA de una
pieza con guardamanos superior, cilindro de gases y abrazadera delantera, apagallamas con el guion arriba, cargador de 20
y la mira ART II 3–9× (Adjustable Ranging Telescope) en una montura lateral que sale del costado izquierdo del cajón y
lo pone sobre el ánima.
≈ 5,27 kg, 1118 mm. Medidas aproximadas a partir de fotos. Marco igual que el RPR: eje del ánima z = 0, +Y hacia la boca,
cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
import miras
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "m21"
NAME = "M21"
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
    # cajón M14: cuerpo con la ventana arriba (se carga con peines por arriba), puente trasero y el alza de diópter
    act = box("cajon", (0.03, 0.215, 0.03), (0, 0.108, 0.0), c, St, bevel=0.003)
    cut(act, cutters("c_ventana", c, (0.02, 0.085, 0.03), [(0, 0.12, 0.012)]))
    o.append(act)
    o.append(box("puente_trasero", (0.03, 0.03, 0.01), (0, 0.035, 0.018), c, St, bevel=0.002))
    o.append(box("alza_base", (0.018, 0.016, 0.012), (0, 0.022, 0.028), c, St, bevel=0.0012))
    o.append(box("alza_capucha", (0.012, 0.01, 0.012), (0, 0.022, 0.04), c, St, bevel=0.0012))
    for sx in (-1, 1):
        o.append(cyl("perilla_alza", 0.005, 0.005, (sx * 0.013, 0.022, 0.028), c, St, axis="X", segs=12))
    # montura lateral del visor: placa en el costado izquierdo del cajón con su perilla de traba
    o.append(box("montura_lateral", (0.006, 0.1, 0.03), (-0.0185, 0.1, 0.006), c, St, bevel=0.0012))
    o.append(cyl("perilla_montura", 0.006, 0.008, (-0.025, 0.08, 0.0), c, St, axis="X", segs=12))
    bolt = [box("cerrojo", (0.016, 0.08, 0.016), (0, 0.13, 0.008), c, M["steel_bright"], bevel=0.002)]
    # manija de la varilla de gas (derecha), que corre hacia atrás con cada tiro
    bolt.append(box("varilla_gas", (0.006, 0.16, 0.008), (0.018, 0.25, -0.008), c, St, bevel=0.001))
    bolt.append(prism("manija_varilla", [(0.17, -0.004), (0.2, -0.004), (0.205, 0.006), (0.19, 0.012), (0.17, 0.006)], 0.012, c, St,
                      x=0.022, bevel=0.0015))
    o.extend(bolt)

    # --- culata de madera de una pieza (zona «madera»), guardamanos superior, guardamonte y cantonera de acero
    W = M["wood"]
    stock = [(0.53, -0.01), (0.53, -0.032), (0.5, -0.04), (0.24, -0.052), (0.2, -0.058), (0.04, -0.058), (-0.01, -0.05),
             (-0.035, -0.07), (-0.055, -0.098), (-0.08, -0.104), (-0.12, -0.104), (-0.3, -0.14), (-0.31, -0.135), (-0.31, -0.024), (-0.1, -0.008),
             (-0.04, -0.012), (-0.012, -0.014), (0.215, -0.014), (0.215, -0.01)]
    o.append(prism("culata", stock, 0.042, c, W, bevel=0.006, angle=25))
    o.append(prism("guardamanos_superior", [(0.235, 0.004), (0.235, 0.016), (0.25, 0.022), (0.5, 0.019), (0.52, 0.012), (0.52, 0.004)],
                   0.034, c, W, bevel=0.004, angle=25))
    o.append(prism("cantonera", [(-0.31, -0.022), (-0.318, -0.022), (-0.318, -0.138), (-0.31, -0.137)], 0.043, c, St, bevel=0.0015))
    o.append(tube("guardamonte", [(0, 0.07, -0.056), (0, 0.068, -0.078), (0, 0.05, -0.09), (0, 0.0, -0.088), (0, -0.012, -0.06)],
                  0.005, c, St))
    o.append(box("seguro", (0.006, 0.006, 0.01), (0, 0.068, -0.064), c, St, bevel=0.0008))
    o.append(prism("cola_disparador", [(0.028, -0.055), (0.032, -0.055), (0.0335, -0.068), (0.029, -0.078), (0.025, -0.076), (0.028, -0.066)],
                   0.0062, c, M["steel_bright"], bevel=0.0005))
    o.append(box("reten_cargador", (0.012, 0.008, 0.01), (0, 0.084, -0.06), c, St, bevel=0.0008))
    for y, z in ((0.47, -0.042), (-0.23, -0.12)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, St, axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)],
                      0.0016, c, St, segs=6))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "M21 (cajón M14 National Match y culata de madera)", [base, bol])
    MARK["Grip"] = Vector((0, -0.055, -0.085))
    MARK["Support"] = Vector((0, 0.36, -0.045))
    MARK["Rail"] = Vector((0, 0.1, 0.022))
    MARK["MagPos"] = Vector((0, 0.12, -0.1))
    MARK["MagWell"] = Vector((0, 0.12, -0.056))
    MARK["Ejection"] = Vector((0.015, 0.12, 0.016))
    MARK["BipodMount"] = Vector((0, 0.47, -0.046))

def barrels():
    # 22" con cilindro de gases debajo, abrazadera delantera y el apagallamas M14 con el guion arriba
    pid, name, L = "m21_barrel_22_308", '22" National Match · 7,62×51 NATO', 22
    c = coll(pid)
    y0 = 0.215
    y1 = y0 + L * IN
    St = M["steel"]
    ob = [lathe("canon", [(y0, 0.0135), (y0 + 0.08, 0.0125), (y0 + 0.2, 0.0105), (y1, 0.009)], c, St, segs=20, angle=20)]
    ob.append(lathe("cilindro_gases", [(0.5, 0.0085), (0.62, 0.0085)], c, St, segs=16, loc=(0, 0, -0.019)))
    ob.append(box("abrazadera_delantera", (0.03, 0.02, 0.036), (0, 0.53, -0.01), c, St, bevel=0.002))
    ob.append(lathe("tapon_gases", [(0.62, 0.007), (0.63, 0.007), (0.633, 0.004)], c, St, segs=12, loc=(0, 0, -0.019)))
    fh = lathe("apagallamas", [(y1 - 0.01, 0.011), (y1 + 0.05, 0.0115), (y1 + 0.056, 0.0095), (y1 + 0.056, 0.0)], c, St, segs=18)
    cut(fh, cutters("c_ranura", c, (0.004, 0.035, 0.03), [(math.cos(a) * 0.012, y1 + 0.03, math.sin(a) * 0.012) for a in (0.6, 2.54)], rot=("Y", 0.0)), "FAST")
    ob.append(fh)
    ob.append(box("guion", (0.0025, 0.006, 0.012), (0, y1 + 0.004, 0.0165), c, St, bevel=0.0004))
    ob.append(box("guion_orejas", (0.014, 0.008, 0.006), (0, y1 + 0.004, 0.0125), c, St, bevel=0.0006))
    part(pid, "barrel", name, [join(ob, pid)], length_in=L, muzzle=[0.0, y1 + 0.056, 0.0])

def mags():
    for pid, name, n, h in (("m21_mag_20", "Cargador M14 de 20", 20, 0.09), ("m21_mag_10", "Cargador de 10 (comercial)", 10, 0.05)):
        c = coll(pid)
        p = [prism("cargador", [(0.088, -0.056), (0.152, -0.056), (0.156 + h * 0.12, -0.056 - h), (0.09 + h * 0.12, -0.056 - h)], 0.024, c,
                   M["steel"], bevel=0.0014)]
        p.append(prism("base_cargador", [(0.088 + h * 0.12, -0.054 - h), (0.158 + h * 0.12, -0.054 - h), (0.158 + h * 0.12, -0.061 - h),
                                         (0.088 + h * 0.12, -0.061 - h)], 0.027, c, M["steel"], bevel=0.0012))
        part(pid, "mag", name, [join(p, pid)], rounds=n)

def optics():
    # ART II 3–9× sobre la montura lateral (el brazo sube por la izquierda y deja el visor sobre el ánima)
    def brazo(c, rear, front, h):
        # brazo que sube desde la placa del costado izquierdo del cajón y cruza por encima hasta los anillos
        return [box("brazo_art", (0.006, 0.07, h + 0.015), (-0.022, 0.0, (h - 0.035) / 2), c, M["steel"], bevel=0.0012),
                box("puente_art", (0.026, 0.07, 0.006), (-0.01, 0.0, h - 0.02), c, M["steel"], bevel=0.0012),
                cyl("leva_art", 0.007, 0.01, (-0.028, -0.025, h - 0.03), c, M["steel"], axis="X", segs=14)]
    miras.fija("m21_scope_art2", "ART II 3–9× (de fábrica)", [3.0, 9.0], 0.0127, 0.021, 0.019, 0.3, 0.06, 0.05,
               torreta="baja", montura="anillos", anillos_sep=0.09, extra=brazo)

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
