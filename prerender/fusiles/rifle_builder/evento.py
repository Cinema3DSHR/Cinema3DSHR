#!/usr/bin/env python3
"""Las tres armas que no se compran ni se modifican (docs/ARMAS_PRESTADAS.md): RÁFAGA, GEMELO y ALQUIMIA. Escribe rifles.json › «evento» y las cápsulas en ammo.json.
python3 tools/rifle_builder/evento.py   (después: tools/online/gen_catalog.py, que lleva las cápsulas a la base)"""
import json, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'game', 'data', 'blackveil')
def slot(n, pid, nom, **k): return {"name": n, "options": {pid: {"name": nom, "price": 0, "mods": {}, "desc": "", **k}}}
def arma(rid, n, nombre, cat, desc, base, multi, cal, bar, barn, lar, opt, optn, mag, magp, magn, tiros, muni, res, acab):
    s = {"barrel": slot("Cañón", bar, barn, caliber=cal, length_in=lar), "optic": slot("Mira", opt, optn, mag=mag, reticula="mildot", ffp=True, click_mil=0.1), "mag": slot("Cargador", magp, magn, mods_abs={"mag": tiros})}
    return {"n": n, "name": nombre, "category": cat, "action": "semi" if rid != "alquimia" else "mono", "evento": True, "price": 0, "xp": 0, "level": 1, "desc": desc, "model_dir": "res://assets/rifles/%s/" % rid, "status": "modelado",
            "real": {"calibres": [cal]}, "acabado": acab, "base": {**base, "multi": multi, "reserva": res}, "default": {"barrel": bar, "muzzle": "", "optic": opt, "mag": magp, "stock": "", "grip": "", "bipod": ""}, "default_ammo": {cal: muni}, "slots": s}
CARB = lambda c, t: {"color": c, "patron": "fibra_carbono", "patron_escala": 16.0, "patron_mezcla": 1.0, "capa": 0.8, "rug": [0.3, 0.25], "desgaste": 0.1, "patron_tinte": t}
E = {
 "rafaga": arma("rafaga", 101, "RÁFAGA", 2, "Un toque, una ráfaga de 3 a 5 balas. Se presta por partidas: no se compra ni se modifica.",
    {"dispersion_moa": 0.9, "sway": 0.8, "recoil": 2.3, "cycle": 0.75, "reload": 2.6, "noise": 450, "zero": 100, "weight_kg": 6.4}, {"n": [3, 5], "dt": 0.055, "sube": 0.05}, ".308 Win",
    "rafaga_barrel", "Cañón pesado de 22\"", 22.0, "rafaga_scope", "Mira 4–16×44", [4.0, 16.0], "rafaga_mag_20", "Cargador de 20", 20, "308_m118lr", 20,
    {"culata": {"color": "#4a5136"}, "cerakote": CARB("#1b1c1f", "#6a6f78")}),
 "gemelo": arma("gemelo", 102, "GEMELO", 3, "Dos cañones, dos balas a la vez, una arriba de la otra. Se presta por partidas: no se compra ni se modifica.",
    {"dispersion_moa": 0.45, "sway": 0.78, "recoil": 3.4, "cycle": 0.9, "reload": 2.9, "noise": 480, "zero": 100, "weight_kg": 8.1}, {"n": [2, 2], "dt": 0.0, "sep": 0.046}, ".308 Win",
    "gemelo_barrel", "Dos cañones de 22\"", 22.0, "gemelo_scope", "Mira 5–20×50", [5.0, 20.0], "gemelo_mag_10", "Cargador de 5 disparos dobles", 5, "308_m118lr", 10,
    {"culata": {"color": "#1b1c1f"}, "cerakote": CARB("#1b1c1f", "#6b5a5a")}),
 "alquimia": arma("alquimia", 103, "ALQUIMIA", 4, "Tira cápsulas de punta redonda: eléctrica, de fuego o de veneno. La zona queda tomada unos segundos: el que está ahí se tiene que ir, aunque haya una pared en el medio. Una clase y tres cápsulas por partida; 30 segundos entre tiros.",
    {"dispersion_moa": 0.8, "sway": 0.8, "recoil": 3.2, "cycle": 30.0, "reload": 2.4, "noise": 260, "zero": 100, "weight_kg": 7.4}, {"n": [1, 1], "dt": 0.0}, "Cápsula 30 mm",
    "alquimia_barrel", "Caño de 30 mm", 20.0, "alquimia_scope", "Mira 3–12×40", [3.0, 12.0], "alquimia_mag", "Una cápsula en la recámara", 1, "quim_electrica", 2,
    {"culata": {"color": "#23262a"}, "cerakote": {"color": "#3b4034"}})}
p = os.path.join(D, 'rifles.json'); r = json.load(open(p)); r["evento"] = E; json.dump(r, open(p, 'w'), indent=1, ensure_ascii=False)
Q = {"quim_electrica": ("Cápsula ELÉCTRICA", "electrica", "Descarga en 5 m a la redonda durante 6 segundos: baja la vida y te traba las piernas."),
     "quim_fuego": ("Cápsula de FUEGO", "fuego", "Prende fuego 5 m a la redonda durante 8 segundos."),
     "quim_veneno": ("Cápsula de VENENO", "veneno", "Humo violeta 6 m a la redonda durante 10 segundos: baja despacio, pero dura más.")}
p = os.path.join(D, 'ammo.json'); a = json.load(open(p)); a["calibers"]["Cápsula 30 mm"] = {"diam_mm": 30.0, "twist": 40, "ammo": list(Q)}
for k, (n, z, d) in Q.items():
    a["ammo"][k] = {"name": n, "kind": "quimica", "caliber": "Cápsula 30 mm", "zona": z, "mass_g": 62.0, "bc_g7": 0.16, "v0": 430.0, "ref_in": 20, "dv_in": 0, "sg": 1.5, "pen": 0.05, "wound": 0.3, "price": 1800, "desc": d, "caja": 3}
json.dump(a, open(p, 'w'), indent=1, ensure_ascii=False)
