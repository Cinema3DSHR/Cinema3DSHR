"""Miras de FÁBRICA (las que traen ciertos fusiles de serie): Kahles ZF 69, Leupold Mark 4 M3, Unertl 10×, PSO-1, ART,
APX L806, ZF Hensoldt 6×42, L1A1 (No. 32), ON-M76... Cada fusil que la trae la monta en su propio módulo llamando a
estas funciones con SU prefijo (p. ej. «ssg_scope_zf69»), y la ficha la pone de serie en el slot «optic»; las miras
comunes (acc_scope_*) quedan como mejoras. Marco «local» como las comunes: el visor se arma alrededor del eje (0, y, h)
con el riel en z = 0, y `eye` dice dónde va el ojo (lo usa BVRifleKit para el apuntado)."""
import math
import lib
import rpr
from lib import lathe, prism, box, cyl, tube, join

def _M():
    return rpr.M

def fija(pid, name, mag, tube_r, obj_r, eye_r, length, obj_len, height, torreta="bdc", montura="anillos", color=None,
         anillos_sep=0.1, extra=None):
    """Mira de aumento FIJO clásica: tubo fino, campana del objetivo, ocular sin anillo de aumentos y torretas bajas.
    torreta: «bdc» (tambor de distancias alto, ZF 69 / ART), «tactica» (Leupold M3: torretas grandes), «baja».
    montura: «anillos» (dos anillos con base), «garras» (montura de garras sobre el cajón, tipo Steyr / Hensoldt)."""
    M = _M()
    c = rpr.coll(pid)
    mat = color or M["alu"]
    L = length
    rear, front = -L * 0.42, L * 0.58
    prof = [(rear, eye_r * 0.86), (rear + 0.004, eye_r), (rear + 0.06, eye_r), (rear + 0.085, tube_r * 1.05),
            (rear + 0.095, tube_r), (front - obj_len - 0.025, tube_r), (front - obj_len, obj_r * 0.93), (front - 0.006, obj_r),
            (front, obj_r * 0.97), (front, 0.0)]
    p = [lathe("cuerpo", prof, c, mat, segs=28, loc=(0, 0, height), angle=25)]
    p.append(lathe("lente_obj", [(front + 0.0005, obj_r * 0.86), (front + 0.0006, 0.0)], c, M["glass"], segs=28, loc=(0, 0, height), cap=False))
    p.append(lathe("lente_ocu", [(rear - 0.0006, 0.0), (rear - 0.0005, eye_r * 0.8)], c, M["glass"], segs=24, loc=(0, 0, height), cap=False))
    ty = (rear + 0.095 + front - obj_len - 0.025) / 2
    p.append(lathe("silla", [(-0.018, tube_r * 1.3), (0.018, tube_r * 1.3)], c, mat, segs=16, loc=(0, ty, height)))
    if torreta == "bdc":
        p.append(lathe("tambor_distancias", [(0.0, 0.0155), (0.016, 0.0155), (0.017, 0.0165), (0.024, 0.0165), (0.025, 0.014)],
                       c, mat, segs=20, axis="Z", loc=(0, ty, height + tube_r * 1.15)))
        for k in range(8):                                    # marcas 1..8 (100–800 m) grabadas: sólo en la alta
            a = -0.9 + k * 0.26
            p.append(box("marca_blanca", (0.0015, 0.0006, 0.004), (math.sin(a) * 0.0166, ty + math.cos(a) * 0.0166, height + tube_r * 1.15 + 0.02),
                         c, M["white"], bevel=0.0))
        p.append(lathe("torreta_der", [(0.0, 0.011), (0.013, 0.011)], c, mat, segs=16, axis="X", loc=(tube_r * 1.15, ty, height)))
    elif torreta == "tactica":
        p.append(lathe("torreta_elev", [(0.0, 0.018), (0.02, 0.018), (0.021, 0.02), (0.03, 0.02), (0.032, 0.017)], c, mat, segs=20,
                       axis="Z", loc=(0, ty, height + tube_r * 1.15)))
        p.append(lathe("torreta_der", [(0.0, 0.018), (0.026, 0.019)], c, mat, segs=20, axis="X", loc=(tube_r * 1.15, ty, height)))
        p.append(box("marca_cero", (0.002, 0.004, 0.002), (0, ty - 0.02, height + tube_r * 1.15 + 0.032), c, M["white"], bevel=0.0))
    else:
        p.append(lathe("torreta_elev", [(0.0, 0.011), (0.012, 0.011)], c, mat, segs=16, axis="Z", loc=(0, ty, height + tube_r * 1.15)))
        p.append(lathe("torreta_der", [(0.0, 0.011), (0.012, 0.011)], c, mat, segs=16, axis="X", loc=(tube_r * 1.15, ty, height)))
    if montura == "anillos":
        p += rpr.rings(c, tube_r, height, spread=anillos_sep)
    else:
        # montura de garras: dos bloques bajos que muerden la cola de milano del cajón, con sus palancas
        for y in (-anillos_sep / 2, anillos_sep / 2):
            p.append(box("garra", (0.026, 0.024, height - tube_r), (0, y, (height - tube_r) / 2), c, M["steel"], bevel=0.0015))
            p.append(lathe("anillo", [(y - 0.011, tube_r + 0.0028), (y + 0.011, tube_r + 0.0028)], c, M["steel"], segs=20, loc=(0, 0, height)))
            p.append(box("palanca_garra", (0.004, 0.014, 0.006), (0.015, y, 0.006), c, M["steel"], bevel=0.0008))
    if extra:
        p += extra(c, rear, front, height)
    rpr.part(pid, "optic", name, [join(p, pid)], frame="local", magnification=mag, eye=[0.0, rear, height])

