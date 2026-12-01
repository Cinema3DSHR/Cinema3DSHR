extends SceneTree
## HILL CLIMB: carrera trepidante por una ruta de montaña (sube en espiral; a la derecha el abismo con un río abajo; una galería-túnel). 6 autos: el líder (cámara que mira hacia atrás),
## cuatro del pelotón y el perseguidor del final (cámara de capot), que intenta pasar al que va delante una y otra vez y casi lo logra cada vez.
## Todos van a la misma velocidad de la línea (nada de acelerones irreales): el perseguidor sólo cambia su distancia con curvas suaves de ≤ 4 m/s².
## Uso: godot --headless --path . --script res://tools/exportar_colina.gd -- SALIDA_SIN_EXT DIR_AUTOS S0 [SEGUNDOS]
const Trz := preload("res://pista/trazado.gd")
const CV := preload("res://pista/colina_visual.gd")
const Cond := preload("res://pista/conductor.gd")
const FPS := 30
const DT := 1.0 / 120.0
var _t0: int = Time.get_ticks_msec()
var esc: Node3D
var anim: Animation
var tz: Trz
var s_lider_t: PackedFloat32Array
# intentos de pasar: [instante del punto máximo, adelanto máximo en m (centro del perseguidor respecto del centro del defensor), ]
const ATT: Array = [[12.0, 0.3], [25.0, 1.1], [38.0, 0.5], [50.0, 1.7], [72.0, 0.9], [84.5, 1.4], [97.0, 1.0], [109.0, 1.8]]
const G_PELOTON: Array = [0.0, 9.0, 17.0, 24.0, 33.0]      # distancia detrás del líder: L1..L5
const G_CH: float = 41.5
func _p(m: String) -> void: print("[", (Time.get_ticks_msec() - _t0) / 1000, " s] ", m)
func _cargar(ruta: String, nombre: String) -> Node3D:
	var doc := GLTFDocument.new(); var st := GLTFState.new(); var err: int = doc.append_from_file(ruta, st)
	if err != OK: push_error("no se pudo leer " + ruta); quit(1)
	var n: Node3D = doc.generate_scene(st) as Node3D; n.name = nombre; return n
func _n(raiz: Node, nombre: String) -> Node3D: return raiz.find_child(nombre, true, false) as Node3D
func _r(n: Node) -> String: return str(esc.get_path_to(n))
func _bump(tt: float, c: float, subida: float, meseta: float, bajada: float) -> float:
	if tt < c - subida or tt > c + meseta + bajada: return 0.0
	if tt < c: return 0.5 - 0.5 * cos(PI * (tt - (c - subida)) / subida)
	if tt <= c + meseta: return 1.0
	return 0.5 + 0.5 * cos(PI * (tt - (c + meseta)) / bajada)
func _s_lider(tt: float) -> float: return s_lider_t[clampi(int(round(tt / DT)), 0, s_lider_t.size() - 1)]
## lado por el que pasa el perseguidor en cada intento: siempre el opuesto al borde que abraza la línea (así nunca se aprieta contra el borde)
func _lado(k: int) -> float:
	var s5: float = _s_lider(float(ATT[k][0])) - G_PELOTON[4]; var dd: float = tz.lerp_arr(tz.d, tz.indice_de_linea(s5))
	if absf(dd) < 0.25: return 1.0 if k % 2 == 0 else -1.0
	return -signf(dd)
func _bloqueo(tt: float) -> float:        # 0..1: el defensor se cierra hacia el perseguidor (se adelanta a los 3,6 s del intento)
	var m: float = 0.0
	for k in range(ATT.size()): m = maxf(m, _bump(tt, float(ATT[k][0]) - 1.0, 2.8, 2.4, 3.0))
	return m
func _lat5(tt: float) -> float:            # lateral del defensor (L5): se mueve hacia el perseguidor mientras éste lo ataca
	var base: float = -0.35 + 0.45 * sin(0.21 * tt + 1.0); var blq: float = 0.0
	for k in range(ATT.size()): blq += _bump(tt, float(ATT[k][0]) - 1.0, 2.8, 2.4, 3.0) * _lado(k) * 0.45
	return base + blq
func _gap_ch(tt: float) -> float:
	var g: float = G_CH
	for k in range(ATT.size()):
		var b: float = _bump(tt, float(ATT[k][0]), 4.6, 1.0, 3.4); g -= b * (G_CH - (G_PELOTON[4] - float(ATT[k][1])))
	return g
