# TIRO A LA CABEZA (portada): lo ejecuta arte.py con "extra": "cabeza.py". El soldado de perfil mirando a la izquierda; la bala viene de la izquierda y sale por
# la nuca. T["golpe"]: {"tau": 0…1 cuánto se abrió, "bala": m desde la salida (negativo = todavía no llegó), "sem"}. Todo es una función del tiempo con la misma
# semilla: las fotos de una serie son el mismo golpe en distintos instantes y se pueden fundir una con otra.
import bmesh
GO = T["golpe"]; TAU = GO["tau"]; RG = np.random.default_rng(GO.get("sem", 4))
_v = []
for o in COL.objects:
    if o.get("tipo") == "personaje":
        a_ = np.empty(len(o.data.vertices) * 3, dtype=np.float32); o.data.vertices.foreach_get("co", a_); M_ = np.array(o.matrix_world); _v.append(a_.reshape(-1, 3) @ M_[:3, :3].T + M_[:3, 3])
_v = np.concatenate(_v); top = _v[:, 2].max(); cab = _v[_v[:, 2] > top - 0.27]
ALT = GO.get("alto", 0.125); fr = cab[np.abs(cab[:, 2] - (top - ALT)) < 0.03]; yc = float(np.median(cab[:, 1]))
fr = fr[np.abs(fr[:, 1] - yc) < 0.05]; X0, X1 = float(fr[:, 0].min()), float(fr[:, 0].max()); Z0 = top - ALT
ENT_ = Vector((X0, yc, Z0)); SAL_ = Vector((X1 - 0.012, yc, Z0 + 0.005)); DIR = (SAL_ - ENT_).normalized()
print("cabeza: alto", round(top, 3), "entra", [round(x, 3) for x in ENT_], "sale", [round(x, 3) for x in SAL_])
e1 = DIR.cross(Vector((0, 0, 1))).normalized(); e2 = e1.cross(DIR)

def sangre_mat():
    k = NT("sangre"); b = k.b; b.inputs["Base Color"].default_value = (0.30, 0.004, 0.004, 1); b.inputs["Roughness"].default_value = 0.09; b.inputs["Subsurface Weight"].default_value = 0.55
    b.inputs["Subsurface Radius"].default_value = (0.030, 0.003, 0.002); b.inputs["Subsurface Scale"].default_value = 1.0; b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.03; b.inputs["Specular IOR Level"].default_value = 0.7; return k.m
SANGRE = sangre_mat()
def objeto(nombre, v, f, mat, suave=True):
    me = bpy.data.meshes.new(nombre); me.from_pydata(v.tolist() if hasattr(v, "tolist") else v, [], f.tolist() if hasattr(f, "tolist") else f); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = suave
    o = bpy.data.objects.new(nombre, me); COL.objects.link(o); return o
def cono(n, abre, ex=1.0):
    """Rumbos dentro del cono de salida (más juntos al centro)."""
    th = np.radians(abre) * np.abs(RG.normal(0, 0.55, n)) ** ex; ph = RG.uniform(0, 2 * np.pi, n); D = np.array(DIR); A_ = np.array(e1); B_ = np.array(e2)
    return D[None] * np.cos(th)[:, None] + (A_[None] * np.cos(ph)[:, None] + B_[None] * np.sin(ph)[:, None]) * np.sin(th)[:, None]
