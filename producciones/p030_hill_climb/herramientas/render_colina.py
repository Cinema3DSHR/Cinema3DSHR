"""Renderiza cuadros DESDE..HASTA (índices de salida a 30 fps, 0-based) del BLEND de Hill climb: elige la cámara según el plan, renderiza con Cycles y aplica el
acabado (brillo/halo en luces, viñeta, grano fino) en numpy. Uso: python render_noche.py BLEND DESDE HASTA SALIDA   (env MUESTRAS)"""
import bpy, sys, os, json, math, time
import numpy as np
from PIL import Image, ImageFilter
BL, A, B, SAL = sys.argv[-4], int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]
os.makedirs(SAL, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene
if os.environ.get('MUESTRAS'): sc.cycles.samples = int(os.environ['MUESTRAS'])
plan = json.load(open(os.path.join(os.path.dirname(BL), 'colina.json')))['plan'] if os.path.exists(os.path.join(os.path.dirname(BL), 'colina.json')) else json.load(open(os.environ['NOCHE_JSON']))['plan']
def cam_de(t):
    for a, b, c in plan:
        if a <= t < b: return c
    return plan[-1][2]
def blur(img, r): return np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), dtype=np.float32) / 255.0
T = {}
for i in range(A, B + 1):
    t = i / 30.0; nomc = cam_de(t); cam = bpy.data.objects['Cam_' + nomc]; sc.camera = cam
    fa = i * 0.8; sc.frame_set(int(math.floor(fa + 1e-6)), subframe=max(fa - math.floor(fa + 1e-6), 0.0))
    sc.render.filepath = f'{SAL}/crudo_{i:04d}.png'; t0 = time.time(); bpy.ops.render.render(write_still=True); T[i] = round(time.time() - t0, 1)
    im = np.asarray(Image.open(sc.render.filepath).convert('RGB'), dtype=np.float32) / 255.0; h, w = im.shape[:2]
    lum = im.max(axis=2); alto = np.clip((lum - 0.80) / 0.2, 0, 1)[..., None] * im
    glow = blur(alto, 5) * 0.9 + blur(alto, 16) * 0.8 + blur(alto, 40) * 0.5
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); vig = 1 - 0.28 * (((xx / w - 0.5) * 1.6) ** 2 + ((yy / h - 0.5) * 1.1) ** 2)[..., None]
    rng = np.random.default_rng(i); gr = rng.normal(0, 0.006, (h, w, 1)).astype(np.float32)
    cal = np.array([1.06, 1.0, 0.90], dtype=np.float32)                                                      # calidez de atardecer
    x = (im * 1.0 * cal + glow * cal) * vig
    x = np.where(x > 0.55, 0.55 + (1 - 0.55) * (1 - np.exp(-(x - 0.55) / (1 - 0.55))), x)          # hombro suave: las luces cercanas no se queman a blanco plano
    out = np.clip(x + gr, 0, 1)
    Image.fromarray((out * 255 + 0.5).astype(np.uint8)).save(f'{SAL}/f_{i:04d}.png'); os.remove(sc.render.filepath)
json.dump(T, open(f'{SAL}/tiempos_{A:04d}_{B:04d}.json', 'w')); import platform, os as _os
json.dump({'cuadros': B - A + 1, 'render_s': list(T.values()), 'cpus': _os.cpu_count(), 'maquina': platform.processor() or platform.machine()}, open(f'{SAL}/informe_{A:04d}_{B:04d}.json', 'w')); print('LISTO', T)
