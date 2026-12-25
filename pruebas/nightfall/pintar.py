"""NIGHTFALL LAB · carteles, pantallas y lomos de carpetas (dibujados acá, sin marcas reales). Uso: python3 pintar.py <carpeta>"""
import os, random, sys
from PIL import Image, ImageDraw, ImageFont
D = sys.argv[1]; os.makedirs(D, exist_ok=True); R = random.Random(7)
def F(t): return ImageFont.load_default(size=t)
def nueva(w, h, c): i = Image.new("RGB", (w, h), c); return i, ImageDraw.Draw(i)
def guarda(i, n): i.save(os.path.join(D, "p_" + n + ".png"))
def centro(d, xy, t, tam, c): d.text(xy, t, fill=c, font=F(tam), anchor="mm")
i, d = nueva(512, 300, (14, 24, 38)); d.rectangle((0, 0, 512, 24), fill=(32, 60, 88)); d.rectangle((0, 24, 110, 300), fill=(20, 34, 52))          # pantalla: planilla y gráfico
for k in range(9): d.rectangle((12, 40 + k * 27, 90 - R.randint(0, 40), 50 + k * 27), fill=(70, 104, 134))
for k in range(12): h = R.randint(20, 110); d.rectangle((130 + k * 30, 170 - h, 150 + k * 30, 170), fill=(74, 160, 190) if k % 4 else (230, 170, 80))
for k in range(5):
    for j in range(6): d.rectangle((130 + j * 62, 190 + k * 20, 130 + j * 62 + R.randint(20, 52), 199 + k * 20), fill=(120, 146, 166))
guarda(i, "pantalla")
i, d = nueva(512, 300, (10, 14, 20)); centro(d, (256, 130), "NIGHTFALL", 44, (110, 150, 176)); centro(d, (256, 180), "SESIÓN BLOQUEADA", 20, (90, 116, 134)); guarda(i, "bloqueada")
i, d = nueva(512, 190, (28, 30, 34))
for f in range(5):
    for c in range(17): x = 10 + c * 29; y = 10 + f * 35; d.rounded_rectangle((x, y, x + 25, y + 30), 4, fill=(52, 55, 60))
guarda(i, "teclado")
i, d = nueva(512, 200, (16, 120, 70)); centro(d, (300, 100), "SALIDA", 92, (235, 250, 240)); d.polygon([(30, 100), (90, 45), (90, 80), (125, 80), (125, 120), (90, 120), (90, 155)], fill=(235, 250, 240)); guarda(i, "salida")
for n, a, b in (("oficina", "712", "ADMINISTRACIÓN"), ("archivo", "715", "ARCHIVO")): i, d = nueva(384, 256, (38, 44, 50)); d.text((28, 26), a, fill=(240, 240, 236), font=F(118)); d.text((30, 186), b, fill=(222, 164, 74), font=F(34)); guarda(i, n)
i, d = nueva(1024, 512, (240, 241, 238)); d.line((90, 400, 90, 80), fill=(40, 60, 120), width=5); d.line((90, 400, 520, 400), fill=(40, 60, 120), width=5)          # pizarra
p = [(90 + k * 60, 380 - k * 32 - R.randint(0, 50)) for k in range(8)]; d.line(p, fill=(190, 50, 40), width=6)
for k in range(6): d.line((600, 110 + k * 52, 600 + R.randint(180, 360), 108 + k * 52 + R.randint(-3, 3)), fill=(50, 60, 70), width=5)
d.ellipse((585, 330, 930, 460), outline=(30, 120, 70), width=5); guarda(i, "pizarra")
i, d = nueva(1024, 320, (30, 28, 26)); x = 4                                          # lomos de carpetas
while x < 1010:
    w = R.choice([44, 52, 60]); c = R.choice([(34, 52, 84), (120, 34, 30), (46, 70, 54), (60, 62, 66), (28, 30, 34), (150, 120, 60)]); h = R.randint(0, 26); d.rectangle((x, h, x + w - 3, 320), fill=c); d.rectangle((x + 8, h + 40, x + w - 11, h + 130), fill=(226, 224, 214))
    for k in range(3): d.line((x + 12, h + 58 + k * 22, x + w - 16, h + 58 + k * 22), fill=(70, 70, 74), width=3)
    d.ellipse((x + w / 2 - 9, 250, x + w / 2 + 7, 266), fill=(176, 178, 180)); x += w
guarda(i, "carpetas")
i, d = nueva(512, 768, (24, 28, 32)); d.text((40, 40), "PISO 7", fill=(240, 240, 236), font=F(84)); y = 180                    # directorio del hall
for a, b in (("712", "Administración"), ("713", "Reuniones"), ("715", "Archivo"), ("716", "Sala de control"), ("718", "Dirección"), ("720", "Servicios")): d.text((40, y), a, fill=(222, 164, 74), font=F(44)); d.text((150, y), b, fill=(214, 218, 220), font=F(40)); y += 88
guarda(i, "directorio")
i, d = nueva(256, 128, (12, 14, 16)); centro(d, (150, 64), "7", 90, (255, 120, 60)); d.polygon([(40, 80), (90, 80), (65, 40)], fill=(255, 120, 60)); guarda(i, "ascensor")
i, d = nueva(512, 384, (196, 188, 172))                                                # cuadro abstracto
for k in range(7): x = R.randint(0, 400); y = R.randint(0, 280); d.rectangle((x, y, x + R.randint(60, 220), y + R.randint(40, 160)), fill=R.choice([(44, 72, 88), (190, 120, 60), (88, 60, 50), (226, 220, 206), (110, 130, 120)]))
guarda(i, "cuadro")
i, d = nueva(256, 256, (238, 238, 234)); d.ellipse((6, 6, 250, 250), outline=(40, 42, 46), width=10)          # reloj
import math
for k in range(12): a = math.radians(k * 30); d.line((128 + 92 * math.sin(a), 128 - 92 * math.cos(a), 128 + 106 * math.sin(a), 128 - 106 * math.cos(a)), fill=(30, 30, 34), width=6)
d.line((128, 128, 78, 100), fill=(30, 30, 34), width=9); d.line((128, 128, 150, 44), fill=(30, 30, 34), width=6); guarda(i, "reloj")
i, d = nueva(256, 340, (236, 234, 226))
for k in range(12): d.line((24, 30 + k * 24, 24 + R.randint(120, 208), 30 + k * 24), fill=(110, 112, 118), width=4)
guarda(i, "hoja"); i, d = nueva(256, 256, (168, 22, 18)); d.rounded_rectangle((92, 90, 164, 236), 18, fill=(240, 236, 230)); d.rectangle((112, 60, 144, 92), fill=(240, 236, 230)); d.line((128, 62, 196, 40), fill=(240, 236, 230), width=12); d.arc((40, 60, 130, 200), 180, 300, fill=(240, 236, 230), width=10); guarda(i, "matafuego"); print("LISTO pintar")
