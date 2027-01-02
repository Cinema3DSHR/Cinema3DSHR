"""PLANTA EJECUTIVA (BLACK VEIL) · paso 2: una máquina por tesela (4 × 5 por página, 3 páginas = 60). Hornea con Cycles directamente sobre la malla del juego a K veces
la resolución final y reduce (supermuestreo: con K = 3, 200 px por metro → 66). Lo fijo se hornea dos veces, con los objetos puestos y sin ellos, y se mezcla: queda la sombra de
apoyo, pero si el objeto se rompe no aparece un agujero negro.
Uso: blender -b -P hornear.py -- <planta.npz> <carpeta de texturas> <salida.exr> <página> <columna> <fila>      (VISTA=x,y,z,mx,my,mz: en vez de hornear, una foto de prueba)"""
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]; Z = np.load(A[0]); TEX = A[1]; SAL = A[2]; K = int(os.environ.get("K", "3")); MUESTRAS = int(os.environ.get("MUESTRAS", "48")); VISTA = os.environ.get("VISTA")
TI = json.load(open(os.path.join(TEX, "texturas.json"))) if os.path.exists(os.path.join(TEX, "texturas.json")) else {}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; COL = sc.collection; sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS; cy.use_light_tree = True; cy.max_bounces = 7; cy.diffuse_bounces = 6; cy.glossy_bounces = 3; cy.sample_clamp_indirect = 6.0; cy.use_adaptive_sampling = False; cy.seed = 7
def gb(p): return Vector((p[0], -p[2], p[1]))
def g2b(v): return np.stack([v[..., 0], -v[..., 2], v[..., 1]], -1)
def lin(c): c = np.asarray(c, float); return np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
V, C, I, M, UV = Z["v"], Z["c"], Z["id"].astype(int), Z["mat"].astype(int), Z["uv"]; mats = [str(x) for x in Z["mats"]]; tipo = {r["id"]: r["tipo"] for r in json.loads(str(Z["rotos"]))}
# ───────── materiales: textura real en gris × el color del juego
PAP = {  # material del juego → (papel, rugosidad, relieve, metal, cuánto color propio de la foto, suciedad)
 "hormigon": ("hormigon", .8, .35, 0, .15, .25), "p_hormigon": ("losa", .6, .35, 0, .25, .5), "p_marmol": ("marmol", .22, .03, 0, .1, .08), "marmol": ("marmol", .2, .02, 0, .1, .05), "p_madera": ("piso_madera", .38, .12, 0, .1, .1), "p_goma": ("losa", .6, .1, 0, .05, .2),
 "techo": ("revoque", .9, .12, 0, .05, .1), "w_hormigon": ("hormigon", .85, .35, 0, .2, .3), "w_muro": ("revoque", .8, .18, 0, .05, .1), "madera": ("nogal", .42, .12, 0, .12, .08), "cuero": ("cuero", .42, .3, 0, .05, .1), "tela": ("tela", .95, .35, 0, .05, .05), "alfombra": ("alfombra", 1, .8, 0, .05, .1),
 "bolsa": ("papel_kraft", .85, .5, 0, .2, .35), "durlock": ("revoque", .9, .1, 0, .05, .1), "ladrillo": ("ladrillo", .9, .5, 0, .2, .35), "cemento": ("hormigon", .95, .8, 0, .2, .3), "acero": ("metal", .38, .05, .6, 0, .12), "oro": ("metal", .28, .04, .8, 0, .05), "pintura": ("metal", .45, .08, .1, 0, .3),
 "arena": ("arena", 1, .8, 0, .2, .1), "cascote": ("hormigon", .95, .7, 0, .1, .3), "fachada": ("metal", .45, .05, .3, 0, .15), "x_fachada": ("metal", .5, .05, .2, 0, .15), "planta": ("", .55, .0, 0, 0, .25), "ceramica": ("", .18, 0, 0, 0, .03), "plastico": ("", .42, .03, 0, 0, .08), "papel": ("", .9, 0, 0, 0, .05), "libro": ("tela", .7, .15, 0, 0, .1), "nylon": ("", .25, 0, 0, 0, .1)}
