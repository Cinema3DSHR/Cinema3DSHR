"""Ruger Precision Rifle (Gen 3) — fusil base + accesorios propios, livianos (bisel + normales endurecidas en vez de
texturas y polígonos). Marco: eje del ánima en z = 0, +Y hacia la boca, parte trasera del cajón en y = 0. Cada pieza se
guarda en su colección; los accesorios de boca y las miras en su marco local (se montan en un marcador)."""
import bpy, math
from mathutils import Vector
import lib
from lib import lathe, prism, box, cyl, tube, cut, cutters, join, finish

IN = 0.0254
M = None
PARTS = {}          # id -> {"slot", "name", "objs", "frame": "rifle"|"local", "info"}
UP_REF = []
MARK = {}

def coll(pid):
    c = bpy.data.collections.new(pid)
    bpy.context.scene.collection.children.link(c)
    return c

def part(pid, slot, name, objs, frame="rifle", **info):
    PARTS[pid] = {"slot": slot, "name": name, "objs": objs, "frame": frame, "info": info}

# ------------------------------------------------------------------------------------------------ cajón y armazón
def receiver():
    c = coll("rpr_base")
    o = []
    # cajón superior (aluminio, lados planos, ventana de expulsión a la derecha)
    up = prism("cajon_sup", [(0.0, -0.013), (0.215, -0.013), (0.215, 0.022), (0.2, 0.026), (0.012, 0.026), (0.0, 0.021)], 0.034, c, M["alu"])
    win = cutters("c_ventana", c, (0.03, 0.05, 0.016), [(0.025, 0.095, 0.004)])
    cut(up, win)
    rel = cutters("c_rebaje", c, (0.004, 0.13, 0.012), [(-0.018, 0.12, -0.002), (0.018, 0.08, 0.012)])
    cut(up, rel)
    o.append(up)
    UP_REF.append(up)
    # riel Picatinny de 20 MOA (inclinado 0,33°) con sus ranuras
    rail = box("riel", (0.0212, 0.235, 0.0045), (0, 0.105, 0.0285), c, M["alu"], bevel=0.0006)
    rail.rotation_euler = (math.radians(-0.33), 0, 0)
    teeth = cutters("c_riel", c, (0.03, 0.0053, 0.0035), [(0, 0.0 + i * 0.01, 0.0307) for i in range(24)])
    cut(rail, teeth, "FAST")
    o.append(rail)
    # tuerca del cañón / unión con el guardamanos
    o.append(lathe("tuerca", [(0.212, 0.0175), (0.222, 0.0175), (0.222, 0.0155), (0.232, 0.0155)], c, M["steel"], segs=20))
    # cajón inferior (pozo del cargador, guardamonte y alojamiento de la empuñadura)
    lo = prism("cajon_inf", [(-0.012, -0.013), (0.205, -0.013), (0.205, -0.036), (0.188, -0.046), (0.176, -0.052),
                              (0.176, -0.078), (0.098, -0.078), (0.098, -0.05), (0.092, -0.046), (0.03, -0.046),
                              (0.018, -0.05), (-0.006, -0.05), (-0.012, -0.03)], 0.03, c, M["alu"])
    mw = cutters("c_pozo", c, (0.028, 0.07, 0.04), [(0, 0.137, -0.085)])
    cut(lo, mw)
    o.append(lo)
    # palanca del retén del cargador (adelante del guardamonte)
    o.append(box("reten", (0.018, 0.008, 0.012), (0, 0.093, -0.072), c, M["steel"]))
    # guardamonte (varilla) y cola del disparador
    o.append(tube("guardamonte", [(0, 0.092, -0.047), (0, 0.092, -0.07), (0, 0.075, -0.075), (0, 0.035, -0.072), (0, 0.022, -0.05)], 0.0035, c, M["alu"]))
    o.append(prism("cola_disparador", [(0.058, -0.046), (0.062, -0.046), (0.063, -0.058), (0.059, -0.068), (0.055, -0.066), (0.058, -0.056)], 0.006, c, M["steel"], bevel=0.0005))
    # seguro (selector a la izquierda)
    o.append(cyl("seguro", 0.0055, 0.004, (-0.017, 0.032, -0.03), c, M["steel"], axis="X", segs=12))
    # bisagra plegable de la culata + tubo del amortiguador (estilo AR)
    o.append(box("bisagra", (0.03, 0.03, 0.03), (0, -0.027, -0.018), c, M["alu"], bevel=0.002))
    o.append(cyl("bisagra_perno", 0.006, 0.034, (0.0, -0.035, -0.003), c, M["steel"], axis="Z", segs=12))
    o.append(lathe("tubo_amort", [(-0.042, 0.0145), (-0.2, 0.0145), (-0.205, 0.012)], c, M["alu"], segs=20, loc=(0, 0, -0.016)))
    # cubierta del cerrojo (atrás del cajón) y cerrojo con manija
    o.append(lathe("cubierta_cerrojo", [(0.0, 0.0125), (-0.018, 0.0125), (-0.026, 0.009), (-0.03, 0.0)], c, M["steel"], segs=20, cap=False, loc=(0, 0.002, 0.003)))
    bolt = []
    bolt.append(lathe("cerrojo", [(0.02, 0.0095), (0.17, 0.0095)], c, M["steel_bright"], segs=16))
    bolt.append(tube("manija_cerrojo", [(0.008, 0.035, 0.004), (0.035, 0.032, -0.006), (0.048, 0.028, -0.014)], 0.0045, c, M["steel"]))
    k = lathe("pomo_cerrojo", [(-0.001, 0.0), (0.0, 0.009), (0.01, 0.012), (0.024, 0.012), (0.03, 0.009), (0.031, 0.0)], c, M["poly"], segs=16, axis="X", loc=(0.045, 0.028, -0.015))
    bolt.append(k)
    o.extend(bolt)
    # guardamanos flotante M-LOK (octógono redondeado) con ranuras a los costados y abajo
    hg = lathe("guardamanos", [(0.232, 0.0265), (0.6, 0.0265)], c, M["alu"], segs=8, bevel=0.003, angle=20)
    hg.rotation_euler = (0, math.radians(22.5), 0)
    ys = [0.27 + i * 0.045 for i in range(7)]
    sl = []
    for ang in (0, 45, 135, 180, 270):
        a = math.radians(ang)
        for y in ys:
            sl.append((math.cos(a) * 0.027, y + 0.02, math.sin(a) * 0.027))
    # una caja por ranura, orientadas a mano (giro alrededor de Y según el ángulo)
    import bmesh
    bm = bmesh.new()
    for ang in (0, 45, 135, 180, 225, 315):
        a = math.radians(ang)
        for y in ys:
            r = bmesh.ops.create_cube(bm, size=1.0)
            vs = r["verts"]
            bmesh.ops.scale(bm, vec=(0.012, 0.032, 0.007), verts=vs)
            from mathutils import Matrix
            bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(-a, 3, "Y"))
            bmesh.ops.translate(bm, verts=vs, vec=(math.cos(a) * 0.027, y + 0.02, math.sin(a) * 0.027))
    me = bpy.data.meshes.new("c_mlok")
    bm.to_mesh(me)
    bm.free()
    cm = bpy.data.objects.new("c_mlok", me)
    c.objects.link(cm)
    cut(hg, cm, "FAST")
    o.append(hg)
    # tramo corto de riel arriba, adelante, y anclajes QD
    o.append(box("riel_frontal", (0.0212, 0.06, 0.004), (0, 0.565, 0.0285), c, M["alu"], bevel=0.0006))
    o.append(cyl("qd_izq", 0.007, 0.006, (-0.028, 0.53, -0.005), c, M["steel"], axis="X", segs=12))
    o.append(cyl("qd_der", 0.007, 0.006, (0.028, 0.53, -0.005), c, M["steel"], axis="X", segs=12))
    o.append(box("riel_bipode", (0.0212, 0.05, 0.004), (0, 0.565, -0.028), c, M["alu"], bevel=0.0006))
    o += details(c)
    base = join([x for x in o if x not in bolt], "RPR_base")
    bol = join(bolt, "Bolt")
    part("rpr_base", "base", "Ruger Precision Rifle (cajón, guardamanos)", [base, bol])
    MARK["Grip"] = Vector((0, 0.04, -0.09))
    MARK["Support"] = Vector((0, 0.45, -0.03))
    MARK["Rail"] = Vector((0, 0.1, 0.0307))
    MARK["MagPos"] = Vector((0, 0.137, -0.078))
    MARK["Ejection"] = Vector((0.018, 0.095, 0.004))
    MARK["BipodMount"] = Vector((0, 0.565, -0.03))
    MARK["MagWell"] = Vector((0, 0.138, -0.05))

