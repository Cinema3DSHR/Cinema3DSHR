"""PLATAFORMA PETROLERA · baja de Poly Haven (CC0) las texturas que usa petrolera.py (color + desplazamiento a 1K y el tamaño real en
mm). Para cada papel prueba varios ids en orden y usa el primero que existe. No se guardan en el repositorio (el flujo las cachea).
Uso: python3 texturas.py <carpeta>"""
import json, os, sys, urllib.request
TEX = {   # papel → ids de Poly Haven, en orden de preferencia
    "pintada": ["blue_metal_plate", "green_metal_rust", "rusty_painted_metal"],
    "piso": ["metal_plate_02", "metal_plate", "rusty_metal_02"],
    "oxido": ["rust_coarse_01", "rusty_metal_02", "rusty_painted_metal"],
    "hormigon": ["concrete_wall_008", "concrete_wall_006"],
}
UA = {"User-Agent": "estudio-hornear/1.0"}
def leer(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))
def bajar(url, ruta):
    if os.path.exists(ruta) and os.path.getsize(ruta) > 1000: return
    for i in range(4):
        try:
            open(ruta, "wb").write(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()); return
        except Exception as e:
            print("reintento", url, e)
    raise SystemExit("no se pudo bajar " + url)
def main(dst):
    os.makedirs(dst, exist_ok=True); info = {}
    for papel, ids in TEX.items():
        for pid in ids:
            try:
                f = leer("https://api.polyhaven.com/files/" + pid); i = leer("https://api.polyhaven.com/info/" + pid)
                bajar(f["Diffuse"]["1k"]["jpg"]["url"], os.path.join(dst, pid + "_diff.jpg"))
                dd = f["Displacement"]["1k"]
                bajar(dd["png"]["url"] if "png" in dd else dd["jpg"]["url"], os.path.join(dst, pid + "_disp.png"))
            except SystemExit: raise
            except Exception as e:
                print("no está", pid, e); continue
            dim = i.get("dimensions") or [1000, 1000]
            try:                                            # gris medio de la foto (lineal): el color lo pone el juego
                from PIL import Image; import numpy as np
                g_ = np.asarray(Image.open(os.path.join(dst, pid + "_diff.jpg")).convert("RGB")).astype("float32") / 255.0
                gris = float(((g_ ** 2.2) @ np.array([0.2126, 0.7152, 0.0722], dtype="float32")).mean())
            except ImportError: gris = 0.25
            info[papel] = {"gris": round(gris, 4), "id": pid, "mm": [float(dim[0]), float(dim[1])], "autores": list((i.get("authors") or {}).keys())}
            print(papel, pid, dim); break
        if papel not in info: raise SystemExit("ninguna textura para " + papel)
    json.dump(info, open(os.path.join(dst, "texturas.json"), "w"), indent=1)
if __name__ == "__main__":
    main(sys.argv[1])
