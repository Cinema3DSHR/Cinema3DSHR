"""Piezas compartidas de las ARMAS DE EVENTO (dueño, 29/12/2026: automático, doble caño y arma química; «ocupá el modelo de
uno que ya tenemos y mejoralo», «robusto, imponente, no se puede modificar, ya trae sus accesorios»). No son fusiles nuevos
desde cero: toman el cajón, el gatillo, el pozo y el cargador del generador de un fusil que ya existe (fam_ar / fam_bullpup)
y le cambian guardamanos, culata, cañones y agregados. Mismo marco que el resto: ánima z = 0, +Y hacia la boca."""
import math
import lib
import fam_chasis as FC
from lib import lathe, prism, box, cyl, tube, cut, cutters, mat

# luces: material propio que NO está en las zonas del acabado (acabados.json lo deja con su brillo)
def luz(color):
    return {"azul": mat("luz_azul", (0.02, 0.10, 0.16), rough=0.3, emit=(0.10, 0.62, 1.0)),
            "roja": mat("luz_roja", (0.16, 0.02, 0.02), rough=0.3, emit=(1.0, 0.10, 0.06)),
            "quimica": mat("liquido_quimico", (0.10, 0.02, 0.16), rough=0.12, emit=(0.55, 0.14, 1.0))}[color]

def ranuras(o, c, w, filas, hondo=0.007):
    """Ventanas alargadas a los dos lados del guardamanos: filas = [(y0, y1, z, cuántas, alto)]."""
    lo = []
    for y0, y1, z, n, alto in filas:
        paso = (y1 - y0) / n
        cut(o, cutters("c_ventanas", c, (hondo * 2, paso * 0.74, alto), [(sx * w / 2, y0 + paso * (k + 0.5), z) for k in range(n) for sx in (-1, 1)]), "FAST")
    return o

def guardamanos(c, M, y0, y1, zt, zb, w, m="cerakote", bocel=0.013):
    """Cuerpo de seis caras con chanfles arriba y abajo y la nariz en diagonal."""
    prof = [(-w / 2 + bocel, zt), (w / 2 - bocel, zt), (w / 2, zt - bocel), (w / 2, zb + bocel), (w / 2 - bocel, zb), (-w / 2 + bocel, zb), (-w / 2, zb + bocel), (-w / 2, zt - bocel)]
    o = prism("guardamanos", prof, y1 - y0, c, M[m], x=(y0 + y1) / 2, bevel=0.0022, plane="XZ")
    return o

def nariz(c, M, y1, zt, zb, w, m="alu"):
    """Remate delantero: marco en cuña con dos tornillos."""
    q = [prism("nariz", [(y1 - 0.004, zt + 0.002), (y1 + 0.004, zt + 0.002), (y1 + 0.022, zt - 0.02), (y1 + 0.022, zb + 0.014), (y1 + 0.006, zb - 0.002), (y1 - 0.004, zb - 0.002)], w * 0.82, c, M[m], bevel=0.002)]
    for sx in (-1, 1):
        q.append(cyl("perno_nariz", 0.0035, 0.002, (sx * w * 0.41, y1 + 0.006, zt - 0.02), c, M["screw"], axis="X", segs=10))
    return q

def quilla(c, M, y0, y1, z, w, m="stock"):
    """Apoyo de la mano: panel con gancho adelante y grip de goma."""
    L = y1 - y0
    q = [prism("quilla", [(y0, z + 0.012), (y0 + L * 0.55, z + 0.012), (y1, z), (y1 + 0.006, z - 0.022), (y1 - 0.006, z - 0.022), (y1 - 0.018, z - 0.012), (y0 + L * 0.3, z - 0.022), (y0, z - 0.024)], w, c, M[m], bevel=0.003, angle=25)]
    for sx in (-1, 1):
        q.append(prism("goma_quilla", [(y0 + 0.015, z - 0.004), (y0 + L * 0.72, z - 0.002), (y0 + L * 0.6, z - 0.009), (y0 + L * 0.3, z - 0.017), (y0 + 0.015, z - 0.018)], 0.002, c, M["rubber"], x=sx * (w / 2 + 0.0006), bevel=0.0006))
        q.append(cyl("perno_quilla", 0.0042, 0.002, (sx * w / 2, y0 + 0.009, z + 0.002), c, M["screw"], axis="X", segs=10))
    return q

def corredera(c, M, W, L, T, m="alu"):
    """Refuerzos del cajón superior: placa en diagonal, aletas y tapa trasera."""
    q = []
    for sx in (-1, 1):
        q.append(prism("placa_cajon", [(0.004, -0.006), (0.075, -0.006), (0.088, 0.006), (0.075, T - 0.003), (0.012, T - 0.003), (0.004, T - 0.01)], 0.0036, c, M[m], x=sx * (W / 2 + 0.0014), bevel=0.0012))
        for k in range(5):
            y = 0.028 + k * 0.009
            q.append(prism("aleta", [(y, 0.001), (y + 0.0042, 0.001), (y + 0.0092, 0.013), (y + 0.005, 0.013)], 0.0018, c, M["poly"], x=sx * (W / 2 + 0.0038), bevel=0.0005))
        q.append(prism("placa_frente", [(L - 0.062, -0.01), (L + 0.004, -0.01), (L + 0.004, T - 0.002), (L - 0.03, T - 0.002)], 0.003, c, M["stock"], x=sx * (W / 2 + 0.0012), bevel=0.001))
    return q

