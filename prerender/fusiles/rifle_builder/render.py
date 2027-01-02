"""Renders de revisión (Cycles por CPU): fusil de serie de costado, configuraciones armadas y hoja de accesorios."""
import bpy, math, os
from mathutils import Vector, Matrix

def inst(src_objs, coll, mtx=Matrix()):
    out = []
    for o in src_objs:
        n = bpy.data.objects.new(o.name + "_i", o.data)
        n.matrix_world = mtx @ o.matrix_world
        for m in o.modifiers:          # piezas sin unir (no debería haber): se copian los modificadores
            pass
        coll.objects.link(n)
        out.append(n)
    return out

def config(parts, mark, name, sel, offset=Vector()):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    T = Matrix.Translation(offset)
    for slot in ("base", "grip", "stock", "barrel", "mag", "bipod"):
        if sel.get(slot):
            inst(parts[sel[slot]]["objs"], c, T)
    if sel.get("muzzle"):
        mz = Vector(parts[sel["barrel"]]["info"]["muzzle"])
        inst(parts[sel["muzzle"]]["objs"], c, T @ Matrix.Translation(mz))
    if sel.get("optic"):
        inst(parts[sel["optic"]]["objs"], c, T @ Matrix.Translation(mark["Rail"] + Vector((0, -0.01, 0))))
    return c

def studio():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 64
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 1600, 900
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -1.3
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.055, 0.06, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.35
    sc.world = w
    # piso y fondo curvo
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0.3, -0.42))
    fl = bpy.context.object
    fm = bpy.data.materials.new("piso")
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.035, 0.037, 0.04, 1)
    fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.55
    fl.data.materials.append(fm)
    def area(name, loc, rot, size, power, col=(1, 1, 1)):
        l = bpy.data.lights.new(name, "AREA")
        l.size = size
        l.energy = power
        l.color = col
        o = bpy.data.objects.new(name, l)
        o.location = loc
        o.rotation_euler = rot
        sc.collection.objects.link(o)
    area("key", (1.6, 0.6, 1.6), (math.radians(-40), math.radians(40), math.radians(0)), 1.6, 140)
    area("fill", (2.2, -0.6, 0.2), (math.radians(90), 0, math.radians(110)), 1.2, 35, (0.85, 0.9, 1.0))
    area("rim", (-1.6, 0.4, 1.0), (math.radians(-30), math.radians(-60), 0), 1.0, 160, (1.0, 0.95, 0.9))
    area("top", (0, 0.3, 2.2), (0, 0, 0), 2.5, 45)

def camera(loc, look, lens=85):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    o = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(o)
    o.location = loc
    d = Vector(look) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = o
    return o

def shot(path, colls, show):
    for c in colls:
        c.hide_render = c.name not in show
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("render", path)

