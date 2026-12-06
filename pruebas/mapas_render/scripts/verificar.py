#!/usr/bin/env python3
"""Verifica las teselas renderizadas contra el plan: están TODAS, ninguna de más, ninguna repetida, con el tamaño exacto del plan
y PNG válido. Escribe estado.json con el estado de cada trabajo (pendiente / listo / defectuoso / sobrante) y sha256.
  python3 tools/mapas/verificar.py <trabajos.json> <carpeta_de_teselas> [--salida estado.json]
Estructura esperada de la carpeta: <camara>/<variante>/L<n>/c<CC>_f<FF>.png (igual que el campo «archivo» del plan).
Sale con 1 si falta o sobra algo."""
import argparse, hashlib, json, os, struct, sys

ap = argparse.ArgumentParser()
ap.add_argument("trabajos")
ap.add_argument("carpeta")
ap.add_argument("--salida", default="")
a = ap.parse_args()
J = json.load(open(a.trabajos))


def png_dim(p):
    with open(p, "rb") as f:
        h = f.read(33)
    if h[:8] != b"\x89PNG\r\n\x1a\n" or h[12:16] != b"IHDR":
        return None
    return struct.unpack(">II", h[16:24])


esperados = {t["archivo"]: t for t in J["trabajos"]}
estado = {}
for arch, t in esperados.items():
    p = os.path.join(a.carpeta, arch)
    if not os.path.isfile(p):
        estado[t["id"]] = {"estado": "pendiente"}
        continue
    d = png_dim(p)
    w, h = t["rect_px"][2], t["rect_px"][3]
    if d is None or d != (w, h):
        estado[t["id"]] = {"estado": "defectuoso", "motivo": "tamaño %s, esperado %s" % (d, (w, h))}
        continue
    s = hashlib.sha256(open(p, "rb").read()).hexdigest()
    estado[t["id"]] = {"estado": "listo", "sha256": s, "bytes": os.path.getsize(p)}
sobrantes = []
for dp, _, fs in os.walk(a.carpeta):
    for f in fs:
        if f.endswith(".png"):
            rel = os.path.relpath(os.path.join(dp, f), a.carpeta).replace(os.sep, "/")
            if rel not in esperados:
                sobrantes.append(rel)
cuenta = {}
for v in estado.values():
    cuenta[v["estado"]] = cuenta.get(v["estado"], 0) + 1
out = {"mapa": J["mapa"], "total": len(esperados), "cuenta": cuenta, "sobrantes": sobrantes, "trabajos": estado}
dest = a.salida or os.path.join(a.carpeta, "estado.json")
json.dump(out, open(dest, "w"), indent=1)
print("verificadas: %s  sobrantes: %d  -> %s" % (cuenta, len(sobrantes), dest))
sys.exit(0 if cuenta.get("listo", 0) == len(esperados) and not sobrantes else 1)
