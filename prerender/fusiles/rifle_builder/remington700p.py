"""Remington 700 Police (700P, SKU 25709). Referencias: Remington Defense / Law Enforcement (catálogo 700P), Wikipedia
(«Remington Model 700», variantes policiales) y vendedores (Classic Firearms 25709 «700 Police 308 26" 4rd», EuroOptic
«700P 308 Win 26 HB NS HS1-B»): acción 700 de acción corta (cajón redondo, cerrojo «tres anillos de acero», extractor de
clip, manija con perilla redonda), cañón PESADO de 26" sin miras (.308 Win, estrías 1:12"), culata H-S Precision de
fibra/kevlar con bloque de asiento de aluminio a todo el largo, empuñadura de pistola vertical, guardamanos ancho con dos
anclajes (correa + bípode), cargador INTERNO de 4 con tapa abisagrada, gatillo X-Mark Pro / 40-X regulable. ≈ 4,1 kg
(9 lb), 1162 mm. Marco igual que el RPR: eje del ánima z = 0, +Y hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "remington_700_police"
NAME = "Remington 700 Police"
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
    # bases de mira de dos piezas (tipo Leupold) atornilladas: el visor común se monta arriba
    for y, L in ((0.02, 0.03), (0.19, 0.034)):
        o.append(box("base_mira", (0.016, L, 0.008), (0, y, 0.0205), c, St, bevel=0.0012))
        o.append(box("riel_corto", (0.0212, L, 0.0045), (0, y, 0.0265), c, St, bevel=0.0006))
        for dy in (-L / 4, L / 4):
            o.append(cyl("tornillo_base", 0.0021, 0.002, (0, y + dy, 0.029), c, St, axis="Z", segs=10))
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0124), (-0.024, 0.0124), (-0.034, 0.0096), (-0.038, 0.0)], c, St, segs=20))
    o.append(box("seguro", (0.004, 0.012, 0.006), (0.0152, -0.006, 0.0105), c, St, bevel=0.0007))
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.0089), (0.168, 0.0089)], c, M["steel_bright"], segs=16))
    bolt.append(tube("manija_cerrojo", [(0.006, 0.031, 0.004), (0.03, 0.032, -0.006), (0.042, 0.031, -0.02)], 0.0042, c, St))
    bolt.append(lathe("perilla_cerrojo", [(-0.0095, 0.0), (-0.0085, 0.0055), (-0.003, 0.0088), (0.003, 0.0088), (0.0085, 0.0055), (0.0095, 0.0)],
                      c, St, segs=18, axis="Z", loc=(0.044, 0.031, -0.03)))
    o.extend(bolt)

    # --- culata H-S Precision (sintética negra, textura fina): guardamanos ancho, asiento, muñeca, empuñadura, culata
    S = M["stock"]
    o.append(prism("guardamanos", [(0.6, -0.006), (0.6, -0.042), (0.585, -0.05), (0.32, -0.058), (0.215, -0.06), (0.215, -0.004)],
                   0.054, c, S, bevel=0.005, angle=25))
    acc = prism("asiento_accion", [(0.222, 0.002), (0.222, -0.062), (0.04, -0.062), (0.0, -0.058), (-0.012, -0.04), (-0.012, 0.004)],
                0.052, c, S, bevel=0.005, angle=25)
    cut(acc, cutters("c_canal", c, (0.0352, 0.3, 0.03), [(0, 0.11, 0.012)]), "FAST")
    o.append(acc)
    o.append(prism("muneca", [(-0.004, 0.004), (-0.004, -0.05), (-0.02, -0.05), (-0.045, -0.03), (-0.062, -0.004), (-0.055, 0.008)],
                   0.044, c, S, bevel=0.006, angle=25))
    grip = [(-0.004, -0.05), (-0.018, -0.128), (-0.028, -0.142), (-0.064, -0.142), (-0.068, -0.12), (-0.058, -0.075),
            (-0.075, -0.045), (-0.045, -0.03)]
    o.append(prism("empunadura", grip, 0.038, c, S, bevel=0.007, angle=25))
    butt = [(-0.05, 0.008), (-0.31, 0.012), (-0.31, -0.122), (-0.29, -0.126), (-0.08, -0.07), (-0.065, -0.05)]
    o.append(prism("culata", butt, 0.042, c, S, bevel=0.007, angle=25))
    o.append(prism("cantonera", [(-0.31, 0.014), (-0.334, 0.012), (-0.336, -0.115), (-0.33, -0.126), (-0.31, -0.124)], 0.044, c,
                   M["rubber"], bevel=0.004, angle=25))
    # anclajes de correa: dos adelante (correa + bípode), uno atrás
    for y, z in ((0.5, -0.0535), (0.555, -0.0505), (-0.235, -0.108)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, St, axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)],
                      0.0016, c, St, segs=6))
    # fondo de acero «BDL»: tapa abisagrada del cargador interno, botón de apertura y guardamonte
    o.append(prism("tapa_cargador", [(0.192, -0.06), (0.192, -0.066), (0.18, -0.07), (0.1, -0.07), (0.092, -0.066), (0.092, -0.06)],
                   0.024, c, St, bevel=0.0012))
    o.append(box("boton_tapa", (0.006, 0.004, 0.004), (0, 0.086, -0.067), c, M["steel_bright"], bevel=0.0006))
    o.append(tube("guardamonte", [(0, 0.088, -0.062), (0, 0.086, -0.078), (0, 0.07, -0.086), (0, 0.03, -0.085), (0, 0.018, -0.062)],
                  0.0044, c, St))
    o.append(prism("cola_disparador", [(0.056, -0.055), (0.06, -0.055), (0.0615, -0.068), (0.057, -0.078), (0.053, -0.076), (0.056, -0.066)],
                   0.0062, c, M["steel_bright"], bevel=0.0005))
    for y in (0.016, 0.2):
        o.append(cyl("tornillo_accion", 0.0042, 0.003, (0, y, -0.067), c, St, axis="Z", segs=10))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "Remington 700 Police (acción y culata H-S Precision)", [base, bol])
    MARK["Grip"] = Vector((0, -0.035, -0.1))
    MARK["Support"] = Vector((0, 0.42, -0.055))
    MARK["Rail"] = Vector((0, 0.105, 0.0288))
    MARK["MagPos"] = Vector((0, 0.142, -0.065))
    MARK["MagWell"] = Vector((0, 0.142, -0.06))
    MARK["Ejection"] = Vector((0.018, 0.088, 0.004))
    MARK["BipodMount"] = Vector((0, 0.555, -0.068))

def barrels():
    # pesado «HB»: 1,2" en el cajón → 0,82" en la boca, corona en 11° (sin rosca de fábrica en el 26")
    for pid, name, L, r0, r1, rosca in (("r7_barrel_26_308", '26" pesado · .308 Winchester', 26, 0.0153, 0.0105, False),
                                        ("r7_barrel_20_308", '20" pesado roscado · .308 Winchester', 20, 0.0153, 0.0112, True),
                                        ("r7_barrel_24_65", '24" pesado · 6,5 Creedmoor', 24, 0.0153, 0.0105, False)):
        c = coll(pid)
        y1 = 0.17 + L * IN
        ob = [lathe("canon", [(0.226, r0), (0.31, r0), (0.42, r0 * 0.9), (y1 - 0.003, r1), (y1, r1 * 0.86)], c, M["steel"], segs=24, angle=20)]
        end = y1
        if rosca:
            ob.append(lathe("rosca", [(y1, r1 * 0.6), (y1 + 0.014, r1 * 0.6)], c, M["steel_bright"], segs=14))
            end = y1 + 0.014
        part(pid, "barrel", name, [join(ob, pid)], length_in=L, muzzle=[0.0, end, 0.0])

def build_all():
    global M
    M = rpr.M = lib.std_mats()
    PARTS.clear()
    MARK.clear()
    receiver()
    barrels()
    rpr.internals()
    PARTS[ID + "_internals"] = PARTS.pop("rpr_internals")
    return PARTS, MARK
