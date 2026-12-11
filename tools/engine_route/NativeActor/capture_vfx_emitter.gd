extends SceneTree
const Interpreter = preload("NativeVfxFrameInterpreter.gd")

func _initialize() -> void:
    call_deferred("capture")

func capture() -> void:
    var args := OS.get_cmdline_user_args()
    var contract: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    var effect: Dictionary = contract["effects"]["vfx/action/mgc_fire1/eff/mgc_fire1t0t.avfx"]
    var world := Node3D.new()
    root.add_child(world)
    var interpreter := Interpreter.new()
    world.add_child(interpreter)
    var configuration: Dictionary = interpreter.configure(effect, true)
    var environment_node := WorldEnvironment.new()
    var environment := Environment.new()
    environment.background_mode = Environment.BG_COLOR
    environment.background_color = Color(0.025, 0.035, 0.05)
    environment_node.environment = environment
    world.add_child(environment_node)
    var camera := Camera3D.new()
    world.add_child(camera)
    camera.position = Vector3(0, 0, 7)
    camera.look_at(Vector3.ZERO)
    camera.current = true
    var samples: Array = []
    for frame in range(0, 43):
        var sample: Dictionary = interpreter.advance_native_frame(frame)
        await process_frame
        await RenderingServer.frame_post_draw
        if frame in [0, 6, 12, 20, 30, 42]:
            var output: String = args[1] + "/emitter-frame-%02d.png" % frame
            root.get_texture().get_image().save_png(output)
            sample["image"] = output
        samples.append(sample)
    var report := {"configuration": configuration, "samples": samples, "scope": "Experimental frame-indexed original point-emitter/source-component subset. Whole AVFX, native generation semantics, binders, shader parity and FPS are unaccepted."}
    FileAccess.open(args[2], FileAccess.WRITE).store_string(JSON.stringify(report, "  "))
    print(JSON.stringify({"events": interpreter.events.size(), "samples": samples.size(), "unsupported": interpreter.unsupported.size(), "scope": report["scope"]}))
    quit()
