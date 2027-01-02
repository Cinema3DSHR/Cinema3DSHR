"""Escena de las torres (misma que tools/check/shots_torres.gd de Operaci-n-Nexus-1) en Blender, para la prueba «suelo + horizonte + fachada por separado».
Uso: blender -b -P torres.py -- <trabajo> <i> <salida.png> <muestras>
  trabajo: fachada (perspectiva desde el tirador, RGBA, mosaico i de 6x3) | suelo_lejos (cenital ortogonal, 3x3) | suelo_cerca (cenital, 3x3) | horizonte (panorama) | ref (escena completa desde el tirador)
Coordenadas: Godot (x, y arriba, z) -> Blender (x, -z, y): el frente queda en y = +150."""
import bpy, sys, math, os, random
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
TRABAJO, IDX, SALIDA, MUESTRAS = A[0], int(A[1]), A[2], int(A[3])
AQUI = os.path.dirname(os.path.abspath(__file__))
PISO, DIST, ANCHO, FONDO, PISOS = 3.5, 150.0, 24.0, 14.0, 3
OJOS = Vector((0.0, -2.0, 24.0))            # Godot (0, 24, 2)
HFOV_FACHADA = 11.5                          # grados (KEEP_WIDTH)
TILE, MARGEN = 1024, 16

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
objs = {"edificio": [], "suelo": [], "montes": []}

def g2b(p):                                  # (x, y, z) Godot -> Blender
    return Vector((p[0], -p[2], p[1]))

_mats = {}
def tex_mat(nombre, tam, tinte=(1, 1, 1), rough=None, metal=0.0):
    k = (nombre, tam, tuple(tinte), rough, metal)
    if k in _mats: return _mats[k]
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / tam,) * 3
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    def img(sufijo, nc):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(os.path.join(AQUI, "texturas", f"{nombre}_{sufijo}.jpg"))
        n.image.colorspace_settings.name = nc; n.projection = "BOX"; n.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], n.inputs["Vector"]); return n
    c = img("Color", "sRGB"); r = img("Roughness", "Non-Color"); nn = img("NormalGL", "Non-Color")
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0
    mix.inputs[7].default_value = (*tinte, 1.0)
    nt.links.new(c.outputs["Color"], mix.inputs[6]); nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    nmap = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(nn.outputs["Color"], nmap.inputs["Color"]); nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    if nombre in ("pasto", "asfalto"):      # piso mate total: sin brillo dependiente del ángulo (la foto se proyecta luego desde otras cámaras)
        bsdf.inputs["Roughness"].default_value = 1.0
    else:
        nt.links.new(r.outputs["Color"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Specular IOR Level"].default_value = (0.0 if nombre in ("pasto", "asfalto") else 0.04) if metal < 0.1 else 0.5      # sin brillo rasante del cielo (como en Godot)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"]); _mats[k] = m; return m

