"""Etapa Blender de la escena nocturna: importa noche.glb (circuito + 2 autos animados + 6 cámaras, hecho en Godot), reemplaza los materiales por los de noche
(asfalto con grano, líneas, pianos, pasto, guardarriel, árboles, luces lejanas), pinta los autos, les pone ruedas doradas (el líder), faros (focos),
luces de freno animadas desde el JSON de la simulación y deja el render listo (Cycles CPU, 540x960, desenfoque de movimiento).
Uso: /opt/tools/blendenv/bin/python construir_noche.py NOCHE.glb NOCHE.json SALIDA.blend"""
import bpy, sys, json, math
from mathutils import Vector, Matrix
GLB, JS, SAL = sys.argv[-3:]
D = json.load(open(JS)); FPS = D['fps']; NF = D['cuadros']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
sc.render.fps = 30
def AF(i): return i * 0.8                                  # cuadro de salida i (0-based) → cuadro de acción (la animación importada va a 24/s)
# ───────── materiales ─────────
def nuevo_mat(nombre):
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputMaterial'); return m, nt, out
def principled(nt, out, base=(0.5, 0.5, 0.5, 1), rough=0.5, metal=0.0, **kw):
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = base; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    for k, v in kw.items(): b.inputs[k.replace('_', ' ')].default_value = v
    nt.links.new(b.outputs[0], out.inputs[0]); return b
def coord_ruido(nt, esc, det=2.0):
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = esc; n.inputs['Detail'].default_value = det
    nt.links.new(tc.outputs['Object'], n.inputs['Vector']); return n
