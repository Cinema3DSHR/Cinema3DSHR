"""HORNO DE MAPAS · paso 1 (una vez, en la sesión): del modelo liviano que exporta el juego (Operación Nexus: tools/arte/exportar_horno.gd) arma las
TESELAS a hornear: saca lo que nunca se ve, junta las caras planas, les da su lugar en el atlas y las reparte en trabajos chicos.
  · paredes y pisos (planos/pisos del juego) → rectángulos lisos: el relieve queda pintado;
  · objetos y piezas → islas a densidad pareja: de frente y de ATRÁS igual (en tercera persona se ve la espalda de tus coberturas);
  · caras finas (caños, barandas, cantos) → tiras · tornillos → un color por cara (siguen siendo geometría).
Uso: blender -b -P horno_preparar.py -- <modelo sin extensión> <salida.npz> [px por metro]"""
import bpy, bmesh, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index("--") + 1:]
D = json.load(open(A[0] + ".json")); B = open(A[0] + ".bin", "rb").read(); PPM = float(A[2]) if len(A) > 2 else 56.0
FINA = 0.13; PAD = 2; CORTE = 6.0; TOPE = 420000          # tope de píxeles por tesela
ZONAS = D.get("zonas")                                    # la nave de la Copa: se hornea por zonas (z desde, z hasta) que el juego repite; sin esto, celdas de 9 m a lo largo de x
# piezas «x_»: en la represa son la cara del dique, de fondo (sólo se ven de frente y de lejos). En el tren son el tanque y la vía, y el jugador se para pegado
# a su ESPALDA: ahí van como cualquier otra pieza (sin esto, el tanque quedaba hueco visto desde el andén).
FONDO = D.get("mapa") == "represa"
def celda(x, z=0.0):
    if ZONAS: return next(i for i, (a, b) in enumerate(ZONAS) if a <= z <= b)
    return min(5, max(0, int((x + 27.0) / 9.0)))
def gb(v): v = np.asarray(v, dtype=np.float64); return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)
def bg(v): v = np.asarray(v, dtype=np.float64); return np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)
bpy.ops.wm.read_factory_settings(use_empty=True)

def orientar(tri):
    """Triángulos en el orden del juego → lista de True (dar vuelta). Va pieza por pieza (una pieza termina cuando su superficie se
    cierra): si el volumen da negativo, la pieza venía con las caras para adentro (en el juego da igual; acá saldría negra)."""
    q = [[tuple(p) for p in t] for t in np.round(np.asarray(tri), 3).tolist()]; out = [False] * len(tri); i = 0
    while i < len(tri):
        ab = {}; abiertas = 0; fin = None                           # ¿se cierra sola? (toda arista usada dos veces)
        for j in range(i, min(len(tri), i + 600)):
            for a in range(3):
                e = frozenset((q[j][a], q[j][(a + 1) % 3]))
                if len(e) == 2: n = ab[e] = ab.get(e, 0) + 1; abiertas += 1 if n % 2 else -1
            if abiertas == 0 and j - i >= 3: fin = j + 1; break
        if fin is None:                                             # pieza abierta (caño sin tapas): mientras cada triángulo toque a los de antes
            vs = set(q[i]); fin = i + 1
            while fin < len(tri) and any(v in vs for v in q[fin]): vs.update(q[fin]); fin += 1
        # primero, todos los triángulos de la pieza para el mismo lado (las tapas a veces vienen al revés que los costados)
        de = {}; signo = [None] * (fin - i)
        for j in range(i, fin):
            for a in range(3): de.setdefault(frozenset((q[j][a], q[j][(a + 1) % 3])), []).append((j - i, q[j][a]))
        for s0 in range(fin - i):
            if signo[s0] is not None: continue
            signo[s0] = 1; pila = [s0]
            while pila:
                u = pila.pop()
                for a in range(3):
                    k = de[frozenset((q[i + u][a], q[i + u][(a + 1) % 3]))]
                    if len(k) != 2: continue
                    o = k[0] if k[1][0] == u else k[1]
                    if signo[o[0]] is None: signo[o[0]] = signo[u] * (-1 if o[1] == q[i + u][a] else 1); pila.append(o[0])
        P = np.array([t if sg > 0 else t[::-1] for t, sg in zip(tri[i:fin], signo)]); C = P.reshape(-1, 3).mean(0); P = P - C
        vol = float(np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum())
        out[i:fin] = [(sg < 0) != (vol < -1e-7) for sg in signo]
        i = fin
    return out

