"""Medidas comunes de los fusiles de cerrojo de .50 BMG y mayores (familia «chasis» agrandada): cajón largo y grueso,
cerrojo largo con manija grande, pozo para el cargador de .50 y cámara más adelante (P["chamber"])."""

def P50(**kw):
    s = 1.4
    P = dict(act="plano", act_len=0.33, act_r=0.026, act_w=0.058, act_mat="steel", port=(0.045, 0.1), port_y=0.13,
             rail_y0=-0.005, rail_y1=0.34, rail_z=0.041, ch_z=-0.088, ch_w=0.068, ch_top=-0.004,
             fore="tubo", fore_y0=0.345, fore_y1=0.8, fore_r=0.041, fore_zc=-0.01, fore_slots=7, fore_top=0.03, fore_bot=-0.075, fore_w=0.074,
             grip="vertical", stock="esqueleto", st_y0=-0.05, st_y1=-0.39, st_top=0.006, st_bot=-0.155, st_w=0.046, st_monopod=True,
             mag_y=0.205, mag_len=0.16, mag_w=0.038, knob_r=0.017, bolt_len=0.3, bolt_y=0.03,
             handle=((0.008 * s, 0.03 * s, 0.004 * s), (0.034 * s, 0.028 * s, -0.005 * s), (0.048 * s, 0.025 * s, -0.019 * s)),
             guard_y=(0.112, 0.02), chamber=0.3)
    P.update(kw)
    return P
