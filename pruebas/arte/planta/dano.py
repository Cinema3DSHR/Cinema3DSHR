"""BLACK VEIL · DAÑO POR MATERIAL: renderiza las 16 marcas de bala (fondo transparente) que el juego pega sobre lo que se perfora. Una lámina de 4 × 4.
  0-2 vidrio · 3 pantalla · 4-5 madera · 6-7 cuero con espuma · 8-9 hormigón · 10-11 yeso · 12 chapa · 13 plástico · 14 tela · 15 ladrillo
Uso: blender -b -P dano.py -- <salida.png> [lado de cada celda]"""
import bpy, bmesh, sys, math, random
import numpy as np
from mathutils import Vector, noise
A = sys.argv[sys.argv.index("--") + 1:]; L = int(A[1]) if len(A) > 1 else 512
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; COL = sc.collection; sc.render.engine = "CYCLES"; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = L * 4; sc.render.image_settings.color_mode = "RGBA"; sc.render.filepath = A[0]; sc.view_settings.view_transform = "Standard"
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); COL.objects.link(c); sc.camera = c; c.data.type = "ORTHO"; c.data.ortho_scale = 8.0; c.location = (4, 4, 10)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; next(x for x in w.node_tree.nodes if x.type == "BACKGROUND").inputs[0].default_value = (.5, .5, .5, 1)
s = bpy.data.lights.new("s", "SUN"); s.energy = 2.6; s.angle = .15; o = bpy.data.objects.new("s", s); COL.objects.link(o); o.rotation_euler = (math.radians(-42), math.radians(-28), 0)
def mat(n, col, ru=.8, me=0.0, em=0.0, no=0.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = ru; b.inputs["Metallic"].default_value = me
    if em: b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = em
    if no:
        t = m.node_tree; x = t.nodes.new("ShaderNodeTexNoise"); x.inputs["Scale"].default_value = no; x.inputs["Detail"].default_value = 6; r = t.nodes.new("ShaderNodeMix"); r.data_type = "RGBA"; r.inputs[6].default_value = (*[v * .55 for v in col], 1); r.inputs[7].default_value = (*[min(1, v * 1.25) for v in col], 1); t.links.new(x.outputs[0], r.inputs[0]); t.links.new(r.outputs[2], b.inputs["Base Color"]); g = t.nodes.new("ShaderNodeTexCoord"); t.links.new(g.outputs["Object"], x.inputs[0])
        bu = t.nodes.new("ShaderNodeBump"); bu.inputs[0].default_value = .5; bu.inputs["Distance"].default_value = .03; t.links.new(x.outputs[0], bu.inputs["Height"]); t.links.new(bu.outputs[0], b.inputs["Normal"])
    return m
NEG = mat("negro", (.0005, .0005, .0005), 1)
def malla(n, v, f, m, suave=False):
    me = bpy.data.meshes.new(n); me.from_pydata(v, [], f); me.materials.append(m); o = bpy.data.objects.new(n, me); COL.objects.link(o)
    if suave: me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return o
def borde(R, am, n, sd, ex=1.0):
    """contorno irregular: n radios"""
    return [R * (1 + am * (noise.noise(Vector((math.cos(a) * 1.7 + sd, math.sin(a) * 1.7, sd))) * 1.3 + noise.noise(Vector((math.cos(a) * 6 + sd, math.sin(a) * 6, 3.1))) * .7)) for a in (math.tau * k / n for k in range(n))]
def anillos(x, y, perfil, m, n=96, sd=0.0, ex=(1, 1), suave=False, nombre="a", grumo=0.0):
    """superficie de revolución irregular: perfil = [(radio, irregularidad, altura)…] de adentro para afuera"""
    v, f = [], []
    for j, (R, am, z) in enumerate(perfil):
        for k, r in enumerate(borde(R, am, n, sd + j * .13)): a = math.tau * k / n; p = Vector((math.cos(a) * r * ex[0], math.sin(a) * r * ex[1], z)); p.z += grumo * noise.noise(p * 9 + Vector((sd, 0, 0))); v.append((x + p.x, y + p.y, p.z))
    for j in range(len(perfil) - 1):
        for k in range(n): a, b = j * n + k, j * n + (k + 1) % n; f.append((a, a + n, b + n, b))
    return malla(nombre, v, f, m, suave)
def disco(x, y, R, am, z, m, sd=0.0, ex=(1, 1)): r = borde(R, am, 64, sd); malla("d", [(x + math.cos(math.tau * k / 64) * q * ex[0], y + math.sin(math.tau * k / 64) * q * ex[1], z) for k, q in enumerate(r)], [tuple(range(64))], m)
def raja(x, y, a, r0, r1, g, m, z=0.0, tor=.25, paso=.05):
    """rajadura: cinta quebrada que se afina"""
    p = Vector((x + math.cos(a) * r0, y + math.sin(a) * r0)); d = a; v = []; n = max(2, int((r1 - r0) / paso)); f = []
    for i in range(n + 1):
        q = g * (1 - i / n) ** .7 + .0015; t = Vector((-math.sin(d), math.cos(d))); v += [(*(p + t * q), z), (*(p - t * q), z)]
        d = a + R.uniform(-tor, tor); p = p + Vector((math.cos(d), math.sin(d))) * paso
    for i in range(n): f.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    malla("raja", v, f, m); return p
def pua(p, d, l, g, m, al=.1):
    """astilla: pirámide larga"""
    d = Vector(d).normalized(); t = d.cross(Vector((0, 0, 1))).normalized() * g; u = Vector((0, 0, g * .7)); p = Vector(p); e = p + d * l + Vector((0, 0, al)); malla("pua", [tuple(p + t), tuple(p - t), tuple(p + u), tuple(e)], [(0, 1, 3), (1, 2, 3), (2, 0, 3), (0, 2, 1)], m)
def vidrio(x, y, sd, m, mb):
    global R; R = random.Random(sd); n = R.randint(11, 15); rad = [math.tau * (k + R.uniform(-.3, .3)) / n for k in range(n)]; lar = [R.uniform(.45, .95) for _ in rad]
    for a, l in zip(rad, lar): raja(x, y, a, .07, l, R.uniform(.006, .011), m, .0, .22)
    for an in (.15, .25, .38, .55):                      # cuerdas entre rayo y rayo
        for k in range(n):
            b = (k + 1) % n
            if R.random() < .82 - an * .75 and min(lar[k], lar[b]) > an: q = R.uniform(.9, 1.1) * an; p0 = Vector((math.cos(rad[k]), math.sin(rad[k]))) * q; p1 = Vector((math.cos(rad[b]), math.sin(rad[b]))) * q * R.uniform(.9, 1.1); d = p1 - p0; raja(x + p0.x, y + p0.y, math.atan2(d.y, d.x), 0, max(d.length, .06), .005, m, .0, .1)
    for k in range(70): a = R.uniform(0, math.tau); r = .075 + abs(R.gauss(0, .045)); q = R.uniform(.006, .022); g = R.uniform(0, 6); malla("m", [(x + math.cos(a) * r + math.cos(g + i * 2.1) * q, y + math.sin(a) * r + math.sin(g + i * 2.1) * q, .01 + R.uniform(0, .01)) for i in range(3)], [(0, 1, 2)], mb)       # vidrio molido
    disco(x, y, .062, .18, .03, NEG, sd)
BL = mat("v", (.80, .90, .95), .2, 0, .25); BL2 = mat("v2", (.95, 1, 1), .2, 0, .4)
for k in range(3): vidrio(1 + 2 * k, 7, 11 + k * 7, BL, BL2)
# pantalla: mancha negra de cristal líquido y líneas de color
R = random.Random(4); disco(7, 7, .46, .35, -.02, mat("lcd", (.01, .01, .015), .2), 9.0)
for k in range(9): yy = R.uniform(-.3, .3); z = R.uniform(.2, .8); malla("l", [(7 - z, 7 + yy, -.015), (7 + z, 7 + yy, -.015), (7 + z, 7 + yy + .012, -.015), (7 - z, 7 + yy + .012, -.015)], [(0, 1, 2, 3)], mat("c", R.choice([(.1, .9, .5), (.9, .1, .6), (.2, .4, 1), (.9, .9, .9)]), .5, 0, .6))
vidrio(7, 7, 51, BL, BL2)
# madera: se abre a lo largo de la veta
for k in range(2):
    x, y = 1 + 2 * k, 5; R = random.Random(70 + k); ma = mat("mad", (.52, .33, .17), .85, no=9); mc = mat("madc", (.68, .47, .27), .85, no=14); anillos(x, y, [(.10, .2, -.25), (.13, .25, -.06), (.24, .6, .0)], ma, sd=k * 3.3, ex=(1.9, .62), grumo=.03); disco(x, y, .115, .2, -.05, NEG, k, (1.25, .85))
    for i in range(46):
        s_ = R.choice((-1, 1)); yy = R.gauss(0, .085); pua((x + s_ * R.uniform(.05, .22), y + yy, -.01), (s_, R.uniform(-.14, .14), 0), R.uniform(.16, .62) * (1 - abs(yy) * 2), R.uniform(.006, .020), R.choice((ma, mc, mc)), R.uniform(.02, .16))
    for i in range(7): raja(x, y + R.uniform(-.1, .1), R.choice((0, math.pi)) + R.uniform(-.05, .05), .1, R.uniform(.5, .95), .006, NEG, -.005, .05)
# cuero: tajo en estrella, labios levantados y la espuma que se asoma
for k in range(2):
    x, y = 5 + 2 * k, 5; R = random.Random(90 + k); es = mat("esp", (.86, .76, .52), 1, no=30); es2 = mat("esp2", (.93, .88, .74), 1, no=30); n = 6 + k
    disco(x, y, .16, .3, -.03, mat("fondo", (.20, .15, .09), 1), k)
    for i in range(44):
        a = R.uniform(0, math.tau); r = abs(R.gauss(0, .11)) + .05; bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=R.uniform(.022, .060)); q = R.uniform(0, 9)
        for v in bm.verts: v.co *= 1 + .5 * noise.noise(v.co * 40 + Vector((q, 0, 0)))
        me = bpy.data.meshes.new("e"); bm.to_mesh(me); me.materials.append(R.choice((es, es2))); o = bpy.data.objects.new("e", me); COL.objects.link(o); o.location = (x + math.cos(a) * r, y + math.sin(a) * r, .0)
    for i in range(60): a = R.uniform(0, math.tau); r = R.uniform(.08, .2); pua((x + math.cos(a) * r, y + math.sin(a) * r, .02), (math.cos(a + R.uniform(-.8, .8)), math.sin(a + R.uniform(-.8, .8)), 0), R.uniform(.05, .17), .0035, es2, R.uniform(.0, .06))
    for i in range(n): a = math.tau * (i + R.uniform(-.25, .25)) / n; raja(x, y, a, .1, R.uniform(.25, .48), .018, mat("t", (.10, .07, .05), .9), .0, .15)
    disco(x, y, .05, .25, .09, NEG, k + 5)
