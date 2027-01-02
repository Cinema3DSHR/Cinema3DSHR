"""Familia «chasis moderno» de cerrojo: generador con parámetros para los fusiles de cerrojo con chasis de aluminio
(cajón + riel + chasis bajo + guardamanos + empuñadura + culata plegable o fija + pozo de cargador). Cada fusil es un
módulo corto (awm.py, axmc.py, mrad.py…) que da sus medidas y sus piezas propias; lo que lo distingue (freno, culata,
guardamanos, cajón) sale de los parámetros y de su función extra(). Marco igual que el RPR: eje del ánima z = 0, +Y hacia
la boca, cola del cajón y = 0. Medidas aproximadas a partir de fotos de cada fusil."""
import bpy, math
from mathutils import Vector
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
PARTS = rpr.PARTS
MARK = rpr.MARK
M = {}
coll = rpr.coll
part = rpr.part

D = dict(
    act_len=0.23, act_r=0.0178, act="redondo", act_w=0.036, act_mat="steel", port=(0.03, 0.068), port_y=0.092,
    rail_y0=0.0, rail_y1=0.24, rail_z=0.03, rail_mat="alu",
    ch_y0=-0.03, ch_z=-0.064, ch_w=0.048, ch_mat="stock", ch_top=-0.002,
    fore="tubo", fore_y0=0.25, fore_y1=0.6, fore_r=0.03, fore_zc=-0.008, fore_mat="stock", fore_slots=6, fore_rail_top=True,
    fore_rails_lado=False, fore_rail_abajo=True, fore_segs=8, fore_top=0.026, fore_bot=-0.05, fore_w=0.056,
    grip="ar", grip_mat="poly", grip_y=-0.0,
    stock="esqueleto", st_y0=-0.04, st_y1=-0.31, st_top=0.0, st_bot=-0.125, st_w=0.034, st_mat="stock", st_hinge=True,
    st_cheek=True, cheek_mat="stock", st_monopod=False, st_tube_r=0.0145, pad_mat="rubber",
    mag_y=0.15, mag_len=0.09, mag_w=0.03, well=True,
    bolt_len=0.18, knob_r=0.012, knob_mat="poly", handle=((0.008, 0.03, 0.004), (0.034, 0.028, -0.005), (0.048, 0.025, -0.019)),
    bolt_y=0.02, guard_mat="alu", guard_y=(0.088, 0.008), safety="lado", label="",
)

def _rail(name, c, y0, y1, z, side=None, mat="alu"):
    """Riel Picatinny: arriba (side None), abajo (side 0) o a un costado (side ±1, z = distancia al eje)."""
    L = y1 - y0
    n = max(1, int((L - 0.006) / 0.0103))
    A = M[mat]
    if side is None or side == 0:
        sg = 1 if side is None else -1
        r = box(name, (0.0212, L, 0.0045), (0, (y0 + y1) / 2, z), c, A, bevel=0.0006)
        cut(r, cutters("c_" + name, c, (0.03, 0.0053, 0.0035), [(0, y0 + 0.006 + i * 0.0103, z + sg * 0.0022) for i in range(n)]), "FAST")
    else:
        r = box(name, (0.0045, L, 0.0212), (side * z, (y0 + y1) / 2, -0.01), c, A, bevel=0.0006)
        cut(r, cutters("c_" + name, c, (0.0035, 0.0053, 0.03), [(side * (z + 0.0022), y0 + 0.006 + i * 0.0103, -0.01) for i in range(n)]), "FAST")
    return r

