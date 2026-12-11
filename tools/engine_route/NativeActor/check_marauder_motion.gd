extends SceneTree

func _initialize() -> void:
    call_deferred("check_motion")

func check_motion() -> void:
    var project = ProjectSettings.globalize_path("res://../..").simplify_path()
    var output = project + "/evidence/client/starter-mrd-motion"
    DirAccess.make_dir_recursive_absolute(output)
    var world = Node3D.new()
    root.add_child(world)
    var actor = load(project + "/state/conversion-cache/c0101/player-marauder.scn").instantiate()
    world.add_child(actor)
    var motion = load("res://NativeActionMotion.gd").new()
    actor.add_child(motion)
    var light = DirectionalLight3D.new()
    light.rotation_degrees = Vector3(-30,-25,0)
    light.light_energy = 1.35
    world.add_child(light)
    var camera = Camera3D.new()
    camera.environment = Environment.new()
    camera.environment.background_mode = Environment.BG_COLOR
    camera.environment.background_color = Color("1a2029")
    camera.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    camera.environment.ambient_light_color = Color("dae0e8")
    camera.environment.ambient_light_energy = 0.7
    camera.fov = 42
    world.add_child(camera)
    camera.position = Vector3(2.65,2.0,3.15)
    camera.look_at(Vector3(0,1.0,0))
    var native: Dictionary = actor.get_meta("native_asset_manifest")
    var player: AnimationPlayer = actor.get_node(actor.get_meta("animation_player_path"))
    var skeleton: Skeleton3D = actor.get_node(actor.get_meta("skeleton_path"))
    var socket = skeleton.find_child("WeaponSocket",true,false) as BoneAttachment3D
    var ok = native.appearance_items.main_hand == 1749 and socket != null and socket.bone_name == "n_buki_r"
    var samples = []
    for entry in [["idle",0,0,"idle"],["heavy-swing",31,44,"action_31_cbbm_ws_h02"],
            ["maim-start",37,24,"action_37_cbbm_ws_h07"],["maim-follow",37,62,"action_37_cbbm_ws_h06"],
            ["tomahawk",46,55,"action_46_cbbm_ws_s05"],["defiance",48,50,"action_48_cbbm_abl_defender"],
            ["rampart",7531,26,"action_7531_cbbm_rol001"]]:
        if entry[1] == 0:
            player.play("idle")
            player.seek(0.4,true)
        else:
            motion.start(entry[1],entry[2])
        await process_frame
        var path = output + "/" + str(entry[0]) + ".png"
        if DisplayServer.get_name() != "headless":
            await RenderingServer.frame_post_draw
            if root.get_texture().get_image().save_png(path) != OK: ok = false
        var matches = player.current_animation == entry[3] and player.current_animation_position > 0.0
        ok = ok and matches
        samples.append({"actionId":entry[1],"animation":player.current_animation,"elapsedTicks":entry[2],
            "clipPosition":player.current_animation_position,"expectedClipObserved":matches,
            "weaponPosition":str(socket.global_position),"image":path if DisplayServer.get_name() != "headless" else null})
    var report = {"passed":ok,"device":RenderingServer.get_video_adapter_name(),"boneCount":skeleton.get_bone_count(),
        "socket":str(socket.bone_name),"itemId":native.appearance_items.main_hand,"samples":samples}
    FileAccess.open(output + "/playback.json", FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print(JSON.stringify({"marauderMotionPassed":ok,"samples":samples.size()}))
    quit(0 if ok else 3)
