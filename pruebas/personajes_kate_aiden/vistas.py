"""Renderiza vistas de Aiden y Kate desde el .blend publicado. Uso: python vistas.py <blend> <salida> [personaje]"""
import sys, os, math, json
import bpy
from mathutils import Vector

blend, out = sys.argv[1], sys.argv[2]
solo = sys.argv[3] if len(sys.argv) > 3 else None
os.makedirs(out, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
print("version blend", bpy.app.version_string, "escena", sc.name, "frames", sc.frame_start, sc.frame_end)
objs = list(bpy.data.objects)
info = [(o.name, o.type, o.parent.name if o.parent else None) for o in objs]
json.dump(info, open(os.path.join(out, "objetos.json"), "w"), indent=0)
for n, t, p in info:
    if any(k in n.lower() for k in ("aiden", "kate")) and t in ("ARMATURE", "MESH"):
        print("OBJ", n, t, p)

def dueno(o):
    while o:
        yield o
        o = o.parent

def del_personaje(o, nombre):
    return any(nombre in x.name.lower() for x in dueno(o))

def meshes_de(nombre):
    res = []
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        arm = next((m.object for m in o.modifiers if m.type == "ARMATURE" and m.object), None)
        if del_personaje(o, nombre) or (arm and del_personaje(arm, nombre)):
            res.append(o)
    return res

# estado base: ocultar todo salvo el personaje
for o in bpy.data.objects:
    o.hide_render = True
for w in bpy.data.worlds:
    pass
sc.render.engine = "CYCLES"
sc.cycles.samples = 96
sc.cycles.use_denoising = True
sc.render.resolution_x = 900; sc.render.resolution_y = 1200
sc.render.film_transparent = False
w = bpy.data.worlds.new("gris"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.33, 0.36, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
sc.world = w
sc.view_settings.view_transform = "Standard"
for c in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]:
    c.hide_render = True

cam_d = bpy.data.cameras.new("cv"); cam = bpy.data.objects.new("cv", cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam_d.lens = 85
luces = []
def luz(nombre, tipo, e, loc):
    d = bpy.data.lights.new(nombre, tipo); d.energy = e
    if tipo == "AREA": d.size = 3
    o = bpy.data.objects.new(nombre, d); sc.collection.objects.link(o); o.location = loc; luces.append(o); return o

def apuntar(o, objetivo):
    d = Vector(objetivo) - o.location
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

hechos = []
for nombre in ("aiden", "kate"):
    if solo and solo != nombre:
        continue
    ms = meshes_de(nombre)
    print(nombre, "mallas:", [m.name for m in ms])
    if not ms:
        continue
    for m in ms:
        m.hide_render = False
        m.hide_viewport = False
        for x in dueno(m):
            x.hide_render = False if x.type != "EMPTY" else x.hide_render
    # caja envolvente en mundo (con deformación del rig)
    dg = bpy.context.evaluated_depsgraph_get()
    mn = Vector((1e9,) * 3); mx = Vector((-1e9,) * 3)
    for m in ms:
        e = m.evaluated_get(dg)
        for c in e.bound_box:
            v = e.matrix_world @ Vector(c)
            mn = Vector(map(min, mn, v)); mx = Vector(map(max, mx, v))
    ctr = (mn + mx) / 2; alto = mx.z - mn.z
    print(nombre, "alto", round(alto, 2), "centro", [round(a, 2) for a in ctr])
    # cabeza ~ 93% de la altura
    cab = Vector((ctr.x, ctr.y, mn.z + alto * 0.93))
    pecho = Vector((ctr.x, ctr.y, mn.z + alto * 0.72))
    manos = Vector((ctr.x, ctr.y, mn.z + alto * 0.50))
    for l in luces: bpy.data.objects.remove(l)
    luces.clear()
    # vistas: (nombre, objetivo, distancia, azimut°, lente)
    vistas = [
        ("completo_frente", ctr, alto * 2.6, 0, 50), ("completo_3_4", ctr, alto * 2.6, 40, 50),
        ("completo_costado", ctr, alto * 2.6, 90, 50), ("completo_espalda", ctr, alto * 2.6, 180, 50),
        ("torso_frente", pecho, alto * 1.5, 0, 70), ("torso_espalda", pecho, alto * 1.5, 180, 70),
        ("manos_cintura", manos, alto * 1.0, 25, 70),
        ("cara_frente", cab, alto * 0.75, 0, 85), ("cara_3_4", cab, alto * 0.75, 35, 85),
        ("cara_perfil", cab, alto * 0.75, 90, 85), ("cabeza_nuca", cab, alto * 0.75, 180, 85),
    ]
    # frente = -Y por defecto en Blender; probar +Y si el personaje mira a otro lado lo decide el azimut base
    for (vn, objt, dist, az, lente) in vistas:
        cam_d.lens = lente
        a = math.radians(az)
        cam.location = objt + Vector((math.sin(a) * dist, -math.cos(a) * dist, 0.0))
        apuntar(cam, objt)
        for l in luces: bpy.data.objects.remove(l)
        luces.clear()
        luz("key", "AREA", 900, cam.location + Vector((1.2, -0.5, 1.0)))
        luz("fill", "AREA", 350, cam.location + Vector((-2.0, 0.0, 0.3)))
        luz("rim", "AREA", 500, objt + Vector((-math.sin(a) * 2.5, math.cos(a) * 2.5, 1.5)))
        for l in luces: apuntar(l, objt)
        bpy.context.view_layer.update()
        sc.render.filepath = os.path.join(out, f"{nombre}_{vn}.png")
        bpy.ops.render.render(write_still=True)
        hechos.append(sc.render.filepath)
    for m in ms: m.hide_render = True
print("HECHOS", len(hechos))
