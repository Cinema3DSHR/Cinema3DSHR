"""Audio de p034 (15 s): sólo motores y ambiente de circuito, BAJO, para que el dueño ponga encima la música de tendencia.
«parrilla»: varios motores al ralentí en la parrilla, viento y gente lejana; a los 12 s la largada (aceleración creciente). «recta»: motores a régimen alto y constante con paso de viento.
Uso: python audio_parrilla.py ESCENA SALIDA.wav"""
import sys, wave
import numpy as np
ESC, SAL = sys.argv[-2], sys.argv[-1]
FS = 44100; DUR = 15.0; N = int(DUR * FS); t = np.arange(N) / FS; rng = np.random.default_rng(34)
SM = '/home/user/Rally-Sim-movile/godot/game/audio/samples/'
def leer(n):
    w = wave.open(SM + n + '.wav'); x = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float32) / 32768.0
    if w.getframerate() != FS: x = np.interp(np.arange(int(len(x) * FS / w.getframerate())) / FS * w.getframerate(), np.arange(len(x)), x).astype(np.float32)
    return x
def banda(x, f0, f1):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / FS); X[(f < f0) | (f > f1)] = 0; return np.fft.irfft(X, len(x))
REFS = np.array([32.0, 55.0, 95.0, 160.0, 270.0, 450.0, 750.0]); ON = [leer('eng_on%d' % i) for i in range(7)]; OFF = [leer('eng_off%d' % i) for i in range(7)]
def motor(rpm, gas, cil=6):
    F = np.clip(rpm / 60.0 * cil / 2.0, 12, 1100); pos = np.clip(np.interp(np.log(F), np.log(REFS), np.arange(7)), 0, 6 - 1e-6); i0 = np.floor(pos).astype(int); fr = pos - i0; m = np.zeros(N)
    for k in range(7):
        w = np.where(i0 == k, 1 - fr, 0.0) + np.where(i0 + 1 == k, fr, 0.0)
        if not np.any(w > 0): continue
        fase = np.cumsum(F / REFS[k]); n = len(ON[k]); idx = fase % n; ii = idx.astype(int); ff = idx - ii
        a = ON[k][ii] * (1 - ff) + ON[k][(ii + 1) % n] * ff; b = OFF[k][ii] * (1 - ff) + OFF[k][(ii + 1) % n] * ff; m += w * ((0.30 + 0.70 * gas) * a + (1 - gas) * 0.85 * b)
    m = np.convolve(m, np.ones(4) / 4, mode='same'); return m / max(np.abs(m).max(), 1e-9)
viento = banda(rng.normal(0, 1, N), 60, 500); viento = viento / np.abs(viento).max() * 0.10 * (0.7 + 0.3 * np.sin(2 * np.pi * t / 7.0))
gente = banda(rng.normal(0, 1, N), 300, 1800); gente = gente / np.abs(gente).max() * 0.025 * (0.6 + 0.4 * np.sin(2 * np.pi * t / 3.1 + 1.0))
if ESC == 'parrilla':
    u = np.clip((t - 12.0) / 2.6, 0, 1); rev = u * u * (3 - 2 * u)                  # largada
    m = 0.0
    for k, (r0, pan) in enumerate(((880, 1.0), (940, 0.8), (1010, 0.7), (860, 0.6), (910, 0.5))):
        rpm = (r0 + 30 * np.sin(2 * np.pi * t / (2.1 + 0.3 * k) + k) + 14 * np.sin(2 * np.pi * t / 0.7 + k)) * (1 - rev) + (r0 + 5600 * rev ** 0.8) * rev
        m = m + motor(rpm, 0.10 + 0.9 * rev) * (0.11 * pan * (1.0 if k == 0 else 0.55))
    mezcla = m + viento + gente
else:
    m = 0.0
    for k, (r0, pan) in enumerate(((5200, 1.0), (4900, 0.6), (5400, 0.6))):
        rpm = r0 + 220 * np.sin(2 * np.pi * t / 3.3 + k) + 90 * np.sin(2 * np.pi * t / 0.9 + 2 * k)
        m = m + motor(rpm, 0.85) * 0.12 * pan
    aire = banda(rng.normal(0, 1, N), 400, 4500); aire = aire / np.abs(aire).max() * 0.07 * (0.8 + 0.2 * np.sin(2 * np.pi * t / 1.7))
    mezcla = m + viento * 1.4 + aire
mezcla *= np.minimum(t / 0.6, 1.0) * np.minimum(np.maximum(DUR - t, 0) / 0.8, 1.0); mezcla = np.tanh(mezcla / max(np.abs(mezcla).max(), 1e-9) * 1.1) * 0.62
y = np.clip(np.round(np.stack([mezcla, mezcla], 1) * 32767), -32768, 32767).astype('<i2')
with wave.open(SAL, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(FS); w.writeframes(y.tobytes())
print('AUDIO', SAL, 'pico', float(np.abs(mezcla).max()))
