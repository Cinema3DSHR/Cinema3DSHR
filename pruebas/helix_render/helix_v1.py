"""TORRE HELIX (Black Veil · contrato 018). Escena nocturna estática en Blender (Cycles): sólo se mueven los NPC (en Godot).
Uso: blender -b -P helix.py -- <trabajo> <salida.png> <muestras> [ancho alto]
Trabajos (cámaras desde el tirador): ref (panorama) | ventana (oficina piso 47) | pasillo | cafe | helipuerto | torre (edificio completo)
Coordenadas Blender: X derecha, Y hacia la torre, Z arriba. Tirador en (0,0,TZ). Frente de la torre en y=DIST.
Genera además calibracion.json (para Godot) con los puntos del recorrido."""
import bpy, bmesh, sys, os, math, random, json
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
TRABAJO, SALIDA, MUESTRAS = A[0], A[1], int(A[2])
RW = int(A[3]) if len(A) > 3 else 1600
RH = int(A[4]) if len(A) > 4 else 720
AQUI = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(AQUI, "..", "torres_render", "texturas")
random.seed(18)

# ---- dimensiones ----
DIST = 150.0                      # tirador -> fachada de la torre
TW, TD = 34.0, 30.0               # ancho / fondo de la torre
PISO_H = 3.9
NPISOS = 52
TZ = 214.0                        # altura del tirador (azotea de un edificio de enfrente, algo más alto que Helix: se ve el helipuerto)
BAY = 3.4
NBAY = int(TW / BAY)              # 10
X0 = -TW / 2
ROOM_D = 11.0                     # profundidad visible de cada cuarto
H = NPISOS * PISO_H               # 202.8 (azotea)
PISO_OBJ = 47
def zpiso(n): return (n - 1) * PISO_H     # nivel del piso n
sc = bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---- materiales ----
_mc = {}
def tex_mat(nombre, tam, tinte=(1, 1, 1)):
    k = (nombre, tam, tuple(tinte))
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

