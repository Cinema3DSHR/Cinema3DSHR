"""Etapa Blender de HILL CLIMB: importa colina.glb (ruta, terreno con valle y río, galería, 6 autos y 2 cámaras, hecho en Godot), pone materiales reales (texturas PBR de Poly Haven, CC0),
cielo HDRI con sol bajo, rocas reales instanciadas (SIN árboles), agua, lámparas de la galería; pinta los autos, faros, luces de freno y llamas de escape (eventos_escape.py).
Uso: /opt/tools/blendenv/bin/python construir_colina.py COLINA.glb COLINA.json ESCENARIO.json ASSETS SALIDA.blend"""
import bpy, sys, json, math, os, random
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eventos_escape import eventos
GLB, JS, ESC, AS, SAL = sys.argv[-5:]
D = json.load(open(JS)); E = json.load(open(ESC)); FPS = D['fps']; NF = D['cuadros']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)
def AF(i): return i * 0.8
# ───────── materiales ─────────
def mat(nombre): m = bpy.data.materials.new(nombre); m.use_nodes = True; m.node_tree.nodes.clear(); return m, m.node_tree, m.node_tree.nodes.new('ShaderNodeOutputMaterial')
def img(nt, ruta, no_color=False, caja=False, esc=1.0, uv=False):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(ruta); t.image.colorspace_settings.name = 'Non-Color' if no_color else 'sRGB'
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (esc, esc, esc)
    nt.links.new(tc.outputs['UV' if uv else 'Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], t.inputs['Vector'])
    if caja and not uv: t.projection = 'BOX'; t.projection_blend = 0.25
    t.interpolation = 'Smart'; return t
def pbr(nt, carpeta, esc, caja=False, uv=False):
    return img(nt, f'{AS}/tex/{carpeta}/diff.jpg', False, caja, esc, uv), img(nt, f'{AS}/tex/{carpeta}/rough.jpg', True, caja, esc, uv), img(nt, f'{AS}/tex/{carpeta}/nor.jpg', True, caja, esc, uv)
def normal(nt, tex, fuerza=1.0):
    n = nt.nodes.new('ShaderNodeNormalMap'); n.inputs['Strength'].default_value = fuerza; nt.links.new(tex.outputs['Color'], n.inputs['Color']); return n
def ruido(nt, esc, det=6.0, uv=False):
    tc = nt.nodes.new('ShaderNodeTexCoord'); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = esc; n.inputs['Detail'].default_value = det; nt.links.new(tc.outputs['UV' if uv else 'Object'], n.inputs['Vector']); return n
def mat_asfalto():
    m, nt, out = mat('S_asfalto'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], out.inputs[0])
    d, r, n = pbr(nt, 'asphalt_02', 0.55, uv=True); d2, r2, n2 = pbr(nt, 'asphalt_04', 0.38, uv=True)
    vc = nt.nodes.new('ShaderNodeVertexColor'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(vc.outputs['Color'], sp.inputs[0])
    # huellas de las ruedas: dos bandas por carril (lateral normalizado R), más oscuras y pulidas
    def banda(centro, ancho):
        a = nt.nodes.new('ShaderNodeMath'); a.operation = 'SUBTRACT'; a.inputs[1].default_value = centro; nt.links.new(sp.outputs['Red'], a.inputs[0]); b_ = nt.nodes.new('ShaderNodeMath'); b_.operation = 'ABSOLUTE'; nt.links.new(a.outputs[0], b_.inputs[0])
        c = nt.nodes.new('ShaderNodeMapRange'); c.inputs['From Min'].default_value = 0.0; c.inputs['From Max'].default_value = ancho; c.inputs['To Min'].default_value = 1.0; c.inputs['To Max'].default_value = 0.0; nt.links.new(b_.outputs[0], c.inputs['Value']); return c
    bandas = [banda(c_, 0.07) for c_ in (0.25, 0.37, 0.63, 0.75)]
    s = bandas[0]
    for q in bandas[1:]:
        ad = nt.nodes.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.use_clamp = True; nt.links.new(s.outputs[0], ad.inputs[0]); nt.links.new(q.outputs[0], ad.inputs[1]); s = ad
    g = ruido(nt, 0.18, 5.0); fis = ruido(nt, 1.3, 8.0)
    pr = nt.nodes.new('ShaderNodeMapRange'); pr.inputs['From Min'].default_value = 0.52; pr.inputs['From Max'].default_value = 0.58; nt.links.new(fis.outputs['Fac'], pr.inputs['Value'])         # grietas
    mz = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(pr.outputs[0], mz.inputs[0]); nt.links.new(d.outputs['Color'], mz.inputs[1]); nt.links.new(d2.outputs['Color'], mz.inputs[2])
    oscu = nt.nodes.new('ShaderNodeMixRGB'); oscu.blend_type = 'MULTIPLY'; oscu.inputs[2].default_value = (0.20, 0.20, 0.22, 1); nt.links.new(s.outputs[0], oscu.inputs[0]); nt.links.new(mz.outputs[0], oscu.inputs[1])
    def borde(desde, hasta):
        c = nt.nodes.new('ShaderNodeMapRange'); c.inputs['From Min'].default_value = desde; c.inputs['From Max'].default_value = hasta; c.inputs['To Min'].default_value = 1.0; c.inputs['To Max'].default_value = 0.0; nt.links.new(sp.outputs['Red'], c.inputs['Value']); return c
    e1 = borde(0.0, 0.16); e2 = nt.nodes.new('ShaderNodeMapRange'); e2.inputs['From Min'].default_value = 0.84; e2.inputs['From Max'].default_value = 1.0; e2.inputs['To Min'].default_value = 0.0; e2.inputs['To Max'].default_value = 1.0; nt.links.new(sp.outputs['Red'], e2.inputs['Value'])
    ea = nt.nodes.new('ShaderNodeMath'); ea.operation = 'ADD'; ea.use_clamp = True; nt.links.new(e1.outputs[0], ea.inputs[0]); nt.links.new(e2.outputs[0], ea.inputs[1])
    irr = ruido(nt, 0.6, 6.0); eb = nt.nodes.new('ShaderNodeMath'); eb.operation = 'MULTIPLY'; nt.links.new(ea.outputs[0], eb.inputs[0]); nt.links.new(irr.outputs['Fac'], eb.inputs[1])
    pol = nt.nodes.new('ShaderNodeMixRGB'); pol.inputs[2].default_value = (0.30, 0.24, 0.17, 1); nt.links.new(eb.outputs[0], pol.inputs[0]); nt.links.new(oscu.outputs[0], pol.inputs[1])
    par = nt.nodes.new('ShaderNodeMixRGB'); par.blend_type = 'MULTIPLY'; par.inputs[0].default_value = 0.5; nt.links.new(g.outputs['Color'], par.inputs[2]); nt.links.new(pol.outputs[0], par.inputs[1])
    nt.links.new(par.outputs[0], b.inputs['Base Color']); gain = nt.nodes.new('ShaderNodeMath'); gain.operation = 'MULTIPLY'; gain.inputs[1].default_value = 0.8; nt.links.new(r.outputs['Color'], gain.inputs[0])
    rr = nt.nodes.new('ShaderNodeMath'); rr.operation = 'SUBTRACT'; nt.links.new(gain.outputs[0], rr.inputs[0]); k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 0.35; nt.links.new(s.outputs[0], k.inputs[0]); nt.links.new(k.outputs[0], rr.inputs[1]); nt.links.new(rr.outputs[0], b.inputs['Roughness'])
    nt.links.new(normal(nt, n, 0.7).outputs[0], b.inputs['Normal']); return m
def mat_terreno():
    m, nt, out = mat('S_terreno'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], out.inputs[0])
    rd, rr, rn = pbr(nt, 'cliff_side', 0.16, True); gd, gr, gn = pbr(nt, 'aerial_grass_rock', 0.12, True); dd, dr, dn = pbr(nt, 'dirt', 0.35, True)
    ge = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(ge.outputs['Normal'], sp.inputs[0])
    pend = nt.nodes.new('ShaderNodeMapRange'); pend.inputs['From Min'].default_value = 0.62; pend.inputs['From Max'].default_value = 0.82; nt.links.new(sp.outputs['Z'], pend.inputs['Value'])                       # roca en lo empinado, pasto en lo suave
    vc = nt.nodes.new('ShaderNodeVertexColor'); sv = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(vc.outputs['Color'], sv.inputs[0])
    cerca = nt.nodes.new('ShaderNodeMapRange'); cerca.inputs['From Min'].default_value = 0.025; cerca.inputs['From Max'].default_value = 0.05; cerca.inputs['To Min'].default_value = 1.0; cerca.inputs['To Max'].default_value = 0.0; nt.links.new(sv.outputs['Green'], cerca.inputs['Value'])         # tierra pegada a la ruta
    ru = ruido(nt, 0.09, 6.0); mixn = nt.nodes.new('ShaderNodeMath'); mixn.operation = 'ADD'; nt.links.new(pend.outputs[0], mixn.inputs[0]); nt.links.new(ru.outputs['Fac'], mixn.inputs[1]); mixn.use_clamp = True
    adj = nt.nodes.new('ShaderNodeMath'); adj.operation = 'SUBTRACT'; adj.inputs[1].default_value = 0.35; adj.use_clamp = True; nt.links.new(mixn.outputs[0], adj.inputs[0])
    c1 = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(adj.outputs[0], c1.inputs[0]); nt.links.new(gd.outputs['Color'], c1.inputs[1]); nt.links.new(rd.outputs['Color'], c1.inputs[2])
    c2 = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(cerca.outputs[0], c2.inputs[0]); nt.links.new(c1.outputs[0], c2.inputs[1]); nt.links.new(dd.outputs['Color'], c2.inputs[2])
    nt.links.new(c2.outputs[0], b.inputs['Base Color'])
    r1 = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(adj.outputs[0], r1.inputs[0]); nt.links.new(gr.outputs['Color'], r1.inputs[1]); nt.links.new(rr.outputs['Color'], r1.inputs[2]); nt.links.new(r1.outputs[0], b.inputs['Roughness'])
    n1 = nt.nodes.new('ShaderNodeMixRGB'); nt.links.new(adj.outputs[0], n1.inputs[0]); nt.links.new(gn.outputs['Color'], n1.inputs[1]); nt.links.new(rn.outputs['Color'], n1.inputs[2]); nt.links.new(normal(nt, n1, 1.0).outputs[0], b.inputs['Normal'])
    # terreno de muy lejos: más oscuro y azulado
    return m
def mat_banquina():
    m, nt, out = mat('S_banquina'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], out.inputs[0]); d, r, n = pbr(nt, 'gravel_stones', 0.7, uv=True)
    nt.links.new(d.outputs['Color'], b.inputs['Base Color']); nt.links.new(r.outputs['Color'], b.inputs['Roughness']); nt.links.new(normal(nt, n, 1.0).outputs[0], b.inputs['Normal']); return m
