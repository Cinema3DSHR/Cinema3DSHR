"""EDIFICIO 01 · horneado de UN PISO COMPLETO del edificio (BLACK VEIL). Pedido del dueño (17/12/2026): «un solo edificio
horneado, todas sus caras y sus objetos; después se replica enfrente».
Entrada: el JSON que exporta el juego (tools/edificio01/exportar_piso.gd): casco (paredes, losa, techo, marcos) y detalle
(muebles y objetos), en coordenadas LOCALES de Godot del piso (fachada en z = 0 mirando a +z; interior hacia −z).
Uso:  blender -b -P piso.py -- <piso.json> <zona|todas|foto> <salida_dir> <muestras> [px_por_m]
Se arma el piso ENTERO (para que la luz, los rebotes y las sombras sean los de verdad) y se hornea sólo la zona pedida
(una habitación, el núcleo, el pasillo o la fachada): un trabajo por zona en paralelo.
Salida: e01p<piso>_<zona>.png (atlas con toda la luz de Cycles) + e01p<piso>_<zona>.json (triángulos en coords de Godot + UV).
Luz: tarde de sol que entra por las ventanas + cielo; sin luces artificiales (edificio abandonado)."""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
ENTRADA, ZONA, OUT, MUESTRAS = A[0], A[1], A[2], int(A[3])
PPM = float(A[4]) if len(A) > 4 else 100.0
MAXN = int(os.environ.get("MAX_ATLAS", "4096"))
AQUI = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(AQUI, "..", "torres_render", "texturas")
os.makedirs(OUT, exist_ok=True)
D = json.load(open(ENTRADA))
PISO = int(D["piso"]); PREF = D.get("prefijo", f"e01p{PISO}"); NOCHE = bool(D.get("noche", False)); ALTO = float(D["alto"]); PROF = float(D["prof"]); CORR = float(D["corr"]); ANCHO = float(D["ancho_total"])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def gb(x, y, z):          # Godot → Blender
    return (x, -z, y)
def to_godot(v):
    return (round(v.x, 4), round(v.z, 4), round(-v.y, 4))
def lin(c):               # sRGB → lineal
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

# ------------------------------------------------------------------ materiales
def _img(nt, nombre, suf, vec):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(os.path.join(TEX, f"{nombre}_{suf}.jpg"), check_existing=True)
    n.image.colorspace_settings.name = "sRGB" if suf == "Color" else "Non-Color"; n.projection = "BOX"; n.projection_blend = 0.3
    nt.links.new(vec, n.inputs["Vector"]); return n

