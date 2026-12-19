"""Texturas realistas PROPIAS para un arma de Extracción Vertical (sin Tripo3D): forma más linda + desgaste + horneado a imágenes livianas.

Pedido del dueño (18/12/2026): «en vez de gastar en Tripo, hacé vos las texturas, con desgaste y realismo, que se vean muy bien en 1.ª persona
y que las armas sean livianas». Muestra con el M4A1 (referencia: M4A1 real con cajón de aluminio anodizado negro mate y accesorios de
polímero FDE, «flat dark earth»).

Pasos (todo en un solo .blend en memoria; Cycles en CPU sólo para HORNEAR texturas, nunca un render de imagen):
  1. Importa el GLB original (colores lisos por material) y une todo en un objeto.
  2. FORMA: une vértices repetidos, suaviza por ángulo y pondera normales. Las aristas se REDONDEAN en la textura de relieve
     (nodo Bevel horneado a la normal), sin sumar triángulos.
  3. Despliega UV nuevo (proyección inteligente + empaquetado) en un solo atlas.
  4. MATERIALES procedurales por rol (según el nombre del material original):
       anodizado: negro mate con leve variación; aristas gastadas que muestran aluminio; rayones finos; polvo en los huecos.
       fde:       polímero tierra con grano fino; roce más claro y liso en las aristas; polvo en los huecos.
       punto:     punto rojo de la mira (emisivo).
     Las máscaras salen de la forma: aristas convexas = nodo Bevel vs normal real (sin los rincones cóncavos, por AO);
     huecos = AO. Se cortan con ruido para que no queden líneas parejas.
  5. Hornea: color, rugosidad, metal, AO y normal (relieve fino del grano y los rayones) a `res` px y arma el ORM (R=AO, G=rug., B=metal).
  6. Exporta GLB con esas 3 texturas (color JPEG, normal y ORM PNG) + las imágenes sueltas.

Uso: blender -b -P texturizar_arma.py -- <arma.glb> <salida/> <res px> <muestras> [--solo-geo | --mosaico G k | --ensamblar <dir> G]
"""
import bpy, bmesh, sys, os, math, json

A = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT, RES, MUESTRAS = A[0], A[1], int(A[2]), int(A[3])
SOLO_GEO = "--solo-geo" in A
# REPARTO EN 60 MÁQUINAS (dueño: «tenés 60 máquinas, usalas»): la textura se parte en G×G mosaicos; cada máquina hornea UNO
# (--mosaico G k: las UV se escalan para que sólo ese pedazo caiga en la imagen) y una última máquina los junta (--ensamblar <dir> G).
MOSAICO = (int(A[A.index("--mosaico") + 1]), int(A[A.index("--mosaico") + 2])) if "--mosaico" in A else None
ENSAMBLAR = (A[A.index("--ensamblar") + 1], int(A[A.index("--ensamblar") + 2])) if "--ensamblar" in A else None
os.makedirs(OUT, exist_ok=True)
NOMBRE = os.path.splitext(os.path.basename(GLB))[0]

def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]

# Referencias de color (sRGB): anodizado negro mate ≈ #27282b; aluminio expuesto ≈ #a3a6aa; polímero FDE ≈ #a2937a (Magpul FDE varía
# entre #ada092 y tonos más oscuros según la luz); polvo ≈ #6b6356.
C_ANOD, C_ALU, C_FDE, C_FDE_ROCE, C_POLVO = srgb("27282b"), srgb("a3a6aa"), srgb("a2937a"), srgb("b9ab92"), srgb("6b6356")

# ------------------------------------------------------------------------------------------------ 1. importar
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
mallas = [o for o in bpy.context.scene.objects if o.type == "MESH"]
for o in bpy.context.scene.objects:
    o.select_set(o in mallas)
bpy.context.view_layer.objects.active = mallas[0]
if len(mallas) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
tri0 = sum(len(p.vertices) - 2 for p in ob.data.polygons)

def rol(nombre):
    n = nombre.lower()
    if "emis" in n or "dot" in n or "red" in n:
        return "punto"
    if "yellow" in n or "tan" in n or "fde" in n or "amar" in n:
        return "fde"
    return "anodizado"

roles = [rol(m.name) if m else "anodizado" for m in ob.data.materials]
print("materiales:", [(m.name if m else None) for m in ob.data.materials], "→", roles)

