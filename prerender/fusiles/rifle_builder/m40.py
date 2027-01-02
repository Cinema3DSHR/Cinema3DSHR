"""M40A3 (Cuerpo de Marines de EE. UU.). Referencias (ver la ficha): Wikipedia («M40 rifle»), Sniper Central (M40A3),
American Rifleman («Long-Range Warriors: The USMC M40 Rifles») y American Special Ops: acción Remington 700 CORTA,
cañón pesado Schneider de match (24" o 25" según la fuente; se usa 25"), culata de fibra de vidrio McMillan A4 con
carrillera regulable y separadores en la culata para el largo de tiro, guardamonte/tapa de cargador interno de 5, riel
de una pieza y la mira fija Unertl MST-100 de 10 aumentos (reemplazada después por la SSDS, una Schmidt & Bender
3–12×50 PM II). ≈ 7,5 kg (con mira), 1124 mm. Las medidas de las miras son aproximadas a partir de fotos.
Marco igual que el RPR: eje del ánima z = 0, +Y hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
import miras
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "m40"
NAME = "M40A3"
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
    # --- acción 700: cajón redondo con ventana, puente trasero, anillo frontal y tetón de retroceso
    act = lathe("cajon", [(0.0, 0.0172), (0.218, 0.0172)], c, St, segs=28, angle=30)
    cut(act, cutters("c_ventana", c, (0.03, 0.06, 0.017), [(0.018, 0.088, 0.006)]))
    o.append(act)
    o.append(box("teton_retroceso", (0.036, 0.006, 0.022), (0, 0.221, -0.012), c, St, bevel=0.0008))
    o.append(lathe("anillo_tope", [(0.218, 0.0182), (0.226, 0.0182)], c, St, segs=24))
    # riel de una pieza atornillado (con sus tornillos)
    o.append(box("base_mira", (0.016, 0.2, 0.008), (0, 0.105, 0.0205), c, St, bevel=0.0012))
    o.append(box("riel", (0.0212, 0.2, 0.0045), (0, 0.105, 0.0265), c, St, bevel=0.0006))
    for y in (0.02, 0.05, 0.16, 0.19):
        o.append(cyl("tornillo_base", 0.0021, 0.002, (0, y, 0.029), c, St, axis="Z", segs=10))
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0124), (-0.024, 0.0124), (-0.034, 0.0096), (-0.038, 0.0)], c, St, segs=20))
    o.append(box("seguro", (0.004, 0.012, 0.006), (0.0152, -0.006, 0.0105), c, St, bevel=0.0007))
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.0089), (0.168, 0.0089)], c, M["steel_bright"], segs=16))
    bolt.append(tube("manija_cerrojo", [(0.006, 0.031, 0.004), (0.03, 0.032, -0.006), (0.042, 0.031, -0.02)], 0.0042, c, St))
    bolt.append(lathe("perilla_cerrojo", [(-0.0095, 0.0), (-0.0085, 0.0055), (-0.003, 0.0088), (0.003, 0.0088), (0.0085, 0.0055), (0.0095, 0.0)],
                      c, St, segs=18, axis="Z", loc=(0.044, 0.031, -0.03)))
    o.extend(bolt)

    # --- culata McMillan A4 (fibra de vidrio; zona «culata»: el verde OD y el moteado los pone el acabado)
    S = M["stock"]
    o.append(prism("guardamanos", [(0.565, -0.006), (0.565, -0.045), (0.55, -0.054), (0.3, -0.062), (0.215, -0.064), (0.215, -0.004)],
                   0.058, c, S, bevel=0.005, angle=25))
    acc = prism("asiento_accion", [(0.222, 0.002), (0.222, -0.066), (0.03, -0.066), (0.0, -0.06), (-0.012, -0.04), (-0.012, 0.004)],
                0.054, c, S, bevel=0.005, angle=25)
    cut(acc, cutters("c_canal", c, (0.0352, 0.3, 0.03), [(0, 0.11, 0.012)]), "FAST")
    o.append(acc)
    o.append(prism("muneca", [(-0.004, 0.004), (-0.004, -0.052), (-0.02, -0.05), (-0.042, -0.03), (-0.058, -0.004), (-0.052, 0.008)],
                   0.046, c, S, bevel=0.006, angle=25))
    grip = [(-0.004, -0.052), (-0.01, -0.135), (-0.018, -0.15), (-0.056, -0.15), (-0.06, -0.135), (-0.052, -0.08),
            (-0.075, -0.05), (-0.04, -0.03)]
    o.append(prism("empunadura", grip, 0.04, c, S, bevel=0.007, angle=25))
    butt = [(-0.045, 0.006), (-0.115, -0.004), (-0.3, -0.002), (-0.3, -0.126), (-0.282, -0.13), (-0.16, -0.098),
            (-0.075, -0.068), (-0.055, -0.048)]
    o.append(prism("culata", butt, 0.044, c, S, bevel=0.007, angle=25))
    # carrillera regulable con separadores y sus dos tornillos de traba
    o.append(prism("carrillera", [(-0.115, 0.002), (-0.285, 0.004), (-0.285, 0.028), (-0.135, 0.025), (-0.118, 0.014)], 0.04, c, S,
                   bevel=0.005, angle=25))
    o.append(prism("separadores_carrillera", [(-0.125, -0.004), (-0.28, -0.002), (-0.28, 0.003), (-0.125, 0.002)], 0.036, c, M["poly"],
                   bevel=0.001))
    for y in (-0.16, -0.25):
        o.append(cyl("traba_carrillera", 0.0055, 0.006, (0.023, y, 0.012), c, St, axis="X", segs=12))
    o.append(prism("separadores", [(-0.3, 0.0), (-0.31, 0.0), (-0.31, -0.126), (-0.3, -0.126)], 0.042, c, M["poly"], bevel=0.0015))
    o.append(prism("cantonera", [(-0.31, 0.002), (-0.334, 0.0), (-0.336, -0.118), (-0.33, -0.13), (-0.31, -0.128)], 0.045, c,
                   M["rubber"], bevel=0.004, angle=25))
    # anclajes de correa: dos adelante (correa + bípode), uno atrás
    for y, z in ((0.47, -0.0585), (0.525, -0.0565), (-0.24, -0.118)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, St, axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)],
                      0.0016, c, St, segs=6))
    # fondo de acero: guardamonte con tapa abisagrada del cargador interno de 5 y botón de apertura
    o.append(prism("tapa_cargador", [(0.192, -0.06), (0.192, -0.066), (0.18, -0.07), (0.1, -0.07), (0.092, -0.066), (0.092, -0.06)],
                   0.024, c, St, bevel=0.0012))
    o.append(box("boton_tapa", (0.006, 0.004, 0.004), (0, 0.086, -0.067), c, M["steel_bright"], bevel=0.0006))
    o.append(tube("guardamonte", [(0, 0.088, -0.062), (0, 0.086, -0.078), (0, 0.07, -0.086), (0, 0.03, -0.085), (0, 0.018, -0.062)],
                  0.0044, c, St))
    o.append(prism("cola_disparador", [(0.056, -0.055), (0.06, -0.055), (0.0615, -0.068), (0.057, -0.078), (0.053, -0.076), (0.056, -0.066)],
                   0.0062, c, M["steel_bright"], bevel=0.0005))
    for y in (0.016, 0.2):
        o.append(cyl("tornillo_accion", 0.0042, 0.003, (0, y, -0.067), c, St, axis="Z", segs=10))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "M40A3 (acción 700 corta y culata McMillan A4)", [base, bol])
    MARK["Grip"] = Vector((0, -0.035, -0.1))
    MARK["Support"] = Vector((0, 0.42, -0.055))
    MARK["Rail"] = Vector((0, 0.105, 0.029))
    MARK["MagPos"] = Vector((0, 0.142, -0.065))
    MARK["MagWell"] = Vector((0, 0.142, -0.06))
    MARK["Ejection"] = Vector((0.018, 0.088, 0.004))
    MARK["BipodMount"] = Vector((0, 0.525, -0.072))

def barrels():
    # Schneider pesado de match, 25", sin rosca
    for pid, name, L in (("m40_barrel_25_308", '25" Schneider pesado · 7,62×51 NATO', 25),):
        c = coll(pid)
        r0, r1 = 0.0153, 0.0108
        y1 = 0.17 + L * IN
        ob = [lathe("canon", [(0.226, r0), (0.31, r0), (0.42, r0 * 0.9), (y1 - 0.003, r1), (y1, r1 * 0.86)], c, M["steel"], segs=24, angle=20)]
        part(pid, "barrel", name, [join(ob, pid)], length_in=L, muzzle=[0.0, y1, 0.0])

def optics():
    # Unertl MST-100 10× (la del M40A1 y el M40A3): tubo largo y fino, campana grande, tambor de elevación con escala para
    # la M118; anillos sobre el riel
    miras.fija("m40_scope_unertl", "Unertl MST-100 10× (de fábrica)", [10.0, 10.0], 0.0135, 0.025, 0.0195, 0.355, 0.075, 0.041,
               torreta="bdc", montura="anillos", anillos_sep=0.13)
    # SSDS: Schmidt & Bender 3–12×50 PM II LP modificada (la que la reemplazó en los Marines): tubo de 34 mm
    miras.fija("m40_scope_ssds", "SSDS · Schmidt & Bender 3–12×50 PM II", [3.0, 12.0], 0.017, 0.0305, 0.021, 0.36, 0.08, 0.046,
               torreta="tactica", montura="anillos", anillos_sep=0.12)

def build_all():
    global M
    M = rpr.M = lib.std_mats()
    PARTS.clear()
    MARK.clear()
    receiver()
    barrels()
    optics()
    rpr.internals()
    PARTS[ID + "_internals"] = PARTS.pop("rpr_internals")
    return PARTS, MARK
