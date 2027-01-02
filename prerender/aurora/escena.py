"""Arma el edificio «Aurora» (2 pisos futuristas) en Blender a partir de nivel.json. Uso: blender -b -P escena.py -- nivel.json salida.blend"""
import sys, json, math, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from base import *

CYAN = (0.1, 0.8, 1.0); MAG = (1.0, 0.1, 0.65); AMB = (1.0, 0.6, 0.15); LIME = (0.45, 1.0, 0.25); VIOL = (0.55, 0.25, 1.0)

def M():
    m = {}
    m["piso0"] = pbr("piso0", "large_floor_tiles_02", 2.0, (0.85, 0.9, 1.0), rough=0.7, normal=0.6, bevel=0.01)
    m["piso1"] = pbr("piso1", "smooth_concrete_floor", 2.0, (0.55, 0.6, 0.7), rough=0.9)
    m["pared0"] = pbr("pared0", "metal_plate", 1.6, (0.75, 0.85, 1.0), rough=0.6, metal=0.8)
    m["pared1"] = pbr("pared1", "concrete_wall_004", 2.0, (1.0, 1.0, 1.1), rough=1.0)
    m["fondo0"] = pbr("fondo0", "painted_plaster_wall", 2.0, (0.9, 0.95, 1.0), rough=1.0)
    m["losa"] = pbr("losa", "concrete_wall_004", 2.0, (0.35, 0.37, 0.42), rough=1.0)
    m["marmol"] = pbr("marmol", "marble_01", 1.5, (1, 1, 1), rough=0.6)
    m["metal"] = pbr("metal", "metal_plate", 1.0, (0.7, 0.75, 0.85), rough=0.6, metal=1.0)
    m["metaloscuro"] = pbr("metaloscuro", "metal_plate", 1.0, (0.18, 0.2, 0.25), rough=0.55, metal=1.0)
    m["madera"] = pbr("madera", "dark_planks", 1.2, (0.9, 0.75, 0.6), rough=0.8)
    m["parquet"] = pbr("parquet", "herringbone_parquet", 1.5, (0.8, 0.7, 0.6), rough=0.6)
    m["alfombra"] = pbr("alfombra", "dirty_carpet", 1.5, (0.25, 0.3, 0.55), rough=1.0)
    m["pasto"] = pbr("pasto", "grass_ground", 1.5, (0.55, 0.9, 0.5), rough=1.0)
    m["tierra"] = pbr("tierra", "asphalt_02", 1.5, (0.5, 0.55, 0.65), rough=0.9)
    m["plastico"] = color("plastico", (0.9, 0.92, 0.97), rough=0.25, bevel=0.01)
    m["negro"] = color("negro", (0.02, 0.02, 0.03), rough=0.3, metal=0.5)
    m["vidrio"] = glass()
    m["vidrio_ver"] = glass("vidrio_ver", (0.6, 1.0, 0.8))
    m["neon_c"] = emissive("neon_c", CYAN, 30); m["neon_m"] = emissive("neon_m", MAG, 30)
    m["neon_a"] = emissive("neon_a", AMB, 25); m["neon_l"] = emissive("neon_l", LIME, 25); m["neon_v"] = emissive("neon_v", VIOL, 30)
    m["pantalla"] = emissive("pantalla", (0.2, 0.9, 1.0), 6)
    m["pantalla2"] = emissive("pantalla2", (1.0, 0.5, 0.3), 5)
    m["lampara"] = emissive("lampara", (1.0, 0.93, 0.8), 18)
    m["ciudad"] = emissive("ciudad", (1.0, 0.8, 0.5), 6)
    m["ciudad2"] = emissive("ciudad2", (0.4, 0.8, 1.0), 6)
    m["edif"] = color("edif", (0.04, 0.05, 0.08), rough=0.4, metal=0.6)
    m["reactor"] = emissive("reactor", CYAN, 60)
    return m

