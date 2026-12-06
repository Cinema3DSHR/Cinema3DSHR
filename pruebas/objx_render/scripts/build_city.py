"""Construye city_scene.blend (OPERACIÓN OBJETIVO X). Uso:  blender -b --python build_city.py
Todo es procedural (sin descargas): ciudad, edificio objetivo con 14 oficinas modeladas por dentro, azotea con estructuras, puente, río,
autos, farolas, puesto del francotirador. Los cinco 'collections' (BG, MID, TB_MAIN, TB_ROOFFRONT, INTERIOR, INT_FRONT, WINFRAME, FG) permiten
renderizar cada capa por separado (el resto como 'holdout')."""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from nodes_util import *
import materials as MT

rng = random.Random(20261206)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ------------------------------------------------------------------ colecciones
COLS = {}
for n in COLL:
    c = bpy.data.collections.new(n)
    scene.collection.children.link(c)
    COLS[n] = c

# ------------------------------------------------------------------ mallas base
def _mesh_cube():
    me = bpy.data.meshes.new("cubo")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    return me
def _mesh_cyl(seg=20):
    me = bpy.data.meshes.new("cil")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=0.5, radius2=0.5, depth=1.0)
    bm.to_mesh(me)
    bm.free()
    return me
def _mesh_sphere():
    me = bpy.data.meshes.new("esf")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=0.5)
    bm.to_mesh(me)
    for p in me.polygons:
        p.use_smooth = True
    bm.free()
    return me
BASE = {"cube": _mesh_cube(), "cyl": _mesh_cyl(), "sph": _mesh_sphere()}
_mesh_cache = {}
def mesh_for(kind, mat):
    k = (kind, mat.name)
    if k not in _mesh_cache:
        m = BASE[kind].copy()
        m.materials.append(mat)
        _mesh_cache[k] = m
    return _mesh_cache[k]

def put(name, kind, mat, col, loc, scale, rot=None):
    o = bpy.data.objects.new(name, mesh_for(kind, mat))
    o.location = loc
    o.scale = scale
    if rot is not None:
        o.rotation_euler = rot
    COLS[col].objects.link(o)
    return o

def box(name, x0, x1, y0, y1, z0, z1, mat, col):
    return put(name, "cube", mat, col, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0))

def cyl(name, cx, cy, z0, z1, d, mat, col, dy=None):
    return put(name, "cyl", mat, col, (cx, cy, (z0 + z1) / 2), (d, dy or d, z1 - z0))

def sph(name, cx, cy, cz, sx, sy, sz, mat, col):
    return put(name, "sph", mat, col, (cx, cy, cz), (sx, sy, sz))

def beam(name, p0, p1, th, mat, col):
    a, b = Vector(p0), Vector(p1)
    d = b - a
    L = d.length
    o = bpy.data.objects.new(name, mesh_for("cube", mat))
    o.location = (a + b) / 2
    o.scale = (th, th, L)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    COLS[col].objects.link(o)
    return o

# ------------------------------------------------------------------ materiales
FAC = [MT.facade("fac_a", None, 0.10, 0.50, 0.9, (0.36, 0.33, 0.30)),
       MT.facade("fac_b", None, 0.08, 0.45, 0.9, (0.30, 0.30, 0.32)),
       MT.facade("fac_c", None, 0.12, 0.55, 0.9, (0.38, 0.26, 0.22)),
       MT.facade("fac_d", None, 0.15, 0.55, 0.9, (0.20, 0.24, 0.30)),
       MT.facade("fac_e", None, 0.10, 0.50, 0.9, (0.55, 0.52, 0.48))]
FAC_TB = MT.facade("fac_objetivo", 0.37, 0.12, 0.0, 0.85, (0.27, 0.26, 0.25))
M_METAL = MT.simple("metal", (0.18, 0.19, 0.2, 1), 0.45, 0.7, 0.5, haze_strength=0.85)
M_METAL_L = MT.simple("metal_claro", (0.55, 0.56, 0.58, 1), 0.5, 0.6, 0.5, haze_strength=0.85)
M_RUST = MT.simple("oxido", (0.30, 0.13, 0.07, 1), 0.8, 0.2, 0.3, haze_strength=0.85)
M_TANK = MT.simple("tanque", (0.40, 0.33, 0.25, 1), 0.7, 0.3, 0.3, haze_strength=0.85)
M_CONC = MT.simple("hormigon", (0.33, 0.31, 0.29, 1), 0.9, 0.0, 0.2, haze_strength=0.85)
M_DARK = MT.simple("oscuro", (0.03, 0.03, 0.035, 1), 0.6, 0.2, 0.3, haze_strength=0.85)
M_TREE = MT.simple("arbol", (0.05, 0.09, 0.04, 1), 0.9, 0.0, 0.1, haze_strength=0.85)
M_ASPH = MT.new_mat("asfalto") if hasattr(MT, "new_mat") else None
M_RED = MT.emissive("luz_roja", (1.0, 0.04, 0.02, 1), 500.0)
M_LAMP = MT.emissive("farola", (1.0, 0.66, 0.30, 1), 220.0, 0.9)
M_LAMP2 = MT.emissive("farola_blanca", (0.85, 0.92, 1.0, 1), 160.0, 0.9)
M_HEAD = MT.emissive("faro", (1.0, 0.95, 0.85, 1), 90.0, 0.9)
M_TAIL = MT.emissive("piloto", (1.0, 0.05, 0.03, 1), 30.0, 0.9)
M_CAR = [MT.simple("auto%d" % i, c, 0.35, 0.5, 0.5, haze_strength=0.9) for i, c in enumerate(
    [(0.02, 0.02, 0.025, 1), (0.35, 0.02, 0.02, 1), (0.55, 0.55, 0.57, 1), (0.05, 0.08, 0.18, 1), (0.6, 0.45, 0.12, 1)])]
