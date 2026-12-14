"""Fotos de REVISIÓN de la hacienda con la cámara INCLINADA (como la cámara del juego en C90), una por cuadrante.
blender -b hacienda.blend -P fotos.py -- hacienda.json <trabajo> salida.png [muestras]
trabajo = "general" (todo el mapa) | "col,fila" (cuadrante de CUAD_X × CUAD_Z m).  La cámara está al SUR del cuadrante y mira al norte,
inclinada INCLINACION grados desde el horizonte (60 = como el juego con la cámara bajada; 90 = cenital).  Los techos no se ven."""
import sys, os, json, math
import bpy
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
cy.max_bounces = 6; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 4
cy.sample_clamp_indirect = 8; cy.seed = 1234
try: cy.use_light_tree = True
except Exception: pass
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
try: sc.view_settings.look = "AgX - Medium High Contrast" if "AgX" in vt else "None"
except Exception: pass
sc.view_settings.exposure = float(os.environ.get("EXPOSICION", "0.5"))
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 92
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("listo", modo)
