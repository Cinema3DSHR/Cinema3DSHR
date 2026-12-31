"""BLACK VEIL · arte de la tienda y del progreso: los MALETINES abriéndose (fondo transparente, cuadro por cuadro), las CÁPSULAS y las fotos de las HABILIDADES.
  blender -b -P tienda.py -- <qué> <carpeta de salida> [geo de fusiles] [armados.json] [anatomia.glb]
qué: juego:<sandias|balas> · medalla:<1|2|3> (juegos.py) · creditos:<1|2|3> · maletin:<campo|tactico|coleccion>:<cuadro 0–15> · capsula:<fuego|veneno|electrica> · hab:<pulso|aire|apuntado|recarga|cerrojo|retroceso>
Entorno: ESCALA=1.0 (resolución) MUESTRAS=160. Todo se construye acá: no hay modelos ajenos salvo los fusiles y la anatomía del juego."""
import bpy, sys, os, json, math, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fusiles"))
A = sys.argv[sys.argv.index("--") + 1:]
QUE, OUT = A[0].split(":"), A[1]
GEO, ARM, ANAT = (A[2:] + ["", "", ""])[:3]
ESC, MUESTRAS = float(os.environ.get("ESCALA", "1")), int(os.environ.get("MUESTRAS", "160"))
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; col = sc.collection
random.seed(7)

def lin(h):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)

