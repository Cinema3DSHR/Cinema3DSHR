"""M14 EBR / Mk 14 Mod 0 (EE. UU., 2004; Crane con chasis Sage International). Referencias (ver la ficha): Wikipedia
(«Mk 14 Enhanced Battle Rifle») y American Rifleman. El M14 de siempre metido en un CHASIS de aluminio: riel continuo
arriba, guardamanos con rieles a los cuatro lados, empuñadura de pistola, culata telescópica con carrillera regulable,
cañón de 18" con apagallamas y cargador de 20. Se ve la varilla de gas con su manija a la derecha. 5,1 kg, 889 mm."""
import bpy, math
from mathutils import Vector
import lib
import rpr
import fam_chasis as FC
import fam_ar as FA
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

IN = 0.0254
ID = "m14_ebr"
NAME = "M14 EBR"
CATEGORY = 1
M = {}
coll = rpr.coll
part = rpr.part

def receiver():
    c = coll(ID + "_base")
    o = []
    St, Al = M["steel"], M["alu"]
    act = box("cajon", (0.03, 0.215, 0.03), (0, 0.108, 0.0), c, St, bevel=0.003)
    cut(act, cutters("c_ventana", c, (0.02, 0.085, 0.03), [(0, 0.12, 0.012)]))
    o.append(act)
    # chasis Sage: cuerpo de aluminio que envuelve al cajón, riel arriba de punta a punta y guardamanos de rieles
    ch = prism("chasis", [(-0.01, -0.016), (0.24, -0.016), (0.24, -0.052), (0.18, -0.058), (0.04, -0.058), (-0.01, -0.04)], 0.044, c, Al, bevel=0.003)
    cut(ch, cutters("c_aligerado", c, (0.06, 0.03, 0.012), [(0, 0.2, -0.04)]), "FAST")
    o.append(ch)
    for sx in (-1, 1):
        o.append(box("costado_chasis", (0.006, 0.2, 0.03), (sx * 0.024, 0.11, -0.006), c, Al, bevel=0.0015))
    o.append(FC._rail("riel", c, -0.01, 0.6, 0.032))
    for y in (0.02, 0.2):
        o.append(box("puente_riel", (0.044, 0.03, 0.02), (0, y, 0.02), c, Al, bevel=0.002))
    y0, y1 = 0.24, 0.6
    fo = box("guardamanos", (0.052, y1 - y0, 0.05), (0, (y0 + y1) / 2, -0.006), c, Al, bevel=0.004)
    cut(fo, cutters("c_ventanas", c, (0.06, 0.03, 0.022), [(0, y0 + 0.05 + k * 0.055, -0.006) for k in range(6)]), "FAST")
    o.append(fo)
    for sx in (-1, 1):
        o.append(FC._rail("riel_lado", c, y0 + 0.04, y1 - 0.02, 0.0282, side=sx))
    o.append(FC._rail("riel_abajo", c, y0 + 0.02, y1 - 0.02, -0.0332, side=0))
    o.append(prism("empunadura", [(0.04, -0.056), (0.016, -0.13), (0.01, -0.142), (-0.02, -0.138), (-0.014, -0.116), (0.0, -0.056)], 0.03, c, M["poly"], bevel=0.005, angle=25))
    o.append(tube("guardamonte", [(0, 0.12, -0.056), (0, 0.118, -0.072), (0, 0.1, -0.078), (0, 0.06, -0.076), (0, 0.05, -0.058)], 0.0045, c, St))
    o.append(prism("cola_disparador", [(0.088, -0.054), (0.092, -0.054), (0.0935, -0.067), (0.089, -0.077), (0.085, -0.075), (0.088, -0.065)], 0.0062, c, M["steel_bright"], bevel=0.0005))
    o.append(box("seguro", (0.006, 0.006, 0.01), (0, 0.118, -0.062), c, St, bevel=0.0008))
    P = dict(stock="prs", st_y1=-0.27, st_mat="poly")
    o += FA.stock(c, P)
    bolt = [box("cerrojo", (0.016, 0.08, 0.016), (0, 0.13, 0.008), c, M["steel_bright"], bevel=0.002)]
    bolt.append(box("varilla_gas", (0.006, 0.16, 0.008), (0.02, 0.25, -0.008), c, St, bevel=0.001))
    bolt.append(prism("manija_varilla", [(0.17, -0.004), (0.2, -0.004), (0.205, 0.006), (0.19, 0.012), (0.17, 0.006)], 0.012, c, St, x=0.028, bevel=0.0015))
    o.extend(bolt)
    base = join([x for x in o if x not in bolt], ID + "_base")
    part(ID + "_base", "base", "M14 EBR (cajón M14 en chasis Sage de aluminio)", [base, join(bolt, "Bolt")])
    MARK = rpr.MARK
    MARK["Grip"] = Vector((0, 0.005, -0.1))
    MARK["Support"] = Vector((0, 0.42, -0.032))
    MARK["Rail"] = Vector((0, 0.12, 0.0342))
    MARK["MagPos"] = Vector((0, 0.15, -0.1))
    MARK["MagWell"] = Vector((0, 0.15, -0.058))
    MARK["Ejection"] = Vector((0.015, 0.12, 0.016))
    MARK["BipodMount"] = Vector((0, 0.56, -0.04))

