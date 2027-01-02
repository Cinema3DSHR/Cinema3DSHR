"""FR-F2 (Francia, GIAT). Referencias (ver la ficha): Wikipedia («FR F2 sniper rifle»), American Rifleman («The French FR F2
Sniper Rifle»), Modern Firearms y Forgotten Weapons («SCROME J8»): acción derivada de la MAS 36 reforzada (cajón
rectangular, cerrojo con tetones traseros y manija atrás doblada hacia adelante), cañón de 600 mm en 7,62×51 cubierto en
buena parte por una CAMISA TÉRMICA de polímero negro, apagallamas en la boca, miras de hierro plegables, culata negra con
separadores y empuñadura de pistola, bípode propio en una abrazadera delante del cajón, cargador de 10 y la mira de
fábrica SCROME J8 8×40 fija con retícula telemétrica y caídas hasta 800 m. ≈ 5,1–5,75 kg, 1138–1200 mm según la fuente.
Medidas aproximadas a partir de fotos. Marco igual que el RPR: eje del ánima z = 0, +Y hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
import miras
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "fr_f2"
NAME = "FR-F2"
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
    # cajón rectangular MAS 36 con la ventana de expulsión y la cola de milano para la montura de la mira
    act = box("cajon", (0.032, 0.21, 0.036), (0, 0.105, -0.002), c, St, bevel=0.003)
    cut(act, cutters("c_ventana", c, (0.03, 0.065, 0.018), [(0.016, 0.1, 0.008)]))
    o.append(act)
    o.append(box("cola_milano", (0.018, 0.15, 0.006), (0, 0.11, 0.019), c, St, bevel=0.0008))
    o.append(box("alza_plegada", (0.012, 0.03, 0.005), (0, 0.205, 0.018), c, St, bevel=0.0008))
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.012), (-0.02, 0.012), (-0.03, 0.009), (-0.034, 0.0)], c, St, segs=18))
    o.append(box("seguro", (0.004, 0.012, 0.008), (0.0175, 0.012, -0.01), c, St, bevel=0.0007))
    bolt = [lathe("cerrojo", [(0.02, 0.0088), (0.18, 0.0088)], c, M["steel_bright"], segs=16)]
    # manija atrás, doblada hacia adelante y abajo (sello de la MAS 36)
    bolt.append(tube("manija_cerrojo", [(0.008, 0.004, 0.004), (0.026, 0.012, -0.004), (0.036, 0.03, -0.018)], 0.0042, c, St))
    bolt.append(lathe("perilla_cerrojo", [(-0.009, 0.0), (-0.008, 0.006), (-0.002, 0.0092), (0.004, 0.0092), (0.008, 0.006), (0.009, 0.0)],
                      c, M["poly"], segs=16, axis="Z", loc=(0.038, 0.032, -0.026)))
    o.extend(bolt)

    # --- culata negra: guardamanos corto, asiento, empuñadura de pistola, culata con carrillera fija y separadores
    S = M["stock"]
    o.append(prism("guardamanos", [(0.36, -0.016), (0.36, -0.046), (0.34, -0.054), (0.22, -0.06), (0.2, -0.02), (0.2, -0.016)],
                   0.05, c, S, bevel=0.005, angle=25))
    o.append(prism("asiento_accion", [(0.212, -0.016), (0.212, -0.062), (0.03, -0.062), (0.0, -0.056), (-0.012, -0.03), (-0.012, -0.016)],
                   0.05, c, S, bevel=0.005, angle=25))
    grip = [(-0.004, -0.05), (-0.016, -0.128), (-0.026, -0.142), (-0.062, -0.142), (-0.066, -0.12), (-0.058, -0.078),
            (-0.075, -0.048), (-0.04, -0.03), (-0.012, -0.03)]
    o.append(prism("empunadura", grip, 0.038, c, S, bevel=0.007, angle=25))
    butt = [(-0.012, -0.012), (-0.06, 0.006), (-0.28, 0.008), (-0.28, -0.122), (-0.262, -0.126), (-0.08, -0.07), (-0.05, -0.045), (-0.012, -0.03)]
    o.append(prism("culata", butt, 0.042, c, S, bevel=0.007, angle=25))
    for k in range(2):
        x0 = -0.28 - k * 0.01
        o.append(prism("separador", [(x0, 0.006), (x0 - 0.01, 0.006), (x0 - 0.01, -0.12), (x0, -0.12)], 0.041, c, M["poly"], bevel=0.0015))
    o.append(prism("cantonera", [(-0.3, 0.008), (-0.322, 0.006), (-0.324, -0.112), (-0.318, -0.124), (-0.3, -0.122)], 0.043, c,
                   M["rubber"], bevel=0.004, angle=25))
    for y, z in ((0.33, -0.05), (-0.22, -0.11)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, St, axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)],
                      0.0016, c, St, segs=6))
    pozo = box("pozo_cargador", (0.032, 0.078, 0.006), (0, 0.14, -0.064), c, St, bevel=0.001)
    cut(pozo, cutters("c_pozo", c, (0.025, 0.07, 0.04), [(0, 0.14, -0.064)]), "FAST")
    o.append(pozo)
    o.append(tube("guardamonte", [(0, 0.094, -0.06), (0, 0.092, -0.078), (0, 0.075, -0.088), (0, 0.03, -0.087), (0, 0.016, -0.06)],
                  0.0045, c, St))
    o.append(prism("cola_disparador", [(0.056, -0.055), (0.06, -0.055), (0.0615, -0.068), (0.057, -0.078), (0.053, -0.076), (0.056, -0.066)],
                   0.0062, c, M["steel_bright"], bevel=0.0005))
    # abrazadera del bípode delante del cajón (el bípode va como pieza propia)
    o.append(lathe("abrazadera_bipode", [(0.222, 0.0235), (0.25, 0.0235)], c, St, segs=20))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "FR-F2 (cajón MAS 36 reforzado y culata)", [base, bol])
    MARK["Grip"] = Vector((0, -0.035, -0.09))
    MARK["Support"] = Vector((0, 0.3, -0.05))
    MARK["Rail"] = Vector((0, 0.11, 0.022))
    MARK["MagPos"] = Vector((0, 0.14, -0.09))
    MARK["MagWell"] = Vector((0, 0.14, -0.062))
    MARK["Ejection"] = Vector((0.018, 0.1, 0.006))
    MARK["BipodMount"] = Vector((0, 0.236, -0.024))

def barrels():
    # 600 mm con la CAMISA TÉRMICA de polímero (con anillos de refuerzo), guion plegable y apagallamas
    pid, name, L = "frf2_barrel_600_308", "600 mm con camisa térmica · 7,62×51 NATO", 23.6
    c = coll(pid)
    y0 = 0.212
    y1 = y0 + L * IN
    ob = [lathe("canon", [(y0, 0.0145), (y0 + 0.06, 0.0145), (y0 + 0.12, 0.013), (y1, 0.0105)], c, M["steel"], segs=22, angle=20)]
    ys = y0 + 0.04
    ye = y1 - 0.09
    ob.append(lathe("camisa_termica", [(ys, 0.0205), (ys + 0.006, 0.0215), (ye - 0.006, 0.0215), (ye, 0.019)], c, M["poly"], segs=24))
    for k in range(5):
        yk = ys + 0.04 + k * (ye - ys - 0.08) / 4
        ob.append(lathe("anillo_camisa", [(yk, 0.0222), (yk + 0.006, 0.0222)], c, M["poly"], segs=24))
    ob.append(box("guion_plegado", (0.01, 0.026, 0.005), (0, ye + 0.02, 0.012), c, M["steel"], bevel=0.0008))
    fh = lathe("apagallamas", [(y1, 0.011), (y1 + 0.005, 0.0118), (y1 + 0.05, 0.0118), (y1 + 0.053, 0.0105), (y1 + 0.053, 0.0)], c, M["steel"], segs=20)
    for k in range(4):
        a_ = k * math.pi / 2 + math.pi / 4
        cut(fh, cutters("c_ranura", c, (0.004, 0.03, 0.03), [(math.cos(a_) * 0.012, y1 + 0.03, math.sin(a_) * 0.012)], rot=("Y", -a_)), "FAST")
    ob.append(fh)
    part(pid, "barrel", name, [join(ob, pid)], length_in=L, muzzle=[0.0, y1 + 0.053, 0.0])

def mags():
    c = coll("frf2_mag_10")
    p = [box("cargador", (0.024, 0.072, 0.05), (0, 0.14, -0.083), c, M["steel"], bevel=0.0013)]
    p.append(box("base_cargador", (0.027, 0.076, 0.006), (0, 0.14, -0.11), c, M["steel"], bevel=0.0015))
    part("frf2_mag_10", "mag", "Cargador FR-F2 de 10", [join(p, "frf2_mag_10")], rounds=10)

def bipod():
    """Bípode propio del FR-F2: horquilla en la abrazadera delante del cajón, patas que se pliegan hacia adelante."""
    c = coll("frf2_bipod")
    p = []
    y, z = 0.236, -0.024
    # horquilla por encima del guardamanos (abraza la camisa) y bajando por los costados de la culata
    p.append(box("horquilla", (0.068, 0.02, 0.01), (0, y, z + 0.004), c, M["steel"], bevel=0.0015))
    for s in (-1, 1):
        p.append(box("brazo_" + str(s), (0.006, 0.018, 0.05), (s * 0.031, y, z - 0.018), c, M["steel"], bevel=0.001))
        p.append(tube("pata_" + str(s), [(s * 0.033, y + 0.002, z - 0.04), (s * 0.07, y + 0.03, z - 0.2)], 0.0048, c, M["steel"]))
        p.append(lathe("pie_" + str(s), [(0.0, 0.006), (0.01, 0.006), (0.014, 0.0)], c, M["rubber"], segs=10, axis="Z", loc=(s * 0.071, y + 0.031, z - 0.212)))
    part("frf2_bipod", "bipod", "Bípode FR-F2", [join(p, "frf2_bipod")])

def optics():
    # SCROME J8 8×40: cuerpo robusto pintado, tambor de distancias, montura de palancas sobre la cola de milano
    miras.fija("frf2_scope_j8", "SCROME J8 8×40 (de fábrica)", [8.0, 8.0], 0.0135, 0.0235, 0.0195, 0.3, 0.06, 0.042,
               torreta="bdc", montura="garras", anillos_sep=0.1)

def build_all():
    global M
    M = rpr.M = lib.std_mats()
    PARTS.clear()
    MARK.clear()
    receiver()
    barrels()
    mags()
    bipod()
    optics()
    rpr.internals()
    PARTS[ID + "_internals"] = PARTS.pop("rpr_internals")
    return PARTS, MARK
