"""BLACK VEIL · Duelo BARCOS AL ATARDECER · foto rápida de control (pedido del dueño 20/12/2026: «pasame una foto con un render
para ver cómo se vería uno rápido»). Base: pruebas/torre/torre.py.
Entrada: el JSON que exporta el juego (Operación Nexus: tools/duelo/exportar_puesto.gd … barco): triángulos por material en
coordenadas LOCALES de Godot (costado de adelante en z = 0 mirando a +z, cubierta principal y = 0), faroles y la dirección del sol.
Arma los DOS galeones (el mismo, girado 180° a DISTANCIA m), el mar (un plano con olas de relieve: liviano, como en el juego),
el cielo de atardecer con el sol en el horizonte y los faroles encendidos.
Uso:  blender -b -P barco.py -- <barco.json> <foto> <franja> <n_franjas> <salida_dir> <carpeta_texturas>
<foto> = atardecer_<vista>: vista ojo|mira|cubierta|costado. Cada trabajo renderiza UNA franja; juntar.py las une."""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
ENTRADA, FOTO, FRANJA_S, NF, OUT, TEX = A[0], A[1], A[2], int(A[3]), A[4], A[5]
HORA, VISTA = FOTO.split("_", 1)
FRANJA = int(FRANJA_S) if FRANJA_S.isdigit() else 0
DIST = float(os.environ.get("DISTANCIA", "200"))
MUESTRAS = int(os.environ.get("MUESTRAS", "32"))
RES = [int(x) for x in os.environ.get("RES", "1280,720").split(",")]
os.makedirs(OUT, exist_ok=True)
D = json.load(open(ENTRADA)); TI = json.load(open(os.path.join(TEX, "texturas.json")))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def gb(x, y, z):          # Godot → Blender
    return (x, -z, y)
def lin(c):               # sRGB → lineal
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

# ------------------------------------------------------------------ materiales: foto real × color del juego (vetas, cintas negras…)
def _tex(nt, papel, vec_pos, suf="diff"):
    t = TI[papel]; n = nt.nodes.new("ShaderNodeTexImage")
    ext = "jpg" if suf == "diff" else "png"
    n.image = bpy.data.images.load(os.path.join(TEX, f"{t['id']}_{suf}.{ext}"), check_existing=True)
    n.image.colorspace_settings.name = "sRGB" if suf == "diff" else "Non-Color"
    n.projection = "BOX"; n.projection_blend = 0.3
    mp = nt.nodes.new("ShaderNodeMapping"); s = 1000.0 / t["mm"][0]
    mp.inputs["Scale"].default_value = (s, s, s); nt.links.new(vec_pos, mp.inputs["Vector"]); nt.links.new(mp.outputs[0], n.inputs["Vector"])
    return n

