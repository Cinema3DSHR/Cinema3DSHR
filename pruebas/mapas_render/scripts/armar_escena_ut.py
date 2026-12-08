"""ARMADO DE LA ESCENA «ÚLTIMO TESTIGO» (derivado de armar_escena_torre.py: sin muebles, follaje ni capa de ventana) desde el GLB de tools/mapas/torre_exportar_glb.py (única fuente de verdad: Godot) + los muebles de la galería
Sweet Home 3D (props.json + props/*.glb). Atardecer dorado: sol bajo del oeste, cielo cálido, luces de techo encendidas, vidrio con reflejos.
  blender -b -P armar_escena_torre.py -- <mapa.json> <camara_id> <variante> <salida.blend> [muestras]
NO mueve ni escala nada de lo que vino de Godot. Todo es procedural y determinista (semilla fija)."""
import json, math, os, sys, random
import bpy, mathutils

ARGS = sys.argv[sys.argv.index("--") + 1:]
MAPA, CAM_ID, VARIANTE, SALIDA = ARGS[:4]
MARCO = False
MUESTRAS = int(ARGS[4]) if len(ARGS) > 4 else 192
RAIZ = os.path.dirname(os.path.abspath(MAPA))
M = json.load(open(MAPA))
R = random.Random(20261207)


def g2b(p):                       # Godot (x, y, z) -> Blender (x, -z, y)
    return (p[0], -p[2], p[1])


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(RAIZ, "fuente", M["id"] + ".glb"))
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
TIPOS = {
    "m_ground": lambda m: pbr(m, (0.10, 0.11, 0.09), 0.95, escala=6.0, relieve=0.2),
    "m_road": lambda m: pbr(m, (0.045, 0.045, 0.05), 0.92, escala=50.0, relieve=0.15, var=0.4),
    "m_tile": lambda m: pbr(m, (0.55, 0.53, 0.49), 0.55, escala=14.0, relieve=0.08),
    "m_marble": lambda m: pbr(m, (0.80, 0.78, 0.74), 0.12, escala=5.0, relieve=0.01, var=0.18, spec=0.7),
    "m_white": lambda m: pbr(m, (0.78, 0.77, 0.73), 0.85, escala=25.0, relieve=0.03, var=0.1),
    "m_concrete": lambda m: pbr(m, (0.46, 0.45, 0.43), 0.95, escala=14.0, relieve=0.18, var=0.35),
    "m_alu": lambda m: pbr(m, (0.62, 0.64, 0.67), 0.28, metal=0.9, escala=40.0, relieve=0.01, var=0.1),
    "m_steel": lambda m: pbr(m, (0.34, 0.36, 0.38), 0.4, metal=0.85, escala=30.0, relieve=0.03),
    "m_dark": lambda m: pbr(m, (0.03, 0.03, 0.035), 0.55, metal=0.2, escala=30.0),
    "m_wood": lambda m: pbr(m, (0.30, 0.17, 0.08), 0.45, escala=60.0, relieve=0.02, var=0.45),
    "m_carpet": lambda m: pbr(m, (0.10, 0.12, 0.17), 1.0, escala=300.0, relieve=0.4, var=0.25),
    "m_crate": lambda m: pbr(m, (0.30, 0.22, 0.12), 0.8, escala=35.0),
    "m_rust": lambda m: pbr(m, (0.30, 0.13, 0.06), 0.9, metal=0.3, escala=12.0, var=0.5),
    "m_dirt": lambda m: pbr(m, (0.14, 0.11, 0.08), 1.0, escala=10.0, relieve=0.2),
    "m_grass": lambda m: pbr(m, (0.12, 0.22, 0.07), 1.0, escala=120.0, relieve=0.5, var=0.5),
    "m_roofc": lambda m: textura_real(m, "hormigon", 1.6, tinte=(0.58, 0.56, 0.53), rug_mult=1.05),
    "m_soil": lambda m: pbr(m, (0.07, 0.05, 0.03), 1.0, escala=60.0, relieve=0.6, var=0.5),
    "m_tarp": lambda m: pbr(m, (0.06, 0.08, 0.04), 0.9, escala=90.0, relieve=0.3, var=0.3),
    "m_sand": lambda m: pbr(m, (0.30, 0.25, 0.16), 0.95, escala=120.0, relieve=0.5, var=0.4),
    "m_wall": lambda m: textura_real(m, "hormigon", 1.2, tinte=(1.0, 0.97, 0.9), rug_mult=1.05, fuerza_normal=0.35),
    "m_plaster": lambda m: textura_real(m, "hormigon", 1.2, tinte=(1.55, 1.5, 1.4), rug_mult=1.05, fuerza_normal=0.35),
    "m_stone": lambda m: textura_real(m, "hormigon", 0.5, tinte=(1.05, 0.98, 0.88), rug_mult=0.95, fuerza_normal=1.2),
    "m_frame": lambda m: pbr(m, (0.80, 0.79, 0.75), 0.38, escala=140.0, relieve=0.04, var=0.05, spec=0.5),
    "m_solar": solar,
    "m_led": lambda m: emision(m, (1.0, 0.90, 0.72), 70.0),
    "m_led_g": lambda m: emision(m, (0.2, 1.0, 0.4), 6.0),
    "m_led_r": lambda m: emision(m, (1.0, 0.1, 0.05), 40.0),
    "m_glass": (lambda m: vidrio_capa(m)) if MARCO else (lambda m: vidrio(m)),
    "m_glass_o": lambda m: vidrio(m, oscuro=True),
    "m_follaje": lambda m: follaje(m),
    "m_citya": lambda m: ciudad(m, (0.20, 0.17, 0.14)),
    "m_cityb": lambda m: ciudad(m, (0.14, 0.15, 0.18)),
}
cont = {"hecho": 0, "conservado": 0}
for mat in bpy.data.materials:
    nombre = mat.name.split(".")[0]
    if nombre in TIPOS:
        TIPOS[nombre](mat); cont["hecho"] += 1
    else:
        cont["conservado"] += 1
print("MATERIALES", cont)


# ------------------------------------------------------------------ cielo y ambiente (atardecer dorado)
w = bpy.data.worlds.new("cielo"); w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
sal = N(nt, "ShaderNodeOutputWorld"); bg = N(nt, "ShaderNodeBackground")
sky = N(nt, "ShaderNodeTexSky", sky_type="NISHITA", sun_elevation=math.radians(16.0), sun_rotation=math.radians(250.0), altitude=300.0, air_density=1.4, dust_density=1.2, ozone_density=1.0, sun_size=math.radians(0.6), sun_intensity=0.7)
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
