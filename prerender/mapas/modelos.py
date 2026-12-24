"""Arma recursos/modelos.blend: cada modelo de Poly Haven en UNA malla, simplificado a los triángulos de modelos.json, centrado y apoyado en el piso.
Uso: blender -b -P modelos.py -- modelos.json"""
import bpy, os, sys, json
import bmesh
from mathutils import Matrix, Vector
AQUI = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(AQUI, "recursos"); D = json.load(open(sys.argv[sys.argv.index("--") + 1]))
bpy.ops.wm.read_factory_settings(use_empty=True); quedan = []
for m in sorted(os.listdir(os.path.join(R, "modelos"))):
    f = os.path.join(R, "modelos", m, m + ".gltf")
    if not os.path.exists(f) or m not in D: continue
    antes = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); nuevos = [o for o in bpy.data.objects if o not in antes]; mallas = [o for o in nuevos if o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in mallas:
        if o.data.shape_keys: bpy.context.view_layer.objects.active = o; o.shape_key_clear()
        o.data = o.data.copy(); mw = o.matrix_world.copy(); o.parent = None; o.data.transform(mw); o.matrix_world = Matrix.Identity(4); o.select_set(True)
        for u in list(o.data.uv_layers)[1:]: o.data.uv_layers.remove(u)
        if o.data.uv_layers: o.data.uv_layers[0].name = "UVMap"
    bpy.context.view_layer.objects.active = mallas[0]
    if len(mallas) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n > D[m]["tri"] * 1.1:
        md = o.modifiers.new("d", "DECIMATE"); md.ratio = D[m]["tri"] / n; md.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d")
        for tol in (0.004, 0.012, 0.03):                 # mallas sueltas (cada cara con sus vértices) no se simplifican: se sueldan y se insiste
            k_ = len(o.data.polygons)
            if k_ <= D[m]["tri"] * 1.3: break
            b_ = bmesh.new(); b_.from_mesh(o.data); bmesh.ops.remove_doubles(b_, verts=b_.verts, dist=tol * max(o.dimensions)); b_.to_mesh(o.data); b_.free()
            md = o.modifiers.new("d", "DECIMATE"); md.ratio = min(1.0, D[m]["tri"] / max(1, len(o.data.polygons))); md.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier="d")
            print("soldada", m, k_, "→", len(o.data.polygons))
    vs = [v.co for v in o.data.vertices]; lo = Vector([min(v[k] for v in vs) for k in range(3)]); hi = Vector([max(v[k] for v in vs) for k in range(3)])
    kk = D[m].get("k", 1.0)                                       # algunos vienen en otra unidad
    if kk != 1.0: o.data.transform(Matrix.Scale(kk, 4)); lo *= kk; hi *= kk
    o.data.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z))); me = o.data; me.name = "M_" + m; me.use_fake_user = True
    t = [round(hi.x - lo.x, 3), round(hi.z - lo.z, 3), round(hi.y - lo.y, 3)]; dif = max(abs(a - b) for a, b in zip(t, D[m]["t"]))
    print("MODELO", m, n, "→", sum(len(p.vertices) - 2 for p in me.polygons), t, "¡MEDIDA DISTINTA! json %s" % D[m]["t"] if dif > 0.05 else ""); quedan.append(m); D[m]["t"] = t
    for q in nuevos:
        try: bpy.data.objects.remove(q)
        except ReferenceError: pass
bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(R, "modelos.blend"), compress=True); json.dump({k: D[k] for k in quedan}, open(os.path.join(R, "medidas.json"), "w")); print("LISTO", len(quedan), "modelos")
