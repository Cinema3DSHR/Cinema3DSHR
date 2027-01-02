"""Horneado de la textura del cuerpo de un personaje rehecho (Cycles CPU, sólo texturas; corre en Cinema3DSHR Actions).

Entrada: <id>_geo.blend de rehacer_personaje.py (original de Tripo + malla nueva con UV + esqueleto + guante ya pintado).
  1. RETOQUE de la textura de Tripo (retoque.py): sin la luz pintada, más nítida, color más limpio + alto del detalle fino.
  2. COLOR: el original emite su textura retocada → se proyecta sobre la malla nueva (seleccionado → activo).
  3. OCLUSIÓN de la malla nueva (el juego no tiene sombras: queda metida en el color, suave).
  4. NORMAL: relieve del original (alto del detalle de su textura + trama de tela) proyectado a la malla nueva.
Salida: <id>_color.png, <id>_normal.png, <id>_orm.png, <id>_real.glb (cuerpo + guante, con esqueleto), <id>_real.json.
Uso: blender -b -P hornear_personaje.py -- <id>_geo.blend <salida/> RES MUESTRAS
"""
import bpy, sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import retoque

A = sys.argv[sys.argv.index("--") + 1:]
BLEND, OUT, RES, MUESTRAS = A[0], A[1], int(A[2]), int(A[3])
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BLEND)
nuevo = [o for o in bpy.data.objects if o.type == "MESH" and "personaje" in o.keys()][0]
if nuevo.get("atlas_propio"):                  # sin retopología: se afina la textura en su propio atlas
    import hornear_atlas
    hornear_atlas.correr(BLEND, OUT, RES, MUESTRAS); sys.exit(0)
orig = bpy.data.objects["orig"]
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
NOMBRE = nuevo["personaje"]; U = float(nuevo["U"])
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = MUESTRAS
sc.render.bake.margin = 8

def sel(objs, activo=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = activo or objs[0]

def nodo(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        setattr(n, k, v)
    return n

def imagen(nombre, dato=False, res=RES):
    im = bpy.data.images.new(nombre, res, res, alpha=False, float_buffer=False)
    if dato:
        im.colorspace_settings.name = "Non-Color"
    return im

def guardar(im, nombre):
    im.filepath_raw = os.path.join(OUT, nombre); im.file_format = "PNG"; im.save()

def px(im):
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)

# 1. retoque de la textura del original
tex = None
for m in orig.data.materials:
    if m and m.use_nodes:
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE" and n.image:
                nm = n.image.name.lower()
                if tex is None or any(k in nm for k in ("albedo", "basecolor", "base_color", "diffuse")) or not any(k in tex.name.lower() for k in ("albedo", "basecolor", "base_color", "diffuse")) and not any(k in nm for k in ("normal", "orm", "rough", "metal")):
                    tex = n.image      # el albedo, no la normal ni el ORM (el orden de los nodos cambia según el GLB)
rgb = px(tex)[..., :3]
if tex.colorspace_settings.name != "sRGB":
    pass
UNI = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "uniformes.json"))).get(NOMBRE, {})
ret, alto = retoque.retocar(rgb, UNI)
h_, w_ = rgb.shape[:2]
im_ret = bpy.data.images.new("orig_retocada", w_, h_, alpha=False); im_ret.pixels.foreach_set(np.dstack([ret, np.ones((h_, w_), np.float32)]).ravel())
im_alto = bpy.data.images.new("orig_alto", w_, h_, alpha=False); im_alto.colorspace_settings.name = "Non-Color"
im_alto.pixels.foreach_set(np.dstack([alto, alto, alto, np.ones((h_, w_), np.float32)]).ravel())

def mat_orig_color():
    m = bpy.data.materials.new("orig_emite"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o_ = nodo(nt, "ShaderNodeOutputMaterial"); em = nodo(nt, "ShaderNodeEmission"); ti = nodo(nt, "ShaderNodeTexImage"); ti.image = im_ret
    nt.links.new(ti.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], o_.inputs[0]); return m