# hormigón, yeso y ladrillo: cráter con lajas
def crater(x, y, sd, col, R0, fondo, grietas, hueco):
    """cuenco de lajas: cada laja es un plano inclinado propio; el borde es de tramos rectos, como piedra partida"""
    global R; R = random.Random(sd); m = mat("cr", col, .95, no=11); v, f = [], []; n = 120; NR = 44; nv = R.randint(11, 15); an = sorted(math.tau * (k + R.uniform(-.35, .35)) / nv for k in range(nv)); ra = [R0 * R.uniform(.72, 1.22) for _ in an]
    def bor(a):
        """radio del polígono en el ángulo a"""
        b = (a - an[0]) % math.tau + an[0]
        for k in range(nv):
            a0, a1 = an[k], an[(k + 1) % nv] + (math.tau if k == nv - 1 else 0)
            if a0 <= b <= a1 + 1e-6: p, q = Vector((math.cos(a0), math.sin(a0))) * ra[k], Vector((math.cos(a1), math.sin(a1))) * ra[(k + 1) % nv]; d = Vector((math.cos(a), math.sin(a))); e = q - p; return (p.x * e.y - p.y * e.x) / (d.x * e.y - d.y * e.x)
        return R0
    bo = [bor(math.tau * k / n) * (1 + .05 * noise.noise(Vector((k * .6, sd, 0)))) for k in range(n)]; pt = [(Vector((R.uniform(-1, 1), R.uniform(-1, 1))) * R0 * 1.3, R.uniform(-1, 1), Vector((R.uniform(-1, 1), R.uniform(-1, 1)))) for _ in range(46)]
    for j in range(NR + 1):
        for k in range(n):
            t = j / NR; r = bo[k] * t; a = math.tau * k / n; p = Vector((math.cos(a), math.sin(a))) * r; c_, h, g = min(pt, key=lambda q: (q[0] - p).length_squared); z = (-fondo * (1 - t ** 2.2) + (h * .055 + (p - c_).dot(g) * .32) + .012 * noise.noise(Vector((p.x * 30, p.y * 30, sd)))) * min(1, (1 - t) * 7 + .05); v.append((x + p.x, y + p.y, z))
    for j in range(NR):
        for k in range(n): a, b = j * n + k, j * n + (k + 1) % n; f.append((a, a + n, b + n, b))
    malla("cr", v, f, m); disco(x, y, hueco, .25, .02, NEG, sd)
    for i in range(grietas): a = math.tau * (i + R.uniform(-.3, .3)) / grietas; raja(x, y, a, bor(a % math.tau) * .97, R0 + R.uniform(.15, .50), .008, mat("g", [c_ * .25 for c_ in col], 1), -.005, .35)
    for i in range(26): a = R.uniform(0, math.tau); r = R0 * R.uniform(1.0, 1.5); q = R.uniform(.006, .020); g = R.uniform(0, 6); malla("m", [(x + math.cos(a) * r + math.cos(g + w_) * q, y + math.sin(a) * r + math.sin(g + w_) * q, .01) for w_ in (0, 1.9, 4.0)], [(0, 1, 2)], m)
