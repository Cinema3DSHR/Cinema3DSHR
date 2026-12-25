"""Baja lo que usan los mapas (Poly Haven, CC0): texturas 1k, modelos glTF 1k y cielos HDR 2k, y dibuja los textos de los carteles.
Uso: python3 recursos.py mapa1.json [mapa2.json ...]   → recursos/{tex,modelos,hdri,textos}. Lo ya bajado no se repite."""
import hashlib, json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
AQUI = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(AQUI, "recursos"); sys.path.insert(0, AQUI)
from materiales import T, COL, CARTEL
MAPAS = [json.load(open(f)) for f in sys.argv[1:]]
UA = {"User-Agent": "prerender-tool/1.0"}
def lee(u):
    for k in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
        except Exception as e: err = e
    raise err
def baja(u, f):
    if os.path.exists(f) and os.path.getsize(f) > 0: return
    os.makedirs(os.path.dirname(f), exist_ok=True); d = lee(u); open(f + ".tmp", "wb").write(d); os.replace(f + ".tmp", f)
def textura(t):
    viejo = os.path.join(AQUI, "..", "hacienda", "tex", t)
    if os.path.exists(os.path.join(viejo, "diff.jpg")): return
    if all(os.path.exists(os.path.join(R, "tex", t, k + ".jpg")) for k in ("diff", "nor", "arm")): return
    j = json.loads(lee("https://api.polyhaven.com/files/" + t))
    for clave, k in (("Diffuse", "diff"), ("nor_gl", "nor"), ("arm", "arm")):
        if clave in j: baja(j[clave]["1k"]["jpg"]["url"], os.path.join(R, "tex", t, k + ".jpg"))
        else: print("aviso:", t, "sin", clave)
def modelo(m):
    d = os.path.join(R, "modelos", m)
    if os.path.exists(os.path.join(d, "listo")): return
    g = json.loads(lee("https://api.polyhaven.com/files/" + m))["gltf"]["1k"]["gltf"]
    baja(g["url"], os.path.join(d, m + ".gltf"))
    for k, v in g["include"].items(): baja(v["url"], os.path.join(d, k))
    open(os.path.join(d, "listo"), "w").write("1")
def hdri(h):
    f = os.path.join(R, "hdri", h + ".hdr")
    if os.path.exists(f): return
    baja(json.loads(lee("https://api.polyhaven.com/files/" + h))["hdri"]["2k"]["hdr"]["url"], f)
