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

ARMAZON = {"kate": "Armature", "aiden": "Armature2.001"}
def meshes_de(nombre):
    arm = bpy.data.objects.get(ARMAZON[nombre])
    return [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm and not o.name.startswith("Rotulo")]

# estado base: ocultar todo salvo el personaje
for o in bpy.data.objects:
    o.hide_render = True
for w in bpy.data.worlds:
    pass
sc.render.engine = "CYCLES"
sc.cycles.samples = int(os.environ.get("MUESTRAS","96"))
sc.cycles.use_denoising = True
sc.render.resolution_x = 900; sc.render.resolution_y = 1200
sc.render.film_transparent = False
w = bpy.data.worlds.new("gris"); w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.32, 0.33, 0.36, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 1.0
sc.world = w
sc.view_settings.view_transform = "Standard"
def activar(lc):
    lc.exclude = False
    for h in lc.children: activar(h)
activar(bpy.context.view_layer.layer_collection)
for col in bpy.data.collections:
    col.hide_render = False; col.hide_viewport = False
def _lc(lc):
    lc.hide_viewport = False
    for h in lc.children: _lc(h)
_lc(bpy.context.view_layer.layer_collection)
for c in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]:
    c.hide_render = True

sc.timeline_markers.clear()
cam_d = bpy.data.cameras.new("cv"); cam = bpy.data.objects.new("cv", cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam_d.lens = 85
cam_d.clip_end = 1000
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
    arm = bpy.data.objects[ARMAZON[nombre]]
    arm.hide_viewport = False; arm.hide_render = False; arm.hide_set(False)
    if arm.parent: arm.parent.hide_viewport = False; arm.parent.hide_render = False
    arm.animation_data_clear(); arm.data.pose_position = "REST"
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    ex = bpy.context.evaluated_depsgraph_get()
    from mathutils import Matrix
    zz = [max((m.evaluated_get(ex).matrix_world @ Vector(c)).z for c in m.bound_box) for m in ms]
    yy = [max((m.evaluated_get(ex).matrix_world @ Vector(c)).y for c in m.bound_box) for m in ms]
    if max(yy) > max(zz) * 1.5:      # modelo «Y arriba» y en centímetros: en reposo la malla manda
        T = Matrix.Rotation(math.radians(90), 4, "X") @ Matrix.Scale(0.01, 4)
        for m in ms:
            m.matrix_world = T @ m.matrix_world
        bpy.context.view_layer.update()
    print(nombre, "mallas:", [m.name for m in ms])
    if not ms:
        continue
    for m in ms:
        for md in m.modifiers: md.show_render = True; md.show_viewport = True
        m.hide_render = False
        m.hide_viewport = False
        m.hide_set(False)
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
        if vn == "completo_frente":
            from bpy_extras.object_utils import world_to_camera_view
            print("DEBUG cam", tuple(cam.matrix_world.translation), "centro en cam", tuple(world_to_camera_view(sc, cam, ctr)), "visibles", sum(1 for m in ms if m.visible_get()), len(ms), "render-hide", sum(1 for m in ms if m.hide_render), "camara escena", sc.camera.name, "res", sc.render.resolution_percentage)
    for m in ms: m.hide_render = True
print("HECHOS", len(hechos))
