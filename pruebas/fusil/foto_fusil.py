"""BLACK VEIL · fusil del jugador (Ruger Precision Rifle de serie con mira larga y bípode) con MATERIALES DE DETALLE COMPLETO
(pedido del dueño 21/12/2026: «agregar más detalles a la textura del rifle y renderizar con full realismo; si se ve muy bien
bajamos los polígonos»). Es la referencia de alta calidad: lo que se vea acá es lo que después se hornea en texturas para el
modelo liviano del juego.
Geometría: la MISMA del juego (tools/rifle_builder de Operación Nexus, copiado en rifle_builder/). Materiales: los planos del juego
se reemplazan por materiales con detalle (anodizado con micro rayas y desgaste en los cantos que deja ver el aluminio, polvo en los
huecos, acero nitrurado cepillado, polímero con textura punteada, goma, lentes con tratamiento) + grabados láser (texto en el cajón
y en el cañón). Luz de estudio: HDRI de Poly Haven (CC0) + 3 luces de área.
Uso: blender -b -P foto_fusil.py -- <vista> <franja> <n_franjas> <salida_dir> <hdri.hdr>
<vista>: derecha | izquierda | tres_cuartos | cajon | mira | boca. Salida <vista>_f<k>.png (juntar.py las une)."""
import bpy, sys, os, math
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
VISTA, FRANJA, NF, OUT, HDRI = A[0], int(A[1]), int(A[2]), A[3], A[4]
MUESTRAS = int(os.environ.get("MUESTRAS", "256"))
RES = [int(x) for x in os.environ.get("RES", "1600,900").split(",")]
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "rifle_builder"))
import lib, rpr, render

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
parts, mark = rpr.build_all()
D = {"base": "rpr_base", "grip": "rpr_grip_std", "stock": "rpr_stock_msr", "barrel": "rpr_barrel_24", "muzzle": "rpr_muzzle_brake",
     "mag": "rpr_mag_10", "optic": "rpr_scope_long", "bipod": "rpr_bipod"}
fusil = render.config(parts, mark, "fusil", D)
# las piezas sueltas del catálogo (las que no van armadas) no se renderizan
for c in list(sc.collection.children):
    if c.name != "fusil":
        sc.collection.children.unlink(c)
for c in bpy.data.collections:
    if c.name != "fusil":
        for o in list(c.objects):
            o.hide_render = True

# ------------------------------------------------------------------ materiales de detalle
def nodos(m):
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs[0])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    return nt, b, tc.outputs["Object"]

