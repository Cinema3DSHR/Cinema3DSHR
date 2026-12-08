"""Renderiza UN mosaico del mapa prerenderizado. blender -b alfa_full.blend -P render_mosaico.py -- nivel.json col fila salida.png [muestras] [escala]
Cámara ORTOGRÁFICA con cabeceo `pitch` (grados): pantalla v = y·cosθ − z·sinθ. Los mosaicos se pegan en el plano z = 0 del juego
(escalados 1/cosθ en vertical), así lo que está en ese plano —donde caminan los actores— coincide exacto con la imagen."""
import sys, os, json, math
import bpy
a = sys.argv[sys.argv.index("--") + 1:]
L = json.load(open(a[0])); col = int(a[1]); fila = int(a[2]); out = a[3]
samples = int(a[4]) if len(a) > 4 else 128
esc = float(a[5]) if len(a) > 5 else 1.0
mo = L["mosaicos"]; ppm = mo["ppm"]; tpx = mo["tile_px"]; mg = mo["margen_px"]; rect = mo["rect"]
th = math.radians(L.get("pitch", 10.0)); tile_m = tpx / ppm
tot = tpx + 2 * mg
xc = rect[0] + (col + 0.5) * tile_m                    # centro del mosaico en x (m)
vc = rect[1] + (fila + 0.5) * tile_m                   # …y en pantalla v (m)
y0 = vc / math.cos(th)                                 # punto del plano z = 0 que cae en ese centro
sc = bpy.context.scene
cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.ortho_scale = tot / ppm
cam.clip_start = 1; cam.clip_end = 600
co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co)
# Blender: (x, −z_juego, y_juego). La cámara mira hacia (0, +cosθ, −sinθ) → x_rot = 90° − θ
co.rotation_euler = (math.radians(90) - th, 0, 0)
co.location = (xc, -200 * math.cos(th), y0 + 200 * math.sin(th))
sc.camera = co
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = samples
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
cy.use_denoising = os.environ.get("SIN_DENOISE") != "1"
if cy.use_denoising:
    cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 8; cy.glossy_bounces = 4; cy.transmission_bounces = 4; cy.diffuse_bounces = 5
cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 6
cy.seed = 1234                                         # misma semilla en todos: los bordes entre mosaicos coinciden
sc.render.resolution_x = sc.render.resolution_y = int(tot * esc); sc.render.resolution_percentage = 100
sc.render.film_transparent = False
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "Filmic" if "Filmic" in vt else "AgX"
try:
    sc.view_settings.look = "None"
except TypeError:
    pass
sc.view_settings.exposure = float(os.environ.get("EXPOSICION", "0.0"))
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
if mg:
    from PIL import Image
    im = Image.open(out); m2 = int(mg * esc)
    im.crop((m2, m2, im.width - m2, im.height - m2)).save(out)
print("mosaico", col, fila, "listo")
