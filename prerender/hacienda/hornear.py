"""HORNEA una región (4 × 4 m) de la HACIENDA (copia adaptada de prerender/c90/hornear.py): cada cara visible de cada objeto + el piso, con TODA la luz de Cycles, para armar el mapa en Godot con cajas sin luces.
Uso:  python3 con bpy: sys.argv = ['x','--','hacienda.json','col,fila','salida_dir','muestras'] y runpy escena.py antes (ver .github/workflows/hornear_hacienda.yml)
Salida (para la región c,f):  hb_c_f_piso.png (piso, 192 px/m)  ·  hb_c_f_obj.png (atlas de todas las caras de objetos)  ·  hb_c_f.json (mallas con UV: piso y objetos).
Regla: sólo se hornean las caras que se VEN (sin la base ni las pegadas a otro objeto). Sin curvas salvo macetas, setos y hojas (mallas livianas)."""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
S = json.load(open(a[0])); modo = a[1]; OUT = a[2]; SAMPLES = int(a[3]) if len(a) > 3 else 128
os.makedirs(OUT, exist_ok=True)
C, F = [int(v) for v in modo.split(",")]
rx, rz, rw, rd = S["rect"]; T = 4.0
x0 = rx + C * T; z0 = rz + F * T; x1 = x0 + T; z1 = z0 + T
FLOOR_PPM = float(os.environ.get("FLOOR_PPM", "96")); OBJ_PPM = float(os.environ.get("OBJ_PPM", "96")); MAXN = int(os.environ.get("MAX_ATLAS", "2048"))
sc = bpy.context.scene
tag = f"{C}_{F}"

# ------------------------------------------------------------------ la misma gestión de color que el render de mosaicos
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = SAMPLES
cy.use_adaptive_sampling = False; cy.use_denoising = False
cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.glossy_bounces = 3; cy.transmission_bounces = 4
cy.sample_clamp_indirect = 8; cy.seed = 1234
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
try: sc.view_settings.look = "AgX - Medium High Contrast" if "AgX" in vt else "None"
except Exception: pass
sc.view_settings.exposure = float(os.environ.get("EXPOSICION", sc.get("exposicion", 0.7)))
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"

# ------------------------------------------------------------------ sin biseles (las cajas del juego son cajas limpias)
for ob in bpy.data.objects:
    for m in list(ob.modifiers):
        ob.modifiers.remove(m)

# ------------------------------------------------------------------ cajas de todo el mapa (para saber qué caras quedan tapadas por otro objeto)
boxes = []
for j, p in enumerate(S["partes"]):
    if p["s"] != "box" or p["m"] == "vidrio":
        continue
    _w, _h, _d = p["t"]; _r = 0.5 * math.hypot(_w, _d)
    if not (x0 - 1.0 - _r <= p["c"][0] <= x1 + 1.0 + _r and z0 - 1.0 - _r <= p["c"][1] <= z1 + 1.0 + _r):
        continue                                           # lejos de esta región: no puede tapar ninguna de sus caras
    if p.get("tag") == "puerta" and bpy.data.objects.get(f"puerta_{j}") is None:        # hoja viva (no pintada): no tapa caras de nadie
        continue
    w, h, d = p["t"]; x, z = p["c"]
    boxes.append((j, Vector((x, -z, p["y0"] + h / 2)), Vector((w / 2, d / 2, h / 2)), -math.radians(p.get("rot", 0.0))))

def inside_other(q, me_j):
    for j, c, hs, rot in boxes:
        if j == me_j:
            continue
        r = q - c
        cs, sn = math.cos(-rot), math.sin(-rot)
        lx = r.x * cs - r.y * sn; ly = r.x * sn + r.y * cs
        if abs(lx) < hs.x - 0.004 and abs(ly) < hs.y - 0.004 and abs(r.z) < hs.z - 0.004:
            return True
    return False

def set_uv_active(me, atlas_name):
    for l in me.uv_layers:
        l.active_render = (l.name == "UVMap")
    me.uv_layers.active = me.uv_layers[atlas_name]

