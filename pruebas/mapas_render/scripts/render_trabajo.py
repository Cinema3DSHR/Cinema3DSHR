"""Renderiza UN trabajo (un mosaico) de la escena maestra, con la perspectiva idéntica a la del cuadro completo.
  blender -b <escena.blend> -P render_trabajo.py -- <trabajos.json> <id_trabajo> <salida.png> [muestras]
Usa el recorte de render de Cycles (border) sobre la resolución TOTAL del nivel: el mosaico sale de la misma proyección, no de otra cámara.
Se renderiza con un margen alrededor (el denoiser mira los vecinos) y el margen se recorta antes de guardar."""
import json, os, sys
import bpy

A = sys.argv[sys.argv.index("--") + 1:]
TRABAJOS, JID, SALIDA = A[:3]
MUESTRAS = int(A[3]) if len(A) > 3 else None
J = [j for j in json.load(open(TRABAJOS))["trabajos"] if j["id"] == JID][0]
sc = bpy.context.scene
W, H = J["nivel_ancho_px"], J["nivel_alto_px"]
x0, y0, w, h = J["rect_px"]                 # rectángulo del mosaico en el nivel (origen arriba-izquierda)
m = J["margen_px"]
rx0, ry0 = max(0, x0 - m), max(0, y0 - m)
rx1, ry1 = min(W, x0 + w + m), min(H, y0 + h + m)
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = 100
sc.render.use_border = True
sc.render.use_crop_to_border = True
# Blender trunca (int)(fracción × ancho): una fracción que cae 1e-7 por debajo de un entero perdería 1 px. Se suma 0,01 px de holgura.
EPS = 0.01
sc.render.border_min_x, sc.render.border_max_x = (rx0 + EPS) / W, (rx1 + EPS) / W
sc.render.border_min_y, sc.render.border_max_y = (H - ry1 + EPS) / H, (H - ry0 + EPS) / H     # Blender: origen abajo
if MUESTRAS:
    sc.cycles.samples = MUESTRAS
tmp = os.path.abspath(SALIDA) + ".tmp.png"
sc.render.filepath = tmp
bpy.ops.render.render(write_still=True)
img = bpy.data.images.load(tmp)
iw, ih = img.size
esp_w, esp_h = rx1 - rx0, ry1 - ry0
if (iw, ih) != (esp_w, esp_h):
    print("ERROR tamaño renderizado %dx%d, esperado %dx%d: el mosaico quedaría corrido" % (iw, ih, esp_w, esp_h))
    sys.exit(2)
import numpy as np
px = np.empty(iw * ih * 4, dtype=np.float32)
img.pixels.foreach_get(px)
px = px.reshape(ih, iw, 4)            # filas de abajo hacia arriba
cx0, cx1 = x0 - rx0, x0 - rx0 + w
cy_top = ry0 + (ih) - 0                # fila superior del recorte en coordenadas de imagen (arriba)
# fila arriba-izquierda del mosaico dentro de la imagen renderizada = y0 - ry0 (contando desde arriba)
t0 = y0 - ry0
crop = px[ih - (t0 + h): ih - t0, cx0:cx1, :]
CON_ALFA = "_marco" in os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(SALIDA))))   # capas RGBA (variante *_marco)
out = bpy.data.images.new("t", w, h, alpha=CON_ALFA)
if CON_ALFA:
    out.alpha_mode = "STRAIGHT"
out.pixels.foreach_set(crop.reshape(-1))
out.filepath_raw = os.path.abspath(SALIDA)
out.file_format = "PNG"
out.save()
os.remove(tmp)
print("TESELA", JID, w, h, "->", SALIDA)
