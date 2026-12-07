#!/usr/bin/env python3
"""Descarga texturas PBR CC0 de Poly Haven (diffuse, normal GL, AO/rugosidad/metal 'arm') a una carpeta, con registro de procedencia.
Uso: fetch_textures.py <carpeta> [2k|4k]   (sin credenciales; licencia CC0: https://polyhaven.com/license)"""
import json, sys, urllib.request, pathlib, hashlib, time
UA = {"User-Agent": "texture-fetch/1.0 (CC0 PBR textures)"}
def _open(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60)
OUT = pathlib.Path(sys.argv[1]); RES = sys.argv[2] if len(sys.argv) > 2 else "2k"
SET = {  # material del mapa -> textura de Poly Haven
    "plaster": "painted_plaster_wall", "plaster2": "beige_wall_002", "paint": "beige_wall_001",
    "plank": "plank_flooring_04", "plank2": "herringbone_parquet", "plank3": "dark_planks",
    "tilef": "large_floor_tiles_02", "tilef2": "marble_01", "tilef3": "blue_floor_tiles_01",
    "carpet": "dirty_carpet", "stone": "old_stone_wall_02", "concrete": "concrete_wall_004", "floor_concrete": "smooth_concrete_floor",
    "metal": "metal_plate", "sheet": "corrugated_iron_02", "asphalt": "asphalt_02", "grass": "grass_ground", "dirt": "brown_mud_dry",
}
def get(url, dest):
    for k in range(3):
        try:
            with _open(url) as r: dest.write_bytes(r.read()); return True
        except Exception as e: time.sleep(2)
    return False
prov = {}
OUT.mkdir(parents=True, exist_ok=True)
for mat, tex in SET.items():
    d = OUT / tex
    if (d / "diff.jpg").exists(): prov[mat] = tex; continue
    d.mkdir(exist_ok=True)
    try: info = json.load(_open(f"https://api.polyhaven.com/files/{tex}"))
    except Exception as e: print("sin ficha", tex, e); continue
    for key, name in (("Diffuse", "diff"), ("nor_gl", "nor"), ("arm", "arm"), ("Rough", "rough"), ("AO", "ao")):
        try: u = info[key][RES]["jpg"]["url"]
        except KeyError: continue
        ok = get(u, d / f"{name}.jpg")
        print(("ok  " if ok else "FALLA"), tex, name)
    prov[mat] = tex
(OUT / "procedencia.json").write_text(json.dumps({"fuente": "Poly Haven (https://polyhaven.com)", "licencia": "CC0 (dominio público)", "resolucion": RES, "materiales": prov}, indent=1, ensure_ascii=False))
print("listo:", len(prov), "materiales")
