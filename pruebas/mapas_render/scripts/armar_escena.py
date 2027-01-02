"""ARMADO DE LA ESCENA DE BLENDER desde lo que exportó Godot (única fuente de verdad).
  blender -b -P armar_escena.py -- <mapa.json> <camara_id> <variante> <salida.blend> [muestras]
Importa mapas/<id>/fuente/<id>.glb (geometría + materiales con nombre), pone materiales PBR por nombre, luces (luces.json + lámparas
del layout), cielo/ambiente de la variante y la cámara maestra del manifiesto. NO mueve ni escala nada de lo que vino de Godot."""
import json, math, os, sys
import bpy, mathutils

ARGS = sys.argv[sys.argv.index("--") + 1:]
MAPA, CAM_ID, VARIANTE, SALIDA = ARGS[:4]
MUESTRAS = int(ARGS[4]) if len(ARGS) > 4 else 192
RAIZ = os.path.dirname(os.path.abspath(MAPA))
M = json.load(open(MAPA))
LAYOUT = os.path.join(RAIZ, "fuente", "layout.json")          # copia de estate_layout.json hecha por generar_manifiesto.py (lámparas, piscina, puestos)


def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_a_color(h):
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (srgb2lin(r), srgb2lin(g), srgb2lin(b), 1.0)


def g2b(p):                       # Godot (x, y, z) -> Blender (x, -z, y)
    return (p[0], -p[2], p[1])


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(RAIZ, "fuente", M["id"] + ".glb"))
sc = bpy.context.scene

# ------------------------------------------------------------------ materiales por nombre
PRESETS = {  # prefijo: (rugosidad, metal, escala del ruido)
    "plaster": (0.9, 0.0, 40.0), "paint": (0.6, 0.0, 30.0), "plank": (0.5, 0.0, 12.0), "carpet": (1.0, 0.0, 80.0),
    "tilef": (0.25, 0.0, 6.0), "stone": (0.85, 0.0, 25.0), "sheet": (0.45, 0.7, 18.0), "concrete": (0.95, 0.0, 14.0),
    "metal": (0.35, 0.9, 10.0), "asphalt": (0.97, 0.0, 60.0),
}


