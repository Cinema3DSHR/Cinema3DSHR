class_name ColinaVisual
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

## lateral (m a la derecha del eje) donde corre el río, por índice de la ruta (meandros suaves)
func lat_rio(j: int) -> float: return 520.0 + 24.0 * sin(float(j) * 0.0105) + 10.0 * sin(float(j) * 0.031 + 1.3)
func _srelu(x: float, w: float) -> float: return 0.5 * (x + sqrt(x * x + w * w))
const PROF_VALLE := 250.0

## altura del terreno y colores en (x,z): a la IZQUIERDA la montaña (ladera de roca), a la DERECHA el abismo hasta un valle plano con un río y la ladera de enfrente
func altura(t: Trz, p: Vector2) -> Array:
	var r: Array = t.cercano(p); var j: int = r[0]; var L: float = r[1]; var dist: float = r[2]; var hw: float = t.ancho * 0.5; var base: float = t.y[j]
	var al: float = absf(L); var u: float = maxf(al - (hw + 1.4), 0.0); var h: float = base
	var nz: float = ruido.get_noise_2d(p.x * 0.9, p.y * 0.9)
	var gr: float = ruido.get_noise_2d(p.x * 0.18 + 400.0, p.y * 0.18)
	if al <= hw + 1.4: h = base - 0.4
	elif L > 0.0:
		var D: float = PROF_VALLE - _srelu(PROF_VALLE - (0.60 + 0.08 * gr) * u, 14.0)             # pendiente de ~31° (ladera real, con vegetación abajo) y luego fondo plano
		h = base - D
		var cr: float = clampf(u / 20.0, 0.0, 1.0) * (1.0 - smoothstep(150.0, 235.0, D))          # rugosidad sólo en la ladera
		h += (3.5 * nz + 7.0 * ruido.get_noise_2d(p.x * 0.55 + 31.0, p.y * 0.55) + 3.2 * ruido.get_noise_2d(p.x * 2.1, p.y * 2.1 + 5.0)) * cr * 0.55
		var lr: float = lat_rio(j); var dr: float = al - lr; h -= 4.0 * exp(-(dr * dr) / (14.0 * 14.0))      # lecho del río
		var ex: float = maxf(al - (lr + 110.0), 0.0); h += minf(ex * 0.5, 380.0) * (1.0 + 0.15 * gr) + 30.0 * ruido.get_noise_2d(p.x * 0.006 + 70.0, p.y * 0.006) * clampf(ex / 250.0, 0.0, 1.0)     # ladera de enfrente
	else:
		var sub: float = 0.12 * minf(u, 2.5) - 0.2 + maxf(u - 2.5, 0.0) * (0.85 + 0.35 * gr)
		h = base + minf(sub, 240.0) + 2.8 * nz * clampf(u / 15.0, 0.0, 1.0)
		var rug: float = clampf(u / 12.0, 0.0, 1.0) * clampf(1.0 - (dist - 250.0) / 500.0, 0.1, 1.0); h += (7.0 * ruido.get_noise_2d(p.x * 0.55 + 31.0, p.y * 0.55) + 3.2 * ruido.get_noise_2d(p.x * 2.1, p.y * 2.1 + 5.0)) * rug
		h += 40.0 * ruido.get_noise_2d(p.x * 0.02, p.y * 0.02 + 900.0) * clampf((u - 25.0) / 120.0, 0.0, 1.0)
	if al > hw + 1.4 and al < hw + 4.6: h = lerpf(base - 0.4, h, smoothstep(0.0, 1.0, (al - (hw + 1.4)) / 3.2))
	return [h, L, dist, gr]

