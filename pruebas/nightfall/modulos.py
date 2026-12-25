"""NIGHTFALL LAB · los seis módulos de la planta de prueba, en Blender. Coordenadas del juego (x a lo largo, y arriba, z hacia adentro; z = 0 es la fachada).
Cada módulo es dueño de su mitad de pared (6 cm). La puerta de la oficina va en x 1,375–2,375 y la del archivo y el hall en x 4,9–5,9 de cada tramo de 7,5 m."""
import bpy, bmesh, json, math, os, random
from mathutils import Matrix, Vector
REC = os.environ.get("REC", "rec"); ALTO = 3.0; G = 0.06; PH = 2.1; PN = (1.375, 2.375); PS = (4.9, 5.9)
TAM = json.load(open(os.path.join(REC, "tam.json")))
# --- materiales: t = textura de Poly Haven, c = color liso, p = dibujo de pintar.py; e = cuánto brilla con cada luz (lámparas, ventana, emergencia, pasillo)
M = {
    "alfombra": dict(t="poly_wool_herringbone", tinte=(.34, .42, .56), sat=.2, placa=.5), "pared": dict(t="beige_wall_001", tinte=(1.0, 1.04, 1.1), sat=.35), "pared_azul": dict(t="plastered_wall_04", tinte=(.36, .52, .66), sat=1.0),
    "pared_gris": dict(t="plastered_wall_04", tinte=(1.15, 1.16, 1.16), sat=.4), "cielorraso": dict(c=(.74, .75, .74), reja=.6), "zocalo": dict(c=(.055, .06, .07)), "marco": dict(c=(.19, .20, .215)), "hormigon": dict(t="concrete_wall_008", tinte=(1.05, 1.02, 1.0), sat=.5),
    "piso_archivo": dict(t="concrete_floor_02", tinte=(.95, .95, .95), sat=.4), "piso_pasillo": dict(t="terrazzo_tiles", tinte=(1.25, 1.3, 1.36), sat=.06, pulido=1), "piso_hall": dict(t="granite_tile", tinte=(1.02, 1.06, 1.1), sat=.6, pulido=1),
    "roble": dict(t="oak_veneer_03", tinte=(.86, .76, .62)), "nogal": dict(t="european_walnut_veneer_04", tinte=(.46, .39, .34), sat=.72), "nogal_v": dict(t="european_walnut_veneer_04", tinte=(.46, .39, .34), sat=.72, gira=1), "metal": dict(c=(.30, .31, .33)), "metal_osc": dict(c=(.05, .053, .06)), "acero": dict(c=(.42, .43, .44), cepillo=1),
    "blanco": dict(c=(.66, .67, .66)), "negro": dict(c=(.022, .023, .026)), "tela": dict(t="poly_wool_herringbone", tinte=(.30, .34, .42), sat=.4), "tela_silla": dict(t="poly_wool_herringbone", tinte=(.12, .13, .15), sat=.3), "cortina": dict(t="poly_wool_herringbone", tinte=(1.5, 1.46, 1.36), sat=.2),
    "lampara": dict(c=(.8, .8, .8), e=(1, 0, 0, 0)), "lampara_p": dict(c=(.8, .8, .8), e=(1, 0, 0, 0)), "emergencia": dict(c=(.7, .7, .7), e=(0, 0, 1, 0)), "hoja_planta": dict(c=(.075, .16, .06), veta=1), "maceta": dict(c=(.46, .45, .42)), "tierra": dict(c=(.05, .036, .026)), "rojo": dict(c=(.42, .022, .018)), "vidrio_agua": dict(c=(.22, .42, .56)),
    "ext_panel": dict(t="concrete_tile_facade", tinte=(1.5, 1.6, 1.75), sat=.5), "ext_losa": dict(c=(.24, .25, .26)), "ext_parante": dict(c=(.33, .345, .36)), "techo_gris": dict(c=(.36, .37, .38)),
    "p_pantalla": dict(p="pantalla", e=(.55, .1, .1, .1)), "p_bloqueada": dict(p="bloqueada", e=(.55, .1, .1, .1)), "p_teclado": dict(p="teclado"), "p_salida": dict(p="salida", e=(.35, .2, .6, .5)), "p_oficina": dict(p="oficina"), "p_archivo": dict(p="archivo"), "p_pizarra": dict(p="pizarra"), "p_carpetas": dict(p="carpetas"),
    "p_directorio": dict(p="directorio"), "p_ascensor": dict(p="ascensor", e=(.6, .3, .3, .3)), "p_cuadro": dict(p="cuadro"), "p_reloj": dict(p="reloj"), "p_hoja": dict(p="hoja"), "p_matafuego": dict(p="matafuego"),
}
_mat = {}
def material(n):
    if n in _mat: return _mat[n]
    s = M[n]; m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; N = t.nodes; L = t.links; b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = .7; b.inputs["Specular IOR Level"].default_value = 0.0; uv = N.new("ShaderNodeUVMap"); uv.uv_map = "tex"
    if "t" in s or "p" in s:
        i = N.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(os.path.join(REC, s["t"] + "_diff.jpg" if "t" in s else "p_" + s["p"] + ".png"), check_existing=True); v = uv.outputs[0]
        if "t" in s: mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1 / TAM[s["t"]][0], 1 / TAM[s["t"]][1], 1); L.new(v, mp.inputs[0]); v = mp.outputs[0]; mp.inputs["Rotation"].default_value[2] = math.pi / 2 if s.get("gira") else 0
        L.new(v, i.inputs[0]); c = i.outputs[0]
        if "sat" in s: h = N.new("ShaderNodeHueSaturation"); h.inputs["Saturation"].default_value = s["sat"]; L.new(c, h.inputs["Color"]); c = h.outputs[0]
        if "tinte" in s: x = N.new("ShaderNodeVectorMath"); x.operation = "MULTIPLY"; x.inputs[1].default_value = s["tinte"]; L.new(c, x.inputs[0]); c = x.outputs[0]
        if "t" in s:
            d = N.new("ShaderNodeTexImage"); d.image = bpy.data.images.load(os.path.join(REC, s["t"] + "_disp.jpg"), check_existing=True); d.image.colorspace_settings.name = "Non-Color"; L.new(v, d.inputs[0]); bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = .5; bu.inputs["Distance"].default_value = .006; L.new(d.outputs[0], bu.inputs["Height"]); L.new(bu.outputs[0], b.inputs["Normal"])
    else:
        rgb = N.new("ShaderNodeRGB"); rgb.outputs[0].default_value = (*s["c"], 1); c = rgb.outputs[0]
        ru = N.new("ShaderNodeTexNoise"); ru.inputs["Scale"].default_value = 5.0; ru.inputs["Detail"].default_value = 6; mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 1) if not s.get("cepillo") else (1.2, 60, 1); L.new(uv.outputs[0], mp.inputs[0]); L.new(mp.outputs[0], ru.inputs[0])
        r = N.new("ShaderNodeMapRange"); r.inputs["To Min"].default_value = .82; r.inputs["To Max"].default_value = 1.16; L.new(ru.outputs[0], r.inputs[0]); x = N.new("ShaderNodeVectorMath"); x.operation = "SCALE"; L.new(c, x.inputs[0]); L.new(r.outputs[0], x.inputs["Scale"]); c = x.outputs[0]
    if s.get("placa") or s.get("reja"):                       # alfombra en placas de 50 cm (tono alternado) o cielorraso en placas de 60 cm (junta oscura)
        k = s.get("placa") or s.get("reja"); br = N.new("ShaderNodeTexBrick"); br.offset = 0; br.inputs["Scale"].default_value = 1; br.inputs["Brick Width"].default_value = k; br.inputs["Row Height"].default_value = k; br.inputs["Mortar Size"].default_value = .004 if s.get("placa") else .011; br.inputs["Mortar Smooth"].default_value = .3
        br.inputs["Color1"].default_value = (.86, .86, .86, 1) if s.get("placa") else (1, 1, 1, 1); br.inputs["Color2"].default_value = (1.14, 1.14, 1.14, 1) if s.get("placa") else (.95, .95, .95, 1); br.inputs["Mortar"].default_value = (.55, .55, .55, 1) if s.get("placa") else (.42, .42, .42, 1); L.new(uv.outputs[0], br.inputs[0])
        x = N.new("ShaderNodeVectorMath"); x.operation = "MULTIPLY"; L.new(c, x.inputs[0]); L.new(br.outputs[0], x.inputs[1]); c = x.outputs[0]
    L.new(c, b.inputs["Base Color"]); e = s.get("e")
    if e: b.inputs["Emission Color"].default_value = (e[0], e[1], e[2], 1)
    b.inputs["Emission Strength"].default_value = 0; m["e"] = list(e) if e else [0, 0, 0, 0]; m["pulido"] = s.get("pulido", 0); _mat[n] = m; return m

