"""PLATAFORMA PETROLERA · junta lo horneado por petrolera.py en pocas páginas para el juego (BVDueloPlataforma.aplicar_horneado):
página 0 = paredes y pisos lisos · página 1 = objetos + caras finas + parches de color de las barandas · página 2 = patas (PNG con
transparencia). Uso: python3 empaquetar.py <teselas> <salida> [lista_esperada.json]   (falla si falta un trabajo)"""
import json, os, sys, glob
from PIL import Image
SRC, DST = sys.argv[1], sys.argv[2]; LADO = 4096; PAD = 8; os.makedirs(DST, exist_ok=True)
if len(sys.argv) > 3:
    logs = "".join(open(f, errors="ignore").read() for f in glob.glob(os.path.join(SRC, "*.log")))
    falta = [t for t in json.load(open(sys.argv[3])) if not os.path.exists(os.path.join(SRC, f"petrolera_{t}.json")) and f"LISTO {t} vacía" not in logs]
    if falta: raise SystemExit("faltan trabajos: " + " ".join(falta))
T = {}
for js in glob.glob(os.path.join(SRC, "petrolera_*.json")): d = json.load(open(js)); T[d["tesela"]] = d
def png(t): return Image.open(os.path.join(SRC, f"petrolera_{t}.png"))
def zona(t): return 2 if t == "patas" else 0 if t[0] in "wp" else 1
BARANDA = [(236, 168, 66), (122, 82, 30), (206, 150, 68), (84, 55, 22), (192, 132, 46), (108, 74, 31)]      # +x −x +y −y +z −z (sol a +x)
semilla = next(iter(T.values()))["semilla"]; info = {"semilla": semilla, "lado": LADO, "paginas": []}
for z in range(3):
    lst = sorted([t for t in T if t != "r" and zona(t) == z], key=lambda t: -T[t]["atlas"][1])
    x = y = fila = 0; V, U, pega = [], [], []; pad = 0 if z == 2 else PAD
    for t in lst:
        im = png(t).convert("RGBA" if z == 2 else "RGB"); w, h = im.size
        if x + w + 2 * pad > LADO: x = 0; y += fila; fila = 0
        pega.append((t, im, x + pad, y + pad, w, h)); x += w + 2 * pad; fila = max(fila, h + 2 * pad)
    if z == 1:
        if x + 6 * 24 > LADO: x = 0; y += fila; fila = 0
        xr, yr = x, y; x += 6 * 24; fila = max(fila, 24)
    if y + fila > LADO: raise SystemExit(f"la zona {z} no entra en una página ({y + fila})")
    W = max(p[2] + p[4] + pad for p in pega); W = max(W, xr + 144) if z == 1 else W; W = -(-W // 64) * 64; H = -(-(y + fila) // 64) * 64
    pag = Image.new("RGBA" if z == 2 else "RGB", (W, H), (60, 48, 40, 0) if z == 2 else (60, 48, 40))
    for t, im, px, py, w, h in pega:
        if pad: pag.paste(im.resize((w + 2 * pad, h + 2 * pad), Image.NEAREST), (px - pad, py - pad))
        pag.paste(im, (px, py)); m = T[t]["malla"]; V += m["v"]
        U += [round((px + u * w) / W, 6) if i % 2 == 0 else round((py + u * h) / H, 6) for i, u in enumerate(m["uv"])]
    if z == 1 and "r" in T:
        for k, c in enumerate(BARANDA): pag.paste(c, (xr + k * 24, yr, xr + k * 24 + 24, yr + 24))
        m = T["r"]["malla"]; V += m["v"]
        for c in m["cara"]: U += [round((xr + c * 24 + 12) / W, 6), round((yr + 12) / H, 6)] * 3
    if z == 2: pag.save(os.path.join(DST, "petrolera_pag2.png"), optimize=True)
    else: pag.save(os.path.join(DST, f"petrolera_pag{z}.webp"), "WEBP", quality=90, method=6)
    json.dump({"semilla": semilla, "pagina": z, "malla": {"v": V, "uv": U}}, open(os.path.join(DST, f"petrolera_pag{z}.json"), "w"), separators=(",", ":"))
    info["paginas"].append({"pagina": z, "alfa": z == 2, "ancho": W, "alto": H, "triangulos": len(V) // 9}); print("página", z, W, "x", H, len(lst), "piezas", len(V) // 9, "triángulos")
json.dump(info, open(os.path.join(DST, "petrolera_horneado.json"), "w"), indent=1)
