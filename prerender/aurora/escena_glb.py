"""Capa de DETALLE de Aurora: parte de la estructura simple que arma Godot (GLB con las mismas colisiones/medidas del juego) y le agrega
texturas PBR reales, ventanales, props, luces y entorno. Uso: blender -b -P escena_glb.py -- nivel.json aurora_base.glb salida.blend"""
import sys, os, json, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from base import *
import escena as E

def materiales_base(m):
    """Etiqueta de material del tramo de Godot → material PBR."""
    return {
        "floor": m["piso0"], "concrete": m["pared1"], "concrete_dark": m["losa"], "steel": m["metal"],
        "metal_panel": m["pared0"], "wall_metal_panel": m["pared0"], "wall_concrete": m["pared1"],
        "hazard": color("hazard", (0.9, 0.7, 0.05), rough=0.5), "yellow": color("amarillo", (0.95, 0.75, 0.1), rough=0.45, bevel=0.01),
    }

def importar(path, m):
    bpy.ops.import_scene.gltf(filepath=path)
    tabla = materiales_base(m)
    col = collection()
    for o in list(bpy.data.objects):
        if o.type != "MESH":
            continue
        for c in o.users_collection:
            c.objects.unlink(o)
        col.objects.link(o)
        o.data.materials.clear()
        tag = o.name.split("__", 1)[-1] if "__Batch_" in o.name else ""
        tag = tag.replace("Batch_", "").split("#")[0]
        piso1 = o.name.startswith("Piso1")
        mat = tabla.get(tag)
        if mat is None:
            mat = m["metal"] if "Mesh" in o.name else m["pared0"]
        if tag == "floor" and piso1:
            mat = m["piso1"]
        if tag == "metal_panel" and piso1:
            mat = m["pared1"]
        o.data.materials.append(mat)
        for p in o.data.polygons:
            p.use_smooth = False

def detalle(L, m):
    m["cielo_v1"] = emissive("cielo_v1", (0.25, 0.45, 0.9), 0.9); m["cielo_v2"] = emissive("cielo_v2", (0.7, 0.25, 0.6), 0.9)
    """Ventanales, neones, tuberías, props y utilería por encima de la estructura base."""
    W = L["ancho"]; H = L["alto_piso"]; zb = L["z_fondo"]; zf = L["z_frente"]
    NE = [m["neon_c"], m["neon_m"], m["neon_a"], m["neon_l"], m["neon_v"]]
    NC = [E.CYAN, E.MAG, E.AMB, E.LIME, E.VIOL]
    r = rng(11)
    # entorno: terreno y ciudad lejana
    box(-60, W + 60, -3.0, -0.05, zb - 90, zf + 10, m["tierra"], "suelo")
    for i in range(70):
        bx = -40 + i * 2.3 + r.uniform(-1, 1); bw = r.uniform(3, 7); bh = r.uniform(14, 60); bz = r.uniform(-90, -40)
        box(bx, bx + bw, 0, bh, bz, bz + bw, m["edif"], "torre")
        for k in range(int(bh / 1.6)):
            if r.random() < 0.8:
                ox = r.uniform(0.2, bw - 0.8)
                box(bx + ox, bx + ox + 0.5, 1 + k * 1.6, 1.8 + k * 1.6, bz + bw, bz + bw + 0.05, m["ciudad"] if r.random() < 0.6 else m["ciudad2"], "ventana")
    for fl in L["pisos"]:
        f = fl["id"]; y0 = f * H; ceil = y0 + H - L["losa"]
        # ventanales sobre la cara interior de la pared del fondo
        step = 6.0
        for i in range(int(W / step)):
            xa = i * step + 0.5; xb = (i + 1) * step - 0.5
            box(xa, xb, y0 + 0.9, y0 + 3.3, zb + 0.0, zb + 0.03, m["cielo_v1"] if (i + f) % 2 else m["cielo_v2"], "luz_exterior")
            box(xa, xb, y0 + 0.86, y0 + 0.96, zb, zb + 0.09, m["metaloscuro"], "marco"); box(xa, xb, y0 + 3.24, y0 + 3.34, zb, zb + 0.09, m["metaloscuro"], "marco")
            for xx in (xa, xb, (xa + xb) / 2):
                box(xx - 0.05, xx + 0.05, y0 + 0.86, y0 + 3.34, zb, zb + 0.09, m["metaloscuro"], "montante")
            box(xa, xb, y0 + 0.96, y0 + 1.0, zb + 0.09, zb + 0.12, NE[(i + f * 2) % 5], "neon_vent")
        for x in fl["lamparas"]:
            box(x - 0.7, x + 0.7, ceil - 0.12, ceil - 0.04, -0.5, 0.2, m["lampara"], "lampara")
            area_light(x, ceil - 0.15, -0.15, 1.4, 0.7, (1.0, 0.92, 0.82), 1500, "lamp")
        for x, kind in fl["tabiques"]:
            hv = 2.5 if kind == "door" else 1.3
            c = (int(x) + f) % 5
            box(x - 0.17, x + 0.17, y0 + hv - 0.1, y0 + hv, E.Z_B if False else zb, zf, NE[c], "dintel_neon")
            point_light(x, y0 + hv - 0.3, (zb + zf) / 2, NC[c], 900, 0.15)
        for a, b, hgt, nombre in fl["plataformas"]:
            E.props(m, y0, a, b, hgt, nombre, zb, zf, NE, NC, f)
        E.decor(m, fl, y0, ceil, W, zb, zf, NE, NC, r)
    # ascensor: luz y anillos
    ex = L["ascensor"]["x"]; ew = L["ascensor"]["width"]
    for k in range(0, int(2 * H), 1):
        box(ex - ew / 2, ex + ew / 2, k, k + 0.06, zb + 0.15, zf - 0.1, NE[k % 5], "anillo")
    box(ex - 0.3, ex + 0.3, 0.0, 2 * H - 0.3, zb + 0.15, zb + 0.5, m["reactor"], "nucleo")
    az = L["azotea"]; xe = az["extraction"][0]; ya = az["y"]
    torus(xe, ya + 3.0, -0.2, 2.4, 0.07, m["neon_a"], "aro_extraccion")
    for x in (6, 20, 40, 84):
        cyl(x, ya, ya + 5 + (x % 7), -0.8, 0.12, m["metaloscuro"], "antena", 12)
        sphere(x, ya + 5 + (x % 7), -0.8, 0.22, m["neon_m"], "baliza", 12)

def main():
    a = sys.argv[sys.argv.index("--") + 1:]
    L = json.load(open(a[0]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m = E.M()
    E.mundo()
    importar(a[1], m)
    detalle(L, m)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=a[2])
    print("escena lista, objetos:", len(bpy.data.objects))

main()
