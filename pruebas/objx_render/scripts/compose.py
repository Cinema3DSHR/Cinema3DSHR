#!/usr/bin/env python3
"""Recompone las capas renderizadas por Blender en los recursos de Godot (game/experiments/objetivo_x/textures + data/layers.json).
Panorama (T0): city_background → city_midground → target_interior → target_building → foreground (todas del mismo cuadro 3200×1440).
Los otros niveles (T1 edificio, T2 azotea, T3 ventana) son renders directos «full». Sobre-capas pequeñas (azotea delante de los guardias,
marco de la ventana delante del objetivo) se recortan a su caja con transparencia.
Uso:  python3 compose.py [carpeta_renders] [carpeta_salida_godot]  (necesita Pillow)"""
import json, os, sys
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
R = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "renders")
G = sys.argv[2] if len(sys.argv) > 2 else os.path.abspath(os.path.join(ROOT, "..", "..", "..", "game", "experiments", "objetivo_x"))
cal = json.load(open(os.path.join(ROOT, "cameras", "calibracion.json")))
os.makedirs(os.path.join(G, "textures"), exist_ok=True)
os.makedirs(os.path.join(G, "data"), exist_ok=True)

def have(n): return os.path.exists(os.path.join(R, n))
def open_rgba(n): return Image.open(os.path.join(R, n)).convert("RGBA")

out = {"tiers": {}, "nota": "generado por blender/scripts/compose.py"}
for tid, t in cal["niveles"].items():
    base = None
    if tid == "T0" and have("T0_bg.png"):
        base = open_rgba("T0_bg.png")
        base.putalpha(255)
        for part in ("T0_mid.png", "T0_interior.png", "T0_building.png", "T0_fg.png"):
            if have(part):
                base = Image.alpha_composite(base, open_rgba(part))
    elif have("%s_full.png" % tid):
        base = open_rgba("%s_full.png" % tid)
    if base is None:
        print("falta el nivel", tid)
        continue
    bf = "base_%s.png" % tid
    base.convert("RGB").save(os.path.join(G, "textures", bf), optimize=True)
    td = {"base": bf, "cx": t["cx"], "cy": t["cy"], "rw": t["rw"], "rh": t["rh"], "M": t["M"], "zoom_max": t["zoom_max"], "px_w": base.width, "px_h": base.height, "overlays": {}}
    for key in ("roof_front", "win_front"):
        n = "%s_%s.png" % (tid, key)
        if not have(n):
            continue
        im = open_rgba(n)
        a = im.getchannel("A").point(lambda v: 255 if v > 2 else 0)
        bb = a.getbbox()
        if not bb:
            continue
        crop = im.crop(bb)
        f = "%s_%s.png" % (key, tid)
        crop.save(os.path.join(G, "textures", f), optimize=True)
        td["overlays"][key] = {"file": f, "x": bb[0], "y": bb[1], "w": crop.width, "h": crop.height}
    out["tiers"][tid] = td
    print(tid, base.size, list(td["overlays"].keys()))
json.dump(out, open(os.path.join(G, "data", "layers.json"), "w"), indent=1)
# calibración y cajas para Godot
import shutil
shutil.copy(os.path.join(ROOT, "cameras", "calibracion.json"), os.path.join(G, "data", "calibracion.json"))
shutil.copy(os.path.join(ROOT, "cameras", "ciudad_cajas.json"), os.path.join(G, "data", "ciudad_cajas.json"))
# entregables con los nombres pedidos
for src, dst in (("T0_bg.png", "city_background.png"), ("T0_mid.png", "city_midground.png"), ("T0_building.png", "target_building.png"),
                 ("T0_interior.png", "target_interior.png"), ("T0_fg.png", "foreground.png")):
    if have(src):
        shutil.copy(os.path.join(R, src), os.path.join(R, dst))
print("OK")
