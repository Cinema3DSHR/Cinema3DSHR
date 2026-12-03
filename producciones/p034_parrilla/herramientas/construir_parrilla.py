"""p034 · Videos de autos al atardecer en el circuito real de Zwartkops (panorama de Poly Haven, CC0) con NUESTROS autos (GLB propios del dueño).
Un solo constructor, dos escenas (ver ESCENAS): «parrilla» (autos parados en la parrilla de largada, cámara baja, final con la largada) y «recta» (toma rodante: los autos «andan en el lugar» y el
asfalto corre debajo, así el fondo real no se mueve de lugar). Las ruedas se apoyan en z = 0 (se mide y se verifica, tolerancia 4 mm). Cámaras: curvas suaves (smoothstep), sin ruido.
Uso: /opt/tools/blendenv/bin/python construir_parrilla.py ESCENA AUTOS_DIR ASSETS SALIDA.blend   (env ONLY_TEST=1 para no empaquetar imágenes)"""
import bpy, sys, os, json, math
from mathutils import Vector, Matrix
ESC, AUTOS, AS, SAL = sys.argv[-4:]
AQUI = os.path.dirname(os.path.abspath(__file__)); FPS = 30
S = lambda x: x * x * (3 - 2 * x)
# ───────── escenas ─────────
# autos: (glb, raíz, color RGB de la pintura o None = la del modelo, x, y, giro_extra) — los autos miran hacia +Y
ESCENAS = {
 'parrilla': dict(
  hdri='zwartkops_start_sunset_2k.hdr', giro=float(os.environ.get('GIRO', '0')), RC=45.0, HRES=1.7, dur=15.0, expo=float(os.environ.get('EXPOSICION', '-1.3')), sol=1.0,
  autos=[('elegy_3.glb', 'elegy_3', (0.012, 0.045, 0.30), -2.0, 13.0), ('alpha.glb', 'alpha', (0.006, 0.006, 0.007), 2.0, 6.5), ('alpha_2.glb', 'alpha_2', (0.20, 0.21, 0.23), -2.0, 0.0),
         ('sultan.glb', 'sultan', (0.45, 0.012, 0.01), 2.0, -6.5), ('euros.glb', 'euros', (0.62, 0.62, 0.60), -2.0, -13.0)],
  lanza=12.0, acel=5.0, quietos=True,
  tomas=[  # t0, t1, pos0, pos1, objetivo0, objetivo1, fov vertical
   (0.0, 2.8, (-3.4, 7.2, 0.42), (-2.9, 8.2, 0.55), (-2.0, 12.0, 0.55), (-2.0, 12.4, 0.60), 46),
   (2.8, 5.6, (-4.2, -3.5, 0.55), (-3.6, 1.0, 0.65), (0.0, 10.0, 0.7), (0.0, 12.0, 0.7), 30),
   (5.6, 8.2, (4.6, 12.0, 0.55), (4.6, 14.2, 0.60), (2.2, 12.6, 0.42), (2.0, 13.4, 0.45), 40),
   (8.2, 10.6, (-6.5, 6.5, 4.2), (-5.5, 8.5, 4.5), (-2.0, 13.0, 0.5), (-2.0, 13.0, 0.5), 40),
   (10.6, 12.0, (-3.6, 19.5, 0.62), (-3.2, 19.0, 0.66), (-2.0, 12.2, 0.7), (-2.0, 12.4, 0.7), 40),
   (12.0, 15.0, (-0.5, -19.5, 0.75), (-0.5, -18.5, 0.85), (0.0, 12.0, 0.9), (0.0, 22.0, 0.9), 42)]),
 'recta': dict(
  hdri='zwartkops_straight_sunset_2k.hdr', giro=float(os.environ.get('GIRO', '0')), RC=45.0, HRES=1.7, dur=15.0, expo=float(os.environ.get('EXPOSICION', '-1.3')), sol=1.0,
  autos=[('elegy_3.glb', 'elegy_3', (0.012, 0.045, 0.30), 0.0, 0.0), ('alpha.glb', 'alpha', (0.006, 0.006, 0.007), -4.2, -6.5), ('alpha_2.glb', 'alpha_2', (0.20, 0.21, 0.23), 4.2, -5.0)],
  velocidad=38.0, quietos=False, lanza=0.0, acel=0.0,
  tomas=[
   (0.0, 3.0, (3.2, 7.5, 0.5), (2.6, 6.0, 0.55), (0.0, 0.0, 0.6), (0.0, -0.5, 0.6), 38),
   (3.0, 6.0, (7.5, 1.5, 0.45), (7.0, -2.5, 0.5), (0.0, 0.0, 0.6), (0.0, -0.5, 0.6), 34),
   (6.0, 8.5, (0.2, -11.5, 0.55), (0.3, -10.0, 0.62), (0.0, 0.0, 0.7), (0.0, 0.6, 0.72), 34),
   (8.5, 11.0, (-7.0, -4.0, 4.4), (-6.5, -1.0, 4.2), (0.0, 0.0, 0.5), (0.0, 0.0, 0.5), 40),
   (11.0, 13.2, (3.9, 4.4, 0.36), (3.6, 3.3, 0.38), (0.9, 1.5, 0.34), (0.9, 1.5, 0.34), 30),
   (13.2, 15.0, (-3.4, 6.0, 0.6), (-4.5, 8.5, 0.8), (0.0, 0.0, 0.6), (0.0, 0.0, 0.62), 40)])}
