extends SceneTree
const Trz := preload("res://pista/trazado.gd")
const Cond := preload("res://pista/conductor.gd")
func _init() -> void:
	var t: Trz = Trz.new(); t.construir()
	var c: Cond = Cond.new(); c.t = t; c.radio = 0.365; c.entre_ejes = 3.58
	c.reposo = {"FL": Vector3(0.9, 0.365, 1.79), "FR": Vector3(-0.94, 0.365, 1.79), "RL": Vector3(0.89, 0.365, -1.79), "RR": Vector3(-0.92, 0.365, -1.79)}
	var s0: float = t.s_lin[1330]
	var r: Dictionary = c.simular(60.0, 30, s0)
	var n: int = r["pos"].size(); print("cuadros ", n)
	var vmax: float = 0.0; var piano: float = 0.0; var fr: int = 0; var emax: float = 0.0
	for i in range(n):
		vmax = maxf(vmax, r["vel"][i]); piano = maxf(piano, r["piano"][i]); fr += 1 if r["freno"][i] > 0.3 else 0
		for k in r["ext"][i].keys(): emax = maxf(emax, absf(r["ext"][i][k]))
	print("error de contacto max (m) ", r["err_contacto"], "  recorrido de suspensión max (m) ", r["ext_max"])
	print("vmax km/h ", snappedf(vmax * 3.6, 1.0), " cuadros con freno ", fr, " piano max ", piano, " ext max m ", snappedf(emax, 0.001))
	var f := FileAccess.open("/home/user/noche_work/sim_prueba.json", FileAccess.WRITE); var arr: Array = []
	for i in range(n): arr.append([r["pos"][i].x, r["pos"][i].z, r["pos"][i].y, r["vel"][i], r["freno"][i], r["piano"][i], r["a_lat"][i], r["rpm"][i], r["marcha"][i], r["golpe"][i]])
	f.store_string(JSON.stringify(arr)); f.close(); quit()