def mat_asfalto():
    m, nt, out = nuevo_mat('N_asfalto'); b = principled(nt, out, (0.11, 0.11, 0.12, 1), 0.55, 0.0, Specular_IOR_Level=0.6)
    g = coord_ruido(nt, 90.0, 6.0); g2 = coord_ruido(nt, 2.2, 4.0)
    rr = nt.nodes.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = 0.35; rr.inputs['From Max'].default_value = 0.7; rr.inputs['To Min'].default_value = 0.30; rr.inputs['To Max'].default_value = 0.78
    nt.links.new(g2.outputs['Fac'], rr.inputs['Value']); nt.links.new(rr.outputs[0], b.inputs['Roughness'])
    bu = nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value = 0.35; bu.inputs['Distance'].default_value = 0.01; nt.links.new(g.outputs['Fac'], bu.inputs['Height']); nt.links.new(bu.outputs[0], b.inputs['Normal'])
    cr = nt.nodes.new('ShaderNodeMixRGB'); cr.inputs[1].default_value = (0.08, 0.08, 0.09, 1); cr.inputs[2].default_value = (0.17, 0.17, 0.18, 1); nt.links.new(g2.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    return m
def mat_simple(nombre, base, rough=0.6, metal=0.0, emis=0.0, **kw):
    m, nt, out = nuevo_mat(nombre)
    if emis > 0:
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = base; e.inputs['Strength'].default_value = emis; nt.links.new(e.outputs[0], out.inputs[0])
    else: principled(nt, out, base, rough, metal, **kw)
    return m
def mat_pasto():
    m, nt, out = nuevo_mat('N_pasto'); b = principled(nt, out, (0.02, 0.05, 0.015, 1), 0.95); g = coord_ruido(nt, 6.0, 8.0)
    cr = nt.nodes.new('ShaderNodeMixRGB'); cr.inputs[1].default_value = (0.008, 0.02, 0.006, 1); cr.inputs[2].default_value = (0.04, 0.08, 0.02, 1); nt.links.new(g.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color']); return m
MAT = {'asfalto': mat_asfalto(), 'linea_blanca': mat_simple('N_linea', (0.8, 0.8, 0.8, 1), 0.45), 'piano_rojo': mat_simple('N_pianoR', (0.55, 0.03, 0.03, 1), 0.5),
       'piano_blanco': mat_simple('N_pianoB', (0.7, 0.7, 0.7, 1), 0.5), 'pasto': mat_pasto(), 'guardarriel': mat_simple('N_guard', (0.5, 0.52, 0.55, 1), 0.35, 0.9),
       'poste': mat_simple('N_poste', (0.1, 0.1, 0.11, 1), 0.7, 0.4), 'luz_poste': mat_simple('N_luzposte', (1.0, 0.8, 0.5, 1), emis=40.0), 'arbol': mat_simple('N_arbol', (0.006, 0.014, 0.008, 1), 1.0),
       'luz_lejana': mat_simple('N_luzlej', (1.0, 0.75, 0.45, 1), emis=25.0), 'cartel': mat_simple('N_cartel', (0.85, 0.85, 0.85, 1), 0.35)}
for o in bpy.data.objects:
    if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name in MAT:
        nm = o.data.materials[0].name; o.data.materials[0] = MAT[nm]
# ───────── autos ─────────
def hijos(raiz): return [o for o in bpy.data.objects if o.type == 'MESH' and raiz in [p.name for p in anc(o)]]
def anc(o):
    r = []
    while o.parent: o = o.parent; r.append(o)
    return r
LID = bpy.data.objects['Lider']; SEG = bpy.data.objects['Seguidor']
def tintar(mat, color, metal=0.7, rough=0.22, coat=1.0):
    if not mat or not mat.use_nodes: return
    nt = mat.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b: return
    tex = None
    for l in nt.links:
        if l.to_node == b and l.to_socket.name == 'Base Color' and l.from_node.type == 'TEX_IMAGE': tex = l.from_node
    if tex:
        mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0; mx.inputs[2].default_value = color
        nt.links.new(tex.outputs['Color'], mx.inputs[1]); nt.links.new(mx.outputs[0], b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = color
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.03
PINT_L = ('Global_Coloured', 'vehiclegeneric256', 'vehiclegrunge256'); PINT_S = ('Global_Coloured', 'White1_diff', 'Global_Coloured_19')
for o in hijos('Lider'):
    for m in o.data.materials:
        if m and m.name in PINT_L: tintar(m, (0.95, 0.20, 0.015, 1), 0.85, 0.18)
for o in hijos('Seguidor'):
    for m in o.data.materials:
        if m and m.name in PINT_S: tintar(m, (0.03, 0.035, 0.045, 1), 0.8, 0.25)
# ruedas doradas en el líder (llanta por distancia al eje; la goma queda negra)
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith('Malla_') and 'Lider' in [p.name for p in anc(o)]:
        mn = min((v.co for v in o.data.vertices), key=lambda c: c.x); radio = max(math.hypot(v.co.y, v.co.z) for v in o.data.vertices)
        m, nt, out = nuevo_mat('N_rueda_' + o.name); b = principled(nt, out, (0.9, 0.62, 0.12, 1), 0.22, 1.0)
        tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sp.inputs[0])
        ya = nt.nodes.new('ShaderNodeMath'); ya.operation = 'MULTIPLY'; nt.links.new(sp.outputs['Y'], ya.inputs[0]); nt.links.new(sp.outputs['Y'], ya.inputs[1])
        za = nt.nodes.new('ShaderNodeMath'); za.operation = 'MULTIPLY'; nt.links.new(sp.outputs['Z'], za.inputs[0]); nt.links.new(sp.outputs['Z'], za.inputs[1])
        su = nt.nodes.new('ShaderNodeMath'); su.operation = 'ADD'; nt.links.new(ya.outputs[0], su.inputs[0]); nt.links.new(za.outputs[0], su.inputs[1])
        rs = nt.nodes.new('ShaderNodeMath'); rs.operation = 'SQRT'; nt.links.new(su.outputs[0], rs.inputs[0])
        ls = nt.nodes.new('ShaderNodeMath'); ls.operation = 'LESS_THAN'; ls.inputs[1].default_value = radio * 0.70; nt.links.new(rs.outputs[0], ls.inputs[0])
        mz = nt.nodes.new('ShaderNodeMixShader'); goma = principled(nt, out, (0.012, 0.012, 0.012, 1), 0.85, 0.0); nt.links.new(ls.outputs[0], mz.inputs[0]); nt.links.new(goma.outputs[0], mz.inputs[1]); nt.links.new(b.outputs[0], mz.inputs[2]); nt.links.new(mz.outputs[0], out.inputs[0])
        o.data.materials.clear(); o.data.materials.append(m)
# vidrio del seguidor invisible para la cámara (la cámara va adentro)
for o in hijos('Seguidor'):
    if o.name in ('wind',): o.visible_camera = False
# ───────── faros y luces de freno ─────────
CAR = {'Lider': json.load(open('/home/user/noche_work/autos/bullet_listo.json')), 'Seguidor': json.load(open('/home/user/noche_work/autos/sabre_listo.json'))}
def luz_spot(nombre, padre, loc, energia, tam=60.0, mezcla=0.6, color=(0.85, 0.9, 1.0), pitch=3.0):
    l = bpy.data.lights.new(nombre, 'SPOT'); l.energy = energia; l.spot_size = math.radians(tam); l.spot_blend = mezcla; l.color = color; l.shadow_soft_size = 0.08
    o = bpy.data.objects.new(nombre, l); sc.collection.objects.link(o); o.parent = padre; o.location = loc; o.rotation_euler = (math.radians(-90 + pitch), 0, 0); return o
FARO = {'Lider': 2.55, 'Seguidor': 2.15}
for nom, car in (('Lider', LID), ('Seguidor', SEG)):
    meta = CAR[nom]; fy = -(abs(meta['frente_y']) - 0.20); w = meta['ancho'] * 0.27; zl = 0.58
    luz_spot('Faro_' + nom + '_I', car, (w, fy, zl), 1300.0, 84.0, 0.95); luz_spot('Faro_' + nom + '_D', car, (-w, fy, zl), 1300.0, 84.0, 0.95)
    luz_spot('Largas_' + nom + '_I', car, (w * 0.8, fy, zl), 26000.0, 28.0, 0.85, pitch=0.6); luz_spot('Largas_' + nom + '_D', car, (-w * 0.8, fy, zl), 26000.0, 28.0, 0.85, pitch=0.6)
    # relleno suave hacia adelante (truco de cámara): sin esto el asfalto lejano queda negro y el cercano quemado
    luz_spot('Relleno_' + nom, car, (0.0, fy + 0.3, 1.9), 1800.0 if nom == 'Seguidor' else 900.0, 110.0, 1.0, color=(0.75, 0.82, 1.0), pitch=3.0)
    # faros visibles (emisivos)
    for sg in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(0, 0, 0)); h = bpy.context.object; h.name = 'FaroLuz_%s_%d' % (nom, sg); h.parent = car; h.location = (sg * w, fy + 0.02, zl); h.scale = (1.5, 0.5, 0.8)
        h.data.materials.append(mat_simple('N_faro', (1, 1, 1, 1), emis=18.0))
        if nom == 'Seguidor': h.visible_camera = False
# luces de freno: dos barras emisivas + dos luces rojas, animadas por el JSON (cola tenue siempre encendida)
traseras = {}
for nom, car in (('Lider', LID), ('Seguidor', SEG)):
    meta = CAR[nom]; ty = abs(meta['atras_y']) - 0.06; ww = meta['ancho'] * 0.30; zz = 0.66 if nom == 'Lider' else 0.78
    m, nt, out = nuevo_mat('N_freno_' + nom); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.02, 0.01, 1); em.inputs['Strength'].default_value = 3.0; nt.links.new(em.outputs[0], out.inputs[0])
    luces = []
    for sg in (1, -1):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0)); b = bpy.context.object; b.name = 'Freno_%s_%d' % (nom, sg); b.parent = car; b.location = (sg * ww, ty, zz); b.scale = (0.30, 0.025, 0.045); b.data.materials.append(m)
        l = bpy.data.lights.new('LFreno_%s_%d' % (nom, sg), 'POINT'); l.color = (1.0, 0.04, 0.02); l.shadow_soft_size = 0.12; l.energy = 0.0
        lo = bpy.data.objects.new(l.name, l); sc.collection.objects.link(lo); lo.parent = car; lo.location = (sg * ww, ty + 0.15, zz); luces.append(l)
    traseras[nom] = (em, luces)
