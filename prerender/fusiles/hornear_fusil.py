"""Horneado de un fusil de BLACK VEIL (Operación Nexus): versión ALTA (muchos polígonos) → versión JUEGO (pocos polígonos).

Pedido del dueño (21/12/2026): «fusiles de pocos polígonos pero que se vean muy bien sus texturas; hornear con muchos
polígonos y después bajarlos». Las dos versiones salen del MISMO código (tools/rifle_builder de Nexus, lib.MODO) y traen los
mismos nombres de objeto («<pieza>__<n>»): cada objeto JUEGO se hornea desde su pareja ALTA (selected → active).

Salida, en un atlas por fusil (las UV de la versión JUEGO; todas sus piezas comparten las texturas):
  <id>_normal.png  normales en espacio tangente (OpenGL, +Y): biseles reales, tornillos, dientes del riel, ranuras, grano
                   del polímero, cepillado del acero.
  <id>_mask.png    R = DESGASTE en aristas salientes (cortado con ruido), G = OCLUSIÓN (huecos, rincones),
                   B = PINTURA blanca (marcas del riel, del seguro, de las torretas).
El color NO se hornea: el juego lo arma con la ZONA de cada superficie (su material: anodizado, acero, polímero, goma…)
y la skin elegida (docs/SKINS_FUSILES.md de Nexus) usando esta máscara. Por eso una skin nueva no necesita re-hornear.

Uso: blender -b -P hornear_fusil.py -- <id>_alta.glb <id>_juego.glb <salida/> <res px> <muestras> [--mosaico G k | --ensamblar <dir> G]
"""
import bpy, sys, os, math, json
import numpy as np

A = sys.argv[sys.argv.index("--") + 1:]
ALTA, JUEGO, OUT, RES, MUESTRAS = A[0], A[1], A[2], int(A[3]), int(A[4])
MOSAICO = (int(A[A.index("--mosaico") + 1]), int(A[A.index("--mosaico") + 2])) if "--mosaico" in A else None
ENSAMBLAR = (A[A.index("--ensamblar") + 1], int(A[A.index("--ensamblar") + 2])) if "--ensamblar" in A else None
os.makedirs(OUT, exist_ok=True)
RID = os.path.basename(JUEGO).rsplit("_juego", 1)[0]
PASADAS = ("normal", "mask")

# ------------------------------------------------------------------------------------------------ zonas (por material)
ZONA = {"anodizado_negro": "anod", "acero_nitrurado": "acero", "acero_pulido": "pulido", "polimero": "poli", "goma": "goma",
        "cerakote_fde": "cerakote", "laton": "laton", "cobre": "cobre", "acero_tornillo": "tornillo", "lente": "lente", "lente_nocturna": "lente",
        "lente_termica": "lente", "acento_rojo": "acento", "marcas_blancas": "marca", "madera": "madera", "culata": "culata"}

def zona(m):
    n = (m.name if m else "").split(".")[0]
    return ZONA.get(n, "anod")

# rango de la máscara de desgaste (más bajo = más gastado), relieve fino (fuerza, escala en 1/m, tipo)
PAR = {
    "anod":     dict(mk=(0.20, 0.32), bump=0.10, esc=1800.0, tipo="grano"),
    "cerakote": dict(mk=(0.17, 0.30), bump=0.16, esc=2200.0, tipo="grano"),
    "acero":    dict(mk=(0.18, 0.30), bump=0.10, esc=1400.0, tipo="cepillado"),
    "pulido":   dict(mk=(0.30, 0.45), bump=0.06, esc=1400.0, tipo="cepillado"),
    "poli":     dict(mk=(0.16, 0.30), bump=0.35, esc=900.0, tipo="punteado"),
    "culata":   dict(mk=(0.16, 0.30), bump=0.28, esc=1100.0, tipo="punteado"),
    "goma":     dict(mk=(2.0, 3.0), bump=0.30, esc=700.0, tipo="punteado"),
    "madera":   dict(mk=(0.15, 0.32), bump=0.20, esc=600.0, tipo="veta"),
    "tornillo": dict(mk=(0.55, 0.85), bump=0.03, esc=1400.0, tipo="grano"),
    "laton":    dict(mk=(2.0, 3.0), bump=0.02, esc=1400.0, tipo="grano"),
    "cobre":    dict(mk=(2.0, 3.0), bump=0.02, esc=1400.0, tipo="grano"),
    "lente":    dict(mk=(2.0, 3.0), bump=0.0, esc=1000.0, tipo="grano"),
    "acento":   dict(mk=(0.20, 0.32), bump=0.08, esc=1800.0, tipo="grano"),
    "marca":    dict(mk=(2.0, 3.0), bump=0.0, esc=1000.0, tipo="grano"),
}

