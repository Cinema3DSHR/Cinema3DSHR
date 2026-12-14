"""Baja de Poly Haven (CC0) las texturas 1k de la HACIENDA LA ROCA: diff / nor (GL) / arm. Las que ya tiene C90 se copian de ../c90/tex.
Uso (desde esta carpeta): python3 bajar_texturas.py"""
import json, os, shutil, urllib.request
C90 = ["laminate_floor_02", "herringbone_parquet", "interior_tiles", "terrazzo_tiles", "white_stucco", "plastered_wall_02",
       "concrete_pavers", "leather_white", "rough_linen", "oak_veneer_01", "dark_wood", "wool_boucle", "brown_planks_03"]
NUEVAS = ["garage_floor", "concrete_wall_008", "stone_tiles_02", "marble_01", "dry_ground_01", "gravel_floor_02", "cobblestone_floor_08",
          "wood_floor_deck", "medieval_blocks_02", "rock_face_03", "rock_wall_08", "dirt_floor", "weathered_brown_planks", "rough_wood",
          "rusty_metal_02", "aerial_rocks_02", "forrest_ground_01", "brick_wall_10"]
def get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "prerender"}), timeout=60).read()
for i in C90:
    if not os.path.isdir(os.path.join("tex", i)) and os.path.isdir(os.path.join("..", "c90", "tex", i)):
        shutil.copytree(os.path.join("..", "c90", "tex", i), os.path.join("tex", i))
for i in NUEVAS:
    d = os.path.join("tex", i); os.makedirs(d, exist_ok=True)
    try: F = json.loads(get(f"https://api.polyhaven.com/files/{i}"))
    except Exception as e: print("NO", i, e); continue
    for k, n in (("Diffuse", "diff"), ("nor_gl", "nor"), ("arm", "arm")):
        try: u = F[k]["1k"]["jpg"]["url"]
        except Exception: print("falta", i, k); continue
        p = os.path.join(d, n + ".jpg")
        if not os.path.exists(p): open(p, "wb").write(get(u))
    print("ok", i)
