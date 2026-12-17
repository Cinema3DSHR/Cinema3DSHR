"""Arma la HACIENDA LA ROCA (instalación grande + mina en la roca) en Blender a partir de data/maps/hacienda.json del juego.
Uso:  blender -b -P escena.py -- hacienda.json hacienda.blend      (o como módulo bpy: sys.argv = ["x", "--", json, salida])
Mismo método que C90: todo sale de la MISMA descripción que usa Godot para las colisiones (lo que se ve es lo que choca).
Lo nuevo: el macizo de roca de la mina («s": "roca", trozos de 4 × 4 m con la función de altura de `mina`), techos simulados sobre
las galerías (la cámara no los ve: adentro de la mina sólo alumbran los faroles) y las luces que trae el JSON.
Texturas: Poly Haven (CC0), carpeta tex/ (python3 bajar_texturas.py). Sin efectos de Godot: toda la luz la calcula Cycles."""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector, noise

a = sys.argv[sys.argv.index("--") + 1:]
SPEC, OUT = a[0], a[1]
HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
S = json.load(open(SPEC))
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ------------------------------------------------------------------ materiales:  nombre → (textura | None, tinte, metros por repetición, rugosidad×, metal, normal)
M = {
    # pisos de la casa
    "madera_calida": ("brown_planks_03", (1.35, 1.05, 0.8), 1.6, 1.0, 0, 1.0),
    "madera_laminada": ("laminate_floor_02", (1.0, 1.0, 1.0), 1.6, 1.0, 0, 1.0),
    "parquet": ("herringbone_parquet", (1.0, 0.95, 0.88), 1.2, 1.0, 0, 1.0),
    "terrazo": ("terrazzo_tiles", (1.0, 1.0, 1.0), 1.4, 1.0, 0, 1.0),
    "baldosa": ("interior_tiles", (1.0, 1.0, 1.0), 1.2, 0.9, 0, 1.0),
    "baldosa_gris": ("interior_tiles", (0.72, 0.85, 0.95), 1.0, 0.6, 0, 1.0),
    "marmol": ("marble_01", (1.0, 0.98, 0.95), 2.0, 0.5, 0, 0.6),
    "marmol_oscuro": ("marble_01", (0.32, 0.24, 0.2), 1.0, 0.5, 0, 0.6),
    "hormigon": ("garage_floor", (1.0, 1.0, 1.0), 3.0, 1.0, 0, 1.0),
    "hormigon_pintado": ("concrete_wall_008", (0.72, 0.78, 0.74), 2.0, 1.0, 0, 0.6),
    "piedra_piso": ("stone_tiles_02", (1.0, 0.96, 0.9), 2.0, 1.0, 0, 1.0),
    # exterior
    "tierra": ("dry_ground_01", (1.05, 0.95, 0.82), 3.0, 1.0, 0, 1.0),
    "grava": ("gravel_floor_02", (1.0, 1.0, 1.0), 2.2, 1.0, 0, 1.0),
    "adoquin": ("cobblestone_floor_08", (1.0, 0.97, 0.92), 2.5, 1.0, 0, 1.0),
    "deck": ("wood_floor_deck", (1.0, 0.95, 0.88), 2.0, 1.0, 0, 1.0),
    "vereda": ("concrete_pavers", (1.0, 0.98, 0.94), 3.2, 1.0, 0, 0.7),
    "piedra_muro": ("medieval_blocks_02", (1.0, 0.96, 0.9), 2.0, 1.0, 0, 1.0),
    "piedra_zocalo": ("medieval_blocks_02", (0.62, 0.6, 0.58), 1.6, 1.0, 0, 1.0),
    "cantero": ("medieval_blocks_02", (0.9, 0.86, 0.8), 1.6, 1.0, 0, 1.0),
    "piedra_clara": ("concrete_wall_008", (1.05, 1.0, 0.94), 1.6, 0.9, 0, 0.6),
    "corteza": ("rough_wood", (0.55, 0.42, 0.32), 1.0, 1.0, 0, 1.0),
    "follaje": ("forrest_ground_01", (0.32, 0.62, 0.22), 1.2, 1.0, 0, 0.6),
    "hoja": ("forrest_ground_01", (0.3, 0.7, 0.25), 0.8, 1.0, 0, 0.5),
    # mina
    "roca": ("rock_face_03", (0.95, 0.85, 0.74), 3.0, 1.0, 0, 1.2),
    "tierra_mina": ("dirt_floor", (0.85, 0.72, 0.58), 2.4, 1.0, 0, 1.0),
    "madera_mina": ("weathered_brown_planks", (0.95, 0.8, 0.62), 1.2, 1.0, 0, 1.0),
    "tablon": ("weathered_brown_planks", (0.9, 0.78, 0.62), 1.6, 1.0, 0, 1.0),
    "durmiente": ("rough_wood", (0.6, 0.48, 0.38), 1.0, 1.0, 0, 1.0),
    "riel": ("rusty_metal_02", (0.8, 0.75, 0.72), 0.6, 0.8, 0.6, 0.6),
    "oxido": ("rusty_metal_02", (1.0, 0.92, 0.85), 1.0, 1.0, 0.4, 1.0),
    "mineral": ("aerial_rocks_02", (0.55, 0.5, 0.45), 0.8, 1.0, 0, 1.0),
    # paredes y muebles
    "pared": ("white_stucco", (0.97, 0.95, 0.9), 1.6, 1.0, 0, 0.8),
    "pared_ext": ("plastered_wall_02", (1.0, 0.92, 0.78), 1.6, 1.0, 0, 0.8),
    "madera_clara": ("oak_veneer_01", (1.0, 0.95, 0.88), 1.0, 0.9, 0, 1.0),
    "madera_oscura": ("dark_wood", (0.9, 0.82, 0.75), 1.0, 0.9, 0, 1.0),
    "cuero": ("leather_white", (0.42, 0.24, 0.13), 0.8, 0.9, 0, 1.0),
    "tela_gris": ("rough_linen", (0.58, 0.6, 0.64), 0.7, 1.0, 0, 1.0),
    "tela_azul": ("rough_linen", (0.2, 0.36, 0.62), 0.7, 1.0, 0, 1.0),
    "tela_roja": ("rough_linen", (0.62, 0.16, 0.14), 0.7, 1.0, 0, 1.0),
    "sabana": ("rough_linen", (0.95, 0.95, 0.93), 0.6, 1.0, 0, 0.6),
    "cojin": ("rough_linen", (0.85, 0.62, 0.2), 0.5, 1.0, 0, 1.0),
    "alfombra": ("wool_boucle", (0.78, 0.7, 0.58), 0.9, 1.0, 0, 1.0),
    "alfombra_roja": ("wool_boucle", (0.55, 0.1, 0.08), 0.9, 1.0, 0, 1.0),
    "paño_verde": ("wool_boucle", (0.02, 0.38, 0.28), 0.5, 1.0, 0, 0.5),
    "mueble_cocina": ("oak_veneer_01", (0.92, 0.92, 0.92), 1.0, 0.7, 0, 1.0),
    "mesada": ("marble_01", (0.9, 0.9, 0.92), 1.2, 0.4, 0, 0.3),
    "puerta": ("oak_veneer_01", (0.85, 0.72, 0.58), 0.8, 0.8, 0, 1.0),
    "caja_madera": ("weathered_brown_planks", (1.1, 0.95, 0.75), 0.8, 1.0, 0, 1.0),
    "caja_militar": ("rough_wood", (0.42, 0.48, 0.3), 0.8, 1.0, 0, 1.0),
    "acero": (None, (0.78, 0.8, 0.82), 1, 0.35, 1.0, 0),
    "acero_puerta": ("rusty_metal_02", (0.55, 0.58, 0.6), 1.2, 0.7, 0.7, 0.5),
    "metal": (None, (0.85, 0.85, 0.88), 1, 0.25, 1.0, 0),
    "metal_pintado": (None, (0.3, 0.34, 0.3), 1, 0.55, 0.3, 0),
    "locker": (None, (0.36, 0.42, 0.36), 1, 0.45, 0.5, 0),
    "rack": (None, (0.05, 0.05, 0.06), 1, 0.4, 0.6, 0),
    "baranda": (None, (0.1, 0.1, 0.11), 1, 0.4, 0.8, 0),
    "barril_azul": (None, (0.06, 0.2, 0.55), 1, 0.4, 0.2, 0),
    "caja_carton": (None, (0.6, 0.45, 0.28), 1, 0.9, 0, 0),
    "pintura_negra": (None, (0.015, 0.015, 0.018), 1, 0.18, 0.6, 0),
    "pintura_gris": (None, (0.35, 0.37, 0.4), 1, 0.2, 0.6, 0),
    "pintura_verde": (None, (0.16, 0.2, 0.1), 1, 0.4, 0.3, 0),
    "goma": (None, (0.02, 0.02, 0.02), 1, 0.85, 0, 0),
    "parabrisas": (None, (0.02, 0.03, 0.04), 1, 0.05, 0.2, 0),
    "ceramica": (None, (0.96, 0.96, 0.95), 1, 0.15, 0, 0),
    "agua": (None, (0.25, 0.5, 0.6), 1, 0.03, 0, 0),
    "marco": (None, (0.9, 0.9, 0.88), 1, 0.5, 0, 0),
    "maceta": (None, (0.7, 0.36, 0.22), 1, 0.8, 0, 0),
    "lampara": (None, (1.0, 0.85, 0.6), 1, 0.5, 0, 0),
    "farol": (None, (1.0, 0.72, 0.4), 1, 0.3, 0, 0),
    "led": (None, (0.1, 0.9, 0.3), 1, 0.5, 0, 0),
    "pantalla": (None, (0.01, 0.01, 0.015), 1, 0.08, 0, 0),
    "notebook": (None, (0.1, 0.1, 0.12), 1, 0.3, 0.5, 0),
    "taco": (None, (0.6, 0.42, 0.22), 1, 0.4, 0, 0),
    "bola_blanca": (None, (0.95, 0.95, 0.9), 1, 0.12, 0, 0),
    "bola_a": (None, (0.8, 0.1, 0.08), 1, 0.12, 0, 0), "bola_b": (None, (0.95, 0.75, 0.1), 1, 0.12, 0, 0),
    "bola_c": (None, (0.1, 0.2, 0.7), 1, 0.12, 0, 0), "bola_d": (None, (0.05, 0.05, 0.05), 1, 0.12, 0, 0),
    "bola_e": (None, (0.1, 0.5, 0.2), 1, 0.12, 0, 0), "bola_f": (None, (0.85, 0.4, 0.1), 1, 0.12, 0, 0),
    "libro_a": (None, (0.6, 0.15, 0.12), 1, 0.7, 0, 0), "libro_b": (None, (0.15, 0.3, 0.55), 1, 0.7, 0, 0),
    "libro_c": (None, (0.2, 0.45, 0.25), 1, 0.7, 0, 0), "libro_d": (None, (0.8, 0.7, 0.4), 1, 0.7, 0, 0),
}
BOX = {"roca", "follaje", "hoja", "corteza", "mineral", "hoja_seca"}   # proyección triplanar (coordenadas del mundo): sin estiramientos en las caras de la roca
# casa abandonada (v2)
M.update({
    "arpillera": ("rough_linen", (0.62, 0.52, 0.36), 0.5, 1.0, 0, 1.2),
    "yeso_caido": ("white_stucco", (0.7, 0.68, 0.64), 0.8, 1.0, 0, 1.0),
    "tabla": ("weathered_brown_planks", (0.8, 0.7, 0.58), 1.2, 1.0, 0, 1.0),
    "sabana_sucia": ("rough_linen", (0.62, 0.58, 0.48), 0.6, 1.0, 0, 0.8),
    "quemado": ("rusty_metal_02", (0.18, 0.15, 0.13), 1.2, 1.0, 0.3, 1.2),
    "papel": (None, (0.82, 0.8, 0.74), 1, 0.7, 0, 0),
    "mancha": (None, (0.16, 0.035, 0.025), 1, 0.35, 0, 0),
    "mancha_aceite": (None, (0.02, 0.02, 0.02), 1, 0.15, 0, 0),
    "mancha_agua": (None, (0.09, 0.08, 0.07), 1, 0.1, 0, 0),
    "metal_oscuro": (None, (0.12, 0.11, 0.1), 1, 0.4, 0.8, 0),
    "vidrio_roto": (None, (0.75, 0.82, 0.85), 1, 0.05, 0, 0),
    "brasas": (None, (1.0, 0.35, 0.06), 1, 0.9, 0, 0),
    "baliza": (None, (0.4, 0.05, 0.04), 1, 0.3, 0, 0),
    "vela": (None, (0.92, 0.88, 0.75), 1, 0.6, 0, 0),
    "hoja_seca": ("forrest_ground_01", (0.45, 0.32, 0.18), 0.8, 1.0, 0, 0.5),
    "llama": (None, (1.0, 0.5, 0.1), 1, 1.0, 0, 0),
})

