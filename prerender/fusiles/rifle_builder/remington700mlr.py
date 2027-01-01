"""Remington 700 MLR = Model 700 «Magpul Enhanced» (configuración de largo alcance; el catálogo lo llama MLR). Referencias:
Remington (ficha Model 700 Magpul Enhanced), Magpul (chasis Pro 700) y vendedores (GunsAmerica, 1800GunsAndAmmo 84293):
acción 700 de acción corta (cajón redondo, tetón de retroceso, cerrojo de dos tetones), chasis de aluminio MAGPUL PRO 700
con guardamanos M-LOK, empuñadura tipo AR, culata PLEGABLE con carrillera y largo regulables, pozo para cargadores AICS
(PMAG AC de 5), gatillo X-Mark Pro, cañón pesado ACANALADO roscado de 24" (6,5 CM 1:8"). ≈ 4,7 kg. Marco igual que el
RPR: eje del ánima z = 0, +Y hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "remington_700_mlr"
NAME = "Remington 700 MLR"
CATEGORY = 1
PARTS = rpr.PARTS
MARK = rpr.MARK
M = None
coll = rpr.coll
part = rpr.part
RIEL_Z = 0.0315          # cara superior del riel integrado

def rail(c, name, y0, y1, z, A):
    """Riel Picatinny (21,2 mm) de y0 a y1 con su cara de arriba en z (dientes cada 10,3 mm sólo en la alta)."""
    r = box(name, (0.0212, y1 - y0, 0.006), (0, (y0 + y1) / 2, z - 0.003), c, A, bevel=0.0007)
    n = int((y1 - y0 - 0.006) / 0.0103)
    cut(r, cutters("c_riel", c, (0.03, 0.0053, 0.0035), [(0, y0 + 0.006 + i * 0.0103, z - 0.0005) for i in range(n)]), "FAST")
    return r

def receiver():
    c = coll(ID + "_base")
    o = []
    A = M["alu"]
    # --- acción T3x: cajón liso con ventana, cerrojo y manija grande
    act = lathe("cajon", [(0.0, 0.0172), (0.212, 0.0172)], c, M["steel"], segs=28, angle=30)
    o.append(box("teton_retroceso", (0.036, 0.006, 0.02), (0, 0.215, -0.012), c, M["steel"], bevel=0.0008))
    cut(act, cutters("c_ventana", c, (0.03, 0.056, 0.016), [(0.018, 0.078, 0.006)]))
    o.append(act)
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0118), (-0.024, 0.0118), (-0.034, 0.0085), (-0.037, 0.0)], c, M["steel"], segs=20))
    o.append(box("seguro", (0.0045, 0.014, 0.005), (0.0148, 0.004, 0.0115), c, M["steel"], bevel=0.0007))
    o.append(box("marca_safe", (0.0004, 0.003, 0.0012), (0.0171, 0.012, 0.0135), c, M["accent"], bevel=0.0))
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.0086), (0.16, 0.0086)], c, M["steel_bright"], segs=16))
    bolt.append(tube("manija_cerrojo", [(0.006, 0.03, 0.004), (0.036, 0.03, -0.008), (0.05, 0.029, -0.02)], 0.0045, c, M["steel"]))
    bolt.append(lathe("perilla_cerrojo", [(-0.0095, 0.0), (-0.0085, 0.0055), (-0.003, 0.0088), (0.003, 0.0088), (0.0085, 0.0055), (0.0095, 0.0)],
                      c, M["steel"], segs=18, axis="Z", loc=(0.05, 0.029, -0.029)))
    o.extend(bolt)

    # --- chasis de una pieza: cuerpo, guardamanos y riel superior continuo
    # (los lados bajan a la mitad del cajón en la zona de la acción: se ven el cajón, la ventana y el cerrojo)
    cuerpo = [(0.215, 0.022), (0.2, 0.022), (0.19, 0.002), (0.0, 0.002), (-0.012, 0.012), (-0.03, 0.012), (-0.03, -0.03),
              (-0.005, -0.042), (0.015, -0.05), (0.095, -0.05), (0.1, -0.058), (0.18, -0.058), (0.215, -0.05)]
    ch = prism("chasis", cuerpo, 0.05, c, A, bevel=0.0018, angle=30)
    cut(ch, cutters("c_canal", c, (0.034, 0.3, 0.05), [(0, 0.1, 0.012)]), "FAST")
    cut(ch, cutters("c_pozo", c, (0.027, 0.076, 0.05), [(0, 0.141, -0.05)]), "FAST")
    cut(ch, cutters("c_gatillo", c, (0.012, 0.03, 0.03), [(0, 0.058, -0.05)]), "FAST")
    for s in (-1, 1):
        cut(ch, cutters("c_fino", c, (0.004, 0.06, 0.012), [(s * 0.025, 0.15, -0.035)]), "FAST")
    o.append(ch)
    # guardamanos rectangular de cantos achaflanados con M-LOK a los lados (2 filas) y abajo
    fe = prism("guardamanos", [(0.215, 0.022), (0.575, 0.022), (0.578, 0.016), (0.578, -0.028), (0.572, -0.034),
                               (0.215, -0.034)], 0.054, c, A, bevel=0.0018, angle=30)          # con 3,5 mm los biseles de las dos caras de la pared (5 mm) se pisaban y la cara quedaba rota
    cut(fe, cutters("c_tunel", c, (0.044, 0.38, 0.046), [(0, 0.4, -0.004)]))
    sl = []
    for i in range(6):
        y = 0.26 + i * 0.051
        for s in (-1, 1):
            sl.append((s * 0.027, y, 0.004))
            sl.append((s * 0.027, y, -0.019))
    cut(fe, cutters("c_mlok", c, (0.012, 0.032, 0.0075), sl))
    cut(fe, cutters("c_mlok", c, (0.0075, 0.032, 0.012), [(0, 0.26 + i * 0.051, -0.034) for i in range(6)]))
    o.append(fe)
    o.append(rail(c, "riel", -0.028, 0.578, RIEL_Z, A))
    # el riel pasa por arriba de la acción apoyado en dos puentes atornillados al cajón
    for y in (0.012, 0.185):
        o.append(box("puente_riel", (0.014, 0.024, 0.011), (0, y, 0.021), c, A, bevel=0.0007))
    # pozo del cargador acampanado y retén a paleta, guardamonte integrado
    labio = box("labio_pozo", (0.038, 0.088, 0.008), (0, 0.141, -0.061), c, A, bevel=0.0015)
    cut(labio, cutters("c_pozo", c, (0.029, 0.079, 0.04), [(0, 0.141, -0.061)]), "FAST")
    o.append(labio)
    o.append(box("reten_paleta", (0.014, 0.006, 0.016), (0, 0.094, -0.068), c, A, bevel=0.0012))
    o.append(tube("guardamonte", [(0, 0.09, -0.052), (0, 0.086, -0.074), (0, 0.07, -0.082), (0, 0.03, -0.082), (0, 0.012, -0.045)],
                  0.0045, c, A))
    o.append(prism("cola_disparador", [(0.056, -0.045), (0.06, -0.045), (0.062, -0.06), (0.057, -0.072), (0.053, -0.07), (0.056, -0.058)],
                   0.0065, c, M["steel_bright"], bevel=0.0005))
    for y in (0.02, 0.19):
        o.append(cyl("tornillo_accion", 0.0042, 0.003, (0, y, -0.0505), c, M["steel"], axis="Z", segs=10))
    # empuñadura tipo AR con dedera
    grip = [(0.012, -0.045), (-0.006, -0.058), (-0.024, -0.142), (-0.03, -0.152), (-0.058, -0.152), (-0.06, -0.14),
            (-0.042, -0.046), (-0.029, -0.027)]
    o.append(prism("empunadura", grip, 0.031, c, M["poly"], bevel=0.005, angle=25))

    # --- bisagra y culata plegable (aluminio + polímero), carrillera regulable y cantonera
    o.append(prism("bisagra", [(-0.03, 0.02), (-0.052, 0.02), (-0.052, -0.04), (-0.03, -0.042)], 0.046, c, A, bevel=0.002))
    o.append(cyl("perno_bisagra", 0.0045, 0.06, (0.0, -0.041, -0.01), c, M["steel"], axis="Z", segs=10))
    o.append(box("boton_plegado", (0.006, 0.01, 0.01), (-0.025, -0.044, 0.004), c, M["steel"], bevel=0.0012))
    viga = prism("culata_viga", [(-0.052, 0.012), (-0.255, 0.012), (-0.27, 0.0), (-0.27, -0.032), (-0.052, -0.032)], 0.036, c, A,
                 bevel=0.002, angle=30)
    cut(viga, cutters("c_aligerar", c, (0.05, 0.05, 0.016), [(0, -0.12, -0.012), (0, -0.19, -0.012)]), "FAST")
    o.append(viga)
    o.append(prism("culata_inferior", [(-0.09, -0.032), (-0.27, -0.032), (-0.27, -0.118), (-0.255, -0.118), (-0.105, -0.045)],
                   0.03, c, A, bevel=0.002, angle=30))
    o.append(rail(c, "riel_monopie", -0.245, -0.16, -0.06, A))
    o.append(prism("carrillera", [(-0.11, 0.014), (-0.262, 0.014), (-0.262, 0.036), (-0.13, 0.035), (-0.112, 0.024)], 0.034, c,
                   M["poly"], bevel=0.005, angle=25))
    o.append(cyl("perilla_carrillera", 0.0072, 0.01, (-0.022, -0.17, 0.004), c, A, axis="X", segs=14))
    o.append(cyl("perilla_largo", 0.0072, 0.01, (-0.02, -0.262, -0.07), c, A, axis="X", segs=14))
    o.append(prism("cantonera", [(-0.27, 0.03), (-0.293, 0.028), (-0.295, -0.115), (-0.29, -0.126), (-0.27, -0.124)], 0.044, c,
                   M["rubber"], bevel=0.004, angle=25))
    for s in (-1, 1):
        o.append(cyl("taza_qd", 0.0072, 0.004, (s * 0.029, 0.55, -0.006), c, M["steel"], axis="X", segs=14))
        o.append(cyl("taza_qd", 0.0072, 0.004, (s * 0.02, -0.235, -0.01), c, M["steel"], axis="X", segs=14))
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", "Remington 700 MLR (acción 700 en chasis Magpul Pro 700)", [base, bol])
    MARK["Grip"] = Vector((0, -0.03, -0.1))
    MARK["Support"] = Vector((0, 0.42, -0.04))
    MARK["Rail"] = Vector((0, 0.1, RIEL_Z))
    MARK["MagPos"] = Vector((0, 0.141, -0.085))
    MARK["MagWell"] = Vector((0, 0.141, -0.045))
    MARK["Ejection"] = Vector((0.018, 0.08, 0.004))
    MARK["BipodMount"] = Vector((0, 0.55, -0.036))

def barrels():
    # pesado con 6 estrías exteriores (fluted; las estrías sólo en la alta → se ven por el mapa normal)
    for pid, name, L, r0, r1, rosca in (("rm_barrel_24_65", '24" pesado acanalado roscado · 6,5 Creedmoor', 24, 0.0152, 0.0105, True),
                                        ("rm_barrel_22_308", '22" pesado acanalado roscado · .308 Winchester', 22, 0.0152, 0.0108, True),
                                        ("rm_barrel_26_65", '26" pesado acanalado roscado · 6,5 Creedmoor', 26, 0.0155, 0.0105, True)):
        c = coll(pid)
        y1 = 0.17 + L * IN
        bar = lathe("canon", [(0.215, r0), (0.31, r0), (0.36, r0 * 0.95), (y1 - 0.003, r1), (y1, r1 * 0.86)], c, M["steel"], segs=24, angle=20)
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
