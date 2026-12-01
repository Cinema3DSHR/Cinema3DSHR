"""Réplica 3D de un video de pelea (2 peleadores) a partir de poses 2D/3D de MediaPipe.
Técnica: (1) pose por cuadro de cada peleador (identificados por el color de la vincha), (2) limpieza temporal (huecos, atípicos, suavizado),
(3) levantamiento a 3D de cámara: x,y de la imagen + profundidad relativa de MediaPipe sobre una escala estimada con los largos del esqueleto,
(4) retargeting por direcciones de hueso (aim + marcos de torso/cabeza) sobre el Y Bot de Mixamo, con FK en numpy, (5) cámara FIJA del video y
los peleadores se mueven en el espacio de la cámara (el giro de cámara del original queda horneado en la orientación de los cuerpos).
Uso: /opt/tools/blendenv/bin/python construir_pelea.py TRACKS.json SALIDA.blend"""
import bpy, bmesh, json, math, sys
import numpy as np
from mathutils import Vector, Matrix, Quaternion
TR, SAL = sys.argv[-2], sys.argv[-1]
W, H, FPS, N = 720, 1280, 25, 284
FOV = math.radians(34.0); F = (H / 2) / math.tan(FOV / 2)
T = json.load(open(TR))
# ───────── 1) datos limpios por peleador ─────────
def gauss(a, sig):
    k = np.exp(-0.5 * (np.arange(-int(3 * sig + 1), int(3 * sig + 1) + 1) / sig) ** 2); k /= k.sum()
    pad = len(k) // 2; ap = np.pad(a, [(pad, pad)] + [(0, 0)] * (a.ndim - 1), mode='edge')
    out = np.zeros_like(a)
    for i in range(a.shape[0]): out[i] = (ap[i:i + len(k)] * k.reshape((-1,) + (1,) * (a.ndim - 1))).sum(0)
    return out
def interp_nan(a):
    ok = ~np.isnan(a[:, 0, 0]); idx = np.arange(len(a)); out = a.copy()
    for j in range(a.shape[1]):
        for c in range(a.shape[2]): out[:, j, c] = np.interp(idx, idx[ok], a[ok, j, c])
    return out
def cargar(k):
    I = np.full((N, 33, 4), np.nan); Wd = np.full((N, 33, 4), np.nan)
    for i, p in enumerate(T[k]):
        if p: I[i] = p['img']; Wd[i] = p['world']
    vis = np.nanmean(I[:, [11, 12, 23, 24], 3], axis=1); ok = ~np.isnan(vis) & (vis > 0.35)
    hip = np.where(ok[:, None], (I[:, 23, :2] + I[:, 24, :2]) / 2, np.nan)
    for i in range(N):                                   # atípicos: salto de cadera respecto de la mediana móvil
        if ok[i]:
            vec = [hip[j] for j in range(max(0, i - 4), min(N, i + 5)) if ok[j]]
            med = np.median(np.array(vec), axis=0)
            if np.linalg.norm(hip[i] - med) > 0.12: ok[i] = False
    I[~ok] = np.nan; Wd[~ok] = np.nan
    print(k, 'cuadros válidos', int(ok.sum()), '/', N)
    I = gauss(interp_nan(I), 1.4); Wd = gauss(interp_nan(Wd), 1.6)
    return I, Wd, ok
# ───────── 2) rig ─────────
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def importar(sufijo):
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath='/home/user/mixamo-respaldo/personajes/ybot_tpose.fbx')
    nuevos = [o for o in bpy.data.objects if o not in antes]
    for o in nuevos: o.name = o.name + sufijo
    return [o for o in nuevos if o.type == 'ARMATURE'][0], [o for o in nuevos if o.type == 'MESH']
ARM = {}; MESH = {}
for k in 'BR': ARM[k], MESH[k] = importar('_' + k)
a0 = ARM['B']; Mw = np.array(a0.matrix_world); Robj = Mw[:3, :3] / np.linalg.norm(Mw[:3, 0]); SCALE = np.linalg.norm(Mw[:3, 0])
bones = [b.name for b in a0.data.bones]; bi = {n: i for i, n in enumerate(bones)}
par = [bi[b.parent.name] if b.parent else -1 for b in a0.data.bones]
Rrest = [Robj @ np.array(b.matrix_local)[:3, :3] for b in a0.data.bones]                                    # rotación de reposo en MUNDO
Hrest = [(Mw @ np.append(np.array(b.head_local), 1))[:3] for b in a0.data.bones]                           # cabeza de reposo en MUNDO
Trest = [(Mw @ np.append(np.array(b.tail_local), 1))[:3] for b in a0.data.bones]
def bn(n): return bi['mixamorig:' + n]
def hd(n): return Hrest[bn(n)]
RIG = {'hombros': np.linalg.norm(hd('LeftArm') - hd('RightArm')), 'torso': np.linalg.norm((hd('LeftArm') + hd('RightArm')) / 2 - (hd('LeftUpLeg') + hd('RightUpLeg')) / 2),
       'muslo': np.linalg.norm(hd('LeftUpLeg') - hd('LeftLeg')), 'brazo': np.linalg.norm(hd('LeftArm') - hd('LeftForeArm')), 'antebrazo': np.linalg.norm(hd('LeftForeArm') - hd('LeftHand'))}
