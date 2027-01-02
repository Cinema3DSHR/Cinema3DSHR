"""PUENTE DEL CHASIS: en los fusiles de chasis (y los de cajón partido) el modelo dejaba luz entre el cajón, la culata y la empuñadura: de costado la empuñadura parecía flotar.
Agrega a <id>_base.glb el bloque que los une, en la misma superficie que el cajón (así toma su material, su apariencia y su desgaste), con las UV copiadas de una
zona lisa del costado del cajón: no hay que volver a hornear texturas.
Uso: python3 tools/rifle_builder/puente.py [--ver] [id…]    (repetirlo no agrega nada: el archivo queda marcado). Va después de build.py."""
import json, struct, sys, os, numpy as np
R = os.path.dirname(os.path.abspath(__file__)) + "/../../game/assets/rifles/"
VER = "--ver" in sys.argv
CT = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}; NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

def abrir(f):
    b = open(f, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; j = json.loads(b[20:20 + n]); o = 20 + n + 8; D = []
    for a in j["accessors"]:
        v = j["bufferViews"][a["bufferView"]]; D.append(np.frombuffer(b, CT[a["componentType"]], a["count"] * NC[a["type"]], o + v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, NC[a["type"]]).copy())
    return j, D

def guardar(f, j, D):
    bin_ = b""; vs = []
    for a, d in zip(j["accessors"], D):
        bin_ += b"\0" * (-len(bin_) % 4); r = d.astype(CT[a["componentType"]]).tobytes(); v = {"buffer": 0, "byteOffset": len(bin_), "byteLength": len(r)}
        viejo = j["bufferViews"][a["bufferView"]].get("target")
        if viejo: v["target"] = viejo
        a["bufferView"] = len(vs); a.pop("byteOffset", None); a["count"] = len(d); vs.append(v); bin_ += r
        if "min" in a: a["min"] = [float(x) for x in d.min(0)]; a["max"] = [float(x) for x in d.max(0)]
    bin_ += b"\0" * (-len(bin_) % 4); j["bufferViews"] = vs; j["buffers"] = [{"byteLength": len(bin_)}]; js = json.dumps(j, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
    open(f, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(js) + len(bin_)) + struct.pack("<I4s", len(js), b"JSON") + js + struct.pack("<I4s", len(bin_), b"BIN\0") + bin_)

def piezas(j, D):
    out = []
    for nd in j["nodes"]:
        if "mesh" not in nd: continue
        tr = np.array(nd.get("translation", [0, 0, 0]), float)
        for p in j["meshes"][nd["mesh"]]["primitives"]:
            v = D[p["attributes"]["POSITION"]] + tr; t = D[p["indices"]].reshape(-1, 3).astype(int); _, w = np.unique(np.round(v, 5), axis=0, return_inverse=True); w = w.ravel(); pa = list(range(w.max() + 1))
            def r(x):
                while pa[x] != x: pa[x] = pa[pa[x]]; x = pa[x]
                return x
            for a in w[t]:
                for q in a[1:]: pa[r(q)] = r(a[0])
            c = np.array([r(x) for x in w])
            for k in np.unique(c): out.append(dict(p=p, tr=tr, a=v[c == k].min(0), b=v[c == k].max(0), mat=j["materials"][p["material"]]["name"], t=t[c[t[:, 0]] == k], v=v))
    return out

def hull(P):
    P = sorted(set(map(tuple, P))); cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    def media(Q):
        h = []
        for q in Q:
            while len(h) > 1 and cr(h[-2], h[-1], q) <= 1e-12: h.pop()
            h.append(q)
        return h[:-1]
    return media(P) + media(P[::-1])

ENTEROS = {"psl", "svd_dragunov", "vss_vintorez", "zastava_m76"}          # culata de madera que ya abraza el cajón

def puente(id):
    if id in ENTEROS: return "culata de madera entera"
    f = R + f"{id}/{id}_base.glb"
    if not os.path.exists(f): return "sin modelo"
    j, D = abrir(f)
    if j["asset"].get("extras", {}).get("puente"): return "ya lo tiene"
    C = piezas(j, D); tam = lambda c: c["b"] - c["a"]
    g = [c for c in C if c["a"][1] < -0.03 and 0.03 < c["b"][1] < 0.06 and tam(c)[1] > 0.06 and tam(c)[2] < 0.10 and -0.04 < c["a"][2] < 0.05 and abs(c["a"][0] + c["b"][0]) < 0.004]
    if not g: return "empuñadura de una pieza con la culata"
    g = max(g, key=lambda c: tam(c).prod()); yg, z1 = g["b"][1], g["b"][2]
    caj = [c for c in C if c["a"][2] < -0.15 and -0.06 < c["b"][2] < z1 and c["b"][1] > yg + 0.015 and c["a"][1] < yg + 0.03 and tam(c)[0] > 0.028 and tam(c)[1] > 0.03]
    if not caj: return "sin cajón delante"
    caj = max(caj, key=lambda c: tam(c).prod()); zr, alto = caj["b"][2], caj["b"][1]
    if z1 - zr < 0.012: return f"el cajón ya cubre la empuñadura (cajón hasta {zr:+.3f}, empuñadura hasta {z1:+.3f})"
    cul = [c for c in C if c is not caj and c is not g and c["a"][2] > zr - 0.012 and c["a"][2] < 0.07 and tam(c)[2] > 0.09 and c["b"][1] > yg + 0.03 and c["a"][1] < 0.125 and tam(c)[0] > 0.02]
    zc = min((c["a"][2] for c in cul), default=zr + 0.006)
    # el cerrojo corre por arriba: el puente termina justo debajo
    cer = [c for c in C if "acero" in c["mat"] and c["a"][2] < zr < c["b"][2] + 0.01 and c["a"][1] > yg + 0.03 and abs(c["a"][0] + c["b"][0]) < 0.003 and 0.012 < tam(c)[0] < 0.06]
    top = min([alto - 0.003] + [c["a"][1] + 0.002 for c in cer]); zb = max(zc + 0.005, zr + 0.004); h = min(tam(caj)[0] / 2 * 0.93, 0.026)
    if top < yg + 0.012: return f"sin altura (tope {top:.3f}, empuñadura {yg:.3f})"
    pol = hull([(zr - 0.02, yg - 0.005), (z1 - 0.003, yg - 0.005), (z1 - 0.006, yg + 0.006), (min(zb, z1 - 0.004), yg + 0.6 * (top - yg)), (zb, top), (zr - 0.02, top)] + ([(zb, yg + 0.6 * (top - yg))] if zb > z1 - 0.004 else []))
    # UV: el mismo pedazo de costado, corrido hacia adelante
    T = []; v, prim = caj["v"], caj["p"]; uv = D[prim["attributes"]["TEXCOORD_0"]]; tg = D[prim["attributes"]["TANGENT"]] if "TANGENT" in prim["attributes"] else None
    for s in (1, -1):
        m = None
        for q in caj["t"]:
            A, B, E = v[q]; n = np.cross(B - A, E - A); ar = np.linalg.norm(n)
            if ar > 1e-9 and n[0] / ar * s > 0.95 and (m is None or ar > m[0]): m = (ar, q)
        if m is None: return "sin costado liso"
        q = m[1]; M = np.c_[v[q][:, 2], v[q][:, 1], np.ones(3)]; T.append((np.linalg.solve(M, uv[q]), v[q][:, 2].min(), v[q][:, 2].max(), v[q][:, 1].min(), v[q][:, 1].max(), tg[q[0]] if tg is not None else None))
    def uvde(lado, z, y):
        K, z0, z9, y0, y9, _ = T[lado]; ancho = 0.075; zz = np.clip(z - (zr - 0.02) + max(z0, z9 - 0.14), z0, z9); yy = np.clip(y, y0 + 0.001, y9 - 0.001); return np.array([zz, yy, 1]) @ K
    P, Nn, U, Tg, I = [], [], [], [], []
    def cara(ps, n, us, t):
        k = len(P); P.extend(ps); Nn.extend([n] * len(ps)); U.extend(us); Tg.extend([t] * len(ps))
        for i in range(1, len(ps) - 1):
            a, b, c = ps[0], ps[i], ps[i + 1]; I.extend([k, k + i, k + i + 1] if np.dot(np.cross(np.subtract(b, a), np.subtract(c, a)), n) > 0 else [k, k + i + 1, k + i])
    ch = 0.003; med = np.mean(pol, 0); dentro = [tuple(np.array(p) + (med - p) / np.linalg.norm(med - p) * ch) for p in pol]        # canto matado de 3 mm
    for l, s in enumerate((1, -1)):
        t = list(T[l][5]) if tg is not None else [0, 0, 1, 1]
        cara([(s * h, y, z) for z, y in dentro], (s, 0, 0), [uvde(l, z, y) for z, y in dentro], t)
        for i in range(len(pol)):
            k = (i + 1) % len(pol); a, b, c, d = pol[i], pol[k], dentro[k], dentro[i]; e = np.array([b[1] - a[1], -(b[0] - a[0])]); e = e / np.linalg.norm(e); n = np.array([s * 0.7, e[1] * 0.714, e[0] * 0.714]); n /= np.linalg.norm(n)
            cara([(s * (h - ch), a[1], a[0]), (s * (h - ch), b[1], b[0]), (s * h, c[1], c[0]), (s * h, d[1], d[0])], tuple(n), [uvde(l, *q) for q in (a, b, c, d)], t)
    for i in range(len(pol)):
        k = (i + 1) % len(pol); a, b = pol[i], pol[k]; e = np.array([b[1] - a[1], -(b[0] - a[0])]); e /= np.linalg.norm(e); L = np.hypot(b[0] - a[0], b[1] - a[1]); w = h - ch; y0 = T[0][3] + 0.004; z0 = zr - 0.02
        cara([(w, a[1], a[0]), (w, b[1], b[0]), (-w, b[1], b[0]), (-w, a[1], a[0])], (0, e[1], e[0]), [uvde(0, z0, y0), uvde(0, z0 + L, y0), uvde(0, z0 + L, y0 + 2 * w), uvde(0, z0, y0 + 2 * w)], [0, float(-e[0]), float(e[1]), 1])
    if VER: return f"FALTA: cajón hasta {zr:+.3f}, culata desde {zc:+.3f}, empuñadura hasta {z1:+.3f}, tope {top:.3f}, medio ancho {h:.3f} · {len(I) // 3} triángulos"
    at = prim["attributes"]; n0 = len(D[at["POSITION"]])
    for k, x in (("POSITION", np.array(P) - caj["tr"]), ("NORMAL", Nn), ("TEXCOORD_0", U), ("TANGENT", Tg)):
        if k in at: D[at[k]] = np.vstack([D[at[k]], np.array(x, "<f4")])
    D[prim["indices"]] = np.vstack([D[prim["indices"]], (np.array(I) + n0).reshape(-1, 1)]); assert n0 + len(P) < 65535
    j["asset"].setdefault("extras", {})["puente"] = 1; guardar(f, j, D); m = R + id + "/manifest.json"; M = json.load(open(m)); M["parts"][id + "_base"]["tris"] += len(I) // 3; M["tris_total"] = M.get("tris_total", 0) + len(I) // 3; json.dump(M, open(m, "w"), ensure_ascii=True); return f"puente agregado: {len(I) // 3} triángulos"

ids = [a for a in sys.argv[1:] if not a.startswith("--")] or sorted(d for d in os.listdir(R) if os.path.exists(R + f"{d}/{d}_base.glb"))
for id in ids: print(f"{id:34s}", puente(id))