# ───────── 1) lectura: triángulos bien orientados (la normal del juego manda)
M = {}
for m in D["mallas"]:
    n, o = m["tri"], m["off"]; v = np.frombuffer(B, "<f4", n * 9, o).reshape(n, 3, 3).copy(); no = np.frombuffer(B, "<f4", n * 9, o + n * 36).reshape(n, 3, 3); c = np.frombuffer(B, "<f4", n * 3, o + n * 72).reshape(n, 3)
    g = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); s = np.einsum("ij,ij->i", g, no.sum(1)); v[s < 0] = v[s < 0][:, ::-1]; vale = np.linalg.norm(g, axis=1) > 1e-9; v, c = v[vale], c[vale]; vu = np.array(orientar(v.astype(float)), bool); v[vu] = v[vu][:, ::-1]; print(m["n"], "dadas vuelta", int(vu.sum()), "de", len(v)); M[m["n"]] = (v, c)
def en_plano(v):                                            # panel que ya está pintado en una pared o un piso liso
    a, b = v.min(1), v.max(1); f = np.zeros(len(v), bool)
    for p in D["planos"]:
        ca = p.get("cara", 1.0); z0, z1 = (p["z"] - 0.03, p["z"] + 0.02) if ca > 0 else (p["z"] - 0.02, p["z"] + 0.03)
        f |= (a[:, 0] > p["x0"] - 0.01) & (b[:, 0] < p["x1"] + 0.01) & (a[:, 1] > p["y0"] - 0.01) & (b[:, 1] < p["y1"] + 0.01) & (a[:, 2] > z0) & (b[:, 2] < z1)
    for p in D["pisos"]: f |= (a[:, 0] > p["x0"] - 0.01) & (b[:, 0] < p["x1"] + 0.01) & (a[:, 2] > p["z0"] - 0.01) & (b[:, 2] < p["z1"] + 0.01) & (a[:, 1] > p["y"] - 0.045) & (b[:, 1] < p["y"] + 0.012)
    return f
rects = [(q["t"], [tuple(p) for p in q["q"]], q["an"], q["al"], q["ppm"]) for q in D.get("rects", [])]          # (tipo, 4 puntos en orden, ancho m, alto m, densidad): las paredes y pisos lisos
for p in D["planos"]:
    ca = p.get("cara", 1.0)
    for x0, x1, y0, y1 in p["quads"]:
        nx = max(1, math.ceil((x1 - x0) / 9.0))
        for i in range(nx):
            a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx; q = [(a, y0), (b, y0), (b, y1), (a, y1)] if ca > 0 else [(b, y0), (a, y0), (a, y1), (b, y1)]
            rects.append(("w", [(x, y, p["z"]) for x, y in q], b - a, y1 - y0, PPM))
for p in D["pisos"]:
    for x0, x1, z0, z1 in p["quads"]:
        nx = max(1, math.ceil((x1 - x0) / 9.0))
        for i in range(nx): a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx; rects.append(("p", [(a, p["y"], z1), (b, p["y"], z1), (b, p["y"], z0), (a, p["y"], z0)], b - a, z1 - z0, PPM))