def _bw(nt, img, k):      # textura → gris normalizado (≈1 en promedio) para multiplicar el color del juego
    bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(img.outputs["Color"], bw.inputs[0])
    m = nt.nodes.new("ShaderNodeMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = k; nt.links.new(bw.outputs[0], m.inputs[0])
    return m.outputs[0]

def material(nombre, casco):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    at = nt.nodes.new("ShaderNodeVertexColor"); at.layer_name = "col"
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping"); nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    # manchas grandes y suaves (antigüedad): en coordenadas del mundo, no se repiten
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 6.0
    nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].position = 0.40; rp.color_ramp.elements[1].position = 0.72
    rp.color_ramp.elements[0].color = (0.62, 0.57, 0.50, 1); nt.links.new(nz.outputs["Fac"], rp.inputs[0])
    col = at.outputs["Color"]
    if casco:
        mp.inputs["Scale"].default_value = (1 / 2.0,) * 3
        pared = _bw(nt, _img(nt, "revoque", "Color", mp.outputs[0]), 1.6)
        piso = _bw(nt, _img(nt, "Concrete034", "Color", mp.outputs[0]), 1.7)
        sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sp.inputs[0])
        st = nt.nodes.new("ShaderNodeMath"); st.operation = "GREATER_THAN"; st.inputs[1].default_value = 0.5; nt.links.new(sp.outputs["Z"], st.inputs[0])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "FLOAT"; nt.links.new(st.outputs[0], mx.inputs[0])
        nt.links.new(pared, mx.inputs[2]); nt.links.new(piso, mx.inputs[3])
        k = mx.outputs[0]
        tch = nt.nodes.new("ShaderNodeMath"); tch.operation = "LESS_THAN"; tch.inputs[1].default_value = -0.5; nt.links.new(sp.outputs["Z"], tch.inputs[0])
        tk = nt.nodes.new("ShaderNodeMath"); tk.operation = "MULTIPLY_ADD"; tk.inputs[1].default_value = 0.9; tk.inputs[2].default_value = 1.0
        nt.links.new(tch.outputs[0], tk.inputs[0])
        k3 = nt.nodes.new("ShaderNodeMath"); k3.operation = "MULTIPLY"; nt.links.new(k, k3.inputs[0]); nt.links.new(tk.outputs[0], k3.inputs[1]); k = k3.outputs[0]
        nn = _img(nt, "revoque", "NormalGL", mp.outputs[0]); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.6
        nt.links.new(nn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
        b.inputs["Roughness"].default_value = 0.88
        # humedad al pie de las paredes
        fz = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], fz.inputs[0])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 0.6
        mr.inputs["To Min"].default_value = 0.72; mr.inputs["To Max"].default_value = 1.0; nt.links.new(fz.outputs["Z"], mr.inputs["Value"])
        k2 = nt.nodes.new("ShaderNodeMath"); k2.operation = "MULTIPLY"; nt.links.new(k, k2.inputs[0]); nt.links.new(mr.outputs[0], k2.inputs[1]); k = k2.outputs[0]
    else:
        mp.inputs["Scale"].default_value = (1 / 0.6,) * 3
        k = _bw(nt, _img(nt, "Wood049", "Color", mp.outputs[0]), 0.35)
        ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; ad.inputs[1].default_value = 0.78; nt.links.new(k, ad.inputs[0]); k = ad.outputs[0]
        b.inputs["Roughness"].default_value = 0.62
    m1 = nt.nodes.new("ShaderNodeMix"); m1.data_type = "RGBA"; m1.blend_type = "MULTIPLY"; m1.inputs[0].default_value = 1.0
    nt.links.new(col, m1.inputs[6]); nt.links.new(k, m1.inputs[7])
    m2 = nt.nodes.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "MULTIPLY"; m2.inputs[0].default_value = 0.8
    nt.links.new(m1.outputs[2], m2.inputs[6]); nt.links.new(rp.outputs["Color"], m2.inputs[7])
    nt.links.new(m2.outputs[2], b.inputs["Base Color"]); nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return m

def objeto(nombre, datos, mat):
    v = datos["v"]; c = datos["c"]; nt = len(c) // 3
    bm = bmesh.new(); capa = bm.loops.layers.float_color.new("col")
    for t in range(nt):
        vs = [bm.verts.new(gb(v[(t * 3 + k) * 3], v[(t * 3 + k) * 3 + 1], v[(t * 3 + k) * 3 + 2])) for k in range(3)]
        try: f = bm.faces.new(vs[::-1])      # Godot dibuja el frente en sentido horario: se invierte para que la normal mire afuera (el horneado la usa)
        except ValueError: continue
        cc = lin(c[t * 3:t * 3 + 3]) + (1.0,)
        for l in f.loops: l[capa] = cc
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)   # normales hacia afuera en cada pieza cerrada (cajas con base espejada venían al revés)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o); me.materials.append(mat)
    return o

casco = objeto("casco", D["casco"], material("m_casco", True))
detalle = objeto("detalle", D["detalle"], material("m_detalle", False))
# piezas que DAN luz (tubos del pasillo, carteles de salida): emiten con su color; no se hornean (en el juego quedan encendidas)
if D.get("luces") and len(D["luces"]["c"]) > 0:
    ml = bpy.data.materials.new("m_luz"); ml.use_nodes = True; t = ml.node_tree; t.nodes.clear()
    o_ = t.nodes.new("ShaderNodeOutputMaterial"); em = t.nodes.new("ShaderNodeEmission"); vc = t.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "col"
    em.inputs["Strength"].default_value = float(os.environ.get("LUZ", "3")); t.links.new(vc.outputs["Color"], em.inputs["Color"]); t.links.new(em.outputs[0], o_.inputs["Surface"])
    # la pantalla brilla pero no tapa la luz de su lamparita (los rayos de sombra la atraviesan)
    tr = t.nodes.new("ShaderNodeBsdfTransparent"); lp_ = t.nodes.new("ShaderNodeLightPath"); mx_ = t.nodes.new("ShaderNodeMixShader")
    t.links.new(lp_.outputs["Is Shadow Ray"], mx_.inputs[0]); t.links.new(em.outputs[0], mx_.inputs[1]); t.links.new(tr.outputs[0], mx_.inputs[2])
    t.links.new(mx_.outputs[0], o_.inputs["Surface"])
    objeto("luces", D["luces"], ml)
