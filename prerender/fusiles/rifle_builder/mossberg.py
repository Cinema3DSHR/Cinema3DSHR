"""Mossberg MVP Precision. Referencias: Mossberg (presentación 2018, modelo 27962), American Rifleman («Tested: Mossberg MVP
Precision Rifle»), Ammoland, Gun Tests (27962, 6,5 CM) y Athlon: acción MVP (cajón redondo, cerrojo con perilla grande,
riel Picatinny 20 MOA), chasis de aluminio diseñado por Mossberg con guardamanos FINO redondo con ranuras M-LOK,
empuñadura Magpul MOE+, culata LUTH-AR MBA-3 sobre tubo (largo 12,5"–16,5", carrillera regulable), gatillo LBA
regulable, cañón «medium bull» de 24" en 6,5 CM (estrías 5R 1:8"; 20" 1:10" en 7,62 NATO) roscado 5/8"-24. Su gracia:
acepta cargadores AR-10/SR-25 (Magpul PMAG) Y M1A/M14. ≈ 4,5 kg (10 lb), 43,25". Marco igual que el RPR."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "mossberg_mvp_precision"
NAME = "Mossberg MVP Precision"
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
    cut(ch, cutters("c_pozo", c, (0.024, 0.08, 0.05), [(0, 0.141, -0.05)]), "FAST")
    cut(ch, cutters("c_gatillo", c, (0.012, 0.03, 0.03), [(0, 0.06, -0.05)]), "FAST")
    # rebajes de aligeramiento en los costados (sólo en la alta: dan sombra en el horneado)
    for s in (-1, 1):
        cut(ch, cutters("c_fino", c, (0.004, 0.05, 0.016), [(s * 0.026, 0.045, -0.024), (s * 0.026, 0.19, -0.03)]), "FAST")
    o.append(ch)
    # boca del pozo acampanada (labio) y retén ambidiestro delante del guardamonte
    labio = box("labio_pozo", (0.04, 0.09, 0.008), (0, 0.141, -0.066), c, A, bevel=0.0015)
    cut(labio, cutters("c_pozo", c, (0.026, 0.083, 0.04), [(0, 0.141, -0.066)]), "FAST")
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

    # --- culata Luth-AR MBA-3: cuerpo sobre el tubo, brazo inferior abierto, carrillera y cantonera regulables
    P = M["poly"]
    o.append(prism("culata_cuerpo", [(-0.125, 0.01), (-0.265, 0.01), (-0.265, -0.032), (-0.125, -0.032), (-0.115, -0.012)], 0.038, c, P,
                   bevel=0.004, angle=25))
    brazo = prism("culata_brazo", [(-0.15, -0.032), (-0.265, -0.032), (-0.265, -0.11), (-0.25, -0.11), (-0.16, -0.046)], 0.026, c, P,
                  bevel=0.004, angle=25)
    cut(brazo, cutters("c_ventana_culata", c, (0.04, 0.05, 0.026), [(0, -0.225, -0.058)]), "FAST")
    o.append(brazo)
    o.append(prism("carrillera", [(-0.135, 0.016), (-0.258, 0.016), (-0.258, 0.034), (-0.15, 0.032), (-0.137, 0.024)], 0.036, c, P,
                   bevel=0.005, angle=25))
    for y in (-0.165, -0.235):
        o.append(cyl("poste_carrillera", 0.0035, 0.008, (0, y, 0.012), c, M["steel_bright"], axis="Z", segs=10))
    o.append(cyl("perilla_carrillera", 0.0072, 0.01, (-0.023, -0.2, 0.0), c, A, axis="X", segs=14))
    o.append(prism("cantonera_placa", [(-0.265, 0.03), (-0.275, 0.03), (-0.275, -0.118), (-0.265, -0.118)], 0.04, c, A, bevel=0.0015))
    o.append(prism("cantonera", [(-0.275, 0.032), (-0.291, 0.03), (-0.293, -0.113), (-0.289, -0.122), (-0.275, -0.12)], 0.042, c,
                   M["rubber"], bevel=0.004, angle=25))

    # --- guardamanos flotante (octogonal) con ranuras M-LOK abajo y a los costados, riel corto arriba en la punta
    hg = lathe("guardamanos", [(0.222, 0.0235), (0.61, 0.0235)], c, A, segs=16, angle=30, loc=(0, 0, -0.004))
    slots = []
    for i in range(7):
        y = 0.27 + i * 0.05
        for s_ in (-1, 1):
            slots.append((s_ * 0.0235, y, -0.004))
    cut(hg, cutters("c_mlok", c, (0.012, 0.032, 0.0075), slots), "FAST")
    cut(hg, cutters("c_mlok", c, (0.0075, 0.032, 0.012), [(0, 0.27 + i * 0.05, -0.0275) for i in range(7)]), "FAST")
    o.append(hg)
    o.append(lathe("tuerca_guardamanos", [(0.215, 0.022), (0.224, 0.022)], c, A, segs=16))
    tope = box("riel_guardamanos", (0.0212, 0.09, 0.004), (0, 0.56, 0.0205), c, A, bevel=0.0006)
    cut(tope, cutters("c_riel", c, (0.03, 0.0053, 0.0035), [(0, 0.52 + i * 0.0103, 0.0225) for i in range(9)]), "FAST")
    o.append(tope)
    # tazas QD (guardamanos adelante y chasis atrás) y espárrago de bípode abajo en la punta
    for s in (-1, 1):
        o.append(cyl("taza_qd", 0.0072, 0.004, (s * 0.024, 0.585, -0.004), c, M["steel"], axis="X", segs=14))
        o.append(cyl("taza_qd", 0.0072, 0.004, (s * 0.027, -0.012, -0.02), c, M["steel"], axis="X", segs=14))
    o.append(box("base_bipode", (0.014, 0.05, 0.005), (0, 0.575, -0.0295), c, A, bevel=0.0008))
    o.append(cyl("esparrago", 0.0035, 0.007, (0, 0.575, -0.035), c, M["steel"], axis="Z", segs=8))

    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "Mossberg MVP Precision (acción, chasis y culata Luth-AR MBA-3)", [base, bol])
    MARK["Grip"] = Vector((0, -0.03, -0.1))
    MARK["Support"] = Vector((0, 0.42, -0.035))
    MARK["Rail"] = Vector((0, 0.1, 0.0304))
    MARK["MagPos"] = Vector((0, 0.141, -0.085))
    MARK["MagWell"] = Vector((0, 0.141, -0.045))
    MARK["Ejection"] = Vector((0.018, 0.085, 0.004))
    MARK["BipodMount"] = Vector((0, 0.575, -0.032))

def barrels():
    # «medium bull»: 1,15" → 0,8", rosca 5/8"-24
    for pid, name, L, r0, r1 in (("mv_barrel_24_65", '24" medium bull · 6,5 Creedmoor', 24, 0.0146, 0.0102),
                                 ("mv_barrel_20_308", '20" medium bull · 7,62 NATO', 20, 0.0146, 0.0106),
                                 ("mv_barrel_24_308", '24" medium bull · 7,62 NATO', 24, 0.0146, 0.0102)):
        c = coll(pid)
        y1 = 0.17 + L * IN
        b = lathe("canon", [(0.222, r0), (0.3, r0), (0.4, r0 * 0.9), (y1 - 0.004, r1), (y1, r1 * 0.85)], c, M["steel"], segs=24, angle=20)
        th = lathe("rosca", [(y1, r1 * 0.6), (y1 + 0.014, r1 * 0.6)], c, M["steel_bright"], segs=14)
        part(pid, "barrel", name, [join([b, th], pid)], length_in=L, muzzle=[0.0, y1 + 0.014, 0.0])

def mags():
    """Magpul PMAG 7,62 (AR-10/SR-25): polímero con estrías de agarre, ventana y base ancha; 10 y 20 (curvo leve)."""
    for pid, name, n, h, curva in (("mv_mag_10", "Magpul PMAG 10 (AR-10)", 10, 0.07, 0.004), ("mv_mag_20", "Magpul PMAG 20 (AR-10)", 20, 0.13, 0.016)):
        c = coll(pid)
        p = []
        y, z0 = 0.141, -0.046
        prof = [(y - 0.039, z0), (y + 0.039, z0), (y + 0.039 + curva, z0 - h), (y - 0.039 + curva, z0 - h)]
        p.append(prism("cargador", prof, 0.022, c, M["poly"], bevel=0.0015))
        for k in range(4):
            p.append(box("estria", (0.0235, 0.04, 0.0025), (0, y + curva * 0.3, z0 - 0.018 - k * 0.006), c, M["poly"], bevel=0.0004))
        p.append(box("base_cargador", (0.027, 0.084, 0.008), (0, y + curva, z0 - h - 0.004), c, M["poly"], bevel=0.002))
        part(pid, "mag", name, [join(p, pid)], rounds=n)

def build_all():
    global M
    M = rpr.M = lib.std_mats()
    PARTS.clear()
    MARK.clear()
    receiver()
    barrels()
    mags()
    rpr.internals()
    PARTS[ID + "_internals"] = PARTS.pop("rpr_internals")
    return PARTS, MARK
