"""Armado y materiales de los fusiles «alta» para fotos (lo usan foto_estudio.py y armero.py)."""
import bpy, os, json, math
from mathutils import Vector, Matrix

def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return tuple((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

def bl(p):                       # Godot → Blender
    return Vector((p[0], -p[2], p[1]))

_CARG = {}
def cargar(geo, nombre):
    if nombre in _CARG:
        return _CARG[nombre]
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(geo, nombre + "_alta.glb"))
    d = {}
    for o in set(bpy.data.objects) - antes:
        if o.type == "MESH":
            d.setdefault(o.name.split("__")[0], []).append(o)
        o.hide_render = True
    _CARG[nombre] = (d, bl(json.load(open(os.path.join(geo, nombre + "_marco.json")))["empunadura"]))
    return _CARG[nombre]

def armar(geo, arm, rid, padre=None, sin=()):
    """Los objetos del fusil ya armado y pintado, con el origen en la empuñadura y la boca hacia +Y."""
    F = arm["fusiles"][rid]
    ZONA = {k: (v or "lente") for k, v in arm["materiales"].items()}
    ZONA["acero_tornillo"] = "tornillo"
    propio, emp = cargar(geo, rid)
    comun, _ = cargar(geo, "comun")
    modular = cargar(geo, "modular")[0] if os.path.exists(os.path.join(geo, "modular_alta.glb")) else {}          # accesorios que van en todos
    puestos, mats = [], {}
    for p in F["piezas"]:
        if any(x in p["pieza"] for x in sin):
            continue
        fuente = modular if p["pieza"] in modular else comun if p["comun"] else propio
        if p["pieza"] not in fuente:
            print("AVISO falta", p["pieza"]); continue
        T = Matrix.Translation(bl(p["pos"]) - (emp if p["marco"] == "rifle" else Vector()))
        for o in fuente[p["pieza"]]:
            n = o.copy()
            n.data = o.data.copy()
            n.hide_render = False
            n.parent = None
            n.matrix_world = T @ o.matrix_world
            bpy.context.scene.collection.objects.link(n)
            for i, s in enumerate(o.material_slots):
                z = ZONA.get((s.material.name if s.material else "").split(".")[0], "anod")
                if z not in mats:
                    mats[z] = material(z, F["zonas"])
                n.data.materials[i] = mats[z]
            if padre is not None:
                n.parent = padre
            puestos.append(n)
    return puestos

def nodo(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        if k.startswith("in_"): n.inputs[k[3:].replace("_", " ")].default_value = v
        else: setattr(n, k, v)
    return n

def material(z, zonas):
    m = bpy.data.materials.new("foto_" + z)
    m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    b = nodo(nt, "ShaderNodeBsdfPrincipled"); L(b.outputs[0], nodo(nt, "ShaderNodeOutputMaterial").inputs[0])
    if z == "lente":
        b.inputs["Base Color"].default_value = (0.012, 0.016, 0.024, 1); b.inputs["Roughness"].default_value = 0.03
        b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.0
        b.inputs["Coat Tint"].default_value = (0.35, 0.6, 0.95, 1); b.inputs["Specular IOR Level"].default_value = 1.0
        return m
    v = zonas.get(z) or dict(zonas["acero"], color="#2c2d30", desgaste=0.6)
    tc = nodo(nt, "ShaderNodeTexCoord").outputs["Object"]
    def mat(op, a, b_, cl=False):
        n = nodo(nt, "ShaderNodeMath", operation=op, use_clamp=cl)
        for i, x in enumerate((a, b_)):
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: L(x, n.inputs[i])
        return n.outputs[0]
    def rango(x, a, b_, c=0.0, d=1.0):
        n = nodo(nt, "ShaderNodeMapRange", in_From_Min=a, in_From_Max=b_, in_To_Min=c, in_To_Max=d); L(x, n.inputs["Value"]); return n.outputs[0]
    def ruido(esc, det=5.0, est=(1, 1, 1), rug=0.6):
        mp = nodo(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = est; L(tc, mp.inputs["Vector"])
        n = nodo(nt, "ShaderNodeTexNoise", in_Scale=esc, in_Detail=det, in_Roughness=rug); L(mp.outputs[0], n.inputs["Vector"]); return n.outputs["Fac"]
    def mez(f, a, b_):
        n = nodo(nt, "ShaderNodeMix", data_type="RGBA"); L(f, n.inputs[0])
        for i, x in ((6, a), (7, b_)):
            if isinstance(x, tuple): n.inputs[i].default_value = tuple(x) + (1.0,)
            else: L(x, n.inputs[i])
        return n.outputs[2]
    geo = nodo(nt, "ShaderNodeNewGeometry")
    bev = nodo(nt, "ShaderNodeBevel", samples=6, in_Radius=0.0014)
    dif = nodo(nt, "ShaderNodeVectorMath", operation="DISTANCE"); L(bev.outputs[0], dif.inputs[0]); L(geo.outputs["Normal"], dif.inputs[1])
    ao = nodo(nt, "ShaderNodeAmbientOcclusion", samples=6, only_local=False, in_Distance=0.012)
    canto = mat("MULTIPLY", rango(dif.outputs["Value"], 0.05, 0.22), rango(ruido(85.0, 8.0), 0.38, 0.58))
    rayas = mat("MULTIPLY", mat("MAXIMUM", rango(ruido(1.0, 2.0, (900, 26, 30)), 0.66, 0.70), rango(ruido(1.0, 2.0, (30, 60, 900)), 0.67, 0.71)), rango(ruido(18.0, 3.0), 0.46, 0.62))
    gasta = float(v.get("desgaste", 1.0))
    w = mat("MULTIPLY", mat("MAXIMUM", canto, mat("MULTIPLY", rayas, 0.5)), 0.95 * gasta, True)
    base = lin(v["color"]); des = lin(v.get("desgaste_color", "#9a9da2"))
    if z == "madera":
        veta = ruido(1.0, 6.0, (95, 5, 95), 0.7)
        c0 = mez(rango(veta, 0.35, 0.65), tuple(x * 0.45 for x in base), tuple(min(1, x * 1.35) for x in base))
    else:
        c0 = mez(rango(ruido(26.0, 4.0), 0.3, 0.7), tuple(x * 0.82 for x in base), tuple(x * 1.18 for x in base))
    c1 = mez(mat("MULTIPLY", rango(ao.outputs["AO"], 0.8, 0.3), 0.30 * float(v.get("polvo", 0.5))), c0, (0.10, 0.09, 0.078))
    L(mez(w, c1, des), b.inputs["Base Color"])
    rg, mt = v.get("rug", [0.5, 0.3]), v.get("met", [0.2, 1.0])
    r0 = rango(ruido(34.0, 4.0), 0.3, 0.7, max(0.05, rg[0] - 0.07), min(1.0, rg[0] + 0.07))
    L(mat("ADD", mat("MULTIPLY", r0, mat("SUBTRACT", 1.0, w)), mat("MULTIPLY", w, rg[1])), b.inputs["Roughness"])
    L(rango(w, 0.0, 1.0, mt[0], mt[1]), b.inputs["Metallic"])
    if v.get("capa"):
        b.inputs["Coat Weight"].default_value = float(v["capa"]); b.inputs["Coat Roughness"].default_value = 0.15
    fz, esc = {"poli": (0.30, 1100.0), "culata": (0.30, 1000.0), "goma": (0.35, 800.0), "madera": (0.10, 500.0)}.get(z, (0.07, 2200.0))
    if z in ("acero", "pulido"):
        alto = ruido(1.0, 3.0, (1500, 30, 1500))
    elif z in ("poli", "culata", "goma"):
        vo = nodo(nt, "ShaderNodeTexVoronoi", in_Scale=esc); L(tc, vo.inputs["Vector"]); alto = vo.outputs["Distance"]
    else:
        alto = ruido(esc, 2.0)
    fino = nodo(nt, "ShaderNodeBevel", samples=6, in_Radius=0.0006)
    bu = nodo(nt, "ShaderNodeBump", in_Strength=fz, in_Distance=0.0003)
    L(mat("SUBTRACT", alto, mat("MULTIPLY", w, 0.8)), bu.inputs["Height"]); L(fino.outputs[0], bu.inputs["Normal"]); L(bu.outputs[0], b.inputs["Normal"])
    return m