func _lat_ch(tt: float) -> float:
	var off: float = 0.0
	for k in range(ATT.size()): off += _bump(tt, float(ATT[k][0]) - 3.2, 2.6, 6.4, 2.0) * _lado(k) * 3.0
	return _lat5(tt) + off + 0.25 * sin(0.4 * tt)
func _init() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args(); var pre: String = args[0]; var dirA: String = args[1]; var s0: float = float(args[2]); var dur: float = float(args[3]) if args.size() > 3 else 120.0
	tz = Trz.new(); tz.modo = "colina"; tz.ancho = 12.0; tz.vmax = 46.0; tz.construir(); _p("ruta: " + str(tz.n) + " puntos, " + str(snappedf(tz.largo, 1.0)) + " m")
	var pasos: int = int(round(dur * 120.0)) + 2; s_lider_t.resize(pasos); var sl: float = s0
	for k in range(pasos):
		if k > 0: sl += tz.lerp_arr(tz.v, tz.indice_de_linea(sl)) * DT
		s_lider_t[k] = sl
	esc = Node3D.new(); esc.name = "Colina"; root.add_child(esc)
	var solo_sim: bool = args.size() > 4 and args[4] == "sim"
	var sv: CV = CV.new(); sv.name = "Ruta"
	if not solo_sim: sv.construir(tz, 7); esc.add_child(sv); _p("ruta y terreno listos  rocas=" + str(sv.rocas.size()))
	var flota: Array = [["L1", "sabre"], ["L2", "bullet"], ["L3", "sabre"], ["L4", "bullet"], ["L5", "sabre"], ["CH", "alpha"]]
	var lat_base: Dictionary = {"L1": 0.0, "L2": -2.0, "L3": 2.0, "L4": -2.0}
	var autos: Dictionary = {}; var res: Dictionary = {}; var metas: Dictionary = {}
	for f in flota:
		var id: String = f[0]; var car: Node3D = _cargar(dirA + "/" + f[1] + "_listo.glb", "Auto_" + id); esc.add_child(car)
		var m: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dirA + "/" + f[1] + "_listo.json")); var c: Cond = Cond.new(); c.t = tz; c.lat_max = tz.ancho * 0.5 - 1.4; c.dk = 0.5
		c.radio = float(m["radio"]); c.entre_ejes = float(m["distancia_ejes"]); c.reposo = {}
		for k in ["FL", "FR", "RL", "RR"]: c.reposo[k] = _n(car, "Rueda_" + k).position
		var idx: int = ["L1", "L2", "L3", "L4", "L5", "CH"].find(id)
		if id == "CH":
			c.distancia_atras = func(tt: float) -> float: return _gap_ch(tt)
			c.desfase_lateral = func(tt: float) -> float: return _lat_ch(tt)
		elif id == "L5":
			c.distancia_atras = func(tt: float) -> float: return G_PELOTON[4] + 0.4 * sin(0.33 * tt + 2.0)
			c.desfase_lateral = func(tt: float) -> float: return _lat5(tt)
		else:
			var g0: float = G_PELOTON[idx]; var ph: float = float(idx) * 1.7; var lb: float = float(lat_base[id])
			c.distancia_atras = func(tt: float) -> float: return g0 + (0.6 * sin(0.3 * tt + ph) if g0 > 0.0 else 0.0)
			c.desfase_lateral = func(tt: float) -> float: return (lb + 0.5 * sin(0.17 * tt + ph)) * smoothstep(0.0, 4.0, tt)
		autos[id] = car; metas[id] = m; res[id] = c.simular(dur, FPS, s0); _p("simulado " + id + "  contacto=" + str(res[id]["err_contacto"]) + "  recorrido susp=" + str(snappedf(res[id]["ext_max"], 0.001)))
	# separación entre autos vecinos (mínima distancia entre centros mientras se solapan en largo): control de que no se toquen
	var cercanias: Array = [["L4", "L5"], ["L5", "CH"], ["L3", "L4"], ["L2", "L3"], ["L1", "L2"], ["L4", "CH"]]
	for pr in cercanias:
		var mind: float = 1e9
		for i in range((res[pr[0]]["pos"] as Array).size()):
			var pa: Vector3 = res[pr[0]]["pos"][i]; var pb: Vector3 = res[pr[1]]["pos"][i]; mind = minf(mind, Vector2(pa.x - pb.x, pa.z - pb.z).length())
		var msep: float = 1e9; var tmin: float = 0.0     # holgura de cajas (4,7 × 2,1 m): menor de max(|Δlargo|/4,7, |Δlateral|/2,1); ≥ 1 = no se tocan
		for i in range((res[pr[0]]["pos"] as Array).size()):
			var dsl: float = float(res[pr[0]]["s"][i]) - float(res[pr[1]]["s"][i]); var dla: float = float(res[pr[0]]["lat"][i]) - float(res[pr[1]]["lat"][i])
			var hol: float = maxf(absf(dsl) / 4.7, absf(dla) / 2.1)
			if hol < msep: msep = hol; tmin = float(i) / float(FPS)
		_p("distancia mínima entre centros " + str(pr[0]) + "–" + str(pr[1]) + ": " + str(snappedf(mind, 0.01)) + " m;  holgura mínima de cajas: " + str(snappedf(msep, 0.01)) + " (t=" + str(snappedf(tmin, 0.1)) + " s)")
	if solo_sim: quit(); return
	var nf: int = (res["L1"]["pos"] as Array).size()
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
		var ang: float = 0.0     # giro APARENTE de las ruedas (el real se ve al revés por el estroboscopio): sube siempre hacia adelante y con la velocidad
		for i in range(nf):
			ang += 0.12 + 0.50 * clampf(float(r["vel"][i]) / 70.0, 0.0, 1.0)
			var tt: float = float(i) / float(FPS); anim.position_track_insert_key(tp, tt, r["pos"][i]); anim.rotation_track_insert_key(tr, tt, (r["basis"][i] as Basis).get_rotation_quaternion())
			if vtr >= 0: anim.rotation_track_insert_key(vtr, tt, vol.quaternion * Quaternion(Vector3(0, 0, 1), -float(r["steer"][i]) * 11.0))
			for k in ["FL", "FR", "RL", "RR"]:
				var d: Array = tw[k]; var pos0: Vector3 = d[3]
				anim.position_track_insert_key(d[0], tt, pos0 + Vector3(0, float(r["ext"][i][k]), 0))
				anim.rotation_track_insert_key(d[1], tt, Quaternion(Vector3.UP, float(r["steer"][i]) if k.begins_with("F") else 0.0)); anim.rotation_track_insert_key(d[2], tt, Quaternion(Vector3.RIGHT, fposmod(ang, TAU)))
	_p("animación de autos lista")
	# cámaras: «capot» en el capot del perseguidor (CH) y «atras» en la cola del líder (L1) mirando hacia atrás: se ve todo el pelotón y al perseguidor
	var cams: Dictionary = {}
	for nom in ["capot", "atras"]:
		var cm := Camera3D.new(); cm.name = "Cam_" + nom; cm.fov = 72.0 if nom == "capot" else 78.0; cm.near = 0.08; cm.far = 30000.0; esc.add_child(cm)
		var cp: int = anim.add_track(Animation.TYPE_POSITION_3D); anim.track_set_path(cp, NodePath(_r(cm) + ":position")); var cr: int = anim.add_track(Animation.TYPE_ROTATION_3D); anim.track_set_path(cr, NodePath(_r(cm) + ":rotation")); cams[nom] = [cp, cr]
	var rng := RandomNumberGenerator.new(); rng.seed = 11; var vib: Vector3 = Vector3.ZERO; var rc: Dictionary = res["CH"]; var rl: Dictionary = res["L1"]; var ml: Dictionary = metas["L1"]
	var t_ch_out: float = 0.0
	for i in range(nf):
		if float(rc["s"][i]) >= tz.galeria.y + 3.0: t_ch_out = float(i) / float(FPS); break
	var t_mira: float = t_ch_out + 0.6; _p("el perseguidor sale de la galería a los " + str(snappedf(t_ch_out, 0.1)) + " s; mira el valle de " + str(snappedf(t_mira, 0.1)) + " a " + str(snappedf(t_mira + 7.2, 0.1)) + " s")
	for i in range(nf):
		var tt2: float = float(i) / float(FPS); var bs: Basis = rc["basis"][i]; var ps: Vector3 = rc["pos"][i]; var vel: float = float(rc["vel"][i]); var golp: float = float(rc["golpe"][i])
		vib = vib.lerp(Vector3(rng.randfn(0, 1), rng.randfn(0, 1), rng.randfn(0, 1)) * (0.0012 + 0.00002 * vel + 0.006 * golp), 0.45)
		var gm: float = _bump(tt2, t_mira + 2.4, 2.4, 2.2, 2.4)            # 0..1: el piloto mira hacia el valle (derecha y abajo) y vuelve
		var capot_pos: Vector3 = Vector3(0.0, 1.22, 1.30) + Vector3(-3.4, 1.15, -0.4) * gm + vib; var qc: Basis = bs * Basis(Vector3.UP, -deg_to_rad(52.0) * gm) * Basis(Vector3.RIGHT, deg_to_rad(2.0 + 24.0 * gm)) * Basis(Vector3.UP, PI)       # al mirar el valle la cámara se corre hacia la derecha y sube (sobre la banquina): nada del auto tapa la vista
		anim.position_track_insert_key(cams["capot"][0], tt2, ps + bs * capot_pos); anim.rotation_track_insert_key(cams["capot"][1], tt2, qc.orthonormalized().get_rotation_quaternion())
		var bs1: Basis = rl["basis"][i]; var ps1: Vector3 = rl["pos"][i]; var vel1: float = float(rl["vel"][i]); var golp1: float = float(rl["golpe"][i])
		var vib1: Vector3 = Vector3(rng.randfn(0, 1), rng.randfn(0, 1), rng.randfn(0, 1)) * (0.0006 + 0.000008 * vel1 + 0.003 * golp1)
		var atras_pos: Vector3 = Vector3(0.0, 0.62, -(absf(float(ml["atras_y"])) + 0.16)) + vib1; var qa: Basis = bs1 * Basis(Vector3.RIGHT, deg_to_rad(5.0))
		anim.position_track_insert_key(cams["atras"][0], tt2, ps1 + bs1 * atras_pos); anim.rotation_track_insert_key(cams["atras"][1], tt2, qa.orthonormalized().get_rotation_quaternion())
	# plan de cámaras: alternan; la galería se ve con el capot del perseguidor al entrar y salir y con la cámara trasera del líder cuando el pelotón sale a la luz
	var t_in: float = 0.0; var t_out: float = 0.0
	for i in range(nf):
		var s1: float = float(rl["s"][i])
		if t_in == 0.0 and s1 >= tz.galeria.x: t_in = float(i) / float(FPS)
		if t_out == 0.0 and s1 >= tz.galeria.y: t_out = float(i) / float(FPS)
	_p("galería: entra el líder a los " + str(snappedf(t_in, 0.1)) + " s y sale a los " + str(snappedf(t_out, 0.1)) + " s")
	var A: float = t_in - 6.0; var B: float = t_mira + 8.6; var C: float = B + 12.5
	var plan: Array = []; var npre: int = maxi(int(round(A / 11.0)), 2)
	if npre % 2 == 1: npre += 1                                    # termina en «atras» para que la galería arranque con «capot»
	for k in range(npre): plan.append([A * float(k) / float(npre), A * float(k + 1) / float(npre), "capot" if k % 2 == 0 else "atras"])
	plan.append([A, B, "capot"]); plan.append([B, C, "atras"])
	var npost: int = maxi(int(round((dur - C) / 11.0)), 1); var cam_sig: String = "capot"
	for k in range(npost):
		plan.append([C + (dur + 0.02 - C) * float(k) / float(npost), C + (dur + 0.02 - C) * float(k + 1) / float(npost), cam_sig]); cam_sig = "atras" if cam_sig == "capot" else "capot"
	var lib: AnimationLibrary = AnimationLibrary.new(); lib.add_animation("escena", anim); ap.add_animation_library("", lib)
	_p("cámaras listas; plan " + str(plan)); var doc2 := GLTFDocument.new(); var st2 := GLTFState.new(); doc2.append_from_scene(esc, st2); print("GLB err=", doc2.write_to_filesystem(st2, pre + ".glb"))
	var out: Dictionary = {"fps": FPS, "cuadros": nf, "plan": plan, "galeria": [tz.galeria.x, tz.galeria.y], "flota": []}
	for f3 in flota: out["flota"].append({"id": f3[0], "modelo": f3[1], "datos": _datos(res[f3[0]]), "meta": metas[f3[0]]})
	var fj := FileAccess.open(pre + ".json", FileAccess.WRITE); fj.store_string(JSON.stringify(out)); fj.close()
	var fe := FileAccess.open(pre + "_escenario.json", FileAccess.WRITE); fe.store_string(JSON.stringify({"arboles": sv.arboles, "rocas": sv.rocas, "lamparas": sv.lamparas, "rio": [sv.lat_rio(0)]})); fe.close(); quit()
func _datos(r: Dictionary) -> Dictionary:
	var o: Dictionary = {}
	for k in ["vel", "freno", "gas", "marcha", "rpm", "a_lat", "a_long", "piano", "golpe", "deslizamiento", "s", "lat"]:
		var a: Array = []
		for v in r[k]: a.append(snappedf(float(v), 0.001))
		o[k] = a
	return o