def receiver(ID, label, P, extra=None):
    c = coll(ID + "_base")
    o = []
    L, R = P["act_len"], P["act_r"]
    S = M[P["act_mat"]]
    if P["act"] == "redondo":
        act = lathe("cajon", [(0.0, R), (L, R)], c, S, segs=28, angle=30)
    else:   # de lados planos (AI, Barrett, PGM): prisma con lomo redondeado
        act = prism("cajon", [(0.0, -R * 0.75), (L, -R * 0.75), (L, R * 0.85), (L - 0.01, R), (0.006, R), (0.0, R * 0.85)], P["act_w"], c, S, bevel=0.004, angle=30)
    pw, pl = P["port"]
    cut(act, cutters("c_ventana", c, (0.03, pl, 0.018), [(P["act_w"] / 2 if P["act"] != "redondo" else R, P["port_y"], 0.006)]))
    o.append(act)
    o.append(lathe("anillo_tope", [(L, R * 1.06), (L + 0.011, R * 1.06)], c, M["steel"], segs=24))
    # riel de la mira (con pilares sobre el cajón)
    rz = P["rail_z"]
    o.append(_rail("riel", c, P["rail_y0"], P["rail_y1"], rz, mat=P["rail_mat"]))
    if rz - 0.0022 > R + 0.002:
        for y in (P["rail_y0"] + 0.025, min(L - 0.02, P["rail_y1"] - 0.02)):
            o.append(box("pilar_riel", (0.014, 0.022, rz - R), (0, y, (rz + R) / 2 - 0.002), c, M[P["rail_mat"]], bevel=0.0008))
    if P["stock"] == "mcmillan":
        return _mcmillan(ID, label, P, c, o, extra)
    # chasis bajo (asiento del cajón, pozo, guardamonte)
    A = M[P["ch_mat"]]
    o.append(prism("chasis", [(L + 0.04, P["ch_top"]), (L + 0.04, P["ch_z"] + 0.006), (L + 0.03, P["ch_z"]), (0.0, P["ch_z"]),
                              (P["ch_y0"], P["ch_z"] + 0.014), (P["ch_y0"], P["ch_top"])], P["ch_w"], c, A, bevel=0.0025, angle=30))
    # guardamanos
    F = M[P["fore_mat"]]
    y0, y1 = P["fore_y0"], P["fore_y1"]
    if P["fore"] == "tubo":
        fr, zc = P["fore_r"], P["fore_zc"]
        gu = lathe("guardamanos", [(y0, fr), (y1, fr)], c, F, segs=P["fore_segs"], loc=(0, 0, zc), angle=50)
        gu.rotation_euler = (0, math.pi / P["fore_segs"], 0)
        n = P["fore_slots"]
        sl = [(sx * fr, y0 + 0.05 + k * (y1 - y0 - 0.08) / max(1, n - 1), zc) for k in range(n) for sx in (-1, 1)]
        sl += [(0, y0 + 0.07 + k * (y1 - y0 - 0.12) / max(1, n - 2), zc - fr) for k in range(max(1, n - 1))]
        cut(gu, cutters("c_mlok", c, (0.012, 0.032, 0.01), [s for s in sl if s[0] == 0] , None), "FAST")
        cut(gu, cutters("c_mlok_l", c, (0.012, 0.032, 0.008), [s for s in sl if s[0] != 0]), "FAST")
        o.append(gu)
        o.append(lathe("tuerca_guardamanos", [(y0 - 0.012, fr * 0.92), (y0, fr * 0.92)], c, F, segs=P["fore_segs"] * 2, loc=(0, 0, zc)))
        top = zc + fr
    else:   # losa: perfil propio con ventanas
        gu = prism("guardamanos", [(y1, P["fore_top"]), (y1, P["fore_bot"]), (y0 + 0.006, P["fore_bot"] - 0.006), (y0, -0.03), (y0, P["fore_top"])],
                   P["fore_w"], c, F, bevel=0.008, angle=30)
        n = P["fore_slots"]
        cut(gu, cutters("c_ventilacion", c, (0.09, 0.036, 0.018), [(0, y0 + 0.055 + k * (y1 - y0 - 0.09) / max(1, n - 1), (P["fore_top"] + P["fore_bot"]) / 2) for k in range(n)]), "FAST")
        o.append(gu)
        top = P["fore_top"]
    if P["fore_rail_top"] and P["rail_y1"] < y1 - 0.02:
        o.append(_rail("riel_guardamanos", c, P["rail_y1"] + 0.004, y1 - 0.004, top + 0.0022, mat=P["rail_mat"]))
    if P["fore_rails_lado"]:
        w = P["fore_r"] if P["fore"] == "tubo" else P["fore_w"] / 2
        for sx in (-1, 1):
            o.append(_rail("riel_lado", c, y1 - 0.16, y1 - 0.01, w + 0.0022, side=sx))
    if P["fore_rail_abajo"]:
        bz = (P["fore_zc"] - P["fore_r"]) if P["fore"] == "tubo" else P["fore_bot"]
        o.append(_rail("riel_abajo", c, y1 - 0.15, y1 - 0.008, bz - 0.0022, side=0))
    # cola del cajón: cubierta del cerrojo y seguro
    o.append(lathe("cubierta_cerrojo", [(0.0, R * 0.68), (-0.02, R * 0.68), (-0.03, R * 0.5), (-0.034, 0.0)], c, M["steel"], segs=20))
    if P["safety"] == "lado":
        o.append(box("seguro", (0.005, 0.014, 0.007), (R + 0.002, 0.004, -0.004), c, M["steel"], bevel=0.0008))
    else:
        o.append(box("seguro", (0.006, 0.014, 0.008), (0.0, -0.01, R * 0.9), c, M["poly"], bevel=0.0015))
    bolt = []
    by = P["bolt_y"]
    bolt.append(lathe("cerrojo", [(by, 0.0094), (by + P["bolt_len"], 0.0094)], c, M["steel_bright"], segs=16))
    h = [(a, b + by, z) for a, b, z in P["handle"]]
    hx, hy, hz = h[-1]
    bolt.append(tube("manija_cerrojo", h, 0.0043, c, M["steel"]))
    kr = P["knob_r"]
    bolt.append(lathe("perilla_cerrojo", [(-kr * 1.1, 0.0), (-kr * 1.05, kr * 0.65), (-kr * 0.4, kr), (kr * 0.55, kr), (kr * 1.05, kr * 0.65), (kr * 1.1, 0.0)],
                      c, M[P["knob_mat"]], segs=18, axis="Z", loc=(hx + 0.004, hy, hz - kr * 1.05)))
    o.extend(bolt)
    # empuñadura
    G = M[P["grip_mat"]]
    gy, cz = P["grip_y"], P["ch_z"]
    if P["grip"] == "ar":
        g = [(gy - 0.002, cz + 0.004), (gy - 0.03, cz - 0.08), (gy - 0.035, cz - 0.094), (gy - 0.068, cz - 0.09), (gy - 0.064, cz - 0.07),
             (gy - 0.05, cz - 0.02), (gy - 0.052, cz + 0.004)]
        o.append(prism("empunadura", g, 0.032, c, G, bevel=0.006, angle=25))
    elif P["grip"] == "vertical":
        g = [(gy - 0.004, cz + 0.004), (gy - 0.016, cz - 0.078), (gy - 0.026, cz - 0.092), (gy - 0.062, cz - 0.093), (gy - 0.068, cz - 0.073),
             (gy - 0.058, cz - 0.028), (gy - 0.07, cz + 0.004)]
        o.append(prism("empunadura", g, 0.034, c, G, bevel=0.0055, angle=25))
        o.append(prism("apoyo_pulgar", [(gy - 0.028, cz + 0.004), (gy - 0.066, cz + 0.004), (gy - 0.07, cz - 0.006), (gy - 0.03, cz - 0.008)], 0.046, c, G, bevel=0.004, angle=25))
    # culata
    o += stock(c, P)
    # pozo, retén, guardamonte, cola del disparador, anclajes
    my, ml, mw = P["mag_y"], P["mag_len"], P["mag_w"]
    if P["well"]:
        pozo = box("pozo_cargador", (mw + 0.008, ml + 0.008, 0.01), (0, my, cz - 0.001), c, A, bevel=0.0015)
        cut(pozo, cutters("c_pozo", c, (mw + 0.001, ml + 0.001, 0.04), [(0, my, cz)]), "FAST")
        o.append(pozo)
    o.append(box("reten_cargador", (0.016, 0.008, 0.012), (0, my - ml / 2 - 0.009, cz - 0.006), c, M["poly"], bevel=0.0015))
    g0, g1 = P["guard_y"]
    o.append(tube("guardamonte", [(0, g0, cz + 0.002), (0, g0 - 0.002, cz - 0.014), (0, g0 - 0.016, cz - 0.025), (0, g1 + 0.017, cz - 0.024), (0, g1, cz + 0.002)], 0.0048, c, M[P["guard_mat"]]))
    tY = (g0 + g1) / 2 + 0.004
    o.append(prism("cola_disparador", [(tY, cz + 0.004), (tY + 0.004, cz + 0.004), (tY + 0.0055, cz - 0.008), (tY + 0.0015, cz - 0.017), (tY - 0.0025, cz - 0.015), (tY, cz - 0.006)], 0.0065, c, M["steel_bright"], bevel=0.0005))
    ay = P["fore_y1"] - 0.09
    az = (P["fore_zc"] - P["fore_r"]) if P["fore"] == "tubo" else P["fore_bot"]
    o.append(tube("anclaje", [(0, ay - 0.006, az), (0, ay - 0.006, az - 0.008), (0, ay + 0.006, az - 0.008), (0, ay + 0.006, az)], 0.0017, c, M["steel"], segs=6))
    if extra:
        o += extra(c, M) or []
    base = join([x for x in o if x not in bolt], ID + "_base")
    bol = join(bolt, "Bolt")
    part(ID + "_base", "base", label, [base, bol])
    MARK["Grip"] = Vector((0, gy - 0.03, cz - 0.045))
    MARK["Support"] = Vector((0, P["fore_y1"] - 0.15, az))
    MARK["Rail"] = Vector((0, (P["rail_y0"] + min(P["rail_y1"], L)) / 2, rz + 0.0022))
    MARK["MagPos"] = Vector((0, my, cz - 0.028))
    MARK["MagWell"] = Vector((0, my, cz + 0.004))
    MARK["Ejection"] = Vector((R, P["port_y"], 0.004))
    MARK["BipodMount"] = Vector((0, P["fore_y1"] - 0.04, az - 0.01))

