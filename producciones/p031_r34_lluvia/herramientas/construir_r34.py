"""«Lo que nadie ve» · R34 bajo la lluvia (30 s, 540×960): importa el R34 (GLB del dueño) y las cámaras hechas en Godot, arma una azotea mojada de noche (HDRI real de Poly Haven, CC0),
reflejos de neón, lluvia (nodos de geometría, determinista por cuadro), niebla baja y humo de escape, faros reales y luces de freno.
Uso: /opt/tools/blendenv/bin/python construir_r34.py AUTO.glb CAMARAS.glb CAMARAS.json ASSETS SALIDA.blend"""
import bpy, sys, json, math, os, random
import numpy as np
from mathutils import Vector
AUTO, CAMGLB, CAMJ, AS, SAL = sys.argv[-5:]
PJ = json.load(open(CAMJ)); FPS = PJ['fps']; NF = PJ['cuadros']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def AF(i): return i * 0.8                           # cuadro de salida i ↔ cuadro de animación i·0,8 (el GLB se importa a 24 cuadros por segundo)
# ───────── auto ─────────
bpy.ops.import_scene.gltf(filepath=AUTO); car = bpy.data.objects['elegy_3']; car.location.z = 0.675      # las ruedas apoyan en z = 0
bpy.context.view_layer.update()
def hijos(): return [o for o in bpy.data.objects if o.type == 'MESH' and car in list(o.parent_recursive) or (o.type == 'MESH' and o.parent == car)]
HJ = [o for o in bpy.data.objects if o.type == 'MESH']
# ───────── materiales del piso y del auto ─────────
def mat(nombre): m = bpy.data.materials.new(nombre); m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree, m.node_tree.nodes.new('ShaderNodeOutputMaterial')
def img(nt, ruta, no_color=False, esc=1.0):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ruta); t.image.colorspace_settings.name = 'Non-Color' if no_color else 'sRGB'
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (esc, esc, esc); nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs['Vector']); t.interpolation = 'Smart'; return t
def ruido(nt, esc, det=5.0):
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = esc; n.inputs['Detail'].default_value = det; nt.links.new(tc.outputs['Object'], n.inputs['Vector']); return n
def piso_mojado():
    m, nt, out = mat('S_piso'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], out.inputs[0])
    d = img(nt, f'{AS}/tex/asphalt_02/diff.jpg', False, 0.45); r = img(nt, f'{AS}/tex/asphalt_02/rough.jpg', True, 0.45); n = img(nt, f'{AS}/tex/asphalt_02/nor.jpg', True, 0.45)
    # charcos: ruido grande → rugosidad casi nula y más oscuro
    pu = ruido(nt, 0.55, 3.0); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.46; mr.inputs['From Max'].default_value = 0.56; nt.links.new(pu.outputs['Fac'], mr.inputs['Value'])
    oscu = nt.nodes.new('ShaderNodeMixRGB'); oscu.blend_type = 'MULTIPLY'; oscu.inputs[0].default_value = 1.0; oscu.inputs[2].default_value = (0.32, 0.32, 0.36, 1); nt.links.new(d.outputs['Color'], oscu.inputs[1])
    mz = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(mr.outputs[0], mz.inputs[0]); nt.links.new(d.outputs['Color'], mz.inputs[1]); nt.links.new(oscu.outputs[0], mz.inputs[2]); nt.links.new(mz.outputs[0], b.inputs['Base Color'])
    rj = nt.nodes.new('ShaderNodeMath'); rj.operation = 'MULTIPLY'; rj.inputs[1].default_value = 0.45; nt.links.new(r.outputs['Color'], rj.inputs[0])       # todo el asfalto mojado: rugosidad baja
    r2 = nt.nodes.new('ShaderNodeMix'); r2.data_type = 'FLOAT'; nt.links.new(mr.outputs[0], r2.inputs[0]); nt.links.new(rj.outputs[0], r2.inputs[2]); r2.inputs[3].default_value = 0.025; nt.links.new(r2.outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.5; nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal']); b.inputs['Specular IOR Level'].default_value = 0.8; return m
bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, 0)); suelo = bpy.context.object; suelo.name = 'Piso'; suelo.data.materials.append(piso_mojado())
# pintura: blanco perlado con barniz; vidrios oscuros y brillantes; ópticas emisivas
def princ(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.use_nodes else None
vistos = set(); luces_f = []; luces_t = []
for o in HJ:
    for m in o.data.materials:
        if not m or m.name in vistos: continue
        vistos.add(m.name); b = princ(m)
        if not b: continue
        nm = m.name.lower()
        if nm.startswith('remap') and nm != 'remap_65':            # pintura de la carrocería
            b.inputs['Metallic'].default_value = 0.35; b.inputs['Roughness'].default_value = 0.16; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.03
            lkp = next((l for l in m.node_tree.links if l.to_node == b and l.to_socket.name == 'Base Color'), None)
            if lkp:
                mxp = m.node_tree.nodes.new('ShaderNodeMixRGB'); mxp.blend_type = 'MULTIPLY'; mxp.inputs[0].default_value = 1.0; mxp.inputs[2].default_value = (0.58, 0.58, 0.60, 1.0); src_ = lkp.from_socket
                m.node_tree.links.remove(lkp); m.node_tree.links.new(src_, mxp.inputs[1]); m.node_tree.links.new(mxp.outputs[0], b.inputs['Base Color'])
            else: b.inputs['Base Color'].default_value = (0.55, 0.55, 0.57, 1)
        elif nm in ('r34_misc_61', 'r34_misc_62'):                                                                  # tapa transparente de los faros
            for l in list(m.node_tree.links):
                if l.to_node == b and l.to_socket.name in ('Base Color', 'Alpha'): m.node_tree.links.remove(l)
            b.inputs['Base Color'].default_value = (0.8, 0.85, 0.9, 1); b.inputs['Alpha'].default_value = 0.12; b.inputs['Roughness'].default_value = 0.02
            try: m.surface_render_method = 'BLENDED'
            except Exception: pass
        elif nm in ('remap_65', 'color_111111', 'color_555355'):                  # vidrios
            b.inputs['Base Color'].default_value = (0.004, 0.005, 0.007, 1); b.inputs['Roughness'].default_value = 0.03; b.inputs['Metallic'].default_value = 0.0
            for l in list(m.node_tree.links):
                if l.to_node == b and l.to_socket.name in ('Base Color', 'Alpha'): m.node_tree.links.remove(l)
            b.inputs['Alpha'].default_value = 1.0
        elif nm.startswith('vehiclelights128'):                                                                  # ópticas: la luz sale del propio modelo
            lk = next((l for l in m.node_tree.links if l.to_node == b and l.to_socket.name == 'Base Color'), None)
            if lk: m.node_tree.links.new(lk.from_socket, b.inputs['Emission Color'])
            b.inputs['Emission Strength'].default_value = 2.2
# patente: «C3DSHR» (nombre del canal) en lugar de la del modelo
for m in bpy.data.materials:
    if 'tradeplate' in m.name.lower() or 'plate' in m.name.lower():
        for nd in m.node_tree.nodes:
            if nd.type == 'TEX_IMAGE':
                nd.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'datos', 'placa_c3dshr.png')); nd.image.colorspace_settings.name = 'sRGB'
