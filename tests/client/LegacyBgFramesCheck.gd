extends SceneTree

# One rendered frame each of the legacy NativeScene consumers (SafeTown, QuarryScene, TrialField) after the BG material change.
# Run (rendered, needs a window): Godot --path src/Reimagined.Client --script res://../../tests/client/LegacyBgFramesCheck.gd -- <out dir>
# Engineering/visual capture only: scenes are built directly (no server), lit with a plain sun, camera placed by hand.

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var root := ProjectSettings.globalize_path("res://../..")
    var args := OS.get_cmdline_user_args()
    var out := args[0] if args.size() > 0 else root.path_join("evidence/territories/bg-variants/legacy-frames")
    DirAccess.make_dir_recursive_absolute(out)
    get_root().size = Vector2i(1280, 800)
    var results := {}
    var cases := [["safetown", "SafeTown.gd"], ["quarry", "QuarryScene.gd"], ["trialfield", "TrialField.gd"]]
    for case in cases:
        var node: Node3D = load("res://" + case[1]).new()
        get_root().add_child(node)
        var env := Environment.new()
        env.background_mode = Environment.BG_COLOR
        env.background_color = Color("8fa4b8")
        env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
        env.ambient_light_color = Color("c8c8c8")
        env.ambient_light_energy = 0.6
        var we := WorldEnvironment.new()
        we.environment = env
        get_root().add_child(we)
        var sun := DirectionalLight3D.new()
        sun.rotation_degrees = Vector3(-50, 30, 0)
        sun.light_energy = 1.0
        get_root().add_child(sun)
        var cam := Camera3D.new()
        cam.far = 600.0
        get_root().add_child(cam)
        cam.current = true
        var focus := Vector3.ZERO
        match case[0]:
            "safetown":
                node.build(root, "uldah")
                node.show()
                focus = node.spawn_position()
            "quarry":
                node.build(root, {})
                node.show_encounter("windcut.forecourt")
                cam.environment = node.environment
            "trialfield":
                node.build(root, "66585", "job-trials")
                if node.ground is Dictionary or node.ground is Array: pass
        cam.position = focus + (node.camera_offset(false) * 2.0 if case[0] == "safetown" else Vector3(0, 9, 16))
        cam.look_at(focus + Vector3(0, 1.5, 0))
        for i in 20: await process_frame
        await RenderingServer.frame_post_draw
        var path := out.path_join(case[0] + ".png")
        get_root().get_texture().get_image().save_png(path)
        results[case[0]] = {"png": path, "children": node.get_child_count(), "focus": str(focus)}
        print("frame ", case[0], " ", node.get_child_count())
        for n in [node, we, sun, cam]: n.queue_free()
        await process_frame
        await process_frame
    var f := FileAccess.open(out.path_join("legacy-frames.json"), FileAccess.WRITE)
    f.store_string(JSON.stringify(results, " "))
    f.close()
    quit(0)
