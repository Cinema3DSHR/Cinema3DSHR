"""Sonido de la noche: motores por capas (las 7 grabaciones sintetizadas de Dream Racing, mezcladas según las rpm reales de la simulación y la carga),
rodado, viento, chillido de gomas, golpes de piano, crepitar y petardeos al soltar, y una música lenta sintetizada (pad + arpegio con reverb).
Uso: python audio_noche.py NOCHE.json SALIDA.wav [SEMILLA]"""
import sys, json, wave, os
import numpy as np
J, SAL = sys.argv[1], sys.argv[2]
SM = '/home/user/Rally-Sim-movile/godot/game/audio/samples/'; FS = 44100
D = json.load(open(J)); NF = D['cuadros']; DUR = (NF - 1) / D['fps']; N = int(DUR * FS); t = np.arange(N) / FS
def leer(n):
    w = wave.open(SM + n + '.wav'); x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768.0
    if w.getframerate() != FS: x = np.interp(np.arange(int(len(x) * FS / w.getframerate())) / FS * w.getframerate(), np.arange(len(x)), x).astype(np.float32)
    return x
def curva(v, suave=0.0):                                       # serie por cuadro → por muestra
    v = np.asarray(v, dtype=np.float64); x = np.interp(t, np.arange(len(v)) / D['fps'], v)
    if suave > 0:
        k = int(suave * FS); ker = np.ones(k) / k; x = np.convolve(x, ker, mode='same')
    return x
REFS = np.array([32.0, 55.0, 95.0, 160.0, 270.0, 450.0, 750.0]); ON = [leer('eng_on%d' % i) for i in range(7)]; OFF = [leer('eng_off%d' % i) for i in range(7)]
def motor(rpm, gas, cil):
    F = np.clip(curva(rpm, 0.02) / 60.0 * cil / 2.0, 20, 1000); g = np.clip(curva(gas, 0.05), 0, 1)
    pos = np.clip(np.interp(np.log(F), np.log(REFS), np.arange(7)), 0, 6 - 1e-6); i0 = np.floor(pos).astype(int); fr = pos - i0
    out = np.zeros(N, dtype=np.float64)
    for k in range(7):
        w = np.where(i0 == k, 1 - fr, 0.0) + np.where(i0 + 1 == k, fr, 0.0)
        if not np.any(w > 0): continue
        fase = np.cumsum(F / REFS[k]); n = len(ON[k]); idx = fase % n; ii = idx.astype(int); ff = idx - ii
        a = ON[k][ii] * (1 - ff) + ON[k][(ii + 1) % n] * ff; b = OFF[k][ii] * (1 - ff) + OFF[k][(ii + 1) % n] * ff
        out += w * ((0.30 + 0.70 * g) * a + (1 - g) * 0.85 * b)
    return out * (0.45 + 0.55 * np.clip(curva(rpm, 0.02) / 8000.0, 0, 1))
def bucle(x, vel, ganancia, desfase=0):                         # ruido de fondo en bucle con volumen según la velocidad
    n = len(x); y = np.resize(np.roll(x, desfase), N); return y * ganancia
def pulso(sample, tiempos, ganancias):
    o = np.zeros(N)
    for tt, g in zip(tiempos, ganancias):
        i = int(tt * FS)
        if i < N: m = min(len(sample), N - i); o[i:i + m] += sample[:m] * g
    return o
L, S = D['lider'], D['seguidor']
mot_l = motor(L['rpm'], L['gas'], 12) * 0.22; mot_s = motor(S['rpm'], S['gas'], 6) * 0.95
vel = curva(S['vel'], 0.05); velL = curva(L['vel'], 0.05)
rod = bucle(leer('roll'), vel, 1.0) * np.clip(vel / 70.0, 0, 1.2) ** 1.4 * 0.5
ru = np.random.default_rng(3).normal(0, 1, N); k = int(0.0012 * FS); viento = np.convolve(ru, np.ones(k) / k, mode='same') * (np.clip(vel / 80.0, 0, 1.2) ** 2) * 0.25
desl = np.clip(curva(S['deslizamiento'], 0.04), 0, 1)
ch = np.random.default_rng(5).normal(0, 1, N); fch = 1600 + 600 * np.sin(2 * np.pi * 7 * t); chill = np.sin(np.cumsum(2 * np.pi * fch / FS)) * 0.5 * (np.convolve(ch, np.ones(8) / 8, mode='same') * 0.6 + 0.4) * desl ** 2 * 0.22
pia = np.clip(curva(S['piano'], 0.03), 0, 1); rum = np.convolve(np.random.default_rng(9).normal(0, 1, N), np.ones(int(FS / 140)) / int(FS / 140), mode='same') * pia * np.clip(vel / 60.0, 0, 1) * 0.9 * (1 + 0.6 * np.sin(2 * np.pi * 38 * t))
golpe = np.clip(curva(S['golpe'], 0.01), 0, 1) ** 1.5 * np.convolve(np.random.default_rng(10).normal(0, 1, N), np.ones(int(FS / 90)) / int(FS / 90), mode='same') * 0.8
# crepitar y petardeos: cuando el líder suelta el acelerador a muchas vueltas
gl = np.array(L['gas']); rp = np.array(L['rpm']); tiempos = []; gan = []
ult = -99
for i in range(8, len(gl)):
    if max(gl[i - 8:i]) > 0.3 and gl[i] < 0.12 and rp[i] > 5000 and i - ult > 25: tiempos.append(i / D['fps']); gan.append(0.5); ult = i
