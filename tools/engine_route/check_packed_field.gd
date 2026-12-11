extends SceneTree

func _initialize() -> void:
    call_deferred("check")

func check() -> void:
    var args:=OS.get_cmdline_user_args()
    if args.size()!=3: quit(2); return
    var zone=args[0]
    var mode=args[1]
    var out=args[2]
    var project=ProjectSettings.globalize_path("res://../..").simplify_path()
    var cache=project.path_join("state/conversion-cache/field-hunts").path_join(zone)
    var manifest=JSON.parse_string(FileAccess.get_file_as_string(cache.path_join("region.json")))
    var camera:=Camera3D.new()
    root.add_child(camera)
    camera.position=Vector3(0,5.5,12.2)
    camera.look_at(Vector3(0,1,3))
    var world:=WorldEnvironment.new()
    var profile=JSON.parse_string(FileAccess.get_file_as_string(project+"/config/travel/field-daylight.json"))[zone]
    var color=profile.fog.fog_color.rgba
    world.environment=Environment.new()
    world.environment.background_mode=Environment.BG_COLOR
    world.environment.background_color=Color8(color[0],color[1],color[2])
    world.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    world.environment.ambient_light_color=world.environment.background_color.lightened(0.65)
    world.environment.ambient_light_energy=.43*profile.sun.ambient_light_scale
    root.add_child(world)
    var sun:=DirectionalLight3D.new()
    sun.rotation_degrees=Vector3(-35,-35,0)
    sun.light_energy=profile.sun.sunlight.intensity
    sun.shadow_enabled=true
    root.add_child(sun)
    await RenderingServer.frame_post_draw
    var gpu_before=RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED)
    var start=Time.get_ticks_usec()
    var instances=0
    if mode=="packed":
        var packed=load(cache.path_join("field.scn")) as PackedScene
        if packed==null: quit(3); return
        var scene=packed.instantiate()
        instances=scene.get_meta("native_instances")
        root.add_child(scene)
    else:
        var raw=preload("res://NativeScene.gd").new()
        root.add_child(raw)
        var c=manifest.center
        raw.load_manifest(cache.path_join("region.json"),cache.path_join("models/model-lookup.json"),Vector3(c[0],c[1],c[2]),INF,true)
        instances=raw.loaded_instances
    var built=Time.get_ticks_usec()
    if instances!=manifest.instances.size(): quit(4); return
    await RenderingServer.frame_post_draw
    RenderingServer.force_sync()
    var drawn=Time.get_ticks_usec()
    root.get_texture().get_image().save_png(out+".png")
    var file=FileAccess.open(out+".json",FileAccess.WRITE)
    file.store_string(JSON.stringify({"zone":zone,"mode":mode,"instances":instances,"engineLoadMs":(built-start)/1000.0,
        "firstFrameMs":(drawn-start)/1000.0,"reportedTextureBytes":RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED)-gpu_before,
        "renderer":RenderingServer.get_video_adapter_name()},"  ")+"\n")
    file.close()
    quit()