def mat_pintura(nombre, color, desgaste):
    m, nt, out = mat(nombre); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = color; b.inputs['Roughness'].default_value = 0.65
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mz = nt.nodes.new('ShaderNodeMixShader'); g = ruido(nt, 7.0, 8.0, uv=False)
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.40 + 0.0; mr.inputs['From Max'].default_value = 0.55; mr.inputs['To Min'].default_value = 0.0; mr.inputs['To Max'].default_value = 1.0; nt.links.new(g.outputs['Fac'], mr.inputs['Value'])
    k = nt.nodes.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = desgaste; nt.links.new(mr.outputs[0], k.inputs[0]); nt.links.new(k.outputs[0], mz.inputs[0]); nt.links.new(b.outputs[0], mz.inputs[1]); nt.links.new(tr.outputs[0], mz.inputs[2]); nt.links.new(mz.outputs[0], out.inputs[0]); return m
def mat_metal(nombre, color, rug, metal=0.9):
    m, nt, out = mat(nombre); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = color; b.inputs['Roughness'].default_value = rug; b.inputs['Metallic'].default_value = metal; nt.links.new(b.outputs[0], out.inputs[0]); return m
def mat_simple(nombre, color, rug=0.6, emis=0.0):
    m, nt, out = mat(nombre)
    if emis > 0: e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = color; e.inputs['Strength'].default_value = emis; nt.links.new(e.outputs[0], out.inputs[0])
    else: b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = color; b.inputs['Roughness'].default_value = rug; nt.links.new(b.outputs[0], out.inputs[0])
    return m
