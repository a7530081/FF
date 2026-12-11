extends SceneTree

# Run with the client project and a city ID after "--". Rendering is optional.
func _initialize() -> void:
    call_deferred("_check")

func _check() -> void:
    var city := OS.get_cmdline_user_args()[0]
    var project_root := ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
    var town = load("res://SafeTown.gd").new()
    root.add_child(town)
    town.build(project_root,city)
    var errors: Array = town.scene_issues
    if "--scenery-only" in OS.get_cmdline_user_args():
        errors = errors.filter(func(issue): return not str(issue).begins_with("缺少居民外觀"))
    if not errors.is_empty() or town.native_instances == 0:
        printerr(town.scene_issues)
        quit(2)
        return
    for id in town.STATIONS:
        if not is_finite(town.station_position(id).y):
            printerr("Unreachable station ", id)
            quit(3)
            return
    print("%s nativeInstances=%d models=%d materials=%d spawn=%s" %
            [city,town.native_instances,town.props_loaded.size(),town.surfaces_loaded.size(),town.spawn_position()])
    if DisplayServer.get_name() != "headless":
        var scene_environment := WorldEnvironment.new()
        var environment := Environment.new()
        environment.background_mode = Environment.BG_COLOR
        environment.background_color = Color("b2c6d1")
        environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
        environment.ambient_light_color = Color("bcc5cf")
        environment.ambient_light_energy = .42
        scene_environment.environment = environment
        root.add_child(scene_environment)
        var light := DirectionalLight3D.new()
        light.rotation_degrees = Vector3(-35,-35,0)
        light.light_energy = .94
        light.shadow_enabled = true
        root.add_child(light)
        var camera := Camera3D.new()
        root.add_child(camera)
        var at: Vector3 = town.spawn_position()
        camera.position = at+town.camera_offset(false)
        camera.look_at(at+Vector3(0,.82,-1.65))
        town.show()
        for frame in range(4):
            await RenderingServer.frame_post_draw
        var image := root.get_texture().get_image()
        var output := project_root.path_join("state/conversion-cache/towns").path_join(city).path_join("district-preview.png")
        if image.is_empty() or image.save_png(output) != OK:
            quit(4)
            return
    quit(0)
