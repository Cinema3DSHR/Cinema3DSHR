"""ARMADO DE LA ESCENA «CALLE EN RUINAS» (variante de armar_escena.py: sin mansión, piscina ni lámparas) desde el GLB de tools/mapas/calle_exportar_glb.py (única fuente de verdad).
  blender -b -P armar_escena.py -- <mapa.json> <camara_id> <variante> <salida.blend> [muestras]
Importa mapas/<id>/fuente/<id>.glb (geometría + materiales con nombre), pone materiales PBR por nombre, luces (luces.json + lámparas
del layout), cielo/ambiente de la variante y la cámara maestra del manifiesto. NO mueve ni escala nada de lo que vino de Godot."""
import json, math, os, sys
import bpy, mathutils

ARGS = sys.argv[sys.argv.index("--") + 1:]
MAPA, CAM_ID, VARIANTE, SALIDA = ARGS[:4]
MUESTRAS = int(ARGS[4]) if len(ARGS) > 4 else 192
RAIZ = os.path.dirname(os.path.abspath(MAPA))
M = json.load(open(MAPA))


def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_a_color(h):
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (srgb2lin(r), srgb2lin(g), srgb2lin(b), 1.0)


def g2b(p):                       # Godot (x, y, z) -> Blender (x, -z, y)
    return (p[0], -p[2], p[1])


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(RAIZ, "fuente", M["id"] + ".glb"))
sc = bpy.context.scene

# ------------------------------------------------------------------ materiales por nombre
PRESETS = {  # prefijo: (rugosidad, metal, escala del ruido)
    "plaster": (0.9, 0.0, 40.0), "paint": (0.6, 0.0, 30.0), "plank": (0.5, 0.0, 12.0), "carpet": (1.0, 0.0, 80.0),
    "tilef": (0.25, 0.0, 6.0), "stone": (0.85, 0.0, 25.0), "sheet": (0.45, 0.7, 18.0), "concrete": (0.95, 0.0, 14.0),
    "metal": (0.35, 0.9, 10.0), "asphalt": (0.97, 0.0, 60.0),
}