func construir(t: Trz, semilla: int = 7) -> void:
	terreno_semilla = semilla; ruido = FastNoiseLite.new(); ruido.seed = semilla; ruido.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH; ruido.frequency = 0.02; ruido.fractal_octaves = 5
	t.preparar_grilla()
	var hw: float = t.ancho * 0.5; var n: int = t.n
	# calzada (6 bandas) con color de vértice = posición lateral (para el desgaste de las huellas)
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES); var bandas := 8
	for i in range(n - 1):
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
		for i in range(n - 1):
			var a2: Vector3 = _p3(t, i, c0 - 0.075, 0.012); var b2: Vector3 = _p3(t, i, c0 + 0.075, 0.012); var c3: Vector3 = _p3(t, i + 1, c0 + 0.075, 0.012); var d3: Vector3 = _p3(t, i + 1, c0 - 0.075, 0.012)
			for v in [a2, d3, b2, b2, d3, c3]: sl.add_vertex(v)
	for off in [-0.17, 0.17]:
		for i in range(n - 1):
			var a3: Vector3 = _p3(t, i, float(off) - 0.055, 0.012); var b3: Vector3 = _p3(t, i, float(off) + 0.055, 0.012); var c4: Vector3 = _p3(t, i + 1, float(off) + 0.055, 0.012); var d4: Vector3 = _p3(t, i + 1, float(off) - 0.055, 0.012)
			for v in [a3, d4, b3, b3, d4, c4]: sy.add_vertex(v)
	sl.generate_normals(); sy.generate_normals(); _agregar("LineasBlancas", sl.commit(), _mat("linea_blanca", Color(0.85, 0.85, 0.85))); _agregar("LineaAmarilla", sy.commit(), _mat("linea_amarilla", Color(0.9, 0.7, 0.05)))
	# banquinas de grava (1,4 m) a los dos lados
	var sb := SurfaceTool.new(); sb.begin(Mesh.PRIMITIVE_TRIANGLES)
	for lado2 in [-1.0, 1.0]:
		for i in range(n - 1):
			var l0b: float = float(lado2) * hw; var l1b: float = float(lado2) * (hw + 1.4)
			var a4: Vector3 = _p3(t, i, l0b, -0.02); var b4: Vector3 = _p3(t, i, l1b, -0.07); var c5: Vector3 = _p3(t, i + 1, l1b, -0.07); var d5: Vector3 = _p3(t, i + 1, l0b, -0.02)
			for v in [a4, d4_safe(d5), b4, b4, d4_safe(d5), c5]: sb.set_uv(Vector2(v.x * 0.5, v.z * 0.5)); sb.add_vertex(v)
	sb.generate_normals(); _agregar("Banquinas", sb.commit(), _mat("banquina", Color(0.3, 0.27, 0.22)))
	_terreno(t); _rio(t); _galeria(t); _guardarriel(t); _dispersion(t)

func d4_safe(v: Vector3) -> Vector3: return v

var _bmn: Vector2 = Vector2.ZERO
var _bmx: Vector2 = Vector2.ZERO
var lamparas: Array = []
func _dbox(p: Vector2) -> float:
	var dx: float = maxf(maxf(_bmn.x - p.x, p.x - _bmx.x), 0.0); var dz: float = maxf(maxf(_bmn.y - p.y, p.y - _bmx.y), 0.0)
	return sqrt(dx * dx + dz * dz)

func _vert(t: Trz, cache: Dictionary, p: Vector2, clave: Vector2i) -> Array:
	if cache.has(clave): return cache[clave]
	var r: Array = altura(t, p); r[0] = float(r[0]) + 0.3 * maxf(_dbox(p) - 2000.0, 0.0)          # muralla de montañas en el borde del mundo
	var res: Array = [r[0], Color(clampf(float(r[1]) / 160.0 * 0.5 + 0.5, 0, 1), clampf(float(r[2]) / 400.0, 0, 1), clampf(float(r[3]) * 0.5 + 0.5, 0, 1))]
	cache[clave] = res; return res