C = ESCENAS[ESC]; NF = int(C['dur'] * FPS); RC = C['RC']; HRES = C['HRES']; GIRO = math.radians(C['giro'])
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
# ───────── utilidades de materiales ─────────
def mat(nombre): m = bpy.data.materials.new(nombre); m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree, m.node_tree.nodes.new('ShaderNodeOutputMaterial')
def img(nt, ruta, no_color=False, esc=1.0):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ruta); t.image.colorspace_settings.name = 'Non-Color' if no_color else 'sRGB'
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (esc, esc, esc); nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs['Vector']); t.interpolation = 'Smart'; return t, mp
def princ(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.use_nodes else None
EMIS_T = []; EMIS_F = []                      # nodos de emisión: ópticas traseras y delanteras
def minz(obj): return min((obj.matrix_world @ v.co).z for v in obj.data.vertices)
def cargar_auto(glb, raiz, rgb, x, y, idx):
    antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(AUTOS, glb)); nuevos = [o for o in bpy.data.objects if o not in antes]
    car = bpy.data.objects[raiz]; hijos = [o for o in nuevos if o.type == 'MESH']
    car.rotation_mode = 'XYZ'; car.rotation_euler = (0, 0, math.pi); car.location = (x, y, 0.0); bpy.context.view_layer.update()      # el frente del modelo mira a −Y: se gira 180° para que mire a +Y
    ruedas = [o for o in hijos if o.name.startswith('Wheel')]
    for r_ in ruedas:                                           # el origen de cada rueda queda en su eje (si no, al girar «orbita» alrededor del auto)
        r_.rotation_mode = 'XYZ'; r_.data = r_.data.copy(); vs = [v.co for v in r_.data.vertices]
        c = Vector(((min(v.x for v in vs) + max(v.x for v in vs)) / 2, (min(v.y for v in vs) + max(v.y for v in vs)) / 2, (min(v.z for v in vs) + max(v.z for v in vs)) / 2))
        r_.data.transform(Matrix.Translation(-c)); r_.location = r_.matrix_basis @ c
    bpy.context.view_layer.update()
    def apoyar():
        car.location.z = 0.0; bpy.context.view_layer.update(); bj = [minz(o) for o in ruedas]; car.location.z = -min(bj); bpy.context.view_layer.update(); return [minz(o) for o in ruedas]
    b0 = apoyar()
    if max(abs(b) for b in b0) >= 0.004:                       # ruedas de distinto radio por eje: se ajusta el cabeceo (eje X del modelo) hasta que las cuatro toquen el piso
        mejor = None
        fr = [minz(o) for o in ruedas if o.name.split()[-1][0] == 'F']; tr = [minz(o) for o in ruedas if o.name.split()[-1][0] == 'R']; dif = (sum(fr) / len(fr)) - (sum(tr) / len(tr))
        for sgn in (1, -1):
            car.rotation_euler[0] = sgn * dif / 2.9; b_ = apoyar(); err = max(abs(b) for b in b_)
            if mejor is None or err < mejor[0]: mejor = (err, sgn)
        car.rotation_euler[0] = mejor[1] * dif / 2.9; apoyar(); print('CABECEO', raiz, round(math.degrees(car.rotation_euler[0]), 3), '°')
    b2 = [minz(o) for o in ruedas]; print('CONTACTO', raiz, 'ruedas z:', [round(b, 4) for b in b2]); assert max(abs(b) for b in b2) < 0.004, 'las ruedas de %s no apoyan en el piso' % raiz
    vistos = set()
    for o in hijos:
        for m in o.data.materials:
            if not m or m.name in vistos or not m.use_nodes: continue
            vistos.add(m.name); b = princ(m)
            if not b: continue
            nm = m.name.lower()
            if (nm.startswith('remap') and nm != 'remap_65') or nm in ('r33_body', 'color_ffffff', 'sky_main', 'hks') and rgb is not None:
                if rgb is None: continue
                b.inputs['Metallic'].default_value = 0.35; b.inputs['Roughness'].default_value = 0.30; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.05
                lkp = next((l for l in m.node_tree.links if l.to_node == b and l.to_socket.name == 'Base Color'), None)
                if lkp:
                    src = lkp.from_socket; bw = m.node_tree.nodes.new('ShaderNodeRGBToBW'); mx = m.node_tree.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
                    mx.inputs[2].default_value = (rgb[0] * 1.7, rgb[1] * 1.7, rgb[2] * 1.7, 1.0); m.node_tree.links.remove(lkp); m.node_tree.links.new(src, bw.inputs[0]); m.node_tree.links.new(bw.outputs[0], mx.inputs[1]); m.node_tree.links.new(mx.outputs[0], b.inputs['Base Color'])
                else: b.inputs['Base Color'].default_value = (rgb[0], rgb[1], rgb[2], 1.0)
            elif nm in ('r34_misc_61', 'r34_misc_62'):
                for l in list(m.node_tree.links):
                    if l.to_node == b and l.to_socket.name in ('Base Color', 'Alpha'): m.node_tree.links.remove(l)
                b.inputs['Base Color'].default_value = (0.8, 0.85, 0.9, 1); b.inputs['Alpha'].default_value = 0.12; b.inputs['Roughness'].default_value = 0.02
            elif nm in ('remap_65', 'color_111111', 'color_555355'):
                b.inputs['Base Color'].default_value = (0.004, 0.005, 0.007, 1); b.inputs['Roughness'].default_value = 0.03; b.inputs['Metallic'].default_value = 0.0
                for l in list(m.node_tree.links):
                    if l.to_node == b and l.to_socket.name in ('Base Color', 'Alpha'): m.node_tree.links.remove(l)
                b.inputs['Alpha'].default_value = 1.0
            elif nm.startswith('vehiclelights') or nm in ('r33_lights', 'r33_lights_36', 'lights'):
                lk = next((l for l in m.node_tree.links if l.to_node == b and l.to_socket.name == 'Base Color'), None)
                if lk: m.node_tree.links.new(lk.from_socket, b.inputs['Emission Color'])
                b.inputs['Emission Strength'].default_value = 1.3; EMIS_T.append(b)
            elif 'plate' in nm:
                for nd in m.node_tree.nodes:
                    if nd.type == 'TEX_IMAGE': nd.image = bpy.data.images.load(os.path.join(AQUI, '..', 'datos', 'placa_c3dshr.png')); nd.image.colorspace_settings.name = 'sRGB'
    # sombra de contacto (apoyo real) — caja redondeada de ~1,9 × 4,7 m
    bb = [car.matrix_world @ Vector(c) for o in hijos for c in o.bound_box]; cx = (min(p.x for p in bb) + max(p.x for p in bb)) / 2; cy = (min(p.y for p in bb) + max(p.y for p in bb)) / 2
    bpy.ops.mesh.primitive_plane_add(size=9, location=(cx, cy, 0.003)); sh = bpy.context.object; sh.name = 'Sombra_' + raiz; sh.visible_shadow = False
    msh, nsh, osh = mat('S_sombra_' + raiz); tcs = nsh.nodes.new('ShaderNodeTexCoord'); sx = nsh.nodes.new('ShaderNodeSeparateXYZ'); nsh.links.new(tcs.outputs['Object'], sx.inputs[0])
    def mth(op, a=None, b_=None, val=None):
        n = nsh.nodes.new('ShaderNodeMath'); n.operation = op
        if a is not None: nsh.links.new(a, n.inputs[0])
        if b_ is not None: nsh.links.new(b_, n.inputs[1])
        if val is not None: n.inputs[1].default_value = val
        return n
    ax = mth('ABSOLUTE', sx.outputs['X']); ay = mth('ABSOLUTE', sx.outputs['Y']); qx = mth('SUBTRACT', ax.outputs[0], None, 0.2222); qy = mth('SUBTRACT', ay.outputs[0], None, 0.5)
    px = mth('MAXIMUM', qx.outputs[0], None, 0.0); py = mth('MAXIMUM', qy.outputs[0], None, 0.0); px2 = mth('MULTIPLY', px.outputs[0], None, 4.5); py2 = mth('MULTIPLY', py.outputs[0], None, 4.5)
    dist = mth('SQRT', mth('ADD', mth('MULTIPLY', px2.outputs[0], px2.outputs[0]).outputs[0], mth('MULTIPLY', py2.outputs[0], py2.outputs[0]).outputs[0]).outputs[0])
    fall = nsh.nodes.new('ShaderNodeMapRange'); fall.inputs['From Min'].default_value = 0.0; fall.inputs['From Max'].default_value = 0.55; fall.inputs['To Min'].default_value = 0.9; fall.inputs['To Max'].default_value = 0.0; fall.clamp = True; nsh.links.new(dist.outputs[0], fall.inputs['Value'])
    tr = nsh.nodes.new('ShaderNodeBsdfTransparent'); ng = nsh.nodes.new('ShaderNodeBsdfDiffuse'); ng.inputs['Color'].default_value = (0, 0, 0, 1); mz = nsh.nodes.new('ShaderNodeMixShader'); nsh.links.new(fall.outputs[0], mz.inputs[0]); nsh.links.new(tr.outputs[0], mz.inputs[1]); nsh.links.new(ng.outputs[0], mz.inputs[2]); nsh.links.new(mz.outputs[0], osh.inputs[0]); sh.data.materials.append(msh)
    sh.parent = car; sh.matrix_parent_inverse = car.matrix_world.inverted(); sh.rotation_euler = (0, 0, 0)
    return car, ruedas
