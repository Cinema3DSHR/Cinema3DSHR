"""ARTE DE PRESENTACIÓN · baja de Poly Haven (CC0) lo que usa arte.py: texturas 2K (color, relieve, rugosidad) con su tamaño real y sus promedios, cielos
HDRI y modelos de plantas. No se guardan en el repositorio (el flujo los cachea). Uso: python3 texturas.py <carpeta> [toma …] [--previa]"""
import json, os, sys, time, urllib.request
TEX = {   # papel → ids en orden de preferencia
    "hormigon": ["concrete_wall_008", "concrete_wall_003", "concrete_floor_02"], "losa": ["concrete_floor_worn_001", "concrete_floor_02"], "metal": ["metal_plate", "blue_metal_plate"], "oxido": ["rusty_metal_02", "rusty_metal"],
    "pintura": ["blue_metal_plate", "green_metal_rust"], "chapa": ["corrugated_iron", "rusty_metal_sheet"], "sacos": ["hessian_230", "hessian_380"], "lona": ["rough_linen", "fabric_pattern_07", "hessian_380"],
    "madera": ["weathered_planks", "old_planks_02", "brown_planks_03"], "tierra": ["brown_mud_leaves_01", "brown_mud_03", "dirt_floor"], "terreno": ["forrest_ground_01", "forest_ground_04", "brown_mud_leaves_01"], "roca": ["rock_face", "rock_wall_08", "rock_04"],
    "ripio": ["gravel_floor", "gravel_ground_01", "ganges_river_pebbles"], "adobe": ["clay_plaster", "worn_mossy_plasterwall", "beige_wall_001"], "canon": ["rock_face_03", "cliff_side", "rock_face"], "arena": ["aerial_beach_01", "sand_01", "coast_sand_01", "dry_riverbed_rock"],
}
UA = {"User-Agent": "estudio-arte/1.0"}
def leer(u):
    for i in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(3 * (i + 1))
        except Exception: time.sleep(3 * (i + 1))
    raise SystemExit("no responde " + u)
def bajar(u, r):
    if os.path.exists(r) and os.path.getsize(r) > 1000: return
    os.makedirs(os.path.dirname(r), exist_ok=True)
    for i in range(5):
        try:
            d = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read(); open(r + ".x", "wb").write(d); os.replace(r + ".x", r); return
        except Exception as e: print("reintento", u, e); time.sleep(4 * (i + 1))
    raise SystemExit("no se pudo bajar " + u)
def main():
    A = [a for a in sys.argv[1:] if not a.startswith("--")]; previa = "--previa" in sys.argv; dst = A[0]; os.makedirs(dst, exist_ok=True); from PIL import Image, ImageStat
    tomas = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "arte.json"))); q = A[1:] or list(tomas); res = "1k" if previa else "2k"; info = {}
    for papel, ids in TEX.items():
        for pid in ids:
            f = leer("https://api.polyhaven.com/files/" + pid)
            if not f or "Diffuse" not in f: continue
            i = leer("https://api.polyhaven.com/info/" + pid); mapas = {"diff": "Diffuse", "disp": "Displacement", "rough": "Rough"}
            for s, k in mapas.items(): bajar(f[k][res]["jpg"]["url"], os.path.join(dst, f"{pid}_{s}.jpg"))
            def med(s): return ImageStat.Stat(Image.open(os.path.join(dst, f"{pid}_{s}.jpg")).convert("RGB")).mean
            l = [((x / 255 + 0.055) / 1.055) ** 2.4 for x in med("diff")]; dim = i.get("dimensions") or [2000, 2000]
            info[papel] = {"id": pid, "mm": [float(dim[0]), float(dim[1])], "gris": round(0.2126 * l[0] + 0.7152 * l[1] + 0.0722 * l[2], 4), "rug": round(med("rough")[0] / 255, 3), "autores": list((i.get("authors") or {}).keys())}; print(papel, info[papel]); break
        else: raise SystemExit("ninguna textura para " + papel)
    json.dump(info, open(os.path.join(dst, "texturas.json"), "w"), indent=1)
    for t in q:
        T = tomas[t]; h = T["cielo"].get("hdri")
        if h:
            f = leer("https://api.polyhaven.com/files/" + h)["hdri"]
            bajar(f["2k"]["hdr"]["url"], os.path.join(dst, "cielos", h + ".chico.hdr"))
            if not previa: bajar(f["8k" if "8k" in f else "4k"]["hdr"]["url"], os.path.join(dst, "cielos", h + ".hdr"))
        ms = (T.get("arboles") or {}).get("modelos", []) + [m for a in T.get("siembras", []) for m in a["modelos"]]
        for m in ms:
            b = leer("https://api.polyhaven.com/files/" + m)["blend"]["1k"]["blend"]; d = os.path.join(dst, "modelos", m); bajar(b["url"], os.path.join(d, m + "_1k.blend"))
            for r, x in b["include"].items(): bajar(x["url"], os.path.join(d, r))
if __name__ == "__main__": main()