# ------------------------------------------------------------------ ESTILOS de iluminación (variable de entorno ESTILO). «dia» = la versión de revisión v1.
# Cada tipo de luz del JSON (lampara, emergencia, vela, fuego, farol): fracción que queda prendida (según su "azar"), multiplicador de fuerza y color.
ESTILOS = {
    "dia": {"sol": (6.0, (1.0, 0.94, 0.84), 46, 215), "cielo": ((0.62, 0.76, 1.0), 1.3), "niebla": 0.0, "sucio": 0.0, "exp": 0.5,
            "luces": {"lampara": (1.0, 1.0, (1.0, 0.82, 0.6)), "farol": (1.0, 1.0, (1.0, 0.68, 0.36))}},
    # 1. LUNA: noche con luna fría que entra por las ventanas; casi todo apagado, alguna lámpara que quedó y velas de sobrevivientes
    "luna": {"sol": (1.1, (0.52, 0.64, 1.0), 58, 200), "cielo": ((0.012, 0.018, 0.04), 1.0), "niebla": 0.0035, "niebla_col": (0.55, 0.65, 1.0),
             "sucio": 1.0, "exp": 1.3, "baliza": 0.0,
             "luces": {"lampara": (0.12, 0.15, (1.0, 0.6, 0.3)), "vela": (0.6, 0.8, (1.0, 0.55, 0.2)), "fuego": (0.5, 1.0, (1.0, 0.45, 0.12)),
                       "farol": (0.25, 0.06, (1.0, 0.62, 0.3))}},
    # 2. EMERGENCIA: se cortó la luz; sólo balizas rojas en los pasillos y algún farol de la mina en rojo
    "roja": {"sol": (0.08, (0.45, 0.55, 1.0), 52, 200), "cielo": ((0.004, 0.005, 0.01), 1.0), "niebla": 0.005, "niebla_col": (1.0, 0.75, 0.75),
             "sucio": 1.0, "exp": 1.5, "baliza": 18.0,
             "luces": {"emergencia": (1.0, 2.2, (1.0, 0.04, 0.02)), "vela": (0.3, 1.0, (1.0, 0.5, 0.2)),
                       "farol": (0.4, 0.06, (1.0, 0.12, 0.04)), "lampara": (0.05, 0.3, (1.0, 0.1, 0.05))}},
    # 3. FUEGO: tambores encendidos afuera, velas por toda la casa, humo; oscuridad casi total entre los focos
    "fuego": {"sol": (0.0, (0.45, 0.55, 1.0), 52, 200), "cielo": ((0.003, 0.003, 0.006), 1.0), "niebla": 0.007, "niebla_col": (1.0, 0.8, 0.6),
              "sucio": 1.0, "exp": 1.4, "baliza": 0.0,
              "luces": {"vela": (1.0, 1.2, (1.0, 0.45, 0.12)), "fuego": (1.0, 3.0, (1.0, 0.4, 0.08)), "farol": (0.5, 0.1, (1.0, 0.5, 0.18))}},
    # 4. AMANECER CON NIEBLA: luz gris y fría, sol rasante, niebla espesa; todo apagado
    "amanecer": {"sol": (1.6, (0.72, 0.8, 1.0), 70, 120), "cielo": ((0.16, 0.19, 0.25), 0.8), "niebla": 0.014, "niebla_col": (0.8, 0.85, 0.92),
                 "sucio": 1.0, "exp": 0.7, "baliza": 0.0,
                 "luces": {"farol": (0.3, 0.3, (1.0, 0.65, 0.35))}},
    # 5. NOCTURNO (pedido del dueño 17/12/2026): noche con luna fuerte y cielo azulado (lados claros y oscuros bien marcados, se ve para jugar),
    # algunas lámparas cálidas prendidas, balizas rojas apenas como acento, fogatas y faroles del patio y de la mina. Sin niebla (el horneado la ve igual en todas las caras).
    "nocturno": {"sol": (2.6, (0.55, 0.68, 1.0), 48, 215), "cielo": ((0.035, 0.05, 0.1), 1.0), "niebla": 0.0, "niebla_col": (0.6, 0.7, 1.0),
                 "sucio": 0.8, "exp": 1.2, "baliza": 3.0,
                 "luces": {"lampara": (0.5, 1.0, (1.0, 0.78, 0.5)), "emergencia": (1.0, 0.35, (1.0, 0.08, 0.04)), "vela": (0.7, 1.0, (1.0, 0.6, 0.25)),
                           "fuego": (1.0, 1.7, (1.0, 0.5, 0.15)), "farol": (0.8, 0.45, (1.0, 0.7, 0.38))}},
}
ESTILO = os.environ.get("ESTILO", "dia")
E = ESTILOS[ESTILO]
SUCIO = E["sucio"]

