"""«Hasta que amanezca» · R34 (60 s, 540×960): R34 del dueño sobre un lote vacío de asfalto mojado (espejo), cielo real de Poly Haven (CC0) que pasa de la luna al amanecer,
niebla baja, faros y luces reales, humo de escape, 9 tomas de cámara de Godot. Verifica que las 4 ruedas toquen el piso.
Uso: /opt/tools/blendenv/bin/python construir_amanecer.py AUTO.glb CAMARAS.glb CAMARAS.json ASSETS SALIDA.blend"""
import bpy, sys, json, math, os
import numpy as np
from mathutils import Vector
AUTO, CAMGLB, CAMJ, AS, SAL = sys.argv[-5:]
PJ = json.load(open(CAMJ)); FPS = PJ['fps']; NF = PJ['cuadros']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def AF(i): return i * 0.8                      # cuadro de salida i ↔ cuadro de animación i·0,8
def SEG(s): return AF(s * FPS)                 # segundos de video → cuadro de animación
# ───────── auto, apoyado en el piso (z = 0) y verificado ─────────
bpy.ops.import_scene.gltf(filepath=AUTO); car = bpy.data.objects['elegy_3']; HJ = [o for o in bpy.data.objects if o.type == 'MESH']
def minz(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]; return min(p.z for p in pts)
car.location.z = 0.0; bpy.context.view_layer.update()
ruedas = [o for o in HJ if o.name.startswith('Wheel')]; bajos = [minz(o) for o in ruedas]; desc = -min(bajos)
car.location.z = desc; bpy.context.view_layer.update()
bajos2 = [minz(o) for o in ruedas]; print('CONTACTO ruedas (z mínimo de cada una, m):', [round(b, 4) for b in bajos2], '| descenso aplicado', round(desc, 4))
assert max(abs(b) for b in bajos2) < 0.004, 'las ruedas no apoyan en el piso'
# la parte más baja de toda la carrocería no debe quedar bajo el piso
print('Punto más bajo de todo el auto:', round(min(minz(o) for o in HJ), 4))
# ───────── materiales ─────────
def mat(nombre): m = bpy.data.materials.new(nombre); m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree, m.node_tree.nodes.new('ShaderNodeOutputMaterial')
def img(nt, ruta, no_color=False, esc=1.0):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ruta); t.image.colorspace_settings.name = 'Non-Color' if no_color else 'sRGB'
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (esc, esc, esc); nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs['Vector']); t.interpolation = 'Smart'; return t
def ruido(nt, esc, det=5.0):
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = esc; n.inputs['Detail'].default_value = det; nt.links.new(tc.outputs['Object'], n.inputs['Vector']); return n
def piso():
    m, nt, out = mat('S_piso'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], out.inputs[0])
    d = img(nt, f'{AS}/tex/asphalt_02/diff.jpg', False, 0.30); r = img(nt, f'{AS}/tex/asphalt_02/rough.jpg', True, 0.30); n = img(nt, f'{AS}/tex/asphalt_02/nor.jpg', True, 0.30)
    pu = ruido(nt, 0.22, 3.0); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.30; mr.inputs['From Max'].default_value = 0.46; nt.links.new(pu.outputs['Fac'], mr.inputs['Value'])      # charcos grandes (≈ 70 % del piso mojado)
    oscu = nt.nodes.new('ShaderNodeMixRGB'); oscu.blend_type = 'MULTIPLY'; oscu.inputs[0].default_value = 1.0; oscu.inputs[2].default_value = (0.30, 0.30, 0.34, 1); nt.links.new(d.outputs['Color'], oscu.inputs[1])
    mz = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(mr.outputs[0], mz.inputs[0]); nt.links.new(d.outputs['Color'], mz.inputs[1]); nt.links.new(oscu.outputs[0], mz.inputs[2]); nt.links.new(mz.outputs[0], b.inputs['Base Color'])
    rj = nt.nodes.new('ShaderNodeMath'); rj.operation = 'MULTIPLY'; rj.inputs[1].default_value = 0.55; nt.links.new(r.outputs['Color'], rj.inputs[0])
    r2 = nt.nodes.new('ShaderNodeMix'); r2.data_type = 'FLOAT'; nt.links.new(mr.outputs[0], r2.inputs[0]); nt.links.new(rj.outputs[0], r2.inputs[2]); r2.inputs[3].default_value = 0.018; nt.links.new(r2.outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = 0.35; nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal']); b.inputs['Specular IOR Level'].default_value = 0.9; return m
bpy.ops.mesh.primitive_plane_add(size=1600, location=(0, 0, 0)); suelo = bpy.context.object; suelo.name = 'Piso'; suelo.data.materials.append(piso())
def princ(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.use_nodes else None
AZUL = (0.020, 0.075, 0.52, 1.0)
vistos = set()
for o in HJ:
    for m in o.data.materials:
        if not m or m.name in vistos: continue
        vistos.add(m.name); b = princ(m)
        if not b: continue
        nm = m.name.lower()
        if (nm.startswith('remap') and nm != 'remap_65') or nm in ('color_ffffff', 'sky_main', 'hks'):            # pintura: azul metalizado profundo con barniz (carrocería, paragolpes, faldones)
            b.inputs['Metallic'].default_value = 0.65; b.inputs['Roughness'].default_value = 0.20; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.02
            lkp = next((l for l in m.node_tree.links if l.to_node == b and l.to_socket.name == 'Base Color'), None)
            if lkp:
                bw = m.node_tree.nodes.new('ShaderNodeRGBToBW'); mxp = m.node_tree.nodes.new('ShaderNodeMixRGB'); mxp.blend_type = 'MULTIPLY'; mxp.inputs[0].default_value = 1.0; mxp.inputs[2].default_value = (AZUL[0] * 1.7, AZUL[1] * 1.7, AZUL[2] * 1.7, 1.0); src_ = lkp.from_socket
                m.node_tree.links.remove(lkp); m.node_tree.links.new(src_, bw.inputs[0]); m.node_tree.links.new(bw.outputs[0], mxp.inputs[1]); m.node_tree.links.new(mxp.outputs[0], b.inputs['Base Color'])
            else: b.inputs['Base Color'].default_value = AZUL
        elif nm in ('r34_misc_61', 'r34_misc_62'):                  # tapa transparente de los faros
            for l in list(m.node_tree.links):
                if l.to_node == b and l.to_socket.name in ('Base Color', 'Alpha'): m.node_tree.links.remove(l)
            b.inputs['Base Color'].default_value = (0.8, 0.85, 0.9, 1); b.inputs['Alpha'].default_value = 0.12; b.inputs['Roughness'].default_value = 0.02
        elif nm in ('remap_65', 'color_111111', 'color_555355'):    # vidrios oscuros y brillantes
            b.inputs['Base Color'].default_value = (0.004, 0.005, 0.007, 1); b.inputs['Roughness'].default_value = 0.03; b.inputs['Metallic'].default_value = 0.0
            for l in list(m.node_tree.links):
                if l.to_node == b and l.to_socket.name in ('Base Color', 'Alpha'): m.node_tree.links.remove(l)
            b.inputs['Alpha'].default_value = 1.0
        elif nm.startswith('vehiclelights128'):                      # ópticas: la luz sale del propio modelo
            lk = next((l for l in m.node_tree.links if l.to_node == b and l.to_socket.name == 'Base Color'), None)
            if lk: m.node_tree.links.new(lk.from_socket, b.inputs['Emission Color'])
            b.inputs['Emission Strength'].default_value = 1.6
        elif 'tradeplate' in nm or 'plate' in nm:                    # patente C3DSHR
            for nd in m.node_tree.nodes:
                if nd.type == 'TEX_IMAGE': nd.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'datos', 'placa_c3dshr.png')); nd.image.colorspace_settings.name = 'sRGB'
