"""Horneado de la TORRE para el juego (se ejecuta DENTRO de torre.py, con su escena: materiales, nubes, cielo y sol de la hora).
Pedido del dueño (20/12/2026): «la pared es un render de frente nomás»: todo lo que está debajo de la azotea (fachada, borde de la
losa, lámparas, carteles) se hornea sobre UN plano de frente (12 franjas de 3,3 m, selected-to-active desde la geometría
real); lo jugable (la azotea y lo que hay arriba) conserva sus caras, con densidad por cara: 70 px/m lo que mira al enemigo,
48 el piso, 45 costados y techos, 25 lo de atrás, abajo y adentro.
Teselas: «t<i>_<j>» (8 × 6 sobre la azotea) y «f<k>» (franja k de la fachada) = 60 trabajos. Salida: torre_<tesela>.png + .json"""
import bmesh, math
TES = FRANJA_S
PREF = "torre"
PPM = float(os.environ.get("PPM", "70")); MAXN = int(os.environ.get("MAX_ATLAS", "4096"))
NX, NZ = int(os.environ.get("NX", "8")), int(os.environ.get("NZ", "6"))
X0, X1, Z0, Z1 = -20.0, 20.0, -26.0, 1.6          # azotea (coords de Godot)
Y_CORTE = -0.2                                    # debajo de esto: fachada (va al plano). La cara de arriba de la losa (y = −0,06,
                                                  # lo que se ve por las juntas de las baldosas) es del piso: si iba al plano, por las
                                                  # juntas se veían las nubes (corrida 50599429582)
Z_PL = 0.06                                       # el plano de la fachada (apenas delante de los paños de hormigón)
Y_BAJO = -float(os.environ.get("FACHADA_VISIBLE", "18"))   # hasta dónde baja el plano (más abajo siempre hay nubes)
NFR = int(os.environ.get("NFR", "12"))
D_FRENTE = PPM; D_PISO = float(os.environ.get("D_PISO", "48")); D_MEDIA = float(os.environ.get("D_MEDIA", "45")); D_BAJA = float(os.environ.get("D_BAJA", "25")); D_JUNTA = float(os.environ.get("D_JUNTA", "8"))

def to_godot(v):
    return (round(v.x, 4), round(v.z, 4), round(-v.y, 4))

# gestión de color igual a la foto (torre.py la pone después de este punto)
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
for lk in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try: sc.view_settings.look = lk; break
    except Exception: pass
sc.view_settings.exposure = float(os.environ.get("EXPOSICION", "0.6" if NOCHE else "0.0"))      # de noche +0,6 como la foto de control
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS
cy.use_adaptive_sampling = False; cy.use_denoising = False
try: cy.use_light_tree = True        # de noche hay 42 lámparas: el árbol de luces evita ruido y tiempo
except Exception: pass
cy.max_bounces = 8; cy.diffuse_bounces = 8; cy.glossy_bounces = 3; cy.transmission_bounces = 3; cy.sample_clamp_indirect = 8; cy.seed = 1234
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"

# carteles (texto) → malla, para que entren al horneado de la fachada
bpy.context.view_layer.update()
for o in list(TORRE.objects):
    if o.type == "FONT":
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.convert(target="MESH")

# cada malla se parte en lo jugable (queda en el objeto) y la fachada (objeto aparte, fuente del plano)
OBJS_J = []; FACH = []
for o in [x for x in TORRE.objects if x.type == "MESH"]:
    bm = bmesh.new(); bm.from_mesh(o.data); bf = bm.copy()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if (o.matrix_world @ f.calc_center_median()).z < Y_CORTE], context="FACES")
    bmesh.ops.delete(bf, geom=[f for f in bf.faces if (o.matrix_world @ f.calc_center_median()).z >= Y_CORTE], context="FACES")
    if len(bf.faces):
        me = bpy.data.meshes.new(o.name + "_fach"); bf.to_mesh(me)
        for m_ in o.data.materials: me.materials.append(m_)
        of = bpy.data.objects.new(me.name, me); of.matrix_world = o.matrix_world; TORRE.objects.link(of); FACH.append(of)
    bf.free()
    bm.to_mesh(o.data); bm.free()
    if len(o.data.polygons): OBJS_J.append(o)
