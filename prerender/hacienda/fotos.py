"""Fotos de la hacienda. blender -b hacienda.blend -P fotos.py -- hacienda.json <trabajo> salida [muestras]
trabajo:
  "general"        todo el mapa, cámara inclinada (INCLINACION grados desde el horizonte, al sur mirando al norte)
  "col,fila"       un cuadrante de CUAD_X × CUAD_Z m con la misma cámara inclinada (fotos de revisión)
  "orto:k"         franja k (de ORTO_N) de la vista CENITAL ortográfica a ORTO_PPM px/m: el fondo prerenderizado que carga el juego
  "luz"            la «RED DE LUZ» para el juego: una lámina blanca a 1,0 m de altura que sólo ve la cámara (no tapa luz ni hace sombra),
                   iluminada por todo lo demás, vista desde arriba a LUZ_PPM px/m. Godot la usa para aclarar u oscurecer a los personajes y
                   a las puertas según dónde estén (sin luces del motor). Misma gestión de color que las fotos: blanco lámina = blanco en la imagen.
La exposición la fija el estilo (escena.py guarda sc["exposicion"])."""
import sys, os, json, math
import bpy, bmesh
a = sys.argv[sys.argv.index("--") + 1:]
S = json.load(open(a[0])); modo = a[1]; out = a[2]
samples = int(a[3]) if len(a) > 3 else 128
CX = float(os.environ.get("CUAD_X", "12")); CZ = float(os.environ.get("CUAD_Z", "10"))
EL = math.radians(float(os.environ.get("INCLINACION", "60")))
RX = int(os.environ.get("RES_X", "1600")); RY = int(os.environ.get("RES_Y", "900"))
rx, rz, rw, rd = S["rect"]
sc = bpy.context.scene
cam = bpy.data.cameras.new("cam"); cam.lens = 30; cam.sensor_width = 36; cam.sensor_fit = "HORIZONTAL"; cam.clip_start = 0.5; cam.clip_end = 400
co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
fov = 2 * math.atan(18 / 30)

def sin_niebla():
    nb = sc.objects.get("niebla")
    if nb:
        nb.hide_render = True
    w = sc.world
    if w and w.use_nodes:
        out_ = w.node_tree.nodes.get("World Output")
        for l in list(w.node_tree.links):
            if l.to_node == out_ and l.to_socket.name == "Volume":
                w.node_tree.links.remove(l)

if modo.startswith("orto:") or modo == "luz":
    cam.type = "ORTHO"; sin_niebla()
    if modo == "luz":
        ppm = float(os.environ.get("LUZ_PPM", "8")); x0, x1 = rx, rx + rw
        for ob in sc.objects:
            if ob.type == "MESH": ob.visible_camera = False
        bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=0.5)
        me = bpy.data.meshes.new("lamina"); bm.to_mesh(me); bm.free()
        lam = bpy.data.objects.new("lamina", me); sc.collection.objects.link(lam)
        lam.scale = (rw, rd, 1); lam.location = (rx + rw / 2, -(rz + rd / 2), float(os.environ.get("LUZ_ALTURA", "1.0")))
        mt = bpy.data.materials.new("lamina"); mt.use_nodes = True
        bsdf = mt.node_tree.nodes["Principled BSDF"]; bsdf.inputs["Base Color"].default_value = (0.8, 0.8, 0.8, 1); bsdf.inputs["Roughness"].default_value = 1.0
        me.materials.append(mt)
        lam.visible_shadow = False; lam.visible_diffuse = False; lam.visible_glossy = False; lam.visible_transmission = False; lam.visible_volume_scatter = False
    else:
        ppm = float(os.environ.get("ORTO_PPM", "40")); n = int(os.environ.get("ORTO_N", "4")); k = int(modo.split(":")[1])
        x0, x1 = rx + rw * k / n, rx + rw * (k + 1) / n
    cam.ortho_scale = max(x1 - x0, rd)
    cam.sensor_fit = "HORIZONTAL" if (x1 - x0) >= rd else "VERTICAL"
    co.location = ((x0 + x1) / 2, -(rz + rd / 2), 60); co.rotation_euler = (0, 0, 0)
    RX, RY = int(round((x1 - x0) * ppm)), int(round(rd * ppm))
else:
    if modo == "general":
        tx, tz, ancho = rx + rw / 2, rz + rd / 2, rw * 1.02
    else:
        c, f = [int(v) for v in modo.split(",")]
        tx, tz, ancho = rx + (c + 0.5) * CX, rz + (f + 0.5) * CZ, CX + 2.0
    d = (ancho / 2) / math.tan(fov / 2)
    co.location = (tx, -tz - d * math.cos(EL), 0.8 + d * math.sin(EL))
    co.rotation_euler = (math.pi / 2 - EL, 0, 0)
sc.render.resolution_x = RX; sc.render.resolution_y = RY; sc.render.resolution_percentage = 100
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = samples
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 4; cy.volume_bounces = 0
cy.sample_clamp_indirect = 8; cy.seed = 1234
try:
    cy.use_light_tree = True; cy.volume_step_rate = 4.0; cy.volume_max_steps = 256
except Exception: pass
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
try: sc.view_settings.look = "AgX - Medium High Contrast" if "AgX" in vt else "None"
except Exception: pass
sc.view_settings.exposure = float(os.environ.get("EXPOSICION", sc.get("exposicion", 0.5)))
if modo == "luz":
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
else:
    sc.render.image_settings.file_format = "JPEG" if not modo.startswith("orto:") else "PNG"; sc.render.image_settings.quality = 92
sc.render.filepath = out
if os.environ.get("SIN_RENDER"):                     # prueba del armado en el contenedor (los renders van a Actions)
    print("armado OK", modo, RX, RY, cam.type); sys.exit(0)
bpy.ops.render.render(write_still=True)
print("listo", modo, RX, RY)
