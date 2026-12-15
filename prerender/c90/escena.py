"""Arma el mapa C90 (casa CQB de práctica, cámara cenital 90°) en Blender a partir de data/maps/c90.json del juego.
Uso:  blender -b -P escena.py -- c90.json c90.blend      (o como módulo bpy: sys.argv = ["x", "--", json, salida])
Todo se construye desde la MISMA descripción que usa Godot para las colisiones: lo que se ve es lo que choca.
Texturas: Poly Haven (CC0), carpeta tex/ junto a este archivo. Sin efectos de Godot: toda la luz la calcula Cycles."""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
SPEC, OUT = a[0], a[1]
HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
S = json.load(open(SPEC))
ESTILO = os.environ.get("ESTILO", "dia")          # dia (el de siempre) | roja (emergencia roja, 15/12/2026)
SIN_HOJAS = bool(S.get("puertas")) and ESTILO != "dia"      # las hojas son puertas VIVAS del juego: no van pintadas en el render
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ------------------------------------------------------------------ materiales:  nombre → (textura | None, tinte, metros por repetición, rugosidad×, metal, normal)
M = {
    "patio": ("concrete_pavers", (1.0, 0.98, 0.94), 3.2, 1.0, 0, 0.7),
    "madera_calida": ("brown_planks_03", (1.35, 1.05, 0.8), 1.6, 1.0, 0, 1.0),
    "madera_laminada": ("laminate_floor_02", (1.0, 1.0, 1.0), 1.6, 1.0, 0, 1.0),
    "parquet": ("herringbone_parquet", (1.0, 0.95, 0.88), 1.2, 1.0, 0, 1.0),
    "terrazo": ("terrazzo_tiles", (1.0, 1.0, 1.0), 1.4, 1.0, 0, 1.0),
    "baldosa": ("interior_tiles", (1.0, 1.0, 1.0), 1.2, 0.9, 0, 1.0),
    "baldosa_gris": ("interior_tiles", (0.72, 0.85, 0.95), 1.0, 0.6, 0, 1.0),
    "pared": ("white_stucco", (0.97, 0.95, 0.9), 1.6, 1.0, 0, 0.8),
    "pared_ext": ("plastered_wall_02", (0.95, 0.9, 0.8), 1.6, 1.0, 0, 0.8),
    "madera_clara": ("oak_veneer_01", (1.0, 0.95, 0.88), 1.0, 0.9, 0, 1.0),
    "madera_oscura": ("dark_wood", (0.9, 0.82, 0.75), 1.0, 0.9, 0, 1.0),
    "cuero": ("leather_white", (0.42, 0.24, 0.13), 0.8, 0.9, 0, 1.0),
    "tela_gris": ("rough_linen", (0.58, 0.6, 0.64), 0.7, 1.0, 0, 1.0),
    "tela_azul": ("rough_linen", (0.2, 0.36, 0.62), 0.7, 1.0, 0, 1.0),
    "tela_roja": ("rough_linen", (0.62, 0.16, 0.14), 0.7, 1.0, 0, 1.0),
    "sabana": ("rough_linen", (0.95, 0.95, 0.93), 0.6, 1.0, 0, 0.6),
    "cojin": ("rough_linen", (0.85, 0.62, 0.2), 0.5, 1.0, 0, 1.0),
    "alfombra": ("wool_boucle", (0.78, 0.7, 0.58), 0.9, 1.0, 0, 1.0),
    "paño_verde": ("wool_boucle", (0.02, 0.38, 0.28), 0.5, 1.0, 0, 0.5),
    "mueble_cocina": ("oak_veneer_01", (0.92, 0.92, 0.92), 1.0, 0.7, 0, 1.0),
    "mesada": ("terrazzo_tiles", (0.9, 0.9, 0.92), 1.2, 0.4, 0, 0.3),
    "acero": (None, (0.78, 0.8, 0.82), 1, 0.35, 1.0, 0),
    "metal": (None, (0.85, 0.85, 0.88), 1, 0.25, 1.0, 0),
    "ceramica": (None, (0.96, 0.96, 0.95), 1, 0.15, 0, 0),
    "agua": (None, (0.55, 0.8, 0.9), 1, 0.05, 0, 0),
    "marco": (None, (0.9, 0.9, 0.88), 1, 0.5, 0, 0),
    "puerta": ("oak_veneer_01", (0.85, 0.72, 0.58), 0.8, 0.8, 0, 1.0),
    "maceta": (None, (0.7, 0.36, 0.22), 1, 0.8, 0, 0),
    "seto": (None, (0.04, 0.2, 0.05), 1, 0.9, 0, 0),
    "hoja": (None, (0.06, 0.27, 0.07), 1, 0.7, 0, 0),
    "lampara": (None, (1.0, 0.85, 0.6), 1, 0.5, 0, 0),
    "pantalla": (None, (0.01, 0.01, 0.015), 1, 0.08, 0, 0),
    "notebook": (None, (0.1, 0.1, 0.12), 1, 0.3, 0.5, 0),
    "taco": (None, (0.6, 0.42, 0.22), 1, 0.4, 0, 0),
    "bola_blanca": (None, (0.95, 0.95, 0.9), 1, 0.12, 0, 0),
    "bola_a": (None, (0.8, 0.1, 0.08), 1, 0.12, 0, 0), "bola_b": (None, (0.95, 0.75, 0.1), 1, 0.12, 0, 0),
    "bola_c": (None, (0.1, 0.2, 0.7), 1, 0.12, 0, 0), "bola_d": (None, (0.05, 0.05, 0.05), 1, 0.12, 0, 0),
    "bola_e": (None, (0.1, 0.5, 0.2), 1, 0.12, 0, 0), "bola_f": (None, (0.85, 0.4, 0.1), 1, 0.12, 0, 0),
    "libro_a": (None, (0.6, 0.15, 0.12), 1, 0.7, 0, 0), "libro_b": (None, (0.15, 0.3, 0.55), 1, 0.7, 0, 0),
    "libro_c": (None, (0.2, 0.45, 0.25), 1, 0.7, 0, 0), "libro_d": (None, (0.8, 0.7, 0.4), 1, 0.7, 0, 0),
}
_imgs, _mats = {}, {}