# faros y luces traseras: posición real de las ópticas
inv = car.matrix_world.inverted(); pf_i = []; pf_d = []; pt_i = []; pt_d = []
for o in HJ:
    if o.name.startswith('R34_lights') and 'GLASS' not in o.name or o.name.startswith('boot_ok') or o.name.startswith('bump_rear'):
        idx = [k for k, m in enumerate(o.data.materials) if m and m.name.lower().startswith('vehiclelights128')]
        if not idx: continue
        for p in o.data.polygons:
            if p.material_index in idx:
                q = inv @ (o.matrix_world @ Vector(p.center))
                if q.y < -1.5: (pf_i if q.x > 0 else pf_d).append(q)
                elif q.y > 1.6: (pt_i if q.x > 0 else pt_d).append(q)
def centro(pts, defecto): return (sum(pts, Vector()) / len(pts)) if len(pts) > 3 else Vector(defecto)
FI = centro(pf_i, (0.62, -2.45, 0.6)); FD = centro(pf_d, (-0.62, -2.45, 0.6)); TI = centro(pt_i, (0.6, 2.3, 0.62)); TD = centro(pt_d, (-0.6, 2.3, 0.62))
print('ÓPTICAS faros', tuple(round(a, 2) for a in FI), tuple(round(a, 2) for a in FD), 'traseras', tuple(round(a, 2) for a in TI), tuple(round(a, 2) for a in TD), len(pf_i), len(pt_i))
def foco(nombre, loc, energia, tam, color, pitch=2.0):
    l = bpy.data.lights.new(nombre, 'SPOT'); l.energy = energia; l.spot_size = math.radians(tam); l.spot_blend = 0.85; l.color = color; l.shadow_soft_size = 0.06
    o = bpy.data.objects.new(nombre, l); sc.collection.objects.link(o); o.parent = car; o.location = loc; o.rotation_euler = (math.radians(-90 + pitch), 0, 0); return o
