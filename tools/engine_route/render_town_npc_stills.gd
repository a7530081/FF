extends SceneTree
# Standalone full-body stills of converted town NPC actor scenes (no server).
# godot --path tools/engine_route/NativeActor --script ../render_town_npc_stills.gd -- <jobs.json>
# jobs.json: [{"scene": abs .scn, "out": abs .png}, ...]

func _initialize() -> void:
    call_deferred("render")

func render() -> void:
    var args := OS.get_cmdline_user_args()
    var jobs = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    root.size = Vector2i(420, 700)
    root.transparent_bg = false
    var world := Node3D.new()
    root.add_child(world)
    var env := WorldEnvironment.new()
    env.environment = Environment.new()
    env.environment.background_mode = Environment.BG_COLOR
    env.environment.background_color = Color(0.36, 0.40, 0.46)
    env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.environment.ambient_light_color = Color.WHITE
    env.environment.ambient_light_energy = 0.7
    world.add_child(env)
    var key := DirectionalLight3D.new()
    key.rotation_degrees = Vector3(-30, -25, 0)
    key.light_energy = 0.8
    world.add_child(key)
    var camera := Camera3D.new()
    world.add_child(camera)
    camera.fov = 28
    camera.current = true
    var failures := []
    for job in jobs:
        var source = load(job.scene)
        if source == null:
            failures.append(job.scene); continue
        var actor = source.instantiate()
        world.add_child(actor)
        var player = actor.get_node(actor.get_meta("animation_player_path"))
        var clip := String(job.get("clip", "idle"))
        if not player.has_animation(clip):
            failures.append(job.scene + " has no clip " + clip)
        player.play(clip)
        player.seek(float(job.get("seek", 0.5)), true)
        player.pause()
        var rig: Skeleton3D = actor.get_node(actor.get_meta("skeleton_path"))
        var head: int = rig.find_bone("j_kao")
        var top: float = rig.to_global(rig.get_bone_global_pose(head).origin).y + 0.15
        var scale_y := float(job.get("scale", 1.0))
        actor.scale = Vector3.ONE * scale_y
        top *= scale_y
        var focus := Vector3(0, top * 0.5, 0)
        var distance: float = top * 2.9
        if String(job.get("frame", "")) == "bones":   # posed (sit / lie) actors: frame the whole skeleton at the sampled time
            var low := Vector3(1e9, 1e9, 1e9)
            var high := Vector3(-1e9, -1e9, -1e9)
            for b in range(rig.get_bone_count()):
                var p := rig.to_global(rig.get_bone_global_pose(b).origin) * scale_y
                low = low.min(p)
                high = high.max(p)
            focus = (low + high) * 0.5
            distance = maxf(high.x - low.x, maxf(high.y - low.y, high.z - low.z)) * 2.9 + 0.6
        camera.position = focus + Vector3(0, 0.05 * top, distance)
        camera.look_at(focus)
        await RenderingServer.frame_post_draw
        await RenderingServer.frame_post_draw
        if root.get_texture().get_image().save_png(job.out) != OK:
            failures.append(job.out)
        actor.queue_free()
        await process_frame
    print("stills done; issues ", failures)
    quit(0 if failures.is_empty() else 1)
