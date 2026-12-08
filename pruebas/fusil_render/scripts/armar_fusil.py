"""Arma y renderiza el fusil de la vista «a ojo» de BLACK VEIL con Blender (Cycles CPU, fondo transparente).
Uso: blender -b -P armar_fusil.py -- <fusil.glb> <camara.json> <salida.png> [muestras] [--solo-armar]
El GLB ya trae el arma en el espacio de la cámara de Godot (cámara en el origen mirando a -Z)."""
import bpy, json, sys, math, os
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
glb, cam_json, salida = a[0], a[1], a[2]
muestras = int(a[3]) if len(a) > 3 and a[3].isdigit() else 256
solo_armar = "--solo-armar" in a
cj = json.load(open(cam_json))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=glb)

# cámara: en el origen, mirando a -Z de Godot. glTF es Y-arriba y el importador de Blender rota a Z-arriba (Godot -Z => Blender +Y).
cam = bpy.data.cameras.new("Cam")
cam.sensor_fit = "VERTICAL"
cam.angle_y = math.radians(float(cj["fov_vertical"]))
cam.clip_start = 0.01
cam.clip_end = 50
co = bpy.data.objects.new("Cam", cam)
sc.collection.objects.link(co)
co.location = (0, 0, 0)
co.rotation_euler = (math.radians(90), 0, 0)      # mira a +Y de Blender (= -Z de Godot), con Z arriba
sc.camera = co
sc.render.resolution_x = int(cj["ancho"])
sc.render.resolution_y = int(cj["alto"])
sc.render.resolution_percentage = 100

# luz: la de la partida es un relleno frío y suave sobre el arma (OmniLight 1.1, 0,7/0,76/0,88) más el ambiente levantado del prerender.
w = bpy.data.worlds.new("W")
sc.world = w
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.55, 0.6, 0.72, 1.0)
bg.inputs["Strength"].default_value = 0.18
def area(nombre, loc, energia, tam, color):
    l = bpy.data.lights.new(nombre, "AREA")
    l.energy = energia
    l.size = tam
    l.color = color
    o = bpy.data.objects.new(nombre, l)
    sc.collection.objects.link(o)
    o.location = loc
    d = Vector((0.0, 0.25, -0.35)) - Vector(loc)        # apunta al arma
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o
area("Llave", (0.45, -0.35, 0.45), 14.0, 0.8, (0.80, 0.86, 1.0))
area("Relleno", (-0.5, -0.2, 0.0), 6.0, 1.0, (0.7, 0.76, 0.88))
area("Contra", (0.1, 0.8, 0.5), 9.0, 0.7, (1.0, 0.95, 0.9))

sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = muestras
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 8
sc.render.film_transparent = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.render.image_settings.color_depth = "8"
sc.view_settings.view_transform = "Filmic" if "Filmic" in [t.identifier for t in bpy.types.ColorManagedViewSettings.bl_rna.properties["view_transform"].enum_items] else "Standard"
sc.render.filepath = salida

print("OBJETOS:", [o.name for o in bpy.data.objects][:12], "MATERIALES:", len(bpy.data.materials), "IMAGENES:", len(bpy.data.images))
if solo_armar:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(salida)[0] + ".blend")
else:
    bpy.ops.render.render(write_still=True)
    print("RENDER LISTO:", salida)
