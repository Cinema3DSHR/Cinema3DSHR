"""Utilidades de modelado liviano para Blender (bpy + bmesh): torno, extrusión de perfiles, cajas y tubos con bisel,
materiales PBR sin texturas. Todo en metros. Marco del fusil: +Y = hacia la boca del cañón, +Z = arriba, X = derecha
(Blender). Al exportar a glTF queda caño hacia −Z y arriba +Y, como el resto de las armas del juego."""
import bpy, bmesh, math
from mathutils import Vector, Matrix

MATS = {}

# MODO DE CONSTRUCCIÓN (dueño, 21/12/2026: «fusiles de pocos polígonos pero con texturas que se vean muy bien»):
#   "juego": la malla que va al teléfono. Sin biseles de geometría, sin tornillos ni marcas pintadas (FINO) y sin los cortes
#            chicos (CORTE_FINO: dientes del riel, ranuras finas): todo eso vive en la textura horneada.
#   "alta":  la FUENTE del horneado: biseles reales de 3 segmentos, el doble de lados en las piezas de revolución, tornillos,
#            marcas y cortes finos. tools/rifle_builder/build.py la exporta y Cinema3DSHR hornea alta → juego (normales y
#            máscaras) en un atlas por fusil. Las dos versiones salen del MISMO código: nunca se desalinean.
MODO = "juego"
FINO = ("tornillo", "perno", "estria", "num_riel", "marca_safe", "marca_cero", "marca_blanca", "ajuste_disparador", "fino_")
CORTE_FINO = ("c_riel", "c_union", "c_nervio", "c_arca", "c_muesca", "c_fino")

def alta():
    return MODO == "alta"

def _base(n):
    return n.split(".")[0]

def es_fino(o):
    n = _base(o.name)
    return any(n.startswith(f) for f in FINO)

def mat(name, color, metal=0.0, rough=0.5, spec=0.5, coat=0.0, emit=None, alpha=1.0, trans=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Coat Weight"].default_value = coat
    if trans > 0:
        b.inputs["Transmission Weight"].default_value = trans
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
        m.blend_method = "BLEND"
    if emit:
        b.inputs["Emission Color"].default_value = (*emit, 1.0)
        b.inputs["Emission Strength"].default_value = 1.0
    MATS[name] = m
    return m

def std_mats():
    return {
        "alu": mat("anodizado_negro", (0.028, 0.028, 0.03), metal=0.0, rough=0.45, spec=0.45, coat=0.25),
        "steel": mat("acero_nitrurado", (0.025, 0.025, 0.027), metal=0.9, rough=0.32),
        "steel_bright": mat("acero_pulido", (0.55, 0.55, 0.56), metal=1.0, rough=0.18),
        "poly": mat("polimero", (0.03, 0.03, 0.032), metal=0.0, rough=0.7, spec=0.35),
        "rubber": mat("goma", (0.015, 0.015, 0.015), metal=0.0, rough=0.92),
        "cerakote": mat("cerakote_fde", (0.3, 0.23, 0.15), metal=0.0, rough=0.62),
        "brass": mat("laton", (0.78, 0.55, 0.22), metal=1.0, rough=0.25),
        "screw": mat("acero_tornillo", (0.09, 0.09, 0.095), metal=1.0, rough=0.35),   # cabezas de tornillo (detalles.py)
        "copper": mat("cobre", (0.75, 0.38, 0.2), metal=1.0, rough=0.25),
        "glass": mat("lente", (0.05, 0.12, 0.1), metal=0.3, rough=0.03, spec=1.0, coat=1.0),
        "accent": mat("acento_rojo", (0.55, 0.04, 0.03), metal=0.4, rough=0.4),
        "white": mat("marcas_blancas", (0.8, 0.8, 0.78), metal=0.0, rough=0.5),
        # culatas sintéticas / fibra (zona «culata»: su color por fusil va en la ficha → «acabado») y madera
        "stock": mat("culata", (0.035, 0.036, 0.038), metal=0.0, rough=0.75, spec=0.35),
        "wood": mat("madera", (0.25, 0.12, 0.05), metal=0.0, rough=0.5, coat=0.3),
    }

def _obj(name, bm, material, coll):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    if material:
        me.materials.append(material)
    return o

def finish(o, bevel=0.0012, seg=2, angle=35, smooth=True):
    """Bisel chico (los brillos de los bordes dan «detalle» sin polígonos) + normales endurecidas."""
    me = o.data
    if MODO == "juego":
        bevel = 0.0
    else:
        seg = max(seg, 3)
    if smooth:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(angle))
    if bevel > 0:
        m = o.modifiers.new("bisel", "BEVEL")
        m.width = bevel
        m.segments = seg
        m.limit_method = "ANGLE"
        m.angle_limit = math.radians(angle)
        m.harden_normals = True
        m.miter_outer = "MITER_ARC"
    # (las normales de la versión alta se rehacen en build.aplicar: bordes > 31° + ponderadas por área)
    return o