def mat_agua():
    m, nt, out = mat('S_agua'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (0.03, 0.12, 0.15, 1); b.inputs['Roughness'].default_value = 0.05; b.inputs['IOR'].default_value = 1.33
    b.inputs['Metallic'].default_value = 0.0; ru = ruido(nt, 0.35, 5.0); bm = nt.nodes.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.12; nt.links.new(ru.outputs['Fac'], bm.inputs['Height']); nt.links.new(bm.outputs[0], b.inputs['Normal']); nt.links.new(b.outputs[0], out.inputs[0]); return m
def mat_concreto():
    m, nt, out = mat('S_hormigon'); b = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0], out.inputs[0]); d, r, n = pbr(nt, 'concrete', 0.30, caja=True)
    nt.links.new(d.outputs['Color'], b.inputs['Base Color']); nt.links.new(r.outputs['Color'], b.inputs['Roughness']); nt.links.new(normal(nt, n, 0.8).outputs[0], b.inputs['Normal']); return m
MAT = {'agua': mat_agua(), 'hormigon': mat_concreto(), 'asfalto': mat_asfalto(), 'terreno': mat_terreno(), 'banquina': mat_banquina(), 'linea_blanca': mat_pintura('S_blanca', (0.78, 0.78, 0.75, 1), 0.85), 'linea_amarilla': mat_pintura('S_amarilla', (0.75, 0.55, 0.03, 1), 0.85),
       'guardarriel': mat_metal('S_guard', (0.55, 0.57, 0.6, 1), 0.38), 'poste': mat_metal('S_poste', (0.22, 0.22, 0.23, 1), 0.6, 0.6), 'delineador': mat_simple('S_delin', (0.85, 0.85, 0.82, 1), 0.4),
       'montana_lejana': mat_simple('S_montana', (0.16, 0.17, 0.2, 1), 1.0)}
