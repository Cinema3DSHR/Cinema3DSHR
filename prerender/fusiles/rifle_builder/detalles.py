"""Detalle fino reutilizable (tornillos, pasadores, remaches, selector, ranuras, números de serie) para los fusiles.

Todos los objetos llevan un nombre que empieza como lib.FINO: se quitan de la malla del juego y viven sólo en la textura
horneada (normales, oclusión y pintura blanca). El fusil pesa lo mismo en el teléfono.

Marco del fusil: +Y hacia la boca, +Z arriba, +X = lado DERECHO. «lado» = +1 derecha, -1 izquierda; «x» siempre es la
distancia (positiva) del plano medio a la superficie donde se apoya la pieza. Nada de marcas ni textos comerciales reales."""
import bpy, math
from lib import box, lathe, tube, cut, cutters

H = 0.0011   # cuánto sobresale una cabeza de tornillo


def _rev(name, c, mat, prof, lado, x, y, z, eje="X", segs=12):
    """Pieza de revolución apoyada en la superficie: prof = [(altura sobre la superficie, radio)]."""
    if eje == "X":
        return lathe(name, [(lado * a, r) for a, r in prof], c, mat, segs=segs, axis="X", loc=(lado * x, y, z))
    return lathe(name, [(lado * a, r) for a, r in prof], c, mat, segs=segs, axis="Z", loc=(x, y, lado * z))


def tornillo(c, M, lado, x, y, z, r=0.0042, eje="X"):
    """Cabeza Allen con el hueco hundido. Con eje="Z": lado=+1 arriba / -1 abajo, x = posición lateral, z = altura (positiva)."""
    o = [_rev("tornillo_cabeza", c, M["screw"], [(0.0, r), (H, r * 0.88), (H, r * 0.5), (0.0001, r * 0.44), (0.0001, 0.0)], lado, x, y, z, eje, 10),
         _rev("tornillo_hex", c, M["rubber"], [(0.0002, r * 0.42), (0.0003, r * 0.42)], lado, x, y, z, eje, 6)]
    return o


def remache(c, M, lado, x, y, z, r=0.0034):
    """Remache de cabeza redonda (chapa estampada)."""
    return [_rev("fino_remache", c, M["screw"], [(0.0, r), (0.0006, r * 0.92), (0.0011, r * 0.62), (0.0014, 0.0)], lado, x, y, z)]


def pasador(c, M, lado, x, y, z, r=0.0065, anilla=False):
    """Pasador de desarme: collar, cabeza y centro hundido; con «anilla», la argolla para tirar."""
    o = [_rev("perno_collar", c, M["screw"], [(0.0, r * 1.45), (0.0008, r * 1.35), (0.0008, r * 1.06)], lado, x, y, z, segs=16),
         _rev("perno_cabeza", c, M["screw"], [(0.0, r), (0.0022, r * 0.9), (0.0022, r * 0.35), (0.001, r * 0.28), (0.001, 0.0)], lado, x, y, z, segs=14)]
    if anilla:
        R = r * 1.55
        pts = [(lado * (x + 0.0024), y + R * math.sin(a), z - R * 0.85 + R * math.cos(a)) for a in [2 * math.pi * i / 18 for i in range(19)]]
        o.append(tube("perno_anilla", pts, 0.0011, c, M["steel"], segs=6))
    return o


def selector(c, M, lado, x, y, z):
    """Seguro: buje, palanca y dos puntos de pintura (seguro / fuego)."""
    o = [_rev("fino_selector_buje", c, M["steel"], [(0.0, 0.0085), (0.0016, 0.0078), (0.0016, 0.0)], lado, x, y, z, segs=18),
         box("fino_selector_palanca", (0.0026, 0.03, 0.008), (lado * (x + 0.0026), y + 0.011, z), c, M["steel"], bevel=0.0012),
         box("fino_selector_unia", (0.004, 0.006, 0.011), (lado * (x + 0.0032), y + 0.024, z), c, M["steel"], bevel=0.001)]
    o += [_rev("marca_blanca_seg", c, M["white"], [(0.0001, 0.0024), (0.0004, 0.0024)], lado, x, y + 0.017, z + 0.013, segs=10),
          _rev("marca_safe_fuego", c, M["accent"], [(0.0001, 0.0024), (0.0004, 0.0024)], lado, x, y + 0.02, z - 0.012, segs=10)]
    return o


def cordon(c, M, lado, x, y0, y1, z, alto=0.0024):
    """Cordón de soldadura / nervio de chapa a lo largo."""
    return [box("fino_cordon", (0.0014, y1 - y0, alto), (lado * (x + 0.0005), (y0 + y1) / 2, z), c, M["steel"], bevel=0.0006)]


def ranura(obj, lado, x, y0, y1, z, alto=0.006, hondo=0.005):
    """Ranura hundida en una pieza ya creada (guía de la palanca de montar, etc.): corte fino, sólo en la textura."""
    if obj is not None:
        cut(obj, cutters("c_fino_ranura", obj.users_collection[0], (hondo * 2, y1 - y0, alto), [(lado * x, (y0 + y1) / 2, z)]), "FAST")


def serie(c, M, lado, x, y, z, texto, alto=0.012):
    """Número de serie propio del juego, en pintura blanca (se hornea en el canal B de la máscara)."""
    cu = bpy.data.curves.new("marca_blanca_txt", "FONT")
    cu.body = texto
    cu.size = alto
    cu.align_x = "CENTER"
    cu.align_y = "CENTER"
    cu.extrude = 0.0002
    cu.resolution_u = 3
    tmp = bpy.data.objects.new("tmp_txt", cu)
    c.objects.link(tmp)
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tmp)
    o = bpy.data.objects.new("marca_blanca_serie", me)
    c.objects.link(o)
    me.materials.clear()
    me.materials.append(M["white"])
    o.location = (lado * (x + 0.0003), y, z)
    o.rotation_euler = (math.pi / 2, 0.0, lado * math.pi / 2)
    return [o]