def run(parts, mark, out, cfg=None):
    if cfg:
        return run_generic(parts, mark, out, cfg)
    os.makedirs(out, exist_ok=True)
    for pid in parts:
        bpy.data.collections[pid].hide_render = True
    studio()
    D = {"base": "rpr_base", "grip": "rpr_grip_std", "stock": "rpr_stock_msr", "barrel": "rpr_barrel_24", "muzzle": "rpr_muzzle_brake", "mag": "rpr_mag_10"}
    cs = []
    cs.append(config(parts, mark, "serie", D))
    cs.append(config(parts, mark, "serie_mira", {**D, "optic": "rpr_scope_long", "bipod": "rpr_bipod"}))
    cs.append(config(parts, mark, "largo", {"base": "rpr_base", "grip": "rpr_grip_vert", "stock": "rpr_stock_fixed", "barrel": "rpr_barrel_26h", "muzzle": "rpr_supp_long", "mag": "rpr_mag_5", "optic": "rpr_scope_long", "bipod": "rpr_bipod"}))
    cs.append(config(parts, mark, "compacto", {"base": "rpr_base", "grip": "rpr_grip_std", "stock": "rpr_stock_light", "barrel": "rpr_barrel_20", "muzzle": "rpr_supp_short", "mag": "rpr_mag_20", "optic": "rpr_scope_lpvo"}))
    # hoja de accesorios: cada pieza suelta en una grilla (vista desde arriba en diagonal)
    sh = bpy.data.collections.new("hoja")
    bpy.context.scene.collection.children.link(sh)
    rows = [["rpr_scope_lpvo", "rpr_scope_mid", "rpr_scope_long"],
            ["rpr_muzzle_cap", "rpr_muzzle_brake", "rpr_supp_short", "rpr_supp_long"],
            ["rpr_mag_5", "rpr_mag_10", "rpr_mag_20", "rpr_grip_std", "rpr_grip_vert"],
            ["rpr_stock_msr", "rpr_stock_fixed", "rpr_stock_light", "rpr_bipod"]]
    for r, row in enumerate(rows):
        boxes = []
        for pid in row:
            lo = Vector((1e9, 1e9, 1e9)); hi = -lo
            for o in parts[pid]["objs"]:
                for v in o.bound_box:
                    w = o.matrix_world @ Vector(v)
                    lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
            boxes.append((pid, lo, hi))
        gap = 0.06
        total = sum(h.y - l.y for _, l, h in boxes) + gap * (len(boxes) - 1)
        y = 0.3 - total / 2
        for pid, lo, hi in boxes:
            cen = (lo + hi) / 2
            T = Matrix.Translation(Vector((0, y + (hi.y - lo.y) / 2, 0.5 - r * 0.24)) - cen)
            inst(parts[pid]["objs"], sh, T)
            y += hi.y - lo.y + gap
    cs.append(sh)
    cs.append(config(parts, mark, "canones", {"barrel": "rpr_barrel_20"}, Vector((0, 0, 0.12))))
    c2 = config(parts, mark, "c24", {"barrel": "rpr_barrel_24"}); c3 = config(parts, mark, "c26", {"barrel": "rpr_barrel_26h"}, Vector((0, 0, -0.12)))
    cs += [c2, c3]
    cam = camera((1.9, 0.27, -0.03), (0, 0.27, -0.03), lens=50)
    shot(os.path.join(out, "01_serie_costado.png"), cs, ["serie"])
    bpy.data.objects.remove(cam)
    camera((1.35, -0.75, 0.5), (0, 0.25, -0.03), lens=55)
    shot(os.path.join(out, "02_serie_con_mira.png"), cs, ["serie_mira"])
    shot(os.path.join(out, "03_largo_alcance.png"), cs, ["largo"])
    shot(os.path.join(out, "04_compacto.png"), cs, ["compacto"])
    bpy.data.objects.remove(bpy.context.scene.camera)
    camera((2.6, 0.3, 0.15), (0, 0.3, 0.15), lens=45)
    shot(os.path.join(out, "05_accesorios.png"), cs, ["hoja"])
    bpy.data.objects.remove(bpy.context.scene.camera)
    camera((1.5, 0.45, 0.0), (0, 0.45, 0.0), lens=50)
    shot(os.path.join(out, "06_canones.png"), cs, ["canones", "c24", "c26"])
    # detalle del cajón (tornillos, pernos, estrías, seguro, numeración del riel)
    bpy.data.objects.remove(bpy.context.scene.camera)
    camera((0.32, -0.12, 0.12), (0, 0.09, -0.02), lens=60)
    shot(os.path.join(out, "07_detalle_derecha.png"), cs, ["serie_mira"])
    bpy.data.objects.remove(bpy.context.scene.camera)
    camera((-0.32, -0.1, 0.1), (0, 0.08, -0.02), lens=60)
    shot(os.path.join(out, "08_detalle_izquierda.png"), cs, ["serie_mira"])
    # piezas internas: cerrojo, percutor con resorte, cartucho en la recámara y el cañón cortado con el rayado
    ic = bpy.data.collections.new("internos")
    bpy.context.scene.collection.children.link(ic)
    inst(parts["rpr_internals"]["objs"], ic)
    cs.append(ic)
    bpy.data.objects.remove(bpy.context.scene.camera)
    camera((0.2, 0.08, 0.13), (0, 0.17, 0.0), lens=55)
    shot(os.path.join(out, "09_internos.png"), cs, ["internos"])