for o in bpy.data.objects:
    if o.type == 'MESH' and o.parent and o.parent.name == 'Ruta' and o.data.materials and o.data.materials[0] and o.data.materials[0].name in MAT: o.data.materials[0] = MAT[o.data.materials[0].name]
# ───────── árboles y rocas reales (Poly Haven, CC0) instanciados ─────────
def cargar_modelo(nombre, reduccion):
    antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{AS}/models/{nombre}/{nombre}.gltf'); nuevos = [o for o in bpy.data.objects if o not in antes]
    col = bpy.data.collections.new('MOD_' + nombre); sc.collection.children.link(col)
    for o in nuevos:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
        if o.type == 'MESH' and len(o.data.polygons) > 60000:
            md = o.modifiers.new('red', 'DECIMATE'); md.ratio = reduccion(len(o.data.polygons)); bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='red')
    bpy.context.view_layer.layer_collection.children[col.name].exclude = True            # la fuente no se dibuja, sus instancias sí
    # no se renderiza la colección «fuente»; sí las instancias
    return col
arbol = cargar_modelo('fir_sapling_medium', lambda n: min(1.0, 90000.0 / n)); roca = cargar_modelo('boulder_01', lambda n: 1.0)
print('tris roca', sum(len(o.data.polygons) for o in roca.objects if o.type == 'MESH'))
def instanciar(col, datos, nombre, tam):
    cont = bpy.data.collections.new(nombre); sc.collection.children.link(cont)
    for k, d in enumerate(datos):
        x, y, z, esc, rot = d[0], d[1], d[2], d[3], d[4]
        em = bpy.data.objects.new(f'{nombre}_{k}', None); em.instance_type = 'COLLECTION'; em.instance_collection = col; em.location = (x, -z, y); em.rotation_euler = (0, 0, rot); s = esc * tam; em.scale = (s, s, s); cont.objects.link(em)
# limpieza: nada a menos de 9 m (árboles, según el tamaño de la copa) o 5 m (rocas) de cualquier auto en ningún momento (muestreo cada 6 cuadros)
carros = [o for o in bpy.data.objects if o.name.startswith('Auto_') and o.parent is not None and o.parent.name == 'Colina']
trayec = []
for i in range(0, NF, 6):
    sc.frame_set(int(math.floor(AF(i))), subframe=AF(i) - math.floor(AF(i)))
    for c_ in carros: trayec.append((c_.matrix_world.translation.x, c_.matrix_world.translation.y))
T_ = np.array(trayec)
def libres(datos, base, k):
    ok = []
    for d in datos:
        p = np.array([d[0], -d[2]]); dmin = float(np.min(np.hypot(T_[:, 0] - p[0], T_[:, 1] - p[1])))
        if dmin >= base + k * d[3]: ok.append(d)
    return ok
# nada cerca de la calzada: se mide contra TODOS los vértices del asfalto (no sólo contra los autos)
_cz = [o for o in bpy.data.objects if o.name.startswith('Calzada') and o.type == 'MESH'][0]; _M = _cz.matrix_world
RV = np.array([((_M @ v.co).x, (_M @ v.co).y) for v in _cz.data.vertices])
def lejos_ruta(datos, base, k):
    ok = []
    for d in datos:
        p = np.array([d[0], -d[2]]); dm = float(np.min(np.hypot(RV[:, 0] - p[0], RV[:, 1] - p[1])))
        if dm >= base + k * d[3]: ok.append(d)
    return ok
