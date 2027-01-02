"""Tikka T3x TAC A1. Referencias: Sako/Tikka (ficha «Designed for surgical precision»), Gun Digest («Tikka Goes
Full-Fledged Tactical with T3x TAC A1»), Athlon Outdoors (reseña 6,5 CM 24") y GunsAmerica (reseña completa): acción T3x
de acción corta (cajón cilíndrico liso, cerrojo de dos tetones con cuerpo de 70°, manija grande), CHASIS de aluminio de una
pieza con riel Picatinny 0 MOA integrado en TODO el largo, guardamanos con ranuras M-LOK, empuñadura tipo AR, culata
PLEGABLE a la izquierda con carrillera y largo regulables y riel inferior para monopié, cargador de acero de dos hileras
(10, propio de Tikka), cañón «medium» de 24" (6,5 CM 1:8"; .308 1:11") roscado 5/8"-24 con freno de boca de fábrica.
≈ 5,1 kg (11,2 lb), 1104 mm abierto. Marco igual que el RPR: eje del ánima z = 0, +Y hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "tikka_t3x_tac_a1"
NAME = "Tikka T3x TAC A1"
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
    act = lathe("cajon", [(0.0, 0.0165), (0.205, 0.0165)], c, M["steel"], segs=28, angle=30)
    cut(act, cutters("c_ventana", c, (0.03, 0.056, 0.016), [(0.018, 0.078, 0.006)]))
    o.append(act)
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0118), (-0.024, 0.0118), (-0.034, 0.0085), (-0.037, 0.0)], c, M["steel"], segs=20))
    o.append(box("seguro", (0.0045, 0.014, 0.005), (0.0148, 0.004, 0.0115), c, M["steel"], bevel=0.0007))
    o.append(box("marca_safe", (0.0004, 0.003, 0.0012), (0.0171, 0.012, 0.0135), c, M["accent"], bevel=0.0))
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.0086), (0.16, 0.0086)], c, M["steel_bright"], segs=16))
    bolt.append(tube("manija_cerrojo", [(0.006, 0.03, 0.004), (0.036, 0.03, -0.008), (0.05, 0.029, -0.02)], 0.0045, c, M["steel"]))
    bolt.append(lathe("perilla_cerrojo", [(-0.013, 0.0), (-0.012, 0.0075), (-0.005, 0.0115), (0.005, 0.0115), (0.012, 0.0075), (0.013, 0.0)],
                      c, M["poly"], segs=18, axis="Z", loc=(0.054, 0.028, -0.03)))
    o.extend(bolt)

    # --- chasis de una pieza: cuerpo, guardamanos y riel superior continuo
    # (los lados bajan a la mitad del cajón en la zona de la acción: se ven el cajón, la ventana y el cerrojo)
    cuerpo = [(0.215, 0.022), (0.2, 0.022), (0.19, 0.002), (0.0, 0.002), (-0.012, 0.012), (-0.03, 0.012), (-0.03, -0.03),
              (-0.005, -0.042), (0.015, -0.05), (0.095, -0.05), (0.1, -0.058), (0.18, -0.058), (0.215, -0.05)]
    ch = prism("chasis", cuerpo, 0.05, c, A, bevel=0.0018, angle=30)
    cut(ch, cutters("c_canal", c, (0.034, 0.3, 0.05), [(0, 0.1, 0.012)]), "FAST")
    cut(ch, cutters("c_pozo", c, (0.024, 0.07, 0.05), [(0, 0.138, -0.05)]), "FAST")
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
    labio = box("labio_pozo", (0.036, 0.082, 0.008), (0, 0.138, -0.061), c, A, bevel=0.0015)
    cut(labio, cutters("c_pozo", c, (0.026, 0.074, 0.04), [(0, 0.138, -0.061)]), "FAST")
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
    part(ID + "_base", "base", "Tikka T3x TAC A1 (acción y chasis con culata plegable)", [base, bol])
    MARK["Grip"] = Vector((0, -0.03, -0.1))
    MARK["Support"] = Vector((0, 0.42, -0.04))
    MARK["Rail"] = Vector((0, 0.1, RIEL_Z))
    MARK["MagPos"] = Vector((0, 0.138, -0.085))
    MARK["MagWell"] = Vector((0, 0.138, -0.045))
    MARK["Ejection"] = Vector((0.018, 0.08, 0.004))
    MARK["BipodMount"] = Vector((0, 0.55, -0.036))

def barrels():
    # perfil «medium»: 1,1" en el cajón → 0,75" en la boca, rosca 5/8"-24
    for pid, name, L, r0, r1 in (("tk_barrel_24_65", '24" medium · 6,5 Creedmoor', 24, 0.0142, 0.0097),
                                 ("tk_barrel_24_308", '24" medium · .308 Winchester', 24, 0.0142, 0.0099),
                                 ("tk_barrel_20_308", '20" medium · .308 Winchester', 20, 0.0142, 0.0102)):
        c = coll(pid)
        y1 = 0.163 + L * IN
        b = lathe("canon", [(0.205, r0), (0.29, r0), (0.4, r0 * 0.88), (y1 - 0.004, r1), (y1, r1 * 0.85)], c, M["steel"], segs=24, angle=20)
        th = lathe("rosca", [(y1, r1 * 0.62), (y1 + 0.014, r1 * 0.62)], c, M["steel_bright"], segs=14)
        part(pid, "barrel", name, [join([b, th], pid)], length_in=L, muzzle=[0.0, y1 + 0.014, 0.0])

def mags():
    """Cargadores de acero de dos hileras propios de Tikka (no AICS): cuerpo con nervio, base de polímero."""
    for pid, name, n, h in (("tk_mag_10", "Cargador Tikka de acero, 10 tiros", 10, 0.064), ("tk_mag_5", "Cargador Tikka corto, 5 tiros", 5, 0.034)):
        c = coll(pid)
        p = []
        y, z0 = 0.138, -0.046
        body = box("cargador", (0.022, 0.068, h), (0, y, z0 - h / 2), c, M["steel"], bevel=0.0012)
        p.append(body)
        for s in (-1, 1):
            p.append(box("nervio", (0.002, 0.05, h * 0.7), (s * 0.0115, y, z0 - h * 0.48), c, M["steel"], bevel=0.0006))
        p.append(box("base_cargador", (0.026, 0.074, 0.008), (0, y, z0 - h - 0.004), c, M["poly"], bevel=0.0018))
        p.append(box("labios", (0.016, 0.03, 0.004), (0, y - 0.01, z0 + 0.002), c, M["steel"], bevel=0.0005))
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
