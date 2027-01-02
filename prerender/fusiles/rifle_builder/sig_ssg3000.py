"""SIG Sauer SSG 3000 (Suiza/Alemania). Referencias (ver la ficha): Wikipedia («SIG Sauer SSG 3000»), manual del
usuario (datos técnicos), Modern Firearms y Sniper Central: sistema modular de cajón forjado sobre la base Sauer 200 STR, cerrojo de SEIS tetones (60°)
con perilla grande, cañón pesado de 23,5" (600 mm sin el apagallamas) con apagallamas roscado, estrías 1:12"
o 1:11" según la fuente, culata ergonómica de polímero NEGRO de una pieza con empuñadura punteada casi vertical, carrillera y cantonera
regulables y riel bajo el guardamanos, cargador desmontable de 5, gatillo de dos tiempos regulable.
≈ 5,1–5,4 kg, 1180 mm. Marco igual que el RPR: eje del ánima z = 0, +Y hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "sig_sauer_ssg_3000"
NAME = "SIG Sauer SSG 3000"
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
    bolt.append(lathe("perilla_cerrojo", [(-0.013, 0.0), (-0.012, 0.0075), (-0.005, 0.0115), (0.006, 0.0115), (0.012, 0.0075), (0.013, 0.0)], c, M["poly"], segs=18, axis="Z", loc=(0.052, 0.026, -0.029)))
    o.extend(bolt)

    # --- chasis de aluminio (se ve abajo: asiento, pozo y guardamonte) + culata y guardamanos de poliuretano
    S = M["stock"]
    A = M["alu"]
    o.append(prism("asiento_inferior", [(0.222, -0.03), (0.222, -0.064), (0.0, -0.064), (-0.02, -0.05), (-0.02, -0.03)], 0.05, c, S,
                   bevel=0.004, angle=25))
    fore = [(0.6, -0.004), (0.6, -0.044), (0.585, -0.052), (0.3, -0.06), (0.225, -0.062), (0.205, -0.03), (0.205, -0.004)]
    o.append(prism("guardamanos", fore, 0.052, c, S, bevel=0.0045, angle=25))
    acc = prism("asiento_accion", [(0.212, 0.002), (0.212, -0.03), (-0.012, -0.03), (-0.012, 0.004)], 0.054, c, S, bevel=0.004, angle=25)
    cut(acc, cutters("c_canal", c, (0.036, 0.25, 0.03), [(0, 0.1, 0.012)]), "FAST")
    o.append(acc)
    grip = [(-0.004, -0.05), (-0.014, -0.134), (-0.024, -0.148), (-0.06, -0.15), (-0.066, -0.13), (-0.058, -0.085),
            (-0.075, -0.056), (-0.04, -0.03), (-0.02, -0.03)]
    o.append(prism("empunadura", grip, 0.036, c, S, bevel=0.0055, angle=25))
    o.append(box("riel_guardamanos", (0.016, 0.2, 0.006), (0, 0.45, -0.063), c, A, bevel=0.0008))
    butt = [(-0.012, 0.004), (-0.04, 0.004), (-0.1, -0.006), (-0.29, -0.004), (-0.29, -0.12), (-0.27, -0.124),
            (-0.075, -0.07), (-0.04, -0.045), (-0.012, -0.04)]
    o.append(prism("culata", butt, 0.042, c, S, bevel=0.005, angle=25))
    # carrillera con rueda de ajuste
    o.append(prism("carrillera", [(-0.1, -0.004), (-0.282, -0.002), (-0.282, 0.024), (-0.12, 0.02), (-0.103, 0.01)], 0.04, c, S, bevel=0.005, angle=25))
    o.append(cyl("perilla_carrillera", 0.008, 0.01, (0.025, -0.19, -0.004), c, A, axis="X", segs=14))
    # cantonera regulable (placa de aluminio, separadores, goma) y su perilla
    o.append(prism("placa_cantonera", [(-0.29, 0.0), (-0.3, 0.0), (-0.3, -0.122), (-0.29, -0.122)], 0.04, c, A, bevel=0.0015))
    o.append(prism("separadores", [(-0.3, -0.002), (-0.312, -0.002), (-0.312, -0.12), (-0.3, -0.12)], 0.038, c, M["poly"], bevel=0.0015))
    o.append(prism("cantonera", [(-0.312, 0.004), (-0.334, 0.002), (-0.336, -0.112), (-0.33, -0.124), (-0.312, -0.122)], 0.043, c, M["rubber"], bevel=0.005, angle=25))
    o.append(cyl("perilla_cantonera", 0.007, 0.01, (0.022, -0.296, -0.06), c, A, axis="X", segs=14))
    for y, z in ((0.48, -0.0565), (0.53, -0.0545), (-0.215, -0.11)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, M["steel"], axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)], 0.0016, c, M["steel"], segs=6))
    pozo = box("pozo_cargador", (0.034, 0.08, 0.008), (0, 0.142, -0.067), c, A, bevel=0.0012)
    cut(pozo, cutters("c_pozo", c, (0.025, 0.072, 0.04), [(0, 0.142, -0.067)]), "FAST")
    o.append(pozo)
    o.append(box("reten_cargador", (0.014, 0.006, 0.012), (0, 0.097, -0.072), c, A, bevel=0.0012))
    o.append(tube("guardamonte", [(0, 0.092, -0.064), (0, 0.09, -0.08), (0, 0.075, -0.09), (0, 0.03, -0.089), (0, 0.012, -0.064)], 0.0046, c, A))
    o.append(prism("cola_disparador", [(0.057, -0.054), (0.061, -0.054), (0.0625, -0.068), (0.0585, -0.079), (0.0545, -0.077), (0.057, -0.066)], 0.0065, c, M["steel_bright"], bevel=0.0005))
    for y in (0.02, 0.2):
        o.append(cyl("tornillo_accion", 0.004, 0.003, (0, y, -0.0645), c, M["steel"], axis="Z", segs=10))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "SIG Sauer SSG 3000 (cajón y culata de polímero)", [base, bol])
    MARK["Grip"] = Vector((0, 0.035, -0.1))
    MARK["Support"] = Vector((0, 0.42, -0.05))
    MARK["Rail"] = Vector((0, 0.1, 0.0307))
    MARK["MagPos"] = Vector((0, 0.142, -0.09))
    MARK["MagWell"] = Vector((0, 0.142, -0.062))
    MARK["Ejection"] = Vector((0.018, 0.085, 0.004))
    MARK["BipodMount"] = Vector((0, 0.53, -0.07))

def barrels():
    for pid, name, L, r0, r1 in (("ssg3_barrel_595_308", "600 mm pesado · .308 Winchester", 23.4, 0.0152, 0.0112),
                                 ("ssg3_barrel_660_308", '660 mm pesado · .308 Winchester', 26.0, 0.0152, 0.0108),
                                 ("ssg3_barrel_595_65", "600 mm pesado · 6,5 Creedmoor", 23.4, 0.0152, 0.011)):
        c = coll(pid)
        y1 = 0.17 + L * IN
        b = lathe("canon", [(0.223, r0), (0.3, r0), (0.42, r0 * 0.9), (y1 - 0.004, r1), (y1, r1 * 0.85)], c, M["steel"], segs=24, angle=20)
        th = lathe("rosca", [(y1, r1 * 0.62), (y1 + 0.014, r1 * 0.62)], c, M["steel_bright"], segs=14)
        part(pid, "barrel", name, [join([b, th], pid)], length_in=L, muzzle=[0.0, y1 + 0.014, 0.0])

def muzzles():
    """Apagallamas/freno SIG de fábrica: cilindro con ranuras longitudinales (tipo «jaula»)."""
    c = coll("ssg3_muzzle_fh")
    fh = lathe("apagallamas", [(0.0, 0.0115), (0.008, 0.0118), (0.052, 0.0118), (0.056, 0.0105), (0.056, 0.0)], c, M["steel"], segs=20)
    for k in range(4):
        a_ = k * math.pi / 2 + math.pi / 4
        cut(fh, cutters("c_ranura", c, (0.004, 0.034, 0.03), [(math.cos(a_) * 0.012, 0.034, math.sin(a_) * 0.012)], rot=("Y", -a_)), "FAST")
    cut(fh, cutters("c_anima", c, (0.009, 0.2, 0.009), [(0, 0.05, 0)]), "FAST")
    part("ssg3_muzzle_fh", "muzzle", "Apagallamas SIG", [fh], frame="local", length=0.056, suppressed=False)

def mags():
    for pid, name, n, h in (("ssg3_mag_5", "Cargador SIG SSG 3000, 5 tiros", 5, 0.034), ("ssg3_mag_10", "Cargador SIG SSG 3000, 10 tiros", 10, 0.062)):
        c = coll(pid)
        p = []
        y, z0 = 0.142, -0.06
        p.append(box("cargador", (0.023, 0.07, h), (0, y, z0 - h / 2), c, M["steel"], bevel=0.0012))
        for sx in (-1, 1):
            p.append(box("nervio", (0.0015, 0.05, h * 0.7), (sx * 0.0118, y, z0 - h * 0.5), c, M["steel"], bevel=0.0005))
        p.append(box("base_cargador", (0.026, 0.075, 0.007), (0, y, z0 - h - 0.0035), c, M["poly"], bevel=0.0018))
        part(pid, "mag", name, [join(p, pid)], rounds=n)

def build_all():
    global M
    M = rpr.M = lib.std_mats()
    PARTS.clear()
    MARK.clear()
    receiver()
    barrels()
    muzzles()
    mags()
    rpr.internals()
    PARTS[ID + "_internals"] = PARTS.pop("rpr_internals")
    return PARTS, MARK
