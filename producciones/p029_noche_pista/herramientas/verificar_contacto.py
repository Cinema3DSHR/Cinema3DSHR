"""Mide, en la escena ya importada en Blender, la distancia entre el punto más bajo de cada rueda y el suelo (calzada, piano o pasto) cada medio segundo.
Uso: /opt/tools/blendenv/bin/python verificar_contacto.py NOCHE.blend [paso_en_cuadros]"""
import bpy, sys, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[-2] if sys.argv[-1].isdigit() else sys.argv[-1]); sc = bpy.context.scene
paso = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 15
dg = bpy.context.evaluated_depsgraph_get()
suelo = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.split('.')[0] in ('Calzada', 'PianoRojo', 'PianoBlanco', 'Pasto', 'Banquinas')]
def bvh(): 
    dg2 = bpy.context.evaluated_depsgraph_get(); vs = []; ps = []; off = 0
    for o in suelo:
        oe = o.evaluated_get(dg2); me = oe.to_mesh(); M = o.matrix_world
        vs += [M @ v.co for v in me.vertices]; ps += [tuple(p.vertices[i] + off for i in range(3)) for p in me.polygons if len(p.vertices) == 3]; off += len(me.vertices); oe.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps)
T = bvh()
ruedas = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Malla_')]
peor = {}; flota = []; hunde = []
for i in range(0, int(sc.frame_end / 0.8), paso):
    fa = i * 0.8; sc.frame_set(int(math.floor(fa)), subframe=fa - math.floor(fa)); dg = bpy.context.evaluated_depsgraph_get()
    for o in ruedas:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); M = oe.matrix_world; pts = np.array([list(M @ v.co) for v in me.vertices]); oe.to_mesh_clear()
        j = int(np.argmin(pts[:, 2])); p = Vector(pts[j]); eje = (oe.matrix_world.to_3x3() @ Vector((1, 0, 0))); eje.z = 0; eje.normalize(); fwd = Vector((-eje.y, eje.x, 0))
        alt = []
        for off in (Vector((0, 0, 0)), eje * 0.15, eje * -0.15, eje * 0.28, eje * -0.28, fwd * 0.12, fwd * -0.12):              # huella de la goma: manda lo más alto
            hh = T.ray_cast(Vector((p.x, p.y, p.z + 3.0)) + off, Vector((0, 0, -1)), 6.0)
            if hh[0] is not None: alt.append(hh[0].z)
        if not alt: continue
        hit = (Vector((p.x, p.y, max(alt))),)
        d = p.z - hit[0].z; car = next((q.name for q in [o.parent, o.parent.parent if o.parent else None, o.parent.parent.parent if o.parent and o.parent.parent else None, o.parent.parent.parent.parent if o.parent and o.parent.parent and o.parent.parent.parent else None] if q and q.name.startswith(('Auto_', 'Lider', 'Seguidor'))), '?')
        peor.setdefault(car, []).append(abs(d)); (flota if d > 0 else hunde).append(d)
        if abs(d) > 0.005: print('FUERA5MM cuadro', i, 't=%.2f' % (i / 30.0), car, o.name, '%.1f mm' % (1000 * d))
for car, v in peor.items(): print('CONTACTO', car, 'muestras', len(v), 'error medio %.1f mm' % (1000 * np.mean(v)), 'máx %.1f mm' % (1000 * np.max(v)), ' >5mm: %d' % int(np.sum(np.array(v) > 0.005)))
print('flota máx %.1f mm | hunde máx %.1f mm' % (1000 * (max(flota) if flota else 0), 1000 * (-min(hunde) if hunde else 0)))
