extends SceneTree
## Ruta de montaña al atardecer: 3 superdeportivos juntos adelante (cada uno con su voz) + el auto-cámara detrás (nunca se ve) con cámaras de capot y bajo.
## El auto-cámara mantiene la MISMA velocidad que el grupo (nada de acelerones) y va todo el tiempo un poco corrido a un costado, como quien intenta pasar.
## Uso: godot --headless --path . --script res://tools/exportar_sierra.gd -- SALIDA_SIN_EXT DIR_AUTOS INDICE_INICIO [SEGUNDOS]
const Trz := preload("res://pista/trazado.gd")
const SV := preload("res://pista/sierra_visual.gd")
const Cond := preload("res://pista/conductor.gd")
const FPS := 30
var _t0: int = Time.get_ticks_msec()
var esc: Node3D
var anim: Animation
func _p(m: String) -> void: print("[", (Time.get_ticks_msec() - _t0) / 1000, " s] ", m)
func _cargar(ruta: String, nombre: String) -> Node3D:
	var doc := GLTFDocument.new(); var st := GLTFState.new(); var err: int = doc.append_from_file(ruta, st)
	if err != OK: push_error("no se pudo leer " + ruta); quit(1)
	var n: Node3D = doc.generate_scene(st) as Node3D; n.name = nombre; return n
