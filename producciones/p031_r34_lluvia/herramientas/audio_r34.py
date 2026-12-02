"""Audio de «Lo que nadie ve» (30 s): voz de ElevenLabs (reverb corta) + lluvia + ciudad lejana + ralentí del R34 con tres acelerones (sincronizados con el humo) + silbidos en los cortes.
La música la pone el dueño al subir (por eso la mezcla deja la voz al frente). Uso: python audio_r34.py VOZ.mp3 SALIDA.wav"""
import sys, subprocess, wave, os
import numpy as np
FS = 44100; DUR = 30.0; N = int(DUR * FS); t = np.arange(N) / FS; rng = np.random.default_rng(7)
SM = '/home/user/Rally-Sim-movile/godot/game/audio/samples/'
def leer(n):
    w = wave.open(SM + n + '.wav'); x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768.0
    if w.getframerate() != FS: x = np.interp(np.arange(int(len(x) * FS / w.getframerate())) / FS * w.getframerate(), np.arange(len(x)), x).astype(np.float32)
    return x
def voz(ruta):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', ruta, '-f', 's16le', '-ac', '1', '-ar', str(FS), '-'], capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype='<i2').astype(np.float64) / 32768.0
def banda(x, f0, f1):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / FS); X[(f < f0) | (f > f1)] = 0; return np.fft.irfft(X, len(x))
# voz con reverb corta, a partir de los 3,0 s
v = voz(sys.argv[1]); v = v / max(np.abs(v).max(), 1e-9) * 0.78; ir = np.exp(-np.arange(int(1.3 * FS)) / (0.28 * FS)) * rng.normal(0, 1, int(1.3 * FS)); ir /= np.abs(ir).sum()
seco = np.zeros(N); i0 = int(3.0 * FS); m = min(len(v), N - i0); seco[i0:i0 + m] = v[:m]
mojada = np.fft.irfft(np.fft.rfft(seco, N + len(ir)) * np.fft.rfft(ir, N + len(ir)))[:N]; vozf = seco * 0.88 + mojada * 1.6
# lluvia (siseo agudo con leve oleaje) y ciudad lejana (graves)
lluvia = banda(rng.normal(0, 1, N), 1800, 9500); lluvia = lluvia / np.abs(lluvia).max() * 0.20 * (0.85 + 0.15 * np.sin(2 * np.pi * t / 7.0))
gotas = np.zeros(N)
for k in rng.integers(0, N - 400, 900): gotas[k:k + 300] += rng.normal(0, 1, 300) * np.exp(-np.arange(300) / 40.0) * rng.uniform(0.02, 0.09)
ciudad = banda(rng.normal(0, 1, N), 40, 180); ciudad = ciudad / np.abs(ciudad).max() * 0.10
# motor en ralentí con tres acelerones (5,0 s · 11,6 s · 20,8 s)
REFS = np.array([32.0, 55.0, 95.0, 160.0, 270.0, 450.0, 750.0]); ON = [leer('eng_on%d' % i) for i in range(7)]; OFF = [leer('eng_off%d' % i) for i in range(7)]
rpm = np.full(N, 950.0); gas = np.full(N, 0.12)
for t0, pico, d in ((5.0, 2900.0, 1.6), (11.6, 3400.0, 1.8), (20.8, 5400.0, 2.8)):
    u = np.clip((t - t0) / d, 0, 1); b = np.where(u < 0.35, u / 0.35, np.exp(-(u - 0.35) * 4.0)) * (u > 0); rpm = rpm + (pico - 950.0) * b * (u < 1); gas = np.maximum(gas, 0.9 * b * (u < 1))
rpm = np.convolve(rpm, np.ones(int(0.08 * FS)) / int(0.08 * FS), mode='same'); gas = np.convolve(gas, np.ones(int(0.08 * FS)) / int(0.08 * FS), mode='same')
F = np.clip(rpm / 60.0 * 6 / 2.0 * 1.0, 20, 1100); pos = np.clip(np.interp(np.log(F), np.log(REFS), np.arange(7)), 0, 6 - 1e-6); i0_ = np.floor(pos).astype(int); fr = pos - i0_; motor = np.zeros(N)
for k in range(7):
    w = np.where(i0_ == k, 1 - fr, 0.0) + np.where(i0_ + 1 == k, fr, 0.0)
    if not np.any(w > 0): continue
    fase = np.cumsum(F / REFS[k]); n = len(ON[k]); idx = fase % n; ii = idx.astype(int); ff = idx - ii
    a = ON[k][ii] * (1 - ff) + ON[k][(ii + 1) % n] * ff; b = OFF[k][ii] * (1 - ff) + OFF[k][(ii + 1) % n] * ff; motor += w * ((0.30 + 0.70 * gas) * a + (1 - gas) * 0.85 * b)
motor = np.convolve(motor, np.ones(3) / 3, mode='same'); motor = motor / max(np.abs(motor).max(), 1e-9) * 0.30
# silbidos en los cortes
sil = np.zeros(N)
for tc in (4.6, 9.3, 14.4, 21.0):
    u = (t - (tc - 0.55)) / 0.7; env = np.where((u > 0) & (u < 1), np.sin(np.pi * np.clip(u, 0, 1)) ** 2, 0.0); sil += banda(rng.normal(0, 1, N), 400, 3500) * env * 0.05
mezcla = vozf + lluvia + gotas + ciudad + motor + sil
mezcla *= np.minimum(t / 0.6, 1.0) * np.minimum(np.maximum(DUR - t, 0) / 1.2, 1.0); mezcla = np.tanh(mezcla * 1.05) * 0.93
y = np.clip(np.round(np.stack([mezcla, mezcla], 1) * 32767), -32768, 32767).astype('<i2')
with wave.open(sys.argv[2], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(FS); w.writeframes(y.tobytes())
print('AUDIO', sys.argv[2], 'pico', float(np.abs(mezcla).max()))