# veladores y lamparitas encendidas (pedido del dueño: «una luz chica para que se vea un poco la habitación»)
for i, l in enumerate(D.get("lamparas", [])):
    pl = bpy.data.lights.new(f"velador{i}", "POINT"); pl.energy = float(os.environ.get("VELADOR", "18")) * float(l[3])
    pl.color = (1.0, 0.7, 0.42); pl.shadow_soft_size = 0.08
    po = bpy.data.objects.new(pl.name, pl); sc.collection.objects.link(po); po.location = gb(l[0], l[1], l[2])

# losa de arriba (el piso de encima) y la de abajo por fuera, para que no entre cielo por donde no hay
def bloque(nombre, c, s):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.active_object; o.scale = s; o.name = nombre
    o.data.materials.append(material("m_" + nombre, True)); bpy.ops.object.transform_apply(scale=True)
    o.data.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
    for d in o.data.color_attributes["col"].data: d.color = (0.25, 0.25, 0.25, 1)
    return o
fondo = PROF + CORR + 0.4
bloque("losa_sup", (ANCHO / 2, fondo / 2 - 0.2, ALTO + 0.15), (ANCHO + 0.6, fondo + 0.6, 0.3))
# entorno: calle y el otro edificio (rebote de luz), fuera del piso
calle_o = bloque("calle", (ANCHO / 2, -60.0, -PISO * ALTO - 0.5), (300, 110, 0.2))
bloque("enfrente", (ANCHO / 2, -100.0, -PISO * ALTO + 4.0), (200, 2, 9.0))   # bajo: rebota luz sin tapar el sol

# ------------------------------------------------------------------ luz: tarde de sol + cielo (igual que la prueba P1)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground"); g = nt.nodes.new("ShaderNodeNewGeometry")
sp = nt.nodes.new("ShaderNodeSeparateXYZ"); mr = nt.nodes.new("ShaderNodeMapRange"); rp = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(g.outputs["Incoming"], sp.inputs[0]); mr.inputs["From Min"].default_value = 0.05; mr.inputs["From Max"].default_value = -0.6
nt.links.new(sp.outputs["Z"], mr.inputs["Value"]); nt.links.new(mr.outputs[0], rp.inputs[0])
rp.color_ramp.elements[0].color = (0.85, 0.72, 0.55, 1); rp.color_ramp.elements[1].color = (0.25, 0.42, 0.75, 1)
bg.inputs["Strength"].default_value = float(os.environ.get("CIELO", "6.5")); nt.links.new(rp.outputs[0], bg.inputs["Color"]); nt.links.new(bg.outputs[0], out.inputs["Surface"])
sol = bpy.data.lights.new("sol", "SUN"); sol.energy = float(os.environ.get("SOL", "3.0")); sol.angle = math.radians(1.0); sol.color = (1.0, 0.86, 0.68)
so = bpy.data.objects.new("sol", sol); sc.collection.objects.link(so)
so.rotation_euler = (Vector((0.0, 0.0, 0.0)) - Vector((-0.45, -1.0, 0.36))).to_track_quat("-Z", "Y").to_euler()

# pasillo trasero: no tiene ventanas al frente; entra luz por las ventanas de los EXTREMOS (cabeceras del edificio).
# Se simula con dos áreas suaves en las puntas (no son lámparas: el edificio está abandonado y sin luz eléctrica).
for xe, sg in ((0.3, 1), (ANCHO - 0.3, -1)):
    al = bpy.data.lights.new("cabecera", "AREA"); al.shape = "RECTANGLE"; al.size = CORR * 0.9; al.size_y = 2.2
    al.energy = float(os.environ.get("CABECERA", "260")); al.color = (0.85, 0.9, 1.0)
    ao = bpy.data.objects.new("cabecera", al); sc.collection.objects.link(ao)
    ao.location = (xe, PROF + CORR * 0.5, 1.4); ao.rotation_euler = (0, math.radians(90 * sg), 0)
