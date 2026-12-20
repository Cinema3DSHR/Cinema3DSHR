"""Personajes de Extracción Vertical rehechos por nosotros (pedido del dueño 20/12/2026): mejor forma (topología nueva y pareja),
manos con dedos que se distinguen y textura propia horneada (color del original + detalle de tela + oclusión).

Origen: GLB de Tripo3D con rig Mixamo (Operación Nexus, sólo lectura; se baja del historial público de Extracción Vertical o se
pasa la ruta). El modelo viene en pose T, alto 1,0 (Godot lo escala), brazos a lo largo de ±Y, Z arriba.

Pasos:
  1. FORMA: remallado por vóxeles (cierra agujeros y pliegues raros de Tripo) + QuadriFlow (cuadriláteros parejos) a ~N caras.
  2. MANOS: se quita la «manopla» de Tripo y se arman manos nuevas sobre los huesos de los dedos (palma + 5 dedos de 3 falanges,
     prismas de 6 lados que se afinan): cada falange pesa 100 % en su hueso, así que los dedos se mueven con las animaciones.
  3. PESOS: el cuerpo nuevo copia los pesos del original (transferencia por cara más cercana) y se normaliza a 4 huesos.
  4. UV nuevas (proyección inteligente + empaquetado).
  5. (--hornear) COLOR: proyección del color del original sobre la malla nueva (seleccionado → activo, Cycles CPU, sólo
     horneado de texturas). Guantes: tela táctica oscura. NORMAL: grano de tela + costuras suaves. AO de la malla nueva.

Uso: blender -b -P rehacer_personaje.py -- <personaje.glb> <salida/> [--caras N] [--hornear RES MUESTRAS [--mosaico G k | --ensamblar dir G]]
"""
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
GLB, OUT = A[0], A[1]
CARAS = int(A[A.index("--caras") + 1]) if "--caras" in A else 6000
MANOS_GLB = A[A.index("--manos") + 1] if "--manos" in A else None   # manos de Black Veil (fuente/manos/rigde_arms, convertidas a GLB)
MANO_OP = A[A.index("--mano_op") + 1] if "--mano_op" in A else None  # operator.fbx de Black Veil (Mixamo «Ch18»): mano con pesos por dedo
HORNEAR = (int(A[A.index("--hornear") + 1]), int(A[A.index("--hornear") + 2])) if "--hornear" in A else None
MOSAICO = (int(A[A.index("--mosaico") + 1]), int(A[A.index("--mosaico") + 2])) if "--mosaico" in A else None
ENSAMBLAR = (A[A.index("--ensamblar") + 1], int(A[A.index("--ensamblar") + 2])) if "--ensamblar" in A else None
os.makedirs(OUT, exist_ok=True)
NOMBRE = os.path.splitext(os.path.basename(GLB))[0]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
for o in list(bpy.context.scene.objects):
    if o.type == "MESH" and o.parent is None:
        bpy.data.objects.remove(o)                        # esfera suelta que trae el GLB de Mixamo
arm = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"][0]
orig = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
orig.name = "orig"
P = "mixamorig:" if any(b.name.startswith("mixamorig:") for b in arm.data.bones) else "mixamorig_"
AW = arm.matrix_world

def hueso(n):
    b = arm.data.bones.get(P + n)
    return (AW @ b.head_local, AW @ b.tail_local) if b else None

def sel(objs, activo=None):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = activo or objs[0]

# ------------------------------------------------------------------------------------------------ 1. forma
cuerpo = orig.copy(); cuerpo.data = orig.data.copy(); cuerpo.name = "cuerpo"
bpy.context.scene.collection.objects.link(cuerpo)
for m in list(cuerpo.modifiers):
    cuerpo.modifiers.remove(m)
cuerpo.parent = None
cuerpo.matrix_world = orig.matrix_world.copy()
cuerpo.vertex_groups.clear()
sel([cuerpo])
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
alto = max(v.co.z for v in cuerpo.data.vertices) - min(v.co.z for v in cuerpo.data.vertices)
rm = cuerpo.modifiers.new("vox", "REMESH")
rm.mode = "VOXEL"; rm.voxel_size = 0.0055 * alto; rm.adaptivity = 0.0
bpy.ops.object.modifier_apply(modifier="vox")
tri_vox = len(cuerpo.data.polygons)
# QuadriFlow corre como trabajo en segundo plano y en modo -b no termina: se diezma (colapso de aristas, cuida la forma)
d = cuerpo.modifiers.new("dz", "DECIMATE"); d.ratio = min(1.0, CARAS * 2.0 / max(tri_vox * 2, 1)); d.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier="dz")
metodo = "vóxel + diezmado"
# volver a pegar la superficie a la del original (QuadriFlow alisa un poco)
sw = cuerpo.modifiers.new("pegar", "SHRINKWRAP"); sw.target = orig; sw.wrap_method = "NEAREST_SURFACEPOINT"
sel([cuerpo]); bpy.ops.object.modifier_apply(modifier="pegar")
print("forma:", metodo, "vóxel", tri_vox, "→", len(cuerpo.data.polygons), "caras")

# ------------------------------------------------------------------------------------------------ 2. manos
DEDOS = ["Thumb", "Index", "Middle", "Ring", "Pinky"]
def marco_mano(lado):
    w = hueso(lado + "Hand")[0]
    bases = [hueso(lado + "Hand" + d + "1")[0] for d in DEDOS[1:]]
    cen = sum(bases, Vector()) / 4
    fwd = (cen - w).normalized()
    across = (bases[0] - bases[3]); across = (across - fwd * across.dot(fwd)).normalized()
    nor = fwd.cross(across).normalized()
    return w, bases, cen, fwd, across, nor