ml_, nl_, ol_ = mat('S_bombilla'); el_ = nl_.nodes.new('ShaderNodeEmission'); el_.inputs['Color'].default_value = (1.0, 0.92, 0.75, 1); el_.inputs['Strength'].default_value = 32.0; nl_.links.new(el_.outputs[0], ol_.inputs[0])
for nombre, p in (('BomI', FI), ('BomD', FD)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.055, location=(0, 0, 0)); bo = bpy.context.object; bo.name = nombre; bo.parent = car; bo.location = p + Vector((0, -0.07, 0.01)); bo.scale = (1.15, 0.45, 0.8); bo.data.materials.append(ml_); bo.visible_shadow = False
for nombre, p in (('FaroI', FI), ('FaroD', FD)): foco(nombre, p + Vector((0, -0.12, 0)), float(os.environ.get('FAROS', '700')), 58.0, (1.0, 0.93, 0.80))
for nombre, p in (('TrasI', TI), ('TrasD', TD)):
    l = bpy.data.lights.new(nombre, 'POINT'); l.energy = 18.0; l.color = (1.0, 0.04, 0.02); l.shadow_soft_size = 0.1; o = bpy.data.objects.new(nombre, l); sc.collection.objects.link(o); o.parent = car; o.location = p + Vector((0, 0.15, 0))
# ───────── cielo y neón ─────────
w = bpy.data.worlds.new('Noche'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); env = nt.nodes.new('ShaderNodeTexEnvironment')
hdr = bpy.data.images.load(f'{AS}/hdri/modern_buildings_night_2k.hdr'); env.image = hdr; nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
bg.inputs[1].default_value = float(os.environ.get('CIELO', '0.3')); mp.inputs['Rotation'].default_value = (0, 0, math.radians(float(os.environ.get('GIRO', '180')))); sc.world = w
def area(nombre, loc, tam, energia, color):
    l = bpy.data.lights.new(nombre, 'AREA'); l.shape = 'RECTANGLE'; l.size = tam[0]; l.size_y = tam[1]; l.energy = energia; l.color = color; o = bpy.data.objects.new(nombre, l); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector((0, 0, 0.7)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
area('NeonCian', (7.0, -1.5, 2.6), (5.0, 0.5), float(os.environ.get('NEON', '260')), (0.15, 0.75, 1.0))
area('NeonMagenta', (-6.5, 4.5, 2.4), (6.0, 0.5), float(os.environ.get('NEONM', '260')), (1.0, 0.12, 0.62))
area('Contra', (0.5, 7.5, 3.2), (3.0, 0.4), 220.0, (0.9, 0.95, 1.0))
# ───────── cámaras (Godot) ─────────
antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=CAMGLB)
for t in PJ['plan']:
    o = bpy.data.objects.get(t[2]) or next((x for x in bpy.data.objects if x.name.startswith(t[2]) and x.type == 'CAMERA'), None)
    if o and o.type == 'CAMERA': o.data.sensor_fit = 'VERTICAL'; o.data.angle_y = math.radians(t[3]); o.data.clip_start = 0.03; o.data.clip_end = 3000
    elif o: o.name = t[2] + '_nodo'