_imgs, _mats = {}, {}

def img(tex, kind, color):
    p = os.path.join(TEX, tex, kind + ".jpg")
    if not os.path.exists(p):
        return None
    if p not in _imgs:
        im = bpy.data.images.load(p)
        im.colorspace_settings.name = "sRGB" if color else "Non-Color"
        _imgs[p] = im
    return _imgs[p]

def mat(name):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bs.outputs["BSDF"], out.inputs["Surface"])
    if name == "vidrio":
        bs.inputs["Base Color"].default_value = (0.8, 0.92, 1.0, 1)
        bs.inputs["Roughness"].default_value = 0.03
        bs.inputs["Transmission Weight"].default_value = 1.0
        bs.inputs["IOR"].default_value = 1.0
        _mats[name] = m
        return m
    tex, tint, scale, rough, metal, nk = M[name]
    bs.inputs["Roughness"].default_value = min(rough, 1.0) if tex is None else 0.6
    bs.inputs["Metallic"].default_value = metal
    if name in ("lampara", "led", "farol", "brasas", "llama", "vela", "baliza"):
        em = {"lampara": 0.6 if ESTILO == "dia" else 0.0, "led": 2.0, "farol": 6.0 if ESTILO in ("dia", "fuego", "luna", "nocturno") else 1.0,
              "brasas": 0.0 if ESTILO in ("dia", "amanecer") else 4.0, "llama": 12.0, "vela": 0.0 if ESTILO in ("dia", "amanecer", "roja") else 1.5,
              "baliza": E.get("baliza", 0.0)}[name]
        col_e = {"vela": (1.0, 0.7, 0.35), "baliza": (1.0, 0.05, 0.02)}.get(name, tint)
        bs.inputs["Emission Color"].default_value = (*col_e, 1); bs.inputs["Emission Strength"].default_value = em
    if tex:
        mp = nt.nodes.new("ShaderNodeMapping")
        if name in BOX:
            tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        else:
            uv = nt.nodes.new("ShaderNodeUVMap"); nt.links.new(uv.outputs["UV"], mp.inputs["Vector"])
        def T(kind, color):
            im = img(tex, kind, color)
            if im is None:
                return None
            t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; t.interpolation = "Smart"
            if name in BOX: t.projection = "BOX"; t.projection_blend = 0.3
            nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
            return t
        td, ta, tn = T("diff", True), T("arm", False), T("nor", False)
        col = td.outputs["Color"]
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0; mix.inputs[7].default_value = (*tint, 1)
        nt.links.new(col, mix.inputs[6]); col = mix.outputs[2]
        if ta:
            sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(ta.outputs["Color"], sp.inputs["Color"])
            ao = nt.nodes.new("ShaderNodeMix"); ao.data_type = "RGBA"; ao.blend_type = "MULTIPLY"; ao.inputs[0].default_value = 0.5
            nt.links.new(col, ao.inputs[6]); nt.links.new(sp.outputs["Red"], ao.inputs[7]); col = ao.outputs[2]
            r = nt.nodes.new("ShaderNodeMath"); r.operation = "MULTIPLY"; r.use_clamp = True; r.inputs[1].default_value = rough
            nt.links.new(sp.outputs["Green"], r.inputs[0]); nt.links.new(r.outputs[0], bs.inputs["Roughness"])
        if SUCIO > 0 and name not in BOX:
            # mugre de casa abandonada: ruido en coordenadas del mundo → manchas de humedad y hollín, más fuertes cerca del piso
            tc2 = nt.nodes.new("ShaderNodeTexCoord"); nz = nt.nodes.new("ShaderNodeTexNoise")
            nz.inputs["Scale"].default_value = 0.55; nz.inputs["Detail"].default_value = 8.0; nz.inputs["Roughness"].default_value = 0.62
            nt.links.new(tc2.outputs["Object"], nz.inputs["Vector"])
            cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.42; cr.color_ramp.elements[1].position = 0.72
            cr.color_ramp.elements[0].color = (1, 1, 1, 1); cr.color_ramp.elements[1].color = (0.32, 0.27, 0.21, 1)
            nt.links.new(nz.outputs["Fac"], cr.inputs["Fac"])
            gm = nt.nodes.new("ShaderNodeMix"); gm.data_type = "RGBA"; gm.blend_type = "MULTIPLY"; gm.inputs[0].default_value = SUCIO
            nt.links.new(col, gm.inputs[6]); nt.links.new(cr.outputs["Color"], gm.inputs[7]); col = gm.outputs[2]
            # todo un poco más gris y apagado
            hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.72; hs.inputs["Value"].default_value = 0.82
            nt.links.new(col, hs.inputs["Color"]); col = hs.outputs["Color"]
        nt.links.new(col, bs.inputs["Base Color"])
        if tn and nk > 0:
            nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nk
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bs.inputs["Normal"])
        mp.inputs["Scale"].default_value = (1.0 / scale, 1.0 / scale, 1.0 / scale)
    else:
        bs.inputs["Base Color"].default_value = (*tint, 1)
    _mats[name] = m
    return m

