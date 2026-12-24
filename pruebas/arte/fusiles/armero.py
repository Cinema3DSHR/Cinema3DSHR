"""BLACK VEIL · escenas de fondo del armero (taller con los fusiles colgados y el banco) y del mercado (galería blindada con pedestal).
El centro queda despejado: ahí la interfaz apoya la foto del fusil elegido (foto_estudio.py), parado en el banco o en el pedestal.
Uso: blender -b -P armero.py -- <armero|mercado> <geo> <armados.json> <tex> <salida.png>
Entorno: RES="1920,864" MUESTRAS=220 FRANJA=k FRANJAS=8 (sin FRANJA: la imagen entera)"""
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from armado import armar
A = sys.argv[sys.argv.index("--") + 1:]
CUAL, GEO, ARM, TEX, SALIDA = A[0], A[1], json.load(open(A[2])), os.path.abspath(A[3]), A[4]
RES = [int(x) for x in os.environ.get("RES", "1920,864").split(",")]
MUESTRAS = int(os.environ.get("MUESTRAS", "220"))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"

# ------------------------------------------------------------------ ayudas
def mat(nombre, tex=None, esc=1.0, color=(0.5, 0.5, 0.5), rug=0.5, met=0.0, tinte=None, rug_k=1.0, capa=0.0):
    """Material: textura de Poly Haven proyectada en caja (esc = metros que ocupa la imagen) o color liso."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    b.inputs["Roughness"].default_value = rug; b.inputs["Metallic"].default_value = met; b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Coat Weight"].default_value = capa; b.inputs["Coat Roughness"].default_value = 0.08
    if tex:
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / esc,) * 3
        L(tc.outputs["Object"], mp.inputs["Vector"])
        def im(s, datos):
            r = os.path.join(TEX, f"{tex}_{s}.jpg")
            if not os.path.exists(r): return None
            n = nt.nodes.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(r, check_existing=True); n.projection = "BOX"; n.projection_blend = 0.2
            if datos: n.image.colorspace_settings.name = "Non-Color"
            L(mp.outputs[0], n.inputs[0]); return n.outputs[0]
        c = im("diff", False)
        if tinte:
            x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1.0; L(c, x.inputs[6]); x.inputs[7].default_value = (*tinte, 1); c = x.outputs[2]
        L(c, b.inputs["Base Color"])
        r = im("rough", True)
        if r:
            k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = rug_k; L(r, k.inputs[0]); L(k.outputs[0], b.inputs["Roughness"])
        c2 = nt.nodes.new("ShaderNodeBump"); c2.inputs["Strength"].default_value = 0.35; c2.inputs["Distance"].default_value = 0.004
        if r: L(r, c2.inputs["Height"]); L(c2.outputs[0], b.inputs["Normal"])
    return m

def luz_mat(nombre, color, e):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*color, 1); em.inputs[1].default_value = e
    nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0]); return m

def caja(a, b, m, bisel=0.004):
    a, b = Vector(a), Vector(b)
    me = bpy.data.meshes.new("c"); s = b - a
    v = [(x, y, z) for x in (0, s.x) for y in (0, s.y) for z in (0, s.z)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    o = bpy.data.objects.new("c", me); o.location = a; sc.collection.objects.link(o); me.materials.append(m)
    if bisel:
        d = o.modifiers.new("b", "BEVEL"); d.width = bisel; d.segments = 2
    return o

def cilindro(p, r, h, m, eje="Z", n=48, r2=None):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if r2 is None else r2, depth=h, location=p); o = bpy.context.object
    if eje == "X": o.rotation_euler = (0, math.pi / 2, 0)
    if eje == "Y": o.rotation_euler = (math.pi / 2, 0, 0)
    o.data.materials.append(m); bpy.ops.object.shade_smooth_by_angle(angle=0.6); return o

def modelo(nombre, pos, giro=0.0, alto=None, k=1.0):
    r = os.path.join(TEX, "modelos", nombre, nombre + ".gltf")
    if not os.path.exists(r):
        print("AVISO falta modelo", nombre); return None
    antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=r)
    obs = [o for o in bpy.data.objects if o not in antes]
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in obs if o.type == "MESH" for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
    print("ESCENA modelo %s %.2f × %.2f × %.2f m" % (nombre, *(hi - lo)))
    if alto: k = alto / (hi.z - lo.z)
    T = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(math.radians(giro), 4, "Z") @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)))
    for o in obs:
        if o.parent not in obs: o.matrix_world = T @ o.matrix_world
    return obs

def fusil(rid, M, sin=("bipod",)):
    """M lleva el marco del fusil (boca hacia +Y, arriba +Z, lado del cerrojo +X) a la escena."""
    for o in armar(GEO, ARM, rid, sin=sin): o.matrix_world = M @ o.matrix_world

def area(pos, a, w, h, e, col=(1, 1, 1), abre=None):
    l = bpy.data.lights.new("l", "AREA"); l.shape = "RECTANGLE"; l.size = w; l.size_y = h; l.energy = e; l.color = col
    if abre: l.spread = math.radians(abre)
    o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); o.location = pos
    o.rotation_euler = (Vector(a) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; return o

def foco(pos, a, e, col, ang=60, mezcla=0.6, r=0.05):
    l = bpy.data.lights.new("f", "SPOT"); l.energy = e; l.color = col; l.spot_size = math.radians(ang); l.spot_blend = mezcla; l.shadow_soft_size = r
    o = bpy.data.objects.new("f", l); sc.collection.objects.link(o); o.location = pos; o.rotation_euler = (Vector(a) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); return o

def camara(pos, a, lente, foco_en, f):
    c = bpy.data.cameras.new("c"); c.lens = lente; c.sensor_width = 36; c.dof.use_dof = True; c.dof.focus_distance = (Vector(foco_en) - Vector(pos)).length; c.dof.aperture_fstop = f
    o = bpy.data.objects.new("c", c); sc.collection.objects.link(o); o.location = pos; o.rotation_euler = (Vector(a) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); sc.camera = o

def bruma(a, b, dens, col=(1, 1, 1)):
    m = bpy.data.materials.new("bruma"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); v = nt.nodes.new("ShaderNodeVolumeScatter")
    v.inputs["Density"].default_value = dens; v.inputs["Color"].default_value = (*col, 1); v.inputs["Anisotropy"].default_value = 0.45
    nt.links.new(v.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[1]); caja(a, b, m, 0)

def cartucho(x, y, z, k=1.0):
    la = mat("laton", color=(0.80, 0.52, 0.18), rug=0.22, met=1.0); co = mat("cobre", color=(0.72, 0.33, 0.16), rug=0.25, met=1.0)
    cilindro((x, y, z + 0.049 * k), 0.0102 * k, 0.098 * k, la); cilindro((x, y, z + 0.106 * k), 0.0102 * k, 0.016 * k, la, r2=0.0068 * k); cilindro((x, y, z + 0.121 * k), 0.0065 * k, 0.014 * k, co); cilindro((x, y, z + 0.139 * k), 0.0065 * k, 0.022 * k, co, r2=0.0012 * k)

NEGRO = lambda: mat("negro", color=(0.018, 0.019, 0.021), rug=0.42, met=0.6)

# ------------------------------------------------------------------ EL TALLER DEL ARMERO
def taller():
    pared = mat("pared", "concrete_wall_007", 2.0, tinte=(0.42, 0.45, 0.47)); piso = mat("piso", "scuffed_cement", 2.0, tinte=(0.35, 0.36, 0.37), rug_k=0.7)
    madera = mat("madera", "wood_table_worn", 1.1, tinte=(0.62, 0.55, 0.48), rug_k=0.85); hierro = mat("hierro", "metal_plate", 0.8, tinte=(0.10, 0.105, 0.11), met=0.7, rug_k=0.9)
    listones = NEGRO(); goma = mat("goma", "rubber_tiles", 0.6, tinte=(0.12, 0.15, 0.12))
    tira = luz_mat("tira", (1.0, 0.63, 0.30), 26.0)
    caja((-5, 0.10, 0), (5, 0.3, 3.4), pared, 0); caja((-5, -6, -0.1), (5, 0.3, 0), piso, 0)
    # tablero de listones de acero para colgar, en tres paños separados por tiras de luz
    for x0, x1 in ((-2.35, -0.80), (-0.70, 0.70), (0.80, 2.35)):
        z = 1.10
        while z < 2.55:
            caja((x0, 0.045, z), (x1, 0.10, z + 0.074), listones, 0.004); z += 0.085
        caja((x0, 0.085, 1.08), (x1, 0.10, 2.58), mat("fondo", color=(0.008, 0.008, 0.009), rug=0.8), 0)
    for x in (-2.40, -0.75, 0.75, 2.40):
        caja((x - 0.035, 0.03, 1.08), (x + 0.035, 0.10, 2.58), hierro, 0.004); caja((x - 0.010, 0.022, 1.12), (x + 0.010, 0.034, 2.54), tira, 0)
    # los fusiles colgados: tres por paño de los costados
    paredes = [["accuracy_international_awm", "sako_trg_42", "svd_dragunov"], ["cheytac_m200_intervention", "steyr_ssg_08", "m24_sws"]]
    for lado, lista in enumerate(paredes):
        for i, rid in enumerate(lista):
            cx = (-1.575, 1.575)[lado]; z = (1.36, 1.74, 2.12)[i]
            # boca hacia afuera en los dos lados; se ve el lado del cerrojo en el derecho y el izquierdo en el otro
            s = 1 if lado else -1
            M = Matrix.Translation((cx - s * 0.20, -0.035, z)) @ Matrix.Rotation(math.radians(-90 * s), 4, "Z")
            if lado == 0: M = Matrix.Translation((cx + 0.20, -0.035, z)) @ Matrix.Rotation(math.radians(90), 4, "Z")
            fusil(rid, M, sin=("bipod",))
            for g in (-0.26, 0.30): caja((cx - s * 0.20 + s * g - 0.012, -0.05, z - 0.03), (cx - s * 0.20 + s * g + 0.012, 0.05, z - 0.006), hierro, 0.002)
    # banco: tapa de madera gastada con canto de acero, tapete de goma en el centro
    caja((-3.2, -1.02, 0.86), (3.2, 0.04, 0.93), madera, 0.006); caja((-3.2, -1.035, 0.80), (3.2, -1.02, 0.934), hierro, 0.003)
    caja((-0.98, -0.93, 0.93), (0.98, -0.30, 0.936), goma, 0.002)
    modelo("bench_vice_01", (-1.62, -0.62, 0.93), 200); modelo("ammo_box", (1.30, -0.36, 0.93), -18); modelo("small_oil_can_01", (-1.24, -0.42, 0.93), 30)
    modelo("desk_lamp_arm_01", (1.86, -0.40, 0.93), 200, k=1.0); modelo("metal_toolbox", (-2.05, -0.22, 0.93), 12)
    modelo("combination_wrench", (1.28, -0.82, 0.93), 60); modelo("wooden_military_crate", (2.55, -0.30, 0.93), 8)
    for i, (x, y) in enumerate([(1.12, -0.60), (1.17, -0.635), (1.105, -0.675), (1.205, -0.585), (1.24, -0.655)]): cartucho(x, y, 0.93, 1.0)
    for x in (-0.95, 0.95): modelo("hanging_industrial_lamp", (x, -0.72, 2.30), 0)
    # luces
    for x in (-0.95, 0.95): foco((x, -0.72, 2.10), (x * 0.75, -0.55, 0.9), 330, (1.0, 0.80, 0.56), 120, 0.8, 0.06)
    area((0, -0.55, 2.7), (0, -0.55, 0.9), 1.6, 0.25, 60, (1.0, 0.86, 0.68)); area((-1.6, -0.75, 2.75), (-1.6, 0.05, 1.5), 1.5, 0.12, 48, (1.0, 0.88, 0.72)); area((1.6, -0.75, 2.75), (1.6, 0.05, 1.5), 1.5, 0.12, 48, (1.0, 0.88, 0.72)); area((-3.4, -2.6, 1.9), (0, 0, 1.3), 1.0, 1.4, 90, (0.45, 0.66, 1.0)); area((3.4, -2.6, 1.9), (0, 0, 1.3), 1.0, 1.4, 70, (0.55, 0.72, 1.0))
    bruma((-4, -4.2, 0), (4, 0.02, 3.3), 0.010)
    camara((0, -4.30, 1.46), (0, 0, 1.42), 32, (0, -0.40, 1.1), 3.2)

# ------------------------------------------------------------------ LA GALERÍA DEL MERCADO
def galeria():
    pared = mat("pared", "concrete_wall_007", 2.4, tinte=(0.30, 0.31, 0.33)); piso = mat("piso", "scuffed_cement", 2.6, tinte=(0.16, 0.165, 0.175), rug_k=0.34, capa=0.35)
    acero = mat("acero", "metal_plate", 0.9, tinte=(0.13, 0.135, 0.145), met=0.8, rug_k=0.8); negro = NEGRO()
    oro = luz_mat("oro", (1.0, 0.62, 0.22), 30.0); fria = luz_mat("fria", (0.72, 0.86, 1.0), 14.0); fondo_v = mat("vitrina", color=(0.006, 0.0062, 0.007), rug=0.85)
    caja((-6, -6, -0.1), (6, 9, 0), piso, 0); caja((-6, -6, 3.2), (6, 9, 3.3), pared, 0); caja((-3.6, 7.0, 0), (3.6, 7.3, 3.2), pared, 0)
    for s in (-1, 1):
        caja((s * 2.62 if s > 0 else -2.9, -5, 0), (2.9 if s > 0 else -2.62, 7, 3.2), pared, 0)
    rids = ["accuracy_international_axsr", "barrett_mrad", "hk_psg_1", "sako_trg_42", "cheytac_m200_intervention", "steyr_ssg_08"]
    # vitrinas a los dos lados, cada una con un fusil parado e iluminado desde arriba y desde abajo
    for s in (-1, 1):
        for i in range(6):
            y = -1.55 + i * 1.20; xf = s * 2.60; xa = s * 2.30
            def cj(xa_, xb_, ya, yb, za, zb, m, bi=0.004): caja((min(s * xa_, s * xb_), ya, za), (max(s * xa_, s * xb_), yb, zb), m, bi)
            cj(2.44, 2.60, y - 0.50, y + 0.50, 0.22, 2.62, fondo_v, 0)                       # respaldo oscuro
            for q in (-0.56, 0.50): cj(2.36, 2.60, y + q, y + q + 0.06, 0.0, 2.95, acero)    # montantes
            cj(2.20, 2.60, y - 0.50, y + 0.50, 0.0, 0.20, acero); cj(2.26, 2.60, y - 0.50, y + 0.50, 2.62, 2.80, acero)
            cj(2.425, 2.44, y - 0.47, y - 0.455, 0.26, 2.58, oro, 0); cj(2.425, 2.44, y + 0.455, y + 0.47, 0.26, 2.58, oro, 0)       # luces a los costados del respaldo
            foco((s * 1.75, y - 0.25, 2.90), (s * 2.36, y, 1.15), 300, (1.0, 0.88, 0.70), 42, 0.8, 0.05)
            rid = rids[(i + (3 if s > 0 else 0)) % 6]
            # parado con la boca arriba y el costado del cerrojo hacia el pasillo
            M = Matrix.Translation((s * 2.33, y, 0.98)) @ Matrix.Rotation(math.radians(0 if s < 0 else 180), 4, "Z") @ Matrix.Rotation(math.radians(90), 4, "X")
            fusil(rid, M)
    # techo: dos líneas frías que corren hasta el fondo y vigas
    for x in (-0.95, 0.95): caja((x - 0.03, -5, 3.13), (x + 0.03, 6.9, 3.16), fria, 0)
    for i in range(7): caja((-2.62, -2.18 + i * 1.20, 2.95), (2.62, -2.06 + i * 1.20, 3.2), acero, 0.01)
    # el fondo: puerta de bóveda
    cilindro((0, 6.94, 1.62), 1.22, 0.22, acero, "Y", 96); cilindro((0, 6.80, 1.62), 1.02, 0.10, negro, "Y", 96); cilindro((0, 6.72, 1.62), 0.30, 0.16, acero, "Y", 64)
    for k in range(5):
        a = k * math.tau / 5 + math.pi / 2; o = caja((-0.02, -0.02, 0), (0.02, 0.02, 0.56), acero, 0.008); o.matrix_world = Matrix.Translation((0, 6.62, 1.62)) @ Matrix.Rotation(a, 4, "Y")
    for k in range(16):
        a = k * math.tau / 16; cilindro((1.12 * math.cos(a), 6.81, 1.62 + 1.12 * math.sin(a)), 0.045, 0.06, negro, "Y", 24)
    bpy.ops.mesh.primitive_torus_add(location=(0, 6.80, 1.62), rotation=(math.pi / 2, 0, 0), major_radius=1.30, minor_radius=0.014, major_segments=128); bpy.context.object.data.materials.append(oro)
    # pedestal del centro (acá apoya la foto del fusil elegido)
    caja((-1.02, -0.92, 0.0), (1.02, -0.18, 0.76), negro, 0.012); caja((-1.08, -0.98, 0.76), (1.08, -0.12, 0.81), acero, 0.008)
    caja((-1.06, -0.985, 0.742), (1.06, -0.975, 0.756), oro, 0); caja((-1.03, -0.93, 0.004), (1.03, -0.925, 0.016), oro, 0)
    foco((0, -1.0, 3.05), (0, -0.55, 0.8), 210, (1.0, 0.92, 0.80), 46, 0.7, 0.08)
    area((0, -5, 2.2), (0, 0, 1.0), 2.4, 0.8, 26, (0.55, 0.72, 1.0))
    bruma((-2.2, -4.6, 0), (2.2, 6.7, 3.1), 0.006)
    camara((0, -4.35, 1.38), (0, 0.6, 1.20), 30, (0, -0.5, 1.0), 2.4)

{"armero": taller, "mercado": galeria}[CUAL]()
w = bpy.data.worlds.new("w"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.02, 0.025, 0.032, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.5; sc.world = w
c = sc.cycles; c.device = "CPU"; c.samples = MUESTRAS; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.015; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
c.max_bounces = 7; c.diffuse_bounces = 4; c.glossy_bounces = 4; c.volume_bounces = 1; c.sample_clamp_indirect = 6.0; c.use_light_tree = True
sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(os.environ.get("EXPO", "0.0"))
if os.environ.get("FRANJA"):          # franja horizontal con 12 px de solape para que el limpiador de ruido no marque la junta
    k, n = int(os.environ["FRANJA"]), int(os.environ.get("FRANJAS", "8")); s = 12 / RES[1]
    sc.render.use_border = True; sc.render.use_crop_to_border = False; sc.render.border_min_x, sc.render.border_max_x = 0, 1
    sc.render.border_min_y, sc.render.border_max_y = max(0, k / n - s), min(1, (k + 1) / n + s)
    sc.render.film_transparent = False
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.filepath = os.path.abspath(SALIDA)
bpy.ops.render.render(write_still=True)
print("ESCENA", CUAL, "lista")
