class_name Trazado
extends RefCounted
## Trazado del circuito: curva cerrada, muestreada cada DS metros (x,z en el plano; y = altura). Curvatura con signo (+ = derecha), normales,
## línea de carrera (curvatura mínima por relajación, con permiso de pisar el «piano» en las curvas cerradas), límite de velocidad por curvatura y
## perfil de velocidad (acelera / frena con límites reales). Sirve para cualquier auto: no depende del modelo.
const DS := 2.0
var n: int = 0
var largo: float = 0.0
var ancho: float = 13.0            # ancho de la calzada (m)
var modo: String = "pista"         # «pista» (circuito) o «sierra» (ruta de montaña: más desnivel, sin pianos)
var c: PackedVector2Array          # centro (x,z)
var tang: PackedVector2Array       # tangente unitaria
var nr: PackedVector2Array         # normal a la DERECHA
var rumbo: PackedFloat32Array      # ángulo atan2(z,x) de la tangente
var kap: PackedFloat32Array        # curvatura del centro (+ derecha)
var y: PackedFloat32Array          # altura de la calzada
var d: PackedFloat32Array          # desplazamiento lateral de la línea de carrera (+ derecha)
var klin: PackedFloat32Array       # curvatura de la línea de carrera
var v: PackedFloat32Array          # velocidad objetivo (m/s) sobre la línea de carrera
var s_lin: PackedFloat32Array      # longitud acumulada sobre la línea de carrera
var piano_izq: PackedFloat32Array  # 1 = hay piano en el borde izquierdo
var piano_der: PackedFloat32Array

## Armónicos del trazado (k, amplitud x, fase x, amplitud z, fase z) elegidos por búsqueda: 7 curvas, una horquilla de ~30 m y recta larga; escala para ~2,8 km
const ARM: Array = [
	[2, 56.605, 3.0903, -71.974, 4.1311],
	[3, 56.665, 5.6577, -5.327, 5.1459],
	[4, 9.246, 6.2118, 7.446, 3.6633],
	[5, 17.776, 4.6166, -40.300, 2.2968],
	[6, 12.989, 1.4009, 0.669, 1.7933],
	[7, 3.842, 5.7626, 38.818, 3.3839],
	[8, 12.001, 2.8160, 8.334, 3.8093],
	[9, -0.167, 1.4101, -2.541, 4.1755]
]
const ESC := 0.88081

static func _curva(th: float) -> Vector2:
	var x: float = 520.0 * cos(th); var z: float = 300.0 * sin(th)
	for a in ARM:
		x += float(a[1]) * cos(float(a[0]) * th + float(a[2])); z += float(a[3]) * sin(float(a[0]) * th + float(a[4]))
	return Vector2(x, z) * ESC

func construir() -> void:
	if modo == "colina": _cargar_colina(); return
	# 1) muestreo fino y re-muestreo a paso constante
	var fino := PackedVector2Array(); var m := 6000
	for i in range(m): fino.append(_curva(TAU * float(i) / float(m)))
	var acum := PackedFloat32Array(); acum.append(0.0)
	for i in range(1, m + 1): acum.append(acum[i - 1] + fino[i % m].distance_to(fino[i - 1]))
	largo = acum[m]; n = int(round(largo / DS)); var paso: float = largo / float(n)
	c = PackedVector2Array(); var j := 0
	for i in range(n):
		var s: float = float(i) * paso
		while j < m - 1 and acum[j + 1] < s: j += 1
		var u: float = (s - acum[j]) / maxf(acum[j + 1] - acum[j], 1e-6)
		c.append(fino[j].lerp(fino[(j + 1) % m], u))
	# 2) tangente, normal, curvatura (suavizada)
	tang.resize(n); nr.resize(n); rumbo.resize(n); kap.resize(n); y.resize(n); d.resize(n); klin.resize(n); v.resize(n); s_lin.resize(n)
	for i in range(n):
		var t: Vector2 = (c[(i + 1) % n] - c[(i - 1 + n) % n]).normalized(); tang[i] = t; nr[i] = Vector2(-t.y, t.x); rumbo[i] = atan2(t.y, t.x)
	for i in range(n):
		var dh: float = wrapf(rumbo[(i + 2) % n] - rumbo[(i - 2 + n) % n], -PI, PI)
		kap[i] = dh / (4.0 * paso)
	kap = _suavizar(kap, 4)
	# 3) altura: ondulaciones suaves (pendientes < 3 %)
	for i in range(n):
		var th: float = TAU * float(i) / float(n)
		if modo == "sierra": y[i] = 24.0 * sin(th + 0.6) + 5.5 * sin(3.0 * th + 1.7) + 1.2 * sin(9.0 * th)      # puerto de montaña: pendientes < 9 %
		else: y[i] = 5.0 * sin(2.0 * th + 0.6) + 2.5 * sin(5.0 * th + 1.7)
	# 4) pianos en curvas cerradas (lado interior)
	piano_izq.resize(n); piano_der.resize(n)
	for i in range(n):
		var ak: float = absf(kap[i]); var on: float = 1.0 if ak > 1.0 / 190.0 else 0.0
		piano_izq[i] = on if kap[i] < 0.0 else 0.0
		piano_der[i] = on if kap[i] > 0.0 else 0.0
	if modo == "sierra":
		for i in range(n): piano_izq[i] = 0.0; piano_der[i] = 0.0
	piano_izq = _suavizar(piano_izq, 6); piano_der = _suavizar(piano_der, 6)
	for i in range(n):
		piano_izq[i] = 1.0 if piano_izq[i] > 0.35 else 0.0; piano_der[i] = 1.0 if piano_der[i] > 0.35 else 0.0
	_linea_de_carrera()
	_perfil_velocidad()