def _bolt(c, P, o):
    bolt = []
    by, R = P["bolt_y"], P["act_r"]
    bolt.append(lathe("cerrojo", [(by, 0.0094), (by + P["bolt_len"], 0.0094)], c, M["steel_bright"], segs=16))
    h = [(a, b + by, z) for a, b, z in P["handle"]]
    hx, hy, hz = h[-1]
    bolt.append(tube("manija_cerrojo", h, 0.0043, c, M["steel"]))
    kr = P["knob_r"]
    bolt.append(lathe("perilla_cerrojo", [(-kr * 1.1, 0.0), (-kr * 1.05, kr * 0.65), (-kr * 0.4, kr), (kr * 0.55, kr), (kr * 1.05, kr * 0.65), (kr * 1.1, 0.0)],
                      c, M[P["knob_mat"]], segs=18, axis="Z", loc=(hx + 0.004, hy, hz - kr * 1.05)))
    o.extend(bolt)
    return bolt

def _mcmillan(ID, label, P, c, o, extra):
    """Culata de fibra de vidrio de una pieza (McMillan A4/A5 y parecidas): guardamanos ancho, asiento de la acción con
    canal del cañón, muñeca, empuñadura casi vertical, culata con carrillera regulable, separadores y cantonera.
    Cargador desmontable (DBM) con su pozo de acero."""
    L, R = P["act_len"], P["act_r"]
    S, St = M["stock"], M["steel"]
    f1 = P["fore_y1"]
    o.append(box("teton_retroceso", (0.036, 0.006, 0.022), (0, L + 0.003, -0.012), c, St, bevel=0.0008))
    o.append(prism("guardamanos", [(f1, -0.006), (f1, -0.045), (f1 - 0.015, -0.054), (L + 0.08, -0.062), (L - 0.003, -0.064), (L - 0.003, -0.004)],
                   0.058, c, S, bevel=0.005, angle=25))
    acc = prism("asiento_accion", [(L + 0.004, 0.002), (L + 0.004, -0.066), (0.03, -0.066), (0.0, -0.06), (-0.012, -0.04), (-0.012, 0.004)],
                0.054, c, S, bevel=0.005, angle=25)
    cut(acc, cutters("c_canal", c, (R * 2 + 0.0008, L * 1.4, 0.03), [(0, L / 2, 0.012)]), "FAST")
    o.append(acc)
    o.append(prism("muneca", [(-0.004, 0.004), (-0.004, -0.052), (-0.02, -0.05), (-0.042, -0.03), (-0.058, -0.004), (-0.052, 0.008)],
                   0.046, c, S, bevel=0.006, angle=25))
    o.append(prism("empunadura", [(-0.004, -0.052), (-0.01, -0.135), (-0.018, -0.15), (-0.056, -0.15), (-0.06, -0.135), (-0.052, -0.08),
                                  (-0.075, -0.05), (-0.04, -0.03)], 0.04, c, S, bevel=0.007, angle=25))
    y1 = P["st_y1"]
    o.append(prism("culata", [(-0.045, 0.006), (-0.115, -0.004), (y1, -0.002), (y1, -0.126), (y1 + 0.018, -0.13), (-0.16, -0.098),
                              (-0.075, -0.068), (-0.055, -0.048)], 0.044, c, S, bevel=0.007, angle=25))
    o.append(prism("carrillera", [(-0.115, 0.002), (y1 + 0.015, 0.004), (y1 + 0.015, 0.028), (-0.135, 0.025), (-0.118, 0.014)], 0.04, c, S,
                   bevel=0.005, angle=25))
    o.append(prism("separadores_carrillera", [(-0.125, -0.004), (y1 + 0.02, -0.002), (y1 + 0.02, 0.003), (-0.125, 0.002)], 0.036, c, M["poly"], bevel=0.001))
    for y in (-0.16, y1 + 0.05):
        o.append(cyl("traba_carrillera", 0.0055, 0.006, (0.023, y, 0.012), c, St, axis="X", segs=12))
    o.append(prism("separadores", [(y1, 0.0), (y1 - 0.01, 0.0), (y1 - 0.01, -0.126), (y1, -0.126)], 0.042, c, M["poly"], bevel=0.0015))
    o.append(prism("cantonera", [(y1 - 0.01, 0.002), (y1 - 0.034, 0.0), (y1 - 0.036, -0.118), (y1 - 0.03, -0.13), (y1 - 0.01, -0.128)], 0.045, c,
                   M["rubber"], bevel=0.004, angle=25))
    for y, z in ((f1 - 0.095, -0.0585), (f1 - 0.04, -0.0565), (y1 + 0.06, -0.118)):
        o.append(cyl("base_anclaje", 0.0045, 0.008, (0, y, z - 0.004), c, St, axis="Z", segs=10))
        o.append(tube("anclaje", [(0, y - 0.006, z - 0.008), (0, y - 0.006, z - 0.014), (0, y + 0.006, z - 0.014), (0, y + 0.006, z - 0.008)], 0.0016, c, St, segs=6))
    my, ml, mw = P["mag_y"], P["mag_len"], P["mag_w"]
    pozo = box("pozo_cargador", (mw + 0.009, ml + 0.012, 0.016), (0, my, -0.068), c, St, bevel=0.0015)
    cut(pozo, cutters("c_pozo", c, (mw + 0.001, ml + 0.001, 0.05), [(0, my, -0.068)]), "FAST")
    o.append(pozo)
    o.append(box("reten_cargador", (0.012, 0.006, 0.01), (0, my - ml / 2 - 0.01, -0.072), c, St, bevel=0.001))
    g0 = my - ml / 2 - 0.016
    o.append(tube("guardamonte", [(0, g0, -0.064), (0, g0 - 0.002, -0.078), (0, g0 - 0.018, -0.086), (0, 0.03, -0.085), (0, 0.018, -0.062)], 0.0044, c, St))
    tY = (g0 + 0.03) / 2 + 0.002
    o.append(prism("cola_disparador", [(tY, -0.055), (tY + 0.004, -0.055), (tY + 0.0055, -0.068), (tY + 0.001, -0.078), (tY - 0.003, -0.076), (tY, -0.066)],
                   0.0062, c, M["steel_bright"], bevel=0.0005))
    for y in (0.016, L - 0.02):
        o.append(cyl("tornillo_accion", 0.0042, 0.003, (0, y, -0.067), c, St, axis="Z", segs=10))
    bolt = _bolt(c, P, o)
    o.append(lathe("cubierta_cerrojo", [(0.0, R * 0.72), (-0.024, R * 0.72), (-0.034, R * 0.55), (-0.038, 0.0)], c, St, segs=20))
    o.append(box("seguro", (0.004, 0.012, 0.006), (R - 0.002, -0.006, 0.0105), c, St, bevel=0.0007))
    if extra:
        o += extra(c, M) or []
    base = join([x for x in o if x not in bolt], ID + "_base")
    part(ID + "_base", "base", label, [base, join(bolt, "Bolt")])
    MARK["Grip"] = Vector((0, -0.035, -0.1))
    MARK["Support"] = Vector((0, f1 - 0.15, -0.055))
    MARK["Rail"] = Vector((0, (P["rail_y0"] + min(P["rail_y1"], L)) / 2, P["rail_z"] + 0.0022))
    MARK["MagPos"] = Vector((0, my, -0.07))
    MARK["MagWell"] = Vector((0, my, -0.064))
    MARK["Ejection"] = Vector((R, P["port_y"], 0.004))
    MARK["BipodMount"] = Vector((0, f1 - 0.04, -0.072))

