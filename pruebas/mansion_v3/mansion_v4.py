"""MANSIÓN · ESCENARIO VERSIÓN 4 (experimento: fondo fusionado). Es mansion_v3.py + el trabajo `fondo`.
fondo (7x4)  piso + terreno + horizonte + objetos que quedan detrás de todo NPC, panorama equirrectangular 140° x 65° (7168x3328), un solo RGB.
Las demás capas (piso fino, casa, tarjetas que ocluyen NPC) se reutilizan de la v3.

MANSIÓN · ESCENARIO VERSIÓN 3 (por capas, todo renderizado desde el puesto del francotirador).
Uso: blender -b -P mansion_v3.py -- <trabajo> <i> <salida.png|json> <muestras>
Trabajos:
  plan                  imprime/guarda el plan (clasificación y tarjetas) sin renderizar
  horizonte             panorama equirrectangular: cielo + terreno/colinas lejanos
  piso_medio (4x2)      todo el piso del predio desde el puesto, 66° (RGBA)
  piso_fino  (6x4)      detalle fino del piso desde el puesto, 30° (RGBA)
  casa       (6x3)      fachada de la casa (interiores, muebles, luces y sombras horneados), RGBA
  obj_<k>               tarjeta k: un auto / un grupo de árboles / un muro, RGBA, cámara ajustada al objeto
  ref                   escena completa desde el puesto (control)
Reglas: la geometría viene del GLB que exportó Godot (única fuente de verdad); los autos terminados salen de fuente/autos.
Lo que se ve en una capa se oculta a la cámara en las demás (visible_camera = False) pero SIGUE proyectando sombra y luz: el piso trae las
sombras de los autos y árboles aunque éstos no estén en la foto del piso."""
import bpy, sys, os, json, math
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
TRABAJO, IDX, SALIDA, MUESTRAS = A[0], int(A[1]), A[2], int(A[3])
AQUI = os.path.dirname(os.path.abspath(__file__))
MAPA_DIR = os.environ.get("MAPA_DIR", "mapa")                       # contiene mapa.json y fuente/ (glb, luces, layout, autos)
VARIANTE = os.environ.get("VARIANTE", "noche")
ARMAR = os.environ.get("ARMAR", os.path.join(AQUI, "..", "mapas_render", "scripts", "armar_escena.py"))
BAJA = os.environ.get("MV3_BAJA")                                    # prueba rápida: porcentaje de resolución y pocas muestras

# ------------------------------------------------------------------ escena base (la misma de armar_escena.py: materiales, luces, cielo, autos)
mapa_json = os.path.join(MAPA_DIR, "mapa.json")
sys.argv = ["blender", "--", mapa_json, "op1", VARIANTE, "/tmp/mv3_base.blend", "32"]
exec(compile(open(ARMAR).read(), ARMAR, "exec"), {"__name__": "armar_escena"})
sc = bpy.context.scene
M = json.load(open(mapa_json))
CAM = [c for c in M["camaras"] if c["id"] == "op1"][0]["camara"]

def g2b(p):
    return Vector((p[0], -p[2], p[1]))

PUESTO_G = CAM["pos"]                                               # (18.0, 61.87, 150.0) en coordenadas de Godot
P = g2b(PUESTO_G)
SUELO = 14.5