var galeria: Vector2 = Vector2(-1, -1)      # tramo cubierto (m a lo largo del centro)
var vmax: float = 92.0
## Ruta abierta de montaña «colina»: puntos [x, z, y] cada 2 m generados por herramientas/generar_ruta_colina.py
func _cargar_colina() -> void:
	var fj := FileAccess.open("res://datos/colina_ruta.json", FileAccess.READ); var J: Dictionary = JSON.parse_string(fj.get_as_text()); fj.close()
	var P: Array = J["p"]; n = P.size(); galeria = Vector2(float(J["galeria"][0]), float(J["galeria"][1])); largo = float(n) * DS
	c = PackedVector2Array(); y = PackedFloat32Array(); c.resize(n); y.resize(n)
	for i in range(n): c[i] = Vector2(float(P[i][0]), float(P[i][1])); y[i] = float(P[i][2])
	tang.resize(n); nr.resize(n); rumbo.resize(n); kap.resize(n); d.resize(n); klin.resize(n); v.resize(n); s_lin.resize(n); piano_izq.resize(n); piano_der.resize(n)
	for i in range(n):
		var a: int = maxi(i - 1, 0); var b: int = mini(i + 1, n - 1); var tt: Vector2 = (c[b] - c[a]).normalized()
		tang[i] = tt; nr[i] = Vector2(-tt.y, tt.x); rumbo[i] = atan2(tt.y, tt.x); piano_izq[i] = 0.0; piano_der[i] = 0.0
	for i in range(n):
		var a2: int = maxi(i - 2, 0); var b2: int = mini(i + 2, n - 1)
		kap[i] = wrapf(rumbo[b2] - rumbo[a2], -PI, PI) / (float(b2 - a2) * DS)
	kap = _suavizar(kap, 4)
	for i in range(0, 6): kap[i] = 0.0; kap[n - 1 - i] = 0.0
	_linea_de_carrera()
	_perfil_velocidad()

func _suavizar(a: PackedFloat32Array, r: int) -> PackedFloat32Array:
	var o := PackedFloat32Array(); o.resize(a.size()); var nn: int = a.size()
	for i in range(nn):
		var s: float = 0.0
		for k in range(-r, r + 1): s += a[(i + k + nn) % nn]
		o[i] = s / float(2 * r + 1)
	return o

func _linea_de_carrera() -> void:
	var hw: float = ancho * 0.5
	var dpos := PackedFloat32Array(); dpos.resize(n); var dneg := PackedFloat32Array(); dneg.resize(n)
	var pd := _suavizar(piano_der, 10); var pi_ := _suavizar(piano_izq, 10)
	for i in range(n):                                   # sólo por el lado INTERIOR de la curva (donde hay piano) el auto puede pisar el borde
		dpos[i] = hw - 1.55 + 1.9 * clampf(pd[i] * 1.4, 0.0, 1.0); dneg[i] = hw - 1.55 + 1.9 * clampf(pi_[i] * 1.4, 0.0, 1.0)
	for i in range(n): d[i] = 0.0
	for it in range(1600):
		for i in range(n):
			var pa: Vector2 = c[(i - 1 + n) % n] + nr[(i - 1 + n) % n] * d[(i - 1 + n) % n]
			var pb: Vector2 = c[(i + 1) % n] + nr[(i + 1) % n] * d[(i + 1) % n]
			var objetivo: Vector2 = (pa + pb) * 0.5
			var nd: float = (objetivo - c[i]).dot(nr[i])
			d[i] = clampf(lerpf(d[i], nd, 0.7), -dneg[i], dpos[i])
	d = _suavizar(d, 3)
	# curvatura y longitud de la línea
	var p := PackedVector2Array(); p.resize(n)
	for i in range(n): p[i] = c[i] + nr[i] * d[i]
	var h := PackedFloat32Array(); h.resize(n)
	for i in range(n): h[i] = atan2((p[(i + 1) % n] - p[(i - 1 + n) % n]).y, (p[(i + 1) % n] - p[(i - 1 + n) % n]).x)
	var acc: float = 0.0
	for i in range(n):
		s_lin[i] = acc; acc += p[(i + 1) % n].distance_to(p[i])
		var dh: float = wrapf(h[(i + 2) % n] - h[(i - 2 + n) % n], -PI, PI)
		klin[i] = dh / maxf(p[(i + 2) % n].distance_to(p[(i - 2 + n) % n]), 1.0)
	klin = _suavizar(klin, 3)