def suppressor(pid, name, L, R, mat="steel"):
    c = coll(pid)
    sp = lathe("supresor", [(0.0, R * 0.55), (0.014, R * 0.66), (0.024, R), (L - 0.012, R), (L - 0.004, R * 0.9), (L, R * 0.5), (L, 0.0)], c, M[mat], segs=24, angle=25)
    nut = lathe("tuerca", [(0.0, R * 0.7), (0.016, R * 0.7)], c, M["steel_bright"], segs=12)
    part(pid, "muzzle", name, [join([sp, nut], pid)], frame="local", length=L, suppressed=True)

def stock(c, P):
    o = []
    S = M[P["st_mat"]]
    y0, y1, t, b, w = P["st_y0"], P["st_y1"], P["st_top"], P["st_bot"], P["st_w"]
    cz = P["ch_z"]
    k = P["stock"]
    if k in ("esqueleto", "solida", "pulgar"):
        if P["st_hinge"]:
            hy = P.get("hinge_y", y0 - 0.004)
            hz0 = cz if k != "pulgar" else t - 0.05
            o.append(box("bisagra", (w + 0.01, 0.024, (t - hz0) * 0.8), (0, hy, (t + hz0) / 2), c, M["alu"], bevel=0.003))
            for zz in (t - 0.012, hz0 + 0.016):
                o.append(cyl("perno_bisagra", 0.0055, w + 0.014, (0, hy, zz), c, M["steel"], axis="X", segs=12))
            o.append(box("boton_plegado", (0.004, 0.012, 0.012), ((w + 0.01) / 2 + 0.002, hy, (t + hz0) / 2), c, M["steel"], bevel=0.001))
        prof = [(y0 - 0.016, t - 0.004), (y1, t - 0.004), (y1, b), (y1 + 0.05, b), (y0 - 0.07, cz - 0.01), (y0 - 0.016, cz + 0.004)]
        if k == "pulgar":       # culata de pulgar con la empuñadura incluida (AI): y0 = frente de la empuñadura
            prof = [(y0 + 0.005, t - 0.004), (y1, t - 0.004), (y1, b), (y1 + 0.05, b), (y0 - 0.13, cz - 0.062), (y0 - 0.078, cz - 0.1),
                    (y0 - 0.032, cz - 0.098), (y0 - 0.004, cz - 0.02), (y0 + 0.005, cz + 0.004)]
        sk = prism("culata", prof, w, c, S, bevel=0.004 if k == "esqueleto" else 0.006, angle=30)
        if k == "esqueleto":
            cut(sk, prism("c_hueco", [(y0 - 0.045, t - 0.02), (y1 + 0.03, t - 0.02), (y1 + 0.03, b + 0.022), (y1 + 0.065, b + 0.022), (y0 - 0.065, cz + 0.005), (y0 - 0.045, cz + 0.012)], 0.08, c, S))
        elif k == "pulgar":
            cut(sk, prism("c_pulgar", [(y0 - 0.047, cz + 0.004), (y0 - 0.105, cz + 0.008), (y0 - 0.124, cz - 0.02), (y0 - 0.114, cz - 0.054),
                                      (y0 - 0.072, cz - 0.06), (y0 - 0.052, cz - 0.03)], 0.08, c, S))
        o.append(sk)
        if P["st_monopod"]:
            o.append(_rail("riel_culata", c, y1 + 0.03, y1 + 0.14, b + 0.002 - 0.0022 + (0.02 if k == "esqueleto" else 0.0), side=0))
            o.append(cyl("monopode", 0.007, 0.05, (0, y1 + 0.07, b - 0.02), c, M["alu"], axis="Z", segs=12))
            o.append(cyl("rueda_monopode", 0.012, 0.009, (0, y1 + 0.07, b - 0.005), c, M["poly"], axis="Z", segs=16))
    else:   # «tubo»: tubo del amortiguador estilo AR + culata deslizante
        tr = P["st_tube_r"]
        o.append(lathe("tubo_culata", [(y0, tr), (y1 + 0.05, tr)], c, M["alu"], segs=16, loc=(0, 0, t - 0.014)))
        o.append(prism("culata", [(y1 + 0.13, t + 0.004), (y1, t + 0.006), (y1, b), (y1 + 0.03, b), (y1 + 0.13, t - 0.03)], w, c, S, bevel=0.006, angle=30))
    if P["st_cheek"]:
        ch = P["cheek_mat"]
        o.append(prism("carrillera", [(y0 - 0.03, t), (y1 + 0.045, t), (y1 + 0.043, t + 0.026), (y0 - 0.05, t + 0.024), (y0 - 0.034, t + 0.014)], w + 0.004, c, M[ch], bevel=0.005, angle=25))
        for yy in (y0 - 0.07, y1 + 0.08):
            o.append(cyl("poste_carrillera", 0.0035, 0.012, (0, yy, t - 0.004), c, M["steel"], axis="Z", segs=10))
        o.append(cyl("rueda_carrillera", 0.011, 0.007, (w / 2 + 0.004, (y0 + y1) / 2, t - 0.008), c, M["poly"], axis="X", segs=18))
    o.append(prism("placa_cantonera", [(y1, t + 0.002), (y1 - 0.01, t + 0.002), (y1 - 0.01, b - 0.002), (y1, b - 0.002)], w + 0.004, c, M["alu"], bevel=0.0015))
    o.append(prism("cantonera", [(y1 - 0.01, t + 0.006), (y1 - 0.03, t + 0.004), (y1 - 0.032, b + 0.008), (y1 - 0.026, b - 0.006), (y1 - 0.01, b - 0.004)], w + 0.01, c, M[P["pad_mat"]], bevel=0.005, angle=25))
    o.append(cyl("perilla_cantonera", 0.0065, 0.009, (w / 2 + 0.006, y1 - 0.005, (t + b) / 2), c, M["alu"], axis="X", segs=14))
    o.append(tube("anclaje_culata", [(0, y1 + 0.02, b + 0.002), (0, y1 + 0.02, b - 0.007), (0, y1 + 0.032, b - 0.007), (0, y1 + 0.032, b + 0.002)], 0.0017, c, M["steel"], segs=6))
    return o