def material_pbr(mat, prefijo, hexcol):
    rug, met, esc = PRESETS[prefijo]
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    base = hex_a_color(hexcol) if hexcol else {"concrete": (0.42, 0.42, 0.4, 1), "metal": (0.55, 0.57, 0.6, 1), "asphalt": (0.07, 0.07, 0.075, 1)}.get(prefijo, (0.5, 0.5, 0.5, 1))
    ruido = nt.nodes.new("ShaderNodeTexNoise")
    ruido.inputs["Scale"].default_value = esc
    ruido.inputs["Detail"].default_value = 6
    mezcla = nt.nodes.new("ShaderNodeMix")
    mezcla.data_type = "RGBA"
    mezcla.inputs[0].default_value = 0.12
    mezcla.inputs[6].default_value = base
    mezcla.inputs[7].default_value = tuple(c * 0.7 for c in base[:3]) + (1.0,)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    nt.links.new(coord.outputs["Object"], ruido.inputs["Vector"])
    nt.links.new(ruido.outputs["Fac"], mezcla.inputs[0])
    nt.links.new(mezcla.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rug
    bsdf.inputs["Metallic"].default_value = met
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    nt.links.new(ruido.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs[0], out.inputs[0])


def material_vidrio(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    g = nt.nodes.new("ShaderNodeBsdfGlass")
    g.inputs["Roughness"].default_value = 0.02
    g.inputs["IOR"].default_value = 1.45
    g.inputs["Color"].default_value = (0.82, 0.92, 0.95, 1)
    nt.links.new(g.outputs[0], out.inputs[0])


def es_transparente(mat):
    if not mat.use_nodes:
        return False
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            a = n.inputs["Alpha"]
            if a.is_linked or a.default_value < 0.98:
                return True
    return False


reemplazados = {"pbr": 0, "vidrio": 0, "conservado": 0}
for mat in bpy.data.materials:
    nombre = mat.name.split(".")[0]
    pref, _, col = nombre.partition("_")
    if pref in PRESETS and (pref in ("concrete", "metal", "asphalt") or len(col) == 6):
        material_pbr(mat, pref, col if len(col) == 6 else None)
        reemplazados["pbr"] += 1
    elif es_transparente(mat):
        material_vidrio(mat)
        reemplazados["vidrio"] += 1
    else:
        reemplazados["conservado"] += 1
print("MATERIALES", reemplazados)

# ------------------------------------------------------------------ RETOQUE (como si se jugara así): terreno con pasto/tierra, follaje con luz propia mínima
def terreno_pasto(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    def ruido(escala, det, rug=0.5):
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = escala; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = rug
        nt.links.new(geo.outputs["Position"], n.inputs["Vector"])
        return n
    grande, medio, fino = ruido(0.035, 3), ruido(0.4, 5), ruido(6.0, 8, 0.7)
    r1 = nt.nodes.new("ShaderNodeValToRGB")                       # pasto: verde seco -> verde sano -> tierra
    r1.color_ramp.elements[0].position = 0.35; r1.color_ramp.elements[1].position = 0.65
    r1.color_ramp.elements[0].color = (0.035, 0.07, 0.018, 1); r1.color_ramp.elements[1].color = (0.075, 0.14, 0.03, 1)
    e = r1.color_ramp.elements.new(0.9); e.color = (0.09, 0.07, 0.04, 1)
    nt.links.new(grande.outputs["Fac"], r1.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"; mix.inputs[0].default_value = 1.0
    r2 = nt.nodes.new("ShaderNodeValToRGB")
    r2.color_ramp.elements[0].color = (0.55, 0.55, 0.5, 1); r2.color_ramp.elements[1].color = (1.25, 1.25, 1.1, 1)
    nt.links.new(medio.outputs["Fac"], r2.inputs[0])
    nt.links.new(r1.outputs[0], mix.inputs[6]); nt.links.new(r2.outputs[0], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6; bump.inputs["Distance"].default_value = 0.05
    nt.links.new(fino.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    bsdf.inputs["Roughness"].default_value = 0.93
    nt.links.new(bsdf.outputs[0], out.inputs[0])


def follaje_vivo(mat, fuerza=0.06):
    if not mat.use_nodes:
        return
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            col = n.inputs["Base Color"].default_value
            if "Emission Color" in n.inputs and not n.inputs["Emission Color"].is_linked:
                if n.inputs["Base Color"].is_linked:
                    mat.node_tree.links.new(n.inputs["Base Color"].links[0].from_socket, n.inputs["Emission Color"])
                else:
                    n.inputs["Emission Color"].default_value = (col[0], col[1] * 1.1, col[2], 1.0)
                n.inputs["Emission Strength"].default_value = fuerza


for mat in bpy.data.materials:
    nm = mat.name.split(".")[0]
    if nm in ("Material_185", "Material_184"):
        terreno_pasto(mat)
    elif nm.lower().startswith(("leaves", "grass_shader", "stems")) or nm in ("Material_5", "Material_6"):
        follaje_vivo(mat, 0.05 if nm.lower().startswith("leaves") else (0.1 if nm.startswith("Material_") else 0.12))


# ------------------------------------------------------------------ autos terminados (modelos del dueño, con ruedas y puertas arregladas: fuente/autos/*.glb)
AUTOS_JSON = os.path.join(RAIZ, "fuente", "autos.json")
MODELO_DE_AUTO = {"escape": "cls63", "guest": "alpha", "security": "huntley"}
if os.path.exists(AUTOS_JSON):
    for a in json.load(open(AUTOS_JSON))["autos"]:
        ruta = os.path.join(RAIZ, "fuente", "autos", MODELO_DE_AUTO.get(a["role"], "alpha") + ".glb")
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=ruta)
        nuevos = [o for o in bpy.data.objects if o not in antes]
        raiz_a = [o for o in nuevos if o.parent is None][0]
        raiz_a.name = "auto_" + a["id"]
        # apoyado de verdad: se busca la superficie (asfalto/pasto) bajo las 4 ruedas con rayos y se apoya sobre la más alta
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        base = g2b(a["pos"])
        zs = []
        for dx in (-0.9, 0.9):
            for dy in (-1.6, 1.6):
                c, sn = math.cos(math.radians(a["yaw"])), math.sin(math.radians(a["yaw"]))
                ox, oy = base[0] + dx * c - dy * sn, base[1] + dx * sn + dy * c
                ok, hit, _n, _i, ob, _m = sc.ray_cast(dg, (ox, oy, base[2] + 2.0), (0, 0, -1), distance=4.0)
                if ok and not ob.name.startswith("auto_"):
                    zs.append(hit.z)
        z_suelo = max(zs) if zs else base[2]
        print("AUTO suelo", a["id"], "godot y %.3f" % base[2], "superficie %.3f" % z_suelo)
        raiz_a.location = (base[0], base[1], z_suelo)
        raiz_a.rotation_euler = (0, 0, math.radians(a["yaw"]))      # yaw de Godot sobre Y = giro sobre Z de Blender; el frente del modelo es +Z de Godot
        print("AUTO", a["id"], MODELO_DE_AUTO.get(a["role"], "alpha"))

# ------------------------------------------------------------------ luces
LZ = json.load(open(os.path.join(RAIZ, "fuente", "luces.json")))["luces"]
L = json.load(open(LAYOUT))
variante = VARIANTE
noche = variante != "atardecer"
for i, l in enumerate(LZ):
    ld = bpy.data.lights.new("luz_%02d" % i, "POINT")
    ld.color = tuple(l["color"])
    ld.energy = l["energia"] * max(l["rango"], 4.0) ** 2 * 18.0       # W: ajustable por variante en el manifiesto
    ld.shadow_soft_size = 0.15
    o = bpy.data.objects.new(ld.name, ld)
    o.location = g2b(l["pos"])
    sc.collection.objects.link(o)
for i, lp in enumerate(L["objects"].get("lamps", [])):
    ld = bpy.data.lights.new("farol_%02d" % i, "POINT")
    ld.color = (1.0, 0.82, 0.55)
    ld.energy = 140.0 * float(lp.get("glow", 3.0)) / 3.0 if noche else 25.0
    ld.shadow_soft_size = 0.1
    o = bpy.data.objects.new(ld.name, ld)
    o.location = g2b(lp["pos"])
    sc.collection.objects.link(o)
ch = L["objects"]["chandelier"]
ld = bpy.data.lights.new("araña", "POINT"); ld.color = (1.0, 0.9, 0.7); ld.energy = 260.0
o = bpy.data.objects.new("araña", ld); o.location = g2b((ch["pos"][0], ch["pos"][1] - ch["drop"], ch["pos"][2])); sc.collection.objects.link(o)


# ------------------------------------------------------------------ RETOQUE: farolitos visibles, luz bajo el agua, relleno frío de luna, halos
for i, lp in enumerate(L["objects"].get("lamps", [])):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=g2b(lp["pos"]), segments=12, ring_count=8)
    bola = bpy.context.active_object; bola.name = "bulbo_%02d" % i
    bm = bpy.data.materials.new("bulbo_%02d" % i); bm.use_nodes = True
    be = bm.node_tree.nodes["Principled BSDF"]
    be.inputs["Emission Color"].default_value = (1.0, 0.8, 0.5, 1); be.inputs["Emission Strength"].default_value = 40.0 if noche else 3.0
    bola.data.materials.append(bm)
    bola.visible_shadow = False
xp0, zp0, xp1, zp1 = L["objects"]["pool"]["rect"]
for k in range(3):
    ld = bpy.data.lights.new("agua_luz_%d" % k, "POINT"); ld.color = (0.25, 0.8, 1.0); ld.energy = 900.0 if noche else 150.0; ld.shadow_soft_size = 0.4
    o = bpy.data.objects.new(ld.name, ld)
    o.location = g2b((xp0 + (xp1 - xp0) * (0.2 + 0.3 * k), L["objects"]["pool"]["y"] - 0.9, (zp0 + zp1) / 2)); sc.collection.objects.link(o)

# ------------------------------------------------------------------ agua de la piscina
pl = L["objects"]["pool"]
x0, z0, x1, z1 = pl["rect"]
bpy.ops.mesh.primitive_plane_add(size=1.0, location=g2b(((x0 + x1) / 2, pl["y"] - 0.18, (z0 + z1) / 2)))
agua = bpy.context.active_object
agua.name = "agua_piscina"
agua.scale = (x1 - x0, z1 - z0, 1.0)
am = bpy.data.materials.new("agua")
am.use_nodes = True
nt = am.node_tree
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial"); gl = nt.nodes.new("ShaderNodeBsdfGlass"); gl.inputs["Color"].default_value = (0.35, 0.75, 0.85, 1); gl.inputs["Roughness"].default_value = 0.04; gl.inputs["IOR"].default_value = 1.33
nt.links.new(gl.outputs[0], out.inputs[0])
agua.data.materials.append(am)

# ------------------------------------------------------------------ cielo y ambiente (mismos valores que estate_world.gd _setup_environment)
AMB = {
    "noche": {"top": (0.012, 0.018, 0.04), "horizon": (0.07, 0.085, 0.13), "luna_rot": (-38, 160), "luna_col": (0.62, 0.7, 1.0), "luna_e": 3.2, "stars": 1.0, "niebla": 0.0022, "exposicion": 0.2},
    "atardecer": {"top": (0.16, 0.2, 0.38), "horizon": (0.95, 0.52, 0.32), "luna_rot": (-9, -72), "luna_col": (1.0, 0.66, 0.42), "luna_e": 3.5, "stars": 0.0, "niebla": 0.0016, "exposicion": 0.35},
}
A = AMB["atardecer" if not noche else "noche"]
w = bpy.data.worlds.new("cielo")
w.use_nodes = True
nt = w.node_tree
nt.nodes.clear()
sal = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground")
coord = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); rampa = nt.nodes.new("ShaderNodeValToRGB")
nt.links.new(coord.outputs["Generated"], sep.inputs[0])
mapeo = nt.nodes.new("ShaderNodeMapRange"); mapeo.inputs[1].default_value = 0.45; mapeo.inputs[2].default_value = 1.0
nt.links.new(sep.outputs["Z"], mapeo.inputs[0])
rampa.color_ramp.elements[0].color = A["horizon"] + (1,)
rampa.color_ramp.elements[1].color = A["top"] + (1,)
nt.links.new(mapeo.outputs[0], rampa.inputs[0])
nt.links.new(rampa.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = 1.0
nt.links.new(bg.outputs[0], sal.inputs[0])
if noche and not os.environ.get("SIN_ESTRELLAS"):
    # estrellas (Voronoi por dirección) y disco de luna en la dirección de la luz
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.voronoi_dimensions = "3D"; vor.feature = "DISTANCE_TO_EDGE" if False else "F1"; vor.inputs["Scale"].default_value = 420.0
    nt.links.new(coord.outputs["Generated"], vor.inputs["Vector"])
    umb = nt.nodes.new("ShaderNodeMapRange"); umb.inputs[1].default_value = 0.02; umb.inputs[2].default_value = 0.0
    nt.links.new(vor.outputs["Distance"], umb.inputs[0])
    est = nt.nodes.new("ShaderNodeMath"); est.operation = "POWER"; est.inputs[1].default_value = 6.0
    nt.links.new(umb.outputs[0], est.inputs[0])
    mulh = nt.nodes.new("ShaderNodeMath"); mulh.operation = "MULTIPLY"; mulh.inputs[1].default_value = 3.0
    nt.links.new(est.outputs[0], mulh.inputs[0])
    sumar = nt.nodes.new("ShaderNodeMix"); sumar.data_type = "RGBA"; sumar.blend_type = "ADD"; sumar.inputs[0].default_value = 1.0
    nt.links.new(rampa.outputs[0], sumar.inputs[6])
    col_est = nt.nodes.new("ShaderNodeCombineColor")
    for nm_ in ("Red", "Green", "Blue"):
        nt.links.new(mulh.outputs[0], col_est.inputs[nm_])
    nt.links.new(col_est.outputs[0], sumar.inputs[7])
    nt.links.new(sumar.outputs[2], bg.inputs[0])
sc.world = w
luna = bpy.data.lights.new("luna", "SUN")
luna.color = A["luna_col"]; luna.energy = A["luna_e"]; luna.angle = math.radians(1.0)
lo = bpy.data.objects.new("luna", luna)
lo.rotation_euler = (math.radians(90 + A["luna_rot"][0] * -1 if False else 0), 0, 0)
# dirección de la luz como en Godot: rotation_degrees = (pitch, yaw, 0); la luz apunta a -Z local
pit, yaw = math.radians(A["luna_rot"][0]), math.radians(A["luna_rot"][1])
dg = mathutils.Vector((-math.sin(yaw) * math.cos(pit), math.sin(pit), -math.cos(yaw) * math.cos(pit)))   # dirección Godot (hacia donde apunta)
db = mathutils.Vector(g2b(dg))
lo.rotation_euler = db.to_track_quat("-Z", "Y").to_euler()
sc.collection.objects.link(lo)


# ------------------------------------------------------------------ RETOQUE: bruma baja (volumen leve que da halos a los faroles) y relleno frío
rel = bpy.data.lights.new("relleno_frio", "SUN"); rel.color = (0.45, 0.55, 0.9); rel.energy = 0.35; rel.angle = math.radians(25)
ro = bpy.data.objects.new("relleno_frio", rel); ro.rotation_euler = (math.radians(55), 0, math.radians(-30)); sc.collection.objects.link(ro)

# ------------------------------------------------------------------ cámara maestra
cdef = [c for c in M["camaras"] if c["id"] == CAM_ID][0]
c = cdef["camara"]
cd = bpy.data.cameras.new("maestra")
cd.sensor_fit = "HORIZONTAL"
cd.sensor_width = 36.0
cd.angle_x = math.radians(c["hfov_deg"])
cd.clip_start, cd.clip_end = 0.5, 4000.0
co = bpy.data.objects.new("maestra", cd)
sc.collection.objects.link(co)
co.location = g2b(c["pos"])
yaw, pitch = math.radians(c["yaw_deg"]), math.radians(c["pitch_deg"])
fg = mathutils.Vector((-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)))
fb = mathutils.Vector(g2b(fg))
co.rotation_euler = fb.to_track_quat("-Z", "Y").to_euler()
sc.camera = co

# ------------------------------------------------------------------ motor
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = MUESTRAS
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 6
sc.cycles.seed = 1234
sc.cycles.use_animated_seed = False
sc.cycles.use_light_tree = True
sc.view_settings.view_transform = "Filmic"        # el mismo tono que usa Godot en la misión (TONE_MAPPER_FILMIC)
sc.view_settings.exposure = A["exposicion"]
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.film_transparent = False
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(SALIDA))
print("ESCENA LISTA", SALIDA, "variante", variante, "camara", CAM_ID)