class Mod:
    """Junta las piezas de un módulo. Las caras se cargan una a una (sólo las que se ven)."""
    def __init__(s, nombre): s.n = nombre; s.v = []; s.f = []; s.uv = []; s.m = []; s.lis = []; s.obj = []; s.luces = []; s.choques = []; s.r = random.Random(nombre); s.T = Matrix.Identity(4)
    def cara(s, pts, mat, uv=None, liso=False):
        P = [s.T @ Vector(p) for p in pts]; k = len(s.v); s.v += P; s.f.append(list(range(k, k + len(P)))); s.m.append(mat); s.lis.append(liso)
        if uv is None:
            a = Vector(pts[1]) - Vector(pts[0]); b = Vector(pts[-1]) - Vector(pts[0]); n = a.cross(b); e = max(range(3), key=lambda i: abs(n[i])); q = {0: (2, 1), 1: (0, 2), 2: (0, 1)}[e]; o = s.des; uv = [(p[q[0]] + o[0], p[q[1]] + o[1]) for p in pts]
        s.uv.append(uv)
    des = (0.0, 0.0)
    def caja(s, a, b, mat, sin="", az=True):
        """Caja de a a b. sin = caras que no se ven: letras x X y Y z Z (minúscula = lado menor)."""
        x0, y0, z0 = a; x1, y1, z1 = b; s.des = (s.r.random(), s.r.random()) if az else (0.0, 0.0); Q = {"x": [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], "X": [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], "y": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], "Y": [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], "z": [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], "Z": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]}
        for k, q in Q.items():
            if k not in sin: s.cara(q, mat)
        s.des = (0.0, 0.0)
    def cil(s, c, r, y0, y1, mat, n=10, tapa=True, base=False, r1=None):
        r1 = r if r1 is None else r1; P = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        for i in range(n): a = P[i]; b = P[(i + 1) % n]; s.cara([(c[0] + b[0] * r, y0, c[1] + b[1] * r), (c[0] + a[0] * r, y0, c[1] + a[1] * r), (c[0] + a[0] * r1, y1, c[1] + a[1] * r1), (c[0] + b[0] * r1, y1, c[1] + b[1] * r1)], mat, liso=True)
        if tapa: s.cara([(c[0] + p[0] * r1, y1, c[1] + p[1] * r1) for p in reversed(P)], mat)
        if base: s.cara([(c[0] + p[0] * r, y0, c[1] + p[1] * r) for p in P], mat)
    def cartel(s, c, w, h, hacia, mat):
        """Dibujo plano: c = centro, hacia = x X z Z y Y (lado al que mira)."""
        d = {"Z": ((1, 0, 0), (0, 1, 0)), "z": ((-1, 0, 0), (0, 1, 0)), "X": ((0, 0, -1), (0, 1, 0)), "x": ((0, 0, 1), (0, 1, 0)), "Y": ((1, 0, 0), (0, 0, -1))}[hacia]; u = Vector(d[0]) * w / 2; v = Vector(d[1]) * h / 2; c = Vector(c); s.cara([c - u - v, c + u - v, c + u + v, c - u + v], mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
    def muro(s, eje, k, a, b, mira, mat, huecos=(), y0=0.0, y1=ALTO, fondo=None, zoc=True, marco="marco", franja=None):
        """Pared plana: eje 'x' corre en x con z = k; 'z' corre en z con x = k. mira = +1/−1. huecos = (a, b, y0, y1). fondo = hasta dónde llega el canto del hueco."""
        P = (lambda t, y, q=None: (t, y, k if q is None else q)) if eje == "x" else (lambda t, y, q=None: (k if q is None else q, y, t)); dv = (mira > 0) == (eje == "x")
        def q(t0, t1, h0, h1, m): c = [P(t0, h0), P(t1, h0), P(t1, h1), P(t0, h1)]; s.cara(c if dv else c[::-1], m)
        T = sorted({a, b, *[h[i] for h in huecos for i in (0, 1)]}); Y = sorted({y0, y1, *([franja[0]] if franja else []), *[h[i] for h in huecos for i in (2, 3)]})
        for t0, t1 in zip(T, T[1:]):
            for h0, h1 in zip(Y, Y[1:]):
                if any(h[0] <= t0 and t1 <= h[1] and h[2] <= h0 and h1 <= h[3] for h in huecos): continue
                q(t0, t1, h0, h1, franja[1] if franja and h1 <= franja[0] else mat)
        for h in huecos if fondo is not None else ():
            for t, sg in ((h[0], 1), (h[1], -1)): c = [P(t, h[2]), P(t, h[2], fondo), P(t, h[3], fondo), P(t, h[3])]; s.cara(c if (dv == (sg > 0)) == True else c[::-1], marco)
            for y, sg in ((h[3], 1), (h[2], -1)):
                if y > 0.01: c = [P(h[0], y), P(h[1], y), P(h[1], y, fondo), P(h[0], y, fondo)]; s.cara(c if (dv == (sg > 0)) else c[::-1], marco)
        if s.n != "fachada":
            for t0, t1 in zip(T, T[1:]):
                for h0, h1 in zip(Y, Y[1:]):
                    if any(h[0] <= t0 and t1 <= h[1] and h[2] <= h0 and h1 <= h[3] for h in huecos): continue
                    c = P((t0 + t1) / 2, h0, k - mira * .05); s.choques.append([c[0], h0, c[2], t1 - t0 if eje == "x" else .10, h1 - h0, .10 if eje == "x" else t1 - t0, 0])
        if zoc:
            for t0, t1 in zip(T, T[1:]):
                if any(h[0] <= t0 and t1 <= h[1] and h[2] < .05 for h in huecos): continue
                e = k + mira * .014; c = [P(t0, 0, e), P(t1, 0, e), P(t1, .09, e), P(t0, .09, e)]; s.cara(c if dv else c[::-1], "zocalo"); c = [P(t0, .09, e), P(t1, .09, e), P(t1, .09), P(t0, .09)]; s.cara(c if dv else c[::-1], "zocalo")
    def bloque(s, c, w, l, giro=0, h=ALTO, y=0.0):
        """Choque: caja centrada en c (x, z), de w × l, girada."""
        s.choques.append([c[0], y, c[1], w, h, l, giro])
    def piso(s, x0, z0, x1, z1, y, mat, arriba=True): c = [(x0, y, z1), (x1, y, z1), (x1, y, z0), (x0, y, z0)]; s.cara(c if arriba else c[::-1], mat)
    def en(s, x, y, z, giro=0.0): s.T = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, "Y"); return s
    def fin(s): s.T = Matrix.Identity(4)
    def luz(s, canal, pos, tam, fuerza, hacia=(0, -1, 0), color=1.0): s.luces.append((canal, tuple(s.T @ Vector(pos)), tam, fuerza, hacia))
    def modelo(s, n, x, y, z, giro, caras, esc=1.0):
        """Mueble de Poly Haven, simplificado. Conserva sus texturas."""
        k = (n, caras)
        if k not in _mod:
            f = os.path.join(REC, "modelos", n, n + ".blend")
            with bpy.data.libraries.load(f) as (a, b): b.objects = a.objects
            os_ = [o for o in b.objects if o and o.type == "MESH"]; tot = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in os_); L = []
            for o in os_:
                bpy.context.scene.collection.objects.link(o); o.modifiers.clear(); bpy.context.view_layer.update(); d = o.modifiers.new("d", "DECIMATE"); d.ratio = min(1.0, caras / tot); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = bpy.data.meshes.new_from_object(e); me.transform(o.matrix_world); L.append(me); bpy.context.scene.collection.objects.unlink(o)
                for m in me.materials:
                    if m and m.use_nodes:
                        for nd in m.node_tree.nodes:
                            if nd.type == "BSDF_PRINCIPLED":
                                for i_, v_ in (("Metallic", 0.0), ("Specular IOR Level", 0.0), ("Emission Strength", 0.0)):
                                    for l in list(nd.inputs[i_].links): m.node_tree.links.remove(l)
                                    nd.inputs[i_].default_value = v_
                        m["e"] = [0, 0, 0, 0]; m["pulido"] = 0
            _mod[k] = L
        for me in _mod[k]: o = bpy.data.objects.new(n, me.copy()); X = s.T @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(giro), 4, "Y") @ Matrix.Scale(esc, 4) ; o.data.transform(GB @ X @ GB.inverted()); s.obj.append(o)
    def armar(s, donde=(0, 0, 0)):
        """→ un objeto de Blender con todo (capa «tex») corrido a donde."""
        me = bpy.data.meshes.new(s.n); me.from_pydata([GB @ v for v in s.v], [], s.f); u = me.uv_layers.new(name="tex"); u.data.foreach_set("uv", [c for q in s.uv for p in q for c in p]); no = sorted(set(s.m)); [me.materials.append(material(n)) for n in no]; me.polygons.foreach_set("material_index", [no.index(m) for m in s.m]); me.polygons.foreach_set("use_smooth", s.lis); o = bpy.data.objects.new(s.n, me); bpy.context.scene.collection.objects.link(o)
        for q in s.obj:
            bpy.context.scene.collection.objects.link(q)
            for i, l in enumerate(list(q.data.uv_layers)):
                if i == 0: l.name = "tex"
            while len(q.data.uv_layers) > 1: q.data.uv_layers.remove(q.data.uv_layers[-1])
            for m in q.data.materials:                        # sus texturas miran la capa «tex»
                for nd in m.node_tree.nodes:
                    if nd.type == "UVMAP": nd.uv_map = "tex"
        if s.obj:
            bpy.ops.object.select_all(action="DESELECT"); [q.select_set(True) for q in s.obj]; o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.join()
        o.location = GB @ Vector(donde); bpy.context.view_layer.update(); return o