# ------------------------------------------------------------------------------------------------ detalles finos
def screw(c, name, loc, axis="X", r=0.0032, head=0.0016, hexs=True):
    """Tornillo Allen: cabeza cilíndrica de 10 lados con el hueco hexagonal (6 lados, hundido). ~60 triángulos."""
    p = []
    p.append(lathe(name, [(0.0, r), (head, r * 0.92), (head, 0.0)], c, M["steel"], segs=10, axis=axis, loc=loc, cap=True))
    if hexs:
        p.append(lathe(name + "_hex", [(head + 0.0001, r * 0.45), (head + 0.0002, r * 0.45)], c, M["rubber"], segs=6, axis=axis, loc=loc, cap=True))
    return p

def details(c):
    d = []
    # pernos de desarme del cajón inferior (adelante y atrás), a los dos lados
    for x in (0.0152, -0.0152):
        ax = "X" if x > 0 else "-X"
        for y, z in ((0.195, -0.022), (-0.004, -0.03)):
            d.append(lathe("perno", [(0.0, 0.0034), (0.0012, 0.0034), (0.0012, 0.0)], c, M["steel"], segs=10, axis="X", loc=(x if x > 0 else x - 0.0012, y, z)))
    # tornillos del cajón superior (los que sujetan el riel) y del guardamanos
    for y in (0.03, 0.09, 0.15):
        d += screw(c, "tornillo_riel", (0.0, y, 0.0335), axis="Z", r=0.0022, head=0.0008)
    for y in (0.245, 0.275):
        for x in (0.0262, -0.0262 - 0.0016):
            d += screw(c, "tornillo_guardamanos", (x, y, -0.008), axis="X", r=0.0026, head=0.0016)
    # línea de unión entre cajón superior e inferior (ranura fina) y estrías del cubre-cerrojo
    g = cutters("c_union", c, (0.04, 0.2, 0.0012), [(0, 0.1, -0.0128)])
    cut(UP_REF[0], g, "FAST")
    # estrías de agarre en la parte trasera del cajón (ranuras verticales poco profundas)
    for i in range(5):
        for x in (0.0172, -0.0172):
            d.append(box("estria", (0.0012, 0.0014, 0.018), (x, 0.006 + i * 0.0035, 0.008), c, M["alu"], bevel=0.0003))
    # selector de seguro con su palanca y marcas
    d.append(box("palanca_seguro", (0.002, 0.014, 0.004), (-0.0195, 0.032, -0.03), c, M["steel"], bevel=0.0004))
    d.append(box("marca_safe", (0.0004, 0.004, 0.0015), (-0.0151, 0.024, -0.022), c, M["white"], bevel=0.0))
    d.append(box("marca_fire", (0.0004, 0.004, 0.0015), (-0.0151, 0.024, -0.038), c, M["accent"], bevel=0.0))
    # tornillo de ajuste del disparador (detrás de la cola) y retén del cerrojo
    d.append(cyl("ajuste_disparador", 0.0016, 0.006, (0, 0.05, -0.047), c, M["steel"], axis="Z", segs=8))
    d.append(box("reten_cerrojo", (0.004, 0.012, 0.004), (-0.0175, 0.012, 0.012), c, M["steel"], bevel=0.0005))
    # numeración del riel: marcas blancas cada 5 ranuras (como el «T-mark» de los rieles reales)
    for i in range(0, 24, 5):
        d.append(box("num_riel", (0.0006, 0.002, 0.0008), (0.0108, i * 0.01 + 0.005, 0.0306), c, M["white"], bevel=0.0))
    # cortes de la unión y estrías se aplican al cajón superior (el primer objeto con «cajon_sup»)
    return [x for x in d if not x.name.startswith("c_")]

