"""TERRENO BALDÍO de Extracción Vertical: la foto de cada cara (cerco de bloques, pilas de tablones, suelo), modelada en detalle y con su luz.
  python3 hornear_baldio.py bajar                                  → recursos/ (texturas y cielo de Poly Haven, CC0)
  blender -b -P hornear_baldio.py -- <parte> <partes> <muestras>   → salida/<cara>.png     (caras.json lo escribe tools/mapas/baldio.py del juego)
Cada cara se mira de frente con una cámara sin perspectiva. El pasto está puesto pero la cámara no lo ve: deja su sombra y su verde en el suelo, el cerco y las pilas."""
import json, math, os, random, sys
A = os.path.dirname(os.path.abspath(__file__)); R = A + "/recursos"; TEX = ["raw_plank_wall", "concrete_floor_worn_001", "withered_grass", "forrest_ground_01"]; CIELO = "kloofendal_48d_partly_cloudy_puresky"
if sys.argv[-1] == "bajar":
    import urllib.request as u
    g = lambda x: u.urlopen(u.Request(x, headers={"User-Agent": "prerender-tool/1.0"}), timeout=60).read(); os.makedirs(R, exist_ok=True)
    for t in TEX:
        j = json.loads(g("https://api.polyhaven.com/files/" + t))
        for k, n in (("Diffuse", "diff"), ("nor_gl", "nor")): open(f"{R}/{t}_{n}.jpg", "wb").write(g(j[k]["2k"]["jpg"]["url"]))
    open(f"{R}/cielo.hdr", "wb").write(g(json.loads(g("https://api.polyhaven.com/files/" + CIELO))["hdri"]["2k"]["hdr"]["url"])); print("LISTO"); sys.exit()
import bpy, numpy as np
from mathutils import Matrix, Vector
PARTE, PARTES, MUE = [int(x) for x in sys.argv[sys.argv.index("--") + 1:][:3]]; D = json.load(open(A + "/caras.json")); gb = lambda p: Vector((p[0], -p[2], p[1]))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; rnd = random.Random(5)
def img(n, color=True):
    i = bpy.data.images.load(f"{R}/{n}.jpg", check_existing=True); i.colorspace_settings.name = "sRGB" if color else "Non-Color"; return i
def material(n, tex, rug=0.9, relieve=0.6, extra=None):
    """uv = dónde de la foto · color «tono» = cada pieza un poco distinta · extra(nt, salida de color) para manchas"""
    m = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rug
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(tex + "_diff"); nn = nt.nodes.new("ShaderNodeTexImage"); nn.image = img(tex + "_nor", False); nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs[0].default_value = relieve
    nt.links.new(nn.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], b.inputs["Normal"]); at = nt.nodes.new("ShaderNodeVertexColor"); at.layer_name = "tono"
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; nt.links.new(t.outputs[0], mx.inputs[6]); nt.links.new(at.outputs[0], mx.inputs[7]); o = mx.outputs[2]
    if extra: o = extra(nt, o)
    nt.links.new(o, b.inputs["Base Color"]); return m
def nodo(nt, t, **k):
    n = nt.nodes.new(t)
    for q, v in k.items(): setattr(n, q, v)
    return n
