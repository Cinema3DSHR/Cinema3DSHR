"""Familia «AR» (Stoner): generador con parámetros para los semiautomáticos de tirador con cajón superior plano con riel
y cajón inferior con pozo de cargador (SR-25, M110, G28 / M110A1, Mk 12, C20). Cada fusil es un módulo corto que da sus
medidas: largo del cajón (AR-15 o AR-10), guardamanos (tubo liso, tubo con rieles o M-LOK), culata (A2 fija, PRS
regulable, HK de tirador o M4 telescópica), cargador recto o curvo y su boca. Marco igual que el RPR: eje del ánima z = 0,
+Y hacia la boca, cola del cajón superior y = 0. Medidas aproximadas a partir de fotos de cada fusil."""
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

D = dict(up_len=0.215, up_w=0.036, up_mat="alu", up_top=0.022, low_mat="alu", rail_z=0.0265,
         fore="rieles", fore_y1=0.56, fore_r=0.027, fore_zc=-0.002, fore_mat="alu", fore_slots=6, fore_segs=8,
         stock="a2", st_y1=-0.27, st_mat="poly", grip_mat="poly",
         mag_y=0.1, mag_len=0.075, mag_w=0.026, mag_curva=0.0, chamber=0.15, guard_mat="alu", label="")

def receiver(ID, label, P, extra=None):
    c = coll(ID + "_base")
    o = []
    A, L, W, T = M[P["up_mat"]], P["up_len"], P["up_w"], P["up_top"]
    # cajón superior: lados planos con la ventana de expulsión, guardapolvo y asistente de cierre
    up = prism("cajon_sup", [(0.0, -0.012), (L, -0.012), (L, T), (L - 0.012, T + 0.002), (0.012, T + 0.002), (0.0, T - 0.004)], W, c, A, bevel=0.0018)
    cut(up, cutters("c_ventana", c, (0.02, 0.06, 0.016), [(W / 2 + 0.002, L * 0.45, 0.003)]))
    cut(up, cutters("c_rebaje", c, (0.006, L * 0.6, 0.006), [(-W / 2 - 0.0015, L * 0.5, 0.014)]), "FAST")
    o.append(up)
    o.append(box("guardapolvo", (0.0012, 0.055, 0.015), (W / 2 + 0.0004, L * 0.45 + 0.004, -0.004), c, A, bevel=0.0003))
    o.append(cyl("asistente", 0.0055, 0.016, (W / 2 + 0.006, L * 0.2, 0.012), c, A, axis="X", segs=12))
    o.append(FC._rail("riel", c, 0.004, L - 0.002, P["rail_z"]))
    # cajón inferior: pozo del cargador, guardamonte, retén, seguro y retén del cerrojo
    Lo = M[P["low_mat"]]
    my, ml, mw = P["mag_y"], P["mag_len"], P["mag_w"]
    # (sin puntos en línea ni bordes que vuelven sobre sí mismos: el bisel los convertía en una cuña negra horneada en el SR-25, el M110, el C20 y el Mk 12)
    yp, yl = my + ml / 2 + 0.006, L - 0.01
    frente = [(yl, -0.012), (yl, -0.024), (yp, -0.036)] if yl > yp + 0.004 else [(yp, -0.012)]
    o.append(prism("cajon_inf", frente + [(yp - 0.002, -0.06), (my - ml / 2 - 0.006, -0.062),
                                 (my - ml / 2 - 0.012, -0.04), (0.035, -0.04), (0.012, -0.03), (0.0, -0.012)], W - 0.002, c, Lo, bevel=0.002))
    o.append(tube("guardamonte", [(0, my - ml / 2 - 0.01, -0.044), (0, my - ml / 2 - 0.012, -0.056), (0, 0.03, -0.058), (0, 0.022, -0.044)], 0.0042, c, M[P["guard_mat"]]))
    o.append(prism("cola_disparador", [(0.05, -0.04), (0.054, -0.04), (0.0555, -0.05), (0.0515, -0.057), (0.0475, -0.055), (0.05, -0.048)], 0.006, c, M["steel_bright"], bevel=0.0005))
    o.append(box("reten_cargador", (0.004, 0.01, 0.01), (W / 2 + 0.001, my - ml / 2 - 0.012, -0.036), c, M["steel"], bevel=0.001))
    o.append(box("seguro", (0.004, 0.014, 0.006), (-W / 2 - 0.001, 0.035, -0.03), c, M["steel"], bevel=0.0008))
    o.append(box("reten_cerrojo", (0.004, 0.022, 0.008), (-W / 2 - 0.001, my - 0.01, -0.02), c, M["steel"], bevel=0.0008))
    for y in (0.012, L - 0.02):
        o.append(cyl("pasador", 0.0035, W + 0.003, (0, y, -0.024), c, M["steel"], axis="X", segs=10))
    # empuñadura AR
    G = M[P["grip_mat"]]
    o.append(prism("empunadura", [(0.024, -0.034), (-0.004, -0.112), (-0.01, -0.124), (-0.04, -0.12), (-0.036, -0.1), (-0.018, -0.05), (-0.012, -0.036), (0.002, -0.016)], 0.03, c, G, bevel=0.005, angle=25))
    # guardamanos flotante
    F, y0, y1, fr, zc = M[P["fore_mat"]], L, P["fore_y1"], P["fore_r"], P["fore_zc"]
    o.append(lathe("tuerca_canon", [(L, 0.019), (L + 0.016, 0.019)], c, M["steel"], segs=16))
    if callable(P["fore"]):       # guardamanos propio (armas de evento: fantasia.py)
        o += P["fore"](c, P, M)
    elif P["fore"] == "liso":       # tubo liso (SR-25 temprano, Mk 12 Mod 0 / PRI)
        gu = lathe("guardamanos", [(y0 + 0.012, fr), (y1, fr)], c, F, segs=20, loc=(0, 0, zc), angle=40)
        cut(gu, cutters("c_ventilacion", c, (fr * 3, 0.012, 0.006), [(0, y0 + 0.04 + k * 0.03, zc - fr * 0.4) for k in range(int((y1 - y0 - 0.06) / 0.03))]), "FAST")
        o.append(gu)
        o.append(FC._rail("riel_guardamanos", c, y0 + 0.012, y0 + 0.11, zc + fr + 0.0022))
    else:
        gu = lathe("guardamanos", [(y0 + 0.012, fr), (y1, fr)], c, F, segs=P["fore_segs"], loc=(0, 0, zc), angle=50)
        gu.rotation_euler = (0, math.pi / P["fore_segs"], 0)
        n = P["fore_slots"]
        if n:
            sl = [(sx * fr, y0 + 0.05 + k * (y1 - y0 - 0.08) / max(1, n - 1), zc - 0.004) for k in range(n) for sx in (-1, 1)]
            cut(gu, cutters("c_mlok", c, (0.012, 0.03, 0.008), sl), "FAST")
        o.append(gu)
        o.append(FC._rail("riel_guardamanos", c, y0 + 0.014, y1 - 0.004, zc + fr + 0.0022))
        if P["fore"] == "rieles":   # cuatro rieles (KAC URX / Daniel Defense)
            for sx in (-1, 1):
                o.append(FC._rail("riel_lado", c, y0 + 0.03, y1 - 0.01, fr + 0.0022, side=sx))
            o.append(FC._rail("riel_abajo", c, y0 + 0.03, y1 - 0.01, zc - fr - 0.0022, side=0))
    # tubo del amortiguador y culata
    o += stock(c, P)
    bolt = [box("portacerrojo", (0.006, 0.05, 0.012), (W / 2 - 0.004, L * 0.45, 0.003), c, M["steel_bright"], bevel=0.001)]
    bolt.append(prism("manija_carga", [(0.0, 0.016), (0.03, 0.016), (0.03, 0.021), (0.0, 0.021)], 0.012, c, A, bevel=0.0008))
    bolt.append(prism("traba_manija", [(-0.012, 0.014), (0.004, 0.014), (0.004, 0.022), (-0.012, 0.022)], 0.036, c, A, bevel=0.0015))
    o.extend(bolt)
    o.append(tube("anclaje", [(0, y1 - 0.07, zc - fr), (0, y1 - 0.07, zc - fr - 0.008), (0, y1 - 0.058, zc - fr - 0.008), (0, y1 - 0.058, zc - fr)], 0.0017, c, M["steel"], segs=6))
    if extra:
        o += extra(c, M) or []
    base = join([x for x in o if x not in bolt], ID + "_base")
    part(ID + "_base", "base", label, [base, join(bolt, "Bolt")])
    MARK = rpr.MARK
    MARK["Grip"] = Vector((0, -0.01, -0.08))
    MARK["Support"] = Vector((0, y1 - 0.15, zc - fr))
    MARK["Rail"] = Vector((0, L * 0.5, P["rail_z"] + 0.0022))
    MARK["MagPos"] = Vector((0, my, -0.075))
    MARK["MagWell"] = Vector((0, my, -0.055))
    MARK["Ejection"] = Vector((W / 2, L * 0.45, 0.003))
    MARK["BipodMount"] = Vector((0, y1 - 0.04, zc - fr - 0.01))

