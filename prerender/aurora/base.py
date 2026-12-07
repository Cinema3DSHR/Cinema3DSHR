"""Utilidades de Blender para el prerender de mapas (bpy 4.x / 5.x). Coordenadas del JUEGO → Blender:
   x_juego → X · y_juego (arriba) → Z · z_juego (hacia la cámara) → −Y.   Todo se arma con vértices en METROS DEL MUNDO (sin escalar objetos),
   así las texturas por coordenadas de objeto quedan continuas entre piezas y a escala real."""
import bpy, bmesh, math, os, random
from mathutils import Vector

TEX_DIR = os.path.abspath(os.environ.get("TEX_DIR", "texturas"))
_mats = {}
_imgs = {}

def P(x, y, z):
    return Vector((x, -z, y))

def _img(tex, kind, noncolor):
    p = os.path.join(TEX_DIR, tex, kind + ".jpg")
    if not os.path.exists(p):
        return None
    if p not in _imgs:
        im = bpy.data.images.load(p)
        im.colorspace_settings.name = "Non-Color" if noncolor else "sRGB"
        _imgs[p] = im
    return _imgs[p]

def _principled(nt):
    for n in nt.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n
    return None

def _set(bsdf, name, value):
    for k in (name,) + {"Emission Color": ("Emission",), "Transmission Weight": ("Transmission",), "Coat Weight": ("Clearcoat",)}.get(name, ()):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = value
            return

def pbr(name, tex, scale=2.0, tint=(1, 1, 1), rough=1.0, metal=None, normal=1.0, bevel=0.0, emit=None, emit_strength=0.0):
    """Material PBR por proyección de caja en metros del mundo. `scale` = metros que cubre UNA repetición de la textura."""
    key = (name, tex, scale, tuple(tint), rough, metal, normal, bevel, emit, emit_strength)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = _principled(nt)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1 / scale, 1 / scale, 1 / scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    def tex_node(kind, noncolor):
        im = _img(tex, kind, noncolor)
        if im is None:
            return None
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        t.projection = "BOX"
        t.projection_blend = 0.25
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t

    d = tex_node("diff", False)
    if d:
        if tuple(tint) != (1, 1, 1):
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1.0
            mix.inputs[7].default_value = (*tint, 1)
            nt.links.new(d.outputs["Color"], mix.inputs[6])
            nt.links.new(mix.outputs[2], b.inputs["Base Color"])
        else:
            nt.links.new(d.outputs["Color"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*tint, 1)
    arm = tex_node("arm", True)
    if arm:
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(arm.outputs["Color"], sep.inputs["Color"])
        if rough != 1.0:
            mr = nt.nodes.new("ShaderNodeMath")
            mr.operation = "MULTIPLY"
            mr.inputs[1].default_value = rough
            nt.links.new(sep.outputs["Green"], mr.inputs[0])
            nt.links.new(mr.outputs[0], b.inputs["Roughness"])
        else:
            nt.links.new(sep.outputs["Green"], b.inputs["Roughness"])
        if metal is None and False:
            nt.links.new(sep.outputs["Blue"], b.inputs["Metallic"])
    else:
        b.inputs["Roughness"].default_value = min(rough, 1.0) if rough != 1.0 else 0.6
    if metal is not None:
        b.inputs["Metallic"].default_value = metal
    nor = tex_node("nor", True)
    if nor:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal
        nt.links.new(nor.outputs["Color"], nm.inputs["Color"])
        last = nm.outputs["Normal"]
    else:
        last = None
    if bevel > 0:
        bv = nt.nodes.new("ShaderNodeBevel")
        bv.inputs["Radius"].default_value = bevel
        bv.samples = 4
        if last:
            nt.links.new(last, bv.inputs["Normal"])
        last = bv.outputs["Normal"]
    if last:
        nt.links.new(last, b.inputs["Normal"])
    if emit:
        _set(b, "Emission Color", (*emit, 1))
        _set(b, "Emission Strength", emit_strength)
    _mats[key] = m
    return m

def color(name, rgb, rough=0.5, metal=0.0, emit=None, strength=0.0, alpha=1.0, bevel=0.0):
    key = ("c", name, tuple(rgb), rough, metal, emit, strength, alpha, bevel)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = _principled(m.node_tree)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    if emit:
        _set(b, "Emission Color", (*emit, 1))
        _set(b, "Emission Strength", strength)
    if bevel > 0:
        bv = m.node_tree.nodes.new("ShaderNodeBevel")
        bv.inputs["Radius"].default_value = bevel
        bv.samples = 4
        m.node_tree.links.new(bv.outputs["Normal"], b.inputs["Normal"])
    _mats[key] = m
    return m

def emissive(name, rgb, strength):
    return color(name, tuple(c * 0.15 for c in rgb), rough=0.4, emit=rgb, strength=strength)

def glass(name="vidrio", rgb=(0.8, 0.95, 1.0), rough=0.03, tint_strength=0.0):
    key = ("g", name, rgb, rough)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = _principled(m.node_tree)
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Roughness"].default_value = rough
    _set(b, "Transmission Weight", 1.0)
    if "IOR" in b.inputs:
        b.inputs["IOR"].default_value = 1.45
    _mats[key] = m
    return m

def _link(obj, coll):
    coll.objects.link(obj)
    return obj

COLL = None
def collection():
    global COLL
    if COLL is None:
        COLL = bpy.data.collections.new("Aurora")
        bpy.context.scene.collection.children.link(COLL)
    return COLL

def box(x0, x1, y0, y1, z0, z1, mat, name="caja"):
    """Caja alineada a los ejes, en coordenadas del JUEGO (x, y arriba, z hacia la cámara)."""
    a = P(min(x0, x1), min(y0, y1), min(z0, z1))
    c = P(max(x0, x1), max(y0, y1), max(z0, z1))
    xs = sorted([a.x, c.x]); ys = sorted([a.y, c.y]); zs = sorted([a.z, c.z])
    v = [(xs[i], ys[j], zs[k]) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = False
    me.calc_normals() if hasattr(me, "calc_normals") else None
    return _link(ob, collection())

def cyl(x, y0, y1, z, r, mat, name="cil", seg=24, axis="y", r2=None):
    """Cilindro/cono con eje vertical (axis='y' del juego) u horizontal en x o z."""
    bm = bmesh.new()
    if axis == "y":
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=(y1 - y0))
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=__import__("mathutils").Matrix.Rotation(0, 3, "X"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=(x, -z, (y0 + y1) / 2))
    else:
        bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=(y1 - y0))
        import mathutils
        rot = mathutils.Matrix.Rotation(math.pi / 2, 3, "Y") if axis == "x" else mathutils.Matrix.Rotation(math.pi / 2, 3, "X")
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=rot)
        bmesh.ops.translate(bm, verts=bm.verts, vec=(x, -z, (y0 + y1) / 2) if axis == "z" else ((y0 + y1) / 2, -z, x))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return _link(ob, collection())

