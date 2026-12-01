"""Sonido de Hill climb: cada auto con SU motor (capas de Dream Racing mezcladas según las rpm de la simulación, con voz propia: cilindrada, tono, brillo, petardeos), el auto-cámara
suena adentro (más fuerte y grave) y los 3 del grupo a distancia (más apagados, en estéreo); rodado, viento y petardeos sincronizados con las llamas (eventos_escape.py); música lenta.
Uso: python audio_colina.py COLINA.json SALIDA.wav"""
import sys, json, wave, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from eventos_escape import eventos
J, SAL = sys.argv[1], sys.argv[2]
SM = '/home/user/Rally-Sim-movile/godot/game/audio/samples/'; FS = 44100
D = json.load(open(J)); NF = D['cuadros']; DUR = (NF - 1) / D['fps']; N = int(DUR * FS); t = np.arange(N) / FS
def leer(n):
    w = wave.open(SM + n + '.wav'); x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768.0
    if w.getframerate() != FS: x = np.interp(np.arange(int(len(x) * FS / w.getframerate())) / FS * w.getframerate(), np.arange(len(x)), x).astype(np.float32)
    return x
def curva(v, suave=0.0):
    v = np.asarray(v, dtype=np.float64); x = np.interp(t, np.arange(len(v)) / D['fps'], v)
    if suave > 0: k = max(int(suave * FS), 1); x = np.convolve(x, np.ones(k) / k, mode='same')
    return x
REFS = np.array([32.0, 55.0, 95.0, 160.0, 270.0, 450.0, 750.0]); ON = [leer('eng_on%d' % i) for i in range(7)]; OFF = [leer('eng_off%d' % i) for i in range(7)]
def motor(rpm, gas, cil, tono, opaco):
    F = np.clip(curva(rpm, 0.02) / 60.0 * cil / 2.0 * tono, 20, 1100); g = np.clip(curva(gas, 0.05), 0, 1)
    pos = np.clip(np.interp(np.log(F), np.log(REFS), np.arange(7)), 0, 6 - 1e-6); i0 = np.floor(pos).astype(int); fr = pos - i0; out = np.zeros(N)
    for k in range(7):
        w = np.where(i0 == k, 1 - fr, 0.0) + np.where(i0 + 1 == k, fr, 0.0)
        if not np.any(w > 0): continue
        fase = np.cumsum(F / REFS[k]); n = len(ON[k]); idx = fase % n; ii = idx.astype(int); ff = idx - ii
        a = ON[k][ii] * (1 - ff) + ON[k][(ii + 1) % n] * ff; b = OFF[k][ii] * (1 - ff) + OFF[k][(ii + 1) % n] * ff
        out += w * ((0.30 + 0.70 * g) * a + (1 - g) * 0.85 * b)
    out = out * (0.45 + 0.55 * np.clip(curva(rpm, 0.02) / 8000.0, 0, 1))
    if opaco > 1: out = np.convolve(out, np.ones(opaco) / opaco, mode='same')                 # motor más oscuro (a distancia o de carácter grave)
    return out
def pulso(sample, tiempos, ganancias):
    o = np.zeros(N)
    for tt, g in zip(tiempos, ganancias):
        i = int(tt * FS)
        if i < N: m = min(len(sample), N - i); o[i:i + m] += sample[:m] * g
    return o
# voz propia de cada auto (como VOICE/TURBO_SND de Dream Racing): cilindros, tono, opacidad, volumen, petardeos
VOZ = {'L1': dict(cil=8, tono=1.10, op=1, vol=0.32, pet=1.0, sem=3), 'L2': dict(cil=12, tono=1.00, op=1, vol=0.30, pet=0.8, sem=5), 'L3': dict(cil=6, tono=0.92, op=3, vol=0.32, pet=0.7, sem=7),
       'L4': dict(cil=10, tono=1.18, op=1, vol=0.30, pet=0.9, sem=11), 'L5': dict(cil=6, tono=1.06, op=2, vol=0.30, pet=0.8, sem=13), 'CH': dict(cil=8, tono=0.78, op=1, vol=0.34, pet=0.7, sem=9)}
INT = {'L1': dict(op=6, vol=0.95), 'CH': dict(op=5, vol=1.0)}        # voz de adentro (más grave y fuerte) del auto donde está la cámara
PL = D['plan']; F = {c['id']: c['datos'] for c in D['flota']}
def mascara(listener):
    m = np.zeros(N)
    for a, b_, cam in PL:
        if (cam == 'capot') == (listener == 'CH'): m[int(a * FS):min(int(b_ * FS), N)] = 1.0
    k = int(0.18 * FS); return np.convolve(m, np.ones(k) / k, mode='same')
