class_name Conductor
extends RefCounted
## Conduce UN auto por la línea de carrera de un Trazado y devuelve, cuadro a cuadro, todo lo que hace falta para animarlo y sonorizarlo:
## posición/orientación del cuerpo (balanceo, cabeceo y rebote por suspensión), dirección de las ruedas delanteras, giro de cada rueda,
## extensión de la suspensión de cada rueda (las 4 ruedas SIEMPRE tocan el suelo, también sobre el piano), frenos, acelerador, marcha, rpm, g laterales.
## No depende del modelo: sólo necesita el radio, las posiciones de reposo de las ruedas (en el marco del auto: +Z adelante, +X izquierda, +Y arriba) y la distancia entre ejes.
const Trz := preload("res://pista/trazado.gd")
const DT := 1.0 / 120.0
var t: Trz
var radio: float = 0.36
var reposo: Dictionary = {}          # "FL","FR","RL","RR" -> Vector3 (centro de la rueda en reposo)
var entre_ejes: float = 3.0
var ancho_rueda: float = 0.30
var verificar_contacto: bool = true
var desfase_lateral: Callable        # tt -> metros extra a la derecha (para «asomarse» al lado del auto de adelante)
var distancia_atras: Callable        # tt -> metros que va detrás del líder (0 para el líder)
var etiqueta: String = "lider"
var dk: float = 1.0                    # factor de la desviación de la línea de carrera (0,5 = no se pega tanto al borde interior)
var lat_max: float = 99.0              # límite lateral del centro del auto respecto del eje de la calzada (m)

func _vel_linea(s: float) -> float:
	return t.lerp_arr(t.v, t.indice_de_linea(s))