random.Random(5).shuffle(E['rocas']); E['rocas'] = E['rocas'][:5000]
r0 = len(E['rocas']); E['rocas'] = lejos_ruta(libres(E['rocas'], 5.0, 1.0), 3.5, 0.6)
print('rocas quitadas:', r0 - len(E['rocas']), 'quedan', len(E['rocas']))
sc.frame_set(1)
instanciar(roca, E['rocas'], 'Rocas', 1.0); instanciar(arbol, E['arboles'], 'Arboles', 3.6)       # árboles sólo en el valle (≥ 90 m por debajo de la ruta)
# lámparas de la galería: esfera emisiva + luz puntual
ml_, nl_, ol_ = mat('S_lampara'); el_ = nl_.nodes.new('ShaderNodeEmission'); el_.inputs['Color'].default_value = (1.0, 0.82, 0.55, 1); el_.inputs['Strength'].default_value = 60.0; nl_.links.new(el_.outputs[0], ol_.inputs[0])
for k, (lx, ly, lz) in enumerate(E.get('lamparas', [])):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.16, location=(lx, -lz, ly)); o_ = bpy.context.object; o_.name = f'Lampara_{k}'; o_.data.materials.append(ml_); o_.visible_shadow = False
    l_ = bpy.data.lights.new(f'LGal_{k}', 'POINT'); l_.energy = 420.0; l_.color = (1.0, 0.8, 0.55); l_.shadow_soft_size = 0.3; lo_ = bpy.data.objects.new(l_.name, l_); sc.collection.objects.link(lo_); lo_.location = (lx, -lz, ly - 0.2)
# ───────── cielo con sol (HDRI) ─────────
w = bpy.data.worlds.new('Atardecer'); w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); env = nt.nodes.new('ShaderNodeTexEnvironment'); hdr = bpy.data.images.load(f'{AS}/hdri/qwantani_sunset_puresky_2k.hdr'); env.image = hdr
nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0]); bg.inputs[1].default_value = 1.0
px = np.empty(len(hdr.pixels), dtype=np.float32); hdr.pixels.foreach_get(px); px = px.reshape(hdr.size[1], hdr.size[0], 4); lum = px[..., :3].sum(axis=2); iy, ix = np.unravel_index(np.argmax(lum), lum.shape)
az_sol = (ix / hdr.size[0]) * 2 * math.pi - math.pi; el_sol = (0.5 - iy / hdr.size[1]) * math.pi; print('sol del HDRI: azimut %.1f° elevación %.1f°' % (math.degrees(az_sol), math.degrees(el_sol)))
sc.world = w
az_img = math.pi - 2 * math.pi * ix / hdr.size[0]          # acimut (Blender) del sol dentro de la imagen del cielo
# el sol SIGUE el rumbo del pelotón: siempre adelante a la derecha (sobre el valle), bajo y dorado → el valle y el río quedan iluminados y el sol se ve en el horizonte
sl_ = bpy.data.lights.new('Sol', 'SUN'); sl_.energy = float(os.environ.get('SOL', '4.2')); sl_.color = (1.0, 0.64, 0.36); sl_.angle = math.radians(0.9); so_ = bpy.data.objects.new('Sol', sl_); sc.collection.objects.link(so_); so_.rotation_mode = 'QUATERNION'
lider_ = bpy.data.objects['Auto_L1']; prev_az = None; EL_SOL = math.radians(float(os.environ.get('ELEV_SOL', '9')))
for i in range(0, NF, 6):
    f = AF(i); sc.frame_set(int(math.floor(f)), subframe=f - math.floor(f)); fw = lider_.matrix_world.to_3x3() @ Vector((0, -1, 0)); phi = math.atan2(fw.y, fw.x)
    az_t = phi - math.radians(float(os.environ.get('AZ_SOL', '52')))
    if prev_az is not None: az_t = prev_az + math.atan2(math.sin(az_t - prev_az), math.cos(az_t - prev_az))        # continuo (sin saltos de ±360°)
    prev_az = az_t; d = Vector((math.cos(EL_SOL) * math.cos(az_t), math.cos(EL_SOL) * math.sin(az_t), math.sin(EL_SOL)))
    so_.rotation_quaternion = (-d).to_track_quat('-Z', 'Y'); so_.keyframe_insert('rotation_quaternion', frame=f)
    mp.inputs['Rotation'].default_value = (0, 0, az_img - az_t); mp.inputs['Rotation'].keyframe_insert('default_value', frame=f)