camaras = [o for o in bpy.data.objects if o.type == 'CAMERA']; print('CÁMARAS', [o.name for o in camaras])
# ───────── lluvia: nodos de geometría (posición = f(cuadro), sin simulación → se puede renderizar cualquier cuadro) ─────────
bpy.ops.mesh.primitive_cylinder_add(vertices=5, radius=0.0007, depth=0.30); gota = bpy.context.object; gota.name = 'Gota'; gota.hide_render = True; gota.hide_viewport = True
mg, ng, og = mat('S_gota'); eg = ng.nodes.new('ShaderNodeEmission'); eg.inputs['Color'].default_value = (0.75, 0.85, 1.0, 1); eg.inputs['Strength'].default_value = 12.0; ng.links.new(eg.outputs[0], og.inputs[0]); gota.data.materials.append(mg)
N = int(os.environ.get('GOTAS', '14000')); rng = np.random.default_rng(3); L = 15.0; H = 10.0
pts = np.stack([rng.uniform(-L / 2, L / 2, N), rng.uniform(-L / 2, L / 2, N) - 0.6, rng.uniform(0, H, N)], 1)
me = bpy.data.meshes.new('PuntosLluvia'); me.from_pydata([tuple(p) for p in pts], [], []); me.update(); llov = bpy.data.objects.new('Lluvia', me); sc.collection.objects.link(llov)
gt = bpy.data.node_groups.new('LluviaGN', 'GeometryNodeTree'); gt.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); gt.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
gi = gt.nodes.new('NodeGroupInput'); go = gt.nodes.new('NodeGroupOutput'); pos = gt.nodes.new('GeometryNodeInputPosition'); sep = gt.nodes.new('ShaderNodeSeparateXYZ'); gt.links.new(pos.outputs[0], sep.inputs[0])
tm = gt.nodes.new('GeometryNodeInputSceneTime'); seg = gt.nodes.new('ShaderNodeMath'); seg.operation = 'DIVIDE'; seg.inputs[1].default_value = 24.0; gt.links.new(tm.outputs['Frame'], seg.inputs[0])       # segundos de animación
cai = gt.nodes.new('ShaderNodeMath'); cai.operation = 'MULTIPLY'; cai.inputs[1].default_value = 11.0; gt.links.new(seg.outputs[0], cai.inputs[0])                            # 11 m/s
zz = gt.nodes.new('ShaderNodeMath'); zz.operation = 'SUBTRACT'; gt.links.new(sep.outputs['Z'], zz.inputs[0]); gt.links.new(cai.outputs[0], zz.inputs[1])
wr = gt.nodes.new('ShaderNodeMath'); wr.operation = 'WRAP'; wr.inputs[1].default_value = H; wr.inputs[2].default_value = 0.0; gt.links.new(zz.outputs[0], wr.inputs[0])
viento = gt.nodes.new('ShaderNodeMath'); viento.operation = 'MULTIPLY'; viento.inputs[1].default_value = 1.2; gt.links.new(seg.outputs[0], viento.inputs[0])
xx = gt.nodes.new('ShaderNodeMath'); xx.operation = 'ADD'; gt.links.new(sep.outputs['X'], xx.inputs[0]); gt.links.new(viento.outputs[0], xx.inputs[1])
xw = gt.nodes.new('ShaderNodeMath'); xw.operation = 'WRAP'; xw.inputs[1].default_value = L / 2; xw.inputs[2].default_value = -L / 2; gt.links.new(xx.outputs[0], xw.inputs[0])
cb = gt.nodes.new('ShaderNodeCombineXYZ'); gt.links.new(xw.outputs[0], cb.inputs['X']); gt.links.new(sep.outputs['Y'], cb.inputs['Y']); gt.links.new(wr.outputs[0], cb.inputs['Z'])
sp = gt.nodes.new('GeometryNodeSetPosition'); gt.links.new(gi.outputs[0], sp.inputs['Geometry']); gt.links.new(cb.outputs[0], sp.inputs['Position'])
sel_prev = None
for cam_o in camaras:
    oc = gt.nodes.new('GeometryNodeObjectInfo'); oc.inputs['Object'].default_value = cam_o; oc.transform_space = 'ORIGINAL'
    rs = gt.nodes.new('ShaderNodeVectorMath'); rs.operation = 'DISTANCE'; gt.links.new(cb.outputs[0], rs.inputs[0]); gt.links.new(oc.outputs['Location'], rs.inputs[1])
    lt = gt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; lt.inputs[1].default_value = 2.4; gt.links.new(rs.outputs['Value'], lt.inputs[0])
    if sel_prev is None: sel_prev = lt.outputs[0]
    else:
        orr = gt.nodes.new('FunctionNodeBooleanMath'); orr.operation = 'OR'; gt.links.new(sel_prev, orr.inputs[0]); gt.links.new(lt.outputs[0], orr.inputs[1]); sel_prev = orr.outputs[0]
