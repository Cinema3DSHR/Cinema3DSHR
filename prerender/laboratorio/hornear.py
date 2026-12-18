"""LAB-02 · COMPLEJO TÁCTICO (Extracción Vertical): horneado por SALAS para jugar en 1.ª y 3.ª persona.
Entrada: laboratorio.json (copia de data/maps/laboratorio.json del juego, generado por tools/laboratorio/layout.py).
Método (el mismo del Edificio 01 de Black Veil, que en el teléfono anda a ~50 FPS a 70 px/m): se arma el complejo ENTERO en Blender
(luz, rebotes y sombras de verdad) y se hornea sólo la zona pedida — una sala o media sala — en un atlas con toda la luz de Cycles.
Salida por zona: lab_<zona>.png (atlas) + lab_<zona>.json (triángulos en coordenadas de Godot + UV). Los vidrios grandes (vidrio_lab,
vidrio_ext) NO se hornean: el juego los dibuja aparte (se ve a través).
Estética (pedido del dueño 18/12/2026): texturas lindas (Poly Haven CC0, ../hacienda/tex), LÍNEAS en las aristas (nodo Bevel: donde la
normal redondeada se aparta de la real se oscurece), oscuridad inmersiva con pocas luces (las del JSON) y carteles con texto real.
Uso:
  blender -b -P hornear.py -- laboratorio.json lista                      → imprime las zonas (una por línea)
  blender -b -P hornear.py -- laboratorio.json <zona> <salida> <muestras> [px_por_m]
  blender -b -P hornear.py -- laboratorio.json foto <salida> <muestras>   → foto de control (FOTO_CAM="x,y,z,tx,ty,tz" en coords de Godot)"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
ENTRADA, ZONA = A[0], A[1]
OUT = A[2] if len(A) > 2 else "salida"
MUESTRAS = int(A[3]) if len(A) > 3 else 128
PPM = float(A[4]) if len(A) > 4 else 70.0
MAXN = int(os.environ.get("MAX_ATLAS", "4096"))
AQUI = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(AQUI, "..", "hacienda", "tex")
FUENTE = os.path.join(AQUI, "fuente", "DejaVuSans-Bold.ttf")
S = json.load(open(ENTRADA))
NIV = S["niveles"]; ALTO_N = float(S.get("alto_nivel", 4.6))
VIDRIOS = {"vidrio_lab", "vidrio_ext"}

# ------------------------------------------------------------------ ZONAS: cada ambiente; los grandes se parten en 2 (o 3) por el lado largo
def zonas():
    Z = []
    for k, a in enumerate(S["ambientes"]):
        x0, z0, x1, z1 = a["rect"]; area = (x1 - x0) * (z1 - z0)
        n = 3 if area > 150 else (2 if area > 70 else 1)
        base = "z%02d" % k
        for i in range(n):
            if x1 - x0 >= z1 - z0: r = [x0 + (x1 - x0) * i / n, z0, x0 + (x1 - x0) * (i + 1) / n, z1]
            else: r = [x0, z0 + (z1 - z0) * i / n, x1, z0 + (z1 - z0) * (i + 1) / n]
            Z.append({"id": base + ("" if n == 1 else "_%d" % (i + 1)), "rect": r, "y": float(a["y"]), "n": a["n"], "nivel": a["nivel"]})
    return Z
ZONAS = zonas()
if ZONA == "lista":
    for z in ZONAS: print("ZONA", z["id"])
    sys.exit(0)

os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def gb(x, y, z): return Vector((x, -z, y))                 # Godot → Blender
def to_godot(v): return (round(v.x, 4), round(v.z, 4), round(-v.y, 4))

# ------------------------------------------------------------------ MATERIALES
# nombre → (textura Poly Haven | None, color/tinte, metros por repetición, rugosidad, metal)
T = {
    "pared_lab": ("white_stucco", (0.80, 0.83, 0.84), 2.0, 0.8, 0), "pared_baja": ("plastered_wall_02", (0.34, 0.39, 0.44), 1.6, 0.7, 0),
    "pared_ext": ("concrete_wall_008", (0.55, 0.57, 0.58), 2.4, 0.9, 0), "hormigon": ("concrete_wall_008", (0.46, 0.46, 0.45), 2.6, 0.9, 0),
    "hormigon_pulido": ("garage_floor", (0.62, 0.62, 0.62), 3.0, 0.45, 0), "hormigon_claro": ("concrete_wall_008", (0.75, 0.75, 0.72), 2.4, 0.9, 0),
    "losa": ("concrete_wall_008", (0.35, 0.35, 0.36), 3.0, 0.9, 0), "cielorraso": ("white_stucco", (0.6, 0.61, 0.62), 1.2, 0.9, 0),
    "terrazo_claro": ("terrazzo_tiles", (0.85, 0.85, 0.83), 1.6, 0.35, 0), "vinilico_gris": ("interior_tiles", (0.58, 0.6, 0.62), 1.2, 0.4, 0),
    "vinilico_verde": ("interior_tiles", (0.42, 0.58, 0.52), 1.2, 0.4, 0), "vinilico_azul": ("interior_tiles", (0.4, 0.5, 0.62), 1.2, 0.4, 0),
    "piso_tecnico": ("interior_tiles", (0.38, 0.4, 0.45), 1.2, 0.5, 0.2), "ceramica_blanca": ("interior_tiles", (0.9, 0.9, 0.88), 0.9, 0.25, 0),
    "alfombra_gris": ("wool_boucle", (0.33, 0.34, 0.37), 1.0, 1.0, 0), "chapa_antideslizante": ("rusty_metal_02", (0.42, 0.44, 0.46), 1.0, 0.6, 0.5),
    "tierra_mina": ("dirt_floor", (0.7, 0.6, 0.48), 2.4, 1.0, 0), "roca_tunel": ("rock_wall_08", (0.7, 0.62, 0.52), 3.0, 1.0, 0),
    "madera_mina": ("weathered_brown_planks", (0.85, 0.7, 0.52), 1.4, 0.9, 0), "durmiente": ("rough_wood", (0.5, 0.4, 0.3), 1.0, 1.0, 0),
    "madera_palet": ("rough_wood", (0.85, 0.7, 0.5), 0.9, 1.0, 0), "oxido": ("rusty_metal_02", (1.0, 0.9, 0.8), 1.0, 0.9, 0.4),
    "escalon": ("garage_floor", (0.58, 0.58, 0.58), 2.0, 0.6, 0), "marco_acero": ("rusty_metal_02", (0.4, 0.43, 0.46), 1.0, 0.45, 0.6),
    "puerta_blindada": ("rusty_metal_02", (0.38, 0.42, 0.44), 1.5, 0.5, 0.6), "caja_verde": ("rough_wood", (0.34, 0.42, 0.26), 0.9, 0.9, 0),
    "caja_carton": ("rough_linen", (0.62, 0.48, 0.3), 0.6, 1.0, 0), "tela_oscura": ("rough_linen", (0.2, 0.24, 0.3), 0.5, 1.0, 0),
    "bata_blanca": ("rough_linen", (0.9, 0.9, 0.88), 0.5, 1.0, 0), "sabana_verde": ("rough_linen", (0.4, 0.6, 0.5), 0.5, 1.0, 0),
    "laminado_gris": ("laminate_floor_02", (0.6, 0.6, 0.6), 1.0, 0.5, 0), "mineral": ("aerial_rocks_02", (0.5, 0.46, 0.42), 1.0, 1.0, 0),
}
COL = {   # colores planos (los mismos de la vista previa)
    "zocalo": (0.35, 0.37, 0.4), "franja_peligro": (0.85, 0.66, 0.1), "acero_lab": (0.62, 0.64, 0.66), "acero_brillo": (0.76, 0.78, 0.8),
    "resina_negra": (0.06, 0.06, 0.07), "equipo_blanco": (0.86, 0.87, 0.86), "equipo_gris": (0.52, 0.54, 0.57), "metal_negro": (0.12, 0.12, 0.13),
    "metal_pintado": (0.34, 0.4, 0.44), "locker": (0.38, 0.44, 0.48), "rack": (0.13, 0.14, 0.16), "caja_blanca": (0.85, 0.85, 0.82),
    "biocaja": (0.85, 0.65, 0.1), "amarillo_bio": (0.92, 0.72, 0.08), "verde_maquina": (0.22, 0.38, 0.3), "panel_amarillo": (0.9, 0.75, 0.2),
    "rejilla": (0.22, 0.23, 0.24), "gris_electrico": (0.58, 0.6, 0.58), "acento": (0.25, 0.3, 0.35), "rojo_extintor": (0.72, 0.06, 0.05),
    "maceta_blanca": (0.85, 0.85, 0.83), "hoja": (0.15, 0.36, 0.15), "pizarra": (0.9, 0.9, 0.88), "esquema": (0.3, 0.4, 0.7), "baranda": (0.8, 0.62, 0.08),
    "nariz_amarilla": (0.9, 0.7, 0.1), "acero_estructura": (0.28, 0.31, 0.34), "riel": (0.5, 0.5, 0.53), "caño_azul": (0.15, 0.3, 0.6),
    "caño_gris": (0.48, 0.5, 0.52), "caño_rojo": (0.62, 0.08, 0.06), "bandeja": (0.42, 0.44, 0.47), "panel_apagado": (0.55, 0.56, 0.58),
    "traje_amarillo": (0.9, 0.72, 0.12), "visor_traje": (0.15, 0.22, 0.25), "especimen": (0.05, 0.08, 0.06), "vidrio_ambar": (0.55, 0.3, 0.08),
    "vidrio_azul": (0.18, 0.3, 0.62), "vidrio_verde": (0.18, 0.5, 0.26), "vidrio_claro": (0.62, 0.72, 0.76), "reactivo_rojo": (0.65, 0.08, 0.08),
    "azul_seguridad": (0.12, 0.28, 0.72), "parante": (0.55, 0.57, 0.6), "farol_off": (0.25, 0.22, 0.18), "linea_A": (0.1, 0.55, 0.72),
    "linea_B": (0.85, 0.45, 0.12), "ducto": (0.55, 0.57, 0.59), "verde_seguridad": (0.08, 0.55, 0.26), "gas_verde": (0.12, 0.4, 0.22),
    "gas_gris": (0.48, 0.5, 0.52), "gas_azul": (0.12, 0.26, 0.56), "lector": (0.08, 0.08, 0.08), "patio_noche": (0.05, 0.05, 0.06),
}
EMI = {   # brillan: (color, fuerza)
    "panel_luz": ((0.95, 0.97, 1.0), 12.0), "pantalla_on": ((0.3, 0.55, 0.85), 3.0), "led_verde": ((0.2, 1.0, 0.35), 6.0),
    "led_azul": ((0.25, 0.5, 1.0), 6.0), "led_rojo": ((1.0, 0.15, 0.1), 6.0), "led_blanco": ((1, 1, 1), 6.0),
    "liquido_verde": ((0.3, 1.0, 0.45), 4.0), "liquido_azul": ((0.25, 0.55, 1.0), 4.0), "liquido_ambar": ((1.0, 0.62, 0.2), 4.0),
    "luz_uv": ((0.6, 0.35, 1.0), 5.0), "panel_azul": ((0.3, 0.5, 0.9), 3.0), "farol_on": ((1.0, 0.7, 0.3), 10.0),
    "acento_A": ((0.2, 0.8, 0.95), 3.0), "acento_B": ((1.0, 0.55, 0.2), 3.0),
}
CARTEL = {"cartel": ((0.88, 0.88, 0.86), (0.08, 0.08, 0.1)), "cartel_amarillo": ((0.95, 0.75, 0.1), (0.06, 0.06, 0.06)),
          "cartel_rojo": ((0.72, 0.07, 0.06), (1, 1, 1)), "cartel_verde": ((0.05, 0.5, 0.25), (1, 1, 1)), "cartel_bio": ((0.95, 0.72, 0.05), (0.55, 0.0, 0.0)),
          "cartel_azul": ((0.1, 0.3, 0.7), (1, 1, 1)), "cartel_acento": ((0.1, 0.12, 0.15), (0.6, 0.9, 1.0)),
          "cartel_nivel": ((0.12, 0.13, 0.15), (1.0, 0.85, 0.2)), "cartel_placa": ((0.16, 0.18, 0.2), (0.92, 0.94, 0.96)),
          "cartel_verde_pared": ((0.05, 0.5, 0.25), (1, 1, 1))}
EMI_CARTEL = {"cartel_verde": 1.2, "cartel_verde_pared": 1.0, "cartel_nivel": 0.15}   # salidas y niveles: fotoluminiscentes

def lin(c): return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)
LINEAS = float(os.environ.get("LINEAS", "0.55"))     # cuánto oscurecen las líneas de las aristas (0 = sin líneas)
_imgs, _mats = {}, {}

def _img(tex, kind, color):
    p = os.path.join(TEX, tex, kind + ".jpg")
    if not os.path.exists(p): return None
    if p not in _imgs:
        im = bpy.data.images.load(p); im.colorspace_settings.name = "sRGB" if color else "Non-Color"; _imgs[p] = im
    return _imgs[p]

def _lineas(nt, col):
    """Oscurece las aristas: compara la normal redondeada (Bevel) con la verdadera."""
    if LINEAS <= 0: return col
    bv = nt.nodes.new("ShaderNodeBevel"); bv.samples = 6; bv.inputs["Radius"].default_value = float(os.environ.get("RADIO_LINEA", "0.018"))
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    dp = nt.nodes.new("ShaderNodeVectorMath"); dp.operation = "DOT_PRODUCT"
    nt.links.new(bv.outputs["Normal"], dp.inputs[0]); nt.links.new(geo.outputs["Normal"], dp.inputs[1])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.80; mr.inputs["From Max"].default_value = 0.97
    mr.inputs["To Min"].default_value = 1.0 - LINEAS; mr.inputs["To Max"].default_value = 1.0
    nt.links.new(dp.outputs["Value"], mr.inputs["Value"])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
    nt.links.new(col, mx.inputs[6])
    cv = nt.nodes.new("ShaderNodeCombineColor")
    for k in range(3): nt.links.new(mr.outputs[0], cv.inputs[k])
    nt.links.new(cv.outputs[0], mx.inputs[7])
    return mx.outputs[2]

def _mugre(nt, col, k=0.35):
    """Manchas suaves y desparejas en coordenadas del mundo (uso, humedad): rompe la repetición."""
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.7; nz.inputs["Detail"].default_value = 7.0; nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.45; cr.color_ramp.elements[1].position = 0.75
    cr.color_ramp.elements[1].color = (0.55, 0.52, 0.48, 1); nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
    gm = nt.nodes.new("ShaderNodeMix"); gm.data_type = "RGBA"; gm.blend_type = "MULTIPLY"; gm.inputs[0].default_value = k
    nt.links.new(col, gm.inputs[6]); nt.links.new(cr.outputs["Color"], gm.inputs[7]); return gm.outputs[2]

def mat(name):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    if name in VIDRIOS:
        bs.inputs["Base Color"].default_value = (0.85, 0.95, 1.0, 1); bs.inputs["Roughness"].default_value = 0.05
        bs.inputs["Transmission Weight"].default_value = 1.0; bs.inputs["IOR"].default_value = 1.05
        _mats[name] = m; return m
    if name.startswith("texto_"):
        c = CARTEL.get(name[6:], CARTEL["cartel"])[1]
        bs.inputs["Base Color"].default_value = (*lin(c), 1); bs.inputs["Roughness"].default_value = 0.6
        bs.inputs["Emission Color"].default_value = (*lin(c), 1); bs.inputs["Emission Strength"].default_value = EMI_CARTEL.get(name[6:], 0.0) * 1.5
        _mats[name] = m; return m
    if name in CARTEL:
        c = CARTEL[name][0]
        bs.inputs["Base Color"].default_value = (*lin(c), 1); bs.inputs["Roughness"].default_value = 0.5
        bs.inputs["Emission Color"].default_value = (*lin(c), 1); bs.inputs["Emission Strength"].default_value = EMI_CARTEL.get(name, 0.0)
        _mats[name] = m; return m
    if name in EMI:
        c, f = EMI[name]
        bs.inputs["Base Color"].default_value = (*lin(c), 1); bs.inputs["Emission Color"].default_value = (*lin(c), 1)
        bs.inputs["Emission Strength"].default_value = f * float(os.environ.get("EMISION", "1.0"))
        _mats[name] = m; return m
    if name in T:
        tex, tint, scale, rough, metal = T[name]
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); mp.inputs["Scale"].default_value = (1 / scale,) * 3
        def tx(kind, color):
            im = _img(tex, kind, color)
            if im is None: return None
            n = nt.nodes.new("ShaderNodeTexImage"); n.image = im; n.projection = "BOX"; n.projection_blend = 0.25
            nt.links.new(mp.outputs[0], n.inputs["Vector"]); return n
        td, ta, tn = tx("diff", True), tx("arm", False), tx("nor", False)
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
        mx.inputs[7].default_value = (*lin(tint), 1)
        if td: nt.links.new(td.outputs["Color"], mx.inputs[6])
        else: mx.inputs[6].default_value = (1, 1, 1, 1)
        col = mx.outputs[2]
        if ta:
            sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(ta.outputs["Color"], sp.inputs[0])
            ao = nt.nodes.new("ShaderNodeMix"); ao.data_type = "RGBA"; ao.blend_type = "MULTIPLY"; ao.inputs[0].default_value = 0.5
            nt.links.new(col, ao.inputs[6]); nt.links.new(sp.outputs["Red"], ao.inputs[7]); col = ao.outputs[2]
        if tn:
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.7
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
        col = _mugre(nt, col, 0.3)
        bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = metal
    else:
        c = COL.get(name, (0.5, 0.5, 0.5))
        rgb = nt.nodes.new("ShaderNodeRGB"); rgb.outputs[0].default_value = (*lin(c), 1); col = rgb.outputs[0]
        col = _mugre(nt, col, 0.18)
        metalico = name.startswith(("acero", "riel", "caño", "marco", "bandeja", "parante", "ducto")) or name in ("metal_negro", "rack", "gas_gris")
        bs.inputs["Metallic"].default_value = 0.55 if metalico else 0.0
        bs.inputs["Roughness"].default_value = 0.35 if metalico else 0.55
        if name.startswith("vidrio_") or name in ("especimen", "visor_traje"):
            bs.inputs["Roughness"].default_value = 0.08; bs.inputs["Coat Weight"].default_value = 0.6
    col = _lineas(nt, col)
    nt.links.new(col, bs.inputs["Base Color"])
    _mats[name] = m; return m

# ------------------------------------------------------------------ GEOMETRÍA: todo en UNA malla (rápido de armar), con material por cara
MATS = []; MIDX = {}
def midx(name):
    if name not in MIDX: MIDX[name] = len(MATS); MATS.append(name)
    return MIDX[name]
bm = bmesh.new()
CASCO = bm.faces.layers.int.new("casco")

def caja(cx, cz, y0, w, h, d, rot, m, casco=0, seg=None, forma="box"):
    w = max(w, 0.004); h = max(h, 0.003); d = max(d, 0.004)
    M_ = Matrix.Translation(gb(cx, y0 + h / 2, cz)) @ Matrix.Rotation(-math.radians(rot), 4, "Z")
    if forma == "box":
        r = bmesh.ops.create_cube(bm, size=1.0, matrix=M_ @ Matrix.Diagonal((w, d, h, 1)))
    elif forma == "cyl":
        r = bmesh.ops.create_cone(bm, cap_ends=True, segments=seg or 16, radius1=0.5, radius2=0.5, depth=1.0, matrix=M_ @ Matrix.Diagonal((w, d, h, 1)))
    else:
        r = bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=8, radius=0.5, matrix=M_ @ Matrix.Diagonal((w, d, h, 1)))
    vs = set(r["verts"]); i = midx(m)
    for f in {f for v in vs for f in v.link_faces}:
        f.material_index = i; f[CASCO] = casco
        f.smooth = forma != "box"

CASCO_TAGS = {"pared", "losa", "techo_losa", "cielorraso", "zocalo", "linea", "franja", "piso", "techo", "dintel"}
carteles = []
for p in S["partes"]:
    if p.get("invis"): continue
    s = p["s"]; (x, z), (w, h, d) = p["c"], p["t"]
    if s == "cartel":
        carteles.append(p); caja(x, z, p["y0"], w, h, max(d, 0.02), p.get("rot", 0), p["m"]); continue
    caja(x, z, p["y0"], w, h, d, p.get("rot", 0), p["m"], 1 if p.get("tag") in CASCO_TAGS else 0, forma=s if s in ("cyl", "sph") else "box")
for f in S["pisos"]:
    if f.get("nivel") == "exterior": continue
    caja(f["x"] + f["w"] / 2, f["z"] + f["d"] / 2, f["y"] - 0.006, f["w"], 0.01, f["d"], 0, f["m"], 1)
# entorno de noche fuera de las ventanas (no se hornea): suelo oscuro
caja(37.0, 15.0, -0.6, 200, 0.05, 200, 0, "patio_noche", 0)

# cortar el casco en los límites de las zonas (las losas, cielorrasos y pisos corridos)
xs = sorted({round(v, 3) for z in ZONAS for v in (z["rect"][0], z["rect"][2])})
zs = sorted({round(v, 3) for z in ZONAS for v in (z["rect"][1], z["rect"][3])})
for x in xs:
    cf = [f for f in bm.faces if f[CASCO]]; g = list({e for f in cf for e in f.edges}) + list({v for f in cf for v in f.verts}) + cf
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=(x, 0, 0), plane_no=(1, 0, 0))
for z in zs:
    cf = [f for f in bm.faces if f[CASCO]]; g = list({e for f in cf for e in f.edges}) + list({v for f in cf for v in f.verts}) + cf
    bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, -z, 0), plane_no=(0, 1, 0))

me = bpy.data.meshes.new("lab"); bm.to_mesh(me); bm.free()
LAB = bpy.data.objects.new("lab", me); sc.collection.objects.link(LAB)
for n in MATS: me.materials.append(mat(n))

# ------------------------------------------------------------------ CARTELES: texto real (DejaVu Sans Bold) delante de la placa
try: FONT = bpy.data.fonts.load(FUENTE)
except Exception: FONT = None
textos = []
def texto(cad, size, pos, rot, m, ancho):
    cu = bpy.data.curves.new("t", "FONT"); cu.body = cad; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.size = size; cu.resolution_u = 2
    if FONT: cu.font = FONT
    o = bpy.data.objects.new("t", cu); sc.collection.objects.link(o)
    bpy.context.view_layer.update()
    wx = o.dimensions.x
    if wx > ancho > 0: cu.size = size * ancho / wx
    o.location = pos; o.rotation_euler = (math.radians(90), 0, -math.radians(rot))
    o.data.materials.append(mat("texto_" + m)); textos.append(o)
for p in carteles:
    (x, z), (w, h, d) = p["c"], p["t"]; rot = p.get("rot", 0); sub = p.get("sub", "") or ""
    fr = Matrix.Rotation(-math.radians(rot), 3, "Z") @ Vector((0, -(max(d, 0.02) / 2 + 0.003), 0))
    yc = p["y0"] + h / 2
    texto(p["texto"], h * (0.42 if sub else 0.6), gb(x, yc + (h * 0.13 if sub else 0), z) + fr, rot, p["m"], w * 0.92)
    if sub: texto(sub, h * 0.22, gb(x, yc - h * 0.28, z) + fr, rot, p["m"], w * 0.92)
if textos:
    bpy.ops.object.select_all(action="DESELECT")
    for o in textos: o.select_set(True)
    bpy.context.view_layer.objects.active = textos[0]; bpy.ops.object.convert(target="MESH")
    LAB.select_set(True); bpy.context.view_layer.objects.active = LAB; bpy.ops.object.join()
LAB = bpy.context.view_layer.objects.active if textos else LAB
me = LAB.data
print("caras", len(me.polygons), "materiales", len(me.materials))

# ------------------------------------------------------------------ LUCES (las del JSON; oscuridad inmersiva)
K = {"panel": float(os.environ.get("K_PANEL", "0.55")), "emergencia": 0.8, "ambar": 0.9, "cultivo": 0.5, "led": 0.5, "monitor": 0.4,
     "uv": 0.5, "acento": 0.5, "deco": 0.5, "exterior": 0.25}
for i, l in enumerate(S["luces"]):
    if not l.get("on", True): continue
    (x, z), y = l["c"], l["y"]; e = float(l["e"]) * K.get(l["tipo"], 0.5) * float(os.environ.get("LUZ", "8.0"))
    if l["tipo"] == "panel":
        ld = bpy.data.lights.new(f"l{i}", "AREA"); ld.shape = "RECTANGLE"; ld.size = 1.2; ld.size_y = 0.3
    else:
        ld = bpy.data.lights.new(f"l{i}", "POINT"); ld.shadow_soft_size = 0.12
    ld.energy = e; ld.color = tuple(l["color"])
    try: ld.use_custom_distance = True; ld.cutoff_distance = float(l.get("rango", 8.0)) * 2.2
    except Exception: pass
    lo = bpy.data.objects.new(ld.name, ld); sc.collection.objects.link(lo); lo.location = gb(x, y, z)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.004, 0.006, 0.012, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 1.0

sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS
cy.use_adaptive_sampling = False; cy.use_denoising = False; cy.max_bounces = 6; cy.diffuse_bounces = 4; cy.glossy_bounces = 2
cy.transmission_bounces = 4; cy.sample_clamp_indirect = 6; cy.seed = 1234
try: cy.use_light_tree = True
except Exception: pass
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
for lk in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try: sc.view_settings.look = lk; break
    except Exception: pass
sc.view_settings.exposure = float(os.environ.get("EXPOSICION", "0.8"))
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"

if ZONA == "foto":
    cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
    pc = [float(v) for v in os.environ.get("FOTO_CAM", "21.6,1.6,29.2,14,1.2,20").split(",")]
    co.location = gb(*pc[:3]); co.rotation_euler = (gb(*pc[3:6]) - co.location).to_track_quat("-Z", "Y").to_euler()
    cam.lens = float(os.environ.get("LENTE", "16")); sc.render.resolution_x = int(os.environ.get("ANCHO", "800")); sc.render.resolution_y = int(os.environ.get("ANCHO", "800")) * 9 // 16
    cy.use_denoising = True; sc.render.filepath = os.path.join(OUT, os.environ.get("FOTO_NOMBRE", "foto") + ".png")
    bpy.ops.render.render(write_still=True); print("LISTO foto"); sys.exit(0)

# ------------------------------------------------------------------ ZONA de cada cara
def zona_de(c, n):
    p = c + n * 0.05; gx, gy, gz = p.x, p.z, -p.y
    for z in ZONAS:
        x0, z0, x1, z1 = z["rect"]
        if x0 <= gx < x1 and z0 <= gz < z1 and z["y"] - 0.3 <= gy < z["y"] + ALTO_N - 0.3: return z["id"]
    return None

def hornear(zid):
    jo = LAB.copy(); jo.data = LAB.data.copy(); sc.collection.objects.link(jo)
    vid = {i for i, n in enumerate(MATS) if n in VIDRIOS}
    for ob, mio in ((jo, True), (LAB, False)):
        b = bmesh.new(); b.from_mesh(ob.data); b.normal_update()
        kill = [f for f in b.faces if (zona_de(f.calc_center_median(), f.normal) == zid and f.material_index not in vid) != mio]
        bmesh.ops.delete(b, geom=kill, context="FACES"); b.to_mesh(ob.data); b.free()
    me = jo.data
    if len(me.polygons) == 0: print("aviso: zona vacía", zid); return
    uv = me.uv_layers.new(name="atlas"); me.uv_layers.active = uv
    bpy.ops.object.select_all(action="DESELECT"); jo.select_set(True); bpy.context.view_layer.objects.active = jo
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.002, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    # carteles y textos con 3× de resolución (que se lean): se agrandan sus islas y se vuelve a empaquetar
    ct = {i for i, n in enumerate(MATS + [m.name for m in me.materials][len(MATS):]) if n in CARTEL or n.startswith("texto_")}
    ct |= {i for i, m in enumerate(me.materials) if m and (m.name in CARTEL or m.name.startswith("texto_"))}
    uva = me.uv_layers["atlas"].data
    b = bmesh.new(); b.from_mesh(me); lay = b.loops.layers.uv["atlas"]
    for f in b.faces: f.select = f.material_index in ct
    b.to_mesh(me); b.free()
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.uv.select_all(action="DESELECT")
    bpy.ops.mesh.select_all(action="DESELECT"); bpy.ops.object.mode_set(mode="OBJECT")
    for p in me.polygons:
        if p.material_index in ct:
            c = sum((uva[li].uv for li in p.loop_indices), Vector((0, 0))) / len(p.loop_indices)
            for li in p.loop_indices: uva[li].uv = c + (uva[li].uv - c) * 3.0
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
    try: bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=0.002)
    except TypeError: bpy.ops.uv.pack_islands(rotate=True, margin=0.002)
    bpy.ops.object.mode_set(mode="OBJECT")
    uva = me.uv_layers["atlas"].data; Ar = Auv = 0.0
    for p in me.polygons:
        if p.material_index in ct: continue
        Ar += p.area; pts = [uva[li].uv for li in p.loop_indices]; s = 0.0
        for k in range(len(pts)): q0, q1 = pts[k], pts[(k + 1) % len(pts)]; s += q0.x * q1.y - q1.x * q0.y
        Auv += abs(s) * 0.5
    dens = math.sqrt(Auv / max(Ar, 1e-6)); n = int(math.ceil(PPM / max(dens, 1e-6) / 64.0) * 64); n = max(256, min(MAXN, n))
    print(zid, "área m2", round(Ar, 1), "caras", len(me.polygons), "atlas", n, "px/m logrado", round(n * dens, 1))
    im = bpy.data.images.new("atlas_" + zid, n, n, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"
    nodos = []
    for s in jo.material_slots:
        t = s.material.node_tree; nd = t.nodes.new("ShaderNodeTexImage"); nd.image = im; t.nodes.active = nd; nodos.append((t, nd))
    bk = sc.render.bake; bk.use_pass_direct = bk.use_pass_indirect = bk.use_pass_color = True; bk.use_pass_emit = True
    bk.margin = 6; bk.margin_type = "EXTEND"; bk.use_clear = True; bk.use_selected_to_active = False; bk.target = "IMAGE_TEXTURES"
    bpy.ops.object.select_all(action="DESELECT"); jo.select_set(True); bpy.context.view_layer.objects.active = jo
    bpy.ops.object.bake(type="COMBINED")
    # guías del limpiador (albedo + normal), como el Edificio 01
    import numpy as np
    m0 = cy.samples; cy.samples = 1
    al = bpy.data.images.new("alb_" + zid, n, n, alpha=False, float_buffer=True); al.colorspace_settings.name = "Linear Rec.709"
    no = bpy.data.images.new("nor_" + zid, n, n, alpha=False, float_buffer=True); no.colorspace_settings.name = "Non-Color"
    for t, nd in nodos: nd.image = al
    bk.use_pass_direct = False; bk.use_pass_indirect = False; bk.use_pass_color = True
    bpy.ops.object.bake(type="DIFFUSE")
    for t, nd in nodos: nd.image = no
    bk.normal_space = "OBJECT"; bk.normal_r = "POS_X"; bk.normal_g = "POS_Y"; bk.normal_b = "POS_Z"
    bpy.ops.object.bake(type="NORMAL")
    q = np.empty(n * n * 4, dtype=np.float32); no.pixels.foreach_get(q); q = q.reshape(-1, 4); q[:, :3] = q[:, :3] * 2.0 - 1.0; no.pixels.foreach_set(q.ravel())
    cy.samples = m0
    for t, nd in nodos: t.nodes.remove(nd)
    ruta = os.path.join(OUT, f"lab_{zid}.png"); guardar(im, ruta, (al, no))
    data = {"v": [], "uv": [], "n": 0}
    me.calc_loop_triangles()
    for tri in me.loop_triangles:
        for li in tri.loops:
            co = jo.matrix_world @ me.vertices[me.loops[li].vertex_index].co
            data["v"].extend(to_godot(co)); u = uva[li].uv; data["uv"].extend((round(u.x, 5), round(1.0 - u.y, 5)))
        data["n"] += 1
    z = next(z for z in ZONAS if z["id"] == zid)
    json.dump({"zona": zid, "ambiente": z["n"], "nivel": z["nivel"], "rect": z["rect"], "y": z["y"], "atlas": n, "px_m": round(n * dens, 1),
               "area_m2": round(Ar, 1), "muestras": MUESTRAS, "malla": data}, open(os.path.join(OUT, f"lab_{zid}.json"), "w"), separators=(",", ":"))
    print("LISTO", zid, ruta, data["n"], "triángulos")

def guardar(im, ruta, guias):
    try:
        n = im.size[0]
        ds = bpy.data.scenes.new("den"); ds.render.engine = "CYCLES"; ds.render.resolution_x = ds.render.resolution_y = n; ds.render.resolution_percentage = 100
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
        ga = t.nodes.new("CompositorNodeImage"); ga.image = guias[0]; gn = t.nodes.new("CompositorNodeImage"); gn.image = guias[1]
        t.links.new(ga.outputs["Image"], dn.inputs["Albedo"]); t.links.new(gn.outputs["Image"], dn.inputs["Normal"])
        ds.cycles.samples = 1
        bpy.ops.render.render(write_still=True, scene="den"); bpy.data.scenes.remove(ds)
    except Exception as e:
        print("aviso: sin denoise del compositor:", e); im.save_render(ruta, scene=sc)

hornear(ZONA)
