"""Steyr SSG 69 (Scharfschützengewehr 69, Ejército de Austria). Referencias: Steyr Mannlicher (ficha SSG 69 PI/PII),
Wikipedia («Steyr SSG 69»), Modern Firearms y manual del Bundesheer: cajón cilíndrico con la cola de milano «Steyr»
larga arriba, cerrojo de seis tetones TRASEROS (60°), cañón pesado de 650 mm martillado en frío (se ven las espirales del
martillado), estrías 1:12" (.308), alza y guion de fábrica, culata de material sintético (Cycolac/ABS) en VERDE con
separadores de largo, riel bajo el guardamanos, cargador ROTATIVO de 5 (tambor Schönauer de plástico translúcido; uno de
10 en caja opcional), gatillo de dos tiempos. Mira de FÁBRICA: Kahles ZF 69 6×42 con tambor de distancias 100–800 m en
montura de garras. ≈ 4,0 kg sin mira, 1140 mm. Marco igual que el RPR."""
import bpy, math
from mathutils import Vector
import lib
import rpr
import miras
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "steyr_ssg_69"
NAME = "Steyr SSG 69"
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
    act = lathe("cajon", [(0.0, 0.0168), (0.225, 0.0168)], c, St, segs=28, angle=30)
    cut(act, cutters("c_ventana", c, (0.03, 0.06, 0.017), [(0.018, 0.09, 0.006)]))
    o.append(act)
    # cola de milano Steyr: lomo largo con su ranura (la montura de garras del ZF 69 muerde acá)
    lomo = box("cola_milano", (0.018, 0.2, 0.006), (0, 0.11, 0.0185), c, St, bevel=0.0008)
    cut(lomo, cutters("c_fino", c, (0.004, 0.21, 0.002), [(s * 0.0075, 0.11, 0.0215) for s in (-1, 1)]), "FAST")
    o.append(lomo)
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0128), (-0.03, 0.0128), (-0.04, 0.0092), (-0.044, 0.0)], c, St, segs=20))
    o.append(box("seguro", (0.004, 0.012, 0.008), (0.0155, -0.008, 0.01), c, St, bevel=0.0007))
    o.append(box("marca_safe", (0.0004, 0.003, 0.0014), (0.0175, -0.0005, 0.0125), c, M["white"], bevel=0.0))
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.009), (0.17, 0.009)], c, M["steel_bright"], segs=16))
    # manija atrás (tetones traseros): baja casi recta, con bola
    bolt.append(tube("manija_cerrojo", [(0.006, -0.012, 0.002), (0.03, -0.014, -0.008), (0.04, -0.014, -0.022)], 0.0042, c, St))
    bolt.append(lathe("perilla_cerrojo", [(-0.0105, 0.0), (-0.009, 0.0068), (-0.002, 0.0098), (0.005, 0.0098), (0.0095, 0.0065), (0.0105, 0.0)],
                      c, M["poly"], segs=18, axis="Z", loc=(0.042, -0.014, -0.031)))
    o.extend(bolt)

    # --- culata sintética (zona «culata»: el verde lo pone el acabado), separadores, riel bajo el guardamanos
    S = M["stock"]
    o.append(prism("guardamanos", [(0.6, -0.004), (0.6, -0.034), (0.585, -0.042), (0.32, -0.054), (0.22, -0.058), (0.22, -0.002)],
                   0.048, c, S, bevel=0.005, angle=25))
    acc = prism("asiento_accion", [(0.228, 0.003), (0.228, -0.06), (0.04, -0.06), (0.0, -0.056), (-0.014, -0.04), (-0.014, 0.004)],
                0.05, c, S, bevel=0.005, angle=25)
    cut(acc, cutters("c_canal", c, (0.0345, 0.3, 0.03), [(0, 0.11, 0.012)]), "FAST")
    o.append(acc)
    o.append(prism("muneca", [(-0.006, 0.004), (-0.006, -0.05), (-0.03, -0.05), (-0.06, -0.03), (-0.08, -0.006), (-0.07, 0.006)],
                   0.042, c, S, bevel=0.006, angle=25))
    grip = [(-0.006, -0.05), (-0.02, -0.112), (-0.03, -0.126), (-0.068, -0.122), (-0.07, -0.1), (-0.06, -0.068), (-0.075, -0.045), (-0.045, -0.03)]
    o.append(prism("empunadura", grip, 0.036, c, S, bevel=0.007, angle=25))
    butt = [(-0.06, 0.006), (-0.12, 0.012), (-0.27, 0.006), (-0.3, -0.004), (-0.3, -0.122), (-0.28, -0.126), (-0.1, -0.07), (-0.07, -0.05)]
    o.append(prism("culata", butt, 0.042, c, S, bevel=0.007, angle=25))
    for k in range(2):
        x0 = -0.3 - k * 0.01
        o.append(prism("separador", [(x0, -0.003), (x0 - 0.01, -0.003), (x0 - 0.01, -0.12), (x0, -0.12)], 0.041, c, S, bevel=0.0015))
    o.append(prism("cantonera", [(-0.32, -0.002), (-0.336, -0.004), (-0.338, -0.112), (-0.333, -0.124), (-0.32, -0.122)], 0.043, c,
                   M["rubber"], bevel=0.004, angle=25))
    o.append(box("riel_guardamanos", (0.014, 0.16, 0.005), (0, 0.48, -0.0565), c, M["alu"], bevel=0.0008))
    for y, z in ((0.535, -0.059), (-0.22, -0.112)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, St, axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)],
                      0.0016, c, St, segs=6))
    # fondo: pozo del tambor, guardamonte de plástico grande (entra con guante) y cola del disparador
    pozo = box("pozo_cargador", (0.032, 0.05, 0.006), (0, 0.142, -0.062), c, St, bevel=0.001)
    cut(pozo, cutters("c_pozo", c, (0.026, 0.044, 0.04), [(0, 0.142, -0.062)]), "FAST")
    o.append(pozo)
    o.append(tube("guardamonte", [(0, 0.1, -0.058), (0, 0.098, -0.08), (0, 0.075, -0.09), (0, 0.025, -0.088), (0, 0.012, -0.06)],
                  0.005, c, M["poly"]))
    o.append(prism("cola_disparador", [(0.058, -0.055), (0.062, -0.055), (0.064, -0.07), (0.059, -0.082), (0.055, -0.08), (0.058, -0.068)],
                   0.006, c, M["steel_bright"], bevel=0.0005))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "Steyr SSG 69 (cajón y culata sintética)", [base, bol])
    MARK["Grip"] = Vector((0, -0.035, -0.09))
    MARK["Support"] = Vector((0, 0.42, -0.05))
    MARK["Rail"] = Vector((0, 0.11, 0.0215))
    MARK["MagPos"] = Vector((0, 0.142, -0.07))
    MARK["MagWell"] = Vector((0, 0.142, -0.058))
    MARK["Ejection"] = Vector((0.018, 0.09, 0.004))
    MARK["BipodMount"] = Vector((0, 0.5, -0.062))

