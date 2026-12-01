extends SceneTree
const Trz := preload("res://pista/trazado.gd")
const Cond := preload("res://pista/conductor.gd")
func _init() -> void:
	var t: Trz = Trz.new(); t.construir()
	var c: Cond = Cond.new(); c.t = t; c.radio = 0.365; c.entre_ejes = 3.58
	c.reposo = {"FL": Vector3(0.9, 0.365, 1.79), "FR": Vector3(-0.94, 0.365, 1.79), "RL": Vector3(0.89, 0.365, -1.79), "RR": Vector3(-0.92, 0.365, -1.79)}
	var r: Dictionary = c.simular(60.0, 30, t.s_lin[1290])
	var malos: int = 0
	for i in range(r["pos"].size()):
		var m: float = 0.0
		for k in r["ext"][i].keys(): m = maxf(m, absf(r["ext"][i][k]))
		if m > 0.09: malos += 1; if malos < 14: print("t=", snappedf(float(i) / 30.0, 0.01), " ext=", snappedf(m, 0.001), " fi=", r["fi"][i], " suelo=", r["suelo"][i], " y_centro=", t.lerp_arr(t.y, r["fi"][i]), " d=", t.lerp_arr(t.d, r["fi"][i]))
	print("cuadros con |ext|>9cm: ", malos); quit()