def tinte(nombre, papel, rug=0.8, bump=0.35, metal=0.0, mezcla=0.85, sss=0.0):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); at = nt.nodes.new("ShaderNodeVertexColor"); at.layer_name = "col"
    pos = geo.outputs["Position"]
    d = _tex(nt, papel, pos); dp = _tex(nt, papel, pos, "disp")
    bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(d.outputs["Color"], bw.inputs[0])
    k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 1.0 / 0.40; nt.links.new(bw.outputs[0], k.inputs[0])
    mm = nt.nodes.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.blend_type = "MULTIPLY"; mm.inputs[0].default_value = mezcla
    nt.links.new(at.outputs["Color"], mm.inputs[6]); nt.links.new(k.outputs[0], mm.inputs[7])
    nt.links.new(mm.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = rug; b.inputs["Metallic"].default_value = metal
    if sss > 0:   # velas: dejan pasar algo de luz del sol de atrás
        b.inputs["Transmission Weight"].default_value = sss
    bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = bump; bu.inputs["Distance"].default_value = 0.02
    nt.links.new(dp.outputs["Color"], bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(b.outputs["BSDF"], out.inputs["Surface"])
    return m

def plano(nombre, rug=0.6, metal=0.0, emite=0.0, color_emision=None, ior=1.45, coat=0.0):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "col"; nt.links.new(vc.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rug; b.inputs["Metallic"].default_value = metal; b.inputs["IOR"].default_value = ior
    b.inputs["Coat Weight"].default_value = coat
    if emite > 0:
        if color_emision: b.inputs["Emission Color"].default_value = color_emision + (1,)
        else: nt.links.new(vc.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emite
    return m

MATS = {
    "casco": tinte("m_casco", "casco", 0.75, 0.45),
    "madera": tinte("m_madera", "madera", 0.8, 0.4),
    "metal": tinte("m_metal", "metal", 0.5, 0.25, metal=0.6, mezcla=0.7),
    "vela": tinte("m_vela", "tela", 0.95, 0.15, mezcla=0.5, sss=0.25),
    "lona": tinte("m_lona", "tela", 0.9, 0.3, mezcla=0.8),
    "cuerda": tinte("m_cuerda", "tela", 0.95, 0.4, mezcla=0.8),
    "oro": plano("m_oro", 0.22, 1.0),
    "joya": plano("m_joya", 0.05, 0.0, ior=2.4, coat=1.0),
    "luz": plano("m_luz", 0.3, emite=6.0, color_emision=(1.0, 0.75, 0.42)),
}
MATS["papel"] = plano("m_papel", 0.8)

BARCO = bpy.data.collections.new("barco")   # se usa como instancia ×2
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
    o = bpy.data.objects.new(nombre, me); BARCO.objects.link(o); me.materials.append(mat)
    return o
for k in D["mats"]:
    objeto(k, D["mats"][k], MATS.get(k, MATS["papel"]))

# faroles encendidos (al atardecer apenas se notan)
for L in D.get("luces", []):
    x, y, z = L[0], L[1], L[2]
    ld = bpy.data.lights.new("farol", "POINT"); ld.energy = 25.0; ld.color = (1.0, 0.72, 0.42); ld.shadow_soft_size = 0.1
    o = bpy.data.objects.new("farol", ld); BARCO.objects.link(o); o.location = gb(x, y, z)

def instancia(nombre, pos, giro):
    e = bpy.data.objects.new(nombre, None); e.instance_type = "COLLECTION"; e.instance_collection = BARCO
    e.location = pos; e.rotation_euler = (0, 0, giro); sc.collection.objects.link(e)
instancia("su_barco", (0, 0, 0), 0.0)
instancia("tu_barco", gb(0, 0, DIST), math.pi)

# ------------------------------------------------------------------ mar: un plano con relieve de olas (sin simulación: liviano)
AGUA_Y = float(D.get("agua_y", -3.2))
bpy.ops.mesh.primitive_plane_add(size=8000, location=(0, -DIST * 0.5, AGUA_Y))
mar = bpy.context.active_object; mar.name = "mar"
m = bpy.data.materials.new("m_mar"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (0.012, 0.045, 0.065, 1); b.inputs["Roughness"].default_value = 0.06; b.inputs["IOR"].default_value = 1.33
b.inputs["Subsurface Weight"].default_value = 0.0
co = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 2.2, 1.0)
nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
ola = nt.nodes.new("ShaderNodeTexWave"); ola.wave_type = "BANDS"; ola.bands_direction = "Y"; ola.inputs["Scale"].default_value = 0.02
ola.inputs["Distortion"].default_value = 6.0; ola.inputs["Detail"].default_value = 3.0; nt.links.new(mp.outputs[0], ola.inputs["Vector"])
ru = nt.nodes.new("ShaderNodeTexNoise"); ru.inputs["Scale"].default_value = 0.35; ru.inputs["Detail"].default_value = 8.0
nt.links.new(co.outputs["Object"], ru.inputs["Vector"])
mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "FLOAT"; mx.inputs[0].default_value = 0.45
nt.links.new(ola.outputs["Fac"], mx.inputs[2]); nt.links.new(ru.outputs["Fac"], mx.inputs[3])
bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.35; bu.inputs["Distance"].default_value = 0.4
nt.links.new(mx.outputs[0], bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
mar.data.materials.append(m)

# ------------------------------------------------------------------ cielo de atardecer: sol en el horizonte, a lo largo de los barcos
sd = D.get("sol", [0.97, 0.075, 0.0])
hacia_sol = Vector(gb(*sd)).normalized()
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground"); nt.links.new(bg.outputs[0], out.inputs["Surface"])
sk = nt.nodes.new("ShaderNodeTexSky"); sk.sky_type = "NISHITA"
sk.sun_elevation = math.asin(max(hacia_sol.z, 0.02)); sk.sun_rotation = math.atan2(hacia_sol.x, hacia_sol.y)
sk.air_density = 1.2; sk.dust_density = 3.5; sk.ozone_density = 1.0; sk.sun_disc = True; sk.sun_size = math.radians(1.6); sk.altitude = 50.0
nt.links.new(sk.outputs[0], bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.5
sol = bpy.data.lights.new("sol", "SUN"); sol.energy = 3.0; sol.angle = math.radians(0.8); sol.color = (1.0, 0.62, 0.38)
so = bpy.data.objects.new("sol", sol); sc.collection.objects.link(so)
so.rotation_euler = (-hacia_sol).to_track_quat("-Z", "Y").to_euler()

# ------------------------------------------------------------------ cámaras (coordenadas de Godot, como tools/check/shots_barcos.gd)
def tu(x, y, z):        # punto local de TU barco (girado 180°, a DIST) → global de Godot
    return (-x, y, DIST - z)
CAMS = {   # ojo, a dónde mira, lente (mm, sensor 36)
    "ojo": (tu(-8.0, 1.62, -2.3), (0.0, 2.0, -5.4), 24.0),
    "mira": (tu(-8.0, 1.62, -2.3), (-1.0, 1.4, -2.0), 260.0),
    "cubierta": (tu(-15.2, 3.7, -8.6), tu(4.0, 0.6, -1.6), 20.0),
    "costado": ((-34.0, 13.0, 30.0), (-2.0, 1.0, -5.0), 24.0),
}
ojo, mira, lente = CAMS[VISTA]
cam = bpy.data.cameras.new("cam"); cob = bpy.data.objects.new("cam", cam); sc.collection.objects.link(cob); sc.camera = cob
cob.location = gb(*ojo); cob.rotation_euler = (Vector(gb(*mira)) - cob.location).to_track_quat("-Z", "Y").to_euler()
cam.lens = lente; cam.sensor_width = 36.0; cam.clip_end = 12000.0; cam.clip_start = 0.1

if os.environ.get("SOLO_ARMAR"):
    print("ARMADO", len(bpy.data.objects), "objetos"); sys.exit(0)

# ------------------------------------------------------------------ render rápido (prueba) con bruma por la pasada de distancia
sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = MUESTRAS
cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.05; cy.use_denoising = True
try: cy.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
cy.max_bounces = 4; cy.diffuse_bounces = 3; cy.glossy_bounces = 3; cy.transmission_bounces = 2; cy.sample_clamp_indirect = 6; cy.seed = 77
try: cy.use_light_tree = True
except Exception: pass
vt = [e.identifier for e in sc.view_settings.bl_rna.properties["view_transform"].enum_items]
sc.view_settings.view_transform = "AgX" if "AgX" in vt else "Filmic"
for lk in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try: sc.view_settings.look = lk; break
    except Exception: pass
sc.view_settings.exposure = 0.3
sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.resolution_percentage = 100
sc.render.film_transparent = True
vl = sc.view_layers[0]; vl.use_pass_mist = True; vl.use_pass_environment = True
w.mist_settings.start = 80.0; w.mist_settings.depth = 3500.0; w.mist_settings.falloff = "QUADRATIC"
sc.use_nodes = True; ct = sc.node_tree; ct.nodes.clear()
rl = ct.nodes.new("CompositorNodeRLayers"); cmp = ct.nodes.new("CompositorNodeComposite")
k = ct.nodes.new("CompositorNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 0.6
ct.links.new(rl.outputs["Mist"], k.inputs[0])
mx = ct.nodes.new("CompositorNodeMixRGB"); mx.inputs[2].default_value = lin((0.96, 0.66, 0.50)) + (1,)
ct.links.new(k.outputs[0], mx.inputs[0]); ct.links.new(rl.outputs["Image"], mx.inputs[1])
sa = ct.nodes.new("CompositorNodeSetAlpha"); ct.links.new(mx.outputs[0], sa.inputs[0]); ct.links.new(rl.outputs["Alpha"], sa.inputs[1])
ao = ct.nodes.new("CompositorNodeAlphaOver"); ct.links.new(rl.outputs["Env"], ao.inputs[1]); ct.links.new(sa.outputs[0], ao.inputs[2])
ct.links.new(ao.outputs[0], cmp.inputs["Image"])
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGB"; sc.render.image_settings.color_depth = "8"
sc.render.use_border = True; sc.render.use_crop_to_border = True
sc.render.border_min_x, sc.render.border_max_x = 0.0, 1.0
sc.render.border_min_y = 1.0 - (FRANJA + 1) / NF; sc.render.border_max_y = 1.0 - FRANJA / NF
sc.render.filepath = os.path.join(OUT, f"{FOTO}_f{FRANJA}.png")
bpy.ops.render.render(write_still=True)
print("LISTO", FOTO, FRANJA)