def barrels():
    for pid, name, L in (("m14ebr_barrel_18_308", '18" · 7,62×51 NATO', 18.0), ("m14ebr_barrel_22_308", '22" National Match · 7,62×51 NATO', 22.0)):
        c = coll(pid)
        y0, y1 = 0.215, 0.2 + L * IN
        St = M["steel"]
        ob = [lathe("canon", [(y0, 0.014), (y0 + 0.08, 0.013), (y1, 0.0105)], c, St, segs=20, angle=20)]
        ob.append(box("cilindro_gases", (0.02, 0.05, 0.03), (0, 0.5, -0.01), c, St, bevel=0.002))
        fh = lathe("apagallamas", [(y1, 0.0125), (y1 + 0.06, 0.0125), (y1 + 0.063, 0.0105), (y1 + 0.063, 0.0)], c, St, segs=16)
        cut(fh, cutters("c_ranuras", c, (0.003, 0.04, 0.03), [(math.cos(a) * 0.0125, y1 + 0.035, math.sin(a) * 0.0125) for a in (0.3, 1.55, 2.8, 4.05, 5.3)]), "FAST")
        ob.append(fh)
        part(pid, "barrel", name, [join(ob, pid)], length_in=L, muzzle=[0.0, y1 + 0.063, 0.0])

def mags():
    for pid, name, n, h in (("m14ebr_mag_20", "Cargador M14 de 20", 20, 0.1), ("m14ebr_mag_10", "Cargador M14 de 10", 10, 0.06)):
        c = coll(pid)
        p = [prism("cargador", [(0.12, -0.058), (0.18, -0.058), (0.19, -0.058 - h), (0.13, -0.062 - h)], 0.026, c, M["steel"], bevel=0.0014)]
        p.append(prism("base_cargador", [(0.128, -0.06 - h), (0.192, -0.056 - h), (0.193, -0.064 - h), (0.129, -0.068 - h)], 0.029, c, M["steel"], bevel=0.0012))
        part(pid, "mag", name, [join(p, pid)], rounds=n)

def build_all():
    M.clear()
    M.update(lib.std_mats())
    rpr.M = M
    FC.M = M
    FA.M = M
    rpr.PARTS.clear()
    rpr.MARK.clear()
    receiver()
    barrels()
    mags()
    rpr.internals()
    rpr.PARTS[ID + "_internals"] = rpr.PARTS.pop("rpr_internals")
    return rpr.PARTS, rpr.MARK
