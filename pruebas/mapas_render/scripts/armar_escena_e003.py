"""ARMADO DE LA ESCENA «EXPERIMENTO 003 · CAPAS» (mismo escenario que el 002, renderizado en 3 pasadas: suelo cenital, arquitectura RGBA y horizonte) (calle de asfalto, pasto, árboles, casa y edificio de 2 pisos; atardecer cálido) desde el GLB de
tools/mapas/ultima_exportar_glb.py (MAPA_ID=e002_asfalto; única fuente de verdad: Godot) + árboles de fuente/arboles.json + texturas fotográficas CC0 de ambientCG
(fuente/texturas: asfalto, pasto, revoque, revoque2, tejas, ladrillo, hormigon).
  blender -b -P armar_escena_e003.py -- <mapa.json> <camara_id> <variante> <salida.blend> [muestras]
NO mueve ni escala nada de lo que vino de Godot. Todo es determinista (semilla fija) y usa coordenadas de objeto/mundo: los mosaicos encajan sin costuras."""
import json, math, os, sys, random
import bpy, mathutils
import mathutils.noise as mnoise

ARGS = sys.argv[sys.argv.index("--") + 1:]
MAPA, CAM_ID, VARIANTE, SALIDA = ARGS[:4]
MUESTRAS = int(ARGS[4]) if len(ARGS) > 4 else 192
RAIZ = os.path.dirname(os.path.abspath(MAPA))
M = json.load(open(MAPA))
R = random.Random(20261209)
FUENTE = os.path.join(RAIZ, "fuente")


def g2b(p):                       # Godot (x, y, z) -> Blender (x, -z, y)
    return (p[0], -p[2], p[1])


bpy.ops.wm.read_factory_settings(use_empty=True)
def importar(nombre):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(FUENTE, nombre + ".glb"))
    return [o for o in bpy.data.objects if o not in antes]


OBJ_SUELO = importar("suelo")          # calzada, veredas, líneas y el pasto llano del campo de juego
OBJ_ARQ = importar("arq")              # casa y edificio de dos pisos
sc = bpy.context.scene


