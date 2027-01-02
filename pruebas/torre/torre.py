"""BLACK VEIL · Duelo TORRES SOBRE LAS NUBES · foto rápida de control (pedido del dueño 20/12/2026: «una prueba rápida de 1 foto
como se ven los detalles, sin mucha calidad»; «las 3 opciones, de noche y de día: noche con luces y de día no»).
Entrada: el JSON que exporta el juego (Operación Nexus: tools/duelo/exportar_puesto.gd … torre): triángulos por material en
coordenadas LOCALES de Godot (frente en z = 0 mirando a +z, la torre hacia −z, azotea y = 0), carteles y lámparas.
Arma las DOS torres (la misma, instanciada girada 180° a DISTANCIA m), el mar de nubes, el cielo de la hora y, de noche, las luces.
Uso:  blender -b -P torre.py -- <torre.json> <foto> <franja> <n_franjas> <salida_dir> <carpeta_texturas>
<foto> = <hora>_<vista>: hora manana|dia|noche · vista mira|ojo|azotea. Cada trabajo renderiza UNA franja horizontal de la foto
(así una foto se reparte en varias máquinas); juntar.py las une. Salida: <foto>_f<k>.png"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Euler

A = sys.argv[sys.argv.index("--") + 1:]
ENTRADA, FOTO, FRANJA_S, NF, OUT, TEX = A[0], A[1], A[2], int(A[3]), A[4], A[5]
HORA, VISTA = FOTO.split("_", 1)
HORNEAR = VISTA == "hornear"          # <hora>_hornear <tesela>: horneado para el juego (hornear.py), no una foto
FRANJA = int(FRANJA_S) if FRANJA_S.isdigit() else 0
DIST = float(os.environ.get("DISTANCIA", "300"))
MUESTRAS = int(os.environ.get("MUESTRAS", "32"))
RES = [int(x) for x in os.environ.get("RES", "1280,720").split(",")]
os.makedirs(OUT, exist_ok=True)
D = json.load(open(ENTRADA)); TI = json.load(open(os.path.join(TEX, "texturas.json")))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
NOCHE = HORA == "noche"

def gb(x, y, z):          # Godot → Blender
    return (x, -z, y)
def lin(c):               # sRGB → lineal
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

# ------------------------------------------------------------------ materiales (texturas reales a escala verdadera)
def _tex(nt, papel, vec_pos, suf="diff"):
    t = TI[papel]; n = nt.nodes.new("ShaderNodeTexImage")
    ext = "jpg" if suf == "diff" else "png"
    n.image = bpy.data.images.load(os.path.join(TEX, f"{t['id']}_{suf}.{ext}"), check_existing=True)
    n.image.colorspace_settings.name = "sRGB" if suf == "diff" else "Non-Color"
    n.projection = "BOX"; n.projection_blend = 0.35
    mp = nt.nodes.new("ShaderNodeMapping"); s = 1000.0 / t["mm"][0]
    mp.inputs["Scale"].default_value = (s, s, s); nt.links.new(vec_pos, mp.inputs["Vector"]); nt.links.new(mp.outputs[0], n.inputs["Vector"])
    return n

def material(nombre, papel, modo, ref=(0.5, 0.5, 0.5), rug=0.85, bump=0.3, metal=0.0, mezcla=0.6):
    """«propio»: el color de la foto matizado por la variación del juego; «tinte»: el gris de la foto × el color del juego."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); at = nt.nodes.new("ShaderNodeVertexColor"); at.layer_name = "col"
    pos = geo.outputs["Position"]
    d = _tex(nt, papel, pos); dp = _tex(nt, papel, pos, "disp"); col = d.outputs["Color"]
    if modo == "tinte":
        bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(col, bw.inputs[0])
        k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 1.0 / 0.42; nt.links.new(bw.outputs[0], k.inputs[0])
        mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"; mm.inputs[0].default_value = mezcla
        nt.links.new(at.outputs["Color"], mm.inputs[6]); nt.links.new(k.outputs[0], mm.inputs[7]); col = mm.outputs[2]
    else:
        dv = nt.nodes.new("ShaderNodeMix"); dv.data_type = "RGBA"; dv.blend_type = "DIVIDE"; dv.inputs[0].default_value = 1.0
        nt.links.new(at.outputs["Color"], dv.inputs[6]); dv.inputs[7].default_value = lin(ref) + (1.0,)
        mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"; mm.inputs[0].default_value = mezcla
        nt.links.new(col, mm.inputs[6]); nt.links.new(dv.outputs[2], mm.inputs[7]); col = mm.outputs[2]
    nt.links.new(col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rug; b.inputs["Metallic"].default_value = metal
    bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = bump; bu.inputs["Distance"].default_value = 0.02
    nt.links.new(dp.outputs["Color"], bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return m

def plano(nombre, rug=0.6, metal=0.0, emite=0.0, color_emision=None, ior=1.45, spec=0.5):
    """Color del vértice; si `emite` > 0 brilla con ese color (o con `color_emision`)."""
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "col"; nt.links.new(vc.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rug; b.inputs["Metallic"].default_value = metal; b.inputs["IOR"].default_value = ior
    if emite > 0:
        if color_emision: b.inputs["Emission Color"].default_value = color_emision + (1,)
        else: nt.links.new(vc.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emite
    return m

C = {"losa": (0.55, 0.55, 0.53), "fachada": (0.58, 0.57, 0.54), "sacos": (0.60, 0.53, 0.38), "madera": (0.52, 0.40, 0.27)}
MATS = {
    "losa": material("m_losa", "losa", "propio", C["losa"], 0.9, 0.35, mezcla=0.75),
    "fachada": material("m_fachada", "fachada", "propio", C["fachada"], 0.9, 0.3, mezcla=0.7),
    "hormigon": material("m_hormigon", "fachada", "tinte", rug=0.85, bump=0.3, mezcla=0.85),
    "acero": material("m_acero", "metal", "tinte", rug=0.45, bump=0.15, metal=0.6, mezcla=0.9),
    "metal": material("m_metal", "oxido", "tinte", rug=0.5, bump=0.2, metal=0.4, mezcla=0.85),
    "pintura": material("m_pintura", "metal", "tinte", rug=0.4, bump=0.1, metal=0.2, mezcla=0.95),
    "chapa": material("m_chapa", "chapa", "tinte", rug=0.5, bump=0.5, metal=0.3, mezcla=0.85),
    "sacos": material("m_sacos", "sacos", "propio", C["sacos"], 0.95, 0.45),
    "lona": material("m_lona", "lona", "tinte", rug=0.9, bump=0.15),
    "madera": material("m_madera", "madera", "propio", C["madera"], 0.8, 0.4),
    "roca": material("m_roca", "roca", "tinte", rug=0.85, bump=0.6),
    "plastico": plano("m_plastico", 0.35),
    "interior": plano("m_interior", 0.8),
    "vidrio": plano("m_vidrio", 0.04, 0.0, ior=1.5),
    "panel": plano("m_panel", 0.08, 0.3),
    # de noche prenden lámparas, ventanas y balizas; de día no (pedido del dueño)
    "luz": plano("m_luz", 0.3, emite=14.0 if NOCHE else 0.0, color_emision=(1.0, 0.86, 0.62)),
    "ventana_luz": plano("m_ventana_luz", 0.05, emite=3.5 if NOCHE else 0.0, color_emision=(1.0, 0.72, 0.42)) if NOCHE else plano("m_ventana_luz_dia", 0.04, ior=1.5),
    "baliza": plano("m_baliza", 0.2, emite=30.0 if NOCHE else 0.4, color_emision=(1.0, 0.08, 0.04)),
}
if not NOCHE:   # de día las ventanas «encendidas» son vidrio como las otras, apenas más claras (se ve el cuarto)
    for v in (MATS["ventana_luz"],):
        b = v.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.05, 0.065, 0.075, 1)
        for l in list(v.node_tree.links):
            if l.to_socket == b.inputs["Base Color"]: v.node_tree.links.remove(l)
MATS["papel"] = plano("m_papel", 0.8)

TORRE = bpy.data.collections.new("torre")   # la torre (no se linkea a la escena: se usa como instancia ×2)
def objeto(nombre, datos, mat):
    v = datos["v"]; c = datos["c"]; nt = len(c) // 3
    bm = bmesh.new(); capa = bm.loops.layers.float_color.new("col")
    for t in range(nt):
        vs = [bm.verts.new(gb(v[(t * 3 + k) * 3], v[(t * 3 + k) * 3 + 1], v[(t * 3 + k) * 3 + 2])) for k in range(3)]
        try: f = bm.faces.new(vs[::-1])
        except ValueError: continue
        cc = lin(c[t * 3:t * 3 + 3]) + (1.0,)
        for l in f.loops: l[capa] = cc
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = False
    o = bpy.data.objects.new(nombre, me); TORRE.objects.link(o); me.materials.append(mat)
    return o
for k in D["mats"]:
    objeto(k, D["mats"][k], MATS.get(k, MATS["papel"]))

# carteles pintados (TORRE A-01, LAB-02): texto blanco apenas en relieve sobre la pared
m_cartel = bpy.data.materials.new("m_cartel"); m_cartel.use_nodes = True
bc = m_cartel.node_tree.nodes["Principled BSDF"]; bc.inputs["Base Color"].default_value = lin((0.9, 0.9, 0.86)) + (1,); bc.inputs["Roughness"].default_value = 0.7
for ct in D.get("carteles", []):
    cu = bpy.data.curves.new("cartel", "FONT"); cu.body = ct["texto"]; cu.size = float(ct["alto"]) * 1.25
    cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = 0.006
    o = bpy.data.objects.new("cartel_" + ct["texto"], cu); TORRE.objects.link(o)
    px, py, pz = ct["pos"]; o.location = gb(px, py, pz + 0.02); o.rotation_euler = (math.pi * 0.5, 0, 0)
    cu.materials.append(m_cartel)
    bpy.context.view_layer.update()
    if o.dimensions.x > float(ct["ancho_max"]):
        k = float(ct["ancho_max"]) / o.dimensions.x; o.scale = (k, k, k)

# lámparas de la torre (de noche)
if NOCHE:
    for L in D.get("luces", []):
        x, y, z, dx, dy, dz, tipo = L
        if tipo == "foco":
            ld = bpy.data.lights.new("foco", "SPOT"); ld.energy = 900.0; ld.spot_size = math.radians(95); ld.spot_blend = 0.6
            ld.color = (1.0, 0.84, 0.62); ld.shadow_soft_size = 0.15
        elif tipo == "interior":
            ld = bpy.data.lights.new("interior", "POINT"); ld.energy = 120.0; ld.color = (1.0, 0.85, 0.65); ld.shadow_soft_size = 0.3
        else:
            ld = bpy.data.lights.new("baliza", "POINT"); ld.energy = 6.0; ld.color = (1.0, 0.1, 0.05); ld.shadow_soft_size = 0.05
        o = bpy.data.objects.new(ld.name, ld); TORRE.objects.link(o); o.location = gb(x, y, z)
        o.rotation_euler = Vector(gb(dx, dy, dz)).to_track_quat("-Z", "Y").to_euler()
    # cada ventana encendida ilumina un poco el cuarto de atrás: una luz de área por piso detrás de la fachada
    for yy in (-2.6, -7.1):
        ld = bpy.data.lights.new("cuartos", "AREA"); ld.shape = "RECTANGLE"; ld.size = 34; ld.size_y = 3; ld.energy = 2500; ld.color = (1.0, 0.75, 0.5)
        o = bpy.data.objects.new("cuartos", ld); TORRE.objects.link(o); o.location = gb(0, yy, -2.5); o.rotation_euler = Vector(gb(0, 0, 1)).to_track_quat("-Z", "Y").to_euler()

def instancia(nombre, pos, giro):
    e = bpy.data.objects.new(nombre, None); e.instance_type = "COLLECTION"; e.instance_collection = TORRE
    e.location = pos; e.rotation_euler = (0, 0, giro); sc.collection.objects.link(e)
if HORNEAR:
    sc.collection.children.link(TORRE)                       # se hornea la torre real (en el origen), no una instancia
else:
    instancia("su_torre", (0, 0, 0), 0.0)                   # la de enfrente (en el juego: su_puesto, en el origen)
instancia("tu_torre", gb(0, 0, DIST), math.pi)             # la tuya: la misma, girada 180°, a DIST m

# ------------------------------------------------------------------ mar de nubes: malla desplazada (como en el juego) + niebla
HORIZ = {"manana": (0.95, 0.70, 0.62), "dia": (0.78, 0.86, 0.95), "noche": (0.07, 0.09, 0.14)}[HORA]
def nubes(nombre, lado, subdiv, z, fuerza, escala):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=subdiv, y_subdivisions=subdiv, size=lado, location=(0, -DIST * 0.5, z))
    o = bpy.context.active_object; o.name = nombre
    tx = bpy.data.textures.new(nombre + "_tx", "CLOUDS"); tx.noise_scale = escala; tx.noise_depth = 4; tx.noise_basis = "ORIGINAL_PERLIN"
    md = o.modifiers.new("bultos", "DISPLACE"); md.texture = tx; md.strength = fuerza; md.mid_level = 0.45; md.texture_coords = "GLOBAL"
    for p in o.data.polygons: p.use_smooth = True
    m = bpy.data.materials.new("m_" + nombre); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.92, 0.93, 0.96, 1) if not NOCHE else (0.55, 0.6, 0.72, 1)
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Subsurface Weight"].default_value = 0.35; b.inputs["Subsurface Radius"].default_value = (1.0, 1.0, 1.0)
    b.inputs["Subsurface Scale"].default_value = 2.0
    o.data.materials.append(m)
    return o
if HORNEAR:   # para hornear, las nubes más bajas (rebote de luz) y no tapan el pedazo de fachada que el juego muestra (hasta y ≈ −16)
    nubes("nubes_cerca", 1600, 420, -21.0, 9.0, 28.0)
else:
    nubes("nubes_cerca", 1600, 420, -17.0, 16.0, 28.0)
nubes("nubes_lejos", 9000, 160, -21.0, 30.0, 140.0)

# ------------------------------------------------------------------ cielo y sol según la hora
SOL_H = {"manana": (0.86, 0.10, 0.30), "dia": (0.55, 0.72, 0.30), "noche": (-0.3, 0.55, -0.78)}[HORA]   # Godot
hacia_sol = Vector(gb(*SOL_H)).normalized()
def ROT_SOL(v):     # giro del sol del cielo Nishita: 0 = hacia +y de Blender, crece hacia +x (comprobado con un panorama de prueba)
    return math.atan2(v.x, v.y)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground"); nt.links.new(bg.outputs[0], out.inputs["Surface"])
if not NOCHE:
    sk = nt.nodes.new("ShaderNodeTexSky"); sk.sky_type = "NISHITA"
    sk.sun_elevation = math.asin(max(hacia_sol.z, 0.02)); sk.sun_rotation = ROT_SOL(hacia_sol)
    sk.air_density = 1.0; sk.dust_density = 2.5 if HORA == "manana" else 1.0; sk.ozone_density = 1.0
    sk.sun_disc = True; sk.altitude = 1200.0
    nt.links.new(sk.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.35 if HORA == "manana" else 0.25
    sol = bpy.data.lights.new("sol", "SUN"); sol.energy = 3.2 if HORA == "manana" else 4.2; sol.angle = math.radians(0.6)
    sol.color = (1.0, 0.72, 0.5) if HORA == "manana" else (1.0, 0.96, 0.9)
else:
    # noche: degradé azul oscuro + estrellas + luna (luz de luna fría y débil)
    g = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(g.outputs["Generated"], sp.inputs[0])
    gd = nt.nodes.new("ShaderNodeNewGeometry"); sp2 = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(gd.outputs["Incoming"], sp2.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = -0.5
    nt.links.new(sp2.outputs["Z"], mr.inputs["Value"])
    rp = nt.nodes.new("ShaderNodeValToRGB"); rp.color_ramp.elements[0].color = (0.035, 0.045, 0.075, 1); rp.color_ramp.elements[1].color = (0.004, 0.006, 0.014, 1)
    nt.links.new(mr.outputs[0], rp.inputs[0])
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 420.0; vo.feature = "DISTANCE_TO_EDGE"
    nt.links.new(gd.outputs["Incoming"], vo.inputs["Vector"])
    vo2 = nt.nodes.new("ShaderNodeTexVoronoi"); vo2.inputs["Scale"].default_value = 420.0; nt.links.new(gd.outputs["Incoming"], vo2.inputs["Vector"])
    st = nt.nodes.new("ShaderNodeMath"); st.operation = "LESS_THAN"; st.inputs[1].default_value = 0.04; nt.links.new(vo2.outputs["Distance"], st.inputs[0])
    st2 = nt.nodes.new("ShaderNodeMath"); st2.operation = "MULTIPLY"; st2.inputs[1].default_value = 0.6; nt.links.new(st.outputs[0], st2.inputs[0])
    ad = nt.nodes.new("ShaderNodeMix"); ad.data_type = "RGBA"; ad.blend_type = "ADD"; ad.inputs[0].default_value = 1.0
    nt.links.new(rp.outputs["Color"], ad.inputs[6]); nt.links.new(st2.outputs[0], ad.inputs[7])
    nt.links.new(ad.outputs[2], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 1.0
    sol = bpy.data.lights.new("luna", "SUN"); sol.energy = 0.12; sol.angle = math.radians(0.5); sol.color = (0.62, 0.72, 1.0)
so = bpy.data.objects.new("sol", sol); sc.collection.objects.link(so)
so.rotation_euler = (-hacia_sol).to_track_quat("-Z", "Y").to_euler()

if HORNEAR:
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hornear.py")).read())
    sys.exit(0)
# ------------------------------------------------------------------ cámaras (en coordenadas de Godot, como en shots_torres.gd)
def tu(x, y, z):        # punto local de TU torre (girada 180°, a DIST) → global de Godot
    return (-x, y, DIST - z)
CAMS = {   # ojo, mira, lente (mm, sensor 36)
    "mira": (tu(-6.5, 1.62, -0.6), (0.0, -4.0, -6.0), 190.0),
    "ojo": (tu(-6.5, 1.62, -0.6), (0.0, -3.0, -60.0), 26.0),
    "azotea": ((10.0, 22.0, 18.0), (0.0, 0.0, -10.0), 20.0),
}
ojo, mira, lente = CAMS[VISTA]
cam = bpy.data.cameras.new("cam"); co = bpy.data.objects.new("cam", cam); sc.collection.objects.link(co); sc.camera = co
co.location = gb(*ojo); co.rotation_euler = (Vector(gb(*mira)) - co.location).to_track_quat("-Z", "Y").to_euler()
cam.lens = lente; cam.sensor_width = 36.0; cam.clip_end = 12000.0; cam.clip_start = 0.1

# ------------------------------------------------------------------ render: rápido (prueba), con niebla por la pasada de distancia
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.05; cy.use_denoising = True
try: cy.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
cy.max_bounces = 4; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.sample_clamp_indirect = 6; cy.seed = 77
try: cy.use_light_tree = True
except Exception: pass
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
for lk in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try: sc.view_settings.look = lk; break
    except Exception: pass
sc.view_settings.exposure = {"manana": 0.0, "dia": -0.3, "noche": 0.6}[HORA]
sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
sc.render.film_transparent = True
vl = sc.view_layers[0]; vl.use_pass_mist = True; vl.use_pass_environment = True
w.mist_settings.start = 40.0; w.mist_settings.depth = 2600.0; w.mist_settings.falloff = "LINEAR"
sc.use_nodes = True; ct = sc.node_tree; ct.nodes.clear()
rl = ct.nodes.new("CompositorNodeRLayers"); cmp = ct.nodes.new("CompositorNodeComposite")
k = ct.nodes.new("CompositorNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 0.85 if not NOCHE else 0.9
ct.links.new(rl.outputs["Mist"], k.inputs[0])
mx = ct.nodes.new("CompositorNodeMixRGB"); mx.inputs[2].default_value = lin(HORIZ) + (1,)
ct.links.new(k.outputs[0], mx.inputs[0]); ct.links.new(rl.outputs["Image"], mx.inputs[1])
sa = ct.nodes.new("CompositorNodeSetAlpha"); ct.links.new(mx.outputs[0], sa.inputs[0]); ct.links.new(rl.outputs["Alpha"], sa.inputs[1])
ao = ct.nodes.new("CompositorNodeAlphaOver"); ct.links.new(rl.outputs["Env"], ao.inputs[1]); ct.links.new(sa.outputs[0], ao.inputs[2])
ct.links.new(ao.outputs[0], cmp.inputs["Image"])
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"; sc.render.image_settings.color_depth = "8"
# franja k de NF (0 = arriba)
sc.render.use_border = True; sc.render.use_crop_to_border = True
sc.render.border_min_x, sc.render.border_max_x = 0.0, 1.0
sc.render.border_min_y = 1.0 - (FRANJA + 1) / NF; sc.render.border_max_y = 1.0 - FRANJA / NF
sc.render.filepath = os.path.join(OUT, f"{FOTO}_f{FRANJA}.png")
bpy.ops.render.render(write_still=True)
print("LISTO", FOTO, FRANJA)