def stock(c, P):
    o = []
    S, y1, k = M[P["st_mat"]], P["st_y1"], P["stock"]
    tz = 0.004
    if callable(k):               # culata propia (fantasia.py)
        return k(c, P, M)
    o.append(lathe("tubo_culata", [(0.0, 0.0145), (y1 + (0.03 if k != "a2" else 0.05), 0.0145)], c, M["alu"], segs=16, loc=(0, 0, tz)))
    o.append(lathe("anillo_tubo", [(-0.006, 0.017), (0.0, 0.017)], c, M["alu"], segs=16, loc=(0, 0, tz)))
    if k == "a2":
        o.append(prism("culata", [(-0.03, 0.02), (y1, 0.024), (y1, -0.1), (y1 + 0.03, -0.098), (-0.03, -0.014)], 0.04, c, S, bevel=0.006, angle=25))
        o.append(prism("cantonera", [(y1, 0.026), (y1 - 0.012, 0.026), (y1 - 0.012, -0.101), (y1, -0.101)], 0.042, c, M["poly"], bevel=0.003))
    elif k == "prs":     # culata regulable tipo PRS: cuerpo, carrillera y cantonera con sus perillas
        o.append(prism("culata", [(-0.05, 0.004), (y1 + 0.02, 0.004), (y1 + 0.02, -0.105), (y1 + 0.06, -0.105), (-0.05, -0.02)], 0.04, c, S, bevel=0.005, angle=25))
        o.append(prism("carrillera", [(-0.07, 0.006), (y1 + 0.03, 0.006), (y1 + 0.03, 0.03), (-0.08, 0.03)], 0.036, c, S, bevel=0.005, angle=25))
        o.append(cyl("perilla_carrillera", 0.011, 0.007, (0.024, (y1 - 0.05) / 2, 0.0), c, M["poly"], axis="X", segs=16))
        o.append(cyl("perilla_largo", 0.011, 0.007, (0.024, y1 + 0.04, -0.05), c, M["poly"], axis="X", segs=16))
        o.append(prism("cantonera", [(y1 + 0.02, 0.008), (y1, 0.008), (y1 - 0.002, -0.106), (y1 + 0.02, -0.11)], 0.044, c, M["rubber"], bevel=0.004))
        o.append(cyl("monopode", 0.006, 0.045, (0, y1 + 0.05, -0.125), c, M["alu"], axis="Z", segs=12))
    elif k == "hk":      # culata de tirador HK: carrillera y cantonera regulables, cuerpo macizo
        o.append(prism("culata", [(-0.03, 0.012), (y1 + 0.01, 0.012), (y1 + 0.01, -0.1), (y1 + 0.05, -0.1), (-0.03, -0.018)], 0.042, c, S, bevel=0.006, angle=25))
        o.append(prism("carrillera", [(-0.06, 0.014), (y1 + 0.02, 0.014), (y1 + 0.02, 0.032), (-0.07, 0.03)], 0.036, c, S, bevel=0.005, angle=25))
        o.append(prism("cantonera", [(y1 + 0.01, 0.014), (y1 - 0.012, 0.014), (y1 - 0.014, -0.102), (y1 + 0.01, -0.104)], 0.046, c, M["rubber"], bevel=0.004))
        o.append(cyl("rueda", 0.01, 0.007, (0.024, y1 + 0.06, -0.01), c, M["poly"], axis="X", segs=16))
    else:                # «m4»: telescópica
        o.append(prism("culata", [(y1 + 0.09, 0.02), (y1, 0.022), (y1, -0.085), (y1 + 0.02, -0.088), (y1 + 0.09, -0.02)], 0.042, c, S, bevel=0.005, angle=25))
    return o