def barrels(B, P):
    """B: [(pid, nombre, pulgadas, r_recámara, r_boca, estriado, rosca)]."""
    for pid, name, L, r0, r1, flu, thr in B:
        c = coll(pid)
        y0 = P["act_len"] + 0.008
        y1 = P.get("chamber", 0.2) + L * IN
        b = lathe("canon", [(y0, r0), (y0 + 0.07, r0), (y0 + 0.19, r0 * 0.92), (y1 - 0.004, r1), (y1, r1 * 0.85)], c, M["steel"], segs=24, angle=20)
        if flu:
            fy0, fy1 = y0 + 0.2, y1 - 0.05
            rr = (r0 * 0.92 + r1) / 2
            locs = [(rr, (fy0 + fy1) / 2, 0), (-rr, (fy0 + fy1) / 2, 0), (0, (fy0 + fy1) / 2, rr), (0, (fy0 + fy1) / 2, -rr)]
            cut(b, cutters("c_estrias", c, (0.005, fy1 - fy0, 0.005), locs))
            d = rr * 0.7071
            cut(b, cutters("c_estrias2", c, (0.005, fy1 - fy0, 0.005), [(d, (fy0 + fy1) / 2, d), (-d, (fy0 + fy1) / 2, d), (d, (fy0 + fy1) / 2, -d), (-d, (fy0 + fy1) / 2, -d)], rot=("Y", math.radians(45))))
        ob = [b]
        if thr:
            ob.append(lathe("rosca", [(y1, r1 * 0.66), (y1 + 0.016, r1 * 0.66)], c, M["steel_bright"], segs=14))
        part(pid, "barrel", name, [join(ob, pid)], length_in=L, muzzle=[0.0, y1 + (0.016 if thr else 0.0), 0.0])

