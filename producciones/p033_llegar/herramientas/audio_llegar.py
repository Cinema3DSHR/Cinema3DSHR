"""Audio de «Llegar» (40 s): voz de ElevenLabs (reverb corta de exterior) + ralentí del R34 que se apaga a los 11 s + chasquidos del metal que se enfría + grillos del atardecer + viento y tránsito lejano.
La música la pone el dueño al subir (la mezcla deja la voz al frente). Uso: python audio_amanecer.py VOZ.mp3 SALIDA.wav"""
import sys, subprocess, wave
import numpy as np
FS = 44100; DUR = 40.0; N = int(DUR * FS); t = np.arange(N) / FS; rng = np.random.default_rng(21)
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
v = voz(sys.argv[1]); v = v / max(np.abs(v).max(), 1e-9) * 0.80
ir = np.exp(-np.arange(int(0.9 * FS)) / (0.16 * FS)) * rng.normal(0, 1, int(0.9 * FS)); ir /= np.abs(ir).sum()           # reverb corta: calle entre casas
seco = np.zeros(N); i0 = int(4.0 * FS); m = min(len(v), N - i0); seco[i0:i0 + m] = v[:m]
mojada = np.fft.irfft(np.fft.rfft(seco, N + len(ir)) * np.fft.rfft(ir, N + len(ir)))[:N]; vozf = seco * 0.95 + mojada * 1.1
# viento bajo (graves con oleaje lento) y aire
viento = banda(rng.normal(0, 1, N), 60, 420); viento = viento / np.abs(viento).max() * 0.12 * (0.7 + 0.3 * np.sin(2 * np.pi * t / 11.0 + 1.0)); aire = banda(rng.normal(0, 1, N), 900, 3500); aire = aire / np.abs(aire).max() * 0.012
transito = banda(rng.normal(0, 1, N), 50, 260); transito = transito / np.abs(transito).max() * 0.035 * (0.6 + 0.4 * np.sin(2 * np.pi * t / 9.0))
# ralentí del R34 (seis cilindros), que se apaga entre 50 y 53 s
REFS = np.array([32.0, 55.0, 95.0, 160.0, 270.0, 450.0, 750.0]); ON = [leer('eng_on%d' % i) for i in range(7)]; OFF = [leer('eng_off%d' % i) for i in range(7)]
rpm = 880.0 + 25.0 * np.sin(2 * np.pi * t / 2.3) + 12.0 * np.sin(2 * np.pi * t / 0.7); u = np.clip((t - 11.2) / 0.9, 0, 1); rpm = rpm * (1 - u * u) + 60.0 * u * u; gas = np.full(N, 0.10)
F = np.clip(rpm / 60.0 * 6 / 2.0, 12, 1100); pos = np.clip(np.interp(np.log(F), np.log(REFS), np.arange(7)), 0, 6 - 1e-6); i0_ = np.floor(pos).astype(int); fr = pos - i0_; motor = np.zeros(N)
for k in range(7):
    w = np.where(i0_ == k, 1 - fr, 0.0) + np.where(i0_ + 1 == k, fr, 0.0)
    if not np.any(w > 0): continue
    fase = np.cumsum(F / REFS[k]); n = len(ON[k]); idx = fase % n; ii = idx.astype(int); ff = idx - ii
    a = ON[k][ii] * (1 - ff) + ON[k][(ii + 1) % n] * ff; b = OFF[k][ii] * (1 - ff) + OFF[k][(ii + 1) % n] * ff; motor += w * ((0.30 + 0.70 * gas) * a + (1 - gas) * 0.85 * b)
motor = np.convolve(motor, np.ones(4) / 4, mode='same'); motor = motor / max(np.abs(motor).max(), 1e-9) * 0.19 * np.where(t < 12.1, 1.0, np.exp(-(t - 12.1) * 14.0))
# chasquidos del metal que se enfría (desde 12,6 s, cada vez más espaciados) y grillos del atardecer (desde 6 s, más fuertes al final)
ticks = np.zeros(N); tt_ = 12.6
while tt_ < DUR - 1.0:
    n = int(0.05 * FS); x = np.arange(n) / FS; f0 = rng.uniform(1800, 3600); y = np.sin(2 * np.pi * f0 * x) * np.exp(-x * 90.0) * rng.uniform(0.02, 0.05); i = int(tt_ * FS)
    if i + n < N: ticks[i:i + n] += y
    tt_ += rng.uniform(0.9, 2.2) * (1.0 + (tt_ - 12.6) / 12.0)
grillos = np.zeros(N); cg = banda(rng.normal(0, 1, N), 3800, 5200); cg = cg / np.abs(cg).max(); pulso = (np.sin(2 * np.pi * 7.0 * t) > 0.2) * (np.sin(2 * np.pi * 0.35 * t + 1.0) > -0.2); grillos = cg * pulso * np.clip((t - 6.0) / 14.0, 0, 1) * 0.020
mezcla = vozf + viento + aire + transito + motor + ticks + grillos
mezcla *= np.minimum(t / 1.5, 1.0) * np.minimum(np.maximum(DUR - t, 0) / 2.0, 1.0); mezcla = np.tanh(mezcla * 1.05) * 0.93
y = np.clip(np.round(np.stack([mezcla, mezcla], 1) * 32767), -32768, 32767).astype('<i2')
with wave.open(sys.argv[2], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(FS); w.writeframes(y.tobytes())
print('AUDIO', sys.argv[2], 'pico', float(np.abs(mezcla).max()))
