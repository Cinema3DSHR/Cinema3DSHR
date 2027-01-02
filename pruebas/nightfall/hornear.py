"""NIGHTFALL LAB · un pase de un módulo. Uso: blender -b -P hornear.py -- <módulo> <pase> <salida>
Pases: malla · color · luz0…luz3 (irradiancia a 25 px/m, un canal por luz) · fina0/fina1/fina3 (a 50 px/m, para el detalle y la textura terminada) · sondas (grilla de luz en 6
direcciones + miniatura de reflejos). Canales: 0 lámparas propias · 1 ventana (oficina), acento (hall), puerta norte (pasillo), cielo (fachada) · 2 emergencia, sol paralelo (fachada) · 3 pasillo (salas) o
puerta sur (pasillo). Todo queda lineal y sin escala: la escala y la compresión son de armar.py."""
import bpy, sys, os, json, time
import numpy as np
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI); A = sys.argv[sys.argv.index("--") + 1:]; MOD, PASE, SAL = A[:3]; os.makedirs(SAL, exist_ok=True); MU = float(os.environ.get("MU", "1")); DENS = float(os.environ.get("DENS", "50")); T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); import modulos as K
from mathutils import Vector
sc = bpy.context.scene; sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.use_denoising = False; cy.use_adaptive_sampling = False; cy.max_bounces = 8; cy.diffuse_bounces = 7; cy.caustics_reflective = cy.caustics_refractive = False; cy.seed = 7; cy.sample_clamp_indirect = 8
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; N = w.node_tree.nodes; bg = N["Background"]; bg.inputs[1].default_value = 0.0
def cielo(nadir, horiz, cenit):
    t = w.node_tree; g = N.new("ShaderNodeNewGeometry"); s = N.new("ShaderNodeSeparateXYZ"); r = N.new("ShaderNodeValToRGB"); m = N.new("ShaderNodeMapRange"); m.inputs["From Min"].default_value = 1; m.inputs["From Max"].default_value = -1; t.links.new(g.outputs["Incoming"], s.inputs[0]); t.links.new(s.outputs[2], m.inputs[0]); t.links.new(m.outputs[0], r.inputs[0])
    e = r.color_ramp.elements; e[0].position = .30; e[0].color = (nadir,) * 3 + (1,); e[1].position = 1; e[1].color = (cenit,) * 3 + (1,); x = e.new(.49); x.color = (nadir * 1.6,) * 3 + (1,); x = e.new(.52); x.color = (horiz,) * 3 + (1,); t.links.new(r.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
m = K.TODOS[MOD](); o = m.armar(); me = o.data; luces = [(c, *q) for c, *q in m.luces]
# --- contexto: lo que hay al lado (rebota la luz y tapa), corrido a su lugar
def ctx(mod, donde, canal=None, de=0):
    q = mod.armar(donde); q.name = "ctx"
    if canal is not None: luces.extend((canal, tuple(Vector(p) + Vector(donde)), *r) for c, p, *r in mod.luces if c == de)
    return q
def tapa(x, z0, z1): t = K.Mod("tapa"); t.cara([(x, 0, z0), (x, 0, z1), (x, 3, z1), (x, 3, z0)], "negro"); t.armar()
if MOD == "oficina":
    for i in (-1, 0, 1): ctx(K.pasillo(i == 0, False, i == 0), (i * 7.5, 0, 6.0), 3)
    tapa(-7.5, 6, 8.4); tapa(15, 6, 8.4)
if MOD == "archivo":
    for i in (-1, 0, 1): ctx(K.pasillo(False, i == 0, i == 0), (i * 7.5, 0, -2.4), 3)
if MOD == "hall":
    for i in (-1, 0, 1, 2): ctx(K.pasillo(False, i in (0, 1), i in (0, 1)), (i * 7.5, 0, -2.4), 3)
if MOD == "pasillo":
    ctx(K.oficina(False), (0, 0, -6.0), 1); ctx(K.hall(False), (0, 0, 2.4), 3)
    for i in (-1, 1): q = K.pasillo(False, False, False); ctx(q, (i * 7.5, 0, 0), 0); luces.extend((2, tuple(Vector(p) + Vector((i * 7.5, 0, 0))), *r) for c, p, *r in q.luces if c == 2)
if MOD == "fachada":
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            if i or j: ctx(K.fachada(), (i * 7.5, j * 3.5, 0))
# --- unir vértices iguales y desplegar el atlas
import bmesh
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); me.uv_layers.new(name="atlas"); me.uv_layers.active = me.uv_layers["atlas"]; me.uv_layers["atlas"].active_render = True
bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o; LADO = 1024; cara3 = sum(p.area for p in me.polygons)
def area_uv(): u = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["atlas"].data.foreach_get("uv", u); u = u.reshape(-1, 3, 2); a = u[:, 1] - u[:, 0]; b = u[:, 2] - u[:, 0]; return float(np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum() / 2)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.05, island_margin=0.0, area_weight=0.0, correct_aspect=False, scale_to_bounds=False)
for _ in range(4):
    bpy.ops.uv.select_all(action="SELECT") if bpy.ops.uv.select_all.poll() else None; bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, rotate_method="AXIS_ALIGNED", scale=True, merge_overlap=False, margin_method="FRACTION", margin=4.0 / LADO, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT"); d = (area_uv() / cara3) ** .5 * LADO; nuevo = max(128, int(np.ceil(LADO * DENS / d / 64)) * 64); print("atlas", LADO, "densidad", round(d, 1), "ocupa", round(area_uv(), 3), flush=True)
    if nuevo == LADO: break
    LADO = nuevo; bpy.ops.object.mode_set(mode="EDIT")