coches = []
for k, (glb, raiz, rgb, x, y) in enumerate(C['autos']): coches.append(cargar_auto(glb, raiz, rgb, x, y, k))
# ───────── luces del auto principal (bombillas de faros y luces traseras) ─────────
car0, _ = coches[0]; inv = car0.matrix_world.inverted(); pf_i = []; pf_d = []; pt_i = []; pt_d = []
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == car0 or o.type == 'MESH' and o.parent and o.parent.parent == car0]:
    if not (o.name.startswith('R34_lights') and 'GLASS' not in o.name or o.name.startswith('boot_ok') or o.name.startswith('bump_rear')): continue
    idx = [k for k, m in enumerate(o.data.materials) if m and m.name.lower().startswith('vehiclelights128')]
    for p in o.data.polygons:
        if p.material_index in idx:
            q = inv @ (o.matrix_world @ Vector(p.center))
            if q.y < -1.5: (pf_i if q.x > 0 else pf_d).append(q)
            elif q.y > 1.6: (pt_i if q.x > 0 else pt_d).append(q)
def centro(pts, defecto): return (sum(pts, Vector()) / len(pts)) if len(pts) > 3 else Vector(defecto)
FI = centro(pf_i, (0.60, -2.37, 0.04)); FD = centro(pf_d, (-0.60, -2.37, 0.04)); TI = centro(pt_i, (0.5, 2.3, 0.16)); TD = centro(pt_d, (-0.5, 2.3, 0.16))
mb, nb, ob = mat('S_bombilla'); eb = nb.nodes.new('ShaderNodeEmission'); eb.inputs['Color'].default_value = (1.0, 0.93, 0.78, 1); eb.inputs['Strength'].default_value = 24.0; nb.links.new(eb.outputs[0], ob.inputs[0])
for nombre, p in (('FaroI', FI), ('FaroD', FD)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.052, location=(0, 0, 0)); bo = bpy.context.object; bo.name = 'Bom' + nombre; bo.parent = car0; bo.location = p + Vector((0, -0.07, 0.01)); bo.scale = (1.15, 0.45, 0.8); bo.data.materials.append(mb); bo.visible_shadow = False
    l = bpy.data.lights.new(nombre, 'SPOT'); l.energy = 380.0; l.spot_size = math.radians(56); l.spot_blend = 0.85; l.color = (1.0, 0.94, 0.82); l.shadow_soft_size = 0.06; o = bpy.data.objects.new(nombre, l); sc.collection.objects.link(o); o.parent = car0; o.location = p + Vector((0, -0.12, 0)); o.rotation_euler = (math.radians(-88), 0, 0)