# ───────── faros, luces traseras ─────────
inv = car.matrix_world.inverted(); pf_i = []; pf_d = []; pt_i = []; pt_d = []
for o in HJ:
    if o.name.startswith('R34_lights') and 'GLASS' not in o.name or o.name.startswith('boot_ok') or o.name.startswith('bump_rear'):
        idx = [k for k, m in enumerate(o.data.materials) if m and m.name.lower().startswith('vehiclelights128')]
        for p in o.data.polygons:
            if p.material_index in idx:
                q = inv @ (o.matrix_world @ Vector(p.center))
                if q.y < -1.5: (pf_i if q.x > 0 else pf_d).append(q)
                elif q.y > 1.6: (pt_i if q.x > 0 else pt_d).append(q)
def centro(pts, defecto): return (sum(pts, Vector()) / len(pts)) if len(pts) > 3 else Vector(defecto)
FI = centro(pf_i, (0.60, -2.37, 0.04)); FD = centro(pf_d, (-0.60, -2.37, 0.04)); TI = centro(pt_i, (0.5, 2.3, 0.16)); TD = centro(pt_d, (-0.5, 2.3, 0.16))
mb, nb, ob = mat('S_bombilla'); eb = nb.nodes.new('ShaderNodeEmission'); eb.inputs['Color'].default_value = (1.0, 0.93, 0.78, 1); eb.inputs['Strength'].default_value = 26.0; nb.links.new(eb.outputs[0], ob.inputs[0])
APAGADO = (SEG(46.5), SEG(52.5))                   # los faros bajan de intensidad cuando amanece
def keyluz(valor_encendido, objeto_datos, atributo, nombre_dato=None):
    pass
