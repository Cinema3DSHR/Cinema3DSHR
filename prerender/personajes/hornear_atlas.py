"""Afinado de textura SIN retopología (operador4k, dueño 23/12/2026: «si queda mal no hagas retopología, volvé al original»).

Para un personaje que ya es liviano y tiene buen atlas: la malla y las UV quedan intactas y sólo se mejora la textura.
  1. COSTURAS: se emparejan los tonos a los dos lados de cada costura del atlas (la que baja por la nariz, sobre todo) con una
     corrección suave por vértice (mínimos cuadrados: igualar en la costura, no cambiar el gradiente adentro).
  2. NITIDEZ suave en dos escalas + un poco más de contraste local en la tela oscura (los pliegues se leen de lejos).
  3. HORNEADO (Cycles CPU) de oclusión ancha y de uniones sobre las mismas UV, multiplicado con suavidad en el color.
  4. NORMAL original + relieve fino sacado del color (trama, costuras).
Entrada: <id>_geo.blend con la malla (propiedades "personaje", "atlas_propio"). Lo llama hornear_personaje.py si ve "atlas_propio".
Salida: <id>_color.png, <id>_normal.png, <id>_real.glb, <id>_real.json. Uso directo: -- <blend> <salida/> RES MUESTRAS
"""
import bpy, bmesh, sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from retoque import _desenfoque

GRIS = np.array([0.299, 0.587, 0.114], np.float32)

def px(im):
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)[..., :3].copy()

def muestra(img, uv):
    h, w = img.shape[:2]
    x = np.clip(uv[:, 0] * w - 0.5, 0, w - 1.001); y = np.clip(uv[:, 1] * h - 0.5, 0, h - 1.001)
    i, j = x.astype(int), y.astype(int); fx, fy = (x - i)[:, None], (y - j)[:, None]
    return (img[j, i] * (1 - fx) + img[j, i + 1] * fx) * (1 - fy) + (img[j + 1, i] * (1 - fx) + img[j + 1, i + 1] * fx) * fy