def build(L, m):
    W = L["ancho"]; H = L["alto_piso"]; zb = L["z_fondo"]; zf = L["z_frente"]; S = L["losa"]
    T = 0.3
    NE = [m["neon_c"], m["neon_m"], m["neon_a"], m["neon_l"], m["neon_v"]]
    NC = [CYAN, MAG, AMB, LIME, VIOL]
    el = L["ascensor"]; ex = el["x"]; ew = el["width"]

    def span(holes, lo, hi):
        """Intervalos de x con piso (descuenta huecos)."""
        out = []; cur = lo
        for a, b in sorted(holes):
            if a > cur: out.append((cur, a))
            cur = max(cur, b)
        if cur < hi: out.append((cur, hi))
        return out

    # --- entorno exterior: terreno, skyline detrás
    box(-60, W + 60, -3.0, 0.0, zb - 80, zf + 10, m["tierra"], "suelo")
    box(-2, W + 2, -0.02, 0.0, zb - 3, zf + 3, m["pasto"], "jardin")
    r = rng(7)
    for i in range(70):
        bx = -40 + i * 2.3 + r.uniform(-1, 1); bw = r.uniform(3, 7); bh = r.uniform(14, 60); bz = r.uniform(-90, -40)
        box(bx, bx + bw, 0, bh, bz, bz + bw, m["edif"], "torre")
        for k in range(int(bh / 1.6)):
            if r.random() < 0.8:
                col = m["ciudad"] if r.random() < 0.6 else m["ciudad2"]
                ox = r.uniform(0.2, bw - 0.8)
                box(bx + ox, bx + ox + 0.5, 1 + k * 1.6, 1.8 + k * 1.6, bz + bw, bz + bw + 0.05, col, "ventana")

    for i in range(9):  # torres con tubos de luz
        tx = r.uniform(-30, W + 30)
        box(tx, tx + 0.4, 0, r.uniform(20, 55), -25, -24.6, NE[i % 5], "baliza")

    for fl in L["pisos"]:
        f = fl["id"]; y0 = f * H; ceil = y0 + H
        pm = m["piso0"] if f == 0 else m["piso1"]
        wm = m["pared0"] if f == 0 else m["pared1"]
        # losa del piso (con huecos) — el piso 0 apoya sobre el terreno
        for a, b in span([tuple(h) for h in fl["huecos"]], 0.0, W):
            box(a, b, y0 - S, y0, zb, zf, pm, "piso"); 
            box(a, b, y0 - S - 0.25, y0 - S, zb, zf, m["losa"], "sub")
            # canto de losa visible desde adelante: friso luminoso
            box(a, b, y0 - 0.04, y0, zf - 0.04, zf, NE[(f + int(a)) % 5], "borde")
        # pared del fondo con ventanales
        step = 6.0
        n = int(W / step)
        for i in range(n + 1):
            x = i * step
            box(x - 0.25, x + 0.25, y0, ceil - S, zb - T, zb, wm, "pilar")
        for i in range(n):
            xa = i * step + 0.25; xb = (i + 1) * step - 0.25
            rv = m["fondo0"] if f == 0 else m["marmol"]
            box(xa, xb, y0, y0 + 0.9, zb, zb + 0.04, rv, "rev"); box(xa, xb, y0 + 3.3, ceil - S, zb, zb + 0.04, rv, "rev")
            box(xa, xb, y0, y0 + 0.9, zb - T, zb, wm, "antepecho")
            box(xa, xb, y0 + 3.3, ceil - S, zb - T, zb, wm, "dintel")
            box(xa, xb, y0 + 0.9, y0 + 3.3, zb - 0.12, zb - 0.1, m["vidrio_ver"] if (i + f) % 3 == 0 else m["vidrio"], "vidrio")
            box(xa, xb, y0 + 0.9, y0 + 0.97, zb - 0.16, zb, m["metaloscuro"], "marco")
            box(xa, xb, y0 + 3.23, y0 + 3.3, zb - 0.16, zb, m["metaloscuro"], "marco")
            c = NE[(i + f * 2) % 5]
            box(xa + 0.1, xb - 0.1, y0 + 0.9, y0 + 0.96, zb + 0.0, zb + 0.07, c, "neon_ant")
            if i % 2 == 0:
                box((xa + xb) / 2 - 1.2, (xa + xb) / 2 + 1.2, y0 + 3.5, y0 + 3.6, zb, zb + 0.06, NE[(i + 1) % 5], "neon_alto")
        # cielo raso (cara inferior de la losa siguiente) con luminarias
        box(0, W, ceil - S - 0.06, ceil - S, zb, zf, m["metaloscuro"], "cielo")
        for k in range(0, int(W), 4):
            box(k + 0.1, k + 3.9, ceil - S - 0.1, ceil - S - 0.06, zb + 0.1, zb + 0.18, m["metaloscuro"], "riel")
        # tabiques
        for x, kind in fl["tabiques"]:
            hv = 2.5 if kind == "door" else 1.3
            box(x - 0.15, x + 0.15, y0 + hv, ceil - S, zb, zf, m["metaloscuro"], "tabique")
            if kind == "duct":
                box(x - 0.15, x + 0.15, y0, y0 + hv, zb, zf, m["pared0"], "ducto_cuerpo")
            box(x - 0.17, x + 0.17, y0 + hv - 0.1, y0 + hv, zb, zf, NE[(int(x) + f) % 5], "dintel_neon")
            for sx in (-0.17, 0.17):
                box(x + sx - 0.02, x + sx + 0.02, y0, y0 + hv, zf - 0.08, zf, m["metal"], "jamba")
            box(x - 0.17, x + 0.17, y0 + hv, ceil - S, zf - 0.02, zf, NE[(int(x) + f + 2) % 5], "tira_front")
            box(x - 0.16, x + 0.16, y0, y0 + 0.1, zb, zf, m["metal"], "zocalo")
            # luz de umbral
            point_light(x, y0 + hv - 0.3, (zb + zf) / 2, NC[(int(x) + f) % 5], 900, 0.15)
        # paredes exteriores
        for sx in (-0.15, W + 0.15):
            box(sx - 0.15, sx + 0.15, y0 - S, ceil, zb - T, zf, m["losa"], "ext")
        # zócalo luminoso al pie de la pared del fondo
        for i in range(n):
            box(i * step + 0.4, (i + 1) * step - 0.4, y0 + 0.0, y0 + 0.05, zb, zb + 0.03, NE[(i + f) % 5], "tira_piso")
        # lámparas
        for x in fl["lamparas"]:
            box(x - 0.7, x + 0.7, ceil - S - 0.18, ceil - S - 0.1, -0.5, 0.2, m["lampara"], "lampara")
            area_light(x, ceil - S - 0.2, -0.15, 1.4, 0.7, (1.0, 0.92, 0.82), 1800 if f == 0 else 1500, "lamp")
        # plataformas con props
        for a, b, hgt, nombre in fl["plataformas"]:
            props(m, y0, a, b, hgt, nombre, zb, zf, NE, NC, f)
        decor(m, fl, y0, ceil - S, W, zb, zf, NE, NC, r)
    # ascensor (tubo de vidrio y anillos)
    ytot = 2 * H
    box(ex - ew / 2 - 0.1, ex - ew / 2, 0, ytot - S, zb, zf, m["metal"], "ascensor_riel")
    box(ex + ew / 2, ex + ew / 2 + 0.1, 0, ytot - S, zb, zf, m["metal"], "ascensor_riel")
    box(ex - ew / 2, ex + ew / 2, 0, ytot - S, zb + 0.1, zb + 0.15, m["vidrio"], "ascensor_fondo")
    box(ex - 0.3, ex + 0.3, 0.0, ytot - S, zb + 0.15, zb + 0.5, m["reactor"], "nucleo")
    for k in range(0, int(ytot), 1):
        box(ex - ew / 2, ex + ew / 2, k, k + 0.06, zb + 0.15, zf - 0.1, NE[k % 5], "anillo")
    box(ex - ew / 2 + 0.1, ex + ew / 2 - 0.1, 0.0, 0.25, zb + 0.5, zf - 0.3, m["metaloscuro"], "cabina_base")
    # escaleras de mano
    for x, ya, yb, side in L["escaleras_mano"]:
        for dx in (-0.25, 0.25):
            box(x + dx - 0.03, x + dx + 0.03, ya, yb + 1.0, zb + 0.1, zb + 0.18, m["metal"], "montante")
        k = ya + 0.2
        while k < yb + 1.0:
            box(x - 0.25, x + 0.25, k, k + 0.04, zb + 0.1, zb + 0.18, m["metal"], "peldano"); k += 0.3
        box(x - 0.1, x + 0.1, yb + 0.9, yb + 1.0, zb + 0.18, zb + 0.22, NE[1], "guia")
    # escalera de ancho (24→30,6)
    for x0, x1, f in L["escaleras"]:
        n2 = int((x1 - x0) / 0.35)
        for i in range(n2):
            t = i / n2
            xa = x0 + (x1 - x0) * t; xb = x0 + (x1 - x0) * (t + 1.0 / n2)
            box(xa, xb, H * t - 0.0, H * (t + 1.0 / n2) + 0.0 + (H * t * 0), -1.0, 0.5, m["marmol"], "escalon")
            box(xa, xb, H * (t + 1.0 / n2) - 0.04, H * (t + 1.0 / n2), 0.2, 0.5, NE[4], "nariz")
        box(x0, x1, H * 0.5 - 0.05, H * 0.5 + 0.0, -1.1, -1.0, m["metaloscuro"], "viga")
    # azotea
    az = L["azotea"]; ya = az["y"]
    for a, b in span([tuple(h) for h in az["holes"]], 0.0, W):
        box(a, b, ya - S, ya, zb, zf, m["losa"], "azotea")
        box(a, b, ya - 0.04, ya, zf - 0.04, zf, NE[2], "borde")
    box(-0.3, W + 0.3, ya, ya + 0.9, zb - T, zb, m["metaloscuro"], "parapeto_fondo")
    for x in range(0, int(W) + 1, 3):
        box(x, x + 0.1, ya, ya + 1.1, zf - 0.1, zf, m["metal"], "baranda")
    box(0, W, ya + 1.05, ya + 1.1, zf - 0.1, zf, NE[0], "baranda_neon")
    xe = az["extraction"][0]
    box(xe - 6, xe + 6, ya, ya + 0.12, -0.9, 0.6, m["metaloscuro"], "helipuerto")
    for k in range(5):
        box(xe - 5.5 + k * 2.4, xe - 4.5 + k * 2.4, ya + 0.12, ya + 0.14, -0.7, 0.4, NE[2], "marca")
    torus(xe, ya + 3.0, -0.2, 2.4, 0.07, m["neon_a"], "aro_extraccion")
    box(xe - 0.1, xe + 0.1, ya, ya + 3.0, -0.4, -0.2, m["metal"], "mastil")
    # propulsores/antenas de azotea
    for x in (6, 20, 40, 84):
        cyl(x, ya, ya + 5 + (x % 7), -0.8, 0.12, m["metaloscuro"], "antena", 12)
        sphere(x, ya + 5 + (x % 7), -0.8, 0.22, m["neon_m"], "baliza", 12)
    for x in (8, 30, 52):
        box(x, x + 3.5, ya, ya + 1.5, -1.0, 0.0, m["pared0"], "unidad")
        box(x + 0.2, x + 3.3, ya + 1.5, ya + 1.58, -0.9, -0.1, NE[0], "unidad_neon")

