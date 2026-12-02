extends SceneTree
## «Lo que nadie ve» · R34 bajo la lluvia: cámaras de las 5 tomas (30 s, 30 fps) animadas en Godot; Blender pone luces, materiales, lluvia, humo y Cycles.
## Coordenadas de Blender (x, y, z arriba; el frente del auto mira a −Y; el piso es z = 0) → Godot (x, z, −y). Uso: godot --headless --path . --script res://tools/exportar_camaras.gd -- SALIDA_SIN_EXT
const FPS := 30
const DUR := 30.0
# [inicio s, fin s, posición inicial, posición final, objetivo inicial, objetivo final, fov, rodillo (°)]  (Blender)
const TOMAS: Array = [
	[0.0, 4.6, Vector3(1.9, 4.1, 0.50), Vector3(1.45, 3.35, 0.58), Vector3(0.62, 2.62, 0.52), Vector3(0.55, 2.55, 0.50), 38.0, 0.0],
	[4.6, 9.3, Vector3(2.4, -3.0, 0.22), Vector3(2.0, -2.2, 0.27), Vector3(0.9, -1.62, 0.36), Vector3(0.9, -1.62, 0.38), 40.0, 0.0],
	[9.3, 14.4, Vector3(-1.5, -3.6, 0.62), Vector3(-1.0, -3.1, 0.72), Vector3(-0.62, -2.5, 0.66), Vector3(-0.62, -2.5, 0.64), 34.0, 0.0],
	[14.4, 21.0, Vector3(3.5, 3.6, 0.50), Vector3(3.5, -3.6, 0.52), Vector3(0.0, 2.4, 0.62), Vector3(0.0, -2.4, 0.62), 42.0, 0.0],
	[21.0, 30.0, Vector3(-4.4, -6.4, 0.78), Vector3(-3.3, -4.9, 1.12), Vector3(0.0, -0.4, 0.70), Vector3(0.0, -0.5, 0.78), 31.0, 0.0],
]
func _g(v: Vector3) -> Vector3: return Vector3(v.x, v.z, -v.y)
func _ease(t: float) -> float: return t * t * (3.0 - 2.0 * t)
func _init() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	var raiz := Node3D.new(); raiz.name = "Camaras"; root.add_child(raiz)
	var anim := Animation.new(); anim.length = DUR; anim.step = 1.0 / float(FPS); anim.loop_mode = Animation.LOOP_NONE
	var plan: Array = []
	for k in range(TOMAS.size()):
		var t: Array = TOMAS[k]; var cm := Camera3D.new(); cm.name = "Cam_" + str(k + 1); cm.fov = float(t[6]); cm.near = 0.05; cm.far = 3000.0; raiz.add_child(cm)
		var pp: int = anim.add_track(Animation.TYPE_POSITION_3D); anim.track_set_path(pp, NodePath(cm.name + ":position"))
		var pr: int = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(pr, NodePath(cm.name + ":rotation"))
		var i0: int = int(round(float(t[0]) * FPS)); var i1: int = int(round(float(t[1]) * FPS))
		for i in range(i0, i1 + 1):
			var u: float = clampf(float(i - i0) / float(maxi(i1 - i0, 1)), 0.0, 1.0); var e: float = _ease(u) * 0.35 + u * 0.65       # arranque y llegada suaves
			var pos: Vector3 = _g((t[2] as Vector3).lerp(t[3], e)); var obj: Vector3 = _g((t[4] as Vector3).lerp(t[5], e))
			var xf: Transform3D = Transform3D(Basis(), pos).looking_at(obj, Vector3.UP)
			anim.position_track_insert_key(pp, float(i) / float(FPS), pos); anim.rotation_track_insert_key(pr, float(i) / float(FPS), xf.basis.get_rotation_quaternion())
		plan.append([float(t[0]), float(t[1]), "Cam_" + str(k + 1), float(t[6])])
	var ap := AnimationPlayer.new(); ap.name = "Anim"; raiz.add_child(ap)
	var lib := AnimationLibrary.new(); lib.add_animation("escena", anim); ap.add_animation_library("", lib)
	var doc := GLTFDocument.new(); var st := GLTFState.new(); doc.append_from_scene(raiz, st); print("GLB err=", doc.write_to_filesystem(st, out + ".glb"))
	var f := FileAccess.open(out + ".json", FileAccess.WRITE); f.store_string(JSON.stringify({"fps": FPS, "cuadros": int(DUR * FPS) + 1, "plan": plan})); f.close(); quit()