def hebras(n, abre, largo, rad, org, dirs=None, seg=26, lados=7):
    """Hilos de líquido: nacen en la herida, se afinan y se cortan en cuentas."""
    d = cono(n, abre) if dirs is None else dirs; vel = RG.uniform(0.25, 1.0, n) ** 1.3; V = []; F = []; k0 = 0
    cola = RG.uniform(0.0, 0.35, n); f1 = RG.uniform(0, 6.28, n); f2 = RG.uniform(6, 15, n); gr = RG.uniform(0.35, 1.0, n) ** 1.6
    for i in range(n):
        L_ = largo * vel[i] * TAU; t = np.linspace(cola[i], 1.0, seg); a = d[i]; p1 = np.cross(a, [0.3, 0.2, 0.93]); p1 /= np.linalg.norm(p1); p2 = np.cross(a, p1)
        c = np.array(org)[None] + a[None] * (t * L_)[:, None] + (p1[None] * np.sin(t * 5 + f1[i])[:, None] + p2[None] * np.cos(t * 4 + f1[i] * 2)[:, None]) * (0.05 * L_ * t)[:, None]; c[:, 2] -= 0.10 * (t * TAU) ** 2 * largo * 0.6
        r = rad * gr[i] * (1.0 - 0.72 * t) * (0.62 + 0.55 * np.sin(t * f2[i] + f1[i]) ** 2) * (0.35 + 0.65 * TAU ** 0.4); r[-3:] *= [1.5, 1.7, 0.5]; r[0] *= 0.4
        an = np.linspace(0, 2 * np.pi, lados, endpoint=False); q = c[:, None] + r[:, None, None] * (p1[None, None] * np.cos(an)[None, :, None] + p2[None, None] * np.sin(an)[None, :, None]); V.append(q.reshape(-1, 3))
        for s_ in range(seg - 1):
            for l in range(lados): x0 = k0 + s_ * lados; F.append((x0 + l, x0 + (l + 1) % lados, x0 + lados + (l + 1) % lados, x0 + lados + l))
        F.append(tuple(k0 + l for l in reversed(range(lados)))); F.append(tuple(k0 + (seg - 1) * lados + l for l in range(lados))); k0 += seg * lados
    return np.concatenate(V), F