# ------------------------------------------------------------------ texturas reales del piso (CC0) por encima de los materiales procedurales
_mats = {}
def tex_mat(nombre, tam, tinte=(1, 1, 1), mate=True, normal=1.0):
    k = (nombre, tam, tuple(tinte))
    if k in _mats: return _mats[k]
    m = bpy.data.materials.new("tx_" + nombre); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / tam,) * 3
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    def img(suf, nc):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(AQUI, "texturas", f"{nombre}_{suf}.jpg"))
        n.image.colorspace_settings.name = nc; n.projection = "BOX"; n.projection_blend = 0.3
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"]); return n
    c = img("Color", "sRGB"); nn = img("NormalGL", "Non-Color")
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0
    mix.inputs[7].default_value = (*tinte, 1.0)
    nt.links.new(c.outputs["Color"], mix.inputs[6])
    # variación de gran escala (manchas de uso, tierra, humedad) para que no se note la repetición
    ruido = nt.nodes.new("ShaderNodeTexNoise"); ruido.inputs["Scale"].default_value = 0.05; ruido.inputs["Detail"].default_value = 4
    nt.links.new(geo.outputs["Position"], ruido.inputs["Vector"])
    rr = nt.nodes.new("ShaderNodeValToRGB"); rr.color_ramp.elements[0].color = (0.62, 0.62, 0.62, 1); rr.color_ramp.elements[1].color = (1.25, 1.25, 1.2, 1)
    nt.links.new(ruido.outputs["Fac"], rr.inputs[0])
    mix2 = nt.nodes.new("ShaderNodeMix"); mix2.data_type = "RGBA"; mix2.blend_type = "MULTIPLY"; mix2.inputs[0].default_value = 1.0
    nt.links.new(mix.outputs[2], mix2.inputs[6]); nt.links.new(rr.outputs[0], mix2.inputs[7])
    nt.links.new(mix2.outputs[2], bsdf.inputs["Base Color"])
    nmap = nt.nodes.new("ShaderNodeNormalMap"); nmap.inputs["Strength"].default_value = normal
    nt.links.new(nn.outputs["Color"], nmap.inputs["Color"]); nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 1.0 if mate else 0.5
    bsdf.inputs["Specular IOR Level"].default_value = 0.0 if mate else 0.3     # piso mate total: el brillo horneado se ve como manchas desde otra cámara
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); _mats[k] = m; return m

for o in bpy.context.scene.objects:
    if o.type != "MESH": continue
    for i, s in enumerate(o.material_slots):
        nm = s.material.name.split(".")[0] if s.material else ""
        if nm == "Material_203":                     # terreno / colinas
            s.material = tex_mat("pasto", 2.5, (0.62, 0.78, 0.5))
        elif nm == "asphalt":
            s.material = tex_mat("asfalto", 3.0, (1.0, 1.0, 1.0))
        elif nm == "concrete":
            s.material = tex_mat("hormigon", 2.0, (0.95, 0.95, 0.92))