def img(tex, kind, color):
    p = os.path.join(TEX, tex, kind + ".jpg")
    if not os.path.exists(p):
        return None
    if p not in _imgs:
        im = bpy.data.images.load(p)
        im.colorspace_settings.name = "sRGB" if color else "Non-Color"
        _imgs[p] = im
    return _imgs[p]

def mat(name):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    if name == "vidrio":
        bs.inputs["Base Color"].default_value = (0.8, 0.92, 1.0, 1)
        bs.inputs["Roughness"].default_value = 0.03
        bs.inputs["Transmission Weight"].default_value = 1.0
        bs.inputs["IOR"].default_value = 1.0
        _mats[name] = m
        return m
    tex, tint, scale, rough, metal, nk = M[name]
    bs.inputs["Roughness"].default_value = min(rough, 1.0) if tex is None else 0.6
    bs.inputs["Metallic"].default_value = metal
    if name in ("lampara",):
        bs.inputs["Emission Color"].default_value = (1.0, 0.8, 0.5, 1); bs.inputs["Emission Strength"].default_value = 0.6 if ESTILO == "dia" else 0.0   # apagadas
    if tex:
        uv = nt.nodes.new("ShaderNodeUVMap")
        mp = nt.nodes.new("ShaderNodeMapping")
        nt.links.new(uv.outputs["UV"], mp.inputs["Vector"])
        def T(kind, color):
            im = img(tex, kind, color)
            if im is None:
                return None
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; t.interpolation = "Smart"
            nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
            return t
        td, ta, tn = T("diff", True), T("arm", False), T("nor", False)
        col = td.outputs["Color"]
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0; mix.inputs[7].default_value = (*tint, 1)
        nt.links.new(col, mix.inputs[6]); col = mix.outputs[2]
        if ta:
            sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(ta.outputs["Color"], sp.inputs["Color"])
            ao = nt.nodes.new("ShaderNodeMix"); ao.data_type = "RGBA"; ao.blend_type = "MULTIPLY"; ao.inputs[0].default_value = 0.5
            nt.links.new(col, ao.inputs[6]); nt.links.new(sp.outputs["Red"], ao.inputs[7]); col = ao.outputs[2]
            r = nt.nodes.new("ShaderNodeMath"); r.operation = "MULTIPLY"; r.use_clamp = True; r.inputs[1].default_value = rough
            nt.links.new(sp.outputs["Green"], r.inputs[0]); nt.links.new(r.outputs[0], bs.inputs["Roughness"])
        nt.links.new(col, bs.inputs["Base Color"])
        if tn and nk > 0:
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nk
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
        mp.inputs["Scale"].default_value = (1.0 / scale, 1.0 / scale, 1.0 / scale)
    else:
        bs.inputs["Base Color"].default_value = (*tint, 1)
    _mats[name] = m
    return m

# ------------------------------------------------------------------ geometría
def new_obj(name, bm, material):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.data.materials.append(material)
    return ob

TAPER = float(os.environ.get("TAPER", "0"))      # paredes más anchas abajo y más finas arriba (m a cada lado): da profundidad desde arriba

