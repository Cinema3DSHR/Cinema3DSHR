"""Familia «bullpup» de tirador (SVU, QBU-88, DSR-1, Desert Tech SRS, WA 2000): el cajón va DENTRO de la culata, detrás de
la empuñadura, y el cargador queda entre la empuñadura y la cantonera (en el DSR-1 además se lleva un cargador de
repuesto delante del guardamonte). Generador con parámetros: cuerpo, carrillera, arriba (riel largo, asa con riel del
QBU o el MARCO de aluminio del WA 2000 que abraza al cañón), guardamanos, empuñadura y cargador. Marco igual que el RPR:
eje del ánima z = 0, +Y hacia la boca; la cantonera queda en y = butt_y (negativa)."""
import bpy, math
from mathutils import Vector
import lib
import rpr
import fam_chasis as FC
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
M = {}
coll = rpr.coll
part = rpr.part

D = dict(butt_y=-0.25, body_y1=0.2, top_z=0.012, bot_z=-0.12, w=0.044, body_mat="poly", grip_y=0.15, grip_mat="poly",
         mag_y=0.03, mag_len=0.07, mag_w=0.026, mag_curva=0.0, mag_repuesto=False, chamber=0.06, accion="bolt",
         top="rail", rail_y0=-0.12, rail_y1=0.3, rail_z=0.032, asa_y=(-0.02, 0.16), fore="tubo", fore_y1=0.4, fore_r=0.024,
         fore_mat="poly", cheek=True, cheek_mat="poly", monopod=False, marco_y1=0.62, label="")

