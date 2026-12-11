extends SceneTree

func _initialize() -> void:
    call_deferred("capture")

func capture() -> void:
    var args := OS.get_cmdline_user_args()
    var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    var lookup: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
    var world := Node3D.new()
    root.add_child(world)
    var resources := {}
    var rendered := 0
    var bounds := AABB()
    var first := true
    for instance in manifest["instances"]:
        var path: String = instance["modelPath"]
        if not lookup.has(path) or not lookup[path]["status"].begins_with("converted"):
            continue
        if args.size() > 4 and not path.contains(args[4]):
            continue
        if not resources.has(path):
            var document := GLTFDocument.new()
            var state := GLTFState.new()
            if document.append_from_file(lookup[path]["model"], state) != OK:
                continue
            resources[path] = document.generate_scene(state)
        var model: Node3D = resources[path].duplicate()
        world.add_child(model)
        var m: Array = instance["matrix"]
        model.transform = Transform3D(Basis(Vector3(m[0], m[1], m[2]), Vector3(m[4], m[5], m[6]), Vector3(m[8], m[9], m[10])), Vector3(m[12], m[13], m[14]))
        for mesh in model.find_children("*", "MeshInstance3D", true, false):
            var box: AABB = mesh.global_transform * mesh.get_aabb()
            bounds = box if first else bounds.merge(box)
            first = false
        rendered += 1
    var environment_node := WorldEnvironment.new()
    var environment := Environment.new()
    environment.background_mode = Environment.BG_COLOR
    environment.background_color = Color(0.04, 0.055, 0.07)
    environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    environment.ambient_light_color = Color.WHITE
    environment.ambient_light_energy = 1.0
    environment_node.environment = environment
    world.add_child(environment_node)
    var light := DirectionalLight3D.new()
    light.rotation_degrees = Vector3(-45, -25, 0)
    world.add_child(light)
    var camera := Camera3D.new()
    camera.fov = 50
    world.add_child(camera)
    var center := bounds.get_center()
    var distance := bounds.size.length() * 0.9
    camera.position = center + Vector3(distance * 0.6, distance * 0.55, distance * 0.7)
    camera.look_at(center, Vector3.UP)
    camera.far = 3000
    camera.current = true
    for frame in range(5):
        await process_frame
        await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png(args[2])
    var report := {"instances": rendered, "models": resources.size(), "bounds": str(bounds), "center": [center.x, center.y, center.z], "camera": str(camera.position), "source_manifest": args[0], "transform_convention": manifest["transformConvention"], "scope": "Actual native mesh/material sample render. Visibility deliberately included for geometry inspection; terrain plates, original lighting, collision and transform visual parity are pending."}
    FileAccess.open(args[3], FileAccess.WRITE).store_string(JSON.stringify(report, "  "))
    print(JSON.stringify(report))
    for resource in resources.values():
        resource.free()
    quit()
