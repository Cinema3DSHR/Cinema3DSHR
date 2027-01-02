"""TRÁILER · secuencias en movimiento sobre las escenas de arte.py (lo ejecuta arte.py cuando la toma trae «video»): cámara por puntos, agua que corre,
el portón que se abre y los FRANCOTIRADORES QUE CAMINAN (Operación Nexus: tools/arte/exportar_marcha.gd). CUADROS="a,b,c…" rinde esos cuadros (30 por
segundo) ya revelados: salida <carpeta>/%05d.png.
"video": {"dur": s, "cam": [{"t", "ojo", "mira", "lente", "foco"}], "marcha": {"vel": m/s, "ritmo": cámara lenta, "gente": [{"p", "x", "z", "fase"}]}, "porton": {...}}"""
VI = T["video"]; FPS = 30.0

def curva(L, t, k, n):
    """Interpola por los puntos con velocidad continua (Hermite cúbica)."""
    ts = [q["t"] for q in L]; P = [np.array(q[k] if n > 1 else [q[k]], float) for q in L]
    if len(L) == 1 or t <= ts[0]: return P[0]
    if t >= ts[-1]: return P[-1]
    i = max(j for j in range(len(L) - 1) if ts[j] <= t); h = ts[i + 1] - ts[i]; s = (t - ts[i]) / h
    def m(j): a, b = max(j - 1, 0), min(j + 1, len(L) - 1); return (P[b] - P[a]) / (ts[b] - ts[a])
    return (2 * s ** 3 - 3 * s * s + 1) * P[i] + (s ** 3 - 2 * s * s + s) * h * m(i) + (-2 * s ** 3 + 3 * s * s) * P[i + 1] + (s ** 3 - s * s) * h * m(i + 1)

# ───────── los que caminan
def casco2(P):
    P = P[np.lexsort((P[:, 1], P[:, 0]))]; cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    def media(Q):
        h = []
        for q in Q:
            while len(h) > 1 and cr(h[-2], h[-1], q) <= 0: h.pop()
            h.append(q)
        return h[:-1]
    return np.array(media(P) + media(P[::-1]))

