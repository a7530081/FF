extends SceneTree

func _initialize() -> void:
    call_deferred("run")

func run() -> void:
    var project=ProjectSettings.globalize_path("res://../..").simplify_path()
    var rows=OS.get_cmdline_user_args()
    var wardrobe=preload("res://NativeWardrobe.gd").new()
    wardrobe.configure(project)
    var camera=Camera3D.new()
    camera.fov=34
    root.add_child(camera)
    camera.environment=Environment.new()
    camera.environment.background_mode=Environment.BG_COLOR
    camera.environment.background_color=Color("243442")
    camera.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    camera.environment.ambient_light_color=Color("e0e5ed")
    camera.environment.ambient_light_energy=.85
    var sun=DirectionalLight3D.new()
    root.add_child(sun)
    sun.rotation_degrees=Vector3(-30,-20,0)
    sun.light_energy=.92
    var proof={}
    var errors=[]
    var folder=project.path_join("evidence/client/creation/race-gear")
    DirAccess.make_dir_recursive_absolute(folder)
    for r in rows:
        var row=int(r)
        var actor=load(project.path_join("state/conversion-cache/creation/races/%d/CNJ.scn"%row)).instantiate()
        root.add_child(actor)
        var meta:Dictionary=actor.get_meta("native_asset_manifest")
        var rig:Skeleton3D=actor.get_node(actor.get_meta("skeleton_path"))
        var action:AnimationPlayer=actor.get_node(actor.get_meta("animation_player_path"))
        action.play("idle",0,0)
        action.seek(.25,true)
        await process_frame
        var height=rig.to_global(rig.get_bone_global_pose(rig.find_bone("j_kao")).origin).y
        camera.position=Vector3(.43*height,height*.83,height*1.99)
        camera.look_at(Vector3(0,height*.61,0))
        var base_body:Node3D=actor.get_children().filter(func(n):return str(n.name).ends_with("_top"))[0]
        var shots=row in [1,9,22,27,31]
        if shots:await snap(folder.path_join("%d-0-base.png"%row))
        var gear={"body":"field.woven-vest","boots":"field.trail-boots","wrists":"field.nightwatch-band","ring":"field.ironridge-band","weapon":"item.31426"}
        wardrobe.dress(actor,gear,{})
        var worn:Dictionary=actor.get_meta("native_worn_items",{})
        var fits=worn.size()==5 and not base_body.visible
        var skinned=[]
        var weapon_bone=""
        var weapon_scale=0.0
        for node in actor.get_meta("wardrobe_nodes",[]):
            if node is BoneAttachment3D:
                weapon_bone=str(node.bone_name)
                weapon_scale=node.get_child(0).scale.x
            else:
                var mesh:MeshInstance3D=node.find_children("*","MeshInstance3D",true,false)[0]
                fits=fits and mesh.is_visible_in_tree() and mesh.get_node(mesh.skeleton)==rig and mesh.mesh.get_faces().size()>0
                skinned.append(node.get_meta("native_path"))
        fits=fits and skinned.size()==4 and weapon_bone=="n_buki_r" and weapon_scale>0
        if shots:await snap(folder.path_join("%d-1-vest.png"%row))
        wardrobe.dress(actor,gear,{"body":"field.quarry-guardcoat"})
        fits=fits and actor.get_meta("native_worn_items").body=="item.3005" and not base_body.visible
        if shots:await snap(folder.path_join("%d-2-coat.png"%row))
        wardrobe.dress(actor,{"body":"item.3002"},{})
        var original=base_body.visible and actor.get_meta("native_worn_items").is_empty()
        if not fits or not original:errors.append(row)
        proof[str(row)]={"modelRaceCode":meta.race_model,"rig":meta.native_base_rig,"meshBindings":fits,
            "displayed":worn,"skinnedModels":skinned,"weaponBone":weapon_bone,"weaponScale":weapon_scale,
            "unpreparedGearKeepsRacialBody":original}
        actor.free()
    FileAccess.open(folder.path_join("wearables.json"),FileAccess.WRITE).store_string(JSON.stringify({"passed":errors.is_empty(),
        "checkedMenus":rows.size(),"errorMenus":errors,"menus":proof,"gpu":RenderingServer.get_video_adapter_name()},"  "))
    print("RACIAL EQUIPMENT ",errors)
    quit(0 if errors.is_empty() else 1)

func snap(path:String) -> void:
    await RenderingServer.frame_post_draw
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png(path)
