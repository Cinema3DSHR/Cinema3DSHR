"""Familia «Dragunov / Kalashnikov de tirador» (SVD, SVCh, VSS): generador con parámetros. Cajón estampado con su tapa,
muñón, palanca selectora grande y riel lateral izquierdo (o riel de arriba, SVCh), tubo de gases sobre el cañón,
guardamanos (madera/polímero con ventilación, M-LOK octogonal o ninguno), culata (esqueleto de madera con hueco para el
pulgar, plegable de tubo con empuñadura, o telescópica moderna) y boca (apagallamas ranurado, freno o supresor
INTEGRAL del VSS). Marco igual que el RPR: eje del ánima z = 0, +Y hacia la boca, cola del cajón y = 0."""
import bpy, math
from mathutils import Vector
import lib
import rpr
import fam_chasis as FC
import fam_ar as FA
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
M = {}
coll = rpr.coll
part = rpr.part

D = dict(rc_len=0.25, rc_w=0.03, rc_h=0.042, chamber=0.2, hand="svd", hand_y1=0.5, hand_mat="wood", gas_y1=0.52,
         stock="svd", st_y1=-0.32, st_mat="wood", grip_mat="poly", rail="lado", mag_y=0.15, mag_len=0.064, mag_w=0.026,
         label="")

def receiver(ID, label, P, extra=None):
    c = coll(ID + "_base")
    o = []
    St = M["steel"]
    L, W, H = P["rc_len"], P["rc_w"], P["rc_h"]
    o.append(box("cajon", (W, L, H), (0, L / 2, -0.012), c, St, bevel=0.002))
    o.append(prism("tapa_cajon", [(0.005, 0.008), (L - 0.012, 0.008), (L - 0.012, 0.014), (0.03, 0.022), (0.005, 0.018)], W, c, St, bevel=0.0015))
    o.append(box("nervio_tapa", (0.006, L * 0.72, 0.003), (0, L * 0.45, 0.0195), c, St, bevel=0.0006))
    o.append(box("munon", (W + 0.002, 0.05, 0.036), (0, L + 0.016, -0.008), c, St, bevel=0.002))
    o.append(prism("selector", [(0.03, 0.006), (0.15, 0.002), (0.155, -0.006), (0.12, -0.01), (0.03, -0.004)], 0.003, c, St, x=W / 2 + 0.0015, bevel=0.0005))
    o.append(box("reten_cargador", (0.014, 0.01, 0.014), (0, P["mag_y"] - P["mag_len"] / 2 - 0.01, -0.036), c, St, bevel=0.0008))
    if P["rail"] == "lado":
        o.append(box("riel_lateral", (0.006, 0.14, 0.014), (-W / 2 - 0.003, L * 0.48, -0.008), c, St, bevel=0.0008))
    else:   # riel continuo arriba (tapa fija con riel que sigue sobre el guardamanos)
        o.append(FC._rail("riel", c, 0.0, P["hand_y1"] - 0.005, 0.026))
        o.append(box("base_riel", (0.02, L, 0.006), (0, L / 2, 0.02), c, St, bevel=0.001))
    bolt = [box("portacerrojo", (0.008, 0.14, 0.014), (W / 2 + 0.0015, L * 0.48, 0.0), c, M["steel_bright"], bevel=0.0012)]
    bolt.append(prism("manija_cerrojo", [(L * 0.68, -0.005), (L * 0.68 + 0.02, -0.005), (L * 0.68 + 0.022, 0.006), (L * 0.68 + 0.01, 0.01), (L * 0.68, 0.006)],
                      0.018, c, St, x=W / 2 + 0.014, bevel=0.002))
    o.extend(bolt)
    o.append(tube("guardamonte", [(0, 0.08, -0.032), (0, 0.078, -0.05), (0, 0.06, -0.058), (0, 0.02, -0.056), (0, 0.006, -0.032)], 0.004, c, St))
    o.append(prism("cola_disparador", [(0.04, -0.031), (0.044, -0.031), (0.0455, -0.044), (0.041, -0.053), (0.037, -0.051), (0.04, -0.042)], 0.0062, c, M["steel_bright"], bevel=0.0005))
    # guardamanos
    Hm, y1 = M[P["hand_mat"]], P["hand_y1"]
    y0 = L + 0.04
    if P["hand"] == "svd":
        up = lathe("guardamanos_sup", [(y0, 0.012), (y0, 0.018), (y1, 0.018), (y1, 0.012)], c, Hm, segs=16, loc=(0, 0, 0.018))
        lo = prism("guardamanos_inf", [(y0 - 0.002, -0.006), (y0 - 0.002, -0.03), (y0 + 0.01, -0.037), (y1 - 0.01, -0.033), (y1, -0.026), (y1, -0.004)], 0.044, c, Hm, bevel=0.004, angle=25)
        n = 6
        cut(lo, cutters("c_ventilacion", c, (0.06, 0.016, 0.01), [(0, y0 + 0.03 + k * (y1 - y0 - 0.06) / (n - 1), -0.016) for k in range(n)]), "FAST")
        o += [up, lo]
    elif P["hand"] == "mlok":
        gu = lathe("guardamanos", [(y0, 0.026), (y1, 0.026)], c, Hm, segs=8, loc=(0, 0, 0.0), angle=50)
        gu.rotation_euler = (0, math.pi / 8, 0)
        cut(gu, cutters("c_mlok", c, (0.012, 0.03, 0.008), [(sx * 0.026, y0 + 0.04 + k * 0.05, -0.004) for k in range(int((y1 - y0 - 0.06) / 0.05)) for sx in (-1, 1)]), "FAST")
        o.append(gu)
    o += stock(c, P)
    if extra:
        o += extra(c, M) or []
    base = join([x for x in o if x not in bolt], ID + "_base")
    part(ID + "_base", "base", label, [base, join(bolt, "Bolt")])
    MARK = rpr.MARK
    MARK["Grip"] = Vector((0, -0.025, -0.075))
    MARK["Support"] = Vector((0, (y0 + y1) / 2, -0.03))
    MARK["Rail"] = Vector((0, L * 0.45, 0.022))
    MARK["MagPos"] = Vector((0, P["mag_y"], -0.09))
    MARK["MagWell"] = Vector((0, P["mag_y"], -0.032))
    MARK["Ejection"] = Vector((W / 2, L * 0.55, 0.004))
    MARK["BipodMount"] = Vector((0, y1 - 0.04, -0.036))