def foco(nombre, loc, energia, tam, color):
    l = bpy.data.lights.new(nombre, 'SPOT'); l.energy = energia; l.spot_size = math.radians(tam); l.spot_blend = 0.85; l.color = color; l.shadow_soft_size = 0.06
    o = bpy.data.objects.new(nombre, l); sc.collection.objects.link(o); o.parent = car; o.location = loc; o.rotation_euler = (math.radians(-88), 0, 0); return l
luces_f = []
for nombre, p in (('FaroI', FI), ('FaroD', FD)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.052, location=(0, 0, 0)); bo = bpy.context.object; bo.name = 'Bom' + nombre; bo.parent = car; bo.location = p + Vector((0, -0.07, 0.01)); bo.scale = (1.15, 0.45, 0.8); bo.data.materials.append(mb); bo.visible_shadow = False
    luces_f.append(foco(nombre, p + Vector((0, -0.12, 0)), 450.0, 56.0, (1.0, 0.94, 0.82)))
luces_t = []
for nombre, p in (('TrasI', TI), ('TrasD', TD)):
    l = bpy.data.lights.new(nombre, 'POINT'); l.energy = 14.0; l.color = (1.0, 0.04, 0.02); l.shadow_soft_size = 0.1; o = bpy.data.objects.new(nombre, l); sc.collection.objects.link(o); o.parent = car; o.location = p + Vector((0, 0.15, 0)); luces_t.append(l)
for i in range(0, NF, 6):                           # intensidad de faros: encendidos de noche, apagándose con el amanecer
    t = i / FPS; u = min(max((t - 46.5) / 6.0, 0.0), 1.0); k = 1.0 - (u * u * (3 - 2 * u)) * 0.92; f = AF(i)
    for l in luces_f: l.energy = 450.0 * k; l.keyframe_insert('energy', frame=f)
    for l in luces_t: l.energy = 14.0 * (0.25 + 0.75 * k); l.keyframe_insert('energy', frame=f)
    eb.inputs['Strength'].default_value = 26.0 * k + 0.4; eb.inputs['Strength'].keyframe_insert('default_value', frame=f)
# ───────── cielo: luna → amanecer (dos cielos reales mezclados) ─────────
w = bpy.data.worlds.new('Cielo'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tc = nt.nodes.new('ShaderNodeTexCoord')
def entorno(archivo, giro_z):
    mp = nt.nodes.new('ShaderNodeMapping'); env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{AS}/hdri/{archivo}'); mp.inputs['Rotation'].default_value = (0, 0, math.radians(giro_z))
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); return env
def solpos(env):
    px = np.empty(len(env.image.pixels), dtype=np.float32); env.image.pixels.foreach_get(px); px = px.reshape(env.image.size[1], env.image.size[0], 4); lum = px[..., :3].sum(axis=2)
    iy, ix = np.unravel_index(np.argmax(lum), lum.shape); return math.pi - 2 * math.pi * ix / env.image.size[0], (0.5 - iy / env.image.size[1]) * math.pi