def clave_texto(p): return hashlib.md5("|".join([p["texto"], p.get("sub", "") or "", p["m"], p.get("tinta", ""), "%.2f" % (p["t"][0] / max(p["t"][1], 0.01) if p["s"] != "pintado" else p["t"][0] / p["t"][2])]).encode()).hexdigest()[:12]
def textos():
    """Cartel = imagen con fondo y texto. Marca o pintado = blanco sobre negro (se usa de máscara de pintura)."""
    from PIL import Image, ImageDraw, ImageFont
    F = os.path.join(AQUI, "fuente", "DejaVuSans-Bold.ttf"); d = os.path.join(R, "textos"); os.makedirs(d, exist_ok=True); n = 0
    def pone(dr, cad, W, H, y, alto, col, ancho=0.9):
        t = max(8, int(alto)); f = ImageFont.truetype(F, t); b = dr.textbbox((0, 0), cad, font=f)
        if b[2] - b[0] > W * ancho: t = max(8, int(t * W * ancho / (b[2] - b[0]))); f = ImageFont.truetype(F, t); b = dr.textbbox((0, 0), cad, font=f)
        dr.text((W / 2 - (b[0] + b[2]) / 2, y - (b[1] + b[3]) / 2), cad, font=f, fill=col)
    hechas = set()
    for S in MAPAS:
        for p in S["partes"]:
            if p.get("marca"):
                f = os.path.join(d, "marca_" + hashlib.md5((p["marca"] + "%.1f" % p.get("prop", 2.4)).encode()).hexdigest()[:12] + ".png")
                if f in hechas: continue                      # se redibuja siempre: la caché de Actions puede traer una versión vieja
                hechas.add(f); H = 512; W = int(H * p.get("prop", 2.4)); im = Image.new("L", (W, H), 0); dr = ImageDraw.Draw(im)
                pone(dr, p["marca"], W, H, H * 0.42, H * 0.24, 255, 0.72 if p.get("prop", 2.4) > 3 else 0.56)      # el corto lleva las puertas abiertas contra las puntas
                num = "XVU %06d %d" % (int(hashlib.md5(p["marca"].encode()).hexdigest()[:5], 16) % 999999, len(p["marca"]) % 10)
                f2 = ImageFont.truetype(F, int(H * 0.055)); nx = W * (0.72 if p.get("prop", 2.4) > 3 else 0.6); dr.text((nx, H * 0.13), num, font=f2, fill=255); dr.text((nx, H * 0.2), "22G1", font=f2, fill=255)
                for k, s in enumerate(("MAX GROSS 30480 KG", "TARE 2230 KG", "NET 28250 KG")): dr.text((W * 0.06, H * (0.72 + k * 0.05)), s, font=ImageFont.truetype(F, int(H * 0.034)), fill=200)
                im.save(f); n += 1; continue
            if p["s"] not in ("cartel", "pintado"): continue
            f = os.path.join(d, clave_texto(p) + ".png")
            if os.path.exists(f): continue
            w, h = p["t"][0], (p["t"][1] if p["s"] == "cartel" else p["t"][2]); H = 256 if h < 0.8 else 384; W = max(64, min(2048, int(H * w / h)))
            if p["s"] == "pintado": im = Image.new("L", (W, H), 0); pone(ImageDraw.Draw(im), p["texto"], W, H, H / 2, H * 0.86, 255, 0.96); im.save(f); n += 1; continue
            fo, ti = CARTEL.get(p["m"], CARTEL["cartel"]); c = lambda q: tuple(int(v * 255) for v in q)
            im = Image.new("RGB", (W, H), c(fo)); dr = ImageDraw.Draw(im); g = max(3, H // 40); dr.rectangle([g * 1.5, g * 1.5, W - g * 1.5, H - g * 1.5], outline=c(ti), width=g); sub = p.get("sub") or ""
            pone(dr, p["texto"], W, H, H * (0.40 if sub else 0.5), H * (0.42 if sub else 0.56), c(ti), 0.88)
            if sub: pone(dr, sub, W, H, H * 0.76, H * 0.2, c(ti), 0.88)
            im.save(f); n += 1
    print("textos nuevos:", n)
def dibujos():
    import dibujos as D
    D.todos(os.path.join(R, "dibujos"), sorted({p["dib"] for S in MAPAS for p in S["partes"] if p["s"] == "dib"}))
if __name__ == "__main__":
    ms = sorted({p["modelo"] for S in MAPAS for p in S["partes"] if p["s"] == "glb"} | {m for S in MAPAS for m in S.get("modelos_extra", [])}); usa = {p.get("m") for S in MAPAS for p in S["partes"]} | {f["m"] for S in MAPAS for f in S["pisos"]}
    falta = sorted(u for u in usa if u and u not in T and u not in COL and u not in CARTEL and u not in __import__("materiales").EMI and u not in __import__("materiales").VIDRIOS and u != "dib")
    if falta: print("FALTAN MATERIALES:", falta); sys.exit(1)
    ts = sorted({T[u][0] for u in usa if u in T}); hs = sorted({S["cielo"]["hdri"] for S in MAPAS if S.get("cielo")})
    with ThreadPoolExecutor(8) as ex:
        for l in (ex.map(textura, ts), ex.map(modelo, ms), ex.map(hdri, hs)): list(l)
    textos(); dibujos(); print(len(ts), "texturas ·", len(ms), "modelos ·", len(hs), "cielos")
