"""blender -b -P build.py -- <modulo> <salida_glb> [<salida_hornear>] [--modo juego|alta] [--render <dir>]

Construye un fusil (o el juego de accesorios comunes, módulo «comun») y exporta:
  * modo «juego» (por defecto): un GLB por pieza CON UV (un atlas por fusil: todas sus piezas comparten las mismas texturas)
    y tangentes, + manifest.json. Es lo que va al teléfono: pocos polígonos.
  * <salida_hornear>/<id>_<modo>.glb: TODAS las piezas juntas, cada objeto con nombre «<pieza>__<n>», en el marco del fusil.
    Cinema3DSHR (prerender/fusiles/hornear_fusil.py) hornea la versión «alta» sobre la «juego» con esos nombres como pareja.
  * modo «alta»: sólo el GLB de horneado (biseles reales, tornillos, marcas, cortes finos). No va al juego.
Cada fusil es un módulo (rpr.py, savage.py, comun.py…) con ID, NAME, CATEGORY y build_all() → (piezas, marcadores).
Registro de módulos: MODS abajo."""
import bpy, math, bmesh, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import importlib
import lib

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODO = "juego"
if "--modo" in args:
    i = args.index("--modo")
    MODO = args[i + 1]
    del args[i:i + 2]
REN = ""
if "--render" in args:
    i = args.index("--render")
    REN = os.path.abspath(args[i + 1])
    del args[i:i + 2]
lib.MODO = MODO

# módulo de cada fusil (el nombre del archivo .py): se agregan acá
MODS = ["rpr", "savage", "comun", "bergara", "howa", "tikka", "remington700p", "cz600", "mossberg", "fn_spr", "remington700mlr", "steyr_ssg69", "sako_trg22", "sig_ssg3000", "m24", "m40", "frf2", "m21", "psl", "sv98", "m76", "l42a1", "l96a1", "trg42", "ssg08", "ultima_ratio", "awm", "axmc", "mrad", "b98b", "trg_m10", "t5000", "l115a3", "l118a1", "m40a5", "mk13", "m2010", "c14", "blaser_t2", "m200", "sr25", "m110", "g28", "mk12", "c20", "svd", "svch", "vss", "svu", "qbu88", "dsr1", "srs", "wa2000", "psg1", "msg90", "m14ebr", "axsr", "ax50", "aw50", "tac50", "hecate2", "m82", "m95", "m99", "ntw20", "alligator", "anzio20", "rafaga", "gemelo", "alquimia",
        "lynx", "hti", "vykhlop", "badnews", "tac338", "minihecate", "ballista", "msr", "dvl10", "mk20", "sigcross", "modular"]
nombre = args[0] if args and args[0] in MODS else "rpr"
if args and args[0] in MODS:
    args = args[1:]
MOD = importlib.import_module(nombre)
for m in ("rpr", nombre):
    importlib.reload(importlib.import_module(m))
MOD = importlib.import_module(nombre)
RID = getattr(MOD, "ID", "rpr")
RNAME = getattr(MOD, "NAME", "Ruger Precision Rifle")
RCAT = getattr(MOD, "CATEGORY", 1)
OUT = os.path.abspath(args[0]) if args else "/tmp/" + RID
HOR = os.path.abspath(args[1]) if len(args) > 1 else ""
os.makedirs(OUT, exist_ok=True)
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
lib.MATS.clear()
parts, mark = MOD.build_all()
GRIP = mark["Grip"].copy() if "Grip" in mark else Vector()

def gl(v):          # Blender (marco del fusil) -> glTF / Godot, con origen en la empuñadura
    return [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]

# ------------------------------------------------------------------------------------------------ objetos con nombre fijo
# (pareja alta ↔ juego para el horneado: mismo nombre en las dos corridas)
for pid, p in parts.items():
    vivos = []
    for k, o in enumerate(p["objs"]):
        if o is None or o.name not in bpy.data.objects:
            continue
        o.name = "%s__%d" % (pid, k)
        o.data.name = o.name
        vivos.append(o)
    p["objs"] = vivos