def color_mat(c, rough=0.7, emi=0.0, metal=0.0, alfa=1.0):
    m = bpy.data.materials.new("c"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = 0.04 if metal < 0.1 else 0.5
    if emi > 0:
        b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emi
    if alfa < 1:
        b.inputs["Alpha"].default_value = alfa
    return m

def caja(p, s, mat, grupo="edificio"):
    bpy.ops.mesh.primitive_cube_add(size=1, location=g2b(p)); o = bpy.context.active_object
    o.scale = (s[0], s[2], s[1]); o.data.materials.append(mat); objs[grupo].append(o); return o

def oficina(y0, zf):
    cz = zf - FONDO / 2
    alfombra = tex_mat("alfombra", 1.5, (0.75, 0.78, 0.85)); madera = tex_mat("madera", 1.0)
    gris = tex_mat("revoque", 2.0, (0.95, 0.95, 0.93)); silla = color_mat((0.12, 0.13, 0.15), 0.7)
    pant = color_mat((0.35, 0.65, 1.0), 0.3, 1.0); luz = color_mat((1.0, 0.96, 0.85), 0.5, 12.0)
    caja((0, y0 + 0.02, cz), (ANCHO - 0.5, 0.04, FONDO - 0.2), alfombra)
    caja((0, y0 + PISO - 0.05, cz), (ANCHO - 0.5, 0.1, FONDO - 0.2), gris)
    for fila in range(3):
        for k in range(5):
            caja((-ANCHO / 2 + 2.6 + k * 4.7, y0 + PISO - 0.12, zf - 2.5 - fila * 4.2), (1.6, 0.04, 0.6), luz)
    for k in range(8):
        x = -ANCHO / 2 + 1.6 + k * 3.0
        caja((x, y0 + 0.74, zf - 1.5), (1.6, 0.05, 0.8), madera)
        caja((x - 0.7, y0 + 0.37, zf - 1.5), (0.05, 0.74, 0.7), gris); caja((x + 0.7, y0 + 0.37, zf - 1.5), (0.05, 0.74, 0.7), gris)
        caja((x, y0 + 1.05, zf - 1.15), (0.55, 0.32, 0.03), pant)
        caja((x, y0 + 0.5, zf - 2.2), (0.5, 0.06, 0.5), silla); caja((x, y0 + 0.9, zf - 2.45), (0.5, 0.7, 0.06), silla)
    for k in range(4):
        x2 = -ANCHO / 2 + 3.0 + k * 6.0
        caja((x2, y0 + 0.74, zf - 6.0), (1.8, 0.05, 0.9), madera); caja((x2, y0 + 1.05, zf - 5.6), (0.6, 0.34, 0.03), pant)
    for k in range(3):
        caja((-ANCHO / 2 + 6.0 + k * 6.0, y0 + 1.1, zf - 4.0), (0.06, 2.2, 3.0), tex_mat("revoque", 2.0, (0.9, 0.95, 1.0)))
    for k in range(5):
        caja((-ANCHO / 2 + 2.0 + k * 4.6, y0 + 1.0, zf - FONDO + 0.5), (1.2, 2.0, 0.5), tex_mat("metal", 1.0, (0.85, 0.88, 0.92), None, 0.6))
    caja((0, y0 + PISO / 2, zf - FONDO + 0.1), (ANCHO - 0.5, PISO, 0.2), gris)
    for x in (-ANCHO / 2 + 0.15, ANCHO / 2 - 0.15):
        caja((x, y0 + PISO / 2, cz), (0.3, PISO, FONDO), tex_mat("revoque", 2.5, (0.92, 0.92, 0.9)))

def construir():
    zf = -DIST
    horm = tex_mat("hormigon", 2.0); marco = tex_mat("metal", 0.8, (0.25, 0.27, 0.30), None, 0.7)
    vidrio = bpy.data.materials.new("vidrio"); vidrio.use_nodes = True; vn = vidrio.node_tree; vn.nodes.clear()
    o = vn.nodes.new("ShaderNodeOutputMaterial"); gl = vn.nodes.new("ShaderNodeBsdfGlass"); gl.inputs["Color"].default_value = (0.75, 0.9, 0.95, 1)
    gl.inputs["Roughness"].default_value = 0.02; gl.inputs["IOR"].default_value = 1.05
    tr = vn.nodes.new("ShaderNodeBsdfTransparent"); mx = vn.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.35
    vn.links.new(tr.outputs[0], mx.inputs[1]); vn.links.new(gl.outputs[0], mx.inputs[2]); vn.links.new(mx.outputs[0], o.inputs["Surface"])
    for p in range(PISOS):
        y0 = p * PISO
        caja((0, y0 - 0.15, zf - FONDO / 2), (ANCHO, 0.3, FONDO), horm)
        oficina(y0, zf)
        for k in range(9): caja((-ANCHO / 2 + k * 3.0, y0 + PISO / 2, zf), (0.12, PISO, 0.2), marco)
        caja((0, y0 + 0.9, zf), (ANCHO, 0.08, 0.2), marco); caja((0, y0 + 0.2, zf), (ANCHO, 0.4, 0.22), horm)
        caja((0, y0 + PISO - 0.15, zf), (ANCHO, 0.3, 0.24), horm)
        caja((0, y0 + 0.4 + (PISO - 0.7) / 2, zf + 0.01), (ANCHO - 0.2, PISO - 0.7, 0.03), vidrio)
    caja((0, PISOS * PISO + 0.15, zf - FONDO / 2), (ANCHO, 0.3, FONDO), horm); caja((0, PISOS * PISO + 0.6, zf), (ANCHO, 0.9, 0.25), horm)
    eq = tex_mat("metal", 1.2, (0.8, 0.84, 0.88), None, 0.5)
    caja((-6, PISOS * PISO + 1.1, zf - 7), (3.0, 1.6, 2.4), eq); caja((5, PISOS * PISO + 1.0, zf - 8), (2.4, 1.4, 2.0), eq)
    # suelo: pasto + calle de asfalto (Godot: 4000x2400 y 40x400, centrados en z = -75)
    caja((0, -0.25, -DIST / 2), (4000, 0.5, 2400), tex_mat("pasto", 3.0), "suelo")
    caja((0, -0.2, -DIST / 2), (40, 0.5, 400), tex_mat("asfalto", 4.0), "suelo")
    # montañas: tres cortinas (mismas distancias que en Godot)
    for z, alto, col, sem in ((-380.0, 14.0, (0.30, 0.38, 0.32), 1), (-520.0, 26.0, (0.40, 0.48, 0.55), 2), (-700.0, 40.0, (0.58, 0.66, 0.76), 3)):
        rnd = random.Random(sem * 17); fases = [(rnd.uniform(0, 6.28), rnd.uniform(0.6, 1.6)) for _ in range(6)]
        def h(x):
            v = sum(math.sin(x * 0.0035 * 2 * math.pi * f * (i + 1) / 2.2 + ph) / (i + 1) for i, (ph, f) in enumerate(fases))
            return alto * (0.25 + 0.75 * min(1.0, abs(v) / 1.4)) * 1.9
        n = 240; verts = []; faces = []
        for i in range(n + 1):
            x = -1800 + 3600 * i / n; verts += [(x, -z, -5), (x, -z, h(x))]
        for i in range(n): faces.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
        me = bpy.data.meshes.new("monte"); me.from_pydata(verts, [], faces); me.update()
        o = bpy.data.objects.new("monte", me); sc.collection.objects.link(o); o.data.materials.append(color_mat(col, 1.0)); objs["montes"].append(o)

def cielo_y_sol():
    w = bpy.data.worlds.new("w"); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    sk = nt.nodes.new("ShaderNodeTexSky"); sk.sky_type = "NISHITA"; sk.sun_elevation = math.radians(38); sk.sun_rotation = math.radians(180 + 25)
    sk.sun_disc = False; sk.air_density = 1.2; sk.dust_density = 0.2
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs[1].default_value = 0.55
    lp = nt.nodes.new("ShaderNodeLightPath"); mt = nt.nodes.new("ShaderNodeMath"); mt.operation = "MULTIPLY_ADD"
    mt.inputs[1].default_value = -0.38; mt.inputs[2].default_value = 0.55; nt.links.new(lp.outputs["Is Camera Ray"], mt.inputs[0]); nt.links.new(mt.outputs[0], bg.inputs[1])   # el cielo que se VE es más oscuro que el que ilumina
    o = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sk.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0]); sc.world = w
    # sol explícito: la misma dirección que el DirectionalLight3D de Godot (rotación -38°, 25°; detrás del tirador)
    ld = bpy.data.lights.new("sol", "SUN"); ld.energy = 3.0; ld.angle = math.radians(0.6)
    so = bpy.data.objects.new("sol", ld); sc.collection.objects.link(so)
    so.rotation_euler = Vector((-0.333, 0.714, -0.616)).to_track_quat("-Z", "Y").to_euler()

