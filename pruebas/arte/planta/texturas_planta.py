"""PLANTA EJECUTIVA · baja de Poly Haven (CC0) las texturas de interior. Uso: python3 texturas_planta.py <carpeta>. Elige la primera que exista de cada lista."""
import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")); import texturas as T
from PIL import Image, ImageStat
TEX = {"hormigon": ["concrete_wall_008", "concrete_wall_003"], "losa": ["concrete_floor_02", "concrete_floor_worn_001"], "marmol": ["marble_01", "marble_tiles", "marble_mosaic_tiles"], "piso_madera": ["oak_veneer_01", "wood_floor", "laminate_floor_02", "wood_table_001"],
 "nogal": ["dark_wood", "walnut_veneer", "wood_table_001", "fine_grained_wood"], "cuero": ["brown_leather", "fabric_leather_01", "leather_red_02", "leather_white"], "tela": ["rough_linen", "poly_wool_herringbone", "fabric_pattern_07"], "alfombra": ["dirty_carpet", "wool_boucle", "hessian_230"],
 "papel_kraft": ["brown_cardboard", "cardboard", "hessian_380", "hessian_230"], "revoque": ["white_plaster_02", "painted_plaster_wall", "beige_wall_001"], "ladrillo": ["clay_block_wall", "red_brick_03", "brick_wall_001"], "metal": ["metal_plate", "blue_metal_plate"], "arena": ["sand_01", "aerial_beach_01", "brown_mud_03", "dirt_floor"]}
d = sys.argv[1]; os.makedirs(d, exist_ok=True); info = {}
for p, ids in TEX.items():
    for i in ids:
        f = T.leer("https://api.polyhaven.com/files/" + i)
        if not f or "Diffuse" not in f or "Displacement" not in f: continue
        q = T.leer("https://api.polyhaven.com/info/" + i)
        for s, k in (("diff", "Diffuse"), ("disp", "Displacement")): T.bajar(f[k]["2k"]["jpg"]["url"], os.path.join(d, f"{i}_{s}.jpg"))
        m = ImageStat.Stat(Image.open(os.path.join(d, i + "_diff.jpg")).convert("RGB")).mean; l = [((x / 255 + .055) / 1.055) ** 2.4 for x in m]; info[p] = {"id": i, "mm": q.get("dimensions") or [2000, 2000], "gris": round(.2126 * l[0] + .7152 * l[1] + .0722 * l[2], 4)}; print(p, info[p]); break
    else: print("sin textura:", p)
json.dump(info, open(os.path.join(d, "texturas.json"), "w"), indent=1)