def aplicar(o):
    """Aplica los modificadores (bisel, cortes) y triangula: la malla del GLB es exactamente la del horneado."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    for m in list(o.modifiers):
        o.modifiers.remove(m)
    old = o.data
    o.data = me
    me.name = o.name
    bpy.data.meshes.remove(old)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    bm.to_mesh(me)
    bm.free()
    if MODO == "alta":
        # Normales de la fuente del horneado (el paso por bmesh pierde las «endurecidas» del bisel):
        # bordes vivos > 31°, y las caras grandes mandan (ponderado por área) → caras planas limpias y
        # biseles redondeados, sin las rayas en abanico que si no se hornean en el mapa normal.
        me.set_sharp_from_angle(angle=math.radians(31))
        w = o.modifiers.new("normales", "WEIGHTED_NORMAL")
        w.mode = "FACE_AREA"
        w.weight = 100
        w.keep_sharp = True
        dg = bpy.context.evaluated_depsgraph_get()
        me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.remove(w)
        o.data = me2
        bpy.data.meshes.remove(me)
        me2.name = o.name

todos = [o for p in parts.values() for o in p["objs"] if o.type == "MESH"]
for o in todos:
    aplicar(o)
for o in list(bpy.data.objects):        # cortadores y restos ocultos
    if o.type == "MESH" and o not in todos:
        bpy.data.objects.remove(o)

# ------------------------------------------------------------------------------------------------ UV: un atlas por fusil
if MODO == "juego":
    bpy.ops.object.select_all(action="DESELECT")
    for o in todos:
        o.select_set(True)
        while o.data.uv_layers:
            o.data.uv_layers.remove(o.data.uv_layers[0])
        o.data.uv_layers.new(name="UV")
    bpy.context.view_layer.objects.active = todos[0]
    bpy.ops.object.mode_set(mode="EDIT")          # edición de varios objetos a la vez: un solo empaquetado
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(rotate=True, margin=0.004, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")
    # densidad: px de textura (4096) por metro, para el documento y los chequeos
    area3 = sum(p.area for o in todos for p in o.data.polygons)
    area_uv = 0.0
    for o in todos:
        uv = o.data.uv_layers.active.data
        for p in o.data.polygons:
            a = [uv[i].uv for i in p.loop_indices]
            area_uv += abs(sum(a[i].x * a[(i + 1) % len(a)].y - a[(i + 1) % len(a)].x * a[i].y for i in range(len(a)))) / 2
    DENS = math.sqrt(area_uv / max(area3, 1e-9)) * 4096
    print("ATLAS %s: %.3f m² de superficie, %.0f%% del atlas usado, %.0f px/m a 4096 (%.0f a 2048)" % (RID, area3, area_uv * 100, DENS, DENS / 2))

# ------------------------------------------------------------------------------------------------ GLB del horneado (todo junto)
if HOR:
    os.makedirs(HOR, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in todos:
        o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.join(HOR, "%s_%s.glb" % (RID, MODO)), use_selection=True, export_apply=False,
                              export_format="GLB", export_yup=True, export_materials="EXPORT", export_normals=True,
                              export_texcoords=(MODO == "juego"), export_tangents=False)
    print("HORNEAR", os.path.join(HOR, "%s_%s.glb" % (RID, MODO)), len(todos), "objetos")
    json.dump({"id": RID, "empunadura": gl(GRIP)}, open(os.path.join(HOR, "%s_marco.json" % RID), "w"))   # fotos de estudio: las piezas del marco del fusil van con el origen en la empuñadura
if MODO == "alta":
    print("ALTA ok", RID, lib.tris(todos), "triángulos")
    sys.exit(0)

# ------------------------------------------------------------------------------------------------ un GLB por pieza + manifiesto
manifest = {"id": RID, "name": RNAME, "category": RCAT, "atlas": RID, "atlas_m2": round(area3, 4), "atlas_uv": round(area_uv, 4),
            "markers": {}, "parts": {}}
for k, v in mark.items():
    manifest["markers"][k] = gl(v - GRIP)
for pid, p in parts.items():
    objs = p["objs"]
    if p["frame"] == "rifle":
        for o in objs:
            o.location -= GRIP
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, pid + ".glb"), use_selection=True, export_apply=True, export_format="GLB",
                              export_yup=True, export_materials="EXPORT", export_normals=True, export_texcoords=True,
                              export_tangents=True)
    info = dict(p["info"])
    for key in ("muzzle", "eye"):
        if key in info:
            v = Vector(info[key])
            info[key] = gl(v - GRIP) if p["frame"] == "rifle" else gl(v)
    manifest["parts"][pid] = {"slot": p["slot"], "name": p["name"], "frame": p["frame"], "tris": lib.tris(objs), **info}
    if p["frame"] == "rifle":
        for o in objs:
            o.location += GRIP
    print(f"{pid:28s} {manifest['parts'][pid]['tris']:6d} tris  {p['name']}")
manifest["tris_total"] = sum(v["tris"] for v in manifest["parts"].values())
json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w"), indent=1, ensure_ascii=False)
print("JUEGO ok", RID, manifest["tris_total"], "triángulos en", len(parts), "piezas")
if REN:
    os.makedirs(REN, exist_ok=True)
    import render
    importlib.reload(render)
    render.run(parts, mark, REN, getattr(MOD, "RENDER", None))
