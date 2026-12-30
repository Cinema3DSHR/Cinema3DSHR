"""MAPAS DE EXTRACCIÓN VERTICAL: horneado general por zonas (represa, petrolera, tren, barco, hospital, contenedores).
Es el método del laboratorio LAB-02 (la imagen trae toda la luz de Cycles; el juego sólo muestra texturas) con tres mejoras:
  · lo que NUNCA se ve desde donde se puede caminar no se hornea (rayos desde los puntos de navegación) y lo lejano va con menos píxeles;
  · el mundo exterior tiene cielo HDR y sol, y el mismo cielo se exporta como panorama;
  · modelos reales (Poly Haven, CC0) simplificados, con su textura y su relieve horneados.
Entrada: datos/<mapa>.json (mapa.json del juego) y datos/<mapa>_nav.json. Antes: recursos.py y modelos.py (los hace el trabajo «plan»).
Uso (después de «--»): datos/<mapa>.json <modo> <salida> <muestras>
  modo = <id de zona> | cielo | foto:<nombre>[:<ancho>] | lista | revisar (arma todo, informa y no renderiza)"""
import bpy, bmesh, sys, os, math, json, hashlib, time
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
from materiales import T, COL, EMI, CARTEL, EMI_CARTEL, VIDRIOS, GRILLA
from dibujos import info as dib_info
A = sys.argv[sys.argv.index("--") + 1:]
ENTRADA, MODO = A[0], A[1]; OUT = A[2] if len(A) > 2 else "salida"; MUESTRAS = int(A[3]) if len(A) > 3 else 128
REC = os.path.join(AQUI, "recursos"); S = json.load(open(ENTRADA)); ZONAS = S["zonas"]; MAXN = int(os.environ.get("MAX_ATLAS", "4096")); T0 = time.time()
for k_, v_ in json.load(open(os.path.join(AQUI, "orden.json"))).get("env", {}).items(): os.environ.setdefault(k_, str(v_))      # ajustes de la tanda (orden.json «env»)
LINDO = float(os.environ.get("LINDO", "0"))                              # MERIDIANO LIVIANO: cantos biselados en la luz (radio en metros) y pisos y metales con reflejo
LINEAS = float(os.environ.get("LINEAS", str(S.get("lineas", 0.5))))
if MODO == "lista": print("ZONAS " + json.dumps([z["id"] for z in ZONAS])); sys.exit(0)
os.makedirs(OUT, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def gb(x, y, z): return Vector((x, -z, y))                 # Godot → Blender
def lin(c): return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

# ================================================================== GEOMETRÍA (listas → una malla)
V, F, FM, FC, FS, FU, FT, FE = [], [], [], [], [], [], [], []       # vértices, caras, material, casco (se corta), suave, uv por cara, tag
MATS, MIDX, TAGS, TIDX = [], {}, [], {}
def midx(n):
    if n not in MIDX: MIDX[n] = len(MATS); MATS.append(n)
    return MIDX[n]
def tidx(n):
    if n not in TIDX: TIDX[n] = len(TAGS); TAGS.append(n)
    return TIDX[n]
CASCO = {"pared", "dintel", "losa", "techo_losa", "zocalo", "piso", "suelo_lejos", "terreno", "piso_pintado"}
def agrega(vs, fs, m, tag, suave=False, uvs=None, mirr=False):
    b = len(V); V.extend(vs); i = midx(m); t = tidx(tag); c = 1 if tag in CASCO else 0
    for k, f in enumerate(fs):
        F.append([b + q for q in f]); FM.append(i); FC.append(c); FS.append(suave if isinstance(suave, bool) else suave[k]); FU.append(uvs[k] if uvs else None); FT.append(t); FE.append(ESC_)
def rot3(p):
    M = Matrix.Rotation(-math.radians(p.get("rot", 0)), 3, "Z")
    if p.get("r3"): M = M @ Matrix.Rotation(math.radians(p["r3"][0]), 3, "X") @ Matrix.Rotation(math.radians(p["r3"][1]), 3, "Y")
    return M
CF = [[0, 1, 5, 4], [2, 3, 7, 6], [4, 5, 6, 7], [3, 2, 1, 0], [1, 2, 6, 5], [3, 0, 4, 7]]       # frente (−y de Blender = sur), atrás, arriba, abajo, der, izq
def caja(p, m=None, tex=None):
    (x, z), (w, h, d) = p["c"], p["t"]; w, h, d = max(w, 0.004), max(h, 0.003), max(d, 0.004); M = rot3(p); c = gb(x, p["y0"] + h / 2, z)
    vs = [M @ Vector((sx * w / 2, sy * d / 2, sz * h / 2)) + c for sz in (-1, 1) for (sx, sy) in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    uv = None
    if tex: e = [(0.004, 0.004)] * 4; uv = [[(0, 0), (1, 0), (1, 1), (0, 1)], e, e, e, e, e]
    agrega(vs, CF, m or p["m"], p.get("tag", ""), False, uv)
def dibujo(p):
    """Una cara con un dibujo (dibujos.py). cara «f»: de frente, mira al sur · «t»: acostado, se lee parado al sur. uv = recorte [u0, v0, u1, v1] (v desde abajo)."""
    (x, z), (w, h, d) = p["c"], p["t"]; M = rot3(p); c = gb(x, p["y0"] + h / 2, z); a, b, e, g = p.get("uv", (0, 0, 1, 1))
    vs = [(-w / 2, -d / 2, -h / 2), (w / 2, -d / 2, -h / 2), (w / 2, -d / 2, h / 2), (-w / 2, -d / 2, h / 2)] if p.get("cara", "f") == "f" else [(-w / 2, -d / 2, h / 2), (w / 2, -d / 2, h / 2), (w / 2, d / 2, h / 2), (-w / 2, d / 2, h / 2)]
    agrega([M @ Vector(q) + c for q in vs], [[0, 1, 2, 3]], "dib#dib_" + p["dib"], p.get("tag", ""), False, [[(a, b), (e, b), (e, g), (a, g)]])
def aro(c, u, v, r, n, fase=0.0): return [c + u * (math.cos(fase + 2 * math.pi * k / n) * r) + v * (math.sin(fase + 2 * math.pi * k / n) * r) for k in range(n)]
def tubo(a, b, d, m, tag, n=None, tapas=None, cuadrada=False):
    u = b - a
    if u.length < 1e-4: return
    u.normalize(); ref = Vector((0, 0, 1)) if abs(u.z) < 0.95 else Vector((1, 0, 0)); p = u.cross(ref).normalized(); q = p.cross(u).normalized()
    n = 4 if cuadrada else (n or (6 if d < 0.07 else 8 if d < 0.16 else 12 if d < 0.5 else 20 if d < 1.5 else 32)); r = d / 2 * (1.4142 if cuadrada else 1.0); fa = math.pi / 4 if cuadrada else 0.0
    vs = aro(a, p, q, r, n, fa) + aro(b, p, q, r, n, fa); fs = [[k, (k + 1) % n, (k + 1) % n + n, k + n] for k in range(n)]; su = [not cuadrada] * n
    if tapas if tapas is not None else d > 0.06: fs += [list(range(n))[::-1], list(range(n, 2 * n))]; su += [False, False]
    fs = [f[::-1] for f in fs]; agrega(vs, fs, m, tag, su)
def cilindro(p):
    (x, z), (w, h, d) = p["c"], p["t"]; M = rot3(p); c = gb(x, p["y0"] + h / 2, z); g = max(w, d); n = 8 if g < 0.12 else 14 if g < 0.5 else 20 if g < 1.5 else 36
    vs = [M @ Vector((math.cos(2 * math.pi * k / n) * w / 2, math.sin(2 * math.pi * k / n) * d / 2, s * h / 2)) + c for s in (-1, 1) for k in range(n)]
    agrega(vs, [[k, (k + 1) % n, (k + 1) % n + n, k + n] for k in range(n)] + [list(range(n))[::-1], list(range(n, 2 * n))], p["m"], p.get("tag", ""), [True] * n + [False, False])
def esfera(p):
    (x, z), (w, h, d) = p["c"], p["t"]; M = rot3(p); c = gb(x, p["y0"] + h / 2, z); g = max(w, h, d); nu, nv = (8, 5) if g < 0.2 else (12, 7) if g < 0.8 else (24, 14)
    vs = [M @ Vector((0, 0, -h / 2)) + c]
    for j in range(1, nv):
        f = -math.pi / 2 + math.pi * j / nv
        vs += [M @ Vector((math.cos(f) * math.cos(2 * math.pi * k / nu) * w / 2, math.cos(f) * math.sin(2 * math.pi * k / nu) * d / 2, math.sin(f) * h / 2)) + c for k in range(nu)]
    vs.append(M @ Vector((0, 0, h / 2)) + c); top = len(vs) - 1; fs = [[0, 1 + (k + 1) % nu, 1 + k] for k in range(nu)]
    for j in range(nv - 2): fs += [[1 + j * nu + k, 1 + j * nu + (k + 1) % nu, 1 + (j + 1) * nu + (k + 1) % nu, 1 + (j + 1) * nu + k] for k in range(nu)]
    fs += [[1 + (nv - 2) * nu + k, 1 + (nv - 2) * nu + (k + 1) % nu, top] for k in range(nu)]; agrega(vs, fs, p["m"], p.get("tag", ""), True)
def torno(p):
    c = gb(p["c"][0], p["y0"], p["c"][1]); n = p.get("lados", 20); e = p.get("eje", "y"); g = Matrix.Rotation(-math.radians(p.get("giro", 0)), 3, "Z"); cs = math.cos; sn = math.sin
    ej = {"y": (Vector((0, 0, 1)), Vector((1, 0, 0)), Vector((0, 1, 0))), "x": (Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))), "z": (Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 0, 1)))}[e]      # a × b = u: si no, las caras quedan hacia adentro y el descarte de lo que no se ve se lleva la pieza (ruedas de los autos, 0.99)
    if p.get("dir"): u = gb(*p["dir"]).normalized(); r_ = Vector((0, 0, 1)) if abs(u.z) < 0.9 else Vector((1, 0, 0)); a = r_.cross(u).normalized(); ej = (u, a, u.cross(a))
    u, a, b = (g @ q for q in ej); vs = []; pf = p["perfil"]
    for (r, h) in pf: vs += [c + u * h + a * (cs(2 * math.pi * k / n) * r) + b * (sn(2 * math.pi * k / n) * r) for k in range(n)]
    fs = []
    for j in range(len(pf) - 1):
        for k in range(n):
            f = [j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k]
            if pf[j][0] < 1e-4: f = [f[0], f[2], f[3]]
            elif pf[j + 1][0] < 1e-4: f = [f[0], f[1], f[2]]
            fs.append(f)
    dur = p.get("duro", False); agrega(vs, fs, p["m"], p.get("tag", ""), not dur)
