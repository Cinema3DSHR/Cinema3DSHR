"""FN SPR A1a (Special Police Rifle). Referencias: FN America (ficha SPR A1a / PBR-XP), Wikipedia («FN Special Police Rifle»,
«M24/M40 de FN»), reseñas (Guns & Ammo, Snipers Hide) y el programa FBI HRT (FN SPR A3G): acción FN de alimentación
controlada (base Winchester Model 70 «pre-64», extractor tipo garra, seguro de TRES posiciones en la cola del cerrojo),
cañón pesado de 20" con ESTRIAS EXTERIORES (fluted), ánima cromada, estrías 1:11,25" (.308), culata McMillan A3/A5 de
fibra de vidrio (carrillera regulable con separadores, empuñadura casi vertical, guardamanos ancho) en verde OD,
cargador desmontable de 4, riel 20 MOA de una pieza. Garantía de 1 MOA (A1a 0,5 MOA con munición de match FN).
≈ 4,9 kg (10,9 lb), 1067 mm. Marco igual que el RPR: eje del ánima z = 0, +Y hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "fn_spr"
NAME = "FN SPR A1a"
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
    # --- acción 700: cajón redondo con ventana, puente trasero, anillo frontal y tetón de retroceso
    act = lathe("cajon", [(0.0, 0.0172), (0.218, 0.0172)], c, St, segs=28, angle=30)
    cut(act, cutters("c_ventana", c, (0.03, 0.06, 0.017), [(0.018, 0.088, 0.006)]))
    o.append(act)
    o.append(box("teton_retroceso", (0.036, 0.006, 0.022), (0, 0.221, -0.012), c, St, bevel=0.0008))
    o.append(lathe("anillo_tope", [(0.218, 0.0182), (0.226, 0.0182)], c, St, segs=24))
    # riel Picatinny 20 MOA de una pieza
    rail = box("riel", (0.0212, 0.2, 0.0045), (0, 0.105, 0.0265), c, St, bevel=0.0006)
    rail.rotation_euler = (math.radians(-0.33), 0, 0)
    cut(rail, cutters("c_riel", c, (0.03, 0.0053, 0.0035), [(0, 0.013 + i * 0.0103, 0.0287) for i in range(19)]), "FAST")
    o.append(rail)
    for y in (0.022, 0.19):
        o.append(box("pilar_riel", (0.014, 0.022, 0.01), (0, y, 0.0195), c, St, bevel=0.0006))
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0124), (-0.024, 0.0124), (-0.034, 0.0096), (-0.038, 0.0)], c, St, segs=20))
    o.append(box("seguro_aleta", (0.004, 0.012, 0.012), (0.011, -0.02, 0.012), c, St, bevel=0.0008))
    o.append(box("extractor_garra", (0.002, 0.05, 0.005), (0.0175, 0.12, 0.0), c, M["steel_bright"], bevel=0.0004))
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.0089), (0.168, 0.0089)], c, M["steel_bright"], segs=16))
    bolt.append(tube("manija_cerrojo", [(0.006, 0.031, 0.004), (0.03, 0.032, -0.006), (0.042, 0.031, -0.02)], 0.0042, c, St))
    bolt.append(lathe("perilla_cerrojo", [(-0.0095, 0.0), (-0.0085, 0.0055), (-0.003, 0.0088), (0.003, 0.0088), (0.0085, 0.0055), (0.0095, 0.0)],
                      c, St, segs=18, axis="Z", loc=(0.044, 0.031, -0.03)))
    o.extend(bolt)

    # --- culata McMillan A5 (fibra de vidrio; zona «culata»: el verde OD y el moteado los pone el acabado)
    S = M["stock"]
    o.append(prism("guardamanos", [(0.565, -0.006), (0.565, -0.045), (0.55, -0.054), (0.3, -0.062), (0.215, -0.064), (0.215, -0.004)],
                   0.058, c, S, bevel=0.005, angle=25))
    acc = prism("asiento_accion", [(0.222, 0.002), (0.222, -0.066), (0.03, -0.066), (0.0, -0.06), (-0.012, -0.04), (-0.012, 0.004)],
                0.054, c, S, bevel=0.005, angle=25)
    cut(acc, cutters("c_canal", c, (0.0352, 0.3, 0.03), [(0, 0.11, 0.012)]), "FAST")
    o.append(acc)
    o.append(prism("muneca", [(-0.004, 0.004), (-0.004, -0.052), (-0.02, -0.05), (-0.042, -0.03), (-0.058, -0.004), (-0.052, 0.008)],
                   0.046, c, S, bevel=0.006, angle=25))
    grip = [(-0.004, -0.052), (-0.01, -0.135), (-0.018, -0.15), (-0.056, -0.15), (-0.06, -0.135), (-0.052, -0.08),
            (-0.075, -0.05), (-0.04, -0.03)]
    o.append(prism("empunadura", grip, 0.04, c, S, bevel=0.007, angle=25))
    butt = [(-0.045, 0.006), (-0.115, -0.004), (-0.3, -0.002), (-0.3, -0.126), (-0.282, -0.13), (-0.16, -0.098),
            (-0.075, -0.068), (-0.055, -0.048)]
    o.append(prism("culata", butt, 0.044, c, S, bevel=0.007, angle=25))
    # carrillera regulable con separadores y sus dos tornillos de traba
    o.append(prism("carrillera", [(-0.115, 0.002), (-0.285, 0.004), (-0.285, 0.028), (-0.135, 0.025), (-0.118, 0.014)], 0.04, c, S,
                   bevel=0.005, angle=25))
    o.append(prism("separadores_carrillera", [(-0.125, -0.004), (-0.28, -0.002), (-0.28, 0.003), (-0.125, 0.002)], 0.036, c, M["poly"],
                   bevel=0.001))
    for y in (-0.16, -0.25):
        o.append(cyl("traba_carrillera", 0.0055, 0.006, (0.023, y, 0.012), c, St, axis="X", segs=12))
    o.append(prism("separadores", [(-0.3, 0.0), (-0.31, 0.0), (-0.31, -0.126), (-0.3, -0.126)], 0.042, c, M["poly"], bevel=0.0015))
    o.append(prism("cantonera", [(-0.31, 0.002), (-0.334, 0.0), (-0.336, -0.118), (-0.33, -0.13), (-0.31, -0.128)], 0.045, c,
                   M["rubber"], bevel=0.004, angle=25))
    # anclajes de correa: dos adelante (correa + bípode), uno atrás
    for y, z in ((0.47, -0.0585), (0.525, -0.0565), (-0.24, -0.118)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, St, axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)],
                      0.0016, c, St, segs=6))
    # fondo de acero: pozo para el cargador desmontable de 4 y retén
    pozo = box("pozo_cargador", (0.032, 0.084, 0.008), (0, 0.142, -0.068), c, St, bevel=0.0012)
    cut(pozo, cutters("c_pozo", c, (0.024, 0.074, 0.04), [(0, 0.142, -0.068)]), "FAST")
    o.append(pozo)
    o.append(box("reten_cargador", (0.01, 0.005, 0.01), (0, 0.096, -0.071), c, St, bevel=0.0008))
    o.append(tube("guardamonte", [(0, 0.088, -0.062), (0, 0.086, -0.078), (0, 0.07, -0.086), (0, 0.03, -0.085), (0, 0.018, -0.062)],
                  0.0044, c, St))
    o.append(prism("cola_disparador", [(0.056, -0.055), (0.06, -0.055), (0.0615, -0.068), (0.057, -0.078), (0.053, -0.076), (0.056, -0.066)],
                   0.0062, c, M["steel_bright"], bevel=0.0005))
    for y in (0.016, 0.2):
        o.append(cyl("tornillo_accion", 0.0042, 0.003, (0, y, -0.067), c, St, axis="Z", segs=10))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "FN SPR A1a (acción y culata McMillan A5)", [base, bol])
    MARK["Grip"] = Vector((0, -0.035, -0.1))
    MARK["Support"] = Vector((0, 0.42, -0.055))
    MARK["Rail"] = Vector((0, 0.105, 0.0287))
    MARK["MagPos"] = Vector((0, 0.142, -0.085))
    MARK["MagWell"] = Vector((0, 0.142, -0.06))
    MARK["Ejection"] = Vector((0.018, 0.088, 0.004))
    MARK["BipodMount"] = Vector((0, 0.525, -0.072))

def barrels():
    # pesado con 6 estrías exteriores (fluted; las estrías sólo en la alta → se ven por el mapa normal)
    for pid, name, L, r0, r1, rosca in (("spr_barrel_20_308", '20" pesado acanalado · .308 Winchester', 20, 0.0152, 0.0112, False),
                                        ("spr_barrel_24_308", '24" pesado acanalado · .308 Winchester', 24, 0.0152, 0.0108, False),
                                        ("spr_barrel_20_308t", '20" pesado acanalado roscado · .308 Win', 20, 0.0152, 0.0112, True)):
        c = coll(pid)
        y1 = 0.17 + L * IN
        bar = lathe("canon", [(0.226, r0), (0.31, r0), (0.36, r0 * 0.95), (y1 - 0.003, r1), (y1, r1 * 0.86)], c, M["steel"], segs=24, angle=20)
        fl0, fl1 = 0.33, y1 - 0.06
        n = 6
        rr = (r0 * 0.92 + r1) / 2 + 0.0006
        for k in range(n):
            a_ = 2 * math.pi * k / n
            cut(bar, cutters("c_fino", c, (0.0045, fl1 - fl0, 0.0045), [(math.cos(a_) * rr, (fl0 + fl1) / 2, math.sin(a_) * rr)],
                             rot=("Y", -a_)), "FAST")
        ob = [bar]
        end = y1
        if rosca:
            ob.append(lathe("rosca", [(y1, r1 * 0.6), (y1 + 0.014, r1 * 0.6)], c, M["steel_bright"], segs=14))
            end = y1 + 0.014
        part(pid, "barrel", name, [join(ob, pid)], length_in=L, muzzle=[0.0, end, 0.0])

def mags():
    """Cargador desmontable de acero FN, 4 tiros (y uno de 10 de los SPR A5M)."""
    for pid, name, n, h in (("spr_mag_4", "Cargador FN de acero, 4 tiros", 4, 0.026), ("spr_mag_10", "Cargador FN, 10 tiros", 10, 0.062)):
        c = coll(pid)
        p = []
        y, z0 = 0.142, -0.06
        p.append(box("cargador", (0.022, 0.07, h), (0, y, z0 - h / 2), c, M["steel"], bevel=0.0012))
        p.append(box("base_cargador", (0.025, 0.075, 0.005), (0, y, z0 - h - 0.0025), c, M["steel"], bevel=0.0012))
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
