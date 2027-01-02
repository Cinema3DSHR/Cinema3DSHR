"""Sako TRG-42 (Finlandia). Referencias (ver la ficha): Sako (página TRG 42 y tabla técnica TRG 22/42), Wikipedia
(«Sako TRG»), Sniper Central y la hoja técnica TRG (EuroOptic): el hermano MAGNUM del TRG-22. Cajón de acero forjado más
largo y grueso para el .338 Lapua Magnum y el .300 Win Mag, cerrojo de tres tetones con perilla grande, chasis de aluminio
con culata y guardamanos de poliuretano, carrillera con rueda y cantonera regulables, cañón pesado de 690 mm (27") con
rosca M18×1 y freno de boca grande, estrías 1:10", cargador de 5 tiros (.338) y gatillo de dos tiempos regulable.
≈ 5,3 kg, 1204 mm sin freno. Medidas aproximadas a partir de fotos. Marco igual que el RPR: eje del ánima z = 0, +Y hacia
la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "sako_trg_42"
NAME = "Sako TRG-42"
CATEGORY = 2
PARTS = rpr.PARTS
MARK = rpr.MARK
M = None
coll = rpr.coll
part = rpr.part

def receiver():
    c = coll(ID + "_base")
    o = []
    act = lathe("cajon", [(0.0, 0.0186), (0.25, 0.0186)], c, M["steel"], segs=28, angle=30)
    cut(act, cutters("c_ventana", c, (0.032, 0.072, 0.018), [(0.019, 0.095, 0.006)]))
    o.append(act)
    o.append(lathe("anillo_tope", [(0.25, 0.02), (0.26, 0.02)], c, M["steel"], segs=24))
    # riel Picatinny de una pieza (20 MOA) sobre el cajón
    rail = box("riel", (0.0212, 0.23, 0.0045), (0, 0.125, 0.03), c, M["alu"], bevel=0.0006)
    rail.rotation_euler = (math.radians(-0.33), 0, 0)
    cut(rail, cutters("c_riel", c, (0.03, 0.0053, 0.0035), [(0, 0.017 + i * 0.0103, 0.0322) for i in range(22)]), "FAST")
    o.append(rail)
    for y in (0.025, 0.225):
        o.append(box("pilar_riel", (0.013, 0.02, 0.012), (0, y, 0.0225), c, M["alu"], bevel=0.0006))
    for y in (0.03, 0.22):
        o.append(cyl("tornillo_riel", 0.0024, 0.002, (0, y, 0.033), c, M["steel"], axis="Z", segs=10))
    # cola: cubierta del cerrojo y seguro de dos posiciones
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0125), (-0.022, 0.0125), (-0.032, 0.0098), (-0.036, 0.0)], c, M["steel"], segs=20))
    o.append(box("seguro", (0.005, 0.016, 0.006), (0.0145, -0.004, 0.012), c, M["steel"], bevel=0.0007))
    o.append(box("marca_safe", (0.0004, 0.003, 0.0014), (0.0172, 0.004, 0.0148), c, M["white"], bevel=0.0))
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.0096), (0.2, 0.0096)], c, M["steel_bright"], segs=16))
    bolt.append(tube("manija_cerrojo", [(0.008, 0.032, 0.004), (0.034, 0.03, -0.004), (0.047, 0.027, -0.016)], 0.0042, c, M["steel"]))
    bolt.append(lathe("perilla_cerrojo", [(-0.013, 0.0), (-0.012, 0.0075), (-0.005, 0.0115), (0.006, 0.0115), (0.012, 0.0075), (0.013, 0.0)], c, M["poly"], segs=18, axis="Z", loc=(0.052, 0.026, -0.029)))
    o.extend(bolt)

    # --- chasis de aluminio (se ve abajo: asiento, pozo y guardamonte) + culata y guardamanos de poliuretano
    S = M["stock"]
    A = M["alu"]
    o.append(prism("chasis", [(0.258, -0.03), (0.258, -0.066), (0.0, -0.066), (-0.02, -0.05), (-0.02, -0.03)], 0.046, c, A,
                   bevel=0.0015, angle=30))
    fore = [(0.64, -0.004), (0.64, -0.046), (0.625, -0.055), (0.33, -0.063), (0.262, -0.065), (0.242, -0.032), (0.242, -0.004)]
    o.append(prism("guardamanos", fore, 0.052, c, S, bevel=0.0045, angle=25))
    acc = prism("asiento_accion", [(0.248, 0.002), (0.248, -0.032), (-0.012, -0.032), (-0.012, 0.004)], 0.058, c, S, bevel=0.004, angle=25)
    cut(acc, cutters("c_canal", c, (0.04, 0.3, 0.03), [(0, 0.12, 0.013)]), "FAST")
    o.append(acc)
    grip = [(-0.004, -0.05), (-0.014, -0.134), (-0.024, -0.148), (-0.06, -0.15), (-0.066, -0.13), (-0.058, -0.085),
            (-0.075, -0.056), (-0.04, -0.03), (-0.02, -0.03)]
    o.append(prism("empunadura", grip, 0.036, c, S, bevel=0.0055, angle=25))
    o.append(prism("apoyo_pulgar", [(-0.03, -0.03), (-0.07, -0.03), (-0.072, -0.04), (-0.03, -0.042)], 0.05, c, S, bevel=0.004, angle=25))
    butt = [(-0.012, 0.004), (-0.04, 0.004), (-0.1, -0.006), (-0.29, -0.004), (-0.29, -0.12), (-0.27, -0.124),
            (-0.075, -0.07), (-0.04, -0.045), (-0.012, -0.04)]
    o.append(prism("culata", butt, 0.042, c, S, bevel=0.005, angle=25))
    # carrillera con rueda de ajuste
    o.append(prism("carrillera", [(-0.1, -0.004), (-0.282, -0.002), (-0.282, 0.024), (-0.12, 0.02), (-0.103, 0.01)], 0.04, c, S, bevel=0.005, angle=25))
    o.append(cyl("rueda_carrillera", 0.012, 0.008, (0, -0.19, -0.004), c, M["poly"], axis="Z", segs=18))
    # cantonera regulable (placa de aluminio, separadores, goma) y su perilla
    o.append(prism("placa_cantonera", [(-0.29, 0.0), (-0.3, 0.0), (-0.3, -0.122), (-0.29, -0.122)], 0.04, c, A, bevel=0.0015))
    o.append(prism("separadores", [(-0.3, -0.002), (-0.312, -0.002), (-0.312, -0.12), (-0.3, -0.12)], 0.038, c, M["poly"], bevel=0.0015))
    o.append(prism("cantonera", [(-0.312, 0.004), (-0.334, 0.002), (-0.336, -0.112), (-0.33, -0.124), (-0.312, -0.122)], 0.043, c, M["rubber"], bevel=0.005, angle=25))
    o.append(cyl("perilla_cantonera", 0.007, 0.01, (0.022, -0.296, -0.06), c, A, axis="X", segs=14))
    for y, z in ((0.52, -0.0595), (0.57, -0.0575), (-0.215, -0.11)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, M["steel"], axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)], 0.0016, c, M["steel"], segs=6))
    pozo = box("pozo_cargador", (0.038, 0.104, 0.008), (0, 0.158, -0.067), c, A, bevel=0.0012)
    cut(pozo, cutters("c_pozo", c, (0.029, 0.096, 0.04), [(0, 0.158, -0.067)]), "FAST")
    o.append(pozo)
    o.append(box("reten_cargador", (0.014, 0.006, 0.012), (0, 0.1, -0.072), c, A, bevel=0.0012))
    o.append(tube("guardamonte", [(0, 0.092, -0.064), (0, 0.09, -0.08), (0, 0.075, -0.09), (0, 0.03, -0.089), (0, 0.012, -0.064)], 0.0046, c, A))
    o.append(prism("cola_disparador", [(0.057, -0.054), (0.061, -0.054), (0.0625, -0.068), (0.0585, -0.079), (0.0545, -0.077), (0.057, -0.066)], 0.0065, c, M["steel_bright"], bevel=0.0005))
    for y in (0.02, 0.235):
        o.append(cyl("tornillo_accion", 0.004, 0.003, (0, y, -0.0645), c, M["steel"], axis="Z", segs=10))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "Sako TRG-42 (cajón magnum, chasis y culata de poliuretano)", [base, bol])
    MARK["Grip"] = Vector((0, 0.035, -0.1))
    MARK["Support"] = Vector((0, 0.45, -0.052))
    MARK["Rail"] = Vector((0, 0.12, 0.0322))
    MARK["MagPos"] = Vector((0, 0.158, -0.09))
    MARK["MagWell"] = Vector((0, 0.158, -0.062))
    MARK["Ejection"] = Vector((0.019, 0.095, 0.004))
    MARK["BipodMount"] = Vector((0, 0.57, -0.072))

def barrels():
    # pesado 27" (690 mm) con rosca M18×1: el freno grande de fábrica va como pieza de boca propia
    for pid, name, L, r0, r1 in (("trg42_barrel_27_338", '27" pesado · .338 Lapua Magnum', 27.2, 0.0165, 0.0122),
                                 ("trg42_barrel_27_300", '27" pesado · .300 Win Mag', 27.2, 0.0165, 0.0116)):
        c = coll(pid)
        y1 = 0.2 + L * IN
        b = lathe("canon", [(0.26, r0), (0.34, r0), (0.47, r0 * 0.9), (y1 - 0.004, r1), (y1, r1 * 0.85)], c, M["steel"], segs=24, angle=20)
        th = lathe("rosca", [(y1, r1 * 0.66), (y1 + 0.016, r1 * 0.66)], c, M["steel_bright"], segs=14)
        part(pid, "barrel", name, [join([b, th], pid)], length_in=L, muzzle=[0.0, y1 + 0.016, 0.0])

def muzzles():
    """Freno de boca Sako TRG (cilindro con tres pares de puertos grandes y tuerca de traba)."""
    c = coll("trg42_muzzle_brake")
    br = lathe("freno", [(0.0, 0.0142), (0.006, 0.0152), (0.078, 0.0152), (0.083, 0.013), (0.083, 0.0)], c, M["steel"], segs=20)
    cut(br, cutters("c_puertos", c, (0.046, 0.01, 0.015), [(0, 0.02 + k * 0.0145, 0) for k in range(4)]))
    cut(br, cutters("c_anima", c, (0.008, 0.2, 0.008), [(0, 0.05, 0)]), "FAST")
    nut = lathe("tuerca", [(-0.007, 0.0156), (0.0, 0.0156)], c, M["steel"], segs=12)
    part("trg42_muzzle_brake", "muzzle", "Freno de boca Sako TRG-42", [join([br, nut], "trg42_muzzle_brake")], frame="local", length=0.083, suppressed=False)

def mags():
    for pid, name, n, h in (("trg42_mag_5", "Cargador TRG-42 de 5 (.338 LM)", 5, 0.05), ("trg42_mag_7", "Cargador TRG-42 de 7 (.300 WM)", 7, 0.06)):
        c = coll(pid)
        p = []
        y, z0 = 0.158, -0.06
        p.append(box("cargador", (0.027, 0.094, h), (0, y, z0 - h / 2), c, M["steel"], bevel=0.0012))
        for sx in (-1, 1):
            p.append(box("nervio", (0.0015, 0.066, h * 0.7), (sx * 0.0138, y, z0 - h * 0.5), c, M["steel"], bevel=0.0005))
        p.append(box("base_cargador", (0.03, 0.099, 0.007), (0, y, z0 - h - 0.0035), c, M["poly"], bevel=0.0018))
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