def props(m, y0, a, b, hgt, nombre, zb, zf, NE, NC, f):
    """Plataforma de juego + utilería descriptiva. Todo apoyado en y0 y limitado a z de −1.1 a 0.6."""
    top = y0 + hgt
    cx = (a + b) / 2
    box(a, b, y0, top, -1.1, 0.6, m["metaloscuro"], "plataforma")
    box(a, b, top - 0.06, top, 0.58, 0.6, NE[(int(a)) % 5], "plat_borde")
    if "consola" in nombre or "mando" in nombre:
        box(a + 0.1, b - 0.1, top, top + 0.14, -0.9, 0.3, m["plastico"], "base")
        for k in range(3):
            box(a + 0.3 + k * (b - a - 0.6) / 3, a + 0.3 + k * (b - a - 0.6) / 3 + 0.5, top + 0.14, top + 0.9, -0.7, -0.6, m["pantalla"] if k % 2 == 0 else m["pantalla2"], "pantalla")
        box(a + 0.1, b - 0.1, top + 0.14, top + 0.2, -0.3, 0.2, m["negro"], "teclado")
        for k in range(8):
            box(a + 0.2 + k * 0.22, a + 0.3 + k * 0.22, top + 0.2, top + 0.24, -0.2, 0.0, NE[k % 5], "boton")
        point_light(cx, top + 1.0, -0.2, CYAN, 80, 0.2)
    elif "laboratorio" in nombre:
        box(a, b, top, top + 0.06, -0.9, 0.5, m["plastico"], "mesada")
        for k, c in enumerate((m["neon_l"], m["neon_c"], m["neon_m"])):
            x = a + 0.5 + k * 0.9
            cyl(x, top + 0.06, top + 0.7, -0.2, 0.18, m["vidrio_ver"], "matraz", 16)
            cyl(x, top + 0.06, top + 0.4, -0.2, 0.15, c, "liquido", 16)
        cyl(cx, top + 0.06, top + 1.2, -0.7, 0.05, m["metal"], "soporte", 8)
        box(cx - 0.4, cx + 0.4, top + 1.1, top + 1.14, -0.8, -0.5, m["negro"], "brazo")
        torus(cx, top + 1.7, -0.5, 0.45, 0.025, m["neon_c"], "holo_anillo")
        sphere(cx, top + 1.7, -0.5, 0.2, m["pantalla"], "holo", 20)
    elif "servidores" in nombre:
        n = max(2, int((b - a) / 0.75))
        for k in range(n):
            x0 = a + 0.05 + k * (b - a - 0.1) / n; x1 = x0 + (b - a - 0.1) / n - 0.08
            box(x0, x1, top, top + 2.3, -1.0, 0.35, m["negro"], "rack")
            for j in range(10):
                c = m["neon_l"] if (j + k) % 3 else m["neon_c"]
                box(x0 + 0.06, x1 - 0.06, top + 0.2 + j * 0.2, top + 0.26 + j * 0.2, 0.35, 0.37, c, "led")
        point_light(cx, top + 1.4, 0.7, LIME, 150, 0.3)
    elif "robots" in nombre:
        for k in range(3):
            x = a + 0.55 + k * (b - a - 1.1) / 2
            box(x - 0.3, x + 0.3, top, top + 0.1, -0.7, 0.1, m["metal"], "pedestal")
            box(x - 0.18, x + 0.18, top + 0.1, top + 0.9, -0.45, -0.1, m["plastico"], "torso")
            box(x - 0.1, x + 0.1, top + 0.9, top + 1.15, -0.4, -0.15, m["plastico"], "cabeza")
            box(x - 0.08, x + 0.08, top + 1.0, top + 1.05, -0.15, -0.13, m["neon_c"], "visor")
            box(x - 0.3, x - 0.2, top + 0.4, top + 0.9, -0.4, -0.2, m["metaloscuro"], "brazo"); box(x + 0.2, x + 0.3, top + 0.4, top + 0.9, -0.4, -0.2, m["metaloscuro"], "brazo")
            box(x - 0.1, x + 0.1, top + 0.55, top + 0.62, -0.1, -0.08, NE[(k + 2) % 5], "pecho")
        box(a, b, top + 1.9, top + 1.96, -0.9, 0.5, m["neon_c"], "tubo_techo")
    elif "literas" in nombre:
        for lv, yy in enumerate((0.0, 0.9)):
            box(a + 0.05, b - 0.05, top + yy + 0.35, top + yy + 0.5, -0.9, 0.3, m["metaloscuro"], "somier")
            box(a + 0.1, b - 0.1, top + yy + 0.5, top + yy + 0.62, -0.85, 0.25, m["alfombra"], "colchon")
        for x in (a + 0.05, b - 0.08):
            box(x, x + 0.04, top, top + 1.8, -0.9, -0.86, m["metal"], "poste")
        box(a + 0.1, b - 0.1, top + 1.7, top + 1.76, -0.9, -0.8, NE[4], "luz_litera")
    elif "maceteros" in nombre:
        box(a, b, top, top + 0.55, -0.9, 0.4, m["metaloscuro"], "cantero")
        box(a + 0.1, b - 0.1, top + 0.5, top + 0.58, -0.8, 0.3, m["tierra"], "tierra")
        r = rng(int(a * 7))
        for k in range(14):
            x = a + 0.3 + r.random() * (b - a - 0.6); zz = -0.7 + r.random() * 0.9; hh = 0.5 + r.random() * 1.1
            cyl(x, top + 0.58, top + 0.58 + hh, zz, 0.025, m["pasto"], "tallo", 6)
            sphere(x, top + 0.58 + hh, zz, 0.18 + r.random() * 0.15, m["pasto"], "hoja", 10)
        box(a, b, top + 1.9, top + 1.95, -0.9, 0.3, m["neon_m"], "luz_cultivo")
        area_light(cx, top + 1.85, -0.3, b - a, 0.8, (1.0, 0.3, 0.8), 260, "cultivo")
    else:
        box(a, b, top, top + 0.8, -0.9, 0.4, m["plastico"], "bulto")