# ------------------------------------------------------------------ geometría
def new_obj(name, bm, material):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.data.materials.append(material)
    return ob

TAPER = float(os.environ.get("TAPER", "0"))      # paredes más anchas abajo y más finas arriba (m a cada lado): da profundidad desde arriba

def box_bm(w, h, d, uvscale, taper=0.0):
    """Caja w (X) × d (Y blender) × h (Z) con UV planares en metros / uvscale (el escalado de textura va en el material)."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * w, v.co.y * d, v.co.z * h))
    if taper > 0:
        for v in bm.verts:
            if v.co.z < 0:                                   # la base se ensancha en el sentido del grosor; la tapa conserva la medida del mapa
                if w <= d: v.co.x += taper if v.co.x > 0 else -taper
                else: v.co.y += taper if v.co.y > 0 else -taper
    uv = bm.loops.layers.uv.new("UVMap")
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            c = l.vert.co
            l[uv].uv = {0: (c.y, c.z), 1: (c.x, c.z), 2: (c.x, c.y)}[ax]
    return bm

def add_part(p, i):
    s = p["s"]; x, z = p["c"]; w, h, d = p["t"]; y0 = p["y0"]; rot = p.get("rot", 0.0)
    if p.get("invis") or p.get("tag") == "puerta":         # puertas: vivas en Godot (el vano queda libre en la imagen)
        return None
    if s == "roca":
        return roca(p, i)
    material = mat(p["m"])
    if s == "box":
        tp = TAPER if (p.get("tag") in ("pared", "antepecho") and TAPER > 0) else 0.0
        ob = new_obj(f"{p.get('tag','p')}_{i}", box_bm(w, h, d, 1, tp), material)
        if tp == 0 and p.get("b", 0) > 0 and min(w, h, d) > 0.03:
            bv = ob.modifiers.new("b", "BEVEL"); bv.width = min(p["b"], min(w, h, d) * 0.45); bv.segments = 3; bv.limit_method = "ANGLE"
    else:
        bm = bmesh.new()
        if s == "cyl":
            bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=w / 2, radius2=w / 2, depth=h)
        else:
            bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.5)
            for v in bm.verts: v.co = Vector((v.co.x * w, v.co.y * d, v.co.z * h))
        uv = bm.loops.layers.uv.new("UVMap")
        for f in bm.faces:
            for l in f.loops: l[uv].uv = (l.vert.co.x + l.vert.co.y, l.vert.co.z)
        ob = new_obj(f"{p.get('tag','p')}_{i}", bm, material)
        for poly in ob.data.polygons: poly.use_smooth = True
    ob.location = (x, -z, y0 + h / 2)
    ob.rotation_euler = (0, 0, -math.radians(rot))
    return ob

# ------------------------------------------------------------------ MACIZO DE ROCA de la mina (trozos de 4 × 4 m, vértices en coordenadas del mundo)
MINA = S.get("mina", {})
GAL = MINA.get("galerias", [])
ZON = MINA.get("zonas", [])
ALTO = MINA.get("alto", 3.4); VAR = MINA.get("variacion", 0.9); SEM = MINA.get("semilla", 7)
def dist_gal(x, z):
    best = 1e9
    for g in GAL:
        pts = g["p"]
        for k in range(len(pts) - 1):
            (ax, az), (bx, bz) = pts[k], pts[k + 1]
            vx, vz = bx - ax, bz - az; L2 = vx * vx + vz * vz
            t = max(0.0, min(1.0, ((x - ax) * vx + (z - az) * vz) / L2)) if L2 > 0 else 0
            best = min(best, math.hypot(x - ax - t * vx, z - az - t * vz) - g["w"] / 2)
    return best
def dist_zona(x, z):
    """Distancia hacia adentro de la zona de roca (positiva adentro)."""
    best = -1e9
    for (a, b, c, d) in ZON:
        best = max(best, min(x - a, c - x, z - b, d - z))
    return best
def sstep(e0, e1, v):
    t = max(0.0, min(1.0, (v - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
def altura(x, z):
    dg = dist_gal(x, z); dz = dist_zona(x, z)
    if dg < 0 or dz < 0:
        return -0.2
    n = noise.fractal(Vector((x * 0.35 + SEM, z * 0.35, 0.5)), 1.0, 2.0, 4)
    pared = sstep(0.0, 0.55, dg) * sstep(0.0, 2.5, dz)
    return -0.2 + pared * (ALTO + 0.2 + VAR * n + 0.5 * sstep(1.5, 6.0, dg))
PASO = 0.25
def roca(p, i):
    x, z = p["c"]; w, h, d = p["t"]
    nx, nz = int(round(w / PASO)), int(round(d / PASO))
    bm = bmesh.new(); vs = []
    for j in range(nz + 1):
        fila = []
        for k in range(nx + 1):
            wx = x - w / 2 + k * PASO; wz = z - d / 2 + j * PASO
            y = altura(wx, wz)
            # empuje horizontal rugoso: las caras de la roca no quedan lisas como una regla
            jx = 0.12 * noise.noise(Vector((wx * 1.7, wz * 1.7, 3.1))) if y > 0.1 else 0.0
            jz = 0.12 * noise.noise(Vector((wx * 1.7, wz * 1.7, 7.3))) if y > 0.1 else 0.0
            fila.append(bm.verts.new((wx + jx, -(wz + jz), y)))
        vs.append(fila)
    for j in range(nz):
        for k in range(nx):
            q = [vs[j][k], vs[j + 1][k], vs[j + 1][k + 1], vs[j][k + 1]]
            if max(v.co.z for v in q) < -0.1:
                continue                                  # bajo el piso de la galería: no hace falta
            bm.faces.new(q)
    bm.normal_update()
    me = bpy.data.meshes.new(f"roca_{i}"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(f"roca_{i}", me); sc.collection.objects.link(ob)
    ob.data.materials.append(mat("roca"))
    for poly in ob.data.polygons: poly.use_smooth = True
    return ob

# ------------------------------------------------------------------ pisos y piezas
for i, f in enumerate(S["pisos"]):
    p = {"s": "box", "c": [f["x"] + f["w"] / 2, f["z"] + f["d"] / 2], "y0": f.get("y", 0.0) - 0.12, "t": [f["w"], 0.12, f["d"]], "m": f["m"], "tag": "piso"}
    add_part(p, i)
for i, p in enumerate(S["partes"]):
    add_part(p, i)

# ------------------------------------------------------------------ techos SIMULADOS (la cámara no los ve; tapan sol y cielo)
ROOF_Y = S["alto_pared"] + 0.02
for i, f in enumerate([f for f in S["pisos"] if f.get("n")]):
    m = 0.17
    roof = new_obj(f"techo_{i}", box_bm(f["w"] - 2 * m, 0.3, f["d"] - 2 * m, 1), mat("pared_ext"))
    roof.location = (f["x"] + f["w"] / 2, -(f["z"] + f["d"] / 2), ROOF_Y + 0.15)
    roof.visible_camera = False
# galerías de la mina: bóveda invisible a 2,9 m → adentro manda la luz de los faroles (los caminos a cielo abierto, piso «tierra», no llevan)
for gi, g in enumerate(GAL):
    if g["piso"] == "tierra":
        continue
    pts = g["p"]
    for k in range(len(pts) - 1):
        (ax, az), (bx, bz) = pts[k], pts[k + 1]
        L_ = math.hypot(bx - ax, bz - az); ang = math.atan2(bz - az, bx - ax)
        r = new_obj(f"boveda_{gi}_{k}", box_bm(L_ + g["w"], 0.25, g["w"] + 0.6, 1), mat("roca"))
        r.location = ((ax + bx) / 2, -(az + bz) / 2, 2.9 + 0.125); r.rotation_euler = (0, 0, -ang)
        r.visible_camera = False

# ------------------------------------------------------------------ luz según el ESTILO: sol/luna + cielo + luces del JSON por tipo + niebla
energia, color_sol, elev, rumbo = E["sol"]
sun = bpy.data.lights.new("sol", "SUN")
sun.energy = energia; sun.color = color_sol; sun.angle = math.radians(1.6 if ESTILO == "dia" else 0.8)
so = bpy.data.objects.new("sol", sun)
so.rotation_euler = (math.radians(elev), 0, math.radians(rumbo))
sc.collection.objects.link(so)
w = bpy.data.worlds.new("cielo"); w.use_nodes = True
bg = w.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (*E["cielo"][0], 1); bg.inputs["Strength"].default_value = E["cielo"][1]
if E.get("niebla", 0) > 0:
    # niebla/humo en una CAJA de 10 m de alto sobre el mapa (no en todo el mundo): con niebla de mundo la luz del sol o de la luna
    # atraviesa niebla infinita y llega apagada (el amanecer de hacienda-estilos-v1 salió negro). Rayos por las ventanas y halos de luces.
    rx, rz, rw, rd = S["rect"]
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    nmat = bpy.data.materials.new("niebla"); nmat.use_nodes = True
    nt = nmat.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Density"].default_value = E["niebla"]; vol.inputs["Color"].default_value = (*E.get("niebla_col", (1, 1, 1)), 1)
    vol.inputs["Anisotropy"].default_value = 0.35
    nt.links.new(vol.outputs["Volume"], nt.nodes["Material Output"].inputs["Volume"])
    nb = new_obj("niebla", bm, nmat)
    nb.scale = (rw + 40, rd + 40, 10.0); nb.location = (rx + rw / 2, -(rz + rd / 2), 5.0 - 0.05)
sc.world = w
cfg = E["luces"]
prendidas = 0
for k, L in enumerate(S.get("luces", [])):
    tipo = L.get("tipo", "lampara")
    if tipo not in cfg:
        continue
    frac, mult, col = cfg[tipo]
    if L.get("azar", 0.0) >= frac:
        continue
    ld = bpy.data.lights.new(f"luz_{tipo}_{k}", "POINT"); ld.energy = L["e"] * mult; ld.color = col
    ld.shadow_soft_size = {"vela": 0.05, "fuego": 0.25, "emergencia": 0.08}.get(tipo, 0.2)
    lo = bpy.data.objects.new(f"luz_{tipo}_{k}", ld); lo.location = (L["c"][0], -L["c"][1], L["y"]); sc.collection.objects.link(lo)
    prendidas += 1
    if tipo == "fuego" and ESTILO != "amanecer":           # llama visible sobre el tambor
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=False, segments=10, radius1=0.24, radius2=0.0, depth=0.55)
        fl = new_obj(f"llama_{k}", bm, mat("llama")); fl.location = (L["c"][0], -L["c"][1], 1.15); fl.visible_shadow = False
print("estilo", ESTILO, "luces prendidas", prendidas)
sc["exposicion"] = E["exp"]
sc["estilo"] = ESTILO

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("guardado", OUT, "objetos", len(bpy.data.objects))
