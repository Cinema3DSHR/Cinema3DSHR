"""Renderiza los cuadros DESDE..HASTA (0-based, 30 fps) del BLEND de p034: Cycles + acabado en numpy (brillo en luces, viñeta, grano, tono crepuscular, marca C3DSHR, fundidos).
Sin texto sobre la imagen (el dueño agrega la música y lo que quiera al subir). Uso: python render_parrilla.py BLEND DESDE HASTA SALIDA   (env MUESTRAS)"""
import bpy, sys, os, json, time, platform
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont
BL, A, B, SAL = sys.argv[-4], int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]
os.makedirs(SAL, exist_ok=True); AQUI = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene
if os.environ.get('MUESTRAS'): sc.cycles.samples = int(os.environ['MUESTRAS'])
NF = sc.frame_end; TOTAL = NF / 30.0; FUENTE = os.path.join(AQUI, 'DejaVuSans-Bold.ttf')
def blur(img, r): return np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), dtype=np.float32) / 255.0
T = {}
for i in range(A, B + 1):
    t = i / 30.0; sc.frame_set(i + 1)
    sc.render.filepath = f'{SAL}/crudo_{i:04d}.png'; t0 = time.time(); bpy.ops.render.render(write_still=True); T[i] = round(time.time() - t0, 1)
    im = np.asarray(Image.open(sc.render.filepath).convert('RGB'), dtype=np.float32) / 255.0; h, w = im.shape[:2]
    lum = im.max(axis=2); alto = np.clip((lum - 0.70) / 0.30, 0, 1)[..., None] * im
    glow = blur(alto, 4) * 0.55 + blur(alto, 14) * 0.65 + blur(alto, 40) * 0.5
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); vig = 1 - 0.34 * (((xx / w - 0.5) * 1.6) ** 2 + ((yy / h - 0.5) * 1.1) ** 2)[..., None]
    rng = np.random.default_rng(i); gr = rng.normal(0, 0.006, (h, w, 1)).astype(np.float32)
    x = (im + glow * 0.9) * vig
    sh = np.clip(1 - lum, 0, 1)[..., None]; x = x * (1 + sh * np.array([-0.04, -0.01, 0.06], dtype=np.float32))           # sombras apenas frías, luces cálidas
    x = x * np.array([1.04, 1.0, 0.97], dtype=np.float32)
    x = np.where(x > 0.62, 0.62 + 0.38 * (1 - np.exp(-(x - 0.62) / 0.38)), x); x = np.clip(x + gr, 0, 1)
    marca = Image.fromarray((x * 255).astype(np.uint8)).convert('RGBA'); cp = Image.new('RGBA', marca.size, (0, 0, 0, 0)); dm = ImageDraw.Draw(cp); fm = ImageFont.truetype(FUENTE, 16)
    dm.text(((marca.size[0] - dm.textlength('C3DSHR', font=fm)) / 2, marca.size[1] - 40), 'C3DSHR', font=fm, fill=(255, 255, 255, 110)); x = np.asarray(Image.alpha_composite(marca, cp).convert('RGB'), dtype=np.float32) / 255.0
    fade = min(1.0, t / 0.5) * min(1.0, max(0.0, (TOTAL - t) / 0.7)) if t < TOTAL else 0.0
    Image.fromarray((np.clip(x * max(fade, 0.0), 0, 1) * 255 + 0.5).astype(np.uint8)).save(f'{SAL}/f_{i:04d}.png'); os.remove(sc.render.filepath)
json.dump(T, open(f'{SAL}/tiempos_{A:04d}_{B:04d}.json', 'w'))
json.dump({'cuadros': B - A + 1, 'render_s': list(T.values()), 'cpus': os.cpu_count(), 'maquina': platform.processor() or platform.machine()}, open(f'{SAL}/informe_{A:04d}_{B:04d}.json', 'w')); print('LISTO', T)
