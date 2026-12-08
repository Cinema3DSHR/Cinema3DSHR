"""Arma Alfa Full en Blender a partir del GLB y escena.json que exporta el juego (tools/alfa_full/exportar_glb.gd).
Uso: blender -b -P escena.py -- alfa_full.glb escena.json alfa_full.blend
Variable de entorno VERT = carpeta del repositorio Extracción Vertical (texturas y decorado originales).
Los materiales PBR repiten, en nodos de Cycles, lo que hace systems/map/alfa_surface.gdshader (textura + normal + ARM de Poly
Haven, manchas de color, suciedad de zócalo y chorreaduras). La oclusión de contacto la da Cycles de verdad."""
import sys, os, re, json, math
import bpy
from mathutils import Vector, Matrix

a = sys.argv[sys.argv.index("--") + 1:]
GLB, JS, OUT = a[0], a[1], a[2]
VERT = os.path.abspath(os.environ.get("VERT", "."))
TEX = os.path.join(VERT, "assets/alfa_full/tex")
PROPS = os.path.join(VERT, "assets/alfa_full/props")
E = json.load(open(JS))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
_imgs = {}

def img(tex, kind, color):
    for ext in ("jpg", "png"):
        p = os.path.join(TEX, tex, f"{kind}.{ext}")
        if os.path.exists(p):
            if p not in _imgs:
                im = bpy.data.images.load(p)
                im.colorspace_settings.name = "sRGB" if color else "Non-Color"
                _imgs[p] = im
            return _imgs[p]
    return None

def N(nt, typ, **kw):
    n = nt.nodes.new(typ)
    for k, v in kw.items():
        setattr(n, k, v)
    return n

def math_(nt, op, a=None, b=None, clamp=False):
    n = N(nt, "ShaderNodeMath", operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]

