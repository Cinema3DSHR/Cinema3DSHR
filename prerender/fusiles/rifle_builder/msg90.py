"""HK MSG90 (Alemania, 1987, Heckler & Koch). Referencias (ver la ficha): Wikipedia («Heckler & Koch MSG90») e IMFDB. El
PSG-1 aligerado para uso militar: cajón G3 de rodillos, cañón de 600 mm más fino (el MSG90 A1 con rosca y apagallamas y
miras de hierro), guardamanos fino ranurado, culata regulable, riel Weaver para la mira y cargadores de 5 y 20.
6,1–6,4 kg."""
import fam_g3 as F

ID = "hk_msg90"
NAME = "HK MSG90"
CATEGORY = 2
P = dict(hand="fino", hand_y1=0.56, st_y1=-0.32, palma=False, tube_y1=0.54)
BARRELS = [("msg90_barrel_600_308", "600 mm · 7,62×51 NATO (A1, con apagallamas)", 23.6, 0.0135, 0.011, "fh")]
MUZZLES = []
MAGS = [("msg90_mag_5", "Cargador MSG90 de 5", 5, 0.04, "steel"), ("msg90_mag_20", "Cargador G3 de 20", 20, 0.1, "steel")]

def build_all():
    return F.build_all(ID, "HK MSG90 (cajón G3 de rodillos aligerado)", P, BARRELS, MUZZLES, MAGS)