for nombre, p in (('TrasI', TI), ('TrasD', TD)):
    l = bpy.data.lights.new(nombre, 'POINT'); l.energy = 16.0; l.color = (1.0, 0.04, 0.02); l.shadow_soft_size = 0.1; o = bpy.data.objects.new(nombre, l); sc.collection.objects.link(o); o.parent = car0; o.location = p + Vector((0, 0.15, 0))
# ───────── piso y panorama REALES (muro cilíndrico de radio RC leído desde el centro del panorama) ─────────
def nodo_dir(nt, camx, camy, camz, rot_z):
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
w = bpy.data.worlds.new('Cielo'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); tcw = nt.nodes.new('ShaderNodeTexCoord'); mpw = nt.nodes.new('ShaderNodeMapping'); envw = nt.nodes.new('ShaderNodeTexEnvironment')
IMG = bpy.data.images.load(f'{AS}/hdri/{C["hdri"]}'); envw.image = IMG; mpw.inputs['Rotation'].default_value = (0, 0, GIRO); nt.links.new(tcw.outputs['Generated'], mpw.inputs[0]); nt.links.new(mpw.outputs[0], envw.inputs[0]); nt.links.new(envw.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0]); bg.inputs[1].default_value = C['sol']; sc.world = w
bpy.ops.mesh.primitive_uv_sphere_add(radius=900, segments=96, ring_count=64, location=(0, 0, 0)); domo = bpy.context.object; domo.name = 'Domo'
for a_ in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'): setattr(domo, a_, False)
md, nd, od = mat('S_domo'); camx = nd.nodes.new('ShaderNodeValue'); camy = nd.nodes.new('ShaderNodeValue'); camz = nd.nodes.new('ShaderNodeValue'); camz.outputs[0].default_value = 1.5
mpd = nodo_dir(nd, camx, camy, camz, GIRO); envd = nd.nodes.new('ShaderNodeTexEnvironment'); envd.image = IMG; nd.links.new(mpd.outputs[0], envd.inputs[0]); emd = nd.nodes.new('ShaderNodeEmission'); emd.inputs[1].default_value = C['sol']
# cielo del crepúsculo: sólo lo que VE la cámara (no cambia la luz de la escena). El color del panorama se mezcla con un degradé durazno → rosa → azul violeta según la elevación; lo que está sobre el horizonte
# bajo (tribunas, árboles) casi no se toca (máscara por elevación), y la forma de las nubes y del sol se conserva (se usa la luminancia del panorama).
sepd = nd.nodes.new('ShaderNodeSeparateXYZ'); nd.links.new(mpd.outputs[0], sepd.inputs[0]); rampa = nd.nodes.new('ShaderNodeValToRGB'); nd.links.new(sepd.outputs['Z'], rampa.inputs[0])
rampa.color_ramp.elements[0].position = 0.02; rampa.color_ramp.elements[0].color = (1.0, 0.50, 0.30, 1); rampa.color_ramp.elements[1].position = 0.9; rampa.color_ramp.elements[1].color = (0.20, 0.24, 0.55, 1)
e2 = rampa.color_ramp.elements.new(0.22); e2.color = (0.80, 0.38, 0.50, 1); e3 = rampa.color_ramp.elements.new(0.5); e3.color = (0.40, 0.30, 0.58, 1)
lumd = nd.nodes.new('ShaderNodeRGBToBW'); nd.links.new(envd.outputs[0], lumd.inputs[0]); mlt = nd.nodes.new('ShaderNodeMixRGB'); mlt.blend_type = 'MULTIPLY'; mlt.inputs[0].default_value = 1.0; nd.links.new(lumd.outputs[0], mlt.inputs[1]); nd.links.new(rampa.outputs[0], mlt.inputs[2])
mask = nd.nodes.new('ShaderNodeMapRange'); mask.inputs['From Min'].default_value = 0.02; mask.inputs['From Max'].default_value = 0.10; mask.clamp = True; nd.links.new(sepd.outputs['Z'], mask.inputs['Value'])
fm = nd.nodes.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; fm.inputs[1].default_value = 0.88; nd.links.new(mask.outputs[0], fm.inputs[0]); mzx = nd.nodes.new('ShaderNodeMixRGB'); nd.links.new(fm.outputs[0], mzx.inputs[0]); nd.links.new(envd.outputs[0], mzx.inputs[1]); nd.links.new(mlt.outputs[0], mzx.inputs[2]); nd.links.new(mzx.outputs[0], emd.inputs[0]); nd.links.new(emd.outputs[0], od.inputs[0]); domo.data.materials.append(md)
# asfalto del circuito (el mismo de las otras producciones, más oscuro); en «recta» el asfalto CORRE bajo los autos (toma rodante)
def piso():
    m, nt_, out_ = mat('S_piso'); b_ = nt_.nodes.new('ShaderNodeBsdfPrincipled'); nt_.links.new(b_.outputs[0], out_.inputs[0])
    d_, mp_ = img(nt_, f'{AS}/tex/asphalt_04/diff.jpg', False, 0.30); r_, _ = img(nt_, f'{AS}/tex/asphalt_04/rough.jpg', True, 0.30); n_, _ = img(nt_, f'{AS}/tex/asphalt_04/nor.jpg', True, 0.30)
    for tn in (r_, n_): nt_.links.new(mp_.outputs[0], tn.inputs['Vector'])
    ml = nt_.nodes.new('ShaderNodeMixRGB'); ml.blend_type = 'MULTIPLY'; ml.inputs[0].default_value = 1.0; ml.inputs[2].default_value = (0.55, 0.55, 0.58, 1); nt_.links.new(d_.outputs['Color'], ml.inputs[1]); nt_.links.new(ml.outputs[0], b_.inputs['Base Color'])
    nt_.links.new(r_.outputs['Color'], b_.inputs['Roughness']); nm_ = nt_.nodes.new('ShaderNodeNormalMap'); nm_.inputs['Strength'].default_value = 0.6; nt_.links.new(n_.outputs['Color'], nm_.inputs['Color']); nt_.links.new(nm_.outputs[0], b_.inputs['Normal']); return m, mp_