def prisma(bm, a, b, ra, rb, eje_ref, lados=6, tapa=True):
    d = (b - a).normalized()
    u = eje_ref - d * eje_ref.dot(d)
    if u.length < 1e-6:
        u = d.orthogonal()
    u.normalize(); v = d.cross(u)
    ra_ = [bm.verts.new(a + (u * math.cos(t) + v * math.sin(t)) * ra) for t in [i * 2 * math.pi / lados for i in range(lados)]]
    rb_ = [bm.verts.new(b + (u * math.cos(t) + v * math.sin(t)) * rb) for t in [i * 2 * math.pi / lados for i in range(lados)]]
    for i in range(lados):
        j = (i + 1) % lados
        bm.faces.new([ra_[i], ra_[j], rb_[j], rb_[i]])
    bm.faces.new(list(reversed(ra_)))
    if tapa:   # punta redondeada: un vértice más adelante
        p = bm.verts.new(b + d * rb * 0.9)
        for i in range(lados):
            bm.faces.new([rb_[i], rb_[(i + 1) % lados], p])
    return ra_ + rb_

manos = []
quitar = set()
U = alto     # todo en proporción al alto del modelo (1,0 = 1,74 m)
from mathutils.bvhtree import BVHTree
import mathutils.geometry as G
deps = bpy.context.evaluated_depsgraph_get()
bvh = BVHTree.FromObject(orig, deps)          # superficie del original (posada en reposo): para medir el grosor de cada dedo

def dist_seg(p, a, b):
    t = max(0.0, min(1.0, (p - a).dot(b - a) / max((b - a).length_squared, 1e-12)))
    return (p - (a + (b - a) * t)).length

def radio_medido(a, b, r_def):
    """Grosor real del dedo del original: distancia media del eje del hueso a la superficie (en 3 puntos)."""
    ds = []
    for t in (0.3, 0.5, 0.7):
        q = a + (b - a) * t
        hit = bvh.find_nearest(q)
        if hit and hit[0] is not None:
            ds.append(hit[3])
    r = sum(ds) / len(ds) if ds else r_def
    return max(0.0040 * U, min(r * 1.25, 0.0110 * U))   # algo más grueso: guante

LADOS = 8
for lado in ["Left", "Right"]:
    if hueso(lado + "HandIndex1") is None:
        continue
    w, bases, cen, fwd, across, nor = marco_mano(lado)
    segs = {}
    for d in DEDOS:
        for k in (1, 2, 3):
            h = hueso(lado + "Hand" + d + str(k))
            if h:
                segs[(d, k)] = h
    # 2a. QUITAR SÓLO LOS DEDOS PEGADOS del original (la palma y el puño del guante quedan): un vértice cerca de la mano se va si
    # su segmento más cercano es una falange (dedos: más allá de los nudillos; pulgar: falanges 2 y 3)
    for v in cuerpo.data.vertices:
        if (v.co - cen).length > 0.11 * U:
            continue
        mejor, dm = None, dist_seg(v.co, w, cen)
        for (d, k), (a, b) in segs.items():
            dd = dist_seg(v.co, a, b)
            if dd < dm:
                mejor, dm = (d, k), dd
        if mejor is None:
            continue
        d, k = mejor
        if d == "Thumb":
            if k >= 2:
                quitar.add(v.index)
        elif (v.co - segs[(d, 1)][0]).dot(fwd) > 0.002 * U:
            quitar.add(v.index)
    bm = bmesh.new()
    grupos = {}
    # 2b. dedos nuevos separados: falanges redondeadas (8 lados) con el grosor medido del original, que se afinan hacia la punta
    for d in DEDOS:
        ks = (2, 3) if d == "Thumb" else (1, 2, 3)
        for k in ks:
            if (d, k) not in segs:
                continue
            a, b = segs[(d, k)]
            r = radio_medido(a, b, 0.005 * U)
            if k == ks[0]:
                a = a - (b - a).normalized() * r * 1.2            # entra en la palma: sin hueco en el nudillo
            ra, rb = r, r * 0.9
            vs = prisma(bm, a, b, ra, rb, nor, lados=LADOS, tapa=(k == 3))
            grupos.setdefault(lado + "Hand" + d + str(k), []).extend(vs)
    me = bpy.data.meshes.new("mano_" + lado)
    bm.verts.index_update()
    asign = {}
    for g, vs in grupos.items():
        for v in vs:
            asign[v.index] = g
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("dedos_" + lado, me)
    bpy.context.scene.collection.objects.link(ob)
    for g in set(asign.values()):
        ob.vertex_groups.new(name=P + g)
    for vi, g in asign.items():
        ob.vertex_groups[P + g].add([vi], 1.0, "REPLACE")
    for p in me.polygons:
        p.use_smooth = True
    manos.append(ob)


