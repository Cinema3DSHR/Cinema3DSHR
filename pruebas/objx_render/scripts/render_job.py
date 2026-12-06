"""Renderiza una capa de un nivel de zoom.   blender -b city_scene.blend -P render_job.py -- <capa> <nivel> <muestras> [porcentaje]
capa:  full | bg | mid | interior | building | fg | roof_front | win_front        nivel: T0 | T1 | T2 | T3"""
import bpy, sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

argv = sys.argv[sys.argv.index("--") + 1:]
job, tier_id, spp = argv[0], argv[1], int(argv[2])
pct = int(argv[3]) if len(argv) > 3 else 100
# mosaicos (render distribuido): <i> <columnas> <filas> <margen px> <semilla>; el mosaico se renderiza a su tamaño con una cámara más cerrada
TILE = (int(argv[4]), int(argv[5]), int(argv[6]), int(argv[7]), int(argv[8])) if len(argv) > 8 else None
outdir = os.environ.get("OBJX_OUT", RENDERS)
os.makedirs(outdir, exist_ok=True)
T = tiers()[tier_id]
scene = bpy.context.scene
cam = scene.camera.data
cam.lens = LENS / T["rw"]                       # distancia focal mayor = misma cámara, encuadre más cerrado
cam.shift_x = (T["cx"] - 0.5) / T["rw"]
cam.shift_y = -(T["cy"] - 0.5) * (PRES_H / PRES_W) / T["rw"]
scene.render.resolution_x = T["px_w"]
scene.render.resolution_y = T["px_h"]
scene.render.resolution_percentage = pct
tile_box = None
if TILE:
    ti, cols, rows, margin, seed = TILE
    Wt, Ht = T["px_w"], T["px_h"]
    col, row = ti % cols, ti // cols
    cx0, cx1 = round(col * Wt / cols), round((col + 1) * Wt / cols)
    cy0, cy1 = round(row * Ht / rows), round((row + 1) * Ht / rows)
    a, b = max(0, cx0 - margin), min(Wt, cx1 + margin)
    c, d = max(0, cy0 - margin), min(Ht, cy1 + margin)
    w, h = b - a, d - c
    sx0, sy0 = cam.shift_x, cam.shift_y
    L0 = cam.lens
    cam.lens = L0 * Wt / w                         # misma escala de píxel que el nivel completo
    cam.shift_x = ((a + b) / 2.0 - Wt / 2.0 + sx0 * Wt) / w
    cam.shift_y = ((Ht / 2.0 + sy0 * Wt) - (c + d) / 2.0) / w
    scene.render.resolution_x, scene.render.resolution_y = w, h
    scene.cycles.seed = seed + ti
    scene.cycles.use_animated_seed = False
    tile_box = {"tile": ti, "cols": cols, "rows": rows, "margin": margin, "tier_w": Wt, "tier_h": Ht, "rect": [a, c, b, d], "core": [cx0, cy0, cx1, cy1]}
scene.cycles.samples = spp
vl = bpy.context.view_layer
lc = vl.layer_collection.children

VISIBLE = {
    "full": set(COLL),
    "bg": {"BG"}, "mid": {"MID"}, "interior": {"INTERIOR"},
    "building": {"TB_MAIN", "TB_ROOFFRONT", "WINFRAME", "INT_FRONT"},
    "fg": {"FG"}, "roof_front": {"TB_ROOFFRONT"}, "win_front": {"WINFRAME", "INT_FRONT"},
}[job]
for n in COLL:
    lc[n].holdout = n not in VISIBLE
scene.render.film_transparent = job not in ("full", "bg")

# recorte de render (sólo las capas pequeñas): región del mundo → fracción del cuadro del nivel
def to_tier(nx0, nx1, ny0, ny1):
    x0 = (nx0 - (T["cx"] - T["rw"] / 2)) / T["rw"]
    x1 = (nx1 - (T["cx"] - T["rw"] / 2)) / T["rw"]
    y0 = (ny0 - (T["cy"] - T["rh"] / 2)) / T["rh"]
    y1 = (ny1 - (T["cy"] - T["rh"] / 2)) / T["rh"]
    return max(0.0, x0), min(1.0, x1), max(0.0, y0), min(1.0, y1)
border = None
if job == "roof_front":
    border = to_tier(xn(BX0 - 4), xn(BX1 + 4), zn(ROOF_Z + 14.0), zn(ROOF_Z - 3.0))
if job == "win_front":
    k0, k1 = OFFICE["k0"], OFFICE["k1"]
    xa, xb = cell_x(k0) + 0.32, cell_x(k1 + 1) - 0.32
    z0 = row_z(OFFICE["row"])
    border = to_tier(xn(xa - 4), xn(xb + 4), zn(z0 + 3.17 + 3.0), zn(z0 - 3.0))
if border:
    if border[1] <= border[0] or border[3] <= border[2]:
        print("JOB sin contenido en este nivel:", job, tier_id)
        sys.exit(0)
    r = scene.render
    r.use_border = True
    r.use_crop_to_border = False
    r.border_min_x, r.border_max_x = border[0], border[1]
    r.border_min_y, r.border_max_y = 1.0 - border[3], 1.0 - border[2]
else:
    scene.render.use_border = False
out = os.path.join(outdir, "%s_%s%s.png" % (tier_id, job, ("_t%02d" % TILE[0]) if TILE else ""))
scene.render.filepath = out
t0 = time.time()
bpy.ops.render.render(write_still=True)
if tile_box:
    import json
    json.dump(tile_box, open(out[:-4] + ".json", "w"))
print("RENDER OK %s %s %dx%d spp=%d en %.1f s → %s" % (job, tier_id, T["px_w"] * pct // 100, T["px_h"] * pct // 100, spp, time.time() - t0, out))