print("jugables", len(OBJS_J), "fachada", len(FACH), sum(len(f.data.polygons) for f in FACH), "caras")

def tesela_de(c):
    gx, gz = c.x, -c.y
    SX, SZ = (X1 - X0) / NX, (Z1 - Z0) / NZ
    i = min(NX - 1, max(0, int(math.floor((gx - X0) / SX)))); j = min(NZ - 1, max(0, int(math.floor((gz - Z0) / SZ))))
    return i, j

def densidad(mat, c, nb):
    nx, ny, nz = nb.x, nb.z, -nb.y              # normal en ejes de Godot (z = hacia el enemigo)
    gy = c.z
    if mat in ("m_interior",): return D_BAJA
    if gy < -0.03: return D_JUNTA               # la losa debajo de las baldosas: sólo se ve por juntas de 2 cm
    if ny < -0.5: return D_BAJA                 # caras de abajo
    if nz < -0.4: return D_BAJA                 # miran para atrás: nadie las ve
    if ny > 0.5: return D_PISO if gy < 0.3 else D_MEDIA   # piso de la azotea / techos de cosas
    if nz > 0.4: return D_FRENTE                # de frente al enemigo
    return D_MEDIA                              # costados

def escalar_islas(me, k_cara):
    """Achica cada isla de UV según la densidad de sus caras (todas las caras de una isla tienen la misma: se separaron antes)."""
    uva = me.uv_layers["atlas"].data
    padre = list(range(len(me.polygons)))
    def raiz(i):
        while padre[i] != i: padre[i] = padre[padre[i]]; i = padre[i]
        return i
    arista = {}
    for p in me.polygons:
        for li in p.loop_indices:
            l = me.loops[li]; e = l.edge_index
            arista.setdefault(e, []).append((p.index, l.vertex_index, tuple(round(x, 6) for x in uva[li].uv)))
    for e, lst in arista.items():
        if len(lst) != 2: continue
        (pa, va, ua), (pb, vb, ub) = lst
        # dos caras comparten la isla si el vértice de arranque de cada lado tiene la misma UV en las dos
        uv_a = {}; uv_b = {}
        for p_, d_ in ((pa, uv_a), (pb, uv_b)):
            for li in me.polygons[p_].loop_indices:
                d_[me.loops[li].vertex_index] = tuple(round(x, 6) for x in uva[li].uv)
        ed = me.edges[e].vertices
        if all(uv_a.get(v) == uv_b.get(v) for v in ed):
            ra, rb = raiz(pa), raiz(pb)
            if ra != rb: padre[ra] = rb
    islas = {}
    for p in me.polygons: islas.setdefault(raiz(p.index), []).append(p.index)
    print("islas", len(islas), "caras", len(me.polygons))
    for r, caras in islas.items():
        k = k_cara[caras[0]]
        if abs(k - 1.0) < 1e-3: continue
        lis = [li for c_ in caras for li in me.polygons[c_].loop_indices]
        cx = sum(uva[li].uv.x for li in lis) / len(lis); cy = sum(uva[li].uv.y for li in lis) / len(lis)
        for li in lis:
            u = uva[li].uv; uva[li].uv = (cx + (u.x - cx) * k, cy + (u.y - cy) * k)