def new_image(name, n):
    im = bpy.data.images.new(name, n, n, alpha=False, float_buffer=True)
    im.colorspace_settings.name = "Linear Rec.709"
    return im

def bake_into(objs, im, clear=True):
    """Pone el atlas como destino en cada material de los objetos y hornea (COMBINED: luz directa + indirecta + color)."""
    mats = set()
    for ob in objs:
        for s in ob.material_slots:
            mats.add(s.material)
    nodes = []
    for m in mats:
        nt = m.node_tree
        nd = nt.nodes.new("ShaderNodeTexImage"); nd.image = im; nd.name = "destino_horneado"
        nt.nodes.active = nd; nd.select = True
        nodes.append((nt, nd))
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    b = sc.render.bake
    try:
        b.use_pass_direct = True; b.use_pass_indirect = True; b.use_pass_color = True
        b.margin = 10; b.margin_type = "EXTEND"; b.use_clear = clear; b.use_selected_to_active = False; b.target = "IMAGE_TEXTURES"
    except Exception as e:
        print("aviso bake props", e)
    bpy.ops.object.bake(type="COMBINED")
    for nt, nd in nodes:
        nt.nodes.remove(nd)

def save_png(im, path):
    """Quita el ruido del horneado con OpenImageDenoise (compositor, sobre la luz lineal) y guarda con la misma gestión de color del render (AgX + exposición)."""
    n = im.size[0]
    if os.environ.get("SIN_DENOISE") == "1":
        im.save_render(path, scene=sc); return
    ds = bpy.data.scenes.new("den"); ds.render.engine = "BLENDER_WORKBENCH" if "BLENDER_WORKBENCH" in [e.identifier for e in ds.render.bl_rna.properties["engine"].enum_items] else "CYCLES"
    ds.render.resolution_x = ds.render.resolution_y = n; ds.render.resolution_percentage = 100
    cam = bpy.data.objects.new("dcam", bpy.data.cameras.new("dcam")); ds.collection.objects.link(cam); ds.camera = cam
    ds.view_settings.view_transform = sc.view_settings.view_transform
    try: ds.view_settings.look = sc.view_settings.look
    except Exception: pass
    ds.view_settings.exposure = sc.view_settings.exposure
    ds.render.image_settings.file_format = "PNG"; ds.render.image_settings.color_depth = "8"; ds.render.filepath = path
    ds.use_nodes = True
    nt = ds.node_tree
    for nd in list(nt.nodes): nt.nodes.remove(nd)
    ni = nt.nodes.new("CompositorNodeImage"); ni.image = im
    dn = nt.nodes.new("CompositorNodeDenoise")
    try: dn.prefilter = "ACCURATE"
    except Exception: pass
    try: dn.use_hdr = True
    except Exception: pass
    co = nt.nodes.new("CompositorNodeComposite")
    nt.links.new(ni.outputs["Image"], dn.inputs["Image"]); nt.links.new(dn.outputs["Image"], co.inputs["Image"])
    bpy.ops.render.render(write_still=True, scene="den")
    bpy.data.scenes.remove(ds)

# ------------------------------------------------------------------ PISO: los pisos del JSON se superponen (terreno, veredas, habitaciones): gana el de mayor y (a igual y, el último).
# Cada uno se recorta a la región y se le restan los que le ganan → rectángulos que no se pisan (UV de atlas disjuntas).
def restar(r, c):
    ax0, az0, ax1, az1 = r; bx0, bz0, bx1, bz1 = c
    if bx0 >= ax1 or bx1 <= ax0 or bz0 >= az1 or bz1 <= az0:
        return [r]
    out = []
    if bz0 > az0: out.append((ax0, az0, ax1, bz0))
    if bz1 < az1: out.append((ax0, bz1, ax1, az1))
    mz0, mz1 = max(az0, bz0), min(az1, bz1)
    if bx0 > ax0: out.append((ax0, mz0, bx0, mz1))
    if bx1 < ax1: out.append((bx1, mz0, ax1, mz1))
    return out