def stock(c, P):
    o = []
    S, y1, k = M[P["st_mat"]], P["st_y1"], P["stock"]
    if k in ("svd", "vss"):   # esqueleto con hueco para el pulgar (se arma por partes para que el agujero sea real)
        o.append(prism("culata_lomo", [(0.0, 0.004), (-0.07, 0.004), (y1, 0.008), (y1, -0.018), (-0.08, -0.02), (0.0, -0.022)], 0.04, c, S, bevel=0.005, angle=25))
        o.append(prism("carrillera", [(-0.11, 0.006), (y1 + 0.05, 0.01), (y1 + 0.05, 0.028), (-0.13, 0.024)], 0.036, c, M["poly"] if k == "svd" else S, bevel=0.004, angle=25))
        o.append(prism("empunadura", [(0.0, -0.022), (-0.012, -0.12), (-0.05, -0.124), (-0.045, -0.08), (-0.032, -0.022)], 0.036, c, S, bevel=0.005, angle=25))
        o.append(prism("culata_base", [(-0.045, -0.1), (-0.05, -0.124), (y1, -0.135), (y1, -0.1), (-0.1, -0.098)], 0.04, c, S, bevel=0.005, angle=25))
        o.append(prism("culata_talon", [(y1 + 0.04, -0.018), (y1, -0.018), (y1, -0.1), (y1 + 0.04, -0.1)], 0.04, c, S, bevel=0.005, angle=25))
        o.append(prism("cantonera", [(y1, 0.008), (y1 - 0.01, 0.008), (y1 - 0.01, -0.135), (y1, -0.135)], 0.042, c, M["rubber"], bevel=0.002))
    else:   # «tubo»: empuñadura de pistola + culata telescópica con carrillera (SVCh)
        o.append(prism("empunadura", [(0.0, -0.022), (-0.018, -0.11), (-0.024, -0.122), (-0.052, -0.118), (-0.044, -0.096), (-0.026, -0.03)], 0.03, c, M[P["grip_mat"]], bevel=0.005, angle=25))
        o.append(box("bisagra", (0.03, 0.02, 0.03), (0, -0.01, -0.006), c, M["alu"], bevel=0.002))
        P2 = dict(P)
        P2.update(stock="prs", st_y1=y1, st_mat=P["st_mat"])
        o += FA.stock(c, P2)
    return o

