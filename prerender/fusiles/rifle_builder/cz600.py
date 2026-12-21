"""CZ 600 Range. Referencias: CZ-USA (ficha 07515), Shooting Illustrated («First Look: CZ-USA 600 Range Rifle»),
Outdoor Life («CZ 600 bolt action rifle review», USD 1.199), Rifle Shooter (CZ 600 Plus) y vendedores (Sportsman's:
10 lb, 44,9"; Midwest Gun Works 07515): acción CZ 600 (cajón redondo con dos bases para anillos de 19 mm taladradas,
cerrojo de 60° con seis tetones, seguro de dos posiciones con desbloqueo en la cola), cañón PESADO martillado en frío de
24" roscado 5/8"-24 (6,5 CM), culata de competición de LAMINADO gris/marrón con carrillera regulable sin herramientas,
empuñadura casi vertical y guardamanos ancho y plano, cargador desmontable de polímero de 5, gatillo regulable.
≈ 4,5 kg (10 lb). Marco igual que el RPR: eje del ánima z = 0, +Y hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "cz_600_range"
NAME = "CZ 600 Range"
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
    act = lathe("cajon", [(0.0, 0.0168), (0.208, 0.0168)], c, St, segs=28, angle=30)
    cut(act, cutters("c_ventana", c, (0.03, 0.056, 0.017), [(0.018, 0.084, 0.006)]))
    o.append(act)
    o.append(lathe("anillo_frontal", [(0.208, 0.0178), (0.216, 0.0178)], c, St, segs=24))
    # riel Picatinny de una pieza sobre las bases (la ficha lo vende «drilled & tapped»: lo montamos de serie)
    rail = box("riel", (0.0212, 0.2, 0.0045), (0, 0.1, 0.028), c, M["alu"], bevel=0.0006)
    cut(rail, cutters("c_riel", c, (0.03, 0.0053, 0.0035), [(0, 0.008 + i * 0.0103, 0.0302) for i in range(18)]), "FAST")
    o.append(rail)
    for y in (0.025, 0.18):
        o.append(box("base_riel", (0.014, 0.022, 0.01), (0, y, 0.021), c, St, bevel=0.0006))
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0125), (-0.026, 0.0125), (-0.036, 0.009), (-0.039, 0.0)], c, St, segs=20))
    # seguro en la cola (corredera) con su botón de desbloqueo
    o.append(box("seguro", (0.008, 0.016, 0.004), (0, -0.016, 0.0145), c, St, bevel=0.0008))
    o.append(box("marca_safe", (0.0025, 0.0025, 0.0004), (0, -0.006, 0.0164), c, M["accent"], bevel=0.0))
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.0088), (0.162, 0.0088)], c, M["steel_bright"], segs=16))
    bolt.append(tube("manija_cerrojo", [(0.008, 0.031, 0.006), (0.032, 0.033, -0.004), (0.044, 0.032, -0.016)], 0.0042, c, St))
    bolt.append(lathe("perilla_cerrojo", [(-0.0115, 0.0), (-0.0105, 0.0065), (-0.004, 0.0098), (0.005, 0.0098), (0.0105, 0.0065), (0.0115, 0.0)],
                      c, St, segs=18, axis="Z", loc=(0.046, 0.033, -0.026)))
    o.extend(bolt)

    # --- culata de competición en LAMINADO (zona «madera»: el veteado lo pone el acabado del fusil)
    W = M["wood"]
    o.append(prism("guardamanos", [(0.59, -0.006), (0.59, -0.05), (0.575, -0.058), (0.22, -0.064), (0.205, -0.064), (0.205, -0.004)],
                   0.062, c, W, bevel=0.005, angle=25))
    acc = prism("asiento_accion", [(0.212, 0.003), (0.212, -0.064), (0.03, -0.064), (0.0, -0.058), (-0.012, -0.04), (-0.012, 0.005)],
                0.054, c, W, bevel=0.005, angle=25)
    cut(acc, cutters("c_canal", c, (0.0345, 0.3, 0.03), [(0, 0.1, 0.012)]), "FAST")
    o.append(acc)
    grip = [(0.0, -0.05), (-0.008, -0.14), (-0.016, -0.152), (-0.052, -0.152), (-0.056, -0.14), (-0.05, -0.08),
            (-0.07, -0.056), (-0.035, -0.035), (-0.012, -0.04)]
    o.append(prism("empunadura", grip, 0.036, c, W, bevel=0.006, angle=25))
    o.append(prism("muneca", [(-0.004, 0.005), (-0.004, -0.05), (-0.02, -0.048), (-0.04, -0.03), (-0.055, -0.006), (-0.05, 0.006)],
                   0.048, c, W, bevel=0.006, angle=25))
    butt = [(-0.04, 0.004), (-0.11, -0.004), (-0.305, -0.002), (-0.305, -0.128), (-0.288, -0.13), (-0.2, -0.116),
            (-0.16, -0.092), (-0.07, -0.066), (-0.045, -0.042)]
    o.append(prism("culata", butt, 0.044, c, W, bevel=0.006, angle=25))
    # carrillera regulable: pieza de laminado sobre dos postes con su perilla
    o.append(prism("carrillera", [(-0.11, 0.0), (-0.29, 0.002), (-0.29, 0.026), (-0.13, 0.022), (-0.112, 0.012)], 0.042, c, W,
                   bevel=0.005, angle=25))
    for y in (-0.15, -0.25):
        o.append(cyl("poste_carrillera", 0.004, 0.01, (0, y, -0.002), c, M["steel_bright"], axis="Z", segs=10))
    o.append(cyl("perilla_carrillera", 0.008, 0.01, (-0.027, -0.2, -0.016), c, M["poly"], axis="X", segs=16))
    o.append(prism("cantonera", [(-0.305, 0.0), (-0.328, -0.002), (-0.33, -0.12), (-0.324, -0.132), (-0.305, -0.13)], 0.045, c,
                   M["rubber"], bevel=0.004, angle=25))
    # anclajes: dos adelante, uno atrás
    for y, z in ((0.5, -0.0605), (0.55, -0.0595), (-0.235, -0.12)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, St, axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)],
                      0.0016, c, St, segs=6))
    # fondo: pozo del cargador con el retén adelante, guardamonte de polímero
    pozo = box("pozo_cargador", (0.034, 0.08, 0.008), (0, 0.14, -0.066), c, M["poly"], bevel=0.0012)
    cut(pozo, cutters("c_pozo", c, (0.024, 0.07, 0.04), [(0, 0.14, -0.066)]), "FAST")
    o.append(pozo)
    o.append(box("reten_cargador", (0.012, 0.006, 0.01), (0, 0.096, -0.07), c, M["poly"], bevel=0.0012))
    o.append(tube("guardamonte", [(0, 0.09, -0.065), (0, 0.088, -0.08), (0, 0.072, -0.088), (0, 0.03, -0.088), (0, 0.016, -0.065)],
                  0.0048, c, M["poly"]))
    o.append(prism("cola_disparador", [(0.056, -0.058), (0.06, -0.058), (0.0615, -0.07), (0.057, -0.08), (0.053, -0.078), (0.056, -0.068)],
                   0.0062, c, M["steel_bright"], bevel=0.0005))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "CZ 600 Range (acción y culata de laminado)", [base, bol])
    MARK["Grip"] = Vector((0, -0.03, -0.1))
    MARK["Support"] = Vector((0, 0.42, -0.062))
    MARK["Rail"] = Vector((0, 0.1, 0.0302))
    MARK["MagPos"] = Vector((0, 0.14, -0.085))
    MARK["MagWell"] = Vector((0, 0.14, -0.06))
    MARK["Ejection"] = Vector((0.018, 0.084, 0.004))
    MARK["BipodMount"] = Vector((0, 0.55, -0.074))

def barrels():
    for pid, name, L, r0, r1 in (("cz_barrel_24_65", '24" pesado · 6,5 Creedmoor', 24, 0.0152, 0.0108),
                                 ("cz_barrel_24_308", '24" pesado · .308 Winchester', 24, 0.0152, 0.0108),
                                 ("cz_barrel_20_308", '20" pesado · .308 Winchester', 20, 0.0152, 0.0112)):
        c = coll(pid)
        y1 = 0.165 + L * IN
        b = lathe("canon", [(0.216, r0), (0.3, r0), (0.4, r0 * 0.9), (y1 - 0.004, r1), (y1, r1 * 0.85)], c, M["steel"], segs=24, angle=20)
        th = lathe("rosca", [(y1, r1 * 0.6), (y1 + 0.014, r1 * 0.6)], c, M["steel_bright"], segs=14)
        part(pid, "barrel", name, [join([b, th], pid)], length_in=L, muzzle=[0.0, y1 + 0.014, 0.0])

def mags():
    """Cargador desmontable CZ 600 de polímero (una hilera escalonada), 5 y 10 tiros."""
    for pid, name, n, h in (("cz_mag_5", "Cargador CZ 600 de polímero, 5 tiros", 5, 0.03), ("cz_mag_10", "Cargador CZ 600 de 10 tiros", 10, 0.058)):
        c = coll(pid)
        p = []
        y, z0 = 0.14, -0.058
        p.append(box("cargador", (0.022, 0.068, h), (0, y, z0 - h / 2), c, M["poly"], bevel=0.0015))
        p.append(box("base_cargador", (0.025, 0.072, 0.006), (0, y, z0 - h - 0.003), c, M["poly"], bevel=0.0018))
        p.append(box("estria_base", (0.026, 0.004, 0.003), (0, y - 0.03, z0 - h - 0.003), c, M["poly"], bevel=0.0005))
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