M_SIGN = MT.emissive("cartel", (1.0, 0.22, 0.32, 1), 18.0, 0.5)
M_SIGN2 = MT.emissive("cartel_azul", (0.2, 0.7, 1.0, 1), 14.0, 0.5)
# interior
M_CARPET = MT.simple("alfombra", (0.12, 0.10, 0.09, 1), 0.95, 0.0, 0.1)
M_CEIL = MT.simple("techo", (0.55, 0.53, 0.5, 1), 0.9, 0.0, 0.1)
M_IWALL = MT.simple("pared_int", (0.75, 0.62, 0.48, 1), 0.85, 0.0, 0.2)
M_IWALL2 = MT.simple("pared_int2", (0.30, 0.34, 0.36, 1), 0.85, 0.0, 0.2)
M_WOOD = MT.simple("madera", (0.20, 0.09, 0.04, 1), 0.45, 0.0, 0.5)
M_WOOD2 = MT.simple("madera_clara", (0.55, 0.36, 0.20, 1), 0.5, 0.0, 0.4)
M_LEATHER = MT.simple("cuero", (0.06, 0.035, 0.03, 1), 0.4, 0.0, 0.5)
M_FABRIC = MT.simple("tela", (0.18, 0.2, 0.26, 1), 0.9, 0.0, 0.1)
M_PLANT = MT.simple("planta", (0.04, 0.18, 0.05, 1), 0.7, 0.0, 0.2)
M_POT = MT.simple("maceta", (0.45, 0.25, 0.15, 1), 0.7, 0.0, 0.2)
M_PANEL = MT.emissive("panel_luz", (1.0, 0.86, 0.62, 1), 70.0)
M_PANEL_C = MT.emissive("panel_luz_fria", (0.8, 0.92, 1.0, 1), 55.0)
M_LAMPW = MT.emissive("lampara_escritorio", (1.0, 0.72, 0.38, 1), 160.0)
M_SCREEN = MT.emissive("pantalla", (0.55, 0.8, 1.0, 1), 30.0)
M_ART = MT.emissive("cuadro", (0.9, 0.4, 0.25, 1), 2.0)
M_BOOK = [MT.simple("libro%d" % i, c, 0.6, 0.0, 0.3) for i, c in enumerate(
    [(0.4, 0.05, 0.05, 1), (0.05, 0.12, 0.3, 1), (0.1, 0.25, 0.1, 1), (0.6, 0.5, 0.3, 1), (0.25, 0.2, 0.15, 1)])]
M_GLASS = MT.glass_pane("vidrio_ventanal")
M_FRAME = MT.simple("marco", (0.04, 0.04, 0.045, 1), 0.4, 0.8, 0.5)
M_SAND = MT.simple("sacos", (0.30, 0.25, 0.16, 1), 0.95, 0.0, 0.1)
M_ROCK = MT.simple("roca", (0.17, 0.15, 0.13, 1), 0.95, 0.0, 0.1)
M_NEST = MT.simple("nido", (0.20, 0.19, 0.18, 1), 0.9, 0.0, 0.2)
M_BLIND = MT.simple("persiana", (0.55, 0.5, 0.42, 1), 0.8, 0.0, 0.1)