func simular(duracion: float, fps: int, s0: float) -> Dictionary:
	var pasos: int = int(round(duracion * 120.0)); var por_cuadro: int = int(round(120.0 / float(fps)))
	var s_lider: float = s0; var s_prev: float = s0; var v_prev: float = 0.0
	var rumbo_f: float = 0.0; var rumbo_ok: bool = false
	var roll: float = 0.0; var roll_v: float = 0.0; var pitch: float = 0.0; var pitch_v: float = 0.0; var heave: float = 0.0; var heave_v: float = 0.0; var heave_init: bool = false
	var spin: Dictionary = {"FL": 0.0, "FR": 0.0, "RL": 0.0, "RR": 0.0}
	var marcha: int = 3; var freno_f: float = 0.0; var gas_f: float = 0.0; var steer_f: float = 0.0
	var salida: Dictionary = {"pos": [], "basis": [], "steer": [], "spin": [], "ext": [], "freno": [], "gas": [], "marcha": [], "rpm": [], "vel": [], "a_lat": [], "a_long": [], "piano": [], "golpe": [], "deslizamiento": [], "s": [], "suelo": [], "fi": [], "lat": [], "kap": []}
	var v_ant_f: float = 0.0; var a_lf: float = 0.0
	var err_contacto: float = 0.0; var ext_max: float = 0.0
	var ext_prev: Dictionary = {"FL": 0.0, "FR": 0.0, "RL": 0.0, "RR": 0.0}
	for paso in range(pasos + 1):
		var tt: float = float(paso) * DT
		if paso > 0: s_lider += _vel_linea(s_lider) * DT
		var gap: float = distancia_atras.call(tt) if distancia_atras.is_valid() else 0.0
		var s: float = s_lider - gap
		if paso == 0: s_prev = s - _vel_linea(s) * DT
		var v: float = (s - s_prev) / DT
		s_prev = s
		# posición sobre la línea de carrera (+ desplazamiento lateral extra)
		var fi: float = t.indice_de_linea(s)
		var lat: float = _lat_suave(s, tt)
		var p: Vector2 = t.centro(fi) + t.normal_der(fi) * lat
		var fi2: float = t.indice_de_linea(s + 1.0); var fi1: float = t.indice_de_linea(s - 1.0)
		var lat2: float = _lat_suave(s + 1.0, tt + 1.0 / maxf(v, 20.0)); var lat1: float = _lat_suave(s - 1.0, tt - 1.0 / maxf(v, 20.0))
		var pa: Vector2 = t.centro(fi1) + t.normal_der(fi1) * lat1; var pb: Vector2 = t.centro(fi2) + t.normal_der(fi2) * lat2
		var rumbo_obj: float = atan2((pb - pa).y, (pb - pa).x)
		if not rumbo_ok: rumbo_f = rumbo_obj; rumbo_ok = true
		var dr: float = wrapf(rumbo_obj - rumbo_f, -PI, PI); var rumbo_ant: float = rumbo_f; rumbo_f += dr * clampf(DT * 14.0, 0.0, 1.0)
		var yaw_rate: float = wrapf(rumbo_f - rumbo_ant, -PI, PI) / DT
		var kap: float = yaw_rate / maxf(v, 5.0)         # curvatura de la trayectoria (+ derecha)
		var a_long: float = (v - v_prev) / DT if paso > 0 else 0.0; v_prev = v
		a_long = clampf(a_long, -16.0, 10.0); a_lf = lerpf(a_lf, a_long, clampf(DT * 7.0, 0.0, 1.0)); a_long = a_lf
		var a_lat: float = v * v * kap
		# objetivos de balanceo y cabeceo; resortes amortiguados
		var roll_obj: float = -0.0022 * a_lat; var pitch_obj: float = -0.0012 * a_long
		roll_v += (-130.0 * (roll - roll_obj) - 19.0 * roll_v) * DT; roll += roll_v * DT
		pitch_v += (-170.0 * (pitch - pitch_obj) - 25.0 * pitch_v) * DT; pitch += pitch_v * DT
		# base del cuerpo
		var F: Vector3 = Vector3(cos(rumbo_f), 0, sin(rumbo_f)); var U: Vector3 = Vector3.UP
		var X: Vector3 = U.cross(F)                      # izquierda
		var B0: Basis = Basis(X, U, F)
		var base_y: float = t.lerp_arr(t.y, fi)
		var y_f: float = t.lerp_arr(t.y, t.indice_de_linea(s + entre_ejes * 0.5)); var y_r: float = t.lerp_arr(t.y, t.indice_de_linea(s - entre_ejes * 0.5))
		var pitch_terreno: float = -atan((y_f - y_r) / entre_ejes)            # cuesta arriba: nariz arriba (pitch negativo = nariz arriba)
		var B: Basis = B0 * Basis(Vector3.RIGHT, pitch + pitch_terreno) * Basis(Vector3.FORWARD, -roll)       # pitch>0: nariz abajo (giro alrededor de +X); roll>0 = lado derecho abajo
		# suelo bajo cada rueda y rebote ideal
		var suelo: Dictionary = {}; var ideal: float = 0.0; var piano_cnt: float = 0.0
		for k in reposo.keys():
			var r: Vector3 = reposo[k]; var w: Vector3 = B * r; var q: Vector2 = Vector2(p.x + w.x, p.y + w.z)
			var res: Array = t.suelo(q, fi)
			for off in [Vector2(B.x.x, B.x.z) * 0.15, Vector2(B.x.x, B.x.z) * -0.15, Vector2(B.x.x, B.x.z) * 0.28, Vector2(B.x.x, B.x.z) * -0.28, Vector2(B.z.x, B.z.z) * 0.12, Vector2(B.z.x, B.z.z) * -0.12]:      # la goma se apoya en lo MÁS ALTO que tiene debajo (borde de calzada, piano)
				var r2: Array = t.suelo(q + off, fi)
				if float(r2[0]) > float(res[0]): res = [r2[0], res[1], maxf(float(res[2]), float(r2[2]))]
			suelo[k] = res; ideal += float(res[0]) + _bajo(B) - w.y; piano_cnt += float(res[2])
		ideal /= 4.0
		var dif: float = ideal - base_y                   # sólo la parte rápida (piano, pasto, cabeceo) pasa por el resorte: la cuesta se sigue exacta
		if not heave_init: heave = dif; heave_init = true
		heave_v += (-420.0 * (heave - dif) - 30.0 * heave_v) * DT; heave += heave_v * DT
		var ext: Dictionary = {}; var golpe: float = 0.0
		for k in reposo.keys():
			var r2: Vector3 = reposo[k]; var w2: Vector3 = B * r2
			var e: float = (float(suelo[k][0]) + _bajo(B)) - (base_y + heave + w2.y)
			e = clampf(e, -0.20, 0.16); ext[k] = e / maxf(B.y.y, 0.9)
			if verificar_contacto:       # error de contacto: punto más bajo de la rueda frente al suelo (debe ser 0 salvo que se agote el recorrido)
				var bajo_real: float = base_y + heave + w2.y + ext[k] * B.y.y - _bajo(B); err_contacto = maxf(err_contacto, absf(bajo_real - float(suelo[k][0])))
				ext_max = maxf(ext_max, absf(float(ext[k])))
			golpe = maxf(golpe, absf(e - ext_prev[k]) / DT * 0.02)
		ext_prev = ext.duplicate()
		# ruedas: dirección y giro
		var steer: float = -atan(entre_ejes * kap) * 1.05; steer = clampf(steer, -0.6, 0.6); steer_f = lerpf(steer_f, steer, clampf(DT * 25.0, 0.0, 1.0))
		for k in spin.keys(): spin[k] += v / radio * DT
		# frenos, gas, marcha, rpm
		var fre: float = clampf((-a_long - 0.45) / 1.2, 0.0, 1.0); var gas: float = clampf((a_long + 0.8) / 4.0, 0.0, 1.0) if fre < 0.05 else 0.0
		if v > 60.0 and fre < 0.05: gas = maxf(gas, 0.35)
		freno_f = lerpf(freno_f, fre, clampf(DT * 60.0, 0.0, 1.0)); gas_f = lerpf(gas_f, gas, clampf(DT * 12.0, 0.0, 1.0))
		var rel: Array = [0.0, 3.6, 2.4, 1.75, 1.35, 1.10, 0.92, 0.78]; var fin: float = 3.7
		var rpm: float = v / radio * float(rel[marcha]) * fin * 60.0 / TAU
		if rpm > 8200.0 and marcha < 7: marcha += 1
		elif rpm < 4300.0 and marcha > 2: marcha -= 1
		rpm = v / radio * float(rel[marcha]) * fin * 60.0 / TAU
		rpm = clampf(rpm, 1200.0, 8600.0)
		if paso % por_cuadro == 0:
			var yc: float = t.lerp_arr(t.y, fi)
			salida["pos"].append(Vector3(p.x, base_y + heave, p.y))
			salida["basis"].append(B); salida["steer"].append(steer_f)
			salida["spin"].append(spin.duplicate()); salida["ext"].append(ext.duplicate())
			salida["freno"].append(freno_f); salida["gas"].append(gas_f); salida["marcha"].append(marcha); salida["rpm"].append(rpm); salida["vel"].append(v)
			salida["a_lat"].append(a_lat); salida["a_long"].append(a_long); salida["piano"].append(piano_cnt / 4.0); salida["golpe"].append(minf(golpe, 1.0))
			salida["deslizamiento"].append(clampf((absf(a_lat) - 8.0) / 5.0, 0.0, 1.0)); salida["s"].append(s); salida["suelo"].append(suelo.duplicate()); salida["fi"].append(fi); salida["lat"].append(lat); salida["kap"].append(kap)
	# luces de freno: se encienden un poco ANTES de que la desaceleración se note (ventana de 0,2 s hacia adelante) y siempre que el auto baje la velocidad
	var fr0: Array = salida["freno"].duplicate()
	for i in range(fr0.size()):
		var mx: float = 0.0
		for k in range(i, mini(i + 7, fr0.size())): mx = maxf(mx, float(fr0[k]))
		salida["freno"][i] = mx
	salida["err_contacto"] = err_contacto; salida["ext_max"] = ext_max
	return salida

func _bajo(B: Basis) -> float:
	var ay: float = B.x.y
	return radio * sqrt(maxf(1.0 - ay * ay, 0.0)) + ancho_rueda * 0.5 * absf(ay)

## límite lateral SUAVE (sin quiebres de trayectoria): lineal hasta 60 % del máximo y saturación tangente hiperbólica después
func _blando(x: float) -> float:
	var a: float = lat_max * 0.85; var ax: float = absf(x)
	if ax <= a: return x
	return signf(x) * (a + (lat_max - a) * tanh((ax - a) / (lat_max - a)))

## posición lateral promediada en ±14 m de la línea (los cambios de carril/offset se hacen graduales: nada de golpes de volante)
func _lat_suave(s: float, tt: float) -> float:
	var acc: float = 0.0; var pesos: float = 0.0
	for k in range(-3, 4):
		var ss: float = s + float(k) * 4.7; var ex: float = desfase_lateral.call(tt) if desfase_lateral.is_valid() else 0.0
		var w: float = 1.0 - absf(float(k)) / 4.0; acc += w * _blando(dk * t.lerp_arr(t.d, t.indice_de_linea(ss)) + ex); pesos += w
	return acc / pesos
