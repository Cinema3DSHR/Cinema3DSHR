"""HORNO DE MAPAS · junta y revela en la sesión lo de lejos de La Cumbre (horno_fondo.py): la foto panorámica del cielo y la imagen de la montaña.
La panorámica se guarda apretada hacia el horizonte (misma cuenta que FN_CIELO en duelo_cumbre_mapa.gd de Operación Nexus).
Uso: blender -b -P horno_fondo_juntar.py -- <toma> <carpeta de EXR> <salida> [ancho alto de la panorámica]"""
import bpy, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index("--") + 1:]; SRC, DST = A[1:3]; AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); T = json.load(open(os.environ.get("ARTE_JSON") or os.path.join(AQUI, "arte.json")))[A[0]]; FO = T["fondo"]; import revelar
W2, H2 = (int(A[3]), int(A[4])) if len(A) > 4 else (4096, 2048); os.makedirs(DST, exist_ok=True)
def leer(r, esp=None):
    i = bpy.data.images.load(r); i.colorspace_settings.name = esp or i.colorspace_settings.name; w, h = i.size; q = np.empty(w * h * 4, dtype=np.float32); i.pixels.foreach_get(q); bpy.data.images.remove(i); return q.reshape(h, w, 4)[:, :, :3]
def nueva(w, h):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; sc.render.engine = "BLENDER_WORKBENCH"; return sc
def guardar(a, ruta):                                                            # a: valores ya revelados (0–1, sRGB)
    h, w = a.shape[:2]; i = bpy.data.images.new("s", w, h, alpha=False); i.colorspace_settings.name = "sRGB"; q = np.ones((h, w, 4), np.float32); q[:, :, :3] = np.clip(a, 0, 1); i.pixels.foreach_set(q.ravel()); i.filepath_raw = ruta; i.file_format = "PNG"; i.save(); print("página", ruta, w, h, flush=True)
W, F_ = FO["ancho"], FO["franjas"]; an = W // F_; P = np.zeros((W, W, 3), np.float32)
if all(os.path.exists(f"{SRC}/c{k}.exr") for k in range(F_)):
    for k in range(F_):
        x0, x1 = max(0, k * an - 24), min(W, (k + 1) * an + 24); sc = nueva(x1 - x0, W); revelar.nodos(sc, T, [f"{SRC}/c{k}.exr"]); sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"; sc.render.filepath = f"{SRC}/c{k}.rev.png"; bpy.ops.render.render(write_still=True)
        P[:, k * an:(k + 1) * an] = leer(sc.render.filepath, "Non-Color")[:, k * an - x0:(k + 1) * an - x0]
    guardar(P, f"{DST}/cumbre_cielo_plano.png")
    # apretada hacia el horizonte; fila 0 = abajo
    v = (np.arange(H2) + 0.5) / H2 * 2 - 1; e = np.sign(v) * v * v; sub = 4; out = np.zeros((H2, W, 3), np.float32)
    for s in range(sub):
        v = (np.arange(H2) + (s + 0.5) / sub) / H2 * 2 - 1; y = np.clip((np.sign(v) * v * v + 1) / 2 * W - 0.5, 0, W - 1.001); j = y.astype(int); f = (y - j)[:, None, None]; out += (P[j] * (1 - f) + P[j + 1] * f) / sub
    if W2 != W: r = W // W2; out = out.reshape(H2, W2, r, 3).mean(2)
    guardar(out, f"{DST}/cumbre_cielo.png")
if os.path.exists(f"{SRC}/pico.exr"):
    g = T["revelado"]; L = leer(f"{SRC}/pico.exr") + np.maximum(leer(f"{SRC}/pico_color.exr"), 0.2) * T.get("minimo", 0.03); gr = (L @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]; L = np.maximum(gr + (L - gr) * g.get("sat", 1.0), 0); n = L.shape[0]
    sc = nueva(n, n); sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = g.get("exposicion", 0.0); i = bpy.data.images.new("p", n, n, alpha=False, float_buffer=True); i.colorspace_settings.name = "Linear Rec.709"; q = np.ones((n, n, 4), np.float32); q[:, :, :3] = L; i.pixels.foreach_set(q.ravel()); i.save_render(f"{DST}/cumbre_pico.png", scene=sc); print("página pico", n)
print("LISTO", flush=True)
