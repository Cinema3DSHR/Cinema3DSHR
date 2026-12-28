"""HORNO DE MAPAS · paso 3: junta las teselas (EXR lineales) en páginas de 4096, suma la luz mínima (nadie se esconde en un rincón negro), revela con
AgX y deja <mapa>_pag<k>.webp + <mapa>_malla.bin para el instalador del juego (Operación Nexus: tools/duelo/instalar_horno.gd).
Uso: blender -b -P horno_juntar.py -- <mapa> <carpeta de EXR> <salida> [exposición] [luz mínima]"""
import bpy, sys, os, json, struct
import numpy as np
A = sys.argv[sys.argv.index("--") + 1:]; MAPA, SRC, DST = A[:3]; AQUI = os.path.dirname(os.path.abspath(__file__)); T = json.load(open(os.path.join(AQUI, "arte.json")))["h_" + MAPA]; R = T.get("revelado", {})
EXPO = float(A[3]) if len(A) > 3 else R.get("exposicion", 0.0); MIN = float(A[4]) if len(A) > 4 else T.get("minimo", 0.07); LADO = 4096
PISO = T.get("piso_color", 0.20)          # el metal no tiene color difuso (sale 0): sin este piso, un tanque negro a la sombra parecía un agujero
os.makedirs(DST, exist_ok=True); Z = np.load(os.path.join(AQUI, "horno", T["horno"] + ".npz")); nom = [str(x) for x in Z["nombre"]]; dim = Z["dim"]
falta = [n for n in nom if not os.path.exists(os.path.join(SRC, n + ".exr"))]
if falta: raise SystemExit("faltan teselas: " + " ".join(falta))
def leer(r):
    i = bpy.data.images.load(r); w, h = i.size; q = np.empty(w * h * 4, dtype=np.float32); i.pixels.foreach_get(q); bpy.data.images.remove(i); return q.reshape(h, w, 4)[:, :, :3]
RIN = T.get("rincones")                   # [luz de más, hasta qué luz]: levanta SÓLO los rincones oscuros (adentro de una casa) con el color del material; lo iluminado no pierde contraste
def rincon(L, C):
    if not RIN: return 0.0
    k = np.array([0.2126, 0.7152, 0.0722], np.float32); C = np.maximum(C, 0.10); return C * (RIN[0] * np.clip(1 - (L @ k) / (C @ k) / RIN[1], 0, 1))[..., None]
# reparto en páginas (contorno, de abajo para arriba)
pags = []; lugar = {}
for t in sorted(range(len(nom)), key=lambda t: (-dim[t][1], -dim[t][0])):
    w, h = [int(x) for x in dim[t]]
    for k, P in enumerate(pags + [None]):
        if P is None: P = np.zeros(LADO // 16, np.int64); pags.append(P)
        c = -(-w // 16); m = min((int(P[x:x + c].max()), x) for x in range(len(P) - c + 1))
        if m[0] + h <= LADO: P[m[1]:m[1] + c] = m[0] + h; lugar[t] = (k, m[1] * 16, m[0]); break
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = R.get("aspecto", "AgX - Medium High Contrast"); sc.view_settings.exposure = EXPO; sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"; sc.render.image_settings.compression = 15
tam = []; info = []
for k, P in enumerate(pags):
    W, H = LADO, -(-int(P.max()) // 256) * 256; tam.append((W, H)); pg = np.zeros((H, W, 4), np.float32); pg[:, :, :3] = 0.12; pg[:, :, 3] = 1
    for t, (q, x, y) in lugar.items():
        if q == k: w, h = [int(v) for v in dim[t]]; b = os.path.join(SRC, nom[t]); L = leer(b + ".exr"); C = leer(b + "_color.exr"); pg[y:y + h, x:x + w, :3] = L + np.maximum(C, PISO) * MIN + rincon(L, C)
    gr = (pg[:, :, :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]; pg[:, :, :3] = np.maximum(gr + (pg[:, :, :3] - gr) * R.get("sat", 1.0), 0); im = bpy.data.images.new("p", W, H, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(pg.ravel()); im.save_render(os.path.join(DST, f"{MAPA}_pag{k}.png"), scene=sc); info.append([W, H]); print("página", k, W, H, flush=True)
# malla: grupos (página, celda, clase): clase 0 = sólido, 1 = tornillos
G = {}
for t, (k, x, y) in lugar.items():
    s = Z["t"] == t; v = Z["v"][s]; u = Z["uv"][s].copy(); W, H = tam[k]; cl = 1 if nom[t][0] == "t" else 0
    if cl: u = np.repeat(np.floor(u.min(1, keepdims=True) + 0.6 + 1e-3) + 1.5, 3, axis=1)                          # el centro de su cuadradito de 3 × 3
    u[..., 0] = (u[..., 0] + x) / W; u[..., 1] = 1.0 - (u[..., 1] + y) / H; G.setdefault((k, int(nom[t][1]), cl), []).append((v, u))
cab = []; dat = b""
for (k, c, cl), L in sorted(G.items()): v = np.concatenate([a for a, _ in L]).astype("<f4"); u = np.concatenate([b for _, b in L]).astype("<f4"); cab.append({"pagina": k, "celda": c, "clase": cl, "n": len(v), "off": len(dat)}); dat += v.tobytes() + u.tobytes()
j = json.dumps({"mapa": MAPA, "semilla": int(Z["semilla"]), "paginas": info, "grupos": cab}).encode(); j += b" " * (-len(j) % 4)
open(os.path.join(DST, MAPA + "_malla.bin"), "wb").write(struct.pack("<I", len(j)) + j + dat); print("LISTO", MAPA, len(pags), "páginas", sum(g["n"] for g in cab), "triángulos", len(cab), "grupos", flush=True)
