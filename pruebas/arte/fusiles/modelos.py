"""Baja de Poly Haven (CC0) las texturas y los modelos de las escenas del armero. Uso: python3 modelos.py <carpeta>"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from texturas import leer, bajar
TEX = ["wood_table_worn", "concrete_wall_007", "scuffed_cement", "metal_plate", "blue_metal_plate", "rubber_tiles", "dark_wood"]
MOD = ["bench_vice_01", "desk_lamp_arm_01", "metal_tool_chest", "ammo_box", "wooden_military_crate", "old_military_crate", "hanging_industrial_lamp", "small_oil_can_01",
       "metal_toolbox", "lubricant_spray", "combination_wrench", "caged_hanging_light"]
d = sys.argv[1]
for t in TEX:
    f = leer("https://api.polyhaven.com/files/" + t)
    for s, k in {"diff": "Diffuse", "rough": "Rough", "nor": "nor_gl"}.items():
        if k in f: bajar(f[k]["2k"]["jpg"]["url"], os.path.join(d, f"{t}_{s}.jpg"))
for m in MOD:
    f = leer("https://api.polyhaven.com/files/" + m)
    if not f or "gltf" not in f: print("AVISO no está", m); continue
    b = f["gltf"]["1k"]["gltf"]; r = os.path.join(d, "modelos", m); bajar(b["url"], os.path.join(r, m + ".gltf"))        # glTF: varios .blend de allá ya son de un Blender más nuevo
    for k, x in b["include"].items(): bajar(x["url"], os.path.join(r, k))
print("MODELOS listos")