# ───────── 2) objetos: soldar, juntar planos, cortar lo largo y sacar lo que nunca se ve
bm = bmesh.new(); col = bm.loops.layers.float_color.new("col"); lm = bm.faces.layers.int.new("mat"); nombres = [k for k in M if not k.startswith("t_")]; torn = [k for k in M if k.startswith("t_")]
SAC = [0]
for im, k in enumerate(nombres):
    v, c = M[k]
    if k[:2] in ("w_", "p_"): s = ~en_plano(v); v, c = v[s], c[s]
    if not len(v): continue
    t = bmesh.new(); tc = t.loops.layers.float_color.new("col"); tm = t.faces.layers.int.new("mat")
    for tri, cc in zip(gb(v), c):
        f = t.faces.new([t.verts.new(p) for p in tri]); f[tm] = im
        for l in f.loops: l[tc] = (*cc, 1)
    bmesh.ops.remove_doubles(t, verts=t.verts, dist=0.0004); t.normal_update()
    if k.startswith("z_"):                                                      # piecitas sueltas de menos de 6 cm: quedan pintadas (salen de la versión fina)
        visto = set(); chicas = []
        for f in t.faces:
            if f in visto: continue
            pila = [f]; visto.add(f); com = []
            while pila:
                g = pila.pop(); com.append(g)
                for e in g.edges:
                    for q in e.link_faces:
                        if q not in visto: visto.add(q); pila.append(q)
            vs = [x.co for g in com for x in g.verts]
            if max(max(x[i] for x in vs) - min(x[i] for x in vs) for i in range(3)) < 0.075: chicas += com
        SAC[0] += len(chicas); bmesh.ops.delete(t, geom=chicas, context="FACES")
    bmesh.ops.join_triangles(t, faces=t.faces, cmp_seam=False, cmp_sharp=False, cmp_uvs=False, cmp_vcols=True, cmp_materials=False, angle_face_threshold=0.01, angle_shape_threshold=math.pi)
    for e_ in range(3):
        for q in range(-7, 8) if not ZONAS else range(-68, 8):
            gr = [f for f in t.faces if max(x.co[e_] for x in f.verts) - min(x.co[e_] for x in f.verts) > CORTE * 1.35]
            if gr: bmesh.ops.bisect_plane(t, geom=gr + list({e for f in gr for e in f.edges}) + list({x for f in gr for x in f.verts}), plane_co=[q * CORTE + 1.5 if i == e_ else 0 for i in range(3)], plane_no=[1 if i == e_ else 0 for i in range(3)])
    me = bpy.data.meshes.new("t"); t.to_mesh(me); t.free(); bm.from_mesh(me)
bm.normal_update(); bm.faces.ensure_lookup_table()
tapa = bmesh.new(); me = bpy.data.meshes.new("t"); bm.to_mesh(me); tapa.from_mesh(me)
for _t, q, _a, _b, _c in rects: tapa.faces.new([tapa.verts.new(p) for p in gb(q)])
for q in D.get("tapas", []): tapa.faces.new([tapa.verts.new(p) for p in gb(q)])               # la roca de atrás (La Cumbre): lo que queda adentro o detrás no se ve
tapa.normal_update(); bvh = BVHTree.FromBMesh(tapa, epsilon=0.0)
DIRS = []
for i in range(48): z_ = math.sqrt(1 - (i + 0.5) / 48); r_ = math.sqrt(1 - z_ * z_); a_ = i * 2.399963; DIRS.append(Vector((math.cos(a_) * r_, math.sin(a_) * r_, z_)))
ymin = min(D["niveles"]); kill = []
def tapada(c, n):                                          # la base que queda pegada atrás de una pared lisa o debajo de un piso liso
    x, y, z = c.x, c.z, -c.y
    if n.z > 0.9: return any(p["x0"] - 0.01 < x < p["x1"] + 0.01 and p["z0"] - 0.01 < z < p["z1"] + 0.01 and p["y"] - 0.06 < y <= p["y"] + 0.001 for p in D["pisos"])
    if abs(n.y) > 0.9: return any(p.get("cara", 1.0) * -n.y > 0 and p["y0"] - 0.01 < y < p["y1"] + 0.01 and abs(z - p["z"]) < 0.045 and (p["z"] - z) * p.get("cara", 1.0) >= -0.001 and any(q[0] - 0.01 < x < q[1] + 0.01 and q[2] - 0.01 < y < q[3] + 0.01 for q in p["quads"]) for p in D["planos"])
    return False
