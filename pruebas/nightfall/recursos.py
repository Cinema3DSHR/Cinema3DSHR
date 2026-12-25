"""NIGHTFALL LAB · baja de Poly Haven (CC0) las texturas 1K y los seis muebles que usa modulos.py. No se guardan en el repositorio.
Uso: python3 recursos.py <carpeta>"""
import json, os, sys, time, urllib.request
TEX = ["terrazzo_tiles", "granite_tile", "beige_wall_001", "plastered_wall_04", "concrete_wall_008", "concrete_floor_02", "oak_veneer_03", "european_walnut_veneer_04", "poly_wool_herringbone", "concrete_tile_facade"]
MOD = ["modern_arm_chair_01", "mid_century_lounge_chair", "steel_frame_shelves_01", "drawer_cabinet", "cardboard_box_01", "modern_coffee_table_01", "modern_wooden_cabinet"]
UA = {"User-Agent": "estudio-arte/1.0"}
def abrir(u):
    for i in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=120).read()
        except Exception as e: print("reintento", u[-60:], e, flush=True); time.sleep(4 * (i + 1))
    raise SystemExit("no se pudo bajar " + u)
def bajar(u, r):
    if os.path.exists(r) and os.path.getsize(r) > 500: return
    os.makedirs(os.path.dirname(r), exist_ok=True); d = abrir(u); open(r + ".x", "wb").write(d); os.replace(r + ".x", r)
def main():
    D = sys.argv[1]; info = {}
    for t in TEX:
        f = json.loads(abrir("https://api.polyhaven.com/files/" + t)); i = json.loads(abrir("https://api.polyhaven.com/info/" + t))
        for s, k in {"diff": "Diffuse", "disp": "Displacement"}.items(): bajar(f[k]["1k"]["jpg"]["url"], os.path.join(D, f"{t}_{s}.jpg"))
        info[t] = [x / 1000 for x in (i.get("dimensions") or [2000, 2000])][:2]
    json.dump(info, open(os.path.join(D, "tam.json"), "w"))
    for m in MOD:
        b = json.loads(abrir("https://api.polyhaven.com/files/" + m))["blend"]["1k"]["blend"]; d = os.path.join(D, "modelos", m); bajar(b["url"], os.path.join(d, m + ".blend"))
        for r, x in b["include"].items(): bajar(x["url"], os.path.join(d, r))
    print("LISTO recursos", len(TEX), len(MOD))
if __name__ == "__main__": main()
