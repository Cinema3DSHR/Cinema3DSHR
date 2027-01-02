"""HORNEADO de una pieza del equipo: de la versión en alta a la de juego, en un mapa.   blender -b -P hornear.py -- <pieza.blend de atlas.py> <carpeta de salida> [muestras] [resolución] [superpuesto]
  <pieza>_relieve.png   normales (OpenGL)                <pieza>_dibujo.png   R = desgaste, G = sombra y trama, B = pintura blanca
  <pieza>.npz           la malla de juego: V, N y UV por esquina, zona (material) y «suelto» (cargadores que se pueden sacar) y «atado» (atar.py) por triángulo
El color no se hornea: G guarda cuánto más clara u oscura es cada parte que el color de su zona. Así el mismo mapa sirve para negro, coyote, oliva o el que se venda."""
import bpy, sys, os, math, json, numpy as np
A = sys.argv[sys.argv.index("--") + 1:]; F, OUT = A[:2]; MU = int(A[2]) if len(A) > 2 else 16; bpy.ops.wm.open_mainfile(filepath=F); TEX = os.environ.get("TEX", os.path.join(os.path.dirname(os.path.abspath(__file__)), "texturas"))
for i in bpy.data.images:
    if i.source == "FILE": i.filepath = os.path.join(TEX, bpy.path.basename(i.filepath.replace("\\", "/"))); i.reload(); assert i.size[0] > 0, "falta " + i.filepath
