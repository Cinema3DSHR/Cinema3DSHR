"""TORRE (copia de pruebas/duelo/empaquetar.py: prefijo «torre», teselas no cuadradas, zona 0 = fachada, 1 = azotea) · junta las teselas horneadas (duelo_t<i>_<j>.png + .json, una por máquina) en POCAS páginas de textura
(4096 × 4096): en el juego cada puesto se dibuja con 1 malla por página (pocos dibujos en el Mali-G57) y los dos puestos
comparten las mismas mallas y texturas. Las UV de cada tesela se corren a su lugar en la página.
Páginas POR ZONA (ronda 2): las teselas se agrupan en 4 zonas del puesto (frente/fondo × izquierda/derecha) y cada zona va
en sus propias páginas: con la mira puesta, el juego descarta las mallas de la zona que queda detrás de la cámara.
Uso: python3 empaquetar.py <carpeta_teselas> <salida> [lado_pagina]"""
import json, os, sys, glob
from PIL import Image

SRC, DST = sys.argv[1], sys.argv[2]
LADO = int(sys.argv[3]) if len(sys.argv) > 3 else 4096
PAD = 8                                       # borde repetido alrededor de cada tesela (los mipmaps no mezclan vecinas)
os.makedirs(DST, exist_ok=True)
teselas = []
for js in sorted(glob.glob(os.path.join(SRC, "torre_[tf]*.json"))):
    d = json.load(open(js)); png = js[:-5] + ".png"
    if not os.path.exists(png): print("aviso: falta", png); continue
    im = Image.open(png).convert("RGB")
    if d["tesela"].startswith("f"):
        # franja de la fachada: se recortan las columnas negras de los bordes (ahí ya no hay pared: no se dibuja nada)
        import numpy as np
        a_ = np.asarray(im).astype(np.float32).mean(axis=(0, 2)); llenas = np.nonzero(a_ > 6.0)[0]
        c0, c1 = (int(llenas[0]), int(llenas[-1]) + 1) if len(llenas) else (0, im.size[0])
        if c0 > 0 or c1 < im.size[0]:
            W = im.size[0]; m = d["malla"]; v = m["v"]; uv = m["uv"]
            xs = [v[k] for k in range(0, len(v), 3)]; xa, xb = min(xs), max(xs)
            na, nb = xa + (xb - xa) * c0 / W, xa + (xb - xa) * c1 / W
            for k in range(0, len(v), 3):
                v[k] = round(na if abs(v[k] - xa) < 1e-4 else nb, 4)
            for k in range(0, len(uv), 2):
                uv[k] = 0.0 if uv[k] < 0.5 else 1.0
            im = im.crop((c0, 0, c1, im.size[1])); print("recorte", d["tesela"], c0, c1, "de", W)
    teselas.append((d, im))
FILA_FRENTE = int(os.environ.get("FILA_FRENTE", "4"))     # filas j >= esta = frente del puesto (hacia el otro puesto)
def zona(nombre):
    return 0 if nombre.startswith("f") else 1
teselas.sort(key=lambda t: (zona(t[0]["tesela"]), -t[1].size[1]))
paginas = []                                   # cada una: {"img", "x", "y", "fila", "v", "uv", "teselas"}
def nueva():
    p = {"img": Image.new("RGB", (LADO, LADO), (0, 0, 0)), "x": 0, "y": 0, "fila": 0, "v": [], "uv": [], "teselas": [], "zona": zona_actual, "ancho": 0}
    paginas.append(p); return p
def lugar(w, h):
    for p in paginas:
        if p["zona"] != zona_actual: continue
        if p["x"] + w > LADO:
            p["x"] = 0; p["y"] += p["fila"]; p["fila"] = 0
        if p["y"] + h <= LADO and p["x"] + w <= LADO:
            return p
    return nueva()
semilla = None
zona_actual = -1
for d, im in teselas:
    zona_actual = zona(d["tesela"])
    n, nh = im.size; w = n + PAD * 2; hh = nh + PAD * 2
    if w > LADO or hh > LADO: raise SystemExit("tesela más grande que la página: " + d["tesela"])
    p = lugar(w, hh)
    if p["x"] + w > LADO: p["x"] = 0; p["y"] += p["fila"]; p["fila"] = 0
    x0, y0 = p["x"] + PAD, p["y"] + PAD
    # borde: se estira el filo de la tesela PAD píxeles para afuera
    big = im.resize((w, hh), Image.NEAREST)
    p["img"].paste(big, (p["x"], p["y"])); p["img"].paste(im, (x0, y0))
    m = d["malla"]; uv = m["uv"]
    p["v"].extend(m["v"])
    for k in range(0, len(uv), 2):
        p["uv"].extend((round((x0 + uv[k] * n) / LADO, 6), round((y0 + uv[k + 1] * nh) / LADO, 6)))
    p["teselas"].append(d["tesela"]); semilla = d.get("semilla", semilla)
    p["x"] += w; p["fila"] = max(p["fila"], hh); p["ancho"] = max(p["ancho"], p["x"])
info = {"semilla": semilla, "lado": LADO, "paginas": []}
for k, p in enumerate(paginas):
    # la página se recorta a lo usado, en múltiplos de 64 (GLES3 acepta texturas no potencia de 2 con mipmaps)
    alto = p["y"] + p["fila"]
    h = min(LADO, -(-alto // 64) * 64)
    wu = min(LADO, -(-p["ancho"] // 64) * 64)
    img = p["img"].crop((0, 0, wu, h))
    p["uv"] = [round(u * LADO / wu, 6) if i % 2 == 0 else round(u * LADO / h, 6) for i, u in enumerate(p["uv"])]
    img.save(os.path.join(DST, f"torre_pag{k}.webp"), "WEBP", quality=90, method=6)
    json.dump({"semilla": semilla, "pagina": k, "teselas": p["teselas"], "malla": {"v": p["v"], "uv": p["uv"]}},
              open(os.path.join(DST, f"torre_pag{k}.json"), "w"), separators=(",", ":"))
    info["paginas"].append({"pagina": k, "zona": p["zona"], "ancho": wu, "alto": h, "teselas": len(p["teselas"]), "triangulos": len(p["v"]) // 9})
    print("página", k, "zona", p["zona"], wu, "×", h, len(p["teselas"]), "teselas", len(p["v"]) // 9, "triángulos")
json.dump(info, open(os.path.join(DST, "torre_horneado.json"), "w"), indent=1)
