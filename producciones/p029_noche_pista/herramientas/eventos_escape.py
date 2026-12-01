"""Eventos de escape (explosiones/petardeos) por auto, determinísticos: los usan el audio y Blender para que el sonido y la llama coincidan.
Se disparan al soltar el acelerador a muchas vueltas (y algunos al reducir marcha bajo frenada). Devuelve [(t_seg, intensidad 0..1)]."""
import random
def eventos(datos, fps, semilla, probabilidad=1.0, minimo_rpm=5000):
    gas = datos['gas']; rpm = datos['rpm']; fr = datos['freno']; marcha = datos['marcha']; r = random.Random(semilla); out = []; ult = -99
    for i in range(8, len(gas)):
        suelta = max(gas[i - 8:i]) > 0.3 and gas[i] < 0.12 and rpm[i] > minimo_rpm and i - ult > 24
        baja = marcha[i] < marcha[i - 1] and fr[i] > 0.2 and i - ult > 12
        if (suelta or baja) and r.random() < probabilidad:
            out.append((i / fps, 0.7 + 0.3 * r.random())); ult = i
            for j in range(r.randint(1, 3)): out.append((i / fps + 0.12 + 0.17 * j + 0.05 * r.random(), 0.25 + 0.3 * r.random()))
    return sorted(out)
