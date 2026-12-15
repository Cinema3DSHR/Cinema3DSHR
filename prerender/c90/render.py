"""Renderiza C90 desde arriba (cámara ORTOGRÁFICA a 90°).  blender -b c90.blend -P render.py -- c90.json modo salida.png [muestras] [escala]
modo = "previa" (mapa completo en una imagen) | "col,fila" (un mosaico).  La cámara mira a −Z de Blender (hacia abajo); +Y de Blender = norte = arriba en la imagen."""
import sys, os, json
import bpy, bmesh
a = sys.argv[sys.argv.index("--") + 1:]
S = json.load(open(a[0])); modo = a[1]; out = a[2]
samples = int(a[3]) if len(a) > 3 else 128
esc = float(a[4]) if len(a) > 4 else 1.0
PPM = float(os.environ.get("PPM", "192")); TILE_M = float(os.environ.get("TILE_M", "4")); MG = int(os.environ.get("MARGEN_PX", "24"))
rx, rz, rw, rd = S["rect"]
sc = bpy.context.scene
cam = bpy.data.cameras.new("cam"); cam.type = "ORTHO"; cam.clip_start = 1; cam.clip_end = 200
co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
if modo == "luz":
    # RED DE LUZ para el juego: lámina gris 0,8 a 1,0 m de altura que sólo ve la cámara (no tapa luz ni hace sombra), iluminada por todo lo demás,
    # vista desde arriba a LUZ_PPM px/m sobre todo el rectángulo del mapa. Godot la lee por la posición XZ para teñir personajes y puertas.
    ppm = float(os.environ.get("LUZ_PPM", "8"))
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
    cam.ortho_scale = rw; cam.sensor_fit = "HORIZONTAL"
    co.location = (rx + rw / 2, -(rz + rd / 2), 100)
    sc.render.resolution_x = int(round(rw * ppm)); sc.render.resolution_y = int(round(rd * ppm))
    esc = 1.0
elif modo == "previa":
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
if modo == "luz": cy.use_adaptive_sampling = False
cy.use_denoising = os.environ.get("SIN_DENOISE") != "1"
if cy.use_denoising:
    cy.denoiser = "OPENIMAGEDENOISE"
cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.glossy_bounces = 3; cy.transmission_bounces = 4
cy.sample_clamp_indirect = 8; cy.seed = 1234
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
try: sc.view_settings.look = "AgX - Medium High Contrast" if "AgX" in vt else "None"
except Exception: pass
sc.view_settings.exposure = float(os.environ.get("EXPOSICION", sc.get("exposicion", 0.7)))
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
if modo not in ("previa", "luz") and MG:
    from PIL import Image
    im = Image.open(out); m2 = int(MG * esc)
    im.crop((m2, m2, im.width - m2, im.height - m2)).save(out)
print("listo", modo)