for f in bm.faces:
    n = f.normal; c = f.calc_center_median(); k = nombres[f[lm]]; gy, gz = c.z, -c.y; nz = -n.y; fuera = tapada(c, n)
    if n.z < -0.5 and gy < ymin + 0.02 and not (FONDO and k.startswith("x_")): fuera = True
    elif not ZONAS and gz < -9.9 and nz < -0.3: fuera = True                                   # espalda del mapa
    elif FONDO and k.startswith("x_") and (nz < -0.3 or gz < -2.8): fuera = True
    if not fuera:
        up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0)); tx = n.cross(up).normalized(); ty = n.cross(tx); ve = False
        for p in [c] + [c.lerp(v.co, 0.9) for v in f.verts] + [((v.co + c) * 0.5) for v in f.verts]:
            libre = 0                                                           # (dos rayos: por una rendija de 3 cm no se ve nada)
            for d_ in DIRS:
                r_ = tx * d_.x + ty * d_.y + n * d_.z; h = bvh.ray_cast(p + n * 0.004, r_, 60.0)
                if h[0] is None or (h[3] * r_.dot(n) > 0.10 and h[3] > 0.25 and h[1].dot(r_) < 0):
                    libre += 1
                    if libre > 1: ve = True; break
            if ve: break
        fuera = not ve
    if fuera: kill.append(f)
if len(A) > 3:
    ar = {}; kk = set(kill)
    for f in bm.faces:
        if f not in kk: n = f.normal; q = (nombres[f[lm]], max(((n.x, "+x"), (-n.x, "-x"), (n.z, "+y"), (-n.z, "-y"), (-n.y, "+z"), (n.y, "-z")))[1]); ar[q] = ar.get(q, 0) + f.calc_area()
    print("áreas", sorted(((round(v), *k) for k, v in ar.items()), reverse=True)[:40])
print("piecitas pintadas", SAC[0], "triángulos"); print("caras", len(bm.faces), "nunca se ven", len(kill), flush=True); bmesh.ops.delete(bm, geom=kill, context="FACES")

def dens(k, n, c):
    gy, gz = c.z, -c.y
    if FONDO and k.startswith("x_"): return 16.0
    if D.get("mapa") == "cumbre" and k.startswith("x_"): return PPM * 0.5              # canto y contrafuertes: abajo del piso, nunca de cerca
    if ZONAS:                                                                    # todo se mira desde +z y desde abajo; de atrás, sólo en la cámara de muerte
        z = celda(0, gz); return (26.0 if n.z > 0.5 else 34.0 if gy > 9.0 or n.y > 0.5 else 48.0) if z in (1, 3) or gy > 6.0 else PPM * (0.45 if n.y > 0.5 or n.z < -0.5 else 1.0)
    if n.z < -0.5: return PPM * 0.4
    if gy > max(D["niveles"]) + 2.6: return PPM * 0.5                             # lo alto (grúa, tanque de agua): siempre lejos
    if gz < -9.0: return PPM * 0.6
    return PPM * (0.8 if n.z > 0.5 else 1.0)
def fina(f): e = sorted(x.calc_length() for x in f.edges); return len(f.verts) == 4 and e[0] < FINA
cajas = []                                                 # (tipo, celda, ancho px, alto px, [(3 puntos godot, 3 uv px)…])
for t, q, an, al, d_ in rects:
    W, H = max(4, round(an * d_)), max(4, round(al * d_)); g = [q[0], q[1], q[2], q[3]]; u = [(0, 0), (W, 0), (W, H), (0, H)]
    cajas.append((t, celda((q[0][0] + q[1][0]) / 2, (q[0][2] + q[2][2]) / 2), W, H, [([g[i] for i in s], [u[i] for i in s]) for s in ((0, 1, 2), (0, 2, 3))]))
# tiras finas
fin = [f for f in bm.faces if fina(f)]; tiras = 0
for f in fin:
    lp = list(f.loops); lp = lp[1:] + lp[:1] if lp[0].edge.calc_length() < lp[1].edge.calc_length() else lp; c = f.calc_center_median(); d_ = dens(nombres[f[lm]], f.normal, c)
    largo, corto = max(lp[0].edge.calc_length(), lp[2].edge.calc_length()), max(lp[1].edge.calc_length(), lp[3].edge.calc_length())
    W, H = min(256, max(2, round(largo * d_ * 0.6))), max(2, round(corto * d_)); g = [bg(l.vert.co).tolist() for l in lp]; u = [(0, 0), (W, 0), (W, H), (0, H)]
    cajas.append(("f", celda(c.x, -c.y), W, H, [([g[i] for i in s], [u[i] for i in s]) for s in ((0, 1, 2), (0, 2, 3))])); tiras += 1