def prisma(p):
    n = len(p["pts"]); vs = [gb(x, p["y0"], z) for x, z in p["pts"]] + [gb(x, p["y0"] + p["h"], z) for x, z in p["pts"]]
    ar = sum(p["pts"][k][0] * p["pts"][(k + 1) % n][1] - p["pts"][(k + 1) % n][0] * p["pts"][k][1] for k in range(n))
    fs = [[k, (k + 1) % n, (k + 1) % n + n, k + n] for k in range(n)] + [list(range(n))[::-1], list(range(n, 2 * n))]
    if ar > 0: fs = [f[::-1] for f in fs]
    agrega(vs, fs, p["m"], p.get("tag", ""), False)
def malla(p):
    vs = [gb(*q) for q in p["v"]]; m = p["m"]; uvs = None
    if p.get("marca"): m += "#marca_" + hashlib.md5((p["marca"] + "%.1f" % p.get("prop", 2.4)).encode()).hexdigest()[:12]; uvs = [[p["uv"][i] for i in f] for f in p["f"]]
    if p.get("dib"): m = "dib#dib_" + p["dib"]; uvs = [[p["uv"][i] for i in f] for f in p["f"]]          # malla con su propia imagen (autos)
    agrega(vs, p["f"], m, p.get("tag", ""), bool(p.get("suave")), uvs)
