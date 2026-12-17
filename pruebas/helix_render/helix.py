"""TORRE HELIX v4 (Black Veil · contrato 018). Escena nocturna estática (Cycles). Sólo se mueven los NPC (en Godot).
Uso: blender -b -P helix.py -- <vista> <salida.png> <muestras> [ancho alto]
Vistas: ref | torre | ventana (despacho de Voss) | pasillo (recepción) | cafe | helipuerto | reunion_a | reunion_b
Blender: X derecha, Y hacia la torre, Z arriba. Tirador en (0,0,TZ). Fachada en y=DIST. Reglas: docs/REGLAS_PARA_HACER_TORRES.md (repo del juego)."""
import bpy, bmesh, sys, os, math, random, json
from mathutils import Vector, Matrix
from collections import defaultdict

A = sys.argv[sys.argv.index("--") + 1:]
TRABAJO, SALIDA, MUESTRAS = A[0], A[1], int(A[2])
RW = int(A[3]) if len(A) > 3 else 0
RH = int(A[4]) if len(A) > 4 else 0
AQUI = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(AQUI, "..", "torres_render", "texturas"); MOD = os.path.join(AQUI, "modelos")
random.seed(47)

DIST = 150.0; BAY = 3.4; NBAY = 14; TW = BAY * NBAY; TD = 38.0; X0 = -TW / 2
PISO_H = 3.9; NPISOS = 52; H = NPISOS * PISO_H; TZ = 238.0
ROOM_D = 12.0; YF = DIST; YB = DIST + ROOM_D
PISO_OBJ = 47
def zp(n): return (n - 1) * PISO_H
def bx(b): return X0 + b * BAY            # x del borde izquierdo de la bahía b
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------- materiales ----------------
_mc = {}
def tex_mat(nombre, tam, tinte=(1, 1, 1), rough_mul=1.0):
    k = (nombre, tam, tuple(tinte), rough_mul)
    if k in _mc: return _mc[k]
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tam,) * 3
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    def img(suf, nc):
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(os.path.join(TEX, f"{nombre}_{suf}.jpg"))
        n.image.colorspace_settings.name = nc; n.projection = "BOX"; n.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"]); return n
    c = img("Color", "sRGB"); r = img("Roughness", "Non-Color"); nn = img("NormalGL", "Non-Color")
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0
    mix.inputs[7].default_value = (*tinte, 1.0)
    nt.links.new(c.outputs["Color"], mix.inputs[6]); nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(nn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(r.outputs["Color"], b.inputs["Roughness"]); nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    _mc[k] = m; return m

def mat(c, rough=0.6, emi=0.0, metal=0.0, ec=None, spec=0.5):
    k = ("c", tuple(c), rough, emi, metal, ec)
    if k in _mc: return _mc[k]
    m = bpy.data.materials.new("m"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emi > 0:
        b.inputs["Emission Color"].default_value = (*(ec or c), 1); b.inputs["Emission Strength"].default_value = emi
    _mc[k] = m; return m

def vidrio(tinte=(0.82, 0.9, 0.95), base=0.07):
    k = ("vidrio", tinte, base)
    if k in _mc: return _mc[k]
    m = bpy.data.materials.new("vidrio"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    tr.inputs["Color"].default_value = (*tinte, 1); gl.inputs["Roughness"].default_value = 0.02; gl.inputs["Color"].default_value = (0.85, 0.93, 1, 1)
    fr = nt.nodes.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.5
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; ad.inputs[1].default_value = base
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fr.outputs[0], ad.inputs[0]); nt.links.new(ad.outputs[0], mx.inputs[0])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    _mc[k] = m; return m

# ---------------- lotes de geometría ----------------
LOTE = defaultdict(list); MATS = {}
def add(m, kind, c, s, rz=0.0):
    MATS[id(m)] = m; LOTE[id(m)].append((kind, tuple(c), tuple(s), rz))
def caja(m, c, s, rz=0.0): add(m, "box", c, s, rz)
def flush():
    for k, lst in LOTE.items():
        bm = bmesh.new()
        for kind, c, s, rz in lst:
            M = Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z")
            if kind == "box": bmesh.ops.create_cube(bm, size=1.0, matrix=M @ Matrix.Diagonal((s[0], s[1], s[2], 1)))
            elif kind == "ico": bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=M @ Matrix.Diagonal((s[0], s[1], s[2], 1)))
            elif kind == "cyl": bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=s[0], radius2=s[0], depth=s[2], matrix=M)
            elif kind == "cone": bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=14, radius1=s[0], radius2=s[1], depth=s[2], matrix=M)
        me = bpy.data.meshes.new("lote"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("lote", me); o.data.materials.append(MATS[k]); sc.collection.objects.link(o)
    LOTE.clear()

def importar(nombre, loc, esc=1.0, rz=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(MOD, nombre))
    nuevos = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new("e", None); sc.collection.objects.link(root)
    for o in nuevos:
        if o.parent is None: o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, rz); root.scale = (esc, esc, esc)
    return root

# ---------------- paleta ----------------
alfombra = tex_mat("alfombra", 1.5, (1.05, 0.98, 0.9)); alf_clara = tex_mat("alfombra", 1.2, (1.1, 1.0, 0.9))
madera = tex_mat("Wood049", 1.2, (1.0, 0.92, 0.85)); madera_osc = tex_mat("Wood049", 1.2, (0.55, 0.42, 0.34))
yeso = tex_mat("PaintedPlaster017", 2.0, (1.0, 0.98, 0.94)); yeso_c = tex_mat("PaintedPlaster017", 2.0, (0.75, 0.82, 0.88))
hormigon = tex_mat("Concrete034", 2.5, (0.45, 0.47, 0.5)); metal = mat((0.06, 0.065, 0.07), 0.32, metal=0.9)
metal_c = mat((0.55, 0.57, 0.6), 0.3, metal=1.0); negro = mat((0.02, 0.02, 0.025), 0.4, metal=0.3); cuero = mat((0.11, 0.06, 0.04), 0.45)
cuero_c = mat((0.55, 0.45, 0.33), 0.5); tela = mat((0.22, 0.28, 0.36), 0.9); tela_r = mat((0.42, 0.12, 0.1), 0.9)
verde = mat((0.04, 0.22, 0.06), 0.8); maceta = mat((0.7, 0.68, 0.62), 0.6)
def emi(c, e): return mat(c, 0.5, emi=e)
LED_C = emi((1.0, 0.8, 0.5), 28.0); LED_F = emi((0.6, 0.8, 1.0), 20.0)
PANEL_C = emi((1.0, 0.76, 0.46), 22.0); PANEL_F = emi((0.78, 0.9, 1.0), 19.0); PANEL_B = emi((1.0, 0.9, 0.74), 20.0)
PANT = [emi((0.2, 0.55, 1.0), 6.0), emi((0.9, 0.9, 1.0), 5.0), emi((0.15, 0.75, 0.55), 5.0), emi((1.0, 0.55, 0.2), 4.5)]
LAMP = emi((1.0, 0.78, 0.45), 90.0); ROJO = emi((1, 0.05, 0.03), 60.0); AZUL = emi((0.2, 0.5, 1.0), 40.0)
LIBROS = [mat((random.random() * 0.8, random.random() * 0.5, random.random() * 0.5), 0.8) for _ in range(8)]
ART = [emi((0.9, 0.35, 0.2), 1.6), emi((0.2, 0.5, 0.8), 1.6), emi((0.85, 0.75, 0.3), 1.4), emi((0.3, 0.7, 0.55), 1.4)]
APAG = mat((0.012, 0.013, 0.018), 0.8); PERSIANA = mat((0.62, 0.5, 0.36), 0.85, emi=0.6); LAM_V = mat((0.8, 0.84, 0.88), 0.3, metal=0.9)
vid = vidrio(); vid_int = vidrio((0.9, 0.95, 1.0), 0.05)