envN = entorno('qwantani_moonrise_puresky_2k.hdr', 0.0); envD = entorno('qwantani_sunrise_puresky_2k.hdr', 0.0)
azN, elN = solpos(envN); azD, elD = solpos(envD); print('luna az %.0f° el %.0f° · sol az %.0f° el %.0f°' % (math.degrees(azN), math.degrees(elN), math.degrees(azD), math.degrees(elD)))
AZ_LUNA = math.radians(float(os.environ.get('AZ_LUNA', '-60'))); AZ_SOL = math.radians(float(os.environ.get('AZ_SOL', '100')))        # la luna sale por detrás-izquierda del auto; el sol, detrás del auto en la toma final
for env, a0, a1 in ((envN, azN, AZ_LUNA), (envD, azD, AZ_SOL)):
    mp = env.inputs['Vector'].links[0].from_node; mp.inputs['Rotation'].default_value = (0, 0, a0 - a1)
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(envN.outputs[0], mx.inputs[6]); nt.links.new(envD.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
for i in range(0, NF, 6):
    t = i / FPS; u = min(max((t - 38.0) / 15.0, 0.0), 1.0); s = u * u * (3 - 2 * u); f = AF(i)
    mx.inputs[0].default_value = s; mx.inputs[0].keyframe_insert('default_value', frame=f)
    bg.inputs[1].default_value = (1.0 - s) * float(os.environ.get('NOCHE', '0.45')) + s * float(os.environ.get('ALBA', '0.42')); bg.inputs[1].keyframe_insert('default_value', frame=f)
sc.world = w
def sol_luz(nombre, az, el, color, energia_noche, energia_dia):
    l = bpy.data.lights.new(nombre, 'SUN'); l.color = color; l.angle = math.radians(0.6 if nombre == 'Sol' else 1.5); o = bpy.data.objects.new(nombre, l); sc.collection.objects.link(o)
    d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = (-d).to_track_quat('-Z', 'Y'); return l
luna = sol_luz('Luna', AZ_LUNA, max(elN, math.radians(25)), (0.65, 0.78, 1.0), 0, 0); sol = sol_luz('Sol', AZ_SOL, math.radians(float(os.environ.get('ELEV_SOL', '7'))), (1.0, 0.66, 0.38), 0, 0)
for i in range(0, NF, 6):
    t = i / FPS; u = min(max((t - 38.0) / 15.0, 0.0), 1.0); s = u * u * (3 - 2 * u); f = AF(i)
    luna.energy = float(os.environ.get('LUNA', '0.35')) * (1 - s); luna.keyframe_insert('energy', frame=f); sol.energy = float(os.environ.get('SOLF', '3.2')) * s; sol.keyframe_insert('energy', frame=f)
# ───────── cámaras (Godot) ─────────
bpy.ops.import_scene.gltf(filepath=CAMGLB)
for t in PJ['plan']:
    o = bpy.data.objects.get(t[2])
    if o and o.type == 'CAMERA': o.data.sensor_fit = 'VERTICAL'; o.data.angle_y = math.radians(t[3]); o.data.clip_start = 0.03; o.data.clip_end = 4000
camaras = [o for o in bpy.data.objects if o.type == 'CAMERA']; print('CÁMARAS', [o.name for o in camaras])
# ───────── niebla baja y humo de escape ─────────
def volumen(nombre, loc, esc, densidad, aniso, ruido_esc, vel):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc); o = bpy.context.object; o.name = nombre; o.scale = esc; o.visible_shadow = False
    m, nt_, out_ = mat('S_' + nombre); vs = nt_.nodes.new('ShaderNodeVolumePrincipled'); vs.inputs['Anisotropy'].default_value = aniso; vs.inputs['Color'].default_value = (0.85, 0.9, 1.0, 1)
    tc_ = nt_.nodes.new('ShaderNodeTexCoord'); mp_ = nt_.nodes.new('ShaderNodeMapping'); nz = nt_.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '3D'; nz.inputs['Scale'].default_value = ruido_esc; nz.inputs['Detail'].default_value = 4.0
    nt_.links.new(tc_.outputs['Object'], mp_.inputs[0]); nt_.links.new(mp_.outputs[0], nz.inputs['Vector']); mr_ = nt_.nodes.new('ShaderNodeMapRange'); mr_.inputs['From Min'].default_value = 0.40; mr_.inputs['From Max'].default_value = 0.70; nt_.links.new(nz.outputs['Fac'], mr_.inputs['Value'])
    mu = nt_.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = densidad; nt_.links.new(mr_.outputs[0], mu.inputs[0]); nt_.links.new(mu.outputs[0], vs.inputs['Density'])
    if nombre == 'Niebla':
        for tt_, fac in ((0.0, 1.0), (38.0, 1.0), (52.0, 0.30), (60.0, 0.30)): mu.inputs[1].default_value = densidad * fac; mu.inputs[1].keyframe_insert('default_value', frame=SEG(tt_))
    mp_.inputs['Location'].default_value = (0, 0, 0); mp_.inputs['Location'].keyframe_insert('default_value', frame=0); mp_.inputs['Location'].default_value = (vel * 30, vel * 14, 0); mp_.inputs['Location'].keyframe_insert('default_value', frame=SEG(60))
    nt_.links.new(vs.outputs[0], out_.inputs['Volume']); o.data.materials.append(m); return o
