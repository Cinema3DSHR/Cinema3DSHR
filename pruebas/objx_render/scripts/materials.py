import bpy
from nodes_util import *
from common import CELL_W, CELL_H, BX0

def facade(name, seed=None, lit_base=0.10, lit_span=0.55, haze_strength=0.9, wall_tint=None):
    """Fachada procedural en coordenadas del MUNDO (la cuadrícula de ventanas es continua entre piezas): ventanas encendidas / oscuras
    con reflejo, losas, pilastras, suciedad vertical. Para las caras laterales usa Y como coordenada horizontal."""
    m = new_mat(name)
    nt = m.node_tree
    geo = node(nt, "ShaderNodeNewGeometry")
    oi = node(nt, "ShaderNodeObjectInfo")
    sp = node(nt, "ShaderNodeSeparateXYZ")
    sn = node(nt, "ShaderNodeSeparateXYZ")
    link(nt, geo.outputs["Position"], sp.inputs[0])
    link(nt, geo.outputs["Normal"], sn.inputs[0])
    ax = M(nt, "ABSOLUTE", sn.outputs[0])
    ay = M(nt, "ABSOLUTE", sn.outputs[1])
    az = M(nt, "ABSOLUTE", sn.outputs[2])
    side = M(nt, "GREATER_THAN", ax, ay)
    u = M(nt, "ADD", sp.outputs[0], M(nt, "MULTIPLY", M(nt, "SUBTRACT", sp.outputs[1], sp.outputs[0]), side))
    z = sp.outputs[2]
    if seed is None:
        cw = M(nt, "ADD", 2.5, M(nt, "MULTIPLY", M(nt, "FRACT", M(nt, "MULTIPLY", oi.outputs["Random"], 7.31)), 3.4))
        ch = M(nt, "ADD", 3.2, M(nt, "MULTIPLY", M(nt, "FRACT", M(nt, "MULTIPLY", oi.outputs["Random"], 13.7)), 1.0))
    else:
        cw, ch = CELL_W, CELL_H
    us = M(nt, "DIVIDE", M(nt, "SUBTRACT", u, BX0), cw)
    vs = M(nt, "DIVIDE", z, ch)
    cu = M(nt, "FLOOR", us)
    cv = M(nt, "FLOOR", vs)
    fu = M(nt, "FRACT", us)
    fv = M(nt, "FRACT", vs)
    seed_v = oi.outputs["Random"] if seed is None else val(nt, seed)
    top = M(nt, "GREATER_THAN", az, 0.6)
    g = M(nt, "MULTIPLY",
          M(nt, "MULTIPLY", M(nt, "GREATER_THAN", fu, 0.10), M(nt, "LESS_THAN", fu, 0.90)),
          M(nt, "MULTIPLY", M(nt, "GREATER_THAN", fv, 0.12), M(nt, "LESS_THAN", fv, 0.88)))
    inside = M(nt, "MULTIPLY", g, M(nt, "MULTIPLY", M(nt, "SUBTRACT", 1.0, top), M(nt, "GREATER_THAN", z, 3.4)))

    def noise3(ox, oy, oz):
        c = node(nt, "ShaderNodeCombineXYZ")
        sock(nt, c.inputs[0], M(nt, "ADD", cu, M(nt, "MULTIPLY", seed_v, ox)))
        sock(nt, c.inputs[1], M(nt, "ADD", cv, oy))
        sock(nt, c.inputs[2], M(nt, "ADD", M(nt, "MULTIPLY", side, 7.0), oz))
        w = node(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D")
        link(nt, c.outputs[0], w.inputs[0])
        return w.outputs["Value"]
    h1 = noise3(31.7, 0.0, 0.0)
    h2 = noise3(11.3, 17.0, 3.0)
    h3 = noise3(5.9, 41.0, 9.0)
    plit = M(nt, "ADD", lit_base, M(nt, "MULTIPLY", seed_v, lit_span))
    lit = M(nt, "LESS_THAN", h1, plit)
    # color de la luz: cálida / blanca / fría
    ramp = node(nt, "ShaderNodeValToRGB")
    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].color = (1.0, 0.55, 0.22, 1)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (1.0, 0.82, 0.55, 1)
    e3 = ramp.color_ramp.elements.new(0.82)
    e3.color = (0.62, 0.78, 1.0, 1)
    link(nt, h3, ramp.inputs[0])
    frame = M(nt, "MAXIMUM", M(nt, "LESS_THAN", M(nt, "ABSOLUTE", M(nt, "SUBTRACT", fu, 0.5)), 0.022),
              M(nt, "LESS_THAN", M(nt, "ABSOLUTE", M(nt, "SUBTRACT", fv, 0.64)), 0.018))
    nf = node(nt, "ShaderNodeTexNoise")
    nf.inputs["Scale"].default_value = 3.0
    nf.inputs["Detail"].default_value = 2.0
    cf = node(nt, "ShaderNodeCombineXYZ")
    link(nt, M(nt, "ADD", fu, M(nt, "MULTIPLY", h1, 9.0)), cf.inputs[0])
    link(nt, fv, cf.inputs[1])
    link(nt, h2, cf.inputs[2])
    link(nt, cf.outputs[0], nf.inputs["Vector"])
    furn = M(nt, "SUBTRACT", 1.0, M(nt, "MULTIPLY", 0.5, M(nt, "MULTIPLY", M(nt, "LESS_THAN", fv, 0.4), M(nt, "LESS_THAN", nf.outputs["Fac"], 0.5))))
    grad = M(nt, "ADD", 0.45, M(nt, "MULTIPLY", fv, 0.9))
    strength = M(nt, "MULTIPLY", M(nt, "MULTIPLY", M(nt, "ADD", 0.7, M(nt, "MULTIPLY", M(nt, "MULTIPLY", h2, h2), 3.4)), grad), furn)
    em = emission(nt, ramp.outputs[0], strength)
    # cortina / persiana: franja oscura en la parte alta de algunas ventanas
    gl = M(nt, "MULTIPLY", M(nt, "MULTIPLY", h3, M(nt, "SUBTRACT", 1.0, fv)), 0.16)
    glass = principled(nt, base=(0.012, 0.016, 0.024, 1), rough=0.035, spec=0.8, emit=(0.95, 0.52, 0.34, 1), emit_strength=gl)
    win = mix(nt, lit, glass.outputs[0], em.outputs[0])
    # relieve: ventanas hundidas
    bump = node(nt, "ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.7
    bump.inputs["Distance"].default_value = 0.35
    link(nt, M(nt, "SUBTRACT", 1.0, inside), bump.inputs["Height"])
    # hormigón: color por edificio + manchas verticales
    tint = wall_tint or (0.34, 0.31, 0.29)
    n1 = node(nt, "ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.35
    n1.inputs["Detail"].default_value = 8.0
    comb = node(nt, "ShaderNodeCombineXYZ")
    link(nt, M(nt, "MULTIPLY", u, 1.0), comb.inputs[0])
    link(nt, M(nt, "MULTIPLY", sp.outputs[1], 0.0), comb.inputs[1])
    link(nt, M(nt, "MULTIPLY", z, 0.05), comb.inputs[2])
    link(nt, comb.outputs[0], n1.inputs["Vector"])
    streak = node(nt, "ShaderNodeValToRGB")
    streak.color_ramp.elements[0].color = (tint[0] * 0.45, tint[1] * 0.45, tint[2] * 0.45, 1)
    streak.color_ramp.elements[1].color = (tint[0] * 1.35, tint[1] * 1.35, tint[2] * 1.3, 1)
    link(nt, n1.outputs["Fac"], streak.inputs[0])
    wall = principled(nt, base=(0.3, 0.3, 0.3, 1), rough=0.88, spec=0.2)
    mulcol = node(nt, "ShaderNodeMix")
    mulcol.data_type = "RGBA"
    mulcol.blend_type = "MULTIPLY"
    mulcol.inputs[0].default_value = 1.0
    link(nt, streak.outputs[0], mulcol.inputs[6])
    sock(nt, mulcol.inputs[7], (1, 1, 1, 1))
    link(nt, mulcol.outputs[2], wall.inputs["Base Color"])
    # losas: línea horizontal más oscura bajo cada ventana
    roof = principled(nt, base=(0.10, 0.10, 0.10, 1), rough=0.95, spec=0.1)
    # losa más clara bajo cada ventana
    slab = M(nt, "MULTIPLY", M(nt, "LESS_THAN", fv, 0.12), M(nt, "GREATER_THAN", z, 3.4))
    wall2 = principled(nt, base=(tint[0] * 1.5, tint[1] * 1.45, tint[2] * 1.4, 1), rough=0.9, spec=0.2)
    link(nt, bump.outputs["Normal"], wall2.inputs["Normal"])
    wallm = mix(nt, slab, wall.outputs[0], wall2.outputs[0])
    framesh = principled(nt, base=(0.025, 0.027, 0.03, 1), rough=0.4, metal=0.6, spec=0.5)
    link(nt, bump.outputs["Normal"], framesh.inputs["Normal"])
    inside_g = M(nt, "MULTIPLY", inside, M(nt, "SUBTRACT", 1.0, frame))
    inside_f = M(nt, "MULTIPLY", inside, frame)
    wallf = mix(nt, inside_f, wallm.outputs[0], framesh.outputs[0])
    surf = mix(nt, inside_g, wallf.outputs[0], win.outputs[0])
    for p in (wall, glass):
        link(nt, bump.outputs["Normal"], p.inputs["Normal"])
    surf = mix(nt, top, surf.outputs[0], roof.outputs[0])
    final = haze(nt, surf.outputs[0], haze_strength)
    out(nt, final)
    return m

def simple(name, base, rough=0.7, metal=0.0, spec=0.4, emit=None, emit_strength=0.0, haze_strength=None, bump_noise=0.0):
    m = new_mat(name)
    nt = m.node_tree
    p = principled(nt, base=base, rough=rough, metal=metal, spec=spec, emit=emit, emit_strength=emit_strength)
    s = p.outputs[0]
    if haze_strength:
        s = haze(nt, s, haze_strength)
    out(nt, s)
    return m

def emissive(name, color, strength, haze_strength=0.0):
    m = new_mat(name)
    nt = m.node_tree
    e = emission(nt, color, strength)
    s = e.outputs[0]
    if haze_strength:
        s = haze(nt, s, haze_strength)
    out(nt, s)
    return m

def glass_pane(name):
    """Vidrio del ventanal: casi transparente, con reflejo (capa de la ventana)."""
    m = new_mat(name)
    nt = m.node_tree
    t = node(nt, "ShaderNodeBsdfTransparent")
    g = node(nt, "ShaderNodeBsdfGlossy")
    g.inputs["Roughness"].default_value = 0.03
    g.inputs["Color"].default_value = (0.8, 0.85, 0.95, 1)
    fr = node(nt, "ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = 1.45
    f = M(nt, "ADD", 0.05, M(nt, "MULTIPLY", fr.outputs[0], 0.9))
    s = mix(nt, f, t.outputs[0], g.outputs[0])
    out(nt, s.outputs[0])
    return m

def sky_world(scene, sun_az_deg=32.0, sun_el_deg=3.6):
    """Cielo de atardecer (Nishita) + capa de nubes planar iluminada por el sol bajo."""
    import math
    w = bpy.data.worlds.new("Cielo")
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    sky = node(nt, "ShaderNodeTexSky", sky_type="NISHITA")
    sky.sun_elevation = math.radians(sun_el_deg)
    sky.sun_rotation = math.radians(sun_az_deg)
    sky.sun_size = math.radians(0.7)
    sky.air_density = 1.6
    sky.dust_density = 3.2
    sky.ozone_density = 2.0
    sky.altitude = 70.0
    tc = node(nt, "ShaderNodeTexCoord")
    sepd = node(nt, "ShaderNodeSeparateXYZ")
    link(nt, tc.outputs["Generated"], sepd.inputs[0])
    dz = M(nt, "ADD", M(nt, "MAXIMUM", sepd.outputs[2], 0.0), 0.09)
    comb = node(nt, "ShaderNodeCombineXYZ")
    link(nt, M(nt, "DIVIDE", sepd.outputs[0], dz), comb.inputs[0])
    link(nt, M(nt, "DIVIDE", sepd.outputs[1], dz), comb.inputs[1])
    nz = node(nt, "ShaderNodeTexNoise", noise_dimensions="3D")
    nz.inputs["Scale"].default_value = 1.1
    nz.inputs["Detail"].default_value = 10.0
    nz.inputs["Roughness"].default_value = 0.62
    nz.inputs["Distortion"].default_value = 0.6
    link(nt, comb.outputs[0], nz.inputs["Vector"])
    nz2 = node(nt, "ShaderNodeTexNoise", noise_dimensions="3D")
    nz2.inputs["Scale"].default_value = 3.2
    nz2.inputs["Detail"].default_value = 6.0
    link(nt, comb.outputs[0], nz2.inputs["Vector"])
    cov = M(nt, "ADD", M(nt, "MULTIPLY", nz.outputs["Fac"], 0.8), M(nt, "MULTIPLY", nz2.outputs["Fac"], 0.2))
    ramp = node(nt, "ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.46
    ramp.color_ramp.elements[1].position = 0.62
    link(nt, cov, ramp.inputs[0])
    fade = M(nt, "MINIMUM", M(nt, "MULTIPLY", sepd.outputs[2], 5.0), 1.0)
    cmask = M(nt, "MULTIPLY", ramp.outputs[0], fade)
    sdir = (math.cos(math.radians(sun_el_deg)) * math.sin(math.radians(sun_az_deg)),
            math.cos(math.radians(sun_el_deg)) * math.cos(math.radians(sun_az_deg)),
            math.sin(math.radians(sun_el_deg)))
    vd = node(nt, "ShaderNodeVectorMath", operation="DOT_PRODUCT")
    link(nt, tc.outputs["Generated"], vd.inputs[0])
    vd.inputs[1].default_value = sdir
    sunk = M(nt, "POWER", M(nt, "MAXIMUM", vd.outputs["Value"], 0.0), 3.0)
    crt = node(nt, "ShaderNodeValToRGB")
    crt.color_ramp.elements[0].color = (0.10, 0.07, 0.16, 1)
    crt.color_ramp.elements[1].position = 1.0
    crt.color_ramp.elements[1].color = (2.6, 0.85, 0.30, 1)
    e2 = crt.color_ramp.elements.new(0.45)
    e2.color = (0.55, 0.22, 0.28, 1)
    thick = M(nt, "SUBTRACT", 1.0, M(nt, "MULTIPLY", cov, 0.55))
    link(nt, M(nt, "MINIMUM", M(nt, "ADD", sunk, M(nt, "MULTIPLY", thick, 0.25)), 1.0), crt.inputs[0])
    se = node(nt, "ShaderNodeBackground")
    link(nt, sky.outputs[0], se.inputs[0])
    cb = node(nt, "ShaderNodeBackground")
    link(nt, crt.outputs[0], cb.inputs[0])
    mm = mix(nt, cmask, se.outputs[0], cb.outputs[0])
    o = node(nt, "ShaderNodeOutputWorld")
    link(nt, mm.outputs[0], o.inputs[0])
    scene.world = w
    return w
