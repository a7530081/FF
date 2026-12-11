extends SceneTree

const NativeParticle = preload("NativeVfxParticle.gd")

func _initialize() -> void:
    call_deferred("capture")

func capture() -> void:
    var args := OS.get_cmdline_user_args()
    var contract: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    var effect: Dictionary = contract["effects"]["vfx/action/mgc_fire1/eff/mgc_fire1t0t.avfx"]
    var world := Node3D.new()
    root.add_child(world)
    var particle := NativeParticle.new()
    world.add_child(particle)
    if particle.configure(effect, 0) != OK:
        quit(2)
        return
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
    for native_frame in range(13):
        var sample: Dictionary = particle.advance_native_frame(native_frame)
        await process_frame
        await RenderingServer.frame_post_draw
        if native_frame in [0, 2, 3, 6, 9, 12]:
            var output: String = args[1] + "/native-frame-%02d.png" % native_frame
            root.get_texture().get_image().save_png(output)
            sample["image"] = output
        samples.append(sample)
    var report := {"samples": samples, "source_texture": effect["textures"][0], "source_particle": effect["particles"][0], "timing": "Frame-indexed original curve evaluation, no guessed seconds-per-frame conversion", "supported": ["Original source texture", "Original linear scale/RGB/alpha/SclA curves", "SourceQuad/Add/ScreenBillboard component classification"], "unverified": ["Native engine implicit quad dimensions", "Exact native TCAT Max shader composition", "Whole emitter spawn and timing", "Binder/target transform", "Full AVFX effect"], "scope": "Actual isolated source component curve rendering only; not a faithful complete Fire effect or skill playback acceptance."}
    FileAccess.open(args[2], FileAccess.WRITE).store_string(JSON.stringify(report, "  "))
    print(JSON.stringify({"frames": samples.size(), "scope": report["scope"]}))
    quit()