if bpy.context.object.mode == "EDIT": bpy.ops.object.mode_set(mode="OBJECT")
uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["atlas"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 3, 2); import hashlib; HUELLA = hashlib.sha256(np.round(uv * 4096).astype(np.int32).tobytes()).hexdigest()[:16]
def guarda(nom, **k): np.savez_compressed(os.path.join(SAL, f"{MOD}_{nom}.npz"), huella=HUELLA, lado=LADO, **k); print("LISTO", MOD, nom, LADO, HUELLA, round(time.time() - T0), "s", flush=True)
# --- luces de cada canal
obj_luz = {}
for c, pos, tam, fuerza, hacia in luces:
    if isinstance(tam, tuple): l = bpy.data.lights.new("l", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = tam; l.energy = fuerza
    else: l = bpy.data.lights.new("l", "SPOT"); l.shadow_soft_size = tam; l.energy = fuerza; l.spot_size = 2.7; l.spot_blend = .8
    q = bpy.data.objects.new("l", l); sc.collection.objects.link(q); q.location = K.GB @ Vector(pos); q.rotation_euler = (K.GB @ Vector(hacia)).to_track_quat("-Z", "Y").to_euler(); obj_luz.setdefault(c, []).append(q)
    if isinstance(tam, tuple) and tuple(hacia) == (0, -1, 0): q.rotation_euler = (0, 0, 0)
if MOD == "oficina": cielo(.16, 1.0, .85); p = bpy.data.lights.new("portal", "AREA"); p.shape = "RECTANGLE"; p.size, p.size_y = 7.0, 2.0; p.cycles.is_portal = True; q = bpy.data.objects.new("portal", p); sc.collection.objects.link(q); q.location = K.GB @ Vector((3.75, 1.9, -.19)); q.rotation_euler = (K.GB @ Vector((0, 0, 1))).to_track_quat("-Z", "Y").to_euler()
if MOD in ("fachada", "puerta"): cielo(.12, 1.0, .85)
if MOD == "fachada": l = bpy.data.lights.new("sol", "SUN"); l.energy = 3.1416; l.angle = .03; q = bpy.data.objects.new("sol", l); sc.collection.objects.link(q); q.rotation_euler = (K.GB @ Vector((.8, -.6, 0))).to_track_quat("-Z", "Y").to_euler(); obj_luz[2] = [q]
def canal(c):
    """Deja prendida sólo la luz del canal c."""
    for k, L in obj_luz.items():
        for q in L: q.hide_render = k != c
    bg.inputs[1].default_value = 1.0 if (c == 1 and MOD in ("oficina", "fachada", "puerta")) else 0.0
    if MOD == "fachada" and c == 0: N["Color Ramp"].color_ramp.elements[0].color = (1, 1, 1, 1); [setattr(e, "color", (1, 1, 1, 1) if e.position < .4 else (.25, .25, .25, 1) if e.position < .5 else (0, 0, 0, 1)) for e in N["Color Ramp"].color_ramp.elements]; bg.inputs[1].default_value = 1.0
def imagen(l, alto=None): i = bpy.data.images.new("h", l, alto or l, alpha=True, float_buffer=True); i.colorspace_settings.name = "Linear Rec.709"; return i
def leer(i): q = np.empty(i.size[0] * i.size[1] * 4, np.float32); i.pixels.foreach_get(q); return q.reshape(i.size[1], i.size[0], 4)
def blanco_en(ob, im):
    for s in ob.material_slots:
        if s.material and s.material.use_nodes: t = s.material.node_tree; n = t.nodes.get("_destino") or t.nodes.new("ShaderNodeTexImage"); n.name = "_destino"; n.image = im; t.nodes.active = n
bk = sc.render.bake; bk.margin = 0; bk.use_clear = True; bk.target = "IMAGE_TEXTURES"; bk.use_selected_to_active = False
def hornear(ob, im, tipo, muestras, color=False, luz=True):
    blanco_en(ob, im); cy.samples = max(1, int(muestras * MU)); bk.use_pass_direct = bk.use_pass_indirect = luz; bk.use_pass_color = color; bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.bake(type=tipo, margin=0, use_clear=True)
def rellenar(c, ok, n=12):
    """Estira cada isla hacia afuera (sin esto, al achicar o suavizar entraría el negro de afuera)."""
    c = c * ok[..., None]; ok = ok.astype(np.float32)
    for _ in range(n):
        s = np.zeros_like(c); k = np.zeros_like(ok)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx or dy: s += np.roll(np.roll(c, dy, 0), dx, 1); k += np.roll(np.roll(ok, dy, 0), dx, 1)
        f = (ok == 0) & (k > 0); c[f] = s[f] / k[f][:, None]; ok[f] = 1
    return c
def sin_ruido(c):
    h, a = c.shape[:2]; i = imagen(a, h); q = np.ones((h, a, 4), np.float32); q[..., :3] = c; i.pixels.foreach_set(q.ravel()); s = bpy.data.scenes.new("d"); s.render.engine = "CYCLES"; s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = a, h, 100; cam = bpy.data.objects.new("dc", bpy.data.cameras.new("dc")); s.collection.objects.link(cam); s.camera = cam; s.cycles.samples = 1
    s.use_nodes = True; t = s.node_tree; t.nodes.clear(); ni = t.nodes.new("CompositorNodeImage"); ni.image = i; dn = t.nodes.new("CompositorNodeDenoise"); dn.use_hdr = True; cp = t.nodes.new("CompositorNodeComposite"); t.links.new(ni.outputs[0], dn.inputs[0]); t.links.new(dn.outputs[0], cp.inputs[0]); s.render.image_settings.file_format = "OPEN_EXR"; s.render.image_settings.color_mode = "RGB"; s.render.image_settings.color_depth = "32"; f = os.path.join(SAL, f"_{MOD}_{PASE}.exr"); s.render.filepath = f; bpy.ops.render.render(write_still=True, scene=s.name); r = leer(bpy.data.images.load(f))[..., :3].copy(); os.remove(f); return r
def luz(c, lado, muestras):
    canal(c); im = imagen(lado); hornear(o, im, "DIFFUSE", muestras); q = leer(im); ok = q[..., 3] > .5; r = rellenar(q[..., :3].copy(), ok); r = np.maximum(sin_ruido(r), 0); return r.mean(2).astype(np.float16), ok
def brillo(c, k):
    for mt in {s.material for q in sc.objects if q.type == "MESH" for s in q.material_slots if s.material and "e" in s.material}:
        for nd in mt.node_tree.nodes:
            if nd.type == "BSDF_PRINCIPLED": nd.inputs["Emission Color"].default_value = (mt["e"][c],) * 3 + (1,); nd.inputs["Emission Strength"].default_value = k
# --- pases
if PASE == "malla":
    n = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", n); n = n.reshape(-1, 3); v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", li); p = v[li]; g = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
    mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); pul = np.array([bool(q.material.get("pulido", 0)) for q in o.material_slots])[mi]; lam = [[*c[1], *(c[2] if isinstance(c[2], tuple) else (0, 0))] for c in m.luces if c[0] == 0]
    guarda("malla", p=g(p), n=g(n), uv=uv.reshape(-1, 2), pulido=pul, choques=np.array(m.choques, np.float32), lamparas=np.array(lam, np.float32), area=cara3)
