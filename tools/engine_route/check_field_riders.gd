extends SceneTree

const Rider=preload("res://FieldRider.gd")

func _initialize() -> void: call_deferred("check")

func check() -> void:
    var base=ProjectSettings.globalize_path("res://../..").simplify_path()
    var cache=base+"/state/conversion-cache/"
    var output=base+"/evidence/travel/"
    DirAccess.make_dir_recursive_absolute(output)
    var capture=DisplayServer.get_name()!="headless"
    var failures=[]
    var results={}
    var wardrobe=preload("res://NativeWardrobe.gd").new()
    wardrobe.configure(base)
    var stage=Node3D.new()
    root.add_child(stage)
    var env=WorldEnvironment.new()
    env.environment=Environment.new()
    env.environment.background_mode=Environment.BG_COLOR
    env.environment.background_color=Color("343e46")
    env.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.environment.ambient_light_color=Color.WHITE
    env.environment.ambient_light_energy=0.8
    stage.add_child(env)
    var light=DirectionalLight3D.new()
    light.rotation_degrees=Vector3(-36,-28,0)
    light.light_energy=1.05
    stage.add_child(light)
    var camera=Camera3D.new()
    stage.add_child(camera)
    camera.fov=41
    camera.current=true
    var looks=["c0101/player-starter.scn","towns/meetings/npcs/1003987.scn","c0101/player-marauder.scn","towns/uldah/npcs/gear.scn"]
    var book=JSON.parse_string(FileAccess.get_file_as_string(base+"/config/travel/mounts.json"))
    for ride in book.mounts:
        var k=str(int(ride.id))
        var model=load(cache+"mounts/"+k+"/mount.scn").instantiate()
        stage.add_child(model)
        var mount_anim=model.find_children("*","AnimationPlayer",true,false)[0]
        mount_anim.play("cbnm_id0")
        mount_anim.advance(0.35)
        var riders=[]
        var seats=int(ride.seatCount)
        var points=[]
        for i in seats:
            var person=load(cache+looks[i%looks.size()]).instantiate()
            stage.add_child(person)
            riders.append(person)
            if not Rider.attach(model,person,int(k),i):
                failures.append("Could not attach "+k+"/"+str(i))
                continue
            if i==0:
                wardrobe.dress(person,{"weapon":"item.31426"},{})
                var worn=person.get_meta("wardrobe_nodes",[])
                if worn.size()!=1 or worn[0].visible: failures.append("Mounted equipment change "+k)
            var anim=person.get_node(person.get_meta("animation_player_path"))
            var rig=person.get_node(person.get_meta("skeleton_path"))
            var hip=rig.find_bone("j_kosi")
            var p0=rig.to_global(rig.get_bone_global_pose(hip).origin)
            points.append(p0)
            Rider.update_motion(person,true,true)
            anim.advance(0.22)
            var p1=rig.to_global(rig.get_bone_global_pose(hip).origin)
            var key=k+"/"+str(i)
            results[key]={"socket":person.get_parent().bone_name,"position":[p0.x,p0.y,p0.z],"flyingClip":anim.current_animation,
                "hipShiftMeters":p0.distance_to(p1),"sourcePoseCount":Rider.seat_data[k][i].takes.size(),"eid":Rider.seat_data[k][i].bind.elementId}
            Rider.update_motion(person,false,false)
            anim.advance(0.16)
        for i in points.size():
            for j in range(i):
                if points[i].distance_to(points[j])<0.32: failures.append("Overlapping seats "+k)
        if k=="15": camera.position=Vector3(3.8,2.5,4.0);camera.look_at(Vector3(0,1.45,0))
        elif k=="222": camera.position=Vector3(8.4,4.4,5.4);camera.look_at(Vector3(0,2.0,-0.3))
        elif k=="247": camera.position=Vector3(15,11,19);camera.look_at(Vector3(0,6.8,0))
        else: camera.position=Vector3(3.5,2.7,3.0);camera.look_at(Vector3(0,0.88,0))
        if capture:
            await RenderingServer.frame_post_draw
            await RenderingServer.frame_post_draw
            if root.get_texture().get_image().save_png(output+"mount-seat-"+k+".png")!=OK: failures.append("Could not capture "+k)
            if k=="247":
                mount_anim.play("cbnm_fmt_id0")
                mount_anim.advance(.35)
                for rider in riders: Rider.update_motion(rider,false,true)
                await RenderingServer.frame_post_draw
                await RenderingServer.frame_post_draw
                if root.get_texture().get_image().save_png(output+"mount-seat-"+k+"-flight.png")!=OK: failures.append("Flight capture "+k)
        for person in riders:
            Rider.detach(person)
            if person==riders[0]:
                var worn=person.get_meta("wardrobe_nodes",[])
                var original=person.find_child("WeaponSocket",true,false)
                if worn.size()!=1 or not worn[0].visible or original==null or original.visible: failures.append("Dismounted equipment "+k)
            var player=person.get_node(person.get_meta("animation_player_path"))
            if person.get_parent()!=stage or player.has_animation_library("rider") or player.current_animation!="idle": failures.append("Dismount "+k)
            person.queue_free()
        model.queue_free()
        await process_frame
    var file=FileAccess.open(output+("mount-seat-render.json" if capture else "mount-seat-headless.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify({"seats":results,"failures":failures},"  "))
    file.close()
    print("Verified rider seats ",results.size()," issues ",failures)
    quit(0 if failures.is_empty() else 1)
