"""Junta los mosaicos renderizados y escribe el manifiesto (SHA-256 de cada PNG). Uso: ensamblar.py nivel.json carpeta_mosaicos tag"""
import sys, json, hashlib, pathlib
L = json.load(open(sys.argv[1])); d = pathlib.Path(sys.argv[2]); tag = sys.argv[3]
mo = L["mosaicos"]; falt = []; arch = {}
for f in range(mo["filas"]):
    for c in range(mo["cols"]):
        n = f"{mo['prefijo']}_{c}_{f}.png"; p = d / n
        if not p.exists(): falt.append(n); continue
        arch[n] = {"sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size, "col": c, "fila": f}
if falt:
    sys.exit("FALTAN mosaicos (no se rellenan): " + ", ".join(falt))
(d / "manifiesto.json").write_text(json.dumps({"tag": tag, "ppm": mo["ppm"], "tile_px": mo["tile_px"], "tile_m": mo["tile_m"], "rect": mo["rect"],
    "cols": mo["cols"], "filas": mo["filas"], "mosaicos": arch, "texturas": "Poly Haven CC0"}, indent=1))
print("manifiesto listo:", len(arch), "mosaicos")