def barrels(B, P):
    """B: [(pid, nombre, pulgadas, r_recámara, r_boca, boca)] — boca: «svd» (apagallamas ranurado), «freno», «rosca»,
    «integral» (supresor del VSS: el cañón corto va adentro)."""
    St = M["steel"]
    for pid, name, Lb, r0, r1, boca in B:
        c = coll(pid)
        y0 = P["rc_len"] + 0.035
        y1 = P["chamber"] + Lb * IN
        ob = []
        if boca == "integral":
            y1 = P.get("sup_y1", y1)     # el supresor integral es más largo que el cañón que lleva adentro
            ob.append(lathe("canon", [(y0, r0), (y0 + 0.02, r0)], c, St, segs=18))
            sup = lathe("supresor", [(y0 + 0.02, 0.0), (y0 + 0.02, 0.0195), (y0 + 0.03, 0.0205), (y1 - 0.012, 0.0205), (y1, 0.017), (y1, 0.006)], c, St, segs=24, angle=25)
            cut(sup, cutters("c_rebaje", c, (0.05, 0.03, 0.006), [(0, y0 + 0.08, 0.021)]), "FAST")
            ob.append(sup)
            ob.append(box("base_guion", (0.016, 0.03, 0.012), (0, y1 - 0.05, 0.024), c, St, bevel=0.0012))
            ob.append(lathe("abrazadera", [(y0 + 0.21, 0.0215), (y0 + 0.225, 0.0215)], c, St, segs=20))
            part(pid, "barrel", name, [join(ob, pid)], length_in=Lb, muzzle=[0.0, y1, 0.0])
            continue
        ob.append(lathe("canon", [(y0, r0), (y0 + 0.06, r0 * 0.92), (y0 + 0.2, r0 * 0.76), (y1, r1)], c, St, segs=20, angle=20))
        ob.append(lathe("tubo_gases", [(P["rc_len"] + 0.04, 0.0075), (P["gas_y1"], 0.0075)], c, St, segs=14, loc=(0, 0, 0.022)))
        ob.append(box("bloque_gases", (0.022, 0.03, 0.034), (0, P["gas_y1"] + 0.005, 0.008), c, St, bevel=0.0015))
        ob.append(lathe("regulador", [(P["gas_y1"] + 0.02, 0.006), (P["gas_y1"] + 0.03, 0.006)], c, St, segs=12, loc=(0, 0, 0.022)))
        mz = y1
        if boca == "svd":
            ob.append(box("base_guion", (0.016, 0.03, 0.012), (0, y1 - 0.02, 0.012), c, St, bevel=0.0012))
            ob.append(box("guion", (0.0025, 0.004, 0.012), (0, y1 - 0.02, 0.024), c, St, bevel=0.0004))
            fh = lathe("apagallamas", [(y1, 0.011), (y1 + 0.075, 0.011), (y1 + 0.078, 0.0095), (y1 + 0.078, 0.0)], c, St, segs=18)
            cut(fh, cutters("c_ranuras", c, (0.0035, 0.05, 0.03), [(math.cos(a) * 0.011, y1 + 0.045, math.sin(a) * 0.011) for a in (0.3, 1.55, 2.8, 4.05, 5.3)]), "FAST")
            ob.append(fh)
            mz = y1 + 0.078
        elif boca == "freno":
            fb = lathe("freno", [(y1, 0.0125), (y1 + 0.06, 0.0125), (y1 + 0.063, 0.011), (y1 + 0.063, 0.0)], c, St, segs=18)
            cut(fb, cutters("c_puertos", c, (0.03, 0.009, 0.012), [(0, y1 + 0.012 + k * 0.015, 0.0) for k in range(3)]), "FAST")
            ob.append(fb)
            mz = y1 + 0.063
        elif boca == "rosca":
            ob.append(lathe("rosca", [(y1, r1 * 0.68), (y1 + 0.014, r1 * 0.68)], c, M["steel_bright"], segs=14))
            mz = y1 + 0.014
        part(pid, "barrel", name, [join(ob, pid)], length_in=Lb, muzzle=[0.0, mz, 0.0])

def mags(G, P):
    """G: [(pid, nombre, tiros, alto, material, curva)]."""
    for pid, name, n, h, mat, cv in G:
        c = coll(pid)
        y, l, w = P["mag_y"], P["mag_len"], P["mag_w"]
        z0 = -0.03
        p = [prism("cargador", [(y - l / 2, z0), (y + l / 2, z0), (y + l / 2 + 0.008 + cv * h, z0 - h), (y - l / 2 + 0.01 + cv * h, z0 - h - 0.004)], w, c, M[mat], bevel=0.0014)]
        for k in range(3):
            yy = y - l * 0.3 + k * l * 0.3
            p.append(prism("refuerzo", [(yy, z0 - 0.01), (yy + 0.012, z0 - 0.01), (yy + 0.016 + cv * h * 0.8, z0 - h * 0.85), (yy + 0.004 + cv * h * 0.8, z0 - h * 0.86)], w + 0.0015, c, M[mat], bevel=0.0008))
        p.append(prism("base_cargador", [(y - l / 2 + 0.008 + cv * h, z0 - h), (y + l / 2 + 0.01 + cv * h, z0 - h + 0.003), (y + l / 2 + 0.011 + cv * h, z0 - h - 0.005), (y - l / 2 + 0.009 + cv * h, z0 - h - 0.008)], w + 0.003, c, M[mat], bevel=0.0012))
        part(pid, "mag", name, [join(p, pid)], rounds=n)

def build_all(ID, label, P0, B, MZ, G, extra=None, optics=None):
    P = dict(D)
    P.update(P0)
    M.clear()
    M.update(lib.std_mats())
    rpr.M = M
    FC.M = M
    FA.M = M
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