def decor(m, fl, y0, ceil, W, zb, zf, NE, NC, r):
    """Cosas de fondo (paredes, piso, tuberías, pantallas) para que ningún tramo quede liso."""
    f = fl["id"]
    # tuberías/cableado bajo el cielo raso
    for k in range(3):
        cyl(0, ceil - 0.25 - k * 0.12, 0, 0, 0, m["metal"], "x", 3) if False else None
    for seg in range(0, int(W), 12):
        for k, (yy, mat) in enumerate(((ceil - 0.22, m["metal"]), (ceil - 0.42, NE[(seg // 12 + f) % 5]))):
            cyl(seg + 6, 0, 0, 0, 0.0, mat, "t", 3) if False else None
            box(seg + 0.4, seg + 11.6, yy - 0.06, yy + 0.06, zb + 0.05, zb + 0.17, mat, "tuberia")
    # paneles y pantallas en la pared del fondo, entre ventanales
    x = 6.0
    i = 0
    while x < W - 6:
        mat = (m["pantalla"], m["pantalla2"], m["neon_m"])[i % 3]
        box(x - 0.8, x + 0.8, y0 + 1.2, y0 + 2.4, zb + 0.0, zb + 0.04, m["negro"], "panel")
        box(x - 0.7, x + 0.7, y0 + 1.3, y0 + 2.3, zb + 0.04, zb + 0.06, mat, "pantalla")
        for j in range(6):
            box(x - 0.6 + j * 0.2, x - 0.5 + j * 0.2, y0 + 1.35, y0 + 1.35 + r.uniform(0.1, 0.6), zb + 0.06, zb + 0.07, m["negro"], "dato")
        x += 6.0; i += 1
    # franjas guía en el piso
    for k in range(0, int(W), 8):
        box(k + 1, k + 5, y0, y0 + 0.012, 0.45, 0.58, NE[(k // 8 + f) % 5], "guia_piso")
    # cajas de utilería de fondo (cables, bidones, cajas)
    for k in range(int(W / 5)):
        xx = 2 + k * 5 + r.uniform(-1, 1)
        if r.random() < 0.5:
            cyl(xx, y0, y0 + 0.9, -0.95, 0.22, m["metaloscuro"], "bidon", 16)
            cyl(xx, y0 + 0.9, y0 + 0.95, -0.95, 0.2, NE[k % 5], "tapa", 16)

def mundo():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("noche"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]) if False else None
    nt.links.new(tc.outputs["Window"], sep.inputs[0]) if False else None
    ramp.color_ramp.elements[0].color = (0.35, 0.12, 0.25, 1); ramp.color_ramp.elements[1].color = (0.01, 0.02, 0.06, 1)
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    bg.inputs["Strength"].default_value = 1.2
    # luna fría + relleno suave frontal para sombras legibles
    fill = bpy.data.lights.new("relleno", "AREA"); fill.size = 120; fill.size_y = 30; fill.energy = 9000; fill.color = (0.75, 0.85, 1.0)
    fo = bpy.data.objects.new("relleno", fill); fo.location = (42, -30, 6); fo.rotation_euler = (-math.pi / 2, 0, 0); collection().objects.link(fo)
    sun = bpy.data.lights.new("luna", "SUN"); sun.energy = 1.2; sun.color = (0.6, 0.7, 1.0); sun.angle = math.radians(2)
    ob = bpy.data.objects.new("luna", sun); ob.rotation_euler = (math.radians(55), 0, math.radians(-25)); collection().objects.link(ob)

def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    L = json.load(open(a[0]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = M()
    mundo()
    build(L, m)
    bpy.ops.file.pack_all()
    if len(a) > 1:
        bpy.ops.wm.save_as_mainfile(filepath=a[1])
    print("escena lista, objetos:", len(bpy.data.objects))

if __name__ == "__main__":
    main()
