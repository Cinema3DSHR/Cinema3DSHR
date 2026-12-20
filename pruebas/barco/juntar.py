"""Une las franjas de cada foto (<foto>_f<k>.png, k = 0 arriba) y arma una hoja de 2 columnas con todas.
Uso: python3 juntar.py <carpeta_franjas> <salida_dir> <n_franjas>"""
import os, sys, re
from PIL import Image
src, dst, nf = sys.argv[1], sys.argv[2], int(sys.argv[3])
os.makedirs(dst, exist_ok=True)
fotos = {}
for n in os.listdir(src):
    m = re.match(r"(.+)_f(\d+)\.png$", n)
    if m: fotos.setdefault(m.group(1), {})[int(m.group(2))] = os.path.join(src, n)
orden = ["atardecer_ojo", "atardecer_mira", "atardecer_cubierta", "atardecer_costado"]
hechas = []
for f in sorted(fotos, key=lambda x: orden.index(x) if x in orden else 99):
    partes = fotos[f]
    falta = [k for k in range(nf) if k not in partes]
    if falta: print("AVISO", f, "faltan franjas", falta)
    ims = [Image.open(partes[k]).convert("RGB") for k in range(nf) if k in partes]
    W = max(i.width for i in ims); H = sum(i.height for i in ims)
    out = Image.new("RGB", (W, H)); y = 0
    for i in ims: out.paste(i, (0, y)); y += i.height
    out.save(os.path.join(dst, f + ".jpg"), quality=90); hechas.append(out); print(f, out.size)
if hechas:
    w, h = 960, 540; filas = (len(hechas) + 1) // 2
    hoja = Image.new("RGB", (w * 2, h * filas), (20, 20, 20))
    for i, im in enumerate(hechas):
        hoja.paste(im.resize((w, h)), ((i % 2) * w, (i // 2) * h))
    hoja.save(os.path.join(dst, "hoja.jpg"), quality=88)
