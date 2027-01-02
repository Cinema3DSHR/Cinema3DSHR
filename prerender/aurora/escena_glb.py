"""Prerender realista de Aurora. Parte de la estructura SIMPLE que arma Godot con el TowerBuilder del juego (GLB con las mismas medidas y
colisiones) y le pone: texturas PBR reales (Poly Haven CC0), objetos reales de la galería Sweet Home 3D de Operación Nexus, ventanales,
luz cálida de lámparas y luz exterior. Uso: blender -b -P escena_glb.py -- nivel.json aurora_base.glb salida.blend
Variables: TEX_DIR (texturas), GALERIA (carpeta assets/sh3d de Nexus)."""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from base import *

GAL = os.environ.get("GALERIA", "galeria")

def materiales():
    m = {}
    m["piso0"] = pbr("piso0", "large_floor_tiles_02", 2.0, (0.9, 0.9, 0.88), rough=0.8, normal=0.8, bevel=0.01)
    m["piso1"] = pbr("piso1", "plank_flooring_04", 1.6, (1.0, 0.95, 0.9), rough=0.9, normal=0.8)
    m["conc"] = pbr("hormigon", "concrete_wall_004", 2.0, (1, 1, 1), rough=1.0, normal=1.0)
    m["conc_osc"] = pbr("hormigon_osc", "concrete_wall_004", 2.0, (0.55, 0.55, 0.58), rough=1.0, normal=1.0)
    m["losa"] = pbr("losa", "smooth_concrete_floor", 2.0, (0.6, 0.6, 0.62), rough=1.0, normal=0.8)
    m["pared0"] = pbr("pared0", "old_stone_wall_02", 2.0, (0.75, 0.72, 0.68), rough=1.0, normal=1.0)
    m["pared1"] = pbr("pared1", "painted_plaster_wall", 2.0, (0.9, 0.88, 0.8), rough=1.0, normal=0.8)
    m["metal"] = pbr("metal", "metal_plate", 1.0, (0.7, 0.72, 0.76), rough=0.7, metal=1.0, normal=1.0)
    m["metal_osc"] = pbr("metal_osc", "corrugated_iron_02", 1.5, (0.5, 0.5, 0.52), rough=0.8, metal=1.0)
    m["tierra"] = pbr("calle", "asphalt_02", 2.0, (0.6, 0.6, 0.62), rough=0.9)
    m["pasto"] = pbr("pasto", "grass_ground", 1.5, (0.7, 0.85, 0.6), rough=1.0)
    m["amarillo"] = color("amarillo", (0.85, 0.65, 0.08), rough=0.55, bevel=0.01)
    m["hazard"] = color("hazard", (0.75, 0.55, 0.05), rough=0.6)
    m["marco"] = pbr("marco", "dark_planks", 1.0, (0.55, 0.45, 0.38), rough=0.7)
    m["marco_m"] = color("marco_m", (0.08, 0.09, 0.1), rough=0.4, metal=0.8)
    m["vidrio"] = glass()
    m["cielo_v"] = emissive("cielo_v", (0.55, 0.7, 1.0), 2.2)
    m["cielo_c"] = emissive("cielo_c", (1.0, 0.65, 0.4), 2.2)
    m["lampara"] = emissive("lampara", (1.0, 0.82, 0.55), 12)
    m["edif"] = color("edif", (0.05, 0.055, 0.08), rough=0.5, metal=0.4)
    m["vent1"] = emissive("vent1", (1.0, 0.8, 0.5), 3); m["vent2"] = emissive("vent2", (0.6, 0.8, 1.0), 3)
    return m

TAGS = {"floor": "piso", "concrete": "conc", "concrete_dark": "losa", "steel": "metal", "metal_panel": "pared0", "wall_metal_panel": "pared0",
        "wall_concrete": "pared1", "hazard": "hazard", "yellow": "amarillo"}

def importar_base(path, m):
    bpy.ops.import_scene.gltf(filepath=path)
    col = collection()
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            continue
        for c in o.users_collection:
            c.objects.unlink(o)
        col.objects.link(o)
        o.data.materials.clear()
        piso1 = o.name.startswith("Piso1")
        tag = o.name.split("Batch_", 1)[1].split("#")[0] if "Batch_" in o.name else ""
        k = TAGS.get(tag)
        if tag == "floor":
            mat = m["piso1"] if piso1 else m["piso0"]
        elif k:
            mat = m[k]
        else:
            mat = m["metal_osc"]
        o.data.materials.append(mat)

