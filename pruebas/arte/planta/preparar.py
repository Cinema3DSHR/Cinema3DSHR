"""PLANTA EJECUTIVA (BLACK VEIL) · paso 1, en la sesión: del modelo que exporta el juego (Operación Nexus: tools/arte/planta/exportar.gd) saca lo que se hornea.
  · lo que se rompe NO tapa a lo fijo: el piso de abajo de un sillón y la pared de atrás de un cuadro también se hornean (cuando el objeto se rompe, hay que verlos);
  · pisos, ladrillos, listones y la fachada de abajo van a planos lisos: el relieve queda pintado;
  · una página de 4096 por habitación (obra, oficina, sala), a PPMS píxeles por metro; se hornea a K veces más y se reduce;
  · de lejos (75 m o más) no va lo que nunca se ve desde la otra torre.
Uso: PYTHONPATH=<embreex xatlas numpy> python3 preparar.py <modelo sin extensión> <salida.npz> [px por metro de cada habitación: 84,66,70]"""
import sys, json, math
import numpy as np, xatlas
from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
A = sys.argv[1:]; D = json.load(open(A[0] + ".json")); B = open(A[0] + ".bin", "rb").read(); PPMS = [float(x) for x in A[2].split(",")] if len(A) > 2 else [50.0] * 3; LADO = 4096
V, N, C, I, M = [], [], [], [], []; mats = [m["n"] for m in D["mallas"]]; um = sorted(set(mats))
for m in D["mallas"]:
    n, o = m["tri"], m["off"]; f = lambda k, c: np.frombuffer(B, "<f4", n * c, o + k).copy()
    V.append(f(0, 9).reshape(n, 3, 3)); N.append(f(n * 36, 9).reshape(n, 3, 3)); C.append(f(n * 72, 9).reshape(n, 3, 3)[:, 0]); I.append(f(n * 108, 1).astype(np.int32)); M.append(np.full(n, um.index(m["n"])))
V, N, C, I, M = map(np.concatenate, (V, N, C, I, M)); g = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); ar = np.linalg.norm(g, axis=1) / 2; ok = ar > 1e-7
V, N, C, I, M, g, ar = (x[ok] for x in (V, N, C, I, M, g, ar)); nt = N.mean(1); nt /= np.maximum(np.linalg.norm(nt, axis=1, keepdims=True), 1e-9); mal = np.einsum("ij,ij->i", g, nt) < 0; V[mal] = V[mal][:, ::-1]; N[mal] = N[mal][:, ::-1]; g[mal] *= -1; G = g / np.linalg.norm(g, axis=1, keepdims=True)
es = lambda *q: np.isin(M, [um.index(x) for x in q if x in um]); HOJA = es("planta", "nylon") & (ar < 0.5); VID = es("vidrio"); cen = V.mean(1); ro = I >= 0; fijo = ~ro
# ───────── planos lisos: (nombre, origen, lado u, lado v, cuánto de adelante y de atrás se pinta encima)
P = []
def plano(n, o, u, v, ad=0.03, at=0.06, k=1.0): P.append((n, np.array(o, float), np.array(u, float), np.array(v, float), ad, at, k))
for n, a, b in (("obra", -27, -9.155), ("oficina", -8.865, 9), ("sala", 9, 27)): plano("piso_" + n, (a, 0, 0), (b - a, 0, 0), (0, 0, -12.0))
plano("piso_pasillo_i", (-27, 0, -12.0), (18, 0, 0), (0, 0, -2.8)); plano("piso_pasillo_m", (-9, 0, -12.0), (18, 0, 0), (0, 0, -2.8)); plano("piso_pasillo_d", (9, 0, -12.0), (18, 0, 0), (0, 0, -2.8))
pu = sorted(D["puertas"]); cor = [-27.0] + [x for p in pu for x in (p - 0.7, p + 0.7)] + [27.0]
for i in range(len(cor) - 1):
    for a, b in zip([cor[i]] + [t for t in (-9.0, 9.0) if cor[i] < t < cor[i + 1]], [t for t in (-9.0, 9.0) if cor[i] < t < cor[i + 1]] + [cor[i + 1]]):
        y0 = 2.35 if i % 2 else 0.0; y1 = 3.9 if b <= -9 else 3.6; plano("fondo_%d_%d" % (i, a), (a, y0, -12.0), (b - a, 0, 0), (0, y1 - y0, 0), 0.035, 0.05); plano("fondo_atras_%d_%d" % (i, a), (b, y0, -12.25), (a - b, 0, 0), (0, 3.0 - y0, 0), 0.035, 0.05)
