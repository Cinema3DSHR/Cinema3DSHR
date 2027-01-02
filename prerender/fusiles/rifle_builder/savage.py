"""Savage 110 Elite Precision — modelo liviano (bisel + normales endurecidas). Referencias: ficha de Savage Arms y reseñas de
American Rifleman, Guns & Ammo y Gun Tests: cajón redondo 110 de acción corta con riel Picatinny de 20 MOA de una pieza,
cañón de acero inoxidable de 26" (contorno Palma) con rosca 5/8"-24 y freno de boca autoalineable, chasis de aluminio MDT ACC
(guardamanos en U con riel ARCA-Swiss todo el largo, culata con largo y carrillera ajustables, empuñadura inclinada),
cargador AICS de 10 tiros (6,5 Creedmoor), gatillo AccuTrigger, manija de cerrojo con perilla redonda, seguro en la cola del
cajón. Marco igual que el RPR (eje del ánima en z = 0, +Y hacia la boca, parte trasera del cajón en y = 0): así las miras, los
accesorios de boca, los cargadores y las piezas internas del RPR se reutilizan tal cual (se les cambia el prefijo a «sav_»).
Mide ≈ 1,09 m con el cañón de 26" y pesa 5,7 kg sin mira (12,6 lb de la ficha)."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "savage_110_elite_precision"
NAME = "Savage 110 Elite Precision"
CATEGORY = 1
PARTS = rpr.PARTS
MARK = rpr.MARK
M = None
coll = rpr.coll
part = rpr.part

# ------------------------------------------------------------------------------------------------ cajón y chasis
def receiver():
    c = coll(ID + "_base")
    o = []
    # cajón 110 (cilíndrico, acero) con la ventana de expulsión a la derecha y el anillo del cañón (tuerca)
    act = lathe("cajon", [(0.0, 0.0172), (0.19, 0.0172), (0.196, 0.0195), (0.204, 0.0195), (0.206, 0.0172), (0.222, 0.0172)], c, M["steel"], segs=28, angle=30)
    win = cutters("c_ventana", c, (0.03, 0.05, 0.016), [(0.018, 0.075, 0.006)])
    cut(act, win)
    o.append(act)
    tuerca = lathe("tuerca_canon", [(0.207, 0.0222), (0.224, 0.0222)], c, M["steel_bright"], segs=24)
    o.append(tuerca)
    muescas = cutters("c_muesca", c, (0.004, 0.004, 0.0035), [(0.0, 0.207, 0.022), (0.0, 0.224, 0.022), (0.022, 0.207, 0.0), (-0.022, 0.207, 0.0)])
    cut(tuerca, muescas, "FAST")
    # riel Picatinny de 20 MOA (una pieza) con sus ranuras y dos pilares que lo apoyan en el cajón
    rail = box("riel", (0.0212, 0.2, 0.0045), (0, 0.105, 0.0285), c, M["alu"], bevel=0.0006)
    rail.rotation_euler = (math.radians(-0.33), 0, 0)
    teeth = cutters("c_riel", c, (0.03, 0.0053, 0.0035), [(0, 0.012 + i * 0.0103, 0.0307) for i in range(19)])
    cut(rail, teeth, "FAST")
    o.append(rail)
    for y in (0.03, 0.18):
        o.append(box("pilar_riel", (0.014, 0.022, 0.0105), (0, y, 0.0217), c, M["alu"], bevel=0.0006))
    # cola del cajón: cubierta del cerrojo con el indicador de armado (rojo) y el seguro de tres posiciones a la derecha
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0128), (-0.02, 0.0128), (-0.03, 0.0105), (-0.034, 0.0)], c, M["steel"], segs=20, loc=(0, 0.001, 0.0)))
    o.append(cyl("indicador_armado", 0.0026, 0.004, (0.0, -0.0345, 0.0), c, M["accent"], axis="Y", segs=10))
    o.append(box("seguro", (0.006, 0.02, 0.0065), (0.0155, 0.002, 0.0125), c, M["steel_bright"], bevel=0.0008))
    o.append(box("traba_seguro", (0.003, 0.006, 0.005), (0.0195, 0.008, 0.0125), c, M["steel"], bevel=0.0005))
    # cerrojo, manija y perilla redonda táctica
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.0095), (0.17, 0.0095)], c, M["steel_bright"], segs=16))
    bolt.append(tube("manija_cerrojo", [(0.008, 0.04, 0.004), (0.036, 0.036, -0.004), (0.05, 0.033, -0.013)], 0.0045, c, M["steel"]))
    bolt.append(lathe("perilla_cerrojo", [(-0.0135, 0.0), (-0.0125, 0.0075), (-0.006, 0.0118), (0.006, 0.0118), (0.0125, 0.0075), (0.0135, 0.0)], c, M["steel"], segs=18, axis="X", loc=(0.0605, 0.033, -0.0165)))
    o.extend(bolt)
    # palanca de traba del cerrojo (izquierda, atrás de la ventana)
    o.append(box("traba_cerrojo", (0.005, 0.014, 0.007), (-0.0178, 0.018, -0.002), c, M["steel_bright"], bevel=0.0008))
    # --- chasis MDT ACC (aluminio): paredes y piso en U alrededor del cajón y del guardamanos
    for s in (-1, 1):
        w = box("pared_cajon", (0.007, 0.245, 0.056), (s * 0.0225, 0.0925, -0.018), c, M["alu"], bevel=0.0015)
        o.append(w)
        w2 = box("pared_guardamanos", (0.007, 0.305, 0.052), (s * 0.0215, 0.3675, -0.02), c, M["alu"], bevel=0.0015)
        ys = [0.255 + i * 0.045 for i in range(6)]
        cut(w2, cutters("c_mlok", c, (0.012, 0.03, 0.007), [(s * 0.0215, y, -0.02) for y in ys]), "FAST")
        o.append(w2)
        o.append(cyl("qd_guardamanos", 0.0068, 0.0045, (s * 0.0262, 0.495, -0.025), c, M["steel"], axis="X", segs=12))
        o.append(cyl("qd_empunadura", 0.0068, 0.0045, (s * 0.0262, 0.035, -0.008), c, M["steel"], axis="X", segs=12))
    piso = box("piso_cajon", (0.05, 0.245, 0.012), (0, 0.0925, -0.04), c, M["alu"], bevel=0.0015)
    cut(piso, cutters("c_pozo", c, (0.028, 0.072, 0.03), [(0, 0.1375, -0.04)]), "FAST")
    cut(piso, cutters("c_gatillo", c, (0.022, 0.034, 0.03), [(0, 0.06, -0.04)]), "FAST")
    o.append(piso)
    o.append(box("asiento_cajon", (0.036, 0.2, 0.016), (0, 0.105, -0.025), c, M["alu"], bevel=0.0012))
    piso_g = box("piso_guardamanos", (0.05, 0.305, 0.012), (0, 0.3675, -0.04), c, M["alu"], bevel=0.0015)
    o.append(piso_g)
    # riel ARCA-Swiss en todo el guardamanos (ranuras transversales)
    arca = box("riel_arca", (0.038, 0.32, 0.007), (0, 0.36, -0.0495), c, M["alu"], bevel=0.0008)
    cut(arca, cutters("c_arca", c, (0.05, 0.0035, 0.0028), [(0, 0.215 + i * 0.0205, -0.0525) for i in range(15)]), "FAST")
    o.append(arca)
    # pozo del cargador AICS acampanado + palanca del retén
    pozo = box("pozo_cargador", (0.038, 0.085, 0.036), (0, 0.1375, -0.058), c, M["alu"], bevel=0.0015)
    labio = box("labio_pozo", (0.046, 0.094, 0.006), (0, 0.1375, -0.073), c, M["alu"], bevel=0.0012)
    boca = cutters("c_boca_pozo", c, (0.027, 0.073, 0.06), [(0, 0.1375, -0.06)])
    cut(pozo, boca, "FAST")
    labio_c = cutters("c_boca_labio", c, (0.027, 0.073, 0.02), [(0, 0.1375, -0.073)])
    cut(labio, labio_c, "FAST")
    o += [pozo, labio]
    o.append(box("reten_cargador", (0.011, 0.018, 0.014), (0, 0.192, -0.056), c, M["steel"], bevel=0.0012))
    # guardamonte, cuerpo del AccuTrigger y cola del disparador con su palanquita interior
    o.append(tube("guardamonte", [(0, 0.092, -0.047), (0, 0.092, -0.07), (0, 0.075, -0.077), (0, 0.035, -0.074), (0, 0.022, -0.05)], 0.004, c, M["alu"]))
    o.append(box("caja_gatillo", (0.014, 0.05, 0.016), (0, 0.045, -0.026), c, M["steel"], bevel=0.0012))
    o.append(prism("cola_disparador", [(0.058, -0.034), (0.062, -0.034), (0.0635, -0.056), (0.0595, -0.067), (0.055, -0.065), (0.058, -0.054)], 0.0075, c, M["steel_bright"], bevel=0.0005))
    o.append(box("palanca_accutrigger", (0.003, 0.003, 0.012), (0, 0.0595, -0.045), c, M["accent"], bevel=0.0003))
    # tornillos del chasis
    for s in (-1, 1):
        for y in (0.03, 0.1, 0.17, 0.235, 0.3, 0.46):
            o += rpr.screw(c, "tornillo_chasis", (s * 0.0265, y, 0.0 if y < 0.25 else -0.034), axis="X", r=0.0028, head=0.0014)
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "Savage 110 Elite Precision (cajón, chasis MDT ACC)", [base, bol])
    MARK["Grip"] = Vector((0, 0.04, -0.09))
    MARK["Support"] = Vector((0, 0.4, -0.05))
    MARK["Rail"] = Vector((0, 0.1, 0.0307))
    MARK["MagPos"] = Vector((0, 0.137, -0.078))
    MARK["Ejection"] = Vector((0.018, 0.095, 0.004))
    MARK["BipodMount"] = Vector((0, 0.5, -0.0545))
    MARK["MagWell"] = Vector((0, 0.138, -0.05))

# ------------------------------------------------------------------------------------------------ empuñaduras
def grips():
    c = coll("sav_grip_std")
    g = prism("empunadura", [(0.002, -0.046), (0.032, -0.046), (0.03, -0.075), (0.024, -0.105), (0.014, -0.138), (-0.01, -0.148),
                             (-0.03, -0.143), (-0.026, -0.1), (-0.016, -0.065)], 0.03, c, M["poly"], bevel=0.003, angle=25)
    dedos = cutters("c_dedos", c, (0.04, 0.004, 0.006), [(0, 0.0295 - 0.0028 * i * 0.0, -0.08 - 0.014 * i) for i in range(3)])
    cut(g, dedos, "FAST")
    part("sav_grip_std", "grip", "Empuñadura MDT inclinada (de serie)", [g])
    c = coll("sav_grip_vert")
    g = prism("empunadura_vertical", [(0.003, -0.046), (0.034, -0.046), (0.033, -0.08), (0.031, -0.14), (0.026, -0.153),
                                       (-0.006, -0.153), (-0.012, -0.12), (-0.012, -0.08), (-0.006, -0.06)], 0.032, c, M["poly"], bevel=0.003, angle=25)
    shelf = box("apoyo_pulgar", (0.036, 0.03, 0.006), (0.0, 0.0, -0.05), c, M["poly"])
    part("sav_grip_vert", "grip", "Empuñadura vertical de tiro", [join([g, shelf], "grip_v")])

# ------------------------------------------------------------------------------------------------ culatas
def stocks():
    c = coll("sav_stock_acc")
    p = []
    p.append(box("interfaz_chasis", (0.046, 0.026, 0.05), (0, -0.043, -0.018), c, M["alu"], bevel=0.0015))
    p.append(prism("culata_lomo", [(-0.056, -0.002), (-0.285, -0.002), (-0.296, -0.008), (-0.296, -0.032), (-0.056, -0.04)], 0.034, c, M["alu"], bevel=0.002))
    p.append(prism("carrillera", [(-0.12, -0.002), (-0.28, -0.002), (-0.28, 0.026), (-0.135, 0.026)], 0.036, c, M["poly"], bevel=0.0035))
    for y in (-0.16, -0.245):
        p.append(cyl("carrillera_poste", 0.0042, 0.026, (0, y, 0.0), c, M["steel_bright"], axis="Z", segs=10))
        p.append(cyl("carrillera_perilla", 0.0085, 0.006, (0, y, 0.0125), c, M["rubber"], axis="Z", segs=14))
    p.append(prism("culata_inferior", [(-0.07, -0.04), (-0.296, -0.108), (-0.296, -0.124), (-0.06, -0.052)], 0.028, c, M["alu"], bevel=0.002))
    for s in (-1, 1):
        p.append(cyl("varilla_largo", 0.0042, 0.07, (s * 0.011, -0.3, -0.055), c, M["steel_bright"], axis="Y", segs=10))
    p.append(prism("cantonera", [(-0.296, 0.026), (-0.322, 0.026), (-0.322, -0.13), (-0.296, -0.13)], 0.038, c, M["rubber"], bevel=0.004))
    p.append(cyl("perilla_largo", 0.007, 0.036, (0.0, -0.296, -0.062), c, M["rubber"], axis="X", segs=14))
    for s in (-1, 1):
        p.append(cyl("qd_culata", 0.0068, 0.0045, (s * 0.0175, -0.05, -0.008), c, M["steel"], axis="X", segs=12))
    part("sav_stock_acc", "stock", "Culata MDT ACC ajustable (de serie)", [join(p, "stock_acc")])
    c = coll("sav_stock_fixed")
    p = []
    p.append(box("interfaz_chasis", (0.046, 0.026, 0.05), (0, -0.043, -0.018), c, M["alu"], bevel=0.0015))
    p.append(prism("culata_fija", [(-0.056, 0.0), (-0.31, 0.012), (-0.31, -0.13), (-0.25, -0.13), (-0.17, -0.07), (-0.07, -0.06), (-0.056, -0.04)], 0.036, c, M["alu"], bevel=0.003))
    cut(p[1], cutters("c_alivio", c, (0.05, 0.07, 0.035), [(0, -0.17, -0.035)]))
    p.append(prism("carrillera_fija", [(-0.1, 0.0), (-0.29, 0.012), (-0.29, 0.036), (-0.11, 0.024)], 0.036, c, M["poly"], bevel=0.003))
    p.append(prism("cantonera_fija", [(-0.31, 0.04), (-0.332, 0.04), (-0.332, -0.135), (-0.31, -0.135)], 0.04, c, M["rubber"], bevel=0.004))
    p.append(box("riel_inferior", (0.02, 0.08, 0.005), (0, -0.21, -0.103), c, M["alu"], bevel=0.0006))
    part("sav_stock_fixed", "stock", "Culata fija de tiro (maciza)", [join(p, "stock_fixed")])
    c = coll("sav_stock_light")
    p = []
    p.append(box("interfaz_chasis", (0.042, 0.026, 0.046), (0, -0.043, -0.016), c, M["cerakote"], bevel=0.0015))
    p.append(prism("culata_liviana", [(-0.056, 0.004), (-0.28, 0.004), (-0.3, -0.004), (-0.3, -0.03), (-0.056, -0.034)], 0.028, c, M["cerakote"], bevel=0.002))
    p.append(tube("varilla", [(0, -0.07, -0.034), (0, -0.29, -0.1)], 0.006, c, M["cerakote"]))
    p.append(prism("cantonera_liv", [(-0.3, 0.012), (-0.318, 0.012), (-0.318, -0.11), (-0.3, -0.11)], 0.032, c, M["rubber"], bevel=0.004))
    part("sav_stock_light", "stock", "Culata liviana de esqueleto", [join(p, "stock_light")])

# ------------------------------------------------------------------------------------------------ cañones
def barrels():
    # (id, nombre, largo pulgadas, radio en el cajón, radio en la boca)
    defs = [("sav_barrel_26_65", '26" Palma · 6,5 Creedmoor (de serie)', 26, 0.0168, 0.0127),
            ("sav_barrel_26_308", '26" Palma · .308 Winchester', 26, 0.0168, 0.0127),
            ("sav_barrel_22_65", '22" liviano · 6,5 Creedmoor', 22, 0.0155, 0.0112)]
    for pid, name, L, r0, r1 in defs:
        c = coll(pid)
        y0 = 0.17
        y1 = y0 + L * IN
        prof = [(0.22, r0), (0.5, r0 * 0.93), (y1 - 0.012, r1), (y1 - 0.004, r1), (y1, r1 * 0.76)]
        b = lathe("canon", prof, c, M["steel"], segs=24, cap=True, angle=20)
        th = lathe("rosca", [(y1, r1 * 0.72), (y1 + 0.014, r1 * 0.72)], c, M["steel_bright"], segs=16)
        part(pid, "barrel", name, [join([b, th], pid)], length_in=L, muzzle=[0.0, y1 + 0.014, 0.0])

# ------------------------------------------------------------------------------------------------ bípode (sobre el riel ARCA)
def bipod():
    c = coll("sav_bipod")
    p = []
    p.append(box("bipode_base", (0.04, 0.05, 0.014), (0, 0.5, -0.0585), c, M["alu"], bevel=0.0015))
    p.append(box("bipode_pinza", (0.044, 0.012, 0.01), (0, 0.5, -0.0535), c, M["steel"], bevel=0.001))
    for s in (-1, 1):
        p.append(tube("pata_" + str(s), [(s * 0.018, 0.505, -0.062), (s * 0.06, 0.52, -0.15), (s * 0.085, 0.535, -0.215)], 0.0052, c, M["alu"]))
        p.append(tube("pata_int_" + str(s), [(s * 0.085, 0.535, -0.215), (s * 0.1, 0.542, -0.255)], 0.0038, c, M["steel_bright"]))
        p.append(lathe("pie_" + str(s), [(0.0, 0.007), (0.012, 0.007), (0.016, 0.0)], c, M["rubber"], segs=10, axis="Z", loc=(s * 0.1, 0.542, -0.271)))
    part("sav_bipod", "bipod", "Bípode sobre riel ARCA", [join(p, "bipod")])

# ------------------------------------------------------------------------------------------------ todo
def build_all():
    global M
    M = rpr.M = lib.std_mats()
    PARTS.clear()
    MARK.clear()
    receiver()
    grips()
    stocks()
    barrels()
    bipod()
    # miras, bocas, bípode Picatinny y cargadores AICS: accesorios COMUNES (comun.py, «acc_…»). Las piezas internas (toma
    # de cerca de la cámara de muerte) se reutilizan del RPR con el prefijo del fusil.
    rpr.internals()
    PARTS[ID + "_internals"] = PARTS.pop("rpr_internals")
    bpy.data.collections["rpr_internals"].name = ID + "_internals"
    return PARTS, MARK
