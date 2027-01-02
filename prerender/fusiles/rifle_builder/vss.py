"""VSS Vintorez (URSS, 1987; TsNIITochMash). Referencias (ver la ficha): Wikipedia («VSS Vintorez») y Modern Firearms.
Fusil de tirador SILENCIOSO: cañón de 200 mm dentro de un supresor INTEGRAL largo (el cañón tiene perforaciones que
sangran el gas), cajón Kalashnikov chico, culata esqueleto de madera, cargador de 10 (o 20) de 9×39 subsónico y la mira
PSO-1-1 graduada para esa munición. 2,6 kg sin mira, 894 mm."""
import fam_svd as F
import miras

ID = "vss_vintorez"
NAME = "VSS Vintorez"
CATEGORY = 1
P = dict(rc_len=0.2, chamber=0.15, hand="none", hand_y1=0.3, stock="vss", st_y1=-0.29, st_mat="wood", rail="lado", mag_y=0.115, mag_len=0.05, sup_y1=0.6)
BARRELS = [("vss_barrel_200_9x39", "200 mm con supresor integral · 9×39", 7.9, 0.012, 0.012, "integral")]
MUZZLES = []
MAGS = [("vss_mag_10", "Cargador VSS de 10", 10, 0.06, "steel", 0.1), ("vss_mag_20", "Cargador AS/VSS de 20", 20, 0.1, "steel", 0.2)]

def optics(M):
    miras.pso1("vss_scope_pso11", name="PSO-1-1 4×24 para 9×39 (de fábrica)", height=0.05)

def build_all():
    return F.build_all(ID, "VSS Vintorez (supresor integral y culata esqueleto)", P, BARRELS, MUZZLES, MAGS, None, optics)