# ------------------------------------------------------------------------------------------------ 2. forma
bm = bmesh.new()
bm.from_mesh(ob.data)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00005)
bm.to_mesh(ob.data)
bm.free()
for p in ob.data.polygons:
    p.use_smooth = True
# Sin bisel de geometría (duplicaba los triángulos): el redondeado de las aristas va HORNEADO en la textura de relieve (nodo Bevel → normal).
# Acá sólo se suaviza por ángulo (las aristas de más de 35° quedan vivas) y se ponderan las normales por área: las caras grandes quedan planas.
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35), keep_sharp_edges=True)
wn = ob.modifiers.new("normales", "WEIGHTED_NORMAL")
wn.keep_sharp = True
wn.mode = "FACE_AREA_WITH_ANGLE"
bpy.ops.object.modifier_apply(modifier="normales")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.quads_convert_to_tris()
bpy.ops.object.mode_set(mode="OBJECT")
tri1 = len(ob.data.polygons)
print("triángulos: %d → %d" % (tri0, tri1))

# ------------------------------------------------------------------------------------------------ 3. UV
while ob.data.uv_layers:
    ob.data.uv_layers.remove(ob.data.uv_layers[0])
ob.data.uv_layers.new(name="UV")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
bpy.ops.uv.pack_islands(rotate=True, margin=0.003)
bpy.ops.object.mode_set(mode="OBJECT")

if SOLO_GEO:
    json.dump({"tri_original": tri0, "tri_final": tri1, "roles": roles}, open(os.path.join(OUT, NOMBRE + "_geo.json"), "w"))
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, NOMBRE + "_geo.glb"), export_format="GLB", use_selection=False)
    print("LISTO (sólo forma)")
    sys.exit(0)

# ------------------------------------------------------------------------------------------------ 4. materiales procedurales
def nodo(nt, tipo, x, y, **kw):
    n = nt.nodes.new(tipo)
    n.location = (x, y)
    for k, v in kw.items():
        if k.startswith("in_"):
            n.inputs[k[3:].replace("_", " ")].default_value = v
        else:
            setattr(n, k, v)
    return n