print('rig', {k: round(float(v), 3) for k, v in RIG.items()})
MIDHIP_REST = (hd('LeftUpLeg') + hd('RightUpLeg')) / 2
# ───────── 3) 3D de cámara ─────────
SEG = [(11, 12, 'hombros'), (23, 24, 'hombros'), (11, 13, 'brazo'), (12, 14, 'brazo'), (13, 15, 'antebrazo'), (14, 16, 'antebrazo'), (23, 25, 'muslo'), (24, 26, 'muslo')]
def levantar(I, Wd):
    px = np.stack([I[..., 0] * W, I[..., 1] * H], axis=-1); ratios = []
    for a, b, nom in SEG: ratios.append(np.linalg.norm(px[:, a] - px[:, b], axis=-1) / RIG[nom])
    mid_sh = (px[:, 11] + px[:, 12]) / 2; mid_hp = (px[:, 23] + px[:, 24]) / 2; ratios.append(np.linalg.norm(mid_sh - mid_hp, axis=-1) / RIG['torso'])
    r = np.max(np.stack(ratios, 0), axis=0); Z = F / np.maximum(r, 1.0)                                                   # profundidad de la persona (m)
    Z = np.clip(Z, 2.8, 7.0); Z = np.array([np.median(Z[max(0, i - 7):i + 8]) for i in range(N)]); Z = gauss(Z[:, None, None], 3.0)[:, 0, 0]   # robusto: la cámara del original está siempre a distancia parecida
    # estructura 3D: las coordenadas «mundo» de MediaPipe (en metros, centradas en la cadera) mantienen el esqueleto coherente;
    # la imagen sólo aporta dónde está la cadera (x,y en pantalla) y a qué distancia (escala de los segmentos)
    SZ = float(__import__('os').environ.get('SIGNO_Z', '1'))
    Pw = np.stack([Wd[..., 0], SZ * Wd[..., 2], -Wd[..., 1]], axis=-1); mh_w = (Pw[:, 23] + Pw[:, 24]) / 2; Pw = Pw - mh_w[:, None, :]
    mh_px = (px[:, 23] + px[:, 24]) / 2
    root = np.stack([(mh_px[:, 0] - W / 2) / F * Z, Z, -(mh_px[:, 1] - H / 2) / F * Z], axis=-1)
    P = Pw + root[:, None, :]
    return P, Z
DAT = {}
for k in 'BR':
    I, Wd, ok = cargar(k); P, Z = levantar(I, Wd); DAT[k] = {'P': P, 'Z': Z, 'ok': ok}
    print(k, 'profundidad media %.2f m  (min %.2f  max %.2f)' % (Z.mean(), Z.min(), Z.max()))
# altura de la cámara: tobillo más bajo ≈ piso
tob = np.concatenate([np.minimum(DAT[k]['P'][:, 27, 2], DAT[k]['P'][:, 28, 2]) for k in 'BR']); CAMH = float(-np.percentile(tob, 8)) + 0.05
print('altura de cámara estimada (m):', round(CAMH, 2))
for k in 'BR': DAT[k]['P'][:, :, 2] += CAMH
# ───────── 4) retargeting ─────────
def norm(v): return v / max(np.linalg.norm(v), 1e-9)
def marco(x, up):
    x = norm(x); f = norm(np.cross(x, up)); u = np.cross(f, x); return np.stack([x, -f, u], axis=1)                  # imágenes de los ejes X,Y,Z de reposo
def entre(a, b):
    a, b = norm(a), norm(b); v = np.cross(a, b); c = float(np.dot(a, b)); s = np.linalg.norm(v)
    if s < 1e-8: return np.eye(3) if c > 0 else -np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K * ((1 - c) / (s * s))
def slerp(Ra, Rb, t):
    qa = Matrix(Ra.tolist()).to_quaternion(); qb = Matrix(Rb.tolist()).to_quaternion(); return np.array(qa.slerp(qb, t).to_matrix())