def muzzle(pid, name, length, r, ports=3, estilo="lados", mat="steel"):
    """Freno de boca: «lados» (pares de puertos laterales), «radial» (filas de agujeros alrededor), «ai» (dos cámaras
    grandes con deflector), «flecha» (punta en flecha de dos cámaras, tipo .50)."""
    c = coll(pid)
    if estilo == "flecha":
        br = lathe("freno", [(0.0, r * 0.9), (0.01, r), (length * 0.55, r * 1.25), (length * 0.6, r * 0.9), (length * 0.95, r * 1.25), (length, r * 0.6), (length, 0.0)], c, M[mat], segs=20)
    else:
        br = lathe("freno", [(0.0, r * 0.93), (0.005, r), (length - 0.005, r), (length, r * 0.86), (length, 0.0)], c, M[mat], segs=20)
    if estilo in ("lados", "flecha"):
        h = length * 0.7 / ports
        cut(br, cutters("c_puertos", c, (r * 3.2, h * 0.6, r * 1.05), [(0, 0.012 + h * (k + 0.3), 0) for k in range(ports)]))
    elif estilo == "ai":
        cut(br, cutters("c_puertos", c, (r * 3.2, length * 0.3, r * 1.3), [(0, length * 0.3, 0), (0, length * 0.72, 0)]))
    else:   # radial
        n = max(2, int(length / 0.009))
        locs = [(0, 0.008 + k * (length - 0.016) / (n - 1), 0) for k in range(n)]
        cut(br, cutters("c_lados", c, (r * 3.2, 0.0045, 0.0045), locs), "FAST")
        cut(br, cutters("c_arriba", c, (0.0045, 0.0045, r * 3.2), [(0, y + 0.004, 0) for _, y, _ in locs]), "FAST")
    cut(br, cutters("c_anima", c, (0.008, length * 3, 0.008), [(0, length / 2, 0)]), "FAST")
    nut = lathe("tuerca", [(-0.006, r * 1.02), (0.0, r * 1.02)], c, M["steel"], segs=12)
    part(pid, "muzzle", name, [join([br, nut], pid)], frame="local", length=length, suppressed=False)

