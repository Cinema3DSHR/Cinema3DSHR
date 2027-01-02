"""ACCESORIOS COMUNES de los fusiles de BLACK VEIL («acc_…», assets/rifles/comun/): miras, dispositivos de boca, bípodes y
cargadores AICS que llevan muchos fusiles reales. Se modelan y hornean UNA vez (un atlas propio) y cualquier fusil los ofrece
en sus mejoras (rifles.json → slots → options con id «acc_…»). Todo va en su MARCO PROPIO (frame «local»):
  miras:     origen = base de los anillos sobre el riel (marcador Rail del fusil), +Y hacia la boca.
  bocas:     origen = rosca de la boca del cañón (el «muzzle» del cañón elegido).
  bípodes:   origen = anclaje (marcador BipodMount del fusil).
  cargadores: origen = boca del pozo del cargador (marcador MagWell del fusil), centro del cargador.
Las piezas propias de un fusil (cargador curvo del SVD, mira PSO-1, etc.) van en el módulo de ese fusil."""
import bpy
from mathutils import Vector
import lib
import rpr

ID = "comun"
NAME = "Accesorios comunes"
CATEGORY = 0

def _mover(pid, dv):
    for o in rpr.PARTS[pid]["objs"]:
        o.location += dv

def build_all():
    rpr.M = lib.std_mats()
    rpr.PARTS.clear()
    rpr.MARK.clear()
    rpr.muzzles()
    rpr.optics()
    rpr.bipod()
    rpr.mags()
    # cargadores AICS: del marco del RPR (boca del pozo en y = 0,138, z = −0,05) a su marco propio
    for pid in ("rpr_mag_5", "rpr_mag_10", "rpr_mag_20"):
        _mover(pid, Vector((0, -0.138, 0.05)))
        rpr.PARTS[pid]["frame"] = "local"
    _mover("rpr_bipod", Vector((0, -0.565, 0.03)))
    rpr.PARTS["rpr_bipod"]["frame"] = "local"
    nombres = {
        "rpr_mag_5": "Cargador AICS de 5 tiros", "rpr_mag_10": "Cargador AICS de 10 tiros", "rpr_mag_20": "Cargador AICS de 20 tiros",
        "rpr_bipod": "Bípode Picatinny (patas extensibles)",
    }
    partes = {}
    for pid, p in rpr.PARTS.items():
        nuevo = "acc_" + pid[4:]
        if pid in nombres:
            p["name"] = nombres[pid]
        partes[nuevo] = p
    return partes, {}