def mancha(nt, o, escala, desde, hasta, color, fuerza, estira=(1, 1, 1), abajo=None):
    """Ruido grande en el mundo que tiñe; con «abajo» sólo cerca del suelo (metros)"""
    g = nodo(nt, "ShaderNodeNewGeometry"); mp = nodo(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = estira; nt.links.new(g.outputs["Position"], mp.inputs[0])
    r = nodo(nt, "ShaderNodeTexNoise"); r.inputs["Scale"].default_value = escala; r.inputs["Detail"].default_value = 8; r.inputs["Roughness"].default_value = 0.65; nt.links.new(mp.outputs[0], r.inputs["Vector"])
    c = nodo(nt, "ShaderNodeMapRange"); c.inputs[1].default_value = desde; c.inputs[2].default_value = hasta; c.inputs[4].default_value = fuerza; nt.links.new(r.outputs["Fac"], c.inputs[0]); f = c.outputs[0]
    if abajo:
        s = nodo(nt, "ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Position"], s.inputs[0]); h = nodo(nt, "ShaderNodeMapRange"); h.inputs[1].default_value = abajo; h.inputs[2].default_value = 0; nt.links.new(s.outputs[2], h.inputs[0])
        q = nodo(nt, "ShaderNodeMath", operation="MULTIPLY"); nt.links.new(f, q.inputs[0]); nt.links.new(h.outputs[0], q.inputs[1]); f = q.outputs[0]
    m = nodo(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MIX"); nt.links.new(f, m.inputs[0]); nt.links.new(o, m.inputs[6]); m.inputs[7].default_value = (*color, 1); return m.outputs[2]
def bloque_ex(nt, o):
    o = mancha(nt, o, 0.9, 0.50, 0.72, (0.075, 0.072, 0.062), 0.55, (1, 1, 0.16))                      # chorreaduras de lluvia
    o = mancha(nt, o, 7.0, 0.55, 0.80, (0.46, 0.43, 0.37), 0.30, (1, 1, 0.5))                                      # salitre
    o = mancha(nt, o, 2.2, 0.38, 0.62, (0.050, 0.062, 0.026), 0.80, abajo=0.75); return o               # verdín al pie
def suelo_ex(nt, o):
    t = nodo(nt, "ShaderNodeTexImage", image=img("forrest_ground_01_diff")); uv = nodo(nt, "ShaderNodeUVMap"); nt.links.new(uv.outputs[0], t.inputs[0]); g = nodo(nt, "ShaderNodeNewGeometry"); r = nodo(nt, "ShaderNodeTexNoise"); r.inputs["Scale"].default_value = 0.45; r.inputs["Detail"].default_value = 6
    nt.links.new(g.outputs["Position"], r.inputs["Vector"]); c = nodo(nt, "ShaderNodeMapRange"); c.inputs[1].default_value = 0.44; c.inputs[2].default_value = 0.58; nt.links.new(r.outputs["Fac"], c.inputs[0]); m = nodo(nt, "ShaderNodeMix", data_type="RGBA"); nt.links.new(c.outputs[0], m.inputs[0]); nt.links.new(o, m.inputs[6]); nt.links.new(t.outputs[0], m.inputs[7])
    return mancha(nt, m.outputs[2], 0.7, 0.50, 0.66, (0.13, 0.085, 0.045), 0.75)                         # tierra pelada
class Malla:
    def __init__(s): s.v, s.f, s.uv, s.c = [], [], [], []
    def caja(s, c, t, ejes, uvf, tono, bisel=0.0):
        """c centro, t tamaño (Blender) · ejes = giro 3×3 · uvf(cara 0…5, a, b) con a, b en metros · el bisel come las aristas para que la luz las marque"""
        x, y, z = (q / 2 for q in t); e = min(bisel, x * 0.4, y * 0.4, z * 0.4)
        for k, (n, a, b, ln, la, lb) in enumerate(((0, 1, 2, x, y, z), (1, 2, 0, y, z, x), (2, 0, 1, z, x, y))):
            for sg in (1, -1):
                q = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; q = q if sg > 0 else q[::-1]; i0 = len(s.v)
                for u, w in q: p = [0, 0, 0]; p[n] = sg * ln; p[a] = u * (la - e); p[b] = w * (lb - e); s.v.append(c + ejes @ Vector(p)); s.uv.append(uvf(k * 2 + (sg < 0), u * la, w * lb)); s.c.append(tono)
                s.f.append(list(range(i0, i0 + 4)))
        if e <= 0: return
        for n, a, b, ln, la, lb in ((0, 1, 2, x, y, z), (1, 2, 0, y, z, x), (2, 0, 1, z, x, y)):                 # chanfles a lo largo del eje b
            for sn in (1, -1):
                for sa in (1, -1):
                    i0 = len(s.v)
                    for (on, oa, w) in ((0, -e, -1), (-e, 0, -1), (-e, 0, 1), (0, -e, 1)): p = [0, 0, 0]; p[n] = sn * (ln + on); p[a] = sa * (la + oa); p[b] = w * (lb - e); s.v.append(c + ejes @ Vector(p)); s.uv.append(uvf(0, 0.0, w * lb)); s.c.append(tono)
                    s.f.append(list(range(i0, i0 + 4)) if sn * sa > 0 else list(range(i0 + 3, i0 - 1, -1)))
    def poner(s, n, m):
        me = bpy.data.meshes.new(n); me.from_pydata(s.v, [], s.f); uv = me.uv_layers.new(name="UVMap"); uv.data.foreach_set("uv", np.array([s.uv[i] for f in s.f for i in f], np.float32).ravel()); c = me.color_attributes.new("tono", "FLOAT_COLOR", "CORNER"); c.data.foreach_set("color", np.array([(*s.c[i], 1) for f in s.f for i in f], np.float32).ravel())
        me.materials.append(m); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); return o
