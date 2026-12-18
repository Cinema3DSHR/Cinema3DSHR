"""Decide qué ZONAS hay que volver a hornear comparando el mapa nuevo con el de la última horneada (pedido del dueño: no rehacer todo).
Una zona se rehace si cambió algo (pieza o luz) que la toca: dentro de su rectángulo, en su nivel, ensanchado MARGEN m (la luz rebota a las vecinas).
Si cambió la lista de ambientes (otro reparto de zonas), se rehace todo.
Uso: python3 plan_zonas.py base.json nuevo.json [margen]  →  imprime un JSON {"rehacer": [...], "reusar": [...], "motivo": "..."}"""
import json, math, sys
base, nuevo = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
MARGEN = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
ALTO_N = float(nuevo.get("alto_nivel", 4.6))

def zonas(S):
    Z = []
    for k, a in enumerate(S["ambientes"]):
        x0, z0, x1, z1 = a["rect"]; area = (x1 - x0) * (z1 - z0); n = 3 if area > 150 else (2 if area > 70 else 1)
        for i in range(n):
            if x1 - x0 >= z1 - z0: r = [x0 + (x1 - x0) * i / n, z0, x0 + (x1 - x0) * (i + 1) / n, z1]
            else: r = [x0, z0 + (z1 - z0) * i / n, x1, z0 + (z1 - z0) * (i + 1) / n]
            Z.append({"id": "z%02d" % k + ("" if n == 1 else "_%d" % (i + 1)), "rect": r, "y": float(a["y"])})
    return Z
def clave(o): return json.dumps({k: v for k, v in o.items() if k != "g"}, sort_keys=True, separators=(",", ":"))      # "g" = número de mueble (no cambia la imagen)
ZB, ZN = zonas(base), zonas(nuevo)
if [(z["id"], z["rect"], z["y"]) for z in ZB] != [(z["id"], z["rect"], z["y"]) for z in ZN]:
    print(json.dumps({"rehacer": [z["id"] for z in ZN], "reusar": [], "motivo": "cambió el reparto de zonas"})); sys.exit(0)
cambios = []        # (x0, z0, x1, z1, y0, y1)
def caja(p):
    cx, cz = p["c"]; w, h, d = p["t"]; r = math.radians(p.get("rot", 0)); cs, sn = abs(math.cos(r)), abs(math.sin(r))
    ex, ez = (w * cs + d * sn) / 2, (w * sn + d * cs) / 2
    return (cx - ex, cz - ez, cx + ex, cz + ez, p["y0"], p["y0"] + h)
for campo in ("partes", "pisos", "luces"):
    A = {clave(p) for p in base[campo]}; B = {clave(p) for p in nuevo[campo]}
    for k in (A ^ B):
        p = json.loads(k)
        if campo == "partes": cambios.append(caja(p))
        elif campo == "pisos": cambios.append((p["x"], p["z"], p["x"] + p["w"], p["z"] + p["d"], p["y"] - 0.5, p["y"] + 0.5))
        else: cambios.append((p["c"][0] - p.get("rango", 8) * 0.5, p["c"][1] - p.get("rango", 8) * 0.5, p["c"][0] + p.get("rango", 8) * 0.5, p["c"][1] + p.get("rango", 8) * 0.5, p["y"] - 1, p["y"] + 1))
rehacer = []
for z in ZN:
    x0, z0, x1, z1 = z["rect"]; y0, y1 = z["y"] - 0.3, z["y"] + ALTO_N
    for (a, b, c, d, ya, yb) in cambios:
        if a < x1 + MARGEN and c > x0 - MARGEN and b < z1 + MARGEN and d > z0 - MARGEN and ya < y1 and yb > y0:
            rehacer.append(z["id"]); break
print(json.dumps({"rehacer": rehacer, "reusar": [z["id"] for z in ZN if z["id"] not in rehacer],
                  "motivo": f"{len(cambios)} cambios; margen {MARGEN} m"}))
