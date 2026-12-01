extends SceneTree
var _t0: int = Time.get_ticks_msec()
func _p(m: String) -> void: print("[", (Time.get_ticks_msec() - _t0) / 1000, " s] ", m)
## Arma la escena nocturna: circuito + auto líder + auto seguidor (cualquier par de GLB preparados con preparar_auto.py) + cámaras, simula los dos autos
## y exporta GLB (animación «escena» a 30 fps) + JSON con frenos, rpm, curvas, golpes de piano y plan de cámaras.
## Uso: godot --headless --path . --script res://tools/exportar_noche.gd -- SALIDA_SIN_EXT LIDER.glb SEGUIDOR.glb INDICE_INICIO [SEGUNDOS]
const Trz := preload("res://pista/trazado.gd")
const PV := preload("res://pista/pista_visual.gd")
const Cond := preload("res://pista/conductor.gd")
const FPS := 30
var esc: Node3D
var anim: Animation
func _cargar(ruta: String, nombre: String) -> Node3D:
	var doc := GLTFDocument.new(); var st := GLTFState.new(); var err: int = doc.append_from_file(ruta, st)
	if err != OK: push_error("no se pudo leer " + ruta); quit(1)
	var n: Node3D = doc.generate_scene(st) as Node3D; n.name = nombre; return n
func _n(raiz: Node, nombre: String) -> Node3D:
	return raiz.find_child(nombre, true, false) as Node3D
func _r(n: Node) -> String: return str(esc.get_path_to(n))
func _env(tt: float, a: float, b: float) -> float:
	return smoothstep(a, a + 1.6, tt) * (1.0 - smoothstep(b - 1.6, b, tt))