def box_bm(w, h, d, uvscale, taper=0.0):
    """Caja w (X) × d (Y blender) × h (Z) con UV planares en metros / uvscale (el escalado de textura va en el material)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * w, v.co.y * d, v.co.z * h))
    if taper > 0:
        for v in bm.verts:
            if v.co.z < 0:                                   # la base se ensancha en el sentido del grosor; la tapa conserva la medida del mapa
                if w <= d: v.co.x += taper if v.co.x > 0 else -taper
                else: v.co.y += taper if v.co.y > 0 else -taper
    uv = bm.loops.layers.uv.new("UVMap")
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            l[uv].uv = {0: (c.y, c.z), 1: (c.x, c.z), 2: (c.x, c.y)}[ax]
    return bm

def add_part(p, i):
    s = p["s"]; x, z = p["c"]; w, h, d = p["t"]; y0 = p["y0"]; rot = p.get("rot", 0.0)
    material = mat(p["m"])
    if s == "box":
        tp = TAPER if (p.get("tag") in ("pared", "antepecho") and TAPER > 0) else 0.0
        ob = new_obj(f"{p.get('tag','p')}_{i}", box_bm(w, h, d, 1, tp), material)
        if tp == 0 and p.get("b", 0) > 0 and min(w, h, d) > 0.03:
            bv = ob.modifiers.new("b", "BEVEL"); bv.width = min(p["b"], min(w, h, d) * 0.45); bv.segments = 3; bv.limit_method = "ANGLE"
    else:
        bm = bmesh.new()
        if s == "cyl":
            bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=w / 2, radius2=w / 2, depth=h)
        else:
            bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.5)
            for v in bm.verts: v.co = Vector((v.co.x * w, v.co.y * d, v.co.z * h))
        uv = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for l in f.loops: l[uv].uv = (l.vert.co.x + l.vert.co.y, l.vert.co.z)
        ob = new_obj(f"{p.get('tag','p')}_{i}", bm, material)
        for poly in ob.data.polygons: poly.use_smooth = True
    ob.location = (x, -z, y0 + h / 2)
    ob.rotation_euler = (0, 0, -math.radians(rot))
    return ob

# pisos (losa fina que sobresale hacia abajo)
for i, f in enumerate(S["pisos"]):
    off = -0.012 if f["m"] == "patio" else 0.0          # el patio queda 12 mm más abajo: sin superficies coplanares
    p = {"s": "box", "c": [f["x"] + f["w"] / 2, f["z"] + f["d"] / 2], "y0": -0.12 + off, "t": [f["w"], 0.12, f["d"]], "m": f["m"], "tag": "piso"}
    ob = add_part(p, i)
for i, p in enumerate(S["partes"]):
    if SIN_HOJAS and p.get("tag") == "puerta":
        continue
    add_part(p, i)

# ------------------------------------------------------------------ techo SIMULADO: existe para la luz y las sombras pero la cámara no lo ve
ROOF_Y = S["alto_pared"] + 0.02
# un techo por habitación, retirado 17 cm de cada pared: las TAPAS de las paredes quedan a la luz (se ven blancas) y los interiores a la sombra
for i, f in enumerate([f for f in S["pisos"] if f.get("n")]):
    m = 0.17
    roof = new_obj(f"techo_{i}", box_bm(f["w"] - 2 * m, 0.3, f["d"] - 2 * m, 1), mat("pared_ext"))
    roof.location = (f["x"] + f["w"] / 2, -(f["z"] + f["d"] / 2), ROOF_Y + 0.15)
    roof.visible_camera = False                  # invisible para la cámara; sigue tapando sol y cielo y proyectando sombra

# ------------------------------------------------------------------ luz
if ESTILO == "dia":
    # ------------------------------------------------------------------ luz: sol alto y cálido + cielo claro (la casa no tiene techo: todo entra luz)
    sun = bpy.data.lights.new("sol", "SUN")
    sun.energy = 6.5; sun.color = (1.0, 0.96, 0.88); sun.angle = math.radians(1.6)
    so = bpy.data.objects.new("sol", sun)
    so.rotation_euler = (math.radians(48), 0, math.radians(215))      # elevación ≈ 42°: sombras largas hacia el sudeste
    sc.collection.objects.link(so)
    w = bpy.data.worlds.new("cielo"); w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.62, 0.76, 1.0, 1); bg.inputs["Strength"].default_value = 1.3
    sc.world = w

    # luces cálidas de relleno en los interiores (lámparas): suben la sensación acogedora sin tocar la regla «luz sólo de Blender»
    for (lx, lz) in [(3.4, 11.5), (3.4, 2.5), (10.0, 3.6), (10.0, 11.0), (17.0, 2.5), (3.5, 7.0), (14.7, 6.5), (18.2, 6.5), (16.5, 11.5)]:
        ld = bpy.data.lights.new("lamp", "POINT"); ld.energy = 260; ld.color = (1.0, 0.82, 0.6); ld.shadow_soft_size = 0.3
        lo = bpy.data.objects.new("lamp", ld); lo.location = (lx, -lz, 2.35); sc.collection.objects.link(lo)
    sc["exposicion"] = 0.7
else:
    # EMERGENCIA ROJA (15/12/2026, pedido del dueño: casa desolada, luces bajas, oscura, alguna luz roja, pero SIN habitaciones muy oscuras):
    # se cortó la luz; en cada ambiente queda una baliza de emergencia roja en el techo (visible desde arriba) que ilumina todo el cuarto,
    # más un relleno rojo tenue del lado opuesto, una luna fría que sólo entra por el patio (los techos simulados la tapan) y velas en dos cuartos.
    sun = bpy.data.lights.new("luna", "SUN")
    sun.energy = 0.6; sun.color = (0.5, 0.62, 1.0); sun.angle = math.radians(0.8)
    so = bpy.data.objects.new("luna", sun); so.rotation_euler = (math.radians(58), 0, math.radians(200)); sc.collection.objects.link(so)
    w = bpy.data.worlds.new("cielo"); w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.012, 0.018, 0.04, 1); bg.inputs["Strength"].default_value = 1.0
    sc.world = w
    bal_m = bpy.data.materials.new("baliza"); bal_m.use_nodes = True
    bs = bal_m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.9, 0.02, 0.01, 1); bs.inputs["Emission Color"].default_value = (1.0, 0.05, 0.02, 1); bs.inputs["Emission Strength"].default_value = 9.0
    for f in [f for f in S["pisos"] if f.get("n")]:
        cx, cz = f["x"] + f["w"] / 2, f["z"] + f["d"] / 2
        area = f["w"] * f["d"]
        apagado = f["n"] in ("Baño", "Estudio")          # dos cuartos con la baliza muerta: casi a oscuras, sólo el relleno frío y una vela
        # baliza de emergencia = FOCO rojo hacia abajo con borde suave: charco de luz en el centro y esquinas en sombra (nada de luz pareja)
        ld = bpy.data.lights.new("baliza", "SPOT")
        ld.energy = (25 if apagado else 330 + 9 * area); ld.color = (1.0, 0.05, 0.02)
        ld.spot_size = math.radians(115); ld.spot_blend = 0.9; ld.shadow_soft_size = 0.12
        lo = bpy.data.objects.new("baliza", ld); lo.location = (cx, -cz, 2.45); lo.rotation_euler = (0, 0, 0); sc.collection.objects.link(lo)
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.16, radius2=0.1, depth=0.12)
        ob = new_obj("baliza_lente", bm, bal_m if not apagado else mat("pantalla")); ob.location = (cx, -cz, 2.4); ob.visible_shadow = False
        # relleno FRÍO muy tenue (luna que se cuela por las ventanas): las zonas fuera del charco rojo quedan azul-gris oscuro, no negras
        ld2 = bpy.data.lights.new("relleno", "POINT"); ld2.energy = 7 + 0.35 * area; ld2.color = (0.45, 0.58, 1.0); ld2.shadow_soft_size = 0.5
        lo2 = bpy.data.objects.new("relleno", ld2); lo2.location = (f["x"] + f["w"] * 0.5, -(f["z"] + f["d"] * 0.5), 1.9); sc.collection.objects.link(lo2)
    # velas: Estudio y Dormitorio NE (alguien se atrincheró)
    for (vx, vz) in [(5.6, 7.9), (17.6, 3.4)]:
        ld = bpy.data.lights.new("vela", "POINT"); ld.energy = 14; ld.color = (1.0, 0.55, 0.2); ld.shadow_soft_size = 0.05
        lo = bpy.data.objects.new("vela", ld); lo.location = (vx, -vz, 0.85); sc.collection.objects.link(lo)
    # patio: dos faroles de seguridad tenues (el patio no queda negro)
    for (px, pz) in [(2.0, 16.0), (18.0, 16.0), (-2.5, 6.0), (22.5, 6.0)]:
        ld = bpy.data.lights.new("farol", "POINT"); ld.energy = 110; ld.color = (1.0, 0.1, 0.04); ld.shadow_soft_size = 0.2
        lo = bpy.data.objects.new("farol", ld); lo.location = (px, -pz, 2.6); sc.collection.objects.link(lo)
    sc["exposicion"] = 1.0
sc["estilo"] = ESTILO

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("guardado", OUT, "objetos", len(bpy.data.objects))
