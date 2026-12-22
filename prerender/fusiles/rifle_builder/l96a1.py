"""Accuracy International L96A1 / PM (Reino Unido; ejército británico desde 1982-85). Referencias (ver la ficha):
Wikipedia («Accuracy International Arctic Warfare»), IMFDB («Accuracy International L96A1») y Sniper Central: el diseño
de Malcolm Cooper. CHASIS de aluminio con el cajón PEGADO y atornillado, y la culata de dos MITADES de polímero verde
oliva atornilladas a los costados (culata de agujero para el pulgar, guardamanos plano y largo), cerrojo de tres tetones
(60°) con manija recta y perilla, cañón pesado de acero inoxidable sin freno, alza y guion de hierro de respaldo, riel
de cola de milano para la montura AI de anillos, cargador de acero de 10, bípode bajo el guardamanos y la mira de fábrica
Schmidt & Bender 6×42 (L13A1; más tarde 3–12×50 L17A1). ≈ 6,5 kg sin mira, 1125–1194 mm según la fuente; cañón de
660 mm (26") según Wikipedia. Medidas aproximadas a partir de fotos. Marco igual que el RPR: eje del ánima z = 0, +Y
hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
import miras
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "l96a1_arctic_warfare"
NAME = "L96A1"
CATEGORY = 2
PARTS = rpr.PARTS
MARK = rpr.MARK
M = None
coll = rpr.coll
part = rpr.part

def receiver():
    c = coll(ID + "_base")
    o = []
    St, A = M["steel"], M["alu"]
    act = lathe("cajon", [(0.0, 0.0172), (0.22, 0.0172)], c, St, segs=28, angle=30)
    cut(act, cutters("c_ventana", c, (0.03, 0.06, 0.017), [(0.018, 0.085, 0.006)]))
    o.append(act)
    o.append(lathe("anillo_tope", [(0.22, 0.0188), (0.23, 0.0188)], c, St, segs=24))
    # riel de cola de milano (montura AI de anillos) sobre el cajón
    o.append(box("riel_cola_milano", (0.016, 0.19, 0.006), (0, 0.11, 0.0195), c, St, bevel=0.0012))
    o.append(box("alza", (0.012, 0.018, 0.012), (0, 0.006, 0.026), c, St, bevel=0.0012))
    o.append(box("hoja_alza", (0.009, 0.004, 0.01), (0, 0.004, 0.036), c, St, bevel=0.0006))
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0128), (-0.024, 0.0128), (-0.034, 0.0098), (-0.038, 0.0)], c, St, segs=20))
    o.append(box("seguro", (0.005, 0.018, 0.007), (0.0148, -0.006, 0.011), c, St, bevel=0.0008))
    o.append(box("marca_safe", (0.0004, 0.003, 0.0014), (0.0174, 0.002, 0.0145), c, M["white"], bevel=0.0))
    bolt = [lathe("cerrojo", [(0.02, 0.009), (0.17, 0.009)], c, M["steel_bright"], segs=16)]
    bolt.append(tube("manija_cerrojo", [(0.008, 0.03, 0.004), (0.04, 0.03, -0.004), (0.056, 0.03, -0.012)], 0.0044, c, St))
    bolt.append(lathe("perilla_cerrojo", [(-0.011, 0.0), (-0.0105, 0.007), (-0.004, 0.0105), (0.004, 0.0105), (0.0105, 0.007), (0.011, 0.0)],
                      c, M["poly"], segs=18, axis="X", loc=(0.062, 0.03, -0.014)))
    o.extend(bolt)

    # --- chasis de aluminio + culata de dos mitades de polímero (zona «culata»)
    S = M["stock"]
    o.append(prism("chasis", [(0.6, -0.012), (0.6, -0.03), (0.0, -0.03), (-0.04, -0.02), (-0.04, -0.004), (0.0, -0.002)], 0.03, c, A,
                   bevel=0.0015, angle=30))
    fore = [(0.62, -0.002), (0.62, -0.052), (0.605, -0.064), (0.26, -0.068), (0.225, -0.068), (0.205, -0.03), (0.205, -0.002)]
    fe = prism("guardamanos", fore, 0.056, c, S, bevel=0.005, angle=25)
    cut(fe, cutters("c_canal", c, (0.036, 0.43, 0.04), [(0, 0.415, 0.014)]), "FAST")
    o.append(fe)
    for y in (0.3, 0.4, 0.5):                                     # tornillos que unen las mitades al chasis
        for sx in (-1, 1):
            o.append(cyl("tornillo_mitad", 0.0035, 0.002, (sx * 0.0285, y, -0.03), c, St, axis="X", segs=10))
    acc = prism("asiento_accion", [(0.212, 0.002), (0.212, -0.034), (-0.012, -0.034), (-0.012, 0.004)], 0.058, c, S, bevel=0.004, angle=25)
    cut(acc, cutters("c_canal2", c, (0.036, 0.25, 0.034), [(0, 0.1, 0.012)]), "FAST")
    o.append(acc)
    # culata de agujero para el pulgar: empuñadura casi vertical cerrada abajo por la barra que va hasta la punta
    butt = [(-0.012, 0.006), (-0.06, 0.006), (-0.1, -0.004), (-0.3, -0.006), (-0.3, -0.14), (-0.28, -0.146), (-0.1, -0.15),
            (-0.03, -0.15), (-0.008, -0.14), (0.01, -0.06), (0.0, -0.034)]
    bt = prism("culata", butt, 0.044, c, S, bevel=0.0055, angle=25)
    cut(bt, prism("c_pulgar", [(-0.034, -0.036), (-0.095, -0.03), (-0.115, -0.06), (-0.11, -0.124), (-0.052, -0.13), (-0.04, -0.1)],
                  0.08, c, S))
    o.append(bt)
    o.append(prism("carrillera", [(-0.11, -0.002), (-0.285, -0.004), (-0.285, 0.018), (-0.13, 0.016)], 0.04, c, S, bevel=0.005, angle=25))
    for y in (-0.15, -0.24):
        o.append(cyl("tornillo_mitad", 0.0035, 0.002, (0.0222, y, -0.06), c, St, axis="X", segs=10))
    # cantonera con separadores y la púa de apoyo trasera (monopié) plegada bajo la culata
    o.append(prism("separadores", [(-0.3, -0.004), (-0.314, -0.004), (-0.314, -0.14), (-0.3, -0.14)], 0.04, c, M["poly"], bevel=0.0015))
    o.append(prism("cantonera", [(-0.314, 0.004), (-0.334, 0.002), (-0.336, -0.13), (-0.33, -0.142), (-0.314, -0.14)], 0.045, c,
                   M["rubber"], bevel=0.005, angle=25))
    o.append(lathe("pua_trasera", [(0.0, 0.004), (0.06, 0.004), (0.068, 0.0)], c, St, segs=10, loc=(0, -0.29, -0.154)))
    pozo = box("pozo_cargador", (0.036, 0.082, 0.008), (0, 0.142, -0.07), c, A, bevel=0.0012)
    cut(pozo, cutters("c_pozo", c, (0.026, 0.074, 0.04), [(0, 0.142, -0.07)]), "FAST")
    o.append(pozo)
    o.append(box("reten_cargador", (0.014, 0.006, 0.012), (0, 0.096, -0.075), c, A, bevel=0.0012))
    o.append(tube("guardamonte", [(0, 0.09, -0.066), (0, 0.088, -0.082), (0, 0.072, -0.09), (0, 0.03, -0.089), (0, 0.014, -0.066)],
                  0.0046, c, A))
    o.append(prism("cola_disparador", [(0.056, -0.056), (0.06, -0.056), (0.0615, -0.07), (0.0575, -0.081), (0.0535, -0.079), (0.056, -0.068)],
                   0.0065, c, M["steel_bright"], bevel=0.0005))
    for y, z in ((0.54, -0.066), (-0.22, -0.15)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, St, axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)],
                      0.0016, c, St, segs=6))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "L96A1 (chasis de aluminio y culata de dos mitades)", [base, bol])
    MARK["Grip"] = Vector((0, -0.02, -0.1))
    MARK["Support"] = Vector((0, 0.42, -0.06))
    MARK["Rail"] = Vector((0, 0.11, 0.0225))
    MARK["MagPos"] = Vector((0, 0.142, -0.092))
    MARK["MagWell"] = Vector((0, 0.142, -0.066))
    MARK["Ejection"] = Vector((0.018, 0.085, 0.004))
    MARK["BipodMount"] = Vector((0, 0.56, -0.07))

def barrels():
    pid, name, L = "l96_barrel_26_308", '26" pesado inoxidable · 7,62×51 NATO', 26
    c = coll(pid)
    y1 = 0.17 + L * IN
    ob = [lathe("canon", [(0.23, 0.0158), (0.3, 0.0158), (0.42, 0.0142), (y1 - 0.004, 0.0118), (y1, 0.0102)], c, M["steel_bright"],
                segs=24, angle=20)]
    ob.append(box("base_guion", (0.016, 0.026, 0.008), (0, y1 - 0.02, 0.013), c, M["steel"], bevel=0.001))
    ob.append(box("guion", (0.003, 0.005, 0.012), (0, y1 - 0.016, 0.022), c, M["steel"], bevel=0.0004))
    ob.append(lathe("capucha_guion", [(y1 - 0.03, 0.013), (y1 - 0.006, 0.013)], c, M["steel"], segs=14, loc=(0, 0, 0.018)))
    part(pid, "barrel", name, [join(ob, pid)], length_in=L, muzzle=[0.0, y1, 0.0])

def mags():
    c = coll("l96_mag_10")
    y, z0, h = 0.142, -0.062, 0.064
    p = [box("cargador", (0.024, 0.072, h), (0, y, z0 - h / 2), c, M["steel"], bevel=0.0012)]
    for sx in (-1, 1):
        p.append(box("nervio", (0.0015, 0.05, h * 0.7), (sx * 0.0122, y, z0 - h * 0.5), c, M["steel"], bevel=0.0005))
    p.append(box("base_cargador", (0.027, 0.076, 0.006), (0, y, z0 - h - 0.003), c, M["steel"], bevel=0.0016))
    part("l96_mag_10", "mag", "Cargador AI de acero, 10 tiros", [join(p, "l96_mag_10")], rounds=10)

def optics():
    # Schmidt & Bender 6×42 (L13A1), de serie: tubo de 30 mm, torretas bajas, montura AI de anillos
    miras.fija("l96_scope_sb6x42", "Schmidt & Bender 6×42 (de fábrica)", [6.0, 6.0], 0.015, 0.0235, 0.021, 0.33, 0.065, 0.048,
               torreta="tactica", montura="anillos", anillos_sep=0.1)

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
