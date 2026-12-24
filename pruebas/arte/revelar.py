"""ARTE DE PRESENTACIÓN · revelado: promedia los EXR de cada semilla, saca el ruido (OpenImageDenoise), pone la niebla por distancia sobre
el cielo HDRI, resplandor en las luces, color y viñeta. Uso: blender -b -P revelar.py -- <toma> <salida.png> <a.exr> [b.exr …]
(arte.py usa la misma cadena en las pruebas chicas)."""
import bpy, sys, os, json, math

def lin(c): return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)

def nodos(sc, T, exrs):
    sc.use_nodes = True; t = sc.node_tree; t.nodes.clear(); L = t.links.new
    def N(k, **kw):
        n = t.nodes.new("CompositorNode" + k)
        for a, b in kw.items(): setattr(n, a, b)
        return n
    if exrs is None:
        rl = N("RLayers"); img, alfa, mist, env = rl.outputs["Image"], rl.outputs["Alpha"], rl.outputs["Mist"], rl.outputs["Env"]
    else:
        def capa(suf):
            r = None
            for i, f in enumerate(exrs):
                im = bpy.data.images.load(f, check_existing=True); n = N("Image", image=im); s = [o for o in n.outputs if o.name.split(".")[-1] == suf or o.name == suf]
                if not s: raise SystemExit("falta la pasada " + suf + " en " + f + ": " + str([o.name for o in n.outputs]))
                q = s[0]
                if suf in ("Env", "Denoising Albedo"):                          # el disco del sol de algunos cielos se pasa del EXR de 16 bits (infinito) y el resplandor lo contagia: todo negro
                    tope = 400.0 if suf == "Env" else 1.0; se = N("SeparateColor"); co = N("CombineColor"); L(q, se.inputs[0])      # (con «oscurecer» no alcanza: 0 × infinito = NaN)
                    for c_ in range(3): mi = N("Math", operation="MINIMUM"); mi.inputs[1].default_value = tope; L(se.outputs[c_], mi.inputs[0]); L(mi.outputs[0], co.inputs[c_])
                    q = co.outputs[0]
                if r is None: r = q
                else:
                    m = N("MixRGB"); m.inputs[0].default_value = 1.0 / (i + 1); L(r, m.inputs[1]); L(q, m.inputs[2]); r = m.outputs[0]
            return r
        comb = capa("Combined"); alfa0 = capa_alfa = None
        dn = N("Denoise"); dn.use_hdr = True; dn.prefilter = "ACCURATE"; L(comb, dn.inputs["Image"]); L(capa("Denoising Normal"), dn.inputs["Normal"]); L(capa("Denoising Albedo"), dn.inputs["Albedo"]); img = dn.outputs[0]
        sp = N("SeparateColor"); L(comb, sp.inputs[0]); alfa = sp.outputs["Alpha"]; mist = capa("Mist"); env = capa("Env")
    g = T.get("revelado", {}); nb = T.get("niebla", {})
    # niebla por distancia sobre las cosas (el cielo ya trae la suya)
    # todo premultiplicado: lo de adelante × (1 − niebla) + color × niebla × cobertura, y el cielo (pasada Env, que ya trae su parte) se SUMA: sin borde oscuro
    k = N("Math", operation="MULTIPLY"); k.inputs[1].default_value = nb.get("fuerza", 0.8); L(mist, k.inputs[0])
    cn = N("MixRGB", blend_type="MULTIPLY"); cn.inputs[0].default_value = 1.0; cn.inputs[1].default_value = tuple(nb.get("color", [0.5, 0.5, 0.5])) + (1,); L(alfa, cn.inputs[2])
    mx = N("MixRGB"); L(k.outputs[0], mx.inputs[0]); L(img, mx.inputs[1]); L(cn.outputs[0], mx.inputs[2])
    ao = N("MixRGB", blend_type="ADD"); ao.inputs[0].default_value = 1.0; L(mx.outputs[0], ao.inputs[1]); L(env, ao.inputs[2]); x = ao.outputs[0]
    gl = N("Glare", glare_type="FOG_GLOW", quality="HIGH", threshold=g.get("umbral", 1.2), size=8, mix=g.get("resplandor", -0.75)); L(x, gl.inputs[0]); x = gl.outputs[0]
    cb = N("ColorBalance", correction_method="LIFT_GAMMA_GAIN"); cb.lift = g.get("sombras", [1, 1, 1]); cb.gamma = g.get("medios", [1, 1, 1]); cb.gain = g.get("luces", [1, 1, 1]); L(x, cb.inputs[1]); x = cb.outputs[0]
    hs = N("HueSat"); hs.inputs["Saturation"].default_value = g.get("sat", 1.05); L(x, hs.inputs["Image"]); x = hs.outputs[0]
    # viñeta
    el = N("EllipseMask"); el.width = 1.05; el.height = 1.05; bl = N("Blur", filter_type="FAST_GAUSS", use_relative=True, factor_x=22, factor_y=22, aspect_correction="NONE"); L(el.outputs[0], bl.inputs[0])
    mr = N("MapRange"); mr.inputs[3].default_value = 1.0 - g.get("vineta", 0.45); mr.inputs[4].default_value = 1.0; L(bl.outputs[0], mr.inputs[0]); mv = N("MixRGB", blend_type="MULTIPLY"); mv.inputs[0].default_value = 1.0; L(x, mv.inputs[1]); L(mr.outputs[0], mv.inputs[2]); x = mv.outputs[0]
    c = N("Composite"); L(x, c.inputs[0])
    vs = sc.view_settings; vs.view_transform = "AgX"; vs.look = g.get("aspecto", "AgX - Medium High Contrast"); vs.exposure = g.get("exposicion", 0.0)
    sc.render.image_settings.color_mode = "RGB"

if __name__ == "__main__":
    A = sys.argv[sys.argv.index("--") + 1:]; T = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "arte.json")))[A[0]]
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = [int(x) for x in (os.environ.get("RES") or json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pedido.json")))["res"]).split(",")]; sc.render.resolution_percentage = 100
    cd = bpy.data.cameras.new("c"); co = bpy.data.objects.new("c", cd); sc.collection.objects.link(co); sc.camera = co
    sc.render.engine = "BLENDER_WORKBENCH"; nodos(sc, T, A[2:]); sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"; sc.render.filepath = A[1]; bpy.ops.render.render(write_still=True); print("REVELADA", A[0], len(A) - 2)
