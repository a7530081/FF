extends SceneTree

func _initialize() -> void:
    call_deferred("capture_actor")

func capture_actor() -> void:
    var args := OS.get_cmdline_user_args()
    var packed: PackedScene = load(args[0])
    var actor := packed.instantiate()
    var world := Node3D.new()
    root.add_child(world)
    world.add_child(actor)
    var player: AnimationPlayer = actor.get_node(actor.get_meta("animation_player_path"))
    var skeleton: Skeleton3D = actor.get_node(actor.get_meta("skeleton_path"))
    var environment_node := WorldEnvironment.new()
    var environment := Environment.new()
    environment.background_mode = Environment.BG_COLOR
    environment.background_color = Color(0.035, 0.05, 0.07)
    environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    environment.ambient_light_color = Color(0.75, 0.78, 0.85)
    environment.ambient_light_energy = 0.8
    environment_node.environment = environment
    world.add_child(environment_node)
    var light := DirectionalLight3D.new()
    light.light_energy = 1.4
    light.rotation_degrees = Vector3(-35, -25, 0)
    world.add_child(light)
    var camera := Camera3D.new()
    camera.fov = 35
    world.add_child(camera)
    camera.position = Vector3(2.5, 1.45, 3.0)
    camera.look_at(Vector3(0, 0.95, 0), Vector3.UP)
    camera.current = true
    var samples: Array = []
    var sequence := ["idle", "move_forward", "run_forward", "sprint", "jump_start", "jump_air", "jump_land"]
    if args.size() > 3:
        sequence = Array(args[3].split(","))
    for clip in sequence:
        player.play(clip, 0.12)
        var frames := 60 if clip.begins_with("cast_") else 40
        for frame in range(frames):
            await process_frame
            await RenderingServer.frame_post_draw
            if frame in [8, 24, 44]:
                var filename: String = args[1] + "/" + clip + "-%02d.png" % frame
                root.get_texture().get_image().save_png(filename)
                samples.append({"clip": clip, "frame": frame, "arm": str(skeleton.get_bone_global_pose(skeleton.find_bone("j_ude_a_l"))), "hip": str(skeleton.get_bone_global_pose(skeleton.find_bone("j_kosi"))), "image": filename})
    var report := {
        "scene": args[0],
        "scene_reloaded": true,
        "bones": skeleton.get_bone_count(),
        "clips": player.get_animation_list(),
        "samples": samples,
        "engine": Engine.get_version_info(),
        "gpu": RenderingServer.get_video_adapter_name(),
        "scope": "Actual PackedScene reload and seven original PAP-derived locomotion clips under continuous engine animation advancement. Rendering is a capability check, not final shader/animation quality acceptance."
    }
    var file := FileAccess.open(args[2], FileAccess.WRITE)
    file.store_string(JSON.stringify(report, "  "))
    print(JSON.stringify({"reloaded": true, "bones": skeleton.get_bone_count(), "clips": sequence, "samples": samples.size()}))
    quit(0)