## Terreno de dos niveles: malla fina (6 m) a menos de 520 m de la ruta y malla gruesa (48 m) hasta 3,5 km alrededor
func _terreno(t: Trz) -> void:
	var mn: Vector2 = Vector2(1e9, 1e9); var mx: Vector2 = Vector2(-1e9, -1e9)
	for i in range(t.n): mn = Vector2(minf(mn.x, t.c[i].x), minf(mn.y, t.c[i].y)); mx = Vector2(maxf(mx.x, t.c[i].x), maxf(mx.y, t.c[i].y))
	_bmn = mn; _bmx = mx
	var G: float = 48.0; var F: float = 6.0; var sub: int = int(G / F)
	var m0: Vector2 = (mn - Vector2(3500, 3500)); m0 = Vector2(floorf(m0.x / G) * G, floorf(m0.y / G) * G)
	var ncx: int = int(ceil((mx.x + 3500.0 - m0.x) / G)); var ncz: int = int(ceil((mx.y + 3500.0 - m0.y) / G))
	var fino := SurfaceTool.new(); fino.begin(Mesh.PRIMITIVE_TRIANGLES); var grueso := SurfaceTool.new(); grueso.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cf: Dictionary = {}; var cg: Dictionary = {}; var nf: int = 0
	for cz in range(ncz):
		for cx in range(ncx):
			var centro: Vector2 = m0 + Vector2((float(cx) + 0.5) * G, (float(cz) + 0.5) * G); var dd: float = float(t.cercano(centro)[2])
			if dd < 720.0 + G:
				for fz in range(sub):
					for fx in range(sub):
						var ix: int = cx * sub + fx; var iz: int = cz * sub + fz; var q: Array = [[ix, iz], [ix + 1, iz], [ix, iz + 1], [ix + 1, iz], [ix + 1, iz + 1], [ix, iz + 1]]
						for k in q:
							var p: Vector2 = m0 + Vector2(float(k[0]), float(k[1])) * F; var vv: Array = _vert(t, cf, p, Vector2i(int(k[0]), int(k[1])))
							fino.set_color(vv[1]); fino.set_uv(Vector2(p.x * 0.04, p.y * 0.04)); fino.add_vertex(Vector3(p.x, float(vv[0]), p.y))
				nf += 1
			else:
				var q2: Array = [[cx, cz], [cx + 1, cz], [cx, cz + 1], [cx + 1, cz], [cx + 1, cz + 1], [cx, cz + 1]]
				for k2 in q2:
					var p2: Vector2 = m0 + Vector2(float(k2[0]), float(k2[1])) * G; var v2: Array = _vert(t, cg, p2, Vector2i(int(k2[0]), int(k2[1])))
					grueso.set_color(v2[1]); grueso.set_uv(Vector2(p2.x * 0.04, p2.y * 0.04)); grueso.add_vertex(Vector3(p2.x, float(v2[0]) - 0.3, p2.y))
	fino.generate_normals(); grueso.generate_normals()
	_agregar("Terreno", fino.commit(), _mat("terreno", Color(0.2, 0.2, 0.15))); _agregar("TerrenoLejano", grueso.commit(), _mat("terreno", Color(0.2, 0.2, 0.15)))

## río: cinta de agua en el fondo del valle (sigue los meandros del lecho)
func _rio(t: Trz) -> void:
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in range(0, t.n - 4, 4):
		var j2: int = mini(i + 4, t.n - 1)
		var a: Vector2 = t.c[i] + t.nr[i] * (lat_rio(i) - 15.0); var b2: Vector2 = t.c[i] + t.nr[i] * (lat_rio(i) + 15.0); var c2: Vector2 = t.c[j2] + t.nr[j2] * (lat_rio(j2) + 15.0); var d2: Vector2 = t.c[j2] + t.nr[j2] * (lat_rio(j2) - 15.0)
		var h0: float = t.y[i] - PROF_VALLE - 1.6; var h1: float = t.y[j2] - PROF_VALLE - 1.6
		var va: Vector3 = Vector3(a.x, h0, a.y); var vb: Vector3 = Vector3(b2.x, h0, b2.y); var vc: Vector3 = Vector3(c2.x, h1, c2.y); var vd: Vector3 = Vector3(d2.x, h1, d2.y)
		for v in [va, vd, vb, vb, vd, vc]: st.set_uv(Vector2(v.x * 0.02, v.z * 0.02)); st.add_vertex(v)
	st.generate_normals(); _agregar("Rio", st.commit(), _mat("agua", Color(0.1, 0.25, 0.3)))

