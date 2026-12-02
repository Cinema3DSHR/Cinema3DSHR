"""«Llegar» · R34 (40 s, 540×960): R34 del dueño estacionado en un estacionamiento residencial REAL (HDRI de Poly Haven, CC0, proyectado al piso para que el auto apoye), faros que se apagan al llegar, 7 tomas de cámara de Godot. Verifica que las 4 ruedas toquen el piso.
Uso: /opt/tools/blendenv/bin/python construir_amanecer.py AUTO.glb CAMARAS.glb CAMARAS.json ASSETS SALIDA.blend"""
import bpy, sys, json, math, os
import numpy as np
from mathutils import Vector
AUTO, CAMGLB, CAMJ, AS, SAL = sys.argv[-5:]
EMIS = []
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
def princ(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.use_nodes else None
AZUL = (0.012, 0.045, 0.30, 1.0)
vistos = set()
for o in HJ:
    for m in o.data.materials:
        if not m or m.name in vistos: continue
        vistos.add(m.name); b = princ(m)
        if not b: continue
        nm = m.name.lower()
        if (nm.startswith('remap') and nm != 'remap_65') or nm in ('color_ffffff', 'sky_main', 'hks'):            # pintura: azul metalizado profundo con barniz (carrocería, paragolpes, faldones)
            b.inputs['Metallic'].default_value = 0.35; b.inputs['Roughness'].default_value = 0.30; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.05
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
            b.inputs['Emission Strength'].default_value = 1.6; EMIS.append(b)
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
APAGADO = (SEG(11.0), SEG(12.2))                   # los faros se apagan cuando el auto termina de llegar (apaga el motor)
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
    t = i / FPS; u = min(max((t - 11.0) / 1.2, 0.0), 1.0); k = 1.0 - (u * u * (3 - 2 * u)) * 1.0; f = AF(i)
    for l in luces_f: l.energy = 450.0 * k; l.keyframe_insert('energy', frame=f)
    for l in luces_t: l.energy = 14.0 * (0.05 + 0.95 * k); l.keyframe_insert('energy', frame=f)
    for b_ in EMIS: b_.inputs['Emission Strength'].default_value = 1.6 * (0.04 + 0.96 * k); b_.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    eb.inputs['Strength'].default_value = 26.0 * k + 0.1; eb.inputs['Strength'].keyframe_insert('default_value', frame=f)
# ───────── piso y cielo REALES: estacionamiento residencial de Poly Haven proyectado al suelo ─────────
HRES = float(os.environ.get('ALTURA_HDRI', '1.7'))                       # altura a la que se sacó el panorama (m)
GIRO = math.radians(float(os.environ.get('GIRO', '15')))
RC = float(os.environ.get('RADIO', '10.5'))                               # radio del «muro» del estacionamiento (m); las cámaras quedan dentro
def nodo_dir(nt, camx, camy, camz, rot_z):
    """dirección con la que se lee el panorama: el rayo de la cámara choca con un muro cilíndrico de radio RC y se lee la dirección de ese punto visto desde el centro (0, 0, HRES)"""
    geo = nt.nodes.new('ShaderNodeNewGeometry'); vm = lambda op: (lambda n: (setattr(n, 'operation', op), n)[1])(nt.nodes.new('ShaderNodeVectorMath'))
    def m(op, a=None, b=None, val=None, clamp=False):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        if a is not None: nt.links.new(a, n.inputs[0])
        if b is not None: nt.links.new(b, n.inputs[1])
        if val is not None: n.inputs[1].default_value = val
        return n
    cam = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(camx.outputs[0], cam.inputs['X']); nt.links.new(camy.outputs[0], cam.inputs['Y']); nt.links.new(camz.outputs[0], cam.inputs['Z'])
    rr = vm('SUBTRACT'); nt.links.new(geo.outputs['Position'], rr.inputs[0]); nt.links.new(cam.outputs[0], rr.inputs[1]); rn = vm('NORMALIZE'); nt.links.new(rr.outputs[0], rn.inputs[0])
    sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(rn.outputs[0], sp.inputs[0])
    a_ = m('MAXIMUM', m('ADD', m('MULTIPLY', sp.outputs['X'], sp.outputs['X']).outputs[0], m('MULTIPLY', sp.outputs['Y'], sp.outputs['Y']).outputs[0]).outputs[0], None, 1e-6)
    b_ = m('MULTIPLY', m('ADD', m('MULTIPLY', camx.outputs[0], sp.outputs['X']).outputs[0], m('MULTIPLY', camy.outputs[0], sp.outputs['Y']).outputs[0]).outputs[0], None, 2.0)
    c_ = m('SUBTRACT', m('ADD', m('MULTIPLY', camx.outputs[0], camx.outputs[0]).outputs[0], m('MULTIPLY', camy.outputs[0], camy.outputs[0]).outputs[0]).outputs[0], None, RC * RC)
    disc = m('MAXIMUM', m('SUBTRACT', m('MULTIPLY', b_.outputs[0], b_.outputs[0]).outputs[0], m('MULTIPLY', m('MULTIPLY', a_.outputs[0], c_.outputs[0]).outputs[0], None, 4.0).outputs[0]).outputs[0], None, 0.0)
    tt = m('DIVIDE', m('ADD', m('MULTIPLY', b_.outputs[0], None, -1.0).outputs[0], m('SQRT', disc.outputs[0]).outputs[0]).outputs[0], m('MULTIPLY', a_.outputs[0], None, 2.0).outputs[0]); tt = m('MINIMUM', tt.outputs[0], None, 6000.0)
    wx = m('MULTIPLY_ADD'); nt.links.new(tt.outputs[0], wx.inputs[0]); nt.links.new(sp.outputs['X'], wx.inputs[1]); nt.links.new(camx.outputs[0], wx.inputs[2])
    wy = m('MULTIPLY_ADD'); nt.links.new(tt.outputs[0], wy.inputs[0]); nt.links.new(sp.outputs['Y'], wy.inputs[1]); nt.links.new(camy.outputs[0], wy.inputs[2])
    wz = m('MULTIPLY_ADD'); nt.links.new(tt.outputs[0], wz.inputs[0]); nt.links.new(sp.outputs['Z'], wz.inputs[1]); nt.links.new(camz.outputs[0], wz.inputs[2]); wzh = m('SUBTRACT', wz.outputs[0], None, HRES)
    dg = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(wx.outputs[0], dg.inputs['X']); nt.links.new(wy.outputs[0], dg.inputs['Y']); nt.links.new(wzh.outputs[0], dg.inputs['Z'])
    dgn = vm('NORMALIZE'); nt.links.new(dg.outputs[0], dgn.inputs[0])
    mp = nt.nodes.new('ShaderNodeMapping'); mp.vector_type = 'POINT'; mp.inputs['Rotation'].default_value = (0, 0, rot_z); nt.links.new(dgn.outputs[0], mp.inputs[0]); return mp
# mundo (iluminación y reflejos): el mismo panorama
w = bpy.data.worlds.new('Cielo'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tcw = nt.nodes.new('ShaderNodeTexCoord'); mpw = nt.nodes.new('ShaderNodeMapping'); envw = nt.nodes.new('ShaderNodeTexEnvironment')
IMG = bpy.data.images.load(f'{AS}/hdri/suburban_parking_area_2k.hdr'); envw.image = IMG; mpw.inputs['Rotation'].default_value = (0, 0, GIRO); nt.links.new(tcw.outputs['Generated'], mpw.inputs[0]); nt.links.new(mpw.outputs[0], envw.inputs[0]); nt.links.new(envw.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0]); sc.world = w
# domo (sólo lo ven las cámaras): panorama proyectado al piso → el auto apoya sobre un piso real
bpy.ops.mesh.primitive_uv_sphere_add(radius=900, segments=96, ring_count=64, location=(0, 0, 0)); domo = bpy.context.object; domo.name = 'Domo'
for a_ in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'): setattr(domo, a_, False)
md, nd, od = mat('S_domo'); camx = nd.nodes.new('ShaderNodeValue'); camy = nd.nodes.new('ShaderNodeValue'); camz = nd.nodes.new('ShaderNodeValue'); camz.outputs[0].default_value = 1.5
mpd = nodo_dir(nd, camx, camy, camz, GIRO); envd = nd.nodes.new('ShaderNodeTexEnvironment'); envd.image = IMG; nd.links.new(mpd.outputs[0], envd.inputs[0]); emd = nd.nodes.new('ShaderNodeEmission'); nd.links.new(envd.outputs[0], emd.inputs[0]); nd.links.new(emd.outputs[0], od.inputs[0]); domo.data.materials.append(md)
# sombra de contacto: oscurece el piso bajo la carrocería y alrededor de las ruedas (apoyo real, sin «flotar»)
bpy.ops.mesh.primitive_plane_add(size=9, location=(0, 0, 0.003)); sh = bpy.context.object; sh.name = 'SombraContacto'; sh.visible_shadow = False
msh, nsh, osh = mat('S_sombra'); tcs = nsh.nodes.new('ShaderNodeTexCoord'); sx = nsh.nodes.new('ShaderNodeSeparateXYZ'); nsh.links.new(tcs.outputs['Object'], sx.inputs[0])
def mth(op, a=None, b=None, val=None):
    n = nsh.nodes.new('ShaderNodeMath'); n.operation = op
    if a is not None: nsh.links.new(a, n.inputs[0])
    if b is not None: nsh.links.new(b, n.inputs[1])
    if val is not None: n.inputs[1].default_value = val
    return n
ax = mth('ABSOLUTE', sx.outputs['X']); ay = mth('ABSOLUTE', sx.outputs['Y'])                         # el plano mide 9 m: coordenadas de objeto = ±1 → ×4,5 m
qx = mth('SUBTRACT', ax.outputs[0], None, 0.2222); qy = mth('SUBTRACT', ay.outputs[0], None, 0.5)         # caja de 2,0 × 4,5 m (en unidades del plano)
px = mth('MAXIMUM', qx.outputs[0], None, 0.0); py = mth('MAXIMUM', qy.outputs[0], None, 0.0); px2 = mth('MULTIPLY', px.outputs[0], None, 4.5); py2 = mth('MULTIPLY', py.outputs[0], None, 4.5)
sq = mth('ADD', mth('MULTIPLY', px2.outputs[0], px2.outputs[0]).outputs[0], mth('MULTIPLY', py2.outputs[0], py2.outputs[0]).outputs[0]); dist = mth('SQRT', sq.outputs[0])
fall = nsh.nodes.new('ShaderNodeMapRange'); fall.inputs['From Min'].default_value = 0.0; fall.inputs['From Max'].default_value = float(os.environ.get('SOMBRA_R', '0.55')); fall.inputs['To Min'].default_value = float(os.environ.get('SOMBRA_A', '0.92')); fall.inputs['To Max'].default_value = 0.0; fall.interpolation_type = 'SMOOTHSTEP'; nsh.links.new(dist.outputs[0], fall.inputs['Value'])
tr = nsh.nodes.new('ShaderNodeBsdfTransparent'); ng = nsh.nodes.new('ShaderNodeBsdfDiffuse'); ng.inputs['Color'].default_value = (0, 0, 0, 1); mzs = nsh.nodes.new('ShaderNodeMixShader'); nsh.links.new(fall.outputs[0], mzs.inputs[0]); nsh.links.new(tr.outputs[0], mzs.inputs[1]); nsh.links.new(ng.outputs[0], mzs.inputs[2]); nsh.links.new(mzs.outputs[0], osh.inputs[0]); sh.data.materials.append(msh)
# piso de asfalto seco (el panorama se ve sólo por encima del piso; el piso recibe sombras y da reflejos reales)
def piso_seco():
    m, nt_, out_ = mat('S_piso'); b_ = nt_.nodes.new('ShaderNodeBsdfPrincipled'); nt_.links.new(b_.outputs[0], out_.inputs[0])
    d_ = img(nt_, f'{AS}/tex/asphalt_04/diff.jpg', False, 0.35); r_ = img(nt_, f'{AS}/tex/asphalt_04/rough.jpg', True, 0.35); n_ = img(nt_, f'{AS}/tex/asphalt_04/nor.jpg', True, 0.35)
    ml = nt_.nodes.new('ShaderNodeMixRGB'); ml.blend_type = 'MULTIPLY'; ml.inputs[0].default_value = 1.0; ml.inputs[2].default_value = (0.62, 0.62, 0.66, 1); nt_.links.new(d_.outputs['Color'], ml.inputs[1]); nt_.links.new(ml.outputs[0], b_.inputs['Base Color'])
    nt_.links.new(r_.outputs['Color'], b_.inputs['Roughness']); nm_ = nt_.nodes.new('ShaderNodeNormalMap'); nm_.inputs['Strength'].default_value = 0.6; nt_.links.new(n_.outputs['Color'], nm_.inputs['Color']); nt_.links.new(nm_.outputs[0], b_.inputs['Normal']); return m
bpy.ops.mesh.primitive_plane_add(size=2 * RC + 2, location=(0, 0, 0)); suelo = bpy.context.object; suelo.name = 'Piso'; suelo.data.materials.append(piso_seco())
# ───────── cámaras (Godot) ─────────
bpy.ops.import_scene.gltf(filepath=CAMGLB)
for t in PJ['plan']:
    o = bpy.data.objects.get(t[2])
    if o and o.type == 'CAMERA': o.data.sensor_fit = 'VERTICAL'; o.data.angle_y = math.radians(t[3]); o.data.clip_start = 0.03; o.data.clip_end = 4000
camaras = [o for o in bpy.data.objects if o.type == 'CAMERA']; print('CÁMARAS', [o.name for o in camaras])
# la posición de la cámara activa alimenta el domo (proyección al piso); luz del día que baja con el sol (6 → 38 s)
def cam_de_plan(t):
    for a, b, c, f in PJ['plan']:
        if a <= t < b: return c
    return PJ['plan'][-1][2]
sc.frame_set(1)
for i in range(0, NF, 3):
    t = i / FPS; f = AF(i); cam = bpy.data.objects[cam_de_plan(t)]
    sc.frame_set(int(math.floor(f)), subframe=f - math.floor(f)); p = cam.matrix_world.translation
    for v_, val in ((camx, p.x), (camy, p.y), (camz, p.z)): v_.outputs[0].default_value = val; v_.outputs[0].keyframe_insert('default_value', frame=f)
for i in range(0, NF, 6):
    t = i / FPS; u = min(max((t - 6.0) / 32.0, 0.0), 1.0); fac = 1.15 - 0.55 * (u * u * (3 - 2 * u)); f = AF(i)
    bg.inputs[1].default_value = fac; bg.inputs[1].keyframe_insert('default_value', frame=f); emd.inputs[1].default_value = fac; emd.inputs[1].keyframe_insert('default_value', frame=f)
sc.frame_set(1)
# ───────── render ─────────
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 540, 960, 100, 30
cy = sc.cycles; cy.device = 'CPU'; cy.samples = 48; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.025; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 8; cy.volume_bounces = 1; cy.seed = 11; cy.glossy_bounces = 6
if hasattr(cy, 'use_light_tree'): cy.use_light_tree = True
r.use_motion_blur = True; r.motion_blur_shutter = 0.4; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXPOSICION', '-0.9'))
for i in range(0, NF, 6):                            # exposición: se baja al salir el sol (el cielo no se quema a blanco y queda dorado)
    t = i / FPS; u = min(max((t - 40.0) / 14.0, 0.0), 1.0); s = u * u * (3 - 2 * u); sc.view_settings.exposure = float(os.environ.get('EXPOSICION', '-0.9')) - 0.0 * s; sc.view_settings.keyframe_insert('exposure', frame=AF(i))
sc.frame_start, sc.frame_end = 1, int(NF * 0.8) + 2; sc.camera = camaras[0]
for im_ in bpy.data.images:
    if im_.source == 'FILE' and not im_.packed_file:
        try: im_.reload(); im_.pack()
        except Exception as e_: print('SIN EMPAQUETAR', im_.name, e_)
bpy.ops.wm.save_as_mainfile(filepath=SAL, compress=True); print('GUARDADO', SAL)
