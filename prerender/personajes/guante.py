"""Guante táctico negro (pedido del dueño 20/12/2026, referencia: guantes tácticos de dorso con protectores de goma).

Se pinta directo en la textura del guante (sin Cycles): cada vértice de la mano trae dónde está (atributos de
rehacer_personaje.py: g_seg hueso [0 puño, 1 dorso/palma, 10·dedo+falange; dedo 1 pulgar … 5 meñique], g_t tramo 0…1 a lo
largo del hueso, g_lado + dorso / − palma, g_x distancia a la muñeca en largos de mano, g_y lateral en anchos de mano).
Se rasterizan los triángulos de la mano en el espacio UV, se arma el diseño por regiones (alto de relieve + color + rugosidad),
se redondean bordes, se agregan costuras y se saca el mapa de normales (tangente, +Y como Blender/glTF) y la oclusión de cavidades.
Sin uñas (la mano queda cubierta) y sin volumen extra (el guante va pegado). Sin logos ni marcas.
"""
import numpy as np

def _caja(a, r):
    """Desenfoque de caja separable (radio r) con bordes repetidos."""
    for eje in (0, 1):
        p = np.pad(a, [(r, r) if e == eje else (0, 0) for e in range(a.ndim)], mode="edge")
        c = np.cumsum(p, axis=eje, dtype=np.float64)
        c = np.concatenate([np.zeros_like(np.take(c, [0], axis=eje)), c], axis=eje)
        n = a.shape[eje]
        a = ((np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=eje) - np.take(c, np.arange(0, n), axis=eje)) / (2 * r + 1)).astype(np.float32)
    return a

def _ss(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)

def rasterizar(me, R, mat_index=1):
    nombres = ("g_seg", "g_t", "g_lado", "g_x", "g_y", "g_k")
    A = {n: np.array([d.value for d in me.attributes[n].data], np.float32) for n in nombres}
    uvl = me.uv_layers.active.data
    C = np.zeros((R, R, 6), np.float32); M = np.zeros((R, R), bool)
    for p in me.polygons:
        if p.material_index != mat_index:
            continue
        li = list(p.loop_indices); vi = list(p.vertices)
        for k in range(1, len(li) - 1):
            L = (li[0], li[k], li[k + 1]); V = np.array((vi[0], vi[k], vi[k + 1]))
            uv = np.array([uvl[l].uv[:] for l in L], np.float64) * R
            x0 = max(int(np.floor(uv[:, 0].min())) - 1, 0); x1 = min(int(np.ceil(uv[:, 0].max())) + 1, R)
            y0 = max(int(np.floor(uv[:, 1].min())) - 1, 0); y1 = min(int(np.ceil(uv[:, 1].max())) + 1, R)
            if x1 <= x0 or y1 <= y0:
                continue
            xs, ys = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            (ax, ay), (bx, by), (cx, cy) = uv
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-12:
                continue
            w0 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den
            w1 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den
            w2 = 1 - w0 - w1
            dentro = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
            if not dentro.any():
                continue
            W = np.stack([w0, w1, w2], -1)[dentro]
            yy = (ys[dentro] - 0.5).astype(int); xx = (xs[dentro] - 0.5).astype(int)
            mayor = V[np.argmax(W, axis=1)]
            C[yy, xx, 0] = A["g_seg"][mayor]                       # discreto: el del vértice más cercano
            for c, n in enumerate(nombres[1:], 1):
                C[yy, xx, c] = W @ A[n][V]
            M[yy, xx] = True
    return C, M