def emparejar(me, img):
    """Nivelado de costuras: g por vértice de UV; min Σ_costura |(c1+g1)-(c2+g2)|² + λ Σ_aristas |g_a-g_b|² + ε|g|²."""
    n = len(me.loops)
    uv = np.empty(n * 2, np.float32); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    vi = np.empty(n, np.int64); me.loops.foreach_get("vertex_index", vi)
    clave = np.stack([vi, np.round(uv[:, 0] * 65536).astype(np.int64), np.round(uv[:, 1] * 65536).astype(np.int64)], 1)
    uq, prim, inv = np.unique(clave, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
    N = len(uq); T = inv.reshape(-1, 3); UV = uv[prim]
    # color medio de cada vértice de UV: 3 muestras hacia adentro de sus propios triángulos (sin tocar la pieza vecina)
    sua = _desenfoque(img, 2); C = np.zeros((N, 3)); W = np.zeros(N)
    P = UV[T]                                              # (tri, 3, 2)
    cen = P.mean(1, keepdims=True)
    for k in (0.12, 0.22, 0.32):
        q = P + (cen - P) * k
        for c in range(3):
            m = muestra(sua, q[:, c]); np.add.at(C, T[:, c], m); np.add.at(W, T[:, c], 1.0)
    C /= W[:, None]
    ar = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
    orden = np.argsort(uq[:, 0], kind="stable"); vv = uq[orden, 0]
    a_, b_ = [], []
    for d in (1, 2, 3):
        ig = np.nonzero(vv[d:] == vv[:-d])[0]; a_.append(orden[ig]); b_.append(orden[ig + d])
    a_, b_ = np.concatenate(a_), np.concatenate(b_)
    dif = C[b_] - C[a_]; ok = np.abs(dif @ GRIS) < 0.22    # diferencias grandes = materiales distintos (borde real), no costura
    a_, b_, dif = a_[ok], b_[ok], dif[ok]
    lam, eps = 0.6, 0.004
    def A(g):
        r = eps * g
        d = g[a_] - g[b_]; np.add.at(r, a_, d); np.add.at(r, b_, -d)
        d = lam * (g[ar[:, 0]] - g[ar[:, 1]]); np.add.at(r, ar[:, 0], d); np.add.at(r, ar[:, 1], -d); return r
    B = np.zeros((N, 3)); np.add.at(B, a_, dif); np.add.at(B, b_, -dif)
    g = np.zeros_like(B); r = B - A(g); p = r.copy(); rs = (r * r).sum(0)
    for _ in range(400):
        Ap = A(p); al = rs / np.maximum((p * Ap).sum(0), 1e-20); g += al * p; r -= al * Ap; r2 = (r * r).sum(0)
        if r2.max() < 1e-9: break
        p = r + (r2 / np.maximum(rs, 1e-20)) * p; rs = r2
    print("COSTURAS pares", len(a_), "salto medio %.4f → %.4f" % (np.abs(dif).mean(), np.abs(dif - (g[a_] - g[b_])).mean()), "corrección máx %.3f" % np.abs(g).max())
    # pintar g interpolado dentro de cada triángulo (con 3 píxeles de sobra para el filtrado)
    H, Wd = img.shape[:2]; out = img.copy(); peso = np.zeros((H, Wd), np.float32)
    esc = np.array([Wd, H]); PX = P * esc - 0.5
    for t in range(len(T)):
        p0, p1, p2 = PX[t]; mn = np.maximum(np.floor(PX[t].min(0) - 3), 0).astype(int); mx = np.minimum(np.ceil(PX[t].max(0) + 4), esc).astype(int)
        den = (p1[1] - p2[1]) * (p0[0] - p2[0]) + (p2[0] - p1[0]) * (p0[1] - p2[1])
        if abs(den) < 1e-6 or (mx <= mn).any(): continue
        X, Y = np.meshgrid(np.arange(mn[0], mx[0]), np.arange(mn[1], mx[1]))
        l0 = ((p1[1] - p2[1]) * (X - p2[0]) + (p2[0] - p1[0]) * (Y - p2[1])) / den
        l1 = ((p2[1] - p0[1]) * (X - p2[0]) + (p0[0] - p2[0]) * (Y - p2[1])) / den; l2 = 1 - l0 - l1
        den_h = np.sqrt(abs(den)); m = np.minimum(np.minimum(l0, l1), l2) * den_h     # ≈ píxeles hasta el borde
        vista = peso[mn[1]:mx[1], mn[0]:mx[0]]; dentro = np.where(m >= -0.01, 2.0, np.where(m > -3, 1.0, 0.0)); usar = dentro > vista
        if not usar.any(): continue
        l = np.clip(np.stack([l0, l1, l2], -1)[usar], 0, 1); l /= l.sum(-1, keepdims=True)
        out[mn[1]:mx[1], mn[0]:mx[0]][usar] = img[mn[1]:mx[1], mn[0]:mx[0]][usar] + (l @ g[T[t]]).astype(np.float32)
        vista[usar] = dentro[usar]
    return np.clip(out, 0, 1), peso > 0

def afinar(c):
    S = c.shape[0] / 2048.0
    L = c @ GRIS; f1 = L - _desenfoque(L, max(1, int(S))); f2 = L - _desenfoque(L, max(3, int(6 * S)))
    piel = (c[..., 0] > c[..., 1] * 1.12) & (c[..., 1] > c[..., 2] * 1.05) & (L > 0.25)
    piel = _desenfoque(piel.astype(np.float32), max(2, int(3 * S)))
    return np.clip(c + (f1 * (0.75 - 0.35 * piel) + f2 * 0.35 * (1 - piel))[..., None], 0, 1)

def relieve(nor, c, fuerza=1.6):
    """normal original (redimensionada) + pendiente del detalle fino del color."""
    H, W = nor.shape[:2]; k = c.shape[0] // H
    L = (c @ GRIS); L = L[:H * k, :W * k].reshape(H, k, W, k).mean((1, 3)) if k > 1 else L
    a = L - _desenfoque(L, max(2, int(4 * H / 2048)))
    dx = (np.roll(a, -1, 1) - np.roll(a, 1, 1)) * fuerza; dy = (np.roll(a, -1, 0) - np.roll(a, 1, 0)) * fuerza
    n = nor * 2 - 1; n = np.stack([n[..., 0] - np.clip(dx, -.35, .35), n[..., 1] - np.clip(dy, -.35, .35), np.maximum(n[..., 2], .2)], -1)
    return (n / np.linalg.norm(n, axis=-1, keepdims=True)) * .5 + .5

def correr(BLEND, OUT, RES, MUESTRAS):
    os.makedirs(OUT, exist_ok=True)
    ob = [o for o in bpy.data.objects if o.type == "MESH" and "personaje" in o.keys()][0]; me = ob.data
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]; NOMBRE = ob["personaje"]; U = float(ob["U"])
    mat = me.materials[0]; ims = [n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE"]
    i_n = [i for i in ims if "normal" in i.name.lower()][0]; i_c = [i for i in ims if i is not i_n][0]
    col, _m = emparejar(me, px(i_c)); col = afinar(col); nor = relieve(px(i_n), col)
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = MUESTRAS; sc.render.bake.margin = 8
    for m in ob.modifiers:
        if m.type == "ARMATURE": m.show_render = m.show_viewport = False
    for o in bpy.data.objects: o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    sc.world = sc.world or bpy.data.worlds.new("mundo"); oc = {}
    for k, d in (("ao", 0.10), ("cav", 0.012)):
        im = bpy.data.images.new(k, RES, RES, alpha=False); im.colorspace_settings.name = "Non-Color"
        t = mat.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; mat.node_tree.nodes.active = t
        sc.world.light_settings.distance = d * U; bpy.ops.object.bake(type="AO"); oc[k] = _desenfoque(px(im)[..., 0], 1); mat.node_tree.nodes.remove(t)
    H = col.shape[0]; k = H // RES
    if k > 1: col = col[:RES * k, :RES * k].reshape(RES, k, RES, k, 3).mean((1, 3))
    # el color original ya trae parte de la sombra pintada: la oclusión va suave
    L = (col @ GRIS)[..., None]; claro = np.clip((L - 0.25) / 0.2, 0, 1)                 # piel: menos todavía
    ao = oc["ao"][..., None]; cav = np.clip(oc["cav"][..., None], 0, 1)
    fin = np.clip(col * (1 - (1 - ao) * (0.30 - 0.15 * claro)) * (1 - (1 - cav) * (0.45 - 0.25 * claro)) * 1.06, 0, 1)
    sal = {}
    for nom, a, dato in ((NOMBRE + "_color", fin, False), (NOMBRE + "_normal", nor, True)):
        im = bpy.data.images.new(nom, a.shape[1], a.shape[0], alpha=False)
        if dato: im.colorspace_settings.name = "Non-Color"
        im.pixels.foreach_set(np.dstack([a, np.ones(a.shape[:2])]).astype(np.float32).ravel())
        im.filepath_raw = os.path.join(OUT, nom + ".png"); im.file_format = "PNG"; im.save(); sal[nom] = im
    for n in mat.node_tree.nodes:
        if n.type == "TEX_IMAGE": n.image = sal[NOMBRE + ("_normal" if n.image is i_n else "_color")]
    for m in ob.modifiers:
        if m.type == "ARMATURE": m.show_render = m.show_viewport = True
    arm.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, NOMBRE + "_real.glb"), export_format="GLB", use_selection=True, export_skins=True, export_animations=False)
    json.dump({"personaje": NOMBRE, "tri": len(me.polygons), "res": RES, "muestras": MUESTRAS, "atlas_propio": True}, open(os.path.join(OUT, NOMBRE + "_real.json"), "w"))
    print("LISTO", NOMBRE)