def sphere(x, y, z, r, mat, name="esfera", seg=24):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
    bmesh.ops.translate(bm, verts=bm.verts, vec=(x, -z, y))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return _link(ob, collection())

def torus(x, y, z, R, r, mat, name="toro", axis="z"):
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=48, minor_segments=12, location=P(x, y, z))
    ob = bpy.context.active_object
    if axis == "z":      # anillo mirando a la cámara
        ob.rotation_euler = (math.pi / 2, 0, 0)
    ob.data.materials.append(mat)
    for c in ob.users_collection:
        c.objects.unlink(ob)
    collection().objects.link(ob)
    bpy.ops.object.shade_smooth()
    return ob

def area_light(x, y, z, w, d, color_rgb, power, name="luz", direction="down"):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"
    ld.size = w
    ld.size_y = d
    ld.color = color_rgb
    ld.energy = power
    ob = bpy.data.objects.new(name, ld)
    ob.location = P(x, y, z)
    ob.rotation_euler = {"down": (0, 0, 0), "front": (math.pi / 2, 0, 0), "back": (-math.pi / 2, 0, 0)}.get(direction, (0, 0, 0))
    return _link(ob, collection())

def point_light(x, y, z, color_rgb, power, radius=0.1, name="punto"):
    ld = bpy.data.lights.new(name, "POINT")
    ld.color = color_rgb
    ld.energy = power
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = P(x, y, z)
    return _link(ob, collection())

def rng(seed):
    return random.Random(seed)
