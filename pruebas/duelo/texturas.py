"""DUELO · baja las texturas reales (Poly Haven, CC0) que usa puesto.py: color + desplazamiento a 1K y el tamaño real
(mm) de cada una, para proyectarlas a escala verdadera. No se guardan en el repositorio (el flujo las cachea).
Uso: python3 texturas.py <carpeta>"""
import json, os, sys, urllib.request
TEX = {   # papel → id de Poly Haven
    "sacos": "hessian_230", "hesco": "hessian_380", "lona": "hessian_380", "madera": "weathered_planks",
    "metal": "rusty_painted_metal", "chapa": "corrugated_iron_02", "hormigon": "concrete_wall_008",
    "roca": "rock_boulder_dry", "tierra": "brown_mud_rocks_01", "suelo": "dry_ground_rocks", "pasto": "leafy_grass",
    "red": "forest_leaves_02",
}
def bajar(url, ruta):
    if os.path.exists(ruta) and os.path.getsize(ruta) > 1000: return
    rq = urllib.request.Request(url, headers={"User-Agent": "estudio-hornear/1.0"})
    for i in range(4):
        try:
            open(ruta, "wb").write(urllib.request.urlopen(rq, timeout=60).read()); return
        except Exception as e:
            print("reintento", url, e)
    raise SystemExit("no se pudo bajar " + url)
def main(dst):
    os.makedirs(dst, exist_ok=True); info = {}
    for papel, pid in TEX.items():
        if pid in info.values() and os.path.exists(os.path.join(dst, pid + "_diff.jpg")):
            pass
        f = json.load(urllib.request.urlopen(urllib.request.Request("https://api.polyhaven.com/files/" + pid, headers={"User-Agent": "estudio-hornear/1.0"}), timeout=60))
        i = json.load(urllib.request.urlopen(urllib.request.Request("https://api.polyhaven.com/info/" + pid, headers={"User-Agent": "estudio-hornear/1.0"}), timeout=60))
        bajar(f["Diffuse"]["1k"]["jpg"]["url"], os.path.join(dst, pid + "_diff.jpg"))
        bajar(f["Displacement"]["1k"]["png"]["url"] if "png" in f["Displacement"]["1k"] else f["Displacement"]["1k"]["jpg"]["url"], os.path.join(dst, pid + "_disp.png"))
        dim = i.get("dimensions") or [1000, 1000]
        info[papel] = {"id": pid, "mm": [float(dim[0]), float(dim[1])], "autores": list((i.get("authors") or {}).keys())}
        print(papel, pid, dim)
    json.dump(info, open(os.path.join(dst, "texturas.json"), "w"), indent=1)
if __name__ == "__main__":
    main(sys.argv[1])