# 2 bis. MANOS DE BLACK VEIL (sugerencia del dueño): se toma sólo la piel de la mano (sin la manga), se diezma, se encaja sobre la
# mano de cada lado (muñeca, largo, ancho y lado de la palma; la misma malla sirve espejada para la otra mano) y se pesa a los huesos
# de los dedos de Mixamo por cercanía. Reemplaza los dedos procedurales y toda la mano del original (queda el puño de la manga).
if MANOS_GLB:
    import numpy as np
    for m in manos:
        bpy.data.objects.remove(m)
    manos = []
    quitar = set()
    antes = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=MANOS_GLB)
    nuevos = [o for o in bpy.context.scene.objects if o not in antes]
    fuente = sorted([o for o in nuevos if o.type == "MESH" and o.vertex_groups], key=lambda o: o.name)[0]
    # geometría tal como se ve (con su esqueleto) en coordenadas del mundo
    dg = bpy.context.evaluated_depsgraph_get()
    me_ev = bpy.data.meshes.new_from_object(fuente.evaluated_get(dg))
    me_ev.transform(fuente.matrix_world)
    def tono(mat):
        if mat and mat.use_nodes:
            for n in mat.node_tree.nodes:
                if n.type == "BSDF_PRINCIPLED":
                    c = n.inputs["Base Color"].default_value
                    return c[0] - c[1]
        return -1
    piel_i = max(range(len(me_ev.materials)), key=lambda i: tono(me_ev.materials[i]))
    bmh = bmesh.new(); bmh.from_mesh(me_ev)
    manga = [f.calc_center_median() for f in bmh.faces if f.material_index != piel_i]
    c_manga = np.mean(np.array([m_[:] for m_ in manga]), axis=0) if manga else None
    bmesh.ops.delete(bmh, geom=[f for f in bmh.faces if f.material_index != piel_i], context="FACES")
    bmesh.ops.delete(bmh, geom=[v for v in bmh.verts if not v.link_faces], context="VERTS")
    mano_me = bpy.data.meshes.new("mano_bv"); bmh.to_mesh(mano_me); bmh.free()
    for o in nuevos:
        bpy.data.objects.remove(o)
    mano_ob = bpy.data.objects.new("mano_bv", mano_me); bpy.context.scene.collection.objects.link(mano_ob)
    dz = mano_ob.modifiers.new("dz", "DECIMATE"); dz.ratio = min(1.0, 1300.0 / max(len(mano_me.polygons), 1))
    sel([mano_ob]); bpy.ops.object.modifier_apply(modifier="dz")
    V = np.array([v.co[:] for v in mano_me.vertices])
    bmh = bmesh.new(); bmh.from_mesh(mano_me)
    borde = [v.co.copy() for v in bmh.verts if v.is_boundary]; bmh.free()
    # muñeca = el extremo de la piel pegado a la manga; punta = lo más lejos de la manga (dedo mayor)
    dm = np.linalg.norm(V - c_manga, axis=1) if c_manga is not None else np.linalg.norm(V - V.mean(0), axis=1)
    w0 = V[dm <= np.quantile(dm, 0.04)].mean(axis=0)
    punta = V[dm >= np.quantile(dm, 0.98)].mean(axis=0)
    f0 = (punta - w0); L0 = np.linalg.norm(f0); f0 /= L0
    t = (V - w0) @ f0
    lat = (V - w0) - np.outer(t, f0)
    dedos = lat[t > 0.55 * t.max()]
    _, _, vt = np.linalg.svd(dedos - dedos.mean(axis=0), full_matrices=False)
    a0, n0 = vt[0], vt[2]
    a0 = a0 - f0 * (a0 @ f0); a0 /= np.linalg.norm(a0)
    n0 = np.cross(f0, a0)
    # MUÑECA REAL: la parte más angosta entre la manga y la palma (la piel de Black Veil trae un tramo de antebrazo):
    # se corta el antebrazo (queda 1 cm para entrar en el puño) y el largo se mide desde ahí
    tm = t.max(); anchos = []
    for i in range(4, 26):
        sel_ = (t > tm * i / 50.0) & (t < tm * (i + 1) / 50.0)
        if sel_.sum() > 5:
            pa = lat[sel_] @ a0
            anchos.append((np.quantile(pa, 0.95) - np.quantile(pa, 0.05), tm * (i + 0.5) / 50.0))
    t_mu = min(anchos)[1] if anchos else 0.0
    corte = t_mu - 0.08 * (tm - t_mu)          # un poco de muñeca para que entre en el puño
    bmc = bmesh.new(); bmc.from_mesh(mano_me); bmc.verts.ensure_lookup_table()
    bmesh.ops.delete(bmc, geom=[v for v in bmc.verts if (np.array(v.co[:]) - w0) @ f0 < corte], context="VERTS")
    bmc.to_mesh(mano_me); bmc.free()
    V = np.array([v.co[:] for v in mano_me.vertices])
    w0 = w0 + f0 * t_mu
    t = (V - w0) @ f0
    lat = (V - w0) - np.outer(t, f0)
    dedos = lat[t > 0.55 * t.max()]
    banda = (t > 0.2 * t.max()) & (t < 0.6 * t.max())
    la = lat[banda] @ a0
    k = np.argmax(np.abs(la)); signo = np.sign(la[k])
    a0 *= signo; n0 = np.cross(f0, a0)
    pulgar = lat[banda][k]
    palma0 = n0 * (np.sign(pulgar @ n0) or 1.0)
    ancho0 = np.quantile(dedos @ a0, 0.95) - np.quantile(dedos @ a0, 0.05)
    largo0 = t.max()
    print("MANO_BV", "caras", len(mano_me.polygons), "borde", len(borde), "w0", np.round(w0, 4), "punta", np.round(punta, 4), "largo", round(float(largo0), 4), "ancho", round(float(ancho0), 4), "bbox", np.round(V.min(0), 4), np.round(V.max(0), 4))
    F0 = np.stack([f0, a0, palma0])                     # filas: marco de la mano de Black Veil
    for lado in ["Left", "Right"]:
        if hueso(lado + "HandIndex1") is None:
            continue
        w, bases, cen, fwd, across, nor = marco_mano(lado)
        tip = hueso(lado + "HandMiddle3")[1]
        th = hueso(lado + "HandThumb3")[0]
        pal = nor * (1.0 if (th - cen).dot(nor) >= 0 else -1.0)
        largo = (tip - w).dot(fwd) + 0.006 * U
        ancho = (bases[0] - bases[3]).length + 0.012 * U
        s_ = largo / largo0
        sa = max(0.8, min(1.35, ancho / (ancho0 * s_)))
        F = np.stack([np.array(fwd[:]), np.array(across[:]), np.array(pal[:])])
        M = F.T @ np.diag([s_, s_ * sa * 1.08, s_ * 1.3]) @ F0   # guante: algo más ancho y bastante más grueso  # marco BV → marco del personaje, con escala por eje
        espejo = np.linalg.det(M) < 0
        base_w = np.array((w - fwd * 0.004 * U)[:])
        ob = mano_ob.copy(); ob.data = mano_me.copy(); ob.name = "mano_" + lado
        bpy.context.scene.collection.objects.link(ob)
        for v in ob.data.vertices:
            v.co = Vector((M @ (np.array(v.co[:]) - w0) + base_w).tolist())
        if espejo:
            bmx = bmesh.new(); bmx.from_mesh(ob.data); bmesh.ops.reverse_faces(bmx, faces=bmx.faces); bmx.to_mesh(ob.data); bmx.free()
        # quitar la mano del original: más allá de la muñeca (el puño de la manga queda)
        for v in cuerpo.data.vertices:
            rel = v.co - w
            if rel.dot(fwd) > 0.004 * U and rel.length < 0.14 * U:
                quitar.add(v.index)
        # pesos: segmento de hueso más cercano y su vecino, por inverso de la distancia (dedos que se doblan sin cortes)
        segs = {"ForeArm": hueso(lado + "ForeArm"), "Hand": (w, cen)}
        for dd in DEDOS:
            for kk in (1, 2, 3):
                h = hueso(lado + "Hand" + dd + str(kk))
                if h:
                    segs["Hand" + dd + str(kk)] = h
        nombres = list(segs)
        for nme in nombres:
            ob.vertex_groups.new(name=P + lado + nme)
        for v in ob.data.vertices:
            ds = sorted(((dist_seg(v.co, *segs[nme]), nme) for nme in nombres))[:2]
            pesos = [(1.0 / max(dv, 1e-5) ** 4, nme) for dv, nme in ds]
            tot = sum(p_ for p_, _ in pesos)
            for p_, nme in pesos:
                ob.vertex_groups[P + lado + nme].add([v.index], p_ / tot, "REPLACE")
        for p in ob.data.polygons:
            p.use_smooth = True
        manos.append(ob)
    bpy.data.objects.remove(mano_ob)