def ocultar(grupos_ocultos_camara):
    for g, lst in objs.items():
        for o in lst:
            o.visible_camera = g not in grupos_ocultos_camara

def camara_persp(pos, mira, hfov, ancho, alto, desplaza=(0, 0), nombre="cam"):
    cd = bpy.data.cameras.new(nombre); cd.sensor_fit = "HORIZONTAL"; cd.lens_unit = "FOV"; cd.angle = math.radians(hfov)
    cd.shift_x, cd.shift_y = desplaza; cd.clip_start = 1.0; cd.clip_end = 6000.0
    c = bpy.data.objects.new(nombre, cd); sc.collection.objects.link(c); c.location = pos
    c.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler(); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = ancho, alto; return c

def configurar(muestras, transparente=False):
    r = sc.render; r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = muestras; sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.05; sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.max_bounces = 6; sc.cycles.seed = 7
    sc.cycles.film_exposure = 1.0 if hasattr(sc.cycles, "film_exposure") else 0
    r.film_transparent = transparente; r.resolution_percentage = 100
    sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -0.3; sc.view_settings.look = "None"
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA" if transparente else "RGB"; r.image_settings.color_depth = "8"
    r.filepath = SALIDA
    if os.environ.get("TORRES_BAJA"): r.resolution_percentage = int(os.environ["TORRES_BAJA"]); sc.cycles.samples = 12

