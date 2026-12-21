"""Bergara B-14 HMR (Hunting and Match Rifle). Referencias: ficha de Bergara USA y reseñas (American Rifleman, Guns & Ammo,
Shooting Times): cajón B-14 redondo de acción corta (huella Remington 700), cañón 4140 al cromo-molibdeno pavonado mate,
perfil #5, 22" en 6,5 Creedmoor (estrías 1:8"; 20" en .308) con rosca 5/8"-24 y protector, culata sintética moldeada con MINI-CHASIS de
aluminio interno, carrillera regulable en altura (perilla a la izquierda), largo regulable con separadores, empuñadura casi
vertical, guardamanos plano, tazas QD al ras y tres anclajes de correa (dos adelante: correa y bípode); fondo de aluminio con
cargador estilo AICS (Magpul PMAG AC de 5), gatillo Bergara Performance (≈ 2,8 lb), seguro de dos posiciones en la cola.
Mide ≈ 1,13 m y pesa ≈ 4,35 kg (9,6 lb) sin mira. Marco igual que el RPR: eje del ánima en z = 0, +Y hacia la boca, parte
trasera del cajón en y = 0. Miras, bocas y cargadores: accesorios COMUNES (comun.py)."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "bergara_b_14_hmr"
NAME = "Bergara B-14 HMR"
CATEGORY = 1
PARTS = rpr.PARTS
MARK = rpr.MARK
M = None
coll = rpr.coll
part = rpr.part

def receiver():
    c = coll(ID + "_base")
    o = []
    act = lathe("cajon", [(0.0, 0.0171), (0.214, 0.0171)], c, M["steel"], segs=28, angle=30)
    cut(act, cutters("c_ventana", c, (0.03, 0.056, 0.017), [(0.018, 0.08, 0.006)]))
    o.append(act)
    o.append(lathe("anillo_tope", [(0.214, 0.0185), (0.223, 0.0185)], c, M["steel"], segs=24))
    # riel Picatinny de una pieza (20 MOA) sobre el cajón
    rail = box("riel", (0.0212, 0.19, 0.0045), (0, 0.105, 0.0285), c, M["alu"], bevel=0.0006)
    rail.rotation_euler = (math.radians(-0.33), 0, 0)
    cut(rail, cutters("c_riel", c, (0.03, 0.0053, 0.0035), [(0, 0.017 + i * 0.0103, 0.0307) for i in range(18)]), "FAST")
    o.append(rail)
    for y in (0.025, 0.185):
        o.append(box("pilar_riel", (0.013, 0.02, 0.01), (0, y, 0.0215), c, M["alu"], bevel=0.0006))
    for y in (0.03, 0.18):
        o.append(cyl("tornillo_riel", 0.0024, 0.002, (0, y, 0.0315), c, M["steel"], axis="Z", segs=10))
    # cola: cubierta del cerrojo y seguro de dos posiciones
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0125), (-0.022, 0.0125), (-0.032, 0.0098), (-0.036, 0.0)], c, M["steel"], segs=20))
    o.append(box("seguro", (0.005, 0.016, 0.006), (0.0145, -0.004, 0.012), c, M["steel"], bevel=0.0007))
    o.append(box("marca_safe", (0.0004, 0.003, 0.0014), (0.0172, 0.004, 0.0148), c, M["white"], bevel=0.0))
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.0088), (0.165, 0.0088)], c, M["steel_bright"], segs=16))
    bolt.append(tube("manija_cerrojo", [(0.008, 0.032, 0.004), (0.034, 0.03, -0.004), (0.047, 0.027, -0.016)], 0.0042, c, M["steel"]))
    bolt.append(lathe("perilla_cerrojo", [(-0.0115, 0.0), (-0.0105, 0.0065), (-0.004, 0.0098), (0.005, 0.0098), (0.0105, 0.0065), (0.0115, 0.0)], c, M["steel"], segs=18, axis="Z", loc=(0.05, 0.026, -0.027)))
    o.extend(bolt)

    # --- culata sintética moldeada (lados casi planos, cantos muy redondeados en la versión alta)
    S = M["stock"]
    fore = [(0.586, -0.005), (0.586, -0.04), (0.57, -0.046), (0.26, -0.056), (0.205, -0.058), (0.205, -0.004), (0.235, -0.006)]
    o.append(prism("guardamanos", fore, 0.05, c, S, bevel=0.0045, angle=25))
    accion = [(0.212, 0.001), (0.212, -0.058), (0.012, -0.058), (0.0, -0.052), (-0.01, -0.03), (-0.01, 0.004)]
    acc = prism("asiento_accion", accion, 0.054, c, S, bevel=0.0045, angle=25)
    cut(acc, cutters("c_canal", c, (0.036, 0.25, 0.03), [(0, 0.1, 0.012)]), "FAST")
    o.append(acc)
    grip = [(0.008, -0.05), (-0.012, -0.135), (-0.022, -0.149), (-0.056, -0.151), (-0.06, -0.12), (-0.052, -0.088),
            (-0.07, -0.062), (-0.035, -0.03), (-0.02, -0.04)]
    o.append(prism("empunadura", grip, 0.034, c, S, bevel=0.0055, angle=25))
    butt = [(-0.004, 0.005), (-0.03, 0.006), (-0.075, -0.004), (-0.11, 0.004), (-0.288, 0.006), (-0.288, -0.118), (-0.268, -0.12),
            (-0.07, -0.072), (-0.04, -0.045), (-0.012, -0.04)]
    o.append(prism("culata", butt, 0.042, c, S, bevel=0.005, angle=25))
    # muñeca: escalón intermedio entre el asiento de la acción (54 mm) y la culata (42 mm), como el moldeado real
    o.append(prism("muneca", [(0.002, 0.004), (0.002, -0.05), (-0.012, -0.046), (-0.03, -0.034), (-0.045, -0.01), (-0.04, 0.005)],
                   0.048, c, S, bevel=0.005, angle=25))
    # carrillera regulable (pieza aparte arriba del lomo) con sus dos postes y la perilla a la izquierda
    o.append(prism("carrillera", [(-0.115, 0.006), (-0.282, 0.008), (-0.282, 0.03), (-0.135, 0.027), (-0.118, 0.018)], 0.04, c, S, bevel=0.005, angle=25))
    for y in (-0.16, -0.24):
        o.append(cyl("poste_carrillera", 0.0038, 0.012, (0, y, 0.004), c, M["steel_bright"], axis="Z", segs=10))
    o.append(cyl("perilla_carrillera", 0.0085, 0.01, (-0.026, -0.2, -0.008), c, M["poly"], axis="X", segs=16))
    # separadores de largo y cantonera
    o.append(prism("separadores", [(-0.288, 0.006), (-0.298, 0.007), (-0.298, -0.117), (-0.288, -0.118)], 0.04, c, M["poly"], bevel=0.0015))
    o.append(prism("cantonera", [(-0.298, 0.009), (-0.322, 0.01), (-0.324, -0.005), (-0.324, -0.112), (-0.322, -0.122), (-0.298, -0.12)], 0.043, c, M["rubber"], bevel=0.005, angle=25))
    # tazas QD al ras (dos por lado) y anclajes de correa (dos adelante, uno atrás)
    for s in (-1, 1):
        for y, z in ((0.43, -0.03), (-0.235, -0.06)):
            o.append(cyl("taza_qd", 0.0075, 0.004, (s * (0.025 if y > 0 else 0.021), y, z), c, M["steel"], axis="X", segs=14))
    for y, z in ((0.48, -0.0505), (0.53, -0.048), (-0.215, -0.112)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, M["steel"], axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)], 0.0016, c, M["steel"], segs=6))
    # fondo de aluminio (mini-chasis): placa, pozo del cargador, retén tipo paleta y guardamonte
    o.append(box("placa_fondo", (0.034, 0.205, 0.006), (0, 0.11, -0.061), c, M["alu"], bevel=0.0012))
    pozo = box("pozo_cargador", (0.036, 0.084, 0.01), (0, 0.142, -0.064), c, M["alu"], bevel=0.0012)
    cut(pozo, cutters("c_pozo", c, (0.026, 0.074, 0.04), [(0, 0.142, -0.064)]), "FAST")
    o.append(pozo)
    o.append(box("reten_paleta", (0.012, 0.006, 0.016), (0, 0.097, -0.072), c, M["alu"], bevel=0.0012))
    o.append(tube("guardamonte", [(0, 0.09, -0.063), (0, 0.09, -0.078), (0, 0.075, -0.086), (0, 0.032, -0.084), (0, 0.018, -0.063)], 0.0042, c, M["alu"]))
    o.append(prism("cola_disparador", [(0.057, -0.05), (0.061, -0.05), (0.0625, -0.064), (0.0585, -0.075), (0.0545, -0.073), (0.057, -0.062)], 0.0065, c, M["steel_bright"], bevel=0.0005))
    for y in (0.02, 0.2):
        o.append(cyl("tornillo_accion", 0.004, 0.003, (0, y, -0.0645), c, M["steel"], axis="Z", segs=10))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "Bergara B-14 HMR (cajón y culata HMR)", [base, bol])
    MARK["Grip"] = Vector((0, 0.035, -0.1))
    MARK["Support"] = Vector((0, 0.42, -0.05))
    MARK["Rail"] = Vector((0, 0.1, 0.0307))
    MARK["MagPos"] = Vector((0, 0.142, -0.085))
    MARK["MagWell"] = Vector((0, 0.141, -0.045))
    MARK["Ejection"] = Vector((0.018, 0.085, 0.004))
    MARK["BipodMount"] = Vector((0, 0.53, -0.066))

def barrels():
    # (id, nombre, largo pulgadas, radio en el cajón, radio en la boca) — perfil #5 (≈ 1,2" → 0,7")
    for pid, name, L, r0, r1 in (("brg_barrel_22_65", '22" #5 · 6,5 Creedmoor', 22, 0.0152, 0.0091),
                                 ("brg_barrel_20_308", '20" #5 · .308 Winchester', 20, 0.0152, 0.0095),
                                 ("brg_barrel_24_prc", '24" #5 · 6,5 PRC', 24, 0.0155, 0.0093)):
        c = coll(pid)
        y0, y1 = 0.17, 0.17 + L * IN
        b = lathe("canon", [(0.223, r0), (0.3, r0), (0.42, r0 * 0.8), (y1 - 0.004, r1), (y1, r1 * 0.8)], c, M["steel"], segs=24, angle=20)
        th = lathe("rosca", [(y1, r1 * 0.66), (y1 + 0.014, r1 * 0.66)], c, M["steel_bright"], segs=14)
        part(pid, "barrel", name, [join([b, th], pid)], length_in=L, muzzle=[0.0, y1 + 0.014, 0.0])

def bipod():
    """Bípode tipo Harris S-BRM (patas que se extienden, base giratoria) en el anclaje delantero."""
    c = coll("brg_bipod")
    p = []
    y, z = 0.53, -0.066
    p.append(box("bipode_cuerpo", (0.05, 0.026, 0.016), (0, y, z - 0.006), c, M["steel"], bevel=0.0015))
    p.append(cyl("bipode_perilla", 0.007, 0.012, (0, y, z - 0.02), c, M["steel"], axis="Z", segs=12))
    for s in (-1, 1):
        p.append(cyl("bipode_resorte", 0.0035, 0.03, (s * 0.018, y - 0.01, z - 0.008), c, M["steel_bright"], axis="Y", segs=8))
        p.append(tube("pata_" + str(s), [(s * 0.024, y + 0.004, z - 0.01), (s * 0.03, y + 0.01, z - 0.12)], 0.0055, c, M["steel"]))
        p.append(tube("pata_int_" + str(s), [(s * 0.03, y + 0.01, z - 0.12), (s * 0.033, y + 0.013, z - 0.2)], 0.004, c, M["steel_bright"]))
        p.append(lathe("pie_" + str(s), [(0.0, 0.0065), (0.012, 0.0065), (0.016, 0.0)], c, M["rubber"], segs=10, axis="Z", loc=(s * 0.033, y + 0.013, z - 0.216)))
    part("brg_bipod", "bipod", "Bípode tipo Harris (anclaje de correa)", [join(p, "bipod")])

def build_all():
    global M
    M = rpr.M = lib.std_mats()
    PARTS.clear()
    MARK.clear()
    receiver()
    barrels()
    bipod()
    rpr.internals()
    PARTS[ID + "_internals"] = PARTS.pop("rpr_internals")
    return PARTS, MARK