def mat_asphalt():
    m = new_mat("asfalto")
    nt = m.node_tree
    n = node(nt, "ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 0.8
    n.inputs["Detail"].default_value = 6.0
    ramp = node(nt, "ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.012, 0.012, 0.014, 1)
    ramp.color_ramp.elements[1].color = (0.045, 0.043, 0.042, 1)
    link(nt, n.outputs["Fac"], ramp.inputs[0])
    p = principled(nt, rough=0.28, spec=0.7)
    link(nt, ramp.outputs[0], p.inputs["Base Color"])
    link(nt, M(nt, "ADD", 0.22, M(nt, "MULTIPLY", n.outputs["Fac"], 0.35)), p.inputs["Roughness"])
    out(nt, haze(nt, p.outputs[0], 0.95))
    return m
def mat_water():
    m = new_mat("agua")
    nt = m.node_tree
    tc = node(nt, "ShaderNodeTexCoord")
    mp = node(nt, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.9, 0.025, 1.0)
    link(nt, tc.outputs["Object"], mp.inputs[0])
    n = node(nt, "ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 2.0
    n.inputs["Detail"].default_value = 5.0
    link(nt, mp.outputs[0], n.inputs["Vector"])
    b = node(nt, "ShaderNodeBump")
    b.inputs["Strength"].default_value = 0.9
    b.inputs["Distance"].default_value = 0.6
    link(nt, n.outputs["Fac"], b.inputs["Height"])
    p = principled(nt, base=(0.004, 0.012, 0.016, 1), rough=0.06, spec=0.9)
    link(nt, b.outputs["Normal"], p.inputs["Normal"])
    out(nt, haze(nt, p.outputs[0], 0.9))
    return m
M_ASPH = mat_asphalt()
M_WATER = mat_water()

# ------------------------------------------------------------------ suelo y río
RIVER = (-150.0, -72.0)
def build_ground():
    box("suelo", -6000, 6000, 150, 6000, -2.0, 0.0, M_ASPH, "MID")
    # el río es una cuenca: banco (hormigón) a cada lado y agua más baja
    box("agua", RIVER[0], RIVER[1], 150, 6000, -1.9, -0.6, M_WATER, "MID")
    for sx, w in ((RIVER[0] - 3.0, 3.0), (RIVER[1], 3.0)):
        box("muelle", sx, sx + w, 150, 6000, -2.0, 3.0, M_CONC, "MID")
    # árboles en los muelles (copas oscuras)
    for side, x in (("izq", RIVER[0] - 8.0), ("der", RIVER[1] + 8.0)):
        y = 260.0
        while y < 1500.0:
            h = rng.uniform(7, 12)
            col = "MID" if y < 700 else "BG"
            cyl("tronco", x, y, 0, h * 0.55, 0.5, M_DARK, col)
            sph("copa", x, y, h * 0.8, rng.uniform(5, 7), rng.uniform(5, 7), h * 0.7, M_TREE, col)
            y += rng.uniform(11, 17)

# ------------------------------------------------------------------ ciudad
CITY_BOXES = []
def building(x0, x1, y0, y1, h, col, mat=None, top_detail=True, tier=0.0):
    CITY_BOXES.append([round(x0, 1), round(x1, 1), round(y0, 1), round(y1, 1), round(h, 1)])
    mat = mat or rng.choice(FAC)
    box("edif", x0, x1, y0, y1, 0.0, h, mat, col)
    if tier > 0.0:                       # coronamiento escalonado
        for i in range(2):
            s = 0.18 * (i + 1)
            box("corona", x0 + (x1 - x0) * s, x1 - (x1 - x0) * s, y0 + (y1 - y0) * s, y1 - (y1 - y0) * s, h, h + tier * (i + 1), mat, col)
    if top_detail:
        for i in range(rng.randint(1, 4)):
            w = rng.uniform(2.0, 6.0)
            bx = rng.uniform(x0 + 2, max(x0 + 3, x1 - w - 2))
            by = rng.uniform(y0 + 2, max(y0 + 3, y1 - w - 2))
            bh = rng.uniform(1.2, 3.5)
            box("techo_obj", bx, bx + w, by, by + w * rng.uniform(0.5, 1.2), h, h + bh, M_METAL_L if rng.random() < 0.5 else M_CONC, col)
        if rng.random() < 0.18:
            cx, cy = (x0 + x1) / 2 + rng.uniform(-4, 4), (y0 + y1) / 2 + rng.uniform(-4, 4)
            cyl("tanque", cx, cy, h + 2.0, h + 6.0, 4.0, M_TANK, col)
            for dx, dy in ((-1.4, -1.4), (1.4, -1.4), (-1.4, 1.4), (1.4, 1.4)):
                box("pata", cx + dx - 0.1, cx + dx + 0.1, cy + dy - 0.1, cy + dy + 0.1, h, h + 2.0, M_METAL, col)

PITCH = 100.0
def in_excl(x0, x1, y0, y1):
    if x1 > -60 and x0 < 230 and y1 > 395 and y0 < 600:      # edificio objetivo y su entorno inmediato
        return True
    if x1 > RIVER[0] - 14 and x0 < RIVER[1] + 14:            # río y muelles
        return True
    return False

def build_city():
    count = 0
    gy = 3
    while gy * PITCH < 4200.0:
        y_c = gy * PITCH
        half = 0.55 * y_c + 260.0
        gx = int(-half // PITCH)
        while gx * PITCH < half:
            x_c = gx * PITCH
            bx0, bx1 = x_c + 11, x_c + PITCH - 11
            by0, by1 = y_c + 11, y_c + PITCH - 11
            if in_excl(bx0, bx1, by0, by1):
                gx += 1
                continue
            col = "MID" if by0 < 700.0 else "BG"
            far = y_c > 1800.0
            # altura: ciudad baja y media cerca, torres en el centro financiero lejano
            r = rng.random()
            dens = math.exp(-((x_c + 120) ** 2) / (2 * 700.0 ** 2) - ((y_c - 1600) ** 2) / (2 * 900.0 ** 2))
            if y_c < 700:
                hmax = rng.uniform(14, 74)
            else:
                hmax = rng.uniform(18, 70) * (1.0 + 2.6 * dens * rng.random() ** 1.4)
            nsub = 1 if far else rng.choice([1, 2, 2, 4])
            if nsub == 1:
                building(bx0 + rng.uniform(0, 8), bx1 - rng.uniform(0, 8), by0 + rng.uniform(0, 8), by1 - rng.uniform(0, 8), hmax, col, tier=(rng.choice([0, 0, 6.0]) if hmax > 90 else 0.0))
                count += 1
            elif nsub == 2:
                if rng.random() < 0.5:
                    m = rng.uniform(0.35, 0.65)
                    xm = bx0 + (bx1 - bx0) * m
                    building(bx0, xm - 2, by0, by1, hmax * rng.uniform(0.6, 1.1), col)
                    building(xm + 2, bx1, by0, by1, hmax * rng.uniform(0.6, 1.1), col)
                else:
                    m = rng.uniform(0.35, 0.65)
                    ym = by0 + (by1 - by0) * m
                    building(bx0, bx1, by0, ym - 2, hmax * rng.uniform(0.6, 1.1), col)
                    building(bx0, bx1, ym + 2, by1, hmax * rng.uniform(0.6, 1.1), col)
                count += 2
            else:
                xm, ym = (bx0 + bx1) / 2, (by0 + by1) / 2
                for (a0, a1, c0, c1) in ((bx0, xm - 1.5, by0, ym - 1.5), (xm + 1.5, bx1, by0, ym - 1.5), (bx0, xm - 1.5, ym + 1.5, by1), (xm + 1.5, bx1, ym + 1.5, by1)):
                    building(a0, a1, c0, c1, hmax * rng.uniform(0.45, 1.15), col)
                count += 4
            gx += 1
        gy += 1
    # torres singulares (rascacielos del horizonte)
    towers = [(-120.0, 800.0, 36, 36, 235.0), (-300.0, 1250.0, 44, 44, 300.0), (150.0, 1500.0, 40, 40, 330.0), (-40.0, 1900.0, 50, 50, 380.0),
              (330.0, 1100.0, 38, 38, 210.0), (-480.0, 1700.0, 46, 46, 290.0), (520.0, 2100.0, 52, 52, 360.0), (-220.0, 2400.0, 56, 56, 420.0),
              (60.0, 2900.0, 60, 60, 450.0)]
    for (x, y, w, d, h) in towers:
        col = "MID" if y < 700.0 else "BG"
        m = FAC[3] if h > 250 else FAC[1]
        building(x - w / 2, x + w / 2, y - d / 2, y + d / 2, h, col, m, False)
        box("torre_a", x - w * 0.36, x + w * 0.36, y - d * 0.36, y + d * 0.36, h, h + 0.1 * h, m, col)
        box("torre_b", x - w * 0.2, x + w * 0.2, y - d * 0.2, y + d * 0.2, h + 0.1 * h, h + 0.16 * h, m, col)
        cyl("aguja", x, y, h + 0.16 * h, h + 0.24 * h, 1.2, M_METAL, col)
        sph("luz_aguja", x, y, h + 0.24 * h, 3.0, 3.0, 3.0, M_RED, col)
    return count

# ------------------------------------------------------------------ calles, farolas, autos, puentes
def street_life():
    nlamp = ncar = 0
    # calles transversales (a lo largo de X) cada PITCH en Y; calles longitudinales (a lo largo de Y) cada PITCH en X
    for gy in range(3, 14):
        y = gy * PITCH
        x = -520.0
        while x < 520.0:
            if not (RIVER[0] - 14 < x < RIVER[1] + 14) and not in_excl(x, x + 1, y - 5, y + 5):
                if rng.random() < 0.6:
                    ncar += car(x, y + rng.choice([-4.0, -1.5, 1.5, 4.0]), rng.choice([0, 1]), True)
                if int(x) % 30 < 7 and rng.random() < 0.8:
                    lamp(x, y - 10.5)
                    nlamp += 1
            x += rng.uniform(7, 16)
    for gx in range(-8, 9):
        x = gx * PITCH
        if RIVER[0] - 14 < x < RIVER[1] + 14:
            continue
        y = 280.0
        while y < 1100.0:
            if not in_excl(x - 5, x + 5, y, y + 1):
                if rng.random() < 0.55:
                    ncar += car(x + rng.choice([-4.0, -1.5, 1.5, 4.0]), y, rng.choice([0, 1]), False)
                if int(y) % 30 < 9 and rng.random() < 0.8:
                    lamp(x - 10.5, y)
                    nlamp += 1
            y += rng.uniform(8, 18)
    return nlamp, ncar

def lamp(x, y, z0=0.0):
    col = "MID" if y < 700 else "BG"
    box("poste", x - 0.1, x + 0.1, y - 0.1, y + 0.1, z0, z0 + 9.0, M_METAL, col)
    sph("farola", x, y, z0 + 9.2, 0.9, 0.9, 0.5, M_LAMP if rng.random() < 0.8 else M_LAMP2, col)

def car(x, y, d, along_x, z0=0.0):
    col = "MID" if y < 700 else "BG"
    L, W, H = 4.4, 1.8, 1.35
    ex, ey = (L, W) if along_x else (W, L)
    box("auto", x - ex / 2, x + ex / 2, y - ey / 2, y + ey / 2, z0 + 0.25, z0 + H, rng.choice(M_CAR), col)
    sg = 1 if d else -1
    if along_x:
        box("faro", x + sg * ex / 2 - 0.05, x + sg * ex / 2 + 0.05, y - 0.7, y + 0.7, z0 + 0.5, z0 + 0.8, M_HEAD, col)
        box("piloto", x - sg * ex / 2 - 0.05, x - sg * ex / 2 + 0.05, y - 0.7, y + 0.7, z0 + 0.6, z0 + 0.85, M_TAIL, col)
    else:
        # hacia la cámara (−Y) se ven los faros; de espaldas, los pilotos
        yfront = y - sg * ey / 2
        yback = y + sg * ey / 2
        box("faro", x - 0.7, x + 0.7, yfront - 0.05, yfront + 0.05, z0 + 0.5, z0 + 0.8, M_HEAD, col)
        box("piloto", x - 0.7, x + 0.7, yback - 0.05, yback + 0.05, z0 + 0.6, z0 + 0.85, M_TAIL, col)
    return 1

def bridge(y, col, w=11.0):
    xa, xb = RIVER[0] - 22.0, RIVER[1] + 22.0
    box("tablero", xa, xb, y - w / 2, y + w / 2, 6.6, 8.0, M_CONC, col)
    n = 6
    for i in range(n + 1):
        x = xa + (xb - xa) * i / n
        for yy in (y - w / 2 + 1.0, y + w / 2 - 1.0):
            cyl("pila", x, yy, -1.9, 6.6, 1.6, M_CONC, col)
    # arco superior de acero
    segs = 14
    prev = None
    for i in range(segs + 1):
        t = i / segs
        x = RIVER[0] + (RIVER[1] - RIVER[0]) * t
        z = 8.0 + 14.0 * math.sin(math.pi * t)
        p = (x, y - w / 2 + 0.3, z)
        if prev:
            beam("arco", prev, p, 0.5, M_METAL, col)
        if 0 < i < segs:
            box("tirante", x - 0.08, x + 0.08, y - w / 2 + 0.2, y - w / 2 + 0.4, 8.0, z, M_METAL, col)
        prev = p
    prev = None
    for i in range(segs + 1):
        t = i / segs
        x = RIVER[0] + (RIVER[1] - RIVER[0]) * t
        z = 8.0 + 14.0 * math.sin(math.pi * t)
        p = (x, y + w / 2 - 0.3, z)
        if prev:
            beam("arco", prev, p, 0.5, M_METAL, col)
        prev = p
    x = xa
    while x < xb:
        lamp(x, y - w / 2 + 0.2, 8.0)
        lamp(x, y + w / 2 - 0.2, 8.0)
        if rng.random() < 0.55:
            car(x + rng.uniform(-1, 1), y + rng.choice([-2.5, 2.5]), rng.choice([0, 1]), True, 8.0)
        x += 9.0

# ------------------------------------------------------------------ edificio objetivo
def rooms_list():
    r = [(OFFICE["row"], OFFICE["k0"], OFFICE["k1"], True)]
    rr = random.Random(77)
    for row in range(3, 24):
        used = []
        if row == OFFICE["row"]:
            used.append((OFFICE["k0"] - 1, OFFICE["k1"] + 1))
        for _ in range(rr.choice([1, 2, 2, 3])):
            w = rr.choice([2, 3, 3])
            k0 = rr.randint(1, 56 - w)
            if all(k0 + w - 1 < u0 - 1 or k0 > u1 + 1 for (u0, u1) in used):
                used.append((k0, k0 + w - 1))
                r.append((row, k0, k0 + w - 1, False))
    return r

def open_x(k0, k1):
    return cell_x(k0) + 0.32, cell_x(k1 + 1) - 0.32

ROOM_D = 13.0
def build_target_building():
    rooms = rooms_list()
    for r in range(25):
        z0, z1 = row_z(r), row_z(r) + CELL_H
        rr = sorted([x for x in rooms if x[0] == r], key=lambda t: t[1])
        if not rr:
            box("piso%02d" % r, BX0, BX1, FRONT_Y, FRONT_Y + BDEPTH, z0, z1, FAC_TB, "TB_MAIN")
            continue
        cur = BX0
        tail_from = None
        for (_, k0, k1, _o) in rr:
            xa, xb = open_x(k0, k1)
            if _o:
                # la oficina del objetivo: el antepecho, el dintel y 3 m de pared a cada lado van a la capa de la ventana (ocultan al NPC)
                box("piso%02d_a" % r, cur, xa - 3.0, FRONT_Y, FRONT_Y + ROOM_D, z0, z1, FAC_TB, "TB_MAIN")
                box("piso%02d_a_cerca" % r, xa - 3.0, xa, FRONT_Y, FRONT_Y + ROOM_D, z0, z1, FAC_TB, "WINFRAME")
                box("antepecho%02d" % r, xa, xb, FRONT_Y, FRONT_Y + 0.6, z0, z0 + 0.43, FAC_TB, "WINFRAME")
                box("dintel%02d" % r, xa, xb, FRONT_Y, FRONT_Y + 0.6, z0 + 3.17, z1, FAC_TB, "WINFRAME")
                box("piso%02d_b_cerca" % r, xb, xb + 3.0, FRONT_Y, FRONT_Y + ROOM_D, z0, z1, FAC_TB, "WINFRAME")
                cur = xb + 3.0
            else:
                box("piso%02d_a" % r, cur, xa, FRONT_Y, FRONT_Y + ROOM_D, z0, z1, FAC_TB, "TB_MAIN")
                box("antepecho%02d" % r, xa, xb, FRONT_Y, FRONT_Y + 0.6, z0, z0 + 0.43, FAC_TB, "TB_MAIN")
                box("dintel%02d" % r, xa, xb, FRONT_Y, FRONT_Y + 0.6, z0 + 3.17, z1, FAC_TB, "TB_MAIN")
                cur = xb
        box("piso%02d_b" % r, cur, BX1, FRONT_Y, FRONT_Y + ROOM_D, z0, z1, FAC_TB, "TB_MAIN")
        box("piso%02d_fondo" % r, BX0, BX1, FRONT_Y + ROOM_D, FRONT_Y + BDEPTH, z0, z1, FAC_TB, "TB_MAIN")
    # pilares verticales de la fachada (saltando las ventanas de oficina)
    for r in range(25):
        z0, z1 = row_z(r), row_z(r) + CELL_H
        ivs = [open_x(k0, k1) for (rr_, k0, k1, _o) in rooms if rr_ == r]
        for k in range(0, 61, 3):
            x = cell_x(k)
            if any(a - 0.3 < x < b2 + 0.3 for (a, b2) in ivs):
                continue
            box("pilar", x - 0.16, x + 0.16, FRONT_Y - 0.5, FRONT_Y, z0, z1, FAC_TB, "TB_MAIN")
    # cubierta
    box("losa_azotea", BX0 - 0.4, BX1 + 0.4, FRONT_Y - 0.4, FRONT_Y + BDEPTH + 0.4, BH, BH + 0.25, M_CONC, "TB_MAIN")
    for (_r, k0, k1, office) in rooms:
        build_room(_r, k0, k1, office)

def build_room(r, k0, k1, office):
    xa, xb = open_x(k0, k1)
    z0 = row_z(r)
    z1 = z0 + CELL_H
    y0, y1 = FRONT_Y + 0.6, FRONT_Y + ROOM_D
    rnd = random.Random(1000 * r + k0)
    wall = M_IWALL if (office or rnd.random() < 0.5) else M_IWALL2
    box("i_suelo", xa, xb, y0, y1, z0, z0 + 0.04, M_CARPET, "INTERIOR")
    box("i_techo", xa, xb, y0, y1, z1 - 0.04, z1, M_CEIL, "INTERIOR")
    box("i_pared_i", xa, xa + 0.04, y0, y1, z0, z1, wall, "INTERIOR")
    box("i_pared_d", xb - 0.04, xb, y0, y1, z0, z1, wall, "INTERIOR")
    box("i_fondo", xa, xb, y1 - 0.04, y1, z0, z1, wall, "INTERIOR")
    on = office or rnd.random() < 0.88
    pm = M_PANEL if rnd.random() < 0.7 else M_PANEL_C
    if on:
        for yy in (3.2, 6.6, 10.0):
            for xx in (0.28, 0.72):
                cx = xa + (xb - xa) * xx
                box("i_luz", cx - 0.6, cx + 0.6, y0 + yy - 0.3, y0 + yy + 0.3, z1 - 0.08, z1 - 0.04, pm, "INTERIOR")
    # ventanal: vidrio + parantes + travesaños (capa de la ventana)
    box("vidrio", xa, xb, FRONT_Y + 0.05, FRONT_Y + 0.07, z0 + 0.43, z0 + 3.17, M_GLASS, "WINFRAME")
    for k in range(k0 + 1, k1 + 1):
        x = cell_x(k)
        box("parante", x - 0.07, x + 0.07, FRONT_Y + 0.0, FRONT_Y + 0.22, z0 + 0.43, z0 + 3.17, M_FRAME, "WINFRAME")
    box("trav_sup", xa, xb, FRONT_Y, FRONT_Y + 0.22, z0 + 3.07, z0 + 3.17, M_FRAME, "WINFRAME")
    box("trav_inf", xa, xb, FRONT_Y, FRONT_Y + 0.22, z0 + 0.43, z0 + 0.53, M_FRAME, "WINFRAME")
    box("trav_med", xa, xb, FRONT_Y, FRONT_Y + 0.12, z0 + 2.1, z0 + 2.15, M_FRAME, "WINFRAME")
    # persianas verticales a medio correr en algunas
    if not office and rnd.random() < 0.55:
        n = int((xb - xa) / 0.28 * rnd.uniform(0.25, 0.7))
        for i in range(n):
            x = xa + i * 0.28
            box("persiana", x, x + 0.22, y0 + 0.1, y0 + 0.16, z0 + 0.5, z0 + 3.1, M_BLIND, "INT_FRONT")
    if office:
        build_office(xa, xb, y0, y1, z0, z1)
    else:
        furnish(rnd, xa, xb, y0, y1, z0, z1)

def desk(name, cx, y, w, d, z0, col="INTERIOR", wood=M_WOOD):
    box(name + "_top", cx - w / 2, cx + w / 2, y - d / 2, y + d / 2, z0 + 0.72, z0 + 0.76, wood, col)
    for sx in (-1, 1):
        box(name + "_p", cx + sx * (w / 2 - 0.05) - 0.03, cx + sx * (w / 2 - 0.05) + 0.03, y - d / 2 + 0.05, y + d / 2 - 0.05, z0 + 0.0, z0 + 0.72, wood, col)

def chair(cx, y, z0, face=1, col="INTERIOR", mat=M_LEATHER):
    box("silla_asiento", cx - 0.28, cx + 0.28, y - 0.28, y + 0.28, z0 + 0.46, z0 + 0.52, mat, col)
    box("silla_resp", cx - 0.27, cx + 0.27, y + face * 0.26, y + face * 0.32, z0 + 0.52, z0 + 1.15, mat, col)
    cyl("silla_pie", cx, y, z0 + 0.05, z0 + 0.46, 0.06, M_METAL, col)
    cyl("silla_base", cx, y, z0 + 0.02, z0 + 0.06, 0.55, M_METAL, col)

def plant(cx, y, z0, col="INTERIOR", h=1.2):
    cyl("maceta", cx, y, z0, z0 + 0.4, 0.4, M_POT, col)
    for i in range(5):
        a = i * 1.26
        sph("hoja", cx + 0.12 * math.cos(a), y + 0.12 * math.sin(a), z0 + 0.4 + h * 0.5, 0.35, 0.35, h * 0.5, M_PLANT, col)

def furnish(rnd, xa, xb, y0, y1, z0, z1):
    n = rnd.choice([1, 2, 2, 3])
    for i in range(n):
        cx = xa + (xb - xa) * (i + 0.5) / n + rnd.uniform(-0.4, 0.4)
        yy = y0 + rnd.uniform(3.5, 8.0)
        desk("esc", cx, yy, 1.6, 0.8, z0)
        chair(cx, yy + 0.9, z0, 1)
        box("monitor", cx - 0.3, cx + 0.3, yy - 0.05, yy, z0 + 0.8, z0 + 1.15, M_SCREEN if rnd.random() < 0.6 else M_DARK, "INTERIOR")
    if rnd.random() < 0.6:
        plant(xa + 0.7, y0 + rnd.uniform(2, 11), z0)
    if rnd.random() < 0.5:
        box("estante", xb - 0.5, xb - 0.05, y0 + 6.0, y1 - 0.5, z0, z0 + 2.0, M_WOOD2, "INTERIOR")

def build_office(xa, xb, y0, y1, z0, z1):
    """La oficina del OBJETIVO X: despacho de dirección, iluminado, con libros, cuadros, escritorio, sillón y plantas.
    La zona de caminata del objetivo (y = 452,5 … 457,5) queda libre; lo que va delante de él (credenza, planta) está en INT_FRONT."""
    cx = (xa + xb) / 2
    # paneles de madera en el fondo y cuadro grande
    box("o_panel", xa + 0.04, xb - 0.04, y1 - 0.12, y1 - 0.04, z0 + 0.04, z0 + 2.4, M_WOOD, "INTERIOR")
    for i in range(3):
        px = xa + 1.4 + i * 2.55
        box("o_cuadro", px, px + 1.5, y1 - 0.16, y1 - 0.12, z0 + 1.2, z0 + 2.2, M_ART if i != 1 else M_SCREEN, "INTERIOR")
        box("o_cuadro_m", px - 0.06, px + 1.56, y1 - 0.18, y1 - 0.16, z0 + 1.14, z0 + 2.26, M_FRAME, "INTERIOR")
    # estantería con libros a la derecha
    box("o_estante", xb - 0.9, xb - 0.05, y0 + 4.0, y1 - 0.5, z0 + 0.04, z0 + 2.9, M_WOOD, "INTERIOR")
    for sh in range(5):
        zz = z0 + 0.4 + sh * 0.5
        box("o_tabla", xb - 0.9, xb - 0.05, y0 + 4.0, y1 - 0.5, zz, zz + 0.03, M_WOOD2, "INTERIOR")
        yy = y0 + 4.1
        while yy < y1 - 0.8:
            wd = random.Random(int(yy * 100) + sh).uniform(0.05, 0.14)
            box("libro", xb - 0.8, xb - 0.2, yy, yy + wd, zz + 0.03, zz + 0.03 + random.Random(int(yy * 77) + sh).uniform(0.26, 0.42), M_BOOK[int(yy * 13 + sh) % 5], "INTERIOR")
            yy += wd + 0.01
    # escritorio grande en el fondo + sillón de cuero + lámpara + monitores
    desk("o_escritorio", cx, y0 + 8.0, 3.0, 1.2, z0, "INTERIOR", M_WOOD)
    chair(cx, y0 + 9.1, z0, 1)
    box("o_laptop", cx - 0.4, cx + 0.2, y0 + 7.75, y0 + 8.25, z0 + 0.76, z0 + 0.78, M_DARK, "INTERIOR")
    box("o_laptop_p", cx - 0.4, cx + 0.2, y0 + 8.2, y0 + 8.25, z0 + 0.78, z0 + 1.15, M_SCREEN, "INTERIOR")
    cyl("o_lampara_b", cx + 1.1, y0 + 8.0, z0 + 0.76, z0 + 1.1, 0.1, M_METAL, "INTERIOR")
    sph("o_lampara", cx + 1.1, y0 + 8.0, z0 + 1.2, 0.34, 0.34, 0.28, M_LAMPW, "INTERIOR")
    # sofá a la izquierda y mesa baja
    box("o_sofa", xa + 0.2, xa + 1.2, y0 + 3.5, y0 + 6.5, z0 + 0.04, z0 + 0.5, M_FABRIC, "INTERIOR")
    box("o_sofa_resp", xa + 0.2, xa + 0.45, y0 + 3.5, y0 + 6.5, z0 + 0.5, z0 + 0.95, M_FABRIC, "INTERIOR")
    box("o_mesita", xa + 1.6, xa + 2.5, y0 + 4.3, y0 + 5.7, z0 + 0.04, z0 + 0.4, M_WOOD2, "INTERIOR")
    plant(xb - 1.2, y0 + 2.2, z0)
    # delante del objetivo: aparador bajo y planta (lo oculta cuando pasa por detrás)
    box("o_aparador", xa + 3.2, xa + 5.0, y0 + 0.35, y0 + 1.0, z0 + 0.04, z0 + 0.95, M_WOOD, "INT_FRONT")
    plant(xa + 6.4, y0 + 0.6, z0, "INT_FRONT", 1.5)
    box("o_fondo_vidrio", xa, xb, y0 - 0.02, y0, z0 + 0.2, z0 + 0.7, M_BLIND, "INT_FRONT") if False else None

# ------------------------------------------------------------------ azotea
def build_roof():
    z = ROOF_Z + 0.25
    y0 = FRONT_Y
    # baranda en el borde (ROOFFRONT)
    x = BX0 + 0.2
    while x < BX1:
        box("baranda_p", x - 0.03, x + 0.03, y0 + 0.2, y0 + 0.26, z, z + 1.1, M_METAL, "TB_ROOFFRONT")
        x += 2.0
    for zz in (z + 1.08, z + 0.55):
        box("baranda_r", BX0, BX1, y0 + 0.2, y0 + 0.26, zz, zz + 0.05, M_METAL, "TB_ROOFFRONT")
    # casetas y equipos delante de la línea de patrulla (ROOFFRONT)
    box("caseta_a", 22.0, 33.0, 452.0, 458.5, z, z + 3.3, M_CONC, "TB_ROOFFRONT")
    box("caseta_a_puerta", 26.0, 28.4, 451.9, 452.0, z, z + 2.2, M_DARK, "TB_ROOFFRONT")
    box("caseta_a_techo", 21.7, 33.3, 451.7, 458.8, z + 3.3, z + 3.5, M_METAL_L, "TB_ROOFFRONT")
    box("caseta_b", 129.0, 139.0, 453.0, 459.0, z, z + 3.1, M_CONC, "TB_ROOFFRONT")
    box("caseta_b_techo", 128.7, 139.3, 452.7, 459.3, z + 3.1, z + 3.3, M_METAL_L, "TB_ROOFFRONT")
    for i, x0 in enumerate((72.0, 76.2, 80.4, 94.0, 98.2)):
        box("aire_%d" % i, x0, x0 + 3.2, 453.0, 455.2, z, z + 1.5, M_METAL_L, "TB_ROOFFRONT")
        cyl("aire_ventilador_%d" % i, x0 + 1.6, 454.1, z + 1.5, z + 1.55, 1.7, M_DARK, "TB_ROOFFRONT")
    for i, x0 in enumerate((44.0, 47.4, 150.0, 153.6)):
        box("ducto_%d" % i, x0, x0 + 2.8, 452.8, 454.8, z, z + 1.0, M_METAL_L, "TB_ROOFFRONT")
    beam("tuberia_a", (36.0, 455.0, z + 0.6), (66.0, 455.0, z + 0.6), 0.32, M_METAL, "TB_ROOFFRONT")
    beam("tuberia_b", (104.0, 456.0, z + 0.7), (124.0, 456.0, z + 0.7), 0.4, M_METAL_L, "TB_ROOFFRONT")
    # parte trasera / alta de la azotea (TB_MAIN): detrás de la línea de patrulla
    for (cx, cy) in ((140.0, 500.0), (156.0, 504.0)):
        cyl("tanque", cx, cy, z + 3.0, z + 7.2, 5.4, M_TANK, "TB_MAIN")
        cyl("tanque_techo", cx, cy, z + 7.2, z + 7.6, 4.0, M_METAL, "TB_MAIN")
        for dx, dy in ((-2.0, -2.0), (2.0, -2.0), (-2.0, 2.0), (2.0, 2.0)):
            box("tanque_pata", cx + dx - 0.12, cx + dx + 0.12, cy + dy - 0.12, cy + dy + 0.12, z, z + 3.0, M_METAL, "TB_MAIN")
        for zz in (z + 1.5, z + 2.4):
            box("tanque_viga", cx - 2.3, cx + 2.3, cy - 0.06, cy + 0.06, zz, zz + 0.08, M_METAL, "TB_MAIN")
    box("sala_maq", 108.0, 134.0, 486.0, 502.0, z, z + 5.5, M_CONC, "TB_MAIN")
    box("penthouse", 38.0, 100.0, 488.0, 510.0, z, z + 7.0, M_CONC, "TB_MAIN")
    for i in range(14):
        box("penthouse_reja", 40.0 + i * 4.2, 42.4 + i * 4.2, 487.9, 488.0, z + 1.4, z + 5.4, M_DARK, "TB_MAIN")
    for i in range(6):
        box("sala_reja", 110.0 + i * 4.0, 112.4 + i * 4.0, 485.9, 486.0, z + 1.0, z + 3.6, M_DARK, "TB_MAIN")
    box("caseta_c", 14.0, 24.0, 490.0, 500.0, z, z + 3.4, M_CONC, "TB_MAIN")
    box("chimenea", 60.0, 62.4, 495.0, 497.4, z, z + 9.0, M_RUST, "TB_MAIN")
    box("chimenea_2", 66.0, 68.0, 497.0, 499.0, z, z + 7.0, M_RUST, "TB_MAIN")
    # torre de comunicaciones con luces rojas
    tower(100.0, 492.0, z, 44.0, 3.4, 0.9)
    tower(30.0, 505.0, z, 26.0, 2.2, 0.6)
    for (px, py, pz, rad) in ((100.0, 492.0, z + 30.0, 1.1), (100.0, 492.0, z + 38.0, 0.8), (30.0, 505.0, z + 20.0, 0.9)):
        sph("antena_disco", px + 1.5, py - 1.6, pz, rad * 2, 0.35, rad * 2, M_METAL_L, "TB_MAIN")
    # cartel grande en el fondo
    for (xx, w, mat, txt) in ((52.0, 20.0, M_SIGN, "NEXUS"), (84.0, 12.0, M_SIGN2, "INC")):
        box("cartel_estructura", xx, xx + w, 512.0, 512.4, z + 3.0, z + 8.5, M_DARK, "TB_MAIN")
        for sx in (xx + 1.0, xx + w - 1.0):
            box("cartel_pata", sx - 0.15, sx + 0.15, 511.8, 512.2, z, z + 3.0, M_METAL, "TB_MAIN")
        cu = bpy.data.curves.new("txt", "FONT")
        cu.body = txt
        cu.size = 3.6 if w > 15 else 3.4
        cu.extrude = 0.12
        cu.align_x = "CENTER"
        to = bpy.data.objects.new("texto_cartel", cu)
        to.data.materials.append(mat)
        to.location = (xx + w / 2, 511.7, z + 4.2)
        to.rotation_euler = (math.radians(90), 0, 0)
        COLS["TB_MAIN"].objects.link(to)
    # escalera de emergencia exterior (zigzag) en el extremo derecho de la fachada
    xs = 172.0
    for r in range(0, 24):
        zz = row_z(r)
        sgn = 1 if r % 2 == 0 else -1
        beam("escalera", (xs + (0 if sgn > 0 else 6.0), FRONT_Y - 1.4, zz), (xs + (6.0 if sgn > 0 else 0), FRONT_Y - 1.4, zz + CELL_H), 0.5, M_METAL, "TB_MAIN")
        box("descanso", xs + (6.0 if sgn > 0 else -0.6), xs + (6.6 if sgn > 0 else 0.0), FRONT_Y - 1.9, FRONT_Y - 0.9, zz + CELL_H - 0.05, zz + CELL_H + 0.02, M_METAL, "TB_MAIN")
        box("pasamanos", xs, xs + 6.6, FRONT_Y - 1.95, FRONT_Y - 1.9, zz + 0.9, zz + 1.0, M_METAL, "TB_MAIN")
    # marquesina de la entrada
    box("marquesina", 52.0, 90.0, FRONT_Y - 7.0, FRONT_Y, 5.0, 5.4, M_CONC, "TB_MAIN")
    box("lobby_luz", 54.0, 88.0, FRONT_Y - 0.2, FRONT_Y - 0.1, 0.4, 4.4, MT.emissive("lobby", (1.0, 0.78, 0.5, 1), 5.0, 0.8), "TB_MAIN")

def tower(x, y, z0, h, w0, th):
    levels = 14
    for i in range(levels):
        t0, t1 = i / levels, (i + 1) / levels
        a0 = w0 * (1 - 0.78 * t0) / 2
        a1 = w0 * (1 - 0.78 * t1) / 2
        z_a, z_b = z0 + h * t0, z0 + h * t1
        for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            beam("torre_pata", (x + sx * a0, y + sy * a0, z_a), (x + sx * a1, y + sy * a1, z_b), 0.14 * th, M_METAL, "TB_MAIN")
        corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for j in range(4):
            c0, c1 = corners[j], corners[(j + 1) % 4]
            p_a = (x + c0[0] * a0, y + c0[1] * a0, z_a)
            p_b = (x + c1[0] * a1, y + c1[1] * a1, z_b)
            beam("torre_diag", p_a, p_b, 0.07 * th, M_METAL, "TB_MAIN")
            beam("torre_anillo", (x + c0[0] * a1, y + c0[1] * a1, z_b), (x + c1[0] * a1, y + c1[1] * a1, z_b), 0.07 * th, M_METAL, "TB_MAIN")
    top = z0 + h
    cyl("mastil", x, y, top, top + 6.0, 0.25, M_METAL, "TB_MAIN")
    sph("luz_roja_torre", x, y, top + 6.2, 0.7, 0.7, 0.7, M_RED, "TB_MAIN")
    sph("luz_roja_torre", x, y, z0 + h * 0.5, 0.45, 0.45, 0.45, M_RED, "TB_MAIN")

# ------------------------------------------------------------------ puesto del francotirador (primer plano)
def build_nest():
    box("nido_losa", -60, 80, -40, 8.0, 60.0, 68.6, M_NEST, "FG")
    box("nido_muro", -60, 80, 6.3, 7.3, 68.6, 69.05, M_NEST, "FG")
    r2 = random.Random(5)
    # a esta distancia el cuadro mide sólo ±2,6 m de ancho: los sacos van en las esquinas, el centro queda libre para ver el edificio
    for side in (-1, 1):
        for layer in range(3):
            n = 6 - layer * 1
            for i in range(n):
                x = side * (1.5 + i * 0.55) + r2.uniform(-0.08, 0.08)
                top = 69.05 + layer * 0.14
                if layer > 0 and i > n - 2:
                    continue
                sph("saco", x, 6.0 - layer * 0.1 + r2.uniform(-0.15, 0.15), top + 0.08, 0.5, 0.3, 0.16, M_SAND, "FG")
    for (x, y, s) in ((-2.4, 4.4, 0.6), (2.2, 4.2, 0.5), (-1.0, 5.0, 0.28)):
        sph("roca", x, y, 69.0, s * 1.2, s, s * 0.7, M_ROCK, "FG")

# ------------------------------------------------------------------ cámara y render
def build_camera():
    cd = bpy.data.cameras.new("Francotirador")
    cd.lens = LENS
    cd.sensor_width = SENSOR
    cd.sensor_fit = "HORIZONTAL"
    cd.clip_start = 0.5
    cd.clip_end = 40000.0
    co = bpy.data.objects.new("Francotirador", cd)
    co.location = CAM_POS
    co.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    scene.collection.objects.link(co)
    scene.camera = co
    return co

def configure_render():
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = WIDE_W, WIDE_H
    r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.image_settings.color_depth = "8"
    r.image_settings.compression = 15
    c = scene.cycles
    c.device = "CPU"
    c.samples = 96
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.02
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.max_bounces = 6
    c.diffuse_bounces = 3
    c.glossy_bounces = 4
    c.transmission_bounces = 4
    c.transparent_max_bounces = 8
    c.sample_clamp_indirect = 8.0
    c.sample_clamp_direct = 0.0
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.use_light_tree = True
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = -0.9
    scene.render.threads_mode = "AUTO"

def main():
    quick = os.environ.get("OBJX_QUICK") == "1"
    MT.sky_world(scene)
    build_ground()
    n = build_city()
    nl, nc = street_life()
    bridge(560.0, "MID")
    bridge(1250.0, "BG", 14.0)
    build_target_building()
    build_roof()
    build_nest()
    build_camera()
    configure_render()
    # Cycles: instancias de luz en farolas son sólo emisivas (sin lámparas) → render barato
    nobj = len(bpy.data.objects)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    # calibración para Godot
    def g(x, y, z):
        return [x, z, -y]          # Blender (X,Y,Z) → Godot (X,Y,Z) = (x, z, −y)
    ox0, ox1 = open_x(OFFICE["k0"], OFFICE["k1"])
    oz0 = row_z(OFFICE["row"])
    cal = {
        "camara": {"pos_blender": list(CAM_POS), "pos_godot": g(*CAM_POS), "hfov_deg": HFOV_DEG, "ancho_px": PRES_W, "alto_px": PRES_H, "lente_mm": LENS, "sensor_mm": SENSOR,
                   "vfov_deg": math.degrees(2 * math.atan(math.tan(math.radians(HFOV_DEG) / 2) * PRES_H / PRES_W))},
        "edificio": {"fachada_y": FRONT_Y, "x0": BX0, "x1": BX1, "profundidad": BDEPTH, "alto": BH, "azotea_z": ROOF_Z + 0.25, "distancia_m": FRONT_Y},
        "guardias": {"y": GUARD_Y, "z": ROOF_Z + 0.25, "tramos": [list(p) for p in GUARD_PATHS]},
        "oficina": {"x0": ox0, "x1": ox1, "y0": FRONT_Y + 0.6, "y1": FRONT_Y + ROOM_D, "z0": oz0 + 0.04, "z1": oz0 + CELL_H - 0.04,
                    "camina_y": [FRONT_Y + 2.2, FRONT_Y + 7.4], "ventana_z": [oz0 + 0.43, oz0 + 3.17], "piso": OFFICE["row"] + 1},
        "niveles": tiers(),
        "convenciones": "Blender X,Y,Z → Godot (x, z, -y); la cámara mira a +Y (Blender) = -Z (Godot)",
        "capas_orden": ["city_background", "city_midground", "target_interior", "target_building", "foreground"],
        "estadisticas": {"objetos": nobj, "edificios": n, "farolas": nl, "autos": nc},
    }
    json.dump(cal, open(os.path.join(ROOT, "cameras", "calibracion.json"), "w"), indent=1)
    json.dump({"cajas": CITY_BOXES, "formato": "x0,x1,y0,y1,altura (Blender, metros)"}, open(os.path.join(ROOT, "cameras", "ciudad_cajas.json"), "w"))
    print("BUILD OK objetos=%d edificios=%d farolas=%d autos=%d" % (nobj, n, nl, nc))

main()
