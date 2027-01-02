"""Steyr SSG 08 (Austria). Referencias (ver la ficha): Steyr Arms (página SSG 08), Wikipedia («Steyr SSG 08»), IMFDB,
Modern Firearms, Gun Mart y Spartanat (SSG 08 A1). Cajón de acero de la familia SBS con cerrojo de cuatro tetones y perilla
grande, chasis de aluminio con riel Picatinny continuo de cajón y guardamanos (más rieles a los costados y abajo), empuñadura
de polímero con apoyo del pulgar, culata ESQUELETO de aluminio PLEGABLE a la derecha con carrillera y cantonera regulables
y riel inferior para monópode, cañón forjado en frío de 600 mm (23,6") con freno de boca Steyr y cargador de polímero de
10 tiros de dos etapas. ≈ 5,5 kg (.308). Medidas aproximadas a partir de fotos. Marco igual que el RPR: eje del ánima
z = 0, +Y hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "steyr_ssg_08"
NAME = "Steyr SSG 08"
CATEGORY = 2
PARTS = rpr.PARTS
MARK = rpr.MARK
M = None
coll = rpr.coll
part = rpr.part

def _rail(name, c, y0, y1, z, n=None, side=None):
    """Riel Picatinny (arriba si side es None; a un costado si side = ±1; abajo si side = 0)."""
    L = y1 - y0
    n = n or int(L / 0.0103)
    A = M["alu"]
    if side is None:
        r = box(name, (0.0212, L, 0.0045), (0, (y0 + y1) / 2, z), c, A, bevel=0.0006)
        cut(r, cutters("c_" + name, c, (0.03, 0.0053, 0.0035), [(0, y0 + 0.006 + i * 0.0103, z + 0.0022) for i in range(n)]), "FAST")
    elif side == 0:
        r = box(name, (0.0212, L, 0.0045), (0, (y0 + y1) / 2, z), c, A, bevel=0.0006)
        cut(r, cutters("c_" + name, c, (0.03, 0.0053, 0.0035), [(0, y0 + 0.006 + i * 0.0103, z - 0.0022) for i in range(n)]), "FAST")
    else:
        r = box(name, (0.0045, L, 0.0212), (side * z, (y0 + y1) / 2, -0.024), c, A, bevel=0.0006)
        cut(r, cutters("c_" + name, c, (0.0035, 0.0053, 0.03), [(side * (z + 0.0022), y0 + 0.006 + i * 0.0103, -0.024) for i in range(n)]), "FAST")
    return r

def receiver():
    c = coll(ID + "_base")
    o = []
    A = M["alu"]
    P = M["poly"]
    act = lathe("cajon", [(0.0, 0.0176), (0.225, 0.0176)], c, M["steel"], segs=28, angle=30)
    cut(act, cutters("c_ventana", c, (0.03, 0.07, 0.018), [(0.018, 0.088, 0.006)]))
    o.append(act)
    o.append(lathe("anillo_tope", [(0.225, 0.019), (0.236, 0.019)], c, M["steel"], segs=24))
    # chasis de aluminio: lomo con riel continuo (cajón + guardamanos) y laterales planos
    o.append(prism("chasis", [(0.27, -0.002), (0.27, -0.062), (0.0, -0.062), (-0.03, -0.05), (-0.03, -0.002)], 0.05, c, A,
                   bevel=0.0025, angle=30))
    for y in (0.03, 0.2):
        o.append(box("pilar_riel", (0.014, 0.022, 0.012), (0, y, 0.021), c, A, bevel=0.0008))
    gu = prism("guardamanos", [(0.6, 0.026), (0.6, -0.046), (0.268, -0.054), (0.262, -0.03), (0.262, 0.026)], 0.054, c, A, bevel=0.009, angle=30)
    cut(gu, cutters("c_ventilacion", c, (0.08, 0.038, 0.02), [(0, 0.315 + k * 0.052, -0.012) for k in range(5)]), "FAST")
    o.append(gu)
    o.append(_rail("riel", c, 0.01, 0.6, 0.0285))
    o.append(_rail("riel_der", c, 0.4, 0.58, 0.0313, side=1))
    o.append(_rail("riel_izq", c, 0.4, 0.58, 0.0313, side=-1))
    o.append(_rail("riel_abajo", c, 0.42, 0.59, -0.0555, side=0))
    for y in (0.27, 0.56):
        for sx in (-1, 1):
            o.append(cyl("tornillo_guardamanos", 0.003, 0.002, (sx * 0.029, y, 0.006), c, M["steel"], axis="X", segs=10))
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0118), (-0.02, 0.0118), (-0.03, 0.009), (-0.034, 0.0)], c, M["steel"], segs=20))
    o.append(box("seguro", (0.006, 0.014, 0.008), (0.0, -0.01, 0.0185), c, P, bevel=0.0015))
    o.append(box("marca_safe", (0.0035, 0.003, 0.0004), (0.0, -0.006, 0.0226), c, M["white"], bevel=0.0))
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.0094), (0.19, 0.0094)], c, M["steel_bright"], segs=16))
    bolt.append(tube("manija_cerrojo", [(0.008, 0.03, 0.004), (0.036, 0.028, -0.006), (0.05, 0.024, -0.02)], 0.0043, c, M["steel"]))
    bolt.append(lathe("perilla_cerrojo", [(-0.014, 0.0), (-0.013, 0.008), (-0.005, 0.0125), (0.007, 0.0125), (0.013, 0.008), (0.014, 0.0)], c, P, segs=18, axis="Z", loc=(0.056, 0.023, -0.034)))
    o.extend(bolt)
    # empuñadura de polímero con apoyo del pulgar
    grip = [(-0.004, -0.062), (-0.016, -0.14), (-0.026, -0.154), (-0.062, -0.155), (-0.068, -0.135), (-0.058, -0.09),
            (-0.07, -0.064), (-0.035, -0.058)]
    o.append(prism("empunadura", grip, 0.034, c, P, bevel=0.0055, angle=25))
    o.append(prism("apoyo_pulgar", [(-0.028, -0.062), (-0.066, -0.062), (-0.07, -0.072), (-0.03, -0.074)], 0.046, c, P, bevel=0.004, angle=25))
    # bisagra y culata esqueleto plegable de aluminio
    o.append(box("bisagra", (0.044, 0.024, 0.05), (0, -0.044, -0.03), c, A, bevel=0.003))
    for zz in (-0.012, -0.048):
        o.append(cyl("perno_bisagra", 0.0055, 0.05, (0, -0.044, zz), c, M["steel"], axis="X", segs=12))
    o.append(box("boton_plegado", (0.004, 0.012, 0.012), (0.024, -0.044, -0.03), c, M["steel"], bevel=0.001))
    sk = prism("culata", [(-0.056, -0.004), (-0.3, -0.004), (-0.3, -0.12), (-0.25, -0.12), (-0.11, -0.072), (-0.056, -0.058)],
               0.032, c, A, bevel=0.004, angle=30)
    cut(sk, prism("c_hueco", [(-0.085, -0.02), (-0.27, -0.02), (-0.27, -0.098), (-0.235, -0.098), (-0.105, -0.058), (-0.085, -0.048)], 0.08, c, A))
    o.append(sk)
    o.append(_rail("riel_culata", c, -0.26, -0.13, -0.122, side=0))
    o.append(prism("carrillera", [(-0.07, 0.0), (-0.255, 0.0), (-0.258, 0.026), (-0.09, 0.024), (-0.074, 0.014)], 0.038, c, P, bevel=0.005, angle=25))
    for y in (-0.11, -0.22):
        o.append(cyl("poste_carrillera", 0.0035, 0.012, (0, y, -0.006), c, M["steel"], axis="Z", segs=10))
    o.append(cyl("rueda_carrillera", 0.011, 0.007, (0.019, -0.165, -0.01), c, P, axis="X", segs=18))
    o.append(prism("placa_cantonera", [(-0.3, 0.004), (-0.31, 0.004), (-0.31, -0.126), (-0.3, -0.126)], 0.036, c, A, bevel=0.0015))
    o.append(prism("cantonera", [(-0.31, 0.008), (-0.33, 0.006), (-0.332, -0.12), (-0.326, -0.132), (-0.31, -0.13)], 0.042, c, M["rubber"], bevel=0.005, angle=25))
    o.append(cyl("perilla_cantonera", 0.0065, 0.009, (0.02, -0.305, -0.06), c, A, axis="X", segs=14))
    for y, z in ((0.5, -0.06), (-0.29, -0.126)):
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.002), (0, y - 0.006, z - 0.01), (0, y + 0.006, z - 0.01), (0, y + 0.006, z - 0.002)], 0.0017, c, M["steel"], segs=6))
    pozo = box("pozo_cargador", (0.038, 0.098, 0.008), (0, 0.15, -0.063), c, A, bevel=0.0012)
    cut(pozo, cutters("c_pozo", c, (0.03, 0.09, 0.04), [(0, 0.15, -0.063)]), "FAST")
    o.append(pozo)
    o.append(box("reten_cargador", (0.016, 0.008, 0.012), (0, 0.094, -0.07), c, P, bevel=0.0015))
    o.append(tube("guardamonte", [(0, 0.088, -0.062), (0, 0.086, -0.078), (0, 0.072, -0.088), (0, 0.025, -0.087), (0, 0.008, -0.062)], 0.0048, c, A))
    o.append(prism("cola_disparador", [(0.052, -0.06), (0.056, -0.06), (0.0575, -0.072), (0.0535, -0.081), (0.0495, -0.079), (0.052, -0.07)], 0.0065, c, M["steel_bright"], bevel=0.0005))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "Steyr SSG 08 (cajón, chasis de aluminio y culata esqueleto plegable)", [base, bol])
    MARK["Grip"] = Vector((0, 0.03, -0.11))
    MARK["Support"] = Vector((0, 0.45, -0.06))
    MARK["Rail"] = Vector((0, 0.12, 0.031))
    MARK["MagPos"] = Vector((0, 0.15, -0.088))
    MARK["MagWell"] = Vector((0, 0.15, -0.06))
    MARK["Ejection"] = Vector((0.018, 0.088, 0.004))
    MARK["BipodMount"] = Vector((0, 0.56, -0.062))

def barrels():
    for pid, name, L, r0, r1, cal in (("ssg08_barrel_236_308", '23,6" forjado en frío · .308 Win', 23.6, 0.0155, 0.0112, ".308"),
                                      ("ssg08_barrel_20_308", '20" corto · .308 Win', 20.0, 0.0155, 0.0115, ".308"),
                                      ("ssg08_barrel_27_338", '27,2" · .338 Lapua Magnum', 27.2, 0.0165, 0.0122, ".338")):
        c = coll(pid)
        y1 = 0.2 + L * IN
        b = lathe("canon", [(0.23, r0), (0.3, r0), (0.42, r0 * 0.92), (y1 - 0.004, r1), (y1, r1 * 0.85)], c, M["steel"], segs=24, angle=20)
        # martillado en frío: facetas finas visibles en el horneado (anillos suaves)
        th = lathe("rosca", [(y1, r1 * 0.66), (y1 + 0.016, r1 * 0.66)], c, M["steel_bright"], segs=14)
        part(pid, "barrel", name, [join([b, th], pid)], length_in=L, muzzle=[0.0, y1 + 0.016, 0.0])

def muzzles():
    """Freno de boca Steyr (cuerpo cilíndrico con dos filas de puertos laterales y ranuras arriba)."""
    c = coll("ssg08_muzzle_brake")
    br = lathe("freno", [(0.0, 0.0135), (0.005, 0.0145), (0.07, 0.0145), (0.075, 0.012), (0.075, 0.0)], c, M["steel"], segs=20)
    cut(br, cutters("c_puertos", c, (0.04, 0.008, 0.011), [(0, 0.018 + k * 0.012, -0.002) for k in range(4)]))
    cut(br, cutters("c_arriba", c, (0.004, 0.006, 0.02), [(sx * 0.005, 0.024 + k * 0.012, 0.012) for k in range(3) for sx in (-1, 1)]), "FAST")
    cut(br, cutters("c_anima", c, (0.008, 0.2, 0.008), [(0, 0.05, 0)]), "FAST")
    nut = lathe("tuerca", [(-0.006, 0.0148), (0.0, 0.0148)], c, M["steel"], segs=12)
    part("ssg08_muzzle_brake", "muzzle", "Freno de boca Steyr", [join([br, nut], "ssg08_muzzle_brake")], frame="local", length=0.075, suppressed=False)

def mags():
    for pid, name, n, h, w, l in (("ssg08_mag_10", "Cargador SSG 08 de 10 (.308)", 10, 0.075, 0.03, 0.086),
                                  ("ssg08_mag_6", "Cargador SSG 08 de 6 (.338 LM)", 6, 0.07, 0.03, 0.09)):
        c = coll(pid)
        p = []
        y, z0 = 0.15, -0.058
        p.append(box("cargador", (w, l, h), (0, y, z0 - h / 2), c, M["poly"], bevel=0.002))
        for sx in (-1, 1):
            p.append(box("nervio", (0.0015, l * 0.7, h * 0.6), (sx * (w / 2 + 0.0006), y, z0 - h * 0.5), c, M["poly"], bevel=0.0005))
        p.append(box("base_cargador", (w + 0.004, l + 0.005, 0.008), (0, y, z0 - h - 0.004), c, M["poly"], bevel=0.0025))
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
