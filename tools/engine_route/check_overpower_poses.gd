extends SceneTree

func _initialize() -> void: call_deferred("run")

func run() -> void:
    var project=ProjectSettings.globalize_path("res://../..").simplify_path()
    var menu=JSON.parse_string(FileAccess.get_file_as_string(project.path_join("config/characters/appearance.json")))
    var bodies={}
    for row in menu.identities:
        if not bodies.has(row.modelRaceCode): bodies[row.modelRaceCode]=int(row.sourceMenuId)
    var samples={}
    var passed=bodies.size()==18
    for code in bodies:
        var path="c0101/player-marauder.scn" if code=="c0101" else "creation/races/%s/MRD.scn"%bodies[code]
        var actor=load(project.path_join("state/conversion-cache").path_join(path)).instantiate()
        root.add_child(actor)
        var motion=preload("res://NativeActionMotion.gd").new()
        motion.project_root=project
        actor.add_child(motion)
        var rig: Skeleton3D=actor.get_node(actor.get_meta("skeleton_path"))
        var player: AnimationPlayer=actor.get_node(actor.get_meta("animation_player_path"))
        var bone=rig.find_bone("n_buki_r")
        var points=[]
        for tick in [10,32,54]:
            motion.start(41,tick)
            await process_frame
            points.append(rig.get_bone_global_pose(bone).origin)
        var delta=maxf(points[0].distance_to(points[1]),points[1].distance_to(points[2]))
        var ok=player.current_animation=="overpower/cbbm_ws_s12" and bone>=0 and delta>.03
        samples[code]={"passed":ok,"sourceMenuId":bodies[code],"animation":player.current_animation,
            "bone":"n_buki_r","maxDisplacement":delta,"nativeBonePoints":points.map(func(p): return [p.x,p.y,p.z])}
        passed=passed and ok
        actor.queue_free()
        await process_frame
    FileAccess.open(project.path_join("evidence/client/overpower/body-poses.json"),FileAccess.WRITE).store_string(
        JSON.stringify({"passed":passed,"samples":samples,"serverTicksAfterCast":[10,32,54]},"  "))
    print("OVERPOWER BODY MOTIONS ",passed," bodies=",samples.size())
    quit(0 if passed else 1)