def mat(c, rough=0.6, emi=0.0, metal=0.0, ec=None):
    k = ("c", tuple(c), rough, emi, metal, ec)
    if k in _mc: return _mc[k]
    m = bpy.data.materials.new("m"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    if emi > 0:
        b.inputs["Emission Color"].default_value = (*(ec or c), 1); b.inputs["Emission Strength"].default_value = emi
    _mc[k] = m; return m

def vidrio(tinte=(0.55, 0.7, 0.8), refl=0.35):
    k = ("vidrio", tinte, refl)
    if k in _mc: return _mc[k]
    m = bpy.data.materials.new("vidrio"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    tr.inputs["Color"].default_value = (*tinte, 1); gl.inputs["Roughness"].default_value = 0.03; gl.inputs["Color"].default_value = (0.8, 0.88, 1, 1)
    mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = refl
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"])
    _mc[k] = m; return m

# ---- geometría ----
def g(p): return Vector(p)
def caja(c, s, m, nombre="caja"):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.active_object; o.scale = s; o.name = nombre
    o.data.materials.append(m); return o
def quads_merge(lista, m, nombre):
    """lista de (centro, tamaño) de cajas -> un solo objeto"""
    bm = bmesh.new()
    for c, s in lista:
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((s[0], s[1], s[2], 1)))
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(nombre, me); o.data.materials.append(m)
    sc.collection.objects.link(o); return o

YF = DIST                 # plano de la fachada
YB = DIST + ROOM_D        # fondo del cuarto visible

# ---------- 1) cuerpo de la torre ----------
hormigon = tex_mat("hormigon", 3.0, (0.35, 0.37, 0.4)); metal_o = mat((0.04, 0.045, 0.05), 0.35, metal=0.9)
caja((0, YB + (TD - ROOM_D) / 2, H / 2), (TW, TD - ROOM_D, H), hormigon, "nucleo")
# losas por piso (borde visible) + antepechos
losas = []; 
for n in range(1, NPISOS + 2):
    z = zpiso(n)
    losas.append(((0, DIST + ROOM_D / 2, z), (TW + 0.6, ROOM_D + 0.6, 0.35)))
quads_merge(losas, metal_o, "losas")
# montantes verticales (marcos del muro cortina)
mont = []
for b in range(NBAY + 1):
    mont.append(((X0 + b * BAY, YF - 0.12, H / 2), (0.28 if b not in (0, NBAY) else 0.9, 0.5, H)))
quads_merge(mont, metal_o, "montantes")
# bordes de neón verticales (como en la imagen de referencia)
neon = mat((1.0, 0.82, 0.55), 0.4, emi=22.0)
quads_merge([((X0 - 0.15, YF - 0.35, H / 2), (0.22, 0.22, H)), ((X0 + TW + 0.15, YF - 0.35, H / 2), (0.22, 0.22, H)),
             ((X0 + 5 * BAY, YF - 0.45, H / 2), (0.12, 0.12, H))], neon, "neon_v")
# luz fría a lo largo de la cornisa y de las losas del medio
cornisa = mat((0.7, 0.85, 1.0), 0.4, emi=14.0)
quads_merge([((0, YF - 0.3, H + 0.1), (TW + 1.2, 0.3, 0.3))] + [((0, YF - 0.3, zpiso(n)), (TW + 0.9, 0.12, 0.12)) for n in (12, 24, 36)], cornisa, "cornisa")

# ---------- 2) cuartos genéricos (sólo imagen) ----------
detall = {PISO_OBJ: "objetivo", PISO_OBJ - 1: "cafe"}
estados = {
    "calido": mat((1.0, 0.72, 0.42), 0.9, emi=9.0), "frio": mat((0.75, 0.88, 1.0), 0.9, emi=8.0),
    "tenue": mat((0.9, 0.6, 0.35), 0.9, emi=2.0), "persiana": mat((0.75, 0.68, 0.55), 0.9, emi=3.5),
    "apagado": mat((0.01, 0.012, 0.015), 0.9),
}
pesos = ["apagado"] * 4 + ["tenue"] * 2 + ["persiana"] * 2 + ["calido"] * 3 + ["frio"] * 2
caras = {k: [] for k in estados}; losa_techo = []
for n in range(1, NPISOS + 1):
    if n in detall: continue
    for b in range(NBAY):
        k = random.choice(pesos)
        x = X0 + (b + 0.5) * BAY
        caras[k].append(((x, YB - 0.1, zpiso(n) + PISO_H / 2), (BAY - 0.3, 0.1, PISO_H - 0.5)))
        # cielorraso y banda de luz del cuarto
        if k in ("calido", "frio"):
            caras[k].append(((x, YF + 2.0, zpiso(n) + PISO_H - 0.5), (BAY - 0.8, 0.5, 0.06)))
for k, l in caras.items():
    if l: quads_merge(l, estados[k], "cuartos_" + k)
quads_merge([((0, DIST + ROOM_D / 2, zpiso(n) + 0.18), (TW - 0.5, ROOM_D, 0.05)) for n in range(1, NPISOS + 1) if n not in detall], mat((0.10, 0.10, 0.11), 0.9), "pisos")
# vidrio de la fachada completa (una sola lámina)
caja((0, YF - 0.02, H / 2), (TW, 0.04, H), vidrio(), "vidrio_fachada")

# ---------- 3) pisos detallados (recorrido del objetivo) ----------
alfombra = tex_mat("alfombra", 1.5, (0.9, 0.85, 0.8)); madera = tex_mat("madera", 1.0); revoque = tex_mat("revoque", 2.0, (0.9, 0.9, 0.88))
luz_techo = mat((1.0, 0.95, 0.82), 0.5, emi=18.0); cuero = mat((0.08, 0.05, 0.04), 0.5); verde = mat((0.05, 0.25, 0.08), 0.9)
pant = mat((0.2, 0.5, 1.0), 0.3, emi=4.0); negro = mat((0.03, 0.03, 0.035), 0.5, metal=0.5); lamp = mat((1.0, 0.8, 0.5), 0.5, emi=60.0)
cal = {"tirador": [0, 0, TZ], "puntos": {}}

def piso_base(n, rest_x=(X0, X0 + TW), tinte=alfombra):
    z0 = zpiso(n); cx = (rest_x[0] + rest_x[1]) / 2; w = rest_x[1] - rest_x[0]
    caja((cx, DIST + ROOM_D / 2, z0 + 0.22), (w, ROOM_D, 0.08), tinte, f"piso{n}")
    caja((cx, DIST + ROOM_D / 2, z0 + PISO_H - 0.3), (w, ROOM_D, 0.1), revoque, f"techo{n}")
    caja((cx, YB - 0.05, z0 + PISO_H / 2), (w, 0.1, PISO_H - 0.4), revoque, f"fondo{n}")
    for lx in (rest_x[0], rest_x[1]):
        caja((lx, DIST + ROOM_D / 2, z0 + PISO_H / 2), (0.1, ROOM_D, PISO_H - 0.4), revoque, f"lado{n}")
    return z0 + 0.26

def escritorio(x, y, z, ang=0.0, w=2.2, d=1.0):
    caja((x, y, z + 0.74), (w, d, 0.06), madera, "escritorio"); caja((x - w / 2 + 0.1, y, z + 0.37), (0.06, d - 0.1, 0.74), negro); caja((x + w / 2 - 0.1, y, z + 0.37), (0.06, d - 0.1, 0.74), negro)
    caja((x, y + 0.2, z + 1.05), (0.6, 0.04, 0.38), pant, "pantalla"); caja((x, y - 0.9, z + 0.48), (0.55, 0.55, 0.08), cuero, "silla"); caja((x, y - 1.15, z + 0.85), (0.55, 0.08, 0.7), cuero)

def planta(x, y, z, h=1.5):
    caja((x, y, z + 0.25), (0.45, 0.45, 0.5), mat((0.55, 0.5, 0.45), 0.7), "maceta")
    for i in range(7):
        a = i * 0.9; bpy.ops.mesh.primitive_ico_sphere_add(radius=0.32, location=(x + math.cos(a) * 0.18, y + math.sin(a) * 0.18, z + 0.7 + i * (h - 0.7) / 7)); o = bpy.context.active_object; o.data.materials.append(verde)

def luces_techo(x0, x1, z, filas=(1.5, 4.5, 7.5)):
    xs = x0 + 1.3
    while xs < x1 - 0.8:
        for fy in filas:
            caja((xs, DIST + fy, z + PISO_H - 0.4), (1.2, 0.5, 0.04), luz_techo, "foco")
        xs += 2.6

# --- Piso 47: pasillo (bays 0..4), oficina del objetivo (5..8), sala de reuniones (9)
z47 = piso_base(PISO_OBJ)
luces_techo(X0, X0 + TW, zpiso(PISO_OBJ))
xo0 = X0 + 5 * BAY            # pared de la oficina del objetivo (vidrio interior)
caja((xo0, DIST + 4.5, z47 + 1.3), (0.06, 9.0, 2.6), vidrio((0.8, 0.9, 1.0), 0.15), "vidrio_oficina")
caja((xo0, DIST + 4.5, z47 + 2.6 + 0.2), (0.12, 9.0, 0.3), revoque)
# oficina: escritorio grande de madera, sofá, biblioteca, cuadros, lámpara, planta
ox = xo0 + 2 * BAY
escritorio(ox, DIST + 6.0, z47, w=3.0, d=1.3)
caja((ox + 4.0, DIST + 2.2, z47 + 0.4), (2.4, 0.9, 0.8), cuero, "sofa"); caja((ox + 4.0, DIST + 1.8, z47 + 0.85), (2.4, 0.2, 0.6), cuero)
caja((ox - 3.3, YB - 0.4, z47 + 1.1), (3.2, 0.4, 2.2), madera, "biblioteca")
for i in range(18): caja((ox - 3.3 + (i % 9) * 0.3 - 1.2, YB - 0.62, z47 + 0.5 + (i // 9) * 0.9), (0.12, 0.2, 0.55), mat((random.random() * 0.6, random.random() * 0.4, random.random() * 0.4), 0.8))
caja((ox + 0.5, YB - 0.1, z47 + 1.7), (1.8, 0.05, 1.0), mat((0.7, 0.55, 0.25), 0.4, emi=0.8), "cuadro")
caja((ox - 1.3, DIST + 6.0, z47 + 1.2), (0.12, 0.12, 0.55), lamp, "lampara")
planta(xo0 + 0.9, DIST + 1.2, z47); planta(X0 + TW - 0.9, DIST + 1.2, z47)
# pasillo: plantas, bancos, luces; zona de paso a 3 m del vidrio
for i in range(3): planta(X0 + 2 + i * 6.5, DIST + 1.0, z47)
caja((X0 + 8.5, DIST + 2.6, z47 + 0.25), (2.0, 0.5, 0.5), cuero, "banco")
escritorio(X0 + 4.0, DIST + 9.0, z47); escritorio(X0 + 12.0, DIST + 9.0, z47)
# sala de reuniones (bay 9): mesa y sillas
sx = X0 + 9 * BAY + BAY / 2 - 0.2
caja((sx, DIST + 6.0, z47 + 0.75), (2.2, 4.0, 0.06), madera, "mesa_reunion")
for i in range(3):
    caja((sx - 1.3, DIST + 4.7 + i * 1.3, z47 + 0.5), (0.5, 0.5, 0.08), cuero); caja((sx + 1.3, DIST + 4.7 + i * 1.3, z47 + 0.5), (0.5, 0.5, 0.08), cuero)
cal["puntos"] = {
    "pasillo_ini": [X0 + 1.0, DIST + 3.2, zpiso(PISO_OBJ) + 0.26], "pasillo_fin": [xo0 - 0.6, DIST + 3.2, zpiso(PISO_OBJ) + 0.26],
    "oficina_puerta": [xo0 + 0.5, DIST + 3.2, zpiso(PISO_OBJ) + 0.26], "escritorio": [ox, DIST + 5.0, zpiso(PISO_OBJ) + 0.26],
    "sofa": [ox + 4.0, DIST + 3.3, zpiso(PISO_OBJ) + 0.26], "sala_reunion": [sx, DIST + 4.5, zpiso(PISO_OBJ) + 0.26],
    "ventana_oficina": [ox, DIST + 1.2, zpiso(PISO_OBJ) + 0.26]}
# --- Piso 46: cafetería (bays 2..8)
z46 = piso_base(PISO_OBJ - 1); luces_techo(X0, X0 + TW, zpiso(PISO_OBJ - 1))
for i in range(4):
    for j in range(2):
        tx = X0 + 2.5 + i * 3.3 + (j * 1.2); ty = DIST + 3.0 + j * 3.2
        caja((tx, ty, z46 + 0.72), (0.9, 0.9, 0.05), madera, "mesa_cafe")
        caja((tx, ty, z46 + 0.35), (0.08, 0.08, 0.7), negro)
        for dx in (-0.7, 0.7): caja((tx + dx, ty, z46 + 0.45), (0.4, 0.4, 0.06), cuero)
caja((X0 + TW - 4.5, DIST + 8.0, z46 + 0.55), (7.0, 0.9, 1.1), madera, "barra"); caja((X0 + TW - 4.5, DIST + 8.0, z46 + 1.15), (7.0, 1.0, 0.05), negro)
planta(X0 + 1.0, DIST + 1.2, z46); planta(X0 + TW - 1.0, DIST + 1.2, z46)
cal["puntos"].update({"cafe_mesa": [X0 + 6.0, DIST + 3.8, zpiso(PISO_OBJ - 1) + 0.26], "cafe_barra": [X0 + TW - 4.5, DIST + 6.5, zpiso(PISO_OBJ - 1) + 0.26],
                      "cafe_ventana": [X0 + 14.0, DIST + 1.5, zpiso(PISO_OBJ - 1) + 0.26]})

# luces de área cálidas dentro de los pisos del recorrido (reflejos y volumen)
for n_ in (PISO_OBJ, PISO_OBJ - 1):
    for k_ in range(5):
        l = bpy.data.lights.new("int", "AREA"); l.shape = "RECTANGLE"; l.size = 6.0; l.size_y = 4.0; l.energy = 1800; l.color = (1.0, 0.82, 0.62) if k_ % 2 == 0 else (0.85, 0.92, 1.0)
        lo = bpy.data.objects.new("int", l); lo.location = (X0 + 3.4 + k_ * 7.0, DIST + 5.5, zpiso(n_) + PISO_H - 0.6); lo.rotation_euler = (math.pi, 0, 0); sc.collection.objects.link(lo)
# ---------- 4) azotea, helipuerto, helicóptero ----------
zr = H
caja((0, DIST + TD / 2, zr + 0.25), (TW + 0.4, TD + 0.4, 0.5), hormigon, "azotea")
caja((0, DIST + 15.0, zr + 0.52), (24.0, 24.0, 0.04), mat((0.05, 0.05, 0.055), 0.55), "helipad")
for r_, c_ in ((10.5, (1, 0.35, 0.1)), (0, None)):
    pass
bpy.ops.mesh.primitive_torus_add(location=(0, DIST + 15.0, zr + 0.56), major_radius=10.5, minor_radius=0.12); o = bpy.context.active_object; o.data.materials.append(mat((1, 0.75, 0.1), 0.5, emi=6.0))
caja((-2.2, DIST + 15.0, zr + 0.56), (0.5, 4.2, 0.02), mat((1, 0.95, 0.9), 0.5, emi=5.0)); caja((2.2, DIST + 15.0, zr + 0.56), (0.5, 4.2, 0.02), mat((1, 0.95, 0.9), 0.5, emi=5.0)); caja((0, DIST + 15.0, zr + 0.56), (4.4, 0.5, 0.02), mat((1, 0.95, 0.9), 0.5, emi=5.0))
# luces de borde de helipuerto y balizas rojas
for k in range(16):
    a = k / 16 * math.tau
    caja((math.cos(a) * 11.6, DIST + 15.0 + math.sin(a) * 11.6, zr + 0.6), (0.25, 0.25, 0.2), mat((0.2, 0.5, 1.0), 0.5, emi=30.0))
rojo = mat((1, 0.05, 0.03), 0.5, emi=40.0)
for p in ((X0, DIST, zr + 0.9), (X0 + TW, DIST, zr + 0.9), (X0, DIST + TD, zr + 0.9), (X0 + TW, DIST + TD, zr + 0.9)): caja(p, (0.4, 0.4, 0.4), rojo, "baliza")
# baranda
quads_merge([((0, DIST - 0.1, zr + 1.0), (TW + 0.4, 0.08, 1.0))], mat((0.15, 0.16, 0.18), 0.4, metal=0.8), "baranda")
# helicóptero (GLB ~507k tris) + rotores propios (el modelo no los trae)
bpy.ops.import_scene.gltf(filepath=os.path.join(AQUI, "modelos", "helicoptero.glb"))
hel = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
ESC = 13.0
hel.scale = (ESC, ESC, ESC); hel.rotation_euler = (0, 0, math.radians(-90 + 15)); hel.location = (0.0, DIST + 15.0, zr + 0.55)
bpy.context.view_layer.update()
cuch = mat((0.02, 0.02, 0.022), 0.6)
def en_heli(p):   # punto local (m) del modelo normalizado -> mundo
    return hel.matrix_world @ Vector(p)
mast = en_heli((-0.11, 0, 0.327))
for k in range(4):
    a = k * math.pi / 2 + 0.3
    bpy.ops.mesh.primitive_cube_add(size=1, location=mast); o = bpy.context.active_object; o.scale = (6.3, 0.22, 0.04); o.rotation_euler = (0, 0, a); 
    o.location = (mast.x + math.cos(a) * 3.15, mast.y + math.sin(a) * 3.15, mast.z + 0.25); o.data.materials.append(cuch)
bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=0.5, location=(mast.x, mast.y, mast.z + 0.2)); bpy.context.active_object.data.materials.append(cuch)
tail = en_heli((0.49, 0, 0.17))
bpy.ops.mesh.primitive_cube_add(size=1, location=tail); o = bpy.context.active_object; o.scale = (0.1, 0.1, 2.2); o.rotation_euler = (0, math.radians(0), 0); o.data.materials.append(cuch)
# reflector del helicóptero y luces de posición
caja(en_heli((-0.46, 0, 0.12)), (0.25, 0.25, 0.25), mat((1, 1, 0.9), 0.4, emi=60.0), "faro_heli")
cal["puntos"].update({"heli_piloto": [3.8, DIST + 11.0, zr + 0.6], "heli_baja": [0.0, DIST + 8.0, zr + 0.6], "azotea_puerta": [-9.0, DIST + 8.0, zr + 0.6]})
# caseta del acceso a la azotea (de donde sale Voss) y aires acondicionados
caja((-9.5, DIST + 6.0, zr + 2.2), (5.0, 4.0, 4.0), hormigon, "caseta"); caja((-9.5, DIST + 3.95, zr + 1.6), (1.2, 0.1, 2.4), mat((0.02, 0.02, 0.02), 0.5))
for k in range(3): caja((10.0 + k * 3.0, DIST + 4.0, zr + 1.0), (2.4, 2.4, 1.5), metal_o, "aire")
for pos, col, en in (((-14, DIST + 2, zr + 14), (1.0, 0.85, 0.65), 40000), ((14, DIST + 28, zr + 12), (0.6, 0.75, 1.0), 30000), ((0, DIST + 40, zr + 8), (1.0, 0.9, 0.8), 25000)):
    l = bpy.data.lights.new("foco_heli", "SPOT"); l.energy = en; l.color = col; l.spot_size = math.radians(70); l.spot_blend = 0.5; l.shadow_soft_size = 1.0
    lo = bpy.data.objects.new("foco_heli", l); lo.location = pos; sc.collection.objects.link(lo)
    d_ = (Vector((0, DIST + 15, zr + 2)) - Vector(pos)); lo.rotation_euler = d_.to_track_quat("-Z", "Y").to_euler()
# letrero HELIX
bpy.ops.object.text_add(location=(0, YF - 0.6, zpiso(NPISOS - 4))); t = bpy.context.active_object; t.data.body = "HELIX"; t.data.size = 3.6; t.data.align_x = "CENTER"; t.data.extrude = 0.15
t.rotation_euler = (math.radians(90), 0, 0); t.data.materials.append(mat((1, 0.95, 0.85), 0.4, emi=30.0))
caja((-7.2, YF - 0.6, zpiso(NPISOS - 4) + 1.2), (1.6, 0.2, 2.4), mat((1, 0.95, 0.85), 0.4, emi=22.0), "logo_H")

# ---------- 5) ciudad lejana (borrosa) ----------
def ventanas_mat(c1, c2):
    m = bpy.data.materials.new("ciudad"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission"); bg = nt.nodes.new("ShaderNodeBsdfDiffuse")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.30, 0.30, 0.256)
    fl = nt.nodes.new("ShaderNodeVectorMath"); fl.operation = "FLOOR"
    wn = nt.nodes.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"
    fr = nt.nodes.new("ShaderNodeVectorMath"); fr.operation = "FRACTION"; sp = nt.nodes.new("ShaderNodeSeparateXYZ")
    cr = nt.nodes.new("ShaderNodeMapRange"); cr.inputs["From Min"].default_value = 0.80; cr.inputs["From Max"].default_value = 0.82
    mk = nt.nodes.new("ShaderNodeMath"); mk.operation = "MULTIPLY"
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], fl.inputs[0]); nt.links.new(fl.outputs[0], wn.inputs["Vector"])
    nt.links.new(mp.outputs[0], fr.inputs[0]); nt.links.new(fr.outputs[0], sp.inputs[0])
    nt.links.new(wn.outputs["Value"], cr.inputs["Value"])
    # forma de ventana: franja horizontal en cada celda (z entre 0.2 y 0.75) y 80% del ancho
    zm = nt.nodes.new("ShaderNodeMapRange"); zm.inputs["From Min"].default_value = 0.18; zm.inputs["From Max"].default_value = 0.22
    nt.links.new(sp.outputs["Z"], zm.inputs["Value"])
    nt.links.new(cr.outputs[0], mk.inputs[0]); nt.links.new(zm.outputs[0], mk.inputs[1])
    em.inputs["Color"].default_value = (*c1, 1); mk2 = nt.nodes.new("ShaderNodeMath"); mk2.operation = "MULTIPLY"; mk2.inputs[1].default_value = 2.2; nt.links.new(mk.outputs[0], mk2.inputs[0]); nt.links.new(mk2.outputs[0], em.inputs["Strength"])
    ad = nt.nodes.new("ShaderNodeAddShader"); bg.inputs["Color"].default_value = (0.02, 0.025, 0.035, 1)
    nt.links.new(em.outputs[0], ad.inputs[0]); nt.links.new(bg.outputs[0], ad.inputs[1]); nt.links.new(ad.outputs[0], out.inputs["Surface"])
    return m
ciudades = [ventanas_mat((1.0, 0.7, 0.4), None), ventanas_mat((0.75, 0.88, 1.0), None)]
bld = []
for i in range(46):
    ang = random.uniform(-80, 80) ; r = random.uniform(300, 900)
    x = math.sin(math.radians(ang)) * r + random.uniform(-30, 30); y = DIST + 40 + abs(math.cos(math.radians(ang))) * r
    if abs(x) < 60 and y < DIST + 120: continue
    w = random.uniform(30, 70); d = random.uniform(30, 70); h = random.uniform(60, 260)
    o = caja((x, y, h / 2), (w, d, h), random.choice(ciudades), "ciudad")
# edificio del tirador (parapeto delante de la cámara) y vecinos cercanos
caja((-60, 40, 100), (40, 40, 200), random.choice(ciudades), "vecino_i"); caja((70, 60, 120), (40, 50, 240), random.choice(ciudades), "vecino_d")
caja((-22, DIST + 55, 85), (28, 30, 170), random.choice(ciudades), "torre_vecina_i"); caja((26, DIST + 70, 95), (26, 30, 190), random.choice(ciudades), "torre_vecina_d")

# ---------- 6) mundo, cámara, render ----------
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld"); bgn = nt.nodes.new("ShaderNodeBackground")
tcn = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); cr = nt.nodes.new("ShaderNodeMapRange")
cr.inputs["From Min"].default_value = -0.02; cr.inputs["From Max"].default_value = 0.55
ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = (0.16, 0.085, 0.10, 1); ramp.color_ramp.elements[1].color = (0.008, 0.012, 0.03, 1)
nt.links.new(tcn.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], cr.inputs["Value"]); nt.links.new(cr.outputs[0], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], bgn.inputs["Color"]); bgn.inputs["Strength"].default_value = 1.0; nt.links.new(bgn.outputs[0], out.inputs["Surface"])
# luna/fondo suave: luz tenue desde arriba para dar volumen a los edificios
sun = bpy.data.lights.new("luna", "SUN"); sun.energy = 0.12; sun.color = (0.6, 0.7, 1.0); so = bpy.data.objects.new("luna", sun); so.rotation_euler = (math.radians(60), 0, math.radians(30)); sc.collection.objects.link(so)

