"""Prepara un auto de GTA (GLB con ruedas «Wheel FL/FR/RL/RR» y piezas sueltas) para la pista: quita duplicados, centra el pivote de cada rueda
(Rueda_XX > Giro_XX > malla), da vuelta las ruedas de la derecha si no están espejadas, deja la raíz «Auto» en el suelo entre ejes (frente = +Z de glTF)
y escribe un JSON con medidas. Uso: /opt/tools/blendenv/bin/python preparar_auto.py ENTRADA.glb SALIDA.glb [QUITAR1,QUITAR2,...]"""
import bpy, sys, json, mathutils
from mathutils import Vector, Matrix
SRC, DST = sys.argv[-3], sys.argv[-2]
QUITAR = []
if DST.endswith('.glb') and SRC.endswith('.glb'): pass
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[-3:]
SRC, DST = args[0], args[1]; QUITAR = args[2].split(',') if len(args) > 2 and args[2] else []
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(bpy.data.objects):
    base = o.name
    if base in QUITAR or base in ('Danos', 'bump_front_dam', 'bump_rear_dam'): bpy.data.objects.remove(o, do_unlink=True)
for o in list(bpy.data.objects):
    if o.type == 'MESH' and len(o.data.polygons) <= 12 and o.name not in ('Wheel FL', 'Wheel FR', 'Wheel RL', 'Wheel RR'): bpy.data.objects.remove(o, do_unlink=True)    # piezas ficticias
import os
MOVER = os.environ.get('MOVER', '')            # «pieza:dx:dy:dz,pieza:dx:dy:dz» (metros, ejes de Blender): corrige piezas fuera de lugar (p. ej. puertas del Elegy)
for it in [m for m in MOVER.split(',') if m]:
    nm, dx, dy, dz = it.split(':'); ob = bpy.data.objects.get(nm)
    if ob and ob.type == 'MESH': ob.data.transform(Matrix.Translation(Vector((float(dx), float(dy), float(dz)))))
def bbox(o):
    M = o.matrix_world; pts = [M @ v.co for v in o.data.vertices]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
W = {k: bpy.data.objects['Wheel ' + k] for k in ('FL', 'FR', 'RL', 'RR')}
cen = {k: (lambda b: (b[0] + b[1]) / 2)(bbox(o)) for k, o in W.items()}
rad = {k: (bbox(o)[1].z - bbox(o)[0].z) / 2 for k, o in W.items()}
R = sum(rad.values()) / 4; floor_z = sum(cen[k].z - rad[k] for k in cen) / 4
ejes_y = ((cen['FL'].y + cen['FR'].y) / 2, (cen['RL'].y + cen['RR'].y) / 2); mid_y = (ejes_y[0] + ejes_y[1]) / 2
# desplazar todo para que el origen quede en el suelo, centro de los ejes en x=0 e y=mid_y
off = Vector((0, -mid_y, -floor_z))
for o in bpy.data.objects:
    if o.type == 'MESH': o.data.transform(Matrix.Translation(off))
root = [o for o in bpy.data.objects if o.type == 'EMPTY' and o.parent is None][0]; root.location = (0, 0, 0); root.name = 'Auto'
# ruedas: pivote en el centro, fila giro, orientación de la cara
info = {}
sgn = {}
for k, o in W.items():
    mn, mx = bbox(o); c = (mn + mx) / 2; me = o.data
    vs = [Vector(v.co) for v in me.vertices]; cx = sum(v.x for v in vs) / len(vs) - c.x; sgn[k] = cx
    me.transform(Matrix.Translation(-c)); o.location = (0, 0, 0)
    info[k] = [round(c.x, 4), round(c.y, 4), round(c.z, 4)]
# si el desplazamiento del centroide hacia afuera no coincide entre izquierda y derecha, las ruedas derechas están sin espejar
izq = (sgn['FL'] + sgn['RL']) / 2; der = (sgn['FR'] + sgn['RR']) / 2
dar_vuelta = (izq * der) > 0 and max(abs(izq), abs(der)) > 0.004
print('centroide x-bbox izq %.4f der %.4f -> dar vuelta derechas: %s' % (izq, der, dar_vuelta))
for k, o in W.items():
    rueda = bpy.data.objects.new('Rueda_' + k, None); rueda.empty_display_type = 'PLAIN_AXES'; sc.collection.objects.link(rueda); rueda.parent = root; rueda.location = tuple(info[k])
    giro = bpy.data.objects.new('Giro_' + k, None); sc.collection.objects.link(giro); giro.parent = rueda; giro.location = (0, 0, 0)
    o.parent = giro; o.location = (0, 0, 0); o.name = 'Malla_' + k
    if dar_vuelta and k in ('FR', 'RR'): o.rotation_euler = (0, 0, 3.14159265)
# volante: pivote en su centro, eje de giro = la dirección más fina de la malla (el disco del volante)
if 'movsteer_1' in bpy.data.objects:
    import numpy as np
    vo = bpy.data.objects['movsteer_1']; pts = np.array([list(vo.matrix_world @ v.co) for v in vo.data.vertices]); cen_v = pts.mean(axis=0)
    w_, V_ = np.linalg.eigh(np.cov((pts - cen_v).T)); eje = V_[:, 0]
    if eje[1] > 0: eje = -eje                                  # el eje apunta hacia el conductor (atrás del auto)
    piv = bpy.data.objects.new('Volante', None); sc.collection.objects.link(piv); piv.parent = root; piv.location = tuple(cen_v)
    zq = Vector(eje.tolist()); piv.rotation_mode = 'QUATERNION'; piv.rotation_quaternion = zq.to_track_quat('Z', 'Y')
    me = vo.data; mt = (Matrix.Translation(Vector(cen_v.tolist())) @ piv.rotation_quaternion.to_matrix().to_4x4()).inverted(); me.transform(mt); vo.parent = piv; vo.location = (0, 0, 0)
    info['volante'] = [round(float(x), 4) for x in cen_v]
box = [Vector(), Vector()]
allv = []
for o in bpy.data.objects:
    if o.type == 'MESH' and not o.name.startswith('Malla_'):
        a, b = bbox(o); allv += [a, b]
mn = Vector([min(v[i] for v in allv) for i in range(3)]); mx = Vector([max(v[i] for v in allv) for i in range(3)])
meta = {'ruedas': info, 'radio': round(R, 4), 'largo': round(mx.y - mn.y, 3), 'ancho': round(mx.x - mn.x, 3), 'alto': round(mx.z - mn.z, 3), 'frente_y': round(mn.y, 3), 'atras_y': round(mx.y, 3),
        'distancia_ejes': round(abs(ejes_y[0] - ejes_y[1]), 3), 'trocha': round(abs(cen['FL'].x - cen['FR'].x), 3), 'dar_vuelta_derechas': bool(dar_vuelta)}
json.dump(meta, open(DST.replace('.glb', '.json'), 'w'), indent=1)
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_apply=False, export_yup=True)
print('LISTO', DST, meta)