def mat(color, rug=.5, met=0., grano=0., esc=60., gasto=None, capa=0., anis=None):
    """Color liso con vida: grano en el relieve, manchas en la rugosidad y, si se pide, los cantos gastados (gasto = color de abajo)."""
    m = bpy.data.materials.new("m"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    c = (*lin(color), 1); b.inputs["Base Color"].default_value = c; b.inputs["Metallic"].default_value = met; b.inputs["Roughness"].default_value = rug
    b.inputs["Coat Weight"].default_value = capa; b.inputs["Coat Roughness"].default_value = .12
    tc = nt.nodes.new("ShaderNodeTexCoord"); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = esc; n.inputs["Detail"].default_value = 6
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = anis or (1, 1, 1); L(tc.outputs["Object"], mp.inputs[0]); L(mp.outputs[0], n.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = max(rug - .13, .04); r.inputs["To Max"].default_value = min(rug + .13, 1); r.inputs["From Min"].default_value = .3; r.inputs["From Max"].default_value = .7
    L(n.outputs[0], r.inputs[0]); L(r.outputs[0], b.inputs["Roughness"])
    if grano:
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = grano; bp.inputs["Distance"].default_value = .0006; g = nt.nodes.new("ShaderNodeTexNoise"); g.inputs["Scale"].default_value = 900; g.inputs["Detail"].default_value = 2
        L(tc.outputs["Object"], g.inputs["Vector"]); L(g.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    if gasto:
        n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 55; n2.inputs["Detail"].default_value = 10; n2.inputs["Roughness"].default_value = .72; L(tc.outputs["Object"], n2.inputs["Vector"])          # roces chicos y salteados
        k = nt.nodes.new("ShaderNodeMapRange"); k.inputs["From Min"].default_value = .60; k.inputs["From Max"].default_value = .72; k.inputs["To Max"].default_value = .55; L(n2.outputs[0], k.inputs[0])
        x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; L(k.outputs[0], x.inputs[0]); x.inputs[6].default_value = c; x.inputs[7].default_value = (*lin(gasto), 1); L(x.outputs[2], b.inputs["Base Color"])
    return m

def luz_mat(color, e):
    m = bpy.data.materials.new("l"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); em = nt.nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = (*lin(color), 1); em.inputs[1].default_value = e; nt.links.new(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0]); return m

def pon(me, m, padre=None, nombre="o"):
    o = bpy.data.objects.new(nombre, me); col.objects.link(o)
    if m: me.materials.append(m)
    if padre: o.parent = padre
    return o

def caja(c, t, m, padre=None, bisel=.003, seg=3, giro=None):
    me = bpy.data.meshes.new("c"); x, y, z = [q / 2 for q in t]
    me.from_pydata([(a, b, d) for a in (-x, x) for b in (-y, y) for d in (-z, z)], [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    o = pon(me, m, padre); o.location = c
    if giro: o.rotation_euler = giro
    if bisel:
        b = o.modifiers.new("b", "BEVEL"); b.width = bisel; b.segments = seg
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); w = o.modifiers.new("n", "WEIGHTED_NORMAL"); w.keep_sharp = True
    return o

def cil(c, r, h, m, eje="Z", padre=None, r2=None, n=64, bisel=0.):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if r2 is None else r2, depth=h); o = bpy.context.object; o.location = c
    o.rotation_euler = {"Z": (0, 0, 0), "X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0)}[eje]
    if m: o.data.materials.append(m)
    if bisel:
        b = o.modifiers.new("b", "BEVEL"); b.width = bisel; b.segments = 3; b.limit_method = "ANGLE"
    bpy.ops.object.shade_smooth_by_angle(angle=.7)
    if padre: o.parent = padre
    return o

def aro(c, R, r, m, eje="Z", padre=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=96, minor_segments=16); o = bpy.context.object; o.location = c
    o.rotation_euler = {"Z": (0, 0, 0), "X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0)}[eje]; o.data.materials.append(m); bpy.ops.object.shade_smooth()
    if padre: o.parent = padre
    return o

def torno(per, m, padre=None, n=96):
    v, f = [], []
    for z, r in per: v += [(r * math.cos(math.tau * k / n), r * math.sin(math.tau * k / n), z) for k in range(n)]
    for i in range(len(per) - 1): f += [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for k in range(n)]
    me = bpy.data.meshes.new("t"); me.from_pydata(v, [], f); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.set_sharp_from_angle(angle=math.radians(32)); return pon(me, m, padre)

def area(p, a, w, h, e, c="#ffffff", abre=None):
    l = bpy.data.lights.new("l", "AREA"); l.shape = "RECTANGLE"; l.size = w; l.size_y = h; l.energy = e; l.color = lin(c)
    if abre: l.spread = math.radians(abre)
    o = bpy.data.objects.new("l", l); col.objects.link(o); o.location = p; o.rotation_euler = (Vector(a) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); o.visible_camera = False; return o

def punto(p, e, c, r=.02):
    l = bpy.data.lights.new("p", "POINT"); l.energy = e; l.color = lin(c); l.shadow_soft_size = r; o = bpy.data.objects.new("p", l); col.objects.link(o); o.location = p; return o

def camara(p, a, lente, foco=None, f=4.0, giro=0.):
    c = bpy.data.cameras.new("c"); c.lens = lente; c.sensor_width = 36; c.clip_start = .002; o = bpy.data.objects.new("c", c); col.objects.link(o); o.location = p
    o.rotation_euler = ((Vector(a) - Vector(p)).to_track_quat("-Z", "Y") @ Matrix.Rotation(giro, 3, "Z").to_quaternion()).to_euler(); sc.camera = o
    if foco: c.dof.use_dof = True; c.dof.focus_distance = (Vector(foco) - Vector(p)).length; c.dof.aperture_fstop = f

def mundo(c, e=1.):
    w = bpy.data.worlds.new("w"); w.use_nodes = True; sc.world = w; w.node_tree.nodes["Background"].inputs[0].default_value = (*lin(c), 1); w.node_tree.nodes["Background"].inputs[1].default_value = e

def revelar(nombre, res, transparente, expo=0., look="AgX - Medium High Contrast"):
    r = sc.render; r.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .015; cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"
    cy.max_bounces = 8; cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False; cy.seed = 3
    r.film_transparent = transparente; r.resolution_x, r.resolution_y = [int(x * ESC) for x in res]; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = look; sc.view_settings.exposure = expo
    r.image_settings.file_format = "PNG"; r.image_settings.color_mode = "RGBA" if transparente else "RGB"; r.filepath = os.path.join(os.path.abspath(OUT), nombre + ".png"); bpy.ops.render.render(write_still=True); print("TIENDA", nombre)

# ─────────────────────────────────────────────── EL MALETÍN
TIPOS = {   # carcasa, metal, canto gastado, luz de adentro, energía, rugosidad del metal
    "campo": dict(caja="#4b5238", metal="#a8693a", gasto="#8a8f78", luz="#ffb070", e=1.0, rm=.34, rug=.62, capa=0.),
    "tactico": dict(caja="#23282e", metal="#c3c9d0", gasto="#8c959e", luz="#8fc8ff", e=1.5, rm=.22, rug=.46, capa=.15),
    "coleccion": dict(caja="#0b0b0d", metal="#d9a33a", gasto="#6a5527", luz="#ffcf62", e=2.4, rm=.17, rug=.24, capa=1.),
}
def maletin(tipo, cuadro):
    T = TIPOS[tipo]; W, D, H = .62, .42, .092          # ancho, fondo y alto de cada mitad
    car = mat(T["caja"], T["rug"], 0, .35, 22, T["gasto"], T["capa"]); me_ = mat(T["metal"], T["rm"], 1., .05, 120, None, 0, (1, 14, 1)); osc = mat("#0c0d0f", .55, .5)
    esp = mat("#0a0a0b", .96, 0, .8, 200); forro = mat("#141210" if tipo != "tactico" else "#0e1216", .9, 0, .6, 300)
    raiz = bpy.data.objects.new("r", None); col.objects.link(raiz)
    tapa = bpy.data.objects.new("t", None); col.objects.link(tapa); tapa.parent = raiz; tapa.location = (0, D / 2 - .004, H)
    t = max(0., min(1., (cuadro - 3) / 10.)); s = 1.70158 * .55; u = 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2 if t > 0 else 0          # sale rápido, se pasa un poco y vuelve
    tapa.rotation_euler = (-math.radians(112) * u, 0, 0)
    dt = Vector((0, -D / 2 + .004, -H))
    def media(arriba):
        P = tapa if arriba else raiz; off = dt if arriba else Vector(); s = 1 if arriba else -1; z0 = H
        # cáscara: cinco caras con espesor y cantos redondeados
        x, y, r = W / 2, D / 2, .022
        me = bpy.data.meshes.new("h"); zf = z0 + s * H
        v = [(a * x, b * y, z) for z in (z0, zf) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        me.from_pydata(v, [], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]); o = pon(me, car, P); o.location = off
        me.update(); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode="OBJECT"); o.select_set(False)
        b = o.modifiers.new("b", "BEVEL"); b.width = r; b.segments = 6; b.limit_method = "ANGLE"; b.angle_limit = math.radians(40); so = o.modifiers.new("s", "SOLIDIFY"); so.thickness = .007; so.offset = -1
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); w = o.modifiers.new("n", "WEIGHTED_NORMAL"); w.keep_sharp = True
        def C(c, tt, m, **k): q = caja(Vector(c) + off, tt, m, P, **k); return q
        # marco de metal en el labio
        for yy in (-1, 1): C((0, yy * (y - .002), z0 + s * .006), (W + .006 - .036, .011, .012), me_, bisel=.002)
        for xx in (-1, 1): C((xx * (x - .002), 0, z0 + s * .006), (.011, D + .006 - .036, .012), me_, bisel=.002)
        for xx in (-1, 1):
            for yy in (-1, 1): q = cil(Vector((xx * (x - .0165), yy * (y - .0165), z0 + s * .006)) + off, .0225, .012, me_, "Z", P, bisel=.002)
        # esquineras de metal remachadas
        for xx in (-1, 1):
            for yy in (-1, 1):
                C((xx * (x - .024), yy * (y - .024), zf - s * .026), (.056, .056, .056), me_, bisel=.020, seg=6)
                for a, b_ in ((-.030, .0), (.0, -.030)): pass
        # nervios a lo largo
        for i in (-1, 1): C((i * W * .27, 0, zf + s * .0005), (.030, D - .115, .007), car, bisel=.0034)
        for i in (-1, 1): C((i * W * .27, 0, zf + s * .0032), (.007, D - .135, .004), me_, bisel=.0018)
        # adentro: espuma con púas (abajo) y forro acolchado (tapa)
        C((0, 0, z0 + s * (H * .70)), (W - .018, D - .018, H * .50), esp if not arriba else forro, bisel=.004)
        if not arriba:
            me2 = bpy.data.meshes.new("p"); vv, ff = [], []; nx, ny = 26, 17
            for i in range(nx):
                for j in range(ny):
                    px, py = (i + .5) / nx * (W - .03) - (W - .03) / 2, (j + .5) / ny * (D - .03) - (D - .03) / 2; q = .0112; k0 = len(vv); zt = z0 - H * .45
                    dentro = abs(px) < W * .33 and abs(py) < D * .27
                    h_ = .014 if not dentro else .004
                    vv += [(px - q, py - q, zt), (px + q, py - q, zt), (px + q, py + q, zt), (px - q, py + q, zt), (px, py, zt + h_)]; ff += [(k0, k0 + 1, k0 + 4), (k0 + 1, k0 + 2, k0 + 4), (k0 + 2, k0 + 3, k0 + 4), (k0 + 3, k0, k0 + 4)]
            me2.from_pydata(vv, [], ff); q = pon(me2, esp, P); sb = q.modifiers.new("s", "SUBSURF"); sb.levels = sb.render_levels = 2; me2.polygons.foreach_set("use_smooth", [True] * len(ff))
            # la tira de luz del borde: lo que hace brillar la cara del que abre
            lm = luz_mat(T["luz"], 9. * T["e"] * max(t, .0) + .001)
            for yy in (-1, 1): C((0, yy * (y - .013), z0 - .016), (W - .07, .003, .005), lm, bisel=0)
            for xx in (-1, 1): C((xx * (x - .013), 0, z0 - .016), (.003, D - .07, .005), lm, bisel=0)
        else:
            for i in range(5): C((-.18 + .09 * i, 0, z0 + s * (H * .45 - .001)), (.0016, D - .05, .003), osc, bisel=0)          # costuras del forro
            for i in range(3): C((0, -.10 + .10 * i, z0 + s * (H * .45 - .001)), (W - .05, .0016, .003), osc, bisel=0)
        return zf, off
    media(False); zf, off = media(True)
    # el escudo en la tapa: la retícula en metal
    e0 = Vector((0, 0, zf + .0015)) + off
    cil(e0, .066, .005, osc, "Z", tapa, bisel=.0015); aro(e0 + Vector((0, 0, .003)), .060, .0036, me_, "Z", tapa); aro(e0 + Vector((0, 0, .003)), .026, .0020, me_, "Z", tapa); cil(e0 + Vector((0, 0, .004)), .0055, .004, me_, "Z", tapa, bisel=.001)
    for k in range(4):
        a = k * math.pi / 2; caja(e0 + Vector((math.cos(a) * .049, math.sin(a) * .049, .004)), (.034, .0042, .004), me_, tapa, .001, giro=(0, 0, a))
    # chapa numerada delante, manija y trabas
    ya = -D / 2
    for i in (-1, 1): caja((i * .072, ya - .010, H - .030), (.020, .022, .026), me_, raiz, .004)
    caja((0, ya - .032, H - .030), (.176, .020, .024), osc, raiz, .009, 6); caja((0, ya - .032, H - .030), (.120, .0225, .0265), mat("#17181a", .8, 0, .9, 400), raiz, .010, 6)
    for i in (-1, 1): caja((i * .080, ya - .021, H - .030), (.012, .030, .018), me_, raiz, .004)
    k = max(0., min(1., cuadro / 3.))
    for i in (-1, 1):
        caja((i * .205, ya - .004, H - .030), (.074, .010, .040), me_, raiz, .003); caja((i * .205, ya - .005, H + .026) , (.052, .008, .020), me_, None, .003).parent = tapa
        for o in [bpy.data.objects[-1]] if False else []: pass
        g = bpy.data.objects.new("g", None); col.objects.link(g); g.parent = raiz; g.location = (i * .205, ya - .011, H - .044); g.rotation_euler = (math.radians(82) * k, 0, 0)
        caja((0, -.0015, .034), (.050, .007, .070), me_, g, .003); caja((0, -.004, .062), (.034, .006, .010), osc, g, .002)
    for o in list(bpy.data.objects):          # la contra de la traba va pegada a la tapa: pasa a su marco
        if o.parent == tapa and o.type == "MESH" and abs(o.location.z - (H + .026)) < 1e-6: o.location = Vector(o.location) + off
    for i in range(3): cil((-.014 + .014 * i, ya - .006, H - .068), .0052, .008, osc, "Y", raiz, bisel=.001)          # la combinación
    raiz.rotation_euler = (0, 0, math.radians(-17))
    # piso que sólo recibe la sombra
    p = caja((0, 0, -.052), (6, 6, .1), mat("#808080", .9), None, 0); p.is_shadow_catcher = True
    if t > 0:
        area((0, .02, H - .02), (0, -.05, 1), .5, .3, 5.5 * T["e"] * t, T["luz"]); punto((0, -.02, H + .16), .9 * T["e"] * t, T["luz"], .08)
    area((-.2, -.6, 1.5), (0, 0, .1), 1.3, .22, 26, "#fff1dc"); area((-1.3, -1.0, .7), (0, 0, .1), .7, .7, 15, "#ffd9ae"); area((1.4, -.5, .5), (0, 0, .1), .25, 1.0, 13, "#9cc4ff"); area((.3, 1.3, .8), (0, 0, .15), 1.6, .2, 30, "#a9cdff"); area((0, -1.6, .35), (0, 0, .1), 1.4, .12, 6, "#ffffff")
    mundo("#1b1e24", .5); camara((0, -2.05, 1.12), (.012, .035, .200), 78)
    revelar("maletin_%s_%02d" % (tipo, cuadro), (880, 660), True, .15)

# ─────────────────────────────────────────────── LAS CÁPSULAS
QUIM = {"fuego": ("#ff5a12", "#ffc25a", "#b3401a"), "veneno": ("#54ff2a", "#d6ff7a", "#5b7d1f"), "electrica": ("#2a8cff", "#bfe6ff", "#3a5f8a")}
def capsula(cual):
    vivo, claro, marca = QUIM[cual]; la = mat("#b98a3e", .24, 1., .04, 140, None, 0, (1, 1, 8)); osc = mat("#101114", .42, .7, .1); an = mat(marca, .4, .3, .2, 60, "#c9c9c9")
    vi = bpy.data.materials.new("v"); vi.use_nodes = True; b = vi.node_tree.nodes["Principled BSDF"]; b.inputs["Transmission Weight"].default_value = 1; b.inputs["Roughness"].default_value = .03; b.inputs["IOR"].default_value = 1.35; b.inputs["Base Color"].default_value = (.97, .99, 1, 1)
    liq = bpy.data.materials.new("q"); liq.use_nodes = True; nt = liq.node_tree; nt.nodes.clear(); L = nt.links.new; em = nt.nodes.new("ShaderNodeEmission"); no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 95; no.inputs["Detail"].default_value = 7; no.inputs["Distortion"].default_value = 2.2
    tc = nt.nodes.new("ShaderNodeTexCoord"); L(tc.outputs["Object"], no.inputs["Vector"]); ra = nt.nodes.new("ShaderNodeValToRGB"); ra.color_ramp.elements[0].position = .36; ra.color_ramp.elements[0].color = (*[x * .04 for x in lin(vivo)], 1); ra.color_ramp.elements[1].position = .70; ra.color_ramp.elements[1].color = (*lin(claro), 1); e = ra.color_ramp.elements.new(.52); e.color = (*lin(vivo), 1)
    L(no.outputs[0], ra.inputs[0]); L(ra.outputs[0], em.inputs[0]); em.inputs[1].default_value = 1.05; L(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    def una(M):
        r = bpy.data.objects.new("r", None); col.objects.link(r); r.matrix_world = M; R = .015
        torno([(0, 0), (0, R * .95), (.0015, R * 1.06), (.0035, R * 1.06), (.0042, R * .92), (.0062, R * .92), (.0070, R), (.030, R), (.031, R * 1.02), (.0335, R * 1.02), (.0345, R * .9), (.0345, 0)], la, r)
        torno([(.0355, 0), (.0355, R * .80), (.060, R * .80), (.066, R * .66), (.071, R * .36), (.0730, 0)], liq, r)
        torno([(.0345, 0), (.0345, R * .955), (.062, R * .955), (.070, R * .80), (.0765, R * .46), (.0790, R * .12), (.0793, 0)], vi, r)
        torno([(.0340, R * .97), (.0340, R * 1.03), (.0395, R * 1.03), (.0395, R * .97)], osc, r)
        for k in range(4):          # jaula de acero que protege el vidrio
            a = k * math.pi / 2 + .3; o = caja((math.cos(a) * R * .99, math.sin(a) * R * .99, .0510), (.0016, .0030, .0240), osc, r, .0005, giro=(0, 0, a))
        torno([(.0610, R * .955), (.0610, R * 1.03), (.0635, R * 1.03), (.0640, R * .94)], osc, r)
        torno([(.0125, R * 1.004), (.0125, R * 1.012), (.0215, R * 1.012), (.0215, R * 1.004)], an, r)
        l = bpy.data.lights.new("p", "POINT"); l.energy = .055; l.color = lin(vivo); l.shadow_soft_size = .01; o = bpy.data.objects.new("p", l); col.objects.link(o); o.parent = r; o.location = (0, 0, .052)
    P = lambda x, y, z=0.: Matrix.Translation((x, y, z))
    una(P(-.079, -.006, .0163) @ Matrix.Rotation(math.radians(-6), 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y") @ Matrix.Rotation(.5, 4, "Z"))
    una(P(.030, .010) @ Matrix.Rotation(.9, 4, "Z")); una(P(.071, -.004) @ Matrix.Rotation(.2, 4, "Z"))
    p = caja((0, 0, -.05), (2, 2, .1), mat("#808080", .8), None, 0); p.is_shadow_catcher = True
    area((-.05, -.2, .35), (0, 0, .03), .4, .06, 1.7, "#fff0da"); area((-.35, -.25, .2), (0, 0, .03), .2, .2, .9, "#ffdcb4"); area((.35, .05, .15), (0, 0, .03), .08, .3, 1.1, "#9cc4ff"); area((0, .35, .2), (0, 0, .03), .5, .06, 1.6, "#a9cdff")
    mundo("#1b1e24", .4); camara((0, -.62, .150), (-.010, 0, .0395), 82)
    revelar("quim_" + cual, (1200, 400), True, .1)

# ─────────────────────────────────────────────── LAS HABILIDADES
def fondo(): mundo("#0b0d10", .5)
def telon(color, lado=0., e=1., lejos=2.5):
    """Detrás de todo, un resplandor suave: despega la figura del negro."""
    co = sc.camera; bpy.context.view_layer.update(); M = co.matrix_world; ej = -(M.to_3x3() @ Vector((0, 0, 1))); an = lejos * 36 / co.data.lens * 1.25
    bpy.ops.mesh.primitive_plane_add(size=1); o = bpy.context.object; o.matrix_world = Matrix.Translation(M.translation + ej * lejos) @ M.to_3x3().to_4x4() @ Matrix.Diagonal((an, an * .7, 1, 1))
    m = bpy.data.materials.new("t"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Location"].default_value = (-lado, -.05, 0); mp.inputs["Scale"].default_value = (2.1, 2.1, 1); L(tc.outputs["Object"], mp.inputs[0])
    g = nt.nodes.new("ShaderNodeTexGradient"); g.gradient_type = "SPHERICAL"; L(mp.outputs[0], g.inputs[0]); n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 2.6; n.inputs["Detail"].default_value = 5; L(tc.outputs["Object"], n.inputs["Vector"]); k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; L(g.outputs[0], k.inputs[0]); L(n.outputs[0], k.inputs[1])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (*lin(color), 1); q = nt.nodes.new("ShaderNodeMath"); q.operation = "MULTIPLY"; q.inputs[1].default_value = e; L(k.outputs[0], q.inputs[0]); L(q.outputs[0], em.inputs[1]); L(em.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0]); o.data.materials.append(m)
    o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
def fusil(rid, sin=("bipod",)):
    from armado import armar
    return armar(GEO, json.load(open(ARM)), rid, sin=sin)
def caj(obs):
    pts = [o.matrix_world @ Vector(c) for o in obs for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
def carne(o, rug=.28):
    for s in o.material_slots:
        m = s.material
        if m and m.use_nodes and "Principled BSDF" in m.node_tree.nodes:
            nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = rug; b.inputs["Metallic"].default_value = 0; b.inputs["Coat Weight"].default_value = .7; b.inputs["Coat Roughness"].default_value = .16
            b.inputs["Subsurface Weight"].default_value = .18; b.inputs["Subsurface Radius"].default_value = (.02, .006, .003); b.inputs["Subsurface Scale"].default_value = .25
            n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 70; n.inputs["Detail"].default_value = 6; tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], n.inputs["Vector"])
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .25; bp.inputs["Distance"].default_value = .002; nt.links.new(n.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
def anatomia(quiero, fuera=()):
    bpy.ops.import_scene.gltf(filepath=ANAT); r = []
    for o in list(bpy.data.objects):
        if o.type != "MESH": continue
        n = o.name.lower()
        if any(q in n for q in quiero) and not any(q in n for q in fuera): carne(o, .42 if any(h in n for h in ("costilla", "vértebra", "esternón", "clav", "escáp", "cartíl")) else .24); r.append(o)
        else: o.hide_render = True
    print("ANATOMIA", [o.name for o in r]); return r
RH = (960, 600)
def hab(cual):
    fondo()
    if cual in ("aire", "pulso"):
        if cual == "aire": r = anatomia(("costilla", "pulm", "tráquea", "traquea", "bronqu", "vértebra", "esternón", "clav", "escáp", "cartílago cost", "húmero", "corazón"), ())
        else: r = anatomia(("corazón", "aorta", "vena cava", "pulmonar", "costilla", "vértebra"), ("pulmón",))
        lo, hi = caj([o for o in r if ("pulm" if cual == "aire" else "coraz") in o.name.lower()] or r); c = (lo + hi) / 2; d = hi - lo; k = max(d.z, .12)
        if cual == "aire":          # los pulmones, encendidos: el aire que se aguanta
            for o in r:
                if "pulm" in o.name.lower():
                    for q in o.material_slots: b = q.material.node_tree.nodes["Principled BSDF"]; b.inputs["Emission Color"].default_value = (1, .10, .05, 1); b.inputs["Emission Strength"].default_value = .16
        s = -1          # la cámara va adelante (−Y en Blender, si el modelo mira a +Z en glTF)
        area(c + Vector((-1.6, s * 1.4, 1.2)), c, .9, .9, 7 if cual == "aire" else 4, "#ffd2a0"); area(c + Vector((1.5, s * .3, .3)), c, .25, 1.6, 9, "#ff3a22"); area(c + Vector((-1.2, -s * 1.1, .8)), c, .4, 1.6, 16, "#7fb2ff"); area(c + Vector((.3, s * 1.5, -1.2)), c, 1., .4, 1.6, "#ff7a50")
        dist = k * (4.3 if cual == "aire" else 4.4); camara(c + Vector((k * .45, s * dist, k * .10)), c + Vector((k * (.0), 0, 0)), 85, c + Vector((0, s * d.y * .5, 0)), 2.2)
        telon("#5a1510" if cual == "aire" else "#3b0d10", 0, .55 if cual == "aire" else .8, k * 9)
        return revelar("hab_" + cual, RH, False, .1, "AgX - High Contrast")
    rid = "accuracy_international_awm"
    if cual == "apuntado":
        r = fusil(rid); mi = [o for o in r if "scope" in o.name.lower() or "mira" in o.name.lower() or "optic" in o.name.lower()]; print("PIEZAS", sorted({o.name.split("__")[0] for o in r}))
        lo, hi = caj(mi or r); c = (lo + hi) / 2; f = Vector((c.x, hi.y, c.z))          # el objetivo mira a +Y
        area(f + Vector((-.5, .5, .5)), f, .7, .5, 11, "#ffb070"); area(f + Vector((.7, .0, .4)), f, .2, .9, 16, "#7fb2ff"); area(f + Vector((-.6, -.4, .5)), f, .2, .9, 14, "#ffd9ae"); area(f + Vector((0, -.2, .8)), f, .8, .2, 14, "#bcd6ff"); area(f + Vector((.5, .6, -.1)), f, .3, .3, 2.5, "#ff9a48")
        # lo que ve la lente: un atardecer con horizonte, reflejado en el vidrio
        for z0, z1, c, e in ((-.6, .02, "#1a1410", .6), (.02, .035, "#fff0c0", 4.), (.035, .16, "#ff8a30", 5.), (.16, .36, "#b0381c", 2.2), (.36, .8, "#27324e", 1.2)):
            q = caja(f + Vector((-.40, 1.1, (z0 + z1) / 2 - .19)), (2.6, .01, z1 - z0), luz_mat(c, e), None, 0); q.visible_camera = False; q.visible_diffuse = False
        vi = mat("#e8b9ff", .03, 1.); bpy.ops.mesh.primitive_uv_sphere_add(radius=.085, segments=128, ring_count=96); o = bpy.context.object; rl = (hi.x - lo.x) * .0 + .0275; o.location = f + Vector((0, -.0015 - .085, 0)); o.data.materials.append(vi); bpy.ops.object.shade_smooth()
        bm = o.data; import bmesh as bz; b_ = bz.new(); b_.from_mesh(bm); bz.ops.delete(b_, geom=[v for v in b_.verts if v.co.y < 0 or v.co.x ** 2 + v.co.z ** 2 > rl ** 2], context="VERTS"); b_.to_mesh(bm)
        camara(f + Vector((.17, .36, .055)), f + Vector((-.030, -.05, -.002)), 62, f, 6.5); telon("#1f3a5c", .15, .9); return revelar("hab_apuntado", RH, False, .3)
    if cual == "retroceso":
        r = fusil(rid); lo, hi = caj(r); b = Vector((0, hi.y, 0)); bo = [o for o in r if (o.matrix_world @ Vector(o.bound_box[6])).y > hi.y - .06]; l2, h2 = caj(bo); b = Vector(((l2.x + h2.x) / 2 if False else 0, hi.y, 0))
        ej = [o.matrix_world @ v.co for o in bo for v in o.data.vertices]; ej = [p for p in ej if p.y > hi.y - .03]; b.x = (min(p.x for p in ej) + max(p.x for p in ej)) / 2; b.z = (min(p.z for p in ej) + max(p.z for p in ej)) / 2
        # el fogonazo: lenguas de gas a los costados del freno y adelante
        m = bpy.data.materials.new("g"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new; v = nt.nodes.new("ShaderNodeVolumePrincipled"); tc = nt.nodes.new("ShaderNodeTexCoord"); no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 3.2; no.inputs["Detail"].default_value = 9; no.inputs["Distortion"].default_value = .8
        ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(tc.outputs["Object"], ln.inputs[0]); L(tc.outputs["Object"], no.inputs["Vector"]); q = nt.nodes.new("ShaderNodeMath"); q.operation = "SUBTRACT"; q.inputs[0].default_value = 1.02; L(ln.outputs[1], q.inputs[1]); w = nt.nodes.new("ShaderNodeMath"); w.operation = "MULTIPLY_ADD"; L(no.outputs[0], w.inputs[0]); w.inputs[1].default_value = 1.9; w.inputs[2].default_value = -1.05; a_ = nt.nodes.new("ShaderNodeMath"); a_.operation = "ADD"; L(q.outputs[0], a_.inputs[0]); L(w.outputs[0], a_.inputs[1])
        g = nt.nodes.new("ShaderNodeMapRange"); g.inputs["From Min"].default_value = .28; g.inputs["From Max"].default_value = 1.15; L(a_.outputs[0], g.inputs[0]); ra = nt.nodes.new("ShaderNodeValToRGB"); ra.color_ramp.elements[0].color = (.9, .10, .01, 1); ra.color_ramp.elements[1].color = (1, .82, .42, 1); ra.color_ramp.elements.new(.45).color = (1, .30, .04, 1); L(g.outputs[0], ra.inputs[0])
        em = nt.nodes.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.inputs[1].default_value = 190; L(g.outputs[0], em.inputs[0]); L(em.outputs[0], v.inputs["Emission Strength"]); L(ra.outputs[0], v.inputs["Emission Color"]); de = nt.nodes.new("ShaderNodeMath"); de.operation = "MULTIPLY"; de.inputs[1].default_value = 26; L(g.outputs[0], de.inputs[0]); L(de.outputs[0], v.inputs["Density"]); v.inputs["Color"].default_value = (.25, .22, .2, 1); L(v.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[1])
        for p, t, gi in ((b + Vector((0, .13, 0)), (.05, .15, .05), 0), (b + Vector((.105, -.035, .01)), (.13, .045, .055), .35), (b + Vector((-.105, -.035, .01)), (.13, .045, .055), -.35)):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=1); o = bpy.context.object; o.location = p; o.scale = t; o.rotation_euler = (0, 0, gi); o.data.materials.append(m)
        punto(b + Vector((0, .10, .03)), 9, "#ff8a30", .03); punto(b + Vector((.1, -.04, .03)), 4, "#ff8a30", .03)
        ch = luz_mat("#ffb050", 60)
        for i in range(70):
            a, q_ = random.uniform(-1, 1), random.uniform(-.7, .7); di = Vector((a, random.uniform(.2, 1.4), q_)).normalized(); r0 = random.uniform(.08, .42); o = caja(b + di * r0, (.0011, random.uniform(.004, .017), .0011), ch, None, 0); o.rotation_euler = di.to_track_quat("Y", "Z").to_euler()
        area(b + Vector((.2, -.8, .9)), b, .8, .3, 6, "#7fb2ff"); area(b + Vector((.9, -.3, .2)), b, .2, .8, 6, "#7fb2ff"); sc.cycles.volume_step_rate = .6
        camara(b + Vector((.62, .30, .17)), b + Vector((.0, .015, .0)), 60, b, 3.2); telon("#3a2415", .2, .8); return revelar("hab_retroceso", RH, False, 0)
    if cual == "cerrojo":
        r = fusil(rid); lo, hi = caj(r); print("PIEZAS", sorted({o.name.split("__")[0] for o in r}))
        ce = [o for o in r if "bolt" in o.name.lower() or "cerrojo" in o.name.lower()]; l2, h2 = caj(ce) if ce else (Vector((0, .0, .0)), Vector((.05, .12, .06)))
        p = Vector((.0, h2.y + .02 if ce else .1, h2.z if ce else .06))
        la = mat("#c79a4a", .2, 1., .05, 160, None, 0, (1, 1, 6)); hu = mat("#2a2622", .9)
        def vaina(M):
            q = bpy.data.objects.new("v", None); col.objects.link(q); q.matrix_world = M; R = .00745
            torno([(0, 0), (0, R * .5), (.0004, R * .52), (.0004, R * .93), (.0010, R), (.0026, R), (.0032, R * .86), (.0048, R * .86), (.0060, R * .985), (.052, R * .92), (.0565, R * .60), (.0692, R * .595), (.0692, R * .53), (.05, R * .52), (.05, 0)], la, q)
        vaina(Matrix.Translation(p + Vector((.085, -.012, .058))) @ Matrix.Rotation(.75, 4, "Y") @ Matrix.Rotation(.9, 4, "X"))
        area(p + Vector((.7, -.5, .6)), p, .7, .4, 12, "#ffcf96"); area(p + Vector((.2, .7, .5)), p, .2, .9, 14, "#7fb2ff"); area(p + Vector((-.5, 0, .6)), p, .3, .9, 11, "#ffe2bd"); area(p + Vector((.8, .2, -.1)), p, .15, .7, 4, "#ff9a48")
        camara(p + Vector((.40, .13, .20)), p + Vector((.022, -.018, .012)), 70, p + Vector((.06, -.01, .04)), 3.4); telon("#23405f", -.1, 1.); return revelar("hab_cerrojo", RH, False, .1)
    if cual == "recarga":
        import mathutils
        ac = mat("#34383d", .36, .85, .25, 45, "#8d9196"); la = mat("#c79a4a", .2, 1., .05, 160, None, 0, (1, 6, 1)); cu = mat("#b06a3e", .22, 1., .04, 160); ne = mat("#101113", .5, .4); ma = mat("#2b2622", .78, 0, .6, 30, "#5b5148")
        def cart(M, punta=cu):
            q = bpy.data.objects.new("v", None); col.objects.link(q); q.matrix_world = M; R = .00745
            torno([(0, 0), (0, R * .5), (.0004, R * .52), (.0004, R * .93), (.0010, R), (.0026, R), (.0032, R * .86), (.0048, R * .86), (.0060, R * .985), (.052, R * .92), (.0565, R * .60), (.0692, R * .595)], la, q)
            torno([(.068, R * .575), (.0725, R * .575), (.0790, R * .50), (.0850, R * .36), (.0905, R * .17), (.0930, R * .05), (.0932, 0)], punta, q)
        # el cargador parado en diagonal, con los cartuchos a la vista arriba
        q = bpy.data.objects.new("c", None); col.objects.link(q); q.matrix_world = Matrix.Translation((-.012, 0, -.015)) @ Matrix.Rotation(math.radians(24), 4, "Z") @ Matrix.Rotation(math.radians(-7), 4, "Y")
        caja((0, 0, .068), (.100, .0245, .084), ac, q, .003); caja((0, 0, .026), (.106, .029, .009), ne, q, .003)
        for i in range(4): caja((-.030 + .020 * i, 0, .066), (.0045, .0262, .056), ac, q, .0012)
        for yy in (-1, 1): caja((-.012, yy * .0112, .1135), (.074, .0022, .010), ac, q, .0008)
        caja((-.049, 0, .1135), (.004, .0245, .012), ac, q, .001)
        bpy.context.view_layer.update()
        for i, (dy, dz) in enumerate(((-.0036, .1155), (.0036, .1080))): cart(q.matrix_world @ Matrix.Translation((-.0460, dy, dz)) @ Matrix.Rotation(math.pi / 2, 4, "Y"), ne if i == 0 else cu)
        for x, y, a, pu in ((.095, -.045, .35, cu), (.120, -.018, .15, ne), (-.105, -.055, -2.5, cu), (.045, -.078, 2.9, cu), (-.09, .06, .9, cu)): cart(Matrix.Translation((x, y, .0076)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y"), pu)
        for x, y in ((.155, .035), (.176, .022), (.168, .050)): cart(Matrix.Translation((x, y, 0)))
        caja((0, 0, -.05), (3, 3, .1), ma, None, 0)
        area((-.5, -.5, .55), (0, 0, .05), .5, .3, 15, "#ffc98c"); area((.55, .15, .35), (0, 0, .06), .12, .6, 16, "#7fb2ff"); area((-.2, .6, .4), (0, 0, .08), .7, .12, 15, "#ffe0ba"); area((0, -.2, .9), (0, 0, 0), .4, .4, 1.4, "#ffffff")
        camara((.075, -.50, .20), (.022, 0, .048), 62, (.0, -.01, .10), 4.5); return revelar("hab_recarga", RH, False, .1)

# ─────────────────────────────────────────────── LA MESA: donde se abren
def mesa():
    pi = mat("#24272b", .34, .55, .5, 9, "#30343a", .25); pa = mat("#101215", .8, 0, .8, 5)
    caja((0, 0, -.05), (9, 9, .1), pi, None, 0); caja((0, 3.2, 1.5), (12, .2, 5), pa, None, 0)
    for x in (-2.6, -1.3, 0, 1.3, 2.6): caja((x, 3.08, 1.5), (.10, .10, 5), pi, None, .01); 
    for x in (-1.95, -.65, .65, 1.95): caja((x, 3.09, 1.55), (.9, .02, .012), luz_mat("#ffb060", 40), None, 0)
    for i in range(9): caja((0, -1.4 + .55 * i, .0004), (7, .004, .001), mat("#060607", .9), None, 0)
    for x in (-1.9, -.95, 0, .95, 1.9): caja((x, 0, .0004), (.004, 7, .001), mat("#060607", .9), None, 0)
    l = bpy.data.lights.new("f", "SPOT"); l.energy = 3200; l.color = lin("#ffe2b8"); l.spot_size = math.radians(64); l.spot_blend = .9; l.shadow_soft_size = .12; o = bpy.data.objects.new("f", l); col.objects.link(o); o.location = (0, -.1, 2.6)
    area((-2.6, .5, 1.2), (0, .3, 0), .2, 2, 30, "#7fb2ff"); area((2.6, .5, 1.2), (0, .3, 0), .2, 2, 30, "#7fb2ff")
    m = bpy.data.materials.new("b"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); v = nt.nodes.new("ShaderNodeVolumeScatter"); v.inputs["Density"].default_value = .016; v.inputs["Anisotropy"].default_value = .4; nt.links.new(v.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[1]); caja((0, .6, 1.4), (8, 5, 2.79), m, None, 0)
    mundo("#07080a", .6); camara((0, -2.05, 1.12), (0, .035, .200), 30); revelar("mesa", (1920, 864), False, 0)

# ─────────────────────────────────────────────── LOS CRÉDITOS (la moneda del juego, propia: aro de latón, cara negra y BV en relieve con una mira)
def moneda(M, mats, R=.020, h=.0036):
    lat, neg, rel = mats; r = bpy.data.objects.new("mo", None); col.objects.link(r); r.matrix_world = M
    torno([(.0007, 0), (.0007, R * .78), (0, R * .80), (0, R * .955), (.0004, R * .985), (h - .0004, R * .985), (h, R * .955), (h, R * .80), (h - .0007, R * .78), (h - .0007, 0)], lat, r)
    n = 72; v, f = [], []          # el canto, estriado
    for k in range(n * 2):
        a = math.tau * k / (n * 2); q = R if k % 2 else R * .982
        v += [(q * math.cos(a), q * math.sin(a), .0005), (q * math.cos(a), q * math.sin(a), h - .0005)]
    for k in range(n * 2): j = (k + 1) % (n * 2); f.append((k * 2, j * 2, j * 2 + 1, k * 2 + 1))
    me = bpy.data.meshes.new("e"); me.from_pydata(v, [], f); pon(me, lat, r)
    for z, cara in ((h - .00068, 1), (.00068, -1)):
        o = cil((0, 0, z), R * .775, .00012, neg, "Z", r)
        for k in range(4):          # los cuatro palos de la mira
            a = k * math.pi / 2; caja((math.cos(a) * R * .66, math.sin(a) * R * .66, z + cara * .0002), (R * .20, R * .035, .0005), rel, r, .0001, 1, (0, 0, a))
        o = aro((0, 0, z), R * .56, R * .016, rel, "Z", r); o.scale = (1, 1, .8)
        c = bpy.data.curves.new("t", "FONT"); c.body = "BV"; c.size = R * .72; c.extrude = .00035; c.bevel_depth = .00008; c.align_x = "CENTER"; c.align_y = "CENTER"; c.space_character = .92; c.offset = R * .012
        o = bpy.data.objects.new("t", c); col.objects.link(o); o.parent = r; o.location = (0, 0, z); c.materials.append(rel)
        if cara < 0: o.rotation_euler = (math.pi, 0, 0)

def creditos(n):
    mats = (mat("#c08a3a", .26, 1., .05, 90, "#6d4a1c"), mat("#101215", .42, .6, .25, 40, "#24272c"), mat("#e2b25a", .2, 1., .03, 80, "#a87a34")); h = .0036
    def pila(x, y, k, giro=0):
        for i in range(k): moneda(Matrix.Translation((x + random.uniform(-.0009, .0009), y + random.uniform(-.0009, .0009), i * h)) @ Matrix.Rotation(giro + random.uniform(-.5, .5) if i < k - 1 else giro, 4, "Z"), mats)
    def parada(x, y, z, inc, giro): moneda(Matrix.Translation((x, y, z)) @ Matrix.Rotation(giro, 4, "Z") @ Matrix.Rotation(inc, 4, "X") @ Matrix.Translation((0, 0, -h / 2)), mats)
    R = .020
    if n == 1: pila(-.012, .006, 3, .15); parada(.0155, -.006, .0182, 1.20, .35); ancho, alto, dist = .001, .015, .225
    elif n == 2: pila(-.034, .010, 7, .1); pila(.008, .016, 11, -.2); pila(.044, .004, 4, .3); parada(-.004, -.022, .0185, 1.24, -.12); ancho, alto, dist = .005, .016, .345
    else:
        for x, y, k, g in ((-.066, .020, 10, .2), (-.024, .028, 17, -.1), (.020, .030, 22, .15), (.062, .020, 13, -.3), (-.046, -.016, 6, .1), (.044, -.014, 8, .25)): pila(x, y, k, g)
        parada(.000, -.024, .0186, 1.22, .10); moneda(Matrix.Translation((.080, -.030, 0)) @ Matrix.Rotation(.4, 4, "Z"), mats); moneda(Matrix.Translation((-.084, -.026, 0)) @ Matrix.Rotation(-.3, 4, "Z"), mats); ancho, alto, dist = 0, .030, .60
    p = caja((0, 0, -.05), (2, 2, .1), mat("#808080", .8), None, 0); p.is_shadow_catcher = True
    area((-.12, -.30, .34), (0, 0, .02), .5, .10, 2.6, "#fff0da"); area((.10, -.42, .10), (0, 0, .02), .35, .22, 1.5, "#ffe9cc"); area((-.36, -.10, .14), (0, 0, .02), .10, .4, 1.3, "#ffd6a0"); area((.36, .06, .20), (0, 0, .02), .10, .4, 1.7, "#9cc4ff"); area((0, .36, .24), (0, 0, .02), .6, .08, 2.2, "#b8d4ff")
    mundo("#1b1e24", .5); camara((.02, -dist, dist * .44), (ancho, 0, alto), 85); revelar("creditos_%d" % n, (720, 540), True, .15)

if QUE[0] == "creditos": creditos(int(QUE[1]))
elif QUE[0] in ("juego", "medalla"): exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "juegos.py")).read())
elif QUE[0] == "mesa": mesa()
elif QUE[0] == "maletin": maletin(QUE[1], int(QUE[2]))
elif QUE[0] == "capsula": capsula(QUE[1])
else: hab(QUE[1])
