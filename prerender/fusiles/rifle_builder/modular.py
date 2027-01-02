"""ACCESORIOS MODULARES («mod_…», assets/rifles/modular/, atlas propio): sirven para TODOS los fusiles (orden del dueño, 1/1/2027: «que sean modulares, que se le puedan
reutilizar a todas… no es sólo tirar, es mejorar el rifle también»). Las miras, bocas y bípodes van igual que los comunes (comun.py). Las otras tres familias se ADAPTAN a cada
fusil: se modelan en una medida patrón y BVRifleKit.build las estira con lo que midió encaje.py en ese fusil (manifest.json → «medidas»):
  camisa (sobre el cañón):   patrón de 0,30 m de largo para un cañón de 11 mm de radio; origen en el centro, +Y hacia la boca.
  kit de cargador:           patrón para una base de 26 × 80 mm; origen en el centro de la cara de abajo del cargador.
  kit de culata:             patrón para una culata de 44 mm de ancho × 125 mm de alto; origen en el centro de la cara de atrás (cantonera) o de la sección (cartuchera, bolsa)."""
import math
import bpy
from mathutils import Vector
import lib
import rpr
import fam_chasis as FC
from lib import lathe, prism, box, cyl, tube, cut, cutters, join

ID = "modular"
NAME = "Accesorios modulares"
CATEGORY = 0
coll, part = rpr.coll, rpr.part
M = None

# ------------------------------------------------------------------------------------------------ miras
def miras():
    rpr.scope("mod_scope_39", "Mira clásica 3-9×40", 0.0128, 0.0232, 0.0185, 0.285, 0.05, 0.035, [3, 9], 0.0085)
    rpr.scope("mod_scope_412", "Mira 4-12×44", 0.0128, 0.0252, 0.0195, 0.31, 0.06, 0.037, [4, 12], 0.013)
    rpr.scope("mod_scope_210", "Mira compacta 2-10×42", 0.015, 0.024, 0.0208, 0.245, 0.045, 0.035, [2, 10], 0.013)
    rpr.scope("mod_scope_735", "Mira 7-35×56", 0.018, 0.0315, 0.0225, 0.395, 0.085, 0.045, [7, 35], 0.03)