# 2 ter. MANO DEL OPERADOR DE NEGRO (elegida por el dueño 20/12/2026) CON GUANTE TÁCTICO: operator.fbx de Black Veil (personaje
# Mixamo «Ch18», mismo esqueleto). Se toma la mano + un tramo de antebrazo (el puño del guante), se corta con un PLANO limpio, se
# encaja sobre la mano de cada lado (largo y ancho medidos en los huesos, sin engrosar: el guante va pegado) y se copian sus pesos
# hueso por hueso. La manga del personaje se corta con otro plano un poco antes de la muñeca y se tapa; el puño del guante entra
# en la manga como un cilindro parejo (radio fijado), así la unión queda uniforme. Cada vértice guarda dónde está en la mano
# (hueso, tramo, palma/dorso) para pintar el guante (ver pintar_guante).
mano_fuente = []
if MANO_OP:
    import numpy as np
    for m in manos:
        bpy.data.objects.remove(m)
    manos = []
    quitar = set()
    antes = set(bpy.context.scene.objects)
    bpy.ops.import_scene.fbx(filepath=MANO_OP)
    nuevos = [o for o in bpy.context.scene.objects if o not in antes]
    arm2 = [o for o in nuevos if o.type == "ARMATURE"][0]
    src = [o for o in nuevos if o.type == "MESH"][0]
    arm2.data.pose_position = "REST"
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me_s = bpy.data.meshes.new_from_object(src.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me_s.transform(src.matrix_world)
    P2 = "mixamorig:"
    def hueso2(n):
        b = arm2.data.bones.get(P2 + n)
        return (arm2.matrix_world @ b.head_local, arm2.matrix_world @ b.tail_local) if b else None
    def marco(fh, lado):
        w = fh(lado + "Hand")[0]
        codo = fh(lado + "ForeArm")[0]
        bases = [fh(lado + "Hand" + d + "1")[0] for d in DEDOS[1:]]
        cen = sum(bases, Vector()) / 4
        fwd = (cen - w).normalized()
        ac = bases[0] - bases[3]; ancho = ac.length; ac = (ac - fwd * ac.dot(fwd)).normalized()
        nor = fwd.cross(ac).normalized()
        t3 = fh(lado + "HandMiddle3")[1]
        return w, fwd, ac, nor, (t3 - w).dot(fwd), ancho, (w - codo).normalized(), cen
    gnom = {g.index: g.name for g in src.vertex_groups}
    huesos_destino = {b.name for b in arm.data.bones}
    bmc = bmesh.new(); bmc.from_mesh(cuerpo.data)
    for lado in ["Left", "Right"]:
        ws, fs, as_, ns, ls, an_s, fa_s, _c = marco(hueso2, lado)
        wd, fd, ad, nd, ld, an_d, fa, cen_d = marco(hueso, lado)
        # --- manga del personaje: plano un poco antes de la muñeca, se borra lo que sigue (mano/guante de Tripo)
        xc = -0.06 * ld
        cerca = [f for f in bmc.faces if any((v.co - wd).length < 0.30 * U for v in f.verts)]
        geo = list({v for f in cerca for v in f.verts}) + list({e for f in cerca for e in f.edges}) + cerca
        bmesh.ops.bisect_plane(bmc, geom=geo, dist=1e-6, plane_co=wd + fa * xc, plane_no=fa)
        fuera = [v for v in bmc.verts if (v.co - wd).dot(fa) > xc + 1e-5 and (v.co - wd).length < 0.30 * U]
        bmesh.ops.delete(bmc, geom=fuera, context="VERTS")
        anillo = [v for v in bmc.verts if abs((v.co - wd).dot(fa) - xc) < 1e-4 and (v.co - wd).length < 0.2 * U]
        c_s = sum((v.co for v in anillo), Vector()) / max(len(anillo), 1)
        r_s = sorted(((v.co - c_s) - fa * (v.co - c_s).dot(fa)).length for v in anillo)[len(anillo) // 2] if anillo else 0.03 * U
        # --- mano del operador: mano + dedos + tramo de antebrazo, cortada con un plano 0,35 del largo de la mano antes de la muñeca
        claves = {P2 + lado + "Hand", P2 + lado + "ForeArm"} | {P2 + lado + "Hand" + d + str(k) for d in DEDOS for k in (1, 2, 3, 4)}
        dentro = set()
        for v in me_s.vertices:
            pm = sum(g.weight for g in v.groups if gnom.get(g.group) in claves)
            tot = sum(g.weight for g in v.groups) or 1.0
            if pm / tot >= 0.5 and (v.co - ws).dot(fa_s) > -0.6 * ls:
                dentro.add(v.index)
        bm = bmesh.new(); bm.from_mesh(me_s); bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in dentro], context="VERTS")
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-6,
                               plane_co=ws - fa_s * 0.35 * ls, plane_no=fa_s, clear_inner=True)
        # piezas sueltas (restos de manga): quedarse con la isla más grande
        islas = []; vistos = set()
        for v in bm.verts:
            if v in vistos: continue
            pila = [v]; isla = []
            vistos.add(v)
            while pila:
                a = pila.pop(); isla.append(a)
                for e in a.link_edges:
                    b = e.other_vert(a)
                    if b not in vistos:
                        vistos.add(b); pila.append(b)
            islas.append(isla)
        islas.sort(key=len, reverse=True)
        bmesh.ops.delete(bm, geom=[v for isla in islas[1:] for v in isla], context="VERTS")
        s = ld / ls; sa = max(0.85, min(1.25, (an_d / an_s) / s))
        F0 = Matrix((fs, as_, ns)); F = Matrix((fd, ad, nd))
        M = F.transposed() @ Matrix.Diagonal((s, s * sa, s * sa)) @ F0
        for v in bm.verts:
            v.co = wd + M @ (v.co - ws)
        # puño parejo: dentro de la manga y hasta la muñeca, un cilindro de radio fijo (≤ 90 % de la boca de la manga)
        def radial(co):
            r = co - c_s; return r - fa * r.dot(fa)
        rw = [radial(v.co).length for v in bm.verts if 0.03 * ld < (v.co - wd).dot(fa) < 0.08 * ld]
        r_w = sorted(rw)[len(rw) // 2] if rw else r_s * 0.8
        r_p = min(r_w * 1.02, 0.9 * r_s)
        for v in bm.verts:
            x = (v.co - wd).dot(fa)
            if x < 0.05 * ld:
                k = 1.0 if x < 0.0 else 1.0 - x / (0.05 * ld)
                rv = radial(v.co); L = rv.length
                if L > 1e-6:
                    v.co += rv * ((r_p / L - 1.0) * k)
        me_h = bpy.data.meshes.new("mano_" + lado); bm.to_mesh(me_h); bm.free()
        ob = bpy.data.objects.new("mano_" + lado, me_h)
        bpy.context.scene.collection.objects.link(ob)
        if np.linalg.det(np.array(M)) < 0:
            me_h.flip_normals()
        # pesos del operador, renombrados al prefijo de nuestro esqueleto
        for idx, nme in gnom.items():
            dst = P + nme[len(P2):] if nme.startswith(P2) else nme
            if dst in huesos_destino and nme[len(P2):].startswith(lado):
                ob.vertex_groups.new(name=dst)
        mapa = {g.name: g for g in ob.vertex_groups}
        bm2 = bmesh.new(); bm2.from_mesh(me_h); dl = bm2.verts.layers.deform.verify()
        pesos_v = [{gnom[k]: w for k, w in v[dl].items() if k in gnom} for v in bm2.verts]
        bm2.verts.layers.deform.remove(dl)
        bm2.to_mesh(me_h); bm2.free()
        for i, pw in enumerate(pesos_v):
            pw = {P + n[len(P2):]: w for n, w in pw.items() if (P + n[len(P2):]) in mapa}
            tot = sum(pw.values())
            if tot <= 0:
                pw = {P + lado + "Hand": 1.0}; tot = 1.0
            for n, w in pw.items():
                mapa[n].add([i], w / tot, "REPLACE")
        # dónde está cada vértice en la mano (para el diseño del guante)
        segs = [(0.0, hueso(lado + "ForeArm")), (1.0, (wd, cen_d))]
        for fi, dd in enumerate(DEDOS):
            for kk in (1, 2, 3):
                h = hueso(lado + "Hand" + dd + str(kk))
                if h: segs.append((10.0 * (fi + 1) + kk, h))
        dorso = nd if nd.z > 0 else -nd                    # pose T de Mixamo: palmas hacia abajo
        me_h.update()
        vals = {n: [0.0] * len(me_h.vertices) for n in ("g_seg", "g_t", "g_lado", "g_x", "g_y", "g_k")}
        xk = (cen_d - wd).dot(fd)
        for v in me_h.vertices:
            best = None
            for sid, (a, b) in segs:
                ab = b - a; t = max(0.0, min(1.0, (v.co - a).dot(ab) / max(ab.length_squared, 1e-12)))
                d_ = (v.co - (a + ab * t)).length
                if best is None or d_ < best[0]: best = (d_, sid, t)
            x = (v.co - wd).dot(fa)
            sid, t = best[1], best[2]
            if x < 0.02 * ld: sid, t = 0.0, max(0.0, min(1.0, 1.0 + x / (0.35 * ld)))
            vals["g_seg"][v.index] = sid
            vals["g_t"][v.index] = t
            vals["g_lado"][v.index] = v.normal.dot(dorso)
            vals["g_x"][v.index] = x / ld
            vals["g_y"][v.index] = (v.co - wd).dot(ad) / an_d
            vals["g_k"][v.index] = ((v.co - wd).dot(fd) - xk) / ld          # 0 = línea de nudillos
        for n_, vv in vals.items():
            me_h.attributes.new(n_, "FLOAT", "POINT")
            me_h.attributes[n_].data.foreach_set("value", vv)
        for p in me_h.polygons:
            p.use_smooth = True
        print("MANO_OP", lado, "caras", len(me_h.polygons), "escala", round(s, 4), "ancho", round(sa, 3),
              "manga r", round(r_s / U, 4), "puño r", round(r_p / U, 4))
        manos.append(ob)
    bmc.to_mesh(cuerpo.data); bmc.free()
    bpy.data.objects.remove(src); bpy.data.objects.remove(arm2)

bm = bmesh.new(); bm.from_mesh(cuerpo.data); bm.verts.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[bm.verts[i] for i in quitar], context="VERTS")
# cerrar los huecos que dejan los dedos quitados (bordes abiertos): tapas planas, los dedos nuevos entran por ahí
borde = [e for e in bm.edges if e.is_boundary]
if borde:
    bmesh.ops.holes_fill(bm, edges=borde, sides=0)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
