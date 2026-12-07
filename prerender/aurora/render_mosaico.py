"""Renderiza UN mosaico. blender -b archivo.blend -P render_mosaico.py -- nivel.json col fila salida.png [muestras] [escala]"""
import sys, json, bpy
a = sys.argv[sys.argv.index("--") + 1:]
L = json.load(open(a[0])); col = int(a[1]); fila = int(a[2]); out = a[3]
samples = int(a[4]) if len(a) > 4 else 192
esc = float(a[5]) if len(a) > 5 else 1.0
mo = L["mosaicos"]; ppm = mo["ppm"]; tpx = mo["tile_px"]; mg = mo["margen_px"]; rect = mo["rect"]
tile_m = tpx / ppm
tot = tpx + 2 * mg
cx = rect[0] + (col + 0.5) * tile_m
cy = rect[3] + 0 - 0  # (rect = x0, y0, w, h)
y_bottom = rect[1]
cyy = y_bottom + (fila + 0.5) * tile_m
sc = bpy.context.scene
cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.ortho_scale = tot / ppm
co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co)
co.location = (cx, -80.0, cyy); co.rotation_euler = (1.5707963, 0, 0); sc.camera = co
cam.clip_start = 1; cam.clip_end = 400
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = samples
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
import os
cy.use_denoising = os.environ.get("SIN_DENOISE") != "1"
if cy.use_denoising:
    cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 8; cy.glossy_bounces = 6; cy.transmission_bounces = 8; cy.diffuse_bounces = 4
cy.caustics_reflective = False; cy.caustics_refractive = False; cy.sample_clamp_indirect = 8
cy.seed = 1234 + col * 31 + fila
sc.render.resolution_x = sc.render.resolution_y = int(tot * esc); sc.render.resolution_percentage = 100
sc.render.film_transparent = False
sc.view_settings.view_transform = "Filmic" if "Filmic" in [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "AgX"
sc.view_settings.look = "None"
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
if mg:
    try:
        from PIL import Image
        im = Image.open(out); m2 = int(mg * esc); im.crop((m2, m2, im.width - m2, im.height - m2)).save(out)
    except ImportError:
        print("sin PIL: el recorte del margen lo hace ensamblar.py")
print("mosaico", col, fila, "listo")
