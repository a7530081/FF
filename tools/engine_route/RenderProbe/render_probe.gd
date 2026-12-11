extends SceneTree

var model_path: String
var image_path: String
var report_path: String
var result: Dictionary = {}
var material_report: Dictionary = {}
var environment_report: Dictionary = {}

func _initialize() -> void:
    var arguments := OS.get_cmdline_user_args()
    if arguments.size() < 3:
        push_error("Usage: -- model.gltf output.png evidence.json")
        quit(2)
        return
    model_path = arguments[0]
    image_path = arguments[1]
    report_path = arguments[2]
    call_deferred("render_asset")

func render_asset() -> void:
    var gltf := GLTFDocument.new()
    var state := GLTFState.new()
    var status := gltf.append_from_file(model_path, state)
    if status != OK:
        push_error("glTF import failed: " + str(status))
        quit(3)
        return
    var model := gltf.generate_scene(state)
    if model == null:
        push_error("No scene generated from glTF")
        quit(4)
        return
    var extra := OS.get_cmdline_user_args()
    if extra.size() > 3:
        var adapter = load(extra[3])
        material_report = adapter.apply(model,model_path)
    var world := Node3D.new()
    root.add_child(world)
    world.add_child(model)
    var bounds := measure_model(model)
    var center := bounds.get_center()
    var radius := maxf(bounds.size.length() * 0.5, 0.1)
    var environment_node := WorldEnvironment.new()
    var environment := Environment.new()
    environment.background_mode = Environment.BG_COLOR
    environment.background_color = Color(0.055, 0.072, 0.095)
    environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    environment.ambient_light_color = Color(0.65, 0.72, 0.82)
    environment.ambient_light_energy = 0.7
    environment.tonemap_mode = Environment.TONE_MAPPER_FILMIC
    environment_node.environment = environment
    world.add_child(environment_node)
    var key := DirectionalLight3D.new()
    key.light_color = Color(1.0, 0.91, 0.76)
    key.light_energy = 1.8
    key.rotation_degrees = Vector3(-40, -35, 0)
    world.add_child(key)
    var fill := DirectionalLight3D.new()
    fill.light_color = Color(0.55, 0.7, 1.0)
    fill.light_energy = 0.5
    fill.rotation_degrees = Vector3(25, 145, 0)
    world.add_child(fill)
    if extra.size() > 6:
        var adapter = load(extra[4])
        var origin: PackedStringArray = extra[6].split(",")
        environment_report = adapter.configure(environment,world,Vector3(float(origin[0]),float(origin[1]),float(origin[2])),extra[5])
    var camera := Camera3D.new()
    camera.fov = 38
    camera.near = maxf(radius / 1000.0, 0.001)
    camera.far = radius * 100.0
    world.add_child(camera)
    camera.position = center + Vector3(1.5, 0.55, 2.4).normalized() * radius * 3.5
    camera.look_at(center, Vector3.UP)
    camera.current = true
    for frame in range(20):
        await process_frame
    await RenderingServer.frame_post_draw
    var image := root.get_texture().get_image()
    if image == null or image.is_empty():
        push_error("Renderer returned an empty image")
        quit(5)
        return
    var image_status := image.save_png(image_path)
    result = {
        "material_adapter": material_report,
        "environment_adapter": environment_report,
        "source_gltf": model_path,
        "image": image_path,
        "image_status": image_status,
        "width": image.get_width(),
        "height": image.get_height(),
        "engine": Engine.get_version_info(),
        "render_method": RenderingServer.get_current_rendering_method(),
        "render_driver": RenderingServer.get_current_rendering_driver_name(),
        "gpu": RenderingServer.get_video_adapter_name(),
        "bounds": {"position": str(bounds.position), "size": str(bounds.size)},
        "mesh_instances": model.find_children("*", "MeshInstance3D").size(),
        "skinning_verified": false,
        "animation_verified": false,
        "native_shader_verified": false
    }
    var report := FileAccess.open(report_path, FileAccess.WRITE)
    if report == null:
        push_error("Could not write evidence: " + str(FileAccess.get_open_error()))
        quit(6)
        return
    report.store_string(JSON.stringify(result, "  "))
    report.close()
    print(JSON.stringify(result))
    quit(0 if image_status == OK else 7)

func measure_model(model: Node) -> AABB:
    var found := false
    var result := AABB()
    for child in model.find_children("*", "MeshInstance3D"):
        var mesh := child as MeshInstance3D
        var bounds := mesh.global_transform * mesh.get_aabb()
        result = result.merge(bounds) if found else bounds
        found = true
    if not found:
        push_error("Imported scene contains no mesh instances")
    return result