I3 = Matrix.Identity(3); X, Z = 18.0, 12.0
# ---- CERCO: bloques de 40 × 20 trabados, junta hundida, cada uno apenas distinto
B, J = Malla(), Malla(); gris = lambda k: (k * 1.42, k * 1.33, k * 1.18)
def pared(p0, dx, largo):
    ej = Matrix((dx, Vector((0, 0, 1)).cross(dx), (0, 0, 1))).transposed(); J.caja(p0 + dx * largo / 2 + Vector((0, 0, 1.3)) + ej @ Vector((0, 0.1, 0)), (largo, 0.176, 2.6), ej, lambda k, a, b: (a / 1.5, b / 1.5), gris(0.62))
    for f in range(13):
        x = -0.2 if f % 2 else 0.0
        while x < largo - 0.01:
            a, b = max(x, 0) + 0.005, min(x + 0.4, largo) - 0.005; x += 0.4; ou, ov, k = rnd.random(), rnd.random(), rnd.uniform(0.72, 1.12) * (0.80 if rnd.random() < 0.05 else 1)
            B.caja(p0 + dx * (a + b) / 2 + Vector((0, 0, f * 0.2 + 0.1)) + ej @ Vector((0, 0.1 + rnd.uniform(-0.002, 0.002), 0)), (b - a, 0.2, 0.19), ej, lambda q, u, w: (ou + (u if q in (2, 3, 4, 5) else 0) / 1.6 + (w / 1.6 if q in (2, 3) else 0), ov + (u if q < 2 else w) / 1.6), gris(k), 0.005)
# el frente mira para adentro (−y local): se arranca de modo que el lote quede de ese lado
pared(gb((-X, 0, -Z)), Vector((1, 0, 0)), 36.0); pared(gb((X, 0, Z)), Vector((-1, 0, 0)), 36.0); pared(gb((X, 0, -Z)), Vector((0, -1, 0)), 24.0); pared(gb((-X, 0, Z)), Vector((0, 1, 0)), 24.0)
B.poner("bloques", material("bloque", "concrete_floor_worn_001", 0.95, 0.9, bloque_ex)); J.poner("junta", material("junta", "concrete_floor_worn_001", 1.0, 1.0, bloque_ex))
# ---- PILAS: camadas de tablones de pino de 5 cm con listones cada cuatro, puntas desparejas y dos zunchos
im = np.array(img("raw_plank_wall_diff").pixels[:], np.float32).reshape(*tuple(img("raw_plank_wall_diff").size)[::-1], 4)[..., :3].mean(2).mean(1); n = len(im); osc = im - np.convolve(np.r_[im[-60:], im, im[:60]], np.ones(121) / 121, "same")[60:-60]
bor = []
for i in np.argsort(osc):
    if osc[i] < -0.02 and all(abs(i - q) > n * 0.035 for q in bor): bor.append(int(i))
bor.sort(); FILA = [(a / n, b / n) for a, b in zip(bor, bor[1:]) if n * 0.035 < b - a < n * 0.09]; print("tablones en la foto:", len(FILA)); assert len(FILA) > 6
P, PU, ZU = Malla(), Malla(), Malla(); pilas = {}
for c in D["caras"]:
    if c[0][0] == "p" and c[0].endswith("t"): pilas[c[0][1:-1]] = (c[1][0] - 0.3, c[1][2] + c[4] / 2, c[4], c[1][1])