def N(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        setattr(n, k, v)
    return n

def ruido(nt, pos, escala, detalle=6.0, estirar=(1, 1, 1), rug=0.55):
    mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = estirar
    nt.links.new(pos, mp.inputs["Vector"])
    n = N(nt, "ShaderNodeTexNoise"); n.inputs["Scale"].default_value = escala; n.inputs["Detail"].default_value = detalle
    n.inputs["Roughness"].default_value = rug
    nt.links.new(mp.outputs[0], n.inputs["Vector"])
    return n.outputs["Fac"]

def rampa(nt, x, a, b, ca=0.0, cb=1.0):
    r = N(nt, "ShaderNodeMapRange"); r.inputs["From Min"].default_value = a; r.inputs["From Max"].default_value = b
    r.inputs["To Min"].default_value = ca; r.inputs["To Max"].default_value = cb; r.clamp = True
    nt.links.new(x, r.inputs["Value"])
    return r.outputs[0]

def op(nt, oper, a, b):
    m = N(nt, "ShaderNodeMath"); m.operation = oper
    for i, v in enumerate((a, b)):
        if isinstance(v, (int, float)): m.inputs[i].default_value = v
        else: nt.links.new(v, m.inputs[i])
    return m.outputs[0]

def mezcla(nt, f, a, b):
    m = N(nt, "ShaderNodeMix"); m.data_type = "RGBA"
    if isinstance(f, (int, float)): m.inputs[0].default_value = f
    else: nt.links.new(f, m.inputs[0])
    for i, v in ((6, a), (7, b)):
        if isinstance(v, tuple): m.inputs[i].default_value = v + (1.0,) if len(v) == 3 else v
        else: nt.links.new(v, m.inputs[i])
    return m.outputs[2]

def mezcla_f(nt, f, a, b):
    m = N(nt, "ShaderNodeMix"); m.data_type = "FLOAT"
    nt.links.new(f, m.inputs[0])
    for i, v in ((2, a), (3, b)):
        if isinstance(v, (int, float)): m.inputs[i].default_value = v
        else: nt.links.new(v, m.inputs[i])
    return m.outputs[0]

def cantos(nt, r=0.0012):
    """Máscara de cantos vivos (desgaste): donde la normal redondeada (Bevel) se aparta de la normal real de la cara.
    (La oclusión «de adentro» no sirve: en piezas finas da canto en toda la superficie y el anodizado salía plateado.)"""
    bv = N(nt, "ShaderNodeBevel"); bv.samples = 8; bv.inputs["Radius"].default_value = r
    g = N(nt, "ShaderNodeNewGeometry")
    d = N(nt, "ShaderNodeVectorMath"); d.operation = "DOT_PRODUCT"
    nt.links.new(bv.outputs[0], d.inputs[0]); nt.links.new(g.outputs["Normal"], d.inputs[1])
    return rampa(nt, d.outputs["Value"], 0.985, 0.9)

def huecos(nt, dist=0.006):
    ao = N(nt, "ShaderNodeAmbientOcclusion"); ao.samples = 8; ao.inputs["Distance"].default_value = dist
    return rampa(nt, ao.outputs["AO"], 0.85, 0.35)

def rayas(nt, pos, escala=900.0):
    """Micro rayas finas en varias direcciones (uso y limpieza)."""
    acc = None
    for k, est in enumerate([(1, 60, 1), (60, 1, 1), (1, 1, 60), (30, 30, 1)]):
        f = ruido(nt, pos, escala * (0.6 + 0.3 * k), 2.0, est, 0.5)
        r = rampa(nt, f, 0.62, 0.66)
        acc = r if acc is None else op(nt, "MAXIMUM", acc, r)
    zona = rampa(nt, ruido(nt, pos, 14.0, 3.0), 0.45, 0.6)
    return op(nt, "MULTIPLY", acc, zona)

def bump(nt, b, alto, fuerza, dist=0.0004, normal=None):
    bu = N(nt, "ShaderNodeBump"); bu.inputs["Strength"].default_value = fuerza; bu.inputs["Distance"].default_value = dist
    nt.links.new(alto, bu.inputs["Height"])
    if normal is not None: nt.links.new(normal, bu.inputs["Normal"])
    nt.links.new(bu.outputs[0], b.inputs["Normal"])
    return bu.outputs[0]

def bisel(nt, b, r=0.0006):
    bv = N(nt, "ShaderNodeBevel"); bv.samples = 6; bv.inputs["Radius"].default_value = r
    return bv.outputs[0]

def anodizado(m, base=(0.022, 0.022, 0.024), desgaste=0.8):
    nt, b, pos = nodos(m)
    cn = op(nt, "MULTIPLY", cantos(nt), rampa(nt, ruido(nt, pos, 70.0, 8.0), 0.42, 0.62))
    cn = op(nt, "MULTIPLY", cn, desgaste)
    hu = huecos(nt)
    ry = rayas(nt, pos)
    col = mezcla(nt, op(nt, "MULTIPLY", hu, 0.55), base, (0.11, 0.105, 0.1))          # polvo gris en los huecos
    col = mezcla(nt, op(nt, "MULTIPLY", ry, 0.35), col, (0.09, 0.09, 0.095))
    col = mezcla(nt, cn, col, (0.62, 0.62, 0.64))                                       # aluminio al aire en los cantos
    nt.links.new(col, b.inputs["Base Color"])
    rg = mezcla_f(nt, rampa(nt, ruido(nt, pos, 30.0, 4.0), 0.3, 0.7), 0.36, 0.5)
    rg = mezcla_f(nt, hu, rg, 0.85)
    rg = mezcla_f(nt, ry, rg, 0.25)
    rg = mezcla_f(nt, cn, rg, 0.28)
    nt.links.new(rg, b.inputs["Roughness"])
    nt.links.new(cn, b.inputs["Metallic"])
    b.inputs["Coat Weight"].default_value = 0.2; b.inputs["Coat Roughness"].default_value = 0.35
    grano = ruido(nt, pos, 2200.0, 2.0)
    bump(nt, b, op(nt, "ADD", op(nt, "MULTIPLY", grano, 0.4), op(nt, "MULTIPLY", ry, -0.6)), 0.08, normal=bisel(nt, b))

def acero(m, base=(0.03, 0.03, 0.032), pulido=False):
    nt, b, pos = nodos(m)
    cep = ruido(nt, pos, 600.0, 3.0, (1, 1, 80) if False else (40, 1, 40))           # cepillado a lo largo del cañón (eje Y)
    cn = op(nt, "MULTIPLY", cantos(nt), 0.6)
    col = mezcla(nt, op(nt, "MULTIPLY", huecos(nt), 0.4), base, (0.09, 0.08, 0.07))
    col = mezcla(nt, cn, col, (0.5, 0.5, 0.52))
    if pulido:
        col = mezcla(nt, 0.0, (0.6, 0.6, 0.62), (0.6, 0.6, 0.62))
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Metallic"].default_value = 1.0
    nt.links.new(mezcla_f(nt, cep, 0.16 if pulido else 0.26, 0.24 if pulido else 0.4), b.inputs["Roughness"])
    b.inputs["Anisotropic"].default_value = 0.4
    bump(nt, b, cep, 0.05, normal=bisel(nt, b))

def polimero(m, base=(0.028, 0.028, 0.03)):
    nt, b, pos = nodos(m)
    vo = N(nt, "ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 1800.0; nt.links.new(pos, vo.inputs["Vector"])
    hu = huecos(nt)
    col = mezcla(nt, op(nt, "MULTIPLY", hu, 0.5), base, (0.1, 0.095, 0.09))
    col = mezcla(nt, op(nt, "MULTIPLY", cantos(nt), 0.5), col, (0.07, 0.07, 0.075))      # el polímero se lustra en los cantos
    nt.links.new(col, b.inputs["Base Color"])
    nt.links.new(mezcla_f(nt, rampa(nt, ruido(nt, pos, 40.0), 0.3, 0.7), 0.55, 0.72), b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = 0.3
    bump(nt, b, vo.outputs["Distance"], 0.25, normal=bisel(nt, b))

def goma(m):
    nt, b, pos = nodos(m)
    nt.links.new(mezcla(nt, op(nt, "MULTIPLY", huecos(nt), 0.5), (0.014, 0.014, 0.014), (0.07, 0.065, 0.06)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.88
    bump(nt, b, ruido(nt, pos, 1500.0, 4.0), 0.3)

def lente(m, tinte=(0.08, 0.35, 0.22)):
    nt, b, pos = nodos(m)
    b.inputs["Base Color"].default_value = (0.02, 0.025, 0.03, 1); b.inputs["Roughness"].default_value = 0.02
    b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.0
    b.inputs["Coat Tint"].default_value = tinte + (1,)
    b.inputs["Thin Film Thickness"].default_value = 420.0 if "Thin Film Thickness" in b.inputs else 0
    b.inputs["Specular IOR Level"].default_value = 1.0

def pintura(m, color, rug=0.5, metal=0.0):
    nt, b, pos = nodos(m)
    cn = cantos(nt)
    nt.links.new(mezcla(nt, op(nt, "MULTIPLY", cn, 0.5), color, tuple(c * 0.6 + 0.2 for c in color)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rug; b.inputs["Metallic"].default_value = metal
    bump(nt, b, ruido(nt, pos, 900.0, 3.0), 0.04, normal=bisel(nt, b))

for m in bpy.data.materials:
    n = m.name
    if n.startswith("anodizado"): anodizado(m)
    elif n.startswith("acero_nitrurado"): acero(m)
    elif n.startswith("acero_pulido"): acero(m, pulido=True)
    elif n.startswith("polimero"): polimero(m)
    elif n.startswith("goma"): goma(m)
    elif n.startswith("cerakote"): pintura(m, (0.3, 0.23, 0.15), 0.6)
    elif n.startswith("laton"): pintura(m, (0.78, 0.55, 0.22), 0.25, 1.0)
    elif n.startswith("cobre"): pintura(m, (0.75, 0.38, 0.2), 0.25, 1.0)
    elif n.startswith("lente"): lente(m)
    elif n.startswith("acento"): pintura(m, (0.55, 0.04, 0.03), 0.4, 0.3)
    elif n.startswith("marcas"): pintura(m, (0.8, 0.8, 0.78), 0.5)

# ------------------------------------------------------------------ grabados láser (texto apoyado en la superficie real por rayo)
m_grab = bpy.data.materials.new("grabado"); m_grab.use_nodes = True
bg_ = m_grab.node_tree.nodes["Principled BSDF"]; bg_.inputs["Base Color"].default_value = (0.42, 0.42, 0.43, 1)
bg_.inputs["Roughness"].default_value = 0.55; bg_.inputs["Metallic"].default_value = 0.6
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
def grabado(texto, y, z, lado, alto):
    """Texto a lo largo del fusil (eje Y) apoyado en el costado `lado` (+1 derecho, −1 izquierdo) a la altura z."""
    ok, p, n, *_ = sc.ray_cast(dg, Vector((lado * 0.5, y, z)), Vector((-lado, 0, 0)))
    if not ok:
        print("sin superficie para", texto); return
    cu = bpy.data.curves.new("grab", "FONT"); cu.body = texto; cu.size = alto; cu.align_x = "CENTER"; cu.align_y = "CENTER"
    cu.extrude = 0.00004
    o = bpy.data.objects.new("grab_" + texto[:8], cu); fusil.objects.link(o); cu.materials.append(m_grab)
    # la letra mira hacia afuera (normal) y se lee a lo largo del cañón
    eje_y = Vector((0, 1, 0)) * (-lado)
    z_ = n.normalized()
    x_ = eje_y - z_ * eje_y.dot(z_); x_.normalize()
    y_ = z_.cross(x_)
    o.matrix_world = Matrix.Translation(p + n * 0.00012) @ Matrix((x_, y_, z_)).transposed().to_4x4()
grabado("PRECISION RIFLE", 0.11, -0.012, -1, 0.0055)
grabado("6.5 CREEDMOOR", 0.17, -0.016, 1, 0.0042)
grabado("SN 0427-1801", 0.05, -0.022, 1, 0.0032)
grabado("BLACK VEIL", 0.5, 0.0, -1, 0.006)

# ------------------------------------------------------------------ estudio
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
o_ = nt.nodes.new("ShaderNodeOutputWorld"); bgn = nt.nodes.new("ShaderNodeBackground")
env = nt.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(HDRI)
nt.links.new(env.outputs[0], bgn.inputs[0]); nt.links.new(bgn.outputs[0], o_.inputs[0]); bgn.inputs[1].default_value = 0.22
bb_min = Vector((9, 9, 9)); bb_max = Vector((-9, -9, -9))
for o in fusil.all_objects:
    if o.type != "MESH": continue
    for c in o.bound_box:
        v = o.matrix_world @ Vector(c)
        bb_min = Vector(map(min, bb_min, v)); bb_max = Vector(map(max, bb_max, v))
cen = (bb_min + bb_max) * 0.5; L = (bb_max - bb_min).y
print("fusil", bb_min, bb_max)
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, cen.y, bb_min.z - 0.002))
piso = bpy.context.object; pm = bpy.data.materials.new("piso"); pm.use_nodes = True
pb = pm.node_tree.nodes["Principled BSDF"]; pb.inputs["Base Color"].default_value = (0.018, 0.019, 0.021, 1); pb.inputs["Roughness"].default_value = 0.4
piso.data.materials.append(pm)
def area(nombre, loc, mira, tam, pot, col=(1, 1, 1)):
    l = bpy.data.lights.new(nombre, "AREA"); l.size = tam; l.energy = pot; l.color = col
    o = bpy.data.objects.new(nombre, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(mira) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
area("clave", (1.2, cen.y - 0.6, 1.3), cen, 1.6, 260, (1.0, 0.96, 0.9))
area("relleno", (-1.4, cen.y + 0.4, 0.6), cen, 2.0, 90, (0.85, 0.9, 1.0))
area("contra", (0.2, cen.y + 1.6, 0.9), cen, 0.8, 160, (1.0, 0.95, 0.9))
area("filo", (0.0, cen.y, 1.4), cen, 0.3, 45)

# ------------------------------------------------------------------ cámaras
mz = Vector(parts["rpr_barrel_24"]["info"]["muzzle"])
rail = mark["Rail"]
VISTAS = {   # posición, a dónde mira, lente
    "derecha": (Vector((L * 1.75, cen.y, cen.z + 0.02)), cen, 50),
    "izquierda": (Vector((-L * 1.75, cen.y, cen.z + 0.02)), cen, 50),
    "tres_cuartos": (cen + Vector((0.75, 0.95, 0.32)), cen + Vector((0, 0.05, -0.02)), 42),
    "cajon": (mark["Ejection"] + Vector((0.3, -0.05, 0.1)), mark["Ejection"] + Vector((0, 0.0, -0.01)), 70),
    "mira": (rail + Vector((0.42, -0.3, 0.24)), rail + Vector((0, 0.1, 0.06)), 50),
    "boca": (mz + Vector((0.3, 0.25, 0.08)), mz + Vector((0, -0.12, -0.03)), 60),
}
loc, mira, lens = VISTAS[VISTA]
cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
co.location = loc; co.rotation_euler = (Vector(mira) - loc).to_track_quat("-Z", "Y").to_euler()
cam.lens = lens; cam.clip_start = 0.01
cam.dof.use_dof = VISTA in ("cajon", "mira", "boca"); cam.dof.focus_distance = (Vector(mira) - loc).length; cam.dof.aperture_fstop = 5.6

# ------------------------------------------------------------------ render
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02; cy.use_denoising = True
try: cy.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
cy.max_bounces = 8; cy.glossy_bounces = 6; cy.seed = 11
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
sc.view_settings.exposure = 0.0
sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"
sc.render.use_border = True; sc.render.use_crop_to_border = True
sc.render.border_min_x, sc.render.border_max_x = 0.0, 1.0
sc.render.border_min_y = 1.0 - (FRANJA + 1) / NF; sc.render.border_max_y = 1.0 - FRANJA / NF
sc.render.filepath = os.path.join(OUT, f"{VISTA}_f{FRANJA}.png")
if os.environ.get("WB_OUT"):
    exec(open(os.environ["WB_PY"]).read()); sys.exit(0)
if os.environ.get("SOLO_ARMAR"):
    print("ARMADO", len(list(fusil.all_objects)), "objetos", "L", L); sys.exit(0)
bpy.ops.render.render(write_still=True)
print("LISTO", VISTA, FRANJA)
