"""LA CUMBRE (BLACK VEIL) · nieve, roca, piedra, tablas y niebla del mapa. Lo corre arte.py con "extra" (acá adentro existen NT, foto, lin, MATS, T, bpy,
PREVIA). Es el mismo de las fotos de muestra aprobadas (Operación Nexus: tools/arte/cumbre/nieve.py), sin la parte del operador."""
def _bsdf_nieve(k, pos, normal=None):
    """Nieve: blanca, un poco translúcida, con grano fino y ondulado del viento."""
    b = k.n("BsdfPrincipled"); f = k.ruido(pos, 0.55, 5.0, 0.55); g = k.ruido(pos, 9.0, 6.0, 0.6); s = k.ruido(pos, 220.0, 2.0, 0.6)
    k.l(k.mezcla(k.rampa(f, 0.35, 0.65), (0.80, 0.85, 0.92), (0.93, 0.95, 0.98)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.62; b.inputs["Specular IOR Level"].default_value = 0.35
    b.inputs["Subsurface Weight"].default_value = 0.35; b.inputs["Subsurface Radius"].default_value = (0.5, 0.8, 1.0); b.inputs["Subsurface Scale"].default_value = 0.04
    h = k.mat("ADD", k.mat("ADD", k.mat("MULTIPLY", f, 1.0), k.mat("MULTIPLY", g, 0.16)), k.mat("MULTIPLY", s, 0.012))
    bu = k.n("Bump"); bu.inputs["Strength"].default_value = 0.55; bu.inputs["Distance"].default_value = 0.10; k.l(h, bu.inputs["Height"]); k.l(bu.outputs[0], b.inputs["Normal"])
    return b

class _K(NT):                                                                    # abrir un material que ya existe
    def __init__(s, m): s.m = m; s.t = m.node_tree; s.out = next(n for n in s.t.nodes if n.type == "OUTPUT_MATERIAL"); s.b = next(n for n in s.t.nodes if n.type == "BSDF_PRINCIPLED")

def _mezclar(k, fac, b2):
    m = k.n("MixShader"); k.l(fac, m.inputs[0]); k.l(k.b.outputs[0], m.inputs[1]); k.l(b2.outputs[0], m.inputs[2]); k.l(m.outputs[0], k.out.inputs[0])

def _montana(nombre, escala, umbral, ruido_m):
    """Roca real en las paredes y nieve donde se junta: en lo que mira para arriba, con el borde roto."""
    k = NT(nombre); geo = k.n("NewGeometry"); P = geo.outputs["Position"]
    ve = k.n("VectorMath", operation="SCALE"); ve.inputs["Scale"].default_value = 1.0 / escala; k.l(P, ve.inputs[0]); pos = ve.outputs[0]
    d = foto(k, "canon", pos, "diff"); h = foto(k, "canon", pos, "disp"); bw = k.n("RGBToBW"); k.l(d, bw.inputs[0])
    g = k.n("CombineColor"); v = k.mat("MULTIPLY", k.mat("DIVIDE", bw.outputs[0], TI["canon"]["gris"]), 0.20); [k.l(v, g.inputs[i]) for i in range(3)]
    fr = k.ruido(P, 0.06 / escala * 6, 5.0); k.l(k.mezcla(1.0, g.outputs[0], k.mezcla(fr, (0.80, 0.86, 1.0), (1.08, 0.97, 0.86)), "MULTIPLY"), k.b.inputs["Base Color"])
    k.b.inputs["Roughness"].default_value = 0.88; bu = k.n("Bump"); bu.inputs["Strength"].default_value = 1.0; bu.inputs["Distance"].default_value = 0.35 * escala; k.l(h, bu.inputs["Height"]); k.l(bu.outputs[0], k.b.inputs["Normal"])
    sx = k.n("SeparateXYZ"); k.l(bu.outputs[0], sx.inputs[0]); n1 = k.ruido(P, 1.0 / ruido_m, 8.0, 0.66)
    f = k.mat("ADD", sx.outputs[2], k.mat("MULTIPLY", k.mat("SUBTRACT", n1, 0.5), 0.9)); sn = k.n("SeparateXYZ"); k.l(geo.outputs["Normal"], sn.inputs[0])
    f = k.mat("ADD", k.mat("MULTIPLY", f, 0.55), k.mat("MULTIPLY", sn.outputs[2], 0.45))
    _mezclar(k, k.rampa(f, umbral - 0.07, umbral + 0.07), _bsdf_nieve(k, P)); return k.m

def _nevado(m):
    """Lo que ya viene pintado casi blanco en el modelo (capas de nieve de las piezas) → nieve de verdad."""
    k = _K(m); vc = k.n("VertexColor", layer_name="col").outputs["Color"]; di = k.n("VectorMath", operation="DISTANCE"); k.l(vc, di.inputs[0]); di.inputs[1].default_value = lin((0.93, 0.95, 0.985))
    _mezclar(k, k.rampa(di.outputs["Value"], 0.16, 0.07), _bsdf_nieve(k, k.n("NewGeometry").outputs["Position"]))

def _tablas(m, eje, ancho):
    """Paño LISO: las tablas (junta, tono de cada una y relieve) están sólo en la imagen. `eje`: 2 = una arriba de otra (paredes), 1 = a lo largo (pisos)."""
    k = _K(m); sx = k.n("SeparateXYZ"); k.l(k.n("NewGeometry").outputs["Position"], sx.inputs[0]); c = k.mat("DIVIDE", sx.outputs[eje], ancho)
    fr = k.mat("FRACT", c, 0.0); jun = k.rampa(k.mat("ABSOLUTE", k.mat("SUBTRACT", fr, 0.5), 0.0), 0.44, 0.49); wn = k.n("TexWhiteNoise", noise_dimensions="1D"); k.l(k.mat("FLOOR", c, 0.0), wn.inputs["W"])
    ori = k.b.inputs["Base Color"].links[0].from_socket; tono = k.mezcla(wn.outputs["Value"], (0.70, 0.70, 0.72), (1.30, 1.24, 1.16)); col = k.mezcla(1.0, ori, tono, "MULTIPLY"); k.l(k.mezcla(jun, col, (0.02, 0.014, 0.01)), k.b.inputs["Base Color"])
    bu = k.n("Bump"); bu.inputs["Strength"].default_value = 1.0; bu.inputs["Distance"].default_value = 0.03; k.l(k.mat("SUBTRACT", 1.0, jun), bu.inputs["Height"]); k.l(k.b.inputs["Normal"].links[0].from_socket, bu.inputs["Normal"]); k.l(bu.outputs[0], k.b.inputs["Normal"])

def _mamposteria(m):
    """Paño LISO: las piedras y el mortero están sólo en la imagen."""
    k = _K(m); sx = k.n("SeparateXYZ"); k.l(k.n("NewGeometry").outputs["Position"], sx.inputs[0]); u = k.n("CombineXYZ")
    k.l(k.mat("MULTIPLY", k.mat("ADD", sx.outputs[0], sx.outputs[1]), 1.55), u.inputs[0]); k.l(k.mat("MULTIPLY", sx.outputs[2], 2.9), u.inputs[1])
    a = k.n("TexVoronoi", voronoi_dimensions="2D", feature="DISTANCE_TO_EDGE"); b = k.n("TexVoronoi", voronoi_dimensions="2D"); [(k.l(u.outputs[0], q.inputs["Vector"]), setattr(q.inputs["Randomness"], "default_value", 0.78)) for q in (a, b)]
    pi = k.rampa(a.outputs["Distance"], 0.03, 0.09); bw = k.n("SeparateColor"); k.l(b.outputs["Color"], bw.inputs[0]); ori = k.b.inputs["Base Color"].links[0].from_socket
    col = k.mezcla(1.0, ori, k.mezcla(bw.outputs[0], (0.62, 0.64, 0.68), (1.45, 1.36, 1.24)), "MULTIPLY"); k.l(k.mezcla(pi, (0.30, 0.29, 0.27), col), k.b.inputs["Base Color"])
    bu = k.n("Bump"); bu.inputs["Strength"].default_value = 1.0; bu.inputs["Distance"].default_value = 0.06; k.l(k.rampa(a.outputs["Distance"], 0.02, 0.22), bu.inputs["Height"]); k.l(k.b.inputs["Normal"].links[0].from_socket, bu.inputs["Normal"]); k.l(bu.outputs[0], k.b.inputs["Normal"])

def _solo_nieve(nombre):
    k = NT(nombre); b = _bsdf_nieve(k, k.n("NewGeometry").outputs["Position"]); k.l(b.outputs[0], k.out.inputs[0]); return k.m

_nuevos = {}
for _n, _m in list(MATS.items()):
    if not isinstance(_n, str): continue
    b = _n
    for _p in ("m_", "w_", "p_", "x_", "r_"):
        if b.startswith(_p): b = b[len(_p):]
    if _n in ("Pico0", "Pico1"): _nuevos[_m] = _montana(_n, 3.0, 0.62, 3.2)
    elif _n == "Agujas": _nuevos[_m] = _montana(_n, 12.0, 0.52, 14.0)
    elif b == "nieve": _nuevos[_m] = _solo_nieve(_n)
    elif b == "piedra": _nuevos[_m] = mat_mapa(_n, "roca", rug=0.85, bump=0.6, propio=0.25); _mamposteria(_nuevos[_m])
    elif _n in ("m_w_madera", "w_madera"): _tablas(_m, 2, 0.21)
    elif _n in ("m_p_madera", "p_madera"): _tablas(_m, 1, 0.24)
    elif b.startswith("z_piezas"): _nevado(_m)
for _me in bpy.data.meshes:
    for _i, _m in enumerate(_me.materials):
        if _m in _nuevos: _me.materials[_i] = _nuevos[_m]
print("nieve puesta en", len(_nuevos), "materiales")

def _mar_de_nubes(y, z0):
    """Mar de nubes: bochas de varios tamaños una arriba de otra (como el coliflor de un cúmulo). Cerca, cada 1,3 m; lejos, cada 14 m."""
    rn = np.random.default_rng(7)
    def bochas(X, Y, r):                                                         # la bocha más cercana de una grilla movida al azar: media esfera
        n = 257; jx = rn.random((n, n)).astype(np.float32); jy = rn.random((n, n)).astype(np.float32); al = rn.random((n, n)).astype(np.float32) * 0.5 + 0.5
        cx = np.floor(X / r).astype(np.int32); cy = np.floor(Y / r).astype(np.int32); h = np.zeros_like(X)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                a, b = cx + i, cy + j; dx = (a + jx[a % n, b % n]) * r - X; dy = (b + jy[a % n, b % n]) * r - Y; h = np.maximum(h, al[a % n, b % n] * np.sqrt(np.clip(1.0 - (dx * dx + dy * dy) / (r * r * 0.92), 0, 1)))
        return h
    def onda(X, Y, l): return 0.5 + 0.5 * np.sin(X / l + 1.3 * np.sin(Y / l * 0.7)) * np.cos(Y / l * 0.9 + 0.8 * np.sin(X / l * 0.6))
    for nombre, lado, n, oct_, baja in (("nubes_cerca", 1100.0, 850 if PREVIA else 1000, ((52, 11), (21, 5.5), (8.5, 2.4), (3.6, 0.9)), 0.0), ("nubes_lejos", 9000.0, 640, ((260, 12), (110, 7), (45, 3)), 10.0)):
        l = np.linspace(-lado / 2, lado / 2, n, dtype=np.float32); X, Y = np.meshgrid(l, l, indexing="ij"); Z = np.zeros_like(X); m = 0.35 + 0.60 * onda(X, Y, lado * 0.045)
        for r, a in oct_: Z += bochas(X + 0.35 * Z, Y - 0.2 * Z, float(r)) * a * m
        borde = np.clip((lado / 2 - np.maximum(np.abs(X), np.abs(Y))) / (lado * 0.12), 0, 1); Z = Z * borde - (1 - borde) * 30.0 if baja == 0.0 else Z - baja - 40.0 * (np.maximum(np.abs(X), np.abs(Y)) < 480.0)
        v = np.stack([X, Y - z0, Z + y], axis=-1).reshape(-1, 3); q = np.arange(n * n, dtype=np.int32).reshape(n, n); f = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], axis=-1).reshape(-1, 4)
        me = bpy.data.meshes.new(nombre); me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set("vertex_index", f.ravel()); me.polygons.add(len(f))
        me.polygons.foreach_set("loop_start", np.arange(len(f), dtype=np.int32) * 4); me.polygons.foreach_set("loop_total", np.full(len(f), 4, dtype=np.int32)); me.polygons.foreach_set("use_smooth", np.ones(len(f), dtype=bool)); me.update()
        o = bpy.data.objects.new(nombre, me); COL.objects.link(o)
        k = NT(nombre); k.b.inputs["Base Color"].default_value = (0.80, 0.83, 0.88, 1); k.b.inputs["Roughness"].default_value = 1.0; k.b.inputs["Specular IOR Level"].default_value = 0.0
        sx = k.n("SeparateXYZ"); k.l(k.n("NewGeometry").outputs["Position"], sx.inputs[0]); alto = sum(a for _r, a in oct_)
        k.b.inputs["Emission Color"].default_value = (0.62, 0.75, 1.0, 1); k.l(k.rampa(sx.outputs[2], y - 2, y + alto * 0.6, 0.16, 0.05), k.b.inputs["Emission Strength"])       # la luz que rebota adentro de la nube
        me.materials.append(k.m)
