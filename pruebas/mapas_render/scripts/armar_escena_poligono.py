"""ARMADO DE LA ESCENA «POLÍGONO INTERNO» (pasillo de tiro de 1.040 m) desde el GLB de tools/mapas/ultima_exportar_glb.py (MAPA_ID=poligono_interno;
única fuente de verdad: la geometría que arma range_indoor.gd) + carteles de distancia (fuente/textos.json).
  blender -b -P armar_escena_poligono.py -- <mapa.json> <camara_id> <variante> <salida.blend> [muestras]
`camara_id` elige la CAPA (ancho = panorama equirrectangular · medio / centro = perspectiva con teleobjetivo): todas desde el mismo ojo, mismo mundo, misma semilla.
NO mueve ni escala nada de lo que vino de Godot. Determinista; materiales por coordenadas de objeto/mundo (los mosaicos encajan sin costuras)."""
import json, math, os, sys
import bpy, mathutils

ARGS = sys.argv[sys.argv.index("--") + 1:]
MAPA, CAM_ID, VARIANTE, SALIDA = ARGS[:4]
MUESTRAS = int(ARGS[4]) if len(ARGS) > 4 else 192
RAIZ = os.path.dirname(os.path.abspath(MAPA))
M = json.load(open(MAPA))
FUENTE = os.path.join(RAIZ, "fuente")
if not os.path.isdir(FUENTE):
    FUENTE = RAIZ


def g2b(p):                       # Godot (x, y, z) -> Blender (x, -z, y)
    return (p[0], -p[2], p[1])


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(FUENTE, M["id"] + ".glb"))
sc = bpy.context.scene