def gotas(n, abre, largo, tam, org, estira=2.2, ex=1.0):
    """Gotas: bolitas estiradas en el sentido en que vuelan; las chicas llegan más lejos y son muchas más."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0); bv = np.array([x.co[:] for x in bm.verts]); bf = np.array([[x.index for x in f.verts] for f in bm.faces]); bm.free()
    d = cono(n, abre, ex); s = RG.uniform(0.04, 1.0, n) ** 0.75; r = tam * (0.12 + RG.pareto(2.3, n).clip(0, 6) * 0.30); dist = largo * s * TAU * (1.15 - 0.5 * np.minimum(r / (tam * 2), 1)); V = []; F = []
    for i in range(n):
        a = d[i]; p1 = np.cross(a, [0.3, 0.2, 0.93]); p1 /= np.linalg.norm(p1); p2 = np.cross(a, p1); c = np.array(org) + a * dist[i] + RG.normal(0, 0.012 + 0.05 * dist[i], 3); c[2] -= 0.12 * (s[i] * TAU) ** 2 * largo * 0.5
        V.append(c + r[i] * (bv[:, :1] * a[None] * RG.uniform(1.0, estira) + bv[:, 1:2] * p1[None] + bv[:, 2:] * p2[None])); F.append(bf + i * len(bv))
    return np.concatenate(V), np.concatenate(F)
def unir(o, vox):
    m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = vox * (2.0 if PREVIA else 1.0); m.use_smooth_shade = True; q = o.modifiers.new("s", "SMOOTH"); q.factor = 0.5; q.iterations = 3

def niebla_roja(org, largo, abre, dens, color=(0.62, 0.015, 0.012)):
    """Bruma fina en cono: volumen con ruido."""
    R_ = largo * math.tan(math.radians(abre)); bpy.ops.mesh.primitive_cube_add(size=2.0); o = bpy.context.active_object; o.scale = (largo * 0.62, R_ * 1.15, R_ * 1.15); o.rotation_euler = DIR.to_track_quat("X", "Z").to_euler(); o.location = org + DIR * largo * 0.55
    m = bpy.data.materials.new("bruma"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N_ = t.nodes.new; L_ = t.links.new; out_ = N_("ShaderNodeOutputMaterial"); vo = N_("ShaderNodeVolumePrincipled"); L_(vo.outputs[0], out_.inputs["Volume"]); vo.inputs["Color"].default_value = color + (1,); vo.inputs["Anisotropy"].default_value = 0.55
    tc = N_("ShaderNodeTexCoord"); sx = N_("ShaderNodeSeparateXYZ"); L_(tc.outputs["Object"], sx.inputs[0])
    def ma(op, a, b=None, cl=False):
        x = N_("ShaderNodeMath"); x.operation = op; x.use_clamp = cl
        for i, w_ in enumerate((a, b)):
            if w_ is None: continue
            if isinstance(w_, (int, float)): x.inputs[i].default_value = w_
            else: L_(w_, x.inputs[i])
        return x.outputs[0]
    u = ma("ADD", ma("MULTIPLY", sx.outputs[0], 0.5), 0.5); r = ma("SQRT", ma("ADD", ma("POWER", sx.outputs[1], 2.0), ma("POWER", sx.outputs[2], 2.0)))
    ns = N_("ShaderNodeTexNoise"); mp = N_("ShaderNodeMapping"); mp.inputs["Location"].default_value = (3.1, 1.7, GO.get("sem", 4)); mp.inputs["Scale"].default_value = (1.4, 1.9, 1.9); L_(tc.outputs["Object"], mp.inputs[0]); L_(mp.outputs[0], ns.inputs["Vector"]); ns.inputs["Scale"].default_value = 1.9; ns.inputs["Detail"].default_value = 9.0; ns.inputs["Roughness"].default_value = 0.68; ns.inputs["Distortion"].default_value = 0.6
    ab = ma("ADD", ma("MULTIPLY", ma("POWER", u, 0.75), 0.92), 0.05); borde = ma("SUBTRACT", 1.0, ma("DIVIDE", r, ab), True); nn = ma("MULTIPLY", ma("SUBTRACT", ns.outputs[0], 0.46), 6.5, True)
    fin = ma("MULTIPLY", ma("SUBTRACT", 1.0, u, True), 1.6, True); L_(ma("MULTIPLY", ma("MULTIPLY", ma("MULTIPLY", borde, nn), fin), dens), vo.inputs["Density"]); o.data.materials.append(m); return o

if TAU > 0:
    v, f = hebras(150 if PREVIA else 260, 30, 0.42, 0.0085, SAL_ - DIR * 0.012); o = objeto("hebras", v, f, SANGRE); unir(o, 0.0016)
    v, f = gotas(2200 if PREVIA else 7000, 34, 0.80, 0.0030, SAL_); objeto("gotas", v, f, SANGRE)
    v, f = gotas(500 if PREVIA else 2500, 60, 0.40, 0.0016, SAL_, ex=0.7); objeto("gotas2", v, f, SANGRE)
    niebla_roja(SAL_ - DIR * 0.02, 0.62 * TAU ** 0.8 + 0.05, 32, GO.get("bruma", 13.0) / (0.30 + TAU))
    # por la entrada vuelve un poco
    D0 = DIR; DIR = -D0; TA = TAU; TAU = TA * 0.8
    v, f = gotas(260 if PREVIA else 900, 40, 0.16, 0.0014, ENT_ + D0 * 0.01); objeto("gotas3", v, f, SANGRE); niebla_roja(ENT_ + D0 * 0.02, 0.10 * TA + 0.03, 34, 24.0); DIR = D0; TAU = TA
    # pedazos: hueso y tela
    hu = NT("hueso_h"); hu.b.inputs["Base Color"].default_value = (0.75, 0.62, 0.48, 1); hu.b.inputs["Roughness"].default_value = 0.45; te = NT("tela_h"); te.b.inputs["Base Color"].default_value = tuple(GO.get("tela", [0.03, 0.045, 0.02])) + (1,); te.b.inputs["Roughness"].default_value = 0.95
    for mt, n, tam, lg in ((hu.m, 46, 0.0085, 0.55), (te.m, 34, 0.012, 0.42)):
        d = cono(n, 34); s = RG.uniform(0.25, 1.0, n); V = []; F = []; k0 = 0
        for i in range(n):
            p = RG.normal(0, 1, (9, 3)); p /= np.linalg.norm(p, axis=1)[:, None]; p *= tam * RG.uniform(0.35, 1.0) * np.array([1.0, RG.uniform(0.4, 0.9), 0.22]); q = np.linalg.qr(RG.normal(0, 1, (3, 3)))[0]; p = p @ q + np.array(SAL_) + d[i] * lg * s[i] * TAU
            bm = bmesh.new(); vs_ = [bm.verts.new(x) for x in p]; bmesh.ops.convex_hull(bm, input=vs_); bm.verts.ensure_lookup_table(); bm.verts.index_update(); V += [x.co[:] for x in bm.verts]; F += [tuple(x.index + k0 for x in f_.verts) for f_ in bm.faces]; k0 += len(bm.verts); bm.free()
        objeto("pedazos", V, F, mt, False)

# la bala: la misma forma del juego, de cobre; al salir va abierta
def bala(pos, d, cal=0.0086, esc=2.3, hongo=False):
    pr = [(0, 0.0)] + [(x, math.sqrt(max(0.0, 1 - ((2.2 - x) / 2.2) ** 2.0)) * 0.5) for x in np.linspace(0.05, 2.2, 14)] + [(3.6, 0.5), (3.62, 0.485), (3.72, 0.485), (3.74, 0.5), (4.6, 0.42), (4.62, 0.0)]
    if hongo: pr = [(0, 0.0), (0.05, 0.55), (0.22, 0.92), (0.45, 1.0), (0.62, 0.86), (0.72, 0.56), (0.95, 0.5), (2.3, 0.5), (2.32, 0.485), (2.42, 0.485), (2.44, 0.5), (3.2, 0.44), (3.22, 0.0)]
    n = 48; V = []; F = []; k = cal * esc
    for x, r in pr:
        for j in range(n): a = 2 * math.pi * j / n; g = 1.0 if not hongo or x > 0.8 else 1.0 + 0.16 * math.cos(a * 6) - 0.05 * math.cos(a * 11); V.append((-x * k, r * g * k * math.cos(a), r * g * k * math.sin(a)))
    for i in range(len(pr) - 1):
        for j in range(n): F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))
    m = NT("cobre"); m.b.inputs["Base Color"].default_value = (0.86, 0.42, 0.20, 1); m.b.inputs["Metallic"].default_value = 1.0; m.b.inputs["Roughness"].default_value = 0.22
    wv = m.n("TexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "DIAGONAL"; wv.inputs["Scale"].default_value = 90.0; wv.inputs["Distortion"].default_value = 0.4; m.l(m.n("TexCoord").outputs["Object"], wv.inputs[0]); bu = m.n("Bump"); bu.inputs["Strength"].default_value = 0.25; bu.inputs["Distance"].default_value = 0.0004; m.l(wv.outputs["Fac"], bu.inputs["Height"]); m.l(bu.outputs[0], m.b.inputs["Normal"])
    o = objeto("bala", V, F, m.m); o.location = pos; o.rotation_euler = d.to_track_quat("X", "Z").to_euler(); return o
bl = GO["bala"]; PB = SAL_ + DIR * bl if bl > 0 else ENT_ + DIR * bl; bala(PB, (DIR + (Vector((0, 0.10, -0.12)) if bl > 0 else Vector())).normalized(), hongo=bl > 0)

# la estela: remolino de aire desde la izquierda hasta la entrada
fin_ = ENT_ if bl > 0 else PB - DIR * 0.03; ini_ = ENT_ - DIR * 3.0; me_ = []; n_ = 900
es = NT("estela"); es.t.nodes.remove(es.b) if hasattr(es, "t") else None
m = bpy.data.materials.new("estela"); m.use_nodes = True; t_ = m.node_tree; t_.nodes.clear(); ou = t_.nodes.new("ShaderNodeOutputMaterial"); mx = t_.nodes.new("ShaderNodeMixShader"); tp = t_.nodes.new("ShaderNodeBsdfTransparent"); em = t_.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (1.0, 0.93, 0.82, 1); em.inputs[1].default_value = GO.get("estela", 0.9); mx.inputs[0].default_value = 0.34
t_.links.new(tp.outputs[0], mx.inputs[1]); t_.links.new(em.outputs[0], mx.inputs[2]); t_.links.new(mx.outputs[0], ou.inputs[0])
for h_ in range(3):
    cu = bpy.data.curves.new("est", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0011; sp = cu.splines.new("POLY"); sp.points.add(n_ - 1)
    for i in range(n_):
        u = i / (n_ - 1); p = ini_.lerp(fin_, u); s_ = (1 - u) * 3.0; r = 0.0035 + 0.009 * min(s_, 1.6); a = s_ * 95.0 + h_ * 2.094
        p = p + e1 * (math.cos(a) * r) + e2 * (math.sin(a) * r); sp.points[i].co = (p.x, p.y, p.z, 1); sp.points[i].radius = 0.5 + 0.9 * min(s_, 1.4)
    o = bpy.data.objects.new("est", cu); cu.materials.append(m); COL.objects.link(o); o.visible_shadow = False
