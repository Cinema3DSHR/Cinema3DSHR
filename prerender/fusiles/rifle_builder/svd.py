"""SVD Dragunov (URSS, 1963; Izhmash). Referencias (ver la ficha): Wikipedia («SVD (rifle)»), Small Arms Survey y
Modern Firearms. Fusil de tirador semiautomático de pistón corto: cañón de 620 mm (desde la cara del cerrojo) con
apagallamas de cinco ranuras y guion, guardamanos con ventilación, culata esqueleto con hueco para el pulgar y carrillera
desmontable, cargador de 10 de 7,62×54R y la mira PSO-1 4×24 en el riel lateral. 4,3 kg con mira, 1225 mm."""
import fam_svd as F
import miras

ID = "svd_dragunov"
NAME = "SVD Dragunov"
CATEGORY = 1
P = dict(rc_len=0.25, chamber=0.2, hand="svd", hand_y1=0.5, hand_mat="wood", stock="svd", st_y1=-0.32, st_mat="wood", rail="lado")
BARRELS = [("svd_barrel_620_54r", "620 mm · 7,62×54R", 24.4, 0.013, 0.0095, "svd")]
MUZZLES = []
MAGS = [("svd_mag_10", "Cargador SVD de 10", 10, 0.075, "steel", 0.15)]

def optics(M):
    miras.pso1("svd_scope_pso1", name="PSO-1 4×24 (de fábrica)", height=0.05)

def build_all():
    return F.build_all(ID, "SVD Dragunov (cajón Kalashnikov de tirador y culata esqueleto)", P, BARRELS, MUZZLES, MAGS, None, optics)
