"""BLACK VEIL · foto de estudio de cada fusil para el armero y el mercado (fondo transparente, listo para poner sobre la interfaz).
Geometría «alta» (prerender/fusiles/rifle_builder) + cómo se arma y de qué color es cada zona (armados.json, sale del juego con
tools/arte/exportar_fusiles.gd). Uso:
  blender -b -P foto_estudio.py -- <id> <carpeta de *_alta.glb y *_marco.json> <armados.json> <salida.png>
Entorno: RES="1600,560"  MUESTRAS=160"""
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from armado import armar

A = sys.argv[sys.argv.index("--") + 1:]
RID, GEO, ARM, SALIDA = A[0], A[1], json.load(open(A[2])), A[3]
RES = [int(x) for x in os.environ.get("RES", "1600,560").split(",")]
MUESTRAS = int(os.environ.get("MUESTRAS", "160"))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

puestos = armar(GEO, ARM, RID)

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
