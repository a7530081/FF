extends "check_creation_environment.gd"

func verify():
    var client=load("res://Main.gd").new()
    root.add_child(client)
    client.catalog=JSON.parse_string(FileAccess.get_file_as_string(client.project_root+"/data/jobs/blackmage-v31.json"))
    client._show_create()
    await process_frame
    var point=root.get_visible_rect().size*.5
    drag(MOUSE_BUTTON_LEFT,point)
    drag(MOUSE_BUTTON_RIGHT,point)
    client.panel.find_child("CustomizeAppearance",true,false).pressed.emit()
    var editor=client.appearance_panel
    for selection in [[0,"faceId_4"],[1,"hairId_4"]]:
        editor.group.select(selection[0])
        editor.group.item_selected.emit(selection[0])
        editor.grid.get_node(selection[1]).pressed.emit()
    editor.group.select(0)
    editor.group.item_selected.emit(0)
    var actor=client.actors.preview
    var player=actor.get_node(actor.get_meta("animation_player_path"))
    player.speed_scale=0
    var holder=actor.get_node("c0101h0001_hir")
    var mesh=holder.find_children("*","MeshInstance3D",true,false)[0]
    var surfaces=[]
    var ok=mesh.get_meta("native_appearance_id")==4
    for i in mesh.mesh.get_surface_count():
        var mat=mesh.get_active_material(i)
        ok=ok and mat is ShaderMaterial and is_equal_approx(mat.get_shader_parameter("coverage_cutoff"),.75)
        surfaces.append(mat)
        var baseline=mesh.mesh.surface_get_material(i).duplicate()
        baseline.albedo_color=Color(client.preview_appearance.hairColor)
        mesh.set_surface_override_material(i,baseline)
    var folder=client.project_root+"/evidence/client/creation/"
    for mode in ["legacy","native"]:
        if mode=="native":
            for i in surfaces.size():mesh.set_surface_override_material(i,surfaces[i])
        await RenderingServer.frame_post_draw
        await RenderingServer.frame_post_draw
        ok=ok and root.get_texture().get_image().save_png(folder+"hair-4-"+mode+".png")==OK
    var result={"passed":ok,"hair":4,"face":4,"color":client.preview_appearance.hairColor,"nativeSurfaces":surfaces.size(),
        "gpu":RenderingServer.get_video_adapter_name(),"coverageCutoff":.75,"sameActorAndCamera":true}
    FileAccess.open(folder+"hair-material.json",FileAccess.WRITE).store_string(JSON.stringify(result,"  "))
    print("HAIR MATERIAL ",result)
    quit(0 if ok else 1)
