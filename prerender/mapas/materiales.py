"""Materiales de los mapas (hornear.py). T: textura Poly Haven (CC0, 1k) normalizada a su promedio y teñida: el color que se escribe es el color que se ve.
nombre: (textura | None, (r, g, b) sRGB, metros por repetición, rugosidad, metal, contraste de la textura)"""
T = {
    # hormigón, asfalto y suelos
    "hormigon": ("concrete_wall_008", (0.50, 0.50, 0.48), 2.6, 0.9, 0, 1.0), "hormigon_claro": ("concrete_wall_008", (0.68, 0.67, 0.63), 2.4, 0.9, 0, 1.0),
    "hormigon_oscuro": ("concrete_wall_008", (0.33, 0.33, 0.33), 2.6, 0.9, 0, 1.0), "hormigon_paneles": ("concrete_slab_wall", (0.55, 0.54, 0.51), 3.0, 0.9, 0, 1.0),
    "hormigon_piso": ("concrete_floor_worn_001", (0.52, 0.51, 0.49), 3.0, 0.65, 0, 1.0), "hormigon_pulido": ("garage_floor", (0.55, 0.55, 0.54), 3.0, 0.4, 0, 1.0),
    "asfalto": ("asphalt_02", (0.30, 0.30, 0.31), 3.0, 0.85, 0, 1.1), "grava": ("gravel_floor_02", (0.50, 0.48, 0.45), 2.2, 1.0, 0, 1.2), "tierra": ("dry_ground_01", (0.50, 0.42, 0.32), 3.0, 1.0, 0, 1.0),
    "roca": ("rock_face_03", (0.56, 0.47, 0.39), 6.0, 1.0, 0, 1.2), "roca_roja": ("rock_face_03", (0.62, 0.42, 0.30), 7.0, 1.0, 0, 1.2), "pasto": ("forrest_ground_01", (0.33, 0.37, 0.22), 2.5, 1.0, 0, 1.0),
    "nieve": ("snow_02", (0.86, 0.89, 0.94), 3.0, 0.8, 0, 1.0), "arena": ("dry_ground_01", (0.62, 0.52, 0.38), 3.0, 1.0, 0, 0.8),
    # chapa y metal
    "chapa_antideslizante": ("metal_plate", (0.42, 0.44, 0.46), 1.0, 0.5, 0.55, 1.0), "chapa_piso": ("metal_plate_02", (0.40, 0.42, 0.43), 1.6, 0.55, 0.5, 1.0), "rejilla_piso": ("metal_grate_rusty", (0.42, 0.42, 0.41), 0.8, 0.6, 0.5, 1.2),
    "chapa_blanca": ("rusty_painted_metal", (0.78, 0.79, 0.77), 2.0, 0.55, 0.15, 0.55), "chapa_gris": ("rusty_painted_metal", (0.48, 0.51, 0.53), 2.0, 0.55, 0.2, 0.6), "chapa_verde": ("rusty_painted_metal", (0.27, 0.36, 0.30), 2.0, 0.55, 0.2, 0.7),
    "chapa_roja": ("rusty_painted_metal", (0.55, 0.14, 0.10), 2.0, 0.55, 0.2, 0.7), "chapa_azul": ("rusty_painted_metal", (0.14, 0.27, 0.42), 2.0, 0.55, 0.2, 0.7), "chapa_oxido": ("rusty_metal_02", (0.44, 0.27, 0.17), 1.6, 0.85, 0.35, 1.0),
    "chapa_crema": ("rusty_painted_metal", (0.74, 0.68, 0.54), 2.0, 0.55, 0.15, 0.6), "chapa_corrugada": ("corrugated_iron_02", (0.55, 0.57, 0.58), 2.0, 0.5, 0.5, 0.9), "casco_rojo": ("rusty_painted_metal", (0.42, 0.12, 0.10), 3.0, 0.6, 0.2, 0.9),
    "casco_negro": ("rusty_painted_metal", (0.10, 0.12, 0.15), 3.0, 0.55, 0.2, 0.9), "cubierta_verde": ("metal_plate_02", (0.24, 0.33, 0.29), 2.0, 0.6, 0.2, 0.8), "cubierta_roja": ("metal_plate_02", (0.42, 0.20, 0.16), 2.0, 0.65, 0.2, 0.8),
    "marco_acero": ("rusty_metal_02", (0.33, 0.35, 0.37), 1.0, 0.45, 0.5, 0.5), "acero_estructura": ("rusty_metal_02", (0.30, 0.33, 0.36), 1.2, 0.6, 0.4, 0.6), "puerta_blindada": ("rusty_painted_metal", (0.30, 0.36, 0.38), 1.5, 0.5, 0.4, 0.7),
    "peldano": ("metal_plate", (0.44, 0.45, 0.46), 1.0, 0.5, 0.5, 1.0), "peldano_hormigon": ("concrete_wall_008", (0.55, 0.55, 0.53), 2.0, 0.85, 0, 1.0),
    # contenedores (la chapa acanalada es geometría; «_ch» = plana con dibujo, para los lejanos)
    **{n + s: (("container_side" if s else "rusty_painted_metal"), c, 2.6 if s else 2.2, 0.55, 0.15, 0.8 if s else 0.75) for n, c in {
        "cont_rojo": (0.55, 0.13, 0.10), "cont_azul": (0.11, 0.25, 0.44), "cont_verde": (0.14, 0.33, 0.25), "cont_naranja": (0.72, 0.31, 0.09), "cont_gris": (0.47, 0.49, 0.50),
        "cont_celeste": (0.25, 0.47, 0.56), "cont_amarillo": (0.76, 0.56, 0.13)}.items() for s in ("", "_ch")},
    # interiores
    "pared_lab": ("white_stucco", (0.76, 0.77, 0.75), 2.0, 0.8, 0, 0.8), "pared_baja": ("plastered_wall_02", (0.30, 0.38, 0.42), 1.6, 0.6, 0, 0.8), "pared_hosp": ("plastered_wall_02", (0.72, 0.75, 0.70), 2.0, 0.75, 0, 1.0),
    "friso_hosp": ("plastered_wall_02", (0.25, 0.44, 0.40), 1.8, 0.5, 0, 0.9), "friso_azul": ("plastered_wall_02", (0.22, 0.34, 0.46), 1.8, 0.5, 0, 0.9), "azulejo": ("long_white_tiles", (0.78, 0.80, 0.78), 1.2, 0.25, 0, 0.9),
    "azulejo_verde": ("long_white_tiles", (0.42, 0.58, 0.50), 1.2, 0.25, 0, 0.9), "pared_ext": ("concrete_slab_wall", (0.56, 0.56, 0.54), 3.0, 0.9, 0, 1.0), "ladrillo": ("brick_wall_10", (0.50, 0.31, 0.24), 2.0, 0.95, 0, 1.0),
    "cielorraso": ("white_stucco", (0.58, 0.59, 0.59), 1.2, 0.9, 0, 0.7), "vinilico_gris": ("interior_tiles", (0.52, 0.54, 0.55), 1.2, 0.35, 0, 0.8), "vinilico_verde": ("interior_tiles", (0.42, 0.53, 0.47), 1.2, 0.35, 0, 0.8),
    "vinilico_azul": ("interior_tiles", (0.38, 0.47, 0.57), 1.2, 0.35, 0, 0.8), "baldosa_clara": ("floor_tiles_06", (0.70, 0.69, 0.65), 1.4, 0.3, 0, 0.9), "baldosa_damero": ("checkered_pavement_tiles", (0.55, 0.54, 0.50), 1.6, 0.3, 0, 1.0),
    "piso_tecnico": ("interior_tiles", (0.36, 0.39, 0.43), 1.2, 0.5, 0.2, 0.7), "alfombra": ("wool_boucle", (0.34, 0.12, 0.12), 0.8, 1.0, 0, 0.8), "alfombra_azul": ("wool_boucle", (0.14, 0.18, 0.28), 0.8, 1.0, 0, 0.8),
    # madera y tela
    "madera_piso": ("weathered_brown_planks", (0.42, 0.30, 0.20), 1.4, 0.8, 0, 1.0), "madera_barco": ("wood_floor_deck", (0.55, 0.40, 0.26), 1.6, 0.7, 0, 1.0), "madera_cajon": ("rough_wood", (0.60, 0.44, 0.27), 0.9, 0.95, 0, 1.0),
    "madera_liston": ("rough_wood", (0.50, 0.35, 0.21), 0.7, 0.95, 0, 1.0), "madera_palet": ("rough_wood", (0.66, 0.51, 0.34), 0.7, 0.95, 0, 1.0), "madera_noble": ("oak_veneer_01", (0.42, 0.24, 0.13), 1.2, 0.35, 0, 0.9), "madera_oscura": ("dark_wood", (0.24, 0.15, 0.10), 1.2, 0.45, 0, 1.0),
    "lona_carga": ("rough_linen", (0.36, 0.40, 0.33), 0.6, 0.95, 0, 0.9), "arpillera": ("rough_linen", (0.56, 0.47, 0.33), 0.4, 1.0, 0, 1.0), "tela_roja": ("rough_linen", (0.44, 0.08, 0.08), 0.5, 0.95, 0, 0.8), "tela_azul": ("rough_linen", (0.14, 0.22, 0.36), 0.5, 0.95, 0, 0.8),
    "sabana": ("rough_linen", (0.76, 0.80, 0.78), 0.6, 0.95, 0, 0.6), "sabana_verde": ("rough_linen", (0.32, 0.52, 0.45), 0.6, 0.95, 0, 0.7), "cuero": ("leather_white", (0.32, 0.17, 0.10), 0.6, 0.5, 0, 0.8), "carton": ("rough_linen", (0.62, 0.48, 0.31), 0.7, 1.0, 0, 0.4),
    # torre Nightfall (edificio modular): oficinas, casas, hotel, banco, club
    "marmol": ("marble_01", (0.74, 0.71, 0.67), 2.2, 0.2, 0, 1.0), "marmol_negro": ("marble_01", (0.09, 0.09, 0.10), 1.8, 0.15, 0, 1.3), "piso_marmol": ("marble_01", (0.66, 0.63, 0.58), 2.6, 0.15, 0, 1.1), "marmol_piso_negro": ("marble_01", (0.13, 0.13, 0.15), 2.6, 0.12, 0, 1.4),
    "parquet": ("herringbone_parquet", (0.44, 0.29, 0.18), 1.5, 0.35, 0, 1.0), "laminado": ("laminate_floor_02", (0.50, 0.37, 0.25), 1.8, 0.4, 0, 1.0), "madera_oscura_piso": ("dark_wood", (0.20, 0.14, 0.11), 1.8, 0.35, 0, 1.0),
    "madera_clara": ("oak_veneer_01", (0.64, 0.49, 0.33), 1.2, 0.4, 0, 0.7), "madera_blanca": ("oak_veneer_01", (0.76, 0.75, 0.71), 1.2, 0.4, 0, 0.25), "panel_madera": ("oak_veneer_01", (0.33, 0.20, 0.12), 1.4, 0.4, 0, 0.9),
    "alfombra_gris": ("wool_boucle", (0.27, 0.28, 0.31), 0.8, 1.0, 0, 0.8), "alfombra_verde": ("wool_boucle", (0.12, 0.24, 0.18), 0.8, 1.0, 0, 0.8), "tela_oscura": ("rough_linen", (0.13, 0.14, 0.17), 0.5, 0.95, 0, 0.8), "tela_gris": ("rough_linen", (0.44, 0.45, 0.47), 0.5, 0.95, 0, 0.8), "tela_verde": ("rough_linen", (0.06, 0.30, 0.16), 0.5, 0.95, 0, 0.6), "mampara": ("rough_linen", (0.26, 0.33, 0.40), 0.5, 0.95, 0, 0.8),
    "cuero_rojo": ("leather_white", (0.42, 0.05, 0.07), 0.6, 0.45, 0, 0.8), "cuero_blanco": ("leather_white", (0.74, 0.71, 0.66), 0.6, 0.45, 0, 0.8), "pared_crema": ("plastered_wall_02", (0.72, 0.65, 0.54), 2.0, 0.8, 0, 0.7), "pared_gris": ("plastered_wall_02", (0.50, 0.53, 0.56), 2.0, 0.8, 0, 0.8), "pared_verde": ("plastered_wall_02", (0.25, 0.36, 0.31), 2.0, 0.75, 0, 0.8),
    "pared_bordo": ("plastered_wall_02", (0.36, 0.10, 0.12), 2.0, 0.7, 0, 0.8), "pared_oscura": ("plastered_wall_02", (0.14, 0.15, 0.19), 2.0, 0.75, 0, 0.8), "piso_epoxi": ("garage_floor", (0.38, 0.42, 0.45), 3.0, 0.3, 0, 0.9), "piso_epoxi_negro": ("garage_floor", (0.10, 0.10, 0.13), 3.0, 0.18, 0, 1.0), "durlock": ("white_stucco", (0.68, 0.68, 0.65), 1.4, 0.9, 0, 0.8),
    "bolsa_cemento": ("rough_linen", (0.62, 0.58, 0.50), 0.5, 1.0, 0, 0.6), "verde_militar": ("rusty_painted_metal", (0.24, 0.28, 0.17), 1.5, 0.6, 0.1, 0.6), "maceta_gris": ("concrete_wall_008", (0.40, 0.40, 0.41), 0.8, 0.8, 0, 0.8), "asfalto_mojado": ("asphalt_02", (0.055, 0.06, 0.07), 3.0, 0.10, 0, 0.8), "fachada_torre": ("concrete_wall_008", (0.20, 0.21, 0.24), 3.0, 0.7, 0, 0.8), "heli_chapa": ("rusty_painted_metal", (0.085, 0.10, 0.095), 2.5, 0.45, 0.2, 0.35), "heli_claro": ("rusty_painted_metal", (0.20, 0.21, 0.19), 2.5, 0.5, 0.2, 0.35),
    "membrana": ("asphalt_02", (0.24, 0.25, 0.27), 2.6, 0.9, 0, 0.9),
}
# placas dibujadas en el color (sin geometría): lado m, junta m, cuánto oscurece la junta, tono de las placas alternadas
GRILLA = {"cielorraso_placas": (0.6, 0.028, 0.50, 0.95), "alfombra_placas": (0.5, 0.010, 0.80, 0.84), "alfombra_placas_azul": (0.5, 0.010, 0.80, 0.84), "piso_tecnico": (0.6, 0.014, 0.55, 0.93)}
T.update({
    "cielorraso_placas": ("white_stucco", (0.60, 0.61, 0.61), 1.2, 0.9, 0, 0.8), "alfombra_placas": ("wool_boucle", (0.27, 0.29, 0.33), 0.8, 1.0, 0, 0.8), "alfombra_placas_azul": ("wool_boucle", (0.16, 0.22, 0.33), 0.8, 1.0, 0, 0.8),
    "cortina_crema": ("rough_linen", (0.66, 0.60, 0.50), 0.5, 0.95, 0, 0.7), "cortina_bordo": ("rough_linen", (0.36, 0.08, 0.10), 0.5, 0.95, 0, 0.7), "cortina_gris": ("rough_linen", (0.36, 0.38, 0.42), 0.5, 0.95, 0, 0.7), "cortina_azul": ("rough_linen", (0.13, 0.20, 0.34), 0.5, 0.95, 0, 0.7),
    "mimbre": ("rough_linen", (0.55, 0.40, 0.24), 0.2, 0.95, 0, 1.2), "tela_mostaza": ("rough_linen", (0.62, 0.42, 0.13), 0.5, 0.95, 0, 0.8), "tela_crema": ("rough_linen", (0.68, 0.62, 0.52), 0.5, 0.95, 0, 0.8), "tela_oliva": ("rough_linen", (0.30, 0.33, 0.20), 0.5, 0.95, 0, 0.8), "tela_terracota": ("rough_linen", (0.55, 0.26, 0.16), 0.5, 0.95, 0, 0.8),
    "pared_acento_azul": ("plastered_wall_02", (0.14, 0.24, 0.38), 2.0, 0.75, 0, 0.8), "pared_acento_verde": ("plastered_wall_02", (0.16, 0.28, 0.23), 2.0, 0.75, 0, 0.8), "pared_acento_ocre": ("plastered_wall_02", (0.58, 0.38, 0.16), 2.0, 0.75, 0, 0.8), "pared_acento_terracota": ("plastered_wall_02", (0.50, 0.26, 0.18), 2.0, 0.75, 0, 0.8),
})
T.update({   # fábrica de vidrio blindado
    "chapa_nave": ("container_side", (0.50, 0.54, 0.57), 3.2, 0.6, 0.15, 0.75), "chapa_techo": ("corrugated_iron_02", (0.46, 0.50, 0.54), 2.4, 0.65, 0.25, 0.8), "piso_fabrica": ("garage_floor", (0.49, 0.50, 0.51), 3.4, 0.42, 0, 1.15),
    "amarillo_maquina": ("rusty_painted_metal", (0.90, 0.67, 0.07), 1.8, 0.45, 0.1, 0.35), "azul_bastidor": ("rusty_painted_metal", (0.15, 0.33, 0.58), 1.4, 0.5, 0.15, 0.5), "gris_embalaje": ("rough_linen", (0.60, 0.61, 0.60), 0.9, 0.9, 0, 0.6),
    "acero_nave": ("rusty_metal_02", (0.36, 0.41, 0.46), 1.4, 0.6, 0.2, 0.4), "terciada": ("oak_veneer_01", (0.66, 0.53, 0.36), 1.2, 0.85, 0, 0.8), "panel_cuarto": ("rusty_painted_metal", (0.66, 0.69, 0.70), 2.0, 0.6, 0.1, 0.3),
})
COL = {   # planos: color sRGB
    "vidrio_pila": (0.20, 0.33, 0.33), "vidrio_canto": (0.40, 0.66, 0.58), "auto_plastico": (0.12, 0.125, 0.13), "locker_azul": (0.13, 0.27, 0.47), "locker_rojo": (0.46, 0.13, 0.11), "pintura_azul": (0.12, 0.30, 0.58),
    "zocalo": (0.22, 0.24, 0.26), "franja_peligro": (0.86, 0.64, 0.08), "pintura_blanca": (0.82, 0.82, 0.78), "pintura_amarilla": (0.84, 0.62, 0.10), "pintura_roja": (0.62, 0.10, 0.08), "nariz_amarilla": (0.86, 0.64, 0.08),
    "baranda": (0.82, 0.60, 0.07), "baranda_blanca": (0.80, 0.81, 0.79), "baranda_gris": (0.45, 0.48, 0.50), "amarillo_grua": (0.84, 0.55, 0.06), "acero_brillo": (0.70, 0.72, 0.74), "metal_negro": (0.09, 0.09, 0.10), "metal_pintado": (0.36, 0.41, 0.44),
    "zuncho": (0.10, 0.10, 0.11), "caño_azul": (0.12, 0.30, 0.50), "caño_gris": (0.52, 0.54, 0.55), "caño_rojo": (0.62, 0.09, 0.07), "caño_verde": (0.14, 0.38, 0.26), "caño_amarillo": (0.80, 0.58, 0.08), "caño_blanco": (0.78, 0.79, 0.77),
    "panel_apagado": (0.52, 0.53, 0.54), "equipo_blanco": (0.80, 0.81, 0.80), "equipo_gris": (0.48, 0.50, 0.53), "maquina_verde": (0.20, 0.35, 0.29), "maquina_azul": (0.16, 0.30, 0.42), "gris_electrico": (0.55, 0.57, 0.55), "goma": (0.05, 0.05, 0.05),
    "cobre": (0.60, 0.33, 0.20), "aislador": (0.42, 0.14, 0.08), "oro": (0.80, 0.60, 0.20), "vidrio_oscuro": (0.05, 0.08, 0.10), "patio_noche": (0.04, 0.045, 0.06), "isla": (0.10, 0.13, 0.17), "fachada_a": (0.24, 0.24, 0.27), "fachada_b": (0.30, 0.25, 0.22), "fachada_c": (0.18, 0.21, 0.26), "ventana_apagada": (0.07, 0.10, 0.15), "agua_fondo": (0.03, 0.12, 0.16), "espuma": (0.85, 0.88, 0.88), "cable": (0.06, 0.06, 0.06),
    "salvavidas": (0.85, 0.28, 0.06), "sangre_seca": (0.20, 0.03, 0.02), "vidrio_ambar": (0.55, 0.30, 0.08), "vidrio_azul": (0.18, 0.30, 0.62), "vidrio_verde": (0.18, 0.50, 0.26), "hoja": (0.16, 0.30, 0.13), "pino": (0.09, 0.18, 0.12), "nieve_rama": (0.80, 0.84, 0.90), "tronco": (0.22, 0.16, 0.11),
    "acero_cepillado": (0.56, 0.58, 0.60), "papel": (0.84, 0.83, 0.78), "cinta": (0.68, 0.57, 0.40), "gris_oscuro": (0.15, 0.16, 0.18), "maceta_blanca": (0.76, 0.76, 0.73), "hoja_a": (0.13, 0.31, 0.10), "hoja_b": (0.21, 0.37, 0.13), "hoja_c": (0.18, 0.34, 0.20), "hoja_tallo": (0.24, 0.34, 0.14),
    "libro_a": (0.42, 0.11, 0.10), "libro_b": (0.12, 0.22, 0.34), "libro_c": (0.14, 0.27, 0.19), "libro_d": (0.55, 0.43, 0.26), "libro_e": (0.20, 0.17, 0.16), "espejo": (0.42, 0.50, 0.55), "vidrio_mate": (0.52, 0.60, 0.62), "agua_pecera": (0.10, 0.38, 0.48), "nylon": (0.60, 0.64, 0.66), "vidrio_noche": (0.03, 0.045, 0.07), "panel_solar": (0.05, 0.08, 0.17),
    "auto_gris": (0.32, 0.34, 0.37), "auto_negro": (0.06, 0.06, 0.07), "auto_blanco": (0.76, 0.77, 0.77), "auto_rojo": (0.45, 0.05, 0.05), "auto_azul": (0.07, 0.15, 0.32), "auto_verde": (0.10, 0.22, 0.17), "luz_trasera": (0.42, 0.03, 0.03), "cartel_amarillo_p": (0.86, 0.68, 0.10), "billete": (0.36, 0.47, 0.34),
    "cuadro_a": (0.14, 0.20, 0.32), "cuadro_b": (0.68, 0.64, 0.56), "cuadro_c": (0.30, 0.13, 0.11), "franja_piso": (0.80, 0.60, 0.10),
    "naranja_cono": (0.85, 0.30, 0.06), "agua_azul": (0.36, 0.55, 0.72), "piel_pelota": (0.62, 0.32, 0.12), "ropa_a": (0.20, 0.26, 0.36), "ropa_b": (0.52, 0.20, 0.18), "ropa_c": (0.70, 0.66, 0.56), "flor_a": (0.75, 0.16, 0.20), "flor_b": (0.88, 0.70, 0.76), "flor_c": (0.90, 0.72, 0.24), "teclas": (0.86, 0.84, 0.78), "pano_verde": (0.07, 0.33, 0.20), "pano_azul": (0.08, 0.22, 0.40), "vela": (0.88, 0.82, 0.68),
}
EMI = {   # brillan: color sRGB, fuerza
    "panel_luz": ((0.95, 0.97, 1.0), 9.0), "farol_on": ((1.0, 0.74, 0.40), 9.0), "pantalla_on": ((0.28, 0.52, 0.80), 2.2), "pantalla_verde": ((0.20, 0.75, 0.40), 1.8), "pantalla_ambar": ((0.95, 0.60, 0.15), 1.8),
    "led_verde": ((0.2, 1.0, 0.35), 5.0), "led_rojo": ((1.0, 0.12, 0.08), 6.0), "led_azul": ((0.25, 0.5, 1.0), 5.0), "led_ambar": ((1.0, 0.6, 0.1), 5.0), "ventana_calida": ((1.0, 0.72, 0.38), 2.2), "neon_rojo": ((1.0, 0.10, 0.08), 6.0),
    "neon_azul": ((0.25, 0.65, 1.0), 5.0), "neon_ambar": ((1.0, 0.56, 0.16), 6.0), "luz_emergencia": ((1.0, 0.20, 0.12), 7.0), "brasa": ((1.0, 0.35, 0.06), 10.0),
    "pantalla_tela": ((1.0, 0.80, 0.55), 1.8), "vidrio_luz": ((0.72, 0.88, 1.0), 1.1), "neon_violeta": ((0.58, 0.22, 1.0), 5.0), "neon_rosa": ((1.0, 0.18, 0.55), 5.0), "vent_calida": ((1.0, 0.72, 0.40), 2.6), "vent_calida2": ((1.0, 0.60, 0.28), 1.7), "vent_neutra": ((1.0, 0.92, 0.80), 2.8), "vent_fria": ((0.62, 0.80, 1.0), 2.2), "vent_violeta": ((0.62, 0.28, 1.0), 2.4), "vent_naranja": ((1.0, 0.50, 0.16), 3.0), "cortina": ((0.95, 0.70, 0.44), 0.55),
    "velador": ((1.0, 0.72, 0.42), 2.6), "llama": ((1.0, 0.62, 0.22), 9.0), "salida_luz": ((0.16, 1.0, 0.45), 2.0), "piso_luz_a": ((0.20, 0.42, 1.0), 1.6), "piso_luz_b": ((1.0, 0.22, 0.60), 1.3),
}
CARTEL = {"cartel": ((0.86, 0.86, 0.83), (0.07, 0.07, 0.09)), "cartel_amarillo": ((0.92, 0.70, 0.08), (0.05, 0.05, 0.05)), "cartel_rojo": ((0.64, 0.07, 0.06), (0.95, 0.95, 0.95)), "cartel_verde": ((0.04, 0.42, 0.22), (0.95, 1, 0.95)),
          "cartel_azul": ((0.07, 0.24, 0.50), (0.95, 0.95, 0.98)), "cartel_negro": ((0.07, 0.08, 0.09), (0.92, 0.93, 0.93)), "cartel_ambar": ((0.07, 0.07, 0.07), (1.0, 0.66, 0.12))}