plano("ladrillos", (-9.155, 0, -12.0), (0, 0, 9.26), (0, 3.9, 0), 0.01, 0.06); plano("listones", (-8.865, 0, -2.74), (0, 0, -9.26), (0, 3.6, 0), 0.01, 0.06)
for a in (-27, -9, 9): plano("fachada_%d" % a, (a, -16.22, 0.46), (18, 0, 0), (0, 15.6, 0), 0.06, 2.1, 0.5)
fuera = np.zeros(len(V), bool); fte = np.zeros(len(V), bool)               # fte: triángulos que se pintan en un plano
for n, o, u, v, ad, at, k in P:
    lu, lv = np.linalg.norm(u), np.linalg.norm(v); w = np.cross(u, v); w /= np.linalg.norm(w); q = V - o; a, b, c = q @ u / lu, q @ v / lv, q @ w
    d = (a > -0.03).all(1) & (a < lu + 0.03).all(1) & (b > -0.03).all(1) & (b < lv + 0.03).all(1) & (c > -at).all(1) & (c < ad).all(1) & fijo; fte |= d
fuera |= fte | es("x_fachada", "x_luz", "x_vidrio") | VID
# ───────── lo que nunca se ve. Lo que se rompe no tapa a nada que no sea él mismo
def escena(q): s = rs.EmbreeScene(); TriangleMesh(s, V[q].astype(np.float32)); return s, np.flatnonzero(q)
r = np.random.default_rng(3); z = np.sqrt(1 - (np.arange(40) + 0.5) / 40); a = np.arange(40) * 2.399963; DIR = np.stack([np.cos(a) * np.sqrt(1 - z * z), np.sin(a) * np.sqrt(1 - z * z), z], 1)
def libres(t, sc, idx, dirs=None, mn=0.35):
    """cuántos rayos salen libres de cada triángulo"""
    n = G[t]; up = np.where(np.abs(n[:, 1:2]) < 0.9, [[0, 1, 0]], [[1, 0, 0]]); tx = np.cross(n, up); tx /= np.linalg.norm(tx, axis=1, keepdims=True); ty = np.cross(n, tx); out = np.zeros(len(t), int)
    for e in ((1/3, 1/3, 1/3), (.9, .05, .05), (.05, .9, .05), (.05, .05, .9)):
        p = np.einsum("i,nij->nj", e, V[t]) + n * 0.004; d = (tx[:, None] * DIR[None, :, :1] + ty[:, None] * DIR[None, :, 1:2] + n[:, None] * DIR[None, :, 2:]) if dirs is None else np.broadcast_to(dirs, (len(t), len(dirs), 3))
        o = np.broadcast_to(p[:, None], d.shape).reshape(-1, 3).astype(np.float32); dd = d.reshape(-1, 3).astype(np.float32); dd = dd / np.linalg.norm(dd, axis=1, keepdims=True); h = sc.run(o, dd, output=True); pr = h["primID"].astype(np.int64); pega = (pr >= 0) & (pr < len(idx))
        fr = np.zeros(len(pr), bool); fr[pega] = np.einsum("ij,ij->i", G[idx[pr[pega]]], dd[pega]) < 0; li = np.where(pega, fr & (h["tfar"] > mn), True) if dirs is None else ~pega
        if dirs is not None: li &= np.einsum("ij,ij->i", np.repeat(n, len(dirs), 0), dd) > 0.02
        out += li.reshape(len(t), -1).sum(1)
    return out
S0 = escena(fijo & ~VID); ve = np.zeros(len(V), int); t = np.flatnonzero(fijo & ~fuera); ve[t] = libres(t, *S0); lej = np.zeros(len(V), int)
# direcciones desde la otra torre: de frente, hasta 30° de costado y poco de alto
LE = np.array([(math.tan(math.radians(x)), y, 1.0) for x in (-30, -20, -12, -6, -2, 2, 6, 12, 20, 30) for y in (-0.035, 0.0, 0.035)]); lej[t] = libres(t, *S0, dirs=LE)
for i in range(I.max() + 1):
    q = (I == i) & ~VID
    if not q.any(): continue
    s = escena(q); t = np.flatnonzero(q); ve[t] = libres(t, *s); lej[t] = libres(t, *s, dirs=LE)
