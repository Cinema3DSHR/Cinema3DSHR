"""HK PSG-1 (Alemania, 1972, Heckler & Koch). Referencias (ver la ficha): Wikipedia («Heckler & Koch PSG1») e IMFDB.
El semiautomático de precisión de la policía alemana después de Múnich: cierre de rodillos del G3, cañón pesado POLIGONAL
de 650 mm martillado en frío sin apagallamas, guardamanos ancho con riel T, culata regulable, empuñadura con apoyo para la
palma, disparador ancho, sin miras de hierro y la mira Hensoldt 6×42 iluminada de fábrica en montura de garras.
Cargadores de 5 y 20. 7,2 kg (8,1 kg con mira)."""
import fam_g3 as F
import miras

ID = "hk_psg_1"
NAME = "HK PSG-1"
CATEGORY = 2
P = dict(hand="ancho", hand_y1=0.62, st_y1=-0.33, palma=True)
BARRELS = [("psg1_barrel_650_308", "650 mm poligonal pesado · 7,62×51 NATO", 25.6, 0.0145, 0.0128, "lisa")]
MUZZLES = []
MAGS = [("psg1_mag_5", "Cargador PSG-1 de 5", 5, 0.04, "steel"), ("psg1_mag_20", "Cargador G3 de 20", 20, 0.1, "steel")]

def optics(M):
    miras.fija("psg1_scope_hensoldt", "Hensoldt 6×42 iluminada (de fábrica)", [6.0, 6.0], 0.0135, 0.0245, 0.019, 0.33, 0.08, 0.05,
               torreta="bdc", montura="garras", anillos_sep=0.13)

def build_all():
    return F.build_all(ID, "HK PSG-1 (cajón G3 de rodillos con guardamanos ancho)", P, BARRELS, MUZZLES, MAGS, None, optics)