def receiver(ID, label, P, extra=None):
    c = coll(ID + "_base")
    o = []
    B, by, y1, tz, bz, w = M[P["body_mat"]], P["butt_y"], P["body_y1"], P["top_z"], P["bot_z"], P["w"]
    my, ml = P["mag_y"], P["mag_len"]
    gy = P["grip_y"]
    # cuerpo: la culata con el cajón adentro, el pozo del cargador y la cola hasta la cantonera
    prof = [(by, tz), (my - ml / 2 - 0.03, tz + 0.004), (y1 - 0.03, tz + 0.002), (y1, tz - 0.006), (y1, -0.028), (gy + 0.03, -0.034),
            (my + ml / 2 + 0.008, -0.04), (my - ml / 2 - 0.008, -0.04), (by + 0.09, -0.055), (by + 0.03, bz), (by, bz)]
    body = prism("cuerpo", prof, w, c, B, bevel=0.005, angle=25)
    cut(body, cutters("c_ventana", c, (0.02, 0.06, 0.014), [(w / 2 + 0.004, P["chamber"] - 0.04, 0.0)]))
    o.append(body)
    o.append(box("tapa_cajon", (w * 0.6, (y1 - by) * 0.55, 0.006), (0, my - 0.02, tz + 0.005), c, M["steel"], bevel=0.0015))
    if P["cheek"]:
        Ch = M[P["cheek_mat"]]
        o.append(prism("carrillera", [(by + 0.015, tz + 0.004), (my - ml / 2 - 0.02, tz + 0.006), (my - ml / 2 - 0.03, tz + 0.026), (by + 0.03, tz + 0.03)], w * 0.8, c, Ch, bevel=0.005, angle=25))
        o.append(cyl("perilla_carrillera", 0.009, 0.006, (w / 2 + 0.003, by + 0.08, tz - 0.01), c, M["poly"], axis="X", segs=14))
    o.append(prism("cantonera", [(by, tz + 0.006), (by - 0.016, tz + 0.006), (by - 0.018, bz - 0.004), (by, bz - 0.004)], w + 0.004, c, M["rubber"], bevel=0.004))
    if P["monopod"]:
        o.append(cyl("monopode", 0.0065, 0.05, (0, by + 0.05, bz - 0.022), c, M["alu"], axis="Z", segs=12))
        o.append(cyl("rueda_monopode", 0.011, 0.008, (0, by + 0.05, bz - 0.004), c, M["alu"], axis="Z", segs=14))
    # empuñadura, guardamonte y cola del disparador (adelante: varillaje hasta el mecanismo de atrás)
    G = M[P["grip_mat"]]
    o.append(prism("empunadura", [(gy + 0.02, -0.032), (gy - 0.006, -0.11), (gy - 0.012, -0.122), (gy - 0.042, -0.118), (gy - 0.034, -0.096), (gy - 0.016, -0.034)], 0.03, c, G, bevel=0.005, angle=25))
    o.append(tube("guardamonte", [(0, gy + 0.072, -0.03), (0, gy + 0.07, -0.05), (0, gy + 0.05, -0.058), (0, gy + 0.03, -0.056), (0, gy + 0.016, -0.04)], 0.0045, c, G))
    o.append(prism("cola_disparador", [(gy + 0.04, -0.03), (gy + 0.044, -0.03), (gy + 0.0455, -0.043), (gy + 0.041, -0.052), (gy + 0.037, -0.05), (gy + 0.04, -0.041)], 0.0062, c, M["steel_bright"], bevel=0.0005))
    o.append(box("seguro", (w + 0.002, 0.008, 0.006), (0, gy + 0.005, -0.026), c, M["steel"], bevel=0.001))
    o.append(box("reten_cargador", (w + 0.002, 0.01, 0.008), (0, my - ml / 2 - 0.012, -0.046), c, M["steel"], bevel=0.001))
    if P["mag_repuesto"]:
        o.append(prism("cargador_repuesto", [(gy + 0.085, -0.028), (gy + 0.15, -0.028), (gy + 0.152, -0.085), (gy + 0.087, -0.085)], P["mag_w"], c, M["steel"], bevel=0.0014))
    # arriba
    if P["top"] == "rail":
        o.append(FC._rail("riel", c, P["rail_y0"], P["rail_y1"], P["rail_z"]))
        for y in (P["rail_y0"] + 0.03, (P["rail_y0"] + P["rail_y1"]) / 2, P["rail_y1"] - 0.03):
            o.append(box("pie_riel", (0.02, 0.02, P["rail_z"] - tz - 0.002), (0, y, (P["rail_z"] + tz) / 2), c, M["alu"], bevel=0.0015))
    elif P["top"] == "asa":
        a0, a1 = P["asa_y"]
        for y in (a0, a1):
            o.append(prism("poste_asa", [(y - 0.02, tz), (y + 0.02, tz), (y + 0.012, P["rail_z"] - 0.004), (y - 0.012, P["rail_z"] - 0.004)], 0.022, c, B, bevel=0.003))
        o.append(box("asa", (0.024, a1 - a0 + 0.03, 0.01), (0, (a0 + a1) / 2, P["rail_z"] - 0.006), c, B, bevel=0.003))
        o.append(FC._rail("riel", c, a0 - 0.01, a1 + 0.01, P["rail_z"]))
    elif P["top"] == "marco":   # WA 2000: viga arriba y viga abajo que sostienen el cañón de punta a punta
        Al = M["alu"]
        y2 = P["marco_y1"]
        o.append(box("viga_superior", (0.022, y2 - (my - 0.06), 0.014), (0, (y2 + my - 0.06) / 2, 0.026), c, Al, bevel=0.002))
        o.append(FC._rail("riel", c, my - 0.05, y1 + 0.12, 0.0352))
        o.append(box("viga_inferior", (0.022, y2 - y1, 0.016), (0, (y2 + y1) / 2, -0.03), c, Al, bevel=0.002))
        o.append(box("puente_delantero", (0.026, 0.03, 0.07), (0, y2 - 0.015, -0.002), c, Al, bevel=0.003))
        cut(o[-1], cutters("c_paso_canon", c, (0.026, 0.05, 0.026), [(0, y2 - 0.015, 0.0)]), "FAST")
    # guardamanos
    F, fy1, fr = M[P["fore_mat"]], P["fore_y1"], P["fore_r"]
    if P["fore"] == "tubo":
        gu = lathe("guardamanos", [(y1 - 0.01, fr * 1.05), (y1 + 0.01, fr), (fy1 - 0.01, fr), (fy1, fr * 0.8)], c, F, segs=18, angle=40)
        cut(gu, cutters("c_ventilacion", c, (fr * 3, 0.014, 0.008), [(0, y1 + 0.04 + k * 0.035, -fr * 0.5) for k in range(int((fy1 - y1 - 0.06) / 0.035))]), "FAST")
        o.append(gu)
    elif P["fore"] == "mlok":
        gu = lathe("guardamanos", [(y1 - 0.005, fr), (fy1, fr)], c, F, segs=8, angle=50)
        gu.rotation_euler = (0, math.pi / 8, 0)
        cut(gu, cutters("c_mlok", c, (0.012, 0.03, 0.008), [(sx * fr, y1 + 0.04 + k * 0.05, -0.004) for k in range(max(1, int((fy1 - y1 - 0.06) / 0.05))) for sx in (-1, 1)]), "FAST")
        o.append(gu)
        o.append(FC._rail("riel_abajo", c, y1 + 0.03, fy1 - 0.01, -fr - 0.0022, side=0))
    # cerrojo (detrás de la empuñadura: la manija queda al lado de la cara del tirador)
    bolt = []
    if P["accion"] == "bolt":
        hy = P["chamber"] - 0.13
        bolt.append(lathe("cuerpo_cerrojo", [(hy - 0.03, 0.009), (hy + 0.05, 0.009)], c, M["steel_bright"], segs=14, loc=(0, 0, 0.002)))
        bolt.append(tube("manija", [(0.0, hy, 0.002), (0.03, hy - 0.005, -0.004), (0.045, hy - 0.012, -0.016)], 0.0042, c, M["steel"]))
        bolt.append(lathe("bola", [(-0.011, 0.0), (-0.008, 0.008), (0.006, 0.009), (0.011, 0.0)], c, M["poly"], segs=14, axis="X", loc=(0.05, hy - 0.014, -0.02)))
    else:
        bolt.append(box("portacerrojo", (0.006, 0.05, 0.012), (w / 2 + 0.001, P["chamber"] - 0.04, 0.0), c, M["steel_bright"], bevel=0.001))
        bolt.append(prism("manija_carga", [(y1 - 0.02, 0.0), (y1 + 0.005, 0.0), (y1 + 0.005, 0.01), (y1 - 0.02, 0.012)], 0.012, c, M["steel"], x=w / 2 + 0.008, bevel=0.001))
    o.extend(bolt)
    if extra:
        o += extra(c, M) or []
    base = join([x for x in o if x not in bolt], ID + "_base")
    part(ID + "_base", "base", label, [base, join(bolt, "Bolt")])
    MARK = rpr.MARK
    MARK["Grip"] = Vector((0, gy - 0.025, -0.08))
    MARK["Support"] = Vector((0, (y1 + fy1) / 2 if P["fore"] != "none" else y1 - 0.03, -fr))
    MARK["Rail"] = Vector((0, my - 0.02, P["rail_z"] + 0.0022 if P["top"] != "marco" else 0.0374))
    MARK["MagPos"] = Vector((0, my, -0.08))
    MARK["MagWell"] = Vector((0, my, -0.045))
    MARK["Ejection"] = Vector((w / 2, P["chamber"] - 0.04, 0.0))
    MARK["BipodMount"] = Vector((0, (fy1 if P["fore"] != "none" else P["marco_y1"]) - 0.04, -fr - 0.008))

