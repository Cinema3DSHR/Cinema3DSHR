"""Une las franjas de cada foto (<foto>_f<k>.png, k = 0 arriba) y arma una hoja con todas (fila por hora, columna por vista).
Uso: python3 juntar.py <carpeta_franjas> <salida_dir> <n_franjas>"""
import os, sys, re
from PIL import Image
src, dst, nf = sys.argv[1], sys.argv[2], int(sys.argv[3])
os.makedirs(dst, exist_ok=True)
fotos = {}
for n in os.listdir(src):
    m = re.match(r"(.+)_f(\d+)\.png$", n)
    if m: fotos.setdefault(m.group(1), {})[int(m.group(2))] = os.path.join(src, n)
hechas = {}
for f, partes in sorted(fotos.items()):
    falta = [k for k in range(nf) if k not in partes]
    if falta: print("AVISO", f, "faltan franjas", falta)
    ims = [Image.open(partes[k]).convert("RGB") for k in range(nf) if k in partes]
    W = max(i.width for i in ims); H = sum(i.height for i in ims)
    out = Image.new("RGB", (W, H)); y = 0
    for i in ims: out.paste(i, (0, y)); y += i.height
    out.save(os.path.join(dst, f + ".jpg"), quality=90); hechas[f] = out; print(f, out.size)
horas = [h for h in ("manana", "dia", "noche") if any(k.startswith(h + "_") for k in hechas)]
vistas = [v for v in ("mira", "ojo", "azotea") if any(k.endswith("_" + v) for k in hechas)]
if hechas:
    w, h = 640, 360; hoja = Image.new("RGB", (w * len(vistas), h * len(horas)), (20, 20, 20))
    for r, ho in enumerate(horas):
        for c, vi in enumerate(vistas):
            k = f"{ho}_{vi}"
            if k in hechas: hoja.paste(hechas[k].resize((w, h)), (c * w, r * h))
    hoja.save(os.path.join(dst, "hoja.jpg"), quality=88)
