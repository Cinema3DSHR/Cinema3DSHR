"""Familia «G3 de tirador» (HK PSG-1, HK MSG90): cajón de chapa estampada del G3 con cierre de rodillos, TUBO DE
MONTAR sobre el cañón con la manija a la izquierda, bases de montura de garras arriba, armazón del disparador de
polímero con empuñadura (la del PSG-1 con apoyo para la palma), guardamanos (ancho del PSG-1 o fino del MSG90), culata
de tirador regulable y cargador recto. Marco igual que el RPR: eje del ánima z = 0, +Y hacia la boca, cola del cajón
y = 0."""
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

D = dict(rc_len=0.3, chamber=0.24, hand="ancho", hand_y1=0.62, hand_mat="poly", tube_y1=0.56, st_y1=-0.33, st_mat="poly",
         palma=True, mag_y=0.17, mag_len=0.075, mag_w=0.026, label="")

def receiver(ID, label, P, extra=None):
    c = coll(ID + "_base")
    o = []
    St = M["steel"]
    L = P["rc_len"]
    # cajón estampado: cuerpo con lomo redondeado, nervios laterales, ventana de expulsión y pozo del cargador
    o.append(prism("cajon", [(0.0, -0.03), (L, -0.03), (L, 0.014), (L - 0.01, 0.022), (0.01, 0.022), (0.0, 0.016)], 0.032, c, St, bevel=0.003))
    for sx in (-1, 1):
        o.append(box("nervio_lateral", (0.0016, L * 0.8, 0.004), (sx * 0.0165, L * 0.5, -0.004), c, St, bevel=0.0005))
    o.append(box("ventana", (0.0012, 0.06, 0.014), (0.0166, 0.18, 0.004), c, M["steel_bright"], bevel=0.0))
    o.append(box("pozo_cargador", (0.034, P["mag_len"] + 0.012, 0.016), (0, P["mag_y"], -0.036), c, St, bevel=0.002))
    o.append(box("reten_paleta", (0.016, 0.012, 0.004), (0, P["mag_y"] - P["mag_len"] / 2 - 0.012, -0.044), c, St, bevel=0.0008))
    # tubo de montar sobre el cañón con la manija plegable a la izquierda y la base de garras arriba
    ty1 = P["tube_y1"]
    o.append(lathe("tubo_montar", [(L - 0.01, 0.0115), (ty1, 0.0115), (ty1 + 0.008, 0.009)], c, St, segs=16, loc=(0, 0, 0.026)))
    o.append(box("muñon_tubo", (0.03, 0.03, 0.03), (0, L + 0.005, 0.012), c, St, bevel=0.002))
    o.append(box("manija_montar", (0.024, 0.008, 0.006), (-0.022, ty1 - 0.06, 0.026), c, St, bevel=0.001))
    for y in (0.07, 0.2):
        o.append(box("base_garra", (0.024, 0.03, 0.006), (0, y, 0.025), c, St, bevel=0.001))
    # armazón del disparador, empuñadura y culata
    o.append(prism("armazon", [(0.02, -0.03), (0.14, -0.03), (0.14, -0.042), (0.09, -0.06), (0.04, -0.06), (0.02, -0.044)], 0.03, c, M["poly"], bevel=0.003))
    o.append(tube("guardamonte", [(0, 0.12, -0.044), (0, 0.118, -0.058), (0, 0.1, -0.066), (0, 0.06, -0.064), (0, 0.05, -0.05)], 0.0045, c, M["poly"]))
    o.append(prism("cola_disparador", [(0.084, -0.042), (0.09, -0.042), (0.092, -0.056), (0.086, -0.064), (0.08, -0.062), (0.084, -0.052)], 0.012 if P["palma"] else 0.0062, c, M["steel_bright"], bevel=0.0006))
    gp = [(0.045, -0.06), (0.02, -0.13), (0.012, -0.142), (-0.022, -0.14), (-0.016, -0.116), (0.0, -0.06)]
    o.append(prism("empunadura", gp, 0.032, c, M["poly"], bevel=0.005, angle=25))
    if P["palma"]:   # apoyo para la palma del PSG-1
        o.append(prism("apoyo_palma", [(0.03, -0.128), (-0.028, -0.132), (-0.03, -0.144), (0.034, -0.142)], 0.05, c, M["poly"], bevel=0.003))
    o.append(box("palanca_seguro", (0.004, 0.016, 0.006), (-0.017, 0.04, -0.04), c, St, bevel=0.0008))
    P2 = dict(P)
    P2.update(stock="hk", st_y1=P["st_y1"])
    o += FA.stock(c, P2)
    # guardamanos
    Hm, y0, y1 = M[P["hand_mat"]], L + 0.02, P["hand_y1"]
    if P["hand"] == "ancho":
        h = prism("guardamanos", [(y0, 0.034), (y1, 0.034), (y1, -0.03), (y1 - 0.02, -0.04), (y0 + 0.02, -0.042), (y0, -0.034)], 0.05, c, Hm, bevel=0.006, angle=25)
        cut(h, cutters("c_nervios", c, (0.06, 0.012, 0.012), [(0, y0 + 0.04 + k * 0.035, 0.02) for k in range(int((y1 - y0 - 0.06) / 0.035))]), "FAST")
        o.append(h)
        o.append(box("riel_T", (0.012, y1 - y0 - 0.06, 0.006), (0, (y0 + y1) / 2, -0.044), c, M["alu"], bevel=0.001))
    else:
        h = prism("guardamanos", [(y0, 0.03), (y1, 0.028), (y1, -0.018), (y1 - 0.01, -0.026), (y0 + 0.01, -0.028), (y0, -0.022)], 0.04, c, Hm, bevel=0.006, angle=25)
        cut(h, cutters("c_ranuras", c, (0.06, 0.02, 0.008), [(0, y0 + 0.04 + k * 0.045, -0.004) for k in range(int((y1 - y0 - 0.06) / 0.045))]), "FAST")
        o.append(h)
    if extra:
        o += extra(c, M) or []
    base = join(o, ID + "_base")
    bolt = [box("cerrojo_vista", (0.0012, 0.05, 0.01), (0.0168, 0.18, 0.004), c, M["steel"], bevel=0.0)]
    part(ID + "_base", "base", label, [base, join(bolt, "Bolt")])
    MARK = rpr.MARK
    MARK["Grip"] = Vector((0, 0.015, -0.1))
    MARK["Support"] = Vector((0, (y0 + y1) / 2, -0.04))
    MARK["Rail"] = Vector((0, 0.135, 0.028))
    MARK["MagPos"] = Vector((0, P["mag_y"], -0.09))
    MARK["MagWell"] = Vector((0, P["mag_y"], -0.044))
    MARK["Ejection"] = Vector((0.016, 0.18, 0.004))
    MARK["BipodMount"] = Vector((0, y1 - 0.06, -0.046))

