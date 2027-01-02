"""DUELO DE FRANCOTIRADORES · horneado del PUESTO DEFENSIVO (BLACK VEIL). Pedido del dueño (18/12/2026): texturas reales en
todo lo que se ve adelante (piedras, tierra, pasto), la misma densidad de píxeles en todo, sol de frente que da sombra de
verdad para esconderse, 8 rebotes, «una sola posición que se replica a 2» (el puesto de enfrente usa las mismas texturas).
Entrada: el JSON que exporta el juego (tools/duelo/exportar_puesto.gd en Operación Nexus): triángulos por material en
coordenadas LOCALES de Godot (frente en z = 0 mirando a +z; el puesto hacia −z; suelo y = 0) + el rectángulo del suelo.
Uso:  blender -b -P puesto.py -- <puesto.json> <tesela|todas|foto> <salida_dir> <muestras> [px_por_m] [carpeta_texturas]
Teselas: «t<i>_<j>» = la columna i (0..NX−1, en x) y la fila j (0..NZ−1, en z) de la grilla del suelo: un trabajo por tesela
(60 = las 60 máquinas). Se arma el puesto ENTERO (luz, rebotes y sombras verdaderos) y se hornean sólo las caras de la tesela.
Salida: duelo_t<i>_<j>.png (atlas con la luz de Cycles) + .json (triángulos en coords de Godot + UV)."""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
ENTRADA, TESELA, OUT, MUESTRAS = A[0], A[1], A[2], int(A[3])
PPM = float(A[4]) if len(A) > 4 else 70.0
TEX = A[5] if len(A) > 5 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex")
NX, NZ = int(os.environ.get("NX", "10")), int(os.environ.get("NZ", "6"))
MAXN = int(os.environ.get("MAX_ATLAS", "4096"))
os.makedirs(OUT, exist_ok=True)
D = json.load(open(ENTRADA)); TI = json.load(open(os.path.join(TEX, "texturas.json")))
SX0, SZ0, SX1, SZ1 = D["suelo"]; LX0, LZ0, LX1, LZ1 = D["limite"]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def gb(x, y, z):          # Godot → Blender
    return (x, -z, y)
def to_godot(v):
    return (round(v.x, 4), round(v.z, 4), round(-v.y, 4))
def lin(c):               # sRGB → lineal
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

# ------------------------------------------------------------------ materiales con texturas reales a escala verdadera
def _tex(nt, papel, vec_pos, suf="diff"):
    t = TI[papel]; n = nt.nodes.new("ShaderNodeTexImage")
    ext = "jpg" if suf == "diff" else "png"
    n.image = bpy.data.images.load(os.path.join(TEX, f"{t['id']}_{suf}.{ext}"), check_existing=True)
    n.image.colorspace_settings.name = "sRGB" if suf == "diff" else "Non-Color"
    n.projection = "BOX"; n.projection_blend = 0.35
    mp = nt.nodes.new("ShaderNodeMapping"); s = 1000.0 / t["mm"][0]
    mp.inputs["Scale"].default_value = (s, s, s); nt.links.new(vec_pos, mp.inputs["Vector"]); nt.links.new(mp.outputs[0], n.inputs["Vector"])
    return n