GB = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); _mod = {}

# ------------------------------------------------------------------------------------------------ muebles hechos acá
def escritorio(m, x, z, giro, w=1.6, pantalla="p_pantalla", dos=False):
    m.en(x, 0, z, giro); h = .74                                                       # el que trabaja se sienta del lado +z y mira a −z
    m.caja((-w / 2, h - .03, -.4), (w / 2, h, .4), "roble")
    for sx in (-1, 1): X = sx * (w / 2 - .05); m.caja((X - .025, 0, -.36), (X + .025, h - .03, -.31), "metal_osc", "yY"); m.caja((X - .025, 0, .31), (X + .025, h - .03, .36), "metal_osc", "yY"); m.caja((X - .02, h - .08, -.31), (X + .02, h - .03, .31), "metal_osc", "YzZ")
    m.caja((-w / 2 + .08, .28, -.35), (w / 2 - .08, h - .05, -.335), "blanco", "yYxX"); m.caja((w / 2 - .52, .08, -.28), (w / 2 - .1, .62, .32), "blanco", "yY")
    for k in range(3): m.caja((w / 2 - .505, .1 + k * .175, .32), (w / 2 - .115, .26 + k * .175, .333), "blanco", "z"); m.caja((w / 2 - .37, .2 + k * .175, .333), (w / 2 - .25, .212 + k * .175, .345), "metal_osc", "z")
    for px in ((-.30, .32) if dos else (-.12,)): m.caja((px - .28, h + .13, -.17), (px + .28, h + .47, -.14), "negro", "Z"); m.cartel((px, h + .30, -.139), .56, .34, "Z", pantalla if px < 0 else "p_bloqueada"); m.caja((px - .03, h + .01, -.20), (px + .03, h + .24, -.17), "metal_osc", "yY"); m.caja((px - .12, h, -.26), (px + .12, h + .012, -.08), "metal_osc", "y")
    m.caja((-.36, h, .10), (.10, h + .018, .25), "negro", "yY"); m.cartel((-.13, h + .019, .175), .46, .15, "Y", "p_teclado"); m.caja((.17, h, .13), (.23, h + .025, .23), "negro", "y"); m.cartel((.45, h + .003, .16), .21, .29, "Y", "p_hoja"); m.caja((.38, h, -.25), (.62, h + .05, -.05), "blanco", "y"); m.cil((-.62, .05), .04, h, h + .1, "blanco", 8); m.fin()
