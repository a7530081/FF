extends SceneTree

func _initialize() -> void:
    call_deferred("verify")

func verify() -> void:
    var args := OS.get_cmdline_user_args()
    if args.size()!=1: quit(2); return
    var quest := args[0]
    var game=load("res://Main.tscn").instantiate()
    root.add_child(game)
    await process_frame
    game.set_process(false)
    game.canvas.hide()
    var routes=JSON.parse_string(FileAccess.get_file_as_string(game.project_root+"/config/story/battle-routes.json"))
    var choices=routes.filter(func(route):return route.dungeon.id=="story-battle."+quest)
    if choices.size()!=1: quit(2); return
    var route=choices[0]
    game._load_dungeon({"sceneKey":route.sceneKey,"routeId":route.dungeon.id})
    if game.scene_map.geometry==null or game.scene_map.geometry.loaded_instances==0: quit(3); return
    var mob=route.stages[0].enemies[0].duplicate(true)
    mob.health=mob.maxHealth
    game.encounter_view.update_enemies([mob],mob.id,0)
    var view=game.encounter_view.entities[mob.id].get_node_or_null("Visual")
    if view==null or not view.has_meta("skeleton_path"): quit(4); return
    var ability=mob.attacks[0].id
    game.encounter_view.present_event({"kind":"enemy-attack-resolved","actorId":mob.id,"abilityId":ability,"tick":0},0)
    var event=game.encounter_view.animation_events.back()
    if event.clip!=game.encounter_view.bindings[mob.id].attacks[ability].release: quit(5); return
    var anim=view.get_node(view.get_meta("animation_player_path"))
    anim.seek(minf(anim.current_animation_length*0.3,0.6),true)
    anim.pause()
    var spawn=route.actorSpawns[0]
    var avatar=game.actors["preview"]
    avatar.show()
    avatar.position=Vector3(spawn.x,game._ground_height(spawn.x,spawn.z),spawn.z)
    avatar.rotation.y=PI
    game.camera.position=avatar.position+Vector3(10,12,14)
    game.camera.look_at(avatar.position+Vector3.UP)
    for frame in 4: await RenderingServer.frame_post_draw
    var folder=game.project_root+"/evidence/client/story/battles"
    DirAccess.make_dir_recursive_absolute(folder)
    if root.get_texture().get_image().save_png(folder+"/"+quest+".png")!=OK: quit(6); return
    var file=FileAccess.open(folder+"/"+quest+".json",FileAccess.WRITE)
    file.store_string(JSON.stringify({"quest":quest,"sceneKey":game.scene_key,"nativeInstances":game.scene_map.geometry.loaded_instances,
        "issues":game.scene_map.geometry.issues,"floorSamples":game.scene_map.ground.heights.size(),"actorBones":view.get_node(view.get_meta("skeleton_path")).get_bone_count(),
        "sourceModel":mob.nativeModelPath,"sourceClip":event.clip,"sourceAction":ability}, "  ")+"\n")
    file.close()
    quit()