def clave_texto(p): return hashlib.md5("|".join([p["texto"], p.get("sub", "") or "", p["m"], p.get("tinta", ""), "%.2f" % (p["t"][0] / max(p["t"][1], 0.01) if p["s"] != "pintado" else p["t"][0] / p["t"][2])]).encode()).hexdigest()[:12]
def pintado(p):
    (x, z), (w, _, d) = p["c"], p["t"]; M = rot3(p); c = gb(x, p["y0"] - (0.0033 if MODO.startswith("foto") else 0.0), z)      # en las fotos va casi al ras: a 4 mm se le veía la sombra del borde
    agrega([M @ Vector((sx * w / 2, sy * d / 2, 0)) + c for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [[0, 1, 2, 3]], p["m"] + "#pint_" + clave_texto(p) + "@" + piso_debajo(x, z, p["y0"]), "piso_pintado", False, [[(0, 0), (1, 0), (1, 1), (0, 1)]])
def piso_debajo(x, z, y):
    b = [f for f in S["pisos"] if f["x"] <= x <= f["x"] + f["w"] and f["z"] <= z <= f["z"] + f["d"] and abs(f["y"] - y) < 0.3]
    return b[-1]["m"] if b else "asfalto"
ZID = {z["id"]: k for k, z in enumerate(ZONAS)}; ESC_ = -1
def zona_fija(p): e = p.get("zona_esc") or p.get("esc"); return ZID.get(e, -1) if isinstance(e, str) else -1       # piezas que van a una zona por nombre
glbs = []
if MODO.startswith("foto"):                                             # los paños que se rompen los dibuja el juego: en la foto van de vidrio de verdad («vidrios» del mapa)
    S["partes"] += [{"s": "box", "c": q["c"], "y0": q["y0"], "t": [q["t"][0], q["t"][1], 0.02], "rot": q["rot"], "m": "vidrio_pano", "tag": "pano"} for q in S.get("vidrios", [])]
def despegar(P, paso=0.0003):
    """Dos caras en el mismo plano y mirando al mismo lado salen negras (cada una le hace sombra a la otra): se separan de a 0,3 mm. Crece la pieza, así no quedan rendijas."""
    from collections import defaultdict
    from mathutils import Vector as V3
    D = defaultdict(list); B = [p for p in P if p["s"] == "box" and not p.get("invis")]; nivel = {}; tocados = 0
    for i, p in enumerate(B):
        M = rot3(p); w, h, d = p["t"]; c = gb(p["c"][0], p["y0"] + h / 2, p["c"][1]); e = [M @ V3(q) for q in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]; m = (w / 2, d / 2, h / 2); vs = [c + e[0] * (a * m[0]) + e[1] * (b * m[1]) + e[2] * (k * m[2]) for a in (-1, 1) for b in (-1, 1) for k in (-1, 1)]
        lo = [min(v[k] for v in vs) for k in range(3)]; hi = [max(v[k] for v in vs) for k in range(3)]; usados = set(); mias = []
        for k in range(3):
            for g in (-1, 1):
                n = e[k] * g; q = n.dot(c) + m[k]; cl = tuple(round(x * 50) for x in n); n0 = round(q * 1000)
                for j in (n0 - 1, n0, n0 + 1):
                    for (q2, l2, h2, i2) in D[cl, j]:
                        if abs(q - q2) < 0.0008 and all(min(hi[x], h2[x]) - max(lo[x], l2[x]) > -0.0005 for x in range(3)) and sum(min(hi[x], h2[x]) - max(lo[x], l2[x]) > 0.002 for x in range(3)) >= 2 - (max(abs(x) for x in n) < 0.999): usados.add(nivel[i2])
                mias.append((cl, n0, q))
        nv = next(x for x in range(99) if x not in usados); nivel[i] = nv; tocados += nv > 0
        for cl, n0, q in mias: D[cl, n0].append((q, lo, hi, i))
    for i, p in enumerate(B):
        g = nivel[i] * paso
        if g: p["t"] = [x + 2 * g for x in p["t"]]; p["y0"] -= g
    print("despegar: %d de %d cajas, hasta %d niveles" % (tocados, len(B), max(nivel.values(), default=0)), flush=True)
if LINDO: despegar(S["partes"])
for p in S["partes"]:
    if p.get("invis"): continue
    s = p["s"]; ESC_ = zona_fija(p)
    if s == "glb": glbs.append(p)
    elif s == "box": caja(p)
    elif s == "cartel": caja(dict(p, t=[p["t"][0], p["t"][1], max(p["t"][2], 0.012)]), p["m"] + "#txt_" + clave_texto(p), True)
    elif s == "pintado": pintado(p)
    elif s == "dib": dibujo(p)
    elif s == "cyl": cilindro(p)
    elif s == "sph": esfera(p)
    elif s == "seg": tubo(gb(*p["a"]), gb(*p["b"]), p["d"], p["m"], p.get("tag", ""), cuadrada=p.get("q", False))
    elif s == "torno": torno(p)
    elif s == "prisma": prisma(p)
    elif s == "malla": malla(p)
    else: raise SystemExit("forma desconocida " + s)
ESC_ = -1
for f in S["pisos"]:
    if f.get("invis"): continue
    e = 0.012; caja({"c": [f["x"] + f["w"] / 2, f["z"] + f["d"] / 2], "y0": f["y"] - e, "t": [f["w"], e, f["d"]], "m": f["m"], "tag": "piso"})

# ================================================================== MATERIALES
_imgs, _mats, _prom = {}, {}, {}
def _img(ruta, color):
    if not os.path.exists(ruta): return None
    if ruta not in _imgs: im = bpy.data.images.load(ruta); im.colorspace_settings.name = "sRGB" if color else "Non-Color"; _imgs[ruta] = im
    return _imgs[ruta]
def _tex(t, k, color):
    for b in (os.path.join(REC, "tex"), os.path.join(AQUI, "..", "hacienda", "tex")):
        im = _img(os.path.join(b, t, k + ".jpg"), color)
        if im: return im
FILTRA = float(S.get("filtrar", 0)) * float(os.environ.get("PPM_K", "1")) if MODO not in ("cielo", "revisar") and not MODO.startswith("foto") else 0.0      # px por metro del horneado: Cycles lee la textura en un punto por píxel, así que lo más fino que un píxel (juntas de azulejo) sale en rayas
def _fina(im, esc, color):
    """La textura promediada (en luz lineal) a la resolución a la que se va a hornear."""
    n = 2 ** int(round(math.log2(max(16.0, esc * FILTRA * 1.5)))); a0 = im.size[0]
    if a0 != im.size[1] or a0 % n or n >= a0: return im
    k = im.name + "|%d" % n
    if k not in _imgs:
        a = np.empty(a0 * a0 * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(a0, a0, 4)
        if color: a = np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92)
        f = a0 // n; a = a.reshape(n, f, n, f, 4).mean((1, 3))
        if color: a = np.where(a > 0.0031308, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - 0.055, a * 12.92)
        a[..., 3] = 1.0; q = bpy.data.images.new(k, n, n, alpha=False); q.colorspace_settings.name = "sRGB" if color else "Non-Color"; q.pixels.foreach_set(a.astype(np.float32).ravel()); q.update(); q.pack(); _imgs[k] = q
    return _imgs[k]
def promedio(im):
    if im.name not in _prom:
        a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(-1, 4)[::37, :3]
        _prom[im.name] = np.where(a > 0.04045, ((a + 0.055) / 1.055) ** 2.4, a / 12.92).mean(0)
    return _prom[im.name]
def _mezcla(nt, tipo, a, b, fac=1.0):
    n = nt.nodes.new("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = tipo; n.inputs[0].default_value = fac if isinstance(fac, float) else 1.0
    if not isinstance(fac, float): nt.links.new(fac, n.inputs[0])
    for i, q in ((6, a), (7, b)):
        if isinstance(q, tuple): n.inputs[i].default_value = q
        else: nt.links.new(q, n.inputs[i])
    return n.outputs[2]
def _lineas(nt, col):
    """Líneas del juego: oscurece las aristas (normal redondeada contra la verdadera)."""
    if LINEAS <= 0: return col
    bv = nt.nodes.new("ShaderNodeBevel"); bv.samples = 6; bv.inputs["Radius"].default_value = 0.018; geo = nt.nodes.new("ShaderNodeNewGeometry"); dp = nt.nodes.new("ShaderNodeVectorMath"); dp.operation = "DOT_PRODUCT"
    nt.links.new(bv.outputs["Normal"], dp.inputs[0]); nt.links.new(geo.outputs["Normal"], dp.inputs[1]); mr = nt.nodes.new("ShaderNodeMapRange")
    for k, v in (("From Min", 0.80), ("From Max", 0.97), ("To Min", 1.0 - LINEAS), ("To Max", 1.0)): mr.inputs[k].default_value = v
    nt.links.new(dp.outputs["Value"], mr.inputs["Value"]); cv = nt.nodes.new("ShaderNodeCombineColor")
    for k in range(3): nt.links.new(mr.outputs[0], cv.inputs[k])
    return _mezcla(nt, "MULTIPLY", col, cv.outputs[0])
def _mugre(nt, col, k=0.35):
    tc = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.6; nz.inputs["Detail"].default_value = 8.0; nz.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.42; cr.color_ramp.elements[1].position = 0.72; cr.color_ramp.elements[1].color = (0.42, 0.37, 0.32, 1)
    nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"]); return _mezcla(nt, "MULTIPLY", col, cr.outputs["Color"], float(k))
def base_textura(nt, name, bs):
    tex, tint, esc, rough, metal, con = T[name]
    if FILTRA and tex == "long_white_tiles": esc *= 2.0
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); mp.inputs["Scale"].default_value = (1 / esc,) * 3
    def tx(k, color):
        im = _tex(tex, k, color)
        if im is None: return None
        if FILTRA: im = _fina(im, esc, color)
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = im; n.projection = "BOX"; n.projection_blend = 0.25; nt.links.new(mp.outputs[0], n.inputs["Vector"]); return n
    td, ta, tn = tx("diff", True), tx("arm", False), tx("nor", False); t = lin(tint); col = (*t, 1.0)
    if td:
        pr = promedio(td.image); g = tuple(min(12.0, t[k] / max(float(pr[k]), 0.004)) for k in range(3)); q = _mezcla(nt, "MULTIPLY", td.outputs["Color"], (*g, 1.0)); col = _mezcla(nt, "MIX", (*t, 1.0), q, float(min(con, 1.0)))
        if con > 1.0: col = _mezcla(nt, "OVERLAY", col, td.outputs["Color"], float(con - 1.0))
    if ta:
        sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(ta.outputs["Color"], sp.inputs[0]); col = _mezcla(nt, "MULTIPLY", col, sp.outputs["Red"], 0.5)
    if tn: nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = 0.8; nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
    bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = metal; return _mugre(nt, col, 0.42)
def mat(name):
    if name in _mats: return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); bs = nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"]); _mats[name] = m
    base, _, extra = name.partition("#")
    if base == "agua":
        bs.inputs["Base Color"].default_value = (*lin(S.get("agua_color", [0.05, 0.16, 0.19])), 1); bs.inputs["Roughness"].default_value = 0.12; nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.9; bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.35
        tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], nz.inputs["Vector"]); nt.links.new(nz.outputs["Fac"], bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], bs.inputs["Normal"]); return m
    if base == "vidrio_pano":
        nt.nodes.remove(bs); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (0.84, 0.94, 0.93, 1); gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.04; gl.inputs["Color"].default_value = (0.85, 0.95, 0.95, 1); fr = nt.nodes.new("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.5; mx = nt.nodes.new("ShaderNodeMixShader")
        ge = nt.nodes.new("ShaderNodeNewGeometry"); re_ = nt.nodes.new("ShaderNodeMath"); re_.operation = "MULTIPLY"; af = nt.nodes.new("ShaderNodeMath"); af.operation = "SUBTRACT"; af.inputs[0].default_value = 1.0      # refleja sólo la cara de entrada: de adentro el rayo quedaba encerrado (paños negros)
        nt.links.new(ge.outputs["Backfacing"], af.inputs[1]); nt.links.new(fr.outputs[0], re_.inputs[0]); nt.links.new(af.outputs[0], re_.inputs[1]); nt.links.new(re_.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"]); return m
    if base in VIDRIOS:
        bs.inputs["Base Color"].default_value = (0.85, 0.95, 1.0, 1); bs.inputs["Roughness"].default_value = 0.05; bs.inputs["Transmission Weight"].default_value = 1.0; bs.inputs["IOR"].default_value = 1.05
        lp = nt.nodes.new("ShaderNodeLightPath"); tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (0.86, 0.92, 0.94, 1); mx = nt.nodes.new("ShaderNodeMixShader"); su = nt.nodes.new("ShaderNodeMath"); su.operation = "MAXIMUM"      # el sol y los rebotes atraviesan el vidrio
        nt.links.new(lp.outputs["Is Shadow Ray"], su.inputs[0]); nt.links.new(lp.outputs["Is Diffuse Ray"], su.inputs[1]); nt.links.new(su.outputs[0], mx.inputs[0]); nt.links.new(bs.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs["Surface"]); return m
    if base in EMI:
        c, f = EMI[base]; bs.inputs["Base Color"].default_value = (*lin(c), 1); bs.inputs["Emission Color"].default_value = (*lin(c), 1); bs.inputs["Emission Strength"].default_value = f; return m
    uvn = None
    if extra.startswith("dib_"):                           # dibujo pegado: la imagen manda; las pantallas además brillan (siguen prendidas con la luz cortada)
        assert os.path.exists(os.path.join(REC, "dibujos", extra[4:] + ".png")), "Error: falta el dibujo " + extra[4:]      # sin la imagen saldría magenta
        em = dib_info(extra[4:])[3]; im = _img(os.path.join(REC, "dibujos", extra[4:] + ".png"), True); uvm = nt.nodes.new("ShaderNodeUVMap"); uvm.uv_map = "UVMap"; tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = im; tn.extension = "EXTEND"
        nt.links.new(uvm.outputs[0], tn.inputs["Vector"]); bs.inputs["Roughness"].default_value = 0.6
        if em: nt.links.new(tn.outputs["Color"], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = em; bs.inputs["Base Color"].default_value = (0.02, 0.02, 0.02, 1)
        else: nt.links.new(_mugre(nt, tn.outputs["Color"], 0.15), bs.inputs["Base Color"])
        return m
    if extra:
        k = extra.partition("@")[0]; im = _img(os.path.join(REC, "textos", (k if k.startswith("marca") else k.split("_")[1]) + ".png"), k.startswith("txt"))
        uvm = nt.nodes.new("ShaderNodeUVMap"); uvm.uv_map = "UVMap"; uvn = nt.nodes.new("ShaderNodeTexImage"); uvn.image = im; uvn.extension = "EXTEND"; nt.links.new(uvm.outputs[0], uvn.inputs["Vector"])
    if extra.startswith("txt"):
        col = _mugre(nt, uvn.outputs["Color"], 0.2); bs.inputs["Roughness"].default_value = 0.5; f = EMI_CARTEL.get(base, 0.0)
        if f: nt.links.new(uvn.outputs["Color"], bs.inputs["Emission Color"]); bs.inputs["Emission Strength"].default_value = f
        nt.links.new(_lineas(nt, col), bs.inputs["Base Color"]); return m
    if extra.startswith("pint"): base, pint = extra.partition("@")[2], base
    if base in T:
        col = base_textura(nt, base, bs)
        if base in GRILLA:                                 # placas de cielorraso, alfombra o piso: la junta y el tono de cada una van en el color, sin geometría
            la, ju, osc_, var = GRILLA[base]; br = nt.nodes.new("ShaderNodeTexBrick"); br.offset = 0.0; br.squash = 1.0; tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], br.inputs["Vector"])
            for k_, v_ in (("Color1", (1, 1, 1, 1)), ("Color2", (var, var, var, 1)), ("Mortar", (osc_, osc_, osc_, 1)), ("Scale", 1.0), ("Mortar Size", ju / 2), ("Mortar Smooth", 0.0), ("Bias", 0.0), ("Brick Width", la), ("Row Height", la)): br.inputs[k_].default_value = v_
            col = _mezcla(nt, "MULTIPLY", col, br.outputs["Color"])
    else:
        c = COL.get(base, CARTEL[base][0] if base in CARTEL else (0.5, 0.5, 0.5)); col = _mugre(nt, (*lin(c), 1.0), 0.3); met = base.startswith(("acero", "cobre", "oro")) or base == "metal_negro"
        bs.inputs["Metallic"].default_value = 0.55 if met else 0.0; bs.inputs["Roughness"].default_value = 0.35 if met else 0.5
        if base.startswith("vidrio_"): bs.inputs["Roughness"].default_value = 0.08; bs.inputs["Coat Weight"].default_value = 0.6
    if extra:                                              # pintura gastada sobre la chapa o el piso
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 9.0; nz.inputs["Detail"].default_value = 6.0; tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.34; mr.inputs["From Max"].default_value = 0.5; nt.links.new(nz.outputs["Fac"], mr.inputs["Value"]); mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
        nt.links.new(mr.outputs[0], mu.inputs[0]); nt.links.new(uvn.outputs["Color"], mu.inputs[1]); col = _mezcla(nt, "MIX", col, (*lin(COL[pint] if extra.startswith("pint") else COL["pintura_blanca"]), 1.0), mu.outputs[0])
    if LINDO:
        rg = bs.inputs["Roughness"]
        if rg.default_value <= 0.7: rg.default_value = max(0.06, rg.default_value * 0.55)
        if rg.default_value < 0.27: bs.inputs["Coat Weight"].default_value = 0.35; bs.inputs["Coat Roughness"].default_value = 0.06
        bi = nt.nodes.new("ShaderNodeBevel"); bi.samples = 5; bi.inputs["Radius"].default_value = LINDO; ni_ = bs.inputs["Normal"]
        if ni_.is_linked: nt.links.new(ni_.links[0].from_socket, bi.inputs["Normal"])
        nt.links.new(bi.outputs["Normal"], ni_)
    nt.links.new(_lineas(nt, col), bs.inputs["Base Color"]); return m

me = bpy.data.meshes.new("mapa"); me.from_pydata(V, [], F); me.update()
for n in MATS: me.materials.append(mat(n))
me.polygons.foreach_set("material_index", FM); me.polygons.foreach_set("use_smooth", FS)
uvl = me.uv_layers.new(name="UVMap"); uv = np.zeros((len(me.loops), 2), np.float32); k = 0
for f, u in zip(F, FU):
    if u: uv[k:k + len(f)] = u
    k += len(f)
uvl.data.foreach_set("uv", uv.ravel())
for nombre, datos in (("casco", FC), ("tag", FT), ("zfija", FE)): a = me.attributes.new(nombre, "INT", "FACE"); a.data.foreach_set("value", datos)
tidx("modelo"); OB = bpy.data.objects.new("mapa", me); sc.collection.objects.link(OB)

# cortar el casco en los límites de las zonas (y en cuadros de 6 m lo muy grande: así lo lejano y lo tapado se descarta por partes)
bm = bmesh.new(); bm.from_mesh(me); lc = bm.faces.layers.int["casco"]
def cortar(eje, u, grandes=False):
    co, no = ((u, 0, 0), (1, 0, 0)) if eje == 0 else ((0, u, 0), (0, 1, 0)) if eje == 1 else ((0, 0, u), (0, 0, 1)); cf = []
    for f in bm.faces:
        if not f[lc]: continue
        q = [v.co[eje] for v in f.verts]
        if min(q) < u - 0.02 and max(q) > u + 0.02 and (not grandes or max(q) - min(q) > 9.0): cf.append(f)
    if cf: bmesh.ops.bisect_plane(bm, geom=list({e for f in cf for e in f.edges}) + list({v for f in cf for v in f.verts}) + cf, plane_co=co, plane_no=no)
zj = [z for z in ZONAS if not z.get("esc")]
for x in sorted({round(v, 3) for z in zj for v in (z["rect"][0], z["rect"][2])}): cortar(0, x)
for z in sorted({round(v, 3) for q in zj for v in (q["rect"][1], q["rect"][3])}): cortar(1, -z)
bb = [min(v.co[k] for v in bm.verts) for k in range(3)] + [max(v.co[k] for v in bm.verts) for k in range(3)]
for eje in range(3):
    u = math.floor(bb[eje] / 6.0) * 6.0
    while u < bb[eje + 3]: cortar(eje, u, True); u += 6.0
bm.to_mesh(me); bm.free()

# modelos reales
if glbs:
    f = os.path.join(REC, "modelos.blend")
    with bpy.data.libraries.load(f) as (de, a): a.meshes = [n for n in de.meshes if n.startswith("M_") and n[2:] in {p["modelo"] for p in glbs}]
    MM = {q.name[2:]: q for q in a.meshes}; obs = []; ti = TIDX["modelo"]
    for q in MM.values():
        at = q.attributes.new("tag", "INT", "FACE"); at.data.foreach_set("value", [ti] * len(q.polygons)); at = q.attributes.new("zfija", "INT", "FACE"); at.data.foreach_set("value", [-1] * len(q.polygons))
        for mt in q.materials:
            if mt and mt.use_nodes:
                mt.use_backface_culling = False; b = next((n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if b and b.inputs["Metallic"].is_linked is False: b.inputs["Metallic"].default_value = min(b.inputs["Metallic"].default_value, 0.6)
    for p in glbs:
        o = bpy.data.objects.new("g", MM[p["modelo"]].copy()); e = p.get("esc", 1.0); R = rot3(p).to_4x4(); o.matrix_world = Matrix.Translation(gb(p["c"][0], p["y0"], p["c"][1])) @ R @ Matrix.Scale(e if isinstance(e, (int, float)) else 1.0, 4); sc.collection.objects.link(o); obs.append(o)
        if zona_fija(p) >= 0: o.data.attributes["zfija"].data.foreach_set("value", [zona_fija(p)] * len(o.data.polygons))
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action="DESELECT")
    for o in obs: o.select_set(True)
    OB.select_set(True); bpy.context.view_layer.objects.active = OB; bpy.ops.object.join()
OB = bpy.context.view_layer.objects.active or OB; me = OB.data; NM = [m.name if m else "" for m in me.materials]
print("caras", len(me.polygons), "· materiales", len(NM), "· modelos", len(glbs), "· %.0f s" % (time.time() - T0))

if MODO == "malla":                                        # para el visor de Godot (tools/mapas/visor.py del juego): la misma geometría que se hornea, por material, sin renderizar
    me.calc_loop_triangles(); nt_ = len(me.loop_triangles); lo = np.empty(nt_ * 3, np.int32); me.loop_triangles.foreach_get("loops", lo); vi = np.empty(nt_ * 3, np.int32); me.loop_triangles.foreach_get("vertices", vi); mt_ = np.empty(nt_, np.int32); me.loop_triangles.foreach_get("material_index", mt_)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); uv_ = np.zeros(len(me.loops) * 2, np.float32); ("UVMap" in me.uv_layers) and me.uv_layers["UVMap"].data.foreach_get("uv", uv_); uv_ = uv_.reshape(-1, 2)
    P3 = co[vi][:, [0, 2, 1]] * np.array([1, 1, -1], np.float32); U2 = uv_[lo]; U2[:, 1] = 1 - U2[:, 1]; mats = []; W_ = []
    def color_de(i, n):
        b_, _, x_ = n.partition("#")
        if x_.startswith("dib_"): return [1, 1, 1], os.path.join(REC, "dibujos", x_[4:] + ".png"), dib_info(x_[4:])[3]
        if x_.startswith("txt"): return [1, 1, 1], os.path.join(REC, "textos", x_.split("_")[1] + ".png"), EMI_CARTEL.get(b_, 0.0)
        if x_.startswith("pint"): return list(COL["pintura_blanca"]), "", 0.0
        if b_ in EMI: return list(EMI[b_][0]), "", 1.2
        if b_ in T: return list(T[b_][1]), "", 0.0
        if b_ in VIDRIOS: return [0.5, 0.6, 0.65], "", 0.0
        if b_ in COL: return list(COL[b_]), "", 0.0
        m_ = me.materials[i]; tx_ = next((q.image for q in m_.node_tree.nodes if q.type == "TEX_IMAGE" and q.image and q.image.colorspace_settings.name == "sRGB"), None) if m_ and m_.use_nodes else None
        if tx_: a_ = np.empty(tx_.size[0] * tx_.size[1] * 4, np.float32); tx_.pixels.foreach_get(a_); a_ = a_.reshape(-1, 4)[::53]; return [float(v) for v in a_[a_[:, 3] > 0.5, :3].mean(0)], "", 0.0
        return [0.5, 0.5, 0.5], "", 0.0
    for i, n in enumerate(NM):
        s_ = np.nonzero(mt_ == i)[0]
        if len(s_) == 0 or n in VIDRIOS: continue
        k_ = (s_[:, None] * 3 + np.arange(3)).ravel(); c_, t_, e_ = color_de(i, n); mats.append({"n": n, "tri": int(len(s_)), "c": c_, "tex": t_, "em": e_, "grilla": GRILLA.get(n, [0])[0]}); W_.append(np.concatenate([P3[k_], U2[k_]], 1).astype(np.float32).ravel())
    np.concatenate(W_).tofile(os.path.join(OUT, S["id"] + ".bin")); json.dump({"mats": mats, "luces": S["luces"], "ambientes": S["ambientes"], "fotos": S["fotos"], "tri": int(nt_)}, open(os.path.join(OUT, S["id"] + ".json"), "w")); print("LISTO malla", nt_, "triángulos · %.0f s" % (time.time() - T0)); sys.exit(0)

# ================================================================== LUZ
def exposicion(): return float(os.environ.get("EXPOSICION", str(S.get("expo", 0.0))))
def hay(k): return S.get(k)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; SOL = S.get("sol"); C = S.get("cielo")
def dir_sol(az, alt): a, b = math.radians(az), math.radians(alt); return gb(math.sin(a) * math.cos(b), math.sin(b), -math.cos(a) * math.cos(b))      # hacia el sol: 0 = norte, 90 = este
if C:
    im = bpy.data.images.load(os.path.join(REC, "hdri", C["hdri"] + ".hdr")); W_, H_ = im.size; a = np.empty(W_ * H_ * 4, np.float32); im.pixels.foreach_get(a); L = a.reshape(H_, W_, 4)[:, :, :3].sum(2); j, i = np.unravel_index(L.argmax(), L.shape)
    fih = (0.5 - (i + 0.5) / W_) * 2 * math.pi; alth = ((j + 0.5) / H_ - 0.5) * 180.0; d = dir_sol(C["azimut"], 0); giro = fih - math.atan2(d.y, d.x)
    print("cielo", C["hdri"], "sol a %.1f° de altura en la foto" % alth, "brillo máx", round(float(L.max() / 3), 1), "medio", round(float(L.mean() / 3), 3))
    et = nt.nodes.new("ShaderNodeTexEnvironment"); et.image = im; mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, giro); tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], et.inputs["Vector"])
    vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = "MINIMUM"; vm.inputs[1].default_value = (C.get("tope", 6.0),) * 3; nt.links.new(et.outputs["Color"], vm.inputs[0]); ti = C.get("tinte", [1, 1, 1]); mu = nt.nodes.new("ShaderNodeVectorMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = tuple(ti)
    nt.links.new(vm.outputs[0], mu.inputs[0]); nt.links.new(mu.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = C.get("fuerza", 1.0)
else: bg.inputs[0].default_value = (*S.get("ambiente_color", [0.004, 0.006, 0.012]), 1); bg.inputs[1].default_value = 1.0
if SOL and MODO != "cielo":
    ld = bpy.data.lights.new("sol", "SUN"); ld.energy = SOL["e"]; ld.color = tuple(SOL["color"]); ld.angle = math.radians(SOL.get("tam", 1.0)); lo = bpy.data.objects.new("sol", ld); sc.collection.objects.link(lo); lo.rotation_euler = (-dir_sol(SOL["az"], SOL["alt"])).to_track_quat("-Z", "Y").to_euler()
LK = float(S.get("luz_k", 1.0))
# relleno: luz ambiente pareja con oclusión (sólo entra donde hay aire alrededor). Nada queda negro: el que está en la sombra se tiene que poder ver.
RELLENO = float(os.environ.get("RELLENO", str(S.get("relleno", 0.18)))) * float(os.environ.get("RELLENO_K", "1"))
if RELLENO > 0: sc.cycles.use_fast_gi = True; sc.cycles.fast_gi_method = "ADD"; w.light_settings.ao_factor = RELLENO; w.light_settings.distance = 2.5
for i, l in enumerate(S["luces"]):
    (x, z), y = l["c"], l["y"]; t = l["tipo"]
    if t == "panel": ld = bpy.data.lights.new("l%d" % i, "AREA"); ld.shape = "RECTANGLE"; g = l.get("largo", 1.2); ld.size, ld.size_y = (g, 0.25) if l.get("eje", "x") == "x" else (0.25, g)
    elif t == "spot": ld = bpy.data.lights.new("l%d" % i, "SPOT"); ld.spot_size = math.radians(l.get("cono", 90)); ld.spot_blend = 0.4; ld.shadow_soft_size = 0.12
    else: ld = bpy.data.lights.new("l%d" % i, "POINT"); ld.shadow_soft_size = l.get("radio", 0.1)
    ld.energy = float(l["e"]) * LK; ld.color = tuple(l["color"]); lo = bpy.data.objects.new(ld.name, ld); sc.collection.objects.link(lo); lo.location = gb(x, y, z)
    if t == "panel": lf = bpy.data.lights.new("r%d" % i, "POINT"); lf.energy = ld.energy * 0.16; lf.color = ld.color; lf.shadow_soft_size = 0.3; lq = bpy.data.objects.new(lf.name, lf); sc.collection.objects.link(lq); lq.location = gb(x, y - 0.55, z)      # el tubo también alumbra para arriba y a los costados
    if l.get("a"): lo.rotation_euler = (gb(*l["a"]) - lo.location).to_track_quat("-Z", "Y").to_euler()
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS; cy.use_adaptive_sampling = False; cy.use_denoising = False; cy.max_bounces = int(S.get("rebotes", 6)); cy.diffuse_bounces = int(S.get("rebotes", 4)); cy.glossy_bounces = 4 if LINDO else 2; cy.transmission_bounces = 4; cy.sample_clamp_indirect = 5; cy.seed = 1234; cy.use_light_tree = True
sc.view_settings.view_transform = "AgX"
for lk in ([S["look"]] if S.get("look") else []) + ["AgX - Medium High Contrast", "Medium High Contrast"]:
    try: sc.view_settings.look = lk; break
    except Exception: pass
sc.view_settings.exposure = exposicion(); sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"

if MODO == "cielo":
    OB.hide_render = True
    for o in sc.objects:
        if o.type == "LIGHT": o.hide_render = True
    cam = bpy.data.cameras.new("c"); cam.type = "PANO"
    try: cam.panorama_type = "EQUIRECTANGULAR"
    except Exception: cam.cycles.panorama_type = "EQUIRECTANGULAR"
    co = bpy.data.objects.new("c", cam); sc.collection.objects.link(co); sc.camera = co; co.rotation_euler = (math.radians(90), 0, 0); sc.render.resolution_x, sc.render.resolution_y = 4096, 2048; cy.samples = 8; sc.render.filepath = os.path.join(OUT, "cielo.png"); bpy.ops.render.render(write_still=True); print("LISTO cielo"); sys.exit(0)
if MODO.startswith("foto"):
    q = MODO.split(":"); fo = next(f for f in S["fotos"] if f["n"] == q[1]); an = int(q[2]) if len(q) > 2 else 960
    cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co; co.location = gb(*fo["cam"]); co.rotation_euler = (gb(*fo["mira"]) - co.location).to_track_quat("-Z", "Y").to_euler(); cam.lens = fo.get("lente", 20); cam.clip_end = 1000
    # lo que en el juego dibuja un shader liviano, en la foto va en malla: cascadas y llama
    def mat_foto(n, col, em, esc_, umbral):
        m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = t.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = 0.35; b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = em
        uv = t.nodes.new("ShaderNodeUVMap"); mp = t.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = esc_; no = t.nodes.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 4; no.inputs["Detail"].default_value = 6; cr = t.nodes.new("ShaderNodeMapRange"); cr.inputs[1].default_value, cr.inputs[2].default_value = umbral
        t.links.new(uv.outputs[0], mp.inputs[0]); t.links.new(mp.outputs[0], no.inputs["Vector"]); t.links.new(no.outputs["Fac"], cr.inputs[0]); t.links.new(cr.outputs[0], b.inputs["Alpha"]); return m
    for n_, c in enumerate(S.get("caidas_agua", [])):
        me_ = bpy.data.meshes.new("caida%d" % n_); N_ = 24; vs = []; H_c = c["y"] - c["abajo"]
        for i in range(N_ + 1): t_ = i / N_; yy = c["y"] - H_c * t_; zz = c["z"] + 0.15 + c["sale"] * math.sqrt(t_); e_ = 0.25 * t_; vs += [gb(c["x0"] - e_, yy, zz), gb(c["x1"] + e_, yy, zz)]
        me_.from_pydata(vs, [], [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(N_)]); ul = me_.uv_layers.new(name="UVMap"); 
        for pl in me_.polygons:
            for li in pl.loop_indices: vi = me_.loops[li].vertex_index; ul.data[li].uv = ((vi % 2) * (c["x1"] - c["x0"]) / 3.0, (vi // 2) / N_)
        me_.materials.append(mat_foto("caida", (0.86, 0.94, 0.97), 0.05, (3.0, 0.45, 1), (0.30, 0.62))); sc.collection.objects.link(bpy.data.objects.new("caida", me_))
        for k_ in range(26): e_ = bpy.data.meshes.new("esp"); b_ = bmesh.new(); bmesh.ops.create_icosphere(b_, subdivisions=2, radius=0.16 + 0.22 * ((k_ * 37) % 10) / 10); b_.to_mesh(e_); b_.free(); e_.materials.append(mat_foto("espuma", (0.95, 0.98, 1.0), 0.0, (2, 2, 2), (0.2, 0.9)) if k_ == 0 else bpy.data.materials["espuma"]); oe = bpy.data.objects.new("esp", e_); oe.location = gb(c["x0"] + (c["x1"] - c["x0"]) * ((k_ * 61) % 26) / 25, c["abajo"] + 0.02, c["z"] + c["sale"] + 0.1 + 0.9 * ((k_ * 17) % 11) / 11 - 0.4); oe.scale = (1, 1, 0.35); sc.collection.objects.link(oe)
    if S.get("llama"):
        x_, y_, z_ = S["llama"]; b_ = bmesh.new(); bmesh.ops.create_uvsphere(b_, u_segments=24, v_segments=16, radius=1.0)
        for v_ in b_.verts: t_ = (v_.co.z + 1) / 2; k_ = math.sin(math.pi * min(1, t_ * 1.15) ** 0.6) if t_ < 0.87 else 0.25 * (1 - t_) / 0.13; a_ = math.atan2(v_.co.y, v_.co.x); rr = 1.05 * k_ * (1 + 0.25 * math.sin(3 * a_ + 5 * t_)); v_.co = (rr * math.cos(a_) + 1.6 * t_ * t_, rr * math.sin(a_), 5.2 * t_)
        e_ = bpy.data.meshes.new("llama"); b_.to_mesh(e_); b_.free(); ml = bpy.data.materials.new("llama"); ml.use_nodes = True; bl = ml.node_tree.nodes["Principled BSDF"]; bl.inputs["Emission Color"].default_value = (1.0, 0.36, 0.06, 1); bl.inputs["Emission Strength"].default_value = 9; bl.inputs["Base Color"].default_value = (0, 0, 0, 1); e_.materials.append(ml); oe = bpy.data.objects.new("llama", e_); oe.location = gb(x_, y_, z_); sc.collection.objects.link(oe)
    if fo.get("niebla") and not os.environ.get("BOSQUEJO"):                     # neblina de noche: hace visible el haz del reflector y separa los planos
        b_ = bmesh.new(); bmesh.ops.create_cube(b_, size=1.0); e_ = bpy.data.meshes.new("niebla"); b_.to_mesh(e_); b_.free(); on_ = bpy.data.objects.new("niebla", e_); on_.scale = (420, 420, 190); on_.location = (0, 0, 90); sc.collection.objects.link(on_)
        mn = bpy.data.materials.new("niebla"); mn.use_nodes = True; tn = mn.node_tree; [tn.nodes.remove(q_) for q_ in list(tn.nodes)]; o_ = tn.nodes.new("ShaderNodeOutputMaterial"); vs_ = tn.nodes.new("ShaderNodeVolumeScatter"); vs_.inputs["Density"].default_value = fo["niebla"]; vs_.inputs["Color"].default_value = (0.75, 0.82, 1.0, 1); vs_.inputs["Anisotropy"].default_value = 0.45
        tn.links.new(vs_.outputs[0], o_.inputs["Volume"]); e_.materials.append(mn); cy.volume_bounces = 0; cy.volume_step_rate = 4; cy.volume_max_steps = 64
    if fo.get("foco"): cam.dof.use_dof = True; cam.dof.focus_distance = fo["foco"]; cam.dof.aperture_fstop = fo.get("f", 2.8)
    if os.environ.get("BOSQUEJO"):                                      # control rápido de formas en la compu (visor de Blender, sin Cycles)
        for m_ in bpy.data.materials:
            q_ = m_.name.split("#")[0]; h_ = sum(ord(c_) * (7 * k_ + 3) for k_, c_ in enumerate(q_)) % 97 / 97.0; m_.diffuse_color = (0.35 + 0.5 * h_, 0.4 + 0.45 * ((h_ * 7) % 1), 0.4 + 0.45 * ((h_ * 13) % 1), 1)
        sc.render.engine = "BLENDER_WORKBENCH"; sh_ = sc.display.shading; sh_.light = "STUDIO"; sh_.color_type = "MATERIAL"; sh_.show_cavity = True; sh_.show_shadows = True; sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = 0
        sc.render.resolution_x = an; sc.render.resolution_y = int(an * 9 / 16); sc.render.filepath = os.path.join(OUT, "bosquejo_%s_%s.png" % (S["id"], fo["n"])); bpy.ops.render.render(write_still=True); sys.exit(0)
    if fo.get("pano"):                                                  # panorámica de 360° recortada en altura (±pano grados): lo que se ve por las ventanas
        g_ = math.radians(fo["pano"]); cam.type = "PANO"; q_ = cam if hasattr(cam, "panorama_type") else cam.cycles; q_.panorama_type = "EQUIRECTANGULAR"; q_.latitude_min = -g_; q_.latitude_max = g_
    sc.render.resolution_x = an; sc.render.resolution_y = int(an * fo.get("prop", 9 / 16)); cy.use_denoising = True; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03; sc.render.filepath = os.path.join(OUT, "foto_%s_%s.png" % (S["id"], fo["n"])); bpy.ops.render.render(write_still=True); print("LISTO foto", fo["n"]); sys.exit(0)

# ================================================================== QUÉ SE VE desde donde se camina, y a qué distancia
NAV = json.load(open(ENTRADA.replace(".json", "_nav.json"))); P = np.array(NAV["p"], np.float32).reshape(-1, 3)
OJOS = np.concatenate([P + [0, h, 0] for h in (0.9, 1.75, 2.7)] + ([np.array(S["ojos_extra"], np.float32)] if S.get("ojos_extra") else [])); OJOS = np.stack([OJOS[:, 0], -OJOS[:, 2], OJOS[:, 1]], 1)
NP = len(me.polygons); cen = np.empty(NP * 3, np.float32); nor = np.empty(NP * 3, np.float32); me.polygons.foreach_get("center", cen); me.polygons.foreach_get("normal", nor); cen, nor = cen.reshape(-1, 3), nor.reshape(-1, 3); mi = np.empty(NP, np.int32); me.polygons.foreach_get("material_index", mi)
vid = {i for i, n in enumerate(NM) if n in VIDRIOS}; dibuja = ~np.isin(mi, list(vid)); tg = np.empty(NP, np.int32); me.attributes["tag"].data.foreach_get("value", tg)
q = cen + nor * 0.05; gx, gy, gz = q[:, 0], q[:, 2], -q[:, 1]; zona = np.empty(NP, np.int32); me.attributes["zfija"].data.foreach_get("value", zona); ESCI = next((k for k, z in enumerate(ZONAS) if z["id"] == "esc"), -1)
for k, z in sorted(enumerate(ZONAS), key=lambda kz: 0 if kz[1].get("esc") else 1):           # primero las especiales, después los ambientes; lo que sobra va a «esc»
    if z["id"] == "esc" or z.get("movil"): continue
    x0, z0, x1, z1 = z["rect"]; m = (zona < 0) & (gx >= x0) & (gx < x1) & (gz >= z0) & (gz < z1) & (gy >= z["y0"]) & (gy < z["y1"]); zona[m] = k
if S.get("solo_zonas"): pass                                                                  # lo que sobra no se hornea (vagones repetidos)
elif ESCI >= 0: zona[zona < 0] = ESCI
else:                                                                                     # sin zona de escenografía: a la zona más cercana
    for f in np.nonzero(zona < 0)[0]:
        d = [max(z["rect"][0] - gx[f], 0, gx[f] - z["rect"][2]) + max(z["rect"][1] - gz[f], 0, gz[f] - z["rect"][3]) + 2 * max(z["y0"] - gy[f], 0, gy[f] - z["y1"]) for z in ZONAS]; zona[f] = int(np.argmin(d))
b_ = bmesh.new(); b_.from_mesh(me); bmesh.ops.delete(b_, geom=[f for f in b_.faces if f.material_index in vid], context="FACES"); BVH = BVHTree.FromBMesh(b_); b_.free()
GRANDES = {TIDX[k] for k in ("pared", "dintel", "losa", "techo_losa", "piso", "porton") if k in TIDX}
def vistas(idx):
    """Distancia al punto más cercano que ve cada cara (inf = no se ve nunca)."""
    res = np.full(len(idx), np.inf, np.float32); vc = me.vertices; rnd = np.random.default_rng(3)
    for t, f in enumerate(idx):
        c, n = cen[f], nor[f]; d = OJOS - c; L = np.linalg.norm(d, axis=1); fr = np.nonzero((d @ n) > 0.03 * L)[0]
        if len(fr) == 0: continue
        o = fr[np.argsort(L[fr])]; cand = np.concatenate([o[:26], o[26:][np.linspace(0, len(o) - 27, 44).astype(int)]]) if len(o) > 70 else o
        pol = me.polygons[f]; pts = [Vector(c)]
        if pol.area > 0.05: pts += [Vector(c).lerp(vc[v].co, 0.86) for v in list(pol.vertices)[:6]]
        N = Vector(n) * 0.006; pts = [p + N for p in pts]
        if len(o) > 70 and int(tg[f]) in GRANDES and pol.area > 0.05: cand = np.concatenate([cand, np.setdiff1d(o, cand)])          # una pared, un piso o un techo que falta es un agujero: antes de darlo por invisible se prueba desde TODOS los puntos
        for k in cand:
            ojo = Vector(OJOS[k]); ok = False
            for p in pts:
                dv = ojo - p; Ld = dv.length
                if dv.dot(Vector(n)) <= 0: continue
                h = BVH.ray_cast(p, dv / Ld, Ld - 0.12)
                if h[0] is None: ok = True; break
            if ok: res[t] = L[k]; break
    return res
FINO = {"baranda": 0.45, "zanca": 0.7, "luminaria": 0.8} if not LINDO else {"baranda": 0.6, "techo_losa": 0.55, "piso": 0.8, "pared": 0.85, "dintel": 0.85, "losa": 0.6}
def densidad(d, tag, m):
    e = np.clip(9.0 / np.maximum(d, 0.1), S.get("dens_min", 0.10), 1.0)
    for k, v in FINO.items():
        if k in TIDX: e = np.where(tag == TIDX[k], e * v, e)
    txt = np.isin(m, [i for i, n in enumerate(NM) if "#txt" in n]); e = np.where(txt, np.minimum(e * 2.2, 2.2), e)
    for i, n in enumerate(NM):
        if "#dib_" in n: k = dib_info(n.partition("#dib_")[2])[2]; e = np.where(m == i, np.clip(9.0 / np.maximum(d, 0.1), 0.2, 1.0) * k, e)
    return e
def vistas_movil(idx):
    """Paisaje que pasa: se ve desde cualquier x; manda la distancia al costado del tren. Se descarta sólo lo que mira para otro lado."""
    c, n = cen[idx], nor[idx]; oz = np.unique(np.round(OJOS[:, 1:], 1), axis=0); d = np.full(len(idx), np.inf, np.float32)
    for (y, z) in oz:
        for dx in (-30, -8, 0, 8, 30): v = np.stack([np.full(len(idx), dx, np.float32), y - c[:, 1], z - c[:, 2]], 1); L = np.hypot(v[:, 1], v[:, 2]); ok = (v * n).sum(1) > 0; d = np.where(ok, np.minimum(d, L), d)
    return d
# montañas, nieve y arena (no se pisan): se hornea en BAJA la luz y el color; la nitidez la pone en el juego una textura chica que se repite (campo «det» de la zona)
DETALLE = {"roca", "roca_roja", "nieve", "arena"}; PPM_DET = 5.0; DET = np.isin(mi, [i for i, n in enumerate(NM) if n in DETALLE])
def preparar(k):
    idx = np.nonzero((zona == k) & dibuja)[0]; d = vistas_movil(idx) if ZONAS[k].get("movil") else vistas(idx); ve = np.isfinite(d); ii = idx[ve]; e = densidad(d[ve], tg[ii], mi[ii])
    if ZONAS[k].get("esc"): e = np.where(DET[ii], np.clip(PPM_DET * 12.0 / np.maximum(d[ve], 12.0), 1.0, PPM_DET) / ZONAS[k]["ppm"], e)      # 5 px/m a 12 m → 1 px/m de 60 m en adelante
    if ZONAS[k].get("esc") and len(ii):                                    # el exterior tiene TOPE de tamaño (pedido del dueño): si se pasa, baja parejo
        ar_ = np.empty(NP, np.float32); me.polygons.foreach_get("area", ar_); px = float((ar_[ii] * e ** 2).sum()) * ZONAS[k]["ppm"] ** 2 / 0.6; tope = S.get("ext_max", 2048) ** 2
        if px > tope: print("exterior", ZONAS[k]["id"], "recortado de %.1f a %.1f Mpx" % (px / 1e6, tope / 1e6)); e = e * math.sqrt(tope / px)
    return ii, e, len(idx)
if MODO == "revisar":
    ar = np.empty(NP, np.float32); me.polygons.foreach_get("area", ar); tot = 0.0; tt = 0; nl = np.empty(NP, np.int32); me.polygons.foreach_get("loop_total", nl); sel = os.environ.get("ZONAS_REV", ""); mpx = 0
    for k, z in enumerate(ZONAS):
        if sel and z["id"] not in sel.split(","): continue
        i, e, n = preparar(k); A_ = float((ar[i] * e ** 2).sum()); tr = int((nl[i] - 2).sum()); tt += tr; px = A_ * z["ppm"] ** 2; mpx += px / 0.55; print("ZONA %-7s %-26s %6d → %6d caras · %6d tri · %7.1f m² (%7.1f a plena densidad) · atlas ≈ %d" % (z["id"], z["n"][:26], n, len(i), tr, ar[i].sum(), A_, int(math.sqrt(px / 0.55)))); 
    print("TOTAL %d triángulos · ≈ %.0f Mpx · ≈ %.0f MB en la GPU · %.0f s" % (tt, mpx / 1e6, mpx / 1e6 * 0.667, time.time() - T0)); sys.exit(0)

# ================================================================== HORNEAR UNA ZONA
APAGA = set(S.get("apaga", ["panel_luz", "farol_on", "pantalla_tela", "vidrio_luz"]))       # materiales que brillan sólo con la luz de la sala prendida
def hornear(zid):
    k = next(i for i, z in enumerate(ZONAS) if z["id"] == zid); z = ZONAS[k]; idx, e, n0 = preparar(k)
    print(zid, "caras", n0, "→ a la vista", len(idx), "· %.0f s" % (time.time() - T0))
    if len(idx) == 0: json.dump({"zona": zid, "vacia": True}, open(os.path.join(OUT, zid + ".json"), "w")); print("LISTO", zid, "vacía"); return
    at = me.attributes.new("dens", "FLOAT", "FACE"); dv = np.zeros(NP, np.float32); dv[idx] = e; at.data.foreach_set("value", dv)
    jo = OB.copy(); jo.data = OB.data.copy(); sc.collection.objects.link(jo)
    for ob, mio in ((jo, True), (OB, False)):
        b = bmesh.new(); b.from_mesh(ob.data); l = b.faces.layers.float["dens"]; bmesh.ops.delete(b, geom=[f for f in b.faces if (f[l] > 0) != mio], context="FACES"); b.to_mesh(ob.data); b.free()
    if z.get("movil"):                                                                             # el paisaje que pasa: sin el tren encima y con sus vecinos a los costados
        for q_ in (-1, 1): v_ = bpy.data.objects.new("vecino", jo.data.copy()); v_.location.x = q_ * 120.0; sc.collection.objects.link(v_)
        OB.hide_render = True
        for o_ in sc.objects:
            if o_.type == "LIGHT" and o_.data.type != "SUN": o_.hide_render = True
    m = jo.data; uv = m.uv_layers.new(name="atlas"); m.uv_layers.active = uv
    if "UVMap" in m.uv_layers: m.uv_layers["UVMap"].active_render = True
    ppm = z["ppm"] * float(os.environ.get("PPM_K", "1")); area = sum(p.area * m.attributes["dens"].data[p.index].value ** 2 for p in m.polygons); est = min(MAXN, max(256, math.sqrt(area / 0.6) * ppm)); marg = 1.6 / est
    bpy.ops.object.select_all(action="DESELECT"); jo.select_set(True); bpy.context.view_layer.objects.active = jo; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, scale_to_bounds=False, correct_aspect=False); bpy.ops.object.mode_set(mode="OBJECT")
    # cada isla con la densidad de su cara más cercana al jugador
    b = bmesh.new(); b.from_mesh(m); lu = b.loops.layers.uv["atlas"]; ld_ = b.faces.layers.float["dens"]; b.faces.ensure_lookup_table(); padre = list(range(len(b.faces)))
    def raiz(i):
        while padre[i] != i: padre[i] = padre[padre[i]]; i = padre[i]
        return i
    for ed in b.edges:
        if len(ed.link_loops) == 2:
            l1, l2 = ed.link_loops
            if (l1[lu].uv - l2.link_loop_next[lu].uv).length < 1e-6 and (l1.link_loop_next[lu].uv - l2[lu].uv).length < 1e-6: padre[raiz(l1.face.index)] = raiz(l2.face.index)
    isl = {}
    for f in b.faces: isl.setdefault(raiz(f.index), []).append(f)
    for fs in isl.values():
        A3 = sum(f.calc_area() for f in fs); A2 = 0.0; s = max(f[ld_] for f in fs)
        for f in fs: q = [l[lu].uv for l in f.loops]; A2 += abs(sum(q[i].x * q[(i + 1) % len(q)].y - q[(i + 1) % len(q)].x * q[i].y for i in range(len(q)))) / 2
        g = s * math.sqrt(A3 / A2) if A2 > 1e-12 else 1.0                     # escala real de la isla × densidad
        for f in fs:
            for l in f.loops: l[lu].uv *= g
    nis = len(isl); b.to_mesh(m); b.free()
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", scale=True, margin_method="FRACTION", margin=marg, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT")
    ua = m.uv_layers["atlas"].data; Au = Ar = 0.0
    for p in m.polygons:
        s = m.attributes["dens"].data[p.index].value
        q = [ua[li].uv for li in p.loop_indices]; Au += abs(sum(q[i].x * q[(i + 1) % len(q)].y - q[(i + 1) % len(q)].x * q[i].y for i in range(len(q)))) / 2; Ar += p.area * s * s
    dens = math.sqrt(Au / max(Ar, 1e-9)); n = max(256, min(MAXN, int(math.ceil(ppm / max(dens, 1e-9) / 64.0) * 64)))
    print(zid, "islas", nis, "· atlas", n, "· px/m cerca", round(n * dens, 1), "· uso %.0f %%" % (Au * 100), "· %.0f s" % (time.time() - T0))
    if os.environ.get("SOLO_UV"): return
    im = bpy.data.images.new("atlas", n, n, alpha=False, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; nodos = []
    for t in {s.material.node_tree for s in jo.material_slots if s.material}: nd = t.nodes.new("ShaderNodeTexImage"); nd.image = im; t.nodes.active = nd; nodos.append((t, nd))
    bk = sc.render.bake; bk.use_pass_direct = bk.use_pass_indirect = bk.use_pass_color = bk.use_pass_emit = True; bk.margin = 5; bk.margin_type = "EXTEND"; bk.use_clear = True; bk.use_selected_to_active = False; bk.target = "IMAGE_TEXTURES"
    bpy.ops.object.select_all(action="DESELECT"); jo.select_set(True); bpy.context.view_layer.objects.active = jo; bpy.ops.object.bake(type="COMBINED"); print("horneado · %.0f s" % (time.time() - T0))
    m0 = cy.samples; cy.samples = 1; al = bpy.data.images.new("alb", n, n, alpha=False, float_buffer=True); al.colorspace_settings.name = "Linear Rec.709"; no = bpy.data.images.new("nor", n, n, alpha=False, float_buffer=True); no.colorspace_settings.name = "Non-Color"
    for t, nd in nodos: nd.image = al
    bk.use_pass_direct = bk.use_pass_indirect = False; bpy.ops.object.bake(type="DIFFUSE")
    for t, nd in nodos: nd.image = no
    bk.normal_space = "OBJECT"; bpy.ops.object.bake(type="NORMAL"); q = np.empty(n * n * 4, np.float32); no.pixels.foreach_get(q); q = q.reshape(-1, 4); q[:, :3] = q[:, :3] * 2 - 1; no.pixels.foreach_set(q.ravel()); cy.samples = m0
    guardar(im, os.path.join(OUT, zid + ".png"), (al, no))
    if S.get("apagada") and not z.get("esc") and not z.get("sin_apagada"):                         # la misma zona con las lámparas cortadas (quedan luna, pantallas y emergencia), a media resolución
        w.light_settings.ao_factor = RELLENO * (1.0 if S.get("apaga") else 0.5)                       # («apaga»: sólo se cortan ésas —las balizas del avión— y lo demás queda igual)
        for i, l in enumerate(S["luces"]):
            if not l.get("sigue"):
                for nl in ("l%d" % i, "r%d" % i):
                    if nl in bpy.data.objects: bpy.data.objects[nl].hide_render = True
        for m_ in bpy.data.materials:
            if m_.name.split("#")[0] in APAGA and m_.node_tree: m_.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.03
        k_ = max(128, n // 2); ims = []
        for nom_, esp_ in (("ap", "Linear Rec.709"), ("ap_alb", "Linear Rec.709"), ("ap_nor", "Non-Color")): q_ = bpy.data.images.new(nom_, k_, k_, alpha=False, float_buffer=True); q_.colorspace_settings.name = esp_; ims.append(q_)
        bk.margin = 3; bk.use_pass_direct = bk.use_pass_indirect = bk.use_pass_color = bk.use_pass_emit = True
        for t, nd in nodos: nd.image = ims[0]
        bpy.ops.object.bake(type="COMBINED"); cy.samples = 1; bk.use_pass_direct = bk.use_pass_indirect = False
        for t, nd in nodos: nd.image = ims[1]
        bpy.ops.object.bake(type="DIFFUSE")
        for t, nd in nodos: nd.image = ims[2]
        bpy.ops.object.bake(type="NORMAL"); q = np.empty(k_ * k_ * 4, np.float32); ims[2].pixels.foreach_get(q); q = q.reshape(-1, 4); q[:, :3] = q[:, :3] * 2 - 1; ims[2].pixels.foreach_set(q.ravel()); cy.samples = m0
        guardar(ims[0], os.path.join(OUT, zid + "_x.png"), (ims[1], ims[2]), float(S.get("expo_apagada", 0.0))); print("horneado apagada · %.0f s" % (time.time() - T0))
    m.calc_loop_triangles(); vs, us = [], []
    alza = {q.index: 0.008 for q in m.polygons if m.attributes["tag"].data[q.index].value == TIDX.get("piso_pintado", -9)}          # lo pintado se separa del piso (sin parpadeo a lo lejos)
    det = {}; nmat = [s_.material.name if s_.material else "" for s_ in jo.material_slots]
    for tri in m.loop_triangles:
        q = m.polygons[tri.polygon_index]; nm_ = nmat[q.material_index]; D = None
        if z.get("esc") and nm_ in DETALLE: tx_, _, esc_t = T[nm_][:3]; D = det.setdefault(tx_, {"tex": tx_, "v": [], "uv": [], "uv2": []}); no_ = q.normal; ax = max(range(3), key=lambda t: abs(no_[t]))
        for li in tri.loops:
            c = jo.matrix_world @ m.vertices[m.loops[li].vertex_index].co; p3 = [round(c.x, 4), round(c.z + alza.get(tri.polygon_index, 0.0), 4), round(-c.y, 4)]; u = ua[li].uv; p2 = [round(u.x, 5), round(1 - u.y, 5)]
            if D is None: vs += p3; us += p2
            else: D["v"] += p3; D["uv"] += p2; a_, b_ = [(c.y, c.z), (c.x, c.z), (c.x, c.y)][ax]; D["uv2"] += [round(a_ / esc_t, 4), round(-b_ / esc_t, 4)]
    json.dump({"zona": zid, "ambiente": z["n"], "rect": z["rect"], "y0": z["y0"], "y1": z["y1"], "y": z.get("y", z["y0"]), "esc": bool(z.get("esc")), "movil": bool(z.get("movil")), "atlas": n, "px_m": round(n * dens, 1), "muestras": MUESTRAS, "malla": {"v": vs, "uv": us, "n": len(us) // 6}, "det": list(det.values())}, open(os.path.join(OUT, zid + ".json"), "w"), separators=(",", ":"))
    print("LISTO", zid, n, "px", len(us) // 6 + sum(len(q["uv"]) // 6 for q in det.values()), "triángulos · %.0f s" % (time.time() - T0))
def guardar(im, ruta, g, mas=0.0):
    n = im.size[0]; ds = bpy.data.scenes.new("den"); ds.render.engine = "CYCLES"; ds.render.resolution_x = ds.render.resolution_y = n; ds.render.resolution_percentage = 100; cam = bpy.data.objects.new("dcam", bpy.data.cameras.new("dcam")); ds.collection.objects.link(cam); ds.camera = cam
    ds.view_settings.view_transform = sc.view_settings.view_transform; ds.view_settings.look = sc.view_settings.look; ds.view_settings.exposure = sc.view_settings.exposure + mas; ds.render.image_settings.file_format = "PNG"; ds.render.image_settings.color_depth = "8"; ds.render.filepath = ruta
    ds.use_nodes = True; t = ds.node_tree; [t.nodes.remove(nd) for nd in list(t.nodes)]; ni = t.nodes.new("CompositorNodeImage"); ni.image = im; dn = t.nodes.new("CompositorNodeDenoise"); co = t.nodes.new("CompositorNodeComposite"); t.links.new(ni.outputs["Image"], dn.inputs["Image"]); t.links.new(dn.outputs["Image"], co.inputs["Image"])
    for k, gi in (("Albedo", g[0]), ("Normal", g[1])): q = t.nodes.new("CompositorNodeImage"); q.image = gi; t.links.new(q.outputs["Image"], dn.inputs[k])
    ds.cycles.samples = 1; bpy.ops.render.render(write_still=True, scene="den"); bpy.data.scenes.remove(ds)
hornear(MODO)