def mat_orig_relieve():
    m = bpy.data.materials.new("orig_relieve"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    ti = nodo(nt, "ShaderNodeTexImage"); ti.image = im_alto
    tc = nodo(nt, "ShaderNodeTexCoord"); n1 = nodo(nt, "ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 900.0
    n1.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
    mx = nodo(nt, "ShaderNodeMath", operation="MULTIPLY_ADD"); mx.inputs[1].default_value = 0.25
    nt.links.new(n1.outputs["Fac"], mx.inputs[0]); nt.links.new(ti.outputs[0], mx.inputs[2])
    bu = nodo(nt, "ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.6; bu.inputs["Distance"].default_value = 0.002 * U
    nt.links.new(mx.outputs[0], bu.inputs["Height"]); nt.links.new(bu.outputs[0], b.inputs["Normal"]); return m

def poner_orig(m):
    orig.data.materials.clear(); orig.data.materials.append(m)

# destino: material 0 = imagen a hornear; material 1 (guante, ya pintado) escribe en una imagen de descarte
mat_guante = nuevo.data.materials[1] if len(nuevo.data.materials) > 1 else None
descarte = bpy.data.images.new("descarte", 16, 16)
mat_desc = bpy.data.materials.new("descarte"); mat_desc.use_nodes = True
_t = mat_desc.node_tree.nodes.new("ShaderNodeTexImage"); _t.image = descarte; mat_desc.node_tree.nodes.active = _t
def destino(im):
    m = bpy.data.materials.new("destino"); m.use_nodes = True; nt = m.node_tree
    t = nodo(nt, "ShaderNodeTexImage"); t.image = im; nt.nodes.active = t
    nuevo.data.materials[0] = m
    if mat_guante:
        nuevo.data.materials[1] = mat_desc

def bake(tipo, desde_original, **kw):
    # el original está superpuesto a la malla nueva: en los horneados propios (oclusión) tiene que estar fuera del render,
    # si no tapa toda la superficie y la oclusión sale negra
    orig.hide_render = not desde_original
    sel([orig, nuevo] if desde_original else [nuevo], nuevo)
    if not desde_original:
        orig.select_set(False); orig.hide_set(True)
    b = sc.render.bake
    b.use_selected_to_active = desde_original
    if desde_original:
        b.cage_extrusion = 0.012 * U; b.max_ray_distance = 0.04 * U
    bpy.ops.object.bake(type=tipo, **kw)

# pose de reposo (sin esqueleto) para hornear
for ob in (nuevo, orig):
    for mod in ob.modifiers:
        if mod.type == "ARMATURE":
            mod.show_render = False; mod.show_viewport = False

I = {}
I["col"] = imagen(NOMBRE + "_col"); destino(I["col"]); poner_orig(mat_orig_color()); bake("EMIT", True)
sc.world = sc.world or bpy.data.worlds.new("mundo")
sc.world.light_settings.distance = 0.15 * U
I["ao"] = imagen(NOMBRE + "_ao", True); destino(I["ao"]); bake("AO", False)
# oclusión CORTA: marca las uniones reales entre piezas (chaleco sobre camisa, bolsillos, cinturón, rodilleras)
if sc.world is None:
    sc.world = bpy.data.worlds.new("mundo")
d_larga = sc.world.light_settings.distance
sc.world.light_settings.distance = 0.012 * U
I["cav"] = imagen(NOMBRE + "_cav", True); destino(I["cav"]); bake("AO", False)
sc.world.light_settings.distance = d_larga
I["nor"] = imagen(NOMBRE + "_nor", True); destino(I["nor"]); poner_orig(mat_orig_relieve()); bake("NORMAL", True, normal_space="TANGENT")

col = px(I["col"]); ao = px(I["ao"]); cav = px(I["cav"])
# oclusión suave + uniones marcadas dentro del color (el juego no tiene sombras)
c = col[..., :3] * (ao[..., :1] * 0.35 + 0.65) * (np.clip(cav[..., :1], 0, 1) ** 1.5 * 0.5 + 0.5)
fin_c = imagen(NOMBRE + "_color"); fin_c.pixels.foreach_set(np.dstack([np.clip(c, 0, 1), np.ones((RES, RES, 1), np.float32)]).ravel())
guardar(fin_c, NOMBRE + "_color.png")
orm = np.dstack([ao[..., 0] * cav[..., 0] * 0.6 + 0.4, np.full((RES, RES), 0.85, np.float32), np.zeros((RES, RES), np.float32), np.ones((RES, RES), np.float32)])
fin_o = imagen(NOMBRE + "_orm", True); fin_o.pixels.foreach_set(orm.ravel()); guardar(fin_o, NOMBRE + "_orm.png")
guardar(I["nor"], NOMBRE + "_normal.png")

# GLB final: cuerpo con sus texturas + guante pintado, con el esqueleto
m = bpy.data.materials.new(NOMBRE + "_cuerpo"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
t1 = nodo(nt, "ShaderNodeTexImage"); t1.image = fin_c
t2 = nodo(nt, "ShaderNodeTexImage"); t2.image = I["nor"]
nm = nodo(nt, "ShaderNodeNormalMap")
nt.links.new(t1.outputs[0], b.inputs["Base Color"]); nt.links.new(t2.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
b.inputs["Roughness"].default_value = 0.85
nuevo.data.materials[0] = m
if mat_guante:
    nuevo.data.materials[1] = mat_guante
for mod in nuevo.modifiers:
    if mod.type == "ARMATURE":
        mod.show_render = True; mod.show_viewport = True
orig.hide_set(True)
sel([arm, nuevo], nuevo); orig.select_set(False)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, NOMBRE + "_real.glb"), export_format="GLB", use_selection=True,
                          export_skins=True, export_animations=False, export_image_format="AUTO")
for k in ("guante_color", "guante_normal", "guante_orm"):
    im = bpy.data.images.get(NOMBRE + "_" + k)
    if im:
        im.filepath_raw = os.path.join(OUT, NOMBRE + "_" + k + ".png"); im.file_format = "PNG"; im.save()
json.dump({"personaje": NOMBRE, "tri": len(nuevo.data.polygons), "res": RES, "muestras": MUESTRAS, "retoque": True},
          open(os.path.join(OUT, NOMBRE + "_real.json"), "w"))
print("LISTO", NOMBRE)