# vestíbulo del ascensor: le llega luz por el tubo vidriado del pozo (da a la fachada)
for z in D["zonas"]:
    if z["id"] == "nucleo":
        al = bpy.data.lights.new("tubo", "AREA"); al.shape = "RECTANGLE"; al.size = 2.4; al.size_y = 2.6
        al.energy = float(os.environ.get("TUBO", "90")); al.color = (0.9, 0.93, 1.0)
        ao = bpy.data.objects.new("tubo", al); sc.collection.objects.link(ao)
        ao.location = ((z["x0"] + z["x1"]) / 2, PROF - 1.0, ALTO - 0.4); ao.rotation_euler = (0, 0, 0)
if NOCHE:
    # NOCHE (pedido del dueño, 18/12/2026): oficinas apagadas; entra poca luz: cielo nocturno con el resplandor naranja de la
    # ciudad abajo, la luna de frente y alto, y la calle iluminada que rebota en los techos. El pasillo tiene sus tubos encendidos.
    rp.color_ramp.elements[0].color = (0.25, 0.14, 0.07, 1); rp.color_ramp.elements[1].color = (0.03, 0.05, 0.11, 1)
    mr.inputs["From Min"].default_value = 0.12; mr.inputs["From Max"].default_value = -0.35
    bg.inputs["Strength"].default_value = float(os.environ.get("CIELO", "0.35"))
    sol.energy = float(os.environ.get("LUNA", "1.0")); sol.color = (0.72, 0.8, 1.0); sol.angle = math.radians(0.6)
    so.rotation_euler = (Vector((0.0, 0.0, 0.0)) - Vector((0.3, -1.0, 0.75))).to_track_quat("-Z", "Y").to_euler()
    for ob in list(sc.objects):
        if ob.type == "LIGHT" and ob.name.startswith(("cabecera", "tubo")): bpy.data.objects.remove(ob)
    mc = calle_o.data.materials[0]; tc = mc.node_tree; ec = tc.nodes.new("ShaderNodeEmission")
    ec.inputs["Color"].default_value = (1.0, 0.5, 0.2, 1); ec.inputs["Strength"].default_value = float(os.environ.get("CALLE", "0.15"))
    ad = tc.nodes.new("ShaderNodeAddShader"); outn = [n for n in tc.nodes if n.type == "OUTPUT_MATERIAL"][0]
    bsdf = outn.inputs["Surface"].links[0].from_node
    tc.links.new(bsdf.outputs[0], ad.inputs[0]); tc.links.new(ec.outputs[0], ad.inputs[1]); tc.links.new(ad.outputs[0], outn.inputs["Surface"])
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS
cy.use_adaptive_sampling = False; cy.use_denoising = False; cy.max_bounces = 8; cy.diffuse_bounces = 8; cy.glossy_bounces = 3
cy.sample_clamp_indirect = 8; cy.seed = 1234
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
for lk in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try: sc.view_settings.look = lk; break
    except Exception: pass
sc.view_settings.exposure = float(os.environ.get("EXPOSICION", "4.2" if NOCHE else "1.6"))
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"

if ZONA == "foto":   # render de control local (no es el entregable)
    cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
    pc = [float(x) for x in os.environ.get("FOTO_CAM", "10,-1,1.6,14,8,1.0").split(",")]
    co.location = pc[:3]; co.rotation_euler = (Vector(pc[3:6]) - co.location).to_track_quat("-Z", "Y").to_euler()
    cam.lens = 18; sc.render.resolution_x = 640; sc.render.resolution_y = 360; cy.use_denoising = True
    sc.render.filepath = os.path.join(OUT, "foto.png"); bpy.ops.render.render(write_still=True); print("LISTO foto"); sys.exit(0)

# ------------------------------------------------------------------ zonas: cortar el casco en los límites (la losa y el techo son una caja entera)
ZONAS = list(D["zonas"])
def zona_de(c, n):
    p = c + n * 0.05
    gx, gz = p.x, -p.y
    if gz > 0.02: return "fachada"
    if gz < -PROF - 0.1: return "pasillo"
    for z in ZONAS:
        if z["x0"] - 0.1 <= gx <= z["x1"] + 0.1 and (gx >= z["x0"] or gx <= z["x1"]):
            if z["x0"] <= gx <= z["x1"]: return z["id"]
    best = min(ZONAS, key=lambda z: min(abs(gx - z["x0"]), abs(gx - z["x1"])))
    return best["id"]