for k in range(2): crater(1 + 2 * k, 3, 21 + k, (.52, .50, .47), .42, .22, 6, .075)
for k in range(2):
    x = 5 + 2 * k; crater(x, 3, 41 + k, (.86, .84, .79), .36, .13, 4, .13)
    pa = mat("carton", (.74, .68, .56), .95)                    # el cartón de la placa, rasgado hacia afuera
    for i in range(16): a = R.uniform(0, math.tau); r = .3 + R.uniform(-.06, .06); g = R.uniform(.02, .06); u = Vector((math.cos(a), math.sin(a), 0)); t = Vector((-u.y, u.x, 0)); p = Vector((x, 3, .005)) + u * r; malla("c", [tuple(p + t * g), tuple(p - t * g), tuple(p + u * R.uniform(.05, .14) + t * g * .3 + Vector((0, 0, .07)))], [(0, 1, 2)], pa)
# chapa: pintura saltada y el labio doblado hacia adentro
x, y = 1, 1; R = random.Random(5); ch = mat("ch", (.62, .62, .64), .32, .85); anillos(x, y, [(.27, .35, .0), (.34, .4, .0)], mat("pin", (.30, .29, .28), .7), sd=2, nombre="pin"); anillos(x, y, [(.10, .25, -.25), (.12, .22, -.05), (.17, .15, .03), (.23, .12, .012), (.30, .3, .001)], ch, sd=1.0, suave=True); disco(x, y, .115, .22, -.045, NEG, 1)
for i in range(9): pua((x + math.cos(i * .7) * .12, y + math.sin(i * .7) * .12, -.02), (-math.cos(i * .7), -math.sin(i * .7), 0), .05, .02, ch, -.02)
# plástico
x = 3; pl = mat("pl", (.83, .83, .83), .5, no=5); anillos(x, y, [(.10, .25, -.1), (.12, .25, .0), (.17, .45, .004)], pl, sd=4)
for i in range(11): raja(x, y, math.tau * (i + R.uniform(-.3, .3)) / 11, .1, R.uniform(.22, .5), .008, pl, .002, .2)
disco(x, y, .108, .25, -.01, NEG, 4)
# tela: agujero deshilachado
x = 5; te = mat("te", (.60, .57, .52), 1); disco(x, y, .15, .35, -.01, NEG, 6)
for i in range(150): a = R.uniform(0, math.tau); r = .15 + R.uniform(-.03, .05); b = a + math.pi * R.choice((0, 0, 1)) + R.uniform(-.9, .9); pua((x + math.cos(a) * r, y + math.sin(a) * r, 0), (math.cos(b), math.sin(b), 0), R.uniform(.05, .16), .004, te, R.uniform(0, .05))
crater(7, 1, 33, (.55, .26, .17), .40, .2, 3, .075)
bpy.ops.render.render(write_still=True); print("LISTO")