CAMS = {   # nombre: (hfov°, centro objetivo, ancho, alto)
    "ref": (46.0, (0, DIST, 190), 1600, 720), "torre": (22.0, (0, DIST, 130), 1280, 1280),
    "ventana": (9.0, (X0 + 5 * BAY, DIST, zpiso(PISO_OBJ) + 1.6), 1600, 900), "pasillo": (6.0, (X0 + 4 * BAY, DIST, zpiso(PISO_OBJ) + 1.6), 1600, 900),
    "cafe": (8.0, (0, DIST, zpiso(PISO_OBJ - 1) + 1.6), 1600, 900), "helipuerto": (13.0, (0, DIST + 12, H + 2), 1600, 900),
}
hf, tgt, cw, ch = CAMS[TRABAJO]
cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
co.location = (0, 0, TZ); d = Vector(tgt) - co.location
co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36.0; cam.lens = 18.0 / math.tan(math.radians(hf / 2)); cam.clip_end = 5000
sc.render.resolution_x = RW if len(A) > 3 else cw; sc.render.resolution_y = RH if len(A) > 3 else ch; sc.render.resolution_percentage = 100
sc.render.engine = "CYCLES"; sc.cycles.samples = MUESTRAS; sc.cycles.use_denoising = True; sc.cycles.device = "CPU"
sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 16; sc.cycles.glossy_bounces = 4
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"; sc.render.filepath = SALIDA
bpy.ops.render.render(write_still=True)
json.dump(cal, open(os.path.join(os.path.dirname(os.path.abspath(SALIDA)) or ".", "calibracion_helix.json"), "w"), indent=1)
print("LISTO", TRABAJO)