for k, (x, z, w, h) in pilas.items():
    c0 = gb((x, 0, z)); y = 0.0; ZU.caja(c0 + Vector((0, 0, h / 2 - 0.01)), (0.44, w - 0.16, h - 0.04), I3, lambda f, a, b: (0, 0), (0.05, 0.035, 0.022))      # adentro, oscuro: que no se vea para el otro lado
    ncap = round(h / 0.054); gr = h / ncap; i = 0
    while i < ncap:
        if i % 5 == 0:                                                 # listones atravesados
            for q in (-0.42, -0.14, 0.14, 0.42): u, v = rnd.random(), rnd.choice(FILA); P.caja(c0 + Vector((0, q * w + rnd.uniform(-0.03, 0.03), (i + 0.5) * gr)), (0.585, 0.06, gr * 0.96), I3, lambda f, a, b: (u + (a if f == 4 or f == 5 else b) * 0.5, v[0] + 0.01), (0.75, 0.72, 0.68), 0.003)
        else:
            for t in range(4):
                v = rnd.choice(FILA); u = rnd.random(); d = rnd.uniform(-0.012, 0.012); ls = w - rnd.uniform(0.0, 0.05); tn = rnd.uniform(0.82, 1.12); med = (v[0] + v[1]) / 2; an = v[1] - v[0]
                def uvf(f, a, b, u=u, med=med, an=an, ls=ls):
                    if f in (4, 5): return (u + b / 1.87, med + a / 0.148 * an * 0.84)                   # cara ancha: el tablón entero
                    if f in (0, 1): return (u + a / 1.87, med + b / 1.87)                              # canto
                    return (u + a * 0.12, med + b / 1.87)
                P.caja(c0 + Vector(((t - 1.5) * 0.149 + d * (0.35 if t in (0, 3) else 0.1), rnd.uniform(-1, 1) * (w - ls) / 2, (i + 0.5) * gr)), (0.142, ls, gr * 0.955), I3, uvf, (tn, tn * 0.985, tn * 0.95), 0.0035)
        i += 1
    for q in (-0.31, 0.31):                                            # zunchos de fleje negro
        for ex, tm in (((0.304, 0, h / 2), (0.003, 0.02, h)), ((-0.304, 0, h / 2), (0.003, 0.02, h)), ((0, 0, h + 0.001), (0.61, 0.02, 0.003))): ZU.caja(c0 + Vector((0, q * w, 0)) + Vector(ex), tm, I3, lambda f, a, b: (0, 0), (0.03, 0.03, 0.035))
def puntas(nt, o):                                                     # en las puntas, los anillos del árbol
    g = nodo(nt, "ShaderNodeNewGeometry"); s = nodo(nt, "ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Normal"], s.inputs[0]); ab = nodo(nt, "ShaderNodeMath", operation="ABSOLUTE"); nt.links.new(s.outputs[1], ab.inputs[0]); mr = nodo(nt, "ShaderNodeMapRange"); mr.inputs[1].default_value = 0.8; mr.inputs[2].default_value = 0.95; nt.links.new(ab.outputs[0], mr.inputs[0])
    w = nodo(nt, "ShaderNodeTexWave", wave_type="RINGS", rings_direction="Y"); w.inputs["Scale"].default_value = 28; w.inputs["Distortion"].default_value = 5; w.inputs["Detail"].default_value = 3; nt.links.new(g.outputs["Position"], w.inputs[0]); cr = nodo(nt, "ShaderNodeMix", data_type="RGBA"); nt.links.new(w.outputs[1], cr.inputs[0]); cr.inputs[6].default_value = (0.30, 0.17, 0.075, 1); cr.inputs[7].default_value = (0.50, 0.33, 0.17, 1)
    m = nodo(nt, "ShaderNodeMix", data_type="RGBA"); nt.links.new(mr.outputs[0], m.inputs[0]); nt.links.new(o, m.inputs[6]); nt.links.new(cr.outputs[2], m.inputs[7]); return mancha(nt, m.outputs[2], 1.3, 0.52, 0.72, (0.16, 0.14, 0.12), 0.45, abajo=1.0)      # agrisada donde junta humedad
P.poner("tablones", material("pino", "raw_plank_wall", 0.8, 0.5, puntas)); ZU.poner("zunchos", material("fleje", "concrete_floor_worn_001", 0.45, 0.0))
# ---- SUELO y PASTO (el pasto no lo ve la cámara)
G = Malla(); G.v = [Vector((-X - 1, -Z - 1, 0)), Vector((X + 1, -Z - 1, 0)), Vector((X + 1, Z + 1, 0)), Vector((-X - 1, Z + 1, 0))]; G.f = [[0, 1, 2, 3]]; G.uv = [(v.x / 2.0, v.y / 2.0) for v in G.v]; G.c = [(0.72, 0.66, 0.56)] * 4; G.poner("suelo", material("suelo", "withered_grass", 1.0, 1.0, suelo_ex))
def altura(x, z): return 0.80 if any(math.hypot((x - a) / c, (z - b) / d) < 1.02 for a, b, c, d in D["claros"]) else 1.72
v, f = [], []
for _ in range(int(36 * 24 * 5)):
    x, z = rnd.uniform(-X, X), rnd.uniform(-Z, Z); h = altura(x, z)
    if any(abs(x - a) < 0.42 and abs(z - b) < w / 2 + 0.12 for a, b, w, _h in pilas.values()): continue
    for q in range(9):
        g = rnd.uniform(0, 6.283); r = rnd.uniform(0.03, 0.24); p = gb((x + math.cos(g) * r, 0, z + math.sin(g) * r)); s = Vector((math.sin(g), math.cos(g), 0)) * 0.03; i = len(v); al = h * rnd.uniform(0.75, 1.1); ca = Vector((math.cos(g), -math.sin(g), 0)) * rnd.uniform(0.1, 0.4); v += [p - s, p + s, p + ca * 0.3 + Vector((0, 0, al * 0.55)) + s * 0.8, p + ca * 0.3 + Vector((0, 0, al * 0.55)) - s * 0.8, p + ca + Vector((0, 0, al))]; f += [[i, i + 1, i + 2, i + 3], [i + 3, i + 2, i + 4]]