construir(); cielo_y_sol()
def ventana(W, H, cols, hfov, mira, idx):
    """Mosaico idx (de cols columnas) de una imagen completa W x H en perspectiva desde el tirador (subventana por desplazamiento del sensor)."""
    col, fila = idx % cols, idx // cols
    camara_persp(OJOS, mira, hfov, TILE + 2 * MARGEN, TILE + 2 * MARGEN)
    cx = (col * TILE + TILE / 2) - W / 2; cy = H / 2 - (fila * TILE + TILE / 2)
    tw = 2 * math.tan(math.radians(hfov) / 2); tt = (TILE + 2 * MARGEN) / W * tw
    cam = sc.camera.data; cam.angle = 2 * math.atan(tt / 2); cam.shift_x = (cx / W) * tw / tt; cam.shift_y = (cy / W) * tw / tt

if TRABAJO == "fachada":
    ocultar({"suelo", "montes"}); configurar(MUESTRAS, True)
    ventana(6144, 3072, 6, HFOV_FACHADA, Vector((0.0, DIST + 7.0, 5.25)), IDX)
elif TRABAJO == "piso_medio":      # todo el piso (pasto + calle) desde el tirador, transparente donde no hay piso
    ocultar({"edificio", "montes"}); configurar(MUESTRAS, True)
    ventana(4096, 3072, 4, 70.0, g2b((0, 0, -170.0)), IDX)
elif TRABAJO == "piso_fino":       # detalle fino del piso desde el tirador (ventana de 30°)
    ocultar({"edificio", "montes"}); configurar(MUESTRAS, True)
    ventana(6144, 3072, 6, 30.0, g2b((0, 0, -135.0)), IDX)
elif TRABAJO == "horizonte":
    ocultar({"edificio", "suelo"}); configurar(MUESTRAS, False)
    # panorama equirrectangular: long ±70°, lat -7°..+20° a 40 px/grado (el mismo rango que usa Godot)
    ocultar({"edificio"})
    cd = bpy.data.cameras.new("h"); cd.type = "PANO"; cd.panorama_type = "EQUIRECTANGULAR"
    cd.latitude_min, cd.latitude_max = math.radians(-7), math.radians(20); cd.longitude_min, cd.longitude_max = math.radians(-70), math.radians(70)
    cd.clip_end = 8000.0
    c = bpy.data.objects.new("h", cd); sc.collection.objects.link(c); c.location = OJOS; c.rotation_euler = (math.radians(90), 0, 0); sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y = 5600, 1080
    # el suelo lejano también entra en el panorama (más allá de lo que cubre el suelo cenital)
    for o in objs["suelo"]: o.visible_camera = True
    for o in objs["edificio"]: o.visible_camera = False
elif TRABAJO == "ref":
    ocultar(set()); configurar(MUESTRAS, False)
    c = camara_persp(OJOS, g2b((0, 7.0, -DIST)), 32.0, 1600, 720)
else:
    raise SystemExit("trabajo desconocido")
bpy.ops.render.render(write_still=True)
print("LISTO", TRABAJO, IDX, SALIDA)