# ------------------------------------------------------------------------------------------------ empuñaduras
def grips():
    c = coll("rpr_grip_std")
    g = prism("empunadura", [(0.0, -0.046), (0.03, -0.046), (0.026, -0.07), (0.022, -0.1), (0.012, -0.14), (-0.012, -0.148),
                             (-0.032, -0.145), (-0.026, -0.1), (-0.014, -0.06)], 0.028, c, M["poly"], bevel=0.003, angle=25)
    part("rpr_grip_std", "grip", "Empuñadura estándar", [g])
    c = coll("rpr_grip_vert")
    g = prism("empunadura_vertical", [(0.002, -0.046), (0.032, -0.046), (0.032, -0.08), (0.03, -0.14), (0.026, -0.152),
                                       (-0.006, -0.152), (-0.012, -0.12), (-0.012, -0.08), (-0.006, -0.06)], 0.03, c, M["poly"], bevel=0.003, angle=25)
    shelf = box("apoyo_pulgar", (0.034, 0.03, 0.006), (0.0, 0.0, -0.05), c, M["poly"])
    part("rpr_grip_vert", "grip", "Empuñadura vertical de precisión", [join([g, shelf], "grip_v")])

# ------------------------------------------------------------------------------------------------ culatas
def stocks():
    # Culata de serie: plegable, ajustable (largo y carrillera), esqueleto
    c = coll("rpr_stock_msr")
    p = []
    p.append(prism("culata_lomo", [(-0.04, -0.002), (-0.29, -0.002), (-0.3, 0.0), (-0.3, -0.026), (-0.06, -0.034), (-0.04, -0.03)], 0.03, c, M["poly"], bevel=0.002))
    p.append(prism("carrillera", [(-0.12, 0.0), (-0.28, 0.0), (-0.28, 0.022), (-0.135, 0.022)], 0.032, c, M["poly"], bevel=0.003))
    p.append(cyl("carrillera_poste", 0.004, 0.02, (0, -0.2, 0.0), c, M["steel"], axis="Z", segs=10))
    p.append(prism("culata_inferior", [(-0.07, -0.03), (-0.3, -0.1), (-0.3, -0.118), (-0.06, -0.045)], 0.026, c, M["poly"], bevel=0.002))
    p.append(prism("cantonera", [(-0.3, 0.025), (-0.322, 0.025), (-0.322, -0.125), (-0.3, -0.125)], 0.036, c, M["rubber"], bevel=0.004))
    p.append(prism("monopie_base", [(-0.22, -0.074), (-0.26, -0.087), (-0.26, -0.1), (-0.22, -0.09)], 0.024, c, M["poly"]))
    p.append(cyl("perilla_largo", 0.007, 0.04, (0.0, -0.29, -0.012), c, M["steel"], axis="X", segs=12))
    part("rpr_stock_msr", "stock", "Culata de serie plegable y ajustable", [join(p, "stock_msr")])
    # Culata fija de precisión (tipo chasis, maciza, con riel inferior para el saco)
    c = coll("rpr_stock_fixed")
    p = []
    p.append(prism("culata_fija", [(-0.03, 0.0), (-0.31, 0.012), (-0.31, -0.13), (-0.25, -0.13), (-0.17, -0.07), (-0.07, -0.06), (-0.03, -0.035)], 0.034, c, M["alu"], bevel=0.003))
    ho = cutters("c_alivio", c, (0.05, 0.07, 0.035), [(0, -0.17, -0.035)])
    cut(p[0], ho)
    p.append(prism("carrillera_fija", [(-0.1, 0.0), (-0.29, 0.012), (-0.29, 0.036), (-0.11, 0.024)], 0.034, c, M["poly"], bevel=0.003))
    p.append(prism("cantonera_fija", [(-0.31, 0.04), (-0.332, 0.04), (-0.332, -0.135), (-0.31, -0.135)], 0.038, c, M["rubber"], bevel=0.004))
    p.append(box("riel_inferior", (0.02, 0.08, 0.005), (0, -0.21, -0.103), c, M["alu"], bevel=0.0006))
    part("rpr_stock_fixed", "stock", "Culata fija de precisión", [join(p, "stock_fixed")])
    # Culata liviana (tubo y cantonera)
    c = coll("rpr_stock_light")
    p = []
    p.append(prism("culata_liviana", [(-0.04, 0.004), (-0.28, 0.004), (-0.3, -0.004), (-0.3, -0.03), (-0.04, -0.03)], 0.028, c, M["cerakote"], bevel=0.002))
    p.append(tube("varilla", [(0, -0.06, -0.035), (0, -0.29, -0.1)], 0.006, c, M["cerakote"]))
    p.append(prism("cantonera_liv", [(-0.3, 0.012), (-0.318, 0.012), (-0.318, -0.11), (-0.3, -0.11)], 0.032, c, M["rubber"], bevel=0.004))
    part("rpr_stock_light", "stock", "Culata liviana de tubo", [join(p, "stock_light")])