def material(nombre, papel, modo, ref=(0.5, 0.5, 0.5), rug=0.85, bump=0.35, papel2=None):
    """modo «propio»: el color de la foto (la variación de color del juego la matiza);
    «tinte»: el gris de la foto × el color del juego (tambores rojos/azules, lonas, red de camuflaje)."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); at = nt.nodes.new("ShaderNodeVertexColor"); at.layer_name = "col"
    pos = geo.outputs["Position"]
    d = _tex(nt, papel, pos); dp = _tex(nt, papel, pos, "disp")
    col = d.outputs["Color"]
    if papel2:                 # suelo: tierra adentro del puesto, pasto afuera (máscara en el color del vértice: G = pasto)
        d2 = _tex(nt, papel2, pos); dp2 = _tex(nt, papel2, pos, "disp")
        sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(at.outputs["Color"], sp.inputs[0])
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.9; nz.inputs["Detail"].default_value = 8.0
        nt.links.new(pos, nz.inputs["Vector"])
        ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 1.0; ad.inputs[2].default_value = -0.5
        nt.links.new(nz.outputs["Fac"], ad.inputs[0]); ad2 = nt.nodes.new("ShaderNodeMath"); ad2.operation = "ADD"; ad2.use_clamp = True
        nt.links.new(sp.outputs["Green"], ad2.inputs[0]); nt.links.new(ad.outputs[0], ad2.inputs[1])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(ad2.outputs[0], mx.inputs[0])
        nt.links.new(col, mx.inputs[6]); nt.links.new(d2.outputs["Color"], mx.inputs[7]); col = mx.outputs[2]
        mh = nt.nodes.new("ShaderNodeMix"); mh.data_type = "FLOAT"; nt.links.new(ad2.outputs[0], mh.inputs[0])
        nt.links.new(dp.outputs["Color"], mh.inputs[2]); nt.links.new(dp2.outputs["Color"], mh.inputs[3]); alt = mh.outputs[0]
    else:
        alt = dp.outputs["Color"]
        if modo == "tinte":
            bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(col, bw.inputs[0])
            k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 1.0 / 0.42; nt.links.new(bw.outputs[0], k.inputs[0])
            mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"; mm.inputs[0].default_value = 1.0
            nt.links.new(at.outputs["Color"], mm.inputs[6]); nt.links.new(k.outputs[0], mm.inputs[7]); col = mm.outputs[2]
        else:
            # variación del juego (pieza más clara / más oscura) relativa al color base del material
            dv = nt.nodes.new("ShaderNodeMix"); dv.data_type = "RGBA"; dv.blend_type = "DIVIDE"; dv.inputs[0].default_value = 1.0
            nt.links.new(at.outputs["Color"], dv.inputs[6]); dv.inputs[7].default_value = lin(ref) + (1.0,)
            mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"; mm.inputs[0].default_value = 0.6
            nt.links.new(col, mm.inputs[6]); nt.links.new(dv.outputs[2], mm.inputs[7]); col = mm.outputs[2]
    nt.links.new(col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rug
    bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = bump; bu.inputs["Distance"].default_value = 0.02
    nt.links.new(alt, bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return m

C = {"sacos": (0.60, 0.53, 0.38), "madera": (0.52, 0.40, 0.27), "hormigon": (0.70, 0.68, 0.63), "roca": (0.50, 0.48, 0.44),
     "tierra": (0.44, 0.35, 0.25)}
MATS = {
    "sacos": material("m_sacos", "sacos", "propio", C["sacos"], 0.95, 0.45),
    "hesco": material("m_hesco", "hesco", "tinte", rug=0.95, bump=0.3),
    "lona": material("m_lona", "lona", "tinte", rug=0.9, bump=0.15),
    "madera": material("m_madera", "madera", "propio", C["madera"], 0.8, 0.4),
    "metal": material("m_metal", "metal", "tinte", rug=0.6, bump=0.25),
    "chapa": material("m_chapa", "chapa", "tinte", rug=0.55, bump=0.6),
    "hormigon": material("m_hormigon", "hormigon", "propio", C["hormigon"], 0.9, 0.3),
    "interior": material("m_interior", "hormigon", "propio", C["hormigon"], 0.9, 0.3),
    "roca": material("m_roca", "roca", "tinte", rug=0.85, bump=0.6),
    "tierra": material("m_tierra", "tierra", "propio", C["tierra"], 0.95, 0.5),
    "red": material("m_red", "red", "tinte", rug=0.9, bump=0.2),
    "suelo": material("m_suelo", "suelo", "propio", papel2="pasto", rug=0.95, bump=0.5),
}
def m_plano(nombre, c):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    vc = m.node_tree.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "col"; m.node_tree.links.new(vc.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9; return m
MATS["papel"] = m_plano("m_papel", None)

def objeto(nombre, datos, mat):
    v = datos["v"]; c = datos["c"]; nt = len(c) // 3
    bm = bmesh.new(); capa = bm.loops.layers.float_color.new("col")
    for t in range(nt):
        vs = [bm.verts.new(gb(v[(t * 3 + k) * 3], v[(t * 3 + k) * 3 + 1], v[(t * 3 + k) * 3 + 2])) for k in range(3)]
        try: f = bm.faces.new(vs[::-1])      # Godot dibuja el frente en sentido horario: se invierte para que la normal mire afuera
        except ValueError: continue
        cc = lin(c[t * 3:t * 3 + 3]) + (1.0,)
        for l in f.loops: l[capa] = cc
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)   # normales hacia afuera en cada pieza cerrada (el horneado las usa)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o); me.materials.append(mat)
    return o

OBJS = [objeto(k, D["mats"][k], MATS.get(k, MATS["papel"])) for k in D["mats"]]

# suelo: grilla de 1 m alineada con las teselas (los bordes de tesela son bordes de cara); G del color = pasto (afuera de la zona
# permitida, con un borde irregular de 1,5 m); adentro tierra pisada
def suelo():
    bm = bmesh.new(); capa = bm.loops.layers.float_color.new("col")
    sx, sz = (SX1 - SX0) / NX, (SZ1 - SZ0) / NZ
    xs = sorted(set([SX0 + sx * i + sx * k / 5.0 for i in range(NX) for k in range(6)]))
    zs = sorted(set([SZ0 + sz * j + sz * k / 5.0 for j in range(NZ) for k in range(6)]))
    vv = {}
    for i, x in enumerate(xs):
        for j, z in enumerate(zs):
            vv[i, j] = bm.verts.new(gb(x, 0.0, z))
    def pasto(x, z):
        dx = max(LX0 - x, x - LX1, 0.0); dz = max(LZ0 - z, z - LZ1, 0.0)
        return min(1.0, math.hypot(dx, dz) / 1.5)
    for i in range(len(xs) - 1):
        for j in range(len(zs) - 1):
            f = bm.faces.new([vv[i, j], vv[i + 1, j], vv[i + 1, j + 1], vv[i, j + 1]])
            for l, (a, b_) in zip(f.loops, [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]):
                p = pasto(xs[a], zs[b_]); l[capa] = (0.5, p, 0.0, 1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        if f.normal.z < 0: f.normal_flip()
    me = bpy.data.meshes.new("suelo"); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("suelo", me); sc.collection.objects.link(o); me.materials.append(MATS["suelo"])
    return o
OBJS.append(suelo())

# entorno (no se hornea): campo alrededor para el rebote de luz y árboles que dan sombra moteada (la copa deja pasar luz)
def entorno():
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.03)); o = bpy.context.active_object; o.name = "campo"
    m = bpy.data.materials.new("m_campo"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = lin((0.40, 0.38, 0.24)) + (1,)
    o.data.materials.append(m)
    mt = bpy.data.materials.new("m_tronco"); mt.use_nodes = True; mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = lin((0.45, 0.42, 0.36)) + (1,)
    mc = bpy.data.materials.new("m_copa"); mc.use_nodes = True; nt = mc.node_tree; bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = lin((0.25, 0.33, 0.14)) + (1,)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.5; nz.inputs["Detail"].default_value = 4.0
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.45; rp.color_ramp.elements[1].position = 0.55
    nt.links.new(nz.outputs["Fac"], rp.inputs[0]); nt.links.new(rp.outputs["Color"], bsdf.inputs["Alpha"])
    for t in D.get("arboles", []):
        x, z, h = float(t[0]), float(t[1]), float(t[2])
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.14, depth=h * 0.7, location=gb(x, h * 0.35, z)); tr = bpy.context.active_object; tr.data.materials.append(mt)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=h * 0.28, location=gb(x, h * 0.72, z)); cp = bpy.context.active_object
        cp.scale = (1.0, 1.0, 1.25); cp.data.materials.append(mc)
entorno()

# ------------------------------------------------------------------ luz: sol de FRENTE (desde el lado del enemigo, +z de Godot)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground"); g = nt.nodes.new("ShaderNodeNewGeometry")
sp = nt.nodes.new("ShaderNodeSeparateXYZ"); mr = nt.nodes.new("ShaderNodeMapRange"); rp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(g.outputs["Incoming"], sp.inputs[0]); mr.inputs["From Min"].default_value = 0.05; mr.inputs["From Max"].default_value = -0.6
nt.links.new(sp.outputs["Z"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], rp.inputs[0])
rp.color_ramp.elements[0].color = (0.80, 0.74, 0.62, 1); rp.color_ramp.elements[1].color = (0.28, 0.46, 0.82, 1)
bg.inputs["Strength"].default_value = float(os.environ.get("CIELO", "1.0")); nt.links.new(rp.outputs[0], bg.inputs["Color"]); nt.links.new(bg.outputs[0], out.inputs["Surface"])
sol = bpy.data.lights.new("sol", "SUN"); sol.energy = float(os.environ.get("SOL", "4.0")); sol.angle = math.radians(0.8); sol.color = (1.0, 0.9, 0.76)
so = bpy.data.objects.new("sol", sol); sc.collection.objects.link(so)
HACIA_SOL = Vector([float(x) for x in os.environ.get("HACIA_SOL", "0.45,-0.85,0.62").split(",")])   # Blender: −y = frente del puesto
so.rotation_euler = (-HACIA_SOL).to_track_quat("-Z", "Y").to_euler()

sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS
cy.use_adaptive_sampling = False; cy.use_denoising = False
cy.max_bounces = 8; cy.diffuse_bounces = 8; cy.glossy_bounces = 3; cy.transparent_max_bounces = 8
cy.sample_clamp_indirect = 8; cy.seed = 1234
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
for lk in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try: sc.view_settings.look = lk; break
    except Exception: pass
sc.view_settings.exposure = float(os.environ.get("EXPOSICION", "0.0"))
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"

if TESELA == "foto":   # control local (no es el entregable)
    cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
    pc = [float(x) for x in os.environ.get("FOTO_CAM", "6,18,4.5,0,6,0.8").split(",")]   # Godot: ojo (x,y,z) → mira (x,y,z)
    co.location = gb(pc[0], pc[1], pc[2]); co.rotation_euler = (Vector(gb(pc[3], pc[4], pc[5])) - co.location).to_track_quat("-Z", "Y").to_euler()
    co.location = gb(pc[0], pc[1], pc[2])
    cam.lens = float(os.environ.get("LENTE", "18")); sc.render.resolution_x = 960; sc.render.resolution_y = 540; cy.use_denoising = True
    sc.render.filepath = os.path.join(OUT, os.environ.get("FOTO", "foto") + ".png"); bpy.ops.render.render(write_still=True); print("LISTO foto"); sys.exit(0)

# ------------------------------------------------------------------ teselas
SX, SZ = (SX1 - SX0) / NX, (SZ1 - SZ0) / NZ
def tesela_de(c):               # c: centro de la cara en Blender → (i, j) de Godot (lo de afuera del suelo va a la tesela del borde)
    gx, gz = c.x, -c.y
    i = min(NX - 1, max(0, int(math.floor((gx - SX0) / SX)))); j = min(NZ - 1, max(0, int(math.floor((gz - SZ0) / SZ))))
    return i, j
pedidas = [f"t{i}_{j}" for i in range(NX) for j in range(NZ)] if TESELA == "todas" else [TESELA]

# ------------------------------------------------------------------ densidad por cara (pedido del dueño 18/12/2026)
D_FRENTE = PPM                                  ## caras que miran al enemigo (lo que se ve con la mira): 70
D_MEDIA = float(os.environ.get("D_MEDIA", "45"))  ## piso, arriba de los sacos, costados, caras de atrás dentro del puesto
D_BAJA = float(os.environ.get("D_BAJA", "25"))    ## techos, red, toldos, lo de abajo, la parte de atrás del puesto, el interior oscuro
def densidad(mat, c, nb):
    nx, ny, nz = nb.x, nb.z, -nb.y              # normal en ejes de Godot (z = hacia el enemigo)
    gz = -c.y; gy = c.z
    if mat in ("m_interior",): return D_BAJA
    if ny < -0.5: return D_BAJA                 # caras de abajo (bajo techos, tablas, red)
    if mat in ("m_red", "m_chapa", "m_lona") and ny > 0.35: return D_BAJA   # techos, red y carpa vistos de arriba
    if nz < -0.4 and gz < -12.0: return D_BAJA  # la parte de atrás del puesto (HESCO, fondo): nadie la mira
    if gy > 2.6 and ny > 0.5: return D_BAJA     # techo de la torre / lo alto
    if nz > 0.4: return D_FRENTE                # de frente al enemigo
    return D_MEDIA

def escalar_islas(me, k_cara):
    """Achica cada isla de UV según la densidad de sus caras (todas las caras de una isla tienen la misma: se separaron antes)."""
    uva = me.uv_layers["atlas"].data
    padre = list(range(len(me.polygons)))
    def raiz(i):
        while padre[i] != i: padre[i] = padre[padre[i]]; i = padre[i]
        return i
    arista = {}
    for p in me.polygons:
        for li in p.loop_indices:
            l = me.loops[li]; e = l.edge_index
            arista.setdefault(e, []).append((p.index, l.vertex_index, tuple(round(x, 6) for x in uva[li].uv)))
    for e, lst in arista.items():
        if len(lst) != 2: continue
        (pa, va, ua), (pb, vb, ub) = lst
        # dos caras comparten la isla si el vértice de arranque de cada lado tiene la misma UV en las dos
        uv_a = {}; uv_b = {}
        for p_, d_ in ((pa, uv_a), (pb, uv_b)):
            for li in me.polygons[p_].loop_indices:
                d_[me.loops[li].vertex_index] = tuple(round(x, 6) for x in uva[li].uv)
        ed = me.edges[e].vertices
        if all(uv_a.get(v) == uv_b.get(v) for v in ed):
            ra, rb = raiz(pa), raiz(pb)
            if ra != rb: padre[ra] = rb
    islas = {}
    for p in me.polygons: islas.setdefault(raiz(p.index), []).append(p.index)
    print("islas", len(islas), "caras", len(me.polygons))
    for r, caras in islas.items():
        k = k_cara[caras[0]]
        if abs(k - 1.0) < 1e-3: continue
        lis = [li for c_ in caras for li in me.polygons[c_].loop_indices]
        cx = sum(uva[li].uv.x for li in lis) / len(lis); cy = sum(uva[li].uv.y for li in lis) / len(lis)
        for li in lis:
            u = uva[li].uv; uva[li].uv = (cx + (u.x - cx) * k, cy + (u.y - cy) * k)

def hornear(tes):
    ti, tj = [int(x) for x in tes[1:].split("_")]
    partes = []; respaldo = {}
    for src in OBJS:
        respaldo[src] = src.data.copy()
        bm = bmesh.new(); bm.from_mesh(src.data); resto = bm.copy()
        kill = [f for f in bm.faces if tesela_de(f.calc_center_median()) != (ti, tj)]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        quedan = [f for f in resto.faces if tesela_de(f.calc_center_median()) == (ti, tj)]
        bmesh.ops.delete(resto, geom=quedan, context="FACES")
        resto.to_mesh(src.data); resto.free()
        if len(bm.faces) == 0: bm.free(); continue
        me = bpy.data.meshes.new(f"z_{tes}_{src.name}"); bm.to_mesh(me); bm.free()
        me.materials.append(src.data.materials[0])
        o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); partes.append(o)
    if not partes:
        print("aviso: tesela vacía", tes); return
    bpy.ops.object.select_all(action="DESELECT")
    for o in partes: o.select_set(True)
    bpy.context.view_layer.objects.active = partes[0]; bpy.ops.object.join(); jo = bpy.context.view_layer.objects.active; me = jo.data
    # caras largas (tablas de 24 m, el borde de la tarima) se cortan cada CORTE m: si no, una sola isla ocupa todo el alto del atlas
    # y el resto queda vacío (el atlas salía 2–4 veces más grande de lo necesario)
    # Sólo las caras GRANDES (más de CORTE_MIN m de lado), cada 8 m: cortar todo cada 2,5 m sumaba 60 % de triángulos (corrida
    # 50412088708: 73 mil contra 45 mil); así suma ~17 % y el atlas queda igual de chico (prueba t5_3: 1728 → 960 px).
    CORTE = float(os.environ.get("CORTE", "8.0")); CORTE_MIN = float(os.environ.get("CORTE_MIN", "10.0"))
    bm = bmesh.new(); bm.from_mesh(me)
    def grandes():
        out = []
        for f in bm.faces:
            vs = [v.co for v in f.verts]
            if max(max(c[k] for c in vs) - min(c[k] for c in vs) for k in range(3)) > CORTE_MIN: out.append(f)
        return out
    mn = [min(v.co[k] for v in bm.verts) for k in range(3)]; mx = [max(v.co[k] for v in bm.verts) for k in range(3)]
    for k in range(3):
        nrm = [0.0, 0.0, 0.0]; nrm[k] = 1.0
        x = math.floor(mn[k] / CORTE) * CORTE + CORTE
        while x < mx[k]:
            fs = grandes()
            if not fs: break
            g = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
            r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=(x if k == 0 else 0, x if k == 1 else 0, x if k == 2 else 0), plane_no=nrm)
            cortes = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and len(e.link_faces) == 2]
            if cortes: bmesh.ops.split_edges(bm, edges=cortes)     # costura: cada pedazo es su propia isla de UV
            x += CORTE
    bm.to_mesh(me); bm.free()
    uv = me.uv_layers.new(name="atlas"); me.uv_layers.active = uv
    nombres = [s_.material.name for s_ in jo.material_slots]
    # densidad por cara (px/m): lo que se ve de frente a PPM; techos, red, cara de atrás, interior y abajo a la mínima
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    clase = {}
    for f in bm.faces:
        clase[f.index] = densidad(nombres[f.material_index], f.calc_center_median(), f.normal)
    bordes = [e for e in bm.edges if len(e.link_faces) == 2 and clase[e.link_faces[0].index] != clase[e.link_faces[1].index]]
    if bordes:
        bmesh.ops.split_edges(bm, edges=bordes)
    bm.to_mesh(me); bm.free()
    dcara = []
    bm = bmesh.new(); bm.from_mesh(me)
    for f in bm.faces:
        dcara.append(densidad(nombres[f.material_index], f.calc_center_median(), f.normal))
    bm.free()
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    escalar_islas(me, [d_ / PPM for d_ in dcara])
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
    try:
        bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=0.003)
    except TypeError:
        bpy.ops.uv.pack_islands(rotate=True, margin=0.003)
    bpy.ops.object.mode_set(mode="OBJECT")
    uva = me.uv_layers["atlas"].data; Ar = 0.0; Auv = 0.0; Arp = 0.0; por = {}; _uvc = {}
    for p in me.polygons:
        pts = [uva[li].uv for li in p.loop_indices]; s = 0.0
        for k in range(len(pts)): q0, q1 = pts[k], pts[(k + 1) % len(pts)]; s += q0.x * q1.y - q1.x * q0.y
        Auv += abs(s) * 0.5; Ar += p.area; d_ = dcara[p.index]; Arp += p.area * (d_ / PPM) ** 2
        por[d_] = por.get(d_, 0.0) + p.area
        _uvc[d_] = _uvc.get(d_, 0.0) + abs(s) * 0.5
    print("uv/m por clase", {k: round(math.sqrt(_uvc[k] / max(por[k], 1e-9)), 5) for k in por})
    if os.environ.get("DEBUG_UV"):
        xs=[uva[i].uv.x for i in range(len(uva))]; ys=[uva[i].uv.y for i in range(len(uva))]
        print("uv bbox", min(xs), max(xs), min(ys), max(ys))
        big = sorted(me.polygons, key=lambda p_: -p_.area)[:5]
        for p_ in big: print("cara grande", round(p_.area,2), nombres[p_.material_index], dcara[p_.index], [tuple(round(c,1) for c in me.vertices[v].co) for v in p_.vertices][:4])
    dens = math.sqrt(Auv / max(Arp, 1e-6)); n = int(math.ceil(PPM / max(dens, 1e-6) / 64.0) * 64); n = max(256, min(MAXN, n))
    print(tes, "área m2", round(Ar, 1), "por densidad", {k: round(v, 1) for k, v in sorted(por.items())}, "atlas", n, "px/m logrado (frente)", round(n * dens, 1))
    im = bpy.data.images.new("atlas_" + tes, n, n, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"
    nodos = []
    for s in jo.material_slots:
        t = s.material.node_tree; nd = t.nodes.new("ShaderNodeTexImage"); nd.image = im; t.nodes.active = nd; nodos.append((t, nd))
    b = sc.render.bake; b.use_pass_direct = True; b.use_pass_indirect = True; b.use_pass_color = True
    b.margin = 8; b.margin_type = "EXTEND"; b.use_clear = True; b.use_selected_to_active = False; b.target = "IMAGE_TEXTURES"
    bpy.ops.object.select_all(action="DESELECT"); jo.select_set(True); bpy.context.view_layer.objects.active = jo
    bpy.ops.object.bake(type="COMBINED")
    guias = None
    if os.environ.get("SIN_DENOISE") != "1":
        import numpy as _np
        m0 = sc.cycles.samples; sc.cycles.samples = 1
        al = bpy.data.images.new("alb_" + tes, n, n, alpha=False, float_buffer=True); al.colorspace_settings.name = "Linear Rec.709"
        no = bpy.data.images.new("nor_" + tes, n, n, alpha=False, float_buffer=True); no.colorspace_settings.name = "Non-Color"
        for t, nd in nodos: nd.image = al
        b.use_pass_direct = False; b.use_pass_indirect = False; b.use_pass_color = True
        bpy.ops.object.bake(type="DIFFUSE")
        for t, nd in nodos: nd.image = no
        b.normal_space = "OBJECT"; b.normal_r = "POS_X"; b.normal_g = "POS_Y"; b.normal_b = "POS_Z"
        bpy.ops.object.bake(type="NORMAL")
        q = _np.empty(n * n * 4, dtype=_np.float32); no.pixels.foreach_get(q); q = q.reshape(-1, 4)
        q[:, :3] = q[:, :3] * 2.0 - 1.0; no.pixels.foreach_set(q.ravel())
        sc.cycles.samples = m0; b.use_pass_direct = True; b.use_pass_indirect = True
        guias = (al, no)
    for t, nd in nodos: t.nodes.remove(nd)
    ruta = os.path.join(OUT, f"duelo_{tes}.png"); guardar(im, ruta, guias)
    data = {"v": [], "uv": [], "n": 0}
    me.calc_loop_triangles()
    for tri in me.loop_triangles:
        for li in tri.loops:                  # mismo orden que piso.py (el juego dibuja las dos caras)
            co = jo.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            data["v"].extend(to_godot(co)); u = uva[li].uv; data["uv"].extend((round(u.x, 5), round(1.0 - u.y, 5)))
        data["n"] += 1
    json.dump({"tesela": tes, "atlas": n, "px_m": round(n * dens, 1), "densidades": [D_FRENTE, D_MEDIA, D_BAJA], "area_m2": round(Ar, 1), "muestras": MUESTRAS, "semilla": D["semilla"], "malla": data},
              open(os.path.join(OUT, f"duelo_{tes}.json"), "w"), separators=(",", ":"))
    bpy.data.objects.remove(jo)
    for src, m0 in respaldo.items():
        old = src.data; src.data = m0; bpy.data.meshes.remove(old)
    print("LISTO", tes, ruta)

def guardar(im, ruta, guias=None):
    """Denoise (OpenImageDenoise del compositor con guías de albedo y normal) + la misma gestión de color del render."""
    if os.environ.get("SIN_DENOISE") == "1":
        im.save_render(ruta, scene=sc); return
    try:
        n = im.size[0]
        ds = bpy.data.scenes.new("den"); ds.render.engine = "CYCLES"; ds.render.resolution_x = ds.render.resolution_y = n; ds.render.resolution_percentage = 100
        cam = bpy.data.objects.new("dcam", bpy.data.cameras.new("dcam")); ds.collection.objects.link(cam); ds.camera = cam
        ds.view_settings.view_transform = sc.view_settings.view_transform
        try: ds.view_settings.look = sc.view_settings.look
        except Exception: pass
        ds.view_settings.exposure = sc.view_settings.exposure
        ds.render.image_settings.file_format = "PNG"; ds.render.image_settings.color_depth = "8"; ds.render.filepath = ruta
        ds.use_nodes = True; t = ds.node_tree
        for nd in list(t.nodes): t.nodes.remove(nd)
        ni = t.nodes.new("CompositorNodeImage"); ni.image = im; dn = t.nodes.new("CompositorNodeDenoise")
        co = t.nodes.new("CompositorNodeComposite"); t.links.new(ni.outputs["Image"], dn.inputs["Image"]); t.links.new(dn.outputs["Image"], co.inputs["Image"])
        if guias:
            ga = t.nodes.new("CompositorNodeImage"); ga.image = guias[0]; gn = t.nodes.new("CompositorNodeImage"); gn.image = guias[1]
            t.links.new(ga.outputs["Image"], dn.inputs["Albedo"]); t.links.new(gn.outputs["Image"], dn.inputs["Normal"])
            try: dn.prefilter = "ACCURATE"
            except Exception: pass
        ds.cycles.samples = 1
        bpy.ops.render.render(write_still=True, scene="den"); bpy.data.scenes.remove(ds)
    except Exception as e:
        print("aviso: sin denoise del compositor:", e); im.save_render(ruta, scene=sc)

for z in pedidas:
    hornear(z)