NOD = []                                                       # en cada material, el nodo de la imagen que se está horneando
def material(n, luz=1.0):
    m = bpy.data.materials.new(n); m.use_nodes = True; t = m.node_tree; b = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"); N = t.nodes.new; L = t.links.new
    im = N("ShaderNodeTexImage"); t.nodes.active = im; NOD.append(im); vc = N("ShaderNodeVertexColor"); vc.layer_name = "col"; ge = N("ShaderNodeNewGeometry"); pos = ge.outputs["Position"]
    if n in ("luz", "x_luz"):
        L(vc.outputs[0], b.inputs["Base Color"]); L(vc.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = luz; b.inputs["Roughness"].default_value = .3; return m
    pa, ru, re, me, prop, suc = PAP.get(n, ("", .5, .03, 0, 0, .1)); col = vc.outputs[0]; b.inputs["Metallic"].default_value = me; b.inputs["Roughness"].default_value = ru
    def mez(f, a, c, modo="MULTIPLY"):
        x = N("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = modo
        for i, v in ((0, f), (6, a), (7, c)):
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            elif isinstance(v, tuple): x.inputs[i].default_value = v + (1,)
            else: L(v, x.inputs[i])
        return x.outputs[2]
    def rui(e, d=5.0, r=.6): x = N("ShaderNodeTexNoise"); x.inputs["Scale"].default_value = e; x.inputs["Detail"].default_value = d; x.inputs["Roughness"].default_value = r; L(pos, x.inputs["Vector"]); return x.outputs[0]
    def ram(f, a, c, x0, x1): x = N("ShaderNodeMapRange"); [setattr(x.inputs[i], "default_value", v) for i, v in ((1, a), (2, c), (3, x0), (4, x1))]; L(f, x.inputs[0]); return x.outputs[0]
    alto = None
    if pa in TI:
        q = TI[pa]; mp = N("ShaderNodeMapping"); s = 1000.0 / q["mm"][0]; mp.inputs["Scale"].default_value = (s, s, s); L(pos, mp.inputs[0])
        if pa in ("nogal",): mp.inputs["Rotation"].default_value = (0, 0, 0)
        def foto(suf):
            x = N("ShaderNodeTexImage"); x.image = bpy.data.images.load(os.path.join(TEX, f"{q['id']}_{suf}.jpg"), check_existing=True); x.image.colorspace_settings.name = "sRGB" if suf == "diff" else "Non-Color"; x.projection = "BOX"; x.projection_blend = .2; L(mp.outputs[0], x.inputs[0]); return x.outputs[0]
        d = foto("diff"); g = N("ShaderNodeRGBToBW"); L(d, g.inputs[0]); dv = N("ShaderNodeMath"); dv.operation = "DIVIDE"; L(g.outputs[0], dv.inputs[0]); dv.inputs[1].default_value = max(q["gris"], .01); cl = N("ShaderNodeMath"); cl.operation = "MINIMUM"; L(dv.outputs[0], cl.inputs[0]); cl.inputs[1].default_value = 2.2
        co = N("ShaderNodeCombineColor"); [L(cl.outputs[0], co.inputs[i]) for i in range(3)]; col = mez(.92, col, co.outputs[0])
        if prop: col = mez(prop, col, d, "MIX")
        alto = foto("disp")
    elif pa or re: alto = rui(60.0 if pa in ("tela", "cuero", "alfombra") else 9.0); col = mez(.5, col, mez(ram(alto, .3, .7, 0, 1), (.7, .7, .7), (1.25, 1.25, 1.25), "MIX"))
    if suc: a_ = rui(.7, 8.0, .65); c_ = rui(5.0); x = N("ShaderNodeMath"); x.operation = "MULTIPLY"; L(a_, x.inputs[0]); L(c_, x.inputs[1]); col = mez(ram(x.outputs[0], .22, .42, 0, suc), col, mez(1.0, col, (.45, .38, .31)), "MIX")
    L(col, b.inputs["Base Color"])
    if n == "nylon": b.inputs["Transmission Weight"].default_value = .0
    if alto is not None and re:
        bu = N("ShaderNodeBump"); bu.inputs["Strength"].default_value = re; bu.inputs["Distance"].default_value = .012; L(alto, bu.inputs["Height"])
        if n in ("madera", "marmol", "acero", "hormigon", "durlock", "cuero") and not VISTA: be = N("ShaderNodeBevel"); be.samples = 2; be.inputs[0].default_value = .006; L(be.outputs[0], bu.inputs["Normal"])
        L(bu.outputs[0], b.inputs["Normal"])
    return m
LUZ = {"pantalla": 1.0, "pecera": 1.0, "mueble": 1.5, "cafetera": 1.0, "reflector": 9.0}
ML = {}
def mat_de(n, lz):
    k = (n, lz if n in ("luz", "x_luz") else 0)
    if k not in ML: ML[k] = material(n, lz)
    return ML[k]
def objeto(nom, s, uv, aparte=()):
    """malla soldada por objeto, con bordes suaves donde la forma es redonda"""
    me = bpy.data.meshes.new(nom); cl = np.concatenate([np.round(V[s].reshape(-1, 3), 4), np.repeat(I[s], 3)[:, None] * 100 + np.repeat(M[s], 3)[:, None]], 1); u, inv = np.unique(cl, axis=0, return_inverse=True); f = inv.reshape(-1, 3)
    b = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); s, f = s[b], f[b]; _, un = np.unique(np.sort(f, 1), axis=0, return_index=True); un.sort(); s, f = s[un], f[un]                       # (dos triángulos iguales uno sobre otro: uno solo)
    me.vertices.add(len(u)); me.vertices.foreach_set("co", g2b(u[:, :3]).astype(np.float32).ravel()); me.loops.add(len(f) * 3); me.loops.foreach_set("vertex_index", f.ravel().astype(np.int32)); me.polygons.add(len(f)); me.polygons.foreach_set("loop_start", np.arange(len(f), dtype=np.int32) * 3)
    cla = [(mats[a], LUZ.get(tipo.get(int(i), ""), 5.0) if mats[a] == "luz" else 1.0) for a, i in zip(M[s], I[s])]; un_ = sorted(set(cla)); [me.materials.append(mat_de(*q)) for q in un_]; me.polygons.foreach_set("material_index", np.array([un_.index(q) for q in cla], np.int32)); me.update(calc_edges=True)
    ca = me.color_attributes.new("col", "FLOAT_COLOR", "CORNER"); q = np.ones((len(f) * 3, 4), np.float32); q[:, :3] = np.repeat(lin(C[s]), 3, 0); ca.data.foreach_set("color", q.ravel()); l = me.uv_layers.new(name="atlas"); l.data.foreach_set("uv", uv[s].reshape(-1).astype(np.float32))
    me.polygons.foreach_set("use_smooth", np.ones(len(f), bool)); me.set_sharp_from_angle(angle=math.radians(50)); o = bpy.data.objects.new(nom, me); COL.objects.link(o); return o
P, CX, FI = [int(x) for x in A[3:6]] if len(A) > 5 else (0, 0, 0); LADO = int(Z["lado"]); X0, X1 = CX * 1024, (CX + 1) * 1024; Y0, Y1 = FI * 820, min(LADO, (FI + 1) * 820); W, H = X1 - X0, Y1 - Y0
pag = Z["hab"] == P; loc = lambda u: (u - np.array([X0, Y0])) / np.array([W, H])
u_ = np.where((Z["queda"] & pag)[:, None, None], loc(UV), -9.0); vid = M == mats.index("vidrio"); todo = ~vid
fijo = objeto("fijo", np.flatnonzero(todo & (I < 0)), u_); romp = objeto("romp", np.flatnonzero(todo & (I >= 0)), u_)
# ───────── luz: atardecer azul afuera, cálido adentro
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; t = w.node_tree; bg = next(x for x in t.nodes if x.type == "BACKGROUND"); tc = t.nodes.new("ShaderNodeTexCoord"); sx = t.nodes.new("ShaderNodeSeparateXYZ"); cr = t.nodes.new("ShaderNodeValToRGB"); mr = t.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -.5; mr.inputs[2].default_value = 1
t.links.new(tc.outputs["Generated"], sx.inputs[0]); t.links.new(sx.outputs[2], mr.inputs[0]); t.links.new(mr.outputs[0], cr.inputs[0]); t.links.new(cr.outputs[0], bg.inputs[0]); e = cr.color_ramp.elements; e[0].position = .2; e[0].color = (.05, .06, .09, 1); e[1].position = 1; e[1].color = (.05, .10, .24, 1); q = e.new(.36); q.color = (.52, .44, .46, 1); q = e.new(.55); q.color = (.20, .28, .46, 1); bg.inputs[1].default_value = 1.5
EN = {"foco": ("SPOT", 75, (1, .80, .58), .06), "tubo": ("AREA", 26, (1, .93, .82), 1.2), "colgante": ("SPOT", 60, (1, .78, .52), .12), "aplique": ("SPOT", 30, (1, .76, .48), .05), "foco_obra": ("POINT", 55, (1, .82, .58), .06), "lampara": ("POINT", 40, (1, .76, .48), .15), "halogeno": ("SPOT", 420, (1, .93, .80), .12), "pecera": ("AREA", 16, (.45, .9, 1), 1.2), "arana": ("AREA", 130, (1, .82, .60), 2.2), "pantalla": ("AREA", 30, (.45, .72, 1), 1.8)}
for x, y, z, dx, dy, dz, tl in json.loads(str(Z["luces"])):
    k, p, c, ta = EN.get(tl, EN["foco"]); l = bpy.data.lights.new(tl, k); l.energy = p; l.color = c
    if k == "AREA": l.shape = "DISK" if tl == "arana" else "RECTANGLE"; l.size = ta; l.size_y = {"tubo": .12, "pecera": .9, "pantalla": 1.0}.get(tl, ta)
    else: l.shadow_soft_size = ta
    if k == "SPOT": l.spot_size = math.radians(115 if tl != "aplique" else 130); l.spot_blend = .9
    o = bpy.data.objects.new(tl, l); COL.objects.link(o); o.location = gb((x, y - (.1 if tl == "foco_obra" else 0), z)); o.rotation_euler = gb((dx, dy, dz)).to_track_quat("-Z", "Y").to_euler()
for a, an in ((-18, 17), (0, 17), (18, 17)):      # relleno muy suave del cielorraso: lo que en la vida real rebota entre las dos torres
    l = bpy.data.lights.new("relleno", "AREA"); l.shape = "RECTANGLE"; l.size = an; l.size_y = 3; l.energy = 90; l.color = (.62, .72, 1); o = bpy.data.objects.new("relleno", l); COL.objects.link(o); o.location = gb((a, 2.2, 3.5)); o.rotation_euler = gb((0, -.05, -1)).to_track_quat("-Z", "Y").to_euler()
if VISTA:
    q = [float(x) for x in VISTA.split(",")]; cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); COL.objects.link(cam); sc.camera = cam; cam.location = gb(q[:3]); cam.rotation_euler = (gb(q[3:6]) - gb(q[:3])).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = float(os.environ.get("LENTE", "22"))
    sc.render.resolution_x, sc.render.resolution_y = [int(x) for x in os.environ.get("TAM", "800,400").split(",")]; cy.use_denoising = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"; sc.view_settings.exposure = float(os.environ.get("EXPO", "0")); sc.render.filepath = SAL; bpy.ops.render.render(write_still=True); print("LISTO"); sys.exit()