# ------------------------------------------------------------------------------------------------ cañones
def barrels():
    defs = [("rpr_barrel_20", '20" (508 mm) · .308 Win', 20, False, 0.0145, 0.0115),
            ("rpr_barrel_24", '24" (610 mm) · 6,5 Creedmoor (de serie)', 24, False, 0.0145, 0.0112),
            ("rpr_barrel_26h", '26" pesado estriado (660 mm) · 6,5 PRC', 26, True, 0.0155, 0.0135)]
    for pid, name, L, fluted, r0, r1 in defs:
        c = coll(pid)
        y0 = 0.17                                   # cara del cerrojo
        y1 = y0 + L * IN
        prof = [(0.23, r0), (0.6, r0 * 0.94), (y1 - 0.012, r1), (y1 - 0.004, r1), (y1, r1 * 0.75)]
        b = lathe("canon", prof, c, M["steel"], segs=20 if not fluted else 24, cap=True, angle=20)
        if fluted:
            import bmesh
            from mathutils import Matrix
            bm = bmesh.new()
            for i in range(6):
                a = 2 * math.pi * i / 6
                r = bmesh.ops.create_cube(bm, size=1.0)
                vs = r["verts"]
                bmesh.ops.scale(bm, vec=(0.006, 0.26, 0.006), verts=vs)
                bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(a, 3, "Y"))
                bmesh.ops.translate(bm, verts=vs, vec=(math.cos(a) * r0 * 1.05, 0.62 + 0.13, math.sin(a) * r0 * 1.05))
            me = bpy.data.meshes.new("c_estrias")
            bm.to_mesh(me)
            bm.free()
            fl = bpy.data.objects.new("c_estrias", me)
            c.objects.link(fl)
            cut(b, fl, "FAST")
        # rosca expuesta (5/8"-24) como anillos
        th = lathe("rosca", [(y1, r1 * 0.72), (y1 + 0.014, r1 * 0.72)], c, M["steel_bright"], segs=16)
        part(pid, "barrel", name, [join([b, th], pid)], length_in=L, muzzle=[0.0, y1 + 0.014, 0.0])