## galería: túnel de hormigón sobre la calzada (muros a los dos lados, techo, pórticos y lámparas)
func _galeria(t: Trz) -> void:
	if t.galeria.x < 0.0: return
	var i0: int = int(t.galeria.x / Trz.DS); var i1: int = int(t.galeria.y / Trz.DS); var hw: float = t.ancho * 0.5
	var st := SurfaceTool.new(); st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var cuadro := func(a: Vector3, b: Vector3, c: Vector3, d: Vector3) -> void:
		for v in [a, b, c, c, b, d]: st.set_uv(Vector2(v.x * 0.25 + v.z * 0.25, v.y * 0.25)); st.add_vertex(v)
	for i in range(i0, i1):
		var larg: float = 0.0
		for par in [[-1.0, hw + 0.2, hw + 1.0], [1.0, hw + 0.2, hw + 1.0]]:
			var sg: float = float(par[0]); var li: float = sg * float(par[1]); var le: float = sg * float(par[2])
			cuadro.call(_p3(t, i, li, -2.5), _p3(t, i + 1, li, -2.5), _p3(t, i, li, 6.6), _p3(t, i + 1, li, 6.6))          # cara interior
			cuadro.call(_p3(t, i, le, -2.5), _p3(t, i, le, 7.6), _p3(t, i + 1, le, -2.5), _p3(t, i + 1, le, 7.6))          # cara exterior
			cuadro.call(_p3(t, i, li, 6.6), _p3(t, i + 1, li, 6.6), _p3(t, i, le, 7.6), _p3(t, i + 1, le, 7.6))            # remate
		cuadro.call(_p3(t, i, -hw - 1.0, 6.6), _p3(t, i + 1, -hw - 1.0, 6.6), _p3(t, i, hw + 1.0, 6.6), _p3(t, i + 1, hw + 1.0, 6.6))      # techo (cara inferior)
		cuadro.call(_p3(t, i, -hw - 1.0, 7.6), _p3(t, i, hw + 1.0, 7.6), _p3(t, i + 1, -hw - 1.0, 7.6), _p3(t, i + 1, hw + 1.0, 7.6))      # techo (cara superior)
		if i % 5 == 0 and i > i0 + 2 and i < i1 - 2:
			var q: Vector3 = _p3(t, i, 0.0, 6.35); lamparas.append([snappedf(q.x, 0.01), snappedf(q.y, 0.01), snappedf(q.z, 0.01)])
	# pórticos (marco más grueso en la entrada y la salida)
	for e in [i0, i1 - 3]:
		for i in range(e, e + 3):
			for sg2 in [-1.0, 1.0]:
				var lv: float = float(sg2) * (hw + 1.0); var lx: float = float(sg2) * (hw + 2.4)
				cuadro.call(_p3(t, i, lv, -2.5), _p3(t, i + 1, lv, -2.5), _p3(t, i, lv, 8.6), _p3(t, i + 1, lv, 8.6))
				cuadro.call(_p3(t, i, lx, -2.5), _p3(t, i, lx, 8.6), _p3(t, i + 1, lx, -2.5), _p3(t, i + 1, lx, 8.6))
				cuadro.call(_p3(t, i, lv, 8.6), _p3(t, i + 1, lv, 8.6), _p3(t, i, lx, 8.6), _p3(t, i + 1, lx, 8.6))
			cuadro.call(_p3(t, i, -hw - 1.0, 7.6), _p3(t, i + 1, -hw - 1.0, 7.6), _p3(t, i, hw + 1.0, 7.6), _p3(t, i + 1, hw + 1.0, 7.6))
			cuadro.call(_p3(t, i, -hw - 2.4, 8.6), _p3(t, i, hw + 2.4, 8.6), _p3(t, i + 1, -hw - 2.4, 8.6), _p3(t, i + 1, hw + 2.4, 8.6))
	st.generate_normals(); _agregar("Galeria", st.commit(), _mat("hormigon", Color(0.55, 0.55, 0.53)))