def mags(G, P):
    """G: [(pid, nombre, tiros, alto, material)]."""
    for pid, name, n, h, mat in G:
        c = coll(pid)
        y, z0, w, l = P["mag_y"], (P["ch_z"] + 0.004) if P["stock"] != "mcmillan" else -0.062, P["mag_w"], P["mag_len"]
        p = [box("cargador", (w, l, h), (0, y, z0 - h / 2), c, M[mat], bevel=0.0015)]
        for sx in (-1, 1):
            p.append(box("nervio", (0.0015, l * 0.7, h * 0.6), (sx * (w / 2 + 0.0006), y, z0 - h * 0.5), c, M[mat], bevel=0.0005))
        p.append(box("base_cargador", (w + 0.004, l + 0.005, 0.008), (0, y, z0 - h - 0.004), c, M["poly"], bevel=0.0025))
        part(pid, "mag", name, [join(p, pid)], rounds=n)

def build_all(ID, label, P0, B, MZ, G, extra=None, optics=None):
    global M, PARTS, MARK
    PARTS, MARK = rpr.PARTS, rpr.MARK          # build.py recarga rpr: tomar sus diccionarios actuales
    P = dict(D)
    P.update(P0)
    M.clear()
    M.update(lib.std_mats())
    rpr.M = M
    PARTS.clear()
    MARK.clear()
    receiver(ID, label, P, extra)
    barrels(B, P)
    for m in MZ:
        if m[-1] == "supresor":
            suppressor(*m[:-1])
        else:
            muzzle(*m)
    mags(G, P)
    if optics:
        optics(M)
    rpr.internals()
    PARTS[ID + "_internals"] = PARTS.pop("rpr_internals")
    return PARTS, MARK