bm = bmesh.new(); bm.from_mesh(casco.data)
cortes = sorted(set([z["x0"] for z in ZONAS] + [z["x1"] for z in ZONAS]))
for x in cortes:
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=(x, 0, 0), plane_no=(1, 0, 0))
g = bm.verts[:] + bm.edges[:] + bm.faces[:]
bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, PROF + 0.1, 0), plane_no=(0, 1, 0))
bm.to_mesh(casco.data); bm.free()

TODAS = [z["id"] for z in ZONAS] + ["pasillo", "fachada"]
pedidas = TODAS if ZONA == "todas" else [ZONA]

# PEDAZOS: «s1.2-3» = la habitación s1 partida en 3 franjas a lo ancho (x), la franja 2. Así un piso se reparte en muchos
# trabajos chicos y se usan las 60 máquinas a la vez (pedido del dueño). Sin sufijo = la zona entera.
def _rango(zid):
    for z in ZONAS:
        if z["id"] == zid: return z["x0"], z["x1"]
    return 0.0, ANCHO
def partir(nombre):
    if "." not in nombre: return nombre, 1, 1
    zid, pq = nombre.split("."); k, n = pq.split("-"); return zid, int(k), int(n)
def limites(nombre):
    zid, k, n = partir(nombre); a, b = _rango(zid)
    return a + (b - a) * (k - 1) / n, a + (b - a) * k / n
def en_pedazo(nombre, c, n):
    zid, k, np_ = partir(nombre)
    if zona_de(c, n) != zid: return False
    if np_ == 1: return True
    a, b = limites(nombre); x = (c + n * 0.05).x
    lo, hi = _rango(zid)
    return (a <= x < b) or (k == 1 and x < a) or (k == np_ and x >= b)
cortes2 = set()
for nm in pedidas:
    zid, k, n = partir(nm)
    if n > 1:
        a, b = limites(nm); cortes2.update([a, b])
if cortes2:
    bm = bmesh.new(); bm.from_mesh(casco.data)
    for x in sorted(cortes2):
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(x, 0, 0), plane_no=(1, 0, 0))
    bm.to_mesh(casco.data); bm.free()