def barrels(B, P):
    """B: [(pid, nombre, pulgadas, r_recámara, r_boca, boca)] — boca: «lisa», «fh» (apagallamas HK), «rosca»."""
    St = M["steel"]
    for pid, name, Lb, r0, r1, boca in B:
        c = coll(pid)
        y0 = P["rc_len"] + 0.01
        y1 = P["chamber"] + Lb * IN
        ob = [lathe("canon", [(y0, r0), (y0 + 0.1, r0), (y1 - 0.004, r1), (y1, r1 * 0.85)], c, St, segs=22, angle=20)]
        mz = y1
        if boca == "fh":
            fh = lathe("apagallamas", [(y1, r1 * 1.15), (y1 + 0.06, r1 * 1.15), (y1 + 0.062, r1 * 0.95), (y1 + 0.062, 0.0)], c, St, segs=16)
            cut(fh, cutters("c_ranuras", c, (0.003, 0.04, 0.03), [(math.cos(a) * r1 * 1.15, y1 + 0.035, math.sin(a) * r1 * 1.15) for a in (0.0, 1.57, 3.14, 4.71)]), "FAST")
            ob.append(fh)
            mz = y1 + 0.062
        elif boca == "rosca":
            ob.append(lathe("rosca", [(y1, r1 * 0.68), (y1 + 0.014, r1 * 0.68)], c, M["steel_bright"], segs=14))
            mz = y1 + 0.014
        part(pid, "barrel", name, [join(ob, pid)], length_in=Lb, muzzle=[0.0, mz, 0.0])

def mags(G, P):
    for pid, name, n, h, mat in G:
        c = coll(pid)
        y, l, w = P["mag_y"], P["mag_len"], P["mag_w"]
        z0 = -0.044
        p = [prism("cargador", [(y - l / 2, z0), (y + l / 2, z0), (y + l / 2 + 0.006, z0 - h), (y - l / 2 + 0.006, z0 - h)], w, c, M[mat], bevel=0.0014)]
        for sx in (-1, 1):
            p.append(prism("nervio", [(y - l * 0.3, z0 - 0.008), (y + l * 0.3, z0 - 0.008), (y + l * 0.3 + 0.005, z0 - h * 0.85), (y - l * 0.3 + 0.005, z0 - h * 0.85)],
                           0.0015, c, M[mat], x=sx * (w / 2 + 0.0006), bevel=0.0004))
        p.append(box("base_cargador", (w + 0.004, l + 0.006, 0.006), (0, y + 0.006, z0 - h - 0.003), c, M[mat], bevel=0.0015))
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