def _dilatar(img, M, pasos):
    img = img.copy(); M = M.copy()
    for _ in range(pasos):
        acc = np.zeros_like(img); cnt = np.zeros(M.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            m2 = np.roll(M, (dy, dx), (0, 1)); i2 = np.roll(img, (dy, dx), (0, 1))
            acc += i2 * m2[..., None]; cnt += m2
        nuevo = (~M) & (cnt > 0)
        img[nuevo] = acc[nuevo] / cnt[nuevo][:, None]
        M = M | nuevo
    return img

ESTILOS = {
    # colores sRGB: nailon (base), goma (protectores), palma, puño; protectores sí/no; puntas descubiertas (medio dedo)
    "tactico_negro":  {"base": 0.105, "goma": 0.155, "palma": 0.085, "puno": 0.095, "protectores": True,  "medio_dedo": False},
    "tactico_oliva":  {"base": (0.20, 0.22, 0.14), "goma": (0.27, 0.29, 0.19), "palma": 0.085, "puno": (0.17, 0.19, 0.12), "protectores": True, "medio_dedo": False},
    "tactico_coyote": {"base": (0.42, 0.34, 0.24), "goma": (0.50, 0.41, 0.29), "palma": (0.30, 0.25, 0.18), "puno": (0.36, 0.29, 0.20), "protectores": True, "medio_dedo": False},
    "tirador_cuero":  {"base": 0.075, "goma": 0.09, "palma": 0.06, "puno": 0.085, "protectores": False, "medio_dedo": False, "cuero": True},
    "medio_dedo":     {"base": 0.11, "goma": 0.16, "palma": 0.085, "puno": 0.10, "protectores": True,  "medio_dedo": True},
    "asalto_gris":    {"base": (0.24, 0.25, 0.26), "goma": (0.13, 0.13, 0.14), "palma": 0.09, "puno": (0.20, 0.21, 0.22), "protectores": True, "medio_dedo": False},
}

def _rgb(v):
    return np.array(v if isinstance(v, (tuple, list)) else (v, v, v), np.float32)

def disenar(C, M, R, estilo=None):
    E = ESTILOS[estilo or "tactico_negro"]
    seg, t, lado, x, y, k = (C[..., i] for i in range(6))
    ii, jj = np.meshgrid(np.arange(R), np.arange(R))
    dedo = np.where(seg >= 10, seg // 10, 0); fal = np.where(seg >= 10, np.round(seg % 10), 0)
    dorso = _ss(0.10, 0.40, lado); palma = _ss(0.10, 0.40, -lado)
    puno = x < 0.0; mano = (seg > 0.5) & (seg < 1.5)
    reg = np.zeros((R, R), np.int32)          # región para costuras
    col = np.full((R, R), 0.105, np.float32)  # tono de trabajo (se colorea al final por material)
    mat = np.zeros((R, R), np.int32)          # 0 nailon, 1 goma, 2 palma, 3 puño, 4 piel
    rug = np.full((R, R), 0.88, np.float32)
    h = np.zeros((R, R), np.float32)
    # trama del nailon (fina, diagonal)
    trama = (np.sin((ii + jj) * 2.1) * np.sin((ii - jj) * 2.1)) * 0.5 + 0.5
    col += 0.012 * trama; h += 0.06 * trama
    # ---- puño: elástico acanalado + abrojo con lengüeta de goma en el dorso
    elastico = puno & (x < -0.20)
    canal = 0.5 + 0.5 * np.sin(x * 260.0)
    col = np.where(elastico, 0.095 + 0.02 * canal, col); h = np.where(elastico, 0.25 * canal, h); reg[elastico] = 1; mat[elastico] = 3
    abrojo = puno & (x >= -0.20)
    col = np.where(abrojo, 0.12, col); h = np.where(abrojo, 0.35, h); reg[abrojo] = 2; mat[abrojo] = 3
    lengueta = abrojo & (dorso > 0.55) & (x > -0.17) & (x < -0.03)
    col = np.where(lengueta, 0.17, col); rug = np.where(lengueta, 0.62, rug); reg[lengueta] = 3; mat[lengueta] = 1
    h = np.where(lengueta, 0.95 - 0.25 * (np.abs(np.sin(x * 140.0)) < 0.25), h)
    # ---- dorso de la mano (coordenadas continuas: k = 0 en los nudillos, y lateral): placa con nervios y barra de nudillos
    sobre_mano = ~puno & (k < 0.02)
    ay = np.abs(y)
    placa = sobre_mano & (dorso > 0.5) & (k > -0.34) & (k < -0.07) & (ay < 0.47)
    nerv = (np.abs(np.sin(k * 60.0)) < 0.22) & (ay < 0.38)
    col = np.where(placa, 0.15, col); rug = np.where(placa, 0.6, rug); reg[placa] = 4; mat[placa] = 1
    h = np.where(placa, 0.8 - 0.35 * nerv, h)
    barra = ~puno & (dorso > 0.4) & (k >= -0.05) & (k < 0.035) & (ay < 0.62)
    surco = np.abs(np.sin((y + 0.5) * np.pi * 4.0)) < 0.16
    col = np.where(barra, 0.165, col); rug = np.where(barra, 0.58, rug); reg[barra] = 5; mat[barra] = 1
    h = np.where(barra, 1.0 - 0.6 * surco, h)
    # ---- dedos (dorso): protector en falange 1 y 2 con dos ranuras; pulgar sólo en la 2
    prot = (dedo >= 2) & ((fal == 1) | (fal == 2)) & (dorso > 0.45) & (t > 0.14) & (t < 0.86) & (k > 0.06)
    prot |= (dedo == 1) & (fal == 2) & (dorso > 0.45) & (t > 0.10) & (t < 0.80)
    ranura = np.abs(np.sin(t * np.pi * 3.0)) < 0.16
    col = np.where(prot, 0.155, col); rug = np.where(prot, 0.6, rug); reg[prot] = 6; mat[prot] = 1
    h = np.where(prot, 0.85 - 0.5 * ranura, h)
    # ---- palma: cuero sintético con grip en rombos y almohadilla (bordes por coordenadas continuas)
    pal = ~puno & (palma > 0.5) & ((k < 0.04) | ((dedo > 0) & (fal < 3)))
    col = np.where(pal, 0.085, col); rug = np.where(pal, 0.72, rug); reg[pal] = 7; mat[pal] = 2
    rombo = ((ii + jj) % 9 < 1) | ((ii - jj) % 9 < 1)
    grip = pal & (k < 0.04) & (k > -0.40)
    h = np.where(grip, 0.35 - 0.3 * rombo, np.where(pal, 0.2, h))
    alm = ~puno & (palma > 0.5) & (k > -0.12) & (k < 0.03) & (ay < 0.48)
    col = np.where(alm, 0.075, col); h = np.where(alm, 0.55 - 0.3 * rombo, h); reg[alm] = 8; mat[alm] = 2
    # ---- puntas reforzadas (falange 3, todo alrededor) con puntitos de grip del lado de la palma
    punta = (dedo > 0) & (fal == 3) & (t > 0.25)
    puntos = ((ii % 5) < 2) & ((jj % 5) < 2)
    col = np.where(punta, 0.075, col); rug = np.where(punta, 0.66, rug); reg[punta] = 9; mat[punta] = 2
    h = np.where(punta, 0.3 + 0.25 * (puntos & (palma > 0.3)), h)
    if not E.get("protectores", True):          # guante de cuero liso: sin goma, sólo costuras y palma
        liso = (mat == 1) & (reg != 3)
        h = np.where(liso, 0.15, h); mat[liso] = 0; reg[liso] = 0
    if E.get("cuero"):
        rng = np.random.default_rng(3)
        poro = _caja(rng.random((R, R)).astype(np.float32), 1) - 0.5
        h = h + poro * 0.25; rug = np.where(mat != 3, 0.5, rug)
    if E.get("medio_dedo"):                       # falange 3 descubierta: piel lisa
        piel = (dedo > 0) & (fal == 3) & (t > 0.10)
        mat[piel] = 4; reg[piel] = 10; h = np.where(piel, 0.0, h); rug = np.where(piel, 0.55, rug)
    # ---- costuras: borde entre regiones → surco oscuro + puntadas
    borde = np.zeros((R, R), bool)
    for dy, dx in ((1, 0), (0, 1), (1, 1), (1, -1)):
        borde |= (reg != np.roll(reg, (dy, dx), (0, 1))) & M & np.roll(M, (dy, dx), (0, 1))
    cerca = _caja(borde.astype(np.float32), 2) > 0.02
    punt = cerca & ~borde & (((ii + jj) % 6) < 2)
    h = np.where(borde, h - 0.45, h); col = np.where(borde, col * 0.55, col)
    col = np.where(punt, col * 1.25, col)
    # ---- redondear bordes de la goma y sacar luz/oclusión del relieve
    hs = _caja(_caja(h, 1), 1)
    cav = np.clip(1.0 - (_caja(hs, 4) - hs) * 0.9, 0.45, 1.0)
    filo = np.clip((hs - _caja(hs, 3)) * 0.35, 0.0, 0.06)
    # color por material: el tono de trabajo da el detalle (relativo a su base) y el estilo pone el color
    base_t = np.array([0.105, 0.155, 0.085, 0.095, 0.0], np.float32)
    colores = np.stack([_rgb(E["base"]), _rgb(E["goma"]), _rgb(E["palma"]), _rgb(E["puno"]), _rgb((0.62, 0.45, 0.36))])
    rel = np.where(mat == 4, 1.0, col / np.maximum(base_t[mat], 1e-3))
    col3 = colores[mat] * np.clip(rel, 0.4, 1.8)[..., None]
    col3 = np.clip(col3 * cav[..., None] + filo[..., None], 0, 1)
    gx = (np.roll(hs, -1, 1) - np.roll(hs, 1, 1)); gy = (np.roll(hs, -1, 0) - np.roll(hs, 1, 0))
    S = 2.2
    n = np.stack([-gx * S, -gy * S, np.ones_like(hs)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return col3, rug, cav, n

def pintar(me, R=1024, estilo=None, C=None, M=None):
    if C is None:
        C, M = rasterizar(me, R)
    col, rug, ao, n = disenar(C, M, R, estilo)
    color = _dilatar(col, M, 8)
    orm = _dilatar(np.dstack([ao, rug, np.zeros_like(ao)]), M, 8)
    nor = _dilatar(n * 0.5 + 0.5, M, 8)
    return color, orm, nor, M
