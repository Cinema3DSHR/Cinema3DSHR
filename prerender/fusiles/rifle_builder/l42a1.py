"""Lee-Enfield L42A1 (Reino Unido, en servicio hasta 1985). Referencias (ver la ficha): Wikipedia («L42A1»), American
Rifleman («The British L42A1 Sniper Rifle», «A Sniper Rifle To Remember»), el Australian War Memorial (C306232) y Modern
Firearms: el No. 4 (T) de la Segunda Guerra pasado a 7,62×51 NATO. Cajón Lee-Enfield con el cerrojo de tetones traseros y
manija con bola atrás, cañón PESADO de 699 mm (27,5") que sale libre de un guardamanos ACORTADO, guardamanos superior corto,
culata de dos piezas (culata trasera atornillada al cajón) con la carrillera de madera atornillada y cantonera de latón,
alza de diópter en el puente del cajón, guion con orejas en la boca, cargador recto de chapa para el 7,62 y el telescopio
No. 32 (3×) convertido —«L1A1» según la mayoría de las fuentes— en la montura de patas del costado izquierdo del cajón.
≈ 4,4–5,67 kg según la fuente, 1181 mm. Medidas aproximadas a partir de fotos. Marco igual que el RPR: eje del ánima z = 0,
+Y hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
import miras
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "lee_enfield_l42a1"
NAME = "Lee-Enfield L42A1"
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
    # cajón: cuerpo redondeado, puente trasero con el alza de diópter, ventana a la derecha
    act = lathe("cajon", [(0.0, 0.0165), (0.2, 0.0165)], c, St, segs=24, angle=30)
    cut(act, cutters("c_ventana", c, (0.03, 0.075, 0.016), [(0.016, 0.1, 0.006)]))
    o.append(act)
    o.append(box("puente", (0.032, 0.04, 0.012), (0, 0.02, 0.012), c, St, bevel=0.002))
    o.append(prism("alza_diopter", [(0.005, 0.018), (0.035, 0.018), (0.03, 0.036), (0.012, 0.036)], 0.012, c, St, bevel=0.0008))
    o.append(cyl("disco_alza", 0.005, 0.003, (0, 0.022, 0.033), c, St, axis="Y", segs=12))
    o.append(box("socket_culata", (0.036, 0.03, 0.05), (0, -0.012, -0.012), c, St, bevel=0.003))
    # patas de la montura del telescopio en el costado izquierdo del cajón
    for y in (0.03, 0.16):
        o.append(box("pata_montura", (0.008, 0.02, 0.016), (-0.019, y, 0.004), c, St, bevel=0.001))
    o.append(box("seguro", (0.004, 0.014, 0.008), (-0.018, -0.006, 0.008), c, St, bevel=0.0007))
    bolt = [lathe("cerrojo", [(0.012, 0.0085), (0.17, 0.0085)], c, M["steel_bright"], segs=16)]
    bolt.append(lathe("cabeza_cerrojo", [(0.0, 0.0105), (0.016, 0.0105), (0.02, 0.008)], c, St, segs=16))
    bolt.append(tube("manija_cerrojo", [(0.006, 0.006, 0.004), (0.026, 0.006, -0.002), (0.04, 0.006, -0.016)], 0.0042, c, St))
    bolt.append(lathe("perilla_cerrojo", [(-0.009, 0.0), (-0.0085, 0.006), (-0.003, 0.0092), (0.003, 0.0092), (0.0085, 0.006), (0.009, 0.0)],
                      c, St, segs=16, axis="X", loc=(0.044, 0.006, -0.02)))
    o.extend(bolt)

    # --- madera (zona «madera»): culata trasera, carrillera atornillada, guardamanos acortado y superior corto
    W = M["wood"]
    butt = [(-0.026, 0.004), (-0.05, -0.006), (-0.32, -0.02), (-0.32, -0.15), (-0.3, -0.155), (-0.1, -0.09), (-0.06, -0.07), (-0.026, -0.04)]
    o.append(prism("culata", butt, 0.042, c, W, bevel=0.006, angle=25))
    o.append(prism("carrillera", [(-0.09, -0.004), (-0.25, -0.016), (-0.25, 0.004), (-0.11, 0.012)], 0.036, c, W, bevel=0.004, angle=25))
    for y in (-0.12, -0.21):
        o.append(cyl("tornillo_carrillera", 0.003, 0.002, (0.0185, y, -0.002), c, St, axis="X", segs=8))
    o.append(prism("cantonera", [(-0.32, -0.018), (-0.327, -0.018), (-0.327, -0.152), (-0.32, -0.152)], 0.043, c, M["brass"], bevel=0.0015))
    fore = [(0.42, -0.006), (0.42, -0.03), (0.4, -0.038), (0.22, -0.044), (0.18, -0.05), (0.02, -0.05), (0.0, -0.04), (0.0, -0.016),
            (0.2, -0.012), (0.2, -0.006)]
    o.append(prism("guardamanos", fore, 0.042, c, W, bevel=0.005, angle=25))
    o.append(prism("guardamanos_superior", [(0.205, 0.004), (0.205, 0.016), (0.22, 0.02), (0.33, 0.018), (0.34, 0.012), (0.34, 0.004)],
                   0.036, c, W, bevel=0.004, angle=25))
    o.append(box("abrazadera", (0.045, 0.014, 0.05), (0, 0.33, -0.012), c, St, bevel=0.0015))
    o.append(tube("guardamonte", [(0, 0.09, -0.05), (0, 0.088, -0.068), (0, 0.07, -0.076), (0, 0.03, -0.075), (0, 0.016, -0.05)],
                  0.0044, c, St))
    o.append(prism("cola_disparador", [(0.052, -0.049), (0.056, -0.049), (0.0575, -0.062), (0.053, -0.071), (0.049, -0.069), (0.052, -0.06)],
                   0.0062, c, M["steel_bright"], bevel=0.0005))
    for y, z in ((0.39, -0.04), (-0.23, -0.13)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, St, axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)],
                      0.0016, c, St, segs=6))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "L42A1 (cajón Lee-Enfield No. 4 y madera acortada)", [base, bol])
    MARK["Grip"] = Vector((0, -0.05, -0.075))
    MARK["Support"] = Vector((0, 0.3, -0.045))
    MARK["Rail"] = Vector((0, 0.095, 0.0175))
    MARK["MagPos"] = Vector((0, 0.13, -0.085))
    MARK["MagWell"] = Vector((0, 0.13, -0.05))
    MARK["Ejection"] = Vector((0.016, 0.1, 0.006))
    MARK["BipodMount"] = Vector((0, 0.39, -0.044))

def barrels():
    pid, name, L = "l42_barrel_275_308", '27,5" pesado · 7,62×51 NATO', 27.5
    c = coll(pid)
    y0 = 0.2
    y1 = y0 + L * IN
    St = M["steel"]
    ob = [lathe("canon", [(y0, 0.0155), (y0 + 0.1, 0.0145), (y0 + 0.3, 0.0125), (y1, 0.0108)], c, St, segs=22, angle=20)]
    ob.append(box("base_guion", (0.014, 0.024, 0.008), (0, y1 - 0.018, 0.012), c, St, bevel=0.001))
    ob.append(box("guion", (0.0025, 0.005, 0.012), (0, y1 - 0.016, 0.022), c, St, bevel=0.0004))
    for sx in (-1, 1):
        ob.append(box("oreja_guion", (0.003, 0.016, 0.016), (sx * 0.0085, y1 - 0.018, 0.022), c, St, bevel=0.0006))
    part(pid, "barrel", name, [join(ob, pid)], length_in=L, muzzle=[0.0, y1, 0.0])

def mags():
    c = coll("l42_mag_10")
    p = [box("cargador", (0.024, 0.07, 0.05), (0, 0.13, -0.075), c, M["steel"], bevel=0.0013)]
    p.append(box("base_cargador", (0.026, 0.072, 0.005), (0, 0.13, -0.101), c, M["steel"], bevel=0.0012))
    part("l42_mag_10", "mag", "Cargador L42A1 de 10", [join(p, "l42_mag_10")], rounds=10)

def optics():
    # Telescopio No. 32 / L1A1 3×: tubo largo y fino, tambores de elevación (arriba) y deriva (derecha), montura que
    # baja por la izquierda hasta las patas del cajón
    def montura(c, rear, front, h):
        ob = []
        for y in (-0.065, 0.065):
            ob.append(box("pie_montura_tel", (0.01, 0.022, h + 0.006), (-0.024, y, (h - 0.034) / 2), c, M["steel"], bevel=0.001))
            ob.append(box("brazo_montura_tel", (0.026, 0.022, 0.008), (-0.012, y, h - 0.014), c, M["steel"], bevel=0.001))
        ob.append(cyl("tornillo_montura_tel", 0.005, 0.008, (-0.03, 0.065, -0.012), c, M["steel"], axis="X", segs=12))
        return ob
    miras.fija("l42_scope_l1a1", "Telescopio L1A1 / No. 32 3× (de fábrica)", [3.0, 3.0], 0.0118, 0.0155, 0.018, 0.28, 0.03, 0.044,
               torreta="baja", montura="garras", anillos_sep=0.13, extra=montura)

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
