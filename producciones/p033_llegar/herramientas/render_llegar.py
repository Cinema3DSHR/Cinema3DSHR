"""Renderiza cuadros DESDE..HASTA (índices a 30 fps, 0-based) del BLEND «Llegar»: cámara según el plan, Cycles y acabado en numpy (brillo en luces, viñeta, grano, fundidos)
más la frase en el tercio inferior (lineas.json: [texto, inicio, fin]). Uso: python render_amanecer.py BLEND DESDE HASTA SALIDA   (env MUESTRAS)"""
import bpy, sys, os, json, math, time
import numpy as np
from PIL import Image, ImageFilter, ImageDraw, ImageFont
BL, A, B, SAL = sys.argv[-4], int(sys.argv[-3]), int(sys.argv[-2]), sys.argv[-1]
os.makedirs(SAL, exist_ok=True); AQUI = os.path.dirname(os.path.abspath(__file__)); DIR = os.path.dirname(os.path.abspath(BL))
bpy.ops.wm.open_mainfile(filepath=BL); sc = bpy.context.scene
if os.environ.get('MUESTRAS'): sc.cycles.samples = int(os.environ['MUESTRAS'])
plan = json.load(open(os.path.join(DIR, 'll.json')))['plan']; lineas = json.load(open(os.path.join(DIR, 'lineas.json')))
FUENTE = os.path.join(AQUI, 'DejaVuSans-Bold.ttf'); TOTAL = 40.0
def cam_de(t):
    for a, b, c, f in plan:
        if a <= t < b: return c
    return plan[-1][2]
def blur(img, r): return np.asarray(Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), dtype=np.float32) / 255.0
def texto(im, t):
    for s, a, b in lineas:
        ini = a - 0.15; fin = b + 0.9
        if ini <= t <= fin:
            k = max(0.0, min(1.0, (t - ini) / 0.45, (fin - t) / 0.5)); pil = Image.fromarray((np.clip(im, 0, 1) * 255).astype(np.uint8)).convert('RGBA')
            capa = Image.new('RGBA', pil.size, (0, 0, 0, 0)); d = ImageDraw.Draw(capa); tam = 40
            while True:
                f = ImageFont.truetype(FUENTE, tam); lineas_t = []; cur = ''
                for pal in s.split(' '):
                    prueba = (cur + ' ' + pal).strip()
                    if d.textlength(prueba, font=f) <= pil.size[0] * 0.84: cur = prueba
                    else: lineas_t.append(cur); cur = pal
                lineas_t.append(cur)
                if len(lineas_t) <= 2 or tam <= 28: break
                tam -= 2
            alto = len(lineas_t) * int(tam * 1.25); y = int(pil.size[1] * 0.82 - alto / 2)
            for l in lineas_t:
                x = (pil.size[0] - d.textlength(l, font=f)) / 2
                d.text((x + 1, y + 2), l, font=f, fill=(0, 0, 0, int(190 * k))); d.text((x, y), l, font=f, fill=(255, 244, 230, int(245 * k))); y += int(tam * 1.25)
            glow = capa.filter(ImageFilter.GaussianBlur(5)); pil = Image.alpha_composite(pil, glow); pil = Image.alpha_composite(pil, capa)
            return np.asarray(pil.convert('RGB'), dtype=np.float32) / 255.0
    return im
T = {}
for i in range(A, B + 1):
    t = i / 30.0; cam = bpy.data.objects[cam_de(t)]; sc.camera = cam
    fa = i * 0.8; sc.frame_set(int(math.floor(fa + 1e-6)), subframe=max(fa - math.floor(fa + 1e-6), 0.0))
    sc.render.filepath = f'{SAL}/crudo_{i:04d}.png'; t0 = time.time(); bpy.ops.render.render(write_still=True); T[i] = round(time.time() - t0, 1)
    im = np.asarray(Image.open(sc.render.filepath).convert('RGB'), dtype=np.float32) / 255.0; h, w = im.shape[:2]
    lum = im.max(axis=2); alto = np.clip((lum - 0.75) / 0.25, 0, 1)[..., None] * im
    glow = blur(alto, 4) * 0.55 + blur(alto, 14) * 0.6 + blur(alto, 38) * 0.45
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); vig = 1 - 0.30 * (((xx / w - 0.5) * 1.6) ** 2 + ((yy / h - 0.5) * 1.1) ** 2)[..., None]
    rng = np.random.default_rng(i); gr = rng.normal(0, 0.006, (h, w, 1)).astype(np.float32)
    u = min(max((t - 4.0) / 34.0, 0.0), 1.0); s = u * u * (3 - 2 * u); cal = np.array([1.03 - 0.06 * s, 1.0, 0.97 + 0.07 * s], dtype=np.float32)       # cálido del atardecer → más frío al bajar el sol
    x = (im * cal + glow * 0.85) * vig
    x = np.where(x > 0.62, 0.62 + 0.38 * (1 - np.exp(-(x - 0.62) / 0.38)), x)
    x = np.clip(x + gr, 0, 1); x = texto(x, t)
    marca = Image.fromarray((np.clip(x, 0, 1) * 255).astype(np.uint8)).convert('RGBA'); cp = Image.new('RGBA', marca.size, (0, 0, 0, 0)); dm = ImageDraw.Draw(cp); fm = ImageFont.truetype(FUENTE, 16)
    dm.text(((marca.size[0] - dm.textlength('C3DSHR', font=fm)) / 2, marca.size[1] - 40), 'C3DSHR', font=fm, fill=(255, 255, 255, 110)); x = np.asarray(Image.alpha_composite(marca, cp).convert('RGB'), dtype=np.float32) / 255.0
    fade = min(1.0, t / 1.4) * min(1.0, max(0.0, (TOTAL - t) / 1.6)) if t < TOTAL else 0.0; x = x * max(fade, 0.0)
    Image.fromarray((np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)).save(f'{SAL}/f_{i:04d}.png'); os.remove(sc.render.filepath)
json.dump(T, open(f'{SAL}/tiempos_{A:04d}_{B:04d}.json', 'w')); import platform
json.dump({'cuadros': B - A + 1, 'render_s': list(T.values()), 'cpus': os.cpu_count(), 'maquina': platform.processor() or platform.machine()}, open(f'{SAL}/informe_{A:04d}_{B:04d}.json', 'w')); print('LISTO', T)
