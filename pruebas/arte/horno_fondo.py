"""HORNO DE MAPAS · LA CUMBRE, lo de lejos como imágenes planas (lo ejecuta arte.py con HORNO=<trabajo>):
  · «pico»   la montaña de la estación en UNA imagen, sobre su malla liviana (Pico0, con sus UV del juego): roca y nieve en relieve y la luz de Cycles;
  · «cN»     franja N de la foto panorámica del cielo, la niebla y los picos: media vuelta (la otra mitad es la misma en espejo, el sol está justo al
             costado) vista desde la estación. EXR con todas las pasadas; las franjas se pisan 24 px para que el ruido se limpie sin costura.
Se juntan y revelan en la sesión con horno_fondo_juntar.py."""
H_ = os.environ["HORNO"]; FO = T["fondo"]
if H_ == "pico":
    N_ = FO["pico"]; o = next(x for x in sc.objects if x.name == "Pico0"); me = o.data
    # la malla del juego (antes del relieve) es la que recibe; la de relieve, la que presta
    liv = bpy.data.objects.new("blanco", me.copy()); COL.objects.link(liv); liv.matrix_world = o.matrix_world; liv.data.materials.clear(); mb = bpy.data.materials.new("blanco"); mb.use_nodes = True; liv.data.materials.append(mb)
    nd = mb.node_tree.nodes.new("ShaderNodeTexImage"); mb.node_tree.nodes.active = nd; print("tesela pico", N_, "triángulos", len(liv.data.polygons), [u.name for u in liv.data.uv_layers], flush=True); liv.visible_shadow = liv.visible_diffuse = liv.visible_camera = liv.visible_glossy = False
    def img(n, esp="Linear Rec.709"): i = bpy.data.images.new(n, N_, N_, alpha=True, float_buffer=True); i.colorspace_settings.name = esp; return i
    bk = sc.render.bake; bk.use_selected_to_active = True; bk.cage_extrusion = 1.6; bk.max_ray_distance = 4.0; bk.use_cage = False; bk.margin = 6; bk.margin_type = "EXTEND"; bk.use_clear = True; bk.target = "IMAGE_TEXTURES"
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); liv.select_set(True); bpy.context.view_layer.objects.active = liv; bpy.context.view_layer.update(); cy.use_denoising = False; sc.render.film_transparent = False
    cy.samples = min(cy.samples, FO.get("muestras_pico", 128))                      # 4 megapíxeles en una sola máquina
    import time; t0 = time.time(); a = img("a"); nd.image = a; bk.use_pass_direct = bk.use_pass_indirect = True; bpy.ops.object.bake(type="COMBINED"); print("luz", round(time.time() - t0), "s", flush=True)
    cy.samples = 8; al = img("al"); nd.image = al; bk.use_pass_direct = bk.use_pass_indirect = False; bk.use_pass_color = True; bpy.ops.object.bake(type="DIFFUSE")
    ds = bpy.data.scenes.new("den"); ds.render.engine = "BLENDER_WORKBENCH"; ds.render.resolution_x = ds.render.resolution_y = N_; ds.render.resolution_percentage = 100; ca = bpy.data.objects.new("dc", bpy.data.cameras.new("dc")); ds.collection.objects.link(ca); ds.camera = ca
    ds.use_nodes = True; t = ds.node_tree; t.nodes.clear()
    def ni(i): x = t.nodes.new("CompositorNodeImage"); x.image = i; return x.outputs["Image"]
    cp = t.nodes.new("CompositorNodeComposite"); dn = t.nodes.new("CompositorNodeDenoise"); dn.prefilter = "ACCURATE"; dn.use_hdr = True; t.links.new(ni(a), dn.inputs["Image"]); t.links.new(ni(al), dn.inputs["Albedo"]); t.links.new(dn.outputs[0], cp.inputs[0])
    ds.render.image_settings.file_format = "OPEN_EXR"; ds.render.image_settings.color_mode = "RGB"; ds.render.image_settings.color_depth = "16"; ds.render.image_settings.exr_codec = "DWAA"; ds.render.filepath = SAL; bpy.ops.render.render(write_still=True, scene="den")
    t.links.new(ni(al), cp.inputs[0]); ds.render.filepath = SAL.replace(".exr", "_color.exr"); bpy.ops.render.render(write_still=True, scene="den")
else:
    for o in sc.objects:                                                        # sólo lo de lejos: la niebla y los picos (las estaciones y su montaña son mallas del juego)
        if o.type in ("MESH", "FONT") and o.name.split(".")[0] not in ("Agujas", "nubes_cerca", "nubes_lejos"): o.hide_render = True
    # equirrectangular 180° × 180° mirando a −z (Godot): FO["ancho"] px de lado, por franjas verticales
    k = int(H_[1:]); W = FO["ancho"]; F_ = FO["franjas"]; an = W // F_; x0 = max(0, k * an - 24); x1 = min(W, (k + 1) * an + 24)
    cd.type = "PANO"; cd.panorama_type = "EQUIRECTANGULAR"; cd.longitude_min, cd.longitude_max = -math.pi / 2, math.pi / 2; cd.latitude_min, cd.latitude_max = -math.pi / 2, math.pi / 2
    cam.location = gb(FO["ojo"]); cam.rotation_euler = gb((0, 0, -1)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x = sc.render.resolution_y = W; sc.render.use_border = sc.render.use_crop_to_border = True; sc.render.border_min_x, sc.render.border_max_x = x0 / W, x1 / W; sc.render.border_min_y, sc.render.border_max_y = 0.0, 1.0
    print("tesela", H_, x0, x1, flush=True); bpy.ops.render.render(write_still=True)
print("LISTO", H_, flush=True)
