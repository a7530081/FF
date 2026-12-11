extends SceneTree

# Standalone check (no authority, no fight) of the release takes in state/conversion-cache/vfx/release-motions.
# For each exported Action row it instantiates the player scene of the row's job, asks the same function the client
# uses (NativeActionLibrary.release_clip) for the take, plays it, and records the clip, its length and how far the
# posed skeleton is from the idle pose and from the thaumaturge cast_release the client used to borrow.
const ActionLibrary = preload("res://NativeActionLibrary.gd")
const SCENES = {"ARC":"player-archer.scn","BRD":"player-archer.scn","MRD":"player-marauder.scn","WAR":"player-marauder.scn","CNJ":"player-conjurer.scn","WHM":"player-conjurer.scn","GLA":"player-starter.scn","PLD":"player-starter.scn"}

func _initialize() -> void: call_deferred("exercise")

func angles(rig: Skeleton3D) -> Array:
    var out := []
    for b in rig.get_bone_count(): out.append(rig.get_bone_pose_rotation(b))
    return out

func widest(a: Array,b: Array) -> float:
    var most := 0.0
    for i in a.size(): most = maxf(most,rad_to_deg(a[i].angle_to(b[i])))
    return most

func exercise() -> void:
    var project := ProjectSettings.globalize_path("res://../..").simplify_path()
    ActionLibrary.base = project.path_join("state/conversion-cache/vfx/actions")
    var index: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(project+"/state/conversion-cache/vfx/release-motions/index.json"))
    var presentation = JSON.parse_string(FileAccess.get_file_as_string(project+"/state/conversion-cache/vfx/actions/presentation.json"))
    var report := {"rows":[],"failures":[]}
    var scenes := {}
    for row in index.rows:
        var item: Dictionary = index.rows[row]
        var job := ""
        for j in item.jobs:
            if SCENES.has(j) and (job.is_empty() or j in ["GLA","PLD"] and not (job in ["ARC","MRD","CNJ"])): job = j
        if job.is_empty(): continue
        var path: String = project+"/state/conversion-cache/c0101/"+str(SCENES[job])
        var visual: Node3D = load(path).instantiate()
        root.add_child(visual)
        var player := visual.get_node(visual.get_meta("animation_player_path")) as AnimationPlayer
        var rig := visual.get_node(visual.get_meta("skeleton_path")) as Skeleton3D
        var entry := {"row":int(row),"jobs":item.jobs,"scene":SCENES[job]}
        # The first actor-0 take of the release timeline, as SpellEffects.release_clip asks for it.
        var take := ""
        for cue in presentation.actions[row].motion.release:
            if int(cue.actorIndex) == 0: take = str(cue.clip); break
        entry.take = take
        var clip := ActionLibrary.release_clip(int(row),take,player,visual)
        entry.clip = clip
        if clip.is_empty():
            report.failures.append("%s: no clip for %s"%[row,take])
        else:
            player.play("idle" if player.has_animation("idle") else player.get_animation_list()[0],0.0)
            player.advance(0.2)
            var idle := angles(rig)
            player.play(clip,0.0)
            var length := player.get_animation(clip).length
            player.advance(length*0.4)
            var pose := angles(rig)
            entry.seconds = snappedf(length,0.001)
            entry.degreesFromIdle = snappedf(widest(pose,idle),0.1)
            if player.has_animation("cast_release"):
                player.play("cast_release",0.0)
                player.advance(player.get_animation("cast_release").length*0.4)
                entry.degreesFromBorrowedCastRelease = snappedf(widest(pose,angles(rig)),0.1)
            if entry.degreesFromIdle < 1.0: report.failures.append("%s: the take %s did not move the skeleton"%[row,take])
        report.rows.append(entry)
        visual.queue_free()
        await process_frame
    report.passed = report.failures.is_empty()
    DirAccess.make_dir_recursive_absolute(project+"/evidence/client/spell-chain/release-motions")
    FileAccess.open(project+"/evidence/client/spell-chain/release-motions/report.json",FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("Release motions ",report.rows.size()," rows, failures ",report.failures)
    quit(0 if report.passed else 1)
