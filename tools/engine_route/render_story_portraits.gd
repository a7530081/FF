extends SceneTree

func _initialize() -> void:
    call_deferred("render")

func render() -> void:
    var project_root=ProjectSettings.globalize_path("res://../..").simplify_path()
    var src=project_root+"/state/conversion-cache/towns/"
    var out=project_root+"/state/conversion-cache/story/portraits/"
    DirAccess.make_dir_recursive_absolute(out)
    # Render on the root viewport so frequent journal refreshes need zero live worlds.
    root.content_scale_size=Vector2i(0,0)
    root.transparent_bg=true
    var world=Node3D.new()
    root.add_child(world)
    var env=WorldEnvironment.new()
    env.environment=Environment.new()
    env.environment.background_mode=Environment.BG_COLOR
    env.environment.background_color=Color(0,0,0,0)
    env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.environment.ambient_light_color=Color.WHITE
    env.environment.ambient_light_energy=0.74
    world.add_child(env)
    var key=DirectionalLight3D.new()
    key.rotation_degrees=Vector3(-30,-25,0)
    key.light_energy=0.74
    world.add_child(key)
    var camera=Camera3D.new()
    world.add_child(camera)
    camera.fov=30
    camera.current=true
    var failures=[]
    for city in ["uldah","gridania","limsa","meetings"]:
        var directory=src+city+"/npcs/"
        var roster=JSON.parse_string(FileAccess.get_file_as_string(directory+"roster.json"))
        for k in roster:
            var entry=roster[k]
            var path=directory+str(entry.scene)
            var target=out+str(int(entry.baseId))+".png"
            var source=load(path)
            if source==null: failures.append(path); continue
            var actor=source.instantiate()
            world.add_child(actor)
            var player=actor.get_node(actor.get_meta("animation_player_path"))
            player.play("idle")
            player.seek(0.5,true)
            player.pause()
            var rig=actor.get_node(actor.get_meta("skeleton_path"))
            var bone=rig.find_bone("j_kao")
            var face=rig.to_global(rig.get_bone_global_pose(bone).origin)
            var focus=face-Vector3.UP*0.05
            camera.position=focus+Vector3(0.08,0.07,1.18 if face.y>1.1 else 0.88)
            camera.look_at(focus)
            await RenderingServer.frame_post_draw
            await RenderingServer.frame_post_draw
            if root.get_texture().get_image().save_png(target)!=OK: failures.append(target)
            actor.queue_free()
            await process_frame
    print("Rendered native contact portraits; issues ",failures)
    quit(0 if failures.is_empty() else 1)