msu, mapa_piso = piso(); bpy.ops.mesh.primitive_plane_add(size=2 * RC + 2, location=(0, 0, 0)); suelo = bpy.context.object; suelo.name = 'Piso'; suelo.data.materials.append(msu)
if not C['quietos']:                                        # el asfalto corre hacia −Y (los autos «avanzan» hacia +Y): desplazamiento continuo de la textura (linea recta, sin saltos)
    for i in range(0, NF + 1, 5):
        mapa_piso.inputs['Location'].default_value = (0, C['velocidad'] * 0.30 * (i / FPS), 0); mapa_piso.inputs['Location'].keyframe_insert('default_value', frame=i + 1)
if not C['quietos']:                                        # rayas blancas discontinuas entre carriles: pasan hacia atrás a la velocidad real (dan la sensación de velocidad)
    mbl, nbl, obl = mat('S_raya'); bd = nbl.nodes.new('ShaderNodeBsdfDiffuse'); bd.inputs['Color'].default_value = (0.62, 0.62, 0.58, 1); nbl.links.new(bd.outputs[0], obl.inputs[0])
    L = 60.0; P = 12.0
    for xr in (-2.1, 2.1):
        for k in range(int(L / P)):
            bpy.ops.mesh.primitive_plane_add(size=1, location=(xr, 0, 0.004)); d_ = bpy.context.object; d_.scale = (0.14, 3.0, 1); d_.data.materials.append(mbl); d_.visible_shadow = False
            for f in range(1, NF + 2):
                yy = ((k * P - C['velocidad'] * (f - 1) / FPS + L / 2) % L) - L / 2; d_.location = (xr, yy, 0.004); d_.keyframe_insert('location', frame=f)