MK = {'CH': mascara('CH'), 'L1': mascara('L1')}
sL = MK['CH'] * curva(F['CH']['s'], 0.05) + MK['L1'] * curva(F['L1']['s'], 0.05); latL = MK['CH'] * curva(F['CH']['lat'], 0.05) + MK['L1'] * curva(F['L1']['lat'], 0.05)
dirL = MK['CH'] - MK['L1']                                                   # +1 mirando hacia adelante, −1 mirando hacia atrás (se invierten izquierda y derecha)
L = np.zeros(N); R = np.zeros(N); bk = leer('backfire'); pp = leer('pop'); fl = leer('flutter_mid'); ntot = 0
def ruido_cam(d, mk):
    vel = curva(d['vel'], 0.05); rod = np.resize(leer('roll'), N) * np.clip(vel / 60.0, 0, 1.2) ** 1.4 * 0.45
    ru = np.random.default_rng(3).normal(0, 1, N); k = int(0.0012 * FS); viento = np.convolve(ru, np.ones(k) / k, mode='same') * (np.clip(vel / 70.0, 0, 1.2) ** 2) * 0.22
    golpe = np.clip(curva(d['golpe'], 0.01), 0, 1) ** 1.5 * np.convolve(np.random.default_rng(10).normal(0, 1, N), np.ones(int(FS / 90)) / int(FS / 90), mode='same') * 0.5
    fren = np.clip(curva(d['freno'], 0.03), 0, 1) * np.clip((vel - 25) / 40.0, 0, 1) * np.convolve(np.random.default_rng(12).normal(0, 1, N), np.ones(20) / 20, mode='same') * 0.10
    return (rod + viento + golpe + fren) * mk
for c in D['flota']:
    i = c['id']; v = VOZ[i]; d = c['datos']; me = motor(d['rpm'], d['gas'], v['cil'], v['tono'], v['op']) * v['vol']
    evs = eventos(d, D['fps'], v['sem'], 1.0 if v['pet'] > 0 else 0.0); ntot += len(evs)
    pet = pulso(bk, [e[0] for e in evs], [0.55 * v['pet'] * e[1] for e in evs]) + pulso(fl, [e[0] + 0.05 for e in evs], [0.25 * v['pet']] * len(evs))
    for e in evs:
        if e[1] < 0.6: pet += pulso(pp, [e[0] + 0.02], [0.45 * v['pet']])
    ext = me + pet * 0.5
    dist = np.abs(curva(d['s'], 0.05) - sL); g_ext = 0.62 / (1.0 + dist / 11.0); pan = np.clip((curva(d['lat'], 0.05) - latL) / 4.5, -1, 1) * dirL
    if i in MK:
        mi = motor(d['rpm'], d['gas'], v['cil'], v['tono'], INT[i]['op']) * INT[i]['vol']; propio = mi + pet * 0.3
        s = MK[i] * propio + (1 - MK[i]) * ext * g_ext; pan = pan * (1 - MK[i])
    else: s = ext * g_ext
    a = (1 - pan) / 2 + 0.25; b2 = (1 + pan) / 2 + 0.25; L += s * a; R += s * b2
    if i in MK: ex = ruido_cam(d, MK[i]); L += ex; R += ex
# música lenta (pad Am–F–C–G + arpegio + reverb)
def nota(f, d, att=2.0, rel=3.0):
    n = int(d * FS); tt = np.arange(n) / FS; env = np.minimum(tt / att, 1.0) * np.minimum((d - tt) / rel, 1.0).clip(0, 1); y = np.zeros(n)
    for dt_ in (-0.0035, 0.0, 0.0035):
        for h in range(1, 9): y += np.sin(2 * np.pi * f * (1 + dt_) * h * tt + h) / (h ** 1.6)
    return y * env
mus = np.zeros(N); acordes = [(110.0, 130.8, 164.8), (87.3, 110.0, 130.8), (130.8, 164.8, 196.0), (98.0, 123.5, 146.8)]; paso = 8.0
for c_ in range(int(np.ceil(DUR / paso)) + 1):
    for f in acordes[c_ % 4]:
        y = nota(f, paso + 3.0); i = int(c_ * paso * FS); m = min(len(y), N - i)
        if m > 0: mus[i:i + m] += y[:m] * 0.07
    for q in range(8):
        f = acordes[c_ % 4][q % 3] * 2 * (2 if q % 4 == 3 else 1); n = int(2.2 * FS); tt = np.arange(n) / FS; y = np.sin(2 * np.pi * f * tt) * np.exp(-tt * 2.2) * 0.05 + np.sin(2 * np.pi * f * 2 * tt) * np.exp(-tt * 3.5) * 0.02
        i = int((c_ * paso + q * 1.0 + 0.5) * FS); m = min(len(y), N - i)
        if m > 0: mus[i:i + m] += y[:m]
ir = np.exp(-np.arange(int(2.6 * FS)) / (0.9 * FS)) * np.random.default_rng(2).normal(0, 1, int(2.6 * FS)); ir /= np.abs(ir).sum()
M = np.fft.irfft(np.fft.rfft(mus, N + len(ir)) * np.fft.rfft(ir, N + len(ir)))[:N]; mus = (0.45 * mus + 1.6 * M) * np.minimum(t / 3.0, 1.0) * np.minimum((DUR - t) / 4.0, 1.0)
def norm(x, pico): return x * (pico / max(np.abs(x).max(), 1e-9))
pico = max(np.abs(L).max(), np.abs(R).max()); L = L / pico * 0.62; R = R / pico * 0.62; mus = norm(mus, 0.16)
L = np.tanh((L + mus) * 1.15) * 0.92; R = np.tanh((R + mus) * 1.15) * 0.92
y = np.clip(np.round(np.stack([L, R], 1) * 32767), -32768, 32767).astype('<i2')
with wave.open(SAL, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(FS); w.writeframes(y.tobytes())
print('AUDIO', SAL, round(DUR, 1), 's  petardeos totales', ntot, ' pico', float(max(np.abs(L).max(), np.abs(R).max())))
