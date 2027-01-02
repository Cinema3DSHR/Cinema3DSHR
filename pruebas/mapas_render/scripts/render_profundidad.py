"""Mapa de PROFUNDIDAD del cuadro maestro (para ocultar NPC detrás de lo que se ve en la imagen).
  blender -b <escena.blend> -P render_profundidad.py -- <mapa.json> <camara_id> <ancho_total_px> <u0,v0,u1,v1> <salida.png>
Renderiza la distancia a lo largo del eje de la cámara (Z de cámara, en metros) con 1 muestra y filtro mínimo (sin mezclar profundidades
en las siluetas); el vidrio y el agua se vuelven transparentes (un NPC dentro de una sala se ve a través de la ventana). Se guarda en un
PNG RGB: R = byte alto, G = byte bajo de (profundidad / 512 m × 65535); B = 0. Cielo / infinito = 65535.
El recorte (u0,v0,u1,v1, fracciones del cuadro) usa el mismo render-border de los mosaicos: misma proyección, mismos píxeles."""
import json, os, sys, tempfile
import bpy
import numpy as np

A = sys.argv[sys.argv.index("--") + 1:]
MAPA, CAM, ANCHO, REG, SALIDA = A[0], A[1], int(A[2]), [float(x) for x in A[3].split(",")], A[4]
M = json.load(open(MAPA))
cd = [c for c in M["camaras"] if c["id"] == CAM][0]
asp = cd["camara"]["aspecto"]
W, H = ANCHO, int(round(ANCHO / asp))
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
x0, y0 = int(REG[0] * W), int(REG[1] * H)
x1, y1 = min(W, int(REG[2] * W + 0.999)), min(H, int(REG[3] * H + 0.999))
EPS = 0.01
sc.render.use_border = True
sc.render.use_crop_to_border = True
sc.render.border_min_x, sc.render.border_max_x = (x0 + EPS) / W, (x1 + EPS) / W
sc.render.border_min_y, sc.render.border_max_y = (H - y1 + EPS) / H, (H - y0 + EPS) / H
sc.cycles.samples = 1
sc.cycles.use_adaptive_sampling = False
sc.cycles.use_denoising = False
sc.cycles.filter_width = 0.01
sc.view_settings.view_transform = "Standard"
# vidrio y agua: transparentes para la profundidad
for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    nt = mat.node_tree
    for n in list(nt.nodes):
        if n.type == "BSDF_GLASS":
            tr = nt.nodes.new("ShaderNodeBsdfTransparent")
            for l in list(n.outputs[0].links):
                nt.links.new(tr.outputs[0], l.to_socket)
            nt.nodes.remove(n)
# luces fuera (no hacen falta) y cielo negro
for o in list(bpy.data.objects):
    if o.type == "LIGHT":
        bpy.data.objects.remove(o)
vl = sc.view_layers[0]
vl.use_pass_z = True
sc.use_nodes = True
nt = sc.node_tree
nt.nodes.clear()
rl = nt.nodes.new("CompositorNodeRLayers")
fo = nt.nodes.new("CompositorNodeOutputFile")
tmp = tempfile.mkdtemp()
fo.base_path = tmp
fo.format.file_format = "OPEN_EXR"
fo.format.color_depth = "32"
fo.file_slots[0].path = "z_"
nt.links.new(rl.outputs["Depth"], fo.inputs[0])
sc.render.filepath = os.path.join(tmp, "col")
bpy.ops.render.render(write_still=False)
exr = [f for f in os.listdir(tmp) if f.startswith("z_") and f.endswith(".exr")][0]
img = bpy.data.images.load(os.path.join(tmp, exr))
w, h = img.size
px = np.empty(w * h * 4, np.float32)
img.pixels.foreach_get(px)
z = px.reshape(h, w, 4)[::-1, :, 0]               # fila 0 = arriba
esp = (x1 - x0, y1 - y0)
if (w, h) != esp:
    print("ERROR tamaño %dx%d, esperado %dx%d" % (w, h, esp[0], esp[1]))
    sys.exit(2)
z = np.where(np.isfinite(z) & (z < 1e8), z, 512.0)
q = np.clip(np.round(z / 512.0 * 65535.0), 0, 65535).astype(np.uint32)
out = np.zeros((h, w, 3), np.uint8)
out[..., 0] = (q >> 8) & 255
out[..., 1] = q & 255
res = bpy.data.images.new("zpng", w, h, alpha=False, float_buffer=False)
res.colorspace_settings.name = "Non-Color"
rgba = np.ones((h, w, 4), np.float32)
rgba[..., :3] = out[::-1].astype(np.float32) / 255.0   # bpy: fila 0 = abajo
res.pixels.foreach_set(rgba.ravel())
res.filepath_raw = SALIDA
res.file_format = "PNG"
res.save()
json.dump({"ancho_total_px": W, "alto_total_px": H, "rect_px": [x0, y0, x1 - x0, y1 - y0], "rect_norm": [x0 / W, y0 / H, x1 / W, y1 / H], "max_m": 512.0},
          open(SALIDA + ".json", "w"))
print("PROFUNDIDAD", SALIDA, w, h, "z min %.2f max %.2f" % (z.min(), z.max()))