al, ju = bpy.data.objects["alta"], bpy.data.objects["juego"]; al0, ju0 = al, ju; RES = int(A[3]) if len(A) > 3 and int(A[3]) else int(ju["res"]); SS = int(A[4]) if len(A) > 4 else 2; n = os.path.basename(F)[:-6]; os.makedirs(OUT, exist_ok=True); S = bpy.context.scene
S.render.engine = "CYCLES"; S.cycles.device = "CPU"; S.cycles.samples = MU; S.cycles.use_denoising = False; S.cycles.max_bounces = 0; S.view_settings.view_transform = "Raw"; R = RES * SS
S.world = S.world or bpy.data.worlds.new("w")
zonas = [m["zona"] if "zona" in m else m.name.split(".")[0] for m in ju.data.materials]; cla = np.array([max(m.get("claridad", .02), .004) for m in ju.data.materials]); nombres = [m.name.split(".")[0] for m in ju.data.materials]
# la versión de juego: malla propia por triángulo
me = ju.data; T = len(me.polygons); g = lambda c, a, k, t=np.float32: (lambda q: (c.foreach_get(a, q), q.reshape(-1, k))[1])(np.zeros(len(c) * k, t)); V = g(me.vertices, "co", 3)[g(me.loops, "vertex_index", 1, np.int32).ravel()]; N = g(me.corner_normals, "vector", 3); U = g(me.uv_layers["u"].data, "uv", 2); mi = g(me.polygons, "material_index", 1, np.int32).ravel(); su, at = np.zeros(T, np.int32), np.zeros(T, np.int32); me.attributes["suelto"].data.foreach_get("value", su); me.attributes["atado"].data.foreach_get("value", at)
np.savez_compressed(OUT + "/%s.npz" % n, V=V, N=N, U=U, zona=np.array([nombres[i] for i in mi]), clase=np.array([zonas[i] for i in mi]), color=np.array([list(m.get("color", (0, 0, 0))) for m in ju.data.materials], np.float32)[mi], suelto=su, atado=at)
JAULA = float(os.environ.get("JAULA", .0115))          # de dónde sale el rayo: por encima de las cintas. Con 7,5 mm arrancaba debajo de ellas y salían manchas negras
def imagen(nom, k=1): i = bpy.data.images.new(nom, R // k, R // k, float_buffer=True, is_data=True); return i
def hornear(img, tipo, sel, mar=None):
    for m in ju.data.materials: m.use_nodes = True; t = m.node_tree; q = t.nodes.get("DESTINO") or t.nodes.new("ShaderNodeTexImage"); q.name = "DESTINO"; q.image = img; [setattr(x, "select", False) for x in t.nodes]; q.select = True; t.nodes.active = q
    bpy.ops.object.select_all(action="DESELECT"); [setattr(o, "hide_render", o is not ju and not (sel and o is al)) for o in S.objects]; (al.select_set(True) if sel else None); ju.select_set(True); bpy.context.view_layer.objects.active = ju; b = S.render.bake
    b.use_selected_to_active = sel; b.use_cage = sel; b.cage_extrusion = JAULA; b.max_ray_distance = JAULA + .0125; b.margin = 6 * SS if mar is None else mar; b.margin_type = "EXTEND"; b.normal_space = "TANGENT"
    bpy.ops.object.bake(type=tipo); p = np.zeros(img.size[0] * img.size[1] * 4, np.float32); img.pixels.foreach_get(p); return p.reshape(img.size[1], img.size[0], 4)
def emitir(o, f):
    for m in o.data.materials: t = m.node_tree; e = t.nodes.new("ShaderNodeEmission"); f(m, t, e); t.links.new(e.outputs[0], [q for q in t.nodes if q.type == "OUTPUT_MATERIAL" and q.is_active_output][0].inputs["Surface"])
def achicar(p): return p.reshape(RES, SS, RES, SS, -1).mean((1, 3))
def partir(o, sacar, nom):          # copia de la malla sin algunas caras
    import bmesh
    c = o.copy(); c.data = o.data.copy(); c.name = nom; S.collection.objects.link(c); m = bmesh.new(); m.from_mesh(c.data); l = m.faces.layers.int["suelto"]; bmesh.ops.delete(m, geom=[f for f in m.faces if sacar(f[l])], context="FACES"); N_ = o.data.corner_normals; q = [tuple(N_[k].vector) for p in o.data.polygons if not sacar(o.data.attributes["suelto"].data[p.index].value) for k in p.loop_indices]; m.to_mesh(c.data); m.free()
    if nom[:5] == "juego" and len(q) == len(c.data.loops): c.data.normals_split_custom_set(q)
    return c
# lo que se saca (cargadores, tiras del sombrero) se hornea aparte: abajo no puede quedar pintado lo que después no está
VU = [(al, ju)] if not su.any() or su.all() else [(partir(al, lambda s: s > 0, "alta0"), partir(ju, lambda s: s > 0, "juego0")), (al, partir(ju, lambda s: s == 0, "juego1"))]; r_ = []
for w, (al, ju) in enumerate(VU):
    nor = hornear(imagen("rel%d" % w), "NORMAL", True); print("HORNO relieve", w, flush=True)
    r_.append([al, ju, nor])
al, ju = al0, ju0; emitir(al0, lambda m, t, e: t.links.new(t.nodes["HORNO"].outputs[0], e.inputs[0]) if "HORNO" in t.nodes else None)
for w, r in enumerate(r_):
    al, ju, _ = r
    r.append(hornear(imagen("dib%d" % w), "EMIT", True)); print("HORNO dibujo", w, flush=True)
emitir(ju0, lambda m, t, e: setattr(e.inputs[0], "default_value", (max(m.get("claridad", .02), .004), 0, 0, 1)))
for w, r in enumerate(r_): al, ju = r[:2]; r.append(hornear(imagen("zon%d" % w), "EMIT", False)); r.append(hornear(imagen("mas%d" % w), "EMIT", False, 0)[..., 0] > .001)
nor, dib, zon = r_[0][2:5]
if len(r_) > 1:          # cada parte manda en lo suyo; el margen, el que tenga algo
    m0, m1 = r_[0][5], r_[1][5]; b_ = r_[1]; q = m1 | (~m0 & (zon[..., 0] < .001) & (b_[4][..., 0] > .001)); nor, dib, zon = (np.where(q[..., None], b_[k], r_[0][k]) for k in (2, 3, 4))
ju = ju0; v = achicar(nor[..., :3]) * 2 - 1; v /= np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6); nada = np.abs(achicar(nor[..., :3])).sum(-1) < .05; v[nada] = (0, 0, 1)
d, z = achicar(dib), achicar(zon); G = np.sqrt(np.clip(d[..., 1] / np.maximum(z[..., 0], .004) / 4, 0, 1)); G[(z[..., 0] < .002) | (d[..., 1] <= 0)] = .5; D = np.stack([np.clip(d[..., 0], 0, 1), G, np.clip(d[..., 2], 0, 1)], -1)
def guardar(p, f):
    a = np.concatenate([p, np.ones(p.shape[:2] + (1,))], -1).astype(np.float32); i = bpy.data.images.new(f, p.shape[1], p.shape[0], alpha=False, is_data=True); i.pixels.foreach_set(a.ravel()); i.filepath_raw = OUT + "/" + f; i.file_format = "PNG"; i.save()
guardar(v * .5 + .5, n + "_relieve.png"); guardar(D, n + "_dibujo.png"); print("HORNO LISTO", n, T, "triángulos", RES, "px | sin tocar %.1f %%" % (100 * nada.mean()), flush=True)
