import bpy

def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    return m

def node(nt, typ, **kw):
    n = nt.nodes.new(typ)
    for k, v in kw.items():
        setattr(n, k, v)
    return n

def link(nt, a, b):
    nt.links.new(a, b)

def val(nt, v):
    n = nt.nodes.new("ShaderNodeValue")
    n.outputs[0].default_value = v
    return n.outputs[0]

def M(nt, op, a=None, b=None, c=None, clamp=False):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, bpy.types.NodeSocket):
            nt.links.new(v, n.inputs[i])
        else:
            n.inputs[i].default_value = v
    return n.outputs[0]

def sock(nt, s, v):
    if isinstance(v, bpy.types.NodeSocket):
        nt.links.new(v, s)
    else:
        s.default_value = v

def principled(nt, base=(0.5, 0.5, 0.5, 1), rough=0.6, metal=0.0, spec=0.5, emit=None, emit_strength=0.0, alpha=1.0):
    p = nt.nodes.new("ShaderNodeBsdfPrincipled")
    sock(nt, p.inputs["Base Color"], base)
    sock(nt, p.inputs["Roughness"], rough)
    sock(nt, p.inputs["Metallic"], metal)
    for k in ("Specular IOR Level", "Specular"):
        if k in p.inputs:
            sock(nt, p.inputs[k], spec)
            break
    if emit is not None:
        sock(nt, p.inputs["Emission Color"], emit)
        sock(nt, p.inputs["Emission Strength"], emit_strength)
    sock(nt, p.inputs["Alpha"], alpha)
    return p

def emission(nt, color, strength):
    e = nt.nodes.new("ShaderNodeEmission")
    sock(nt, e.inputs["Color"], color)
    sock(nt, e.inputs["Strength"], strength)
    return e

def mix(nt, fac, a, b):
    m = nt.nodes.new("ShaderNodeMixShader")
    sock(nt, m.inputs[0], fac)
    nt.links.new(a, m.inputs[1])
    nt.links.new(b, m.inputs[2])
    return m

def mixrgb(nt, fac, a, b, blend="MIX"):
    m = nt.nodes.new("ShaderNodeMix")
    m.data_type = "RGBA"
    m.blend_type = blend
    sock(nt, m.inputs[0], fac)
    sock(nt, m.inputs[6], a)
    sock(nt, m.inputs[7], b)
    return m.outputs[2]

def out(nt, shader):
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(shader, o.inputs["Surface"])
    return o

HAZE_D = 2100.0
HAZE_COL = (0.72, 0.42, 0.34, 1.0)

def haze(nt, shader_out, strength=0.9, color=HAZE_COL, dist=HAZE_D):
    """Perspectiva atmosférica en el sombreador: mezcla hacia el color de la bruma según la distancia a la cámara (no usa volúmenes:
    así las capas por separado coinciden exactamente al recomponerlas)."""
    cd = nt.nodes.new("ShaderNodeCameraData")
    d = M(nt, "DIVIDE", cd.outputs["View Distance"], dist)
    nd = M(nt, "MULTIPLY", d, -1.0)
    ex = M(nt, "POWER", 2.71828, nd)
    fog = M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, ex), strength)
    e = emission(nt, color, 1.0)
    m = mix(nt, fog, shader_out, e.outputs[0])
    return m.outputs[0]