bm.to_mesh(cuerpo.data); bm.free()
print("manos: quitados", len(quitar), "vértices de dedos pegados; dedos nuevos", [len(m.data.polygons) for m in manos], "caras")

# ------------------------------------------------------------------------------------------------ 3. pesos
dt = cuerpo.modifiers.new("pesos", "DATA_TRANSFER")
dt.object = orig; dt.use_vert_data = True; dt.data_types_verts = {"VGROUP_WEIGHTS"}
dt.vert_mapping = "POLYINTERP_NEAREST"; dt.layers_vgroup_select_src = "ALL"; dt.layers_vgroup_select_dst = "NAME"
sel([cuerpo]); bpy.ops.object.datalayout_transfer(modifier="pesos"); bpy.ops.object.modifier_apply(modifier="pesos")
bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4)
bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
for p in cuerpo.data.polygons:
    p.use_smooth = True
# materiales: 0 = cuerpo (color proyectado), 1 = guante
mc = bpy.data.materials.new("p_cuerpo"); mg = bpy.data.materials.new("p_guante")
cuerpo.data.materials.clear(); cuerpo.data.materials.append(mc); cuerpo.data.materials.append(mg)
for p in cuerpo.data.polygons:
    p.material_index = 0
for m in manos:
    m.data.materials.clear(); m.data.materials.append(mc); m.data.materials.append(mg)
    for p in m.data.polygons:
        p.material_index = 1
