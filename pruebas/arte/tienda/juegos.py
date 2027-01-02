"""BLACK VEIL · las fotos de los minijuegos (la usa tienda.py, con sus mismas ayudas): juego:sandias (una sandía reventando con la bala que ya salió) y
juego:balas (los tres maniquíes de gel en fila y la bala llegando al primero). La cáscara: tools/arte/sandia_cascara.py del juego; el gel: assets/copa/gelatina.res pasado a GLB."""
import bmesh, colorsys
AQUI = os.path.dirname(os.path.abspath(__file__))
RJ = (1280, 720)

def nave(largo=60, ancho=9., alto=6.5, corre=0., frio=900, tibia=900):
    """El galpón de tiro, sólo insinuado: piso con reflejo, columnas y tubos de luz que se pierden en el fondo."""
    pi = mat("#3a3e44", .30, 0, .3, 3, "#262a2f", .35); co = mat("#1b2027", .6, .3); mu = mat("#20262e", .8)
    caja((corre, largo / 2 - 4, -.05), (ancho * 2.4, largo + 10, .1), pi, None, 0)
    for s in (-1, 1):
        caja((corre + s * (ancho + .2), largo / 2, alto / 2), (.1, largo, alto), mu, None, 0); caja((corre + s * (ancho + .1), largo / 2, 1.5), (.05, largo, .09), mat("#c98f1c", .5), None, 0)
        for i in range(int(largo / 5)): caja((corre + s * (ancho - .2), i * 5, alto / 2), (.28, .28, alto), co, None, 0)
    for i in range(int(largo / 4)):
        for s in (-1, 1): caja((corre + s * ancho * .45, 1 + i * 4, alto - .4), (.22, 1.9, .05), luz_mat("#ffe6c0" if s > 0 else "#cfe4ff", 14), None, 0)
        caja((corre, 1 + i * 4, alto - .15), (ancho * 2, .12, .2), co, None, 0)
    for y in (5, 14, 26, 40):          # la luz del galpón sobre las paredes
        for s in (-1, 1): area((corre + s * ancho * .3, y, alto - .6), (corre + s * ancho, y + 1, 1.6), 1., 6, frio if s < 0 else tibia, "#9dc0ea" if s < 0 else "#ffd2a0")

def bala(M, L=.031, R=.0039):
    """Punta de cobre, con la cola en bote. Mira hacia +X de M."""
    q = bpy.data.objects.new("b", None); col.objects.link(q); q.matrix_world = M @ Matrix.Rotation(math.pi / 2, 4, "Y")
    cu = mat("#c27540", .20, 1., .02, 200, "#7a4524"); pl = mat("#b0382a", .3)
    ojiva = [(L * (.45 + .47 * k / 16), R * math.sqrt(max(1 - (k / 16 * .93) ** 2.1, 0))) for k in range(17)]
    torno([(0, 0), (0, R * .80), (L * .12, R)] + [(L * .43, R)] + ojiva, cu, q); torno([(L * .915, R * .40), (L * .97, R * .20), (L, R * .04), (L * 1.002, 0)], pl, q)
    return q