# ------------------------------------------------------------------------------------------------ boca (marco local: y=0 en la rosca)
def muzzles():
    c = coll("rpr_muzzle_brake")
    br = lathe("freno", [(0.0, 0.0122), (0.058, 0.0122), (0.062, 0.0105), (0.062, 0.0)], c, M["steel"], segs=16)
    ports = cutters("c_puertos", c, (0.04, 0.008, 0.012), [(0, 0.014 + i * 0.013, 0) for i in range(4)])
    cut(br, ports)
    bore = cutters("c_anima", c, (0.008, 0.2, 0.008), [(0, 0.05, 0)])
    cut(br, bore, "FAST")
    part("rpr_muzzle_brake", "muzzle", "Freno de boca híbrido (de serie)", [br], frame="local", length=0.062, suppressed=False)
    c = coll("rpr_muzzle_cap")
    cp = lathe("protector", [(0.0, 0.0105), (0.016, 0.0105), (0.019, 0.0085), (0.019, 0.0)], c, M["steel"], segs=16)
    part("rpr_muzzle_cap", "muzzle", "Protector de rosca", [cp], frame="local", length=0.019, suppressed=False)
    for pid, name, L, R in (("rpr_supp_short", "Supresor corto (titanio)", 0.13, 0.0205), ("rpr_supp_long", "Supresor largo (acero)", 0.2, 0.0235)):
        c = coll(pid)
        prof = [(0.0, 0.012), (0.012, 0.014), (0.02, R), (L - 0.012, R), (L - 0.004, R * 0.9), (L, R * 0.5), (L, 0.0)]
        s = lathe("supresor", prof, c, M["steel"] if L > 0.15 else M["cerakote"], segs=24, angle=25)
        ring = lathe("anillo_traba", [(0.0, 0.0145), (0.01, 0.0145)], c, M["steel_bright"], segs=16)
        part(pid, "muzzle", name, [join([s, ring], pid)], frame="local", length=L, suppressed=True)

# ------------------------------------------------------------------------------------------------ cargadores
def mags():
    for pid, name, n, h in (("rpr_mag_5", "Cargador de 5 tiros", 5, 0.055), ("rpr_mag_10", "Cargador de 10 tiros (de serie)", 10, 0.085), ("rpr_mag_20", "Cargador de 20 tiros", 20, 0.15)):
        c = coll(pid)
        y0, y1 = 0.104, 0.172
        top = -0.05
        p = []
        body = prism("cuerpo", [(y0, top), (y1, top), (y1 + 0.002 * h / 0.085, top - h), (y0 + 0.004 * h / 0.085, top - h)], 0.024, c, M["steel"], bevel=0.0012)
        p.append(body)
        p.append(prism("base", [(y0 - 0.003, top - h), (y1 + 0.006, top - h), (y1 + 0.006, top - h - 0.008), (y0 - 0.003, top - h - 0.008)], 0.028, c, M["poly"], bevel=0.0015))
        rib = cutters("c_nervio", c, (0.03, y1 - y0 - 0.02, 0.003), [(0, (y0 + y1) / 2, top - h * 0.3 - 0.01 * i) for i in range(2)])
        cut(body, rib, "FAST")
        # cartucho de arriba (se ve por la ventana de expulsión al abrir el cerrojo)
        p.append(lathe("vaina", [(0.105, 0.0059), (0.152, 0.0059), (0.157, 0.0042), (0.162, 0.0042)], c, M["brass"], segs=12, loc=(0.0, 0.0, -0.039)))
        p.append(lathe("punta", [(0.162, 0.0033), (0.175, 0.0026), (0.186, 0.0005)], c, M["copper"], segs=12, loc=(0.0, 0.0, -0.039)))
        part(pid, "mag", name, [join(p, pid)], rounds=n)

