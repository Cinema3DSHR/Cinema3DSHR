extends SceneTree
const Trz := preload("res://pista/trazado.gd")
const CV := preload("res://pista/colina_visual.gd")
func _init() -> void:
	var t: Trz = Trz.new(); t.modo = "colina"; t.ancho = 12.0; t.vmax = 46.0; t.construir(); t.preparar_grilla()
	var sv: CV = CV.new(); sv.terreno_semilla = 7; sv.ruido = FastNoiseLite.new(); sv.ruido.seed = 7; sv.ruido.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH; sv.ruido.frequency = 0.02; sv.ruido.fractal_octaves = 5
	for i in [1500, 1625, 1700]:
		var line: String = "i=" + str(i) + " y=" + str(snappedf(t.y[i], 0.1)) + " :"
		for lat in [60.0, 80.0, 150.0, 250.0, 350.0]:
			var p: Vector2 = t.c[i] + t.nr[i] * lat; var cr: Array = t.cercano(p); var r: Array = sv.altura(t, p)
			line += "  lat" + str(int(lat)) + " -> j=" + str(cr[0]) + " L=" + str(snappedf(cr[1], 0.1)) + " dist=" + str(snappedf(cr[2], 0.1)) + " h=" + str(snappedf(float(r[0]) - t.y[i], 0.1))
		print(line)
	quit()