me = bpy.data.meshes.new("pasto"); me.from_pydata(v, [], f); mp = bpy.data.materials.new("pasto"); mp.use_nodes = True; nt = mp.node_tree; nt.nodes.clear(); a = nt.nodes.new("ShaderNodeBsdfDiffuse"); a.inputs[0].default_value = (0.21, 0.23, 0.075, 1); b = nt.nodes.new("ShaderNodeBsdfTranslucent"); b.inputs[0].default_value = (0.26, 0.28, 0.08, 1); m = nt.nodes.new("ShaderNodeMixShader"); m.inputs[0].default_value = 0.45; o = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(a.outputs[0], m.inputs[1]); nt.links.new(b.outputs[0], m.inputs[2]); nt.links.new(m.outputs[0], o.inputs[0]); me.materials.append(mp); po = bpy.data.objects.new("pasto", me); sc.collection.objects.link(po); po.visible_camera = False
# ---- LUZ: el mismo cielo que se ve en el juego (Represa) y su sol
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; et = nt.nodes.new("ShaderNodeTexEnvironment"); hi = bpy.data.images.load(R + "/cielo.hdr"); et.image = hi; W, H = hi.size; L = np.array(hi.pixels[:], np.float32).reshape(H, W, 4)[..., :3].sum(2); j, i = np.unravel_index(L.argmax(), L.shape)
AZ, ALT = math.radians(200), math.radians(50); ds = gb((math.sin(AZ) * math.cos(ALT), math.sin(ALT), -math.cos(AZ) * math.cos(ALT))); fih = (0.5 - (i + 0.5) / W) * 2 * math.pi; mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, fih - math.atan2(ds.y, ds.x)); tc = nt.nodes.new("ShaderNodeTexCoord"); vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "MINIMUM"; vm.inputs[1].default_value = (8,) * 3
nt.links.new(tc.outputs["Generated"], mp.inputs[0]); nt.links.new(mp.outputs[0], et.inputs[0]); nt.links.new(et.outputs[0], vm.inputs[0]); nt.links.new(vm.outputs[0], nt.nodes["Background"].inputs[0]); nt.nodes["Background"].inputs[1].default_value = 1.45
ld = bpy.data.lights.new("sol", "SUN"); ld.energy = 3.7; ld.color = (1.0, 0.94, 0.84); ld.angle = math.radians(7); lo = bpy.data.objects.new("sol", ld); sc.collection.objects.link(lo); lo.rotation_euler = (-ds).to_track_quat("-Z", "Y").to_euler()
r = sc.render; r.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUE; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02; cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.max_bounces = 8; cy.seed = 3; cy.use_fast_gi = True; cy.fast_gi_method = "ADD"; w.light_settings.ao_factor = 0.38; w.light_settings.distance = 2.5
r.use_persistent_data = True; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = float(os.environ.get("EXPO", "0.35")); r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGB"; r.dither_intensity = 0
cd = bpy.data.cameras.new("c"); cd.type = "ORTHO"; cd.clip_start = 0.001; cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam; os.makedirs(A + "/salida", exist_ok=True)
carga = [0] * PARTES; mias = []
for c in sorted(D["caras"], key=lambda c: -c[8] * c[9]):
    k = carga.index(min(carga)); carga[k] += c[8] * c[9] + 20000
    if k == PARTE: mias.append(c)
for c in mias:
    i, o, d, b, an, al, _x, _y, pw, ph = c; d_, u_ = gb(d), -gb(b); n_ = d_.cross(u_); cen = gb(o) + d_ * an / 2 - u_ * al / 2 + n_ * 0.12
    cam.matrix_world = Matrix((d_, u_, n_)).transposed().to_4x4(); cam.location = cen; cd.ortho_scale = max(an, al) if an / al >= pw / ph or True else an; r.resolution_x, r.resolution_y, r.resolution_percentage = pw, ph, 100; r.pixel_aspect_x = 1; cd.clip_end = 0.6
    r.filepath = f"{A}/salida/{i}.png"; bpy.ops.render.render(write_still=True); print("CARA", i, pw, ph, flush=True)
print("LISTO", len(mias))