AIM = {'LeftArm': (11, 13), 'LeftForeArm': (13, 15), 'RightArm': (12, 14), 'RightForeArm': (14, 16), 'LeftUpLeg': (23, 25), 'LeftLeg': (25, 27), 'RightUpLeg': (24, 26), 'RightLeg': (26, 28)}
def resolver(k):
    P = DAT[k]['P']; out = []
    for i in range(N):
        p = P[i]; mh = (p[23] + p[24]) / 2; ms = (p[11] + p[12]) / 2; up = norm(ms - mh)
        Rh = marco(p[23] - p[24], up); Rc = marco(p[11] - p[12], up)
        eoj = (p[7] + p[8]) / 2; fw = p[0] - eoj; xh = p[7] - p[8]; fw = fw - np.dot(fw, norm(xh)) * norm(xh)
        Rhead = marco(xh, np.cross(norm(xh), -norm(fw)) if np.linalg.norm(fw) > 1e-6 else up) if False else None
        # marco de cabeza: x = oreja izq - oreja der; adelante = nariz - orejas; arriba = x × adelante
        xh_n = norm(xh); f_n = norm(fw) if np.linalg.norm(fw) > 1e-6 else norm(np.cross(xh_n, up)); u_h = norm(np.cross(f_n, xh_n))
        Rhead = np.stack([xh_n, -f_n, u_h], axis=1)
        des = {}; des['Hips'] = Rh @ Rrest[bn('Hips')]
        des['Spine'] = slerp(Rh, Rc, 0.33) @ Rrest[bn('Spine')]; des['Spine1'] = slerp(Rh, Rc, 0.66) @ Rrest[bn('Spine1')]; des['Spine2'] = Rc @ Rrest[bn('Spine2')]
        des['Neck'] = slerp(Rc, Rhead, 0.45) @ Rrest[bn('Neck')]; des['Head'] = Rhead @ Rrest[bn('Head')]
        Rcur = [None] * len(bones); B = [np.eye(3)] * len(bones); rel = [None] * len(bones)
        for b in range(len(bones)):
            nom = bones[b].split(':')[1]; pi = par[b]
            rel[b] = Rrest[pi].T @ Rrest[b] if pi >= 0 else Rrest[b]
            Rin = (Rcur[pi] @ rel[b]) if pi >= 0 else Rrest[b]
            if nom in des: Rd = des[nom]
            elif nom in AIM:
                a, c = AIM[nom]; t = p[c] - p[a]; Rd = entre(Rin[:, 1], t) @ Rin
            elif nom in ('LeftHand', 'RightHand'):
                wr, i1, i2 = (15, 19, 17) if nom == 'LeftHand' else (16, 20, 18); t = (p[i1] + p[i2]) / 2 - p[wr]; Rd = entre(Rin[:, 1], t) @ Rin
            elif nom in ('LeftFoot', 'RightFoot'):
                a, c = (27, 31) if nom == 'LeftFoot' else (28, 32); t = p[c] - p[a]; Rd = entre(Rin[:, 1], t) @ Rin
            else: Rd = Rin
            Rcur[b] = Rd; B[b] = (rel[b].T @ Rcur[pi].T @ Rd) if pi >= 0 else (Rrest[b].T @ Rd)
        # raíz: la cadera del rig va donde está la cadera medida
        Rh_w = Rcur[bn('Hips')]; head_w = mh + Rh_w @ Rrest[bn('Hips')].T @ (Hrest[bn('Hips')] - MIDHIP_REST)
        out.append((B, head_w))
    return out
ANIM = {k: resolver(k) for k in 'BR'}
# ───────── 5) escribir la animación ─────────
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 1, N
for k in 'BR':
    arm = ARM[k]; bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='POSE')
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    Rrest_arm_h = np.array(arm.data.bones['mixamorig:Hips'].matrix_local)[:3, :3]
    for i in range(N):
        B, head_w = ANIM[k][i]
        for b, nom in enumerate(bones):
            pb = arm.pose.bones[nom]; q = Matrix(B[b].tolist()).to_quaternion(); pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=i + 1)
        d_arm = Robj.T @ (head_w - Hrest[bn('Hips')]) / SCALE; loc = Rrest_arm_h.T @ d_arm
        pb = arm.pose.bones['mixamorig:Hips']; pb.location = tuple(loc); pb.keyframe_insert('location', frame=i + 1)
    bpy.ops.object.mode_set(mode='OBJECT')
# ───────── 6) cámara ─────────
cd = bpy.data.cameras.new('Cam'); cd.angle_y = FOV; cd.sensor_fit = 'VERTICAL'; cd.clip_start = 0.1; cd.clip_end = 100
co = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(co); co.location = (0, 0, CAMH); co.rotation_euler = (math.radians(90), 0, 0); sc.camera = co
sc.render.resolution_x, sc.render.resolution_y = 540, 960
json.dump({'CAMH': CAMH, 'F': F, 'W': W, 'H': H}, open(SAL + '.json', 'w'))
np.savez(SAL + '.npz', **{k + '_P': DAT[k]['P'] for k in 'BR'}, **{k + '_ok': DAT[k]['ok'] for k in 'BR'})
bpy.ops.wm.save_as_mainfile(filepath=SAL, compress=True); print('GUARDADO', SAL)