def prop(id, f, x, y, esc, H):
    p = os.path.join(GAL, "models", id + ".glb")
    if not os.path.exists(p):
        print("falta", id); return
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    nuevos = [o for o in bpy.data.objects if o not in antes]
    raiz = bpy.data.objects.new("p_" + id, None)
    collection().objects.link(raiz)
    raiz.location = P(x, f * H + y, -0.7)
    if esc:
        raiz.scale = (esc, esc, esc)
    for o in nuevos:
        if o.parent is None:
            o.parent = raiz
        for c in list(o.users_collection):
            c.objects.unlink(o)
        collection().objects.link(o)

def entorno(L, m, W, zb, zf):
    r = rng(5)
    box(-80, W + 80, -3.0, -0.05, zb - 90, zf + 12, m["tierra"], "calle")
    box(-2, W + 2, -0.04, 0.0, zf, zf + 10, m["pasto"], "cantero")
    for i in range(70):
        bx = -40 + i * 2.3 + r.uniform(-1, 1); bw = r.uniform(3, 7); bh = r.uniform(12, 50); bz = r.uniform(-90, -35)
        box(bx, bx + bw, 0, bh, bz, bz + bw, m["edif"], "edificio")
        for k in range(int(bh / 1.8)):
            if r.random() < 0.55:
                ox = r.uniform(0.2, bw - 0.8)
                box(bx + ox, bx + ox + 0.5, 1 + k * 1.8, 1.8 + k * 1.8, bz + bw, bz + bw + 0.05, m["vent1"] if r.random() < 0.7 else m["vent2"], "vent")

def detalle(L, m):
    W = L["ancho"]; H = L["alto_piso"]; zb = L["z_fondo"]; zf = L["z_frente"]; S = L["losa"]
    entorno(L, m, W, zb, zf)
    for fl in L["pisos"]:
        f = fl["id"]; y0 = f * H; ceil = y0 + H - S
        # ventanales sobre la cara interior de la pared del fondo (marco de madera/metal, vidrio y luz exterior)
        step = 6.0
        for i in range(int(W / step)):
            xa = i * step + 0.7; xb = (i + 1) * step - 0.7
            box(xa, xb, y0 + 1.0, y0 + 3.2, zb, zb + 0.03, m["cielo_c"] if (i + f) % 3 == 0 else m["cielo_v"], "luz_exterior")
            mk = m["marco"] if f == 1 else m["marco_m"]
            box(xa - 0.08, xb + 0.08, y0 + 0.92, y0 + 1.0, zb, zb + 0.14, mk, "alfeizar")
            box(xa - 0.08, xb + 0.08, y0 + 3.2, y0 + 3.28, zb, zb + 0.1, mk, "dintel")
            for xx in (xa - 0.04, xb + 0.04, (xa + xb) / 2):
                box(xx - 0.04, xx + 0.04, y0 + 0.92, y0 + 3.28, zb, zb + 0.1, mk, "montante")
            box(xa, xb, y0 + 2.1, y0 + 2.14, zb, zb + 0.08, mk, "travesano")
        # zócalo
        box(0, W, y0, y0 + 0.14, zb, zb + 0.03, m["marco"], "zocalo")
        # luminarias cálidas
        for x in fl["lamparas"]:
            box(x - 0.6, x + 0.6, ceil - 0.1, ceil - 0.03, -0.5, 0.1, m["lampara"], "lampara")
            area_light(x, ceil - 0.12, -0.2, 1.2, 0.6, (1.0, 0.8, 0.55), 1100, "lamp")
    for fi, x, id, esc, y in L["decorado"]:
        prop(id, fi, x, y, esc, H)

def mundo():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("atardecer"); sc.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.9, 0.45, 0.25, 1); ramp.color_ramp.elements[1].color = (0.08, 0.16, 0.35, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"]); nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    sun = bpy.data.lights.new("sol", "SUN"); sun.energy = 3.0; sun.color = (1.0, 0.7, 0.45); sun.angle = math.radians(3)
    ob = bpy.data.objects.new("sol", sun); ob.rotation_euler = (math.radians(70), 0, math.radians(-30)); collection().objects.link(ob)
    fill = bpy.data.lights.new("relleno", "AREA"); fill.size = 120; fill.size_y = 30; fill.energy = 12000; fill.color = (0.85, 0.9, 1.0)
    fo = bpy.data.objects.new("relleno", fill); fo.location = (42, -30, 6); fo.rotation_euler = (-math.pi / 2, 0, 0); collection().objects.link(fo)

def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    L = json.load(open(a[0]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = materiales()
    mundo()
    importar_base(a[1], m)
    detalle(L, m)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=a[2])
    print("escena lista, objetos:", len(bpy.data.objects))

main()