volumen('Niebla', (0, 0, 0.9), (420, 420, 1.8), float(os.environ.get('NIEBLA', '0.02')), 0.45, 0.18, 0.012)
volumen('Bruma', (0, 0, 8), (200, 200, 16), float(os.environ.get('BRUMA', '0.0004')), 0.5, 0.04, 0.0)
# humo de escape en ralentí: bocanadas suaves y pausadas
ESC_L = [Vector((0.43, 2.55, -0.34)) + Vector((0, 0, car.location.z)), Vector((-0.43, 2.55, -0.34)) + Vector((0, 0, car.location.z))]
for k, base in enumerate(ESC_L):
    mh, nh, oh = mat(f'S_humo{k}'); vsh = nh.nodes.new('ShaderNodeVolumePrincipled'); vsh.inputs['Anisotropy'].default_value = 0.4; vsh.inputs['Color'].default_value = (0.8, 0.84, 0.92, 1)
    tch = nh.nodes.new('ShaderNodeTexCoord'); nzh = nh.nodes.new('ShaderNodeTexNoise'); nzh.inputs['Scale'].default_value = 5.0; nzh.inputs['Detail'].default_value = 5.0; nh.links.new(tch.outputs['Object'], nzh.inputs['Vector'])
    mrh = nh.nodes.new('ShaderNodeMapRange'); mrh.inputs['From Min'].default_value = 0.35; mrh.inputs['From Max'].default_value = 0.7; nh.links.new(nzh.outputs['Fac'], mrh.inputs['Value'])
    dh = nh.nodes.new('ShaderNodeValue'); mu = nh.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; nh.links.new(mrh.outputs[0], mu.inputs[0]); nh.links.new(dh.outputs[0], mu.inputs[1]); nh.links.new(mu.outputs[0], vsh.inputs['Density']); nh.links.new(vsh.outputs[0], oh.inputs['Volume'])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=base); hu = bpy.context.object; hu.name = f'Humo{k}'; hu.visible_shadow = False; hu.data.materials.append(mh)
    for t0 in (4.0, 12.0, 20.0, 28.0, 36.0, 44.0):
        f0 = SEG(t0); f1 = SEG(t0 + 6.0)
        for f, e, d_, dy, dz in ((f0 - 1, 0.02, 0.0, 0.0, 0.0), (f0 + SEG(1.6) - f0, 0.30, 3.5, 0.5, 0.05), (f1, 1.1, 0.25, 2.4, 0.5)):
            hu.scale = (e, e, e); hu.location = base + Vector((0, dy, dz)); dh.outputs[0].default_value = d_
            hu.keyframe_insert('scale', frame=f); hu.keyframe_insert('location', frame=f); dh.outputs[0].keyframe_insert('default_value', frame=f)
# ───────── render ─────────
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 540, 960, 100, 30
cy = sc.cycles; cy.device = 'CPU'; cy.samples = 48; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.025; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 8; cy.volume_bounces = 1; cy.seed = 11; cy.glossy_bounces = 6
if hasattr(cy, 'use_light_tree'): cy.use_light_tree = True
r.use_motion_blur = True; r.motion_blur_shutter = 0.4; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXPOSICION', '0.0'))
for i in range(0, NF, 6):                            # exposición: se baja al salir el sol (el cielo no se quema a blanco y queda dorado)
    t = i / FPS; u = min(max((t - 40.0) / 14.0, 0.0), 1.0); s = u * u * (3 - 2 * u); sc.view_settings.exposure = float(os.environ.get('EXPOSICION', '0.0')) - 0.95 * s; sc.view_settings.keyframe_insert('exposure', frame=AF(i))
sc.frame_start, sc.frame_end = 1, int(NF * 0.8) + 2; sc.camera = camaras[0]
for im_ in bpy.data.images:
    if im_.source == 'FILE' and not im_.packed_file:
        try: im_.reload(); im_.pack()
        except Exception as e_: print('SIN EMPAQUETAR', im_.name, e_)
bpy.ops.wm.save_as_mainfile(filepath=SAL, compress=True); print('GUARDADO', SAL)