EXP_BASE = sc.view_settings.exposure
def hornear(zona):
    # de noche la fachada recibe mucho más cielo que el interior: va con menos exposición para que se lea como noche
    # (y el interior con más, para que se vea poco pero se vea)
    if NOCHE:
        sc.view_settings.exposure = float(os.environ.get("EXPOSICION_FACHADA", "2.0")) if zona.startswith("fachada") else EXP_BASE
    # duplicar las caras de la zona (casco + detalle) en un objeto aparte; el resto de la escena sigue haciendo sombra
    partes = []
    respaldo = {}
    for src in (casco, detalle):
        respaldo[src] = src.data.copy()
        bm = bmesh.new(); bm.from_mesh(src.data); bm.normal_update()
        resto = bm.copy()
        kill = [f for f in bm.faces if not en_pedazo(zona, f.calc_center_median(), f.normal)]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        quedan = [f for f in resto.faces if en_pedazo(zona, f.calc_center_median(), f.normal)]
        bmesh.ops.delete(resto, geom=quedan, context="FACES")
        resto.to_mesh(src.data); resto.free()           # la zona sale del original (no hay caras duplicadas)
        if len(bm.faces) == 0: bm.free(); continue
        me = bpy.data.meshes.new(f"z_{zona}_{src.name}"); bm.to_mesh(me); bm.free()
        me.materials.append(src.data.materials[0])
        o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); partes.append(o)
    if not partes:
        print("aviso: zona vacía", zona); return
    bpy.ops.object.select_all(action="DESELECT")
    for o in partes: o.select_set(True)
    bpy.context.view_layer.objects.active = partes[0]; bpy.ops.object.join(); jo = bpy.context.view_layer.objects.active; me = jo.data
    print("atributos", zona, [a.name for a in me.attributes], len(me.polygons))
    uv = me.uv_layers.new(name="atlas")
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); me.uv_layers.active = uv
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.002, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    uva = me.uv_layers["atlas"].data; Ar = 0.0; Auv = 0.0
    for p in me.polygons:
        Ar += p.area; pts = [uva[li].uv for li in p.loop_indices]; s = 0.0
        for k in range(len(pts)): q0, q1 = pts[k], pts[(k + 1) % len(pts)]; s += q0.x * q1.y - q1.x * q0.y
        Auv += abs(s) * 0.5
    dens = math.sqrt(Auv / max(Ar, 1e-6)); n = int(math.ceil(PPM / max(dens, 1e-6) / 64.0) * 64); n = max(256, min(MAXN, n))
    print(zona, "área m2", round(Ar, 1), "atlas", n, "px/m logrado", round(n * dens, 1))
    im = bpy.data.images.new("atlas_" + zona, n, n, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"
    nodos = []
    for s in jo.material_slots:
        t = s.material.node_tree; nd = t.nodes.new("ShaderNodeTexImage"); nd.image = im; t.nodes.active = nd; nodos.append((t, nd))
    b = sc.render.bake; b.use_pass_direct = True; b.use_pass_indirect = True; b.use_pass_color = True
    b.margin = 6; b.margin_type = "EXTEND"; b.use_clear = True; b.use_selected_to_active = False; b.target = "IMAGE_TEXTURES"
    b.use_cage = False; b.cage_extrusion = 0.0
    bpy.ops.object.select_all(action="DESELECT"); jo.select_set(True); bpy.context.view_layer.objects.active = jo
    bpy.ops.object.bake(type=os.environ.get("TIPO_BAKE", "COMBINED"))
    import numpy as _np; _px = _np.empty(n * n * 4, dtype=_np.float32); im.pixels.foreach_get(_px); print("pixeles", zona, float(_px.reshape(-1, 4)[:, :3].mean()), float(_px.reshape(-1, 4)[:, :3].max()), int((_px.reshape(-1, 4)[:, :3].sum(1) > 0).sum()))
    guias = None
    if os.environ.get("SIN_GUIAS") != "1" and os.environ.get("SIN_DENOISE") != "1":
        # guías del limpiador: color propio (albedo) y orientación (normal) de cada cara, para que no mezcle una
        # placa del techo con la de al lado ni el techo con la pared (eso hacía las manchas)
        m0 = sc.cycles.samples; sc.cycles.samples = 1
        al = bpy.data.images.new("alb_" + zona, n, n, alpha=False, float_buffer=True); al.colorspace_settings.name = "Linear Rec.709"
        no = bpy.data.images.new("nor_" + zona, n, n, alpha=False, float_buffer=True); no.colorspace_settings.name = "Non-Color"
        for t, nd in nodos: nd.image = al
        b.use_pass_direct = False; b.use_pass_indirect = False; b.use_pass_color = True
        bpy.ops.object.bake(type="DIFFUSE")
        for t, nd in nodos: nd.image = no
        b.normal_space = "OBJECT"; b.normal_r = "POS_X"; b.normal_g = "POS_Y"; b.normal_b = "POS_Z"
        bpy.ops.object.bake(type="NORMAL")
        q = _np.empty(n * n * 4, dtype=_np.float32); no.pixels.foreach_get(q); q = q.reshape(-1, 4)
        q[:, :3] = q[:, :3] * 2.0 - 1.0; no.pixels.foreach_set(q.ravel())   # de 0..1 a -1..1, como espera el limpiador
        sc.cycles.samples = m0; b.use_pass_direct = True; b.use_pass_indirect = True
        guias = (al, no)
    for t, nd in nodos: t.nodes.remove(nd)
    ruta = os.path.join(OUT, f"{PREF}_{zona}.png"); guardar(im, ruta, guias)
    data = {"v": [], "uv": [], "n": 0}
    me.calc_loop_triangles()
    for tri in me.loop_triangles:
        for li in tri.loops:
            co = jo.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            data["v"].extend(to_godot(co)); u = uva[li].uv; data["uv"].extend((round(u.x, 5), round(1.0 - u.y, 5)))
        data["n"] += 1
    json.dump({"piso": PISO, "zona": zona, "atlas": n, "px_m": round(n * dens, 1), "area_m2": round(Ar, 1), "muestras": MUESTRAS, "malla": data},
              open(os.path.join(OUT, f"{PREF}_{zona}.json"), "w"), separators=(",", ":"))
    bpy.data.objects.remove(jo)
    for src, m0 in respaldo.items():                   # devolver la zona al original para la siguiente
        old = src.data; src.data = m0; bpy.data.meshes.remove(old)
    print("LISTO", zona, ruta)

def guardar(im, ruta, guias=None):
    """Denoise (OpenImageDenoise del compositor) + misma gestión de color del render."""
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
