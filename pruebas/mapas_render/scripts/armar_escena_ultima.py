"""ARMADO DE LA ESCENA «ÚLTIMA LÍNEA» (desierto, atardecer ámbar) desde el GLB de tools/mapas/ultima_exportar_glb.py (única fuente de verdad: Godot) + los props modelados en Blender (props.json + props/ultima/*.glb) y los vehículos de la galería. Sol bajo del oeste, polvo en suspensión, cordilleras al fondo.
  blender -b -P armar_escena_ultima.py -- <mapa.json> <camara_id> <variante> <salida.blend> [muestras]
NO mueve ni escala nada de lo que vino de Godot. Todo es procedural y determinista (semilla fija)."""
import json, math, os, sys, random
import bpy, mathutils

ARGS = sys.argv[sys.argv.index("--") + 1:]
MAPA, CAM_ID, VARIANTE, SALIDA = ARGS[:4]
MARCO = "marco" in VARIANTE          # capa RGBA de la habitación/ventana del tirador (sólo se ve sin zoom)
MUESTRAS = int(ARGS[4]) if len(ARGS) > 4 else 192
RAIZ = os.path.dirname(os.path.abspath(MAPA))
M = json.load(open(MAPA))
R = random.Random(20261207)


def g2b(p):                       # Godot (x, y, z) -> Blender (x, -z, y)
    return (p[0], -p[2], p[1])


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(RAIZ, "fuente", ("ultima_marco" if MARCO else M["id"]) + ".glb"))
sc = bpy.context.scene
FUENTE = os.path.join(RAIZ, "fuente")


# ------------------------------------------------------------------ nodos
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
    """Material procedural con variación de tono, rugosidad y relieve (coordenadas de objeto: coincide entre mosaicos)."""
    nt, bsdf, out = base_nodes(mat)
    geo = N(nt, "ShaderNodeNewGeometry")
    r1 = N(nt, "ShaderNodeTexNoise", noise_dimensions="3D", i_Scale=escala, i_Detail=8, i_Roughness=0.6)
    r2 = N(nt, "ShaderNodeTexNoise", noise_dimensions="3D", i_Scale=escala * 0.18, i_Detail=3, i_Roughness=0.5)
    nt.links.new(geo.outputs["Position"], r1.inputs["Vector"]); nt.links.new(geo.outputs["Position"], r2.inputs["Vector"])
    mix = N(nt, "ShaderNodeMix", data_type="RGBA")
    mix.inputs[6].default_value = (color[0], color[1], color[2], 1)
    mix.inputs[7].default_value = (color[0] * (1 - var), color[1] * (1 - var), color[2] * (1 - var), 1)
    f = math_(nt, "MULTIPLY", r2.outputs["Fac"], 1.0)
    nt.links.new(f, mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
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


def textura_real(mat, nombre, escala_m=1.6, tinte=(1.0, 1.0, 1.0), rug_mult=1.0, fuerza_normal=1.0):
    """Material con texturas fotográficas reales (CC0, ambientCG Concrete034) proyectadas en caja desde coordenadas de objeto (sin costuras entre mosaicos)."""
    nt, bsdf, out = base_nodes(mat)
    geo = N(nt, "ShaderNodeNewGeometry")
    mp = N(nt, "ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0 / escala_m,) * 3
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    def img(sufijo, nocolor):
        t = N(nt, "ShaderNodeTexImage", projection="BOX", interpolation="Cubic")
        t.projection_blend = 0.2
        t.image = bpy.data.images.load(os.path.join(FUENTE, "texturas", "%s_%s.jpg" % (nombre, sufijo)))
        if nocolor: t.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mp.outputs[0], t.inputs["Vector"])
        return t
    c = img("Color", False); r = img("Roughness", True); n = img("NormalGL", True)
    mc = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); mc.inputs[0].default_value = 1.0
    nt.links.new(c.outputs["Color"], mc.inputs[6]); mc.inputs[7].default_value = tinte + (1,)
    nt.links.new(mc.outputs[2], bsdf.inputs["Base Color"])
    rr = math_(nt, "MULTIPLY", r.outputs["Color"], rug_mult, clamp=True)
    nt.links.new(rr, bsdf.inputs["Roughness"])
    nm = N(nt, "ShaderNodeNormalMap", i_Strength=fuerza_normal)
    nt.links.new(n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])