def build_pbr(mat, key):
    d = E["materiales"][key]
    o = d["opts"]
    nt = mat.node_tree
    nt.nodes.clear()
    out = N(nt, "ShaderNodeOutputMaterial")
    bs = N(nt, "ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    uv = N(nt, "ShaderNodeTexCoord")
    mp = N(nt, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (d["uv"], d["uv"], d["uv"])
    nt.links.new(uv.outputs["UV"], mp.inputs["Vector"])

    def tex(kind, color, src):
        im = img(src, kind, color)
        if im is None:
            return None
        t = N(nt, "ShaderNodeTexImage", image=im, interpolation="Smart")
        nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        return t
    td = tex("diff", True, d["tex"])
    ta = tex("arm", False, o.get("arm_from", d["tex"]))
    tn = tex("nor", False, o.get("normal_from", d["tex"]))
    geo = N(nt, "ShaderNodeNewGeometry")
    sep = N(nt, "ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
    wx, wy, wz = sep.outputs[0], sep.outputs[1], sep.outputs[2]       # Blender: X, Y = −z_juego, Z = y_juego
    nsep = N(nt, "ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Normal"], nsep.inputs["Vector"])
    nz = nsep.outputs[2]
    vertical = math_(nt, "SUBTRACT", 1.0, math_(nt, "ABSOLUTE", nz))
    is_v = math_(nt, "GREATER_THAN", vertical, 0.5)
    # color base: textura × tinte
    base = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
    base.inputs[0].default_value = 1.0
    base.inputs[7].default_value = (*d["tint"], 1)
    if td:
        nt.links.new(td.outputs["Color"], base.inputs[6])
    else:
        base.inputs[6].default_value = (0.5, 0.5, 0.5, 1)
    col = base.outputs[2]
    # AO de la textura (suave: la oclusión de verdad la calcula Cycles)
    if ta:
        sp = N(nt, "ShaderNodeSeparateColor")
        nt.links.new(ta.outputs["Color"], sp.inputs["Color"])
        ao = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
        ao.inputs[0].default_value = 0.6
        nt.links.new(col, ao.inputs[6])
        nt.links.new(sp.outputs["Red"], ao.inputs[7])
        col = ao.outputs[2]
    # manchas grandes de color (mottle)
    mottle = float(o.get("mottle", 0.25))
    if mottle > 0:
        nz1 = N(nt, "ShaderNodeTexNoise")
        nz1.inputs["Scale"].default_value = 0.35 * 1.0
        nz1.inputs["Detail"].default_value = 3.0
        mpos = N(nt, "ShaderNodeCombineXYZ")          # (x, z_juego-o-y_juego según cara) — se usa xz del mundo juego = X, Y blender
        nt.links.new(wx, mpos.inputs[0])
        nt.links.new(math_(nt, "ADD", math_(nt, "MULTIPLY", is_v, wz), math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", 1.0, is_v), wy)), mpos.inputs[1])
        nt.links.new(mpos.outputs[0], nz1.inputs["Vector"])
        f = math_(nt, "ADD", 0.72, math_(nt, "MULTIPLY", nz1.outputs["Fac"], 0.56))
        f = math_(nt, "ADD", 1.0, math_(nt, "MULTIPLY", math_(nt, "SUBTRACT", f, 1.0), mottle))
        mm = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
        mm.inputs[0].default_value = 1.0
        nt.links.new(col, mm.inputs[6])
        fc = N(nt, "ShaderNodeCombineColor")
        for i in range(3):
            nt.links.new(f, fc.inputs[i])
        nt.links.new(fc.outputs[0], mm.inputs[7])
        col = mm.outputs[2]
    # suciedad: zócalo gastado y chorreaduras desde el techo (caras verticales) — mismos números que el shader
    grime = float(o.get("grime", 0.5))
    if grime > 0:
        fh, slab = E["piso_alto"], 0.3
        fy = math_(nt, "MODULO", math_(nt, "ADD", wz, 0.001), fh)
        # smoothstep(0, 0.6, fy) con nodo Map Range suavizado
        def sstep(v, e0, e1):
            mr = N(nt, "ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
            mr.inputs["From Min"].default_value = e0
            mr.inputs["From Max"].default_value = e1
            nt.links.new(v, mr.inputs["Value"])
            return mr.outputs["Result"]
        base_g = math_(nt, "SUBTRACT", 1.0, sstep(fy, 0.0, 0.6))
        nz2 = N(nt, "ShaderNodeTexNoise")
        nz2.inputs["Scale"].default_value = 2.6
        nz2.inputs["Detail"].default_value = 3.0
        cv = N(nt, "ShaderNodeCombineXYZ")
        nt.links.new(math_(nt, "ADD", wx, 0.0), cv.inputs[0])
        nt.links.new(math_(nt, "MULTIPLY", fy, 0.1), cv.inputs[1])
        nt.links.new(cv.outputs[0], nz2.inputs["Vector"])
        ceil_y = fh - slab
        drip = math_(nt, "MULTIPLY", sstep(nz2.outputs["Fac"], 0.55, 0.85), sstep(fy, ceil_y - 2.6, ceil_y - 0.1))
        g = math_(nt, "MULTIPLY", math_(nt, "ADD", math_(nt, "MULTIPLY", base_g, 0.8), math_(nt, "MULTIPLY", drip, 0.6), True), is_v)
        gm = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
        nt.links.new(math_(nt, "MULTIPLY", g, grime), gm.inputs[0])
        nt.links.new(col, gm.inputs[6])
        gm.inputs[7].default_value = (0.35, 0.31, 0.26, 1)
        col = gm.outputs[2]
    nt.links.new(col, bs.inputs["Base Color"])
    # rugosidad / metal
    rm, mm_, ma = float(o.get("rough_mul", 1.0)), float(o.get("metal_mul", 1.0)), float(o.get("metal_add", 0.0))
    if ta:
        nt.links.new(math_(nt, "MULTIPLY", sp.outputs["Green"], rm, True), bs.inputs["Roughness"])
        nt.links.new(math_(nt, "ADD", math_(nt, "MULTIPLY", sp.outputs["Blue"], mm_), ma, True), bs.inputs["Metallic"])
    else:
        bs.inputs["Roughness"].default_value = 0.7
    if tn:
        nm = N(nt, "ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = float(o.get("normal_k", 1.0))
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])

# ---- materiales del GLB: los «pbr_*» se rearman con nodos; el resto (lámparas, carteles, helicóptero) conserva lo que exportó Godot
done = 0
for m in bpy.data.materials:
    mt = re.match(r"pbr_(\w+?)(\.\d+)?$", m.name)
    if mt and mt.group(1) in E["materiales"]:
        m.use_nodes = True
        build_pbr(m, mt.group(1))
        done += 1
    elif m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                # el exportador de Godot deja la emisión en blanco aunque no haya: sólo se respeta con fuerza real
                if "Emission Strength" in n.inputs and not any(l.to_socket == n.inputs.get("Emission Color") for l in m.node_tree.links):
                    n.inputs["Emission Strength"].default_value = 0.0 if tuple(n.inputs["Emission Color"].default_value[:3]) in ((0, 0, 0), (1, 1, 1)) else n.inputs["Emission Strength"].default_value
print("materiales PBR armados:", done)

# ---- decorado: GLB originales del juego, colocados con la misma transformación
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # juego (x,y,z) → Blender (x,−z,y)
for p in E["props"]:
    f = os.path.join(PROPS, p["id"] + ".glb")
    if not os.path.exists(f):
        print("sin decorado", p["id"])
        continue
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f)
    new = [o for o in bpy.data.objects if o not in before]
    x = p["xf"]
    Mg = Matrix(((x[0], x[3], x[6], x[9]), (x[1], x[4], x[7], x[10]), (x[2], x[5], x[8], x[11]), (0, 0, 0, 1)))
    Mb = C @ Mg @ C.inverted()
    for o in new:
        if o.parent is None:
            o.matrix_world = Mb @ o.matrix_world

# ---- luces: focos de las lámparas (Godot energía → vatios Blender) y balizas rojas
K = float(os.environ.get("LUZ_K", "120"))
for i, L in enumerate(E["luces"]):
    pos = Vector((L["pos"][0], -L["pos"][2], L["pos"][1]))
    if L["type"] == "spot":
        ld = bpy.data.lights.new(f"foco{i}", "SPOT")
        ld.spot_size = math.radians(L["angle"] * 2.0)
        ld.spot_blend = 0.6
    else:
        ld = bpy.data.lights.new(f"baliza{i}", "POINT")
    ld.color = L["color"]
    ld.energy = L["energy"] * K
    ld.shadow_soft_size = 0.12
    ob = bpy.data.objects.new(ld.name, ld)
    ob.location = pos
    if L["type"] == "spot":
        d = L["dir"]
        ob.rotation_euler = Vector((d[0], -d[2], d[1])).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(ob)

# ---- sol y cielo
S = E["sol"]
sun = bpy.data.lights.new("sol", "SUN")
sun.color = S["color"]
sun.energy = S["energy"] * 2.5
sun.angle = math.radians(2.0)
so = bpy.data.objects.new("sol", sun)
d = S["dir"]
so.rotation_euler = Vector((d[0], -d[2], d[1])).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(so)
w = bpy.data.worlds.new("cielo")
w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.42, 0.52, 0.68, 1)
bg.inputs["Strength"].default_value = 1.0
sc.world = w
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("guardado", OUT, "objetos", len(bpy.data.objects))
