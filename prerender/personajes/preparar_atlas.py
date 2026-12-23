"""GLB del juego → <id>_geo.blend para hornear_atlas.py (malla y UV originales, soldada para que la oclusión no marque costuras).
Uso: blender -b -P preparar_atlas.py -- <id>.glb <salida.blend>"""
import bpy, bmesh, sys, os
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
for o in list(bpy.context.scene.objects):
    if o.type == "MESH" and o.parent is None: bpy.data.objects.remove(o)
o = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-5); bm.to_mesh(o.data); bm.free()
for p in o.data.polygons: p.use_smooth = True
z = [(o.matrix_world @ v.co).z for v in o.data.vertices]
o["personaje"] = os.path.splitext(os.path.basename(a[0]))[0]; o["atlas_propio"] = True; o["U"] = max(z) - min(z)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]), compress=True); print("LISTO", len(o.data.polygons))