def nodo(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        if k.startswith("in_"):
            n.inputs[k[3:].replace("_", " ")].default_value = v
        else:
            setattr(n, k, v)
    return n

def mat_alta(z):
    """Material de la versión ALTA: salida «emit» = máscara (R desgaste, G oclusión, B pintura) y salida «bsdf» con el
    relieve fino (para hornear la normal). Se conmuta el enlace a la salida según la pasada."""
    P = PAR[z]
    m = bpy.data.materials.new("alta_" + z)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links.new
    out = nodo(nt, "ShaderNodeOutputMaterial", name="salida")
    tc = nodo(nt, "ShaderNodeTexCoord")
    geo = nodo(nt, "ShaderNodeNewGeometry")
    # aristas salientes: diferencia entre la normal redondeada (radio 2,5 mm) y la real, sin los rincones (oclusión baja)
    bev = nodo(nt, "ShaderNodeBevel", samples=8, in_Radius=0.0025)
    dif = nodo(nt, "ShaderNodeVectorMath", operation="DISTANCE")
    L(bev.outputs[0], dif.inputs[0]); L(geo.outputs["Normal"], dif.inputs[1])
    ao = nodo(nt, "ShaderNodeAmbientOcclusion", samples=12, only_local=True, in_Distance=0.02)
    rmp = nodo(nt, "ShaderNodeMapRange", in_From_Min=0.72, in_From_Max=0.95)
    L(ao.outputs["AO"], rmp.inputs["Value"])
    conv = nodo(nt, "ShaderNodeMath", operation="MULTIPLY")
    L(dif.outputs["Value"], conv.inputs[0]); L(rmp.outputs[0], conv.inputs[1])
    rui = nodo(nt, "ShaderNodeTexNoise", in_Scale=170.0, in_Detail=10.0, in_Roughness=0.65)
    L(tc.outputs["Object"], rui.inputs["Vector"])
    gast = nodo(nt, "ShaderNodeMath", operation="MULTIPLY")
    L(conv.outputs[0], gast.inputs[0]); L(rui.outputs["Fac"], gast.inputs[1])
    gast2 = nodo(nt, "ShaderNodeMath", operation="MULTIPLY")
    gast2.inputs[1].default_value = 1.9
    L(gast.outputs[0], gast2.inputs[0])
    desg = nodo(nt, "ShaderNodeMapRange", in_From_Min=P["mk"][0], in_From_Max=P["mk"][1])
    L(gast2.outputs[0], desg.inputs["Value"])
    # rayones finos (ruido estirado) sumados al desgaste
    mp = nodo(nt, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (900.0, 25.0, 25.0)
    mp.inputs["Rotation"].default_value = (0.3, 0.5, 0.2)
    L(tc.outputs["Object"], mp.inputs["Vector"])
    ray = nodo(nt, "ShaderNodeTexNoise", in_Scale=1.0, in_Detail=2.0)
    L(mp.outputs[0], ray.inputs["Vector"])
    raym = nodo(nt, "ShaderNodeMapRange", in_From_Min=0.665, in_From_Max=0.695)
    L(ray.outputs["Fac"], raym.inputs["Value"])
    rui2 = nodo(nt, "ShaderNodeTexNoise", in_Scale=35.0)
    L(tc.outputs["Object"], rui2.inputs["Vector"])
    rayc = nodo(nt, "ShaderNodeMath", operation="MULTIPLY")
    L(raym.outputs[0], rayc.inputs[0]); L(rui2.outputs["Fac"], rayc.inputs[1])
    rayf = nodo(nt, "ShaderNodeMath", operation="MULTIPLY")
    rayf.inputs[1].default_value = 0.0 if P["mk"][0] > 1.0 else 0.35
    L(rayc.outputs[0], rayf.inputs[0])
    # ---- REALISMO (dueño, 22/12/2026): zonas más gastadas que otras, saltaduras, rayones largos y golpes
    gastable = P["mk"][0] <= 1.0

    def mat2(op, a, b, clamp=False):
        n = nodo(nt, "ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if isinstance(v, float):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    def rango(v, a, b, c=0.0, d=1.0):
        n = nodo(nt, "ShaderNodeMapRange", in_From_Min=a, in_From_Max=b, in_To_Min=c, in_To_Max=d)
        L(v, n.inputs["Value"])
        return n.outputs[0]

    def ruido(esc, det=8.0, rug=0.65, giro=(0.0, 0.0, 0.0), est=(1.0, 1.0, 1.0), corr=(0.0, 0.0, 0.0)):
        mpx = nodo(nt, "ShaderNodeMapping")
        mpx.inputs["Scale"].default_value = est
        mpx.inputs["Rotation"].default_value = giro
        mpx.inputs["Location"].default_value = corr
        L(tc.outputs["Object"], mpx.inputs["Vector"])
        n = nodo(nt, "ShaderNodeTexNoise", in_Scale=esc, in_Detail=det, in_Roughness=rug)
        L(mpx.outputs[0], n.inputs["Vector"])
        return n.outputs["Fac"]

    zonas_usadas = rango(ruido(11.0, 3.0), 0.40, 0.62, 0.45, 1.5)          # manos, roces: desgaste desparejo
    borde_gastado = mat2("MULTIPLY", desg.outputs[0], zonas_usadas, True)
    # saltaduras: pegadas a los bordes (6 mm) y unas pocas sueltas en las caras
    bev3 = nodo(nt, "ShaderNodeBevel", samples=8, in_Radius=0.006)
    dif3 = nodo(nt, "ShaderNodeVectorMath", operation="DISTANCE")
    L(bev3.outputs[0], dif3.inputs[0]); L(geo.outputs["Normal"], dif3.inputs[1])
    cerca = mat2("MULTIPLY", rango(dif3.outputs["Value"], 0.02, 0.10), rmp.outputs[0])
    salt_b = mat2("MULTIPLY", rango(ruido(170.0, 7.0, 0.72), 0.60, 0.62), cerca)
    salt_c = rango(ruido(105.0, 8.0, 0.72, corr=(3.1, 1.7, 5.3)), 0.725, 0.735)
    saltada = mat2("MAXIMUM", salt_b, salt_c, True)
    # rayones largos en dos direcciones, sólo en algunos sectores
    largo1 = rango(ruido(1.0, 1.0, 0.5, giro=(0.12, 0.0, 0.05), est=(420.0, 9.0, 420.0)), 0.735, 0.75)
    largo2 = rango(ruido(1.0, 1.0, 0.5, giro=(0.9, 0.2, 0.6), est=(380.0, 14.0, 380.0), corr=(2.0, 0.0, 0.0)), 0.74, 0.755)
    largos = mat2("MULTIPLY", mat2("MAXIMUM", largo1, largo2), rango(ruido(16.0, 2.0, corr=(7.0, 2.0, 1.0)), 0.52, 0.64))
    # golpes: hundimientos chicos y sueltos (van al relieve; en el fondo se ve el metal)
    vor = nodo(nt, "ShaderNodeTexVoronoi", feature="F1", in_Scale=30.0)
    L(tc.outputs["Object"], vor.inputs["Vector"])
    sep = nodo(nt, "ShaderNodeSeparateColor")
    L(vor.outputs["Color"], sep.inputs["Color"])
    cual = rango(sep.outputs["Red"], 0.86, 0.861)
    d_ruidosa = mat2("ADD", vor.outputs["Distance"], mat2("MULTIPLY", mat2("SUBTRACT", ruido(120.0, 4.0), 0.5), 0.16))
    golpe = mat2("MULTIPLY", rango(d_ruidosa, 0.02, 0.13, 1.0, 0.0), cual, True)

    wear = nodo(nt, "ShaderNodeMath", operation="MAXIMUM", use_clamp=True)
    k_g = 1.0 if gastable else 0.0
    extra_w = mat2("MAXIMUM", mat2("MULTIPLY", saltada, k_g), mat2("MULTIPLY", largos, 0.5 * k_g))
    extra_w = mat2("MAXIMUM", extra_w, mat2("MULTIPLY", rango(golpe, 0.55, 0.85), 0.7 * k_g))
    L(borde_gastado, wear.inputs[0]); L(mat2("MAXIMUM", rayf.outputs[0], extra_w), wear.inputs[1])
    comb = nodo(nt, "ShaderNodeCombineColor")
    L(wear.outputs[0], comb.inputs[0]); L(ao.outputs["AO"], comb.inputs[1])
    comb.inputs[2].default_value = 1.0 if z == "marca" else 0.0
    emi = nodo(nt, "ShaderNodeEmission", name="emit")
    L(comb.outputs[0], emi.inputs["Color"])
    # relieve fino para la normal
    bsdf = nodo(nt, "ShaderNodeBsdfPrincipled", name="bsdf")
    bev2 = nodo(nt, "ShaderNodeBevel", samples=8, in_Radius=0.0007)   # redondea lo que la malla alta dejó vivo (cortes)
    if P["bump"] > 0:
        if P["tipo"] == "punteado":
            tx = nodo(nt, "ShaderNodeTexVoronoi", feature="SMOOTH_F1", in_Scale=P["esc"])
            L(tc.outputs["Object"], tx.inputs["Vector"])
            alt = tx.outputs["Distance"]
        elif P["tipo"] == "cepillado":
            mp2 = nodo(nt, "ShaderNodeMapping")
            mp2.inputs["Scale"].default_value = (P["esc"], P["esc"] * 0.02, P["esc"])
            L(tc.outputs["Object"], mp2.inputs["Vector"])
            tx = nodo(nt, "ShaderNodeTexNoise", in_Scale=1.0, in_Detail=4.0)
            L(mp2.outputs[0], tx.inputs["Vector"])
            alt = tx.outputs["Fac"]
        elif P["tipo"] == "veta":
            mp2 = nodo(nt, "ShaderNodeMapping")
            mp2.inputs["Scale"].default_value = (70.0, 3.0, 70.0)
            L(tc.outputs["Object"], mp2.inputs["Vector"])
            tx = nodo(nt, "ShaderNodeTexWave", in_Scale=1.0, in_Distortion=6.0, in_Detail=4.0)
            L(mp2.outputs[0], tx.inputs["Vector"])
            alt = tx.outputs["Fac"]
        else:
            tx = nodo(nt, "ShaderNodeTexNoise", in_Scale=P["esc"], in_Detail=3.0)
            L(tc.outputs["Object"], tx.inputs["Vector"])
            alt = tx.outputs["Fac"]
        alt2 = nodo(nt, "ShaderNodeMath", operation="SUBTRACT")
        L(alt, alt2.inputs[0]); L(rayf.outputs[0], alt2.inputs[1])
        bump = nodo(nt, "ShaderNodeBump", in_Strength=P["bump"], in_Distance=0.0003)
        L(alt2.outputs[0], bump.inputs["Height"])
        L(bev2.outputs[0], bump.inputs["Normal"])
        base_n = bump.outputs[0]
    else:
        base_n = bev2.outputs[0]
    if gastable:   # golpes y saltaduras: hundimiento propio (independiente del grano de cada material)
        hondo = mat2("MULTIPLY", mat2("ADD", mat2("MULTIPLY", golpe, 1.0), mat2("MULTIPLY", saltada, 0.25)), -1.0)
        bump2 = nodo(nt, "ShaderNodeBump", in_Strength=0.8, in_Distance=0.0009)
        L(hondo, bump2.inputs["Height"])
        L(base_n, bump2.inputs["Normal"])
        L(bump2.outputs[0], bsdf.inputs["Normal"])
    else:
        L(base_n, bsdf.inputs["Normal"])
    L(emi.outputs[0], out.inputs[0])
    return m

def salida(mats, cual):
    for m in mats:
        nt = m.node_tree
        nt.links.new(nt.nodes[cual].outputs[0], nt.nodes["salida"].inputs[0])

# ------------------------------------------------------------------------------------------------ escena
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=ALTA)
alta = {}
MA = {}
for o in list(bpy.context.scene.objects):
    if o.type != "MESH":
        continue
    o.name = "A:" + o.name
    for i, m in enumerate(o.data.materials):
        z = zona(m)
        if z not in MA:
            MA[z] = mat_alta(z)
        o.data.materials[i] = MA[z]
    alta[o.name[2:]] = o
bpy.ops.import_scene.gltf(filepath=JUEGO)
juego = {o.name: o for o in bpy.context.scene.objects if o.type == "MESH" and not o.name.startswith("A:")}
print("objetos: alta %d, juego %d" % (len(alta), len(juego)))
faltan = [n for n in juego if n not in alta]
if faltan:
    print("AVISO sin pareja alta:", faltan)

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = MUESTRAS
sc.render.bake.margin = 0
sc.render.bake.use_clear = True
sc.render.bake.use_selected_to_active = True
sc.render.bake.cage_extrusion = 0.0025
sc.render.bake.max_ray_distance = 0.008

def imagen(nombre, lado):
    im = bpy.data.images.new(nombre, lado, lado, alpha=True, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"
    im.generated_color = (0, 0, 0, 0)
    return im

def px(im):
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)

def guardar(arr, nombre):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(nombre, w, h, alpha=False, float_buffer=False)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(arr.astype(np.float32).ravel())
    im.filepath_raw = os.path.join(OUT, nombre)
    im.file_format = "PNG"
    im.save()

def cobertura(o, lado):
    """Píxeles que caen dentro de las islas UV de la pieza (el horneado escribe en toda la imagen: hace falta saber cuáles
    son de esta pieza para juntar todas en el atlas). Triángulo por triángulo, con medio píxel de margen."""
    me = o.data
    me.calc_loop_triangles()
    uv = me.uv_layers.active.data
    co = np.empty(len(uv) * 2, dtype=np.float32)
    uv.foreach_get("uv", co)
    co = co.reshape(-1, 2) * lado - 0.5           # centro de píxel = entero
    tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get("loops", tri)
    tri = tri.reshape(-1, 3)
    m = np.zeros((lado, lado), dtype=bool)
    e = 0.75
    for t in tri:
        p = co[t]
        x0, y0 = np.floor(p.min(0) - 1).astype(int)
        x1, y1 = np.ceil(p.max(0) + 1).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0)
        x1, y1 = min(x1, lado - 1), min(y1, lado - 1)
        if x1 < x0 or y1 < y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        dentro = np.ones(X.shape, dtype=bool)
        area = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
        sg = 1.0 if area >= 0 else -1.0
        for i in range(3):
            a, b = p[i], p[(i + 1) % 3]
            ex, ey = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(ex, ey) + 1e-9
            d = sg * (ex * (Y - a[1]) - ey * (X - a[0])) / ln     # distancia con signo al borde (positiva adentro)
            dentro &= d >= -e
        m[y0:y1 + 1, x0:x1 + 1] |= dentro
    return m

def rellenar(arr, cub, pasos=24):
    """Extiende los bordes de cada isla hacia el vacío (para que los mipmaps no traigan negro)."""
    a = arr.copy()
    c = cub.copy()
    for _ in range(pasos):
        if c.all():
            break
        acc = np.zeros_like(a)
        n = np.zeros(c.shape, dtype=np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            cs = np.roll(np.roll(c, dy, 0), dx, 1)
            acc += np.roll(np.roll(a, dy, 0), dx, 1) * cs[..., None]
            n += cs
        nuevo = (~c) & (n > 0)
        a[nuevo] = acc[nuevo] / n[nuevo][:, None]
        c |= nuevo
    return a, c

if ENSAMBLAR is None:
    lado = RES
    if MOSAICO:
        G, k = MOSAICO
        lado = RES // G
        ox, oy = k % G, k // G
        for o in juego.values():
            uv = o.data.uv_layers.active.data
            co = np.empty(len(uv) * 2, dtype=np.float32)
            uv.foreach_get("uv", co)
            co = co.reshape(-1, 2)
            co[:, 0] = co[:, 0] * G - ox
            co[:, 1] = co[:, 1] * G - oy
            uv.foreach_set("uv", co.ravel())
        print("mosaico %d de %d×%d (%d px)" % (k, G, G, lado))
    total = {p: np.zeros((lado, lado, 4), dtype=np.float32) for p in PASADAS}
    cub = np.zeros((lado, lado), dtype=bool)
    tgt = imagen("destino", lado)
    hechos = set()
    for o in juego.values():          # la pieza JUEGO hornea en la imagen de destino desde todos sus materiales
        for m in o.data.materials:
            if m is None or m.name in hechos:
                continue
            hechos.add(m.name)
            nt = m.node_tree
            n = nt.nodes.new("ShaderNodeTexImage")
            n.name = "destino"
            n.image = tgt
            nt.nodes.active = n
    for nombre, o in sorted(juego.items()):
        a = alta.get(nombre)
        if a is None:
            continue
        # ¿cae algo de esta pieza en el mosaico? (si no, se saltea)
        uv = o.data.uv_layers.active.data
        co = np.empty(len(uv) * 2, dtype=np.float32)
        uv.foreach_get("uv", co)
        co = co.reshape(-1, 2)
        if co[:, 0].max() < 0 or co[:, 0].min() > 1 or co[:, 1].max() < 0 or co[:, 1].min() > 1:
            continue
        m = cobertura(o, lado)
        if not m.any():
            continue
        bpy.ops.object.select_all(action="DESELECT")
        a.select_set(True)
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        for p in PASADAS:
            tgt.generated_color = (0, 0, 0, 0)
            tgt.source = "GENERATED"
            if p == "normal":
                salida(MA.values(), "bsdf")
                bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT")
            else:
                salida(MA.values(), "emit")
                bpy.ops.object.bake(type="EMIT")
            im = px(tgt)
            total[p][m] = im[m]
            cub |= m
        print("horneado", nombre, int(m.sum()), "px")
    if MOSAICO:
        for p in PASADAS:
            total[p][..., 3] = cub.astype(np.float32)
            np.save(os.path.join(OUT, "%s_m%03d_%s.npy" % (RID, MOSAICO[1], p)), total[p].astype(np.float16))
        print("LISTO mosaico", MOSAICO[1])
        sys.exit(0)
else:
    D, G = ENSAMBLAR
    T = RES // G
    total = {p: np.zeros((RES, RES, 4), dtype=np.float32) for p in PASADAS}
    cub = np.zeros((RES, RES), dtype=bool)
    for k in range(G * G):
        ox, oy = k % G, k // G
        for p in PASADAS:
            t = np.load(os.path.join(D, "%s_m%03d_%s.npy" % (RID, k, p))).astype(np.float32)
            total[p][oy * T:(oy + 1) * T, ox * T:(ox + 1) * T] = t
        cub[oy * T:(oy + 1) * T, ox * T:(ox + 1) * T] = t[..., 3] > 0.5
    print("ensamblado", G * G, "mosaicos")

uso = cub.mean()
for p in PASADAS:
    arr = total[p]
    if p == "normal":
        arr[~cub] = (0.5, 0.5, 1.0, 1.0)
    arr, _ = rellenar(arr, cub)
    arr[..., 3] = 1.0
    guardar(arr, "%s_%s.png" % (RID, p))
json.dump({"id": RID, "res": RES, "muestras": MUESTRAS, "uso_atlas": round(float(uso), 3), "objetos": len(juego),
           "sin_pareja": faltan}, open(os.path.join(OUT, RID + "_horneado.json"), "w"), indent=1)
print("LISTO", RID, RES, "px, atlas usado %.0f%%" % (uso * 100))