sel([cuerpo] + manos, cuerpo)
bpy.ops.object.join()
nuevo = bpy.context.view_layer.objects.active
nuevo.name = NOMBRE + "_nuevo"
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode="OBJECT")
wn = nuevo.modifiers.new("wn", "WEIGHTED_NORMAL"); wn.keep_sharp = True
bpy.ops.object.modifier_apply(modifier="wn")

# ------------------------------------------------------------------------------------------------ 4. UV
while nuevo.data.uv_layers:
    nuevo.data.uv_layers.remove(nuevo.data.uv_layers[0])
nuevo.data.uv_layers.new(name="UV")
# cuerpo (material 0) y guante (material 1) en espacios UV separados: el guante tiene su propia textura
for idx in (0, 1):
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT")
    nuevo.active_material_index = idx; bpy.ops.object.material_slot_select()
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, margin=0.004 if idx == 0 else 0.01)
bpy.ops.object.mode_set(mode="OBJECT")
tris = len(nuevo.data.polygons)
print("TRIANGULOS", NOMBRE, len(orig.data.polygons), "→", tris)

# guante táctico negro pintado en su textura (guante.py)
def nodo(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        setattr(n, k, v)
    return n
def imagen_desde(nombre, arr, dato=False):
    R_ = arr.shape[0]
    im = bpy.data.images.new(nombre, R_, R_, alpha=False)
    if dato:
        im.colorspace_settings.name = "Non-Color"
    import numpy as _np
    im.pixels.foreach_set(_np.dstack([arr, _np.ones(arr.shape[:2], _np.float32)]).astype(_np.float32).ravel())
    im.filepath_raw = os.path.join(OUT, nombre + ".png"); im.file_format = "PNG"; im.save()
    return im
mat_guante = None
if MANO_OP:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import guante
    gc, go, gn, _m = guante.pintar(nuevo.data, 1024)
    ig = {"color": imagen_desde(NOMBRE + "_guante_color", gc), "orm": imagen_desde(NOMBRE + "_guante_orm", go, True),
          "normal": imagen_desde(NOMBRE + "_guante_normal", gn, True)}
    mat_guante = bpy.data.materials.new("guante"); mat_guante.use_nodes = True; nt = mat_guante.node_tree
    b = nt.nodes["Principled BSDF"]
    t1 = nodo(nt, "ShaderNodeTexImage"); t1.image = ig["color"]
    t2 = nodo(nt, "ShaderNodeTexImage"); t2.image = ig["normal"]
    t3 = nodo(nt, "ShaderNodeTexImage"); t3.image = ig["orm"]
    nm = nodo(nt, "ShaderNodeNormalMap"); sp = nodo(nt, "ShaderNodeSeparateColor")
    nt.links.new(t1.outputs[0], b.inputs["Base Color"]); nt.links.new(t2.outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"]); nt.links.new(t3.outputs[0], sp.inputs[0])
    nt.links.new(sp.outputs[1], b.inputs["Roughness"]); b.inputs["Metallic"].default_value = 0.0
    nuevo.data.materials[1] = mat_guante
    print("GUANTE pintado", int(_m.sum()), "píxeles")

# al esqueleto
nuevo.parent = arm
am = nuevo.modifiers.new("Armature", "ARMATURE"); am.object = arm

def exportar(nombre):
    orig.hide_set(True)
    sel([arm, nuevo], nuevo)
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, nombre), export_format="GLB", use_selection=True,
                              export_skins=True, export_animations=False, export_image_format="AUTO")
    orig.hide_set(False)