def silla(m, x, z, giro):
    m.en(x, 0, z, giro); m.caja((-.24, .44, -.23), (.24, .52, .24), "tela_silla"); m.T = m.T @ Matrix.Translation((0, .56, .25)) @ Matrix.Rotation(math.radians(9), 4, "X"); m.caja((-.22, .02, -.03), (.22, .56, .03), "tela_silla"); m.caja((-.03, -.12, .0), (.03, .1, .035), "metal_osc", "yY"); m.en(x, 0, z, giro)
    for sx in (-1, 1): m.caja((sx * .28 - .025, .66, -.14), (sx * .28 + .025, .69, .16), "negro"); m.caja((sx * .28 - .015, .47, -.01), (sx * .28 + .015, .66, .03), "metal_osc", "yY")
    m.cil((0, 0), .03, .12, .44, "metal_osc", 8, False)
    for i in range(5): m.en(x, 0, z, giro + i * 72 + 15); m.caja((-.022, .075, .02), (.022, .11, .30), "metal_osc", "yz"); m.caja((-.025, 0, .255), (.025, .07, .315), "negro", "yY")
    m.fin()
def planta(m, x, z, h=1.05, n=17):
    m.en(x, 0, z); m.cil((0, 0), .15, 0, .38, "maceta", 12, False, r1=.19); m.cil((0, 0), .17, .33, .335, "tierra", 12, True)
    for i in range(n):
        a = i * 2.4; r = .02 + .11 * (i / n) ** .5; t = h * m.r.uniform(.62, 1.0); q = .10 + .16 * (i / n); w = m.r.uniform(.032, .045); d = Vector((math.cos(a), 0, math.sin(a))); p = Vector((-d.z, 0, d.x)); b = d * r + Vector((0, .33, 0)); me = d * (r + q * .35) + Vector((0, .33 + t * .55, 0)); f = d * (r + q) + Vector((0, .33 + t, 0))
        for sg in (1, -1): A = [b - p * w, b + p * w, me + p * w * 1.15, me - p * w * 1.15]; B = [me - p * w * 1.15, me + p * w * 1.15, f]; m.cara([v + d * .001 * sg for v in (A if sg > 0 else A[::-1])], "hoja_planta", liso=True); m.cara([v + d * .001 * sg for v in (B if sg > 0 else B[::-1])], "hoja_planta", liso=True)
    m.fin()
def panel_luz(m, x, z, w, l, canal=0, fuerza=40.0, mat="lampara"):
    m.caja((x - w / 2 - .015, ALTO - .012, z - l / 2 - .015), (x + w / 2 + .015, ALTO, z + l / 2 + .015), "metal", "Yy"); m.piso(x - w / 2, z - l / 2, x + w / 2, z + l / 2, ALTO - .012, mat, False); m.piso(x - w / 2 - .015, z - l / 2 - .015, x + w / 2 + .015, z + l / 2 + .015, ALTO - .0115, "metal", False); m.luz(canal, (x, ALTO - .02, z), (w, l), fuerza)
