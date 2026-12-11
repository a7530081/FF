extends SceneTree

func _initialize():
    call_deferred("verify")

func verify():
    var project=ProjectSettings.globalize_path("res://../..").simplify_path()
    var cache=project+"/state/conversion-cache/"
    var identities=JSON.parse_string(FileAccess.get_file_as_string(project+"/config/characters/appearance.json")).identities
    var mount_seats=JSON.parse_string(FileAccess.get_file_as_string(cache+"mounts/riders.json"))
    var sizes=JSON.parse_string(FileAccess.get_file_as_string(project+"/config/travel/mount-body-scales.json")).mounts
    var stage=Node3D.new()
    root.add_child(stage)
    var errors=[]
    var bodies={}
    var seats_checked=0
    for row in identities:
        var body: String=row.modelRaceCode
        if bodies.has(body): continue
        bodies[body]=true
        var file=cache+"c0101/player-starter.scn" if body=="c0101" else cache+"creation/races/%d/THM.scn"%int(row.sourceMenuId)
        var rider=load(file).instantiate()
        stage.add_child(rider)
        for mount in mount_seats:
            var model=load(cache+"mounts/"+mount+"/mount.scn").instantiate()
            stage.add_child(model)
            var original_scale: Vector3=model.scale
            preload("res://FieldRider.gd").size_mount(model,int(mount),body)
            var expected: float=sizes[mount].scaleByModel[body]
            if not model.scale.is_equal_approx(original_scale*expected): errors.append([body,mount,"mount size"])
            for seat in mount_seats[mount]:
                var index=int(seat.index)
                var standing=rider.scale
                if not preload("res://FieldRider.gd").attach(model,rider,int(mount),index):
                    errors.append([body,mount,index,"attach"])
                    continue
                var path: String=rider.get_meta("riding_motion_library")
                var player=rider.get_node(rider.get_meta("animation_player_path"))
                var valid=body=="c0101" or path.get_base_dir().get_file()==body
                valid=valid and (rider.scale*expected).is_equal_approx(standing)
                for motion in [[true,false,""],[true,true,""],[false,false,"air"]]:
                    preload("res://FieldRider.gd").update_motion(rider,motion[0],motion[1],motion[2])
                    player.advance(.1)
                    valid=valid and str(player.current_animation).begins_with("rider/")
                preload("res://FieldRider.gd").detach(rider)
                if not valid or rider.get_parent()!=stage or not rider.scale.is_equal_approx(standing): errors.append([body,mount,index,"pose or restoration"])
                seats_checked+=1
            model.free()
        rider.free()
        await process_frame
    var passed=errors.is_empty() and seats_checked==162
    var evidence=FileAccess.open(project+"/evidence/travel/race-rider-motion.json",FileAccess.WRITE)
    evidence.store_string(JSON.stringify({"passed":passed,"bodyTypes":bodies.size(),"seatChecks":seats_checked,"errors":errors},"  "))
    evidence.close()
    quit(0 if passed else 1)
