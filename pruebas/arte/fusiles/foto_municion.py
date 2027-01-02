"""BLACK VEIL · foto de estudio de cada munición para la tienda (fondo transparente): el cartucho, la bala sola y cómo queda después de pegar en hueso.
Los perfiles salen del juego (tools/arte/exportar_municion.gd), así la foto es exactamente la bala que vuela.
  blender -b -P foto_municion.py -- <municiones.json> <carpeta de salida> <id> [<id> …]
Entorno: RES="1200,400"  MUESTRAS=128"""
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index("--") + 1:]
D, OUT, IDS = json.load(open(A[0])), A[1], A[2:]
RES = [int(x) for x in os.environ.get("RES", "1200,400").split(",")]
os.makedirs(OUT, exist_ok=True)
N = 144
def lin(c): return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def material():
    m = bpy.data.materials.new("m"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    c = nt.nodes.new("ShaderNodeVertexColor"); c.layer_name = "col"
    mr = nt.nodes.new("ShaderNodeVertexColor"); mr.layer_name = "mr"; sp = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(mr.outputs[0], sp.inputs[0]); nt.links.new(sp.outputs[0], b.inputs["Metallic"])
    se = nt.nodes.new("ShaderNodeMath"); se.operation = "MULTIPLY_ADD"; se.inputs[1].default_value = 0.45; se.inputs[2].default_value = 0.05; nt.links.new(sp.outputs[0], se.inputs[0]); nt.links.new(se.outputs[0], b.inputs["Specular IOR Level"])          # la pintura casi no brilla: la punta negra es NEGRA
    tc = nt.nodes.new("ShaderNodeTexCoord")
    # marcas finas del estirado (a lo largo), manoseo y alguna mancha: sin esto el metal parece de plástico
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (900, 900, 45); nt.links.new(tc.outputs["Object"], mp.inputs[0])
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Detail"].default_value = 5; nt.links.new(mp.outputs[0], n1.inputs["Vector"])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 260; n2.inputs["Detail"].default_value = 6; nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
    s1 = nt.nodes.new("ShaderNodeMath"); s1.operation = "MULTIPLY_ADD"; s1.inputs[1].default_value = 0.16; nt.links.new(n1.outputs[0], s1.inputs[0])
    s2 = nt.nodes.new("ShaderNodeMath"); s2.operation = "MULTIPLY_ADD"; s2.inputs[1].default_value = 0.22; s2.inputs[2].default_value = -0.19
    nt.links.new(n2.outputs[0], s2.inputs[0]); nt.links.new(s2.outputs[0], s1.inputs[2])
    s3 = nt.nodes.new("ShaderNodeMath"); s3.operation = "ADD"; nt.links.new(sp.outputs[1], s3.inputs[0]); nt.links.new(s1.outputs[0], s3.inputs[1]); nt.links.new(s3.outputs[0], b.inputs["Roughness"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["From Min"].default_value = 0.52; rr.inputs["From Max"].default_value = 0.78; rr.inputs["To Max"].default_value = 0.35
    nt.links.new(n2.outputs[0], rr.inputs[0]); nt.links.new(rr.outputs[0], mx.inputs[0]); nt.links.new(c.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (0.35, 0.25, 0.18, 1)
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.05; bp.inputs["Distance"].default_value = 0.0002
    nt.links.new(n1.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

def objeto(verts, caras, cols, mrs, mat, corte=30):
    me = bpy.data.meshes.new("m"); me.from_pydata(verts, [], caras); me.update()
    for nom, dat in (("col", cols), ("mr", mrs)):
        at = me.color_attributes.new(nom, "FLOAT_COLOR", "CORNER")
        at.data.foreach_set("color", [x for q in dat for x in q])
    me.materials.append(mat); o = bpy.data.objects.new("o", me); bpy.context.scene.collection.objects.link(o)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(corte))
    return o

def torno(per, mat):          # perfil en mm → a lo largo de +Z
    v, f, c, mr = [], [], [], []
    for p in per: v += [(p[1] * math.cos(math.tau * k / N) * .001, p[1] * math.sin(math.tau * k / N) * .001, p[0] * .001) for k in range(N)]
    for i in range(len(per) - 1):
        a, b = per[i], per[i + 1]
        if abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6: continue
        for k in range(N):
            f.append((i * N + k, i * N + (k + 1) % N, (i + 1) * N + (k + 1) % N, (i + 1) * N + k))
            for q in (a, a, b, b):
                q = a if a[2:5] != b[2:5] else q
                os_ = 0.45 + 0.55 * min(q[5], 1.0)          # lo que no es metal, más oscuro: con las luces de estudio se lavaba
                c.append((lin(q[2]) * os_, lin(q[3]) * os_, lin(q[4]) * os_, 1)); mr.append((q[5], q[6], 0, 1))
    return objeto(v, f, c, mr, mat)

def deformada(d, mat):
    v = [(d["v"][i] * .001, d["v"][i + 1] * .001, -d["v"][i + 2] * .001) for i in range(0, len(d["v"]), 3)]
    C = [d["c"][i:i + 4] for i in range(0, len(d["c"]), 4)]; I = d["i"]
    f = [tuple(I[i:i + 3]) for i in range(0, len(I), 3)]
    o = objeto(v, f, [(lin(C[k][0]), lin(C[k][1]), lin(C[k][2]), 1) for q in f for k in q], [(C[k][3], 0.34, 0, 1) for q in f for k in q], mat, 45)
    bpy.context.view_layer.objects.active = o; o.select_set(True)
    w = o.modifiers.new("w", "WELD"); w.merge_threshold = 0.00004
    s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 2
    t = bpy.data.textures.new("t", "CLOUDS"); t.noise_scale = 0.0016; dp = o.modifiers.new("d", "DISPLACE"); dp.texture = t; dp.strength = 0.00035 * float(d["cuanto"])          # abolladuras chicas
    return o

for ID in IDS:
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; mat = material(); E = D[ID]
    T, L, R = E["total"] * .001, E["largo"] * .001, E["reb"] * .0005
    W = max(T * 1.02 / 0.60, R * 2 / 0.20)                                  # el cartucho ocupa el 60 % del ancho; a la derecha, las dos balas
    H = W * RES[1] / RES[0]
    ti = math.radians(7)
    ca = Matrix.Translation((-W * 0.485 + T * 0.5, 0, 0)) @ Matrix.Rotation(math.radians(5), 4, "X") @ Matrix.Rotation(math.pi / 2 - ti, 4, "Y") @ Matrix.Translation((0, 0, -T / 2))
    torno(E["vaina"], mat).matrix_world = ca
    b = torno(E["bala"], mat); b.matrix_world = ca @ Matrix.Translation((0, 0, T - L))
    # bala sola y la misma bala después del hueso: paradas, inclinadas hacia la cámara para que se vea la punta
    esc = min(H * 0.86 / L, 1.7, W * 0.105 / (E["d"] * .001))
    for k, o in enumerate((torno(E["bala"], mat), deformada(E["despues"], mat))):
        ctr = Matrix.Translation((0, 0, -L / 2)) if k == 0 else Matrix.Identity(4)
        o.matrix_world = Matrix.Translation((W * (0.215 if k == 0 else 0.385), -R, 0)) @ Matrix.Rotation(math.radians(26), 4, "X") @ Matrix.Rotation(math.radians(6), 4, "Y") @ Matrix.Scale(esc, 4) @ ctr
    cam = bpy.data.cameras.new("c"); cam.lens = 135; cam.sensor_width = 36; cam.clip_start = .001; co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co
    dist = W * 135 / 36 * 1.03
    co.location = (0, -dist * math.cos(.10), dist * math.sin(.10)); co.rotation_euler = (math.radians(90) - .10, 0, 0)
    def caja(p, w, h, e, col):
        l = bpy.data.lights.new("l", "AREA"); l.shape = "RECTANGLE"; l.size = w * W; l.size_y = h * W; l.energy = e * W * W; l.color = col
        o = bpy.data.objects.new("l", l); sc.collection.objects.link(o); q = Vector(p) * W; o.location = q; o.rotation_euler = (-q).to_track_quat("-Z", "Y").to_euler()
    caja((0.0, -0.25, 0.75), 1.5, 0.16, 34, (1.0, .97, .92)); caja((-0.7, -0.9, 0.35), .55, .55, 17, (1.0, .93, .84))
    caja((0.75, -0.7, -0.35), .8, .25, 9, (.68, .84, 1.0)); caja((0.1, 0.85, 0.35), 1.6, .20, 34, (.70, .86, 1.0))
    w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs[0].default_value = (.05, .055, .065, 1)
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = int(os.environ.get("MUESTRAS", "128")); sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .015
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"; sc.cycles.max_bounces = 6
    sc.render.film_transparent = True; sc.render.resolution_x, sc.render.resolution_y = RES
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(os.environ.get("EXPO", "0.2"))
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.filepath = os.path.join(os.path.abspath(OUT), ID + ".png")
    bpy.ops.render.render(write_still=True); print("MUNICION", ID)