for nom, key in (('Lider', 'lider'), ('Seguidor', 'seguidor')):
    em, luces = traseras[nom]; fr = D[key]['freno']
    for i in range(NF):
        f = AF(i); x = fr[i]; em.inputs['Strength'].default_value = 4.0 + 160.0 * x; em.inputs['Strength'].keyframe_insert('default_value', frame=f)
        for l in luces: l.energy = 6.0 + 110.0 * x; l.keyframe_insert('energy', frame=f)
# ───────── mundo, cámaras, render ─────────
w = bpy.data.worlds.new('Noche'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.006, 0.010, 0.028, 1); bg.inputs[1].default_value = 1.0; sc.world = w
vs = w.node_tree.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = 0.00022; vs.inputs['Anisotropy'].default_value = 0.55; w.node_tree.links.new(vs.outputs[0], w.node_tree.nodes['World Output'].inputs['Volume'])
luna = bpy.data.lights.new('Luna', 'SUN'); luna.energy = 0.07; luna.color = (0.55, 0.65, 1.0); luna.angle = math.radians(2); lo = bpy.data.objects.new('Luna', luna); sc.collection.objects.link(lo); lo.rotation_euler = (math.radians(55), 0, math.radians(35))
FOV = {'cabina': 70.0, 'capot': 84.0, 'bajo': 100.0, 'trasera': 70.0, 'lateral': 66.0, 'pista': 34.0}
for k, v in FOV.items():
    o = bpy.data.objects.get('Cam_' + k)
    if o: o.data.sensor_fit = 'VERTICAL'; o.data.angle_y = math.radians(v); o.data.clip_start = 0.08; o.data.clip_end = 1500
sc.camera = bpy.data.objects['Cam_cabina']
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage = 540, 960, 100; r.fps = 30
cy = sc.cycles; cy.device = 'CPU'; cy.samples = 24; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.04; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 5; cy.seed = 29
if hasattr(cy, 'use_light_tree'): cy.use_light_tree = True
r.use_motion_blur = True; r.motion_blur_shutter = 0.5
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0.9
sc.frame_start, sc.frame_end = 1, int(NF * 0.8) + 1
bpy.ops.wm.save_as_mainfile(filepath=SAL, compress=True); print('GUARDADO', SAL)
