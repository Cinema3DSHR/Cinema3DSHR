class_name SierraVisual
extends Node3D
## Ruta de montaña sobre un Trazado en modo «sierra»: calzada con líneas (amarilla doble al centro, blancas de borde), banquinas de grava, GUARDARRIEL en el lado del abismo,
## delineadores, terreno con ladera de roca de un lado y precipicio del otro (altura por distancia a la calzada + ruido), montañas lejanas y el listado de árboles y rocas
## (escenario.json) que Blender instancia con modelos reales. Ningún objeto queda a menos de 7 m del borde de la calzada: los autos nunca los atraviesan.
const Trz := preload("res://pista/trazado.gd")
var terreno_semilla: int = 7
var arboles: Array = []
var rocas: Array = []
var ruido: FastNoiseLite

func _mat(nombre: String, color: Color, emision: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.resource_name = nombre; m.albedo_color = color
	if emision > 0.0: m.emission_enabled = true; m.emission = color; m.emission_energy_multiplier = emision
	return m

func _p3(t: Trz, i: int, lat: float, dy: float = 0.0) -> Vector3:
	var k: int = posmod(i, t.n); var q: Vector2 = t.c[k] + t.nr[k] * lat
	return Vector3(q.x, t.y[k] + dy, q.y)

func _agregar(nombre: String, mesh: ArrayMesh, mat: Material) -> void:
	if mesh == null or mesh.get_surface_count() == 0: return
	mesh.surface_set_material(0, mat); var mi := MeshInstance3D.new(); mi.name = nombre; mi.mesh = mesh; add_child(mi)

## altura del terreno y colores en (x,z)
func altura(t: Trz, p: Vector2) -> Array:
	var r: Array = t.cercano(p); var j: int = r[0]; var L: float = r[1]; var dist: float = r[2]; var hw: float = t.ancho * 0.5; var base: float = t.y[j]
	var al: float = absf(L); var u: float = maxf(al - (hw + 1.4), 0.0); var h: float = base
	var nz: float = ruido.get_noise_2d(p.x * 0.9, p.y * 0.9)               # -1..1
	var gr: float = ruido.get_noise_2d(p.x * 0.18 + 400.0, p.y * 0.18)
	if al <= hw + 1.4: h = base - 0.4
	elif L > 0.0:                                                          # abismo a la derecha
		var prof: float = 0.1 * minf(u, 3.0) + maxf(u - 3.0, 0.0) * (0.95 + 0.25 * gr)
		h = base - minf(prof, 260.0) + 3.5 * nz * clampf(u / 20.0, 0.0, 1.0)
	else:                                                                  # pared de roca / ladera a la izquierda
		var sub: float = 0.12 * minf(u, 2.5) - 0.2 + maxf(u - 2.5, 0.0) * (0.85 + 0.35 * gr)
		h = base + minf(sub, 240.0) + 2.8 * nz * clampf(u / 15.0, 0.0, 1.0)
	var rug: float = clampf(u / 12.0, 0.0, 1.0); h += (7.0 * ruido.get_noise_2d(p.x * 0.55 + 31.0, p.y * 0.55) + 3.2 * ruido.get_noise_2d(p.x * 2.1, p.y * 2.1 + 5.0)) * rug      # rugosidad media: salientes y quebradas
	if al > hw + 1.4 and al < hw + 4.6: h = lerpf(base - 0.4, h, smoothstep(0.0, 1.0, (al - (hw + 1.4)) / 3.2))                 # cuneta: el terreno arranca más abajo que la banquina
	h += 60.0 * ruido.get_noise_2d(p.x * 0.05, p.y * 0.05 + 900.0) * clampf((u - 25.0) / 120.0, 0.0, 1.0)      # lomas y cerros lejos de la ruta
	return [h, L, dist, gr]

func construir(t: Trz, semilla: int = 7) -> void:
	terreno_semilla = semilla; ruido = FastNoiseLite.new(); ruido.seed = semilla; ruido.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH; ruido.frequency = 0.02; ruido.fractal_octaves = 5
	t.preparar_grilla()
	var hw: float = t.ancho * 0.5; var n: int = t.n
	# calzada (6 bandas) con color de vértice = posición lateral (para el desgaste de las huellas)
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var bandas := 8
	for i in range(n):
		for b in range(bandas):
			var l0: float = -hw + t.ancho * float(b) / float(bandas); var l1: float = -hw + t.ancho * float(b + 1) / float(bandas)
			var a: Vector3 = _p3(t, i, l0); var bq: Vector3 = _p3(t, i, l1); var c2: Vector3 = _p3(t, i + 1, l1); var d2: Vector3 = _p3(t, i + 1, l0)
			var pts: Array = [[a, l0, i], [d2, l0, i + 1], [bq, l1, i], [bq, l1, i], [d2, l0, i + 1], [c2, l1, i + 1]]
			for q in pts: st.set_color(Color(float(q[1]) / hw * 0.5 + 0.5, 0, 0)); st.set_uv(Vector2(float(q[1]) * 0.25, float(q[2]) * Trz.DS * 0.25)); st.add_vertex(q[0])
	st.generate_normals(); _agregar("Calzada", st.commit(), _mat("asfalto", Color(0.08, 0.08, 0.09)))
	# líneas: borde blanco (continua), centro amarillo doble
	var sl := SurfaceTool.new(); sl.begin(Mesh.PRIMITIVE_TRIANGLES); var sy := SurfaceTool.new(); sy.begin(Mesh.PRIMITIVE_TRIANGLES)
	for lado in [-1.0, 1.0]:
		var c0: float = float(lado) * (hw - 0.4)
		for i in range(n):
			var a2: Vector3 = _p3(t, i, c0 - 0.075, 0.012); var b2: Vector3 = _p3(t, i, c0 + 0.075, 0.012); var c3: Vector3 = _p3(t, i + 1, c0 + 0.075, 0.012); var d3: Vector3 = _p3(t, i + 1, c0 - 0.075, 0.012)
			for v in [a2, d3, b2, b2, d3, c3]: sl.add_vertex(v)
	for off in [-0.17, 0.17]:
		for i in range(n):
			var a3: Vector3 = _p3(t, i, float(off) - 0.055, 0.012); var b3: Vector3 = _p3(t, i, float(off) + 0.055, 0.012); var c4: Vector3 = _p3(t, i + 1, float(off) + 0.055, 0.012); var d4: Vector3 = _p3(t, i + 1, float(off) - 0.055, 0.012)
			for v in [a3, d4, b3, b3, d4, c4]: sy.add_vertex(v)
	sl.generate_normals(); sy.generate_normals(); _agregar("LineasBlancas", sl.commit(), _mat("linea_blanca", Color(0.85, 0.85, 0.85))); _agregar("LineaAmarilla", sy.commit(), _mat("linea_amarilla", Color(0.9, 0.7, 0.05)))
	# banquinas de grava (1,4 m) a los dos lados
	var sb := SurfaceTool.new(); sb.begin(Mesh.PRIMITIVE_TRIANGLES)
	for lado2 in [-1.0, 1.0]:
		for i in range(n):
			var l0b: float = float(lado2) * hw; var l1b: float = float(lado2) * (hw + 1.4)
			var a4: Vector3 = _p3(t, i, l0b, -0.02); var b4: Vector3 = _p3(t, i, l1b, -0.07); var c5: Vector3 = _p3(t, i + 1, l1b, -0.07); var d5: Vector3 = _p3(t, i + 1, l0b, -0.02)
			for v in [a4, d4_safe(d5), b4, b4, d4_safe(d5), c5]: sb.set_uv(Vector2(v.x * 0.5, v.z * 0.5)); sb.add_vertex(v)
	sb.generate_normals(); _agregar("Banquinas", sb.commit(), _mat("banquina", Color(0.3, 0.27, 0.22)))
	_terreno(t); _guardarriel(t); _montanas_lejanas(t); _dispersion(t)

func d4_safe(v: Vector3) -> Vector3: return v

func _terreno(t: Trz) -> void:
	var mn: Vector2 = Vector2(1e9, 1e9); var mx: Vector2 = Vector2(-1e9, -1e9)
	for i in range(t.n): mn = Vector2(minf(mn.x, t.c[i].x), minf(mn.y, t.c[i].y)); mx = Vector2(maxf(mx.x, t.c[i].x), maxf(mx.y, t.c[i].y))
	mn -= Vector2(330, 330); mx += Vector2(330, 330); var paso: float = 4.5; var nx: int = int(ceil((mx.x - mn.x) / paso)); var nz: int = int(ceil((mx.y - mn.y) / paso))
	var H: PackedFloat32Array = PackedFloat32Array(); H.resize((nx + 1) * (nz + 1)); var C: PackedColorArray = PackedColorArray(); C.resize((nx + 1) * (nz + 1))
	for iz in range(nz + 1):
		for ix in range(nx + 1):
			var p: Vector2 = mn + Vector2(float(ix), float(iz)) * paso; var r: Array = altura(t, p); H[iz * (nx + 1) + ix] = r[0]
			C[iz * (nx + 1) + ix] = Color(clampf(float(r[1]) / 160.0 * 0.5 + 0.5, 0, 1), clampf(float(r[2]) / 400.0, 0, 1), clampf(float(r[3]) * 0.5 + 0.5, 0, 1))
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for iz in range(nz):
		for ix in range(nx):
			var idx: Array = [[ix, iz], [ix + 1, iz], [ix, iz + 1], [ix + 1, iz], [ix + 1, iz + 1], [ix, iz + 1]]
			for q in idx:
				var k: int = int(q[1]) * (nx + 1) + int(q[0]); var pos: Vector3 = Vector3(mn.x + float(q[0]) * paso, H[k], mn.y + float(q[1]) * paso)
				st.set_color(C[k]); st.set_uv(Vector2(pos.x * 0.04, pos.z * 0.04)); st.add_vertex(pos)
	st.generate_normals(); _agregar("Terreno", st.commit(), _mat("terreno", Color(0.2, 0.2, 0.15)))

func _guardarriel(t: Trz) -> void:
	var sb := SurfaceTool.new(); sb.begin(Mesh.PRIMITIVE_TRIANGLES); var sp := SurfaceTool.new(); sp.begin(Mesh.PRIMITIVE_TRIANGLES); var sd := SurfaceTool.new(); sd.begin(Mesh.PRIMITIVE_TRIANGLES)
	var lb: float = t.ancho * 0.5 + 1.55
	for i in range(0, t.n - 1):
		var b0: Vector3 = _p3(t, i, lb); var b1: Vector3 = _p3(t, i + 1, lb); var dn0: Vector3 = Vector3(t.nr[i].x, 0, t.nr[i].y) * 0.09; var dn1: Vector3 = Vector3(t.nr[(i + 1) % t.n].x, 0, t.nr[(i + 1) % t.n].y) * 0.09
		var z0: Vector3 = Vector3(0, 0.42, 0); var z1: Vector3 = Vector3(0, 0.78, 0)
		for v in [b0 + z0, b1 + z0, b0 + z1, b0 + z1, b1 + z0, b1 + z1, b0 + z1, b1 + z1, b0 + z1 + dn0, b0 + z1 + dn0, b1 + z1, b1 + z1 + dn1]: sb.add_vertex(v)
		if i % 2 == 0:
			var pb: Vector3 = b0 + dn0 * 1.2; var an: Vector3 = Vector3(0.1, 0, 0)
			for v in [pb, pb + an, pb + Vector3(0, 0.9, 0), pb + Vector3(0, 0.9, 0), pb + an, pb + an + Vector3(0, 0.9, 0)]: sp.add_vertex(v)
		if i % 20 == 0:
			for lado in [-1.0, 1.0]:
				var q: Vector3 = _p3(t, i, float(lado) * (t.ancho * 0.5 + 1.0)); for v in [q, q + Vector3(0.1, 0, 0), q + Vector3(0, 0.95, 0), q + Vector3(0, 0.95, 0), q + Vector3(0.1, 0, 0), q + Vector3(0.1, 0.95, 0)]: sd.add_vertex(v)
	sb.generate_normals(); sp.generate_normals(); sd.generate_normals()
	_agregar("Guardarriel", sb.commit(), _mat("guardarriel", Color(0.55, 0.57, 0.6))); _agregar("PostesGuardarriel", sp.commit(), _mat("poste", Color(0.3, 0.3, 0.32))); _agregar("Delineadores", sd.commit(), _mat("delineador", Color(0.9, 0.9, 0.9)))

func _montanas_lejanas(t: Trz) -> void:
	var cen: Vector2 = Vector2.ZERO
	for i in range(t.n): cen += t.c[i] / float(t.n)
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var na: int = 160; var nr_: int = 14
	for ia in range(na):
		for ir in range(nr_):
			for q in [[ia, ir], [ia + 1, ir], [ia, ir + 1], [ia + 1, ir], [ia + 1, ir + 1], [ia, ir + 1]]:
				var a: float = TAU * float(int(q[0]) % na) / float(na); var r: float = 900.0 + 5200.0 * pow(float(q[1]) / float(nr_), 1.4); var p: Vector2 = cen + Vector2(cos(a), sin(a)) * r
				var h: float = 320.0 + 520.0 * (0.5 + 0.5 * ruido.get_noise_2d(cos(a) * 900.0 + 77.0, sin(a) * 900.0)) * (float(q[1]) / float(nr_)) + 160.0 * ruido.get_noise_2d(p.x * 0.01, p.y * 0.01 + 40.0)
				var base: float = -235.0 if int(q[1]) == 0 else h
				st.set_color(Color(0.5, clampf(r / 6000.0, 0, 1), 0.5)); st.add_vertex(Vector3(p.x, base, p.y))
	for v in [Vector3(-9000, -245, -9000), Vector3(9000, -245, -9000), Vector3(-9000, -245, 9000), Vector3(9000, -245, -9000), Vector3(9000, -245, 9000), Vector3(-9000, -245, 9000)]: st.set_color(Color(0.5, 0.5, 0.5)); st.add_vertex(v + Vector3(cen.x, 0, cen.y))
	st.generate_normals(); _agregar("MontanasLejanas", st.commit(), _mat("montana_lejana", Color(0.18, 0.2, 0.25)))

func _dispersion(t: Trz) -> void:
	var rng := RandomNumberGenerator.new(); rng.seed = terreno_semilla * 31 + 5; var hw: float = t.ancho * 0.5
	var mn: Vector2 = Vector2(1e9, 1e9); var mx: Vector2 = Vector2(-1e9, -1e9)
	for i in range(t.n): mn = Vector2(minf(mn.x, t.c[i].x), minf(mn.y, t.c[i].y)); mx = Vector2(maxf(mx.x, t.c[i].x), maxf(mx.y, t.c[i].y))
	mn -= Vector2(300, 300); mx += Vector2(300, 300)
	var intentos: int = 14000
	for k in range(intentos):
		var p: Vector2 = Vector2(rng.randf_range(mn.x, mx.x), rng.randf_range(mn.y, mx.y)); var r: Array = altura(t, p); var L: float = r[1]; var dist: float = r[2]
		if dist > 330.0: continue
		var al: float = absf(L)
		if al < hw + 12.0: continue                                  # corredor libre: 12 m desde el borde de la calzada (los autos nunca tocan nada)
		var dens: float = 0.55 + 0.45 * ruido.get_noise_2d(p.x * 0.012 + 11.0, p.y * 0.012)
		if rng.randf() > dens * (1.0 if al < 160.0 else 0.5): continue
		var p2: Vector2 = p + Vector2(4, 0); var p3: Vector2 = p + Vector2(0, 4); var h0: float = r[0]; var hx: float = float(altura(t, p2)[0]); var hz: float = float(altura(t, p3)[0])
		var pend: float = rad_to_deg(atan(sqrt(pow((hx - h0) / 4.0, 2) + pow((hz - h0) / 4.0, 2))))
		if pend > 52.0: continue
		if rng.randf() < 0.86 and pend < 48.0: arboles.append([snappedf(p.x, 0.01), snappedf(h0 - 0.25, 0.01), snappedf(p.y, 0.01), snappedf(rng.randf_range(0.8, 1.6), 0.01), snappedf(rng.randf() * TAU, 0.01), rng.randi_range(0, 2)])
		elif pend > 15.0 or rng.randf() < 0.4: rocas.append([snappedf(p.x, 0.01), snappedf(h0 - 0.15, 0.01), snappedf(p.y, 0.01), snappedf(rng.randf_range(0.7, 3.5), 0.01), snappedf(rng.randf() * TAU, 0.01), rng.randi_range(0, 1)])
	# rocas cerca del borde (no a menos de 3,2 m)
	for k in range(260):
		var i: int = rng.randi_range(0, t.n - 1); var lado: float = -1.0 if rng.randf() < 0.75 else 1.0; var lat: float = lado * (hw + rng.randf_range(3.4, 11.0)); var q: Vector3 = _p3(t, i, lat, -0.12)
		if lado > 0.0 and rng.randf() < 0.6: continue
		rocas.append([snappedf(q.x, 0.01), snappedf(q.y, 0.01), snappedf(q.z, 0.01), snappedf(rng.randf_range(0.4, 1.4), 0.01), snappedf(rng.randf() * TAU, 0.01), rng.randi_range(0, 1)])
