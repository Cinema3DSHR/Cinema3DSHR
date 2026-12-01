extends SceneTree
const Trz := preload("res://pista/trazado.gd")
const SV := preload("res://pista/sierra_visual.gd")
func _init() -> void:
	var t0: int = Time.get_ticks_msec(); var t: Trz = Trz.new(); t.modo = "sierra"; t.ancho = 12.0; t.construir()
	var ymin: float = 1e9; var ymax: float = -1e9; var pend: float = 0.0
	for i in range(t.n): ymin = minf(ymin, t.y[i]); ymax = maxf(ymax, t.y[i]); pend = maxf(pend, absf(t.y[(i + 1) % t.n] - t.y[i]) / Trz.DS)
	print("sierra: altura ", snappedf(ymin, 0.1), "..", snappedf(ymax, 0.1), " m  pendiente max ", snappedf(pend * 100.0, 0.1), " %  vuelta ", snappedf(t.largo_linea(), 1.0), " m")
	var sv: SV = SV.new(); sv.construir(t, 7); print("construido en ", (Time.get_ticks_msec() - t0) / 1000, " s; arboles ", sv.arboles.size(), " rocas ", sv.rocas.size())
	for ch in sv.get_children():
		var mi: MeshInstance3D = ch as MeshInstance3D; var nv: int = 0
		for s in range(mi.mesh.get_surface_count()): nv += mi.mesh.surface_get_array_len(s)
		print("  ", ch.name, " verts=", nv)
	quit()