def barrels(B, P):
    """B: [(pid, nombre, pulgadas, r_recámara, r_boca, boca, estriado)] — boca: «freno», «fh», «moderador», «rosca», «nada»."""
    St = M["steel"]
    for pid, name, Lb, r0, r1, boca, flu in B:
        c = coll(pid)
        y0 = P["body_y1"] - 0.02
        y1 = P["chamber"] + Lb * IN
        b = lathe("canon", [(y0, r0), (y0 + 0.08, r0), (y0 + 0.16, r0 * 0.88), (y1, r1)], c, St, segs=22, angle=20)
        if flu:
            L = y1 - y0 - 0.25
            cs = []
            for k in range(6):
                a = k * math.pi / 3
                cs.append((math.cos(a) * r1 * 1.08, y0 + 0.17 + L / 2, math.sin(a) * r1 * 1.08))
            cut(b, cutters("c_estrias", c, (0.004, L, 0.004), cs), "FAST")
        ob = [b]
        mz = y1
        if boca == "freno":
            fb = lathe("freno", [(y1, r1 * 1.55), (y1 + 0.08, r1 * 1.55), (y1 + 0.084, r1 * 1.3), (y1 + 0.084, 0.0)], c, St, segs=18)
            cut(fb, cutters("c_puertos", c, (0.04, 0.011, 0.012), [(0, y1 + 0.014 + k * 0.02, 0.0) for k in range(3)]), "FAST")
            ob.append(fb)
            mz = y1 + 0.084
        elif boca == "fh":
            fh = lathe("apagallamas", [(y1, r1 * 1.25), (y1 + 0.055, r1 * 1.25), (y1 + 0.058, r1), (y1 + 0.058, 0.0)], c, St, segs=16)
            cut(fh, cutters("c_ranuras", c, (0.0035, 0.035, 0.03), [(math.cos(a) * r1 * 1.25, y1 + 0.035, math.sin(a) * r1 * 1.25) for a in (0.5, 1.8, 3.1, 4.4, 5.7)]), "FAST")
            ob.append(fh)
            mz = y1 + 0.058
        elif boca == "moderador":   # SVU: cuerpo grande de tres cámaras (freno y reductor de fogonazo)
            md = lathe("moderador", [(y1 - 0.06, 0.0), (y1 - 0.06, 0.02), (y1 + 0.08, 0.02), (y1 + 0.088, 0.016), (y1 + 0.088, 0.0)], c, St, segs=20, angle=25)
            cut(md, cutters("c_ventanas", c, (0.05, 0.012, 0.01), [(0, y1 - 0.02 + k * 0.03, 0.0) for k in range(4)]), "FAST")
            ob.append(md)
            mz = y1 + 0.088
        elif boca == "rosca":
            ob.append(lathe("rosca", [(y1, r1 * 0.68), (y1 + 0.014, r1 * 0.68)], c, M["steel_bright"], segs=14))
            mz = y1 + 0.014
        if P.get("gas"):
            gy = P["gas"]
            ob.append(lathe("tubo_gases", [(y0, 0.0065), (gy, 0.0065)], c, St, segs=12, loc=(0, 0, 0.02)))
            ob.append(box("bloque_gases", (0.02, 0.026, 0.03), (0, gy, 0.007), c, St, bevel=0.0015))
        if P.get("guion"):
            ob.append(box("base_guion", (0.014, 0.024, 0.02), (0, y1 - 0.03, 0.014), c, St, bevel=0.0012))
        part(pid, "barrel", name, [join(ob, pid)], length_in=Lb, muzzle=[0.0, mz, 0.0])