def run_generic(parts, mark, out, cfg):
    """Renders de revisión de cualquier fusil. cfg = {"serie": {slot: pieza}, "mira": {...extra}, "largo": {...}, "compacto": {...},
    "hoja": [[ids...], ...], "canones": [id, ...]} (los del módulo del fusil)."""
    os.makedirs(out, exist_ok=True)
    for pid in parts:
        bpy.data.collections[pid].hide_render = True
    studio()
    D = cfg["serie"]
    cs = [config(parts, mark, "serie", D), config(parts, mark, "serie_mira", {**D, **cfg["mira"]}),
          config(parts, mark, "largo", cfg["largo"]), config(parts, mark, "compacto", cfg["compacto"])]
    sh = bpy.data.collections.new("hoja")
    bpy.context.scene.collection.children.link(sh)
    for r, row in enumerate(cfg["hoja"]):
        boxes = []
        for pid in row:
            lo = Vector((1e9, 1e9, 1e9)); hi = -lo
            for o in parts[pid]["objs"]:
                for v in o.bound_box:
                    w = o.matrix_world @ Vector(v)
                    lo = Vector(map(min, lo, w)); hi = Vector(map(max, hi, w))
            boxes.append((pid, lo, hi))
        gap = 0.06
        total = sum(h.y - l.y for _, l, h in boxes) + gap * (len(boxes) - 1)
        y = 0.3 - total / 2
        for pid, lo, hi in boxes:
            cen = (lo + hi) / 2
            inst(parts[pid]["objs"], sh, Matrix.Translation(Vector((0, y + (hi.y - lo.y) / 2, 0.5 - r * 0.24)) - cen))
            y += hi.y - lo.y + gap
    cs.append(sh)
    names = []
    for i, b in enumerate(cfg["canones"]):
        names.append(config(parts, mark, "can%d" % i, {"barrel": b}, Vector((0, 0, 0.12 - 0.12 * i))).name)
    cs += [bpy.data.collections[n] for n in names]
    cam = camera((1.9, 0.27, -0.03), (0, 0.27, -0.03), lens=50)
    shot(os.path.join(out, "01_serie_costado.png"), cs, ["serie"])
    bpy.data.objects.remove(cam)
    camera((1.35, -0.75, 0.5), (0, 0.25, -0.03), lens=55)
    shot(os.path.join(out, "02_serie_con_mira.png"), cs, ["serie_mira"])
    shot(os.path.join(out, "03_largo_alcance.png"), cs, ["largo"])
    shot(os.path.join(out, "04_compacto.png"), cs, ["compacto"])
    bpy.data.objects.remove(bpy.context.scene.camera)
    camera((2.6, 0.3, 0.15), (0, 0.3, 0.15), lens=45)
    shot(os.path.join(out, "05_accesorios.png"), cs, ["hoja"])
    bpy.data.objects.remove(bpy.context.scene.camera)
    camera((1.5, 0.45, 0.0), (0, 0.45, 0.0), lens=50)
    shot(os.path.join(out, "06_canones.png"), cs, names)
    bpy.data.objects.remove(bpy.context.scene.camera)
    camera((0.32, -0.12, 0.12), (0, 0.09, -0.02), lens=60)
    shot(os.path.join(out, "07_detalle_derecha.png"), cs, ["serie_mira"])
    bpy.data.objects.remove(bpy.context.scene.camera)
    camera((-0.32, -0.1, 0.1), (0, 0.08, -0.02), lens=60)
    shot(os.path.join(out, "08_detalle_izquierda.png"), cs, ["serie_mira"])
    bpy.data.objects.remove(bpy.context.scene.camera)
    camera((0.55, 0.3, -0.25), (0, 0.3, -0.02), lens=50)
    shot(os.path.join(out, "09_chasis_abajo.png"), cs, ["serie_mira"])