dg = gt.nodes.new('GeometryNodeDeleteGeometry'); dg.domain = 'POINT'; gt.links.new(sp.outputs[0], dg.inputs['Geometry']); gt.links.new(sel_prev, dg.inputs['Selection'])
oi = gt.nodes.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = gota; oi.transform_space = 'RELATIVE'
iop = gt.nodes.new('GeometryNodeInstanceOnPoints'); gt.links.new(dg.outputs[0], iop.inputs['Points']); gt.links.new(oi.outputs['Geometry'], iop.inputs['Instance'])
rot = gt.nodes.new('FunctionNodeEulerToRotation') if 'FunctionNodeEulerToRotation' in dir(bpy.types) else None
if rot: rot.inputs[0].default_value = (math.radians(0), math.radians(6), 0); gt.links.new(rot.outputs[0], iop.inputs['Rotation'])
gt.links.new(iop.outputs[0], go.inputs[0]); md = llov.modifiers.new('Lluvia', 'NODES'); md.node_group = gt
# ───────── niebla baja y bruma (volúmenes acotados) ─────────
def volumen(nombre, loc, esc, densidad, aniso, ruido_esc=None, vel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc); o = bpy.context.object; o.name = nombre; o.scale = esc; o.visible_shadow = False
    m, nt_, out_ = mat('S_' + nombre); vs = nt_.nodes.new('ShaderNodeVolumePrincipled'); vs.inputs['Density'].default_value = densidad; vs.inputs['Anisotropy'].default_value = aniso; vs.inputs['Color'].default_value = (0.85, 0.9, 1.0, 1)
    if ruido_esc:
        tc_ = nt_.nodes.new('ShaderNodeTexCoord'); mp_ = nt_.nodes.new('ShaderNodeMapping'); nz = nt_.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '3D'; nz.inputs['Scale'].default_value = ruido_esc; nz.inputs['Detail'].default_value = 4.0
        nt_.links.new(tc_.outputs['Object'], mp_.inputs[0]); nt_.links.new(mp_.outputs[0], nz.inputs['Vector']); mr_ = nt_.nodes.new('ShaderNodeMapRange'); mr_.inputs['From Min'].default_value = 0.42; mr_.inputs['From Max'].default_value = 0.68; nt_.links.new(nz.outputs['Fac'], mr_.inputs['Value'])
        mu = nt_.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = densidad; nt_.links.new(mr_.outputs[0], mu.inputs[0]); nt_.links.new(mu.outputs[0], vs.inputs['Density'])
        if vel: mp_.inputs['Location'].default_value = (0, 0, 0); mp_.inputs['Location'].keyframe_insert('default_value', frame=0); mp_.inputs['Location'].default_value = (vel * 30, vel * 12, 0); mp_.inputs['Location'].keyframe_insert('default_value', frame=NF)
    nt_.links.new(vs.outputs[0], out_.inputs['Volume']); o.data.materials.append(m); return o
