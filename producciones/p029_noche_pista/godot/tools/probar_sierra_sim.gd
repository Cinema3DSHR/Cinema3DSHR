extends SceneTree
const Trz := preload("res://pista/trazado.gd")
const Cond := preload("res://pista/conductor.gd")
func _init() -> void:
	var t: Trz = Trz.new(); t.modo = "sierra"; t.ancho = 12.0; t.construir()
	for cfg in [["L1", 0.0, 0.0], ["L3", 15.5, 2.9]]:
		var c: Cond = Cond.new(); c.t = t; c.radio = 0.365; c.entre_ejes = 3.0; c.lat_max = 4.45
		c.reposo = {"FL": Vector3(0.9, 0.365, 1.5), "FR": Vector3(-0.9, 0.365, 1.5), "RL": Vector3(0.9, 0.365, -1.5), "RR": Vector3(-0.9, 0.365, -1.5)}
		var gap: float = cfg[1]; var lat: float = cfg[2]
		c.distancia_atras = func(_tt: float) -> float: return gap
		c.desfase_lateral = func(tt: float) -> float: return lat * smoothstep(0.0, 4.0, tt)
		var r: Dictionary = c.simular(60.0, 30, t.s_lin[1290])
		for i in range(1090, 1112, 3): print(cfg[0], " i=", i, " lat=", snappedf(r["lat"][i], 0.01), " kap=", snappedf(r["kap"][i], 0.0001), " v=", snappedf(r["vel"][i], 0.1), " a_lat=", snappedf(r["a_lat"][i], 0.1))
	quit()
