class_name PistaVisual
extends Node3D
## Construye la malla del circuito (calzada, líneas, pianos, pasto, guardarriel, postes, árboles, luces lejanas) a partir de un Trazado.
## Los materiales llevan nombre fijo (asfalto, linea_blanca, piano_rojo, piano_blanco, pasto, guardarriel, poste, luz_poste, arbol, luz_lejana, cartel)
## para que Blender los reemplace. No depende de ningún auto.
const Trz := preload("res://pista/trazado.gd")

func _mat(nombre: String, color: Color, emision: float = 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new(); m.resource_name = nombre; m.albedo_color = color
	if emision > 0.0: m.emission_enabled = true; m.emission = color; m.emission_energy_multiplier = emision
	return m

func _p3(t: Trz, i: int, lat: float, dy: float = 0.0) -> Vector3:
	var k: int = posmod(i, t.n); var q: Vector2 = t.c[k] + t.nr[k] * lat
	return Vector3(q.x, t.y[k] + dy, q.y)

func construir(t: Trz, semilla: int = 5) -> void:
	var hw: float = t.ancho * 0.5; var n: int = t.n
	# calzada: 6 bandas laterales
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var bandas := 6
	for i in range(n):
		for b in range(bandas):
			var l0: float = -hw + t.ancho * float(b) / float(bandas); var l1: float = -hw + t.ancho * float(b + 1) / float(bandas)
			var a: Vector3 = _p3(t, i, l0); var bq: Vector3 = _p3(t, i, l1); var c2: Vector3 = _p3(t, i + 1, l1); var d2: Vector3 = _p3(t, i + 1, l0)
			for v in [a, d2, bq, bq, d2, c2]: st.set_uv(Vector2(v.x * 0.1, v.z * 0.1)); st.add_vertex(v)
	st.generate_normals(); _agregar("Calzada", st.commit(), _mat("asfalto", Color(0.08, 0.08, 0.09)))
	# líneas blancas de borde + línea de largada
	var sl := SurfaceTool.new(); sl.begin(Mesh.PRIMITIVE_TRIANGLES)
	for lado in [-1.0, 1.0]:
		var c0: float = float(lado) * (hw - 0.45)
		for i in range(n):
			var a2: Vector3 = _p3(t, i, c0 - 0.08, 0.012); var b2: Vector3 = _p3(t, i, c0 + 0.08, 0.012); var c3: Vector3 = _p3(t, i + 1, c0 + 0.08, 0.012); var d3: Vector3 = _p3(t, i + 1, c0 - 0.08, 0.012)
			for v in [a2, d3, b2, b2, d3, c3]: sl.add_vertex(v)
	for i in range(0, 6):     # largada: franja blanca atravesada
		var q0: Vector3 = _p3(t, i, -hw + 0.5, 0.013); var q1: Vector3 = _p3(t, i, hw - 0.5, 0.013); var q2: Vector3 = _p3(t, i + 1, hw - 0.5, 0.013); var q3: Vector3 = _p3(t, i + 1, -hw + 0.5, 0.013)
		if i == 2:
			for v in [q0, q3, q1, q1, q3, q2]: sl.add_vertex(v)
	sl.generate_normals(); _agregar("Lineas", sl.commit(), _mat("linea_blanca", Color(0.9, 0.9, 0.9)))
	# pianos rojo/blanco (tramos de 3 m)
	var sr := SurfaceTool.new(); sr.begin(Mesh.PRIMITIVE_TRIANGLES); var sw := SurfaceTool.new(); sw.begin(Mesh.PRIMITIVE_TRIANGLES)
	for lado2 in [-1.0, 1.0]:
		for i in range(n):
			var flag: float = t.piano_der[i] if lado2 > 0.0 else t.piano_izq[i]
			if flag < 0.5: continue
			var l0b: float = float(lado2) * hw; var l1b: float = float(lado2) * (hw + 1.65)
			var a3: Vector3 = _p3(t, i, l0b, 0.035); var b3: Vector3 = _p3(t, i, l1b, 0.035); var c4: Vector3 = _p3(t, i + 1, l1b, 0.035); var d4: Vector3 = _p3(t, i + 1, l0b, 0.035)
			var dst: SurfaceTool = sr if (int(floor(float(i) * Trz.DS / 3.0)) % 2) == 0 else sw
			for v in [a3, d4, b3, b3, d4, c4]: dst.add_vertex(v)
	sr.generate_normals(); sw.generate_normals(); _agregar("PianoRojo", sr.commit(), _mat("piano_rojo", Color(0.75, 0.05, 0.05))); _agregar("PianoBlanco", sw.commit(), _mat("piano_blanco", Color(0.85, 0.85, 0.85)))
	# pasto a cada lado (ancho 40 m)
	var sg := SurfaceTool.new(); sg.begin(Mesh.PRIMITIVE_TRIANGLES)
	for lado3 in [-1.0, 1.0]:
		for i in range(0, n, 2):
			var l0c: float = float(lado3) * (hw + 0.02); var l1c: float = float(lado3) * (hw + 45.0)
			var a4: Vector3 = _p3(t, i, l0c, -0.05); var b4: Vector3 = _p3(t, i, l1c, -0.6); var c5: Vector3 = _p3(t, i + 2, l1c, -0.6); var d5: Vector3 = _p3(t, i + 2, l0c, -0.05)
			for v in [a4, d5, b4, b4, d5, c5]: sg.set_uv(Vector2(v.x * 0.05, v.z * 0.05)); sg.add_vertex(v)
	sg.generate_normals(); _agregar("Pasto", sg.commit(), _mat("pasto", Color(0.05, 0.12, 0.04)))
	# guardarriel en el EXTERIOR de las curvas y algunos tramos
	var sb := SurfaceTool.new(); sb.begin(Mesh.PRIMITIVE_TRIANGLES); var sp := SurfaceTool.new(); sp.begin(Mesh.PRIMITIVE_TRIANGLES)
	for lado4 in [-1.0, 1.0]:
		for i in range(0, n - 1):
			var ak: float = t.kap[i]; var fuera: bool = (ak > 1.0 / 400.0 and lado4 < 0.0) or (ak < -1.0 / 400.0 and lado4 > 0.0)
			if not fuera: continue
			var lb: float = float(lado4) * (hw + 5.5)
			var base0: Vector3 = _p3(t, i, lb); var base1: Vector3 = _p3(t, i + 1, lb)
			var arriba: Vector3 = Vector3(0, 0.78, 0); var abajo: Vector3 = Vector3(0, 0.38, 0)
			for v in [base0 + abajo, base1 + abajo, base0 + arriba, base0 + arriba, base1 + abajo, base1 + arriba]: sb.add_vertex(v)
			for v in [base0 + arriba, base1 + arriba, base0 + arriba + Vector3(0, 0.0, 0) + t_normal(t, i, lado4) * 0.12, base0 + arriba + t_normal(t, i, lado4) * 0.12, base1 + arriba, base1 + arriba + t_normal(t, i + 1, lado4) * 0.12]: sb.add_vertex(v)
			if i % 3 == 0:
				var pb: Vector3 = base0 - t_normal(t, i, lado4) * 0.05
				for v in [pb, pb + Vector3(0.1, 0, 0), pb + Vector3(0, 0.85, 0), pb + Vector3(0, 0.85, 0), pb + Vector3(0.1, 0, 0), pb + Vector3(0.1, 0.85, 0)]: sp.add_vertex(v)
	sb.generate_normals(); sp.generate_normals(); _agregar("Guardarriel", sb.commit(), _mat("guardarriel", Color(0.55, 0.57, 0.6))); _agregar("PostesGuardarriel", sp.commit(), _mat("poste", Color(0.3, 0.3, 0.32)))
	# árboles (conos oscuros) y luces lejanas
	var rng := RandomNumberGenerator.new(); rng.seed = semilla
	var sa := SurfaceTool.new(); sa.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in range(900):
		var i2: int = rng.randi_range(0, n - 1); var lado5: float = 1.0 if rng.randf() < 0.5 else -1.0
		var dist: float = hw + 14.0 + rng.randf() * 90.0; var q: Vector3 = _p3(t, i2, lado5 * dist, -0.6); var alt: float = 7.0 + rng.randf() * 8.0; var rad: float = 1.8 + rng.randf() * 1.6
		var seg := 7
		for j in range(seg):
			var a5: float = TAU * float(j) / float(seg); var b5: float = TAU * float(j + 1) / float(seg)
			for v in [q + Vector3(cos(a5) * rad, 1.2, sin(a5) * rad), q + Vector3(0, alt, 0), q + Vector3(cos(b5) * rad, 1.2, sin(b5) * rad)]: sa.add_vertex(v)
	sa.generate_normals(); _agregar("Arboles", sa.commit(), _mat("arbol", Color(0.01, 0.03, 0.015)))
	var sll := SurfaceTool.new(); sll.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in range(260):
		var ang: float = rng.randf() * TAU; var rr: float = 700.0 + rng.randf() * 500.0; var cx: float = rr * cos(ang); var cz: float = rr * sin(ang) * 0.6; var hh: float = 2.0 + rng.randf() * 40.0; var sz: float = 1.2 + rng.randf() * 2.2
		for v in [Vector3(cx - sz, hh, cz), Vector3(cx + sz, hh, cz), Vector3(cx, hh + sz, cz)]: sll.add_vertex(v)
	sll.generate_normals(); _agregar("LucesLejanas", sll.commit(), _mat("luz_lejana", Color(1.0, 0.8, 0.5), 3.0))
	# postes de luz dentro del circuito (pocos) y carteles de frenado
	var spo := SurfaceTool.new(); spo.begin(Mesh.PRIMITIVE_TRIANGLES); var slu := SurfaceTool.new(); slu.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i3 in range(40, n, 150):
		var side: float = 1.0 if (i3 / 150) % 2 == 0 else -1.0; var q2: Vector3 = _p3(t, i3, side * (hw + 9.0))
		for v in [q2, q2 + Vector3(0.18, 0, 0), q2 + Vector3(0, 9.0, 0), q2 + Vector3(0, 9.0, 0), q2 + Vector3(0.18, 0, 0), q2 + Vector3(0.18, 9.0, 0)]: spo.add_vertex(v)
		var top: Vector3 = q2 + Vector3(0, 9.0, 0)
		for v in [top, top + Vector3(0.9, 0, 0), top + Vector3(0.45, -0.25, 0.4)]: slu.add_vertex(v)
	spo.generate_normals(); slu.generate_normals(); _agregar("PostesLuz", spo.commit(), _mat("poste", Color(0.25, 0.25, 0.27))); _agregar("LucesPoste", slu.commit(), _mat("luz_poste", Color(1.0, 0.85, 0.6), 6.0))
	# carteles de frenado (3 · 2 · 1 de 50 m) antes de cada curva cerrada
	var sc := SurfaceTool.new(); sc.begin(Mesh.PRIMITIVE_TRIANGLES)
	var i4: int = 0
	while i4 < n:
		if absf(t.kap[i4]) > 1.0 / 95.0 and absf(t.kap[(i4 - 1 + n) % n]) <= 1.0 / 95.0:
			for m in range(3):
				var ib: int = posmod(i4 - int((150.0 - 50.0 * float(m)) / Trz.DS) - 8, n); var sd: float = 1.0 if t.kap[i4] > 0.0 else -1.0; var q3: Vector3 = _p3(t, ib, -sd * (hw + 3.0))
				for v in [q3 + Vector3(0, 1.0, 0), q3 + Vector3(0.9, 1.0, 0), q3 + Vector3(0, 2.4, 0), q3 + Vector3(0, 2.4, 0), q3 + Vector3(0.9, 1.0, 0), q3 + Vector3(0.9, 2.4, 0)]: sc.add_vertex(v)
			i4 += 40
		i4 += 1
	sc.generate_normals(); _agregar("CartelesFrenado", sc.commit(), _mat("cartel", Color(0.9, 0.9, 0.9)))

func t_normal(t: Trz, i: int, lado: float) -> Vector3:
	var q: Vector2 = t.nr[posmod(i, t.n)] * lado; return Vector3(q.x, 0, q.y)

func _agregar(nombre: String, mesh: ArrayMesh, mat: Material) -> void:
	if mesh == null or mesh.get_surface_count() == 0: return
	mesh.surface_set_material(0, mat); var mi := MeshInstance3D.new(); mi.name = nombre; mi.mesh = mesh; add_child(mi)
