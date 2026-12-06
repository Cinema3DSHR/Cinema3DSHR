#!/usr/bin/env python3
"""Une los mosaicos renderizados en paralelo (cada uno con margen) en la imagen completa de su capa y nivel: recorta el núcleo de cada mosaico
(sin el margen, donde el denoise no tiene vecinos) y lo pega en su lugar. Los renders sin mosaicos (sobre-capas) se copian tal cual.
Uso: compose_tiles.py <carpeta con mosaicos .png/.json> <carpeta de salida>"""
import collections, glob, json, os, re, shutil, sys
from PIL import Image

src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
groups = collections.defaultdict(list)
for j in glob.glob(os.path.join(src, "**", "*_t[0-9][0-9].json"), recursive=True):
    key = re.sub(r"_t\d\d\.json$", "", os.path.basename(j))
    groups[key].append(j)
for key, js in sorted(groups.items()):
    meta0 = json.load(open(js[0]))
    canvas = Image.new("RGBA", (meta0["tier_w"], meta0["tier_h"]), (0, 0, 0, 0))
    n = 0
    for j in js:
        m = json.load(open(j))
        im = Image.open(j[:-5] + ".png").convert("RGBA")
        a, c, b, d = m["rect"]
        x0, y0, x1, y1 = m["core"]
        canvas.paste(im.crop((x0 - a, y0 - c, x1 - a, y1 - c)), (x0, y0))
        n += 1
    esperado = meta0["cols"] * meta0["rows"]
    print(key, "%d/%d mosaicos" % (n, esperado), canvas.size)
    if n != esperado:
        sys.exit("FALTAN MOSAICOS en " + key)
    canvas.save(os.path.join(dst, key + ".png"), optimize=True)
for p in glob.glob(os.path.join(src, "**", "T[0-9]_*.png"), recursive=True):
    if not re.search(r"_t\d\d\.png$", p):
        shutil.copy(p, os.path.join(dst, os.path.basename(p)))
        print("copiado", os.path.basename(p))