# ------------------------------------------------------------------------------------------------ bocas
def bocas():
    # supresor de titanio: cuerpo hexagonal con canales y tapa con llave
    c = coll("mod_supp_ti"); L, R = 0.165, 0.0215
    s = lathe("supresor", [(0.0, 0.0125), (0.012, 0.0145), (0.02, R), (L - 0.014, R), (L - 0.006, R * 0.9), (L, R * 0.52), (L, 0.0)], c, M["steel"], segs=12, angle=20)
    o = [s, lathe("tuerca", [(0.0, 0.015), (0.014, 0.015)], c, M["steel_bright"], segs=12)]
    for y in (0.045, 0.082, 0.119):
        o.append(lathe("anillo", [(y - 0.0045, R + 0.0009), (y + 0.0045, R + 0.0009)], c, M["alu"], segs=24, angle=40))
    part("mod_supp_ti", "muzzle", "Supresor de titanio", [join(o, "mod_supp_ti")], frame="local", length=L, suppressed=True)
    # freno de tres cámaras
    c = coll("mod_freno_3"); L, R = 0.088, 0.0185
    b = prism("freno", [(-0.0165, 0.0), (-0.0165, 0.01), (-0.009, 0.0165), (0.009, 0.0165), (0.0165, 0.01), (0.0165, -0.01), (0.009, -0.0165), (-0.009, -0.0165), (-0.0165, -0.01)], L, c, M["steel"], x=L / 2, bevel=0.0014, plane="XZ")
    cut(b, cutters("c_puertos", c, (0.06, 0.0165, 0.019), [(0, 0.024 + k * 0.0235, 0) for k in range(3)]))
    cut(b, cutters("c_anima", c, (0.009, 0.3, 0.009), [(0, L / 2, 0)]), "FAST")
    o = [b, lathe("tuerca", [(-0.004, 0.0148), (0.008, 0.0148)], c, M["steel_bright"], segs=12)]
    for k in range(4):
        o.append(cyl("tornillo_%d" % k, 0.0022, 0.0015, (0.006 if k % 2 else -0.006, 0.0115 + (k // 2) * 0.0705, 0.0166), c, M["screw"], axis="Z", segs=10))
    part("mod_freno_3", "muzzle", "Freno de tres cámaras", [join(o, "mod_freno_3")], frame="local", length=L, suppressed=False)
    # apagallamas de púas
    c = coll("mod_apagallamas"); L, R = 0.062, 0.0128
    b = lathe("apagallamas", [(0.0, R * 0.95), (0.004, R), (0.018, R), (0.021, R * 0.9), (0.03, R * 0.92), (L, R * 1.06), (L, 0.0)], c, M["steel"], segs=16, angle=30)
    cut(b, cutters("c_puas", c, (0.06, 0.05, 0.0046), [(0, 0.053, 0)])); cut(b, cutters("c_puas", c, (0.0046, 0.05, 0.06), [(0, 0.053, 0)]))
    cut(b, cutters("c_anima", c, (0.0095, 0.2, 0.0095), [(0, 0.08, 0)]), "FAST")
    part("mod_apagallamas", "muzzle", "Apagallamas de púas", [join([b, lathe("tuerca", [(0.004, R * 1.08), (0.014, R * 1.08)], c, M["steel_bright"], segs=6)], "mod_apagallamas")], frame="local", length=L, suppressed=False)

# ------------------------------------------------------------------------------------------------ camisas del cañón (patrón 0,30 m, cañón de radio 11 mm)
LC, RC = 0.30, 0.0112
def camisas():
    h = LC / 2
    c = coll("mod_camisa_carbono"); R = RC + 0.0052
    o = [lathe("camisa", [(-h + 0.014, R), (h - 0.014, R)], c, M["poly"], segs=20, angle=40)]
    if lib.alta():          # el tejido de la fibra: dos familias de hilos en diagonal (sólo en la textura)
        for sg in (-1, 1):
            for k in range(14):
                a0 = 2 * math.pi * k / 14
                o.append(tube("hilo", [((R - 0.0002) * math.cos(a0 + sg * t * 0.34), -h + 0.014 + t * (LC - 0.028) / 40, (R - 0.0002) * math.sin(a0 + sg * t * 0.34)) for t in range(41)], 0.0009, c, M["poly"], segs=6))
    for s in (-1, 1):
        o.append(lathe("virola", [(s * (h - 0.016), R + 0.0016), (s * (h - 0.003), R + 0.0016), (s * h, R - 0.001)], c, M["steel_bright"], segs=20, angle=40))
    part("mod_camisa_carbono", "camisa", "Camisa de fibra de carbono", [join(o, "mod_camisa_carbono")], frame="local", patron=[LC, RC])
    c = coll("mod_camisa_acanalada"); R = RC + 0.0062
    b = lathe("camisa", [(-h, RC + 0.001), (-h + 0.012, R), (h - 0.012, R), (h, RC + 0.001)], c, M["steel"], segs=24, angle=35)
    for k in range(8):
        a = 2 * math.pi * k / 8
        f = cutters("c_estria", c, (0.0062, LC - 0.05, 0.0062), [(0, 0, 0)], rot=("Y", math.pi / 4))
        f.location = ((R + 0.0006) * math.cos(a), 0, (R + 0.0006) * math.sin(a)); f.rotation_euler = (0, -a, 0)
        cut(b, f, "FAST")
    part("mod_camisa_acanalada", "camisa", "Cañón pesado acanalado", [join([b], "mod_camisa_acanalada")], frame="local", patron=[LC, RC])
    c = coll("mod_camisa_perforada"); R = RC + 0.0078
    b = lathe("camisa", [(-h, R), (h, R)], c, M["alu"], segs=16, angle=40)
    n = 11
    for s, eje in ((0, (0.06, 0.013, 0.0085)), (1, (0.0085, 0.013, 0.06))):
        cut(b, cutters("c_ventilacion", c, eje, [(0, -h + 0.026 + (k + 0.5 * s) * (LC - 0.052) / n, 0) for k in range(n)]))
    o = [b, lathe("fondo", [(-h + 0.002, RC + 0.0012), (h - 0.002, RC + 0.0012)], c, M["steel"], segs=16)]
    for s in (-1, 1):
        o.append(lathe("virola", [(s * (h - 0.01), R + 0.0013), (s * h, R + 0.0013)], c, M["alu"], segs=16, angle=40))
    part("mod_camisa_perforada", "camisa", "Camisa ventilada", [join(o, "mod_camisa_perforada")], frame="local", patron=[LC, RC])

# ------------------------------------------------------------------------------------------------ kits de cargador (patrón: base de 26 × 80 mm)
def cargadores():
    c = coll("mod_carg_tirador")
    o = [box("zapata", (0.031, 0.086, 0.01), (0, 0, -0.003), c, M["rubber"], bevel=0.003)]
    o.append(tube("argolla", [(0, 0.03, -0.006), (0, 0.027, -0.024), (0, 0.014, -0.034), (0, -0.014, -0.034), (0, -0.027, -0.024), (0, -0.03, -0.006)], 0.0048, c, M["rubber"], segs=10))
    part("mod_carg_tirador", "kitcarg", "Tirador de cargador", [join(o, "mod_carg_tirador")], frame="local", patron=[0.026, 0.08])
    c = coll("mod_carg_base")
    b = prism("extension", [(-0.044, 0.006), (0.044, 0.006), (0.045, -0.02), (0.041, -0.026), (-0.041, -0.026), (-0.045, -0.02)], 0.0325, c, M["alu"], bevel=0.0022)
    cut(b, cutters("c_nervio", c, (0.05, 0.066, 0.0026), [(0, 0, -0.0085), (0, 0, -0.0155)]))
    o = [b, box("testigo", (0.0335, 0.012, 0.0036), (0, 0.022, -0.0225), c, M["accent"], bevel=0.0006)]
    part("mod_carg_base", "kitcarg", "Base extendida (+2 tiros)", [join(o, "mod_carg_base")], frame="local", patron=[0.026, 0.08])

# ------------------------------------------------------------------------------------------------ kits de culata (patrón: 44 × 125 mm)
def ochavo(nombre, hw, hh, ch, largo, y, c, mat, bevel):
    """Caja con los cuatro cantos chaflanados (a lo largo del fusil)."""
    return prism(nombre, [(-hw, -hh + ch), (-hw, hh - ch), (-hw + ch, hh), (hw - ch, hh), (hw, hh - ch), (hw, -hh + ch), (hw - ch, -hh), (-hw + ch, -hh)], largo, c, mat, x=y, bevel=bevel, plane="XZ")

def culatas():
    # cantonera de gel: una funda que se calza sobre la que trae (abraza 26 mm y sobresale 5 por atrás)
    c = coll("mod_cul_gel"); hw, hh = 0.0255, 0.0665
    b = ochavo("gel", hw, hh, 0.008, 0.031, 0.0105, c, M["rubber"], 0.003)
    cut(b, cutters("c_nervio", c, (0.034, 0.006, 0.0042), [(0, -0.006, -0.046 + k * 0.0115) for k in range(9)]), "FAST")
    cut(b, cutters("c_nervio", c, (0.1, 0.0022, 0.2), [(0, 0.018, 0)]), "FAST")
    part("mod_cul_gel", "kitcul", "Cantonera de gel", [join([b], "mod_cul_gel")], frame="local", patron=[0.044, 0.125], donde="atras")
    # cartuchera: funda de tela que abraza la culata con cinco cartuchos del lado derecho
    c = coll("mod_cul_cartuchera"); hw, hh, L = 0.0245, 0.0655, 0.084
    o = [ochavo("funda", hw, hh, 0.007, L, 0.0, c, M["stock"], 0.0016)]
    o.append(box("solapa", (0.004, L - 0.008, 0.03), (hw + 0.0012, 0, 0.002), c, M["stock"], bevel=0.0016))
    for k in range(5):
        y = -0.029 + k * 0.0145
        o.append(lathe("vaina", [(-0.03, 0.0062), (0.012, 0.0062), (0.0165, 0.0046), (0.022, 0.0046)], c, M["brass"], segs=10, axis="Z", loc=(hw + 0.0065, y, 0.0)))
        o.append(lathe("punta", [(0.022, 0.004), (0.032, 0.003), (0.041, 0.0005)], c, M["copper"], segs=10, axis="Z", loc=(hw + 0.0065, y, 0.0)))
        o.append(box("presilla", (0.0135, 0.0125, 0.017), (hw + 0.0062, y, -0.004), c, M["stock"], bevel=0.003))
    for z in (-0.042, 0.042):
        o.append(box("cinta", (2 * hw + 0.0022, 0.016, 0.004), (0, -0.018, z), c, M["rubber"], bevel=0.0008)); o.append(box("hebilla", (0.003, 0.02, 0.011), (-hw - 0.001, -0.018, z), c, M["poly"], bevel=0.0008))
    part("mod_cul_cartuchera", "kitcul", "Cartuchera de culata", [join(o, "mod_cul_cartuchera")], frame="local", patron=[0.044, 0.125], donde="seccion")
    # bolsa de apoyo trasera: saquito de arena colgado de la panza de la culata con dos cintas (el origen está en la cara de abajo)
    c = coll("mod_cul_bolsa")
    b = prism("bolsa", [(-0.046, 0.006), (0.046, 0.006), (0.052, -0.012), (0.046, -0.034), (0.024, -0.043), (-0.024, -0.043), (-0.046, -0.034), (-0.052, -0.012)], 0.056, c, M["stock"], bevel=0.011, angle=25)
    o = [b, box("costura", (0.0575, 0.09, 0.0022), (0, 0, -0.016), c, M["rubber"], bevel=0.0006)]
    for y in (-0.026, 0.026):
        o.append(box("cinta", (0.0585, 0.014, 0.03), (0, y, -0.004), c, M["rubber"], bevel=0.0012)); o.append(box("hebilla", (0.0035, 0.018, 0.012), (0.0298, y, 0.002), c, M["poly"], bevel=0.0008))
    part("mod_cul_bolsa", "kitcul", "Bolsa de apoyo trasera", [join(o, "mod_cul_bolsa")], frame="local", patron=[0.044, 0.125], donde="abajo")

# ------------------------------------------------------------------------------------------------ bípodes (origen: el anclaje)
def bipodes():
    for pid, name, mt, r, abre, largo in (("mod_bipode_carbono", "Bípode de carbono", "poly", 0.0062, 0.078, 0.215), ("mod_bipode_pesado", "Bípode pesado de patas anchas", "alu", 0.0085, 0.118, 0.205)):
        c = coll(pid); pes = mt == "alu"; o = []
        o.append(box("bipode_base", (0.032, 0.05 if not pes else 0.062, 0.013), (0, 0, -0.0065), c, M["alu"], bevel=0.0018))
        o.append(cyl("perno_base", 0.0075, 0.036 if not pes else 0.046, (0, 0.006, -0.018), c, M["steel"], axis="X", segs=14))
        o.append(cyl("perilla", 0.0085, 0.007, (-0.022 if not pes else -0.027, -0.014, -0.0065), c, M["rubber"], axis="X", segs=14))
        for s in (-1, 1):
            p0 = Vector((s * (0.013 if not pes else 0.018), 0.008, -0.018)); p1 = Vector((s * abre, 0.034, -largo)); d = p1 - p0
            a, b = p0 + d * 0.60, p0 + d * 0.93
            o.append(tube("pata_%d" % s, [p0, a], r, c, M[mt], segs=10)); o.append(tube("pata_int_%d" % s, [a - d * 0.02, b], r * 0.66, c, M["steel_bright"], segs=8))
            for q in (0.03, 0.58):
                o.append(tube("anillo_%d" % s, [p0 + d * q, p0 + d * (q + 0.05)], r * 1.28, c, M["alu"], segs=10))
            if pes:
                o.append(box("pie", (0.03, 0.02, 0.009), p1 + Vector((0, 0, 0.004)), c, M["rubber"], bevel=0.003)); o.append(tube("tensor_%d" % s, [p0 + d * 0.28, Vector((0, 0.012, -0.03))], 0.0028, c, M["steel"], segs=6))
            else:
                o.append(lathe("pie", [(0.0, 0.0085), (0.012, 0.0085), (0.017, 0.004)], c, M["rubber"], segs=12, axis="Z", loc=(p1.x, p1.y, p1.z - 0.002)))
        part(pid, "bipod", name, [join(o, pid)], frame="local")

def build_all():
    global M
    M = rpr.M = FC.M = lib.std_mats()
    rpr.PARTS.clear()
    rpr.MARK.clear()
    miras(); bocas(); camisas(); cargadores(); culatas(); bipodes()
    return dict(rpr.PARTS), {}
