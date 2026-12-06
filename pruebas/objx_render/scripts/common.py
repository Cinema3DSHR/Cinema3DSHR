"""Constantes y utilidades compartidas del experimento 001 (OPERACIÓN OBJETIVO X). Blender 4.2, unidades en metros, Z arriba, la cámara mira hacia +Y."""
import bpy, math, os, json, random

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BLEND = os.path.join(ROOT, "city_scene.blend")
RENDERS = os.path.join(ROOT, "renders")

# ---- cámara del francotirador (fija) ----
CAM_POS = (0.0, 0.0, 70.0)
HFOV_DEG = 46.0
WIDE_W, WIDE_H = 3200, 1440          # render maestro del nivel panorámico (2× la presentación 1600×720)
PRES_W, PRES_H = 1600, 720
SENSOR = 36.0
LENS = SENSOR / (2.0 * math.tan(math.radians(HFOV_DEG) / 2.0))

# ---- edificio objetivo ----
FRONT_Y = 450.0                      # plano de la fachada (distancia al tirador)
BX0, BX1 = -10.0, 182.0              # 60 celdas de 3,2 m
BDEPTH = 72.0
BH = 90.0                            # 25 pisos de 3,6 m
CELL_W, CELL_H = 3.2, 3.6
ROOF_Z = BH
OFFICE = dict(row=11, k0=22, k1=24)  # piso 12 (índice 11), celdas 22..24 → x 60,4 … 70,0
GUARD_Y = 466.0                      # línea de patrulla en la azotea
GUARD_PATHS = [(12.0, 58.0), (72.0, 112.0), (122.0, 170.0)]

COLL = ["BG", "MID", "TB_MAIN", "TB_ROOFFRONT", "INTERIOR", "INT_FRONT", "WINFRAME", "FG"]

def cell_x(k):
    return BX0 + CELL_W * k

def row_z(r):
    return CELL_H * r

# región de cada nivel de zoom: centro (cx,cy) y ancho rw en coordenadas normalizadas del cuadro panorámico (0..1; y hacia abajo)
def zn(z):
    """z del mundo en el plano de la fachada → y normalizada del cuadro panorámico."""
    half = FRONT_Y * math.tan(math.radians(HFOV_DEG) / 2.0) * (PRES_H / PRES_W)
    return 0.5 - (z - CAM_POS[2]) / (2.0 * half)

def xn(x):
    half = FRONT_Y * math.tan(math.radians(HFOV_DEG) / 2.0)
    return 0.5 + (x - CAM_POS[0]) / (2.0 * half)

def tiers():
    """Niveles de zoom prerenderizados. M = píxeles de textura por píxel de presentación (1600×720) en el cuadro panorámico."""
    T = {}
    T["T0"] = dict(cx=0.5, cy=0.5, rw=1.0, rh=1.0, M=2.0, zoom_max=2.0, name="panorama")
    x0, x1, y0, y1 = xn(-14.0), xn(186.0), zn(138.0), zn(-4.0)
    T["T1"] = dict(cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, rw=x1 - x0, rh=y1 - y0, M=4.0, zoom_max=4.0, name="edificio")
    x0, x1, y0, y1 = xn(-14.0), xn(186.0), zn(112.0), zn(84.0)
    T["T2"] = dict(cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, rw=x1 - x0, rh=y1 - y0, M=8.0, zoom_max=8.0, name="azotea")
    x0, x1, y0, y1 = xn(35.0), xn(96.0), zn(58.0), zn(26.0)
    T["T3"] = dict(cx=(x0 + x1) / 2, cy=(y0 + y1) / 2, rw=x1 - x0, rh=y1 - y0, M=12.0, zoom_max=12.0, name="ventana")
    for t in T.values():
        t["px_w"] = int(round(t["rw"] * PRES_W * t["M"]))
        t["px_h"] = int(round(t["rh"] * PRES_H * t["M"]))
    return T

def hash01(*a):
    r = random.Random(hash(a) & 0xffffffff)
    return r.random()