def gotas(n, origen, dirs, m, rmin, rmax, nombre="g"):
    """Muchas gotas en una sola malla, cada una estirada para donde va."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1); base = bpy.context.object; bv = [v.co.copy() for v in base.data.vertices]; bf = [tuple(p.vertices) for p in base.data.polygons]; bpy.data.objects.remove(base)
    V, F = [], []
    for i in range(n):
        d, lejos, estira = dirs(i); r = rmin * (rmax / rmin) ** (random.random() ** 2.6); q = d.to_track_quat("Z", "Y").to_matrix(); p = Vector(origen) + d * lejos; k = len(V)
        for v in bv:
            w = Vector((v.x * r, v.y * r, v.z * r * estira)); w *= 1 + .18 * math.sin(v.x * 5 + i) * math.cos(v.z * 4 + i * 2); V.append(p + q @ w)
        F += [tuple(a + k for a in f) for f in bf]
    me = bpy.data.meshes.new(nombre); me.from_pydata(V, [], F); me.polygons.foreach_set("use_smooth", [True] * len(F)); return pon(me, m)

# ─────────────────────────────────────────────── LA SANDÍA
def mat_pulpa():
    m = bpy.data.materials.new("pulpa"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "pr"; ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(at.outputs["Vector"], ln.inputs[0])
    no = nt.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 7; no.inputs["Detail"].default_value = 8; L(at.outputs["Vector"], no.inputs["Vector"])
    ma = nt.nodes.new("ShaderNodeMath"); ma.operation = "MULTIPLY_ADD"; L(no.outputs[0], ma.inputs[0]); ma.inputs[1].default_value = .10; ma.inputs[2].default_value = -.05
    su = nt.nodes.new("ShaderNodeMath"); L(ln.outputs["Value"], su.inputs[0]); L(ma.outputs[0], su.inputs[1])
    r = nt.nodes.new("ShaderNodeValToRGB"); L(su.outputs[0], r.inputs[0]); e = r.color_ramp.elements; e[0].position = 0; e[0].color = (.62, .014, .012, 1); e[1].position = 1; e[1].color = (.20, .33, .07, 1)
    for p, c in ((.55, (.74, .020, .020, 1)), (.80, (.80, .055, .045, 1)), (.88, (.86, .30, .20, 1)), (.925, (.80, .82, .55, 1)), (.975, (.62, .74, .33, 1))): q = e.new(p); q.color = c
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 34; n2.inputs["Detail"].default_value = 6; L(at.outputs["Vector"], n2.inputs["Vector"])          # vetas claras y jugo
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "OVERLAY"; mx.inputs[0].default_value = .55; L(r.outputs[0], mx.inputs[6]); L(n2.outputs[0], mx.inputs[7]); L(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .16; b.inputs["Subsurface Weight"].default_value = .35; b.inputs["Subsurface Radius"].default_value = (.02, .004, .003); b.inputs["Subsurface Scale"].default_value = .6; b.inputs["Coat Weight"].default_value = .6; b.inputs["Coat Roughness"].default_value = .08
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .55; bp.inputs["Distance"].default_value = .004; n3 = nt.nodes.new("ShaderNodeTexNoise"); n3.inputs["Scale"].default_value = 22; n3.inputs["Detail"].default_value = 9; L(at.outputs["Vector"], n3.inputs["Vector"]); L(n3.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], b.inputs["Normal"])
    return m

def mat_cascara():
    m = bpy.data.materials.new("cascara"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; L = nt.links.new
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "pr"; mp = nt.nodes.new("ShaderNodeMapping"); mp.vector_type = "POINT"; mp.inputs["Rotation"].default_value = (0, math.pi / 2, 0); L(at.outputs["Vector"], mp.inputs[0])
    im = nt.nodes.new("ShaderNodeTexEnvironment"); im.image = bpy.data.images.load(os.path.join(AQUI, "cascara.jpg")); L(mp.outputs[0], im.inputs[0]); L(im.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .26; b.inputs["Coat Weight"].default_value = .35; b.inputs["Coat Roughness"].default_value = .10; return m

def sandia():
    R, C = Vector((.176, .152, .152)), Vector((0, 0, 1.24)); azar = random.Random(23)
    pu, ca = mat_pulpa(), mat_cascara(); semi = mat("#0d0806", .18, 0, .1, 60, None, .8); B = Vector((1, 0, -.02)).normalized()          # la bala va para +X
    cen = [Vector((azar.gauss(0, .5), azar.gauss(0, .5), azar.gauss(0, .5))) for _ in range(26)]
    cen = [c if c.length < .95 else c.normalized() * .9 for c in cen]
    te = bpy.data.textures.new("r", "CLOUDS"); te.noise_scale = .022; te.noise_depth = 4
    def libre(d): return (d + B * azar.uniform(-.15, .75)).normalized()
    for i, c in enumerate(cen):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=88, v_segments=56, radius=1)
        for j, d in enumerate(cen):
            if j == i: continue
            n = d - c
            g = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(c + d) / 2, plane_no=n, clear_outer=True)
            ed = [x for x in g["geom_cut"] if isinstance(x, bmesh.types.BMEdge)]
            if ed: bmesh.ops.holes_fill(bm, edges=ed, sides=0)
            if not bm.verts: break
        if len(bm.faces) < 6: bm.free(); continue
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        for f in bm.faces: f.material_index = 0 if all(v.co.length > .985 for v in f.verts) else 1; f.smooth = True
        adentro = [f for f in bm.faces if f.material_index == 1]
        for _ in range(3): bmesh.ops.subdivide_edges(bm, edges=list({e for f in adentro if f.is_valid for e in f.edges if e.calc_length() > .05}), cuts=1, use_grid_fill=True); adentro = [f for f in bm.faces if f.material_index == 1]
        for f in bm.faces: f.material_index = 0 if all(v.co.length > .985 for v in f.verts) else 1
        me = bpy.data.meshes.new("casco"); bm.to_mesh(me); bm.free()
        co = [v.co.copy() for v in me.vertices]; at = me.attributes.new("pr", "FLOAT_VECTOR", "POINT"); at.data.foreach_set("vector", [q for v in co for q in v])
        for v in me.vertices: v.co = Vector((v.co.x * R.x, v.co.y * R.y, v.co.z * R.z))
        o = pon(me, None); me.materials.append(ca); me.materials.append(pu)
        vg = o.vertex_groups.new(name="p"); vg.add([k for k, v in enumerate(co) if v.length < .97], 1.0, "ADD")
        di = o.modifiers.new("d", "DISPLACE"); di.texture = te; di.texture_coords = "LOCAL"; di.strength = .020; di.mid_level = .5; di.vertex_group = "p"
        cc = Vector((c.x * R.x, c.y * R.y, c.z * R.z)); d = libre(c.normalized() if c.length > .01 else B); lejos = azar.uniform(.05, .17) + .16 * max(d.dot(B), 0) * azar.random()
        q = Matrix.Rotation(azar.uniform(-.8, .8), 4, Vector((azar.gauss(0, 1), azar.gauss(0, 1), azar.gauss(0, 1))).normalized())
        o.matrix_world = Matrix.Translation(C + cc + d * lejos) @ q @ Matrix.Translation(-cc)
        # semillas clavadas en la pulpa
        dentro = [f for f in me.polygons if f.material_index == 1 and .42 < sum((co[k].length for k in f.vertices)) / len(f.vertices) < .80]
        for f in azar.sample(dentro, min(len(dentro), 5)):
            s = cil((0, 0, 0), .0042, .0022, semi, "Z", None, None, 20, .001); s.scale = (1, 1.7, 1); s.matrix_world = o.matrix_world @ Matrix.Translation(f.center + f.normal * .001) @ f.normal.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(azar.uniform(0, 6), 4, "Z") @ Matrix.Diagonal((1, 1.7, 1, 1))
    jugo = bpy.data.materials.new("jugo"); jugo.use_nodes = True; b = jugo.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.80, .030, .024, 1); b.inputs["Roughness"].default_value = .05; b.inputs["Transmission Weight"].default_value = .45; b.inputs["IOR"].default_value = 1.33; b.inputs["Subsurface Weight"].default_value = .2; b.inputs["Coat Weight"].default_value = 1
    random.seed(5)
    def cono(eje, abre, a, z):
        def f(i):
            d = (Vector(eje) + Vector((random.gauss(0, abre), random.gauss(0, abre), random.gauss(0, abre)))).normalized(); return d, a + (z - a) * random.random() ** 1.5, random.uniform(1.0, 3.2)
        return f
    gotas(1900, C, cono(B, .34, .10, .95), jugo, .0008, .0085); gotas(500, C, cono(-B, .42, .12, .50), jugo, .0007, .0055); gotas(1100, C, cono((0, 0, .1), 1.0, .14, .55), jugo, .0008, .0075)
    trozo = pu
    for _ in range(46):
        d = (B * random.uniform(-.3, 1.3) + Vector((random.gauss(0, .5), random.gauss(0, .5), random.gauss(0, .5)))).normalized(); r = random.uniform(.004, .015)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r); o = bpy.context.object; o.location = C + d * random.uniform(.16, .62); o.scale = (random.uniform(.6, 1.4), random.uniform(.6, 1.3), random.uniform(.5, 1)); o.rotation_euler = (random.random() * 6, random.random() * 6, 0)
        at = o.data.attributes.new("pr", "FLOAT_VECTOR", "POINT"); s = Vector((random.random(), random.random(), random.random())) * .55; at.data.foreach_set("vector", [q for v in o.data.vertices for q in (v.co * 6 + s)])
        m = o.modifiers.new("d", "DISPLACE"); m.texture = te; m.strength = r * .9; o.data.materials.append(trozo); bpy.ops.object.shade_smooth()
    # el poste y su platito
    cil((0, 0, .53), .030, 1.06, mat("#4a5058", .35, .9, .1), "Z"); cil((0, 0, 1.068), .115, .026, mat("#d19a1f", .4, .1, .2, 30, "#5a4a22"), "Z", bisel=.004)
    bala(Matrix.Translation(C + B * .74 + Vector((0, -.02, .012))) @ B.to_track_quat("X", "Z").to_matrix().to_4x4(), .060, .0076)
    nave(corre=.8); mundo("#0c1016", .5)
    area((-.9, .9, 2.1), C, .9, .5, 34, "#ffd9a6"); area((1.4, 1.0, 1.7), C, .3, 1.4, 40, "#8fbcff"); area((-.6, -1.3, 1.9), C, .9, .9, 13, "#ffe9cf"); area((.8, -1.0, .6), C, .7, .3, 5, "#ff9c58"); area((1.1, -.5, 1.7), C + B * .74, .25, .25, 3.5, "#ffffff")
    camara((.02, -1.62, 1.30), (.17, 0, 1.225), 40, (0, -.10, 1.24), 5.6); revelar("juego_sandias", RJ, False, .1)

# ─────────────────────────────────────────────── LOS TRES MANIQUÍES
def maniqui():
    """El torso de gel del juego, con sus huesos y sus órganos, parado en el origen."""
    gel = bpy.data.materials.new("gel"); gel.use_nodes = True; nt = gel.node_tree; L = nt.links.new; b = nt.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.95, .80, .50, 1); b.inputs["Transmission Weight"].default_value = .90; b.inputs["IOR"].default_value = 1.07; b.inputs["Roughness"].default_value = .06; b.inputs["Subsurface Weight"].default_value = 1; b.inputs["Subsurface Radius"].default_value = (.06, .035, .014); b.inputs["Subsurface Scale"].default_value = 1; b.inputs["Coat Weight"].default_value = .7; b.inputs["Coat Roughness"].default_value = .06
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (.93, .84, .66, 1); lp = nt.nodes.new("ShaderNodeLightPath"); mx = nt.nodes.new("ShaderNodeMixShader"); L(lp.outputs["Is Shadow Ray"], mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); sal = nt.nodes["Material Output"]; L(mx.outputs[0], sal.inputs[0])
    va = nt.nodes.new("ShaderNodeVolumeAbsorption"); va.inputs[0].default_value = (.95, .62, .25, 1); va.inputs[1].default_value = 1.1; L(va.outputs[0], sal.inputs[1])
    antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(AQUI, "gel.glb")); P = [o for o in bpy.data.objects if o not in antes and o.type == "MESH"]
    for o in P:
        w = o.matrix_world.copy(); o.parent = None; o.data.transform(w); o.matrix_world = Matrix.Identity(4)
        if o.name.startswith("gel"): o.data.materials.clear(); o.data.materials.append(gel); s = o.modifiers.new("s", "SUBSURF"); s.levels = s.render_levels = 1
        else:
            c = o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3]; h = "#%02x%02x%02x" % tuple(int(255 * max(0, min(1, (x * 12.92 if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055)))) for x in c)
            hue = o.name.startswith("hueso"); m = mat(h, .42 if hue else .22, 0, .3, 60); q = m.node_tree.nodes["Principled BSDF"]; q.inputs["Subsurface Weight"].default_value = .25; q.inputs["Subsurface Radius"].default_value = (.01, .004, .003); q.inputs["Subsurface Scale"].default_value = .5; o.data.materials.clear(); o.data.materials.append(m)
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    print("PIEZAS", len(P)); return P

def mesa_gel(x, y, ac, am):
    caja((x, y, .735), (.74, .52, .035), ac, None, .004); caja((x, y, .20), (.80, .62, .03), ac, None, .004)
    for a in (-.30, .30):
        for c in (-.21, .21): caja((x + a, y + c, .47), (.06, .06, .5), ac, None, .004)
    for a in (-.12, .12):
        for c in (-1, 1): caja((x + a, y + c * .150, .79), (.13, .014, .075), am, None, .003)

def tres():
    P = maniqui(); ac = mat("#3b4149", .4, .8, .2, 30, "#6d747c"); am = mat("#d19a1f", .45, .1, .2, 30)
    lug = [(0, 0), (1.95, 2.1), (5.0, 5.0)]
    for k, (x, y) in enumerate(lug):
        for o in P:
            q = o if k == 0 else o.copy()
            if k: col.objects.link(q)
            q.location = (x, y, 0)
        mesa_gel(x, y, ac, am)
        area((x - 1.0, y + 1.0, 2.5), (x, y, 1.3), .7, .7, 42, "#ffd9a6"); area((x + 1.1, y + .7, 1.7), (x, y, 1.3), .25, 1.3, 34, "#8fbcff")
    # la bala, llegando, con su estela
    D = Vector((.93, .36, -.03)).normalized(); I = Vector((-.02, -.14, 1.32)); p = I - D * .40; bala(Matrix.Translation(p) @ D.to_track_quat("X", "Z").to_matrix().to_4x4(), .088, .0112); area(p + Vector((-.1, -.5, .5)), p, .3, .2, 3.0, "#ffffff")
    es = bpy.data.materials.new("e"); es.use_nodes = True; nt = es.node_tree; nt.nodes.clear(); em = nt.nodes.new("ShaderNodeEmission"); em.inputs[0].default_value = (1, .82, .58, 1); em.inputs[1].default_value = .9; t = nt.nodes.new("ShaderNodeBsdfTransparent"); m2 = nt.nodes.new("ShaderNodeMixShader"); lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = .5; iv = nt.nodes.new("ShaderNodeMath"); iv.operation = "MULTIPLY_ADD"; iv.inputs[1].default_value = -.10; iv.inputs[2].default_value = .10; nt.links.new(lw.outputs["Facing"], iv.inputs[0]); nt.links.new(iv.outputs[0], m2.inputs[0]); nt.links.new(t.outputs[0], m2.inputs[1]); nt.links.new(em.outputs[0], m2.inputs[2]); nt.links.new(m2.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    q = bpy.data.objects.new("q", None); col.objects.link(q); q.matrix_world = Matrix.Translation(p) @ (-D).to_track_quat("Z", "Y").to_matrix().to_4x4(); torno([(0, .0068), (.25, .010), (.9, .019), (1.8, .032)], es, q)
    nave(corre=1.2, frio=1100, tibia=480); mundo("#0c1016", .6); area((-.9, -1.9, 1.9), (0, 0, 1.3), .9, .9, 26, "#ffeed8"); area((1.2, -1.3, .8), (0, 0, 1.2), .5, .5, 7, "#ff9c58")
    sc.cycles.transmission_bounces = 12; sc.cycles.transparent_max_bounces = 24
    camara((-.98, -2.30, 1.47), (.46, 0, 1.235), 40, (0, -.10, 1.3), 4.0); revelar("juego_balas", RJ, False, .1)

# ─────────────────────────────────────────────── LA GUÍA: lo que se ve por la mira (la retícula se dibuja encima al traerla al juego)
def guia():
    maniqui(); mesa_gel(0, 0, mat("#3b4149", .4, .8, .2, 30, "#6d747c"), mat("#d19a1f", .45, .1, .2, 30)); nave(corre=1.0, frio=1300, tibia=900)
    # la manga de viento: sopla para la izquierda
    po = mat("#30363d", .4, .8); na = [mat("#e0701c", .7), mat("#e9e4da", .7)]; cil((.76, .9, 1.0), .015, 2.0, po, "Z")
    for k in range(6):
        a, b = .75 - .092 * k, .75 - .092 * (k + 1); z = 1.93 - .007 * k * k; cil(((a + b) / 2, .9, z - .004), .074 - .0065 * k, .095, na[k % 2], "X", None, .074 - .0065 * (k + 1)).rotation_euler = (0, -math.pi / 2 - .05 * k, 0)
    area((-1.0, 1.0, 2.5), (0, 0, 1.3), .7, .7, 46, "#ffd9a6"); area((1.1, .7, 1.7), (0, 0, 1.3), .25, 1.3, 38, "#8fbcff"); area((-.9, -1.9, 1.9), (0, 0, 1.3), .9, .9, 30, "#ffeed8"); area((.9, -1.6, 2.6), (.6, .5, 2.1), .6, .6, 26, "#ffffff")
    mundo("#0c1016", .6); sc.cycles.transmission_bounces = 12; sc.cycles.transparent_max_bounces = 24
    camara((.35, -9.5, 1.62), (.20, 0, 1.47), 165, (0, 0, 1.4), 4.5); revelar("juego_guia", RJ, False, .1)

# ─────────────────────────────────────────────── EL TIRO LIBRE: la mesada, el rifle y el pasillo con las placas
def libre():
    r = fusil("accuracy_international_awm", ()); lo, hi = caj(r); bpy.context.view_layer.update(); ra = bpy.data.objects.new("r", None); col.objects.link(ra)
    for o in r:
        if o.parent is None: o.parent = ra
    z0 = .92; ra.location = (-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2 + .1, z0 - lo.z); ra.rotation_euler = (0, 0, 0)
    me_ = mat("#2b2f34", .55, .5, .3, 20, "#4b525a"); go = mat("#14161a", .85, 0, .8, 90); caja((.35, .0, z0 - .03), (2.7, .86, .05), me_, None, .006); caja((.0, .02, z0 - .002), (.62, .80, .006), go, None, .003)
    la = mat("#c79a4a", .2, 1., .05, 160, None, 0, (1, 6, 1)); cu = mat("#b06a3e", .22, 1., .04, 160)
    def cart(M):
        q = bpy.data.objects.new("v", None); col.objects.link(q); q.matrix_world = M; R = .00745
        torno([(0, 0), (0, R * .5), (.0004, R * .93), (.0010, R), (.0026, R), (.0032, R * .86), (.0048, R * .86), (.0060, R * .985), (.052, R * .92), (.0565, R * .60), (.0692, R * .595)], la, q); torno([(.068, R * .575), (.0725, R * .575), (.0790, R * .50), (.0850, R * .36), (.0905, R * .17), (.0932, 0)], cu, q)
    for k in range(5): cart(Matrix.Translation((.24 + .021 * k, -.20 + .010 * (k % 2), z0)))
    for x, y, a in ((.30, -.31, .5), (.42, -.27, -.4)): cart(Matrix.Translation((x, y, z0 + .0076)) @ Matrix.Rotation(a, 4, "Z") @ Matrix.Rotation(math.pi / 2, 4, "Y"))
    pl = mat("#d8d2c4", .45, .3, .2, 14, "#7b7f84"); ro = mat("#c8321f", .5, .1); po = mat("#3b4149", .4, .8)
    for x, y, R in ((-.55, 5.2, .22), (.75, 8.5, .24), (-.9, 13, .27), (1.1, 19, .30), (-.4, 28, .34)):
        cil((x, y, .62), .025, 1.24, po, "Z"); cil((x, y, 1.42), R, .02, pl, "Y", bisel=.004); cil((x, y - .012, 1.42), R * .42, .006, ro, "Y"); area((x - .5, y - 1.4, 2.6), (x, y, 1.42), .5, .5, 30, "#ffe6c4")
    nave(corre=.0, frio=1200, tibia=900); area((-1.2, -.3, 2.3), (0, 0, z0), .9, .5, 60, "#ffd9a6"); area((1.3, .5, 1.7), (0, .1, z0), .25, 1.4, 50, "#8fbcff"); area((0, -1.2, 2.0), (0, 0, z0), .8, .3, 26, "#ffeed8")
    mundo("#0c1016", .5); camara((.55, -1.02, 1.37), (.02, .62, 1.06), 32, (0, .0, 1.0), 5.0); revelar("juego_libre", RJ, False, .1)

# ─────────────────────────────────────────────── LAS MEDALLAS del ranking (1 oro, 2 plata, 3 bronce)
def medalla(n):
    T = {1: ("#e0a83a", "#7a5418"), 2: ("#c9d0d8", "#6b747d"), 3: ("#b8733c", "#5d3617")}[n]; me_ = mat(T[0], .24, 1., 0, 3); ne = mat("#0d0f12", .5, .4, 0, 3); q = bpy.data.objects.new("q", None); col.objects.link(q)
    q.matrix_world = Matrix.Rotation(math.radians(-10), 4, "Z") @ Matrix.Rotation(math.radians(78), 4, "X"); R = 1.
    torno([(-.06, 0), (-.06, R * .94), (-.03, R), (.05, R), (.09, R * .965), (.09, R * .86), (.055, R * .83), (.055, 0)], me_, q)
    cil((0, 0, .058), R * .82, .012, ne, "Z", q)
    for k in range(48): a = math.tau * k / 48; caja((math.cos(a) * R * 1.0, math.sin(a) * R * 1.0, .01), (.07, .055, .075), me_, q, .012, 2, (0, 0, a))
    aro((0, 0, .066), R * .66, .018, me_, "Z", q)
    for k in range(4): a = k * math.pi / 2; caja((math.cos(a) * R * .70, math.sin(a) * R * .70, .068), (R * .24, .030, .024), me_, q, .005, 2, (0, 0, a))
    c = bpy.data.curves.new("t", "FONT"); c.body = str(n); c.size = 1.02; c.extrude = .035; c.bevel_depth = .012; c.bevel_resolution = 3; c.align_x = "CENTER"; c.align_y = "CENTER"; c.offset = .022; o = bpy.data.objects.new("t", c); col.objects.link(o); o.parent = q; o.location = (-.02, 0, .085); c.materials.append(me_)
    area((-2.2, -3.2, 3.0), (0, 0, 0), 3, .6, 260, "#fff0da"); area((2.6, -2.4, .4), (0, 0, 0), .5, 3, 150, "#9cc4ff"); area((0, -4.2, -.6), (0, 0, 0), 3, 1.2, 90, "#ffe0bc"); area((-3.0, .6, .6), (0, 0, 0), .4, 3, 200, "#ffc98c")
    mundo("#1b1e24", .8); camara((0, -7.2, .1), (0, 0, 0), 105); revelar("medalla_%d" % n, (384, 384), True, .1)

if QUE[0] == "medalla": medalla(int(QUE[1]))
elif QUE[1] in ("sandias", "guia", "libre"): {"sandias": sandia, "guia": guia, "libre": libre}[QUE[1]]()
else: tres()