def img(n, esp="Linear Rec.709"): i = bpy.data.images.new(n, W * K, H * K, alpha=True, float_buffer=True); i.colorspace_settings.name = esp; i.generated_color = (0, 0, 0, 0); return i
def leer(i): q = np.empty(W * K * H * K * 4, np.float32); i.pixels.foreach_get(q); return q.reshape(H * K, W * K, 4)
bk = sc.render.bake; bk.margin = 0; bk.use_clear = False; bk.target = "IMAGE_TEXTURES"; cy.use_denoising = False
def hornea(que, tipo_, n, **kw):
    """devuelve la imagen sumada de los objetos pedidos; si ninguno toca la tesela, vacía"""
    i = img(n, "Non-Color" if tipo_ == "NORMAL" else "Linear Rec.709")
    for d in NOD: d.image = i
    for o in que:
        l = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers["atlas"].data.foreach_get("uv", l); l = l.reshape(-1, 3, 2)
        if not ((l.max(1) > 0).all(1) & (l.min(1) < 1).all(1)).any(): continue
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; t0 = time.time(); bpy.ops.object.bake(type=tipo_, **kw); print(n, o.name, round(time.time() - t0), "s", flush=True)
    r = leer(i); bpy.data.images.remove(i); return r
# los planos lisos: la escena fija proyectada sobre ellos
qs = np.flatnonzero(Z["qh"] == P); QN = Z["qn"]; planos = []
for n in dict.fromkeys(QN[qs].tolist()):
    s = qs[QN[qs] == n]; u = loc(Z["qu"][s])
    if not (u.max((0, 1)) > 0).all() or not (u.min((0, 1)) < 1).all(): continue
    v = Z["qv"][s].reshape(-1, 3); me = bpy.data.meshes.new(n); me.from_pydata(g2b(v).tolist(), [], [(i * 3, i * 3 + 1, i * 3 + 2) for i in range(len(s))]); me.uv_layers.new(name="atlas").data.foreach_set("uv", u.reshape(-1).astype(np.float32)); ma = bpy.data.materials.new(n); ma.use_nodes = True; d = ma.node_tree.nodes.new("ShaderNodeTexImage"); ma.node_tree.nodes.active = d; NOD.append(d); me.materials.append(ma)
    o = bpy.data.objects.new(n, me); COL.objects.link(o); o.hide_render = True; planos.append((o, float(Z["qad"][s[0]]), float(Z["qat"][s[0]])))