func _init() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var pre: String = args[0]; var ruta_l: String = args[1]; var ruta_s: String = args[2]; var i0: int = int(args[3]); var dur: float = float(args[4]) if args.size() > 4 else 60.0
	var t: Trz = Trz.new(); t.construir()
	esc = Node3D.new(); esc.name = "Noche"; root.add_child(esc)
	var pv := PV.new(); pv.name = "Pista"; pv.construir(t); esc.add_child(pv)
	var lider: Node3D = _cargar(ruta_l, "Lider"); esc.add_child(lider); var seg: Node3D = _cargar(ruta_s, "Seguidor"); esc.add_child(seg)
	var ml: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ruta_l.replace(".glb", ".json"))); var ms: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ruta_s.replace(".glb", ".json")))
	var s0: float = t.s_lin[i0]; var nf: int = int(round(dur * FPS)) + 1
	var dl: Cond = Cond.new(); dl.t = t
	var ds: Cond = Cond.new(); ds.t = t
	for par in [[dl, lider, ml], [ds, seg, ms]]:
		var c: Cond = par[0]; var car: Node3D = par[1]; var m: Dictionary = par[2]
		c.radio = float(m["radio"]); c.entre_ejes = float(m["distancia_ejes"]); c.reposo = {}
		for k in ["FL", "FR", "RL", "RR"]: c.reposo[k] = (_n(car, "Rueda_" + k) as Node3D).position
	_p("autos cargados"); var rl: Dictionary = dl.simular(dur, FPS, s0); _p("lider simulado")
	# ventanas en que el seguidor se asoma por el lado de afuera (ve las ruedas y la carrocería del líder)
	var ventanas: Array = [[13.0, 19.5], [36.0, 42.5], [50.5, 55.5]]; var signos: Array = []
	for w in ventanas:
		var acc: float = 0.0
		for i in range(int(float(w[0]) * FPS), int(float(w[1]) * FPS)): acc += float(rl["a_lat"][i])
		signos.append(-1.0 if acc > 0.0 else 1.0)          # a_lat>0 = curva a la derecha → el líder va por adentro (derecha) → el seguidor se asoma por afuera (izquierda = -)
	ds.desfase_lateral = func(tt: float) -> float:
		var o: float = 0.0
		for k in range(ventanas.size()): o += float(signos[k]) * 2.7 * _env(tt, float(ventanas[k][0]), float(ventanas[k][1]))
		return o
	ds.distancia_atras = func(tt: float) -> float:
		var g: float = 27.0 + 2.5 * sin(tt * 0.55)
		for k in range(ventanas.size()): g -= 15.5 * _env(tt, float(ventanas[k][0]), float(ventanas[k][1]))
		return g
	var rs: Dictionary = ds.simular(dur, FPS, s0); _p("seguidor simulado  contacto lider=" + str(rl["err_contacto"]) + " seguidor=" + str(rs["err_contacto"]))
	# animación
	anim = Animation.new(); anim.length = float(nf - 1) / float(FPS); anim.step = 1.0 / float(FPS); anim.loop_mode = Animation.LOOP_NONE
	var ap := AnimationPlayer.new(); ap.name = "Anim"; esc.add_child(ap)
	var pistas: Dictionary = {}
	for par2 in [["Lider", lider, rl, dl], ["Seguidor", seg, rs, ds]]:
		var car2: Node3D = par2[1]; var res: Dictionary = par2[2]; var tp: int = anim.add_track(Animation.TYPE_POSITION_3D); anim.track_set_path(tp, NodePath(_r(car2) + ":position"))
		var tr: int = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(tr, NodePath(_r(car2) + ":rotation"))
		var tw: Dictionary = {}
		for k in ["FL", "FR", "RL", "RR"]:
			var w: Node3D = _n(car2, "Rueda_" + k); var g: Node3D = _n(car2, "Giro_" + k)
			var a1: int = anim.add_track(Animation.TYPE_POSITION_3D); anim.track_set_path(a1, NodePath(_r(w) + ":position"))
			var a2: int = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(a2, NodePath(_r(w) + ":rotation"))
			var a3: int = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(a3, NodePath(_r(g) + ":rotation")); tw[k] = [a1, a2, a3, w.position]
		var vtr: int = -1
		if _n(car2, "Volante") != null: vtr = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(vtr, NodePath(_r(_n(car2, "Volante")) + ":rotation"))
		pistas[par2[0]] = [tp, tr, tw]
		for i in range(nf):
			var tt: float = float(i) / float(FPS)
			anim.position_track_insert_key(tp, tt, res["pos"][i]); anim.rotation_track_insert_key(tr, tt, (res["basis"][i] as Basis).get_rotation_quaternion())
			if vtr >= 0: anim.rotation_track_insert_key(vtr, tt, (_n(car2, "Volante") as Node3D).quaternion * Quaternion(Vector3(0, 0, 1), -float(res["steer"][i]) * 11.0))
			for k in ["FL", "FR", "RL", "RR"]:
				var d: Array = tw[k]; var pos0: Vector3 = d[3]
				anim.position_track_insert_key(d[0], tt, pos0 + Vector3(0, float(res["ext"][i][k]), 0))
				var st_: float = float(res["steer"][i]) if k.begins_with("F") else 0.0
				anim.rotation_track_insert_key(d[1], tt, Quaternion(Vector3.UP, st_)); anim.rotation_track_insert_key(d[2], tt, Quaternion(Vector3.RIGHT, fposmod(float(res["spin"][i][k]), TAU)))
	_p("animación de autos lista")
	# cámaras (mundo)
	var ids: Array = ["cabina", "capot", "bajo", "trasera", "lateral", "pista"]; var cams: Dictionary = {}
	var fovs: Dictionary = {"cabina": 84.0, "capot": 84.0, "bajo": 100.0, "trasera": 70.0, "lateral": 66.0, "pista": 34.0}
	for id in ids:
		var cm := Camera3D.new(); cm.name = "Cam_" + id; cm.fov = float(fovs[id]); cm.near = 0.08; cm.far = 1500.0; esc.add_child(cm)
		var cp: int = anim.add_track(Animation.TYPE_POSITION_3D); anim.track_set_path(cp, NodePath(_r(cm) + ":position")); var cr: int = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(cr, NodePath(_r(cm) + ":rotation")); cams[id] = [cp, cr]
	var largo_s: float = float(ms["largo"]); var rng := RandomNumberGenerator.new(); rng.seed = 11
	var vib: Vector3 = Vector3.ZERO; var sm_pos: Vector3 = Vector3.ZERO; var sm_ini: bool = false
	var t_pista: float = 29.0; var ip: int = int(t_pista * FPS); var bl: Vector3 = rl["pos"][ip]; var fwd_l: Vector3 = (rl["basis"][ip] as Basis).z
	var cam_pista: Vector3 = bl + fwd_l * 6.0 + (rl["basis"][ip] as Basis).x * 17.0 + Vector3(0, 1.1, 0)
	for i in range(nf):
		var tt2: float = float(i) / float(FPS); var bs: Basis = rs["basis"][i]; var ps: Vector3 = rs["pos"][i]; var pl: Vector3 = rl["pos"][i]; var bl2: Basis = rl["basis"][i]
		var vel: float = float(rs["vel"][i]); var golp: float = float(rs["golpe"][i]) + 0.6 * float(rs["piano"][i])
		vib = vib.lerp(Vector3(rng.randfn(0, 1), rng.randfn(0, 1), rng.randfn(0, 1)) * (0.0016 + 0.0000225 * vel + 0.009 * golp), 0.5)
		# capot: rígida al cuerpo del seguidor
		var loc: Vector3 = Vector3(0.0, float(ms["alto"]) * 0.905, float(ms["frente_y"]) * -1.0 - 1.62) + vib
		var qc: Basis = bs * Basis(Vector3.RIGHT, deg_to_rad(4.5))
		_cam(cams["capot"], tt2, ps + bs * loc, qc * Basis(Vector3.UP, PI))
		# cabina: ojos del conductor (izquierda en glTF = +X), mira al frente con el balanceo del cuerpo
		var ojo: Vector3 = Vector3(0.34, 0.99, -0.30) + vib * 1.4
		_cam(cams["cabina"], tt2, ps + bs * ojo, bs * Basis(Vector3.RIGHT, deg_to_rad(-2.0)) * Basis(Vector3.UP, PI))
		# paragolpes bajo
		_cam(cams["bajo"], tt2, ps + bs * (Vector3(0, 0.42, float(ms["frente_y"]) * -1.0 + 0.14) + vib), bs * Basis(Vector3(1, 0, 0), deg_to_rad(1.0)) * Basis(Vector3.UP, PI))
		# trasera alta con retraso
		var objetivo: Vector3 = ps - Vector3(bs.z.x, 0, bs.z.z).normalized() * 8.8 + Vector3(0, 2.4, 0)
		if not sm_ini: sm_pos = objetivo; sm_ini = true
		sm_pos = sm_pos.lerp(objetivo, 0.30); var mira: Vector3 = (ps + pl) * 0.5 + Vector3(0, 0.8, 0) + Vector3(bs.z.x, 0, bs.z.z) * 10.0
		_cam_mira(cams["trasera"], tt2, sm_pos + vib * 2.0, mira)
		# lateral: pegada al flanco del seguidor, mirando al líder
		var lado: float = 1.0 if bs.x.dot((pl - ps)) > 0.0 else -1.0
		_cam_mira(cams["lateral"], tt2, ps + bs * Vector3(lado * 1.20, 0.72, 1.35) + vib, pl + bl2 * Vector3(0, 0.45, -float(ml["largo"]) * 0.25))
		# pista: fija al costado del circuito, panea siguiendo al líder
		_cam_mira(cams["pista"], tt2, cam_pista, pl + Vector3(0, 0.5, 0))
	var plan: Array = [[0.0, 8.0, "capot"], [8.0, 12.5, "bajo"], [12.5, 20.0, "lateral"], [20.0, 27.0, "capot"], [27.0, 31.5, "pista"], [31.5, 36.0, "capot"], [36.0, 43.0, "lateral"], [43.0, 48.0, "trasera"], [48.0, 51.0, "bajo"], [51.0, 56.0, "lateral"], [56.0, 60.01, "capot"]]
	var lib: AnimationLibrary = AnimationLibrary.new(); lib.add_animation("escena", anim); ap.add_animation_library("", lib)
	_p("cámaras listas")
	var doc2 := GLTFDocument.new(); var st2 := GLTFState.new(); doc2.append_from_scene(esc, st2)
	print("GLB err=", doc2.write_to_filesystem(st2, pre + ".glb"))
	# JSON lateral
	var out: Dictionary = {"fps": FPS, "cuadros": nf, "plan": plan, "ventanas_asomarse": ventanas, "lider": _datos(rl), "seguidor": _datos(rs), "pista": {"largo": t.largo, "ancho": t.ancho, "cuadro_pista": ip}}
	var f := FileAccess.open(pre + ".json", FileAccess.WRITE); f.store_string(JSON.stringify(out)); f.close()
	quit()
func _datos(r: Dictionary) -> Dictionary:
	var o: Dictionary = {}
	for k in ["vel", "freno", "gas", "marcha", "rpm", "a_lat", "a_long", "piano", "golpe", "deslizamiento"]:
		var a: Array = []
		for v in r[k]: a.append(snappedf(float(v), 0.001))
		o[k] = a
	return o
func _cam(ids: Array, tt: float, pos: Vector3, bas: Basis) -> void:
	anim.position_track_insert_key(ids[0], tt, pos); anim.rotation_track_insert_key(ids[1], tt, bas.orthonormalized().get_rotation_quaternion())
func _cam_mira(ids: Array, tt: float, pos: Vector3, objetivo: Vector3) -> void:
	_cam(ids, tt, pos, Basis.looking_at((objetivo - pos).normalized(), Vector3.UP))