# ------------------------------------------------------------------------------------------------ miras (marco local: base del anillo en el riel, y=0 centro)
def rings(c, tube_r, height, spread=0.1):
    p = []
    for y in (-spread / 2, spread / 2):
        p.append(prism("base_anillo", [(y - 0.012, 0.0), (y + 0.012, 0.0), (y + 0.01, height - tube_r), (y - 0.01, height - tube_r)], 0.03, c, M["alu"], bevel=0.0015))
        p.append(lathe("anillo", [(y - 0.011, tube_r + 0.003), (y + 0.011, tube_r + 0.003)], c, M["alu"], segs=20, loc=(0, 0, height)))
        p.append(box("tornillo_anillo", (0.006, 0.006, 0.006), (0.022, y, 0.006), c, M["steel"], bevel=0.0008))
    return p

def scope(pid, name, tube_r, obj_r, eye_r, length, obj_len, height, mag, turret_h, c_mat=None):
    c = coll(pid)
    L = length
    rear, front = -L * 0.42, L * 0.58
    prof = [(rear, eye_r * 0.85), (rear + 0.005, eye_r), (rear + 0.07, eye_r), (rear + 0.1, tube_r * 1.1),
            (rear + 0.11, tube_r), (front - obj_len - 0.03, tube_r), (front - obj_len, obj_r * 0.92), (front - 0.008, obj_r),
            (front, obj_r * 0.96), (front, 0.0)]
    p = []
    body = lathe("cuerpo", prof, c, c_mat or M["alu"], segs=28, loc=(0, 0, height), angle=25)
    p.append(body)
    p.append(lathe("lente_obj", [(front + 0.0005, obj_r * 0.86), (front + 0.0006, 0.0)], c, M["glass"], segs=28, loc=(0, 0, height), cap=False))
    p.append(lathe("lente_ocu", [(rear - 0.0006, 0.0), (rear - 0.0005, eye_r * 0.8)], c, M["glass"], segs=24, loc=(0, 0, height), cap=False))
    # silla de torretas: elevación arriba, deriva a la derecha, paralaje / iluminación a la izquierda
    ty = rear + 0.11 + 0.06
    p.append(lathe("silla", [(-0.022, tube_r * 1.35), (0.022, tube_r * 1.35)], c, M["alu"], segs=16, loc=(0, ty, height)))
    p.append(lathe("torreta_elev", [(0.0, 0.017), (turret_h * 0.6, 0.017), (turret_h * 0.62, 0.019), (turret_h, 0.019), (turret_h + 0.002, 0.016)], c, M["alu"], segs=20, axis="Z", loc=(0, ty, height + tube_r * 1.2)))
    p.append(lathe("torreta_der", [(0.0, 0.014), (turret_h * 0.8, 0.015)], c, M["alu"], segs=18, axis="X", loc=(tube_r * 1.2, ty, height)))
    p.append(lathe("torreta_izq", [(0.0, 0.016), (-turret_h * 0.6, 0.017)], c, M["alu"], segs=18, axis="X", loc=(-tube_r * 1.2, ty, height)))
    p.append(box("marca_cero", (0.002, 0.004, 0.002), (0, ty - 0.019, height + tube_r * 1.2 + turret_h), c, M["white"], bevel=0.0))
    # anillo de aumentos en el ocular
    p.append(lathe("anillo_aumentos", [(rear + 0.075, eye_r * 1.02), (rear + 0.095, eye_r * 1.02)], c, M["rubber"], segs=24, loc=(0, 0, height)))
    p.append(box("palanca_aumentos", (0.004, 0.008, 0.012), (eye_r * 0.7, rear + 0.085, height + eye_r * 0.8), c, M["alu"]))
    p += rings(c, tube_r, height)
    part(pid, "optic", name, [join(p, pid)], frame="local", magnification=mag, eye=[0.0, rear, height])