def culata(goma_z=0.0):
    """Culata de esqueleto con agujero para el pulgar, carrillera sobre dos postes y cantonera gruesa."""
    def f(c, P, M):
        S, A = M["stock"], M["alu"]
        w = 0.034
        q = [lathe("tubo_culata", [(0.004, 0.016), (-0.026, 0.016), (-0.028, 0.0125), (-0.24, 0.0125)], c, A, segs=16, loc=(0, 0, 0.0)),
             lathe("anillo_tubo", [(-0.034, 0.018), (-0.024, 0.018)], c, M["steel"], segs=16, loc=(0, 0, 0.0))]
        q.append(prism("marco", [(-0.03, -0.012), (-0.088, -0.012), (-0.104, -0.056), (-0.226, -0.056), (-0.226, 0.014), (-0.258, 0.014), (-0.258, -0.104), (-0.222, -0.106),
                                 (-0.2, -0.084), (-0.104, -0.084), (-0.05, -0.128), (-0.02, -0.136), (-0.012, -0.12), (-0.07, -0.078), (-0.079, -0.058), (-0.07, -0.029), (-0.03, -0.028)],
                       w, c, S, bevel=0.004, angle=25))
        # nervios de aluminio a los dos lados y ventana de la cantonera
        for sx in (-1, 1):
            q.append(prism("nervio_marco", [(-0.092, -0.063), (-0.215, -0.063), (-0.215, -0.077), (-0.104, -0.077)], 0.003, c, A, x=sx * (w / 2 + 0.0008), bevel=0.0008))
            q.append(cyl("perno_culata", 0.0045, 0.002, (sx * w / 2, -0.24, -0.02), c, M["screw"], axis="X", segs=10))
            q.append(cyl("perno_culata", 0.0045, 0.002, (sx * w / 2, -0.24, -0.085), c, M["screw"], axis="X", segs=10))
            for y in (-0.12, -0.19):
                q.append(box("poste", (0.004, 0.012, 0.036), (sx * 0.0145, y, 0.012), c, M["steel"], bevel=0.001))
        q.append(prism("carrillera", [(-0.086, 0.016), (-0.1, 0.034), (-0.215, 0.036), (-0.222, 0.018), (-0.205, 0.006), (-0.1, 0.006)], 0.038, c, M["poly"], bevel=0.006, angle=25))
        q.append(cyl("varilla", 0.004, 0.13, (0, -0.16, -0.022), c, M["steel"], segs=10))
        q.append(prism("cantonera", [(-0.258, 0.018), (-0.276, 0.016), (-0.284, -0.05), (-0.278, -0.108), (-0.258, -0.11)], 0.042, c, M["rubber"], bevel=0.005))
        q.append(prism("franja_cantonera", [(-0.2585, 0.015), (-0.2525, 0.015), (-0.2525, -0.105), (-0.2585, -0.105)], w + 0.003, c, M["accent"], bevel=0.0006))
        q.append(prism("base_empunadura", [(-0.002, -0.118), (-0.045, -0.116), (-0.05, -0.13), (-0.006, -0.138)], 0.034, c, A, bevel=0.002))
        return q
    return f

def freno(c, M, y, r, L=0.075, z=0.0):
    """Freno de boca de dos cámaras grandes, chanfleado."""
    b = prism("freno", [(-r, r * 0.55), (-r * 0.55, r), (r * 0.55, r), (r, r * 0.55), (r, -r * 0.55), (r * 0.55, -r), (-r * 0.55, -r), (-r, -r * 0.55)], L, c, M["steel"], x=y + L / 2, bevel=0.0014, plane="XZ")
    b.location = (0, 0, z)
    def corte(n, t, l):           # el cortador va a la misma altura que el caño (doble caño: el de abajo)
        k = cutters(n, c, t, l)
        k.location = (0, 0, z)
        cut(b, k)
    corte("c_camaras", (r * 4, L * 0.27, r * 1.15), [(0, y + L * 0.36, 0), (0, y + L * 0.74, 0)])
    corte("c_techo", (r * 0.5, L * 0.16, r * 1.4), [(0, y + L * 0.36, r), (0, y + L * 0.74, r)])
    corte("c_boca", (0.0085, 0.03, 0.0085), [(0, y + L, 0)])
    return [b, lathe("tuerca_freno", [(y - 0.014, r * 0.92), (y + 0.001, r * 0.92)], c, M["steel"], segs=12, loc=(0, 0, z))]

def alza_plegada(c, M, y, z):
    return [prism("alza_plegada", [(y - 0.02, z), (y + 0.016, z), (y + 0.01, z + 0.01), (y - 0.006, z + 0.012), (y - 0.02, z + 0.005)], 0.02, c, M["alu"], bevel=0.0012)]
