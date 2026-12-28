"""BLACK VEIL · ARTE DE PRESENTACIÓN del menú (pedido del dueño, 24/12/2026: «mostrá una imagen renderizada bien bonita, una representación
del modo de juego, que venda el juego»). Arma una escena de cine con el MAPA DEL JUEGO y el OPERADOR con su fusil en la pose de una partida
de verdad (Operación Nexus: tools/arte/exportar_arte.gd → escena.json + geo.bin + tex/), y le pone texturas reales (Poly Haven, CC0), cielo HDRI,
árboles de verdad, agua, niebla y luz.
Uso:  blender -b -P arte.py -- <carpeta_entrada> <toma> <semilla> <salida.exr> <carpeta_texturas> [previa]
Cada trabajo rinde la imagen ENTERA con otra semilla (MUESTRAS); revelar.py promedia los EXR, saca el ruido y hace el revelado.
Con «previa» sale directo un PNG chico para encuadrar. Las tomas (cámara, cielo, luces) están en arte.json."""
import bpy, bmesh, sys, os, math, json, random
import numpy as np
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
ENT, TOMA, SEM, SAL, TEX = A[0], A[1], int(A[2]), A[3], A[4]
PREVIA = len(A) > 5 and A[5] == "previa"
AQUI = os.path.dirname(os.path.abspath(__file__))
T = json.load(open(os.environ.get("ARTE_JSON", os.path.join(AQUI, "arte.json"))))[TOMA]
TI = json.load(open(os.path.join(TEX, "texturas.json")))
MUESTRAS = int(os.environ.get("MUESTRAS", "64"))
RES = [int(x) for x in os.environ.get("RES", ",".join(map(str, T.get("res", [1920, 864])))).split(",")]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
COL = sc.collection