func largo_linea() -> float:
	return s_lin[n - 1] + c[0].distance_to(c[n - 1])

func _perfil_velocidad() -> void:
	var a_lat: float = 10.5
	for i in range(n): v[i] = minf(vmax, sqrt(a_lat / maxf(absf(klin[i]), 1e-4)))
	var ds: float = largo_linea() / float(n)
	for pasada in range(3):
		for i in range(2 * n):                      # acelerar hacia adelante (potencia limitada)
			var a: int = i % n; var b: int = (i + 1) % n
			var acel: float = 6.5 * (1.0 - clampf(v[a] / 100.0, 0.0, 0.95)) - 9.81 * (y[b] - y[a]) / ds       # cuesta arriba: menos aceleración
			v[b] = minf(v[b], sqrt(v[a] * v[a] + 2.0 * acel * ds))
		for i in range(2 * n):                      # frenar hacia atrás
			var a2: int = (2 * n - i) % n; var b2: int = (a2 - 1 + n) % n
			var fre: float = 11.5 + 0.0016 * v[a2] * v[a2]
			v[b2] = minf(v[b2], sqrt(v[a2] * v[a2] + 2.0 * fre * ds))

## posición (x,z) del centro de la calzada en la distancia s (m) a lo largo del centro
func idx(s: float) -> int:
	return int(posmod(int(round(s / (largo / float(n)))), n))

## índice (float) del centro correspondiente a la distancia s (m) medida sobre la línea de carrera
func indice_de_linea(s: float) -> float:
	var L: float = largo_linea(); var ss: float = fposmod(s, L)
	var i: int = clampi(s_lin.bsearch(ss) - 1, 0, n - 1)
	var s0: float = s_lin[i]; var s1: float = s_lin[i + 1] if i + 1 < n else L
	return float(i) + (ss - s0) / maxf(s1 - s0, 1e-6)

func lerp_arr(a: PackedFloat32Array, f: float) -> float:
	var i: int = int(floor(f)); var u: float = f - float(i)
	return lerpf(a[posmod(i, n)], a[posmod(i + 1, n)], u)

func centro(f: float) -> Vector2:
	var i: int = int(floor(f)); var u: float = f - float(i)
	return c[posmod(i, n)].lerp(c[posmod(i + 1, n)], u)

func normal_der(f: float) -> Vector2:
	var i: int = int(floor(f)); var u: float = f - float(i)
	return nr[posmod(i, n)].lerp(nr[posmod(i + 1, n)], u).normalized()