def digital_scope(pid, name, mag, body_len, obj_r, height, tint):
    """Mira digital (nocturna o térmica): cuerpo de caja con el sensor adelante, pantalla y ocular atrás, botonera arriba
    y batería al costado. Más pesada que una óptica."""
    c = coll(pid)
    p = []
    L = body_len
    rear, front = -L * 0.45, L * 0.55
    p.append(prism("caja", [(rear + 0.03, height - 0.03), (front - 0.04, height - 0.032), (front - 0.04, height + 0.034), (rear + 0.03, height + 0.03)], 0.06, c, M["alu"], bevel=0.004, angle=25))
    p.append(lathe("objetivo", [(front - 0.05, obj_r * 0.9), (front - 0.01, obj_r), (front, obj_r * 0.95), (front, 0.0)], c, M["alu"], segs=24, loc=(0, 0, height)))
    p.append(lathe("lente_sensor", [(front + 0.0005, obj_r * 0.8), (front + 0.0006, 0.0)], c, tint, segs=24, loc=(0, 0, height), cap=False))
    p.append(lathe("ocular", [(rear - 0.03, 0.02), (rear + 0.035, 0.021)], c, M["rubber"], segs=20, loc=(0, 0, height)))
    p.append(lathe("pantalla", [(rear - 0.0305, 0.0), (rear - 0.0304, 0.016)], c, tint, segs=16, loc=(0, 0, height), cap=False))
    for i, y in enumerate((-0.02, 0.0, 0.02)):
        p.append(cyl("boton_%d" % i, 0.006, 0.006, (0.0, y, height + 0.037), c, M["rubber"], axis="Z", segs=10))
    p.append(lathe("bateria", [(0.0, 0.011), (0.075, 0.011)], c, M["poly"], segs=14, axis="Y", loc=(0.04, -0.035, height + 0.005)))
    p.append(box("perilla_enfoque", (0.014, 0.012, 0.012), (-0.034, front - 0.06, height), c, M["rubber"], bevel=0.002))
    p += rings(c, 0.018, height, spread=0.08)
    part(pid, "optic", name, [join(p, pid)], frame="local", magnification=mag, eye=[0.0, rear - 0.03, height])

def optics():
    scope("rpr_scope_lpvo", "Mira LPVO 1-6×24 (corta distancia)", 0.015, 0.0155, 0.021, 0.27, 0.02, 0.034, [1, 6], 0.016)
    scope("rpr_scope_mid", "Mira táctica 3-15×44 (media distancia)", 0.015, 0.025, 0.021, 0.31, 0.06, 0.038, [3, 15], 0.02)
    scope("rpr_scope_long", "Mira táctica 5-25×56 (larga distancia)", 0.017, 0.031, 0.022, 0.37, 0.075, 0.043, [5, 25], 0.026)
    digital_scope("rpr_scope_nv", "Mira nocturna digital 4-16×", [4, 16], 0.27, 0.028, 0.048, lib.mat("lente_nocturna", (0.05, 0.25, 0.08), metal=0.3, rough=0.05, spec=1.0, coat=1.0))
    digital_scope("rpr_scope_thermal", "Mira térmica 3-12×", [3, 12], 0.25, 0.034, 0.05, lib.mat("lente_termica", (0.12, 0.08, 0.04), metal=0.6, rough=0.12, spec=1.0, coat=1.0))

# ------------------------------------------------------------------------------------------------ bípode
def bipod():
    c = coll("rpr_bipod")
    p = []
    p.append(box("bipode_base", (0.03, 0.05, 0.014), (0, 0.565, -0.037), c, M["alu"], bevel=0.0015))
    for s in (-1, 1):
        p.append(tube("pata_" + str(s), [(s * 0.016, 0.57, -0.04), (s * 0.06, 0.585, -0.13), (s * 0.085, 0.6, -0.2)], 0.0052, c, M["alu"]))
        p.append(tube("pata_int_" + str(s), [(s * 0.085, 0.6, -0.2), (s * 0.1, 0.607, -0.24)], 0.0038, c, M["steel_bright"]))
        p.append(lathe("pie_" + str(s), [(0.0, 0.007), (0.012, 0.007), (0.016, 0.0)], c, M["rubber"], segs=10, axis="Z", loc=(s * 0.1, 0.607, -0.256)))
    part("rpr_bipod", "bipod", "Bípode", [join(p, "bipod")])