def hornear(tes):
    ti, tj = [int(x) for x in tes[1:].split("_")]
    partes = []; respaldo = {}
    for src in OBJS_J:
        respaldo[src] = src.data.copy()
        bm = bmesh.new(); bm.from_mesh(src.data); resto = bm.copy()
        kill = [f for f in bm.faces if tesela_de(f.calc_center_median()) != (ti, tj)]
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        quedan = [f for f in resto.faces if tesela_de(f.calc_center_median()) == (ti, tj)]
        bmesh.ops.delete(resto, geom=quedan, context="FACES")
        resto.to_mesh(src.data); resto.free()
        if len(bm.faces) == 0: bm.free(); continue
        me = bpy.data.meshes.new(f"z_{tes}_{src.name}"); bm.to_mesh(me); bm.free()
        me.materials.append(src.data.materials[0])
        o = bpy.data.objects.new(me.name, me); sc.collection.objects.link(o); partes.append(o)
    if not partes:
        print("aviso: tesela vacía", tes); return
    bpy.ops.object.select_all(action="DESELECT")
    for o in partes: o.select_set(True)
    bpy.context.view_layer.objects.active = partes[0]; bpy.ops.object.join(); jo = bpy.context.view_layer.objects.active; me = jo.data
    # caras largas (tablas de 24 m, el borde de la tarima) se cortan cada CORTE m: si no, una sola isla ocupa todo el alto del atlas
    # y el resto queda vacío (el atlas salía 2–4 veces más grande de lo necesario)
    # Sólo las caras GRANDES (más de CORTE_MIN m de lado), cada 8 m: cortar todo cada 2,5 m sumaba 60 % de triángulos (corrida
    # 50412088708: 73 mil contra 45 mil); así suma ~17 % y el atlas queda igual de chico (prueba t5_3: 1728 → 960 px).
    CORTE = float(os.environ.get("CORTE", "8.0")); CORTE_MIN = float(os.environ.get("CORTE_MIN", "10.0"))
    bm = bmesh.new(); bm.from_mesh(me)
    def grandes():
        out = []
        for f in bm.faces:
            vs = [v.co for v in f.verts]
            if max(max(c[k] for c in vs) - min(c[k] for c in vs) for k in range(3)) > CORTE_MIN: out.append(f)
        return out
    mn = [min(v.co[k] for v in bm.verts) for k in range(3)]; mx = [max(v.co[k] for v in bm.verts) for k in range(3)]
    for k in range(3):
        nrm = [0.0, 0.0, 0.0]; nrm[k] = 1.0
        x = math.floor(mn[k] / CORTE) * CORTE + CORTE
        while x < mx[k]:
            fs = grandes()
            if not fs: break
            g = list({v for f in fs for v in f.verts}) + list({e for f in fs for e in f.edges}) + fs
            r = bmesh.ops.bisect_plane(bm, geom=g, plane_co=(x if k == 0 else 0, x if k == 1 else 0, x if k == 2 else 0), plane_no=nrm)
            cortes = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge) and len(e.link_faces) == 2]
            if cortes: bmesh.ops.split_edges(bm, edges=cortes)     # costura: cada pedazo es su propia isla de UV
            x += CORTE
    bm.to_mesh(me); bm.free()
    uv = me.uv_layers.new(name="atlas"); me.uv_layers.active = uv
    nombres = [s_.material.name for s_ in jo.material_slots]
    # densidad por cara (px/m): lo que se ve de frente a PPM; techos, red, cara de atrás, interior y abajo a la mínima
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    clase = {}
    for f in bm.faces:
        clase[f.index] = densidad(nombres[f.material_index], f.calc_center_median(), f.normal)
    bordes = [e for e in bm.edges if len(e.link_faces) == 2 and clase[e.link_faces[0].index] != clase[e.link_faces[1].index]]
    if bordes:
        bmesh.ops.split_edges(bm, edges=bordes)
    bm.to_mesh(me); bm.free()
    dcara = []
    bm = bmesh.new(); bm.from_mesh(me)
    for f in bm.faces:
        dcara.append(densidad(nombres[f.material_index], f.calc_center_median(), f.normal))
    bm.free()
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    escalar_islas(me, [d_ / PPM for d_ in dcara])
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
    try:
        bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=0.003)
    except TypeError:
        bpy.ops.uv.pack_islands(rotate=True, margin=0.003)
    bpy.ops.object.mode_set(mode="OBJECT")
    uva = me.uv_layers["atlas"].data; Ar = 0.0; Auv = 0.0; Arp = 0.0; por = {}; _uvc = {}
    for p in me.polygons:
        pts = [uva[li].uv for li in p.loop_indices]; s = 0.0
        for k in range(len(pts)): q0, q1 = pts[k], pts[(k + 1) % len(pts)]; s += q0.x * q1.y - q1.x * q0.y
        Auv += abs(s) * 0.5; Ar += p.area; d_ = dcara[p.index]; Arp += p.area * (d_ / PPM) ** 2
        por[d_] = por.get(d_, 0.0) + p.area
        _uvc[d_] = _uvc.get(d_, 0.0) + abs(s) * 0.5
    print("uv/m por clase", {k: round(math.sqrt(_uvc[k] / max(por[k], 1e-9)), 5) for k in por})
    if os.environ.get("DEBUG_UV"):
        xs=[uva[i].uv.x for i in range(len(uva))]; ys=[uva[i].uv.y for i in range(len(uva))]
        print("uv bbox", min(xs), max(xs), min(ys), max(ys))
        big = sorted(me.polygons, key=lambda p_: -p_.area)[:5]
        for p_ in big: print("cara grande", round(p_.area,2), nombres[p_.material_index], dcara[p_.index], [tuple(round(c,1) for c in me.vertices[v].co) for v in p_.vertices][:4])
    dens = math.sqrt(Auv / max(Arp, 1e-6)); n = int(math.ceil(PPM / max(dens, 1e-6) / 64.0) * 64); n = max(256, min(MAXN, n))
    print(tes, "área m2", round(Ar, 1), "por densidad", {k: round(v, 1) for k, v in sorted(por.items())}, "atlas", n, "px/m logrado (frente)", round(n * dens, 1))
    im = bpy.data.images.new("atlas_" + tes, n, n, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"
    nodos = []
    for s in jo.material_slots:
        t = s.material.node_tree; nd = t.nodes.new("ShaderNodeTexImage"); nd.image = im; t.nodes.active = nd; nodos.append((t, nd))
    b = sc.render.bake; b.use_pass_direct = True; b.use_pass_indirect = True; b.use_pass_color = True
    b.margin = 8; b.margin_type = "EXTEND"; b.use_clear = True; b.use_selected_to_active = False; b.target = "IMAGE_TEXTURES"
    bpy.ops.object.select_all(action="DESELECT"); jo.select_set(True); bpy.context.view_layer.objects.active = jo
    bpy.ops.object.bake(type="COMBINED")
    guias = None
    if os.environ.get("SIN_DENOISE") != "1":
        import numpy as _np
        m0 = sc.cycles.samples; sc.cycles.samples = 1
        al = bpy.data.images.new("alb_" + tes, n, n, alpha=False, float_buffer=True); al.colorspace_settings.name = "Linear Rec.709"
        no = bpy.data.images.new("nor_" + tes, n, n, alpha=False, float_buffer=True); no.colorspace_settings.name = "Non-Color"
        for t, nd in nodos: nd.image = al
        b.use_pass_direct = False; b.use_pass_indirect = False; b.use_pass_color = True
        bpy.ops.object.bake(type="DIFFUSE")
        for t, nd in nodos: nd.image = no
        b.normal_space = "OBJECT"; b.normal_r = "POS_X"; b.normal_g = "POS_Y"; b.normal_b = "POS_Z"
        bpy.ops.object.bake(type="NORMAL")
        q = _np.empty(n * n * 4, dtype=_np.float32); no.pixels.foreach_get(q); q = q.reshape(-1, 4)
        q[:, :3] = q[:, :3] * 2.0 - 1.0; no.pixels.foreach_set(q.ravel())
        sc.cycles.samples = m0; b.use_pass_direct = True; b.use_pass_indirect = True
        guias = (al, no)
    for t, nd in nodos: t.nodes.remove(nd)
    ruta = os.path.join(OUT, f"{PREF}_{tes}.png"); guardar(im, ruta, guias)
    data = {"v": [], "uv": [], "n": 0}
    me.calc_loop_triangles()
    for tri in me.loop_triangles:
        for li in tri.loops:                  # mismo orden que piso.py (el juego dibuja las dos caras)
            co = jo.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            data["v"].extend(to_godot(co)); u = uva[li].uv; data["uv"].extend((round(u.x, 5), round(1.0 - u.y, 5)))
        data["n"] += 1
    json.dump({"tesela": tes, "atlas": n, "px_m": round(n * dens, 1), "densidades": [D_FRENTE, D_PISO, D_MEDIA, D_BAJA, D_JUNTA], "area_m2": round(Ar, 1), "muestras": MUESTRAS, "semilla": D["semilla"], "malla": data},
              open(os.path.join(OUT, f"{PREF}_{tes}.json"), "w"), separators=(",", ":"))
    bpy.data.objects.remove(jo)
    for src, m0 in respaldo.items():
        old = src.data; src.data = m0; bpy.data.meshes.remove(old)
    print("LISTO", tes, ruta)

def guardar(im, ruta, guias=None):
    """Denoise (OpenImageDenoise del compositor con guías de albedo y normal) + la misma gestión de color del render."""
    if os.environ.get("SIN_DENOISE") == "1":
        im.save_render(ruta, scene=sc); return
    try:
        n = im.size[0]
        ds = bpy.data.scenes.new("den"); ds.render.engine = "CYCLES"; ds.render.resolution_x, ds.render.resolution_y = im.size[0], im.size[1]; ds.render.resolution_percentage = 100
        cam = bpy.data.objects.new("dcam", bpy.data.cameras.new("dcam")); ds.collection.objects.link(cam); ds.camera = cam
        ds.view_settings.view_transform = sc.view_settings.view_transform
        try: ds.view_settings.look = sc.view_settings.look
        except Exception: pass
        ds.view_settings.exposure = sc.view_settings.exposure
        ds.render.image_settings.file_format = "PNG"; ds.render.image_settings.color_depth = "8"; ds.render.filepath = ruta
        ds.use_nodes = True; t = ds.node_tree
        for nd in list(t.nodes): t.nodes.remove(nd)
        ni = t.nodes.new("CompositorNodeImage"); ni.image = im; dn = t.nodes.new("CompositorNodeDenoise")
        co = t.nodes.new("CompositorNodeComposite"); t.links.new(ni.outputs["Image"], dn.inputs["Image"]); t.links.new(dn.outputs["Image"], co.inputs["Image"])
        if guias:
            ga = t.nodes.new("CompositorNodeImage"); ga.image = guias[0]; gn = t.nodes.new("CompositorNodeImage"); gn.image = guias[1]
            t.links.new(ga.outputs["Image"], dn.inputs["Albedo"]); t.links.new(gn.outputs["Image"], dn.inputs["Normal"])
            try: dn.prefilter = "ACCURATE"
            except Exception: pass
        ds.cycles.samples = 1
        bpy.ops.render.render(write_still=True, scene="den"); bpy.data.scenes.remove(ds)
    except Exception as e:
        print("aviso: sin denoise del compositor:", e); im.save_render(ruta, scene=sc)


def hornear_fachada(tes):
    """Franja k del plano de la fachada: se hornea desde la geometría real (selected-to-active) y queda un quad."""
    k = int(tes[1:]); a = -20.0 + 40.0 * k / NFR; b = -20.0 + 40.0 * (k + 1) / NFR
    w = max(64, int(round((b - a) * PPM))); h = max(64, int(round(-Y_BAJO * PPM)))
    bm = bmesh.new()
    vs = [bm.verts.new(gb(a, Y_BAJO, Z_PL)), bm.verts.new(gb(b, Y_BAJO, Z_PL)), bm.verts.new(gb(b, 0.0, Z_PL)), bm.verts.new(gb(a, 0.0, Z_PL))]
    f = bm.faces.new(vs)                         # normal hacia −y de Blender (= +z de Godot, hacia el enemigo)
    f.normal_update()
    if f.normal.y > 0: f.normal_flip()
    uvl = bm.loops.layers.uv.new("atlas")
    for l in f.loops:
        g = to_godot(l.vert.co); l[uvl].uv = ((g[0] - a) / (b - a), (g[1] - Y_BAJO) / -Y_BAJO)
    me = bpy.data.meshes.new("plano_" + tes); bm.to_mesh(me); bm.free()
    pl = bpy.data.objects.new(me.name, me); sc.collection.objects.link(pl)
    mt = bpy.data.materials.new("m_plano"); mt.use_nodes = True; me.materials.append(mt)
    im = bpy.data.images.new("atlas_" + tes, w, h, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"
    nd = mt.node_tree.nodes.new("ShaderNodeTexImage"); nd.image = im; mt.node_tree.nodes.active = nd
    bk = sc.render.bake; bk.use_selected_to_active = True; bk.cage_extrusion = 1.9; bk.max_ray_distance = 2.6
    bk.use_pass_direct = True; bk.use_pass_indirect = True; bk.use_pass_color = True; bk.margin = 8; bk.margin_type = "EXTEND"
    bk.use_clear = True; bk.target = "IMAGE_TEXTURES"
    bpy.ops.object.select_all(action="DESELECT")
    for o in FACH: o.select_set(True)
    pl.select_set(True); bpy.context.view_layer.objects.active = pl
    bpy.ops.object.bake(type="COMBINED")
    guias = None
    if os.environ.get("SIN_DENOISE") != "1":
        import numpy as _np
        m0 = sc.cycles.samples; sc.cycles.samples = 1
        al = bpy.data.images.new("alb_" + tes, w, h, alpha=False, float_buffer=True); al.colorspace_settings.name = "Linear Rec.709"
        no = bpy.data.images.new("nor_" + tes, w, h, alpha=False, float_buffer=True); no.colorspace_settings.name = "Non-Color"
        nd.image = al; bk.use_pass_direct = False; bk.use_pass_indirect = False; bk.use_pass_color = True
        bpy.ops.object.bake(type="DIFFUSE")
        nd.image = no; bk.normal_space = "OBJECT"; bk.normal_r = "POS_X"; bk.normal_g = "POS_Y"; bk.normal_b = "POS_Z"
        bpy.ops.object.bake(type="NORMAL")
        q = _np.empty(w * h * 4, dtype=_np.float32); no.pixels.foreach_get(q); q = q.reshape(-1, 4)
        q[:, :3] = q[:, :3] * 2.0 - 1.0; no.pixels.foreach_set(q.ravel())
        sc.cycles.samples = m0; guias = (al, no)
    ruta = os.path.join(OUT, f"{PREF}_{tes}.png"); guardar(im, ruta, guias)
    data = {"v": [], "uv": [], "n": 0}
    uva = me.uv_layers["atlas"].data
    me.calc_loop_triangles()
    for tri in me.loop_triangles:
        for li in tri.loops:
            data["v"].extend(to_godot(me.vertices[me.loops[li].vertex_index].co)); u = uva[li].uv
            data["uv"].extend((round(u.x, 5), round(1.0 - u.y, 5)))
        data["n"] += 1
    json.dump({"tesela": tes, "atlas": [w, h], "px_m": PPM, "muestras": MUESTRAS, "semilla": D["semilla"], "malla": data},
              open(os.path.join(OUT, f"{PREF}_{tes}.json"), "w"), separators=(",", ":"))
    print("LISTO", tes, ruta, w, "x", h)

if TES.startswith("f"):
    hornear_fachada(TES)
elif TES == "todas":
    for i in range(NX):
        for j in range(NZ): hornear(f"t{i}_{j}")
    for k in range(NFR): hornear_fachada(f"f{k}")
else:
    hornear(TES)