# ---------------- mobiliario ----------------
def escritorio(x, y, z, rz=0.0, w=1.8, d=0.8, pant=True, m_top=None, silla=True):
    mt = m_top or madera
    caja(mt, (x, y, z + 0.74), (w, d, 0.05), rz)
    for sx in (-1, 1): caja(metal, (x + math.cos(rz) * sx * (w / 2 - 0.05), y + math.sin(rz) * sx * (w / 2 - 0.05), z + 0.37), (0.05, d - 0.1, 0.72), rz)
    caja(madera_osc, (x + 0.4 * math.cos(rz), y + 0.4 * math.sin(rz), z + 0.55), (0.4, d - 0.15, 0.4), rz)
    if pant:
        p = random.choice(PANT)
        caja(negro, (x, y + 0.2, z + 0.83), (0.5, 0.2, 0.03)); caja(p, (x, y + 0.17, z + 1.07), (0.56, 0.015, 0.34)); caja(negro, (x, y + 0.2, z + 0.9), (0.05, 0.05, 0.1))
        caja(negro, (x, y - 0.15, z + 0.77), (0.36, 0.13, 0.015)); caja(mat((0.8, 0.8, 0.82), 0.4, metal=0.8), (x + 0.45, y - 0.1, z + 0.82), (0.08, 0.08, 0.1))
    if silla: sillon(x, y - 0.85, z, rz)

def sillon(x, y, z, rz=0.0, m=None):
    m = m or negro
    caja(m, (x, y, z + 0.46), (0.5, 0.5, 0.07), rz); caja(m, (x, y - 0.24, z + 0.78), (0.48, 0.07, 0.56), rz)
    add(metal_c, "cyl", (x, y, z + 0.24), (0.03, 0.03, 0.4)); caja(metal_c, (x, y, z + 0.05), (0.55, 0.05, 0.04)); caja(metal_c, (x, y, z + 0.05), (0.05, 0.55, 0.04))

HOJAS = [mat((0.07, 0.30, 0.09), 0.55), mat((0.12, 0.38, 0.10), 0.55), mat((0.04, 0.20, 0.07), 0.6)]
def planta(x, y, z, h=1.4):
    add(maceta, "cyl", (x, y, z + 0.25), (0.26, 0.2, 0.5)); add(madera_osc, "cyl", (x, y, z + 0.5 + (h - 0.5) / 2), (0.025, 0.025, h - 0.5))
    for i in range(7):   # hojas largas y finas que salen del tallo (no una mancha)
        a = i * 2.4; zz = z + 0.65 + (h - 0.65) * (i / 6.0) ** 0.8; r = 0.16 + 0.05 * (i % 3)
        add(HOJAS[i % 3], "box", (x + math.cos(a) * r, y + math.sin(a) * r, zz), (0.34, 0.07, 0.015 + 0.02 * (i % 2)), a)
        add(HOJAS[(i + 1) % 3], "ico", (x + math.cos(a) * r * 1.6, y + math.sin(a) * r * 1.6, zz - 0.05), (0.09, 0.09, 0.05))