sc.frame_set(1)
# (sin volumen de mundo: se extiende al infinito y apaga el cielo; la bruma de la distancia se logra con el color de las montañas lejanas)
# bruma: volumen acotado (no infinito, que apagaba el cielo) → perspectiva atmosférica y montañas lejanas azuladas
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1600, 2150, 150)); br = bpy.context.object; br.name = 'Bruma'; br.scale = (16000, 16000, 2600); br.visible_shadow = False
mb, nb, ob = mat('S_bruma'); vs = nb.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = (0.78, 0.85, 1.0, 1); vs.inputs['Density'].default_value = float(os.environ.get('BRUMA', '0.00011')); vs.inputs['Anisotropy'].default_value = 0.55
nb.links.new(vs.outputs[0], ob.inputs['Volume']); br.data.materials.append(mb)
# ───────── autos ─────────
MODELO = {c['id']: c['modelo'] for c in D['flota']}
MATS_MODELO = {'bullet': ('Global_Coloured', 'vehiclegeneric256', 'vehiclegrunge256'), 'elegy': ('remap', 'Color_CCCCCC', 'shared_car_chassis_d'), 'sabre': ('Global_Coloured', 'White1_diff', 'Global_Coloured_19', 'Global_Coloured_'), 'alpha': ('remap', 'coloured', 'remap2')}
COLOR = {'L1': (1.0, 0.04, 0.06, 1), 'L2': (0.03, 0.20, 1.0, 1), 'L3': (1.0, 0.85, 0.03, 1), 'L4': (1.0, 0.30, 0.02, 1), 'L5': (0.0, 0.62, 0.55, 1), 'CH': (0.30, 0.05, 0.62, 1)}
PINT = {i: (MATS_MODELO[MODELO[i]], COLOR[i]) for i in MODELO}
def anc(o):
    r = []
    while o.parent: o = o.parent; r.append(o)
    return r