def N(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        if k.startswith("i_"):
            n.inputs[k[2:].replace("_", " ")].default_value = v
        else:
            setattr(n, k, v)
    return n


def pbr(mat, color, rough=0.7, metal=0.0, escala=3.0, relieve=0.03, var=0.22, spec=0.4):
    """Material procedural en coordenadas de MUNDO (sin costuras entre mosaicos ni entre cajas): ruido fino de rugosidad + variación de tono de gran escala."""
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = N(nt, "ShaderNodeOutputMaterial")
    bsdf = N(nt, "ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    geo = N(nt, "ShaderNodeNewGeometry")
    r1 = N(nt, "ShaderNodeTexNoise", noise_dimensions="3D", i_Scale=escala * 9.0, i_Detail=8, i_Roughness=0.6)
    r2 = N(nt, "ShaderNodeTexNoise", noise_dimensions="3D", i_Scale=escala * 0.5, i_Detail=3, i_Roughness=0.5)
    nt.links.new(geo.outputs["Position"], r1.inputs["Vector"])
    nt.links.new(geo.outputs["Position"], r2.inputs["Vector"])
    mix = N(nt, "ShaderNodeMix", data_type="RGBA")
    mix.inputs[6].default_value = (color[0], color[1], color[2], 1)
    mix.inputs[7].default_value = (color[0] * (1 - var), color[1] * (1 - var), color[2] * (1 - var), 1)
    nt.links.new(r2.outputs["Fac"], mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    ru = N(nt, "ShaderNodeMath", operation="MULTIPLY", use_clamp=False)
    ru.inputs[1].default_value = 0.25
    nt.links.new(r1.outputs["Fac"], ru.inputs[0])
    rr = N(nt, "ShaderNodeMath", operation="ADD", use_clamp=True)
    rr.inputs[1].default_value = rough - 0.12
    nt.links.new(ru.outputs[0], rr.inputs[0])
    nt.links.new(rr.outputs[0], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metal
    for nm in ("Specular IOR Level", "Specular"):
        if nm in bsdf.inputs:
            bsdf.inputs[nm].default_value = spec
            break
    bump = N(nt, "ShaderNodeBump", i_Strength=relieve, i_Distance=0.02)
    nt.links.new(r1.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def emision(mat, color, fuerza):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = N(nt, "ShaderNodeOutputMaterial")
    em = N(nt, "ShaderNodeEmission")
    em.inputs["Color"].default_value = (color[0], color[1], color[2], 1)
    em.inputs["Strength"].default_value = fuerza
    nt.links.new(em.outputs[0], out.inputs[0])


# material del juego (m_<nombre>) -> aspecto. Los colores son los de range_indoor.gd (albedo) con rugosidad y relieve de hormigón real.
APARIENCIA = {
    "m_floor": dict(color=(0.40, 0.41, 0.42), rough=0.42, escala=1.2, relieve=0.04, var=0.25, spec=0.55),
    "m_wall_lo": dict(color=(0.30, 0.31, 0.33), rough=0.6, escala=1.5, relieve=0.03),
    "m_wall_hi": dict(color=(0.52, 0.53, 0.55), rough=0.85, escala=1.5, relieve=0.03),
    "m_ceil": dict(color=(0.10, 0.10, 0.11), rough=0.9, escala=1.0, relieve=0.02),
    "m_pilar": dict(color=(0.45, 0.46, 0.48), rough=0.8, escala=1.5, relieve=0.03),
    "m_beam": dict(color=(0.20, 0.22, 0.26), rough=0.5, metal=0.8, escala=2.0, relieve=0.01),
    "m_trap": dict(color=(0.05, 0.05, 0.055), rough=0.9, metal=0.2, escala=1.0, relieve=0.05),
    "m_steel_dark": dict(color=(0.25, 0.26, 0.28), rough=0.35, metal=0.9, escala=2.0, relieve=0.01),
    "m_line_w": dict(color=(0.70, 0.70, 0.69), rough=0.6, escala=3.0, relieve=0.0, var=0.1),
    "m_line_y": dict(color=(0.62, 0.58, 0.40), rough=0.6, escala=3.0, relieve=0.0, var=0.1),
}
ILUM = 22.0                       # W/m² de las luminarias (rayas de 2,2 × 0,3 m cada 10 m en el techo)
for mat in bpy.data.materials:
    nombre = mat.name.split(".")[0]
    if nombre == "m_strip":
        emision(mat, (1.0, 0.95, 0.82), ILUM)
    elif nombre in APARIENCIA:
        pbr(mat, **APARIENCIA[nombre])
    else:
        print("MATERIAL SIN APARIENCIA", mat.name)
print("MATERIALES", sorted(m.name for m in bpy.data.materials))

# ------------------------------------------------------------------ carteles de distancia (los Label3D del juego), dos por cada 50 m
ruta_t = os.path.join(FUENTE, "textos.json")
if os.path.isfile(ruta_t):
    mt_b = bpy.data.materials.new("cartel_b"); emision(mt_b, (0.78, 0.78, 0.76), 1.1)
    mt_a = bpy.data.materials.new("cartel_a"); emision(mt_a, (0.85, 0.78, 0.50), 1.1)
    for t in json.load(open(ruta_t)):
        cv = bpy.data.curves.new("txt", "FONT")
        cv.body = t["t"]
        cv.size = float(t["alto"]) * 0.75
        cv.align_x = "CENTER"; cv.align_y = "CENTER"
        cv.extrude = 0.004
        ob = bpy.data.objects.new("cartel_" + t["t"], cv)
        sc.collection.objects.link(ob)
        ob.data.materials.append(mt_a if t["amarillo"] else mt_b)
        px, py, pz = t["pos"]
        ob.location = g2b((px, py, pz))
        # el texto mira hacia el pasillo (normal ±X): Label3D con yaw −90·signo(x)
        ob.rotation_euler = (math.pi / 2, 0.0, math.radians(90.0 if px < 0 else -90.0))

# ------------------------------------------------------------------ mundo: oscuro (nave cerrada) + bruma suave (la niebla del juego: densidad 0,0003/m)
w = bpy.data.worlds.new("nave"); w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
sal = N(nt, "ShaderNodeOutputWorld"); bg = N(nt, "ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.02, 0.02, 0.025, 1); bg.inputs["Strength"].default_value = 1.0
nt.links.new(bg.outputs[0], sal.inputs["Surface"])
sc.world = w
# la bruma llena SÓLO el pasillo (caja de volumen): así el cielo/negro de fuera no la recibe
bpy.ops.mesh.primitive_cube_add(size=1.0)
vol = bpy.context.active_object; vol.name = "bruma"
vol.scale = (9.8, 1048.0, 4.1)                     # Godot z de +8 a −1040 = Blender Y de −8 a 1040
vol.location = (0.0, 516.0, 2.1)
vol.display_type = "BOUNDS"
mv = bpy.data.materials.new("bruma"); mv.use_nodes = True
ntv = mv.node_tree; ntv.nodes.clear()
ov = N(ntv, "ShaderNodeOutputMaterial"); vs = N(ntv, "ShaderNodeVolumeScatter")
vs.inputs["Color"].default_value = (0.55, 0.57, 0.62, 1); vs.inputs["Density"].default_value = 0.0004; vs.inputs["Anisotropy"].default_value = 0.3
ntv.links.new(vs.outputs[0], ov.inputs["Volume"])
vol.data.materials.append(mv)
vol.visible_shadow = False

# ------------------------------------------------------------------ cámara de la capa (mismo ojo, mismo mundo)
cdef = [c for c in M["camaras"] if c["id"] == CAM_ID][0]
c = cdef["camara"]
cd = bpy.data.cameras.new("capa"); cd.clip_start, cd.clip_end = 0.05, 9000.0
W_, H_ = cdef["niveles"][0]["ancho_px"], cdef["niveles"][0]["alto_px"]
if cdef["tipo"] == "equi":
    cd.type = "PANO"
    try:
        cd.panorama_type = "EQUIRECTANGULAR"
        cam_pano = cd
    except Exception:
        cd.cycles.panorama_type = "EQUIRECTANGULAR"
        cam_pano = cd.cycles
    cam_pano.longitude_min, cam_pano.longitude_max = math.radians(cdef["lon"][0]), math.radians(cdef["lon"][1])
    cam_pano.latitude_min, cam_pano.latitude_max = math.radians(cdef["lat"][0]), math.radians(cdef["lat"][1])
else:
    cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0
    cd.angle_x = math.radians(c["hfov_deg"])
co = bpy.data.objects.new("capa", cd); sc.collection.objects.link(co)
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
sc.cycles.volume_bounces = 2
sc.cycles.transparent_max_bounces = 8
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.cycles.sample_clamp_indirect = 10.0
sc.cycles.seed = 1234
sc.cycles.use_animated_seed = False
sc.cycles.use_light_tree = True
sc.cycles.volume_step_rate = 1.0
sc.cycles.volume_max_steps = 256
sc.view_settings.view_transform = "Filmic" if "Filmic" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"
sc.view_settings.look = "None"
sc.view_settings.exposure = 0.0
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.resolution_x, sc.render.resolution_y = W_, H_
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SALIDA))
print("ESCENA LISTA", SALIDA, "variante", VARIANTE, "capa", CAM_ID)
