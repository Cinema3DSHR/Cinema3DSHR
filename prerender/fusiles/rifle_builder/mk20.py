"""FN Mk 20 SSR (Bélgica / EE. UU., 2011). Referencias (ver la ficha): FN America, Modern Firearms, Gun Digest. El SCAR-H de tirador: cajón
superior de aluminio EXTRUIDO que sigue como guardamanos con rieles a los cuatro lados, cañón de 20" forjado en frío, culata de
precisión regulable en largo y altura, palanca de montar recíproca y cargadores de 10 y 20. 4,85 kg, 1080 mm."""
import detalles as D
import fam_ar as F
import fam_chasis as FC
import fantasia as FA
from lib import box, cyl, prism, tube, lathe, cut, cutters

ID = "fn_mk20_ssr"
NAME = "FN Mk 20 SSR"
CATEGORY = 2
T = "cerakote"

def guardamanos(c, P, M):
    y0, y1 = P["up_len"], P["fore_y1"]
    g = FA.guardamanos(c, M, y0 - 0.002, y1, 0.031, -0.036, 0.046, m=T, bocel=0.008)
    FA.ranuras(g, c, 0.046, [(y0 + 0.03, y1 - 0.02, 0.014, 5, 0.008)])
    o = [g, FC._rail("riel_guardamanos", c, y0 + 0.002, y1 - 0.003, 0.0355, mat=T), FC._rail("riel_abajo", c, y0 + 0.05, y1 - 0.006, -0.0385, side=0, mat=T)]
    for s in (-1, 1):
        o.append(FC._rail("riel_lado", c, y1 - 0.15, y1 - 0.008, 0.0252, side=s, mat=T))
        for y in (y0 + 0.02, y0 + 0.036):
            o += D.tornillo(c, M, s, 0.023, y, -0.022, r=0.0036)
    return o

def culata(c, P, M):
    y1 = P["st_y1"]
    S = M[T]
    o = [prism("bisagra", [(0.0, 0.026), (-0.026, 0.022), (-0.03, -0.03), (-0.008, -0.036), (0.004, -0.014)], 0.038, c, M["poly"], bevel=0.004)]
    o.append(prism("culata", [(-0.03, 0.02), (y1 + 0.022, 0.014), (y1 + 0.022, -0.108), (y1 + 0.062, -0.108), (-0.09, -0.05), (-0.03, -0.028)], 0.04, c, S, bevel=0.006, angle=25))
    cut(o[-1], prism("c_hueco", [(-0.1, -0.022), (y1 + 0.05, -0.026), (y1 + 0.05, -0.082), (y1 + 0.07, -0.082), (-0.1, -0.04)], 0.08, c, S))
    o.append(prism("carrillera", [(-0.05, 0.02), (y1 + 0.03, 0.016), (y1 + 0.032, 0.044), (-0.075, 0.046), (-0.055, 0.034)], 0.036, c, S, bevel=0.006, angle=25))
    o.append(cyl("perilla_carrillera", 0.011, 0.008, (0.024, -0.13, 0.008), c, M["poly"], axis="X", segs=16))
    o.append(cyl("perilla_largo", 0.01, 0.008, (0.024, y1 + 0.045, -0.06), c, M["poly"], axis="X", segs=16))
    o.append(prism("cantonera", [(y1 + 0.022, 0.018), (y1, 0.016), (y1 - 0.004, -0.108), (y1 + 0.022, -0.112)], 0.046, c, M["rubber"], bevel=0.005))
    return o

P = dict(up_len=0.25, up_w=0.046, up_mat=T, up_top=0.031, low_mat="poly", rail_z=0.0355, fore=guardamanos, fore_y1=0.475, fore_r=0.034, fore_zc=-0.004, stock=culata,
         st_y1=-0.29, mag_y=0.108, mag_len=0.084, mag_w=0.028, chamber=0.175, guard_mat="poly")

def extra(c, M):
    o = [prism("frente_inferior", [(0.252, -0.008), (0.252, -0.034), (0.2, -0.037), (0.16, -0.052), (0.06, -0.038), (0.03, -0.034), (0.02, -0.008)], 0.0455, c, M["poly"], bevel=0.002)]
    o += [box("nervio_cajon", (0.049, 0.2, 0.01), (0, 0.13, 0.016), c, M[T], bevel=0.002)]
    o.append(prism("palanca_montar", [(0.19, 0.01), (0.212, 0.01), (0.214, 0.022), (0.19, 0.022)], 0.026, c, M["steel"], x=-0.034, bevel=0.0015))
    o.append(box("alza_plegada", (0.026, 0.03, 0.01), (0, 0.45, 0.043), c, M["steel"], bevel=0.002))
    for s in (-1, 1):
        for y in (0.05, 0.1, 0.16, 0.22):
            o += D.tornillo(c, M, s, 0.023, y, -0.004, r=0.0036)
        o += D.pasador(c, M, s, 0.0222, 0.235, -0.024, r=0.005)
    o += D.selector(c, M, -1, 0.0222, 0.045, -0.028) + D.serie(c, M, -1, 0.0222, 0.13, -0.03, "BV-20P 7762")
    return o

BARRELS = [("mk20_barrel_20_308", '20" forjado en frío (1:12) · 7,62×51 NATO', 20.0, 0.0152, 0.012, False, True),
           ("mk20_barrel_20_65", '20" · 6,5 Creedmoor', 20.0, 0.0152, 0.0118, False, True)]
MUZZLES = [("mk20_muzzle_fh", "Apagallamas de tres puntas", 0.06, 0.0125, 3, "lados")]
MAGS = [("mk20_mag_20", "Cargador de 20", 20, 0.1, "steel"), ("mk20_mag_10", "Cargador de 10", 10, 0.06, "steel")]

def build_all():
    return F.build_all(ID, "FN Mk 20 SSR (SCAR-H de tirador)", P, BARRELS, MUZZLES, MAGS, extra)