def sofa(x, y, z, w=2.2, rz=0.0, m=None):
    m = m or cuero; ca, sa = math.cos(rz), math.sin(rz)
    caja(m, (x, y, z + 0.28), (w, 0.9, 0.34), rz); caja(m, (x - sa * 0.0 + 0, y - 0.36, z + 0.66), (w, 0.18, 0.5), rz)
    for sx in (-1, 1): caja(m, (x + sx * (w / 2 - 0.1), y, z + 0.46), (0.2, 0.9, 0.3), rz)
    for i in range(int(w // 0.7)): caja(m, (x - w / 2 + 0.45 + i * 0.7, y + 0.02, z + 0.5), (0.62, 0.7, 0.14), rz)

def estante(x, y, z, w=2.4, alto=2.2, rz=0.0):
    caja(madera_osc, (x, y, z + alto / 2), (w, 0.36, alto), rz)
    for lv in range(5):
        zz = z + 0.2 + lv * (alto - 0.3) / 5
        for i in range(int(w / 0.12)):
            if random.random() < 0.8:
                caja(random.choice(LIBROS), (x - w / 2 + 0.1 + i * 0.12, y - 0.04, zz + 0.2), (0.08, 0.24, 0.3 + random.random() * 0.08))
        caja(madera, (x, y - 0.02, zz), (w - 0.05, 0.32, 0.03))

def mesa_reunion(x, y, z, w=3.2, d=1.3, rz=0.0, sillas=6):
    caja(madera_osc, (x, y, z + 0.74), (w, d, 0.07), rz); caja(metal, (x, y, z + 0.37), (w - 0.8, 0.2, 0.72), rz)
    for i in range(sillas // 2):
        for sgn in (-1, 1):
            sx = x - w / 2 + 0.6 + i * (w - 1.2) / max(1, sillas // 2 - 1) if sillas > 2 else x
            sillon(sx, y + sgn * (d / 2 + 0.5), z, 0.0 if sgn < 0 else math.pi, cuero)

def luz_techo(x, y, z, w=1.2, d=0.6, m=None):
    caja(m or PANEL_B, (x, y, z), (w, d, 0.04))

def cuadro(x, y, z, w=1.4, h=0.9, rz=0.0):
    caja(madera_osc, (x, y, z), (w + 0.1, 0.05, h + 0.1), rz); caja(random.choice(ART), (x, y - 0.03, z), (w, 0.02, h), rz)

def zocalo(x0, x1, y, z, prof=0.04):
    caja(madera_osc, ((x0 + x1) / 2, y, z + 0.08), (abs(x1 - x0), prof, 0.16))

# ---------------- estructura de cada piso visible ----------------
def losa_y_cielo(n, x0, x1, m_piso=None):
    z = zp(n); cx = (x0 + x1) / 2; w = x1 - x0
    caja(m_piso or alfombra, (cx, DIST + ROOM_D / 2, z + 0.2), (w, ROOM_D, 0.06))
    caja(hormigon, (cx, DIST + ROOM_D / 2, z + PISO_H - 0.14), (w, ROOM_D, 0.28))
    caja(yeso, (cx, YB - 0.05, z + PISO_H / 2 - 0.1), (w, 0.1, PISO_H - 0.4))
    zocalo(x0, x1, YB - 0.1, z + 0.2)

def tabique(n, x, y0=YF + 0.05, y1=YB, hueco=None, vidrio_h=False):
    """pared divisoria perpendicular a la fachada; hueco=(a,b) = puerta (en y)"""
    z = zp(n) + 0.2; alto = PISO_H - 0.45
    segs = [(y0, y1)] if not hueco else [(y0, hueco[0]), (hueco[1], y1)]
    for a, b in segs:
        if b - a < 0.05: continue
        caja(yeso, (x, (a + b) / 2, z + alto / 2), (0.14, b - a, alto))
    if hueco:
        caja(yeso, (x, (hueco[0] + hueco[1]) / 2, z + alto - 0.3), (0.14, hueco[1] - hueco[0], 0.6))
        caja(vid_int, (x, (hueco[0] + hueco[1]) / 2, z + 1.1), (0.04, hueco[1] - hueco[0], 2.1))

cal = {"tirador": [0, 0, TZ], "puntos": {}, "habitaciones": {}}
def P(nombre, x, y, z): cal["puntos"][nombre] = [round(x, 2), round(y, 2), round(z, 2)]

# ---- piso 47 ----
def piso47():
    n = PISO_OBJ; z0 = zp(n) + 0.26
    losa_y_cielo(n, X0, X0 + TW)
    cortes = [0, 2, 4, 7, 11, 14]       # A reunión 0-1 | B asistente 2-3 | L recepción 4-6 | V despacho 7-10 | C invitados 11-13
    for b in cortes[1:-1]:
        tabique(n, bx(b), hueco=(YF + 7.0, YF + 8.6) if b in (2, 4, 7, 11) else None)
    tabique(n, X0 + 0.07); tabique(n, X0 + TW - 0.07)
    # luces de techo por habitación
    for b0, b1, col in ((0, 2, PANEL_B), (2, 4, PANEL_B), (4, 7, PANEL_C), (7, 11, PANEL_C), (11, 14, PANEL_F)):
        xs = bx(b0) + 1.2
        while xs < bx(b1) - 0.8:
            for fy in (2.0, 5.0, 8.0): luz_techo(xs, DIST + fy, zp(n) + PISO_H - 0.32, m=col)
            xs += 2.4
    # A: sala de reunión
    mesa_reunion(bx(1), DIST + 6.5, z0, w=3.4, d=1.4, rz=math.pi / 2, sillas=6); caja(PANT[1], (bx(1), YB - 0.18, z0 + 1.5), (2.4, 0.04, 1.3)); cuadro(bx(0) + 1.0, DIST + 1.0, z0 + 1.8, 1.0, 0.7)
    planta(bx(0) + 0.6, DIST + 1.3, z0)
    # B: asistente (la secretaria)
    escritorio(bx(3), DIST + 5.0, z0, w=1.8); estante(bx(2) + 0.9, YB - 0.4, z0, w=1.6, alto=2.0); sillon(bx(3) + 0.8, DIST + 8.0, z0, math.pi, tela); planta(bx(3) + 1.5, DIST + 1.3, z0)
    # L: recepción/pasillo: sofá, mesa baja, plantas, cuadros, ascensores al fondo (puertas de acero)
    for i in range(3): caja(metal_c, (bx(4) + 1.2 + i * 1.8, YB - 0.2, z0 + 1.1), (1.5, 0.08, 2.2)); caja(LED_F, (bx(4) + 1.2 + i * 1.8, YB - 0.28, z0 + 2.4), (1.0, 0.02, 0.05))
    sofa(bx(5) + 1.0, DIST + 1.9, z0, w=2.6, rz=0.0, m=tela_r); caja(madera_osc, (bx(5) + 1.0, DIST + 3.6, z0 + 0.22), (1.2, 0.6, 0.04)); planta(bx(4) + 0.5, DIST + 1.2, z0, 1.8); planta(bx(7) - 0.5, DIST + 1.2, z0, 1.8)
    caja(madera_osc, (bx(4) + 0.5, DIST + 6.5, z0 + 0.5), (0.5, 1.4, 1.0)); cuadro(bx(6), YB - 0.3, z0 + 1.8, 2.0, 1.1)
    # V: despacho de Voss: escritorio grande de madera oscura, 2 sillones, sofá, biblioteca, cuadros, lámpara, bandera
    escritorio(bx(9), DIST + 6.4, z0, w=2.6, d=1.2, m_top=madera_osc, silla=False); sillon(bx(9), DIST + 7.5, z0, math.pi, cuero)
    for sx in (-0.7, 0.7): sillon(bx(9) + sx, DIST + 4.9, z0, 0.0, cuero_c)
    sofa(bx(10) + 0.6, DIST + 2.2, z0, w=2.4, m=cuero); caja(madera_osc, (bx(10) + 0.6, DIST + 3.9, z0 + 0.22), (1.1, 0.6, 0.04))
    estante(bx(8) + 0.2, YB - 0.4, z0, w=3.6, alto=2.4); estante(bx(10) + 0.7, YB - 0.4, z0, w=2.4, alto=2.4)
    cuadro(bx(9) + 0.5, YB - 0.2, z0 + 1.9, 1.8, 1.2); caja(LAMP, (bx(10) + 1.3, DIST + 6.2, z0 + 1.3), (0.2, 0.2, 0.5)); caja(negro, (bx(10) + 1.3, DIST + 6.2, z0 + 0.5), (0.08, 0.08, 1.0))
    caja(alf_clara, (bx(9), DIST + 4.6, z0 + 0.03), (4.6, 4.4, 0.02)); planta(bx(7) + 0.7, DIST + 1.3, z0, 1.7); planta(bx(11) - 0.6, DIST + 1.3, z0, 1.7)
    # C: sala de invitados / segunda persona
    sofa(bx(12) + 0.5, DIST + 5.0, z0, w=2.4, rz=math.pi / 2, m=tela); escritorio(bx(12) + 0.7, DIST + 2.2, z0, w=1.6); estante(bx(13) - 0.3, YB - 0.4, z0, w=2.8, alto=2.0); planta(bx(11) + 0.6, DIST + 1.3, z0)
    # puntos de ruta (para Godot)
    P("ascensor", bx(5) + 1.4, YB - 1.4, z0); P("recepcion_a", bx(5) + 0.5, DIST + 6.5, z0); P("recepcion_b", bx(6) + 1.6, DIST + 3.2, z0); P("puerta_despacho", bx(7) - 0.3, DIST + 7.8, z0)
    P("despacho_escritorio", bx(9), DIST + 7.0, z0); P("despacho_sofa", bx(10) + 0.6, DIST + 3.4, z0); P("despacho_ventana", bx(9) + 0.5, DIST + 1.0, z0)
    P("secretaria_escritorio", bx(3), DIST + 6.3, z0); P("invitado_sofa", bx(12) + 1.4, DIST + 5.0, z0); P("reunion_a_mesa", bx(1), DIST + 4.8, z0)
    cal["habitaciones"]["47"] = {"reunion_a": [0, 2], "asistente": [2, 4], "recepcion": [4, 7], "despacho": [7, 11], "invitados": [11, 14]}

# ---- piso 46: cafetería ----
def piso46():
    n = PISO_OBJ - 1; z0 = zp(n) + 0.26
    losa_y_cielo(n, X0, X0 + TW, madera)
    for b in (3, 11): tabique(n, bx(b), hueco=(YF + 7.0, YF + 8.6))
    tabique(n, X0 + 0.07); tabique(n, X0 + TW - 0.07)
    for b0, b1, col in ((0, 3, PANEL_B), (3, 11, PANEL_C), (11, 14, PANEL_B)):
        xs = bx(b0) + 1.2
        while xs < bx(b1) - 0.8:
            for fy in (2.0, 5.0, 8.0):
                if b0 == 3: caja(LAMP, (xs, DIST + fy, zp(n) + PISO_H - 0.9), (0.28, 0.28, 0.28)); caja(negro, (xs, DIST + fy, zp(n) + PISO_H - 0.55), (0.02, 0.02, 0.5))
                else: luz_techo(xs, DIST + fy, zp(n) + PISO_H - 0.32, m=col)
            xs += 2.5
    # cafetería (bahías 3-10)
    for i in range(5):
        for j in range(2):
            tx = bx(3) + 1.6 + i * 4.6; ty = DIST + 3.2 + j * 3.3
            caja(madera, (tx, ty, z0 + 0.74), (0.9, 0.9, 0.04)); add(metal_c, "cyl", (tx, ty, z0 + 0.37), (0.05, 0.05, 0.74))
            for sx, sy in ((-0.7, 0), (0.7, 0), (0, -0.7), (0, 0.7)): add(mat((0.7, 0.3, 0.2), 0.6), "cyl", (tx + sx, ty + sy, z0 + 0.22), (0.22, 0.2, 0.44))
    caja(madera_osc, (bx(8), YB - 1.0, z0 + 0.55), (9.0, 0.9, 1.1)); caja(metal_c, (bx(8), YB - 1.0, z0 + 1.12), (9.1, 1.0, 0.05))
    for i in range(6): sillon(bx(5) + 0.7 + i * 1.3, YB - 2.6, z0, math.pi, tela_r)
    caja(metal_c, (bx(6), YB - 0.3, z0 + 1.5), (1.2, 0.5, 0.7)); caja(PANT[3], (bx(9), YB - 0.1, z0 + 2.0), (3.0, 0.03, 0.9))
    for b in (3, 10): planta(bx(b) + 0.8, DIST + 1.2, z0, 1.8)
    # habitaciones laterales
    escritorio(bx(1), DIST + 5.0, z0); mesa_reunion(bx(12) + 0.2, DIST + 5.5, z0, w=3.0, d=1.2, rz=math.pi / 2, sillas=4)
    P("cafe_mesa", bx(5) + 1.0, DIST + 4.5, z0); P("cafe_barra", bx(8), YB - 2.3, z0); P("cafe_ventana", bx(7) + 1.4, DIST + 1.6, z0)
    cal["habitaciones"]["46"] = {"oficina_izq": [0, 3], "cafeteria": [3, 11], "sala_der": [11, 14]}

# ---- cuarto genérico (sólo foto) ----
def cuarto_generico(n, b, detalle=True):
    z0 = zp(n) + 0.26; x = bx(b) + BAY / 2
    est = random.choices(["apagado", "calido", "frio", "persiana", "tenue"], [3, 4, 3, 2, 2])[0]
    col = {"calido": PANEL_C, "frio": PANEL_F, "tenue": emi((1.0, 0.7, 0.4), 2.5)}.get(est)
    caja(yeso if est != "apagado" else APAG, (x, YB - 0.12, zp(n) + PISO_H / 2), (BAY - 0.12, 0.1, PISO_H - 0.45))
    caja(alfombra if est != "apagado" else APAG, (x, DIST + ROOM_D / 2, zp(n) + 0.2), (BAY - 0.12, ROOM_D, 0.05))
    if est == "persiana":
        base = zp(n) + 0.55; alto = random.uniform(0.55, 1.0) * (PISO_H - 0.9)     # cortina a medio bajar
        for k in range(int(alto / 0.14)): caja(PERSIANA, (x, YF + 0.35, base + (PISO_H - 0.9) - k * 0.14), (BAY - 0.2, 0.03, 0.09))
        caja(alfombra, (x, DIST + ROOM_D / 2, zp(n) + 0.2), (BAY - 0.12, ROOM_D, 0.05)); caja(PANEL_C, (x, DIST + 3.0, zp(n) + PISO_H - 0.32), (1.0, 0.5, 0.04))
        return
    if col:
        for fy in (2.2, 5.5, 8.8): caja(col, (x, DIST + fy, zp(n) + PISO_H - 0.32), (1.2, 0.5, 0.04))
    if not detalle: return
    r = random.random()
    if r < 0.55: escritorio(x, DIST + 4.0 + random.random() * 3, z0, w=1.6, pant=(est != "apagado" or random.random() < 0.4))
    if r > 0.4 and r < 0.8: escritorio(x + 0.9, DIST + 8.0, z0, rz=math.pi, w=1.5)
    if random.random() < 0.28: planta(x + random.uniform(-1.0, 1.0), DIST + 1.3, z0, random.uniform(1.0, 1.8))
    if random.random() < 0.2: estante(x, YB - 0.3, z0, w=2.4, alto=2.0)
    if random.random() < 0.1: sofa(x, DIST + 2.2, z0, w=2.0)
    if random.random() < 0.3 and est != "apagado": cuadro(x + random.uniform(-0.6, 0.6), YB - 0.2, z0 + 1.7, 1.0, 0.7)
    if random.random() < 0.18:
        tabique(n, bx(b) + 0.05)

# ---------------- torre: estructura exterior ----------------
def torre():
    # núcleo/cuerpo detrás de los cuartos y paredes laterales
    caja(hormigon, (0, YB + (TD - ROOM_D) / 2, H / 2), (TW, TD - ROOM_D, H))
    caja(yeso, (X0 - 0.05, DIST + ROOM_D / 2, H / 2), (0.2, ROOM_D, H)); caja(yeso, (X0 + TW + 0.05, DIST + ROOM_D / 2, H / 2), (0.2, ROOM_D, H))
    # losas (antepechos: banda oscura reflectante) + aletas verticales con LED
    for n in range(1, NPISOS + 2):
        caja(metal, (0, YF - 0.12, zp(n) + 0.15), (TW + 0.5, 0.5, 0.9 if n <= NPISOS else 0.4))
    for b in range(NBAY + 1):
        borde = b in (0, NBAY); centro = b == NBAY // 2
        caja(metal, (bx(b), YF - 0.5, H / 2), (0.5 if borde else 0.22, 1.0, H))
        if borde:
            caja(LED_C, (bx(b), YF - 1.05, H / 2), (0.1, 0.08, H)); caja(LED_C, (bx(b) + (0.38 if not borde else (0.3 if b == 0 else -0.3)), YF - 0.9, H / 2), (0.05, 0.06, H))
    # bandas LED horizontales (cada 13 pisos) y zócalo de la corona
    for n in (13, 26, 39):
        caja(LED_F, (0, YF - 0.5, zp(n) + 0.55), (TW + 0.4, 0.08, 0.1))
    caja(vid, (0, YF - 0.02, H / 2), (TW, 0.03, H))
    # corona: pantalla de equipos (pisos 49-52) con louvers y banda del letrero
    zc = zp(49)
    caja(hormigon, (0, YF + 1.0, zc + 7.8), (TW + 1.0, 2.0, 15.6))
    for i in range(30): caja(LAM_V, (0, YF - 0.05, zc + 0.5 + i * 0.5), (TW - 1.5, 0.12, 0.22))
    caja(metal, (0, YF - 0.6, H + 1.3), (TW + 1.2, 1.2, 2.6)); caja(LED_C, (0, YF - 1.25, H + 2.5), (TW + 0.6, 0.06, 0.1)); caja(LED_F, (0, YF - 1.25, H + 0.15), (TW + 0.6, 0.06, 0.08))
    # pilones de esquina con haz azul
    for sx in (-1, 1):
        px = sx * (TW / 2 + 0.2); caja(metal, (px, YF + 1.2, H + 5.0), (1.4, 2.4, 10.0)); caja(LED_F, (px - sx * 0.72, YF + 0.0, H + 5.0), (0.08, 0.08, 10.0))
        add(emi((0.3, 0.55, 1.0), 2.2), "cone", (px, YF + 1.2, H + 10.0 + 38), (0.5, 3.5, 76.0))
    # antena central
    add(metal, "cyl", (-24.0, DIST + 34, H + 14), (0.3, 0.3, 28)); add(ROJO, "ico", (-24.0, DIST + 34, H + 28.4), (0.5, 0.5, 0.5))

def letrero():
    zc = zp(50) + 1.2
    # banda oscura + marco LED
    caja(negro, (0, YF - 0.45, zc + 1.3), (TW - 6.0, 0.15, 7.2)); caja(LED_C, (0, YF - 0.6, zc + 4.9), (TW - 5.8, 0.05, 0.1)); caja(LED_C, (0, YF - 0.6, zc - 2.3), (TW - 5.8, 0.05, 0.1))
    # logo H (marco redondeado con H)
    lx = -9.5
    caja(emi((1.0, 0.9, 0.75), 18.0), (lx, YF - 0.62, zc + 1.3), (4.6, 0.06, 4.6)); caja(negro, (lx, YF - 0.66, zc + 1.3), (4.1, 0.06, 4.1))
    for sx in (-1, 1): caja(emi((1.0, 0.92, 0.8), 30.0), (lx + sx * 0.95, YF - 0.72, zc + 1.3), (0.5, 0.08, 3.0))
    caja(emi((1.0, 0.92, 0.8), 30.0), (lx, YF - 0.72, zc + 1.3), (1.9, 0.08, 0.5))
    bpy.ops.object.text_add(location=(1.4, YF - 0.75, zc + 0.15)); t = bpy.context.active_object; t.data.body = "HELIX"; t.data.size = 3.6; t.data.align_x = "CENTER"; t.data.extrude = 0.12; t.data.bevel_depth = 0.02
    t.rotation_euler = (math.radians(90), 0, 0); t.data.materials.append(emi((1.0, 0.94, 0.82), 32.0))
    # halo trasero
    bpy.ops.object.text_add(location=(1.4, YF - 0.62, zc + 0.15)); t2 = bpy.context.active_object; t2.data.body = "HELIX"; t2.data.size = 3.6; t2.data.align_x = "CENTER"; t2.data.extrude = 0.02; t2.data.offset = 0.06
    t2.rotation_euler = (math.radians(90), 0, 0); t2.data.materials.append(emi((1.0, 0.7, 0.35), 6.0))

# ---------------- azotea y helipuerto ----------------
def azotea():
    zr = H
    caja(hormigon, (0, DIST + TD / 2 - 1, zr + 0.2), (TW + 0.2, TD, 0.4))
    caja(metal, (0, YF - 0.3, zr + 1.0), (TW + 0.4, 0.2, 1.2)); caja(LED_F, (0, YF - 0.42, zr + 1.55), (TW + 0.3, 0.05, 0.05))
    for sx in (-1, 1): caja(metal, (sx * (TW / 2 + 0.1), DIST + TD / 2 - 1, zr + 1.0), (0.2, TD, 1.2))
    hx, hy = 8.0, DIST + 13.0; R = 12.5
    add(mat((0.045, 0.05, 0.055), 0.6), "cyl", (hx, hy, zr + 0.43), (R, R, 0.06))
    add(emi((1.0, 0.8, 0.2), 6.0), "cyl", (hx, hy, zr + 0.47), (R - 0.5, R - 0.5, 0.02)); add(mat((0.045, 0.05, 0.055), 0.6), "cyl", (hx, hy, zr + 0.48), (R - 1.0, R - 1.0, 0.02))
    for dx, dy, w, d in ((-3.0, 0, 1.0, 9.0), (3.0, 0, 1.0, 9.0), (0, 0, 7.0, 1.0)): caja(emi((1, 0.95, 0.9), 7.0), (hx + dx, hy + dy, zr + 0.5), (w, d, 0.02))
    for k in range(24):
        a = k / 24 * math.tau; add(AZUL, "ico", (hx + math.cos(a) * (R + 0.2), hy + math.sin(a) * (R + 0.2), zr + 0.5), (0.18, 0.18, 0.12))
    # ACCESO A LA AZOTEA: casa de escaleras/ascensores DETRÁS de la plataforma, puerta de frente al helicóptero, hojas abiertas
    px, pyf, pw, pd, ph = -11.0, DIST + 24.0, 11.0, 9.0, 4.8          # pyf = cara que mira a la plataforma (y menor)
    caja(hormigon, (px - 3.25, pyf + 0.2, zr + ph / 2), (4.5, 0.4, ph)); caja(hormigon, (px + 3.25, pyf + 0.2, zr + ph / 2), (4.5, 0.4, ph))   # frente (dos paños)
    caja(hormigon, (px, pyf + 0.2, zr + 3.4), (2.2, 0.4, 2.8))                                                                                  # dintel
    caja(hormigon, (px, pyf + pd / 2, zr + ph / 2), (pw, pd - 0.4, ph)) if False else None
    for dx in (-1, 1): caja(hormigon, (px + dx * (pw / 2 - 0.2), pyf + pd / 2, zr + ph / 2), (0.4, pd, ph))                                       # costados
    caja(hormigon, (px, pyf + pd - 0.2, zr + ph / 2), (pw, 0.4, ph)); caja(metal, (px, pyf + pd / 2, zr + ph + 0.2), (pw + 0.6, pd + 0.6, 0.4))
    caja(LED_C, (px, pyf - 0.35, zr + ph + 0.45), (pw + 0.5, 0.06, 0.08))
    # interior visible por la puerta abierta: piso, fondo cálido, escalera
    caja(emi((1.0, 0.8, 0.5), 5.0), (px, pyf + 2.2, zr + 0.45), (2.0, 4.0, 0.05)); caja(emi((1.0, 0.78, 0.48), 9.0), (px, pyf + pd - 0.5, zr + 1.6), (3.0, 0.05, 3.0))
    for i in range(6): caja(mat((0.5, 0.5, 0.52), 0.6), (px, pyf + 1.4 + i * 0.55, zr + 0.5 + i * 0.3), (2.0, 0.55, 0.12))
    caja(emi((1.0, 0.85, 0.6), 14.0), (px, pyf + 1.0, zr + 3.0), (1.6, 0.4, 0.05))
    # hojas de la puerta doble abiertas hacia afuera (90°)
    for dx in (-1, 1):
        caja(metal, (px + dx * 1.05, pyf - 0.55, zr + 1.3), (0.06, 1.1, 2.3)); caja(negro, (px + dx * 1.05, pyf - 0.6, zr + 1.3), (0.08, 0.3, 0.4))
    caja(metal, (px, pyf - 1.3, zr + 3.55), (4.4, 2.6, 0.16)); caja(LED_C, (px, pyf - 2.58, zr + 3.5), (4.4, 0.05, 0.08))                                  # marquesina
    for dx in (-2.0, 2.0): caja(metal, (px + dx, pyf - 2.45, zr + 1.8), (0.12, 0.12, 3.4))
    for dx in (-3.2, 3.2): caja(emi((1.0, 0.85, 0.6), 40.0), (px + dx, pyf - 0.3, zr + 3.0), (0.3, 0.2, 0.2))
    for k in range(8): caja(LAM_V, (px + pw / 2 + 0.06, pyf + 4.5, zr + 1.0 + k * 0.4), (0.06, 4.0, 0.2))
    caja(ROJO, (px - 5.0, pyf + 0.2, zr + ph + 0.9), (0.3, 0.3, 0.3)); caja(emi((0.9, 0.95, 1.0), 6.0), (px, pyf - 0.12, zr + 4.2), (3.0, 0.05, 0.5))
    # camino señalizado de la puerta a la plataforma (recto)
    dxw, dyw = (hx - 3.0) - px, (hy + 4.0) - (pyf - 1.5); L = math.hypot(dxw, dyw); ang = math.atan2(dyw, dxw)
    for k in range(int(L / 1.3)):
        t = k * 1.3 / L; caja(emi((1, 0.78, 0.4), 12.0), (px + dxw * t, pyf - 1.5 + dyw * t, zr + 0.43), (0.7, 0.1, 0.04), ang)
    # equipos y árboles reales (CC0)
    for k in range(5): importar("aire_acond.glb", (10.0 + k * 2.6, DIST + 33.0, zr + 0.4), 2.2, math.radians(180))
    importar("parabolica.glb", (-1.0, DIST + 32.0, zr + 0.4), 1.2, 0.6); importar("mastil.glb", (24.0, DIST + 33, zr + 0.4), 2.2)
    for k, (px, py) in enumerate(((-21.0, DIST + 6), (-21.0, DIST + 14), (22.0, DIST + 5), (22.5, DIST + 26))): 
        caja(hormigon, (px, py, zr + 0.8), (2.2, 3.0, 0.8)); importar("arbol_%d_hd.glb" % (k % 2), (px, py, zr + 1.2), 0.5)
    for px in (-21.0, 22.5): importar("matorral_0.glb", (px, DIST + 18, zr + 0.4), 2.0)
    # postes de luz de la plataforma (focos)
    for pos in ((-4.0, DIST + 22.0), (23.0, DIST + 28.0), (22.0, DIST + 3.0)):
        caja(metal, (pos[0], pos[1], zr + 3.0), (0.2, 0.2, 5.5)); caja(emi((1, 0.95, 0.85), 50.0), (pos[0], pos[1], zr + 5.9), (0.6, 0.4, 0.2))
        l = bpy.data.lights.new("poste", "SPOT"); l.energy = 9000; l.spot_size = math.radians(80); l.spot_blend = 0.6; l.color = (1.0, 0.92, 0.8)
        lo = bpy.data.objects.new("poste", l); lo.location = (pos[0], pos[1], zr + 5.6); sc.collection.objects.link(lo)
        lo.rotation_euler = (Vector((hx, hy, zr + 1.5)) - Vector(lo.location)).to_track_quat("-Z", "Y").to_euler()
    # helicóptero: modelo recibido + rotores propios
    bpy.ops.import_scene.gltf(filepath=os.path.join(MOD, "helicoptero.glb"))
    hel = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
    hel.scale = (14.0, 14.0, 14.0); hel.rotation_euler = (0, 0, math.radians(-90 - 25)); hel.location = (hx, hy, zr + 0.5)
    bpy.context.view_layer.update()
    def en_h(p): return hel.matrix_world @ Vector(p)
    mast = en_h((-0.11, 0, 0.327)); palas = mat((0.03, 0.03, 0.035), 0.5, metal=0.5)
    for k in range(4):
        a = k * math.pi / 2 + 0.5; add(palas, "box", (mast.x + math.cos(a) * 3.6, mast.y + math.sin(a) * 3.6, mast.z + 0.25), (7.2, 0.25, 0.04), a)
    add(palas, "cyl", (mast.x, mast.y, mast.z + 0.2), (0.4, 0.4, 0.5))
    cola = en_h((0.49, 0, 0.17)); add(palas, "box", cola, (0.1, 0.1, 2.4))
    caja(emi((1, 1, 0.92), 80.0), en_h((-0.46, 0, 0.12)), (0.3, 0.3, 0.3)); caja(ROJO, en_h((0.45, 0, 0.3)), (0.12, 0.12, 0.12))
    P("heli_puerta", hx - 2.5, hy - 3.0, zr + 0.5); P("heli_piloto", hx + 1.5, hy - 4.5, zr + 0.5); P("azotea_puerta", px, pyf - 0.8, zr + 0.45)
    P("heli_centro", hx, hy, zr + 0.45); P("azotea_conversa", hx - 4.5, hy + 1.0, zr + 0.45)

# ---------------- entorno ----------------
def ciudad_mat(c1, haze=0.0):
    m = bpy.data.materials.new("ciudad"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); bg = nt.nodes.new("ShaderNodeBsdfDiffuse")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.30, 0.30, 0.256)
    fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "FLOOR"; wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"
    fr = nt.nodes.new("ShaderNodeVectorMath"); fr.operation = "FRACTION"; sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.72; cr.inputs["From Max"].default_value = 0.74
    def _ven(nombre, ancho):      # 1 dentro de la ventana (centrada en la celda), 0 en el parante
        a = nt.nodes.new("ShaderNodeMath"); a.operation = "SUBTRACT"; a.inputs[1].default_value = 0.5
        b = nt.nodes.new("ShaderNodeMath"); b.operation = "ABSOLUTE"; c = nt.nodes.new("ShaderNodeMath"); c.operation = "LESS_THAN"; c.inputs[1].default_value = ancho
        nt.links.new(a.outputs[0], b.inputs[0]); nt.links.new(b.outputs[0], c.inputs[0]); return a, c
    za, zm = _ven("z", 0.22); xa, xm = _ven("x", 0.30)
    mk = nt.nodes.new("ShaderNodeMath"); mk.operation = "MULTIPLY"; mk2 = nt.nodes.new("ShaderNodeMath"); mk2.operation = "MULTIPLY"; mk3 = nt.nodes.new("ShaderNodeMath"); mk3.operation = "MULTIPLY"; mk3.inputs[1].default_value = 1.1
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], fl.inputs[0]); nt.links.new(fl.outputs[0], wn.inputs["Vector"])
    nt.links.new(mp.outputs[0], fr.inputs[0]); nt.links.new(fr.outputs[0], sp.inputs[0]); nt.links.new(wn.outputs["Value"], cr.inputs["Value"])
    nt.links.new(sp.outputs["Z"], za.inputs[0]); nt.links.new(sp.outputs["X"], xa.inputs[0])
    nt.links.new(cr.outputs[0], mk.inputs[0]); nt.links.new(zm.outputs[0], mk.inputs[1]); nt.links.new(mk.outputs[0], mk2.inputs[0]); nt.links.new(xm.outputs[0], mk2.inputs[1])
    nt.links.new(mk2.outputs[0], mk3.inputs[0]); nt.links.new(mk3.outputs[0], em.inputs["Strength"]); em.inputs["Color"].default_value = (*c1, 1)
    ad = nt.nodes.new("ShaderNodeAddShader"); bg.inputs["Color"].default_value = (0.03, 0.04, 0.06, 1)
    nt.links.new(em.outputs[0], ad.inputs[0]); nt.links.new(bg.outputs[0], ad.inputs[1])
    # bruma por distancia: mezcla con el color del horizonte
    cd = nt.nodes.new("ShaderNodeCameraData"); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 250; mr.inputs["From Max"].default_value = 1400; mr.inputs["To Max"].default_value = 0.85
    nt.links.new(cd.outputs["View Z Depth"], mr.inputs["Value"])
    hz = nt.nodes.new("ShaderNodeEmission"); hz.inputs["Color"].default_value = (0.20, 0.20, 0.34, 1); hz.inputs["Strength"].default_value = 0.9
    mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(ad.outputs[0], mx.inputs[1]); nt.links.new(hz.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m
CIUD = [ciudad_mat((1.0, 0.72, 0.42)), ciudad_mat((0.78, 0.9, 1.0)), ciudad_mat((1.0, 0.85, 0.6))]
def edificio(x, y, h, w, d, color=None, remate=True):
    caja(random.choice(CIUD), (x, y, h / 2), (w, d, h))
    if remate:
        caja(hormigon, (x, y, h + 0.4), (w + 0.4, d + 0.4, 0.8))
        for _ in range(random.randint(1, 4)): caja(metal, (x + random.uniform(-w / 3, w / 3), y + random.uniform(-d / 3, d / 3), h + 1.6), (random.uniform(1.5, 4), random.uniform(1.5, 4), random.uniform(1.0, 2.6)))
        if random.random() < 0.6:
            add(metal, "cyl", (x + random.uniform(-w / 4, w / 4), y, h + 6), (0.18, 0.18, 12)); add(ROJO, "ico", (x, y, h + 12.4), (0.4, 0.4, 0.4))

def entorno():
    # azoteas cercanas que tapan la base de la torre (con detalles reales)
    for (x, y, w, d, top) in ((-30, 108, 62, 40, 172), (32, 106, 58, 36, 170), (0, 84, 40, 22, 160)):
        caja(CIUD[1], (x, y, top / 2), (w, d, top)); caja(hormigon, (x, y, top + 0.3), (w + 0.4, d + 0.4, 0.6)); caja(metal, (x, y - d / 2 + 0.1, top + 1.0), (w, 0.2, 1.0))
        for k in range(4): importar("aire_acond.glb", (x - w / 2 + 6 + k * 5, y + 4, top + 0.6), 2.4, random.random())
        for k in range(2): importar("arbol_%d_hd.glb" % (k % 2), (x - w / 4 + k * w / 2, y - 6, top + 0.6), 0.7)
        importar("matorral_1.glb", (x + w / 4, y - 3, top + 0.6), 2.4)
        for k in range(14): add(emi((1.0, 0.8, 0.5), 25.0), "ico", (x - w / 2 + 2 + k * (w - 4) / 13, y - d / 2 + 1.0, top + 2.6 + 0.3 * math.sin(k)), (0.12, 0.12, 0.12))
        caja(emi((0.3, 0.55, 1.0), 6.0), (x + 4, y, top + 0.65), (6, 3, 0.04))   # claraboya / piscina iluminada
    # torres detrás (techos con helipuerto y antenas) y ciudad lejana
    for (x, y, h, w, d) in ((-48, 300, 232, 46, 40), (44, 260, 214, 40, 36), (-12, 380, 262, 52, 44), (95, 330, 190, 40, 40), (-105, 250, 205, 44, 36), (-70, 190, 150, 34, 30), (72, 200, 160, 36, 32)):
        edificio(x, y, h, w, d)
        if h > 200: caja(LED_C, (x, y - d / 2 - 0.1, h - 1.0), (w, 0.1, 0.12)); caja(LED_F, (x - w / 2, y - d / 2 - 0.1, h / 2), (0.15, 0.1, h))
    for i in range(70):
        ang = random.uniform(-85, 85); r = random.uniform(420, 1300)
        x = math.sin(math.radians(ang)) * r; y = DIST + 60 + math.cos(math.radians(ang)) * r
        if abs(x) < 70 and y < DIST + 120: continue
        edificio(x, y, random.uniform(60, 280), random.uniform(28, 70), random.uniform(28, 70))

def mundo():
    # cielo propio (igual en cualquier versión de Blender): crepúsculo, horizonte cálido -> cénit azul noche
    w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground"); tc = nt.nodes.new("ShaderNodeNewGeometry")
    sp = nt.nodes.new("ShaderNodeSeparateXYZ"); rp = nt.nodes.new("ShaderNodeValToRGB"); mr = nt.nodes.new("ShaderNodeMapRange")
    nt.links.new(tc.outputs["Incoming"], sp.inputs[0]); mr.inputs["From Min"].default_value = 0.02; mr.inputs["From Max"].default_value = -0.55
    nt.links.new(sp.outputs["Z"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], rp.inputs[0])
    e = rp.color_ramp.elements; e[0].position = 0.0; e[0].color = (0.62, 0.30, 0.20, 1); e[1].position = 1.0; e[1].color = (0.03, 0.06, 0.17, 1)
    m = rp.color_ramp.elements.new(0.22); m.color = (0.20, 0.14, 0.30, 1)
    bg.inputs["Strength"].default_value = 1.1
    nt.links.new(rp.outputs[0], bg.inputs["Color"]); nt.links.new(bg.outputs[0], out.inputs["Surface"])
    sun = bpy.data.lights.new("luna", "SUN"); sun.energy = 0.25; sun.color = (0.6, 0.72, 1.0); so = bpy.data.objects.new("luna", sun); so.rotation_euler = (math.radians(55), 0, math.radians(25)); sc.collection.objects.link(so)

# ---------------- armado ----------------
for n in range(1, NPISOS + 1):
    if n in (PISO_OBJ, PISO_OBJ - 1): continue
    for b in range(NBAY): cuarto_generico(n, b, detalle=(n >= 30))
    caja(hormigon, (0, DIST + ROOM_D / 2, zp(n) + PISO_H - 0.14), (TW, ROOM_D, 0.28))
piso47(); piso46(); torre(); letrero(); azotea(); entorno(); mundo(); flush()

# ---------------- cámara ----------------
CAMS = {
    "ref": (52.0, (0, DIST, TZ - DIST * math.tan(math.radians(15))), 1600, 900),
    "torre": (34.0, (0, DIST, H - 35), 1280, 1280),
    "ventana": (12.0, (bx(9), DIST, zp(47) + 1.4), 1600, 900), "pasillo": (8.0, (bx(5) + 1.7, DIST, zp(47) + 1.4), 1600, 900),
    "cafe": (16.0, (bx(7), DIST, zp(46) + 1.4), 1600, 900), "helipuerto": (22.0, (0, DIST + 16, H + 1), 1600, 900),
    "reunion_a": (6.5, (bx(1), DIST, zp(47) + 1.4), 1600, 900), "reunion_b": (7.5, (bx(12) + 1.5, DIST, zp(47) + 1.4), 1600, 900),
}
hf, tgt, cw, ch = CAMS[TRABAJO]
cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, 0, TZ); co.rotation_euler = (Vector(tgt) - co.location).to_track_quat("-Z", "Y").to_euler()
cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36.0; cam.lens = 18.0 / math.tan(math.radians(hf / 2)); cam.clip_end = 6000
sc.render.resolution_x = RW or cw; sc.render.resolution_y = RH or ch; sc.render.resolution_percentage = 100
sc.render.engine = "CYCLES"; sc.cycles.samples = MUESTRAS; sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 20; sc.cycles.glossy_bounces = 4; sc.cycles.sample_clamp_indirect = 8.0
sc.view_settings.view_transform = "AgX"; 
try: sc.view_settings.look = "AgX - Punchy"
except TypeError: sc.view_settings.look = "Punchy"
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"; sc.render.filepath = SALIDA
bpy.ops.render.render(write_still=True)
json.dump(cal, open(os.path.join(os.path.dirname(os.path.abspath(SALIDA)) or ".", "calibracion_helix.json"), "w"), indent=1)
print("LISTO", TRABAJO)