func _n(raiz: Node, nombre: String) -> Node3D: return raiz.find_child(nombre, true, false) as Node3D
func _r(n: Node) -> String: return str(esc.get_path_to(n))
func _init() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args(); var pre: String = args[0]; var dirA: String = args[1]; var i0: int = int(args[2]); var dur: float = float(args[3]) if args.size() > 3 else 90.0
	var t: Trz = Trz.new(); t.modo = "sierra"; t.ancho = 12.0; t.construir()
	esc = Node3D.new(); esc.name = "Sierra"; root.add_child(esc)
	var sv: SV = SV.new(); sv.name = "Ruta"; sv.construir(t, 7); esc.add_child(sv); _p("ruta y terreno listos")
	var flota: Array = [["L1", "bullet", 0.0, 0.0], ["L2", "elegy", 10.0, -2.2], ["L3", "sabre", 15.5, 2.2], ["CAM", "alpha", 27.0, -1.2]]
	var s0: float = t.s_lin[i0]; var nf: int = int(round(dur * FPS)) + 1; var autos: Dictionary = {}; var res: Dictionary = {}; var metas: Dictionary = {}
	for f in flota:
		var id: String = f[0]; var car: Node3D = _cargar(dirA + "/" + f[1] + "_listo.glb", "Auto_" + id); esc.add_child(car)
		var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dirA + "/" + f[1] + "_listo.json")); var c: Cond = Cond.new(); c.t = t; c.lat_max = t.ancho * 0.5 - 1.55
		c.radio = float(m["radio"]); c.entre_ejes = float(m["distancia_ejes"]); c.reposo = {}
		for k in ["FL", "FR", "RL", "RR"]: c.reposo[k] = _n(car, "Rueda_" + k).position
		var gap: float = float(f[2]); var lat: float = float(f[3])
		c.distancia_atras = func(_tt: float) -> float: return gap
		c.desfase_lateral = func(tt: float) -> float: return lat * smoothstep(0.0, 4.0, tt)
		autos[id] = car; metas[id] = m; res[id] = c.simular(dur, FPS, s0); _p("simulado " + id + "  contacto=" + str(res[id]["err_contacto"]) + "  recorrido susp=" + str(snappedf(res[id]["ext_max"], 0.001)))
	anim = Animation.new(); anim.length = float(nf - 1) / float(FPS); anim.step = 1.0 / float(FPS); anim.loop_mode = Animation.LOOP_NONE
	var ap := AnimationPlayer.new(); ap.name = "Anim"; esc.add_child(ap)
	for f2 in flota:
		var id2: String = f2[0]; var car2: Node3D = autos[id2]; var r: Dictionary = res[id2]
		var tp: int = anim.add_track(Animation.TYPE_POSITION_3D); anim.track_set_path(tp, NodePath(_r(car2) + ":position")); var tr: int = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(tr, NodePath(_r(car2) + ":rotation")); var tw: Dictionary = {}
		for k in ["FL", "FR", "RL", "RR"]:
			var w: Node3D = _n(car2, "Rueda_" + k); var g: Node3D = _n(car2, "Giro_" + k)
			var a1: int = anim.add_track(Animation.TYPE_POSITION_3D); anim.track_set_path(a1, NodePath(_r(w) + ":position")); var a2: int = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(a2, NodePath(_r(w) + ":rotation"))
			var a3: int = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(a3, NodePath(_r(g) + ":rotation")); tw[k] = [a1, a2, a3, w.position]
		var vol: Node3D = _n(car2, "Volante"); var vtr: int = -1
		if vol != null: vtr = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(vtr, NodePath(_r(vol) + ":rotation"))
		var ang: float = 0.0     # giro APARENTE de las ruedas: el real (~280° por cuadro a 40 m/s) se ve al revés (estroboscopio); este sube siempre hacia adelante y con la velocidad
		for i in range(nf):
			ang += 0.12 + 0.50 * clampf(float(r["vel"][i]) / 70.0, 0.0, 1.0)
			var tt: float = float(i) / float(FPS); anim.position_track_insert_key(tp, tt, r["pos"][i]); anim.rotation_track_insert_key(tr, tt, (r["basis"][i] as Basis).get_rotation_quaternion())
			if vtr >= 0: anim.rotation_track_insert_key(vtr, tt, vol.quaternion * Quaternion(Vector3(0, 0, 1), -float(r["steer"][i]) * 11.0))
			for k in ["FL", "FR", "RL", "RR"]:
				var d: Array = tw[k]; var pos0: Vector3 = d[3]
				anim.position_track_insert_key(d[0], tt, pos0 + Vector3(0, float(r["ext"][i][k]), 0))
				anim.rotation_track_insert_key(d[1], tt, Quaternion(Vector3.UP, float(r["steer"][i]) if k.begins_with("F") else 0.0)); anim.rotation_track_insert_key(d[2], tt, Quaternion(Vector3.RIGHT, fposmod(ang, TAU)))
	_p("animación de autos lista")
	var ids: Array = ["capot", "bajo"]; var cams: Dictionary = {}; var fovs: Dictionary = {"capot": 72.0, "bajo": 92.0}
	for id3 in ids:
		var cm := Camera3D.new(); cm.name = "Cam_" + id3; cm.fov = float(fovs[id3]); cm.near = 0.08; cm.far = 20000.0; esc.add_child(cm)
		var cp: int = anim.add_track(Animation.TYPE_POSITION_3D); anim.track_set_path(cp, NodePath(_r(cm) + ":position")); var cr: int = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(cr, NodePath(_r(cm) + ":rotation")); cams[id3] = [cp, cr]
	var mc: Dictionary = metas["CAM"]; var rng := RandomNumberGenerator.new(); rng.seed = 11; var vib: Vector3 = Vector3.ZERO; var rc: Dictionary = res["CAM"]
	for i in range(nf):
		var tt2: float = float(i) / float(FPS); var bs: Basis = rc["basis"][i]; var ps: Vector3 = rc["pos"][i]; var vel: float = float(rc["vel"][i]); var golp: float = float(rc["golpe"][i])
		vib = vib.lerp(Vector3(rng.randfn(0, 1), rng.randfn(0, 1), rng.randfn(0, 1)) * (0.0012 + 0.00002 * vel + 0.006 * golp), 0.45)
		var capot_pos: Vector3 = Vector3(0.0, 1.16, 1.08) + vib; var qc: Basis = bs * Basis(Vector3.RIGHT, deg_to_rad(3.0)) * Basis(Vector3.UP, PI)
		anim.position_track_insert_key(cams["capot"][0], tt2, ps + bs * capot_pos); anim.rotation_track_insert_key(cams["capot"][1], tt2, qc.orthonormalized().get_rotation_quaternion())
		var bajo_pos: Vector3 = Vector3(0.0, 0.46, float(mc["frente_y"]) * -1.0 + 0.10) + vib; var qb: Basis = bs * Basis(Vector3.RIGHT, deg_to_rad(1.5)) * Basis(Vector3.UP, PI)
		anim.position_track_insert_key(cams["bajo"][0], tt2, ps + bs * bajo_pos); anim.rotation_track_insert_key(cams["bajo"][1], tt2, qb.orthonormalized().get_rotation_quaternion())
	var plan: Array = [[0.0, 18.0, "capot"], [18.0, 26.0, "bajo"], [26.0, 46.0, "capot"], [46.0, 54.0, "bajo"], [54.0, 72.0, "capot"], [72.0, 80.0, "bajo"], [80.0, 90.01, "capot"]]
	var lib: AnimationLibrary = AnimationLibrary.new(); lib.add_animation("escena", anim); ap.add_animation_library("", lib)
	_p("cámaras listas"); var doc2 := GLTFDocument.new(); var st2 := GLTFState.new(); doc2.append_from_scene(esc, st2); print("GLB err=", doc2.write_to_filesystem(st2, pre + ".glb"))
	var out: Dictionary = {"fps": FPS, "cuadros": nf, "plan": plan, "flota": []}
	for f3 in flota: out["flota"].append({"id": f3[0], "modelo": f3[1], "datos": _datos(res[f3[0]]), "meta": metas[f3[0]]})
	var fj := FileAccess.open(pre + ".json", FileAccess.WRITE); fj.store_string(JSON.stringify(out)); fj.close()
	var fe := FileAccess.open(pre + "_escenario.json", FileAccess.WRITE); fe.store_string(JSON.stringify({"arboles": sv.arboles, "rocas": sv.rocas})); fe.close(); quit()
func _datos(r: Dictionary) -> Dictionary:
	var o: Dictionary = {}
	for k in ["vel", "freno", "gas", "marcha", "rpm", "a_lat", "a_long", "piano", "golpe", "deslizamiento"]:
		var a: Array = []
		for v in r[k]: a.append(snappedf(float(v), 0.001))
		o[k] = a
	return o