## altura del suelo en (x,z) cerca del índice f: calzada, piano o pasto, IGUAL a la malla que dibuja PistaVisual (interpolación lineal entre secciones).
## Devuelve [altura, lateral, sobre_piano]
func suelo(p: Vector2, f: float) -> Array:
	var fi: float = f
	for it in range(8):                                   # afinar la sección: la sección es la «línea radial» que pasa por p (con tangente y centro interpolados)
		var j0: int = int(floor(fi)); var uu: float = fi - float(j0); var a0: int = posmod(j0, n); var b0: int = posmod(j0 + 1, n)
		var cc: Vector2 = c[a0].lerp(c[b0], uu); var tt: Vector2 = tang[a0].lerp(tang[b0], uu).normalized(); fi += (p - cc).dot(tt) / DS
	var ia: int = int(floor(fi)); var u: float = fi - float(ia); var a: int = posmod(ia, n); var b: int = posmod(ia + 1, n)
	var cf: Vector2 = c[a].lerp(c[b], u); var nf: Vector2 = nr[a].lerp(nr[b], u)
	var lat: float = (p - cf).dot(nf) / maxf(nf.length_squared(), 1e-6)
	for pasada in range(2):                               # resolver EXACTO el punto dentro del cuadrilátero de la malla: p = lerp(c_a + n_a·L, c_b + n_b·L; u)
		for it in range(5):
			a = posmod(ia, n); b = posmod(ia + 1, n)
			var pa: Vector2 = c[a] + nr[a] * lat; var pb: Vector2 = c[b] + nr[b] * lat; var F: Vector2 = pa.lerp(pb, u) - p
			var ju: Vector2 = pb - pa; var jl: Vector2 = nr[a] * (1.0 - u) + nr[b] * u; var det: float = ju.x * jl.y - ju.y * jl.x
			if absf(det) < 1e-6: break
			u -= (F.x * jl.y - F.y * jl.x) / det; lat -= (ju.x * F.y - ju.y * F.x) / det
		var fl_u: int = int(floor(u)); ia += fl_u; u -= float(fl_u)
	a = posmod(ia, n); b = posmod(ia + 1, n)
	var hw: float = ancho * 0.5; var h: float = lerpf(y[a], y[b], u)
	var al: float = absf(lat); var fl: float = lerpf(piano_der[a], piano_der[b], u) if lat > 0.0 else lerpf(piano_izq[a], piano_izq[b], u)
	var sobre: float = 0.0
	if al <= hw: pass
	elif al <= hw + 1.65 and fl > 0.5:
		h += 0.035; sobre = 1.0
	else: h += -0.05 - 0.55 * clampf((al - hw) / 45.0, 0.0, 1.0)
	return [h, lat, sobre]


# ───────── búsqueda rápida del tramo de calzada más cercano a un punto (grilla) ─────────
var _grilla: Dictionary = {}
const CELDA := 40.0
func preparar_grilla() -> void:
	_grilla.clear()
	for i in range(n):
		var k: Vector2i = Vector2i(int(floor(c[i].x / CELDA)), int(floor(c[i].y / CELDA)))
		if not _grilla.has(k): _grilla[k] = PackedInt32Array()
		_grilla[k].append(i)

## [índice, lateral (+ derecha), distancia] del punto de la calzada más cercano a p (radio de búsqueda creciente)
const C2 := 100.0
var _g2: Dictionary = {}
## búsqueda del punto más cercano de la ruta (modo «colina»): rejilla de 100 m con una muestra cada 8 m, anillos consecutivos hasta quedar garantizado el más cercano y afinado con las muestras vecinas
func _cercano2(p: Vector2) -> Array:
	if _g2.is_empty():
		for i in range(0, n, 4):
			var kk: Vector2i = Vector2i(int(floor(c[i].x / C2)), int(floor(c[i].y / C2)))
			if not _g2.has(kk): _g2[kk] = PackedInt32Array()
			_g2[kk].append(i)
	var k0: Vector2i = Vector2i(int(floor(p.x / C2)), int(floor(p.y / C2))); var mejor: int = -1; var dm: float = 1e18
	for r in range(0, 60):
		for dx in range(-r, r + 1):
			for dz in range(-r, r + 1):
				if r > 0 and absi(dx) < r and absi(dz) < r: continue
				var k: Vector2i = Vector2i(k0.x + dx, k0.y + dz)
				if not _g2.has(k): continue
				for i in _g2[k]:
					var dd: float = p.distance_squared_to(c[i])
					if dd < dm: dm = dd; mejor = i
		if mejor >= 0 and sqrt(dm) <= float(r) * C2 + 0.0: break
	if mejor < 0: return [0, 0.0, 1e9]
	var best: int = mejor; var bd: float = 1e18
	for i in range(maxi(mejor - 6, 0), mini(mejor + 7, n)):
		var d2: float = p.distance_squared_to(c[i])
		if d2 < bd: bd = d2; best = i
	return [best, (p - c[best]).dot(nr[best]), sqrt(bd)]

func cercano(p: Vector2) -> Array:
	if modo == "colina": return _cercano2(p)
	var k0: Vector2i = Vector2i(int(floor(p.x / CELDA)), int(floor(p.y / CELDA))); var mejor: int = -1; var dm: float = 1e18
	for r in [1, 3, 8, 25]:
		for dx in range(-r, r + 1):
			for dz in range(-r, r + 1):
				if r > 1 and absi(dx) < r and absi(dz) < r: continue
				var k: Vector2i = Vector2i(k0.x + dx, k0.y + dz)
				if not _grilla.has(k): continue
				for i in _grilla[k]:
					var dd: float = p.distance_squared_to(c[i])
					if dd < dm: dm = dd; mejor = i
		if mejor >= 0 and sqrt(dm) < float(r) * CELDA * 0.9: break
	if mejor < 0: return [0, 0.0, 1e9]
	return [mejor, (p - c[mejor]).dot(nr[mejor]), sqrt(dm)]
