"""EDIFICIO 01 · prueba P1 (BLACK VEIL, partidas online): UNA habitación modular de un edificio abandonado, horneada como C90.
Uso:  blender -b -P sala.py -- <grupo> <salida_dir> <muestras> [px_por_m]
      grupo = casco | muebles | todo | foto (foto = render de control a baja resolución, sólo para revisar localmente)
Salida por grupo: e01_<grupo>.png (atlas con TODA la luz de Cycles) + e01_<grupo>.json (triángulos en coordenadas de Godot + UV) ;
el JSON del casco lleva además los vanos de vidrio ("vidrios") que Godot dibuja aparte (se rompen en el juego).
Módulo: x 0..W (frente), y 0..PROF (fondo, hacia adentro), z 0..PISO_H (de losa a losa). Fachada en y = 0, mira a −Y (hacia el otro edificio).
Godot: (x, z, −y) → la fachada mira a +Z. El módulo se repite en Godot a lo ancho (W) y a lo alto (PISO_H) para armar el edificio.
Reglas: docs/PARTIDAS_ONLINE_EDIFICIO_01.md (repo del juego). Texturas CC0 de ambientCG (pruebas/torres_render/texturas)."""
import bpy, bmesh, sys, os, math, random, json
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
GRUPO, OUT, MUESTRAS = A[0], A[1], int(A[2])
PPM = float(A[3]) if len(A) > 3 else 160.0
MAXN = int(os.environ.get("MAX_ATLAS", "4096"))
AQUI = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(AQUI, "..", "torres_render", "texturas")
os.makedirs(OUT, exist_ok=True)
random.seed(101)

W = 7.0; PISO_H = 3.2; LOSA = 0.30; H_INT = PISO_H - LOSA       # 2,90 m libres
FACH = 0.25                                                       # espesor del antepecho / fachada
PROF = 9.5                                                        # fondo de la habitación (interior: FACH .. PROF)
CORR = 1.8                                                        # pasillo detrás de la puerta
ANTEP = 0.95; DINTEL = 2.55                                       # vano de ventana: z ANTEP .. DINTEL
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ------------------------------------------------------------------ materiales: texturas reales + envejecido (manchas, humedad abajo), sin suciedad exagerada
_mc = {}
def _img(nt, nombre, suf, nc, vec):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(os.path.join(TEX, f"{nombre}_{suf}.jpg"), check_existing=True)
    n.image.colorspace_settings.name = nc; n.projection = "BOX"; n.projection_blend = 0.3
    nt.links.new(vec, n.inputs["Vector"]); return n

