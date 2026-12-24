"""BLACK VEIL · foto de estudio de cada fusil para el armero y el mercado (fondo transparente, listo para poner sobre la interfaz).
Geometría «alta» (prerender/fusiles/rifle_builder) + cómo se arma y de qué color es cada zona (armados.json, sale del juego con
tools/arte/exportar_fusiles.gd). Uso:
  blender -b -P foto_estudio.py -- <id> <carpeta de *_alta.glb y *_marco.json> <armados.json> <salida.png>
Entorno: RES="1600,560"  MUESTRAS=160"""
import bpy, sys, os, json, math
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
RID, GEO, ARM, SALIDA = A[0], A[1], json.load(open(A[2])), A[3]
RES = [int(x) for x in os.environ.get("RES", "1600,560").split(",")]
MUESTRAS = int(os.environ.get("MUESTRAS", "160"))
F = ARM["fusiles"][RID]
ZONA = {k: (v or "lente") for k, v in ARM["materiales"].items()}
ZONA["acero_tornillo"] = "tornillo"

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

def bl(p):                       # Godot → Blender
    return Vector((p[0], -p[2], p[1]))

# ------------------------------------------------------------------ armado
def cargar(nombre):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(GEO, nombre + "_alta.glb"))
    d = {}
    for o in set(bpy.data.objects) - antes:
        if o.type == "MESH":
            d.setdefault(o.name.split("__")[0], []).append(o)
        o.hide_render = True
    return d, bl(json.load(open(os.path.join(GEO, nombre + "_marco.json")))["empunadura"])

propio, emp = cargar(RID)
comun, _ = cargar("comun")
puestos = []
for p in F["piezas"]:
    fuente = comun if p["comun"] else propio
    if p["pieza"] not in fuente:
        print("AVISO falta", p["pieza"]); continue
    T = Matrix.Translation(bl(p["pos"]) - (emp if p["marco"] == "rifle" else Vector()))
    for o in fuente[p["pieza"]]:
        n = o.copy()
        n.hide_render = False
        n.parent = None
        n.matrix_world = T @ o.matrix_world
        sc.collection.objects.link(n)
        puestos.append(n)