def vidrio_capa(mat):
    """Vidrio para la capa RGBA: transparente (alfa 0) salvo el reflejo de Fresnel, para no tapar el escenario con el cielo refractado."""
    nt, bsdf, out = base_nodes(mat)
    nt.nodes.remove(bsdf)
    tr = N(nt, "ShaderNodeBsdfTransparent"); gl = N(nt, "ShaderNodeBsdfGlossy", i_Roughness=0.03)
    fr = N(nt, "ShaderNodeFresnel", i_IOR=1.5)
    mx = N(nt, "ShaderNodeMixShader")
    nt.links.new(fr.outputs[0], mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(gl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])


def follaje(mat):
    """Hoja densa: verde con variación por objeto, relieve de celdas (hojas) y algo de translucidez (contraluz del sol bajo)."""
    nt, bsdf, out = base_nodes(mat)
    oi = N(nt, "ShaderNodeObjectInfo")
    ramp = N(nt, "ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.035, 0.10, 0.02, 1); ramp.color_ramp.elements[1].color = (0.16, 0.24, 0.045, 1)
    nt.links.new(oi.outputs["Random"], ramp.inputs[0])
    vo = N(nt, "ShaderNodeTexVoronoi", voronoi_dimensions="3D", i_Scale=90.0)
    geo = N(nt, "ShaderNodeNewGeometry")
    nt.links.new(geo.outputs["Position"], vo.inputs["Vector"])
    mc = N(nt, "ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY"); mc.inputs[0].default_value = 0.6
    nt.links.new(ramp.outputs[0], mc.inputs[6]); nt.links.new(vo.outputs["Distance"], mc.inputs[7])
    nt.links.new(mc.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.55
    bump = N(nt, "ShaderNodeBump", i_Strength=0.9, i_Distance=0.05)
    nt.links.new(vo.outputs["Distance"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    tl = N(nt, "ShaderNodeBsdfTranslucent"); nt.links.new(mc.outputs[2], tl.inputs["Color"])
    mx = N(nt, "ShaderNodeMixShader"); mx.inputs[0].default_value = 0.35
    nt.links.new(bsdf.outputs[0], mx.inputs[1]); nt.links.new(tl.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs[0])


def emision(mat, color, fuerza):
    nt = mat.node_tree if mat.use_nodes else None
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = N(nt, "ShaderNodeOutputMaterial")
    e = N(nt, "ShaderNodeEmission", i_Strength=fuerza)
    e.inputs["Color"].default_value = (color[0], color[1], color[2], 1)
    nt.links.new(e.outputs[0], out.inputs[0])


def vidrio(mat, tinte=(0.78, 0.9, 0.95), rug=0.02, oscuro=False):
    nt, bsdf, out = base_nodes(mat)
    nt.nodes.remove(bsdf)
    g = N(nt, "ShaderNodeBsdfGlass", i_Roughness=rug, i_IOR=1.45)
    g.inputs["Color"].default_value = tinte + (1,)
    if oscuro:
        # vidrio opaco-oscuro de antepecho: refleja el cielo pero no deja ver detrás
        nt.nodes.remove(g)
        b = N(nt, "ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value = (0.02, 0.04, 0.06, 1)
        b.inputs["Roughness"].default_value = 0.05
        b.inputs["Metallic"].default_value = 0.6
        nt.links.new(b.outputs[0], out.inputs[0])
    else:
        nt.links.new(g.outputs[0], out.inputs[0])


def ciudad(mat, color):
    """Edificios de fondo: pared + ventanas por celda (iluminadas al azar con luz cálida/fría), coordenadas del mundo."""
    nt, bsdf, out = base_nodes(mat)
    geo = N(nt, "ShaderNodeNewGeometry")
    sep = N(nt, "ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sep.inputs[0])
    sn = N(nt, "ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Normal"], sn.inputs[0])
    ax = math_(nt, "ABSOLUTE", sn.outputs[0]); ay = math_(nt, "ABSOLUTE", sn.outputs[1])
    h = math_(nt, "ADD", math_(nt, "MULTIPLY", sep.outputs[0], ay), math_(nt, "MULTIPLY", sep.outputs[1], ax))     # coordenada horizontal sobre la cara
    z = sep.outputs[2]
    cx = math_(nt, "FLOOR", math_(nt, "DIVIDE", h, 3.4)); cz = math_(nt, "FLOOR", math_(nt, "DIVIDE", z, 3.6))
    fx = math_(nt, "FRACT", math_(nt, "DIVIDE", h, 3.4)); fz = math_(nt, "FRACT", math_(nt, "DIVIDE", z, 3.6))
    dentro = math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", math_(nt, "GREATER_THAN", fx, 0.18), math_(nt, "LESS_THAN", fx, 0.82)),
                   math_(nt, "MULTIPLY", math_(nt, "GREATER_THAN", fz, 0.30), math_(nt, "LESS_THAN", fz, 0.80)))
    pared = math_(nt, "GREATER_THAN", math_(nt, "ADD", ax, ay), 0.5)                    # sólo caras verticales
    comb = N(nt, "ShaderNodeCombineXYZ"); nt.links.new(cx, comb.inputs[0]); nt.links.new(cz, comb.inputs[1])
    wn = N(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D"); nt.links.new(comb.outputs[0], wn.inputs[0])
    wn2 = N(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D")
    c2 = N(nt, "ShaderNodeCombineXYZ"); nt.links.new(cz, c2.inputs[0]); nt.links.new(cx, c2.inputs[1])
    nt.links.new(c2.outputs[0], wn2.inputs[0])
    enc = math_(nt, "LESS_THAN", wn.outputs["Value"], 0.38)
    luz = math_(nt, "MULTIPLY", math_(nt, "MULTIPLY", dentro, pared), enc)
    cal = N(nt, "ShaderNodeMix", data_type="RGBA"); nt.links.new(wn2.outputs["Value"], cal.inputs[0])
    cal.inputs[6].default_value = (1.0, 0.62, 0.28, 1); cal.inputs[7].default_value = (0.75, 0.88, 1.0, 1)
    em = N(nt, "ShaderNodeEmission"); nt.links.new(cal.outputs[2], em.inputs["Color"])
    nt.links.new(math_(nt, "MULTIPLY", luz, 3.2), em.inputs["Strength"])
    bsdf.inputs["Base Color"].default_value = color + (1,)
    bsdf.inputs["Roughness"].default_value = 0.6
    vid = N(nt, "ShaderNodeBsdfPrincipled"); vid.inputs["Base Color"].default_value = (0.03, 0.05, 0.07, 1); vid.inputs["Roughness"].default_value = 0.08; vid.inputs["Metallic"].default_value = 0.5
    mz = N(nt, "ShaderNodeMixShader"); nt.links.new(math_(nt, "MULTIPLY", dentro, pared), mz.inputs[0])
    nt.links.new(bsdf.outputs[0], mz.inputs[1]); nt.links.new(vid.outputs[0], mz.inputs[2])
    ad = N(nt, "ShaderNodeAddShader"); nt.links.new(mz.outputs[0], ad.inputs[0]); nt.links.new(em.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], out.inputs[0])


def solar(mat):
    nt, bsdf, out = base_nodes(mat)
    brick = N(nt, "ShaderNodeTexBrick", i_Scale=6.0, i_Mortar_Size=0.015, i_Brick_Width=1.0, i_Row_Height=1.0)
    brick.inputs["Color1"].default_value = (0.02, 0.04, 0.12, 1); brick.inputs["Color2"].default_value = (0.03, 0.05, 0.15, 1); brick.inputs["Mortar"].default_value = (0.5, 0.5, 0.55, 1)
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.12; bsdf.inputs["Metallic"].default_value = 0.4


# ------------------------------------------------------------------ materiales por nombre (los que dejó el exportador)
def adobe(mat, color, escala=3.0):
    pbr(mat, color, 0.97, escala=escala * 5, relieve=0.45, var=0.5)


TIPOS = {
    "m_ground": lambda m: pbr(m, (0.42, 0.31, 0.19), 1.0, escala=8.0, relieve=0.5, var=0.45),
    "m_sandlight": lambda m: pbr(m, (0.50, 0.38, 0.25), 1.0, escala=5.0, relieve=0.35, var=0.35),
    "m_dirt": lambda m: pbr(m, (0.30, 0.22, 0.14), 1.0, escala=14.0, relieve=0.5, var=0.5),
    "m_road": lambda m: pbr(m, (0.22, 0.19, 0.15), 0.97, escala=45.0, relieve=0.3, var=0.45),
    "m_rock": lambda m: pbr(m, (0.36, 0.28, 0.20), 0.92, escala=2.2, relieve=0.8, var=0.55),
    "m_adobe": lambda m: adobe(m, (0.58, 0.45, 0.30)),
    "m_adobe2": lambda m: adobe(m, (0.50, 0.38, 0.26)),
    "m_wall": lambda m: adobe(m, (0.52, 0.42, 0.30)),
    "m_roof": lambda m: pbr(m, (0.32, 0.26, 0.19), 0.95, escala=18.0, relieve=0.3, var=0.4),
    "m_concrete": lambda m: pbr(m, (0.30, 0.28, 0.25) if MARCO else (0.46, 0.44, 0.40), 0.95, escala=14.0, relieve=0.35, var=0.5),
    "m_sandbag": lambda m: pbr(m, (0.36, 0.30, 0.20) if MARCO else (0.50, 0.42, 0.28), 1.0, escala=40.0, relieve=0.6, var=0.4),
    "m_metal": lambda m: pbr(m, (0.30, 0.31, 0.32), 0.5, metal=0.7, escala=30.0, relieve=0.05, var=0.3),
    "m_rust": lambda m: pbr(m, (0.30, 0.13, 0.06), 0.9, metal=0.3, escala=12.0, var=0.5),
    "m_dark": lambda m: pbr(m, (0.03, 0.025, 0.02), 0.8, escala=30.0),
    "m_soot": lambda m: pbr(m, (0.05, 0.045, 0.04), 0.95, escala=25.0, var=0.5),
    "m_wood": lambda m: pbr(m, (0.30, 0.17, 0.08), 0.6, escala=60.0, relieve=0.02, var=0.45),
}
cont = {"hecho": 0, "conservado": 0}
for mat in bpy.data.materials:
    nombre = mat.name.split(".")[0]
    if nombre in TIPOS:
        TIPOS[nombre](mat); cont["hecho"] += 1
    else:
        cont["conservado"] += 1
print("MATERIALES", cont)


# ------------------------------------------------------------------ muebles de la galería (instancias enlazadas: un solo mesh por modelo)
def cargar_modelo(mid):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(FUENTE, "props", mid + ".glb"))      # mid puede ser «ultima/roca_1» (subcarpeta)
    nuevos = [o for o in bpy.data.objects if o not in antes]
    nombres_nuevos = [o.name for o in nuevos]
    mallas = [o for o in nuevos if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in mallas:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mallas[0]
    # deshacer jerarquía conservando el mundo y unir en una sola malla
    for o in mallas:
        m = o.matrix_world.copy(); o.parent = None; o.matrix_world = m
    if len(mallas) > 1:
        bpy.ops.object.join()
    base = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for nom in nombres_nuevos:
        o = bpy.data.objects.get(nom)
        if o is not None and o != base:
            bpy.data.objects.remove(o)
    bb = [mathutils.Vector(c) for c in base.bound_box]
    mn = mathutils.Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
    mx = mathutils.Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    base.hide_render = True
    base.hide_viewport = True
    return base, mn, mx


props = json.load(open(os.path.join(FUENTE, "props.json"))) if (os.path.exists(os.path.join(FUENTE, "props.json")) and not MARCO) else []
modelos = {}
for p in props:
    if p["m"] not in modelos:
        modelos[p["m"]] = cargar_modelo(p["m"])
col = bpy.data.collections.new("muebles"); sc.collection.children.link(col)
for i, p in enumerate(props):
    base, mn, mx = modelos[p["m"]]
    size = mx - mn                                    # Blender: x ancho, y profundidad, z alto
    sx, sy, sz = (p["w"] / max(size.x, 1e-4), p["d"] / max(size.y, 1e-4), p["h"] / max(size.z, 1e-4))
    ob = bpy.data.objects.new("%s_%d" % (p["m"], i), base.data)
    ob.hide_render = False; ob.hide_viewport = False
    yaw = math.radians(p.get("yaw", 0.0))
    rot = mathutils.Matrix.Rotation(yaw, 4, "Z")
    ctr = mathutils.Vector(((mn.x + mx.x) / 2 * sx, (mn.y + mx.y) / 2 * sy, mn.z * sz))
    pos = mathutils.Vector(g2b(p["p"]))
    ob.scale = (sx, sy, sz)
    ob.rotation_euler = (0, 0, yaw)
    ob.location = pos - rot @ ctr
    if p.get("tint"):
        ob.color = tuple(p["tint"]) + (1.0,)
    col.objects.link(ob)
print("MUEBLES", len(props), "modelos", len(modelos))

# ------------------------------------------------------------------ capa del marco (RGBA): luz de relleno del búnker
if MARCO:
    bpy.ops.object.light_add(type="AREA", location=(0.0, -0.3, 30.1)); lz = bpy.context.active_object
    lz.data.energy = 300.0; lz.data.size = 4.0; lz.data.color = (1.0, 0.82, 0.58)
    bpy.ops.object.light_add(type="AREA", location=(0.0, 1.8, 28.2)); lf = bpy.context.active_object     # relleno bajo (rebote del suelo)
    lf.data.energy = 90.0; lf.data.size = 3.0; lf.data.color = (1.0, 0.7, 0.45)

# ------------------------------------------------------------------ terreno lejano: cordilleras y dunas (malla desplazada; el campo de juego |x|<330, z>-760 queda plano y = 0)
if not MARCO:
    import bmesh
    NX, NZ = 360, 300
    X0, X1, Z0, Z1 = -2600.0, 2600.0, 160.0, -3000.0
    me = bpy.data.meshes.new("terreno"); bm = bmesh.new()
    verts = [[bm.verts.new((X0 + (X1 - X0) * i / NX, -(Z0 + (Z1 - Z0) * j / NZ), 0.0)) for i in range(NX + 1)] for j in range(NZ + 1)]
    for j in range(NZ):
        for i in range(NX):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    bm.to_mesh(me); bm.free()
    tex = bpy.data.textures.new("relieve", "CLOUDS"); tex.noise_scale = 0.18; tex.noise_depth = 6
    tex2 = bpy.data.textures.new("cresta", "MUSGRAVE") if False else bpy.data.textures.new("cresta", "CLOUDS")
    tex2.noise_scale = 0.07; tex2.noise_depth = 4
    import mathutils.noise as mn
    for v in me.vertices:
        x, zb = v.co.x, v.co.y            # y de Blender = -z Godot
        zg = -zb
        ax = max(abs(x) - 330.0, 0.0); az = max(-zg - 760.0, 0.0)
        d = math.hypot(ax, az)           # distancia al campo de juego
        if d <= 0:
            v.co.z = 0.0; continue
        suave = min(d / 350.0, 1.0) ** 1.6
        dunas = (mn.fractal((x * 0.004, zg * 0.004, 1.0), 0.5, 2.0, 5) * 0.5 + 0.5) * 38.0 * suave
        ridge = 1.0 - abs(mn.fractal((x * 0.0013 + 5, zg * 0.0013 + 9, 0.0), 0.9, 2.0, 4))
        lejos = min(max((-zg - 1000.0) / 1000.0, 0.0), 1.0) + min(max((abs(x) - 700.0) / 1500.0, 0.0), 1.0) * 0.8
        monte = (max(ridge, 0.0) ** 1.4) * 340.0 * min(lejos * 1.4, 1.0)
        v.co.z = dunas + monte
    ob = bpy.data.objects.new("terreno", me); sc.collection.objects.link(ob); ob.location.z = -0.02
    for p_ in me.polygons: p_.use_smooth = True
    mt = bpy.data.materials.new("m_terreno")
    pbr(mt, (0.46, 0.35, 0.22), 1.0, escala=6.0, relieve=0.6, var=0.5)
    # perspectiva atmosférica: con la distancia al puesto el color se funde con el polvo del horizonte
    nt_t = mt.node_tree
    bs = [n for n in nt_t.nodes if n.type == "BSDF_PRINCIPLED"][0]
    lk = [l for l in nt_t.links if l.to_socket == bs.inputs["Base Color"]][0]
    prev = lk.from_socket
    geo_t = N(nt_t, "ShaderNodeNewGeometry")
    dist = N(nt_t, "ShaderNodeVectorMath", operation="DISTANCE")
    nt_t.links.new(geo_t.outputs["Position"], dist.inputs[0]); dist.inputs[1].default_value = (0.0, 0.0, 28.7)
    fac = math_(nt_t, "DIVIDE", math_(nt_t, "SUBTRACT", dist.outputs["Value"], 700.0), 3200.0, clamp=True)
    hz = N(nt_t, "ShaderNodeMix", data_type="RGBA"); hz.inputs[7].default_value = (0.74, 0.58, 0.42, 1)
    nt_t.links.new(fac, hz.inputs[0]); nt_t.links.new(prev, hz.inputs[6]); nt_t.links.new(hz.outputs[2], bs.inputs["Base Color"])
    me.materials.append(mt)
    print("TERRENO", len(me.vertices), "vértices")

# ------------------------------------------------------------------ cielo y ambiente (atardecer dorado)
w = bpy.data.worlds.new("cielo"); w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
sal = N(nt, "ShaderNodeOutputWorld"); bg = N(nt, "ShaderNodeBackground")
sky = N(nt, "ShaderNodeTexSky", sky_type="NISHITA", sun_elevation=math.radians(7.0), sun_rotation=math.radians(240.0), altitude=300.0, air_density=1.5, dust_density=2.2, ozone_density=1.0, sun_size=math.radians(0.6), sun_intensity=0.7)
nt.links.new(sky.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 1.0
nt.links.new(bg.outputs[0], sal.inputs[0])
sc.world = w

# ------------------------------------------------------------------ cámara maestra
cdef = [c for c in M["camaras"] if c["id"] == CAM_ID][0]
c = cdef["camara"]
cd = bpy.data.cameras.new("maestra"); cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0
cd.angle_x = math.radians(c["hfov_deg"]); cd.clip_start, cd.clip_end = 0.5, 4000.0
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
sc.cycles.transmission_bounces = 8
sc.cycles.transparent_max_bounces = 8
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.cycles.sample_clamp_indirect = 10.0
sc.cycles.seed = 1234
sc.cycles.use_animated_seed = False
sc.cycles.use_light_tree = True
sc.view_settings.view_transform = "Filmic"
sc.view_settings.look = "Medium High Contrast"
sc.view_settings.exposure = -0.9
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA" if MARCO else "RGB"
sc.render.film_transparent = MARCO
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SALIDA))
print("ESCENA LISTA", SALIDA, "variante", VARIANTE, "camara", CAM_ID)