pis = S["pisos"]
floor_objs = []
for i, f in enumerate(pis):
    xa, xb = max(f["x"], x0), min(f["x"] + f["w"], x1)
    za, zb = max(f["z"], z0), min(f["z"] + f["d"], z1)
    if xb - xa < 0.01 or zb - za < 0.01:
        continue
    piezas = [(xa, za, xb, zb)]
    for j, g in enumerate(pis):
        if j == i or (g.get("y", 0.0), j) <= (f.get("y", 0.0), i):
            continue
        cut = (g["x"], g["z"], g["x"] + g["w"], g["z"] + g["d"])
        piezas = [q for r in piezas for q in restar(r, cut)]
        if not piezas:
            break
    for k, (qa, qz, qb, qw) in enumerate(piezas):
        if qb - qa < 0.005 or qw - qz < 0.005:
            continue
        top = 0.004                                           # 4 mm sobre la losa: si fuera coplanar, Cycles se sombrea a sí misma
        bm = bmesh.new()
        vs = [bm.verts.new((x, -z, top)) for (x, z) in [(qa, qz), (qa, qw), (qb, qw), (qb, qz)]]
        bm.faces.new(vs)
        uvm = bm.loops.layers.uv.new("UVMap"); uva = bm.loops.layers.uv.new("atlas")
        for fc in bm.faces:
            for l in fc.loops:
                co = l.vert.co
                l[uvm].uv = (co.x, co.y)                          # metros del mundo: la textura sigue sin cortes entre regiones
                l[uva].uv = ((co.x - x0) / T, 1.0 - ((-co.y) - z0) / T)
        me = bpy.data.meshes.new(f"piso_h{i}_{k}"); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(f"piso_h{i}_{k}", me); sc.collection.objects.link(ob)
        ob.data.materials.append(bpy.data.materials[f["m"]])
        set_uv_active(me, "atlas")
        ob["mat"] = f["m"]
        floor_objs.append(ob)
n_floor = int(round(T * FLOOR_PPM))
im_floor = new_image("atlas_piso", n_floor)
if floor_objs:
    bake_into(floor_objs, im_floor, True)
save_png(im_floor, os.path.join(OUT, f"hb_{tag}_piso.png"))

def to_godot(v):
    return (round(v.x, 4), round(v.z, 4), round(-v.y, 4))

mesh_floor = {"v": [], "uv": [], "n": 0}
for ob in floor_objs:
    me = ob.data
    me.calc_loop_triangles()
    uvl = me.uv_layers["atlas"].data
    for tri in me.loop_triangles:
        for li in tri.loops:
            co = ob.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            mesh_floor["v"].extend(to_godot(co)); u = uvl[li].uv; mesh_floor["uv"].extend((round(u.x, 5), round(1.0 - u.y, 5)))
        mesh_floor["n"] += 1
for ob in floor_objs:
    bpy.data.objects.remove(ob)

# ------------------------------------------------------------------ OBJETOS de la región: sólo las caras que se ven Y caen dentro de la región
# (paredes de 40 m o pisos de galería de 50 m se parten en los bordes de la región: ninguna cara queda lejos de su mosaico).
objs = []; faces_in = 0; faces_out = 0
def en_region(c):
    return x0 <= c.x < x1 and z0 <= -c.y < z1
