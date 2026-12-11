extends SceneTree

# The original city terminates at a zone load. Bake the destination's actual
# outdoor slice for the view through the doorway before the authority handoff.
func _initialize() -> void:
    call_deferred("_bake")

func _bake() -> void:
    var client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.set_process(false)
    client.canvas.hide()
    for actor in client.actors.values():actor.hide()
    var list=JSON.parse_string(FileAccess.get_file_as_string(client.project_root+"/config/travel/fields.json"))
    for zone in list:
        var field=load("res://FieldExploration.gd").new()
        client.add_child(field)
        field.build(client,zone)
        for child in field.get_children():
            if child is Node3D and child!=field.terrain and not child is Light3D:child.hide()
        var eye:=Vector3(0,field.terrain.height_at(0,0)+2.1,0)
        client.camera.position=eye
        var forward:=Vector3(1.0,0,-0.24).normalized() if int(zone.id)==140 else Vector3(-0.7,0,-0.7).normalized()
        client.camera.look_at(eye+forward*30+Vector3.DOWN*0.25)
        client.camera.fov=75
        for frame in range(4):await RenderingServer.frame_post_draw
        var path:String=client.project_root+"/state/conversion-cache/towns/"+str(zone.cityId)+"/travel/destination.png"
        if root.get_texture().get_image().save_png(path)!=OK:quit(2);return
        field.queue_free()
        await process_frame
    quit()