def hijos(id_): return [o for o in bpy.data.objects if o.type == 'MESH' and ('Auto_' + id_) in [p.name for p in anc(o)]]
def tintar(mat_, color, metal=0.45, rough=0.22, coat=1.0):
    if not mat_ or not mat_.use_nodes: return
    nt_ = mat_.node_tree; b = next((n for n in nt_.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b: return
    lk = next((l for l in nt_.links if l.to_node == b and l.to_socket.name == 'Base Color'), None)
    if lk:
        src = lk.from_socket; bw = nt_.nodes.new('ShaderNodeRGBToBW'); nt_.links.new(src, bw.inputs[0]); nt_.links.remove(lk); src = bw.outputs[0]; mx = nt_.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0; mx.inputs[2].default_value = (color[0] * 1.5, color[1] * 1.5, color[2] * 1.5, 1.0); nt_.links.new(src, mx.inputs[1]); nt_.links.new(mx.outputs[0], b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = color
    b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.025
for id_, (nombres, color) in PINT.items():
    copias = {}
    for o in hijos(id_):
        o.data = o.data.copy()                                   # malla propia de este auto
        for k_, m in enumerate(o.data.materials):
            if not m: continue
            if m.name not in copias: copias[m.name] = m.copy(); copias[m.name]['orig'] = m.name.split('.0')[0]
            o.data.materials[k_] = copias[m.name]
        for m in o.data.materials:
            if m and (m['orig'] in nombres or m['orig'].rstrip('0123456789') in nombres): tintar(m, color)
# ruedas doradas (líder): llanta por radio al eje
for o in hijos('L2'):
    if o.name.startswith('Malla_'):
        radio = max(math.hypot(v.co.y, v.co.z) for v in o.data.vertices); m, nt_, out_ = mat('S_rueda_' + o.name); b = nt_.nodes.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (0.9, 0.62, 0.12, 1); b.inputs['Metallic'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.2
        tc_ = nt_.nodes.new('ShaderNodeTexCoord'); sp_ = nt_.nodes.new('ShaderNodeSeparateXYZ'); nt_.links.new(tc_.outputs['Object'], sp_.inputs[0]); ya = nt_.nodes.new('ShaderNodeMath'); ya.operation = 'MULTIPLY'; nt_.links.new(sp_.outputs['Y'], ya.inputs[0]); nt_.links.new(sp_.outputs['Y'], ya.inputs[1])
        za = nt_.nodes.new('ShaderNodeMath'); za.operation = 'MULTIPLY'; nt_.links.new(sp_.outputs['Z'], za.inputs[0]); nt_.links.new(sp_.outputs['Z'], za.inputs[1]); su = nt_.nodes.new('ShaderNodeMath'); su.operation = 'ADD'; nt_.links.new(ya.outputs[0], su.inputs[0]); nt_.links.new(za.outputs[0], su.inputs[1])
        rs = nt_.nodes.new('ShaderNodeMath'); rs.operation = 'SQRT'; nt_.links.new(su.outputs[0], rs.inputs[0]); ls = nt_.nodes.new('ShaderNodeMath'); ls.operation = 'LESS_THAN'; ls.inputs[1].default_value = radio * 0.70; nt_.links.new(rs.outputs[0], ls.inputs[0])
        g = nt_.nodes.new('ShaderNodeBsdfPrincipled'); g.inputs['Base Color'].default_value = (0.012, 0.012, 0.012, 1); g.inputs['Roughness'].default_value = 0.85; mz = nt_.nodes.new('ShaderNodeMixShader'); nt_.links.new(ls.outputs[0], mz.inputs[0]); nt_.links.new(g.outputs[0], mz.inputs[1]); nt_.links.new(b.outputs[0], mz.inputs[2]); nt_.links.new(mz.outputs[0], out_.inputs[0]); o.data.materials.clear(); o.data.materials.append(m)
for o in hijos('CH'):
    if o.name in ('glass', 'door_glassrf', 'door_lfglass'): o.visible_camera = False
# faros (encendidos) y luces de freno, llamas de escape
def spot(nombre, padre, loc, energia, tam, mezcla, color=(1.0, 0.9, 0.75), pitch=2.0):
    l = bpy.data.lights.new(nombre, 'SPOT'); l.energy = energia; l.spot_size = math.radians(tam); l.spot_blend = mezcla; l.color = color; l.shadow_soft_size = 0.08
    o = bpy.data.objects.new(nombre, l); sc.collection.objects.link(o); o.parent = padre; o.location = loc; o.rotation_euler = (math.radians(-90 + pitch), 0, 0); return o
ESCAPE_M = {'bullet': [(0.30, 0.82), (-0.30, 0.82)], 'elegy': [(0.30, 0.42), (-0.30, 0.42)], 'sabre': [(0.55, 0.36), (-0.55, 0.36)], 'alpha': [(0.8, 0.30), (-0.8, 0.30)]}; ESCAPE = {i: ESCAPE_M[MODELO[i]] for i in MODELO}
FLO = {c['id']: c for c in D['flota']}; SEMILLA = {'L1': 3, 'L2': 5, 'L3': 7, 'L4': 11, 'L5': 13, 'CH': 9}; PROB = {'L1': 1.0, 'L2': 0.9, 'L3': 0.8, 'L4': 0.9, 'L5': 0.8, 'CH': 0.7}
for id_, car in ((i, bpy.data.objects['Auto_' + i]) for i in FLO):
    meta = FLO[id_]['meta']; datos = FLO[id_]['datos']; fy = -(abs(meta['frente_y']) - 0.22); w_ = meta['ancho'] * 0.27; zl = 0.60; ty = abs(meta['atras_y'])
    # FAROS REALES: la luz sale de la óptica del propio modelo (se enciende su material y los reflectores se ubican en su posición); luz baja y suave (es de día, atardecer)
    inv = car.matrix_world.inverted(); pts_i = []; pts_d = []; LUCES = ('vehiclelights128', 'light', 'leftflash', 'rightflash')
    for o_ in hijos(id_):
        idx_ = [k_ for k_, m_ in enumerate(o_.data.materials) if m_ and any(m_.get('orig', m_.name).lower().split('.')[0].startswith(s_) for s_ in LUCES)]
        if not idx_: continue
        for m_ in o_.data.materials:
            if m_ and any(m_.get('orig', m_.name).lower().split('.')[0].startswith(s_) for s_ in LUCES) and m_.use_nodes:
                b_ = next((n_ for n_ in m_.node_tree.nodes if n_.type == 'BSDF_PRINCIPLED'), None)
                if b_:
                    lk_ = next((l_ for l_ in m_.node_tree.links if l_.to_node == b_ and l_.to_socket.name == 'Base Color'), None)
                    if lk_: m_.node_tree.links.new(lk_.from_socket, b_.inputs['Emission Color'])
                    else: b_.inputs['Emission Color'].default_value = (1.0, 0.95, 0.82, 1)
                    b_.inputs['Emission Strength'].default_value = 1.4
        M_ = o_.matrix_world
        for p_ in o_.data.polygons:
            if p_.material_index in idx_:
                q_ = inv @ (M_ @ Vector(p_.center))
                if q_.y < -0.55 * abs(meta['frente_y']): (pts_i if q_.x > 0 else pts_d).append(q_)
    def centro_(pts, signo):
        if len(pts) < 10: return Vector((signo * w_, fy, zl))
        c_ = sum(pts, Vector()) / len(pts); ymin = min(p_.y for p_ in pts); return Vector((c_.x, ymin - 0.03, c_.z))
    pi_ = centro_(pts_i, 1); pd_ = centro_(pts_d, -1); print('faros', id_, 'izq', tuple(round(a, 2) for a in pi_), 'der', tuple(round(a, 2) for a in pd_), len(pts_i), len(pts_d))
    spot('Faro_' + id_ + '_I', car, tuple(pi_), 90.0, 62.0, 0.9); spot('Faro_' + id_ + '_D', car, tuple(pd_), 90.0, 62.0, 0.9)
    m, nt_, out_ = mat('S_freno_' + id_); em = nt_.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.02, 0.01, 1); nt_.links.new(em.outputs[0], out_.inputs[0]); luces = []
    for sg in (1, -1):
        bpy.ops.mesh.primitive_cube_add(size=1.0); b = bpy.context.object; b.name = f'Freno_{id_}_{sg}'; b.parent = car; b.location = (sg * meta['ancho'] * 0.30, ty - 0.06, 0.66 if id_ != 'L3' else 0.78); b.scale = (0.30, 0.025, 0.045); b.data.materials.append(m)
        l = bpy.data.lights.new(f'LFreno_{id_}_{sg}', 'POINT'); l.color = (1.0, 0.04, 0.02); l.shadow_soft_size = 0.12; lo = bpy.data.objects.new(l.name, l); sc.collection.objects.link(lo); lo.parent = car; lo.location = b.location + Vector((0, 0.15, 0)); luces.append(l)
    fr = datos['freno']
    for i in range(NF):
        f = AF(i); em.inputs['Strength'].default_value = 4.0 + 150.0 * fr[i]; em.inputs['Strength'].keyframe_insert('default_value', frame=f)
        for l in luces: l.energy = 6.0 + 110.0 * fr[i]; l.keyframe_insert('energy', frame=f)
    # llamas del escape: dos conos emisivos + luz; sincronizadas con los petardeos de audio_noche/sierra
    evs = eventos(datos, FPS, SEMILLA[id_], PROB[id_]); mfl, ntf, outf = mat('S_llama_' + id_); ef = ntf.nodes.new('ShaderNodeEmission'); ef.inputs['Color'].default_value = (1.0, 0.45, 0.08, 1); ef.inputs['Strength'].default_value = 60.0; ntf.links.new(ef.outputs[0], outf.inputs[0])
    for (px_, pz_) in ESCAPE[id_]:
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.09, radius2=0.0, depth=1.0, location=(0, 0, 0)); c = bpy.context.object; c.name = f'Llama_{id_}_{px_:.2f}'; c.data.materials.append(mfl); c.parent = car; c.rotation_euler = (math.radians(-90), 0, 0)      # apunta hacia atrás (+Y)
        c.rotation_euler = (math.radians(90), 0, 0); c.location = (px_, ty + 0.02, pz_); c.scale = (0, 0, 0); c.visible_shadow = False
        lf = bpy.data.lights.new('LLama_' + c.name, 'POINT'); lf.color = (1.0, 0.5, 0.15); lf.energy = 0.0; lo = bpy.data.objects.new(lf.name, lf); sc.collection.objects.link(lo); lo.parent = car; lo.location = (px_, ty + 0.5, pz_)
        c.keyframe_insert('scale', frame=0); lf.keyframe_insert('energy', frame=0)
        for (te, inten) in evs:
            f0 = AF(round(te * FPS)); L_ = 0.5 + 1.4 * inten
            c.scale = (0, 0, 0); c.keyframe_insert('scale', frame=f0 - 0.8); c.scale = (inten * 1.2, inten * 1.2, L_); c.keyframe_insert('scale', frame=f0); c.scale = (inten * 0.8, inten * 0.8, L_ * 0.7); c.keyframe_insert('scale', frame=f0 + 0.8); c.scale = (0, 0, 0); c.keyframe_insert('scale', frame=f0 + 1.6)
            lf.energy = 0.0; lf.keyframe_insert('energy', frame=f0 - 0.8); lf.energy = 900.0 * inten; lf.keyframe_insert('energy', frame=f0); lf.energy = 0.0; lf.keyframe_insert('energy', frame=f0 + 1.6)
# cámaras
FOV = {'capot': 72.0, 'atras': 78.0}
for k, v in FOV.items():
    o = bpy.data.objects.get('Cam_' + k)
    if o: o.data.sensor_fit = 'VERTICAL'; o.data.angle_y = math.radians(v); o.data.clip_start = 0.08; o.data.clip_end = 20000
sc.camera = bpy.data.objects['Cam_capot']
r = sc.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = 540, 960, 100, 30
cy = sc.cycles; cy.device = 'CPU'; cy.samples = 32; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.04; cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.max_bounces = 5; cy.seed = 31
if hasattr(cy, 'use_light_tree'): cy.use_light_tree = True
r.use_motion_blur = True; r.motion_blur_shutter = 0.5; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = 0.0
sc.frame_start, sc.frame_end = 1, int(NF * 0.8) + 1
for im_ in bpy.data.images:
    if im_.source == 'FILE' and not im_.packed_file:
        try: im_.reload(); im_.pack()
        except Exception as e_: print('SIN EMPAQUETAR', im_.name, e_)          # el BLEND queda autónomo (texturas y HDRI adentro)
bpy.ops.wm.save_as_mainfile(filepath=SAL, compress=True); print('GUARDADO', SAL)