def N(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        if k.startswith("i_"):
            n.inputs[k[2:].replace("_", " ")].default_value = v
        else:
            setattr(n, k, v)
    return n


def math_(nt, op, a, b=None, clamp=False):
    n = N(nt, "ShaderNodeMath", operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if hasattr(v, "node"):
            nt.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]


def base_nodes(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = N(nt, "ShaderNodeOutputMaterial")
    bsdf = N(nt, "ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    return nt, bsdf, out


def pbr(mat, color, rough=0.7, metal=0.0, escala=20.0, relieve=0.05, var=0.25, spec=0.4):
    nt, bsdf, out = base_nodes(mat)
    geo = N(nt, "ShaderNodeNewGeometry")
    r1 = N(nt, "ShaderNodeTexNoise", noise_dimensions="3D", i_Scale=escala, i_Detail=8, i_Roughness=0.6)
    r2 = N(nt, "ShaderNodeTexNoise", noise_dimensions="3D", i_Scale=escala * 0.18, i_Detail=3, i_Roughness=0.5)
    nt.links.new(geo.outputs["Position"], r1.inputs["Vector"]); nt.links.new(geo.outputs["Position"], r2.inputs["Vector"])
    mix = N(nt, "ShaderNodeMix", data_type="RGBA")
    mix.inputs[6].default_value = (color[0], color[1], color[2], 1)
    mix.inputs[7].default_value = (color[0] * (1 - var), color[1] * (1 - var), color[2] * (1 - var), 1)
    nt.links.new(r2.outputs["Fac"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    rr = math_(nt, "ADD", rough - 0.12, math_(nt, "MULTIPLY", r1.outputs["Fac"], 0.24), clamp=True)
    nt.links.new(rr, bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metal
    for nm in ("Specular IOR Level", "Specular"):
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = spec
            break
    bump = N(nt, "ShaderNodeBump", i_Strength=relieve, i_Distance=0.02)
    nt.links.new(r1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def textura_real(mat, nombre, escala_m=2.0, tinte=(1.0, 1.0, 1.0), rug_mult=1.0, fuerza_normal=1.0, macro=0.0, macro_escala=0.02, macro_color=(0.8, 0.8, 0.8), spec=0.5):
    """Texturas fotográficas proyectadas en caja desde coordenadas de objeto (sin costuras entre mosaicos). `macro` mezcla una variación de tono de gran escala
    (rompe la repetición del mosaico de textura vista a distancia)."""
    nt, bsdf, out = base_nodes(mat)
    for nm in ("Specular IOR Level", "Specular"):
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = spec
            break
    geo = N(nt, "ShaderNodeNewGeometry")
    mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0 / escala_m,) * 3
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])

    def img(sufijo, nocolor):
        t = N(nt, "ShaderNodeTexImage", projection="BOX", interpolation="Cubic")
        t.projection_blend = 0.2
        t.image = bpy.data.images.load(os.path.join(FUENTE, "texturas", "%s_%s.jpg" % (nombre, sufijo)))
        if nocolor:
            t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs[0], t.inputs["Vector"])
        return t
    c = img("Color", False); r = img("Roughness", True); n = img("NormalGL", True)
    mc = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); mc.inputs[0].default_value = 1.0
    nt.links.new(c.outputs["Color"], mc.inputs[6]); mc.inputs[7].default_value = tinte + (1,)
    col = mc.outputs[2]
    if macro > 0.0:
        rn = N(nt, "ShaderNodeTexNoise", noise_dimensions="3D", i_Scale=macro_escala * 10.0, i_Detail=4, i_Roughness=0.55)
        nt.links.new(geo.outputs["Position"], rn.inputs["Vector"])
        mm = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
        nt.links.new(math_(nt, "MULTIPLY", rn.outputs["Fac"], macro), mm.inputs[0])
        nt.links.new(col, mm.inputs[6]); mm.inputs[7].default_value = macro_color + (1,)
        col = mm.outputs[2]
    nt.links.new(col, bsdf.inputs["Base Color"])
    rr = math_(nt, "MULTIPLY", r.outputs["Color"], rug_mult, clamp=True)
    nt.links.new(rr, bsdf.inputs["Roughness"])
    nm = N(nt, "ShaderNodeNormalMap", i_Strength=fuerza_normal)
    nt.links.new(n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])


def follaje(mat, claro=(0.17, 0.30, 0.06), oscuro=(0.04, 0.11, 0.02)):
    nt, bsdf, out = base_nodes(mat)
    oi = N(nt, "ShaderNodeObjectInfo")
    ramp = N(nt, "ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = oscuro + (1,); ramp.color_ramp.elements[1].color = claro + (1,)
    nt.links.new(oi.outputs["Random"], ramp.inputs[0])
    vo = N(nt, "ShaderNodeTexVoronoi", voronoi_dimensions="3D", i_Scale=7.0)
    geo = N(nt, "ShaderNodeNewGeometry")
    nt.links.new(geo.outputs["Position"], vo.inputs["Vector"])
    mc = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); mc.inputs[0].default_value = 0.7
    nt.links.new(ramp.outputs[0], mc.inputs[6]); nt.links.new(vo.outputs["Distance"], mc.inputs[7])
    nt.links.new(mc.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.6
    bump = N(nt, "ShaderNodeBump", i_Strength=0.7, i_Distance=0.1)
    nt.links.new(vo.outputs["Distance"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    tl = N(nt, "ShaderNodeBsdfTranslucent"); nt.links.new(mc.outputs[2], tl.inputs["Color"])
    mx = N(nt, "ShaderNodeMixShader"); mx.inputs[0].default_value = 0.3
    nt.links.new(bsdf.outputs[0], mx.inputs[1]); nt.links.new(tl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])


# ------------------------------------------------------------------ materiales por nombre (los que dejó el exportador)
TIPOS = {
    "m_road": lambda m: textura_real(m, "asfalto", 3.0, tinte=(0.5, 0.5, 0.53), macro=0.5, macro_escala=0.05, macro_color=(0.55, 0.55, 0.58)),
    "m_grass": lambda m: textura_real(m, "pasto", 1.8, tinte=(0.55, 0.85, 0.3), macro=1.7, macro_escala=0.02, macro_color=(0.42, 0.5, 0.18), rug_mult=1.0, fuerza_normal=1.4, spec=0.0),
    "m_concrete": lambda m: textura_real(m, "hormigon", 2.0, tinte=(0.9, 0.9, 0.88), macro=0.4, macro_escala=0.04),
    "m_plaster": lambda m: textura_real(m, "revoque", 2.6, tinte=(1.0, 0.86, 0.66), macro=0.5, macro_escala=0.08, macro_color=(0.7, 0.62, 0.5)),
    "m_stucco": lambda m: textura_real(m, "revoque2", 2.6, tinte=(0.92, 0.92, 0.9), macro=0.5, macro_escala=0.08, macro_color=(0.65, 0.65, 0.62)),
    "m_roof": lambda m: textura_real(m, "tejas", 1.8, tinte=(1.0, 0.85, 0.75), macro=0.3, macro_escala=0.05),
    "m_brick": lambda m: textura_real(m, "ladrillo", 1.4),
    "m_white": lambda m: pbr(m, (0.78, 0.78, 0.74), 0.7, escala=30.0, relieve=0.15, var=0.3),
    "m_frame": lambda m: pbr(m, (0.82, 0.82, 0.8), 0.6, escala=40.0, relieve=0.02, var=0.1),
    "m_wood": lambda m: pbr(m, (0.30, 0.19, 0.10), 0.6, escala=60.0, relieve=0.02, var=0.45),
    "m_metal": lambda m: pbr(m, (0.35, 0.36, 0.38), 0.45, metal=0.7, escala=30.0, relieve=0.05, var=0.3),
}
cont = {"hecho": 0, "conservado": 0}
for mat in bpy.data.materials:
    nombre = mat.name.split(".")[0]
    if nombre in TIPOS:
        TIPOS[nombre](mat); cont["hecho"] += 1
    else:
        cont["conservado"] += 1
print("MATERIALES", cont)

# ------------------------------------------------------------------ árboles (3 variantes de malla; instancias enlazadas) y arbustos del fondo
import bmesh


def blob(radio, subdiv, semilla, rug=0.28, esc=1.8):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radio)
    for v in bm.verts:
        n = mnoise.fractal((v.co.x * esc + semilla, v.co.y * esc, v.co.z * esc), 0.5, 2.0, 4)
        v.co *= 1.0 + rug * n
    return bm


def malla_arbol(semilla, bark, hoja):
    rr = random.Random(semilla)
    bm = bmesh.new()
    # tronco: cono troncado con ramas gruesas
    bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.05, radius2=0.022, depth=1.0, matrix=mathutils.Matrix.Translation((0, 0, 0.5)))
    for f in bm.faces:
        f.material_index = 0
    for k in range(4):                                          # ramas
        a = rr.uniform(0, 6.28)
        b2 = bmesh.new()
        bmesh.ops.create_cone(b2, cap_ends=True, segments=6, radius1=0.018, radius2=0.008, depth=0.3)
        bmesh.ops.rotate(b2, cent=(0, 0, 0), matrix=mathutils.Matrix.Rotation(math.radians(55), 3, "Y") @ mathutils.Matrix.Rotation(a, 3, "Z"), verts=b2.verts)
        bmesh.ops.translate(b2, vec=(math.cos(a) * 0.03, math.sin(a) * 0.03, 0.55), verts=b2.verts)
        me2 = bpy.data.meshes.new("tmp"); b2.to_mesh(me2); b2.free()
        bm.from_mesh(me2); bpy.data.meshes.remove(me2)
    nt = len(bm.faces)
    for f in bm.faces:
        f.material_index = 0
    # copa: 6 masas desplazadas, unidad = altura 1 (el árbol se escala a su altura h)
    for k in range(6):
        b3 = blob(rr.uniform(0.2, 0.3), 3, rr.uniform(0, 50), 0.22, 1.6)
        bmesh.ops.translate(b3, vec=(rr.uniform(-0.22, 0.22), rr.uniform(-0.22, 0.22), rr.uniform(0.6, 0.88)), verts=b3.verts)
        me3 = bpy.data.meshes.new("tmp"); b3.to_mesh(me3); b3.free()
        n0 = len(bm.faces)
        bm.from_mesh(me3); bpy.data.meshes.remove(me3)
        for f in list(bm.faces)[n0:]:
            f.material_index = 1
    me = bpy.data.meshes.new("arbol_%d" % semilla); bm.to_mesh(me); bm.free()
    me.materials.append(bark); me.materials.append(hoja)
    for p in me.polygons:
        p.use_smooth = True
    return me


mat_bark = bpy.data.materials.new("m_corteza"); pbr(mat_bark, (0.15, 0.10, 0.065), 0.9, escala=18.0, relieve=0.8, var=0.5)
mat_hoja = bpy.data.materials.new("m_hoja"); follaje(mat_hoja)
mat_hoja2 = bpy.data.materials.new("m_hoja2"); follaje(mat_hoja2, claro=(0.22, 0.30, 0.05), oscuro=(0.07, 0.12, 0.02))
variantes = [malla_arbol(s, mat_bark, (mat_hoja, mat_hoja2)[s % 2]) for s in (11, 22, 33)]
col_ar = bpy.data.collections.new("arboles"); sc.collection.children.link(col_ar)
AR = json.load(open(os.path.join(FUENTE, "arboles.json")))["arboles"]
for a in AR:
    ob = bpy.data.objects.new("arbol_%d" % a["id"], variantes[a["semilla"] % 3])
    s = a["h"]
    ob.scale = (s * R.uniform(0.9, 1.15), s * R.uniform(0.9, 1.15), s)
    ob.rotation_euler = (0, 0, R.uniform(0, 6.28))
    ob.location = g2b((a["x"], 0.0, a["z"]))
    col_ar.objects.link(ob)
print("ÁRBOLES", len(AR))

# arbustos: seto al final de la calle (cierra el cuadro) y arboleda lejana (profundidad de campo)
bush = bpy.data.meshes.new("arbusto"); bb = blob(1.0, 2, 5.0, 0.35, 1.2); bb.to_mesh(bush); bb.free(); bush.materials.append(mat_hoja)
for p in bush.polygons:
    p.use_smooth = True
col_f = bpy.data.collections.new("fondo"); sc.collection.children.link(col_f)
tree_far = variantes[0]
for k in range(260):
    x = R.uniform(-520.0, 520.0); z = R.uniform(-640.0, -1050.0)
    h = R.uniform(9.0, 16.0)
    ob = bpy.data.objects.new("lejano%d" % k, variantes[R.randint(0, 2)])
    ob.scale = (h * R.uniform(0.9, 1.3), h * R.uniform(0.9, 1.3), h); ob.rotation_euler = (0, 0, R.uniform(0, 6.28)); ob.location = g2b((x, 0.0, z)); col_f.objects.link(ob)

# ------------------------------------------------------------------ terreno lejano: lomas suaves (el campo de juego |x|<700, z>-1100 lo cubre el GLB)
NX, NZ = 260, 140
X0, X1, Z0, Z1 = -4200.0, 4200.0, 120.0, -5200.0
me = bpy.data.meshes.new("terreno"); bm = bmesh.new()
verts = [[bm.verts.new((X0 + (X1 - X0) * i / NX, -(Z0 + (Z1 - Z0) * j / NZ), 0.0)) for i in range(NX + 1)] for j in range(NZ + 1)]
for j in range(NZ):
    for i in range(NX):
        bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
bm.to_mesh(me); bm.free()
for v in me.vertices:
    x, zg = v.co.x, -v.co.y
    ax = max(abs(x) - 700.0, 0.0); az = max(-zg - 1100.0, 0.0)
    d = math.hypot(ax, az)
    if d <= 0:
        v.co.z = 0.0
        continue
    suave = min(d / 900.0, 1.0) ** 1.5
    lomas = (mnoise.fractal((x * 0.0016, zg * 0.0016, 1.0), 0.5, 2.0, 5) * 0.5 + 0.5) * 120.0 * suave
    ridge = 1.0 - abs(mnoise.fractal((x * 0.0007 + 5, zg * 0.0007 + 9, 0.0), 0.9, 2.0, 4))
    lejos = min(max((-zg - 2200.0) / 2000.0, 0.0), 1.0)
    v.co.z = lomas + (max(ridge, 0.0) ** 1.5) * 520.0 * lejos
ob = bpy.data.objects.new("terreno", me); sc.collection.objects.link(ob); ob.location.z = -0.05
for p_ in me.polygons:
    p_.use_smooth = True
mt = bpy.data.materials.new("m_terreno")
textura_real(mt, "pasto", 6.0, tinte=(0.28, 0.5, 0.18), macro=1.2, macro_escala=0.003, macro_color=(0.5, 0.6, 0.3), spec=0.0)
nt_t = mt.node_tree
bs = [n for n in nt_t.nodes if n.type == "BSDF_PRINCIPLED"][0]
lk = [l for l in nt_t.links if l.to_socket == bs.inputs["Base Color"]][0]
prev = lk.from_socket
geo_t = N(nt_t, "ShaderNodeNewGeometry")
dist = N(nt_t, "ShaderNodeVectorMath", operation="DISTANCE")
nt_t.links.new(geo_t.outputs["Position"], dist.inputs[0]); dist.inputs[1].default_value = (0.0, 0.0, 3.3)
fac = math_(nt_t, "DIVIDE", math_(nt_t, "SUBTRACT", dist.outputs["Value"], 900.0), 4200.0, clamp=True)
hz = N(nt_t, "ShaderNodeMix", data_type="RGBA"); hz.inputs[7].default_value = (0.40, 0.46, 0.46, 1)             # perspectiva atmosférica: la lejanía se funde con la bruma cálida
nt_t.links.new(fac, hz.inputs[0]); nt_t.links.new(prev, hz.inputs[6]); nt_t.links.new(hz.outputs[2], bs.inputs["Base Color"])
me.materials.append(mt)

# ------------------------------------------------------------------ luces interiores (ventanas cálidas al atardecer: se ven los NPC adentro)
for nombre, pos, en, tam in [("casa", (0.0, 2.2, -397.5), 1200.0, 2.5), ("edif_pb", (15.0, 2.6, -403.0), 1500.0, 3.0), ("edif_pa", (16.0, 6.1, -402.0), 1500.0, 3.0)]:
    bpy.ops.object.light_add(type="AREA", location=g2b(pos))
    l = bpy.context.active_object; l.name = "int_" + nombre
    l.data.energy = en; l.data.size = tam; l.data.color = (1.0, 0.78, 0.5)
    l.rotation_euler = (math.pi, 0, 0)

# ------------------------------------------------------------------ cielo y ambiente (atardecer cálido con sol bajo del oeste)
w = bpy.data.worlds.new("cielo"); w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
sal = N(nt, "ShaderNodeOutputWorld"); bg = N(nt, "ShaderNodeBackground")
sky = N(nt, "ShaderNodeTexSky", sky_type="NISHITA", sun_elevation=math.radians(11.0), sun_rotation=math.radians(240.0), altitude=50.0, air_density=1.3, dust_density=1.1, ozone_density=1.0, sun_size=math.radians(0.7), sun_intensity=0.6)
nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
nt.links.new(bg.outputs[0], sal.inputs[0])
sc.world = w

# huellas de las construcciones en la pasada del suelo: un piso liso emisivo (la sombra del techo las dejaba negras)
if VARIANTE == "suelo":
    AR_J = json.load(open(os.path.join(FUENTE, "arboles.json")))
    mpad = bpy.data.materials.new("m_huella"); mpad.use_nodes = True
    ntp = mpad.node_tree; ntp.nodes.clear()
    em = N(ntp, "ShaderNodeEmission"); em.inputs["Color"].default_value = (0.30, 0.27, 0.22, 1); em.inputs["Strength"].default_value = 1.0
    sp = N(ntp, "ShaderNodeOutputMaterial"); ntp.links.new(em.outputs[0], sp.inputs[0])
    for nombre in ("casa", "edificio"):
        x0, x1, z0, z1 = AR_J[nombre]
        me_p = bpy.data.meshes.new("huella_" + nombre)
        vs = [g2b((x0, 0.03, z0)), g2b((x1, 0.03, z0)), g2b((x1, 0.03, z1)), g2b((x0, 0.03, z1))]
        me_p.from_pydata(vs, [], [(0, 1, 2, 3)]); me_p.materials.append(mpad)
        ob_p = bpy.data.objects.new("huella_" + nombre, me_p); sc.collection.objects.link(ob_p)
        OBJ_SUELO.append(ob_p)

# ------------------------------------------------------------------ pasadas (capas): qué ve la cámara en cada una. Lo que queda oculto a la cámara SIGUE proyectando sombra y rebotando luz.
ARB = list(col_ar.objects)
FON = list(col_f.objects)
TERR = [bpy.data.objects["terreno"]]
GRUPOS = {"suelo": OBJ_SUELO, "arq": OBJ_ARQ + ARB, "horizonte": TERR + FON}
VISIBLES = {"suelo": ["suelo"], "arq_marco": ["arq"], "horizonte": ["suelo", "horizonte"]}[VARIANTE]
for g, objs in GRUPOS.items():
    for o in objs:
        o.visible_camera = g in VISIBLES
if VARIANTE == "suelo":                       # el terreno lejano queda 5 cm debajo del suelo: no hace falta verlo en la vista cenital
    for o in TERR:
        o.visible_camera = False
sc.render.film_transparent = VARIANTE.endswith("_marco")

# ------------------------------------------------------------------ cámara (maestra o cenital ortogonal del suelo)
cdef = [c for c in M["camaras"] if c["id"] == CAM_ID][0]
c = cdef["camara"]
if "ortho" in c:                              # vista CENITAL ortogonal del suelo: 12 px por metro, norte (−Z Godot) hacia arriba de la imagen
    o = c["ortho"]
    cd = bpy.data.cameras.new("suelo"); cd.type = "ORTHO"; cd.sensor_fit = "AUTO"
    cd.ortho_scale = max(o["ancho_m"], o["alto_m"]); cd.clip_start, cd.clip_end = 1.0, 2000.0
    co = bpy.data.objects.new("suelo", cd); sc.collection.objects.link(co)
    co.location = (o["centro"][0], -o["centro"][1], 600.0)
    co.rotation_euler = (0, 0, 0)
else:
    cd = bpy.data.cameras.new("maestra"); cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0
    cd.angle_x = math.radians(c["hfov_deg"]); cd.clip_start, cd.clip_end = 0.5, 9000.0
    co = bpy.data.objects.new("maestra", cd); sc.collection.objects.link(co)
    co.location = g2b(c["pos"])
    yaw, pitch = math.radians(c["yaw_deg"]), math.radians(c["pitch_deg"])
    fg = mathutils.Vector((-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)))
    co.rotation_euler = mathutils.Vector(g2b(fg)).to_track_quat("-Z", "Y").to_euler()
sc.camera = co

# ------------------------------------------------------------------ motor
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = MUESTRAS
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 8
sc.cycles.glossy_bounces = 4
sc.cycles.transmission_bounces = 4
sc.cycles.transparent_max_bounces = 8
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.cycles.sample_clamp_indirect = 10.0
sc.cycles.seed = 1234
sc.cycles.use_animated_seed = False
sc.cycles.use_light_tree = True
sc.view_settings.view_transform = "Filmic"
sc.view_settings.look = "Medium High Contrast"
sc.view_settings.exposure = -1.3
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA" if VARIANTE.endswith("_marco") else "RGB"
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SALIDA))
print("ESCENA LISTA", SALIDA, "variante", VARIANTE, "camara", CAM_ID)