GENTE = []
class Caminante:
    def __init__(s, q):
        s.q = q; ruta = os.path.join(ENT, q["p"]); d = json.load(open(os.path.join(ruta, "escena.json"))); buf = open(os.path.join(ruta, "geo.bin"), "rb").read(); tex = os.path.join(ruta, "tex"); M = d["marcha"]
        s.N, nb = M["n"], M["huesos"]; s.largo = M["largo"]; s.H = np.frombuffer(buf, "<f4", s.N * nb * 12, M["off"]).reshape(s.N, nb, 3, 4).astype(np.float64)
        v = []                                                                  # a qué velocidad camina de verdad este clip: lo que retrocede el pie apoyado
        for k in (0, 1):
            f = np.array([p[k] for p in M["pies"]]); dz = (np.roll(f[:, 2], -1) - np.roll(f[:, 2], 1)) / (2 * s.largo / s.N); v.append(-np.median(dz[f[:, 1] < f[:, 1].min() + 0.012]))
        s.v = float(np.mean(v)); s.piel = []; s.rig = []; s.nom = M["nombres"]; s.F = d["fusil"]
        for p in d["partes"]:
            m = d["mallas"][p["malla"]]; n = p["nombre"]
            if p["tipo"] == "fusil":
                me = malla(buf, m, n); me.transform(G2B); me.materials.append(mat_fusil(p["mat"], tex, n)); o = bpy.data.objects.new(n, me); COL.objects.link(o); s.rig.append((o, p["hueso"], xf(p["xf"]))); continue
            nv, w = m["nv"], m["piel"]["por"]; o_ = m["piel"]["off"]; nb_ = m["piel"]["binds"]
            bo = np.frombuffer(buf, "<i4", nv * w, o_).reshape(nv, w); o_ += nv * w * 4; we = np.frombuffer(buf, "<f4", nv * w, o_).reshape(nv, w).astype(np.float64); o_ += nv * w * 4
            bi = np.frombuffer(buf, "<i4", nb_, o_); o_ += nb_ * 4; bp = np.frombuffer(buf, "<f4", nb_ * 12, o_).reshape(nb_, 3, 4).astype(np.float64)
            V = np.frombuffer(buf, "<f4", nv * 3, m["off"]).reshape(nv, 3).astype(np.float64); NN = np.frombuffer(buf, "<f4", nv * 3, m["off"] + nv * 12).reshape(nv, 3).astype(np.float64); me = malla(buf, m, n)
            e = dict(me=me, V=V, N=NN, bo=bo, we=we / np.maximum(we.sum(1, keepdims=True), 1e-6), bi=bi, bp=np.concatenate([bp, np.tile([[[0, 0, 0, 1.0]]], (nb_, 1, 1))], 1), camo=None)
            if p["tipo"] == "camo":
                o2 = m["tiras"]["off"]; tg = np.frombuffer(buf, "<f4", nv * 4, o2).reshape(nv, 4)[:, :3].astype(np.float64); o2 += nv * 16; uv2 = np.frombuffer(buf, "<f4", nv * 2, o2).reshape(nv, 2).astype(np.float64); o2 += nv * 8
                cu = np.frombuffer(buf, "u1", nv * 4, o2).reshape(nv, 4).astype(np.float64); e["camo"] = (tg, uv2, cu); mt = mat_camo(p["mat"], tex); q_ = np.clip(cu[:, 0] / 255 / 0.6, 0, 1); q_ = q_ * q_ * (3 - 2 * q_); sb = (0.34 + 0.66 * q_) * 1.3
                ca = me.color_attributes["col"]; c_ = np.empty(len(me.loops) * 4, dtype=np.float32); ca.data.foreach_get("color", c_); c_ = c_.reshape(-1, 4); li = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get("vertex_index", li)
                srgb = np.where(c_[:, :3] > 0.0031308, 1.055 * np.maximum(c_[:, :3], 1e-6) ** (1 / 2.4) - 0.055, c_[:, :3] * 12.92) * sb[li][:, None]; srgb = np.minimum(srgb, 1); c_[:, :3] = np.where(srgb > 0.04045, ((srgb + 0.055) / 1.055) ** 2.4, srgb / 12.92); ca.data.foreach_set("color", c_.ravel())
            else:
                mt = mat_personaje(p["mat"], tex) if p["mat"].get("tex_color") else mat_plano("pj_" + n, 0.5)
                for nd in [x for x in mt.node_tree.nodes if x.type == "TEX_COORD"]:             # la trama de la tela, pegada a la tela (el cuerpo se deforma)
                    for l in list(nd.outputs["Object"].links): to = l.to_socket; mt.node_tree.links.remove(l); mt.node_tree.links.new(nd.outputs["UV"], to)
                e["tronco"] = np.isin(bi[bo[np.arange(nv), we.argmax(1)]], [i for i, x in enumerate(s.nom) if x in ("mixamorig_Hips", "mixamorig_Spine", "mixamorig_Spine1", "mixamorig_Spine2", "mixamorig_LeftShoulder", "mixamorig_RightShoulder")])
            me.materials.append(mt); o = bpy.data.objects.new(n, me); COL.objects.link(o); s.piel.append(e)
        # fusil cruzado en la espalda: boca arriba, hacia el hombro derecho; acostado de lado (el cerrojo, para afuera) y apoyado en la ropa
        hs = s.F["hueso"]; k0 = int(np.abs(s.H[:, hs, 0, 2]).argmin()); C = np.vstack([s.H[k0, hs], [0, 0, 0, 1]]); d_ = np.array([-0.50, 0.866, 0]); up = np.array([0.866, 0.50, 0]); R_ = np.c_[np.cross(up, -d_), up, -d_]; tr = np.vstack([s.piel_en(e, s.H[k0])[0][e["tronco"]] for e in s.piel if not e["camo"]])
        bo_, cu_ = np.array(s.F["boca"]), np.array(s.F["culata"]); me_ = np.array([0, bo_[1] - 0.02, (bo_[2] + cu_[2]) / 2]); pc = np.array([0.02, C[1, 3] + 0.0, 0]); q_ = tr[:, :2] - pc[:2]; ce = (np.abs(q_ @ up[:2]) < 0.07) & (np.abs(q_ @ d_[:2]) < 0.34); pc[2] = np.percentile(tr[ce, 2], 1.5) - q.get("aire", 0.048) - (0.05 if any(e["camo"] for e in s.piel) else 0)
        D = np.eye(4); D[:3, :3] = R_; D[:3, 3] = pc - R_ @ me_; s.rel = np.linalg.inv(C) @ D; s.F["boca"], s.F["culata"] = [list((s.rel @ np.r_[z_, 1])[:3]) for z_ in (bo_, cu_)]; s.rig = [(o, h_, Matrix(s.rel.tolist()) @ x_) for o, h_, x_ in s.rig]
        # correa del fusil: cinta sobre el pecho
        s.K = 72; me = bpy.data.meshes.new("correa"); me.from_pydata([(0, 0, 0)] * (s.K * 2), [], [(i, i + 1, i + 1 + s.K, i + s.K) for i in range(s.K - 1)]); me.polygons.foreach_set("use_smooth", [True] * (s.K - 1)); k = NT("correa"); k.b.inputs["Base Color"].default_value = (0.018, 0.017, 0.014, 1); k.b.inputs["Roughness"].default_value = 0.8
        me.materials.append(k.m); o = bpy.data.objects.new("correa", me); COL.objects.link(o); so = o.modifiers.new("s", "SOLIDIFY"); so.thickness = 0.003; so.offset = 0; s.cor = me; print("camina", q["p"], d["actor"]["op"], "a", round(s.v, 2), "m/s")
    def piel_en(s, e, H):
        B = np.einsum("bij,bjk->bik", H[e["bi"]], e["bp"]); G = np.einsum("vw,vwij->vij", e["we"], B[e["bo"]]); return np.einsum("vij,vj->vi", G[:, :, :3], e["V"]) + G[:, :, 3], G
    def poner(s, x, z, giro, fase):
        f = (fase % 1.0) * s.N; i = int(f); a = f - i; H = s.H[i % s.N] * (1 - a) + s.H[(i + 1) % s.N] * a; W = Matrix.Translation((x, 0, z)) @ Matrix.Rotation(math.radians(giro), 4, "Y"); A = np.array(G2B @ W); tr = []
        for e in s.piel:
            v, G = s.piel_en(e, H); n = np.einsum("vij,vj->vi", G[:, :, :3], e["N"]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
            if e["camo"]:                                                       # tiras del ghillie: la cuenta de camuflaje.gdshader (exportar_arte.gd, _tiras)
                tg, uv2, cu = e["camo"]; tt = np.einsum("vij,vj->vi", G[:, :, :3], tg); tt /= np.maximum(np.linalg.norm(tt, axis=1, keepdims=True), 1e-9); t = cu[:, 0] / 255; zona = np.floor(cu[:, 1] / 17 + 0.5); cb = cu[:, 2] / 255; ca = cu[:, 3] / 255
                giro_ = (cb - 0.5) * 2.2; la = uv2[:, 1]; ar = np.clip((n[:, 1] - 0.35) / 0.6, 0, 1); ar = ar * ar * (3 - 2 * ar); g = np.array([0, -1.0, 0]); cae = g - n * np.minimum(n @ g, 0)[:, None]; pe = tt - n * np.minimum((tt * n).sum(1), 0)[:, None]
                di = cae + pe * (0.18 + 0.8 * ar)[:, None] + n * 0.06; di /= np.linalg.norm(di, axis=1, keepdims=True); p = v + di * (la * t)[:, None] + n * (0.010 + (0.02 + ca * 0.05) * np.sin(3.1416 * np.minimum(t * 0.9 + 0.08, 1)))[:, None]; p[:, 1] -= la * np.where(zona == 0, 0.55, 0.16) * t * t * ar
                sd = np.cross(di, n) + 0.0001; sd /= np.linalg.norm(sd, axis=1, keepdims=True); sd = sd * np.cos(giro_)[:, None] + np.cross(di, sd) * np.sin(giro_)[:, None]; v = p + sd * uv2[:, :1]; n = n + np.array([0, 0.30, 0]) + sd * (np.sign(uv2[:, 0]) * 0.45)[:, None]; n /= np.linalg.norm(n, axis=1, keepdims=True)
            else: tr.append(v[e["tronco"]])
            me = e["me"]; me.vertices.foreach_set("co", (v @ A[:3, :3].T + A[:3, 3]).astype(np.float32).ravel()); me.normals_split_custom_set_from_vertices((n @ A[:3, :3].T).tolist()); me.update()
        C = np.vstack([H[s.rig[0][1]], [0, 0, 0, 1]])
        for o, _h, x_ in s.rig: o.matrix_world = G2B @ W @ Matrix(C.tolist()) @ x_ @ B2G
        bo_, cu_ = [(C @ np.array(s.F[k] + [1.0]))[:3] for k in ("boca", "culata")]; u = bo_ - cu_; L_ = np.linalg.norm(u); u /= L_; f_ = C[:3, 2] / np.linalg.norm(C[:3, 2]); f_ = f_ - u * (f_ @ u); f_ /= np.linalg.norm(f_); no = np.cross(u, f_); T_ = np.vstack(tr) - cu_; T_ = T_[np.abs(T_ @ no) < 0.03]
        a_, b_ = np.array([min(0.66 * L_, 0.80), 0.0]), np.array([0.10, 0.0]); h = casco2(np.vstack([np.c_[T_ @ u, T_ @ f_], a_[None], b_[None]])); c0 = h.mean(0); ex = h + (h - c0) / np.linalg.norm(h - c0, axis=1, keepdims=True) * 0.007; ia, ib = [int(np.linalg.norm(h - z_, axis=1).argmin()) for z_ in (a_, b_)]
        def cam_(i, j, p): r = [i]; [r.append((r[-1] + p) % len(h)) for _ in range(len(h)) if r[-1] != j]; return ex[r]
        c1, c2 = cam_(ia, ib, 1), cam_(ia, ib, -1); c = c1 if c1[:, 1].max() > c2[:, 1].max() else c2; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; r = np.linspace(0, l[-1], s.K); P = cu_ + np.interp(r, l, c[:, 0])[:, None] * u + np.interp(r, l, c[:, 1])[:, None] * f_
        s.cor.vertices.foreach_set("co", (np.vstack([P - no * 0.018, P + no * 0.018]) @ A[:3, :3].T + A[:3, 3]).astype(np.float32).ravel()); s.cor.update()

if VI.get("marcha"):
    for q in VI["marcha"]["gente"]: GENTE.append(Caminante(q))

# ───────── el portón de la nave: dos hojas de acero que se abren y, detrás, la luz
def caja(nombre, papel, c, t, col, **kw):
    """caja(centro, tamaño) en coordenadas de Godot"""
    x, y, z = (np.array(t) / 2).tolist(); v = [(sx * x, sy * y, sz * z) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]; me = bpy.data.meshes.new(nombre)
    me.from_pydata([gb(p) for p in v], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    ca = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER"); ca.data.foreach_set("color", [*lin(col), 1.0] * len(me.loops)); k = "por_" + papel
    if k not in MATS: MATS[k] = mat_mapa(k, papel, **kw)
    me.materials.append(MATS[k]); o = bpy.data.objects.new(nombre, me); COL.objects.link(o); o.location = gb(c); return o
HOJAS = []
if VI.get("porton"):
    G = VI["porton"]; z = G["z"]; an, al = G["ancho"], G["alto"]; gris, osc = (0.30, 0.33, 0.36), (0.13, 0.15, 0.17); ac = dict(rug=0.5, bump=0.25, metal=0.5, desgaste=0.6)
    for x0, x1, y0, y1 in ((-9.2, -an / 2, 0, 12), (an / 2, 9.2, 0, 12), (-an / 2, an / 2, al, 12)): caja("muro", "hormigon", ((x0 + x1) / 2, (y0 + y1) / 2, z), (x1 - x0, y1 - y0, 0.5), gris, rug=0.8, bump=0.4)
    for sx in (-1, 1): caja("jamba", "metal", (sx * (an / 2 + 0.2), al / 2, z + 0.3), (0.5, al + 0.4, 0.5), (0.75, 0.55, 0.10), **ac)
    caja("dintel", "metal", (0, al + 0.25, z + 0.3), (an + 1.0, 0.55, 0.5), (0.75, 0.55, 0.10), **ac)
    for sx in (-1, 1):
        ps = [caja("hoja", "metal", (0, 0, 0), (an / 2, al, 0.16), osc, **ac)] + [caja("nervio", "metal", (0, (j - 2.5) * al / 6, 0.14), (an / 2 - 0.2, 0.22, 0.16), gris, **ac) for j in range(6)] + [caja("nervio", "metal", ((j - 1) * an / 6, 0, 0.12), (0.2, al - 0.2, 0.14), gris, **ac) for j in range(3)]
        HOJAS.append((sx, [(o, o.location.copy()) for o in ps]))
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.active_object; o.location = gb((0, 6, z - G.get("fondo", 16))); o.scale = (40, 26, 1); o.rotation_euler = (math.pi / 2, 0, 0); k = NT("luz_porton"); k.b.inputs["Base Color"].default_value = (0, 0, 0, 1); k.b.inputs["Emission Color"].default_value = tuple(G.get("color", [1.0, 0.86, 0.68])) + (1,); q = k.n("SeparateXYZ"); k.l(k.n("NewGeometry").outputs["Position"], q.inputs[0])            # más fuerte al medio y abajo: un sol detrás de la bruma
    rx = k.mat("MULTIPLY", q.outputs[0], 1 / 6.5); ry = k.mat("MULTIPLY", k.mat("SUBTRACT", q.outputs[2], 2.6), 1 / 5.0); r2 = k.mat("ADD", k.mat("MULTIPLY", rx, rx), k.mat("MULTIPLY", ry, ry)); k.l(k.mat("MULTIPLY", k.mat("ADD", k.mat("EXPONENT", k.mat("MULTIPLY", r2, -1.0), None), 0.035), G.get("luz", 6.0)), k.b.inputs["Emission Strength"]); o.data.materials.append(k.m)
    caja("piso_afuera", "losa", (0, -0.14, z - 12), (60, 0.2, 40), (0.35, 0.36, 0.37), rug=0.35, bump=0.2)
if VI.get("bruma"):                                                             # aire con polvo: los rayos de luz se ven
    b = VI["bruma"]; bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.active_object; o.location = gb(b["c"]); o.scale = (b["t"][0], b["t"][2], b["t"][1]); m = bpy.data.materials.new("bruma"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); o_ = t.nodes.new("ShaderNodeOutputMaterial"); v_ = t.nodes.new("ShaderNodeVolumeScatter")
    v_.inputs["Density"].default_value = b["d"]; v_.inputs["Anisotropy"].default_value = b.get("g", 0.55); t.links.new(v_.outputs[0], o_.inputs["Volume"]); o.data.materials.append(m)

# ───────── las filas de tubos se encienden una detrás de otra
TUBOS = []
if VI.get("encendido"):
    for m_ in [m for n, m in MATS.items() if isinstance(n, str) and n.endswith(("luz_tubo", "luz_foco"))]:
        t = m_.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); oi = t.nodes.new("ShaderNodeObjectInfo"); mu = t.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = b.inputs["Emission Strength"].default_value
        se = t.nodes.new("ShaderNodeSeparateColor"); t.links.new(oi.outputs["Color"], se.inputs[0]); t.links.new(se.outputs[0], mu.inputs[0]); t.links.new(mu.outputs[0], b.inputs["Emission Strength"])
    for o in COL.objects:
        if o.name.split(".")[0].endswith(("luz_tubo", "luz_foco")): bb = [o.matrix_world @ Vector(c) for c in o.bound_box]; TUBOS.append((o, -sum(v.y for v in bb) / 8))
    TUBOS.sort(key=lambda q: q[1]); print("tubos:", [round(z, 1) for _o, z in TUBOS])

AGUAS = []                                                                      # (nodo, corrimiento por segundo, base)
for m_, vel in (("Vertederos", (0, 0, 0.07 * 9.0)), ("Rio", (0.0, 0.9, 0.0)), ("Embalse", (0.12, 0.10, 0.0)), ("mar", (0.25, 0.5, 0.0))):
    if m_ in MATS or m_ in bpy.data.materials:
        for nd in bpy.data.materials[m_].node_tree.nodes:
            if nd.type == "MAPPING": AGUAS.append((nd, np.array(vel) * VI.get("agua", 1.0), np.array(nd.inputs["Location"].default_value)))

def al_cuadro(i):
    t = i / FPS; C = VI["cam"]; e = curva(C, t, "ojo", 3); m = curva(C, t, "mira", 3); cam.location = gb(e); cam.rotation_euler = (gb(m) - cam.location).to_track_quat("-Z", "Y").to_euler()
    if "lente" in C[0]: cd.lens = float(curva(C, t, "lente", 1)[0])
    if "foco" in C[0]: cd.dof.focus_distance = float(curva(C, t, "foco", 1)[0])
    for nd, v, b in AGUAS: nd.inputs["Location"].default_value = (b + v * t).tolist()
    if VI.get("marcha"):
        M = VI["marcha"]; tt = (t + M.get("desde", 0.0)) * M.get("ritmo", 1.0)
        for g in GENTE: g.poner(g.q["x"], g.q["z"] + M["vel"] * tt * (1 if M.get("giro", 0) == 0 else -1), M.get("giro", 0) + g.q.get("giro", 0), g.q.get("fase", 0) + tt * (M["vel"] / g.v) / g.largo)
    if TUBOS:                                                                   # {"t": cuándo prende la primera, "paso": segundos entre filas, "z": desde dónde}
        E = VI["encendido"]; fila = 0
        for o, z in TUBOS:
            if z < E["z"]: o.color = (E.get("antes", 0.0),) * 3 + (1,); continue
            q = t - E["t"] - fila * E["paso"]; fila += 1; v_ = 0.0 if q < 0 else (1.6 if q < 0.07 else 0.25 if q < 0.13 else 1.0); o.color = (v_, v_, v_, 1)
    if HOJAS:
        G = VI["porton"]; a = np.clip((t - G["abre"][0]) / (G["abre"][1] - G["abre"][0]), 0, 1); a = a * a * (3 - 2 * a)
        for sx, ps in HOJAS:
            for o, b in ps: o.location = b + gb((sx * G["ancho"] * (0.25 + 0.5 * a), G["alto"] / 2, G["z"]))

def rendir(lista):
    import time
    cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"; cy.denoising_prefilter = "ACCURATE"; sc.render.use_persistent_data = True; cy.seed = 13
    sys.path.insert(0, AQUI); import revelar; revelar.nodos(sc, T, None); sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"; os.makedirs(SAL, exist_ok=True)
    for i in lista:
        r = os.path.join(SAL, "%05d.png" % i)
        if os.path.exists(r): continue
        t0 = time.time(); al_cuadro(i); sc.render.filepath = r; bpy.ops.render.render(write_still=True); print("CUADRO", i, round(time.time() - t0, 1), "s", flush=True)