# ------------------------------------------------------------------ materiales
def nodo(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        if k.startswith("in_"): n.inputs[k[3:].replace("_", " ")].default_value = v
        else: setattr(n, k, v)
    return n

def material(z):
    m = bpy.data.materials.new("foto_" + z)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    b = nodo(nt, "ShaderNodeBsdfPrincipled"); L(b.outputs[0], nodo(nt, "ShaderNodeOutputMaterial").inputs[0])
    if z == "lente":
        b.inputs["Base Color"].default_value = (0.012, 0.016, 0.024, 1); b.inputs["Roughness"].default_value = 0.03
        b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.0
        b.inputs["Coat Tint"].default_value = (0.35, 0.6, 0.95, 1); b.inputs["Specular IOR Level"].default_value = 1.0
        return m
    v = F["zonas"].get(z) or dict(F["zonas"]["acero"], color="#2c2d30", desgaste=0.6)
    tc = nodo(nt, "ShaderNodeTexCoord").outputs["Object"]
    def mat(op, a, b_, cl=False):
        n = nodo(nt, "ShaderNodeMath", operation=op, use_clamp=cl)
        for i, x in enumerate((a, b_)):
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L(x, n.inputs[i])
        return n.outputs[0]
    def rango(x, a, b_, c=0.0, d=1.0):
        n = nodo(nt, "ShaderNodeMapRange", in_From_Min=a, in_From_Max=b_, in_To_Min=c, in_To_Max=d); L(x, n.inputs["Value"]); return n.outputs[0]
    def ruido(esc, det=5.0, est=(1, 1, 1), rug=0.6):
        mp = nodo(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = est; L(tc, mp.inputs["Vector"])
        n = nodo(nt, "ShaderNodeTexNoise", in_Scale=esc, in_Detail=det, in_Roughness=rug); L(mp.outputs[0], n.inputs["Vector"]); return n.outputs["Fac"]
    def mez(f, a, b_):
        n = nodo(nt, "ShaderNodeMix", data_type="RGBA"); L(f, n.inputs[0])
        for i, x in ((6, a), (7, b_)):
            if isinstance(x, tuple): n.inputs[i].default_value = tuple(x) + (1.0,)
            else: L(x, n.inputs[i])
        return n.outputs[2]
    geo = nodo(nt, "ShaderNodeNewGeometry")
    bev = nodo(nt, "ShaderNodeBevel", samples=6, in_Radius=0.0014)
    dif = nodo(nt, "ShaderNodeVectorMath", operation="DISTANCE"); L(bev.outputs[0], dif.inputs[0]); L(geo.outputs["Normal"], dif.inputs[1])
    ao = nodo(nt, "ShaderNodeAmbientOcclusion", samples=6, only_local=False, in_Distance=0.012)
    canto = mat("MULTIPLY", rango(dif.outputs["Value"], 0.05, 0.22), rango(ruido(85.0, 8.0), 0.38, 0.58))
    rayas = mat("MULTIPLY", mat("MAXIMUM", rango(ruido(1.0, 2.0, (900, 26, 30)), 0.66, 0.70), rango(ruido(1.0, 2.0, (30, 60, 900)), 0.67, 0.71)), rango(ruido(18.0, 3.0), 0.46, 0.62))
    gasta = float(v.get("desgaste", 1.0))
    w = mat("MULTIPLY", mat("MAXIMUM", canto, mat("MULTIPLY", rayas, 0.5)), 0.95 * gasta, True)
    base = lin(v["color"]); des = lin(v.get("desgaste_color", "#9a9da2"))
    if z == "madera":
        veta = ruido(1.0, 6.0, (95, 5, 95), 0.7)
        c0 = mez(rango(veta, 0.35, 0.65), tuple(x * 0.45 for x in base), tuple(min(1, x * 1.35) for x in base))
    else:
        c0 = mez(rango(ruido(26.0, 4.0), 0.3, 0.7), tuple(x * 0.82 for x in base), tuple(x * 1.18 for x in base))
    c1 = mez(mat("MULTIPLY", rango(ao.outputs["AO"], 0.8, 0.3), 0.30 * float(v.get("polvo", 0.5))), c0, (0.10, 0.09, 0.078))
    L(mez(w, c1, des), b.inputs["Base Color"])
    rg, mt = v.get("rug", [0.5, 0.3]), v.get("met", [0.2, 1.0])
    r0 = rango(ruido(34.0, 4.0), 0.3, 0.7, max(0.05, rg[0] - 0.07), min(1.0, rg[0] + 0.07))
    L(mat("ADD", mat("MULTIPLY", r0, mat("SUBTRACT", 1.0, w)), mat("MULTIPLY", w, rg[1])), b.inputs["Roughness"])
    L(rango(w, 0.0, 1.0, mt[0], mt[1]), b.inputs["Metallic"])
    if v.get("capa"):
        b.inputs["Coat Weight"].default_value = float(v["capa"]); b.inputs["Coat Roughness"].default_value = 0.15
    fz, esc = {"poli": (0.30, 1100.0), "culata": (0.30, 1000.0), "goma": (0.35, 800.0), "madera": (0.10, 500.0)}.get(z, (0.07, 2200.0))
    if z in ("acero", "pulido"):
        alto = ruido(1.0, 3.0, (1500, 30, 1500))
    elif z in ("poli", "culata", "goma"):
        vo = nodo(nt, "ShaderNodeTexVoronoi", in_Scale=esc); L(tc, vo.inputs["Vector"]); alto = vo.outputs["Distance"]
    else:
        alto = ruido(esc, 2.0)
    fino = nodo(nt, "ShaderNodeBevel", samples=6, in_Radius=0.0006)
    bu = nodo(nt, "ShaderNodeBump", in_Strength=fz, in_Distance=0.0003)
    L(mat("SUBTRACT", alto, mat("MULTIPLY", w, 0.8)), bu.inputs["Height"]); L(fino.outputs[0], bu.inputs["Normal"]); L(bu.outputs[0], b.inputs["Normal"])
    return m

mats = {}
for o in puestos:
    if o.data.name in mats: continue
    mats[o.data.name] = 1
    for i, s in enumerate(o.material_slots):
        n = (s.material.name if s.material else "").split(".")[0]
        z = ZONA.get(n, "anod")
        if ("z", z) not in mats: mats[("z", z)] = material(z)
        o.data.materials[i] = mats[("z", z)]

# ------------------------------------------------------------------ cámara: el lado del cerrojo, un poco de adelante y de arriba
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
pts = []
for o in puestos:
    me = o.data
    paso = max(1, len(me.vertices) // 1500)
    pts += [o.matrix_world @ me.vertices[i].co for i in range(0, len(me.vertices), paso)]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
c = (lo + hi) * 0.5
az, el = math.radians(16.0), math.radians(7.0)
d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
cam = bpy.data.cameras.new("c"); cam.sensor_width = 36.0; cam.lens = 110.0
co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
rot = (-d).to_track_quat("-Z", "Y").to_matrix()
asp = RES[1] / RES[0]
mira, dist = c.copy(), 4.0
for _ in range(12):                      # encuadre exacto: se centra y se aleja hasta que entra con margen
    pos = mira + d * dist
    loc = [rot.transposed() @ (p - pos) for p in pts]
    u = [q.x / -q.z for q in loc]; vv = [q.y / -q.z for q in loc]
    cu, cv = (min(u) + max(u)) / 2, (min(vv) + max(vv)) / 2
    mira += rot @ Vector((cu * dist, cv * dist, 0))
    need = max((max(u) - min(u)) / 0.94, (max(vv) - min(vv)) / (0.92 * asp))
    dist *= need / (cam.sensor_width / cam.lens)
co.matrix_world = Matrix.Translation(mira + d * dist) @ rot.to_4x4()
print("MEDIDAS %s largo %.2f m, cámara a %.2f m" % (RID, hi.y - lo.y, dist))

# ------------------------------------------------------------------ luz de estudio: cajas largas que dibujan las aristas del metal oscuro
K = (hi.y - lo.y) / 1.2                 # todo a escala del fusil
def caja(pos, mira_, w, h, e, col=(1, 1, 1)):
    l = bpy.data.lights.new("l", "AREA"); l.shape = "RECTANGLE"; l.size = w * K; l.size_y = h * K; l.energy = e * K * K; l.color = col
    o = bpy.data.objects.new("l", l); sc.collection.objects.link(o)
    p = c + Vector(pos) * K
    z = (p - (c + Vector(mira_) * K)).normalized(); x = Vector((0, 1, 0)); y = z.cross(x).normalized(); x = y.cross(z)
    o.matrix_world = Matrix.Translation(p) @ Matrix((x, y, z)).transposed().to_4x4()
caja((0.35, 0.1, 1.3), (0, 0, 0), 2.6, 0.30, 95, (1.0, 0.97, 0.93))          # tira de arriba: el filo del cañón y del cajón
caja((1.7, -0.5, 0.55), (0, 0, 0), 1.4, 0.9, 40, (1.0, 0.94, 0.86))           # principal, cálida
caja((1.5, 1.1, -0.35), (0, 0.1, 0), 1.0, 0.5, 22, (0.72, 0.86, 1.0))          # relleno frío de abajo
caja((-0.9, 0.2, 0.75), (0, 0, 0.03), 2.6, 0.30, 170, (0.70, 0.86, 1.0))       # contraluz frío
w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w
nt = w.node_tree
bg = nt.nodes["Background"]; g = nt.nodes.new("ShaderNodeTexGradient"); mp = nt.nodes.new("ShaderNodeMapping"); t = nt.nodes.new("ShaderNodeTexCoord")
mp.inputs["Rotation"].default_value = (0, math.radians(90), 0); r = nt.nodes.new("ShaderNodeValToRGB")
r.color_ramp.elements[0].color = (0.016, 0.018, 0.022, 1); r.color_ramp.elements[1].color = (0.16, 0.175, 0.20, 1)
nt.links.new(t.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], g.inputs[0]); nt.links.new(g.outputs[0], r.inputs[0]); nt.links.new(r.outputs[0], bg.inputs[0])

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = MUESTRAS; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.015
sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.max_bounces = 6
sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(os.environ.get("EXPO", "0.0"))
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.color_depth = "8"
sc.render.filepath = os.path.abspath(SALIDA)
bpy.ops.render.render(write_still=True)
print("FOTO", RID)