bk = leer('backfire'); pp = leer('pop'); fl = leer('flutter_mid'); rng = np.random.default_rng(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
pet = pulso(bk, tiempos, gan) + pulso(fl, [x + 0.05 for x in tiempos], [0.4] * len(tiempos))
for tt in tiempos:
    for j in range(int(rng.integers(2, 6))): pet += pulso(pp, [tt + 0.15 + rng.random() * 0.8], [0.3 * rng.random() + 0.1])
ov = leer('overrun'); ovl = np.resize(ov, N) * np.clip(curva([1.0 if x < 0.08 and r > 4500 else 0.0 for x, r in zip(L['gas'], L['rpm'])], 0.15), 0, 1) * 0.35
fren = np.clip(curva(S['freno'], 0.03), 0, 1) * np.clip((vel - 25) / 40.0, 0, 1) * np.convolve(np.random.default_rng(12).normal(0, 1, N), np.ones(20) / 20, mode='same') * 0.12
efectos = mot_s + mot_l + rod + viento + chill + rum + golpe + pet + ovl + fren
# música: pad lento (Am–F–C–G) + arpegio suave + reverb
def nota(f, d, att=2.0, rel=3.0):
    n = int(d * FS); tt = np.arange(n) / FS; env = np.minimum(tt / att, 1.0) * np.minimum((d - tt) / rel, 1.0).clip(0, 1); y = np.zeros(n)
    for dt_ in (-0.0035, 0.0, 0.0035):
        for h in range(1, 9): y += np.sin(2 * np.pi * f * (1 + dt_) * h * tt + h) / (h ** 1.6)
    return y * env
mus = np.zeros(N); acordes = [(110.0, 130.8, 164.8), (87.3, 110.0, 130.8), (130.8, 164.8, 196.0), (98.0, 123.5, 146.8)]; paso = 8.0
for c in range(int(np.ceil(DUR / paso)) + 1):
    for f in acordes[c % 4]:
        y = nota(f, paso + 3.0); i = int(c * paso * FS); m = min(len(y), N - i)
        if m > 0: mus[i:i + m] += y[:m] * 0.07
    y = nota(acordes[c % 4][0] / 2, paso + 2.0, 1.0, 2.0) * 0.12; i = int(c * paso * FS); m = min(len(y), N - i)
    if m > 0: mus[i:i + m] += np.sin(np.cumsum(np.zeros(m)) + 0)[:m] * 0 + y[:m] * 0
    for q in range(8):                                        # arpegio: una nota cada 1 s con eco
        f = acordes[c % 4][q % 3] * 2 * (2 if q % 4 == 3 else 1); n = int(2.2 * FS); tt = np.arange(n) / FS; y = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 2.2) * 0.05 + np.sin(2 * np.pi * f * 2 * tt) * np.exp(-tt * 3.5) * 0.02
        i = int((c * paso + q * 1.0 + 0.5) * FS); m = min(len(y), N - i)
        if m > 0: mus[i:i + m] += y[:m]
ir = np.exp(-np.arange(int(2.6 * FS)) / (0.9 * FS)) * np.random.default_rng(2).normal(0, 1, int(2.6 * FS)); ir /= np.abs(ir).sum()
M = np.fft.irfft(np.fft.rfft(mus, N + len(ir)) * np.fft.rfft(ir, N + len(ir)))[:N]; mus = 0.45 * mus + 1.6 * M
mus *= np.minimum(t / 3.0, 1.0) * np.minimum((DUR - t) / 4.0, 1.0)
def norm(x, pico): return x * (pico / max(np.abs(x).max(), 1e-9))
mix = norm(efectos, 0.62) + norm(mus, 0.17)
mix = np.tanh(mix * 1.15) * 0.92
st = np.stack([mix, np.roll(mix, 14) * 0.98], axis=1)
y = np.clip(np.round(st * 32767), -32768, 32767).astype('<i2')
with wave.open(SAL, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(FS); w.writeframes(y.tobytes())
print('AUDIO', SAL, round(DUR, 1), 's  pico', float(np.abs(mix).max()), ' rms efectos', float(np.sqrt((efectos ** 2).mean())), ' petardeos', len(tiempos))
