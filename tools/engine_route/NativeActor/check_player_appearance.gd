extends SceneTree

func _initialize() -> void:
    call_deferred("run")

func run() -> void:
    var project=ProjectSettings.globalize_path("res://../..").simplify_path()
    var folder=project.path_join("evidence/client/creation/parts")
    DirAccess.make_dir_recursive_absolute(folder)
    var native=preload("res://NativeAppearance.gd")
    var light=DirectionalLight3D.new()
    root.add_child(light)
    light.rotation_degrees=Vector3(-25,20,0)
    light.light_energy=1.1
    var camera=Camera3D.new()
    root.add_child(camera)
    camera.environment=Environment.new()
    camera.environment.background_mode=Environment.BG_COLOR
    camera.environment.background_color=Color("26313b")
    camera.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    camera.environment.ambient_light_color=Color("f5eeec")
    camera.environment.ambient_light_energy=.9
    var samples=[]
    var ok=true
    for job in ["starter","conjurer","marauder","archer"]:
        var actor=load(project.path_join("state/conversion-cache/c0101/player-"+job+".scn")).instantiate()
        root.add_child(actor)
        var rig:Skeleton3D=actor.get_node(actor.get_meta("skeleton_path"))
        var player:AnimationPlayer=actor.get_node(actor.get_meta("animation_player_path"))
        player.play("idle",0,0)
        player.seek(.1,true)
        var head=rig.get_bone_global_pose(rig.find_bone("j_kao")).origin
        camera.position=head+Vector3(.38,.03,.95)
        camera.fov=27
        camera.look_at(head+Vector3(0,.095,0))
        for option in [[1,1],[2,2],[3,3],[4,4],[5,1],[6,1],[7,1],[1,4],[2,1]]:
            native.apply(actor,{"modelRaceCode":"c0101","faceId":option[0],"hairId":option[1]})
            var row={"job":job,"face":option[0],"hair":option[1]}
            for kind in native.options():
                var model=actor.get_node(native.ORIGINAL[kind])
                var shape:MeshInstance3D=model.find_children("*","MeshInstance3D",true,false)[0]
                var id=int(row[kind])
                var matches=shape.get_meta("appearance_part","")==kind and shape.get_meta("native_appearance_id",0)==id and shape.get_node(shape.skeleton)==rig
                var missing=[]
                for i in shape.skin.get_bind_count():
                    if rig.find_bone(shape.skin.get_bind_name(i))<0:missing.append(str(shape.skin.get_bind_name(i)))
                ok=ok and matches and missing.is_empty() and shape.mesh.get_faces().size()>0
                row[kind+"Mesh"]={"source":shape.get_meta("native_appearance_path",""),"triangles":shape.mesh.get_faces().size()/3,
                    "missingBinds":missing,"matches":matches}
            if job=="starter":
                await RenderingServer.frame_post_draw
                await RenderingServer.frame_post_draw
                var name="face-%d-hair-%d.png"%[option[0],option[1]]
                ok=ok and root.get_texture().get_image().save_png(folder.path_join(name))==OK
                row["image"]=name
            samples.append(row)
        actor.free()
    FileAccess.open(folder.path_join("playback.json"),FileAccess.WRITE).store_string(JSON.stringify({
        "passed":ok,"device":RenderingServer.get_video_adapter_name(),"checks":samples},"  "))
    print("NATIVE PLAYER APPEARANCE ",ok)
    quit(0 if ok else 1)