def mat_proc(r):
    m = bpy.data.materials.new("proc_" + r)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    L = nt.links.new
    out = nodo(nt, "ShaderNodeOutputMaterial", 1400, 0)
    bsdf = nodo(nt, "ShaderNodeBsdfPrincipled", 1100, 0)
    L(bsdf.outputs[0], out.inputs[0])
    if r == "punto":
        bsdf.inputs["Base Color"].default_value = srgb("ff2a1a")
        bsdf.inputs["Emission Color"].default_value = srgb("ff2a1a")
        bsdf.inputs["Emission Strength"].default_value = 4.0
        bsdf.inputs["Roughness"].default_value = 0.3
        return m
    tc = nodo(nt, "ShaderNodeTexCoord", -1400, 0)
    # aristas convexas: diferencia entre la normal biselada (radio 1,6 mm) y la real; sin rincones cóncavos (AO exterior bajo)
    bev = nodo(nt, "ShaderNodeBevel", -1200, 300, samples=16)
    bev.inputs["Radius"].default_value = 0.0016
    geo = nodo(nt, "ShaderNodeNewGeometry", -1200, 100)
    dif = nodo(nt, "ShaderNodeVectorMath", -1000, 250, operation="DISTANCE")
    L(bev.outputs[0], dif.inputs[0]); L(geo.outputs["Normal"], dif.inputs[1])
    ao = nodo(nt, "ShaderNodeAmbientOcclusion", -1200, -150, samples=16, only_local=True)
    ao.inputs["Distance"].default_value = 0.025
    convexo = nodo(nt, "ShaderNodeMath", -800, 250, operation="MULTIPLY")
    rmp = nodo(nt, "ShaderNodeMapRange", -1000, 50)
    rmp.inputs["From Min"].default_value = 0.75; rmp.inputs["From Max"].default_value = 0.95
    L(ao.outputs["AO"], rmp.inputs["Value"])
    L(dif.outputs["Value"], convexo.inputs[0]); L(rmp.outputs[0], convexo.inputs[1])
    # ruido que corta el desgaste (escala en metros del objeto: manchas de ~3–8 mm)
    rui = nodo(nt, "ShaderNodeTexNoise", -1000, 500)
    rui.inputs["Scale"].default_value = 180.0; rui.inputs["Detail"].default_value = 10.0; rui.inputs["Roughness"].default_value = 0.65
    L(tc.outputs["Object"], rui.inputs["Vector"])
    gast = nodo(nt, "ShaderNodeMath", -600, 300, operation="MULTIPLY")
    L(convexo.outputs[0], gast.inputs[0]); L(rui.outputs["Fac"], gast.inputs[1])
    mask = nodo(nt, "ShaderNodeMapRange", -400, 300)
    mask.inputs["From Min"].default_value = 0.18 if r == "anodizado" else 0.14
    mask.inputs["From Max"].default_value = 0.30 if r == "anodizado" else 0.32
    L(gast.outputs[0], mask.inputs["Value"])
    # rayones finos: ruido estirado en una dirección, umbral alto
    map_r = nodo(nt, "ShaderNodeMapping", -1200, 700)
    map_r.inputs["Scale"].default_value = (900.0, 25.0, 25.0)
    map_r.inputs["Rotation"].default_value = (0.3, 0.5, 0.2)
    L(tc.outputs["Object"], map_r.inputs["Vector"])
    ray = nodo(nt, "ShaderNodeTexNoise", -1000, 750)
    ray.inputs["Scale"].default_value = 1.0; ray.inputs["Detail"].default_value = 2.0
    L(map_r.outputs[0], ray.inputs["Vector"])
    ray_m = nodo(nt, "ShaderNodeMapRange", -800, 750)
    ray_m.inputs["From Min"].default_value = 0.66; ray_m.inputs["From Max"].default_value = 0.70
    L(ray.outputs["Fac"], ray_m.inputs["Value"])
    rui2 = nodo(nt, "ShaderNodeTexNoise", -1000, 950)
    rui2.inputs["Scale"].default_value = 35.0
    L(tc.outputs["Object"], rui2.inputs["Vector"])
    ray_c = nodo(nt, "ShaderNodeMath", -600, 750, operation="MULTIPLY")
    L(ray_m.outputs[0], ray_c.inputs[0]); L(rui2.outputs["Fac"], ray_c.inputs[1])
    ray_f = nodo(nt, "ShaderNodeMath", -400, 750, operation="MULTIPLY")
    ray_f.inputs[1].default_value = 0.55 if r == "anodizado" else 0.25
    L(ray_c.outputs[0], ray_f.inputs[0])
    desg = nodo(nt, "ShaderNodeMath", -200, 400, operation="MAXIMUM", use_clamp=True)
    L(mask.outputs[0], desg.inputs[0]); L(ray_f.outputs[0], desg.inputs[1])
    # polvo en los huecos
    polvo = nodo(nt, "ShaderNodeMapRange", -800, -150)
    polvo.inputs["From Min"].default_value = 0.55; polvo.inputs["From Max"].default_value = 0.15
    L(ao.outputs["AO"], polvo.inputs["Value"])
    pv = nodo(nt, "ShaderNodeMath", -600, -150, operation="MULTIPLY")
    pv.inputs[1].default_value = 0.45
    L(polvo.outputs[0], pv.inputs[0])
    # variación suave del color base (manchas grandes)
    var = nodo(nt, "ShaderNodeTexNoise", -1000, -450)
    var.inputs["Scale"].default_value = 14.0; var.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], var.inputs["Vector"])
    base = nodo(nt, "ShaderNodeMix", -400, -300, data_type="RGBA")
    base.inputs["A"].default_value = [c * 0.82 for c in (C_ANOD if r == "anodizado" else C_FDE)]
    base.inputs["B"].default_value = [c * 1.12 for c in (C_ANOD if r == "anodizado" else C_FDE)]
    L(var.outputs["Fac"], base.inputs["Factor"])
    col_d = nodo(nt, "ShaderNodeMix", -100, -100, data_type="RGBA")
    col_d.inputs["B"].default_value = C_ALU if r == "anodizado" else C_FDE_ROCE
    L(base.outputs["Result"], col_d.inputs["A"]); L(desg.outputs[0], col_d.inputs["Factor"])
    col = nodo(nt, "ShaderNodeMix", 200, -100, data_type="RGBA")
    col.inputs["B"].default_value = C_POLVO
    L(col_d.outputs["Result"], col.inputs["A"]); L(pv.outputs[0], col.inputs["Factor"])
    L(col.outputs["Result"], bsdf.inputs["Base Color"])
    # rugosidad y metal
    r_base, r_desg = (0.52, 0.28) if r == "anodizado" else (0.72, 0.48)
    rg = nodo(nt, "ShaderNodeMapRange", 200, 150)
    rg.inputs["To Min"].default_value = r_base; rg.inputs["To Max"].default_value = r_desg
    L(desg.outputs[0], rg.inputs["Value"])
    rg2 = nodo(nt, "ShaderNodeMath", 450, 150, operation="ADD", use_clamp=True)
    L(rg.outputs[0], rg2.inputs[0]); L(pv.outputs[0], rg2.inputs[1])
    L(rg2.outputs[0], bsdf.inputs["Roughness"])
    if r == "anodizado":
        mt = nodo(nt, "ShaderNodeMapRange", 200, 350)
        mt.inputs["To Min"].default_value = 0.25; mt.inputs["To Max"].default_value = 1.0
        L(desg.outputs[0], mt.inputs["Value"])
        L(mt.outputs[0], bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = 0.0
    # relieve fino: grano (polímero más marcado) + rayones hundidos
    gr = nodo(nt, "ShaderNodeTexNoise", 200, 600)
    gr.inputs["Scale"].default_value = 2200.0 if r == "fde" else 1400.0; gr.inputs["Detail"].default_value = 3.0
    L(tc.outputs["Object"], gr.inputs["Vector"])
    alt = nodo(nt, "ShaderNodeMath", 450, 600, operation="SUBTRACT")
    L(gr.outputs["Fac"], alt.inputs[0]); L(ray_f.outputs[0], alt.inputs[1])
    bump = nodo(nt, "ShaderNodeBump", 800, 400)
    bump.inputs["Strength"].default_value = 0.35 if r == "fde" else 0.15
    bump.inputs["Distance"].default_value = 0.0004
    L(alt.outputs[0], bump.inputs["Height"])
    L(bev.outputs[0], bump.inputs["Normal"])        # aristas redondeadas (radio 1,6 mm) + grano y rayones → se hornean en la normal
    L(bump.outputs[0], bsdf.inputs["Normal"])
    return m

orig = list(ob.data.materials)
proc = {r: mat_proc(r) for r in set(roles)}
for i, r in enumerate(roles):
    ob.data.materials[i] = proc[r]

# ------------------------------------------------------------------------------------------------ 5. hornear (por mosaico) o ensamblar
import numpy as np
PASADAS = ["col", "rug", "ao", "nor", "met"]
DATO = {"col": False, "rug": True, "ao": True, "nor": True, "met": True}

def imagen(nombre, dato=False, lado=RES):
    im = bpy.data.images.new(nombre, lado, lado, alpha=False, float_buffer=False)
    if dato:
        im.colorspace_settings.name = "Non-Color"
    return im

def px(im):
    w, h = im.size
    a = np.empty(w * h * 4, dtype=np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(h, w, 4)

def guardar(im, nombre, fmt="PNG"):
    im.filepath_raw = os.path.join(OUT, nombre)
    im.file_format = fmt
    im.save()

if ENSAMBLAR is None:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = MUESTRAS
    sc.render.bake.margin = 8
    sc.render.bake.use_selected_to_active = False
    lado = RES
    if MOSAICO:
        G, k = MOSAICO
        lado = RES // G
        ox, oy = k % G, k // G
        uv = ob.data.uv_layers.active.data
        co = np.empty(len(uv) * 2, dtype=np.float32)
        uv.foreach_get("uv", co)
        co = co.reshape(-1, 2)
        co[:, 0] = co[:, 0] * G - ox
        co[:, 1] = co[:, 1] * G - oy
        uv.foreach_set("uv", co.ravel())
        print("mosaico %d de %d×%d (%d px)" % (k, G, G, lado))

    def poner_destino(im):
        for m in proc.values():
            nt = m.node_tree
            n = nt.nodes.get("destino") or nt.nodes.new("ShaderNodeTexImage")
            n.name = "destino"
            n.image = im
            nt.nodes.active = n

    def hornear(tipo, im, **kw):
        poner_destino(im)
        bpy.ops.object.bake(type=tipo, **kw)
        print("horneado", tipo, im.name)

    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    I = {n: imagen(n, DATO[n], lado) for n in PASADAS}
    hornear("DIFFUSE", I["col"], pass_filter={"COLOR"})
    hornear("ROUGHNESS", I["rug"])
    hornear("AO", I["ao"])
    hornear("NORMAL", I["nor"], normal_space="TANGENT")
    for r, m in proc.items():                     # metal: se conecta el metal a la emisión y se hornea EMIT
        nt = m.node_tree
        b = nt.nodes["Principled BSDF"]
        e = nt.nodes.new("ShaderNodeEmission"); e.name = "emit_met"
        lk = [l for l in nt.links if l.to_socket == b.inputs["Metallic"]]
        if lk:
            nt.links.new(lk[0].from_socket, e.inputs["Color"])
        else:
            v = b.inputs["Metallic"].default_value
            e.inputs["Color"].default_value = (v, v, v, 1)
        nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
    hornear("EMIT", I["met"])
    if MOSAICO:
        for n in PASADAS:
            guardar(I[n], "%s_m%03d_%s.png" % (NOMBRE, MOSAICO[1], n))
        print("LISTO mosaico", MOSAICO[1])
        sys.exit(0)
else:
    # juntar los G×G mosaicos (fila 0 = abajo: Blender guarda las imágenes desde abajo)
    D, G = ENSAMBLAR
    T = RES // G
    I = {}
    for n in PASADAS:
        big = np.zeros((RES, RES, 4), dtype=np.float32)
        for k in range(G * G):
            f = os.path.join(D, "%s_m%03d_%s.png" % (NOMBRE, k, n))
            t = bpy.data.images.load(f)
            if DATO[n]:
                t.colorspace_settings.name = "Non-Color"
            ox, oy = k % G, k // G
            big[oy * T:(oy + 1) * T, ox * T:(ox + 1) * T] = px(t)
            bpy.data.images.remove(t)
        I[n] = imagen(n, DATO[n])
        I[n].pixels.foreach_set(big.ravel())
        print("ensamblado", n)

# ORM (glTF: R = oclusión, G = rugosidad, B = metal)
orm = np.ones((RES, RES, 4), dtype=np.float32)
orm[..., 0] = px(I["ao"])[..., 0] * 0.6 + 0.4      # AO suave (la luz del juego ya oscurece)
orm[..., 1] = px(I["rug"])[..., 0]
orm[..., 2] = px(I["met"])[..., 0]
I_ORM = imagen("orm", True)
I_ORM.pixels.foreach_set(orm.ravel())
I_COL, I_NOR = I["col"], I["nor"]
guardar(I_COL, NOMBRE + "_color.png")
guardar(I_NOR, NOMBRE + "_normal.png")
guardar(I_ORM, NOMBRE + "_orm.png")

# ------------------------------------------------------------------------------------------------ 6. material final con texturas y GLB
fin = bpy.data.materials.new(NOMBRE + "_real")
fin.use_nodes = True
nt = fin.node_tree
b = nt.nodes["Principled BSDF"]
def tex(im, x, y, dato):
    n = nt.nodes.new("ShaderNodeTexImage"); n.image = im; n.location = (x, y)
    if dato:
        im.colorspace_settings.name = "Non-Color"
    return n
tc_ = tex(I_COL, -600, 300, False)
tn = tex(I_NOR, -600, -300, True)
to = tex(I_ORM, -600, 0, True)
nt.links.new(tc_.outputs["Color"], b.inputs["Base Color"])
sep = nt.nodes.new("ShaderNodeSeparateColor"); sep.location = (-300, 0)
nt.links.new(to.outputs["Color"], sep.inputs[0])
nt.links.new(sep.outputs[1], b.inputs["Roughness"])
nt.links.new(sep.outputs[2], b.inputs["Metallic"])
# glTF toma la oclusión de un nodo «glTF Material Output»/grupo; Godot la lee del ORM si existe: se deja la imagen en el canal R
nm = nt.nodes.new("ShaderNodeNormalMap"); nm.location = (-300, -300)
nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
nt.links.new(nm.outputs[0], b.inputs["Normal"])
# el punto rojo de la mira queda con su propio material emisivo (no se hornea): el resto usa las 3 texturas
for i, r in enumerate(roles):
    ob.data.materials[i] = proc["punto"] if r == "punto" else fin
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, NOMBRE + "_real.glb"), export_format="GLB", export_image_format="AUTO")
json.dump({"arma": NOMBRE, "tri_original": tri0, "tri_final": tri1, "res": RES, "muestras": MUESTRAS, "roles": roles},
          open(os.path.join(OUT, NOMBRE + "_real.json"), "w"), indent=1)
print("LISTO", NOMBRE, tri0, "→", tri1, "tri", RES, "px")