for i, p in enumerate(S["partes"]):
    if p["m"] == "vidrio":
        continue
    ob = bpy.data.objects.get(f"{p.get('tag', 'p')}_{i}")
    if ob is None:
        continue
    bb = [ob.matrix_world @ Vector(v) for v in ob.bound_box]
    if max(v.x for v in bb) < x0 or min(v.x for v in bb) > x1 or max(-v.y for v in bb) < z0 or min(-v.y for v in bb) > z1:
        continue
    OFF_OBJ = 0.003 + 0.006 * ((i * 7 + 3) % 5)               # 3, 9, 15, 21 o 27 mm según el objeto
    me = ob.data
    if "atlas" not in me.uv_layers:
        me.uv_layers.new(name="atlas")
    bm = bmesh.new(); bm.from_mesh(me)
    bm.transform(ob.matrix_world)                              # a coordenadas del mundo (se pone la matriz en identidad abajo)
    for (co_, no_) in [((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, -z0, 0), (0, 1, 0)), ((0, -z1, 0), (0, 1, 0))]:
        geo = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geo, dist=1e-5, plane_co=co_, plane_no=no_)
    bm.normal_update()
    kill = []
    for fc in bm.faces:
        n = fc.normal.normalized(); c = fc.calc_center_median()
        suelo_roca = p["s"] == "roca" and (c.z < -0.03 or (c.z < 0.06 and n.z > 0.5))    # base de la roca a ras del suelo o bajo tierra: el piso ya la cubre y sólo da manchas negras
        if not en_region(c) or n.z < -0.5 or suelo_roca or (p["s"] == "box" and inside_other(c + n * 0.012, i)):
            kill.append(fc)
    faces_out += len(kill); faces_in += len(bm.faces) - len(kill)
    if len(kill) == len(bm.faces):
        bm.free(); continue
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * OFF_OBJ                             # hacia afuera: la copia no queda coplanar con el original que sigue en la escena (da sombra) y cada objeto tiene un escalón distinto → dos caras coplanares de objetos distintos (cruces de paredes en T, papeles apilados) ya no se pelean en el buffer de profundidad
    if p["s"] == "roca":                                        # el trozo de roca coincide con la región: su copia reemplaza al original (si no, la roca irregular se sombrea a sí misma → triángulos negros)
        ob.visible_shadow = False; ob.visible_diffuse = False; ob.visible_glossy = False; ob.visible_transmission = False; ob.visible_camera = False
    nm = bpy.data.meshes.new(f"{ob.name}_r"); bm.to_mesh(nm); bm.free()
    nob = bpy.data.objects.new(f"{ob.name}_r", nm); sc.collection.objects.link(nob)
    for sl in ob.material_slots:
        nm.materials.append(sl.material)
    objs.append(nob)
print("caras visibles", faces_in, "ocultas", faces_out, "objetos", len(objs))

mesh_obj = {"v": [], "uv": [], "n": 0}
n_obj = 0
if objs:
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    jo = bpy.context.view_layer.objects.active
    me = jo.data
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    me.uv_layers.active = me.uv_layers["atlas"]
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    # densidad real de la distribución → tamaño del atlas para llegar a OBJ_PPM
    uva = me.uv_layers["atlas"].data
    A = 0.0; a_uv = 0.0
    for poly in me.polygons:
        A += poly.area
        pts = [uva[li].uv for li in poly.loop_indices]
        s = 0.0
        for k in range(len(pts)):
            q0, q1 = pts[k], pts[(k + 1) % len(pts)]
            s += q0.x * q1.y - q1.x * q0.y
        a_uv += abs(s) * 0.5
    dens = math.sqrt(a_uv / max(A, 1e-6))                      # unidades de UV por metro
    n_obj = int(math.ceil(OBJ_PPM / max(dens, 1e-6) / 64.0) * 64)
    n_obj = max(256, min(MAXN, n_obj))
    print("área m2", round(A, 1), "uv/m", round(dens, 4), "atlas", n_obj, "px/m logrado", round(n_obj * dens, 1))
    set_uv_active(me, "atlas")
    im_obj = new_image("atlas_obj", n_obj)
    bake_into([jo], im_obj)
    save_png(im_obj, os.path.join(OUT, f"hb_{tag}_obj.png"))
    me.calc_loop_triangles()
    for tri in me.loop_triangles:
        for li in tri.loops:
            co = jo.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            mesh_obj["v"].extend(to_godot(co)); u = uva[li].uv; mesh_obj["uv"].extend((round(u.x, 5), round(1.0 - u.y, 5)))
        mesh_obj["n"] += 1
json.dump({"region": [C, F], "rect": [x0, z0, x1, z1], "piso": mesh_floor, "obj": mesh_obj, "atlas_obj": n_obj, "atlas_piso": n_floor,
           "caras": {"visibles": faces_in, "ocultas": faces_out}}, open(os.path.join(OUT, f"hb_{tag}.json"), "w"), separators=(",", ":"))
print("listo región", tag)