def pso1(pid, name="PSO-1 4×24", height=0.05):
    """PSO-1 soviética 4×24 (SVD, PSL, SV-98): cuerpo corto con objetivo chico, PARASOL largo, ocular con copa de goma,
    torretas de elevación (arriba) y deriva (izquierda) con tambores grandes, botón de iluminación y la MONTURA LATERAL
    (riel de cola de milano en el costado izquierdo del cajón) con su palanca de traba."""
    M = _M()
    c = rpr.coll(pid)
    mat = M["poly"]          # pintura negra semimate
    rear, front = -0.15, 0.225
    prof = [(rear + 0.02, 0.0135), (rear + 0.06, 0.0135), (rear + 0.08, 0.0125), (front - 0.075, 0.0125), (front - 0.06, 0.0165),
            (front, 0.0165), (front, 0.0)]
    p = [lathe("cuerpo", prof, c, mat, segs=24, loc=(0, 0, height), angle=25)]
    p.append(lathe("copa_ocular", [(rear - 0.035, 0.019), (rear - 0.02, 0.02), (rear + 0.005, 0.016), (rear + 0.02, 0.0145)],
                   c, M["rubber"], segs=20, loc=(0, 0, height)))
    p.append(lathe("lente_ocu", [(rear + 0.0195, 0.0), (rear + 0.0196, 0.011)], c, M["glass"], segs=18, loc=(0, 0, height), cap=False))
    p.append(lathe("lente_obj", [(front - 0.059, 0.0), (front - 0.058, 0.0115)], c, M["glass"], segs=18, loc=(0, 0, height), cap=False))
    ty = -0.01
    p.append(box("silla", (0.034, 0.05, 0.03), (0, ty, height), c, mat, bevel=0.003))
    p.append(lathe("tambor_elev", [(0.0, 0.0145), (0.017, 0.0145), (0.018, 0.012)], c, mat, segs=20, axis="Z", loc=(0, ty, height + 0.015)))
    p.append(lathe("tambor_deriva", [(0.0, 0.0145), (-0.017, 0.0145), (-0.018, 0.012)], c, mat, segs=20, axis="X", loc=(-0.017, ty, height)))
    for k in range(10):
        a = -1.2 + k * 0.27
        p.append(box("marca_blanca", (0.0012, 0.0005, 0.004), (math.sin(a) * 0.0146, ty + math.cos(a) * 0.0146, height + 0.026), c, M["white"], bevel=0.0))
    p.append(cyl("tapa_bateria", 0.007, 0.012, (0.02, ty + 0.02, height - 0.004), c, mat, axis="X", segs=12))
    # montura lateral: placa que baja por la izquierda hasta el riel del cajón, con palanca y tornillo
    p.append(prism("brazo_montura", [(-0.05, height - 0.012), (0.05, height - 0.012), (0.045, 0.0), (-0.045, 0.0)], 0.008, c, M["steel"],
                   x=-0.024, bevel=0.0015))
    p.append(box("pie_montura", (0.012, 0.09, 0.014), (-0.024, 0.0, -0.01), c, M["steel"], bevel=0.0015))
    p.append(tube("palanca_montura", [(-0.03, 0.03, -0.006), (-0.038, 0.05, -0.012), (-0.038, 0.07, -0.02)], 0.003, c, M["steel"]))
    p.append(cyl("tornillo_montura", 0.0055, 0.008, (-0.031, -0.03, -0.008), c, M["steel"], axis="X", segs=12))
    rpr.part(pid, "optic", name, [join(p, pid)], frame="local", magnification=[4.0, 4.0], eye=[0.0, rear - 0.035, height])