def emergencia(m, x, y, z, hacia, canal=2):
    s = {"Z": 1, "z": -1}.get(hacia, 0); m.caja((x - .15, y - .06, z + (-.05 if s < 0 else 0)), (x + .15, y + .06, z + (.05 if s > 0 else 0)), "blanco", "Z" if s < 0 else "z"); m.cartel((x, y, z + s * .052), .24, .07, hacia, "emergencia"); m.luz(canal, (x, y - .02, z + s * .09), .05, 9.0, (0, -.55, s))
def matafuego(m, x, z, s=1): m.cil((x, z), .075, .55, .98, "rojo", 10, False, r1=.075); m.cil((x, z), .075, .98, 1.05, "rojo", 10, True, r1=.03); m.caja((x - .02, 1.05, z - .02), (x + .02, 1.11, z + .02), "negro", "y"); m.caja((x - .015, 1.09, z - .09), (x + .015, 1.115, z + .05), "negro"); m.caja((x - .05, .5, z - .06), (x + .05, .55, z + .06), "metal_osc")
def estante(m, x, z, giro, w=1.1, l=.46, h=2.14):
    m.en(x, 0, z, giro)
    for sx in (-1, 1):
        for sz in (-1, 1): X = sx * (w / 2 - .018); Z = sz * (l / 2 - .018); m.caja((X - .018, 0, Z - .018), (X + .018, h, Z + .018), "metal_osc", "yY")
        X = sx * (w / 2 - .018); m.caja((X - .008, h * .52, -l / 2 + .03), (X + .008, h * .535, l / 2 - .03), "metal_osc", "zZ")
    for e in range(5): y = .10 + e * .505; m.caja((-w / 2 + .02, y, -l / 2 + .02), (w / 2 - .02, y + .03, l / 2 - .02), "roble", "xX"); [m.caja((-w / 2 + .03, y - .012, sz * (l / 2 - .012) - .008), (w / 2 - .03, y + .022, sz * (l / 2 - .012) + .008), "metal_osc", "xXyY" + ("Z" if sz < 0 else "z")) for sz in (-1, 1)]
    m.fin(); m.bloque((x, z), w, l, giro, h)
def caja_carton(m, x, y, z, g, e=1.0): m.modelo("cardboard_box_01", x, y, z, g, 90, e)

# ------------------------------------------------------------------------------------------------ módulos
def oficina(muebles=True, puerta=True):
    m = Mod("oficina"); W, D = 7.5, 6.0; hp = [(PN[0], PN[1], 0.0, PH)] if puerta else []
    m.piso(G, 0, W - G, D - G, 0, "alfombra"); m.piso(G, 0, W - G, D - G, ALTO, "cielorraso", False); m.muro("x", D - G, G, W - G, -1, "pared", hp, fondo=D); m.muro("z", G, 0, D - G, 1, "pared"); m.muro("z", W - G, 0, D - G, -1, "pared_azul"); m.muro("x", 0, G, W - G, 1, "pared", [(.25, 7.25, .9, 2.9)], fondo=-.22, marco="blanco")
    if puerta: m.piso(PN[0], D - G, PN[1], D, 0, "alfombra")
    for i in range(7): X = .25 + 7.0 * i / 6; X = min(max(X, .28), 7.22); m.caja((X - .03, .9, -.18), (X + .03, 2.9, -.10), "marco", "yYz")
    m.caja((.25, .9, -.18), (7.25, .95, -.10), "marco", "xXyz"); m.caja((.25, 2.85, -.18), (7.25, 2.9, -.10), "marco", "xXYz")
    for x in (1.875, 5.625):
        for z in (1.6, 4.3): panel_luz(m, x, z, 1.2, .3)
    emergencia(m, 1.875, 2.32, D - G, "z")
    if muebles:
        m.caja((.25, .70, .0), (7.25, .73, .12), "blanco", "yz")                          # estante corrido bajo la ventana, tapa del equipo de aire
        for i in range(5): m.caja((.4 + i * 1.4, .12, .0), (1.6 + i * 1.4, .62, .10), "blanco", "yz"); [m.caja((.45 + i * 1.4, .50 + k * .03, .10), (1.55 + i * 1.4, .512 + k * .03, .106), "metal_osc", "zyYxX") for k in range(4)]
        [m.bloque(*q) for q in (((5.0, 1.95), 1.6, .8, 0, .75), ((5.0, 2.80), 1.6, .8, 0, .75), ((5.0, 2.375), 1.7, .05, 0, 1.2), ((3.75, .06), 7.0, .14, 0, .73), ((7.18, 2.3), .5, 1.15, 0, 1.88), ((7.15, 4.45), .5, 2.3, 0, .95), ((.42, .52), .42, .42, 0, 1.3), ((.85, 4.72), .75, .75, 0, .85), ((3.75, 5.70), .78, .34, 0, .62), ((5.12, 1.05), .5, .5, 0, .95), ((4.75, 3.72), .5, .5, 0, .95))]
        escritorio(m, 5.0, 1.95, 180, dos=True); escritorio(m, 5.0, 2.80, 0); m.caja((4.15, .40, 2.36), (5.85, 1.18, 2.39), "tela"); m.caja((4.15, 1.18, 2.355), (5.85, 1.2, 2.395), "metal", "y"); silla(m, 5.12, 1.05, 200); silla(m, 4.75, 3.72, -14)
        m.modelo("drawer_cabinet", 7.17, 0, 2.3, -90, 1300); m.modelo("modern_wooden_cabinet", 7.15, 0, 4.45, -90, 1500, .95)
        for k, (a, b) in enumerate(((3.55, 4.25), (4.7, 5.3))): m.caja((7.02, .65, a), (7.3, .95, b), "metal_osc", "yx"); m.cara([(7.019, .65, a), (7.019, .65, b), (7.019, .95, b), (7.019, .95, a)], "p_carpetas", [(0, 0), (.62, 0), (.62, 1), (0, 1)])
        for y in (1.02, 1.45): m.caja((7.05, y, 1.85), (7.3, y + .28, 2.6), "metal_osc", "yx"); m.cara([(7.049, y, 1.85), (7.049, y, 2.6), (7.049, y + .28, 2.6), (7.049, y + .28, 1.85)], "p_carpetas", [(.2, 0), (.95, 0), (.95, 1), (.2, 1)])
        m.caja((G, .92, 2.05), (G + .025, 2.08, 4.05), "metal", "x"); m.cartel((G + .026, 1.5, 3.05), 1.94, 1.1, "X", "p_pizarra"); m.caja((G, .88, 2.2), (G + .08, .9, 3.9), "metal", "x"); planta(m, .42, .52); planta(m, 7.0, .5, .85, 13)
        m.modelo("mid_century_lounge_chair", .85, 0, 4.72, 125, 850, .85); m.cartel((5.0, 1.62, D - G - .02), .95, .7, "z", "p_cuadro"); m.caja((4.5, 1.25, D - G - .019), (5.5, 1.99, D - G), "negro", "Z"); m.cartel((3.4, 2.35, D - G - .03), .32, .32, "z", "p_reloj"); m.caja((3.24, 2.19, D - G - .029), (3.56, 2.51, D - G), "negro", "Zz")
        m.cil((5.95, 3.35), .13, 0, .32, "metal_osc", 10, False, r1=.15); m.cil((5.95, 3.35), .14, .06, .065, "negro", 10); m.caja((2.52, 1.12, D - G - .012), (2.60, 1.24, D - G), "blanco", "Z"); m.caja((3.35, 0, 5.52), (4.15, .02, 5.86), "metal_osc", "y")
        for k in (0, 1): m.caja((3.4 + k * .38, .02, 5.56), (3.74 + k * .38, .62, 5.86), "blanco" if k else "metal", "yZ"); m.caja((3.5 + k * .38, .40, 5.553), (3.64 + k * .38, .43, 5.56), "metal_osc", "Z")
        m.caja((3.75, 2.985, 2.7), (4.35, 3.0, 3.3), "blanco", "Y"); [m.caja((3.8 + i * .1, 2.98, 2.75), (3.86 + i * .1, 2.985, 3.25), "metal_osc", "YxXzZ") for i in range(6)]
    return m