def material_pbr(mat, prefijo, hexcol):
    rug, met, esc = PRESETS[prefijo]
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    base = hex_a_color(hexcol) if hexcol else {"concrete": (0.42, 0.42, 0.4, 1), "metal": (0.55, 0.57, 0.6, 1), "asphalt": (0.07, 0.07, 0.075, 1)}.get(prefijo, (0.5, 0.5, 0.5, 1))
    ruido = nt.nodes.new("ShaderNodeTexNoise")
    ruido.inputs["Scale"].default_value = esc
    ruido.inputs["Detail"].default_value = 6
    mezcla = nt.nodes.new("ShaderNodeMix")
    mezcla.data_type = "RGBA"
    mezcla.inputs[0].default_value = 0.12
    mezcla.inputs[6].default_value = base
    mezcla.inputs[7].default_value = tuple(c * 0.7 for c in base[:3]) + (1.0,)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(coord.outputs["Object"], ruido.inputs["Vector"])
    nt.links.new(ruido.outputs["Fac"], mezcla.inputs[0])
    nt.links.new(mezcla.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rug
    bsdf.inputs["Metallic"].default_value = met
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    nt.links.new(ruido.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs[0], out.inputs[0])


def material_vidrio(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    g = nt.nodes.new("ShaderNodeBsdfGlass")
    g.inputs["Roughness"].default_value = 0.02
    g.inputs["IOR"].default_value = 1.45
    g.inputs["Color"].default_value = (0.82, 0.92, 0.95, 1)
    nt.links.new(g.outputs[0], out.inputs[0])


def es_transparente(mat):
    if not mat.use_nodes:
        return False
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            a = n.inputs["Alpha"]
            if a.is_linked or a.default_value < 0.98:
                return True
    return False


# ------------------------------------------------------------------ materiales realistas de calle en ruinas (procedurales, coordenadas de MUNDO: triplanar por normal)
import random as _rnd

def _n(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        if k.startswith("i_"):
            n.inputs[k[2:].replace("_", " ")].default_value = v
        else:
            setattr(n, k, v)
    return n


def _mat(nt, a, b, op, clamp=False):
    n = nt.nodes.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None: continue
        if hasattr(v, "node"): nt.links.new(v, n.inputs[i])
        else: n.inputs[i].default_value = v
    return n.outputs[0]


def material_calle(mat, kind, hexcol, tinte=None):
    """kind: brick, plaster, concrete, dirt, soot, rust, dark, rubble. Rugosidad, grietas, desgaste, manchas y relieve por bump."""
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    L = nt.links.new
    out = _n(nt, "ShaderNodeOutputMaterial"); bsdf = _n(nt, "ShaderNodeBsdfPrincipled")
    geo = _n(nt, "ShaderNodeNewGeometry")
    sep = _n(nt, "ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], sep.inputs[0])
    sn = _n(nt, "ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sn.inputs[0])
    # Blender: X este, Y = -Z de Godot (a lo largo de la calle), Z arriba. Paredes E/O -> (Y,Z); paredes N/S -> (X,Z); suelo/techo -> (X,Y)
    ax_ = _n(nt, "ShaderNodeMath", operation="ABSOLUTE"); L(sn.outputs[0], ax_.inputs[0])
    ay_ = _n(nt, "ShaderNodeMath", operation="ABSOLUTE"); L(sn.outputs[2], ay_.inputs[0])
    wx = _mat(nt, ax_.outputs[0], 0.6, "GREATER_THAN"); wy = _mat(nt, ay_.outputs[0], 0.6, "GREATER_THAN")
    xy = _n(nt, "ShaderNodeCombineXYZ"); L(sep.outputs[0], xy.inputs[0]); L(sep.outputs[1], xy.inputs[1])
    zy = _n(nt, "ShaderNodeCombineXYZ"); L(sep.outputs[1], zy.inputs[0]); L(sep.outputs[2], zy.inputs[1])   # (Y,Z): paredes E/O
    xz = _n(nt, "ShaderNodeCombineXYZ"); L(sep.outputs[0], xz.inputs[0]); L(sep.outputs[2], xz.inputs[1])
    m1 = _n(nt, "ShaderNodeMix", data_type="VECTOR"); L(wx, m1.inputs[0]); L(xz.outputs[0], m1.inputs[4]); L(zy.outputs[0], m1.inputs[5])
    m2 = _n(nt, "ShaderNodeMix", data_type="VECTOR"); L(wy, m2.inputs[0]); L(m1.outputs[1], m2.inputs[4]); L(xy.outputs[0], m2.inputs[5])
    P2 = m2.outputs[1]                       # coordenadas 2D del plano de la cara
    pos = geo.outputs["Position"]

    def ruido(esc, det=6, rug=0.55, vec=None):
        r = _n(nt, "ShaderNodeTexNoise", noise_dimensions="3D", i_Scale=esc, i_Detail=det, i_Roughness=rug)
        L(vec or pos, r.inputs["Vector"]); return r.outputs["Fac"]

    def rampa(fac, a, b, pa=0.0, pb=1.0):
        r = _n(nt, "ShaderNodeValToRGB"); r.color_ramp.elements[0].position = pa; r.color_ramp.elements[1].position = pb
        r.color_ramp.elements[0].color = a; r.color_ramp.elements[1].color = b; L(fac, r.inputs[0]); return r.outputs[0]

    def mascara(fac, lo, hi):
        r = _n(nt, "ShaderNodeMapRange", clamp=True, i_From_Min=lo, i_From_Max=hi); L(fac, r.inputs[0]); return r.outputs[0]

    def mezcla(f, a, b):
        m = _n(nt, "ShaderNodeMix", data_type="RGBA"); L(f, m.inputs[0]); L(a, m.inputs[6]) if hasattr(a, "node") else None
        if not hasattr(a, "node"): m.inputs[6].default_value = a
        if hasattr(b, "node"): L(b, m.inputs[7])
        else: m.inputs[7].default_value = b
        return m.outputs[2]

    def grietas(esc, ancho):
        v = _n(nt, "ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="DISTANCE_TO_EDGE", i_Scale=esc, i_Randomness=1.0)
        w = _n(nt, "ShaderNodeTexNoise", noise_dimensions="3D", i_Scale=esc * 2.2, i_Detail=3)
        L(pos, w.inputs["Vector"])
        mv = _n(nt, "ShaderNodeVectorMath", operation="ADD"); L(pos, mv.inputs[0])
        sc = _n(nt, "ShaderNodeVectorMath", operation="SCALE", i_Scale=0.35); L(w.outputs["Color"], sc.inputs[0]); L(sc.outputs[0], mv.inputs[1])
        L(mv.outputs[0], v.inputs["Vector"])
        r = _n(nt, "ShaderNodeMapRange", clamp=True, i_From_Min=0.0, i_From_Max=ancho, i_To_Min=1.0, i_To_Max=0.0); L(v.outputs["Distance"], r.inputs[0])
        return r.outputs[0]                  # 1 = dentro de la grieta

    def srgb(h): return hex_a_color(h)
    rug_v = 0.9; met = 0.0; rug_link = None
    if kind == "brick":
        b = _n(nt, "ShaderNodeTexBrick", i_Scale=1.0, i_Mortar_Size=0.012, i_Mortar_Smooth=0.1, i_Bias=0.0, i_Brick_Width=0.24, i_Row_Height=0.075,
               i_Color1=(0.34, 0.12, 0.07, 1), i_Color2=(0.22, 0.08, 0.05, 1), i_Mortar=(0.42, 0.40, 0.36, 1))
        b.offset = 0.5; b.offset_frequency = 2; L(P2, b.inputs["Vector"])
        var = ruido(9.0, 5)
        col = mezcla(mascara(var, 0.35, 0.75), b.outputs["Color"], (0.16, 0.06, 0.04, 1))   # ladrillos más quemados / sucios
        hollin = mascara(ruido(1.6, 5), 0.45, 0.8)
        col = mezcla(_mat(nt, hollin, 0.7, "MULTIPLY"), col, (0.04, 0.035, 0.03, 1))
        cr = grietas(0.55, 0.014); col = mezcla(cr, col, (0.015, 0.012, 0.01, 1))
        h = _mat(nt, b.outputs["Fac"], ruido(40.0, 8), "ADD")
        bump_h = _mat(nt, h, cr, "SUBTRACT"); rug_v = 0.92
    elif kind in ("plaster", "white"):
        base = srgb(hexcol)
        v = ruido(3.0, 6); col = mezcla(mascara(v, 0.3, 0.7), tuple(c * 0.78 for c in base[:3]) + (1,), tuple(min(1, c * 1.08) for c in base[:3]) + (1,))
        # desprendimientos: el revoque cae y deja ver el ladrillo
        b = _n(nt, "ShaderNodeTexBrick", i_Scale=1.0, i_Mortar_Size=0.012, i_Brick_Width=0.24, i_Row_Height=0.075, i_Color1=(0.30, 0.11, 0.07, 1), i_Color2=(0.2, 0.07, 0.05, 1), i_Mortar=(0.4, 0.38, 0.34, 1))
        b.offset = 0.5; b.offset_frequency = 2; L(P2, b.inputs["Vector"])
        caida = mascara(_mat(nt, ruido(1.3, 5), ruido(7.0, 4), "ADD"), 1.0, 1.12)
        col = mezcla(caida, col, b.outputs["Color"])
        hum = mascara(ruido(0.9, 4), 0.5, 0.85)                        # manchas de humedad / hollín
        col = mezcla(_mat(nt, hum, 0.8, "MULTIPLY"), col, (0.05, 0.045, 0.04, 1))
        cr = grietas(0.6, 0.012); col = mezcla(cr, col, (0.02, 0.018, 0.016, 1))
        bump_h = _mat(nt, _mat(nt, ruido(30.0, 8), _mat(nt, caida, -0.6, "MULTIPLY"), "ADD"), cr, "SUBTRACT"); rug_v = 0.95
    elif kind == "concrete":
        v = ruido(2.5, 7); col = rampa(v, (0.28, 0.28, 0.27, 1), (0.52, 0.51, 0.49, 1), 0.3, 0.7)
        hum = mascara(ruido(0.8, 5), 0.5, 0.8); col = mezcla(_mat(nt, hum, 0.7, "MULTIPLY"), col, (0.06, 0.055, 0.05, 1))
        cr = grietas(0.5, 0.012); col = mezcla(cr, col, (0.02, 0.02, 0.02, 1))
        herr = mascara(ruido(5.0, 3), 0.62, 0.7); col = mezcla(_mat(nt, herr, 0.5, "MULTIPLY"), col, (0.24, 0.1, 0.05, 1))   # armadura oxidada
        bump_h = _mat(nt, ruido(25.0, 9), cr, "SUBTRACT"); rug_v = 0.97
    elif kind == "dirt":
        # deformación de coordenadas (rompe cualquier repetición) + 4 escalas de color: parches enormes, manchas, grano y moteado
        wv = _n(nt, "ShaderNodeTexNoise", noise_dimensions="3D", i_Scale=0.07, i_Detail=4); L(pos, wv.inputs["Vector"])
        wp = _n(nt, "ShaderNodeVectorMath", operation="ADD"); L(pos, wp.inputs[0])
        ws = _n(nt, "ShaderNodeVectorMath", operation="SCALE", i_Scale=14.0); L(wv.outputs["Color"], ws.inputs[0]); L(ws.outputs[0], wp.inputs[1])
        pos = wp.outputs[0]
        macro = ruido(0.05, 3); medio = ruido(0.6, 6); grano = ruido(9.0, 8); fino = ruido(80.0, 4)
        arcilla = rampa(macro, (0.30, 0.17, 0.09, 1), (0.47, 0.34, 0.21, 1), 0.25, 0.75)      # arcilla rojiza ↔ limo claro
        seca = (0.52, 0.42, 0.30, 1); oscura = (0.27, 0.18, 0.105, 1)
        col = mezcla(mascara(medio, 0.30, 0.70), arcilla, oscura)
        col = mezcla(mascara(_mat(nt, medio, macro, "MULTIPLY"), 0.38, 0.62), col, seca)        # costras de polvo seco
        col = mezcla(_mat(nt, mascara(grano, 0.35, 0.65), 0.35, "MULTIPLY"), col, (0.60, 0.50, 0.38, 1))   # arena clara en el grano
        spk = _n(nt, "ShaderNodeTexVoronoi", voronoi_dimensions="3D", i_Scale=220.0, i_Randomness=1.0); L(pos, spk.inputs["Vector"])
        col = mezcla(_mat(nt, mascara(spk.outputs["Distance"], 0.28, 0.12), 0.55, "MULTIPLY"), col, (0.68, 0.64, 0.58, 1))   # granitos de cuarzo
        col = mezcla(_mat(nt, mascara(fino, 0.55, 0.75), 0.4, "MULTIPLY"), col, (0.10, 0.07, 0.05, 1))          # motas de materia oscura
        v = grano
        # BARRO: manchones húmedos oscuros, charcos brillosos con reflejo y surcos de rueda/botas
        # huellas de ruedas: 6 surcos paralelos a la calle, ondulados, a tramos (se cortan y reaparecen); charquitos sólo dentro de los surcos
        zs = _n(nt, "ShaderNodeMath", operation="SINE"); zm = _n(nt, "ShaderNodeMath", operation="MULTIPLY"); zm.inputs[1].default_value = 0.17; L(sep.outputs[1], zm.inputs[0]); L(zm.outputs[0], zs.inputs[0])
        ond = _mat(nt, zs.outputs[0], 0.45, "MULTIPLY"); desv = _mat(nt, ruido(0.12, 2, vec=pos), 1.6, "MULTIPLY")
        xo = _mat(nt, _mat(nt, sep.outputs[0], ond, "ADD"), desv, "ADD")
        huella = None
        for cx in (-5.0, -3.2, -0.9, 0.9, 3.2, 5.0):
            d = _mat(nt, _mat(nt, xo, cx, "SUBTRACT"), None, "ABSOLUTE")
            m = _n(nt, "ShaderNodeMapRange", clamp=True, i_From_Min=0.10, i_From_Max=0.34, i_To_Min=1.0, i_To_Max=0.0); L(d, m.inputs[0])
            huella = m.outputs[0] if huella is None else _mat(nt, huella, m.outputs[0], "MAXIMUM")
        tramo = mascara(ruido(0.09, 3, vec=geo.outputs["Position"]), 0.42, 0.55)
        barro = _mat(nt, huella, tramo, "MULTIPLY")
        charco = _mat(nt, mascara(barro, 0.7, 0.95), mascara(ruido(0.35, 3, vec=geo.outputs["Position"]), 0.58, 0.64), "MULTIPLY")
        col = mezcla(_mat(nt, barro, 0.95, "MULTIPLY"), col, (0.075, 0.048, 0.027, 1))
        col = mezcla(charco, col, (0.035, 0.027, 0.02, 1))
        gr = _n(nt, "ShaderNodeTexVoronoi", voronoi_dimensions="3D", i_Scale=60.0, i_Randomness=1.0); L(pos, gr.inputs["Vector"])
        piedras = mascara(gr.outputs["Distance"], 0.5, 0.2)
        col = mezcla(_mat(nt, _mat(nt, piedras, mascara(ruido(3.0, 3), 0.5, 0.7), "MULTIPLY"), _mat(nt, barro, -1.0, "MULTIPLY", True), "SUBTRACT", True), col, (0.42, 0.40, 0.36, 1))   # grava (tapada por el barro)
        cr = grietas(0.35, 0.012); col = mezcla(_mat(nt, _mat(nt, cr, 0.4, "MULTIPLY"), _mat(nt, barro, -1.0, "MULTIPLY", True), "SUBTRACT", True), col, (0.08, 0.06, 0.045, 1))
        sur = _n(nt, "ShaderNodeTexWave", wave_type="BANDS", bands_direction="Y", i_Scale=0.7, i_Distortion=5.0, i_Detail=2); L(pos, sur.inputs["Vector"])
        surcos = _mat(nt, sur.outputs["Fac"], _mat(nt, barro, 1.5, "MULTIPLY", True), "MULTIPLY")
        base_h = _mat(nt, ruido(45.0, 9), _mat(nt, piedras, _mat(nt, barro, -1.0, "MULTIPLY", True), "SUBTRACT", True), "ADD")
        bump_h = _mat(nt, _mat(nt, base_h, _mat(nt, surcos, 1.4, "MULTIPLY"), "ADD"), _mat(nt, charco, 1.5, "MULTIPLY"), "SUBTRACT")
        rug_link = _mat(nt, _mat(nt, 1.0, _mat(nt, barro, 0.35, "MULTIPLY"), "SUBTRACT"), _mat(nt, charco, 0.7, "MULTIPLY"), "SUBTRACT", True); rug_v = 1.0
    elif kind == "rust":
        v = ruido(6.0, 8); col = rampa(v, (0.15, 0.05, 0.02, 1), (0.45, 0.2, 0.08, 1), 0.3, 0.8); met = 0.5; rug_v = 0.75
        bump_h = ruido(30.0, 6)
    elif kind in ("soot", "dark"):
        v = ruido(4.0, 6); col = rampa(v, (0.012, 0.011, 0.01, 1), (0.07, 0.065, 0.06, 1)); rug_v = 0.9
        bump_h = ruido(28.0, 7)
    else:                                         # rubble: bloques rotos de hormigón y ladrillo
        vr = _n(nt, "ShaderNodeTexVoronoi", voronoi_dimensions="3D", i_Scale=4.0, i_Randomness=1.0); L(pos, vr.inputs["Vector"])
        ladr = mascara(ruido(2.0, 2), 0.45, 0.55)
        col = mezcla(ladr, rampa(vr.outputs["Distance"], (0.25, 0.24, 0.22, 1), (0.50, 0.48, 0.44, 1)), (0.30, 0.1, 0.06, 1))
        cr = grietas(2.5, 0.05); col = mezcla(cr, col, (0.02, 0.02, 0.02, 1))
        bump_h = _mat(nt, ruido(22.0, 8), vr.outputs["Distance"], "ADD"); rug_v = 0.95
    if tinte is not None:                         # tinte propio de cada lote de piezas: ninguna piedra ni ladrillo es igual a otro
        tm = _n(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY", i_Factor=1.0); L(col, tm.inputs[6]); tm.inputs[7].default_value = tinte; col = tm.outputs[2]
    L(col, bsdf.inputs["Base Color"])
    bp = _n(nt, "ShaderNodeBump", i_Strength=0.35 if kind != "dirt" else 0.6, i_Distance=0.05); L(bump_h, bp.inputs["Height"]); L(bp.outputs[0], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = rug_v; bsdf.inputs["Metallic"].default_value = met
    if rug_link is not None: L(rug_link, bsdf.inputs["Roughness"])
    L(bsdf.outputs[0], out.inputs[0])


def esparcir_suelo(sc):
    """Piedras y ladrillos rotos sobre la calzada y las veredas. Semilla fija: todos los lotes del render arman exactamente lo mismo."""
    import bmesh
    R = _rnd.Random(20261207)
    def pieza(bm, c, s, rot, tipo):
        if tipo == "ladrillo":                      # ladrillo entero, partido en trozo o astillado: vértices desparejos
            sx, sy, sz = s * 0.24 * R.uniform(0.3, 1.0), s * 0.115 * R.uniform(0.55, 1.0), s * R.choice((0.075, 0.075, 0.06, 0.04))
            g = bmesh.ops.create_cube(bm, size=1.0); jit = R.uniform(0.04, 0.16)
        else:
            k = R.random()
            if k < 0.35:   g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.5); sx, sy, sz = R.uniform(0.7, 1.4), R.uniform(0.6, 1.2), R.uniform(0.4, 0.8); jit = R.uniform(0.05, 0.15)   # canto rodado
            elif k < 0.7:  g = bmesh.ops.create_cube(bm, size=1.0);                        sx, sy, sz = R.uniform(0.5, 1.5), R.uniform(0.5, 1.2), R.uniform(0.3, 0.9); jit = R.uniform(0.15, 0.32)  # piedra angulosa
            else:          g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.5); sx, sy, sz = R.uniform(1.0, 1.8), R.uniform(0.8, 1.5), R.uniform(0.2, 0.45); jit = R.uniform(0.04, 0.12)   # laja chata
            sx, sy, sz = sx * s, sy * s, sz * s
        vs = g["verts"]
        for v in vs:
            v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
            v.co += mathutils.Vector((R.uniform(-1, 1) * sx, R.uniform(-1, 1) * sy, R.uniform(-1, 1) * sz)) * jit
        M = mathutils.Matrix.Translation(c) @ mathutils.Euler((R.uniform(-0.3, 0.3), R.uniform(-0.3, 0.3), rot)).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=M, verts=vs)
    def en_calle(bordes=False):
        x = R.gauss(0, 4.2)                                   # más piedritas en el eje de la calle, ralas hacia los costados
        if abs(x) > 14.5: x = R.uniform(-9, 9)
        z = R.uniform(-618.0, -92.0)
        return x, z, (0.03 if abs(x) < 11.0 else 0.2)
    # montoncitos de escombro: 70 grupos al azar (lejos de las paredes), 2 a 6 piezas, tamaños y giros distintos
    grupos = []
    for _ in range(70):
        x = R.uniform(-8.0, 8.0); z = R.uniform(-610.0, -95.0)
        grupos.append((x, z, R.randint(2, 6)))
    objs = []
    TINTES = {"ladrillos_rotos": [(1.0, 1.0, 1.0), (1.3, 0.9, 0.8), (0.7, 0.55, 0.5), (1.15, 1.0, 0.7), (0.5, 0.42, 0.4)],
              "piedras": [(1.0, 1.0, 1.0), (1.25, 1.15, 0.95), (0.7, 0.72, 0.78), (1.1, 0.95, 0.8), (0.55, 0.5, 0.46)],
              "piedritas": [(1.0, 1.0, 1.0), (1.3, 1.2, 1.0), (0.75, 0.7, 0.65), (1.15, 1.0, 0.85), (0.6, 0.58, 0.55)]}
    for nombre in ("ladrillos_rotos", "piedras", "piedritas"):
        for lote in range(5):
            bm = bmesh.new()
            if nombre == "ladrillos_rotos":
                for gx, gz, k in grupos[lote::5]:
                    for _ in range(k):
                        pieza(bm, mathutils.Vector((gx + R.gauss(0, 0.9), -(gz + R.gauss(0, 0.9)), 0.04)), R.uniform(0.35, 1.1), R.uniform(0, 6.283), "ladrillo")
            elif nombre == "piedras":
                for _ in range(440):
                    x, z, y = en_calle(); s_ = R.uniform(0.07, 0.30) * (2.0 if R.random() < 0.03 else 1.0)
                    pieza(bm, mathutils.Vector((x, -z, y + s_ * 0.1)), s_, R.uniform(0, 6.283), "piedra")
            else:
                for _ in range(2800):
                    x, z, y = en_calle(); s_ = R.uniform(0.02, 0.09)
                    pieza(bm, mathutils.Vector((x, -z, y + s_ * 0.1)), s_, R.uniform(0, 6.283), "piedra")
            me = bpy.data.meshes.new("%s_%d" % (nombre, lote)); bm.to_mesh(me); bm.free()
            ob = bpy.data.objects.new(me.name, me); sc.collection.objects.link(ob)
            mt = bpy.data.materials.new(me.name); material_calle(mt, "brick" if nombre == "ladrillos_rotos" else "rubble", None, TINTES[nombre][lote] + (1.0,)); me.materials.append(mt)
            objs.append(ob)

reemplazados = {"calle": 0, "vidrio": 0, "conservado": 0}
TIPO = {"concrete": "concrete", "stone_8a5040": "brick", "stone_7c7468": "rubble", "stone_5e5040": "dirt", "paint_262320": "soot", "paint_1c1a18": "dark", "sheet_7a4526": "rust",
        "plaster_9a8b73": "plaster", "plaster_c9c6bd": "plaster"}
for mat in bpy.data.materials:
    nombre = mat.name.split(".")[0]
    if nombre in TIPO:
        material_calle(mat, TIPO[nombre], nombre.partition("_")[2] or None)
        reemplazados["calle"] += 1
    elif es_transparente(mat) or nombre == "glass":
        material_vidrio(mat)
        reemplazados["vidrio"] += 1
    else:
        reemplazados["conservado"] += 1
esparcir_suelo(sc)
print("MATERIALES", reemplazados)

# ------------------------------------------------------------------ cielo y ambiente (atardecer: sol bajo desde el oeste, cielo cálido)
noche = VARIANTE != "atardecer"
AMB = {
    "noche": {"top": (0.012, 0.018, 0.04), "horizon": (0.07, 0.085, 0.13), "luna_rot": (-38, 160), "luna_col": (0.62, 0.7, 1.0), "luna_e": 2.2, "exposicion": 0.2},
    "atardecer": {"top": (0.20, 0.28, 0.48), "horizon": (0.95, 0.62, 0.40), "luna_rot": (-14, -78), "luna_col": (1.0, 0.72, 0.48), "luna_e": 4.0, "exposicion": 0.0},
}
A = AMB["noche" if noche else "atardecer"]
w = bpy.data.worlds.new("cielo")
w.use_nodes = True
nt = w.node_tree
nt.nodes.clear()
sal = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
coord = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); rampa = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(coord.outputs["Generated"], sep.inputs[0])
mapeo = nt.nodes.new("ShaderNodeMapRange"); mapeo.inputs[1].default_value = 0.45; mapeo.inputs[2].default_value = 1.0
nt.links.new(sep.outputs["Z"], mapeo.inputs[0])
rampa.color_ramp.elements[0].color = A["horizon"] + (1,)
rampa.color_ramp.elements[1].color = A["top"] + (1,)
nt.links.new(mapeo.outputs[0], rampa.inputs[0])
nt.links.new(rampa.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = 1.0
nt.links.new(bg.outputs[0], sal.inputs[0])
sc.world = w
luna = bpy.data.lights.new("sol", "SUN")
luna.color = A["luna_col"]; luna.energy = A["luna_e"]; luna.angle = math.radians(0.6)
lo = bpy.data.objects.new("sol", luna)
pit, yaw = math.radians(A["luna_rot"][0]), math.radians(A["luna_rot"][1])
dg = mathutils.Vector((-math.sin(yaw) * math.cos(pit), math.sin(pit), -math.cos(yaw) * math.cos(pit)))   # dirección Godot (hacia donde apunta)
lo.rotation_euler = mathutils.Vector(g2b(dg)).to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(lo)

# ------------------------------------------------------------------ cámara maestra
cdef = [c for c in M["camaras"] if c["id"] == CAM_ID][0]
c = cdef["camara"]
cd = bpy.data.cameras.new("maestra")
cd.sensor_fit = "HORIZONTAL"
cd.sensor_width = 36.0
cd.angle_x = math.radians(c["hfov_deg"])
cd.clip_start, cd.clip_end = 0.5, 4000.0
co = bpy.data.objects.new("maestra", cd)
sc.collection.objects.link(co)
co.location = g2b(c["pos"])
yaw, pitch = math.radians(c["yaw_deg"]), math.radians(c["pitch_deg"])
fg = mathutils.Vector((-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)))
fb = mathutils.Vector(g2b(fg))
co.rotation_euler = fb.to_track_quat("-Z", "Y").to_euler()
sc.camera = co

# ------------------------------------------------------------------ motor
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = MUESTRAS
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 6
sc.cycles.seed = 1234
sc.cycles.use_animated_seed = False
sc.cycles.use_light_tree = True
sc.view_settings.view_transform = "Filmic"        # el mismo tono que usa Godot en la misión (TONE_MAPPER_FILMIC)
sc.view_settings.exposure = A["exposicion"]
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.film_transparent = False
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SALIDA))
print("ESCENA LISTA", SALIDA, "variante", VARIANTE, "camara", CAM_ID)
