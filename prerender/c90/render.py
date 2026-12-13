"""Renderiza C90 desde arriba (cámara ORTOGRÁFICA a 90°).  blender -b c90.blend -P render.py -- c90.json modo salida.png [muestras] [escala]
modo = "previa" (mapa completo en una imagen) | "col,fila" (un mosaico).  La cámara mira a −Z de Blender (hacia abajo); +Y de Blender = norte = arriba en la imagen."""
import sys, os, json
import bpy
a = sys.argv[sys.argv.index("--") + 1:]
S = json.load(open(a[0])); modo = a[1]; out = a[2]
samples = int(a[3]) if len(a) > 3 else 128
esc = float(a[4]) if len(a) > 4 else 1.0
PPM = float(os.environ.get("PPM", "192")); TILE_M = float(os.environ.get("TILE_M", "4")); MG = int(os.environ.get("MARGEN_PX", "24"))
rx, rz, rw, rd = S["rect"]
sc = bpy.context.scene
cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.clip_start = 1; cam.clip_end = 200
co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
if modo == "previa":
    ppm = float(os.environ.get("PPM_PREVIA", "64"))
    cam.ortho_scale = max(rw, rd)
    co.location = (rx + rw / 2, -(rz + rd / 2), 100)
    sc.render.resolution_x = sc.render.resolution_y = int(max(rw, rd) * ppm)
    # recorte exacto del rectángulo del mapa
    sc.render.resolution_x = int(rw * ppm); sc.render.resolution_y = int(rd * ppm)
    cam.sensor_fit = "HORIZONTAL"; cam.ortho_scale = rw
else:
    c, f = [int(v) for v in modo.split(",")]
    tpx = int(TILE_M * PPM); tot = tpx + 2 * MG
    xc = rx + (c + 0.5) * TILE_M; zc = rz + (f + 0.5) * TILE_M
    cam.ortho_scale = tot / PPM
    co.location = (xc, -zc, 100)
    sc.render.resolution_x = sc.render.resolution_y = int(tot * esc)
co.rotation_euler = (0, 0, 0)
sc.render.resolution_percentage = 100
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = samples
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
cy.use_denoising = os.environ.get("SIN_DENOISE") != "1"
if cy.use_denoising:
    cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.glossy_bounces = 3; cy.transmission_bounces = 4
cy.sample_clamp_indirect = 8; cy.seed = 1234
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
try: sc.view_settings.look = "AgX - Medium High Contrast" if "AgX" in vt else "None"
except Exception: pass
sc.view_settings.exposure = float(os.environ.get("EXPOSICION", "0.35"))
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
if modo != "previa" and MG:
    from PIL import Image
    im = Image.open(out); m2 = int(MG * esc)
    im.crop((m2, m2, im.width - m2, im.height - m2)).save(out)
print("listo", modo)