bmesh.ops.delete(bm, geom=fin, context="FACES")
PX = {}
# islas (por celda, para que el desplegado no tarde)
for ce in range(6):
    b2 = bm.copy(); bmesh.ops.delete(b2, geom=[f for f in b2.faces if celda(f.calc_center_median().x, -f.calc_center_median().y) != ce], context="FACES")
    if not len(b2.faces): b2.free(); continue
    l2 = b2.faces.layers.int["mat"]; dd = {f: dens(nombres[f[l2]], f.normal, f.calc_center_median()) for f in b2.faces}
    ed = [e for e in b2.edges if len(e.link_faces) == 2 and (dd[e.link_faces[0]] != dd[e.link_faces[1]] or e.calc_face_angle(0) > 1.0)]
    if ed: bmesh.ops.split_edges(b2, edges=ed)
    me = bpy.data.meshes.new("uv"); b2.to_mesh(me); b2.free(); o = bpy.data.objects.new("uv", me); bpy.context.scene.collection.objects.link(o); me.uv_layers.new(name="atlas")
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, scale_to_bounds=False); bpy.ops.object.mode_set(mode="OBJECT")
    b2 = bmesh.new(); b2.from_mesh(me); uvl = b2.loops.layers.uv["atlas"]; l2 = b2.faces.layers.int["mat"]; visto = set()
    for f in b2.faces:
        if f in visto: continue
        pila = [f]; visto.add(f); isla = []
        while pila:
            g = pila.pop(); isla.append(g)
            for l in g.loops:
                for q in l.edge.link_loops:
                    if q.face in visto: continue
                    a = {l.vert: l[uvl].uv, l.link_loop_next.vert: l.link_loop_next[uvl].uv}
                    if all((a[w.vert] - w[uvl].uv).length < 1e-5 for w in (q, q.link_loop_next) if w.vert in a): visto.add(q.face); pila.append(q.face)
        ar = sum(g.calc_area() for g in isla); au = 0.0
        for g in isla: p = [l[uvl].uv for l in g.loops]; au += abs(sum(p[k].x * p[(k + 1) % len(p)].y - p[(k + 1) % len(p)].x * p[k].y for k in range(len(p)))) / 2
        s = math.sqrt(ar / max(au, 1e-12)) * dens(nombres[isla[0][l2]], isla[0].normal, isla[0].calc_center_median()); ps = [l[uvl].uv * s for g in isla for l in g.loops]
        mx, my = min(p.x for p in ps), min(p.y for p in ps); an, al = max(p.x for p in ps) - mx, max(p.y for p in ps) - my; gira = al > an; tr = []
        for g in isla:
            lp = list(g.loops)
            import mathutils
            tes = [(0, i, i + 1) for i in range(1, len(lp) - 1)] if len(lp) <= 4 else mathutils.geometry.tessellate_polygon([[l.vert.co for l in lp]])
            for q in tes:
                P = [lp[i] for i in q]
                if (P[1].vert.co - P[0].vert.co).cross(P[2].vert.co - P[0].vert.co).dot(g.normal) < 0: P = P[::-1]
                U = [((l[uvl].uv.x * s - mx), (l[uvl].uv.y * s - my)) for l in P]; tr.append(([bg(l.vert.co).tolist() for l in P], [(b_, a_) if gira else (a_, b_) for a_, b_ in U]))
        PX[nombres[isla[0][l2]]] = PX.get(nombres[isla[0][l2]], 0) + an * al; cajas.append(("o", ce, max(2, math.ceil(al if gira else an)), max(2, math.ceil(an if gira else al)), tr))
    b2.free(); bpy.data.objects.remove(o)
# tornillos: 3 × 3 píxeles por triángulo; en el juego el color es el del centro
for k in torn:
    v, _c = M[k]; g_ = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); vv = v.astype(float).round(4)
    for tri in vv.tolist(): cajas.append(("t", int(k.split("_")[-1]), 3, 3, [(tri, [(-0.6, -0.6), (4.8, -0.6), (-0.6, 4.8)])]))