volumen('Bruma', (0, 0, 6), (60, 60, 12), float(os.environ.get('BRUMA', '0.0010')), 0.35)
volumen('Niebla', (0, 0, 0.5), (36, 36, 1.4), float(os.environ.get('NIEBLA', '0.10')), 0.3, 0.35, 0.02)
# humo de escape: dos esferas que crecen y se alejan en los momentos de acelerón (5,2 s · 12 s · 21 s)
ESC_L = [Vector((0.43, 2.55, -0.34 + 0.675)), Vector((-0.43, 2.55, -0.34 + 0.675))]
for k, base in enumerate(ESC_L):
    mh, nh, oh = mat(f'S_humo{k}'); vsh = nh.nodes.new('ShaderNodeVolumePrincipled'); vsh.inputs['Anisotropy'].default_value = 0.4; vsh.inputs['Color'].default_value = (0.8, 0.82, 0.88, 1)
    tch = nh.nodes.new('ShaderNodeTexCoord'); nzh = nh.nodes.new('ShaderNodeTexNoise'); nzh.inputs['Scale'].default_value = 5.0; nzh.inputs['Detail'].default_value = 5.0; nh.links.new(tch.outputs['Object'], nzh.inputs['Vector'])
    mrh = nh.nodes.new('ShaderNodeMapRange'); mrh.inputs['From Min'].default_value = 0.35; mrh.inputs['From Max'].default_value = 0.7; nh.links.new(nzh.outputs['Fac'], mrh.inputs['Value'])
    dh = nh.nodes.new('ShaderNodeValue'); dh.outputs[0].default_value = 0.0; mu = nh.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nh.links.new(mrh.outputs[0], mu.inputs[0]); nh.links.new(dh.outputs[0], mu.inputs[1]); nh.links.new(mu.outputs[0], vsh.inputs['Density']); nh.links.new(vsh.outputs[0], oh.inputs['Volume'])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=base); hu = bpy.context.object; hu.name = f'Humo{k}'; hu.visible_shadow = False; hu.data.materials.append(mh)
    for t0, dur, fuerza in ((5.0, 3.0, 1.0), (11.6, 3.4, 1.0), (20.8, 5.0, 2.2)):
        f0 = AF(round(t0 * FPS)); f1 = AF(round((t0 + dur) * FPS))
        for f, e, d_, dy, dz in ((f0 - 1, 0.01, 0.0, 0.0, 0.0), (f0 + 6, 0.25, 6.0 * fuerza, 0.4, 0.05), (f1, 0.9 + 0.3 * fuerza, 0.4 * fuerza, 1.8 * fuerza, 0.55)):
            hu.scale = (e, e, e); hu.location = base + Vector((0, dy, dz)); dh.outputs[0].default_value = d_
            hu.keyframe_insert('scale', frame=f); hu.keyframe_insert('location', frame=f); dh.outputs[0].keyframe_insert('default_value', frame=f) if False else nh.nodes['Value'].outputs[0].keyframe_insert('default_value', frame=f)
# ───────── render ─────────
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 540, 960, 100, 30
cy = sc.cycles; cy.device = 'CPU'; cy.samples = 40; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.03; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 7; cy.volume_bounces = 1; cy.seed = 5
if hasattr(cy, 'use_light_tree'): cy.use_light_tree = True
r.use_motion_blur = True; r.motion_blur_shutter = 0.45; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXPOSICION', '-1.0'))
sc.frame_start, sc.frame_end = 1, int(NF * 0.8) + 2; sc.camera = camaras[0]
for im_ in bpy.data.images:
    if im_.source == 'FILE' and not im_.packed_file:
        try: im_.reload(); im_.pack()
        except Exception as e_: print('SIN EMPAQUETAR', im_.name, e_)
bpy.ops.wm.save_as_mainfile(filepath=SAL, compress=True); print('GUARDADO', SAL)