def gb(p): return Vector((p[0], -p[2], p[1]))               # Godot → Blender
def lin1(x): return ((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92
def lin(c): return tuple(lin1(float(x)) for x in c[:3])
G2B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
B2G = G2B.inverted()

# ================================================================== nodos
class NT:
    """Atajo para armar materiales."""
    def __init__(s, nombre):
        s.m = bpy.data.materials.new(nombre); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.n("OutputMaterial"); s.b = s.n("BsdfPrincipled"); s.l(s.b.outputs[0], s.out.inputs[0])
    def n(s, tipo, **kw):
        x = s.t.nodes.new("ShaderNode" + tipo)
        for k, v in kw.items(): setattr(x, k, v)
        return x
    def l(s, a, b): s.t.links.new(a, b)
    def mat(s, op, a, b, clamp=False):
        x = s.n("Math", operation=op); x.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: s.l(v, x.inputs[i])
        return x.outputs[0]
    def mezcla(s, f, a, b, modo="MIX"):
        x = s.n("Mix", data_type="RGBA", blend_type=modo)
        for i, v in ((0, f), (6, a), (7, b)):
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            elif isinstance(v, tuple): x.inputs[i].default_value = v + (1.0,) if len(v) == 3 else v
            else: s.l(v, x.inputs[i])
        return x.outputs[2]
    def ruido(s, pos, escala, det=6.0, rug=0.55):
        x = s.n("TexNoise"); x.inputs["Scale"].default_value = escala; x.inputs["Detail"].default_value = det; x.inputs["Roughness"].default_value = rug
        s.l(pos, x.inputs["Vector"]); return x.outputs["Fac"]
    def rampa(s, f, a, b, ca=0.0, cb=1.0):
        x = s.n("MapRange"); x.clamp = True
        for k, v in (("From Min", a), ("From Max", b), ("To Min", ca), ("To Max", cb)): x.inputs[k].default_value = v
        s.l(f, x.inputs["Value"]); return x.outputs[0]

def imagen(ruta, color=True):
    im = bpy.data.images.load(ruta, check_existing=True); im.colorspace_settings.name = "sRGB" if color else "Non-Color"; return im

def foto(nt, papel, pos, suf):
    t = TI[papel]; ruta = os.path.join(TEX, f"{t['id']}_{suf}.jpg")
    n = nt.n("TexImage"); n.image = imagen(ruta, suf == "diff"); n.projection = "BOX"; n.projection_blend = 0.3
    mp = nt.n("Mapping"); s = 1000.0 / t["mm"][0]; mp.inputs["Scale"].default_value = (s, s, s); nt.l(pos, mp.inputs[0]); nt.l(mp.outputs[0], n.inputs[0])
    return n.outputs["Color"]

BISEL = T.get("bisel", 0.012)
def mat_mapa(nombre, papel, rug=0.8, bump=0.4, metal=0.0, tinte=0.9, desgaste=0.0, propio=0.0, sucio=0.35, oro=False):
    """Foto real (gris) × el color del juego; con cantos biselados, suciedad en manchas grandes y desgaste en las aristas."""
    k = NT(nombre); geo = k.n("NewGeometry"); pos = geo.outputs["Position"]
    if nombre in T.get("escala", {}):                                           # cosas enormes y lejanas: la foto más grande, si no hace trama
        ve = k.n("VectorMath", operation="SCALE"); ve.inputs["Scale"].default_value = 1.0 / T["escala"][nombre]; k.l(pos, ve.inputs[0]); pos = ve.outputs[0]
    vc = k.n("VertexColor", layer_name="col").outputs["Color"]
    d = foto(k, papel, pos, "diff"); h = foto(k, papel, pos, "disp"); rg = foto(k, papel, pos, "rough")
    bw = k.n("RGBToBW"); k.l(d, bw.inputs[0]); med = TI[papel]["gris"]
    g = k.mat("DIVIDE", bw.outputs[0], med)
    gc = k.n("CombineColor"); [k.l(g, gc.inputs[i]) for i in range(3)]
    col = k.mezcla(tinte, vc, gc.outputs[0], "MULTIPLY")
    if propio > 0: col = k.mezcla(propio, col, d)
    osc = T.get("oscuro", {}).get(nombre)
    if osc: col = k.mezcla(1.0, col, tuple(osc), "MULTIPLY")
    man = k.ruido(pos, 0.45, 8.0, 0.65); man2 = k.ruido(pos, 3.1, 6.0, 0.6)
    f = k.rampa(k.mat("MULTIPLY", man, k.mat("ADD", man2, 0.5)), 0.42, 0.66, 0.0, sucio)
    col = k.mezcla(f, col, k.mezcla(1.0, col, (0.38, 0.32, 0.26), "MULTIPLY"))
    if desgaste > 0:                                                            # metal a la vista sólo en los cantos (normal biselada ≠ normal de la cara) y en picaduras chicas
        w = k.rampa(k.ruido(pos, 22.0, 6.0, 0.7), 0.64, 0.70, 0.0, desgaste * 0.6)
        if not PREVIA:
            bw2 = k.n("Bevel", samples=4); bw2.inputs["Radius"].default_value = 0.014; vm = k.n("VectorMath", operation="DOT_PRODUCT"); k.l(bw2.outputs[0], vm.inputs[0]); k.l(geo.outputs["True Normal"], vm.inputs[1])
            w = k.mat("MAXIMUM", w, k.mat("MULTIPLY", k.rampa(vm.outputs["Value"], 0.985, 0.90), k.rampa(k.ruido(pos, 7.0), 0.38, 0.60, 0.15, desgaste)))
        col = k.mezcla(w, col, (0.30, 0.27, 0.24))
    r = k.mat("MULTIPLY", rg, rug / max(TI[papel]["rug"], 0.05), True); me_ = None
    if oro:                                                                     # lingotes: se reconocen por su color (tools/duelo/piezas/piezas.py, ORO); limpios, lustrados, sin óxido ni pintura saltada
        di = k.n("VectorMath", operation="DISTANCE"); k.l(vc, di.inputs[0]); di.inputs[1].default_value = lin((0.93, 0.70, 0.20)); f = k.rampa(di.outputs["Value"], 0.10, 0.05)
        col = k.mezcla(f, col, k.mezcla(k.ruido(pos, 9.0, 4.0), (1.0, 0.56, 0.13), (0.95, 0.68, 0.24))); me_ = k.mat("ADD", metal, k.mat("MULTIPLY", f, 0.45), True); r = k.mat("ADD", k.mat("MULTIPLY", r, k.mat("SUBTRACT", 1.0, f)), k.mat("MULTIPLY", f, 0.26), True)
    k.l(col, k.b.inputs["Base Color"]); k.l(r, k.b.inputs["Roughness"])
    k.b.inputs["Metallic"].default_value = metal
    if me_: k.l(me_, k.b.inputs["Metallic"])
    bu = k.n("Bump"); bu.inputs["Strength"].default_value = bump; bu.inputs["Distance"].default_value = 0.02; k.l(h, bu.inputs["Height"])
    if BISEL > 0 and not PREVIA:
        be = k.n("Bevel", samples=3); be.inputs["Radius"].default_value = BISEL; k.l(be.outputs[0], bu.inputs["Normal"])
    k.l(bu.outputs[0], k.b.inputs["Normal"])
    return k.m

def mat_plano(nombre, rug=0.6, metal=0.0, emite=0.0, color=None, ior=1.45, coat=0.0):
    k = NT(nombre); vc = k.n("VertexColor", layer_name="col").outputs["Color"]
    k.l(vc, k.b.inputs["Base Color"]); k.b.inputs["Roughness"].default_value = rug; k.b.inputs["Metallic"].default_value = metal
    k.b.inputs["IOR"].default_value = ior; k.b.inputs["Coat Weight"].default_value = coat
    if emite > 0:
        if color: k.b.inputs["Emission Color"].default_value = tuple(color) + (1,)
        else: k.l(vc, k.b.inputs["Emission Color"])
        k.b.inputs["Emission Strength"].default_value = emite
    return k.m

LUZ = T.get("luz_mapa", {"fuerza": 6.0, "color": [1.0, 0.80, 0.52]})
def material_mapa(n):
    """Nombre de la malla del juego → material."""
    b = n
    for p in ("m_", "w_", "p_", "x_", "r_"):
        if b.startswith(p): b = b[len(p):]
    if b.startswith("z_piezas") or "t_tornillos" in b: b = "piezas"
    M = {
        "hormigon": ("hormigon", dict(rug=0.85, bump=0.5, propio=0.35)), "losa": ("losa", dict(rug=0.85, bump=0.45, propio=0.3)), "fachada": ("hormigon", dict(rug=0.85, bump=0.4, propio=0.25)),
        "acero": ("metal", dict(rug=0.5, bump=0.25, metal=0.55, desgaste=0.8)), "metal": ("oxido", dict(rug=0.6, bump=0.35, metal=0.35, desgaste=0.7)), "chasis": ("metal", dict(rug=0.55, bump=0.3, metal=0.5, desgaste=0.8)),
        "piezas": ("pintura", dict(rug=0.5, bump=0.25, metal=0.25, desgaste=0.8, oro=True)), "pintura": ("pintura", dict(rug=0.45, bump=0.25, metal=0.15, desgaste=0.9)), "vagon": ("chapa", dict(rug=0.5, bump=0.5, metal=0.3, desgaste=0.9)),
        "compuerta": ("oxido", dict(rug=0.55, bump=0.4, metal=0.4, desgaste=0.6)), "tanque": ("pintura", dict(rug=0.4, bump=0.2, metal=0.2, desgaste=0.7)), "baranda": ("pintura", dict(rug=0.45, bump=0.2, metal=0.3, desgaste=1.0)),
        "chapa": ("chapa", dict(rug=0.55, bump=0.6, metal=0.35, desgaste=0.8)), "caja": ("pintura", dict(rug=0.5, bump=0.3, metal=0.2, desgaste=0.8)), "techo": ("chapa", dict(rug=0.6, bump=0.5, metal=0.3)),
        "sacos": ("sacos", dict(rug=0.95, bump=0.7, propio=0.45)), "lona": ("lona", dict(rug=0.9, bump=0.4)), "red": ("lona", dict(rug=0.95, bump=0.4)), "madera": ("madera", dict(rug=0.8, bump=0.6, propio=0.35, desgaste=0.3)),
        "hesco": ("lona", dict(rug=0.95, bump=0.5)), "tierra": ("tierra", dict(rug=0.95, bump=0.8, propio=0.6)), "roca": ("roca", dict(rug=0.85, bump=0.9, propio=0.3)), "piedras": ("ripio", dict(rug=0.9, bump=1.0, propio=0.4)),
        "adobe": ("adobe", dict(rug=0.95, bump=0.5, propio=0.3)), "teja": ("madera", dict(rug=0.85, bump=0.4)), "negro": ("pintura", dict(rug=0.6, bump=0.2)), "interior": ("hormigon", dict(rug=0.9, bump=0.2)),
        "terreno": ("terreno", dict(rug=0.95, bump=1.0, propio=0.85, tinte=0.8)), "terreno_lejos": ("terreno", dict(rug=0.95, bump=1.0, propio=0.85, tinte=0.8)),
        "CanonI": ("canon", dict(rug=0.9, bump=1.0, propio=0.35)), "CanonD": ("canon", dict(rug=0.9, bump=1.0, propio=0.35)), "Mesas": ("canon", dict(rug=0.9, bump=1.0, propio=0.9)), "Montanas": ("canon", dict(rug=0.95, bump=0.8, propio=0.6)),
        "Desierto": ("arena", dict(rug=0.95, bump=0.8, propio=0.5)), "ViasLejos": ("metal", dict(rug=0.6, bump=0.3)), "Molino": ("oxido", dict(rug=0.6, bump=0.3, metal=0.3)), "Rueda": ("metal", dict(rug=0.5, bump=0.3, metal=0.4)), "Cola": ("metal", dict(rug=0.5, bump=0.3, metal=0.4)),
        "p_piso": ("losa", dict(rug=0.35, bump=0.25, propio=0.2)), "piso": ("losa", dict(rug=0.35, bump=0.25, propio=0.2)), "obj": ("pintura", dict(rug=0.4, bump=0.2, metal=0.2, desgaste=0.6)), "Caja": ("chapa", dict(rug=0.5, bump=0.5, metal=0.3)), "e_e": ("pintura", dict(rug=0.42, bump=0.2, metal=0.35, desgaste=0.8)),
        "nave_piso": ("losa", dict(rug=0.30, bump=0.12, propio=0.25, sucio=0.25)), "nave_abajo": ("losa", dict(rug=0.9, bump=0.2)), "nave_muro": ("hormigon", dict(rug=0.5, bump=0.35, propio=0.12, sucio=0.3)), "nave_ambar": ("pintura", dict(rug=0.45, bump=0.2, metal=0.1, desgaste=0.8)),
        "nave_chapa": ("metal", dict(rug=0.5, bump=0.15, metal=0.15, sucio=0.3)), "nave_espuma": ("lona", dict(rug=1.0, bump=0.3)), "nave_ducto": ("metal", dict(rug=0.35, bump=0.12, metal=0.7, sucio=0.25)), "e": ("pintura", dict(rug=0.42, bump=0.2, metal=0.35, desgaste=0.8)),
        "PorticosF": ("pintura", dict(rug=0.5, bump=0.2, metal=0.3, desgaste=0.6)), "Porticos": ("pintura", dict(rug=0.5, bump=0.2, metal=0.3, desgaste=0.6)),
        "Plantas": ("lona", dict(rug=0.8, bump=0.3)), "Matas": ("lona", dict(rug=0.9, bump=0.3)), "pano": ("lona", dict(rug=0.9, bump=0.3)), "papel": ("lona", dict(rug=0.8, bump=0.1)),
    }
    if b in ("luz_tubo", "luz_foco"): return mat_plano(n, 0.3, emite=LUZ[b[4:]])
    if b in ("luz", "e_luz", "ventana_luz"): return mat_plano(n, 0.3, emite=LUZ["fuerza"], color=LUZ["color"] if b == "ventana_luz" else None)
    if b == "baliza": return mat_plano(n, 0.3, emite=25.0, color=(1.0, 0.08, 0.04))
    if b in ("vidrio", "ventana", "panel"): return mat_plano(n, 0.04, 0.0, ior=1.5, coat=0.5)
    if b == "plastico": return mat_plano(n, 0.35)
    p, kw = M.get(b, ("pintura", dict(rug=0.6, bump=0.2)))
    if b not in M: print("material sin definir:", n)
    return mat_mapa(n, p, **kw)

# ================================================================== personaje y fusil
def mat_personaje(d, tex):
    k = NT("pj_" + d["tex_color"]); im = k.n("TexImage"); im.image = imagen(os.path.join(tex, d["tex_color"])); im.interpolation = "Cubic"
    guante = "guante" in d["tex_color"]
    hsv = k.n("HueSaturation"); hsv.inputs["Saturation"].default_value = 1.08; hsv.inputs["Value"].default_value = T.get("pj_brillo", 1.0); k.l(im.outputs[0], hsv.inputs["Color"])
    k.l(hsv.outputs[0], k.b.inputs["Base Color"])
    # rugosidad: la tela mate; lo oscuro (correas, goma, cuero) un poco más lustroso; trama fina de tela
    bw = k.n("RGBToBW"); k.l(im.outputs[0], bw.inputs[0])
    k.l(k.rampa(bw.outputs[0], 0.02, 0.25, 0.52 if not guante else 0.42, 0.82), k.b.inputs["Roughness"])
    k.b.inputs["Specular IOR Level"].default_value = 0.35; k.b.inputs["Sheen Weight"].default_value = 0.12; k.b.inputs["Sheen Roughness"].default_value = 0.5
    nm = k.n("NormalMap"); nm.inputs["Strength"].default_value = 1.25
    if d.get("tex_normal"):
        tn = k.n("TexImage"); tn.image = imagen(os.path.join(tex, d["tex_normal"]), False); k.l(tn.outputs[0], nm.inputs["Color"])
    tc = k.n("TexCoord"); ru = k.ruido(tc.outputs["Object"], 260.0, 3.0, 0.7)
    bu = k.n("Bump"); bu.inputs["Strength"].default_value = 0.12; bu.inputs["Distance"].default_value = 0.002; k.l(ru, bu.inputs["Height"]); k.l(nm.outputs[0], bu.inputs["Normal"])
    k.l(bu.outputs[0], k.b.inputs["Normal"])
    return k.m

def mat_fusil(d, tex, nombre):
    """El mismo acabado del juego (fusil_textura.gdshader) en Cycles."""
    k = NT("fu_" + nombre)
    if d.get("clase") != "shader" or not d.get("tex_mask"):
        c = d.get("color", [0.02, 0.02, 0.025, 1]); k.b.inputs["Base Color"].default_value = lin(c) + (1,)
        k.b.inputs["Roughness"].default_value = 0.04; k.b.inputs["Metallic"].default_value = 0.0; k.b.inputs["Coat Weight"].default_value = 1.0
        k.b.inputs["Coat Tint"].default_value = (0.55, 0.75, 1.0, 1); return k.m
    mk = k.n("TexImage"); mk.image = imagen(os.path.join(tex, d["tex_mask"]), False); sp = k.n("SeparateColor"); k.l(mk.outputs[0], sp.inputs[0])
    w = k.mat("MULTIPLY", sp.outputs[0], float(d.get("desgaste", 1.0)), True); ao = sp.outputs[1]; pin = sp.outputs[2]
    tc = k.n("TexCoord").outputs["Object"]
    rn = k.ruido(tc, 9.0, 6.0); base = k.mezcla(1.0, lin(d["color_base"]), k.rampa(rn, 0.3, 0.7, 0.86, 1.14), "MULTIPLY")
    if d.get("tex_patron") and float(d.get("patron_mezcla", 0)) > 0:
        pt = k.n("TexImage"); pt.image = imagen(os.path.join(tex, d["tex_patron"])); pt.projection = "BOX"; pt.projection_blend = 0.2
        mp = k.n("Mapping"); e = float(d["patron_escala"]); mp.inputs["Scale"].default_value = (e, e, e); k.l(tc, mp.inputs[0]); k.l(mp.outputs[0], pt.inputs[0])
        base = k.mezcla(float(d["patron_mezcla"]), base, k.mezcla(1.0, pt.outputs[0], lin(d.get("patron_tinte", [1, 1, 1])), "MULTIPLY"))
    suc = k.mat("MULTIPLY", k.mat("MULTIPLY", k.mat("SUBTRACT", 0.62, ao), 1.8, True), float(d.get("polvo", 0.5)))
    c = k.mezcla(w, base, lin(d["color_desgaste"])); c = k.mezcla(k.mat("MULTIPLY", suc, 0.55), c, lin(d["color_polvo"])); c = k.mezcla(pin, c, lin(d["color_pintura"]))
    k.l(k.mezcla(k.mat("MULTIPLY", float(d.get("oclusion", 0.8)) * 0.6, k.mat("SUBTRACT", 1.0, ao)), c, (0, 0, 0)), k.b.inputs["Base Color"])
    ry = k.ruido(tc, 60.0, 5.0, 0.7)
    def mz(a, b, f): return k.mat("ADD", k.mat("MULTIPLY", f, b - a), a)
    k.l(k.mat("ADD", k.mat("ADD", mz(float(d["rug_base"]), float(d["rug_desgaste"]), w), k.mat("MULTIPLY", suc, 0.25)), k.mat("MULTIPLY", k.mat("SUBTRACT", ry, 0.5), 0.22), True), k.b.inputs["Roughness"])
    k.l(k.mat("MULTIPLY", mz(float(d["met_base"]), float(d["met_desgaste"]), w), k.mat("SUBTRACT", 1.0, pin)), k.b.inputs["Metallic"])
    k.b.inputs["Coat Weight"].default_value = float(d.get("brillo_capa", 0.0)); k.b.inputs["Coat Roughness"].default_value = 0.2
    nm = k.n("NormalMap"); nm.inputs["Strength"].default_value = float(d.get("relieve", 1.0)); tn = k.n("TexImage"); tn.image = imagen(os.path.join(tex, d["tex_normal"]), False); k.l(tn.outputs[0], nm.inputs["Color"])
    k.l(nm.outputs[0], k.b.inputs["Normal"])
    return k.m

def mat_camo(d, tex):
    """Tiras del ghillie: la lámina pone luz y sombra; el tinte (por vértice), el color."""
    k = NT("camo"); im = k.n("TexImage"); im.image = imagen(os.path.join(tex, d["tiras"])); vc = k.n("VertexColor", layer_name="col").outputs["Color"]
    bw = k.n("RGBToBW"); k.l(im.outputs[0], bw.inputs[0]); g = k.mat("ADD", k.mat("MULTIPLY", bw.outputs[0], 2.6), 0.25); gc = k.n("CombineColor"); [k.l(g, gc.inputs[i]) for i in range(3)]
    k.l(k.mezcla(1.0, vc, gc.outputs[0], "MULTIPLY"), k.b.inputs["Base Color"]); k.l(k.mat("GREATER_THAN", im.outputs["Alpha"], 0.42), k.b.inputs["Alpha"])
    k.b.inputs["Roughness"].default_value = 0.95; k.b.inputs["Specular IOR Level"].default_value = 0.15; k.b.inputs["Sheen Weight"].default_value = 0.2; return k.m

def luz_pasa(k, tinte):
    """Sin cáusticas el vidrio deja a oscuras lo de adentro: para los rayos de sombra y los difusos es transparente (teñido)."""
    lp = k.n("LightPath"); tr = k.n("BsdfTransparent"); tr.inputs[0].default_value = tuple(tinte) + (1,); mx = k.n("MixShader"); k.l(k.mat("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]), mx.inputs[0]); k.l(k.b.outputs[0], mx.inputs[1]); k.l(tr.outputs[0], mx.inputs[2]); k.l(mx.outputs[0], k.out.inputs["Surface"])

def mat_gel(n):
    """Maniquí de la Copa. «gel»: gelatina balística de verdad (vidrio blando ámbar con absorción); «restos»: retazos que saltan; «canal»: la herida que queda."""
    k = NT("gel_" + n); b = k.b; tc = k.n("TexCoord").outputs["Object"]
    if n in ("gel", "restos"):
        b.inputs["Base Color"].default_value = (1.0, 0.93, 0.80, 1); b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.03; b.inputs["IOR"].default_value = 1.12 if n == "gel" else 1.33
        bu = k.n("Bump"); bu.inputs["Strength"].default_value = 0.10; bu.inputs["Distance"].default_value = 0.004; k.l(k.ruido(tc, 38.0, 5.0), bu.inputs["Height"]); k.l(bu.outputs[0], b.inputs["Normal"]); b.inputs["Coat Weight"].default_value = 0.6; b.inputs["Coat Roughness"].default_value = 0.04
        va = k.n("VolumeAbsorption"); va.inputs["Color"].default_value = (1.0, 0.62, 0.24, 1); va.inputs["Density"].default_value = 1.5 if n == "gel" else 18.0; k.l(va.outputs[0], k.out.inputs["Volume"]); luz_pasa(k, (1.0, 0.86, 0.62)); return k.m
    if n == "canal":
        if T.get("herida"):                                                     # lo que queda: rajado y rojo
            b.inputs["Base Color"].default_value = (0.34, 0.012, 0.008, 1); b.inputs["Roughness"].default_value = 0.14; b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Subsurface Weight"].default_value = 0.4; b.inputs["Subsurface Radius"].default_value = (0.02, 0.003, 0.002); b.inputs["Subsurface Scale"].default_value = 1.0
            bu = k.n("Bump"); bu.inputs["Strength"].default_value = 0.8; bu.inputs["Distance"].default_value = 0.006; k.l(k.ruido(tc, 70.0, 6.0), bu.inputs["Height"]); k.l(bu.outputs[0], b.inputs["Normal"]); return k.m
        b.inputs["Base Color"].default_value = (1.0, 0.90, 0.80, 1); b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 0.90; b.inputs["Roughness"].default_value = 0.04; b.inputs["Coat Weight"].default_value = 0.5       # burbuja: gas adentro de la gelatina
        bu = k.n("Bump"); bu.inputs["Strength"].default_value = 0.6; bu.inputs["Distance"].default_value = 0.006; k.l(k.ruido(tc, 60.0, 6.0), bu.inputs["Height"]); k.l(bu.outputs[0], b.inputs["Normal"]); luz_pasa(k, (1.0, 0.8, 0.6)); return k.m
    vc = k.n("VertexColor", layer_name="col").outputs[0]; r = k.ruido(tc, 90.0, 6.0, 0.65)
    k.l(k.mezcla(0.6, vc, k.mezcla(k.rampa(r, 0.35, 0.65), (0.55, 0.45, 0.42), (1.0, 1.0, 1.0)), "MULTIPLY"), b.inputs["Base Color"])
    hueso = n == "huesos"; b.inputs["Roughness"].default_value = 0.45 if hueso else 0.18; b.inputs["Subsurface Weight"].default_value = 0.2; b.inputs["Subsurface Radius"].default_value = (0.012, 0.005, 0.003); b.inputs["Subsurface Scale"].default_value = 1.0
    b.inputs["Coat Weight"].default_value = 0.0 if hueso else 0.8; bu = k.n("Bump"); bu.inputs["Strength"].default_value = 0.35; bu.inputs["Distance"].default_value = 0.002; k.l(r, bu.inputs["Height"]); k.l(bu.outputs[0], b.inputs["Normal"])
    if n == "esquirlas": b.inputs["Metallic"].default_value = 0.8
    return k.m

def mat_bala(d):
    k = NT("bala"); c = d.get("color", [0.72, 0.42, 0.24, 1]); k.b.inputs["Base Color"].default_value = lin(c) + (1,); k.b.inputs["Metallic"].default_value = 1.0; k.b.inputs["Roughness"].default_value = 0.2; return k.m

# ================================================================== lectura del paquete
def malla(buf, d, nombre):
    o = d["off"]; nv = d["nv"]
    def lee(t, n, w):
        nonlocal o
        a = np.frombuffer(buf, dtype=t, count=n * w, offset=o); o += a.nbytes; return a.reshape(n, w) if w > 1 else a
    v = lee("<f4", nv, 3); nr = lee("<f4", nv, 3) if d["n"] else None; uv = lee("<f4", nv, 2) if d["uv"] else None; c = lee("u1", nv, 4) if d["c"] else None
    ix = lee("<i4", d["ni"], 1) if d["ni"] else np.arange(nv, dtype=np.int32)
    ix = ix.reshape(-1, 3)[:, ::-1]                                              # Godot: horario
    if nr is not None:                                                           # hay piezas con las caras al revés: que cada cara mire como su normal
        g = np.cross(v[ix[:, 1]] - v[ix[:, 0]], v[ix[:, 2]] - v[ix[:, 0]]); mal = (g * (nr[ix[:, 0]] + nr[ix[:, 1]] + nr[ix[:, 2]])).sum(axis=1) < 0
        ix = np.where(mal[:, None], ix[:, ::-1], ix)
    ix = ix.reshape(-1)
    me = bpy.data.meshes.new(nombre); me.vertices.add(nv); me.vertices.foreach_set("co", v.astype(np.float32).ravel())
    nt = len(ix) // 3; me.loops.add(nt * 3); me.loops.foreach_set("vertex_index", ix.astype(np.int32)); me.polygons.add(nt)
    me.polygons.foreach_set("loop_start", np.arange(nt, dtype=np.int32) * 3); me.polygons.foreach_set("loop_total", np.full(nt, 3, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(nt, dtype=bool))
    if uv is not None:
        u = me.uv_layers.new(name="uv"); q = uv[ix].copy(); q[:, 1] = 1.0 - q[:, 1]; u.data.foreach_set("uv", q.astype(np.float32).ravel())
    ca = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER")
    if c is not None:
        q = c[ix].astype(np.float32) / 255.0; q[:, :3] = np.where(q[:, :3] > 0.04045, ((q[:, :3] + 0.055) / 1.055) ** 2.4, q[:, :3] / 12.92)
    else: q = np.ones((len(ix), 4), dtype=np.float32) * 0.5
    ca.data.foreach_set("color", q.ravel())
    me.update(); me.validate(clean_customdata=False)
    if nr is not None and not d.get("sin_n"):
        ln = np.linalg.norm(nr, axis=1, keepdims=True); nn = np.where(ln > 1e-6, nr / np.maximum(ln, 1e-6), np.array([[0, 1, 0]], dtype=np.float32))
        me.normals_split_custom_set_from_vertices([tuple(x) for x in nn])
    return me

def relieve(o, niveles, fuerza, escala):
    """Terreno de pocos triángulos → roca o arena de verdad: soldar, subdividir y desplazar con ruido en dos tamaños."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.02); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    if "custom_normal" in o.data.attributes: o.data.attributes.remove(o.data.attributes["custom_normal"])
    for p in o.data.polygons: p.use_smooth = True
    sb = o.modifiers.new("s", "SUBSURF"); sb.subdivision_type = "CATMULL_CLARK" if o.name.split(".")[0] in T.get("suave", []) else "SIMPLE"; sb.levels = sb.render_levels = niveles - (1 if PREVIA else 0)
    for q, (f, e, tp) in enumerate(((1.0, 1.0, "VORONOI"), (0.45, 0.3, "CLOUDS"), (0.16, 0.08, "CLOUDS"))):
        tx = bpy.data.textures.new(o.name + str(q), tp); tx.noise_scale = escala * e
        if tp == "CLOUDS": tx.noise_depth = 4
        md = o.modifiers.new("d%d" % q, "DISPLACE"); md.texture = tx; md.strength = fuerza * f; md.mid_level = 0.5; md.texture_coords = "GLOBAL"

def gelatina(o, n):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
    if n in ("gel", "canal"): bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(o.data); bm.free(); q = 1 if PREVIA else 2
    if n != "huesos": sb = o.modifiers.new("s", "SUBSURF"); sb.levels = sb.render_levels = q if n == "gel" else 1

def blando(o):
    """Bolsas de arena: de ladrillo a bolsa llena (soldar, redondear, arrugas)."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    if "custom_normal" in o.data.attributes: o.data.attributes.remove(o.data.attributes["custom_normal"])
    for p in o.data.polygons: p.use_smooth = True
    sb = o.modifiers.new("s", "SUBSURF"); sb.levels = sb.render_levels = 1 if PREVIA else 3
    tx = bpy.data.textures.new("arruga", "CLOUDS"); tx.noise_scale = 0.13; tx.noise_depth = 3; md = o.modifiers.new("d", "DISPLACE"); md.texture = tx; md.strength = 0.035; md.mid_level = 0.35; md.texture_coords = "GLOBAL"

def xf(l): return Matrix(((l[0], l[1], l[2], l[3]), (l[4], l[5], l[6], l[7]), (l[8], l[9], l[10], l[11]), (0, 0, 0, 1)))
MATS = {}; SALTAR = set(["Agua", "Nubes", "Llama", "Condor0", "Condor1"] + T.get("sin", []))
ARB = []; ACTORES = []; MOVIBLES = []
def paquete(q):
    """«nombre» o {"p": nombre, "solo": "actor"|"mapa", "a": [x, y, z], "giro": grados, "esc": 1}: con «a» el actor se para ahí (pies)."""
    q = {"p": q} if isinstance(q, str) else q; nombre = q["p"]; d = json.load(open(os.path.join(ENT, nombre, "escena.json"))); buf = open(os.path.join(ENT, nombre, "geo.bin"), "rb").read(); tex = os.path.join(ENT, nombre, "tex"); mm = {}
    mv = Matrix.Identity(4)
    if "a" in q:
        if q["a"][1] is None:                                                   # altura: la de lo que haya abajo (rayo)
            bpy.context.view_layer.update(); hit = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), gb((q["a"][0], q.get("desde", 60.0), q["a"][2])), Vector((0, 0, -1))); q = dict(q, a=[q["a"][0], hit[1].z, q["a"][2]]); print("apoyo", nombre, "y", round(hit[1].z, 3), "sobre", hit[4].name if hit[4] else None)
        p0 = Vector(d["actor"]["pos"])
        if q.get("solo") == "fusil":                                            # se apoya por las patas del bípode: su punto más bajo
            pts = []
            for p in d["partes"]:
                if p["tipo"] == "fusil":
                    m0 = d["mallas"][p["malla"]]; v = np.frombuffer(buf, dtype="<f4", count=m0["nv"] * 3, offset=m0["off"]).reshape(-1, 3); X = np.array(xf(p["xf"])); pts.append(v @ X[:3, :3].T + X[:3, 3])
            pts = np.concatenate(pts); y0 = pts[:, 1].min(); pie = pts[pts[:, 1] < y0 + 0.006]; p0 = Vector((float(pie[:, 0].mean()), float(y0), float(pie[:, 2].mean()))); print("fusil", nombre, "caja", pts.min(axis=0).round(2), pts.max(axis=0).round(2), "pies", [round(x, 2) for x in p0])
        mv = Matrix.Translation(Vector(q["a"])) @ Matrix.Rotation(math.radians(q.get("giro", 0)), 4, "Y") @ Matrix.Scale(q.get("esc", 1.0), 4) @ Matrix.Translation(-p0)
        d["actor"]["ojo"] = list(mv @ Vector(d["actor"]["ojo"]))
        if q.get("solo") == "fusil":
            d["actor"]["ojo"] = list(mv @ Vector((p0.x, p0.y + 0.22, p0.z + 0.35))); cul = pts[pts[:, 2] > pts[:, 2].max() - 0.14]; zt = float(pts[:, 2].max()) - 0.08; yt = float(cul[:, 1].min())        # bolsita de arena bajo la culata
            bpy.ops.mesh.primitive_cube_add(size=2); o = bpy.context.active_object; bv_ = o.modifiers.new("r", "BEVEL"); bv_.width = 0.62; bv_.segments = 6; bv_.limit_method = "NONE"; [setattr(p_, "use_smooth", True) for p_ in o.data.polygons]; al_ = max(yt - p0.y, 0.03); o.matrix_world = G2B @ mv @ Matrix.Translation(Vector((p0.x, p0.y + al_ * 0.5, zt))) @ Matrix.Diagonal((0.075, al_ * 0.56, 0.095, 1)) @ G2B.inverted(); [setattr(f, "use_smooth", True) for f in o.data.polygons]
            ca_ = o.data.color_attributes.new("col", "FLOAT_COLOR", "CORNER"); ca_.data.foreach_set("color", [0.16, 0.13, 0.085, 1.0] * len(o.data.loops)); o.data.materials.append(mat_mapa("bolsa", "sacos", rug=0.95, bump=0.5, propio=0.2))
            tx_ = bpy.data.textures.new("arrb", "CLOUDS"); tx_.noise_scale = 0.05; sb_ = o.modifiers.new("s", "SUBSURF"); sb_.levels = sb_.render_levels = 2; md_ = o.modifiers.new("d", "DISPLACE"); md_.texture = tx_; md_.strength = 0.012; md_.texture_coords = "GLOBAL"
    if q.get("solo") != "mapa": ACTORES.append(d["actor"])
    for p in d["partes"]:
        n = p["nombre"]
        if q.get("solo") == "fusil" and p["tipo"] != "fusil" or q.get("solo") == "cuerpo" and p["tipo"] != "personaje": continue
        if (q.get("solo") == "actor") and p["tipo"] == "mapa" or (q.get("solo") == "mapa") and p["tipo"] != "mapa": continue
        if n in SALTAR or (n.startswith("@") and p["mat"].get("clase") != "base"): continue
        if p["tipo"] == "mapa" and p.get("de", "") in T.get("sin_lado", []): continue
        if p["malla"] not in mm:
            mm[p["malla"]] = malla(buf, dict(d["mallas"][p["malla"]], sin_n=p["tipo"] == "gel"), n)
            mm[p["malla"]].transform(G2B)                                       # malla en ejes de Blender: la proyección en caja mira la normal del OBJETO (si no, los pisos salen estirados)
        me = mm[p["malla"]]
        if p["tipo"] == "gel" and n == "canal" and not me.materials:            # la boca del canal es un tubo abierto en estrella: sin tapa se ve una cruz negra
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); nf = len(bm.faces); bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=0); print("tapas del canal", len(bm.faces) - nf); bm.to_mesh(me); bm.free()
        if p["tipo"] == "mapa":
            key = n if not n.startswith("@") else "mastil"
            if key not in MATS:
                MATS[key] = agua_mat(key) if key in ("Rio", "Embalse", "Vertederos") else material_mapa(key) if key != "mastil" else mat_plano("mastil", 0.5, 0.5)
        elif p["tipo"] == "camo":
            key = nombre + "camo"
            if key not in MATS: MATS[key] = mat_camo(p["mat"], tex)
        elif p["tipo"] in ("gel", "bala"):
            key = p["tipo"] + n + (json.dumps(p["mat"], sort_keys=True) if p["tipo"] == "bala" else "")
            if key not in MATS: MATS[key] = mat_gel(n) if p["tipo"] == "gel" else mat_bala(p["mat"])
        else:
            key = (nombre, json.dumps(p["mat"], sort_keys=True))
            if key not in MATS: MATS[key] = mat_personaje(p["mat"], tex) if p["tipo"] == "personaje" and p["mat"].get("tex_color") else mat_fusil(p["mat"], tex, n)
        if not me.materials: me.materials.append(MATS[key])
        for x in p.get("xfs", [p.get("xf")]):
            o = bpy.data.objects.new(n, me); COL.objects.link(o); o.matrix_world = G2B @ mv @ xf(x) @ (Matrix.Scale(T.get("bala_esc", 1.0), 4) if p["tipo"] == "bala" else Matrix.Identity(4)) @ B2G; o["tipo"] = p["tipo"]
            if q.get("solo") in ("actor", "fusil", "cuerpo"): MOVIBLES.append((o, xf(x), Vector(d["actor"]["pos"])))
            if p["tipo"] == "gel" and n in ("gel", "organos", "huesos", "canal"): gelatina(o, n)
            if n == "m_sacos" and T.get("sacos_blandos", True): blando(o)
            if n in T.get("relieve", {}): relieve(o, *T["relieve"][n])
    if q.get("solo") in ("actor", "fusil", "cuerpo"): return
    ARB.extend(d.get("arboles", []))
    for t in d.get("textos", []): texto(t)

def texto(t):
    cu = bpy.data.curves.new("txt", "FONT"); cu.body = t["t"]; cu.size = t["alto"] * 0.95; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = 0.002
    o = bpy.data.objects.new("txt", cu); COL.objects.link(o); o.matrix_world = G2B @ xf(t["xf"])
    k = "txt" + str(t["color"])
    if k not in MATS:
        m = NT(k); m.b.inputs["Base Color"].default_value = lin(t["color"]) + (1,); m.b.inputs["Roughness"].default_value = 0.7; MATS[k] = m.m
    cu.materials.append(MATS[k])

# ================================================================== agua, nubes, fuego, árboles, pasto
def agua_mat(nombre):
    k = NT(nombre); pos = k.n("NewGeometry").outputs["Position"]
    if nombre == "Vertederos":                                                  # agua blanca que cae
        mp = k.n("Mapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 0.07); k.l(pos, mp.inputs[0]); f = k.ruido(mp.outputs[0], 1.1, 5.0, 0.6)
        k.b.inputs["Base Color"].default_value = (0.86, 0.92, 0.95, 1); k.b.inputs["Roughness"].default_value = 0.35; k.b.inputs["Subsurface Weight"].default_value = 0.3
        k.l(k.rampa(f, 0.28, 0.50, 0.45, 1.0), k.b.inputs["Alpha"]); bu = k.n("Bump"); bu.inputs["Distance"].default_value = 0.4; k.l(f, bu.inputs["Height"]); k.l(bu.outputs[0], k.b.inputs["Normal"]); return k.m
    a = T.get("agua", {})
    k.b.inputs["Base Color"].default_value = tuple(a.get("color", [0.01, 0.045, 0.06])) + (1,); k.b.inputs["Roughness"].default_value = a.get("rug", 0.08); k.b.inputs["IOR"].default_value = 1.33
    e = a.get("escala", 1.0); mp = k.n("Mapping"); mp.inputs["Scale"].default_value = (e, e * 1.9, e); k.l(pos, mp.inputs[0])
    n1 = k.ruido(mp.outputs[0], 0.09, 4.0, 0.5); n2 = k.ruido(mp.outputs[0], 0.55, 8.0, 0.6); h = k.mat("ADD", k.mat("MULTIPLY", n1, 1.6), k.mat("MULTIPLY", n2, 0.42))
    bu = k.n("Bump"); bu.inputs["Strength"].default_value = a.get("ola", 0.7); bu.inputs["Distance"].default_value = 1.0; k.l(h, bu.inputs["Height"]); k.l(bu.outputs[0], k.b.inputs["Normal"])
    if a.get("espuma", 0) > 0 or nombre == "Rio":
        f = k.rampa(k.mat("ADD", n1, k.mat("MULTIPLY", n2, 0.6)), 0.88, 1.05, 0.0, 0.9 if nombre == "Rio" else a["espuma"])
        k.l(k.mezcla(f, tuple(a.get("color", [0.01, 0.045, 0.06])), (0.8, 0.86, 0.88)), k.b.inputs["Base Color"])
        k.l(k.rampa(f, 0, 1, a.get("rug", 0.08), 0.7), k.b.inputs["Roughness"])
    return k.m

def mar():
    a = T["agua"]; bpy.ops.mesh.primitive_plane_add(size=12000, location=(0, -a.get("z", 75), a["y"])); o = bpy.context.active_object; o.data.materials.append(agua_mat("mar"))

def nubes():
    a = T["nubes"]
    for nombre, lado, sub, y, fu, es in (("cerca", 1700, 620 if not PREVIA else 300, a["y"], a.get("alto", 16.0), 30.0), ("lejos", 9000, 260, a["y"] - 5.0, 34.0, 150.0)):
        bpy.ops.mesh.primitive_grid_add(x_subdivisions=sub, y_subdivisions=sub, size=lado, location=(0, -a.get("z", 150), y)); o = bpy.context.active_object
        for prof, k2 in ((4, 1.0), (2, 0.28)):
            tx = bpy.data.textures.new(nombre + str(prof), "CLOUDS"); tx.noise_scale = es * (1.0 if prof == 4 else 0.22); tx.noise_depth = prof
            md = o.modifiers.new("b", "DISPLACE"); md.texture = tx; md.strength = fu * k2; md.mid_level = 0.45; md.texture_coords = "GLOBAL"
        for p in o.data.polygons: p.use_smooth = True
        k = NT("nube_" + nombre); c = a.get("color", [0.9, 0.92, 0.96]); k.b.inputs["Base Color"].default_value = tuple(c) + (1,); k.b.inputs["Roughness"].default_value = 1.0; k.b.inputs["Specular IOR Level"].default_value = 0.0
        k.b.inputs["Subsurface Weight"].default_value = 0.6; k.b.inputs["Subsurface Radius"].default_value = (1.0, 0.9, 0.85); k.b.inputs["Subsurface Scale"].default_value = 6.0
        if a.get("ciudad"):                                                     # de noche: la luz de la ciudad sale por los huecos entre las nubes
            q = k.n("NewGeometry").outputs["Position"]; sx = k.n("SeparateXYZ"); k.l(q, sx.inputs[0]); z = k.rampa(sx.outputs[2], y - fu * 0.55, y + fu * 0.10, 1.0, 0.0)
            z = k.mat("MULTIPLY", k.mat("POWER", z, 2.2), k.rampa(k.ruido(q, 0.012 if nombre == "cerca" else 0.004, 5.0), 0.40, 0.66, 0.15, 1.0)); k.b.inputs["Emission Color"].default_value = (1.0, 0.42, 0.13, 1); k.l(k.mat("MULTIPLY", z, a["ciudad"]), k.b.inputs["Emission Strength"])
        o.data.materials.append(k.m)

def llama(p, esc=1.0):
    """Antorcha de la petrolera: fuego de volumen + su luz."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=gb(p) + Vector((0.9 * esc, 0, 2.2 * esc))); o = bpy.context.active_object; o.scale = (1.7 * esc, 1.3 * esc, 3.0 * esc); o.rotation_euler = (0, 0.35, 0)
    m = bpy.data.materials.new("fuego"); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new
    out = N("ShaderNodeOutputMaterial"); vo = N("ShaderNodeVolumePrincipled"); L(vo.outputs[0], out.inputs["Volume"]); tc = N("ShaderNodeTexCoord")
    gr = N("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"; ns = N("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 1.7; ns.inputs["Detail"].default_value = 6; ns.inputs["Distortion"].default_value = 1.2
    L(tc.outputs["Object"], ns.inputs["Vector"]); mx = N("ShaderNodeMix"); mx.data_type = "VECTOR"; mx.inputs[0].default_value = 0.38; L(tc.outputs["Object"], mx.inputs[4]); L(ns.outputs["Color"], mx.inputs[5]); L(mx.outputs[1], gr.inputs[0])
    r = N("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = 0.18; r.color_ramp.elements[1].position = 0.75; L(gr.outputs["Fac"], r.inputs[0])
    vo.inputs["Density"].default_value = 0.0; c = N("ShaderNodeValToRGB"); c.color_ramp.elements[0].color = (0.9, 0.09, 0.01, 1); c.color_ramp.elements[1].color = (1.0, 0.72, 0.28, 1); L(r.outputs[0], c.inputs[0]); L(c.outputs[0], vo.inputs["Emission Color"])
    mu = N("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 22.0 / esc; L(r.outputs[0], mu.inputs[0]); L(mu.outputs[0], vo.inputs["Emission Strength"]); o.data.materials.append(m)
    luz({"tipo": "punto", "pos": [p[0], p[1] + 4 * esc, p[2]], "w": 9000 * esc, "color": [1.0, 0.5, 0.18], "r": 1.0})

def coleccion_modelo(idm):
    """Modelo CC0 de Poly Haven (blend) → colección para instanciar, con su alto."""
    ruta = os.path.join(TEX, "modelos", idm, idm + "_1k.blend"); antes = set(bpy.data.objects)
    with bpy.data.libraries.load(ruta) as (a, b): b.objects = [x for x in a.objects]
    obs = [o for o in bpy.data.objects if o not in antes and o.type == "MESH"]
    return obs

def arboles():
    a = T["arboles"]; rr = random.Random(5); tipos = []
    for idm in a["modelos"]:
        obs = [o for o in coleccion_modelo(idm)]
        # cada modelo trae variantes (…_a, …_b) y niveles de detalle: usar los de mayor detalle, agrupados por variante
        obs = [o for o in obs if ("LOD" not in o.name or "LOD0" in o.name) and "geometry_nodes" not in o.name]
        for o in obs:
            c = bpy.data.collections.new("arb_" + o.name); c.objects.link(o); o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0)
            z0 = min(v[2] for v in o.bound_box); z1 = max(v[2] for v in o.bound_box); tipos.append((c, z0 * o.scale.z, (z1 - z0) * o.scale.z))
    hm_ = max(h for _c, _z, h in tipos); tipos = [x for x in tipos if x[2] > hm_ * a.get("minimo", 0.6)]
    print("árboles:", [(c.name, round(h, 1)) for c, _z, h in tipos])
    cam = gb(CAM0)
    for x, y, z, h in ARB:
        p = gb((x, y, z))
        if a.get("lejos") and (p - cam).length > a["lejos"]: continue
        if any(q[0] < x < q[1] and q[2] < z < q[3] for q in a.get("hueco", [])): continue
        c, z0, alto = tipos[rr.randrange(len(tipos))]; e = bpy.data.objects.new("arb", None); e.instance_type = "COLLECTION"; e.instance_collection = c; COL.objects.link(e)
        k = h * a.get("k", 1.0) / alto; e.scale = (k, k, k); e.location = p - Vector((0, 0, z0 * k)); e.rotation_euler = (0, 0, rr.uniform(0, 6.28))

def siembra(a):
    """Reparte modelos reales (plantas, piedras) sobre el terreno, con un rayo desde arriba. {"modelos", "n", "zona": [x0,x1,z0,z1], "sobre": [mallas], "alto": [min, max], "hueco": [[x0,x1,z0,z1]]}"""
    rr = random.Random(a.get("semilla", 9)); cols = []
    for idm in a["modelos"]:
        for o in coleccion_modelo(idm):
            if "LOD" in o.name and "LOD0" not in o.name: continue
            c = bpy.data.collections.new("si_" + o.name); c.objects.link(o); o.location = (0, 0, 0); o.rotation_euler = (0, 0, 0); q = [v[:] for v in o.bound_box]
            z0 = min(v[2] for v in q); cols.append((c, z0 * o.scale.z, max((max(v[i] for v in q) - min(v[i] for v in q)) * o.scale[i] for i in range(3))))
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); x0, x1, z0, z1 = a["zona"]; puestos = []; cam = gb(CAM0)
    for _ in range(a["n"]):
        x, z = rr.uniform(x0, x1), rr.uniform(z0, z1)
        if any(q[0] < x < q[1] and q[2] < z < q[3] for q in a.get("hueco", [])): continue
        ok, loc, nor, _i, ob, _m = sc.ray_cast(dg, gb((x, a.get("desde", 60.0), z)), Vector((0, 0, -1)))
        if nor.z < 0: nor = -nor                                                # (los terrenos del juego vienen con las caras para abajo)
        if ok and ob.name.split(".")[0] in a["sobre"] and nor.z > a.get("pendiente", 0.6) and (loc - cam).length > a.get("lejos_cam", 1.2): puestos.append((loc.copy(), nor.copy()))
    if not puestos:                                                             # nada: decir qué hay abajo
        q = {}
        for _ in range(300):
            ok, loc, nor, _i, ob, _m = sc.ray_cast(dg, gb((rr.uniform(x0, x1), a.get("desde", 60.0), rr.uniform(z0, z1))), Vector((0, 0, -1))); n_ = ob.name.split(".")[0] if ok else "nada"; q.setdefault(n_, []).append(round(nor.z, 2) if ok else 0)
        print("siembra VACÍA; abajo hay", {k: (len(v), min(v), max(v)) for k, v in q.items()})
    for loc, nor in puestos:
        c, zb, tam = rr.choice(cols); e = bpy.data.objects.new("si", None); e.instance_type = "COLLECTION"; e.instance_collection = c; COL.objects.link(e); s = rr.uniform(*a["alto"]) / tam; e.scale = (s, s, s)
        e.location = loc - Vector((0, 0, zb * s + a.get("hunde", 0.03) * tam * s)); e.rotation_euler = (rr.uniform(-0.12, 0.12), rr.uniform(-0.12, 0.12), rr.uniform(0, 6.28))
    print("siembra", a["modelos"], len(puestos))

def luz(l):
    tp = {"punto": "POINT", "foco": "SPOT", "area": "AREA", "sol": "SUN"}[l["tipo"]]
    d = bpy.data.lights.new("luz", tp); d.energy = l["w"]; d.color = l.get("color", [1, 1, 1])
    o = bpy.data.objects.new("luz", d); COL.objects.link(o)
    if "pos" in l: o.location = gb(l["pos"])
    if tp == "SUN": d.angle = math.radians(l.get("ang", 0.6)); o.rotation_euler = (-gb(l["dir"])).to_track_quat("-Z", "Y").to_euler()
    elif "a" in l: o.rotation_euler = (gb(l["a"]) - o.location).to_track_quat("-Z", "Y").to_euler()
    if tp == "SPOT": d.spot_size = math.radians(l.get("ang", 50)); d.spot_blend = l.get("borde", 0.5); d.shadow_soft_size = l.get("r", 0.2)
    if tp == "POINT": d.shadow_soft_size = l.get("r", 0.2)
    if tp == "AREA": d.shape = "RECTANGLE"; d.size = l.get("an", 1.0); d.size_y = l.get("al", 1.0)
    if l.get("oculta", True) and tp != "SUN": o.visible_camera = False
    if not l.get("brillo", True): o.visible_glossy = o.visible_transmission = False      # ilumina pero no deja su cuadrado blanco reflejado
    return o

if os.environ.get("SONDA"):                                                     # alturas: SONDA=x0,x1,paso,z0,z1,paso,desde
    paquete(T["paquetes"][0]); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); a = [float(x) for x in os.environ["SONDA"].split(",")]
    for z in np.arange(a[3], a[4] + 1e-6, a[5]): print("z %.2f |" % z, " ".join("%6.2f" % sc.ray_cast(dg, gb((x, a[6], z)), Vector((0, 0, -1)))[1].z for x in np.arange(a[0], a[1] + 1e-6, a[2])))
    sys.exit()
# ================================================================== armado
CAM0 = T["cam"]["ojo"] if "ojo" in T["cam"] else T["cam"]["a"]
for p in T["paquetes"]: paquete(p)
if T.get("video"): exec(open(os.path.join(AQUI, "video.py")).read())
if "agua" in T and "y" in T["agua"]: mar()
if "nubes" in T: nubes()
if T.get("arboles") and not (PREVIA and os.environ.get("SIN_ARBOLES")): arboles()
for a in T.get("siembras", []):
    if not (PREVIA and os.environ.get("SIN_ARBOLES")): siembra(a)
for f in T.get("llamas", []): llama(f[:3], f[3] if len(f) > 3 else 1.0)
for l in T.get("luces", []): luz(l)
if T.get("extra"): exec(open(os.path.join(AQUI, T["extra"])).read())

def camara(c):
    """«ojo»/«mira» del mundo, o {"a": pies, "phi": rumbo (0 = −z, + = izquierda), "d": lejos, "h": alto, "mx": corrimiento, "hm": alto de la mira}."""
    if "a" not in c: return c["ojo"], c["mira"]
    f = math.radians(c["phi"]); R = Matrix.Rotation(f, 3, "Y"); P = Vector(c["a"])
    return list(P + R @ Vector((c.get("dx", 0), c["h"], c["d"]))), list(P + R @ Vector((c["mx"], c["hm"], 0)))
c = T["cam"]; c["ojo"], c["mira"] = camara(c); cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); COL.objects.link(cam); sc.camera = cam
cam.location = gb(c["ojo"]); cam.rotation_euler = (gb(c["mira"]) - cam.location).to_track_quat("-Z", "Y").to_euler(); cam.rotation_euler.rotate_axis("Z", math.radians(c.get("rola", 0)))
cd.lens = c.get("lente", 35); cd.sensor_width = 36.0; cd.clip_start = 0.05; cd.clip_end = 15000.0
if c.get("fstop"):
    cd.dof.use_dof = True; cd.dof.aperture_fstop = c["fstop"]; f = c.get("foco"); cd.dof.focus_distance = f if isinstance(f, (int, float)) else (gb(f if f else ACTORES[0]["ojo"] if ACTORES else c["mira"]) - cam.location).length

# cielo: HDRI girado para que su sol quede donde lo pide la toma
h = T["cielo"]; w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new
out = N("ShaderNodeOutputWorld"); bg = N("ShaderNodeBackground"); L(bg.outputs[0], out.inputs[0])
if h.get("hdri"):
    # dónde está el sol en el HDRI (versión chica) → se gira para que quede en el rumbo que pide la toma, y una luz de sol igual para sombras nítidas
    ch = bpy.data.images.load(os.path.join(TEX, "cielos", h["hdri"] + ".chico.hdr")); an, al = ch.size; px = np.empty(an * al * 4, dtype=np.float32); ch.pixels.foreach_get(px); px = px.reshape(al, an, 4)[:, :, :3].sum(axis=2)
    j, i = np.unravel_index(int(np.argmax(px)), px.shape); az = -((i + 0.5) / an - 0.5) * 2 * math.pi; elev = ((j + 0.5) / al - 0.5) * math.pi
    q = gb(h.get("sol", [1, 0.3, 0])); aw = math.atan2(q.y, q.x); giro = az - aw + math.radians(h.get("giro", 0)); print("sol del cielo: alto", round(math.degrees(elev), 1), "brillo", round(float(px.max()), 1))
    if T.get("sol"):
        ev = math.radians(T["sol"]["alto"]) if "alto" in T["sol"] else max(elev, 0.03); v = Vector((math.cos(aw) * math.cos(ev), math.sin(aw) * math.cos(ev), math.sin(ev)))
        luz({"tipo": "sol", "w": T["sol"]["w"], "color": T["sol"].get("color", [1, 1, 1]), "ang": T["sol"].get("ang", 0.8), "dir": [v.x, v.z, -v.y]})
    en = N("ShaderNodeTexEnvironment"); en.image = ch if PREVIA else bpy.data.images.load(os.path.join(TEX, "cielos", h["hdri"] + ".hdr")); en.interpolation = "Cubic"; tc = N("ShaderNodeTexCoord"); mp = N("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, giro)
    L(tc.outputs["Generated"], mp.inputs[0]); L(mp.outputs[0], en.inputs[0]); hs = N("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = h.get("sat", 1.0); L(en.outputs[0], hs.inputs["Color"])
    mu = N("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1.0; L(hs.outputs[0], mu.inputs[6]); mu.inputs[7].default_value = tuple(h.get("tinte", [1, 1, 1])) + (1,); L(mu.outputs[2], bg.inputs[0])
else: bg.inputs[0].default_value = tuple(h.get("color", [0.01, 0.012, 0.016])) + (1,)
bg.inputs[1].default_value = h.get("fuerza", 1.0)

sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS; cy.seed = SEM * 7919 + 13; cy.use_adaptive_sampling = False
cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.glossy_bounces = 4; cy.transmission_bounces = 6; cy.transparent_max_bounces = 24; cy.volume_bounces = 1; cy.sample_clamp_indirect = 5; cy.sample_clamp_direct = 0; cy.caustics_reflective = False; cy.caustics_refractive = False
cy.use_light_tree = True
sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100; sc.render.film_transparent = True
vl = sc.view_layers[0]; vl.use_pass_mist = True; vl.use_pass_environment = True; vl.cycles.denoising_store_passes = True
nb = T.get("niebla", {"inicio": 30, "fondo": 4000}); w.mist_settings.start = nb["inicio"]; w.mist_settings.depth = nb["fondo"]; w.mist_settings.falloff = nb.get("curva", "LINEAR")
if PREVIA:
    cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; sc.render.use_persistent_data = False
    sys.path.insert(0, AQUI); import revelar; revelar.nodos(sc, T, None); sc.render.image_settings.file_format = "PNG"; sc.render.filepath = SAL
else:
    cy.use_denoising = False; sc.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"; sc.render.image_settings.color_depth = "16"; sc.render.image_settings.exr_codec = "DWAA"; sc.render.filepath = SAL
if os.environ.get("GUARDAR"): bpy.ops.wm.save_as_mainfile(filepath=os.environ["GUARDAR"])
if os.environ.get("HORNO"): exec(open(os.path.join(AQUI, T.get("horno_py", "horno.py"))).read()); sys.exit()
if os.environ.get("CUADROS"): rendir([int(x) for x in os.environ["CUADROS"].split(",")]); print("LISTO", TOMA, SEM); sys.exit()
if os.environ.get("VARIOS"):                                                     # elegir lugar: una sola carga, muchas fotos chicas
    for i, vv in enumerate(json.load(open(os.environ["VARIOS"]))[TOMA]):
        mv = Matrix.Identity(4) if "a" not in vv else Matrix.Translation(Vector(vv["a"])) @ Matrix.Rotation(math.radians(vv["giro"]), 4, "Y")
        for o, x, p0 in MOVIBLES: o.matrix_world = G2B @ mv @ Matrix.Translation(-p0) @ x @ B2G
        e, m = camara(vv); cam.location = gb(e); cam.rotation_euler = (gb(m) - cam.location).to_track_quat("-Z", "Y").to_euler(); cd.lens = vv.get("lente", 32); cd.dof.focus_distance = vv.get("d") or (Vector(e) - Vector(m)).length
        sc.render.filepath = SAL.replace(".png", "_%d.png" % i); bpy.ops.render.render(write_still=True)
else: bpy.ops.render.render(write_still=True)
print("LISTO", TOMA, SEM)