if T.get("mar_de_nubes"): _mar_de_nubes(*T["mar_de_nubes"])

def _horizonte(col, hasta):
    """La niebla de abajo se funde con el cielo: sin raya en el horizonte."""
    t = bpy.context.scene.world.node_tree; o = next(n for n in t.nodes if n.type == "OUTPUT_WORLD"); s0 = o.inputs[0].links[0].from_socket
    k = NT.__new__(NT); k.t = t; g = k.n("TexCoord"); sx = k.n("SeparateXYZ"); k.l(g.outputs["Generated"], sx.inputs[0]); b = k.n("Background"); b.inputs[0].default_value = (*col, 1); m = k.n("MixShader")
    k.l(k.mat("POWER", k.rampa(sx.outputs[2], 0.0, hasta, 0.94, 0.0), 1.6), m.inputs[0]); k.l(s0, m.inputs[1]); k.l(b.outputs[0], m.inputs[2]); k.l(m.outputs[0], o.inputs[0])
def _antes(*_a):                                                                 # arte.py arma el cielo después de este archivo
    if _antes.falta: _antes.falta = False; _horizonte(*T["horizonte"])
_antes.falta = True
if T.get("horizonte"): bpy.app.handlers.render_init.append(_antes); bpy.app.handlers.object_bake_pre.append(_antes)
if T.get("cabina_suelta"):                                                       # la cabina que viaja se hornea sola y al aire libre (exportar_horno.gd la pone en el mismo lugar)
    for _o in bpy.data.objects:
        if _o.name.startswith("z_piezas_tele"): _o.name = "m_z_tele"; _o.matrix_world = G2B @ Matrix.Translation(Vector(T["cabina_suelta"])) @ B2G
