extends SceneTree

# Isolate each restored room through the production map, actor and timeline loaders.
# This checks rendering separately from the server's encounter and completion rules.
const ROOMS = {
    "chopper":[[411,351,"銳牙夸爾"]],
    "madison":[[413,0,"麥迪森船長"]],
    "waverider":[[416,9,"麥迪森船長"]],
    "denn":[[417,556,"海虎牙 鄧恩"],[418,555,"鄧恩的護衛"]]
}
const NATIVE_VISUAL = preload("res://NativeTimelineVisual.gd")
var reports=[]
var failures=[]

func _initialize():
    call_deferred("verify")

func verify():
    var game=load("res://Main.tscn").instantiate()
    root.add_child(game)
    await process_frame
    game.set_process(false)
    game.canvas.hide()
    var source=JSON.parse_string(FileAccess.get_file_as_string(game.project_root+"/state/conversion-cache/sastasha/enemies.json"))
    var directory=game.project_root+"/evidence/client/sastasha"
    DirAccess.make_dir_recursive_absolute(directory)
    var render=DisplayServer.get_name()!="headless"
    for room in ROOMS:
        game.encounter_view.reset_run()
        game._load_dungeon({"sceneKey":"sastasha","routeId":"sastasha.study"})
        game._load_sastasha(game._sastasha_room({},{"encounterId":"sastasha."+room}))
        var field=game.scene_map
        var record={"room":room,"placed":field.geometry.loaded_instances,"floorSamples":field.ground.heights.size(),"actors":[]}
        if field.geometry.loaded_instances<100 or not is_zero_approx(field.height_at(0,0)):failures.append(room+" ground")
        var snapshots=[]
        for spec in ROOMS[room]:
            var base:int=spec[0]
            var found=source.values().filter(func(x):return int(x.get("baseId",0))==base or float(base) in x.get("baseIds",[]))
            if found.size()!=1:
                failures.append("Missing BNpcBase "+str(base))
                continue
            var row=found[0]
            snapshots.append({"id":str(base),"name":spec[2],"maxHealth":1,"health":1,"position":{"x":-2.0 if base==418 else 0.0,"z":2.0 if base==418 else 0.0},
                "nativeModelPath":row.nativePath,"nativeMaterialVariant":row.variant,"modelScale":row.nativeScale})
        game.encounter_view.update_enemies(snapshots,"",0)
        var player:Node3D=game.actors["preview"]
        player.position=Vector3(2,field.height_at(2,2),2)
        player.rotation.y=-3.0*PI/4.0
        for spec in ROOMS[room]:
            var id=str(spec[0])
            if not game.encounter_view.entities.has(id):continue
            var actor:Node3D=game.encounter_view.entities[id]
            var model=actor.get_node_or_null("Visual")
            if model==null or not model.has_meta("skeleton_path"):
                failures.append("Missing scene / skeleton for "+id)
                continue
            actor.get_node("Nameplate").hide()
            var animator=model.get_node(model.get_meta("animation_player_path"))
            var aid=int(spec[1])
            var actor_record={"bnpcBase":spec[0],"bones":model.get_node(model.get_meta("skeleton_path")).get_bone_count(),"model":snapshots[record.actors.size()].nativeModelPath,"action":aid}
            if aid:
                game.encounter_view.present_event({"kind":"enemy-attack-resolved","actorId":id,"abilityId":"sastasha-action."+str(aid),"tick":0},0)
                var expected=game.encounter_view.bindings[id].attacks["sastasha-action."+str(aid)].release
                actor_record.clip=animator.current_animation
                if animator.current_animation!=expected: failures.append("Wrong release motion for "+id)
                animator.seek(minf(animator.current_animation_length*.35,.55),true)
                animator.pause()
                var library=game.spell_effects.timeline_libraries["sastasha" if aid!=9 else "class-adapters"]
                var action=library.actions[str(aid)]
                actor_record.layers={}
                actor_record.attachmentBones={}
                game.camera.position=game._dungeon_camera_offset()
                game.camera.look_at(Vector3(0,1.05,.4))
                for stage in ["charge","release","hit"]:
                    var calls=action.get("visualCalls",{}).get(stage,[])
                    if calls.is_empty():continue
                    var cue=NATIVE_VISUAL.new()
                    cue.phase=stage
                    var ok=cue.prepare_calls(library,calls,stage=="hit",game.spell_effects.quad,true)
                    actor_record.layers[stage]=cue.layers.size()
                    if not ok:failures.append("Missing authored "+stage+" for "+id)
                    game.spell_effects.add_child(cue)
                    cue.bind_actor(player if stage=="hit" else actor,library)
                    cue.anchor=Vector3.UP*0.9
                    var bones=[]
                    for layer in cue.layers:
                        if layer.has("rig"):
                            var bone=String(layer.rig.get_bone_name(layer.bone))
                            if not bones.has(bone):bones.append(bone)
                    actor_record.attachmentBones[stage]=bones
                    if stage=="charge" and aid in [351,556] and not "n_hara" in bones:failures.append("Missing cast EID 30 for "+id)
                    if stage=="release" and aid in [555,556] and not "j_kao" in bones:failures.append("Missing mouth EID 17 for "+id)
                    if render:
                        cue.age=minf(.38,cue.lifetime*.35)
                        cue.draw_frame()
                        for frame in 8:await RenderingServer.frame_post_draw
                        root.get_texture().get_image().save_png(directory+"/action-%d-%s.png"%[aid,stage])
                        if "--layers" in OS.get_cmdline_user_args() and stage=="charge" and aid==351:
                            var temp=game.project_root+"/state/test-work/sastasha-angles"
                            DirAccess.make_dir_recursive_absolute(temp)
                            for layer in cue.layers:
                                for other in cue.layers:other.node.visible=other==layer
                                for frame in 3:await RenderingServer.frame_post_draw
                                root.get_texture().get_image().save_png(temp+"/layer-"+str(layer.particle_index)+".png")
                    cue.free()
            record.actors.append(actor_record)
        game.camera.position=game._dungeon_camera_offset()
        game.camera.look_at(Vector3(0,1.05,.4))
        if render:
            for i in 4: await RenderingServer.frame_post_draw
            if root.get_texture().get_image().save_png(directory+"/"+room+".png")!=OK:failures.append("Screenshot failed")
            if "--angles" in OS.get_cmdline_user_args():
                var scratch=game.project_root+"/state/test-work/sastasha-angles"
                DirAccess.make_dir_recursive_absolute(scratch)
                for i in 8:
                    var angle=i*TAU/8
                    game.camera.position=Vector3(sin(angle)*8,4.5,cos(angle)*8)
                    game.camera.look_at(Vector3(0,1,0))
                    for n in 2:await RenderingServer.frame_post_draw
                    root.get_texture().get_image().save_png(scratch+"/%s-%d.png"%[room,i])
        reports.append(record)
        await process_frame
    var output=FileAccess.open(directory+"/rooms"+("" if render else "-headless")+".json",FileAccess.WRITE)
    output.store_string(JSON.stringify({"passed":failures.is_empty(),"rendered":render,"scope":"Client stage, placed terrain, restored model and source clip / particle library checks","rooms":reports,"failures":failures},"  ")+"\n")
    output.close()
    print(JSON.stringify(failures))
    quit(0 if failures.is_empty() else 1)