# líneas de la parrilla (cajas pintadas) delante de cada auto
if C['quietos']:
    mbl, nbl, obl = mat('S_pintura_blanca'); bd = nbl.nodes.new('ShaderNodeBsdfDiffuse'); bd.inputs['Color'].default_value = (0.55, 0.55, 0.52, 1); nbl.links.new(bd.outputs[0], obl.inputs[0])
    for (glb, raiz, rgb, x, y) in C['autos']:
        for (cx_, cy_, sx_, sy_) in ((x, y + 2.9, 2.6, 0.12), (x - 1.25, y + 1.2, 0.1, 3.5), (x + 1.25, y + 1.2, 0.1, 3.5)):
            bpy.ops.mesh.primitive_plane_add(size=1, location=(cx_, cy_, 0.004)); l_ = bpy.context.object; l_.scale = (sx_, sy_, 1); l_.data.materials.append(mbl); l_.visible_shadow = False
# ───────── movimiento de los autos ─────────
def anim_autos():
    for car, ruedas in coches:
        x0, y0 = car.location.x, car.location.y
        for f in range(1, NF + 2):
            t = (f - 1) / FPS
            if C['quietos']:
                d = 0.0 if t <= C['lanza'] else 0.5 * C['acel'] * (t - C['lanza']) ** 2; v = 0.0 if t <= C['lanza'] else C['acel'] * (t - C['lanza'])
                if car is not coches[0][0] and t > C['lanza']: d = 0.5 * C['acel'] * 0.92 * (t - C['lanza']) ** 2        # los demás salen un poco más tarde
                car.location = (x0, y0 + d, car.location.z); car.keyframe_insert('location', frame=f)
                for r in ruedas: r.rotation_euler[0] = d / 0.33; r.keyframe_insert('rotation_euler', index=0, frame=f)
            else:                                                       # toma rodante: el auto se queda (leve vaivén lento) y las ruedas giran
                bal = 0.05 * math.sin(2 * math.pi * t / 5.0 + x0)
                car.location = (x0 + bal, y0, car.location.z); car.keyframe_insert('location', frame=f)
                for r in ruedas: r.rotation_euler[0] = (C['velocidad'] * t) / 0.33; r.keyframe_insert('rotation_euler', index=0, frame=f)
