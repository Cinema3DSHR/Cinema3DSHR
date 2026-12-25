"""NIGHTFALL LAB · junta los pases de hornear.py en lo que usa la app. Uso: python3 armar.py <carpeta de npz> <salida> [módulos…]
Por módulo: <m>_color.png (50 px/m, sRGB, con el detalle fino de la luz) · <m>_luces.png (12,5 px/m, un canal por luz, raíz cuadrada) · <m>.malla (vértices, uv, índices) · <m>.grilla ·
<m>_reflejo.png (miniatura octaédrica 64²) · <m>_fina.png (las luces a 50 px/m, para armar la «textura terminada») y todo.json con escalas, choques y lámparas."""
import json, os, sys
import numpy as np
from PIL import Image
EN, SAL = sys.argv[1:3]; MODS = sys.argv[3:] or ["oficina", "archivo", "pasillo", "hall", "fachada", "puerta"]; os.makedirs(SAL, exist_ok=True); INFO = {}; R = np.random.default_rng(1)
def abre(m, n):
    f = os.path.join(EN, f"{m}_{n}.npz"); return np.load(f) if os.path.exists(f) else None
def llenar(c, ok):
    """Empuja y tira: completa lo vacío con lo más cercano, a todas las escalas."""
    P = [(c * ok[..., None], ok.astype(np.float32))]
    while min(P[-1][0].shape[:2]) > 1:
        a, k = P[-1]; h, w = a.shape[:2]; h2, w2 = (h + 1) // 2, (w + 1) // 2; a = np.pad(a, ((0, h2 * 2 - h), (0, w2 * 2 - w), (0, 0))); k = np.pad(k, ((0, h2 * 2 - h), (0, w2 * 2 - w))); P.append((a.reshape(h2, 2, w2, 2, -1).sum((1, 3)), k.reshape(h2, 2, w2, 2).sum((1, 3))))
        a, k = P[-1]; q = np.maximum(k, 1e-6); P[-1] = (a / q[..., None] * (k > 0)[..., None], (k > 0).astype(np.float32))
    r = P[-1][0]
    for a, k in P[-2::-1]: s = np.repeat(np.repeat(r, 2, 0), 2, 1)[:a.shape[0], :a.shape[1]]; r = np.where(k[..., None] > 0, a, s)
    return r