def barrels(B, P):
    """B: [(pid, nombre, pulgadas, r_recámara, r_boca, mira_delantera, rosca)]."""
    for pid, name, Lb, r0, r1, fs, thr in B:
        c = coll(pid)
        y0 = P["up_len"] + 0.012
        y1 = P["chamber"] + Lb * IN
        b = lathe("canon", [(y0, r0), (y0 + 0.06, r0), (y0 + 0.12, r0 * 0.88), (y1 - 0.004, r1), (y1, r1 * 0.85)], c, M["steel"], segs=22, angle=20)
        ob = [b]
        gy = P["fore_y1"] + 0.012
        if gy < y1 - 0.03:
            ob.append(box("bloque_gases", (0.024, 0.026, 0.024), (0, gy, -0.002), c, M["steel"], bevel=0.002))
        if thr:
            ob.append(lathe("rosca", [(y1, r1 * 0.68), (y1 + 0.014, r1 * 0.68)], c, M["steel_bright"], segs=14))
        part(pid, "barrel", name, [join(ob, pid)], length_in=Lb, muzzle=[0.0, y1 + (0.014 if thr else 0.0), 0.0])

def mags(G, P):
    """G: [(pid, nombre, tiros, alto, material)]. Cargadores con curva (P["mag_curva"]) para el 5,56."""
    for pid, name, n, h, mat in G:
        c = coll(pid)
        y, w, l, cv = P["mag_y"], P["mag_w"], P["mag_len"], P["mag_curva"]
        z0 = -0.05
        prof = [(y - l / 2, z0), (y + l / 2, z0), (y + l / 2 + cv * h, z0 - h), (y - l / 2 + cv * h, z0 - h)]
        p = [prism("cargador", prof, w, c, M[mat], bevel=0.0015)]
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