def tex_mat(nombre, tam, tinte=(1, 1, 1), viejo=0.5, humedad=0.0, rough=None, metal=0.0, chorreado=0.0):
    k = (nombre, tam, tuple(tinte), viejo, humedad, rough, metal, chorreado)
    if k in _mc: return _mc[k]
    m = bpy.data.materials.new(f"{nombre}"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tam,) * 3
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    c = _img(nt, nombre, "Color", "sRGB", mp.outputs[0]); r = _img(nt, nombre, "Roughness", "Non-Color", mp.outputs[0]); nn = _img(nt, nombre, "NormalGL", "Non-Color", mp.outputs[0])
    tint = nt.nodes.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; tint.inputs[0].default_value = 1.0
    tint.inputs[7].default_value = (*tinte, 1); nt.links.new(c.outputs["Color"], tint.inputs[6])
    col = tint.outputs[2]
    if viejo > 0:   # manchas grandes y suaves (antigüedad), en coordenadas del mundo: no se repiten
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.55; nz.inputs["Detail"].default_value = 6.0; nz.inputs["Roughness"].default_value = 0.62
        nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
        rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.42; rp.color_ramp.elements[1].position = 0.70
        rp.color_ramp.elements[0].color = (0.58, 0.53, 0.46, 1); rp.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(nz.outputs["Fac"], rp.inputs[0])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = viejo
        nt.links.new(col, mx.inputs[6]); nt.links.new(rp.outputs["Color"], mx.inputs[7]); col = mx.outputs[2]
    if chorreado > 0:   # chorreaduras verticales de lluvia (ruido estirado en z): la fachada vieja
        mpc = nt.nodes.new("ShaderNodeMapping"); mpc.inputs["Scale"].default_value = (3.5, 3.5, 0.18); nt.links.new(geo.outputs["Position"], mpc.inputs["Vector"])
        nzc = nt.nodes.new("ShaderNodeTexNoise"); nzc.inputs["Scale"].default_value = 1.6; nzc.inputs["Detail"].default_value = 4; nt.links.new(mpc.outputs[0], nzc.inputs["Vector"])
        rpc = nt.nodes.new("ShaderNodeValToRGB"); rpc.color_ramp.elements[0].position = 0.45; rpc.color_ramp.elements[1].position = 0.68
        rpc.color_ramp.elements[0].color = (0.45, 0.43, 0.40, 1); nt.links.new(nzc.outputs["Fac"], rpc.inputs[0])
        mxc = nt.nodes.new("ShaderNodeMix"); mxc.data_type = "RGBA"; mxc.blend_type = "MULTIPLY"; mxc.inputs[0].default_value = chorreado
        nt.links.new(col, mxc.inputs[6]); nt.links.new(rpc.outputs["Color"], mxc.inputs[7]); col = mxc.outputs[2]
    if humedad > 0:   # zócalo de humedad: más oscuro y verdoso cerca del piso (z local del módulo)
        sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sp.inputs[0])
        fz = nt.nodes.new("ShaderNodeMath"); fz.operation = "FLOORED_MODULO"; fz.inputs[1].default_value = PISO_H; nt.links.new(sp.outputs["Z"], fz.inputs[0])
        nz2 = nt.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 3.0; nt.links.new(geo.outputs["Position"], nz2.inputs["Vector"])
        ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.35
        nt.links.new(nz2.outputs["Fac"], ad.inputs[0]); nt.links.new(fz.outputs[0], ad.inputs[2])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.85
        mr.inputs["To Min"].default_value = humedad; mr.inputs["To Max"].default_value = 0.0; nt.links.new(ad.outputs[0], mr.inputs["Value"])
        mx2 = nt.nodes.new("ShaderNodeMix"); mx2.data_type = "RGBA"; mx2.blend_type = "MULTIPLY"
        mx2.inputs[7].default_value = (0.42, 0.40, 0.32, 1); nt.links.new(mr.outputs[0], mx2.inputs[0]); nt.links.new(col, mx2.inputs[6]); col = mx2.outputs[2]
    nt.links.new(col, b.inputs["Base Color"])
    nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.8; nt.links.new(nn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    if rough is None: nt.links.new(r.outputs["Color"], b.inputs["Roughness"])
    else: b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    _mc[k] = m; return m

def mat(c, rough=0.6, metal=0.0, emi=0.0):
    k = ("c", tuple(c), rough, metal, emi)
    if k in _mc: return _mc[k]
    m = bpy.data.materials.new("m"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emi > 0: b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emi
    _mc[k] = m; return m

def baldosa():
    """Piso de baldosas graníticas viejas (ladrillo procedural de 40 cm) con desgaste."""
    if "baldosa" in _mc: return _mc["baldosa"]
    m = bpy.data.materials.new("baldosa"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled"); geo = nt.nodes.new("ShaderNodeNewGeometry")
    br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0; br.inputs["Scale"].default_value = 2.5; br.inputs["Mortar Size"].default_value = 0.008
    br.inputs["Brick Width"].default_value = 1.0; br.inputs["Row Height"].default_value = 1.0
    br.inputs["Color1"].default_value = (0.42, 0.40, 0.36, 1); br.inputs["Color2"].default_value = (0.36, 0.34, 0.31, 1); br.inputs["Mortar"].default_value = (0.16, 0.15, 0.13, 1)
    nt.links.new(geo.outputs["Position"], br.inputs["Vector"])
    con = tex_mat("Concrete034", 1.2)   # se usa su textura como grano
    g = nt.nodes.new("ShaderNodeTexImage"); g.image = bpy.data.images.load(os.path.join(TEX, "Concrete034_Color.jpg"), check_existing=True); g.projection = "BOX"
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.8,) * 3; nt.links.new(geo.outputs["Position"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], g.inputs["Vector"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "OVERLAY"; mx.inputs[0].default_value = 0.65
    nt.links.new(br.outputs["Color"], mx.inputs[6]); nt.links.new(g.outputs["Color"], mx.inputs[7])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.7; nz.inputs["Detail"].default_value = 8; nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.4; rp.color_ramp.elements[1].position = 0.72
    rp.color_ramp.elements[0].color = (0.55, 0.5, 0.42, 1); nt.links.new(nz.outputs["Fac"], rp.inputs[0])
    mx2 = nt.nodes.new("ShaderNodeMix"); mx2.data_type = "RGBA"; mx2.blend_type = "MULTIPLY"; mx2.inputs[0].default_value = 1.0
    nt.links.new(mx.outputs[2], mx2.inputs[6]); nt.links.new(rp.outputs["Color"], mx2.inputs[7]); nt.links.new(mx2.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.62; nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    _mc["baldosa"] = m; return m

HORM = tex_mat("Concrete034", 2.0, (0.50, 0.48, 0.45), viejo=0.85, chorreado=0.7)            # estructura: columnas, losas, frente
HORM_EXT = tex_mat("hormigon", 2.2, (0.44, 0.42, 0.39), viejo=1.0, humedad=0.5, chorreado=0.9)
REVOQUE = tex_mat("revoque", 2.0, (0.80, 0.76, 0.68), viejo=0.8, humedad=0.75)  # paredes interiores (pintura vieja)
YESO_V = tex_mat("PaintedPlaster017", 1.8, (0.62, 0.66, 0.60), viejo=0.85, humedad=0.6)   # pared verde agua descolorida
TECHO = tex_mat("Concrete034", 1.6, (0.62, 0.60, 0.57), viejo=0.9)
MADERA = tex_mat("Wood049", 1.0, (0.75, 0.62, 0.50), viejo=0.5)
MADERA_O = tex_mat("madera", 1.0, (0.42, 0.32, 0.25), viejo=0.4)
METAL = tex_mat("metal", 1.0, (0.55, 0.55, 0.52), viejo=0.6, rough=0.55, metal=0.6)
OXIDO = tex_mat("metal", 0.8, (0.55, 0.33, 0.20), viejo=0.8, rough=0.8, metal=0.3)
PINT_V = tex_mat("metal", 1.2, (0.30, 0.38, 0.32), viejo=0.7, rough=0.6, metal=0.2)   # archivador verde militar
TELA = tex_mat("alfombra", 0.6, (0.48, 0.38, 0.30), viejo=0.6)                         # sofá / colchón viejos
TELA_C = tex_mat("alfombra", 0.5, (0.72, 0.66, 0.56), viejo=0.8)
PISO = baldosa()
CARTON = mat((0.42, 0.31, 0.19), 0.85); PAPEL = mat((0.72, 0.70, 0.64), 0.9); NEGRO = mat((0.03, 0.03, 0.03), 0.6)
CANO = mat((0.30, 0.28, 0.25), 0.5, metal=0.7); PLANTA_SECA = mat((0.26, 0.22, 0.12), 0.9); MACETA = mat((0.45, 0.25, 0.16), 0.8)
CABLE = mat((0.05, 0.05, 0.05), 0.5); TUBO_LUZ = mat((0.85, 0.85, 0.82), 0.3)

# ------------------------------------------------------------------ geometría: cada pieza es un objeto (grupo casco | muebles) con su caja para saber qué caras se tapan
PIEZAS = []          # (obj, grupo, caja=(centro, medias, rz) o None)
def caja(grupo, m, c, s, rz=0.0, nombre="p"):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Diagonal((s[0], s[1], s[2], 1)))
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nombre, me); o.data.materials.append(m); sc.collection.objects.link(o)
    PIEZAS.append((o, grupo, (Vector(c), Vector(s) / 2, rz))); return o

def cil(grupo, m, c, r, h, eje="Z", seg=12, nombre="c"):
    me = bpy.data.meshes.new(nombre); bm = bmesh.new()
    rot = {"Z": Matrix.Identity(4), "X": Matrix.Rotation(math.pi / 2, 4, "Y"), "Y": Matrix.Rotation(math.pi / 2, 4, "X")}[eje]
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=h, matrix=Matrix.Translation(c) @ rot)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nombre, me); o.data.materials.append(m); sc.collection.objects.link(o)
    PIEZAS.append((o, grupo, None)); return o

VIDRIOS = []
def vano(x0, x1, z0, z1):
    VIDRIOS.append([x0, x1, z0, z1])

# ---- CASCO (se repite en todo el edificio) ----
K = "casco"
caja(K, PISO, (W / 2, (FACH + PROF) / 2, -0.01), (W, PROF - FACH, 0.02), nombre="piso")
caja(K, HORM, (W / 2, PROF / 2, H_INT + LOSA / 2), (W, PROF, LOSA), nombre="losa_sup")            # techo + canto de losa en fachada
caja(K, TECHO, (W / 2, (FACH + PROF) / 2, H_INT - 0.005), (W - 0.4, PROF - FACH - 0.2, 0.01), nombre="cielo")  # cara de techo con su propio material
for sx in (0, 1):   # medias columnas en los bordes del módulo (dos módulos vecinos forman la columna entera de 0,5 m)
    x = 0.125 if sx == 0 else W - 0.125
    caja(K, HORM_EXT, (x, 0.2, H_INT / 2), (0.25, 0.6, H_INT), nombre="columna")
    caja(K, HORM, (x, 1.0, H_INT / 2), (0.25, 1.0, H_INT), nombre="columna_int")
# antepecho exterior (hormigón) + revoque interior + alféizar
caja(K, HORM_EXT, (W / 2, FACH / 2, ANTEP / 2), (W - 0.5, FACH, ANTEP), nombre="antepecho")
caja(K, HORM, (W / 2, -0.04, ANTEP + 0.03), (W - 0.5, 0.18, 0.06), nombre="alfeizar")
caja(K, HORM_EXT, (W / 2, 0.12, (DINTEL + H_INT) / 2), (W - 0.5, 0.24, H_INT - DINTEL), nombre="dintel")
# marcos de aluminio viejo: 2 bahías × 2 hojas, travesaño a 2,10
xa, xb = 0.25, W - 0.25; xm = W / 2
for x in (xa + 0.03, xm, xb - 0.03, (xa + xm) / 2, (xm + xb) / 2):
    caja(K, METAL, (x, 0.12, (ANTEP + DINTEL) / 2), (0.07 if x not in (xm,) else 0.12, 0.1, DINTEL - ANTEP), nombre="parante")
for z in (ANTEP + 0.03, 2.10, DINTEL - 0.03):
    caja(K, METAL, (W / 2, 0.12, z), (W - 0.5, 0.1, 0.06), nombre="travesano")
for i, (x0, x1) in enumerate(((xa + 0.065, (xa + xm) / 2 - 0.035), ((xa + xm) / 2 + 0.035, xm - 0.06), (xm + 0.06, (xm + xb) / 2 - 0.035), ((xm + xb) / 2 + 0.035, xb - 0.065))):
    vano(x0, x1, ANTEP + 0.06, 2.07); vano(x0, x1, 2.13, DINTEL - 0.06)
# paredes laterales (medio tabique por módulo), pared del fondo con puerta, pasillo oscuro detrás
for sx in (0, 1):
    x = 0.06 if sx == 0 else W - 0.06
    caja(K, REVOQUE if sx == 0 else YESO_V, (x, (1.5 + PROF) / 2, H_INT / 2), (0.12, PROF - 1.5, H_INT), nombre="lateral")
PU0, PU1 = 4.6, 5.5   # puerta al pasillo (sin hoja)
for (x0, x1) in ((0.12, PU0), (PU1, W - 0.12)):
    caja(K, YESO_V, ((x0 + x1) / 2, PROF + 0.06, H_INT / 2), (x1 - x0, 0.12, H_INT), nombre="fondo")
caja(K, YESO_V, ((PU0 + PU1) / 2, PROF + 0.06, (2.1 + H_INT) / 2), (PU1 - PU0, 0.12, H_INT - 2.1), nombre="fondo_dintel")
caja(K, MADERA_O, (PU0 - 0.04, PROF - 0.01, 1.05), (0.08, 0.16, 2.1), nombre="marco"); caja(K, MADERA_O, (PU1 + 0.04, PROF - 0.01, 1.05), (0.08, 0.16, 2.1), nombre="marco")
caja(K, MADERA_O, ((PU0 + PU1) / 2, PROF - 0.01, 2.14), (PU1 - PU0 + 0.16, 0.16, 0.08), nombre="marco")
caja(K, PISO, (W / 2, PROF + 0.12 + CORR / 2, -0.01), (W, CORR, 0.02), nombre="pasillo_piso")
caja(K, REVOQUE, (W / 2, PROF + 0.12 + CORR + 0.06, H_INT / 2), (W, 0.12, H_INT), nombre="pasillo_fondo")
caja(K, TECHO, (W / 2, PROF + 0.12 + CORR / 2, H_INT + LOSA / 2), (W, CORR, LOSA), nombre="pasillo_techo")
# zócalo, caños por el techo del fondo, cableado, radiador bajo la ventana, tubo de luz caído, cielorraso roto en el fondo
for sx in (0.13, W - 0.13): caja(K, MADERA_O, (sx, (1.5 + PROF) / 2, 0.06), (0.02, PROF - 1.5, 0.12), nombre="zocalo")
cil(K, OXIDO, (W / 2, PROF - 0.25, H_INT - 0.25), 0.07, W - 0.3, eje="X"); cil(K, CANO, (W / 2, PROF - 0.45, H_INT - 0.18), 0.04, W - 0.3, eje="X")
cil(K, OXIDO, (0.35, PROF - 0.25, H_INT / 2), 0.05, H_INT, eje="Z")
caja(K, CABLE, (W / 2 - 1.0, PROF - 0.02, 2.2), (3.0, 0.02, 0.02)); caja(K, CABLE, (2.0, PROF - 0.02, 1.1), (0.02, 0.02, 2.2))
for i in range(2):
    x = 1.75 + i * 3.5
    for k in range(9): caja(K, OXIDO, (x - 0.5 + k * 0.125, FACH + 0.12, 0.45), (0.06, 0.09, 0.55), nombre="radiador")
for fy in (3.2, 6.4):   # perfiles del cielorraso (quedan los rieles; las placas cayeron)
    caja(K, METAL, (W / 2, fy, H_INT - 0.32), (W - 0.4, 0.03, 0.04), nombre="riel")
for fx in (1.2, 3.5, 5.8):
    caja(K, METAL, (fx, (FACH + PROF) / 2, H_INT - 0.32), (0.03, PROF - FACH - 0.6, 0.04), nombre="riel")
caja(K, TELA_C, (2.35, 7.9, H_INT - 0.34), (1.15, 1.15, 0.02), nombre="placa")       # una placa que quedó
caja(K, TELA_C, (4.7, 4.8, 1.85), (1.15, 0.03, 1.1), rz=0.0, nombre="placa_colgada")   # colgando de un riel
caja(K, TUBO_LUZ, (5.6, 3.2, H_INT - 0.75), (0.08, 1.2, 0.06), rz=0.25); caja(K, CABLE, (5.6, 3.2, H_INT - 0.52), (0.01, 0.01, 0.45))

# ---- MUEBLES (stock: cajas simples, escalonados = laberinto de cubiertas) ----
M = "muebles"
def mesa_volcada(x, y, rz):          # mesa de madera tumbada de canto: cubierta baja frente a la ventana
    caja(M, MADERA, (x, y, 0.42), (1.6, 0.05, 0.84), rz)
    for s in (-1, 1): caja(M, METAL, (x + s * 0.7 * math.cos(rz), y + s * 0.7 * math.sin(rz) + 0.36, 0.42), (0.05, 0.72, 0.05), rz)
def escritorio(x, y, rz=0.0):         # escritorio metálico de oficina con cajonera
    caja(M, MADERA_O, (x, y, 0.74), (1.5, 0.75, 0.04), rz); caja(M, PINT_V, (x + 0.45, y, 0.37), (0.45, 0.7, 0.72), rz)
    caja(M, PINT_V, (x - 0.7, y, 0.37), (0.04, 0.7, 0.72), rz); caja(M, PINT_V, (x - 0.1, y + 0.33, 0.45), (1.1, 0.03, 0.5), rz)
    caja(M, PAPEL, (x - 0.3, y - 0.1, 0.77), (0.3, 0.22, 0.02), 0.3); caja(M, NEGRO, (x + 0.1, y + 0.1, 0.9), (0.42, 0.36, 0.3), rz)   # monitor viejo de tubo
def archivador(x, y, rz=0.0, h=1.32):
    caja(M, PINT_V, (x, y, h / 2), (0.47, 0.62, h), rz)
    for k in range(4): caja(M, METAL, (x, y - 0.32, 0.2 + k * (h - 0.25) / 4), (0.18, 0.02, 0.03), rz)
def cajas(x, y, n, rz=0.0):
    z = 0.0
    for k in range(n):
        s = random.uniform(0.42, 0.6); caja(M, CARTON, (x + random.uniform(-0.06, 0.06), y + random.uniform(-0.06, 0.06), z + s * 0.4), (s, s * 0.8, s * 0.8), rz + random.uniform(-0.2, 0.2)); z += s * 0.8
def sofa(x, y, rz=0.0):
    caja(M, TELA, (x, y, 0.22), (2.0, 0.85, 0.3), rz); caja(M, TELA, (x, y + 0.34, 0.6), (2.0, 0.2, 0.55), rz)
    for s in (-1, 1): caja(M, TELA, (x + s * 0.92, y, 0.38), (0.18, 0.85, 0.36), rz)
def estanteria(x, y, rz=0.0, w=1.8, h=2.0):
    caja(M, METAL, (x - w / 2 + 0.02, y, h / 2), (0.04, 0.4, h), rz); caja(M, METAL, (x + w / 2 - 0.02, y, h / 2), (0.04, 0.4, h), rz)
    for k in range(5):
        z = 0.1 + k * (h - 0.15) / 4; caja(M, METAL, (x, y, z), (w, 0.4, 0.025), rz)
        if k < 4:
            for j in range(random.randint(1, 3)):
                s = random.uniform(0.25, 0.45); caja(M, random.choice((CARTON, PAPEL, CARTON)), (x - w / 2 + 0.3 + random.random() * (w - 0.6), y, z + s / 2 + 0.015), (s, 0.3, s), rz)
def colchon(x, y):
    caja(M, TELA_C, (x, y, 0.95), (1.4, 0.2, 1.9), 0.0); caja(M, TELA_C, (x, y + 0.12, 0.95), (1.3, 0.05, 1.8), 0.0)
def tambor(x, y):
    cil(M, OXIDO, (x, y, 0.44), 0.29, 0.88, seg=16)
def armario(x, y, rz=0.0):
    caja(M, MADERA_O, (x, y, 1.0), (1.2, 0.58, 2.0), rz); caja(M, METAL, (x, y - 0.3, 1.1), (0.02, 0.02, 0.18), rz)
def silla_volcada(x, y, rz):
    caja(M, NEGRO, (x, y, 0.22), (0.45, 0.45, 0.05), rz + 0.6); caja(M, METAL, (x, y, 0.1), (0.04, 0.04, 0.44), rz)
def escombro(x, y, n=6, r=0.6):
    for k in range(n):
        s = random.uniform(0.08, 0.28); caja(M, HORM, (x + random.uniform(-r, r), y + random.uniform(-r, r), s / 3), (s, s * 0.8, s * 0.6), random.random() * 3)
def maceta_seca(x, y):
    cil(M, MACETA, (x, y, 0.25), 0.22, 0.5, seg=12)
    for k in range(5): caja(M, PLANTA_SECA, (x + 0.05 * math.cos(k), y + 0.05 * math.sin(k), 0.8), (0.03, 0.03, 0.7), k * 0.7)
def papeles(x, y, n=8, r=1.0):
    for k in range(n): caja(M, PAPEL, (x + random.uniform(-r, r), y + random.uniform(-r, r), 0.004), (0.22, 0.3, 0.005), random.random() * 3)

# frente (a 1–2 m de la ventana): mesa volcada, cajas, maceta seca
mesa_volcada(2.0, 1.7, 0.08); cajas(5.4, 1.55, 3); maceta_seca(0.55, 1.6); silla_volcada(3.4, 2.3, 0.4)
# medio (3–6 m): escritorio + archivador, sofá viejo, tambor
escritorio(1.6, 4.4); archivador(2.75, 4.6, 0.05); sofa(5.0, 5.0, math.pi); tambor(3.8, 6.0); silla_volcada(1.4, 5.3, 2.2)
# fondo (6.5–9 m): estantería, colchón apoyado en la pared, armario junto a la puerta, cajas apiladas
estanteria(1.4, PROF - 0.45); colchon(3.2, PROF - 0.25); armario(6.35, PROF - 0.45); cajas(5.9, 7.6, 2, 0.4); archivador(0.5, 7.4, math.pi / 2, h=1.0)
escombro(4.2, 3.4, 7, 0.5); escombro(2.4, 7.2, 5, 0.4); papeles(3.5, 4.0, 10, 1.6); papeles(5.0, 7.5, 6, 0.8)

# ------------------------------------------------------------------ luz: tarde de sol (entra por la ventana) + cielo; el fondo queda en penumbra (ahí se esconde uno)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground"); g = nt.nodes.new("ShaderNodeNewGeometry")
sp = nt.nodes.new("ShaderNodeSeparateXYZ"); mr = nt.nodes.new("ShaderNodeMapRange"); rp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(g.outputs["Incoming"], sp.inputs[0]); mr.inputs["From Min"].default_value = 0.05; mr.inputs["From Max"].default_value = -0.6
nt.links.new(sp.outputs["Z"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], rp.inputs[0])
rp.color_ramp.elements[0].color = (0.85, 0.72, 0.55, 1); rp.color_ramp.elements[1].color = (0.25, 0.42, 0.75, 1)
bg.inputs["Strength"].default_value = 2.4; nt.links.new(rp.outputs[0], bg.inputs["Color"]); nt.links.new(bg.outputs[0], out.inputs["Surface"])
sol = bpy.data.lights.new("sol", "SUN"); sol.energy = 4.6; sol.angle = math.radians(1.0); sol.color = (1.0, 0.86, 0.68)
so = bpy.data.objects.new("sol", sol); sc.collection.objects.link(so)
# sol de la tarde desde el frente-izquierda, bajo: los rayos entran 3–5 m
so.rotation_euler = (Vector((0.0, 0.0, 0.0)) - Vector((-0.45, -1.0, 0.36))).to_track_quat("-Z", "Y").to_euler()
# entorno exterior: piso de la calle lejos y una pared enfrente (rebote de luz del otro edificio), fuera del módulo
caja("entorno", tex_mat("asfalto", 3.0), (W / 2, -60.0, -30.0), (200.0, 120.0, 0.2))
caja("entorno", HORM_EXT, (W / 2, -180.0, 10.0), (200.0, 2.0, 80.0))

# ------------------------------------------------------------------ Cycles
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS
cy.use_adaptive_sampling = False; cy.use_denoising = False; cy.max_bounces = 8; cy.diffuse_bounces = 5; cy.glossy_bounces = 3
cy.sample_clamp_indirect = 8; cy.seed = 1234
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
for lk in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try: sc.view_settings.look = lk; break
    except Exception: pass
sc.view_settings.exposure = float(os.environ.get("EXPOSICION", "0.7"))
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"

if GRUPO == "foto":   # render de control (no es el entregable): desde 40 m al frente, para revisar la composición
    cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
    pc = [float(v) for v in os.environ.get("FOTO_CAM", f"{W / 2},-14,3,{W / 2},4,1.2").split(",")]
    co.location = pc[:3]; co.rotation_euler = (Vector(pc[3:6]) - co.location).to_track_quat("-Z", "Y").to_euler()
    cam.lens = float(os.environ.get("FOTO_LENTE", "22")); sc.render.resolution_x = int(os.environ.get("RX", "960")); sc.render.resolution_y = int(os.environ.get("RY", "540"))
    cy.use_denoising = True; sc.render.filepath = os.path.join(OUT, "foto.png"); bpy.ops.render.render(write_still=True); print("LISTO foto"); sys.exit(0)

# ------------------------------------------------------------------ qué caras se ven (C90: sin bases de muebles, sin caras tapadas por otra caja ni caras hacia afuera del módulo)
cajas_all = [(o, c, hs, rz) for (o, gname, bx) in PIEZAS if bx is not None and gname != "entorno" for (c, hs, rz) in [bx]]
def tapada(q, yo):
    for o, c, hs, rz in cajas_all:
        if o is yo: continue
        r = q - c; cs, sn = math.cos(-rz), math.sin(-rz)
        lx = r.x * cs - r.y * sn; ly = r.x * sn + r.y * cs
        if abs(lx) < hs.x - 0.003 and abs(ly) < hs.y - 0.003 and abs(r.z) < hs.z - 0.003: return True
    return False
def afuera(c, n):
    e = 0.002
    return (c.x <= e and n.x < -0.5) or (c.x >= W - e and n.x > 0.5) or (c.z >= PISO_H - e and n.z > 0.5) or (c.z <= -0.02 + e and n.z < -0.5) \
        or (c.y >= PROF + 0.12 + CORR + 0.12 - e and n.y > 0.5)

def to_godot(v): return (round(v.x, 4), round(v.z, 4), round(-v.y, 4))

def hornear(nombre, objs):
    vis = 0; ocu = 0; vivos = []
    for o in objs:
        me = o.data; bm = bmesh.new(); bm.from_mesh(me); bm.normal_update(); kill = []
        for f in bm.faces:
            n = (o.matrix_world.to_3x3() @ f.normal).normalized(); c = o.matrix_world @ f.calc_center_median()
            base = nombre == "muebles" and n.z < -0.5 and c.z < 0.05
            if base or afuera(c, n) or tapada(c + n * 0.012, o): kill.append(f)
        ocu += len(kill); vis += len(bm.faces) - len(kill)
        if len(kill) == len(bm.faces): bm.free(); bpy.data.objects.remove(o); continue
        bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(me); bm.free(); vivos.append(o)
    print(nombre, "caras visibles", vis, "ocultas", ocu)
    bpy.ops.object.select_all(action="DESELECT")
    for o in vivos: o.select_set(True)
    bpy.context.view_layer.objects.active = vivos[0]; bpy.ops.object.join(); jo = bpy.context.view_layer.objects.active; me = jo.data
    uv = me.uv_layers.new(name="atlas")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); me.uv_layers.active = uv
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    uva = me.uv_layers["atlas"].data; Ar = 0.0; Auv = 0.0
    for p in me.polygons:
        Ar += p.area; pts = [uva[li].uv for li in p.loop_indices]; s = 0.0
        for k in range(len(pts)): q0, q1 = pts[k], pts[(k + 1) % len(pts)]; s += q0.x * q1.y - q1.x * q0.y
        Auv += abs(s) * 0.5
    dens = math.sqrt(Auv / max(Ar, 1e-6)); n = int(math.ceil(PPM / max(dens, 1e-6) / 64.0) * 64); n = max(256, min(MAXN, n))
    print(nombre, "área m2", round(Ar, 1), "atlas", n, "px/m logrado", round(n * dens, 1))
    im = bpy.data.images.new("atlas_" + nombre, n, n, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"
    # el horneado escribe en el atlas; las texturas de los materiales siguen usando sus coordenadas del mundo (no dependen del UV)
    nodos = []
    for s in jo.material_slots:
        t = s.material.node_tree; nd = t.nodes.new("ShaderNodeTexImage"); nd.image = im; t.nodes.active = nd; nodos.append((t, nd))
    b = sc.render.bake; b.use_pass_direct = True; b.use_pass_indirect = True; b.use_pass_color = True
    b.margin = 8; b.margin_type = "EXTEND"; b.use_clear = True; b.use_selected_to_active = False; b.target = "IMAGE_TEXTURES"
    bpy.ops.object.select_all(action="DESELECT"); jo.select_set(True); bpy.context.view_layer.objects.active = jo
    bpy.ops.object.bake(type="COMBINED")
    for t, nd in nodos: t.nodes.remove(nd)
    ruta = os.path.join(OUT, f"e01_{nombre}.png")
    guardar(im, ruta)
    data = {"v": [], "uv": [], "n": 0}
    me.calc_loop_triangles()
    for tri in me.loop_triangles:
        for li in tri.loops:
            co = jo.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            data["v"].extend(to_godot(co)); u = uva[li].uv; data["uv"].extend((round(u.x, 5), round(1.0 - u.y, 5)))
        data["n"] += 1
    extra = {"grupo": nombre, "atlas": n, "px_m": round(n * dens, 1), "area_m2": round(Ar, 1), "caras": {"visibles": vis, "ocultas": ocu},
             "modulo": {"ancho": W, "alto": PISO_H, "fondo": PROF + 0.12 + CORR + 0.12}, "muestras": MUESTRAS}
    if nombre == "casco":
        extra["vidrios"] = [[round(x0, 3), round(x1, 3), round(z0, 3), round(z1, 3)] for (x0, x1, z0, z1) in VIDRIOS]   # en Godot: x, y(=z de Blender), plano z = −0,12
        extra["vidrio_z"] = -0.12
    json.dump({**extra, "malla": data}, open(os.path.join(OUT, f"e01_{nombre}.json"), "w"), separators=(",", ":"))
    print("LISTO", nombre, ruta)

def guardar(im, ruta):
    """Denoise (OpenImageDenoise del compositor) + misma gestión de color del render; sin compositor disponible guarda directo."""
    if os.environ.get("SIN_DENOISE") == "1":
        im.save_render(ruta, scene=sc); return
    try:
        n = im.size[0]
        ds = bpy.data.scenes.new("den"); ds.render.engine = "CYCLES"; ds.render.resolution_x = ds.render.resolution_y = n; ds.render.resolution_percentage = 100
        cam = bpy.data.objects.new("dcam", bpy.data.cameras.new("dcam")); ds.collection.objects.link(cam); ds.camera = cam
        ds.view_settings.view_transform = sc.view_settings.view_transform
        try: ds.view_settings.look = sc.view_settings.look
        except Exception: pass
        ds.view_settings.exposure = sc.view_settings.exposure
        ds.render.image_settings.file_format = "PNG"; ds.render.image_settings.color_depth = "8"; ds.render.filepath = ruta
        ds.use_nodes = True; t = ds.node_tree
        for nd in list(t.nodes): t.nodes.remove(nd)
        ni = t.nodes.new("CompositorNodeImage"); ni.image = im; dn = t.nodes.new("CompositorNodeDenoise")
        try: dn.prefilter = "ACCURATE"
        except Exception: pass
        co = t.nodes.new("CompositorNodeComposite"); t.links.new(ni.outputs["Image"], dn.inputs["Image"]); t.links.new(dn.outputs["Image"], co.inputs["Image"])
        ds.cycles.samples = 1
        bpy.ops.render.render(write_still=True, scene="den"); bpy.data.scenes.remove(ds)
    except Exception as e:
        print("aviso: sin denoise del compositor:", e); im.save_render(ruta, scene=sc)

grupos = ["casco", "muebles"] if GRUPO == "todo" else [GRUPO]
for gname in grupos:
    objs = [o for (o, gg, bx) in PIEZAS if gg == gname and o.name in bpy.data.objects]
    hornear(gname, objs)