if HORNEAR is None:
    exportar(NOMBRE + "_geo.glb")
    json.dump({"personaje": NOMBRE, "tri_original": len(orig.data.polygons), "tri_nuevo": tris, "forma": metodo},
              open(os.path.join(OUT, NOMBRE + "_geo.json"), "w"))
    print("LISTO (sólo forma)")
    sys.exit(0)

# ------------------------------------------------------------------------------------------------ 5. hornear (Cycles CPU, sólo texturas)
import numpy as np
RES, MUESTRAS = HORNEAR
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = MUESTRAS
sc.render.bake.margin = 8

def imagen(nombre, dato=False):
    im = bpy.data.images.new(nombre, RES, RES, alpha=False, float_buffer=False)
    if dato:
        im.colorspace_settings.name = "Non-Color"
    return im

def guardar(im, nombre):
    im.filepath_raw = os.path.join(OUT, nombre); im.file_format = "PNG"; im.save()

def nodo(nt, tipo, **kw):
    n = nt.nodes.new(tipo)
    for k, v in kw.items():
        setattr(n, k, v)
    return n

# 5a. el original emite su propio color (para proyectarlo tal cual, sin luces)
tex_orig = None
for m in orig.data.materials:
    for n in m.node_tree.nodes:
        if n.type == "TEX_IMAGE" and n.image:
            tex_orig = n.image
mo = bpy.data.materials.new("orig_emite"); mo.use_nodes = True; nt = mo.node_tree; nt.nodes.clear()
o_ = nodo(nt, "ShaderNodeOutputMaterial"); em = nodo(nt, "ShaderNodeEmission"); ti = nodo(nt, "ShaderNodeTexImage"); ti.image = tex_orig
nt.links.new(ti.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], o_.inputs[0])
orig.data.materials.clear(); orig.data.materials.append(mo)