EMI_CARTEL = {"cartel_verde": 1.3, "cartel_ambar": 1.6}
T.update({   # avión de carga
    "avion_piso": ("metal_plate_02", (0.2, 0.22, 0.25), 1.9, 0.42, 0.35, 1.15), "goma_piso": ("garage_floor", (0.105, 0.11, 0.115), 1.6, 0.75, 0, 1.0), "alu_claro": ("metal_plate_02", (0.5, 0.53, 0.57), 1.2, 0.34, 0.65, 1.0), "alu_bandeja": ("metal_plate", (0.55, 0.58, 0.62), 0.8, 0.38, 0.6, 1.0),
    "avion_casco": ("metal_plate_02", (0.26, 0.3, 0.33), 2.2, 0.55, 0.2, 0.9), "avion_panel": ("metal_plate_02", (0.33, 0.4, 0.44), 1.4, 0.5, 0.2, 0.9), "avion_costilla": ("rusty_metal_02", (0.29, 0.34, 0.38), 1.3, 0.46, 0.35, 0.5), "avion_mamparo": ("metal_plate_02", (0.28, 0.335, 0.37), 2.4, 0.5, 0.2, 0.85),
    "manta_gris": ("rough_linen", (0.25, 0.3, 0.33), 0.7, 0.95, 0, 1.0), "manta_oscura": ("rough_linen", (0.15, 0.19, 0.22), 0.7, 0.95, 0, 1.0), "lona_oliva": ("rough_linen", (0.2, 0.245, 0.14), 0.6, 0.9, 0, 1.05), "lona_arena": ("rough_linen", (0.36, 0.37, 0.36), 0.6, 0.9, 0, 1.05),
    "caja_verde": ("metal_plate_02", (0.15, 0.215, 0.11), 1.1, 0.5, 0.05, 0.95), "caja_gris": ("metal_plate_02", (0.34, 0.37, 0.41), 1.1, 0.5, 0.05, 0.95), "caja_azul": ("metal_plate_02", (0.09, 0.17, 0.3), 1.1, 0.5, 0.05, 0.95), "caja_arena": ("metal_plate_02", (0.42, 0.36, 0.29), 1.1, 0.5, 0.05, 0.95), "caja_medica": ("metal_plate_02", (0.82, 0.84, 0.85), 1.1, 0.45, 0.05, 0.5),
    "correa_amarilla": ("rough_linen", (0.92, 0.58, 0.02), 0.16, 0.85, 0, 0.8), "correa_arena": ("rough_linen", (0.58, 0.55, 0.5), 0.16, 0.85, 0, 0.8), "madera_avion": ("rough_wood", (0.50, 0.33, 0.20), 0.9, 0.95, 0, 1.0), "madera_avion_b": ("rough_wood", (0.42, 0.27, 0.165), 0.9, 0.95, 0, 1.0), "madera_avion_l": ("rough_wood", (0.35, 0.225, 0.14), 0.7, 0.95, 0, 1.0), "rojo_avion": ("metal_plate_02", (0.72, 0.03, 0.025), 1.2, 0.4, 0.1, 0.6), "naranja_avion": ("metal_plate_02", (0.86, 0.26, 0.02), 1.0, 0.5, 0.05, 0.7),
})
COL.update({"costura": (0.12, 0.125, 0.12), "franja_avion": (0.84, 0.61, 0.07)})
EMI.update({"baliza_roja": ((1.0, 0.07, 0.04), 13.0), "lampara_calida": ((1.0, 0.95, 0.88), 11.0)})
CARTEL.update({"estencil": ((0.78, 0.74, 0.62), (0.10, 0.09, 0.08)), "estencil_caja": ((0.085, 0.10, 0.075), (0.88, 0.76, 0.34)), "cartel_ambar_v": ((0.93, 0.64, 0.06), (0.05, 0.05, 0.05))})
T.update({   # tren de carga XL
    "tren_pared": ("metal_plate_02", (0.235, 0.255, 0.275), 2.2, 0.55, 0.25, 1.0), "tren_costilla": ("rusty_metal_02", (0.17, 0.185, 0.20), 1.3, 0.5, 0.4, 0.6), "tren_piso": ("metal_plate", (0.27, 0.285, 0.30), 1.0, 0.42, 0.5, 1.15), "tren_rejilla": ("metal_grate_rusty", (0.34, 0.35, 0.36), 0.8, 0.5, 0.45, 1.1),
    "blanco_misil": ("metal_plate_02", (0.74, 0.76, 0.78), 2.6, 0.35, 0.1, 0.35),
})
EMI.update({"tubo_blanco": ((0.93, 0.97, 1.0), 12.0), "lucarna": ((0.70, 0.86, 1.0), 2.6)})
CARTEL.update({"estencil_tren": ((0.235, 0.255, 0.275), (0.80, 0.82, 0.82))})
VIDRIOS = {"vidrio_ext", "vidrio_lab", "agua", "vidrio_pano"}       # no se hornean: los dibuja el juego
