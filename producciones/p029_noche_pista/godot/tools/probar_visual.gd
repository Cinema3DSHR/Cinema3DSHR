extends SceneTree
const Trz := preload("res://pista/trazado.gd")
const PV := preload("res://pista/pista_visual.gd")
func _init() -> void:
	var t: Trz = Trz.new(); t.construir(); var pv := PV.new(); pv.construir(t)
	var tot: int = 0
	for ch in pv.get_children():
		var mi: MeshInstance3D = ch as MeshInstance3D; var nv: int = 0
		for s in range(mi.mesh.get_surface_count()): nv += mi.mesh.surface_get_array_len(s)
		print(ch.name, " verts=", nv); tot += nv
	print("total ", tot); quit()