ve[HOJA] = 99; lej[HOJA] = 99; mat_ = (V[:, :, 2].max(1) < -14.79) | ((G[:, 1] < -0.5) & (V[:, :, 1].max(1) < 0.02) & (V[:, :, 2].min(1) < 0.3)) | ((G[:, 1] > 0.5) & (V[:, :, 1].min(1) > 3.85) & (V[:, :, 2].max(1) < 0.09)) | ((G[:, 2] < -0.5) & (V[:, :, 2].max(1) < -14.9)) | (np.abs(cen[:, 0]) > 27.1) & (np.abs(G[:, 0]) > 0.5) & (cen[:, 2] < -1.3)
queda = (ve >= 3) & ~fuera & ~(mat_ & fijo)
# de lejos: además, nada de menos de 5 cm
tam = np.zeros(len(V)); tam = np.sort(V.max(1) - V.min(1), axis=1)[:, 1]; lejos = queda & (lej >= 1) & ((tam > 0.03) | (ar > 0.004))
print("triángulos", len(V), "planos pintados", int(fte.sum()), "quedan", int(queda.sum()), "fijos", int((queda & fijo).sum()), "lejos", int(lejos.sum()), "vidrio", int(VID.sum()))
# ───────── atlas: una página por habitación
hab = np.clip(((cen[:, 0] + 27) // 18).astype(int), 0, 2)
for i in range(I.max() + 1): q = I == i; hab[q] = np.bincount(hab[q]).argmax()
UV = np.full((len(V), 3, 2), -9.0, np.float32); quads = []; LY = []
for h in range(3):
    t = np.flatnonzero(queda & (hab == h)); k = np.ones(len(t)); c = cen[t]; k[(G[t, 1] < -0.5)] = 0.6; k[c[:, 1] > 3.3] = 0.5; k[c[:, 2] < -12.3] = 0.7; k[(c[:, 2] > 0.2)] = 0.6; k[c[:, 1] < -0.5] = 0.4; k[M[t] == um.index("bolsa")] = 0.8; k[(G[t, 2] < -0.7) & fijo[t] & (c[:, 2] < -11)] = 0.4
    chico = (I[t] >= 0) & es("libro", "flor", "ceramica", "oro", "papel", "fruta")[t]; k[chico] = np.maximum(k[chico], 1.3)
    pl = [p for p in P if min(2, int(((p[1] + p[2] / 2)[0] + 27) // 18)) == h]; ve_, no_ = [], []
    for p in pl: w = p[6]; u, v = np.linalg.norm(p[2]) * w, np.linalg.norm(p[3]) * w; x0 = 100.0 * (len(ve_) + 1) + 1e4; ve_.append([[(x0, 0, 0), (x0 + u, 0, 0), (x0 + u, v, 0)], [(x0, 0, 0), (x0 + u, v, 0), (x0, v, 0)]])
    # cada triángulo se escala por su densidad (xatlas usa una sola): se mandan por grupos de densidad y de objeto, para que nada de un objeto quede pegado con otro
    at = xatlas.Atlas(); mallas = []
    for clave in np.unique(np.stack([I[t], (k * 100).astype(int)], 1), axis=0):
        s = np.flatnonzero((I[t] == clave[0]) & ((k * 100).astype(int) == clave[1])); vv, inv = np.unique(np.round(V[t[s]].reshape(-1, 3), 4), axis=0, return_inverse=True); ix = inv.reshape(-1, 3)
        b = (ix[:, 0] != ix[:, 1]) & (ix[:, 1] != ix[:, 2]) & (ix[:, 0] != ix[:, 2]); queda[t[s[~b]]] = False; s, ix = s[b], ix[b]
        if len(s): mallas.append((t[s], None)); at.add_mesh((vv * clave[1] / 100).astype(np.float32), ix.astype(np.uint32))
    for q in ve_: mallas.append((None, 1)); w = np.array(q, np.float32).reshape(-1, 3); at.add_mesh(w, np.arange(6, dtype=np.uint32).reshape(2, 3))
    co = xatlas.ChartOptions(); co.max_iterations = 2; co.normal_deviation_weight = 2.0; co.max_cost = 2.0; po = xatlas.PackOptions(); po.texels_per_unit = PPMS[h]; po.padding = 3; po.resolution = LADO; po.bilinear = True; po.rotate_charts = True; po.create_image = False; at.generate(co, po)
    print("habitación", h, "páginas", at.atlas_count, "islas", at.chart_count, "uso", round(float(np.mean(at.utilization)), 3), at.width, at.height, flush=True); assert at.atlas_count == 1, "no entra: bajar PPM"
    for j, (tt, qn) in enumerate(mallas):
        vm, ix, uv = at[j]; uv = uv * 1.0 if uv.max() > 2 else uv * [at.width, at.height]
        if tt is None: LY.append((h, uv[ix]))
        else: UV[tt] = uv[ix]
    for p, (hh, u) in zip(pl, LY[len(quads):]): quads.append((h, p, u))
qv, qu, qh, qn = [], [], [], []
for h, p, u in quads: o, a, b = p[1], p[2], p[3]; qv += [[o, o + a, o + a + b], [o, o + a + b, o + b]]; qu += list(u); qh += [h, h]; qn += [p[0]] * 2
qv, qu = np.array(qv, np.float32), np.array(qu, np.float32); qz = np.array([max(p[4] for _, p, _ in quads if p[0] == n) for n in qn], np.float32); qd = np.array([next(p[5] for _, p, _ in quads if p[0] == n) for n in qn], np.float32)
np.savez_compressed(A[1], v=V.astype(np.float32), n=N.astype(np.float32), c=C.astype(np.float32), id=I.astype(np.int16), mat=M.astype(np.int16), mats=np.array(um), queda=queda, lejos=lejos, fte=fte, uv=UV, hab=hab.astype(np.int8), qv=qv, qu=qu, qh=np.array(qh, np.int8), qn=np.array(qn), qad=qz, qat=qd, lado=LADO, semilla=D["semilla"], luces=json.dumps(D["luces"]), rotos=json.dumps(D["rotos"]))
print("LISTO", len(quads), "planos", int(queda.sum()) + len(qv), "triángulos de cerca")