# ------------------------------------------------------------------ clasificación (determinista: se recalcula igual en cada trabajo)
def bbox(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    return mn, mx

def raiz_auto(o):
    while o is not None:
        if o.name.startswith("auto_"): return o.name
        o = o.parent
    return None

TERRENO, PISO, CASA, ALTOS, LEJOS, FUERA = [], [], [], [], [], []
AUTOS = {}
for o in sorted([x for x in bpy.context.scene.objects if x.type == "MESH"], key=lambda x: x.name):
    mn, mx = bbox(o); c = (mn + mx) / 2
    mats = [s.material.name.split(".")[0] for s in o.material_slots if s.material]
    ra = raiz_auto(o)
    if ra:
        AUTOS.setdefault(ra, []).append(o); continue
    if "Material_203" in mats or "tx_pasto" in mats or o.name.startswith("monte"):
        TERRENO.append(o); continue
    if (mx.x - mn.x) > 100.0 or (mx.y - mn.y) > 100.0:      # plano enorme de fondo (Material_202, y=9): sólo va en el horizonte, no en el piso
        LEJOS.append(o); continue
    if mx.z <= SUELO + 0.6:
        PISO.append(o); continue
    gz = -c.y                                          # z de Godot
    if -19 < c.x < 19 and 6 < c.y < 29:
        CASA.append(o); continue
    if gz < -80 or gz > 110 or abs(c.x) > 110:
        LEJOS.append(o); continue
    # fuera del cuadro del puesto (66° × 32,6° con 7° de margen) no hace falta ninguna tarjeta: el tirador no puede apuntar ahí
    v = c - P
    dyaw = math.degrees(math.atan2(v.x, v.y)) - (-CAM["yaw_deg"])          # yaw de Godot: giro a la izquierda; en Blender (x, y) la mira es +y
    dyaw = (dyaw + 180) % 360 - 180
    pit = math.degrees(math.atan2(v.z, math.hypot(v.x, v.y)))
    if abs(dyaw) > 40.0 or pit < CAM["pitch_deg"] - 24.0 or pit > CAM["pitch_deg"] + 24.0:
        FUERA.append(o); continue
    ALTOS.append((o, mn, mx, c))

# tarjetas: cada auto, cada objeto largo (> 12 m) y las demás piezas agrupadas por celdas de 10 m (así cada tarjeta tiene su profundidad)
TARJETAS = []                                           # [{id, objs: [obj], tipo}]
for nm in sorted(AUTOS):
    TARJETAS.append({"id": nm, "objs": AUTOS[nm], "tipo": "auto"})
celdas = {}
for (o, mn, mx, c) in ALTOS:
    if max(mx.x - mn.x, mx.y - mn.y) > 12.0:
        TARJETAS.append({"id": "largo_" + o.name.replace("_MeshInstance3D_", "m"), "objs": [o], "tipo": "largo"}); continue
    k = (int(math.floor(c.x / 14.0)), int(math.floor(c.y / 14.0)))
    celdas.setdefault(k, []).append(o)
for k in sorted(celdas):
    TARJETAS.append({"id": "grupo_%d_%d" % k, "objs": celdas[k], "tipo": "grupo"})

def bb_grupo(objs):
    mn = Vector((1e9, 1e9, 1e9)); mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        a, b = bbox(o)
        for i in range(3):
            mn[i] = min(mn[i], a[i]); mx[i] = max(mx[i], b[i])
    return mn, mx

def encuadre(mn, mx, margen=1.07, mm_px=8.0, max_px=4096, min_px=192):
    """Cámara desde el puesto hacia el centro del cuadro: ángulos de las 8 esquinas respecto de la mira → apertura y resolución."""
    c = (mn + mx) / 2
    f = (c - P).normalized()
    r = f.cross(Vector((0, 0, 1))).normalized(); u = r.cross(f).normalized()
    tx = ty = 0.01; zmin = 1e9
    for i in range(8):
        q = Vector((mx.x if i & 1 else mn.x, mx.y if i & 2 else mn.y, mx.z if i & 4 else mn.z)) - P
        z = q.dot(f); zmin = min(zmin, z)
        tx = max(tx, abs(q.dot(r)) / max(z, 1.0)); ty = max(ty, abs(q.dot(u)) / max(z, 1.0))
    tx *= margen; ty *= margen
    hfov = 2 * math.atan(tx)
    d = (c - P).length
    ancho_m = 2 * tx * d
    w = int(min(max(ancho_m / (mm_px / 1000.0), min_px), max_px))
    h = max(int(round(w * ty / tx)), 64)
    return {"mira": [c.x, c.z, -c.y], "hfov_deg": math.degrees(hfov), "px": [w, h], "d": float(d),
            "centro": [P.x + f.x * d, P.z + f.z * d, -(P.y + f.y * d)], "mn": [mn.x, mn.z, -mn.y], "mx": [mx.x, mx.z, -mx.y]}

PLAN = {"puesto": [PUESTO_G[0], PUESTO_G[1], PUESTO_G[2]], "tarjetas": []}
for t in TARJETAS:
    mn, mx = bb_grupo(t["objs"])
    dd = ((mn + mx) / 2 - P).length
    e = encuadre(mn, mx, mm_px=(7.0 if t["tipo"] == "auto" else (14.0 if dd < 170 else 18.0)), max_px=(3072 if t["tipo"] == "auto" else 2048))
    PLAN["tarjetas"].append({"id": t["id"], "tipo": t["tipo"], "n": len(t["objs"]), **e})
CASA_BB = bb_grupo(CASA)
PLAN["casa"] = encuadre(*CASA_BB, margen=1.04, mm_px=6.0, max_px=6144)
print("PLAN: terreno %d, piso %d, casa %d, altos %d, lejos %d, fuera %d, tarjetas %d" % (len(TERRENO), len(PISO), len(CASA), len(ALTOS), len(LEJOS), len(FUERA), len(TARJETAS)))

# ------------------------------------------------------------------ visibilidad por capa
GRUPOS = {"terreno": TERRENO, "piso": PISO, "casa": CASA, "lejos": LEJOS, "fuera": FUERA}
for t in TARJETAS: GRUPOS[t["id"]] = t["objs"]
agua = [o for o in bpy.context.scene.objects if o.name.startswith("agua_piscina")]
GRUPOS["piso"] = GRUPOS["piso"] + agua

def solo_visible(visibles):
    """Lo que no está en `visibles` no lo ve la cámara pero sigue dando sombra y luz."""
    vis = set()
    for k in visibles:
        for o in GRUPOS[k]:
            vis.add(o)
            for ch in o.children_recursive: vis.add(ch)
    for k, lst in GRUPOS.items():
        for o in lst:
            o.visible_camera = o in vis
            for ch in o.children_recursive: ch.visible_camera = ch in vis
    # lo que no es de ningún grupo (bulbos de los faroles, etc.) se ve sólo en las tarjetas de grupos
    todos = set()
    for lst in GRUPOS.values():
        for o in lst:
            todos.add(o)
            for ch in o.children_recursive: todos.add(ch)
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o not in todos:
            o.visible_camera = False

def camara(pos, mira, hfov, W, H, nombre="cam"):
    cd = bpy.data.cameras.new(nombre); cd.sensor_fit = "HORIZONTAL"; cd.lens_unit = "FOV"; cd.angle = math.radians(hfov)
    cd.clip_start = 1.0; cd.clip_end = 6000.0
    c = bpy.data.objects.new(nombre, cd); sc.collection.objects.link(c); c.location = pos
    c.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = W, H
    return c

def configurar(muestras, transparente):
    r = sc.render
    sc.cycles.samples = muestras; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.max_bounces = 6
    sc.cycles.seed = 11; sc.cycles.use_animated_seed = False
    r.film_transparent = transparente; r.resolution_percentage = 100
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA" if transparente else "RGB"; r.image_settings.color_depth = "8"
    r.filepath = SALIDA
    if BAJA:
        r.resolution_percentage = int(BAJA); sc.cycles.samples = 16

TILE, MARGEN = 1024, 16
def ventana(W, H, cols, hfov, mira, idx):
    """Mosaico idx (cols columnas) de una imagen W×H en perspectiva desde el puesto (subventana por desplazamiento del sensor)."""
    col, fila = idx % cols, idx // cols
    camara(P, mira, hfov, TILE + 2 * MARGEN, TILE + 2 * MARGEN)
    cx = (col * TILE + TILE / 2) - W / 2; cy = H / 2 - (fila * TILE + TILE / 2)
    tw = 2 * math.tan(math.radians(hfov) / 2); tt = (TILE + 2 * MARGEN) / W * tw
    cam = sc.camera.data; cam.angle = 2 * math.atan(tt / 2); cam.shift_x = (cx / W) * tw / tt; cam.shift_y = (cy / W) * tw / tt

def terreno_recortado():
    """Para el piso: sólo la parte llana del terreno (las colinas van en el horizonte). Copia del terreno sin las caras altas o fuera del predio."""
    import bmesh
    copias = []
    for o in TERRENO:
        o.visible_shadow = False        # el original coincide con la copia: si diera sombra, la copia se auto-ensombrecería (piso negro)
        me = o.data.copy(); ob = o.copy(); ob.data = me; sc.collection.objects.link(ob)
        bm = bmesh.new(); bm.from_mesh(me)
        MW = ob.matrix_world
        borrar = []
        for f in bm.faces:
            vs = [MW @ v.co for v in f.verts]
            zmax = max(v.z for v in vs); gz = [-v.y for v in vs]
            if zmax > 19.0 or min(gz) < -100.0 or max(gz) > 125.0 or max(abs(v.x) for v in vs) > 170.0:
                borrar.append(f)
        bmesh.ops.delete(bm, geom=borrar, context="FACES")
        bm.to_mesh(me); bm.free()
        ob.visible_shadow = False
        copias.append(ob)
    GRUPOS["terreno_piso"] = copias
    return copias

# ------------------------------------------------------------------ trabajos
if TRABAJO == "plan":
    json.dump(PLAN, open(SALIDA, "w"), indent=1)
    print("LISTO plan", len(PLAN["tarjetas"]))
    raise SystemExit(0)

if TRABAJO == "horizonte":
    solo_visible(["terreno", "lejos"]); configurar(MUESTRAS, False)
    cd = bpy.data.cameras.new("h"); cd.type = "PANO"; cd.panorama_type = "EQUIRECTANGULAR"
    cd.latitude_min, cd.latitude_max = math.radians(-45), math.radians(20); cd.longitude_min, cd.longitude_max = math.radians(-70), math.radians(70)
    cd.clip_end = 8000.0
    c = bpy.data.objects.new("h", cd); sc.collection.objects.link(c); c.location = P; c.rotation_euler = (math.radians(90), 0, 0); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = 5600, 2600
elif TRABAJO == "piso_medio":
    terreno_recortado(); solo_visible(["terreno_piso", "piso"]); configurar(MUESTRAS, True)
    ventana(6144, 3072, 6, 100.0, g2b((0.0, SUELO, 45.0)), IDX)
elif TRABAJO == "piso_fino":
    terreno_recortado(); solo_visible(["terreno_piso", "piso"]); configurar(MUESTRAS, True)
    ventana(6144, 4096, 6, 30.0, g2b((CAM["pos"][0] - 8.0, SUELO, -25.0)), IDX)
elif TRABAJO == "casa":
    solo_visible(["casa"]); configurar(MUESTRAS, True)
    pc = PLAN["casa"]
    ventana(pc["px"][0], pc["px"][1], 6, pc["hfov_deg"], Vector((pc["mira"][0], -pc["mira"][2], pc["mira"][1])), IDX)
elif TRABAJO.startswith("obj_"):
    t = PLAN["tarjetas"][int(TRABAJO[4:]) if IDX < 0 else IDX]
    solo_visible([t["id"]]); configurar(MUESTRAS, True)
    camara(P, Vector((t["mira"][0], -t["mira"][2], t["mira"][1])), t["hfov_deg"], t["px"][0], t["px"][1])
elif TRABAJO == "fondo":
    # Objetos que ningún NPC puede tapar (detrás de toda la zona transitable x −82…64, z −55…40 del layout, con margen): se hornean en el fondo.
    def horneada(t):
        zs = [t["mn"][2], t["mx"][2]]; xs = [t["mn"][0], t["mx"][0]]
        return max(zs) < -56.5 or min(xs) > 74.0 or max(xs) < -92.0
    hornear = [t["id"] for t in PLAN["tarjetas"] if horneada(t)]
    print("FONDO: objetos horneados", len(hornear))
    solo_visible(["terreno", "lejos", "piso"] + hornear); configurar(MUESTRAS, False)
    W, H = 7168, 3328; PPD = W / 140.0
    col, fila = IDX % 7, IDX // 7
    x0, y0 = col * TILE, fila * TILE
    tw, th = min(TILE, W - x0), min(TILE, H - y0)
    cd = bpy.data.cameras.new("f"); cd.type = "PANO"; cd.panorama_type = "EQUIRECTANGULAR"
    cd.longitude_min = math.radians(-70 + (x0 - MARGEN) / PPD); cd.longitude_max = math.radians(-70 + (x0 + tw + MARGEN) / PPD)
    cd.latitude_max = math.radians(20 - (y0 - MARGEN) / PPD); cd.latitude_min = math.radians(20 - (y0 + th + MARGEN) / PPD)
    cd.clip_end = 8000.0
    c = bpy.data.objects.new("f", cd); sc.collection.objects.link(c); c.location = P; c.rotation_euler = (math.radians(90), 0, 0); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = tw + 2 * MARGEN, th + 2 * MARGEN
elif TRABAJO == "casa_prof":
    # PROFUNDIDAD de la casa para partirla en tarjetas por distancia: mismo encuadre que `casa`, pero cada píxel lleva la distancia horizontal (a lo largo de la
    # dirección puesto→casa) codificada en R=G=B (0..1 entre d0 y d1). El vidrio es transparente: se ve la profundidad de lo que hay DETRÁS (interior).
    solo_visible(["casa"]); configurar(1, True)
    pc = PLAN["casa"]
    gx, gz = pc["mira"][0] - PUESTO_G[0], pc["mira"][2] - PUESTO_G[2]
    n = math.hypot(gx, gz); dx, dz = gx / n, gz / n                              # dirección horizontal (Godot)
    ds = []
    for sx in (pc["mn"][0], pc["mx"][0]):
        for sz in (pc["mn"][2], pc["mx"][2]):
            ds.append((sx - PUESTO_G[0]) * dx + (sz - PUESTO_G[2]) * dz)
    d0, d1 = min(ds) - 1.0, max(ds) + 1.0
    dir_b = Vector((dx, -dz, 0.0))                                                # la misma dirección en coordenadas de Blender
    k = 1.0 / (d1 - d0); c0 = -((P.x * dir_b.x + P.y * dir_b.y) + d0) * k
    mprof = bpy.data.materials.new("prof"); mprof.use_nodes = True
    nt = mprof.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    dot.inputs[1].default_value = dir_b
    ma = nt.nodes.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"; ma.inputs[1].default_value = k; ma.inputs[2].default_value = c0
    cb = nt.nodes.new("ShaderNodeCombineColor")
    nt.links.new(geo.outputs["Position"], dot.inputs[0]); nt.links.new(dot.outputs["Value"], ma.inputs[0])
    for ch in ("Red", "Green", "Blue"): nt.links.new(ma.outputs[0], cb.inputs[ch])
    nt.links.new(cb.outputs[0], em.inputs["Color"]); nt.links.new(em.outputs[0], out.inputs[0])
    mvid = bpy.data.materials.new("vidrio_prof"); mvid.use_nodes = True
    nv = mvid.node_tree; nv.nodes.clear()
    ov = nv.nodes.new("ShaderNodeOutputMaterial"); tr = nv.nodes.new("ShaderNodeBsdfTransparent"); nv.links.new(tr.outputs[0], ov.inputs[0])
    vistos = set()
    for o in GRUPOS["casa"]:
        for ob in [o] + list(o.children_recursive):
            if ob.type != "MESH" or ob in vistos: continue
            vistos.add(ob)
            for sl in ob.material_slots:
                m = sl.material
                vidrio = m is not None and m.use_nodes and any(nd.type == "BSDF_GLASS" for nd in m.node_tree.nodes)
                sl.material = mvid if vidrio else mprof
            if not ob.material_slots: ob.data.materials.append(mprof)
    sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False; sc.cycles.samples = 1; sc.cycles.filter_width = 0.01
    sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16
    sc.view_settings.view_transform = "Raw"; sc.view_settings.look = "None"; sc.render.dither_intensity = 0.0
    ventana(pc["px"][0], pc["px"][1], 6, pc["hfov_deg"], Vector((pc["mira"][0], -pc["mira"][2], pc["mira"][1])), IDX)
    print("PROF d0 %.3f d1 %.3f" % (d0, d1))
elif TRABAJO == "ref":
    solo_visible(list(GRUPOS.keys())); configurar(MUESTRAS, False)
    for o in bpy.context.scene.objects:
        if o.type == "MESH": o.visible_camera = True
    camara(P, g2b((CAM["pos"][0] + 6.0, 16.0, -50.0)), 66.0, 1760, 792)
else:
    raise SystemExit("trabajo desconocido")
bpy.ops.render.render(write_still=True)
print("LISTO", TRABAJO, IDX, SALIDA)