def lathe(name, prof, coll, material, segs=24, axis="Y", loc=(0, 0, 0), cap=True, bevel=0.0, angle=30):
    """Pieza de revolución: prof = [(posición a lo largo del eje, radio), ...]."""
    if MODO == "alta":
        segs = segs * 2
    bm = bmesh.new()
    rings = []
    for (a, r) in prof:
        ring = []
        for i in range(segs):
            t = 2 * math.pi * i / segs
            c, s = r * math.cos(t), r * math.sin(t)
            if axis == "Y":
                v = (c, a, s)
            elif axis == "X":
                v = (a, c, s)
            else:
                v = (c, s, a)
            ring.append(bm.verts.new(v))
        rings.append(ring)
    for k in range(len(rings) - 1):
        A, B = rings[k], rings[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            try:
                bm.faces.new((A[i], A[j], B[j], B[i]))
            except ValueError:
                pass
    if cap:
        for ring, flip in ((rings[0], True), (rings[-1], False)):
            f = bm.faces.new(ring if not flip else list(reversed(ring)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = _obj(name, bm, material, coll)
    o.location = loc
    return finish(o, bevel=bevel, angle=angle)

def prism(name, pts, width, coll, material, x=0.0, bevel=0.0012, angle=35, plane="YZ"):
    """Perfil 2D (y, z) extruido a lo ancho (X), centrado en x. plane='XY' usa (x, y) extruido en Z."""
    bm = bmesh.new()
    if plane == "YZ":
        vs = [bm.verts.new((x - width / 2, p[0], p[1])) for p in pts]
        n = Vector((1, 0, 0))
    elif plane == "XY":
        vs = [bm.verts.new((p[0], p[1], x - width / 2)) for p in pts]
        n = Vector((0, 0, 1))
    else:  # XZ, extruido en Y
        vs = [bm.verts.new((p[0], x - width / 2, p[1])) for p in pts]
        n = Vector((0, 1, 0))
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    nv = [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=nv, vec=n * width)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return finish(_obj(name, bm, material, coll), bevel=bevel, angle=angle)

def box(name, size, loc, coll, material, bevel=0.0012, rot=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    o = _obj(name, bm, material, coll)
    o.location = loc
    if rot:
        o.rotation_euler = rot
    return finish(o, bevel=bevel)

def cyl(name, r, depth, loc, coll, material, axis="Y", segs=16, bevel=0.0008, r2=None):
    a = depth / 2
    return lathe(name, [(-a, r), (a, r if r2 is None else r2)], coll, material, segs=segs, axis=axis, loc=loc, bevel=bevel)

def tube(name, pts, radius, coll, material, segs=8):
    """Varilla doblada (guardamonte, patas del bípode, manija del cerrojo): curva con bisel, convertida a malla."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (*p, 1.0)
    if MODO == "alta":
        segs = segs * 2
    cu.bevel_depth = radius
    cu.bevel_resolution = max(1, segs // 4 - 1)
    cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu)
    coll.objects.link(o)
    o.data.materials.append(material)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    o2 = bpy.data.objects.new(name, me)
    coll.objects.link(o2)
    me.materials.clear()
    me.materials.append(material)
    me.shade_smooth()
    return o2

def cut(o, cutter, solver="EXACT"):
    if MODO == "juego" and any(_base(cutter.name).startswith(f) for f in CORTE_FINO):
        bpy.data.objects.remove(cutter)      # corte fino: sólo en la textura
        return o
    m = o.modifiers.new("corte", "BOOLEAN")
    m.operation = "DIFFERENCE"
    m.object = cutter
    # en la versión alta siempre EXACT: el FAST deja caras largas y finas que el bisel sombrea con rayas (se hornean)
    if solver == "FAST" and bpy.app.version >= (5, 0, 0):
        solver = "FLOAT"          # Blender 5 le cambió el nombre (las máquinas de Cinema3DSHR usan 4.2)
    m.solver = "EXACT" if MODO == "alta" else solver
    cutter.hide_render = True
    cutter.hide_viewport = True
    # el bisel va después del corte
    for mm in list(o.modifiers):
        if mm.type == "BEVEL":
            o.modifiers.move(list(o.modifiers).index(mm), len(o.modifiers) - 1)
    return o

def cutters(name, coll, size, locs, rot=None):
    bm = bmesh.new()
    for l in locs:
        r = bmesh.ops.create_cube(bm, size=1.0)
        vs = r["verts"]
        bmesh.ops.scale(bm, vec=size, verts=vs)
        if rot:
            bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(rot[1], 3, rot[0]))
        bmesh.ops.translate(bm, verts=vs, vec=l)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o

def join(objs, name):
    """Une varias piezas (aplica sus modificadores) en una malla: menos llamadas de dibujo en el teléfono."""
    if MODO == "juego":
        quedan = [x for x in objs if not es_fino(x)]
        for o in objs:
            if o not in quedan:
                bpy.data.objects.remove(o)
        objs = quedan
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    mats = []
    for o in objs:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        me.transform(o.matrix_world)
        idx = {}
        for i, m in enumerate(me.materials):
            if m not in mats:
                mats.append(m)
            idx[i] = mats.index(m)
        for p in me.polygons:
            p.material_index = idx.get(p.material_index, 0)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    coll = objs[0].users_collection[0]
    for o in objs:
        bpy.data.objects.remove(o)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o

def tris(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    t = 0
    for o in objs:
        if o.type != "MESH" or o.hide_render:
            continue
        me = o.evaluated_get(dg).to_mesh()
        t += sum(len(p.vertices) - 2 for p in me.polygons)
        o.evaluated_get(dg).to_mesh_clear()
    return t
