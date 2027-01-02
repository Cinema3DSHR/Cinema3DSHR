"""PLANTA EJECUTIVA · paso 3: junta las 60 teselas en tres páginas de 4096 (una por habitación), limpia el ruido (OpenImageDenoise), suma la luz mínima, rellena los bordes y revela
con AgX. Uso: blender -b -P juntar.py -- <planta.npz> <carpeta de teselas> <salida> [exposición] [luz mínima]"""
import bpy, sys, os
import numpy as np
A = sys.argv[sys.argv.index("--") + 1:]; Z = np.load(A[0]); SRC, DST = A[1:3]; EXPO = float(A[3]) if len(A) > 3 else 1.0; MIN = float(A[4]) if len(A) > 4 else .05; N = int(Z["lado"]); os.makedirs(DST, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sc.render.resolution_x = sc.render.resolution_y = N; sc.render.resolution_percentage = 100; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = EXPO
def im(n, a, esp="Linear Rec.709"): i = bpy.data.images.new(n, N, N, alpha=True, float_buffer=True); i.colorspace_settings.name = esp; q = np.ones((N, N, 4), np.float32); q[..., :3] = a; i.pixels.foreach_set(q.ravel()); return i
def rellenar(a, m, k=6):
    """estira el borde de cada isla hacia el vacío (para que los mipmaps no traigan líneas)"""
    a = np.where(m[..., None], a, 0); m = m.copy()
    for _ in range(k):
        s = np.zeros_like(a); n = np.zeros(m.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)): q = np.roll(m, (dy, dx), (0, 1)); s += np.roll(a, (dy, dx), (0, 1)) * q[..., None]; n += q
        v = ~m & (n > 0); a[v] = s[v] / n[v][:, None]; m |= v
    return a, m
for p in range(3):
    L, Co, No = np.zeros((N, N, 3), np.float32), np.zeros((N, N, 3), np.float32), np.zeros((N, N, 3), np.float32); M = np.zeros((N, N), bool); falta = []
    for c in range(4):
        for f in range(5):
            r = os.path.join(SRC, f"{p}_{c}_{f}.npz")
            if not os.path.exists(r): falta.append(r); continue
            q = np.load(r); h, w = q["luz"].shape[:2]; s = np.s_[f * 820:f * 820 + h, c * 1024:c * 1024 + w]; L[s] = q["luz"][..., :3]; M[s] = q["luz"][..., 3] > 0; Co[s] = q["color"]; No[s] = q["normal"]
    if falta: raise SystemExit("faltan teselas: " + " ".join(falta))
    L = np.nan_to_num(L, posinf=20).clip(0, 20); L, _ = rellenar(L, M); Co, _ = rellenar(Co, M); No, M2 = rellenar(No, M)
    try:
        sc.use_nodes = True; t = sc.node_tree; t.nodes.clear(); ni = lambda a, e="Linear Rec.709": (lambda x: (setattr(x, "image", im("i", a, e)), x.outputs[0])[1])(t.nodes.new("CompositorNodeImage"))
        if not sc.camera: o = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(o); sc.camera = o
        d = t.nodes.new("CompositorNodeDenoise"); d.prefilter = "ACCURATE"; d.use_hdr = True; t.links.new(ni(L), d.inputs["Image"]); t.links.new(ni(Co), d.inputs["Albedo"]); t.links.new(ni(No, "Non-Color"), d.inputs["Normal"]); k = t.nodes.new("CompositorNodeComposite"); t.links.new(d.outputs[0], k.inputs[0])
        sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "16"; r = os.path.join(DST, f"lineal_{p}.exr"); sc.render.filepath = r; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(r); q = np.empty(N * N * 4, np.float32); i.pixels.foreach_get(q); L = q.reshape(N, N, 4)[..., :3].copy()
    except AttributeError as e: print("sin limpiar el ruido:", e)
    col = np.maximum(Co, .10); lu = L @ np.array([.2126, .7152, .0722], np.float32); L = L + col * MIN + col * (.16 * np.clip(1 - lu / (col @ np.array([.2126, .7152, .0722], np.float32)) / .25, 0, 1))[..., None]; L[~M2] = L[M].mean(0)
    sc.use_nodes = False; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"; sc.render.image_settings.color_depth = "8"; im("p", L).save_render(os.path.join(DST, f"ejecutiva_pag{p}.png"), scene=sc); print("página", p, "cubierta", round(float(M.mean()), 3), flush=True)
print("LISTO")
