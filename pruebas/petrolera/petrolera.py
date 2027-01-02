"""BLACK VEIL · PLATAFORMA PETROLERA al atardecer: horneado económico para el juego (pedido del dueño, 22/12/2026: «50 px», «paredes
grandes», «sólo un lado», «las patas en 1 sola PNG», «los costados y lo de atrás con px más bajos»).
Entrada: el JSON que exporta el juego (Operación Nexus: tools/duelo/exportar_puesto.gd … petrolera), en coordenadas de Godot (frente en
z = 0 mirando a +z). El prefijo del material dice cómo se pinta:
  w_…  paredes: foto ORTOGRÁFICA de frente de cada pared (lo de adelante no se ve pero da sombra) → un plano liso con sus huecos;
  p_…  pisos: foto ortográfica de arriba de cada piso → un plano liso;
  x_…  patas y vigas de abajo: UNA foto de frente con transparencia → un plano;
  r_…  barandas: sin textura propia (empaquetar.py les da un parche de color por orientación);
  resto: objetos horneados por cara. De frente 50 px/m, costados 30, techos de cosas 30, atrás 22, cielorrasos 12. Lo que nunca se ve
  (tapado, contra el piso, debajo de la plataforma, detrás de las salas) se borra. Las caras finas (caños, reticulados, zunchos) van
  en celdas chicas aparte.
Uso:  blender -b -P petrolera.py -- <json> <trabajo> <salida> <carpeta_texturas>
Trabajos (`--lista` los escribe): w0 w1 w2 wa · p_<piso> · patas · o<i>_<nivel> (objetos) · c<i> (caras finas) · r (barandas)"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

A = sys.argv[sys.argv.index("--") + 1:]
ENTRADA, TRAB, OUT, TEX = A[0], A[1], A[2], A[3]
MUESTRAS = int(os.environ.get("MUESTRAS", "256")); PPM = float(os.environ.get("PPM", "50"))
NX = int(os.environ.get("NX", "9")); X0, X1 = -27.2, 27.2
D_FRENTE, D_LADO, D_TAPA, D_ATRAS, D_TECHO = PPM, PPM * 0.6, PPM * 0.6, PPM * 0.44, PPM * 0.24
FINA = 0.17
os.makedirs(OUT, exist_ok=True)
D = json.load(open(ENTRADA)); TI = json.load(open(os.path.join(TEX, "texturas.json")))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def gb(x, y, z): return (x, -z, y)                       # Godot → Blender
def lin(c): return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

# ───────── materiales ─────────
def _tex(nt, papel, pos, suf="diff"):
    t = TI[papel]; n = nt.nodes.new("ShaderNodeTexImage")
    n.image = bpy.data.images.load(os.path.join(TEX, f"{t['id']}_{suf}.{'jpg' if suf == 'diff' else 'png'}"), check_existing=True)
    n.image.colorspace_settings.name = "sRGB" if suf == "diff" else "Non-Color"
    n.projection = "BOX"; n.projection_blend = 0.3
    mp = nt.nodes.new("ShaderNodeMapping"); s = 1000.0 / t["mm"][0]; mp.inputs["Scale"].default_value = (s, s, s)
    nt.links.new(pos, mp.inputs["Vector"]); nt.links.new(mp.outputs[0], n.inputs["Vector"]); return n

def material(nombre, papel, rug=0.6, bump=0.3, metal=0.0, mezcla=0.7, oxido=0.35, mugre=0.55):
    """Color del juego × el gris de la foto, con óxido en chorreaduras (verticales) y mugre en los rincones (oclusión)."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links; N.clear()
    out = N.new("ShaderNodeOutputMaterial"); b = N.new("ShaderNodeBsdfPrincipled"); L.new(b.outputs[0], out.inputs["Surface"])
    pos = N.new("ShaderNodeNewGeometry").outputs["Position"]; at = N.new("ShaderNodeVertexColor"); at.layer_name = "col"
    def mix(modo, fac, a, c):
        x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = modo
        if isinstance(fac, float): x.inputs[0].default_value = fac
        else: L.new(fac, x.inputs[0])
        for i, v in ((6, a), (7, c)):
            if isinstance(v, tuple): x.inputs[i].default_value = v
            else: L.new(v, x.inputs[i])
        return x.outputs[2]
    bw = N.new("ShaderNodeRGBToBW"); L.new(_tex(nt, papel, pos).outputs["Color"], bw.inputs[0])
    k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 1.0 / TI[papel].get("gris", 0.42); L.new(bw.outputs[0], k.inputs[0])
    col = mix("MULTIPLY", mezcla, at.outputs["Color"], k.outputs[0])
    if oxido > 0:
        mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.6, 2.6, 0.35); L.new(pos, mp.inputs["Vector"])
        no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1.0; no.inputs["Detail"].default_value = 7.0; no.inputs["Roughness"].default_value = 0.68; L.new(mp.outputs[0], no.inputs["Vector"])
        r = N.new("ShaderNodeMapRange"); r.inputs["From Min"].default_value = 0.56; r.inputs["From Max"].default_value = 0.74; r.inputs["To Max"].default_value = oxido * 2.0; L.new(no.outputs["Fac"], r.inputs["Value"])
        col = mix("MIX", r.outputs[0], col, _tex(nt, "oxido", pos).outputs["Color"])
    if mugre > 0:
        ao = N.new("ShaderNodeAmbientOcclusion"); ao.samples = 4; ao.inputs["Distance"].default_value = 0.35
        inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0; L.new(ao.outputs["AO"], inv.inputs[1])
        s = N.new("ShaderNodeMath"); s.operation = "MULTIPLY"; s.inputs[1].default_value = mugre; L.new(inv.outputs[0], s.inputs[0])
        col = mix("MIX", s.outputs[0], col, (0.030, 0.022, 0.016, 1))
    L.new(col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rug; b.inputs["Metallic"].default_value = metal
    bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = bump; bu.inputs["Distance"].default_value = 0.015
    L.new(_tex(nt, papel, pos, "disp").outputs["Color"], bu.inputs["Height"]); L.new(bu.outputs["Normal"], b.inputs["Normal"])
    return m

def luminoso(nombre, fuerza, color):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    vc = m.node_tree.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "col"; m.node_tree.links.new(vc.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Emission Color"].default_value = color + (1,); b.inputs["Emission Strength"].default_value = fuerza; return m

M = {
    "acero": material("m_acero", "pintada", 0.55, 0.25, 0.15), "pintura": material("m_pintura", "pintada", 0.45, 0.2, 0.0, 0.6, 0.28),
    "metal": material("m_metal", "pintada", 0.45, 0.2, 0.3), "chapa_piso": material("m_piso", "piso", 0.55, 0.9, 0.15, 0.9, 0.45, 0.7),
    "hormigon": material("m_hormigon", "hormigon", 0.9, 0.4, 0.0, 0.9, 0.12), "caja": material("m_caja", "pintada", 0.75, 0.5, 0.0, 0.85, 0.22, 0.8),
    "tanque": material("m_tanque", "pintada", 0.35, 0.12, 0.3, 0.45, 0.2, 0.4), "chapa": material("m_chapa", "pintada", 0.5, 0.25, 0.05, 0.6, 0.4),
    "interior": material("m_interior", "hormigon", 0.75, 0.15, 0.0, 0.6, 0.06, 0.5), "vidrio": luminoso("m_vidrio", 0.15, (0.9, 0.6, 0.35)),
    "negro": material("m_negro", "pintada", 0.6, 0.1, 0.0, 0.4, 0.1), "luz": luminoso("m_luz", 9.0, (1.0, 0.80, 0.48)),
    "ventana": luminoso("m_ventana", 1.6, (1.0, 0.60, 0.22)),
}
def mat_de(k):
    if k == "p_chapa": return M["chapa_piso"]
    return M.get(k.split("_", 1)[1] if k[1:2] == "_" else k, M["acero"])

# ───────── geometría ─────────
SIG = [0]
def orientar(tri):
    """Triángulos en el orden del juego → lista de True (dar vuelta). Va pieza por pieza (una pieza termina cuando su superficie se
    cierra): si el volumen da negativo, la pieza venía con las caras para adentro (en el juego da igual; acá saldría negra)."""
    q = [[tuple(round(c, 3) for c in p) for p in t] for t in tri]; out = [False] * len(tri); i = 0
    while i < len(tri):
        ab = {}; abiertas = 0; fin = None                           # ¿se cierra sola? (toda arista usada dos veces)
        for j in range(i, min(len(tri), i + 600)):
            for a in range(3):
                e = frozenset((q[j][a], q[j][(a + 1) % 3]))
                if len(e) == 2: n = ab[e] = ab.get(e, 0) + 1; abiertas += 1 if n % 2 else -1
            if abiertas == 0 and j - i >= 3: fin = j + 1; break
        if fin is None:                                             # pieza abierta (caño sin tapas): mientras cada triángulo toque a los de antes
            vs = set(q[i]); fin = i + 1
            while fin < len(tri) and any(v in vs for v in q[fin]): vs.update(q[fin]); fin += 1
        # primero, todos los triángulos de la pieza para el mismo lado (las tapas a veces vienen al revés que los costados)
        de = {}; signo = [None] * (fin - i)
        for j in range(i, fin):
            for a in range(3): de.setdefault(frozenset((q[j][a], q[j][(a + 1) % 3])), []).append((j - i, q[j][a]))
        for s0 in range(fin - i):
            if signo[s0] is not None: continue
            signo[s0] = 1; pila = [s0]
            while pila:
                u = pila.pop()
                for a in range(3):
                    k = de[frozenset((q[i + u][a], q[i + u][(a + 1) % 3]))]
                    if len(k) != 2: continue
                    o = k[0] if k[1][0] == u else k[1]
                    if signo[o[0]] is None: signo[o[0]] = signo[u] * (-1 if o[1] == q[i + u][a] else 1); pila.append(o[0])
        P = np.array([t if sg > 0 else t[::-1] for t, sg in zip(tri[i:fin], signo)]); C = P.reshape(-1, 3).mean(0); P = P - C
        vol = float(np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum())
        out[i:fin] = [(sg < 0) != (vol < -1e-7) for sg in signo]
        i = fin
    return out

def armar(nombre, datos, mat):
    v = datos["v"]; c = datos["c"]; bm = bmesh.new(); capa = bm.loops.layers.float_color.new("col")
    tri = [[gb(*v[(t * 3 + k) * 3:(t * 3 + k) * 3 + 3]) for k in (2, 1, 0)] for t in range(len(c) // 3)]; vuelta = orientar(tri)
    if TRAB == "--lista": print("caras dadas vuelta", nombre, sum(vuelta), "de", len(tri))
    for t in range(len(c) // 3):
        vs = [bm.verts.new(p) for p in (tri[t][::-1] if vuelta[t] else tri[t])]
        try: f = bm.faces.new(vs)
        except ValueError: continue
        for l in f.loops: l[capa] = lin(c[t * 3:t * 3 + 3]) + (1.0,)
    # soldar sólo dentro de cada pieza: por color + posición (las piezas vecinas se tocan)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
    bm.normal_update()                                              # sin esto une triángulos que no están en el mismo plano
    bmesh.ops.join_triangles(bm, faces=bm.faces, cmp_seam=False, cmp_sharp=False, cmp_uvs=False, cmp_vcols=True, cmp_materials=False,
                             angle_face_threshold=0.01, angle_shape_threshold=math.pi)
    if nombre[1:2] != "_":                                          # lo muy largo se corta cada 6 m (atlas compacto), acá y no después: así
        for k in range(3):                                          # la cara horneada y la original son la misma y no se tapan entre sí
            for q in range(-6, 7):
                gr = [f for f in bm.faces if max(v.co[k] for v in f.verts) - min(v.co[k] for v in f.verts) > 8.0]
                if gr: bmesh.ops.bisect_plane(bm, geom=gr + list({e for f in gr for e in f.edges}) + list({v for f in gr for v in f.verts}),
                                              plane_co=[q * 6.0 + 1.5 if i == k else 0 for i in range(3)], plane_no=[1 if i == k else 0 for i in range(3)])
    ident = bm.faces.layers.int.new("ident")                        # número propio de cada cara: al hornearla se saca la original (si no, se tapan)
    for f in bm.faces: SIG[0] += 1; f[ident] = SIG[0]
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    o = bpy.data.objects.new(nombre, me); sc.collection.objects.link(o); return o
OB = {k: armar(k, D["mats"][k], mat_de(k)) for k in D["mats"]}
ES_OBJ = [k for k in OB if k[1:2] != "_"]
bpy.context.view_layer.update()

# ───────── luces: sol bajo de costado y un poco de frente, cielo, lámparas ─────────
hacia = Vector(gb(0.90, 0.20, 0.42)).normalized()
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
o_ = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground"); nt.links.new(bg.outputs[0], o_.inputs["Surface"])
gd = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(gd.outputs["Generated"], sp.inputs[0])
rp = nt.nodes.new("ShaderNodeValToRGB"); el = rp.color_ramp.elements             # el cielo del juego (naranja abajo, rosa, violáceo arriba)
el[0].position = 0.0; el[0].color = lin((1.0, 0.66, 0.42)) + (1,); el[1].position = 1.0; el[1].color = lin((0.50, 0.50, 0.62)) + (1,)
e2 = el.new(0.30); e2.color = lin((0.86, 0.58, 0.60)) + (1,)
nt.links.new(sp.outputs["Z"], rp.inputs[0]); nt.links.new(rp.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = float(os.environ.get("CIELO", "1.9"))
sol = bpy.data.lights.new("sol", "SUN"); sol.energy = float(os.environ.get("SOL", "4.2")); sol.angle = math.radians(1.2); sol.color = (1.0, 0.66, 0.40)
so = bpy.data.objects.new("sol", sol); sc.collection.objects.link(so); so.rotation_euler = (-hacia).to_track_quat("-Z", "Y").to_euler()
KL = float(os.environ.get("LAMPARAS", "1.0"))
for x, y, z, dx, dy, dz, tipo in D["luces"]:
    if tipo == "puerta":
        l = bpy.data.lights.new("puerta", "SPOT"); l.energy = 320 * KL; l.spot_size = math.radians(150); l.spot_blend = 1.0; l.shadow_soft_size = 0.25
    elif tipo == "sala":
        l = bpy.data.lights.new("sala", "AREA"); l.shape = "RECTANGLE"; l.size = 1.4; l.size_y = 0.3; l.energy = 130 * KL
    else:
        l = bpy.data.lights.new("farola", "POINT"); l.energy = 120 * KL; l.shadow_soft_size = 0.3
    l.color = (1.0, 0.74, 0.42); o = bpy.data.objects.new(l.name, l); sc.collection.objects.link(o); o.location = gb(x, y, z)
    o.rotation_euler = Vector(gb(dx, dy, dz)).to_track_quat("-Z", "Y").to_euler()
bpy.ops.mesh.primitive_plane_add(size=3000, location=gb(0, D["agua_y"], 0)); mar = bpy.context.active_object
mm = bpy.data.materials.new("mar"); mm.use_nodes = True; mm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.10, 0.085, 0.09, 1)
mm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.5; mar.data.materials.append(mm); mar.visible_camera = False

# ───────── ajustes ─────────
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS; cy.use_denoising = False; cy.use_adaptive_sampling = False
cy.max_bounces = 6; cy.diffuse_bounces = 5; cy.glossy_bounces = 2; cy.transmission_bounces = 1; cy.sample_clamp_indirect = 6; cy.sample_clamp_direct = 12; cy.seed = 1234
try: cy.use_light_tree = True
except Exception: pass
sc.view_settings.view_transform = "AgX"
for lk in ("AgX - Base Contrast", "Base Contrast", "None"):
    try: sc.view_settings.look = lk; break
    except Exception: pass
sc.view_settings.exposure = float(os.environ.get("EXPOSICION", "0.45"))
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"

def r4(v): return round(v, 4)
def escribir(nombre, w_, h_, V, U, **mas):
    json.dump({"tesela": nombre, "atlas": [w_, h_], "semilla": D["semilla"], "muestras": MUESTRAS, "malla": {"v": V, "uv": U, "n": len(V) // 9}, **mas},
              open(os.path.join(OUT, f"petrolera_{nombre}.json"), "w"), separators=(",", ":"))
    print("LISTO", nombre, w_, "x", h_, len(V) // 9, "triángulos", flush=True)

# ───────── 1) fotos ortográficas: paredes, pisos y patas ─────────
def foto(nombre, prefijo, centro, mirar, ancho, alto, alfa=False):
    for k, o in OB.items(): o.visible_camera = k.startswith(prefijo)
    ca = bpy.data.cameras.new("c"); ca.type = "ORTHO"; ca.ortho_scale = max(ancho, alto); ca.clip_start = 0.01; ca.clip_end = 30
    co = bpy.data.objects.new("c", ca); sc.collection.objects.link(co); sc.camera = co; co.location = centro; co.rotation_euler = mirar
    W, H = int(round(ancho * PPM)), int(round(alto * PPM))
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
    sc.render.film_transparent = alfa; sc.render.image_settings.color_mode = "RGBA" if alfa else "RGB"
    cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01
    sc.render.filepath = os.path.join(OUT, f"petrolera_{nombre}.png"); bpy.ops.render.render(write_still=True); return W, H

def quads_a_malla(rects, punto, x0, x1, a0, a1):
    V, U = [], []
    for qx0, qx1, qa0, qa1 in rects:
        q = [(qx0, qa0), (qx1, qa0), (qx1, qa1), (qx0, qa1)]
        for i in (0, 1, 2, 0, 2, 3):
            x, a = q[i]; V.extend(r4(c) for c in punto(x, a)); U.extend((round((x - x0) / (x1 - x0), 5), round((a1 - a) / (a1 - a0), 5)))
    return V, U

def pared(p):
    x0, x1, y0, y1, z = p["x0"], p["x1"], p["y0"], p["y1"], p["z"]
    n = foto(p["id"], "w_", gb((x0 + x1) / 2, (y0 + y1) / 2, z + 0.45), (math.pi / 2, 0, 0), x1 - x0, y1 - y0)
    escribir(p["id"], *n, *quads_a_malla(p["quads"], lambda x, a: (x, a, z), x0, x1, y0, y1))
def piso(p):
    x0, x1, z0, z1, y = p["x0"], p["x1"], p["z0"], p["z1"], p["y"]
    n = foto("p_" + p["id"], "p_", gb((x0 + x1) / 2, y + 0.4, (z0 + z1) / 2), (0, 0, 0), x1 - x0, z1 - z0)
    # arriba de la foto = −z de Godot (y de Blender hacia arriba)
    V, U = quads_a_malla([[q[0], q[1], -q[3], -q[2]] for q in p["quads"]], lambda x, a: (x, y, -a), x0, x1, -z1, -z0)
    escribir("p_" + p["id"], *n, V, U)
def patas():
    x0, x1, y0, y1, z = D["patas"]
    mar.location.z = -60                                   # el plano llega abajo del agua: la espuma y las olas las pone el juego
    n = foto("patas", "x_", gb((x0 + x1) / 2, (y0 + y1) / 2, 4.0), (math.pi / 2, 0, 0), x1 - x0, y1 - y0, True)
    escribir("patas", *n, *quads_a_malla([[x0, x1, y0, y1]], lambda x, a: (x, a, z), x0, x1, y0, y1), alfa=True)

# ───────── 2) objetos ─────────
def nivel(y): return 0 if y < 3.24 else 1 if y < 6.84 else 2 if y < 10.44 else 3
def columna(x): return min(NX - 1, max(0, int((x - X0) / ((X1 - X0) / NX))))

DIRS = []
for i in range(40):                                        # hemisferio en espiral
    z_ = 1 - (i + 0.5) / 40; r_ = math.sqrt(1 - z_ * z_); a_ = i * 2.399963
    DIRS.append(Vector((math.cos(a_) * r_, math.sin(a_) * r_, z_)))

def juntar_visibles():
    """Una malla con todas las caras de objetos que se pueden llegar a ver (las demás se borran)."""
    dep = bpy.context.evaluated_depsgraph_get(); todo = bmesh.new()
    for k, o in OB.items():
        if k.startswith("r_") or k.startswith("x_"): continue
        t = bmesh.new(); t.from_mesh(o.data); me_ = bpy.data.meshes.new("t"); t.to_mesh(me_); t.free(); todo.from_mesh(me_); bpy.data.meshes.remove(me_)
    bvh = BVHTree.FromBMesh(todo, epsilon=0.0); todo.free()
    out = bmesh.new(); mats = [OB[k].data.materials[0] for k in ES_OBJ]; tot = bor = 0
    for im, k in enumerate(ES_OBJ):
        b = bmesh.new(); b.from_mesh(OB[k].data); kill = []
        for f in b.faces:
            tot += 1; n = f.normal; c = f.calc_center_median(); gy, gz, gx = c.z, -c.y, c.x; ny, nz = n.z, -n.y
            f.material_index = im; borrar = False
            if ny < -0.5 and gy < 0.0: borrar = True                               # debajo de la plataforma
            elif ny < -0.5 and any(abs(gy - y) < 0.04 for y in D["niveles"]): borrar = True   # apoyado en un piso
            elif gz < -12.3 and nz < -0.05: borrar = True                          # espalda de la antorcha
            elif gz < -10.32 and nz < -0.5 and gy < 10.4: borrar = True            # espalda del edificio
            elif k == "interior":
                p = c + n * 0.12
                dentro = any(x0 - 0.01 < p.x < x1 + 0.01 and y - 0.01 < p.z < y + 3.24 and z0 - 0.01 < -p.y < z1 - 0.2 for x0, x1, y, z0, z1 in D["salas"])
                borrar = not dentro
            if not borrar:
                up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((1, 0, 0)); tx = n.cross(up).normalized(); ty = n.cross(tx); ve = False
                pts = [c] + [c.lerp(v.co, 0.9) for v in f.verts] + [((a.co + c) * 0.5).lerp(c, 0.2) for a in f.verts]
                for p in pts:
                    for d_ in DIRS:
                        r_ = tx * d_.x + ty * d_.y + n * d_.z; h = bvh.ray_cast(p + n * 0.004, r_, 60.0)
                        # se ve si el rayo sale, o si pega lejos en una cara de frente; si pega en el revés de algo, está adentro de una pieza
                        if h[0] is None or (h[3] > 0.22 and h[1].dot(r_) < 0): ve = True; break
                    if ve: break
                borrar = not ve
            if borrar: kill.append(f)
        bor += len(kill); bmesh.ops.delete(b, geom=kill, context="FACES")
        t = bpy.data.meshes.new("t"); b.to_mesh(t); b.free(); out.from_mesh(t); bpy.data.meshes.remove(t)
    print("caras", tot, "nunca se ven", bor, flush=True)
    return out, mats

def medidas(f):
    e = sorted(ed.calc_length() for ed in f.edges); return e[0], e[-1]
def es_fina(f): return len(f.verts) == 4 and medidas(f)[0] < FINA
def densidad(f, mats):
    c = f.calc_center_median(); n = f.normal; ny, nz = n.z, -n.y; m = mats[f.material_index].name
    if m == "m_interior": return D_ATRAS
    if ny < -0.5: return D_TECHO
    if c.z > 13.2 or -c.y < -12.3: return D_LADO            # torre, antenas, antorcha: siempre lejos
    if ny > 0.5: return D_TAPA
    if nz < -0.4: return D_ATRAS
    return D_FRENTE if nz > 0.4 else D_LADO

def horneable(nombre, bm, mats, W, H, margen, uv, denoise):
    """Hornea la malla `bm` (con UV ya puestas en píxeles / atlas) y la escribe. Las caras se quitan de los originales para que no se pisen."""
    me = bpy.data.meshes.new("z_" + nombre); bm.to_mesh(me)
    for m in mats: me.materials.append(m)
    jo = bpy.data.objects.new(me.name, me); sc.collection.objects.link(jo)
    # quitar de la escena las mismas caras
    li_ = bm.faces.layers.int["ident"]; clave = {f[li_] for f in bm.faces}; quit_ = 0
    for k in ES_OBJ:
        b = bmesh.new(); b.from_mesh(OB[k].data); lj = b.faces.layers.int["ident"]
        kill = [f for f in b.faces if f[lj] in clave]; quit_ += len(kill)
        if kill: bmesh.ops.delete(b, geom=kill, context="FACES"); b.to_mesh(OB[k].data)
        b.free()
    if quit_ != len(clave): print("Error: caras originales sin sacar", quit_, len(clave), flush=True)
    def imagen(n_, esp="Linear Rec.709"):
        i = bpy.data.images.new(n_, W, H, alpha=False, float_buffer=True); i.colorspace_settings.name = esp; return i
    im = imagen("a"); nodos = []
    for m in mats:
        nd = m.node_tree.nodes.new("ShaderNodeTexImage"); nd.image = im; m.node_tree.nodes.active = nd; nodos.append(nd)
    bk = sc.render.bake; bk.margin = margen; bk.margin_type = "EXTEND"; bk.use_clear = True; bk.target = "IMAGE_TEXTURES"
    bk.use_pass_direct = bk.use_pass_indirect = bk.use_pass_color = True
    bpy.ops.object.select_all(action="DESELECT"); jo.select_set(True); bpy.context.view_layer.objects.active = jo
    bpy.ops.object.bake(type="COMBINED"); guias = None
    if denoise:
        cy.samples = 1; al = imagen("al"); no = imagen("no", "Non-Color")
        for nd in nodos: nd.image = al
        bk.use_pass_direct = bk.use_pass_indirect = False; bpy.ops.object.bake(type="DIFFUSE")
        for nd in nodos: nd.image = no
        bk.normal_space = "OBJECT"; bk.normal_r, bk.normal_g, bk.normal_b = "POS_X", "POS_Y", "POS_Z"; bpy.ops.object.bake(type="NORMAL")
        q = np.empty(W * H * 4, dtype=np.float32); no.pixels.foreach_get(q); q = q.reshape(-1, 4); q[:, :3] = q[:, :3] * 2 - 1; no.pixels.foreach_set(q.ravel())
        guias = (al, no)
    ruta = os.path.join(OUT, f"petrolera_{nombre}.png"); sc.render.image_settings.color_mode = "RGB"
    if not denoise: im.save_render(ruta, scene=sc)
    else:
        ds = bpy.data.scenes.new("den"); ds.render.engine = "CYCLES"; ds.render.resolution_x, ds.render.resolution_y, ds.render.resolution_percentage = W, H, 100
        cam = bpy.data.objects.new("dc", bpy.data.cameras.new("dc")); ds.collection.objects.link(cam); ds.camera = cam
        ds.view_settings.view_transform = "AgX"; ds.view_settings.look = sc.view_settings.look; ds.view_settings.exposure = sc.view_settings.exposure
        ds.render.image_settings.file_format = "PNG"; ds.render.image_settings.color_mode = "RGB"; ds.render.filepath = ruta; ds.use_nodes = True; t = ds.node_tree; t.nodes.clear()
        def ni(i): x = t.nodes.new("CompositorNodeImage"); x.image = i; return x.outputs["Image"]
        dn = t.nodes.new("CompositorNodeDenoise"); cp = t.nodes.new("CompositorNodeComposite")
        t.links.new(ni(im), dn.inputs["Image"]); t.links.new(ni(guias[0]), dn.inputs["Albedo"]); t.links.new(ni(guias[1]), dn.inputs["Normal"])
        t.links.new(dn.outputs["Image"], cp.inputs["Image"]); dn.prefilter = "ACCURATE"; ds.cycles.samples = 1
        bpy.ops.render.render(write_still=True, scene="den")
    V, U = [], []; ua = me.uv_layers[uv].data; me.calc_loop_triangles()
    for tri in me.loop_triangles:
        for li in tri.loops:
            co = me.vertices[me.loops[li].vertex_index].co; V.extend((r4(co.x), r4(co.z), r4(-co.y))); U.extend((round(ua[li].uv.x, 5), round(1 - ua[li].uv.y, 5)))
    escribir(nombre, W, H, V, U)

def objetos(nombre):
    i, n = [int(x) for x in nombre[1:].split("_")]; bm, mats = juntar_visibles()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if es_fina(f) or columna(f.calc_center_median().x) != i or nivel(f.calc_center_median().z) != n], context="FACES")
    if not len(bm.faces): print("LISTO", nombre, "vacía"); return
    dens = {f: densidad(f, mats) for f in bm.faces}
    ed = [e for e in bm.edges if len(e.link_faces) == 2 and (dens[e.link_faces[0]] != dens[e.link_faces[1]] or e.calc_face_angle(0) > 1.0)]
    if ed: bmesh.ops.split_edges(bm, edges=ed)
    me = bpy.data.meshes.new("uv"); bm.to_mesh(me); 
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new("uv", me); sc.collection.objects.link(o); me.uv_layers.new(name="atlas")
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT"); bm.free(); bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv["atlas"]
    # islas: caras unidas por aristas con la misma UV
    visto = set(); islas = []
    for f in bm.faces:
        if f in visto: continue
        pila = [f]; visto.add(f); isla = []
        while pila:
            g = pila.pop(); isla.append(g)
            for l in g.loops:
                for l2 in l.edge.link_loops:
                    if l2.face in visto: continue
                    a = {l.vert: l[uvl].uv, l.link_loop_next.vert: l.link_loop_next[uvl].uv}
                    if all((a[q.vert] - q[uvl].uv).length < 1e-5 for q in (l2, l2.link_loop_next) if q.vert in a): visto.add(l2.face); pila.append(l2.face)
        islas.append(isla)
    # cada isla a su tamaño real en píxeles (densidad por cara) y al atlas por estantes
    PAD = 3; cajas = []
    for isla in islas:
        ar = sum(f.calc_area() for f in isla); au = 0.0
        for f in isla:
            p = [l[uvl].uv for l in f.loops]; au += abs(sum(p[k].x * p[(k + 1) % len(p)].y - p[(k + 1) % len(p)].x * p[k].y for k in range(len(p)))) / 2
        d_ = densidad(isla[0], mats); s = math.sqrt(ar / max(au, 1e-12)) * d_
        ps = [l[uvl].uv * s for f in isla for l in f.loops]; mx, my = min(p.x for p in ps), min(p.y for p in ps); an, al = max(p.x for p in ps) - mx, max(p.y for p in ps) - my
        gira = al > an; cajas.append((isla, s, mx, my, (al, an) if gira else (an, al), gira))
    cajas.sort(key=lambda c: -c[4][1]); area = sum((c[4][0] + 2 * PAD) * (c[4][1] + 2 * PAD) for c in cajas)
    W = min(2048, max(128, int(math.ceil(max(math.sqrt(area) * 1.05, max(c[4][0] for c in cajas) + 2 * PAD) / 32) * 32))); x = y = fila = 0; pos = []
    for c in cajas:
        a_, h_ = math.ceil(c[4][0]) + 2 * PAD, math.ceil(c[4][1]) + 2 * PAD
        if x + a_ > W: x = 0; y += fila; fila = 0
        pos.append((x + PAD, y + PAD)); x += a_; fila = max(fila, h_)
    H = max(32, int(math.ceil((y + fila) / 32) * 32))
    for (isla, s, mx, my, _, gira), (px, py) in zip(cajas, pos):
        for f in isla:
            for l in f.loops:
                u = l[uvl].uv * s; a_, b_ = u.x - mx, u.y - my
                if gira: a_, b_ = b_, a_
                l[uvl].uv = ((px + a_) / W, (py + b_) / H)
    bpy.data.objects.remove(o)
    print(nombre, "caras", len(bm.faces), "islas", len(islas), "atlas", W, H, flush=True)
    horneable(nombre, bm, mats, W, H, 4, "atlas", True)

def finas(nombre):
    """Caras finas (caños, reticulados, bordes): cada una a una celda chica del atlas."""
    i = int(nombre[1:]); bm, mats = juntar_visibles()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not es_fina(f) or columna(f.calc_center_median().x) != i], context="FACES")
    if not len(bm.faces): print("LISTO", nombre, "vacía"); return
    uvl = bm.loops.layers.uv.new("atlas"); cel = []
    for f in bm.faces:
        d_ = densidad(f, mats); a_, b_ = medidas(f); lp = list(f.loops)
        if lp[0].edge.calc_length() < lp[1].edge.calc_length(): lp = lp[1:] + lp[:1]      # el lado largo a lo ancho
        cel.append((max(3, round(a_ * d_)), min(150, max(3, round(b_ * d_ * 0.4))), lp))
    cel.sort(key=lambda c: (-c[0], -c[1])); W = min(2048, max(128, int(math.ceil(math.sqrt(sum((c[0] + 2) * (c[1] + 2) for c in cel)) * 1.03 / 32) * 32)))
    x = y = fila = 0; pos = []
    for h_, a_, _ in cel:
        if x + a_ + 2 > W: x = 0; y += fila; fila = 0
        pos.append((x + 1, y + 1)); x += a_ + 2; fila = max(fila, h_ + 2)
    H = max(32, int(math.ceil((y + fila) / 32) * 32))
    for (h_, a_, lp), (px, py) in zip(cel, pos):
        for l, (cx, cy_) in zip(lp, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uvl].uv = ((px + cx * a_) / W, (py + cy_ * h_) / H)
    cy.samples = MUESTRAS * 2; print(nombre, "caras finas", len(cel), "atlas", W, H, flush=True)
    horneable(nombre, bm, mats, W, H, 1, "atlas", False)

def barandas():
    """Sin textura: malla con la normal de cada cara; empaquetar.py le da el parche de color de su orientación."""
    V, N = [], []
    for k in OB:
        if not k.startswith("r_"): continue
        me = OB[k].data; me.calc_loop_triangles()
        for tri in me.loop_triangles:
            n = tri.normal; g = (n.x, n.z, -n.y); j = max(range(3), key=lambda q: abs(g[q])); N.append(j * 2 + (0 if g[j] > 0 else 1))
            for li in tri.loops: co = me.vertices[me.loops[li].vertex_index].co; V.extend((r4(co.x), r4(co.z), r4(-co.y)))
    json.dump({"tesela": "r", "semilla": D["semilla"], "malla": {"v": V, "cara": N, "n": len(N)}}, open(os.path.join(OUT, "petrolera_r.json"), "w"), separators=(",", ":"))
    print("LISTO r", len(N), "triángulos")

LISTA = [p["id"] for p in D["planos"]] + ["p_" + p["id"] for p in D["pisos"]] + ["patas", "r"] + [f"c{i}" for i in range(NX)] + [f"o{i}_{n}" for n in range(4) for i in range(NX)]
def hacer(t):
    if t in [p["id"] for p in D["planos"]]: pared(next(p for p in D["planos"] if p["id"] == t))
    elif t.startswith("p_"): piso(next(p for p in D["pisos"] if "p_" + p["id"] == t))
    elif t == "patas": patas()
    elif t == "r": barandas()
    elif t.startswith("c"): finas(t)
    else: objetos(t)
if TRAB == "--lista": print("LISTA " + json.dumps(LISTA))
else: hacer(TRAB)
