"""PGM 338 «Mini Hécate» (Francia). Referencias (ver la ficha): Wikipedia, PGM Précision, Modern Firearms e IMFDB. El Hécate II achicado al
.338 Lapua Magnum: mismo armazón esqueleto de aluminio con la viga bajo el cañón, culata plegable con monópode y carrillera, cañón
de 690 mm estriado con freno grande y cargador de 10. 6,6 kg, 1290 mm (1010 plegado)."""
import detalles as D
import fam_chasis as F
from lib import box, cyl, tube, prism

ID = "pgm_mini_hecate"
NAME = "PGM 338 Mini Hécate"
CATEGORY = 3
P = dict(act="plano", act_len=0.25, act_r=0.021, act_w=0.045, act_mat="alu", port=(0.036, 0.084), port_y=0.1, rail_y0=-0.004, rail_y1=0.262, rail_z=0.0325,
         ch_z=-0.066, ch_w=0.05, fore="losa", fore_y0=0.262, fore_y1=0.62, fore_top=-0.024, fore_bot=-0.066, fore_w=0.034, fore_slots=6,
         fore_rail_top=False, fore_rail_abajo=False, grip="vertical", stock="esqueleto", st_y1=-0.325, st_top=0.0, st_bot=-0.128, st_w=0.034,
         mag_y=0.165, mag_len=0.104, mag_w=0.033, knob_r=0.0125, knob_mat="steel", bolt_len=0.2, guard_y=(0.092, 0.008), chamber=0.155)

def extra(c, M):
    o = [box("viga_punta", (0.036, 0.036, 0.052), (0, 0.61, -0.04), c, M["alu"], bevel=0.004), cyl("eje_bipode", 0.007, 0.046, (0, 0.61, -0.056), c, M["steel"], axis="X", segs=12)]
    o += [cyl("monopode", 0.007, 0.05, (0, -0.3, -0.15), c, M["alu"], axis="Z", segs=12), cyl("rueda_monopode", 0.012, 0.01, (0, -0.3, -0.134), c, M["poly"], axis="Z", segs=16)]
    o.append(prism("lomo_viga", [(0.25, -0.02), (0.6, -0.026), (0.6, -0.034), (0.25, -0.034)], 0.04, c, M["alu"], bevel=0.003))
    for s in (-1, 1):
        for y in (0.3, 0.36, 0.42, 0.48, 0.54):
            o += D.tornillo(c, M, s, 0.0172, y, -0.03, r=0.0034)
        o += D.pasador(c, M, s, 0.0252, 0.23, -0.04, r=0.005) + D.pasador(c, M, s, 0.0252, 0.012, -0.04, r=0.005)
    o += D.selector(c, M, -1, 0.0252, 0.03, -0.026) + D.serie(c, M, -1, 0.0227, 0.13, 0.004, "BV-338H 0217")
    return o

BARRELS = [("mh_barrel_690_338", "690 mm estriado · .338 Lapua Magnum", 27.2, 0.0178, 0.0132, True, True),
           ("mh_barrel_470_338", "470 mm «Commando» · .338 Lapua Magnum", 18.5, 0.0178, 0.0138, True, True)]
MUZZLES = [("mh_muzzle_brake", "Freno de boca PGM de muchas cámaras", 0.095, 0.0178, 3, "radial")]
MAGS = [("mh_mag_10", "Cargador PGM de 10 (.338)", 10, 0.09, "steel")]

def build_all():
    return F.build_all(ID, "PGM 338 Mini Hécate (armazón esqueleto en .338 LM)", P, BARRELS, MUZZLES, MAGS, extra)