def mags(G, P):
    """G: [(pid, nombre, tiros, alto, material)]."""
    for pid, name, n, h, mat in G:
        c = coll(pid)
        y, l, w, cv = P["mag_y"], P["mag_len"], P["mag_w"], P["mag_curva"]
        z0 = -0.04
        p = [prism("cargador", [(y - l / 2, z0), (y + l / 2, z0), (y + l / 2 + cv * h, z0 - h), (y - l / 2 + cv * h, z0 - h)], w, c, M[mat], bevel=0.0015)]
        for sx in (-1, 1):
            p.append(prism("nervio", [(y - l * 0.3, z0 - 0.008), (y + l * 0.3, z0 - 0.008), (y + l * 0.3 + cv * h * 0.8, z0 - h * 0.85), (y - l * 0.3 + cv * h * 0.8, z0 - h * 0.85)],
                           0.0015, c, M[mat], x=sx * (w / 2 + 0.0006), bevel=0.0004))
        p.append(box("base_cargador", (w + 0.004, l + 0.006, 0.008), (0, y + cv * h, z0 - h - 0.004), c, M["poly"], bevel=0.002))
        part(pid, "mag", name, [join(p, pid)], rounds=n)

def build_all(ID, label, P0, B, MZ, G, extra=None, optics=None):
    P = dict(D)
    P.update(P0)
    M.clear()
    M.update(lib.std_mats())
    rpr.M = M
    FC.M = M
    FC.PARTS, FC.MARK = rpr.PARTS, rpr.MARK
    rpr.PARTS.clear()
    rpr.MARK.clear()
    receiver(ID, label, P, extra)
    barrels(B, P)
    for m in MZ:
        if m[-1] == "supresor":
            FC.suppressor(*m[:-1])
        else:
            FC.muzzle(*m)
    mags(G, P)
    if optics:
        optics(M)
    rpr.internals()
    rpr.PARTS[ID + "_internals"] = rpr.PARTS.pop("rpr_internals")
    return rpr.PARTS, rpr.MARK