def barrels():
    # 650 mm pesado martillado en frío con ALZA y GUION de fábrica; espirales del martillado sólo en la alta
    for pid, name, L, r0, r1 in (("ssg_barrel_650_308", '650 mm pesado · .308 Winchester', 25.6, 0.0142, 0.0108),
                                 ("ssg_barrel_600_308", '600 mm PII · .308 Winchester', 23.6, 0.0142, 0.0112)):
        c = coll(pid)
        y1 = 0.175 + L * IN
        ob = [lathe("canon", [(0.225, r0), (0.3, r0), (0.4, r0 * 0.9), (y1 - 0.003, r1), (y1, r1 * 0.86)], c, M["steel"], segs=24, angle=20)]
        for k in range(18):
            yk = 0.42 + k * (y1 - 0.45) / 18
            rk = r0 * 0.9 + (r1 - r0 * 0.9) * (yk - 0.4) / (y1 - 0.4) + 0.00022
            ob.append(lathe("estria_martillado", [(yk, rk), (yk + 0.002, rk)], c, M["steel"], segs=24))
        ob.append(box("alza", (0.014, 0.012, 0.008), (0, 0.3, r0 + 0.003), c, M["steel"], bevel=0.001))
        ob.append(box("guion_base", (0.01, 0.02, 0.006), (0, y1 - 0.025, r1 + 0.002), c, M["steel"], bevel=0.001))
        ob.append(box("guion", (0.0025, 0.004, 0.01), (0, y1 - 0.025, r1 + 0.009), c, M["steel"], bevel=0.0004))
        part(pid, "barrel", name, [join(ob, pid)], length_in=L, muzzle=[0.0, y1, 0.0])

def mags():
    c = coll("ssg_mag_5")
    p = [lathe("tambor", [(0.0, 0.0215), (0.034, 0.0215)], c, M["poly"], segs=22, axis="X",
               loc=(-0.017, 0.142, -0.038))]
    p.append(box("tapa_tambor", (0.03, 0.046, 0.004), (0, 0.142, -0.06), c, M["poly"], bevel=0.0008))
    p.append(box("lengueta", (0.012, 0.01, 0.006), (0, 0.118, -0.064), c, M["poly"], bevel=0.0008))
    part("ssg_mag_5", "mag", "Cargador rotativo Steyr de 5", [join(p, "ssg_mag_5")], rounds=5)
    c = coll("ssg_mag_10")
    p = [box("cargador", (0.024, 0.074, 0.06), (0, 0.142, -0.088), c, M["poly"], bevel=0.0015)]
    p.append(box("base_cargador", (0.027, 0.078, 0.006), (0, 0.142, -0.121), c, M["poly"], bevel=0.0015))
    part("ssg_mag_10", "mag", "Cargador recto Steyr de 10", [join(p, "ssg_mag_10")], rounds=10)

def optics():
    # Kahles ZF 69 6×42: tubo de 26 mm, campana de 42 mm, tambor de distancias 1..8 (×100 m), montura de garras
    miras.fija("ssg_scope_zf69", "Kahles ZF 69 6×42 (de fábrica)", [6.0, 6.0], 0.013, 0.0245, 0.019, 0.315, 0.06, 0.042,
               torreta="bdc", montura="garras", anillos_sep=0.11)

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
