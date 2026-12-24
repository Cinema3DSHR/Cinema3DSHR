"""HORNO DE MAPAS · paso 2 (una máquina por tesela): lo ejecuta arte.py al final, con la escena fina armada, si está HORNO=<número o nombre de tesela>.
Proyecta la escena fina (relieve, tornillos, óxido, luz de Cycles) sobre las caras livianas de la tesela y guarda un EXR lineal sin ruido.
Entrada: horno/<mapa>.npz (horno_preparar.py). Salida: SAL (…/<tesela>.exr)."""
Z = np.load(os.path.join(AQUI, "horno", T["horno"] + ".npz")); nom = [str(x) for x in Z["nombre"]]; H_ = os.environ["HORNO"]; it = nom.index(H_) if H_ in nom else int(H_)
W, H = [int(x) for x in Z["dim"][it]]; s_ = Z["t"] == it; Vt = Z["v"][s_].reshape(-1, 3).astype(float); Ut = Z["uv"][s_].reshape(-1, 2).astype(float) / (W, H); nt_ = len(Vt) // 3; tipo = nom[it][0]
me = bpy.data.meshes.new("blanco"); me.from_pydata([(x, -z, y) for x, y, z in Vt.tolist()], [], [(i * 3, i * 3 + 1, i * 3 + 2) for i in range(nt_)]); uvl = me.uv_layers.new(name="atlas"); uvl.data.foreach_set("uv", Ut.ravel())
bl = bpy.data.objects.new("blanco", me); COL.objects.link(bl); mb = bpy.data.materials.new("blanco"); mb.use_nodes = True; me.materials.append(mb); nd = mb.node_tree.nodes.new("ShaderNodeTexImage"); mb.node_tree.nodes.active = nd
fuente = [o for o in sc.objects if o.type == "MESH" and o.get("tipo") == "mapa" and o.name.startswith("m_")]; print("tesela", nom[it], W, H, "triángulos", nt_, "fuentes", len(fuente), flush=True)
# Caras dadas vuelta: el juego las dibuja de los dos lados y no se notan, pero acá la luz se calcula del lado de la normal → negro. Cada cara fina que
# mira al revés que la cara liviana que tiene encima (a menos de 4 cm) se da vuelta.
from mathutils.bvhtree import BVHTree; import bmesh
Vg = Z["v"].reshape(-1, 3).astype(float); Vg = np.stack([Vg[:, 0], -Vg[:, 2], Vg[:, 1]], 1); arb = BVHTree.FromPolygons(Vg.tolist(), [(i * 3, i * 3 + 1, i * 3 + 2) for i in range(len(Vg) // 3)]); caja_ = [f(Vt[:, i]) for f in (np.min, np.max) for i in (0, 2, 1)]
vueltas = 0
for o in fuente:
    bm = bmesh.new(); bm.from_mesh(o.data); mal = []; M_ = o.matrix_world; R_ = M_.to_3x3()
    for f in bm.faces:
        p_ = M_ @ f.calc_center_median()
        if not (caja_[0] - 1 < p_.x < caja_[3] + 1 and -caja_[4] - 1 < p_.y < -caja_[1] + 1 and caja_[2] - 1 < p_.z < caja_[5] + 1): continue
        n_ = (R_ @ f.normal).normalized(); q_ = [(h[3], n_.dot(h[1])) for h in arb.find_nearest_range(p_, 0.04)]
        if q_ and min(d for d, _ in q_) + 0.004 >= min([d for d, c in q_ if c < -0.5] or [9]) and not any(c > 0.5 and d < min(e for e, _ in q_) + 0.004 for d, c in q_): mal.append(f)
    if mal: bmesh.ops.reverse_faces(bm, faces=mal); o.data = o.data.copy() if o.data.users > 1 else o.data; bm.to_mesh(o.data); o.data.update(); vueltas += len(mal); print("  vuelta", o.name, len(mal), "de", len(bm.faces), flush=True)
    bm.free()
print("caras dadas vuelta:", vueltas, flush=True)
# Blender hornea pieza por pieza (y vuelve a cargar la escena cada vez): sólo las que tocan esta tesela; las demás quedan para la luz y las sombras.
def toca(o): e = [o.matrix_world @ Vector(c) for c in o.bound_box]; return all(min(v[i] for v in e) < b + 0.12 and max(v[i] for v in e) > a_ - 0.12 for i, a_, b in ((0, caja_[0], caja_[3]), (1, -caja_[4], -caja_[1]), (2, caja_[2], caja_[5])))
fuente = [o for o in fuente if toca(o)]; print("fuentes que tocan", len(fuente), flush=True)
sac, lejos = {"w": (0.045, 0.11), "p": (0.045, 0.11), "o": (0.022, 0.06), "t": (0.008, 0.03)}[tipo]
KL = T.get("lamparas", 1.0)                                                     # las lámparas del mapa alumbran de verdad (en el juego son un punto pintado)
for x, y, z, dx, dy, dz, tl in json.loads(str(Z["luces"])):
    l_ = bpy.data.lights.new("lamp", "POINT" if tl != "sala" else "AREA"); l_.energy = {"puerta": 60, "sala": 90}.get(tl, 45) * KL; l_.color = (1.0, 0.80, 0.55)
    if tl == "sala": l_.shape = "RECTANGLE"; l_.size = 1.4; l_.size_y = 0.3
    else: l_.shadow_soft_size = 0.15
    ol = bpy.data.objects.new("lamp", l_); COL.objects.link(ol); ol.location = gb((x, y, z)); ol.rotation_euler = gb((dx, dy, dz)).to_track_quat("-Z", "Y").to_euler()
for o in sc.objects:
    if o.type == "FONT": o.hide_render = True                                   # las letras las pone el juego (si no, del lado en espejo saldrían al revés)
def img(n, esp="Linear Rec.709"): i = bpy.data.images.new(n, W, H, alpha=True, float_buffer=True); i.colorspace_settings.name = esp; return i
bk = sc.render.bake; bk.use_selected_to_active = True; bk.cage_extrusion = sac; bk.max_ray_distance = lejos; bk.use_cage = False; bk.margin = 2; bk.margin_type = "EXTEND"; bk.use_clear = True; bk.target = "IMAGE_TEXTURES"
bpy.ops.object.select_all(action="DESELECT")
for o in fuente: o.select_set(True)
bl.select_set(True); bpy.context.view_layer.objects.active = bl; bpy.context.view_layer.update()
cy.use_denoising = False; cy.max_bounces = 7; cy.diffuse_bounces = 6; sc.render.film_transparent = False
a = img("a"); nd.image = a; bk.use_pass_direct = bk.use_pass_indirect = True; import time; t0 = time.time(); bpy.ops.object.bake(type="COMBINED"); print("luz", round(time.time() - t0), "s", flush=True)
cy.samples = 4; al = img("al"); nd.image = al; bk.use_pass_direct = bk.use_pass_indirect = False; bk.use_pass_color = True; bpy.ops.object.bake(type="DIFFUSE")
no = img("no", "Non-Color"); nd.image = no; bk.normal_space = "OBJECT"; bk.normal_r, bk.normal_g, bk.normal_b = "POS_X", "POS_Y", "POS_Z"; bpy.ops.object.bake(type="NORMAL")
q = np.empty(W * H * 4, dtype=np.float32); no.pixels.foreach_get(q); q = q.reshape(-1, 4); q[:, :3] = q[:, :3] * 2 - 1; no.pixels.foreach_set(q.ravel())
ds = bpy.data.scenes.new("den"); ds.render.engine = "BLENDER_WORKBENCH"; ds.render.resolution_x, ds.render.resolution_y, ds.render.resolution_percentage = W, H, 100
ca = bpy.data.objects.new("dc", bpy.data.cameras.new("dc")); ds.collection.objects.link(ca); ds.camera = ca; ds.use_nodes = True; t = ds.node_tree; t.nodes.clear()
def ni(i): x = t.nodes.new("CompositorNodeImage"); x.image = i; return x.outputs["Image"]
cp = t.nodes.new("CompositorNodeComposite")
if tipo == "t": t.links.new(ni(a), cp.inputs[0])                             # tornillos: un color por cara (limpiar el ruido mezclaría vecinos)
else:
    dn = t.nodes.new("CompositorNodeDenoise"); dn.prefilter = "ACCURATE"; dn.use_hdr = True; t.links.new(ni(a), dn.inputs["Image"]); t.links.new(ni(al), dn.inputs["Albedo"]); t.links.new(ni(no), dn.inputs["Normal"]); t.links.new(dn.outputs[0], cp.inputs[0])
ds.render.image_settings.file_format = "OPEN_EXR"; ds.render.image_settings.color_mode = "RGB"; ds.render.image_settings.color_depth = "16"; ds.render.image_settings.exr_codec = "DWAA"; ds.render.filepath = SAL; bpy.ops.render.render(write_still=True, scene="den")
t.links.new(ni(al), cp.inputs[0]); ds.render.filepath = SAL.replace(".exr", "_color.exr"); bpy.ops.render.render(write_still=True, scene="den")      # el color sin luz: horno_juntar.py le suma la luz mínima
if os.environ.get("VER"):                                                       # para mirar en la sesión
    ds.view_settings.view_transform = "AgX"; ds.view_settings.look = T["revelado"].get("aspecto", "AgX - Medium High Contrast"); ds.view_settings.exposure = T["revelado"].get("exposicion", 0.0); ds.render.image_settings.file_format = "PNG"; ds.render.image_settings.color_depth = "8"; ds.render.filepath = SAL.replace(".exr", ".png"); bpy.ops.render.render(write_still=True, scene="den")
print("LISTO", nom[it], flush=True)