# 5b. la malla nueva: un material de horneado con la imagen destino activa + relieve de tela (para NORMAL)
def mat_destino(im, tela=False):
    m = bpy.data.materials.new("destino"); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    if tela:
        tc = nodo(nt, "ShaderNodeTexCoord")
        # tejido: dos ruidos finos estirados en direcciones cruzadas + arrugas grandes suaves
        mp1 = nodo(nt, "ShaderNodeMapping"); mp1.inputs["Scale"].default_value = (2600.0, 2600.0, 300.0)
        mp2 = nodo(nt, "ShaderNodeMapping"); mp2.inputs["Scale"].default_value = (300.0, 2600.0, 2600.0)
        n1 = nodo(nt, "ShaderNodeTexNoise"); n2 = nodo(nt, "ShaderNodeTexNoise"); n3 = nodo(nt, "ShaderNodeTexNoise")
        n3.inputs["Scale"].default_value = 60.0; n3.inputs["Detail"].default_value = 3.0
        for mp, n in ((mp1, n1), (mp2, n2)):
            nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], n.inputs["Vector"])
            n.inputs["Scale"].default_value = 1.0; n.inputs["Detail"].default_value = 1.0
        nt.links.new(tc.outputs["Object"], n3.inputs["Vector"])
        s1 = nodo(nt, "ShaderNodeMath", operation="ADD"); nt.links.new(n1.outputs["Fac"], s1.inputs[0]); nt.links.new(n2.outputs["Fac"], s1.inputs[1])
        s2 = nodo(nt, "ShaderNodeMath", operation="MULTIPLY_ADD"); s2.inputs[1].default_value = 3.0
        nt.links.new(n3.outputs["Fac"], s2.inputs[0]); nt.links.new(s1.outputs[0], s2.inputs[2])
        bu = nodo(nt, "ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.35; bu.inputs["Distance"].default_value = 0.0006 * U
        nt.links.new(s2.outputs[0], bu.inputs["Height"]); nt.links.new(bu.outputs[0], b.inputs["Normal"])
    t = nodo(nt, "ShaderNodeTexImage"); t.image = im
    nt.nodes.active = t
    return m

descarte = bpy.data.images.new("descarte", 16, 16)
mat_desc = bpy.data.materials.new("descarte"); mat_desc.use_nodes = True
_t = mat_desc.node_tree.nodes.new("ShaderNodeTexImage"); _t.image = descarte; mat_desc.node_tree.nodes.active = _t
def poner(m, final=False):
    """Material 0 = cuerpo (se hornea); material 1 = guante (ya pintado: durante el horneado escribe en una imagen de descarte)."""
    nuevo.data.materials[0] = m
    if len(nuevo.data.materials) > 1:
        nuevo.data.materials[1] = (mat_guante or mat_desc) if final else mat_desc

def bake(tipo, im, desde_original=False, **kw):
    sel([orig, nuevo] if desde_original else [nuevo], nuevo)
    b = sc.render.bake
    b.use_selected_to_active = desde_original
    if desde_original:
        b.cage_extrusion = 0.012 * U; b.max_ray_distance = 0.04 * U
    bpy.ops.object.bake(type=tipo, **kw)

# Pose de reposo para hornear (sin el modificador de esqueleto)
nuevo.modifiers["Armature"].show_render = False; nuevo.modifiers["Armature"].show_viewport = False
for mod in orig.modifiers:
    mod.show_render = False; mod.show_viewport = False

I = {}
I["col"] = imagen(NOMBRE + "_col"); poner(mat_destino(I["col"])); bake("EMIT", I["col"], desde_original=True)
I["ao"] = imagen(NOMBRE + "_ao", True); poner(mat_destino(I["ao"])); bake("AO", I["ao"])
I["nor"] = imagen(NOMBRE + "_nor", True); poner(mat_destino(I["nor"], tela=True)); bake("NORMAL", I["nor"], normal_space="TANGENT")

def px(im):
    a = np.empty(RES * RES * 4, dtype=np.float32); im.pixels.foreach_get(a); return a.reshape(RES, RES, 4)
col = px(I["col"]); ao = px(I["ao"])
# color final: el del original con la oclusión suave ya metida (el juego no tiene luces) y un poco más de contraste
c = col[..., :3]
c = np.clip((c - 0.5) * 1.08 + 0.5, 0, 1) * (ao[..., :1] * 0.45 + 0.55)
out = np.dstack([c, np.ones((RES, RES, 1), np.float32)]).ravel()
fin_c = imagen(NOMBRE + "_color"); fin_c.pixels.foreach_set(out); guardar(fin_c, NOMBRE + "_color.png")
orm = np.dstack([ao[..., 0] * 0.6 + 0.4, np.full((RES, RES), 0.85, np.float32), np.zeros((RES, RES), np.float32), np.ones((RES, RES), np.float32)])
fin_o = imagen(NOMBRE + "_orm", True); fin_o.pixels.foreach_set(orm.ravel()); guardar(fin_o, NOMBRE + "_orm.png")
guardar(I["nor"], NOMBRE + "_normal.png")

# GLB final con las texturas (material simple) y el esqueleto
m = bpy.data.materials.new(NOMBRE + "_real"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
t1 = nodo(nt, "ShaderNodeTexImage"); t1.image = bpy.data.images.load(os.path.join(OUT, NOMBRE + "_color.png"))
t2 = nodo(nt, "ShaderNodeTexImage"); t2.image = bpy.data.images.load(os.path.join(OUT, NOMBRE + "_normal.png")); t2.image.colorspace_settings.name = "Non-Color"
nm = nodo(nt, "ShaderNodeNormalMap")
nt.links.new(t1.outputs[0], b.inputs["Base Color"]); nt.links.new(t2.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
b.inputs["Roughness"].default_value = 0.85
poner(m, final=True)
nuevo.modifiers["Armature"].show_render = True; nuevo.modifiers["Armature"].show_viewport = True
exportar(NOMBRE + "_real.glb")
json.dump({"personaje": NOMBRE, "tri_original": len(orig.data.polygons), "tri_nuevo": tris, "forma": metodo, "res": RES,
           "muestras": MUESTRAS}, open(os.path.join(OUT, NOMBRE + "_real.json"), "w"))
print("LISTO", NOMBRE)