def mitad(a, ok): h, w = a.shape[:2]; k = ok.astype(np.float32); s = (a * k[..., None]).reshape(h // 2, 2, w // 2, 2, -1).sum((1, 3)); n = k.reshape(h // 2, 2, w // 2, 2).sum((1, 3)); return s / np.maximum(n, 1)[..., None], n > 0
def subir(a, k):
    h, w = a.shape[:2]; y = (np.arange(h * k) + .5) / k - .5; x = (np.arange(w * k) + .5) / k - .5; y0 = np.clip(np.floor(y).astype(int), 0, h - 1); x0 = np.clip(np.floor(x).astype(int), 0, w - 1); y1 = np.minimum(y0 + 1, h - 1); x1 = np.minimum(x0 + 1, w - 1); fy = np.clip(y - y0, 0, 1)[:, None, None]; fx = np.clip(x - x0, 0, 1)[None, :, None]; a = a.astype(np.float32)
    return (a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx) * (1 - fy) + (a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx) * fy
srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
def png(a, n, modo=None): a = np.clip(a * 255 + R.uniform(0, 1, a.shape), 0, 255).astype(np.uint8)[::-1]; Image.fromarray(a, modo).save(os.path.join(SAL, n), optimize=True)          # la fila 0 del atlas es la de abajo
for m in MODS:
    M, C = abre(m, "malla"), abre(m, "color"); lado = int(M["lado"]); hu = str(M["huella"]); c = C["c"].astype(np.float32); ok = C["ok"]; e = C["e"].astype(np.float32); D = {"lado": lado, "area": float(M["area"])}; assert str(C["huella"]) == hu, m + ": el atlas cambió entre pases"
    Lz = [abre(m, f"luz{k}") for k in range(4)]; esc = [1.0] * 4
    if any(q is not None for q in Lz):
        h = lado // 2; L = np.zeros((h, h, 4), np.float32); ok2 = next(q["ok"] for q in Lz if q is not None)
        for k, q in enumerate(Lz):
            if q is not None: assert str(q["huella"]) == hu, f"{m}: atlas distinto en luz{k}"; L[..., k] = q["l"]; esc[k] = float(max(np.percentile(L[..., k][ok2], 99.7), .02))
        e2, _ = mitad(e, ok); L4, k4 = mitad(L, ok2); e4, _ = mitad(e2, ok2); L4 = llenar(L4, k4); e4 = llenar(e4, k4); E = np.array(esc, np.float32); fin = [(k, abre(m, f"fina{k}")) for k in range(4)]; fin = [(k, q) for k, q in fin if q is not None]; d = np.zeros((lado, lado), np.float32); w = 0; F = []
        for k, q in fin:                                       # detalle fino: lo que la luz de 12,5 px/m no alcanza a mostrar (sombras de contacto, juntas, relieve)
            assert str(q["huella"]) == hu; f = q["l"].astype(np.float32); s = subir(L4[..., k:k + 1], 4)[..., 0]; b = .02 * esc[k]; p = {0: .65}.get(k, .35); d += p * np.log(np.clip((f + b) / (s + b), .4, 1.6)); w += p; F.append(np.maximum(f, e[..., k] * esc[k]) / esc[k])
        if w: c = c * np.where(e.max(2) > .02, 1, np.exp(d / w))[..., None]
        L4 = np.maximum(L4, e4 * E); png(np.sqrt(np.clip(L4 / E, 0, 1)), m + "_luces.png", "RGBA")
        if F: png(np.sqrt(np.clip(np.stack((F + F + F)[:3], 2), 0, 1)), m + "_fina.png"); D["fina"] = [k for k, _ in fin]
    png(srgb(np.clip(llenar(c, ok), 0, 1)), m + "_color.png"); D["esc"] = esc
    # malla: vértices únicos; primero los triángulos comunes y después los del piso pulido
    v = np.concatenate([M["p"], M["n"], M["uv"]], 1).astype(np.float32); t = np.repeat(M["pulido"], 3); u, inv = np.unique(np.round(v, 5), axis=0, return_inverse=True); idx = np.concatenate([inv[~t], inv[t]]).astype(np.uint32); open(os.path.join(SAL, m + ".malla"), "wb").write(np.array([len(u), len(idx), int(t.sum())], np.uint32).tobytes() + u.astype(np.float32).tobytes() + idx.tobytes()); D.update(vertices=len(u), triangulos=len(idx) // 3, choques=np.round(M["choques"], 3).tolist(), lamparas=np.round(M["lamparas"], 3).tolist())
    S = abre(m, "sondas")
    if S is not None:
        g = np.nan_to_num(S["g"]).astype(np.float32); va = S["valido"]; nz, nx = va.shape[1:]
        for y in range(4): q = llenar(g[:, :, y].transpose(2, 3, 0, 1).reshape(nz, nx, 24), va[y]); g[:, :, y] = q.reshape(nz, nx, 4, 6).transpose(2, 3, 0, 1)
        eg = [float(max(np.percentile(g[k], 99.8), 1e-3)) for k in range(4)]; q = np.sqrt(np.clip(g / np.array(eg, np.float32)[:, None, None, None, None], 0, 1)); open(os.path.join(SAL, m + ".grilla"), "wb").write((q.transpose(1, 2, 3, 4, 0) * 255 + .5).astype(np.uint8).tobytes())          # [dirección][alto][z][x] RGBA
        N = 64; a = (np.arange(N) + .5) / N * 2 - 1; ox, oz = np.meshgrid(a, a); y = 1 - np.abs(ox) - np.abs(oz); neg = y < 0; x = np.where(neg, (1 - np.abs(oz)) * np.where(ox >= 0, 1, -1), ox); z = np.where(neg, (1 - np.abs(ox)) * np.where(oz >= 0, 1, -1), oz); n = (x * x + y * y + z * z) ** .5; x, y, z = x / n, y / n, z / n; P = S["pano"].transpose(1, 2, 0); H, W = P.shape[:2]          # pano: centro = −z, derecha = +x
        lon = np.arctan2(x, -z) / (2 * np.pi) + .5; lat = np.arcsin(np.clip(y, -1, 1)) / np.pi + .5; O = np.zeros((N, N, 4), np.float32)
        for j in range(-1, 2):
            for i in range(-1, 2): O += P[np.clip((lat * H + j * .5).astype(int), 0, H - 1), (lon * W + i * .5).astype(int) % W] / 9
        er = [float(max(np.percentile(O[..., k], 99.5), .02)) for k in range(4)]; q = np.sqrt(np.clip(O / np.array(er, np.float32), 0, 1)); Image.fromarray((q * 255 + .5).astype(np.uint8), "RGBA").save(os.path.join(SAL, m + "_reflejo.png")); D["grilla"] = {"nx": int(nx), "nz": int(nz), "x": [float(S["X"][0]), float(S["X"][-1])], "z": [float(S["Z"][0]), float(S["Z"][-1])], "y": [float(q_) for q_ in S["Y"]], "esc": eg, "esc_r": er}
    INFO[m] = D; print("LISTO", m, lado, "tri", D["triangulos"], "vert", D["vertices"], "esc", np.round(esc, 3).tolist(), flush=True)
for h in ("dia", "atardecer", "noche"):
    f = os.path.join(EN, f"ciudad_{h}.npz")
    if os.path.exists(f): c = np.load(f)["c"].astype(np.float32); k = {"dia": 1.0, "atardecer": 1.0, "noche": 3.0}[h]; c = np.clip(c * k, 0, 4) / 4; c = c[:c.shape[0] // 4 * 4]; png(np.sqrt(c)[::-1], f"ciudad_{h}.png"); INFO["ciudad_" + h] = {"esc": 4.0, "abajo": -32, "arriba": 42}; print("LISTO ciudad", h, c.shape)
json.dump(INFO, open(os.path.join(SAL, "todo.json"), "w"), indent=1); print("LISTO armar")