def hornea_planos(tipo_, n, **kw):
    i = img(n, "Non-Color" if tipo_ == "NORMAL" else "Linear Rec.709")
    for d in NOD: d.image = i
    for o, ad, at in planos:
        o.hide_render = False; bk.use_selected_to_active = True; bk.cage_extrusion = ad + .005; bk.max_ray_distance = ad + at + .02; bpy.ops.object.select_all(action="DESELECT"); fijo.select_set(True); o.select_set(True); bpy.context.view_layer.objects.active = o; t0 = time.time(); bpy.ops.object.bake(type=tipo_, **kw); print(n, o.name, round(time.time() - t0), "s", flush=True); o.hide_render = True
    bk.use_selected_to_active = False; r = leer(i); bpy.data.images.remove(i); return r
def mete(a, b): m = b[..., 3:] > 0; return np.where(m, b, a)
def baja(a):
    """de K × K a 1, sin mezclar con lo vacío"""
    q = a.reshape(H, K, W, K, 4); al = (q[..., 3:] > .5).astype(np.float32); s = al.sum((1, 3)); return np.concatenate([(q[..., :3] * al).sum((1, 3)) / np.maximum(s, 1), s / (K * K)], -1)
bk.use_pass_direct = bk.use_pass_indirect = bk.use_pass_color = bk.use_pass_diffuse = bk.use_pass_glossy = bk.use_pass_emit = True; bk.use_pass_transmission = True
L = mete(hornea([fijo, romp], "COMBINED", "con"), hornea_planos("COMBINED", "con_p")); romp.hide_render = True; LS = mete(hornea([fijo], "COMBINED", "sin"), hornea_planos("COMBINED", "sin_p")); romp.hide_render = False; m = LS[..., 3:] > 0; L = np.where(m, L * .6 + LS * .4, L); L = baja(L)
cy.samples = 2; co = baja(mete(hornea([fijo, romp], "DIFFUSE", "color", pass_filter={"COLOR"}), hornea_planos("DIFFUSE", "color_p", pass_filter={"COLOR"}))); bk.normal_space = "OBJECT"; no = baja(mete(hornea([fijo, romp], "NORMAL", "normal"), hornea_planos("NORMAL", "normal_p"))); no[..., :3] = no[..., :3] * 2 - 1
np.savez_compressed(SAL, luz=L.astype(np.float16), color=co[..., :3].astype(np.float16), normal=no[..., :3].astype(np.float16)); print("LISTO", P, CX, FI, "cubierto", round(float((L[..., 3] > 0).mean()), 3), flush=True)