def archivo(muebles=True):
    m = Mod("archivo"); W, D = 7.5, 5.7; m.piso(G, G, W - G, D - G, 0, "piso_archivo"); m.piso(G, G, W - G, D - G, ALTO, "techo_gris", False); m.muro("x", G, G, W - G, 1, "hormigon", [(PS[0], PS[1], 0.0, PH)], fondo=0.0); m.muro("x", D - G, G, W - G, -1, "hormigon"); m.muro("z", G, G, D - G, 1, "hormigon"); m.muro("z", W - G, G, D - G, -1, "hormigon"); m.piso(PS[0], 0, PS[1], G, 0, "piso_archivo")
    for x in (2.0, 5.4): panel_luz(m, x, 2.9, 1.2, .3)
    emergencia(m, 5.4, 2.32, G, "Z")
    if muebles:
        n = 0
        for f, (z, g) in enumerate(((5.35, 180), (3.55, 180), (3.02, 0), (1.25, 180))):               # filas de estanterías con cajas; el paso desde la puerta queda libre
            for i in range(4 if f != 0 else 6):
                x = .68 + i * 1.12
                if f in (1, 2) and x > 4.2: continue
                if f == 3 and x > 3.9: continue
                estante(m, x, z, g)
                for e in range(4):
                    y = .13 + e * .505; c = m.r.random()
                    if c < .42: caja_carton(m, x - .27, y + .0, z, m.r.uniform(-8, 8), .92); (caja_carton(m, x + .26, y, z, m.r.uniform(80, 100), .85) if m.r.random() < .7 else None)
                    elif c < .85:
                        fr = z + (.17 if g == 0 else -.17); a, b = x - .48, x + m.r.uniform(.1, .48); m.caja((a, y, min(fr, z)), (b, y + .29, max(fr, z)), "metal_osc", "y" + ("Z" if g == 0 else "z")); u = m.r.uniform(0, .4); q = [(a, y, fr), (b, y, fr), (b, y + .29, fr), (a, y + .29, fr)]; q = q if g == 0 else [q[1], q[0], q[3], q[2]]; m.cara(q, "p_carpetas", [(u, 0), (u + (b - a) * .62, 0), (u + (b - a) * .62, 1), (u, 1)])
                n += 1
        m.bloque((6.95, 3.1), .8, 1.6, 0, .75); m.caja((6.55, .70, 2.3), (7.35, .74, 3.9), "roble", "X"); [m.caja((6.6 + (i % 2) * .65, 0, 2.38 + (i // 2) * 1.4), (6.64 + (i % 2) * .65, .7, 2.42 + (i // 2) * 1.4), "metal_osc", "yY") for i in range(4)]; caja_carton(m, 6.95, .74, 2.7, 20, .9); caja_carton(m, 7.0, 0, 3.05, 80); caja_carton(m, 6.95, 0, 3.55, 100, 1.05); m.cartel((6.85, .742, 3.45), .21, .29, "Y", "p_hoja")
        estante(m, 7.17, 4.75, -90); caja_carton(m, 7.12, .13, 4.5, 90); caja_carton(m, 7.12, .635, 4.95, 85, .9); caja_carton(m, 7.12, 1.14, 4.6, 95, .95); m.caja((7.2, 1.4, .35), (7.44, 1.9, .65), "metal", "X"); [m.caja((x, 2.72, G), (x + .09, 2.81, D - G), "metal", "zZ") for x in (3.7, 3.85)]; m.caja((.06, 2.55, 2.2), (7.44, 2.85, 2.55), "acero", "xX")
    return m
def pasillo(pn=True, ps=True, detalles=True):
    m = Mod("pasillo"); W, D = 7.5, 2.4; m.piso(0, G, W, D - G, 0, "piso_pasillo"); m.piso(0, G, W, D - G, ALTO, "cielorraso", False); m.muro("x", G, 0, W, 1, "pared", [(PN[0], PN[1], 0.0, PH)] if pn else [], fondo=0.0, franja=(1.05, "pared_gris")); m.muro("x", D - G, 0, W, -1, "pared", [(PS[0], PS[1], 0.0, PH)] if ps else [], fondo=D, franja=(1.05, "pared_gris"))
    if pn: m.piso(PN[0], 0, PN[1], G, 0, "piso_pasillo")
    if ps: m.piso(PS[0], D - G, PS[1], D, 0, "piso_pasillo")
    for x in (1.875, 5.625): panel_luz(m, x, 1.2, 1.2, .3, mat="lampara_p", fuerza=40)
    m.caja((3.60, 2.94, 1.05), (3.90, 3.0, 1.35), "blanco", "Y"); m.piso(3.63, 1.08, 3.87, 1.32, 2.939, "emergencia", False); m.luz(2, (3.75, 2.9, 1.2), .05, 9.0)
    if detalles:
        for z, s in ((G, 1), (D - G, -1)):                                                      # cantonera de madera a media altura, cortada en las puertas
            h = PN if s > 0 else PS
            for a, b in ((0, h[0] - .08), (h[1] + .08, W)): m.caja((a, 1.0, z if s > 0 else z - .03), (b, 1.10, z + .03 if s > 0 else z), "nogal", "xX" + ("z" if s > 0 else "Z"))
            for a, b, y0, y1 in ((h[0] - .07, h[0], 0, PH), (h[1], h[1] + .07, 0, PH), (h[0] - .07, h[1] + .07, PH, PH + .07)): m.caja((a, y0, z if s > 0 else z - .018), (b, y1, z + .018 if s > 0 else z), "marco", "y" + ("z" if s > 0 else "Z"))
        m.cartel((2.68, 1.62, G + .012), .3, .2, "Z", "p_oficina"); m.caja((2.53, 1.52, G), (2.83, 1.72, G + .011), "marco", "zZ"); m.cartel((4.60, 1.62, D - G - .012), .3, .2, "z", "p_archivo"); m.caja((4.45, 1.52, D - G - .011), (4.75, 1.72, D - G), "marco", "zZ"); matafuego(m, 3.75, G + .10); m.caja((3.60, 1.38, G), (3.90, 1.68, G + .012), "rojo", "z"); m.cartel((3.75, 1.53, G + .0125), .24, .24, "Z", "p_matafuego")
        m.caja((2.95, 2.52, 1.185), (2.98, 3.0, 1.2), "metal", "yY"); m.caja((3.32, 2.72, 1.19), (3.34, 3.0, 1.21), "metal", "yY"); m.caja((2.88, 2.52, 1.18), (3.40, 2.72, 1.22), "blanco"); [m.cartel((3.14, 2.62, 1.2 + s * .021), .5, .195, "Z" if s > 0 else "z", "p_salida") for s in (1, -1)]; m.bloque((1.8, D - G - .17), 1.6, .32, 0, .47); m.caja((1.0, 0, D - G - .32), (2.6, .42, D - G - .02), "nogal", "yZ"); m.caja((1.0, .42, D - G - .34), (2.6, .47, D - G - .02), "tela_silla", "yZ"); m.caja((6.3, 1.1, D - G - .012), (6.38, 1.22, D - G), "blanco", "Z")
        m.cartel((1.8, 1.72, D - G - .02), 1.1, .75, "z", "p_cuadro"); m.caja((1.22, 1.32, D - G - .019), (2.38, 2.12, D - G), "negro", "Z")
    return m
def hall(muebles=True):
    m = Mod("hall"); W, D = 15.0, 5.7; H2 = [(PS[0], PS[1], 0.0, PH), (PS[0] + 7.5, PS[1] + 7.5, 0.0, PH)]; m.piso(G, G, W - G, D - G, 0, "piso_hall"); m.piso(G, G, W - G, D - G, ALTO, "cielorraso", False); m.muro("x", G, G, W - G, 1, "pared", H2, fondo=0.0); [m.piso(h[0], 0, h[1], G, 0, "piso_hall") for h in H2]; [m.piso(a, D - G, a + 1.1, D + .07, 0, "acero") for a in (2.6, 5.0, 7.4)]
    asc = [(2.6, 3.7, 0, 2.15), (5.0, 6.1, 0, 2.15), (7.4, 8.5, 0, 2.15)]; m.muro("x", D - G, G, W - G, -1, "nogal_v", asc, fondo=D + .06, marco="acero"); m.muro("z", G, G, D - G, 1, "pared_gris"); m.muro("z", W - G, G, D - G, -1, "pared_azul")
    for i, h in enumerate(asc):
        for k in (0, 1): a = h[0] + k * .55; m.cara([(a + .55, 0, D + .06), (a, 0, D + .06), (a, 2.15, D + .06), (a + .55, 2.15, D + .06)], "acero")
        m.caja(((h[0] + h[1]) / 2 - .004, 0, D + .054), ((h[0] + h[1]) / 2 + .004, 2.15, D + .06), "negro", "yYZ"); m.cartel(((h[0] + h[1]) / 2, 2.34, D - G - .02), .34, .17, "z", "p_ascensor"); m.caja(((h[0] + h[1]) / 2 - .2, 2.23, D - G - .019), ((h[0] + h[1]) / 2 + .2, 2.45, D - G), "acero", "Z")
        for a, b, y0, y1 in ((h[0] - .1, h[0], 0, 2.15), (h[1], h[1] + .1, 0, 2.15), (h[0] - .1, h[1] + .1, 2.15, 2.23)): m.caja((a, y0, D - G - .02), (b, y1, D - G), "acero", "yZ")
        if i < 2: m.caja((h[1] + .5, .95, D - G - .02), (h[1] + .66, 1.25, D - G), "acero", "Z"); m.caja((h[1] + .555, 1.06, D - G - .028), (h[1] + .605, 1.11, D - G - .02), "blanco", "Z")
    for x in (2.5, 7.5, 12.5):
        for z in (1.7, 3.9): panel_luz(m, x, z, 2.4, .2, fuerza=46)
    emergencia(m, 5.4, 2.32, G, "Z"); emergencia(m, 12.9, 2.32, G, "Z"); m.luz(1, (11.5, 2.85, 5.45), (3.0, .12), 22.0, (0, -1, .25))          # canal 2 del hall: luz de acento del mostrador (de noche puede quedar sola)
    if muebles:
        [m.bloque(*q) for q in (((11.5, 3.70), 3.1, .5, 0, 1.1), ((10.03, 4.1), .1, .9, 0, 1.06), ((12.97, 4.1), .1, .9, 0, 1.06), ((.95, 1.6), .9, .8, 0, .95), ((.95, 2.75), .9, .8, 0, .95), ((2.35, 3.65), .8, .9, 0, .95), ((2.25, 2.2), .6, 1.2, 0, .4), ((.5, .55), .4, .4, 0, 1.4), ((9.35, 5.2), .4, .4, 0, 1.4), ((14.5, .55), .4, .4, 0, 1.4), ((8.775, .285), .36, .36, 0, 1.32), ((11.1, 4.75), .5, .5, 0, .95))]
        m.caja((10.0, 0, 3.55), (13.0, 1.06, 3.62), "nogal_v", "y"); m.caja((9.95, 1.06, 3.45), (13.05, 1.11, 3.95), "blanco"); m.caja((10.0, .0, 3.62), (10.06, 1.06, 4.5), "nogal", "yz"); m.caja((10.06, .70, 3.62), (13.0, .74, 4.35), "roble", "zx"); m.caja((12.94, 0, 3.62), (13.0, 1.06, 4.5), "nogal", "yz"); m.caja((10.2, .02, 3.53), (12.8, .1, 3.55), "metal_osc", "yZ")
        for px, p in ((11.0, "p_pantalla"), (12.0, "p_bloqueada")): m.caja((px - .26, .84, 3.86), (px + .26, 1.16, 3.89), "negro", "Z"); m.cartel((px, 1.0, 3.891), .5, .3, "Z", p); m.caja((px - .1, .74, 3.8), (px + .1, .75, 3.96), "metal_osc", "y"); m.cartel((px, .752, 4.15), .44, .15, "Y", "p_teclado")
        silla(m, 11.1, 4.75, 10); m.cartel((14.0, 1.55, D - G - .022), .7, 1.05, "z", "p_directorio"); m.caja((13.63, 1.0, D - G - .021), (14.37, 2.1, D - G), "metal_osc", "Z"); m.caja((10.3, 1.45, D - G - .05), (12.7, 1.52, D - G), "acero", "Z"); m.caja((9.95, 2.62, D - G - .2), (13.05, 2.7, D - G), "nogal", "Z")
        for x, z, g in ((.95, 1.6, 90), (.95, 2.75, 90), (2.35, 3.65, 180)): m.modelo("modern_arm_chair_01", x, 0, z, g, 900, .95)
        m.modelo("modern_coffee_table_01", 2.25, 0, 2.2, 90, 280); m.cartel((2.25, .395, 2.4), .21, .29, "Y", "p_hoja"); planta(m, .5, .55, 1.25, 21); planta(m, 9.35, 5.2, 1.2, 19); planta(m, 14.5, .55, 1.2, 19); m.cartel((G + .022, 1.7, 2.9), 1.7, 1.15, "X", "p_cuadro"); m.caja((G, 1.08, 2.0), (G + .021, 2.32, 3.8), "negro", "x"); m.caja((8.6, 0, .12), (8.95, .95, .45), "blanco", "yz"); m.cil((8.775, .285), .13, .97, 1.32, "vidrio_agua", 12, True); m.cil((3.98, 5.42), .11, 0, .62, "acero", 12)
    return m
def fachada():
    m = Mod("fachada"); W = 7.5; F_ = -.25; m.muro("x", F_, 0, W, -1, "ext_losa", [(0.0, W, .35, 3.3)], y0=0, y1=3.5, zoc=False)
    for i in range(6):                                                                          # antepecho y ventanas de 1,25 m entre parantes
        a, b = i * 1.25, (i + 1) * 1.25; m.muro("x", F_ + .03, a, b, -1, "ext_panel", [(a + .06, b - .06, .9, 2.9)], y0=.35, y1=3.3, fondo=-.18, zoc=False, marco="ext_parante")
        m.caja((a - .035, 0, F_ - .30), (a + .035, 3.5, F_ + .03), "ext_parante", "yYZ")
    m.caja((0, .30, F_ - .05), (W, .37, F_ + .03), "ext_losa", "xXZ"); m.caja((0, 3.26, F_ - .05), (W, 3.32, F_ + .03), "ext_losa", "xXZ"); return m
def puerta():
    m = Mod("puerta"); m.caja((.02, .01, -.0225), (.98, 2.085, .0225), "nogal_v", "")
    for s in (1, -1): z = s * .0225; e = s * .0245; m.caja((.06, .04, min(z, e)), (.94, .26, max(z, e)), "acero", "z" if s > 0 else "Z"); m.caja((.86, .96, min(z, s * .032)), (.92, 1.16, max(z, s * .032)), "acero", "z" if s > 0 else "Z"); m.caja((.76, 1.04, min(s * .055, s * .072)), (.905, 1.062, max(s * .055, s * .072)), "acero"); m.caja((.88, 1.04, min(z, s * .06)), (.902, 1.062, max(z, s * .06)), "acero", "zZ")
    m.cartel((.45, 1.60, .0226), .26, .17, "Z", "p_oficina"); m.des = (0, 0); X = 1.6                                       # al lado, en el mismo atlas: la cortina (1,25 × 2 m)
    m.cara([(X, 0, 0), (X + 1.22, 0, 0), (X + 1.22, 2.0, 0), (X, 2.0, 0)], "cortina"); m.cara([(X + 1.22, 0, -.002), (X, 0, -.002), (X, 2.0, -.002), (X + 1.22, 2.0, -.002)], "cortina"); m.caja((X, -.03, -.012), (X + 1.22, 0, .012), "metal", "Y"); return m
TODOS = {"oficina": oficina, "archivo": archivo, "pasillo": pasillo, "hall": hall, "fachada": fachada, "puerta": puerta}
MED = {"oficina": (7.5, 6.0), "archivo": (7.5, 5.7), "pasillo": (7.5, 2.4), "hall": (15.0, 5.7)}
