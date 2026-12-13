"""Baja de Poly Haven (CC0) las texturas 1k del mapa C90: diff / nor (GL) / arm. Uso: python3 bajar_texturas.py"""
import json, os, sys, urllib.request
IDS = ["laminate_floor_02", "herringbone_parquet", "interior_tiles", "terrazzo_tiles", "white_stucco", "plastered_wall_02",
       "concrete_pavers", "leather_white", "rough_linen", "oak_veneer_01", "dark_wood", "wool_boucle", "fabric_pattern_05",
       "concrete_floor_02", "brown_planks_03", "grey_cartago_01"]
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "c90"}), timeout=60).read()
for i in IDS:
    d = os.path.join("tex", i); os.makedirs(d, exist_ok=True)
    try: F = json.loads(get(f"https://api.polyhaven.com/files/{i}"))
    except Exception as e: print("NO", i, e); continue
    for k, n in (("Diffuse", "diff"), ("nor_gl", "nor"), ("arm", "arm")):
        try: u = F[k]["1k"]["jpg"]["url"]
        except Exception: print("falta", i, k); continue
        p = os.path.join(d, n + ".jpg")
        if not os.path.exists(p): open(p, "wb").write(get(u))
    print("ok", i)