elif PASE == "color":
    im = imagen(LADO); hornear(o, im, "DIFFUSE", 24, True, False); q = leer(im).copy(); ok = q[..., 3] > .5; c = rellenar(q[..., :3], ok)
    ie = imagen(LADO); E_ = []
    for k in range(4): brillo(k, 1.0); hornear(o, ie, "EMIT", 2); E_.append(rellenar(leer(ie)[..., :3].copy(), ok, 3)[..., :1])
    guarda("color", c=c.astype(np.float16), e=np.concatenate(E_, 2).astype(np.float16), ok=ok)
elif PASE.startswith("luz"): r, ok = luz(int(PASE[3]), LADO // 2, 1024); guarda(PASE, l=r, ok=ok)
elif PASE.startswith("fina"): r, ok = luz(int(PASE[4]), LADO, 320); guarda(PASE, l=r, ok=ok)
elif PASE == "sondas":
    W, D = K.MED[MOD]; nx = round((W - .3) / .75) + 1; nz = max(4, round((D - .3) / .75) + 1); X = np.linspace(.15, W - .15, nx) if MOD != "pasillo" else np.linspace(0, W, nx); Z = np.linspace(.15, D - .15, nz); Y = np.array([.12, .71, 1.31, 1.90]); DIR = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]; H = 4 * nz; V = []; Fc = []; U = []; e = .004; dg = bpy.context.evaluated_depsgraph_get()
    val = np.ones((4, nz, nx), bool)
    for iy, y in enumerate(Y):                              # ¿el punto cayó adentro de un mueble? (mira hacia afuera: si ve reveses de caras, está adentro)
        for iz, z in enumerate(Z):
            for ix, x in enumerate(X):
                mal = tot = 0
                for a in range(14): t = a * 2.39996; u = 1 - (2 * a + 1) / 14; s_ = (1 - u * u) ** .5; d = Vector((s_ * np.cos(t), s_ * np.sin(t), u)); h = sc.ray_cast(dg, K.GB @ Vector((x, y, z)), d, distance=20); tot += h[0]; mal += h[0] and h[2].dot(d) > 0.02
                val[iy, iz, ix] = mal <= tot * .34
                for k, d in enumerate(DIR):
                    d = Vector(d); a = Vector((0, 1, 0)) if abs(d.y) < .5 else Vector((0, 0, 1)); b = a.cross(d); c = Vector((x, y, z)) + d * e; q = [c - b * e - a * e, c + b * e - a * e, c + b * e + a * e, c - b * e + a * e]; q = q if (q[1] - q[0]).cross(q[2] - q[0]).dot(d) > 0 else q[::-1]; j = len(V); V += [K.GB @ p for p in q]; Fc.append((j, j + 1, j + 2, j + 3)); u0 = (k * nx + ix) / (6 * nx); v0 = (iy * nz + iz) / H; du = 1 / (6 * nx); dv = 1 / H; U += [(u0 + du * .02, v0 + dv * .02), (u0 + du * .98, v0 + dv * .02), (u0 + du * .98, v0 + dv * .98), (u0 + du * .02, v0 + dv * .98)]
    ms = bpy.data.meshes.new("sondas"); ms.from_pydata(V, [], Fc); ul = ms.uv_layers.new(name="atlas"); ul.data.foreach_set("uv", [c for p in U for c in p]); mt = bpy.data.materials.new("sonda"); mt.use_nodes = True; mt.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0; mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (1, 1, 1, 1); ms.materials.append(mt); so = bpy.data.objects.new("sondas", ms); sc.collection.objects.link(so); so.visible_diffuse = so.visible_glossy = so.visible_shadow = so.visible_transmission = so.visible_camera = False
    G_ = []; E_ = []; cam = bpy.data.objects.new("pano", bpy.data.cameras.new("pano")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "PANO"; setattr(cam.data if hasattr(cam.data, "panorama_type") else cam.data.cycles, "panorama_type", "EQUIRECTANGULAR"); cam.location = K.GB @ Vector((W / 2, 1.45, D / 2)); cam.rotation_euler = (np.pi / 2, 0, 0); sc.render.resolution_x = 128; sc.render.resolution_y = 64; sc.render.image_settings.file_format = "OPEN_EXR"; sc.render.image_settings.color_depth = "32"
    for c in range(4):
        canal(c)
        if not any(not q.hide_render for L in obj_luz.values() for q in L) and bg.inputs[1].default_value == 0: G_.append(np.zeros((H, 6 * nx), np.float32)); E_.append(np.zeros((64, 128), np.float32)); continue
        im = imagen(6 * nx, H); hornear(so, im, "DIFFUSE", 2048); q = leer(im); G_.append(q[..., :3].mean(2).copy()); so.hide_render = True; cy.samples = max(1, int(512 * MU)); f = os.path.join(SAL, f"_{MOD}_p.exr"); sc.render.filepath = f; bpy.ops.render.render(write_still=True); E_.append(leer(bpy.data.images.load(f))[..., :3].mean(2).copy()); [q.__setattr__("hide_render", True) for L in obj_luz.values() for q in L]; bs = bg.inputs[1].default_value; bg.inputs[1].default_value = 0.0; brillo(c, 6.0); cy.max_bounces = 0; cy.samples = 16; [bpy.data.images.remove(i) for i in list(bpy.data.images) if i.filepath.endswith("_p.exr")]; bpy.ops.render.render(write_still=True); E_[-1] += leer(bpy.data.images.load(f))[..., :3].mean(2); brillo(c, 0.0); cy.max_bounces = 8; bg.inputs[1].default_value = bs; os.remove(f); so.hide_render = False
        for i in [i for i in bpy.data.images if i.filepath.endswith("_p.exr")]: bpy.data.images.remove(i)
    g = np.stack(G_, 0).reshape(4, 4, nz, 6, nx).transpose(0, 3, 1, 2, 4); guarda("sondas", g=g, valido=val, X=X, Y=Y, Z=Z, pano=np.stack(E_, 0))          # g[luz, dirección, alto, z, x]; pano: fila 0 = abajo, el centro mira a −z
