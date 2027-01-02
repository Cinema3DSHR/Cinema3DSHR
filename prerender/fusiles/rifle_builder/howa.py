"""Howa 1500 Precision = Howa M1500 APC (Accessory Package Chassis). Referencias: Legacy Sports / Howa (ficha), Shooting
Illustrated («Review: Howa Model 1500 APC Chassis Rifle», 2018), AccurateShooter (presentación, 2018) y vendedores
(Sportsman's, Primary Arms): acción Howa 1500 de acción corta (cajón redondo de fondo plano, cerrojo de dos tetones, seguro
de tres posiciones), gatillo HACT de dos etapas, cañón pesado de 24" con rosca 5/8"-24 (6,5 Creedmoor, estrías 1:8"),
chasis de aluminio APC (hecho por MDT) con pozo para cargadores AICS de 10, guardamanos flotante con ranuras M-LOK,
empuñadura tipo AR y culata Luth-AR MBA-4 sobre tubo (largo y carrillera regulables). Largo 43"–47,25" según la culata,
≈ 4,8 kg (10,5 lb) sin mira. Marco igual que el RPR: eje del ánima z = 0, +Y hacia la boca, cola del cajón y = 0.
Miras, bocas, cargadores y bípode: accesorios COMUNES (comun.py)."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "howa_1500_precision"
NAME = "Howa 1500 APC"
CATEGORY = 1
PARTS = rpr.PARTS
MARK = rpr.MARK
M = None
coll = rpr.coll
part = rpr.part

def receiver():
    c = coll(ID + "_base")
    o = []
    A = M["alu"]
    # --- acción Howa 1500: cajón redondo, ventana de expulsión, anillo frontal y tuerca del cañón
    act = lathe("cajon", [(0.0, 0.0168), (0.212, 0.0168)], c, M["steel"], segs=28, angle=30)
    cut(act, cutters("c_ventana", c, (0.03, 0.058, 0.017), [(0.018, 0.082, 0.006)]))
    o.append(act)
    o.append(lathe("anillo_frontal", [(0.212, 0.0175), (0.222, 0.0175)], c, M["steel"], segs=24))
    # riel Picatinny 20 MOA sobre el cajón (dos tornillos por punta)
    rail = box("riel", (0.0212, 0.205, 0.0045), (0, 0.105, 0.0282), c, A, bevel=0.0006)
    rail.rotation_euler = (math.radians(-0.33), 0, 0)
    cut(rail, cutters("c_riel", c, (0.03, 0.0053, 0.0035), [(0, 0.012 + i * 0.0103, 0.0304) for i in range(19)]), "FAST")
    o.append(rail)
    for y in (0.022, 0.188):
        o.append(box("pilar_riel", (0.013, 0.022, 0.01), (0, y, 0.021), c, A, bevel=0.0006))
        for dy in (-0.006, 0.006):
            o.append(cyl("tornillo_riel", 0.0022, 0.002, (0, y + dy, 0.0312), c, M["steel"], axis="Z", segs=10))
    # cola del cerrojo y seguro de TRES posiciones (palanca a la derecha, detrás de la manija)
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0122), (-0.02, 0.0122), (-0.03, 0.0095), (-0.034, 0.0)], c, M["steel"], segs=20))
    o.append(box("seguro", (0.004, 0.02, 0.005), (0.0155, -0.002, 0.0115), c, M["steel"], bevel=0.0007))
    o.append(box("seguro_aleta", (0.006, 0.005, 0.008), (0.0175, -0.011, 0.0135), c, M["steel"], bevel=0.0007))
    for i, y in enumerate((0.002, 0.008, 0.014)):
        o.append(box("marca_safe", (0.0004, 0.0022, 0.0012), (0.0171, y, 0.0155), c, M["white"] if i else M["accent"], bevel=0.0))
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.0087), (0.165, 0.0087)], c, M["steel_bright"], segs=16))
    bolt.append(tube("manija_cerrojo", [(0.008, 0.032, 0.004), (0.034, 0.031, -0.006), (0.044, 0.029, -0.018)], 0.0042, c, M["steel"]))
    # perilla oval de fábrica (algo achatada)
    pk = lathe("perilla_cerrojo", [(-0.0105, 0.0), (-0.0095, 0.006), (-0.003, 0.0092), (0.004, 0.0092), (0.0095, 0.006), (0.0105, 0.0)],
               c, M["steel"], segs=18, axis="Z", loc=(0.047, 0.027, -0.028))
    pk.scale = (1.0, 0.82, 1.0)
    bolt.append(pk)
    o.extend(bolt)

    # --- chasis APC (aluminio anodizado): cuerpo central con pozo del cargador y guardamonte integrados
    cuerpo = [(0.22, -0.002), (0.22, -0.05), (0.186, -0.062), (0.098, -0.062), (0.092, -0.052), (0.02, -0.052),
              (0.0, -0.046), (-0.022, -0.03), (-0.022, -0.002)]
    ch = prism("chasis", cuerpo, 0.052, c, A, bevel=0.0018, angle=30)
    cut(ch, cutters("c_canal", c, (0.0345, 0.25, 0.03), [(0, 0.1, 0.009)]), "FAST")
    cut(ch, cutters("c_pozo", c, (0.027, 0.076, 0.05), [(0, 0.141, -0.05)]), "FAST")
    cut(ch, cutters("c_gatillo", c, (0.012, 0.03, 0.03), [(0, 0.06, -0.05)]), "FAST")
    # rebajes de aligeramiento en los costados (sólo en la alta: dan sombra en el horneado)
    for s in (-1, 1):
        cut(ch, cutters("c_fino", c, (0.004, 0.05, 0.016), [(s * 0.026, 0.045, -0.024), (s * 0.026, 0.19, -0.03)]), "FAST")
    o.append(ch)
    # boca del pozo acampanada (labio) y retén ambidiestro delante del guardamonte
    labio = box("labio_pozo", (0.04, 0.09, 0.008), (0, 0.141, -0.066), c, A, bevel=0.0015)
    cut(labio, cutters("c_pozo", c, (0.029, 0.079, 0.04), [(0, 0.141, -0.066)]), "FAST")
    o.append(labio)
    o.append(box("reten_cargador", (0.026, 0.006, 0.012), (0, 0.096, -0.07), c, A, bevel=0.0012))
    o.append(tube("guardamonte", [(0, 0.092, -0.055), (0, 0.088, -0.074), (0, 0.072, -0.082), (0, 0.03, -0.082), (0, 0.02, -0.07)],
                  0.0045, c, A))
    # gatillo HACT: cola curva
    o.append(prism("cola_disparador", [(0.058, -0.045), (0.062, -0.045), (0.064, -0.06), (0.059, -0.072), (0.055, -0.07), (0.058, -0.058)],
                   0.0065, c, M["steel_bright"], bevel=0.0005))
    for y in (0.018, 0.2):
        o.append(cyl("tornillo_accion", 0.0042, 0.003, (0, y, -0.0525), c, M["steel"], axis="Z", segs=10))
    # empuñadura tipo AR (polímero con textura)
    grip = [(0.016, -0.05), (-0.004, -0.06), (-0.024, -0.142), (-0.03, -0.152), (-0.058, -0.152), (-0.06, -0.142),
            (-0.04, -0.062), (-0.026, -0.048)]
    o.append(prism("empunadura", grip, 0.031, c, M["poly"], bevel=0.005, angle=25))
    o.append(box("tornillo_empunadura", (0.006, 0.006, 0.004), (0, -0.04, -0.152), c, M["steel"], bevel=0.0008))
    # tubo de culata (tipo AR, estilo comercial) y tuerca castillo
    o.append(lathe("tuerca_castillo", [(-0.022, 0.0175), (-0.032, 0.0175)], c, A, segs=16))
    tubo = lathe("tubo_culata", [(-0.032, 0.0148), (-0.245, 0.0148), (-0.25, 0.012)], c, A, segs=20, loc=(0, 0, -0.014))
    o.append(tubo)

    # --- culata Luth-AR MBA-4: cuerpo que corre sobre el tubo, carrillera regulable, cantonera regulable en altura
    P = M["poly"]
    o.append(prism("culata_cuerpo", [(-0.13, 0.012), (-0.27, 0.012), (-0.27, -0.03), (-0.13, -0.03), (-0.12, -0.01)], 0.04, c, P,
                   bevel=0.004, angle=25))
    o.append(prism("culata_alma", [(-0.17, -0.03), (-0.27, -0.03), (-0.27, -0.112), (-0.255, -0.112), (-0.175, -0.042)], 0.03, c, P,
                   bevel=0.004, angle=25))
    o.append(prism("carrillera", [(-0.14, 0.018), (-0.262, 0.018), (-0.262, 0.036), (-0.155, 0.034), (-0.142, 0.026)], 0.038, c, P,
                   bevel=0.005, angle=25))
    o.append(cyl("perilla_carrillera", 0.0075, 0.01, (-0.024, -0.2, 0.006), c, A, axis="X", segs=14))
    o.append(cyl("perilla_largo", 0.007, 0.012, (0, -0.15, -0.036), c, A, axis="Z", segs=14))
    o.append(prism("cantonera_placa", [(-0.27, 0.03), (-0.28, 0.03), (-0.28, -0.12), (-0.27, -0.12)], 0.042, c, A, bevel=0.0015))
    o.append(prism("cantonera", [(-0.28, 0.032), (-0.296, 0.03), (-0.298, -0.115), (-0.294, -0.124), (-0.28, -0.122)], 0.044, c,
                   M["rubber"], bevel=0.004, angle=25))
    o.append(prism("monopie", [(-0.245, -0.112), (-0.26, -0.112), (-0.262, -0.15), (-0.248, -0.15)], 0.012, c, A, bevel=0.0015))
    o.append(cyl("monopie_pie", 0.009, 0.006, (0, -0.255, -0.152), c, M["rubber"], axis="Z", segs=12))

    # --- guardamanos flotante (octogonal) con ranuras M-LOK abajo y a los costados, riel corto arriba en la punta
    hg = lathe("guardamanos", [(0.222, 0.0265), (0.598, 0.0265)], c, A, segs=8, angle=50, loc=(0, 0, -0.004))
    hg.rotation_euler = (0, math.radians(22.5), 0)
    slots = []
    for i in range(6):
        y = 0.27 + i * 0.055
        for s in (-1, 1):
            slots.append((s * 0.026, y, -0.004))
    cut(hg, cutters("c_mlok", c, (0.012, 0.032, 0.0075), slots), "FAST")
    cut(hg, cutters("c_mlok", c, (0.0075, 0.032, 0.012), [(0, 0.27 + i * 0.055, -0.03) for i in range(6)]), "FAST")
    o.append(hg)
    o.append(lathe("tuerca_guardamanos", [(0.215, 0.022), (0.224, 0.022)], c, A, segs=16))
    tope = box("riel_guardamanos", (0.0212, 0.09, 0.004), (0, 0.548, 0.0225), c, A, bevel=0.0006)
    cut(tope, cutters("c_riel", c, (0.03, 0.0053, 0.0035), [(0, 0.508 + i * 0.0103, 0.0245) for i in range(9)]), "FAST")
    o.append(tope)
    # tazas QD (guardamanos adelante y chasis atrás) y espárrago de bípode abajo en la punta
    for s in (-1, 1):
        o.append(cyl("taza_qd", 0.0072, 0.004, (s * 0.027, 0.57, -0.004), c, M["steel"], axis="X", segs=14))
        o.append(cyl("taza_qd", 0.0072, 0.004, (s * 0.027, -0.012, -0.02), c, M["steel"], axis="X", segs=14))
    o.append(box("base_bipode", (0.014, 0.05, 0.005), (0, 0.555, -0.0325), c, A, bevel=0.0008))
    o.append(cyl("esparrago", 0.0035, 0.007, (0, 0.555, -0.038), c, M["steel"], axis="Z", segs=8))

    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "Howa 1500 APC (acción, chasis y culata Luth-AR)", [base, bol])
    MARK["Grip"] = Vector((0, -0.03, -0.1))
    MARK["Support"] = Vector((0, 0.42, -0.035))
    MARK["Rail"] = Vector((0, 0.1, 0.0304))
    MARK["MagPos"] = Vector((0, 0.141, -0.085))
    MARK["MagWell"] = Vector((0, 0.141, -0.045))
    MARK["Ejection"] = Vector((0.018, 0.085, 0.004))
    MARK["BipodMount"] = Vector((0, 0.555, -0.035))

def barrels():
    # cañones pesados (#7 aprox.: 1,2" → 0,85"), con rosca 5/8"-24
    for pid, name, L, r0, r1 in (("hw_barrel_24_65", '24" pesado · 6,5 Creedmoor', 24, 0.0152, 0.0108),
                                 ("hw_barrel_26_65", '26" pesado · 6,5 Creedmoor', 26, 0.0155, 0.0112),
                                 ("hw_barrel_20_308", '20" pesado · .308 Winchester', 20, 0.0152, 0.0112)):
        c = coll(pid)
        y1 = 0.17 + L * IN
        b = lathe("canon", [(0.222, r0), (0.3, r0), (0.38, r0 * 0.92), (y1 - 0.004, r1), (y1, r1 * 0.85)], c, M["steel"], segs=24, angle=20)
        th = lathe("rosca", [(y1, r1 * 0.6), (y1 + 0.014, r1 * 0.6)], c, M["steel_bright"], segs=14)
        part(pid, "barrel", name, [join([b, th], pid)], length_in=L, muzzle=[0.0, y1 + 0.014, 0.0])

def build_all():
    global M
    M = rpr.M = lib.std_mats()
    PARTS.clear()
    MARK.clear()
    receiver()
    barrels()
    rpr.internals()
    PARTS[ID + "_internals"] = PARTS.pop("rpr_internals")
    return PARTS, MARK
