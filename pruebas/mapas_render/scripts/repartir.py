#!/usr/bin/env python3
"""Reparte los trabajos de render entre N máquinas (lotes) equilibrando el costo (píxeles renderizados con margen).
Cada trabajo cae en UN solo lote (nunca dos máquinas hacen el mismo mosaico). Salida: lotes.json y, con --matriz, la matriz de GitHub Actions.
  python3 tools/mapas/repartir.py trabajos.json --max 60 [--salida lotes.json] [--matriz]"""
import argparse, json, sys

ap = argparse.ArgumentParser()
ap.add_argument("trabajos")
ap.add_argument("--max", type=int, default=60)
ap.add_argument("--salida", default="")
ap.add_argument("--matriz", action="store_true", help="imprime la matriz JSON compacta para fromJSON()")
ap.add_argument("--filtro", default="", help="subcadena: sólo trabajos cuyo id la contenga (p. ej. .noche.L3.)")
a = ap.parse_args()
J = json.load(open(a.trabajos))
trab = [t for t in J["trabajos"] if a.filtro in t["id"]]


def costo(t):
    x0, y0, w, h = t["rect_px"]
    m = t["margen_px"]
    rw = min(t["nivel_ancho_px"], x0 + w + m) - max(0, x0 - m)
    rh = min(t["nivel_alto_px"], y0 + h + m) - max(0, y0 - m)
    return rw * rh


n = max(1, min(a.max, len(trab)))
lotes = [{"lote": "L%02d" % i, "costo": 0, "jobs": []} for i in range(n)]
for t in sorted(trab, key=lambda t: (-costo(t), t["id"])):
    b = min(lotes, key=lambda l: (l["costo"], l["lote"]))
    b["jobs"].append(t["id"])
    b["costo"] += costo(t)
asignados = [j for l in lotes for j in l["jobs"]]
assert len(asignados) == len(set(asignados)) == len(trab), "trabajo repetido o perdido en el reparto"
mx = max(l["costo"] for l in lotes)
mn = min(l["costo"] for l in lotes)
out = {"mapa": J["mapa"], "lotes": [l for l in lotes if l["jobs"]]}
if a.matriz:
    print(json.dumps([{"lote": l["lote"], "jobs": " ".join(l["jobs"]), "n": len(l["jobs"])} for l in out["lotes"]], separators=(",", ":")))
else:
    dest = a.salida or a.trabajos.replace("trabajos", "lotes")
    json.dump(out, open(dest, "w"), indent=1)
    print("OK %s: %d trabajos en %d lotes; costo máx/mín = %.2f (MP %.1f / %.1f)" % (dest, len(trab), len(out["lotes"]), mx / max(mn, 1), mx / 1e6, mn / 1e6))
