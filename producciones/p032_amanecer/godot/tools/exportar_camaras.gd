extends SceneTree
## «Hasta que amanezca» (60 s, 30 fps): cámaras de las 9 tomas animadas en Godot. Blender pone luces, materiales, cielo, niebla y Cycles.
## Coordenadas de Blender (x, y, z arriba; el frente del auto mira a −Y; el piso es z = 0) → Godot (x, z, −y). Uso: godot --headless --path . --script res://tools/exportar_camaras.gd -- SALIDA_SIN_EXT
const FPS := 30
const DUR := 60.0
# [inicio s, fin s, posición inicial, posición final, objetivo inicial, objetivo final, fov vertical]  (Blender). Retrato 9:16: el auto se ve ENTERO en casi todas las tomas.
const TOMAS: Array = [
	[0.0, 8.0, Vector3(-5.0, -13.5, 1.10), Vector3(-3.6, -10.4, 1.00), Vector3(0.0, 0.0, 0.62), Vector3(0.0, -0.2, 0.72), 42.0],
	[8.0, 15.0, Vector3(-6.9, -5.8, 0.55), Vector3(-3.4, -7.4, 0.62), Vector3(0.0, -0.3, 0.60), Vector3(0.0, -0.2, 0.62), 46.0],
	[15.0, 22.0, Vector3(8.2, 4.5, 0.75), Vector3(8.2, -4.5, 0.85), Vector3(0.0, 2.6, 0.66), Vector3(0.0, -2.6, 0.66), 54.0],
	[22.0, 29.0, Vector3(5.4, 8.2, 1.55), Vector3(3.2, 7.3, 1.15), Vector3(0.0, 1.6, 0.70), Vector3(0.0, 1.5, 0.70), 44.0],
	[29.0, 35.0, Vector3(5.2, -4.6, 0.72), Vector3(4.9, -2.2, 0.80), Vector3(0.2, -1.5, 0.58), Vector3(0.2, -0.8, 0.62), 54.0],
	[35.0, 42.0, Vector3(0.0, -7.6, 0.42), Vector3(0.0, -10.6, 0.56), Vector3(0.0, 0.0, 0.66), Vector3(0.0, 0.0, 0.70), 40.0],
	[42.0, 49.0, Vector3(-4.5, -6.0, 4.6), Vector3(-5.9, -7.6, 1.55), Vector3(0.0, -0.2, 0.50), Vector3(0.0, -0.2, 0.62), 44.0],
	[49.0, 55.0, Vector3(6.6, -9.6, 0.90), Vector3(5.3, -8.3, 0.95), Vector3(0.0, 0.0, 0.80), Vector3(0.0, 0.0, 0.80), 40.0],
	[55.0, 60.0, Vector3(-3.7, -8.4, 0.55), Vector3(-3.0, -7.0, 0.62), Vector3(0.0, 0.2, 0.95), Vector3(0.0, 0.2, 0.98), 38.0],
]
func _g(v: Vector3) -> Vector3: return Vector3(v.x, v.z, -v.y)
func _ease(t: float) -> float: return t * t * (3.0 - 2.0 * t)
func _init() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var raiz := Node3D.new(); raiz.name = "Camaras"; root.add_child(raiz)
	var anim := Animation.new(); anim.length = DUR; anim.step = 1.0 / float(FPS); anim.loop_mode = Animation.LOOP_NONE
	var plan: Array = []
	for k in range(TOMAS.size()):
		var t: Array = TOMAS[k]; var cm := Camera3D.new(); cm.name = "Cam_" + str(k + 1); cm.fov = float(t[6]); cm.near = 0.05; cm.far = 4000.0; raiz.add_child(cm)
		var pp: int = anim.add_track(Animation.TYPE_POSITION_3D); anim.track_set_path(pp, NodePath(cm.name + ":position"))
		var pr: int = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(pr, NodePath(cm.name + ":rotation"))
		var i0: int = int(round(float(t[0]) * FPS)); var i1: int = int(round(float(t[1]) * FPS))
		for i in range(i0, i1 + 1):
			var u: float = clampf(float(i - i0) / float(maxi(i1 - i0, 1)), 0.0, 1.0); var e: float = _ease(u) * 0.3 + u * 0.7       # arranque y llegada muy suaves
			var pos: Vector3 = _g((t[2] as Vector3).lerp(t[3], e)); var obj: Vector3 = _g((t[4] as Vector3).lerp(t[5], e))
			var xf: Transform3D = Transform3D(Basis(), pos).looking_at(obj, Vector3.UP)
			anim.position_track_insert_key(pp, float(i) / float(FPS), pos); anim.rotation_track_insert_key(pr, float(i) / float(FPS), xf.basis.get_rotation_quaternion())
		plan.append([float(t[0]), float(t[1]), "Cam_" + str(k + 1), float(t[6])])
	var ap := AnimationPlayer.new(); ap.name = "Anim"; raiz.add_child(ap)
	var lib := AnimationLibrary.new(); lib.add_animation("escena", anim); ap.add_animation_library("", lib)
	var doc := GLTFDocument.new(); var st := GLTFState.new(); doc.append_from_scene(raiz, st); print("GLB err=", doc.write_to_filesystem(st, out + ".glb"))
	var f := FileAccess.open(out + ".json", FileAccess.WRITE); f.store_string(JSON.stringify({"fps": FPS, "cuadros": int(DUR * FPS) + 1, "plan": plan})); f.close(); quit()