def acomodar(L, W, pd):
    """Rectángulos (ancho, alto) en una franja de ancho W, lo más abajo posible (contorno). Devuelve posiciones y alto."""
    cont = [[0, 0, W]]; pos = []; alto = 0
    for w, h in L:
        mejor = None
        for i in range(len(cont)):
            x = cont[i][0]
            if x + w > W: break
            y = 0; j = i; falta = w
            while falta > 0: y = max(y, cont[j][1]); falta -= cont[j][2] - (0 if j > i else 0); j += 1
            if mejor is None or y < mejor[0]: mejor = (y, x, i)
        y, x, i = mejor; pos.append((x, y)); alto = max(alto, y + h); nuevo = [x, y + h, w]; j = i; resto = w
        while resto > 0:
            if cont[j][2] <= resto: resto -= cont[j][2]; cont.pop(j)
            else: cont[j][0] += resto; cont[j][2] -= resto; resto = 0
        cont.insert(i, nuevo); k = max(i - 1, 0)
        while k < len(cont) - 1 and k <= i + 1:
            if cont[k][1] == cont[k + 1][1]: cont[k][2] += cont[k + 1][2]; cont.pop(k + 1)
            else: k += 1
    return pos, alto

# ───────── 3) teselas: por tipo y celda, en estantes, sin pasarse del tope
grupos = {}
for c in cajas: grupos.setdefault((c[0] if c[0] != "f" else "o", c[1]), []).append(c)
V, U, T, K, dim, info = [], [], [], [], [], []
for (tp, ce), L in sorted(grupos.items()):
    pd = lambda c: 0 if tp == "t" else 1 if c[0] == "f" or c[3] < 14 else PAD; L.sort(key=lambda c: (-c[3], -c[2])); area = sum((c[2] + 2 * pd(c)) * (c[3] + 2 * pd(c)) for c in L); nt = max(1, math.ceil(area * 1.06 / TOPE)); parte = [[] for _ in range(nt)]; suma = [0] * nt
    for c in L: i = suma.index(min(suma)); parte[i].append(c); suma[i] += (c[2] + 2 * pd(c)) * (c[3] + 2 * pd(c))
    for i, pl in enumerate([x for x in parte if x]):
        suma_ = sum((c[2] + 2 * pd(c)) * (c[3] + 2 * pd(c)) for c in pl); W = max(64, math.ceil(max(math.sqrt(suma_) * 1.02, max(c[2] for c in pl) + 2 * PAD) / 16) * 16); it = len(dim)
        pos, al = acomodar([(c[2] + 2 * pd(c), c[3] + 2 * pd(c)) for c in pl], W, pd)
        for c, (x, y) in zip(pl, pos):
            q = pd(c)
            for g, u in c[4]: V.append(g); U.append([(x + q + p[0], y + q + p[1]) for p in u]); T.append(it); K.append(2 if c[0] == "f" else 11 if tp == "t" else "wpo".index(tp))
        dim.append((W, math.ceil(al / 16) * 16)); info.append(f"{tp}{ce}_{i}")
np.savez_compressed(A[1], v=np.array(V, dtype=np.float32), uv=np.array(U, dtype=np.float32), t=np.array(T, dtype=np.int16), k=np.array(K, dtype=np.uint8), dim=np.array(dim, dtype=np.int32), nombre=np.array(info), semilla=D["semilla"], luces=json.dumps(D["luces"]))
px = sum(w * h for w, h in dim); por = {}
for t_, tp in zip(T, K): por[tp] = por.get(tp, 0) + 1
print("LISTO teselas", len(dim), "megapíxeles", round(px / 1e6, 2), "triángulos", len(V), por, "tiras", tiras, flush=True); print("px islas", sorted(((round(v / 1e6, 2), k) for k, v in PX.items()), reverse=True)[:12], "tiras", round(sum(c[2] * c[3] for c in cajas if c[0] == "f") / 1e6, 2)); print(" ".join(f"{n}:{w}x{h}" for n, (w, h) in zip(info, dim)))