anim_autos()
# ───────── cámara: una sola, posición y mirada por cuadro con smoothstep dentro de cada toma ─────────
bpy.context.preferences.edit.keyframe_new_interpolation_type = 'CONSTANT'          # cámara y panorama: una clave por cuadro, sin interpolar (los cortes entre tomas son secos y sin rastro de desenfoque)
cam_d = bpy.data.cameras.new('Cam'); cam_d.sensor_fit = 'VERTICAL'; cam_d.clip_start = 0.03; cam_d.clip_end = 4000; cam = bpy.data.objects.new('Cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
def lerp(a, b, u): return tuple(a[k] + (b[k] - a[k]) * u for k in range(3))
planos = []
for f in range(1, NF + 2):
    t = (f - 1) / FPS; toma = next((q for q in C['tomas'] if q[0] <= t < q[1]), C['tomas'][-1]); t0, t1, p0, p1, g0, g1, fov = toma; u = S(min(max((t - t0) / (t1 - t0), 0.0), 1.0))
    p = Vector(lerp(p0, p1, u)); g = Vector(lerp(g0, g1, u))
    if C['quietos'] and t > C['lanza'] and toma is C['tomas'][-1]: g = Vector(lerp(g0, g1, S(min((t - C['lanza']) / 3.0, 1.0))))
    d = (g - p).normalized(); q = d.to_track_quat('-Z', 'Y'); cam.matrix_world = Matrix.LocRotScale(p, q, (1, 1, 1))
    cam.location = p; cam.rotation_euler = q.to_euler(); cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    cam_d.angle_y = math.radians(fov); cam_d.keyframe_insert('lens', frame=f)
    camx.outputs[0].default_value = p.x; camy.outputs[0].default_value = p.y; camz.outputs[0].default_value = p.z
    for v_, val in ((camx, p.x), (camy, p.y), (camz, p.z)): v_.outputs[0].keyframe_insert('default_value', frame=f)
    planos.append([round(t, 4), [round(x, 3) for x in p], [round(x, 3) for x in g], fov])
json.dump({'escena': ESC, 'fps': FPS, 'cuadros': NF, 'planos_camara': planos[::15]}, open(SAL.replace('.blend', '.json'), 'w'))
# ───────── render ─────────
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 540, 960, 100, FPS
cy = sc.cycles; cy.device = 'CPU'; cy.samples = 48; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.025; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 8; cy.volume_bounces = 1; cy.seed = 7; cy.glossy_bounces = 6
if hasattr(cy, 'use_light_tree'): cy.use_light_tree = True
r.use_motion_blur = True; r.motion_blur_shutter = 0.4; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = C['expo']
sc.frame_start, sc.frame_end = 1, NF
if not os.environ.get('ONLY_TEST'):
    for im_ in bpy.data.images:
        if im_.source == 'FILE' and not im_.packed_file:
            try: im_.reload(); im_.pack()
            except Exception as e_: print('SIN EMPAQUETAR', im_.name, e_)
bpy.ops.wm.save_as_mainfile(filepath=SAL, compress=True); print('GUARDADO', SAL)