# ------------------------------------------------------------------------------------------------ piezas internas
def internals():
    """Lo que se ve en el primer plano del disparo (y en la vista de inspección): cerrojo de tres tetones con extractor,
    percutor (aguja) con su resorte, pieza de montaje, cartucho en la recámara (vaina, fulminante, bala) y un tramo del
    cañón cortado con el rayado de 6 estrías a la derecha (1 vuelta cada 8"). Sólo se carga para esa toma."""
    c = coll("rpr_internals")
    p = []
    bolt = []
    # cuerpo del cerrojo (tubo) con los 3 tetones al frente
    body = lathe("cerrojo_cuerpo", [(0.06, 0.0095), (0.165, 0.0095), (0.168, 0.0085)], c, M["steel_bright"], segs=24)
    # corte: se saca el cuarto de arriba a la derecha para ver la aguja percutora y el resorte adentro
    cw = cutters("c_corte_cerrojo", c, (0.02, 0.1, 0.02), [(0.01, 0.11, 0.01)])
    cut(body, cw)
    bolt.append(body)
    for i in range(3):
        a = 2 * math.pi * i / 3 + math.pi / 2
        bolt.append(box("teton", (0.0055, 0.014, 0.0055), (math.cos(a) * 0.0108, 0.161, math.sin(a) * 0.0108), c, M["steel_bright"], bevel=0.0006))
    bolt.append(box("extractor", (0.0018, 0.018, 0.003), (0.0096, 0.157, 0.0), c, M["steel"], bevel=0.0003))
    bolt.append(cyl("eyector", 0.0012, 0.003, (-0.004, 0.169, -0.003), c, M["steel"], axis="Y", segs=8))
    # aguja percutora (percutor) que asoma por la cara del cerrojo, resorte helicoidal y pieza de montaje atrás
    fp = lathe("percutor", [(0.02, 0.0042), (0.145, 0.0042), (0.15, 0.0018), (0.1705, 0.0012), (0.171, 0.0)], c, M["steel_bright"], segs=12)
    spring_pts = []
    turns = 22
    for k in range(turns * 12 + 1):
        t = k / 12.0
        a = t * 2 * math.pi
        spring_pts.append((math.cos(a) * 0.0058, 0.03 + t * (0.1 / turns), math.sin(a) * 0.0058))
    spring = tube("resorte", spring_pts, 0.0008, c, M["steel"], segs=4)
    cock = lathe("pieza_montaje", [(-0.03, 0.0), (-0.03, 0.007), (0.0, 0.0085), (0.02, 0.0085), (0.02, 0.0)], c, M["steel"], segs=16)
    # cartucho en la recámara: vaina de latón, culote, fulminante (cobre) y bala de punta ojival
    case = lathe("vaina", [(0.168, 0.0), (0.168, 0.0058), (0.169, 0.0059), (0.1705, 0.0052), (0.172, 0.006), (0.2, 0.0059), (0.204, 0.0046), (0.212, 0.0037)], c, M["brass"], segs=20)
    primer = lathe("fulminante", [(0.1678, 0.0), (0.1678, 0.0024), (0.1685, 0.0024)], c, M["copper"], segs=12)
    bullet = lathe("bala", [(0.204, 0.0), (0.204, 0.0029), (0.21, 0.0033), (0.222, 0.0033), (0.232, 0.0025), (0.24, 0.0012), (0.244, 0.0)], c, M["copper"], segs=16)
    # tramo del cañón en corte (medio cilindro) con el rayado: 6 estrías helicoidales
    import bmesh
    bm = bmesh.new()
    y0, y1, R0, R1, segs, rings = 0.205, 0.32, 0.0145, 0.00335, 24, 12
    verts = []
    for j in range(rings + 1):
        y = y0 + (y1 - y0) * j / rings
        row = []
        for i in range(segs + 1):
            a = math.pi * i / segs                       # sólo la mitad de abajo: el corte deja ver adentro
            row.append((bm.verts.new((math.cos(a) * R0, y, -math.sin(a) * R0)), bm.verts.new((math.cos(a) * R1, y, -math.sin(a) * R1))))
        verts.append(row)
    for j in range(rings):
        for i in range(segs):
            o0, i0 = verts[j][i]
            o1, i1 = verts[j][i + 1]
            o2, i2 = verts[j + 1][i + 1]
            o3, i3 = verts[j + 1][i]
            bm.faces.new((o0, o3, o2, o1))
            bm.faces.new((i0, i1, i2, i3))
    for j in range(rings):
        for i in (0, segs):
            o0, i0 = verts[j][i]
            o3, i3 = verts[j + 1][i]
            bm.faces.new((o0, i0, i3, o3) if i == 0 else (o0, o3, i3, i0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("canon_corte")
    bm.to_mesh(me)
    bm.free()
    bar = bpy.data.objects.new("canon_corte", me)
    c.objects.link(bar)
    me.materials.append(M["steel"])
    finish(bar, bevel=0.0, angle=20)
    lands = []
    twist = 8 * IN                                       # 1 vuelta cada 8"
    for k in range(6):
        pts = []
        for j in range(25):
            y = y0 + (y1 - y0) * j / 24
            a = 2 * math.pi * k / 6 + 2 * math.pi * (y - y0) / twist
            pts.append((math.cos(a) * 0.00325, y, math.sin(a) * 0.00325))
        lands.append(tube("estria_%d" % k, pts, 0.00035, c, M["steel_bright"], segs=4))
    part("rpr_internals", "internals", "Piezas internas (cerrojo, percutor, cartucho, rayado)", [join(bolt, "BoltBody"), join([fp, cock], "FiringPin"), spring, join([case, primer], "Case"), bullet, join([bar] + lands, "BarrelCut")])

def build_all():
    global M
    M = lib.std_mats()
    receiver()
    grips()
    stocks()
    barrels()
    muzzles()
    mags()
    optics()
    bipod()
    internals()
    return PARTS, MARK