func _guardarriel(t: Trz) -> void:
	var sb := SurfaceTool.new(); sb.begin(Mesh.PRIMITIVE_TRIANGLES); var sp := SurfaceTool.new(); sp.begin(Mesh.PRIMITIVE_TRIANGLES); var sd := SurfaceTool.new(); sd.begin(Mesh.PRIMITIVE_TRIANGLES)
	var lb: float = t.ancho * 0.5 + 1.55
	for i in range(0, t.n - 1):
		if t.galeria.x >= 0.0 and float(i) * Trz.DS > t.galeria.x - 2.0 and float(i) * Trz.DS < t.galeria.y + 2.0: continue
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
	# SIN ÁRBOLES (ni en la ruta ni en la montaña): sólo rocas y piedras sueltas sobre la ladera, a más de 7 m del borde de la calzada y fuera del río
	var rng := RandomNumberGenerator.new(); rng.seed = terreno_semilla * 31 + 5; var hw: float = t.ancho * 0.5
	for k in range(13000):
		var i: int = rng.randi_range(0, t.n - 1); var lado: float = -1.0 if rng.randf() < 0.55 else 1.0
		var lat: float = lado * (hw + 7.0 + pow(rng.randf(), 2.0) * 300.0)
		if lado > 0.0 and absf(lat - lat_rio(i)) < 24.0: continue
		var q: Vector2 = t.c[i] + t.nr[i] * lat; var r: Array = altura(t, q)
		if absf(float(r[1])) < hw + 7.0: continue
		var p2: Vector2 = q + Vector2(4, 0); var p3: Vector2 = q + Vector2(0, 4); var h0: float = r[0]; var hx: float = float(altura(t, p2)[0]); var hz: float = float(altura(t, p3)[0])
		var pend: float = rad_to_deg(atan(sqrt(pow((hx - h0) / 4.0, 2) + pow((hz - h0) / 4.0, 2))))
		if pend < 14.0 and rng.randf() < 0.65: continue
		if pend > 60.0: continue
		var tam: float = rng.randf_range(0.5, 2.2) if rng.randf() < 0.85 else rng.randf_range(2.5, 5.5)
		rocas.append([snappedf(q.x, 0.01), snappedf(h0 - 0.2, 0.01), snappedf(q.y, 0.01), snappedf(tam, 0.01), snappedf(rng.randf() * TAU, 0.01), rng.randi_range(0, 1)])
	# vegetación REAL sólo en el valle: bosque abajo (a más de 90 m por debajo de la ruta), en el fondo y en la ladera de enfrente; ni un árbol en la ruta ni en la montaña
	var narb: int = 0
	for k in range(26000):
		var i3: int = rng.randi_range(0, t.n - 1); var lat3: float = hw + 120.0 + rng.randf() * (lat_rio(i3) + 420.0 - hw - 120.0)
		if absf(lat3 - lat_rio(i3)) < 26.0: continue
		var q3: Vector2 = t.c[i3] + t.nr[i3] * lat3; var r3: Array = altura(t, q3); var h3: float = r3[0]
		if t.y[i3] - h3 < 90.0 or float(r3[1]) < 0.0: continue
		var dens: float = 0.5 + 0.5 * ruido.get_noise_2d(q3.x * 0.01 + 11.0, q3.y * 0.01)
		if rng.randf() > dens: continue
		var hx3: float = float(altura(t, q3 + Vector2(4, 0))[0]); var hz3: float = float(altura(t, q3 + Vector2(0, 4))[0])
		var pend3: float = rad_to_deg(atan(sqrt(pow((hx3 - h3) / 4.0, 2) + pow((hz3 - h3) / 4.0, 2))))
		if pend3 > 38.0: continue
		arboles.append([snappedf(q3.x, 0.01), snappedf(h3 - 0.25, 0.01), snappedf(q3.y, 0.01), snappedf(rng.randf_range(1.0, 2.2), 0.01), snappedf(rng.randf() * TAU, 0.01), rng.randi_range(0, 2)]); narb += 1
		if narb >= 5200: break
	# piedras cerca del borde (no a menos de 3,4 m)
	for k in range(420):
		var i2: int = rng.randi_range(0, t.n - 1); var lado2: float = -1.0 if rng.randf() < 0.75 else 1.0; var lat2: float = lado2 * (hw + rng.randf_range(3.4, 12.0)); var q2: Vector3 = _p3(t, i2, lat2, -0.12)
		if t.galeria.x >= 0.0 and float(i2) * Trz.DS > t.galeria.x - 20.0 and float(i2) * Trz.DS < t.galeria.y + 20.0: continue
		if lado2 > 0.0 and rng.randf() < 0.6: continue
		rocas.append([snappedf(q2.x, 0.01), snappedf(q2.y, 0.01), snappedf(q2.z, 0.01), snappedf(rng.randf_range(0.35, 1.2), 0.01), snappedf(rng.randf() * TAU, 0.01), rng.randi_range(0, 1)])
