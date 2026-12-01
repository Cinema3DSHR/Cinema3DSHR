extends SceneTree
func _init() -> void:
	var t := Trazado.new(); t.construir()
	var kmax: float = 0.0
	for i in range(t.n): kmax = maxf(kmax, absf(t.kap[i]))
	var vmin: float = 1e9; var vmax: float = 0.0; var dt: float = 0.0
	for i in range(t.n):
		vmin = minf(vmin, t.v[i]); vmax = maxf(vmax, t.v[i]); dt += t.largo_linea() / float(t.n) / maxf(t.v[i], 1.0)
	print("n=", t.n, " largo=", snappedf(t.largo, 0.1), " linea=", snappedf(t.largo_linea(), 0.1), " radio_min=", snappedf(1.0 / kmax, 0.1), " v[", snappedf(vmin * 3.6, 1.0), ",", snappedf(vmax * 3.6, 1.0), "] km/h  vuelta=", snappedf(dt, 0.1), " s")
	var f := FileAccess.open("/home/user/noche_work/trazado_prueba.json", FileAccess.WRITE)
	var arr: Array = []
	for i in range(t.n): arr.append([t.c[i].x, t.c[i].y, t.d[i], t.v[i], t.kap[i], t.y[i], t.piano_izq[i], t.piano_der[i]])
	f.store_string(JSON.stringify(arr)); f.close(); quit()
