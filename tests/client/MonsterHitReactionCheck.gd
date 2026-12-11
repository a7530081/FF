extends SceneTree

# Engineering check of MonsterHitReaction on every converted monster scene that carries cbba_add_dmg_f.
# Time is virtual (1/30 s per frame) so the run is deterministic and independent of other Godot instances.
# Scenarios per scene: single hit over idle, 6 hits within 1 s, two casters (alternating hit calls 0.1 s apart),
# and the same single and 6-hit cases over the move clip. For each: widest local bone offset the layer applied
# (layer.peak_degrees) and widest posed global-rotation difference against an identical copy without the reaction.
# Args: --render  also writes a contact sheet of one hit on two monsters (needs a display).
# It is an engineering measurement, not a playable fight.
const HitReaction = preload("res://MonsterHitReaction.gd")
const STEP = 1.0/30.0

func _initialize() -> void: call_deferred("exercise")

func rotations(rig: Skeleton3D) -> Array:
    var out := []
    for bone in rig.get_bone_count(): out.append(rig.get_bone_global_pose(bone).basis.orthonormalized().get_rotation_quaternion())
    return out

func widest(a: Array,b: Array) -> float:
    var most := 0.0
    for i in a.size(): most = maxf(most,rad_to_deg(a[i].angle_to(b[i])))
    return most

func scenes(project: String) -> Dictionary:
    var found := {}
    var dirs := [project+"/state/conversion-cache/field-hunts",project+"/state/conversion-cache/job-trials",project+"/state/conversion-cache/sastasha",project+"/state/conversion-cache/story-battles",project+"/state/conversion-cache/totorak-gimmicks"]
    for territory in DirAccess.get_directories_at(project+"/state/conversion-cache/territory-monsters"): dirs.append(project+"/state/conversion-cache/territory-monsters/"+territory)
    for dir in dirs:
        var path: String = dir+"/enemies.json"
        if not FileAccess.file_exists(path): continue
        var lookup: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
        for key in lookup:
            var entry = lookup[key]
            if typeof(entry) != TYPE_DICTIONARY or not entry.has("animatedScene") or not entry.has("animations"): continue
            var scene := str(entry.animatedScene)
            if found.has(scene) or not ResourceLoader.exists(scene): continue
            found[scene] = {"key":str(key),"idle":str(entry.animations.get("idle","")),"move":str(entry.animations.get("move",entry.animations.get("walk",""))),"territory":dir.get_file()}
    return found

# One scenario: returns {"local":..,"global":..,"restarts":..}
func run_case(stage: Node3D,scene: String,info: Dictionary,base_clip: String,hits: Array) -> Dictionary:
    var visual: Node3D = load(scene).instantiate()
    var bare: Node3D = load(scene).instantiate()
    bare.position.x = 500
    stage.add_child(visual)
    stage.add_child(bare)
    var players := [visual.get_node(visual.get_meta("animation_player_path")) as AnimationPlayer,bare.get_node(bare.get_meta("animation_player_path")) as AnimationPlayer]
    for player in players:
        if not player.has_animation(base_clip): base_clip = info.idle
        player.play(base_clip,0.0)
    var rigs := [visual.find_children("*","Skeleton3D",true,false)[0] as Skeleton3D,bare.find_children("*","Skeleton3D",true,false)[0] as Skeleton3D]
    for i in 3: await process_frame
    var result := {"local":0.0,"global":0.0,"restarts":0,"outcome":"","after":0.0}
    var seen := {"global":0.0}
    var layer = null
    var steps := int(ceil((float(hits.back())+1.4)/STEP))+2
    var next_hit := 0
    for step in steps:
        var now := step*STEP
        while next_hit < hits.size() and float(hits[next_hit]) <= now+0.0001:
            var outcome: String = HitReaction.react(visual)
            if result.outcome == "": result.outcome = outcome
            layer = rigs[0].get_node_or_null("HitReaction")
            if layer != null:
                layer.set_process(false)     # virtual time: the check advances layer.time itself
                if not layer.has_meta("measured"):
                    layer.set_meta("measured",true)
                    layer.modification_processed.connect(func(): seen.global = maxf(seen.global,widest(rotations(rigs[0]),rotations(rigs[1]))))
            next_hit += 1
        await process_frame
        if layer != null and layer.playing:
            layer.time += STEP
            if layer.time >= layer.clip.length:
                layer.playing = false
                layer.active = false
    for i in 3: await process_frame
    result.after = widest(rotations(rigs[0]),rotations(rigs[1]))
    if layer != null:
        result.local = layer.peak_degrees
        result.restarts = layer.restarts
    result.global = seen.global
    visual.queue_free()
    bare.queue_free()
    await process_frame
    return result

func exercise() -> void:
    var render := OS.get_cmdline_user_args().has("--render")
    var project := ProjectSettings.globalize_path("res://../..").simplify_path()
    var dest := project+"/evidence/client/spell-chain/hit-reaction"
    DirAccess.make_dir_recursive_absolute(dest)
    var headless := DisplayServer.get_name() == "headless"
    var stage := Node3D.new()
    root.add_child(stage)
    var found := scenes(project)
    var report := {"enabled":HitReaction.enabled,"weight":HitReaction.WEIGHT,"capDegrees":HitReaction.CAP_DEGREES,"scenes":found.size(),"rows":[],"failures":[],"noClip":[]}
    var burst := [0.0,0.17,0.34,0.5,0.67,0.84]
    var casters := [0.0,0.1,0.2,0.3,0.4,0.5,0.6,0.7]
    if render:
        await sheet(stage,found,dest)
        quit(0)
        return
    for scene in found:
        var info: Dictionary = found[scene]
        var probe: Node3D = load(scene).instantiate()
        var has_clip := probe.has_meta("animation_player_path") and (probe.get_node(probe.get_meta("animation_player_path")) as AnimationPlayer).has_animation(HitReaction.CLIP)
        probe.free()
        if not has_clip:
            report.noClip.append(scene.get_base_dir().get_file())
            continue
        var row := {"scene":scene.get_base_dir().get_file(),"territory":info.territory}
        var single = await run_case(stage,scene,info,info.idle,[0.0])
        var six = await run_case(stage,scene,info,info.idle,burst)
        var two = await run_case(stage,scene,info,info.idle,casters)
        var walk1 = await run_case(stage,scene,info,info.move,[0.0])
        var walk6 = await run_case(stage,scene,info,info.move,burst)
        row.single = {"local":snappedf(single.local,0.1),"global":snappedf(single.global,0.1),"after":snappedf(single.after,0.01),"outcome":single.outcome}
        row.six = {"local":snappedf(six.local,0.1),"global":snappedf(six.global,0.1),"restarts":six.restarts}
        row.twoCasters = {"local":snappedf(two.local,0.1),"global":snappedf(two.global,0.1),"restarts":two.restarts}
        row.walkSingle = {"local":snappedf(walk1.local,0.1),"global":snappedf(walk1.global,0.1),"after":snappedf(walk1.after,0.01)}
        row.walkSix = {"local":snappedf(walk6.local,0.1),"global":snappedf(walk6.global,0.1),"after":snappedf(walk6.after,0.01)}
        report.rows.append(row)
        if single.outcome != "played": report.failures.append("%s: %s"%[row.scene,single.outcome])
        for case in [single,six,two,walk1,walk6]:
            if case.local > HitReaction.CAP_DEGREES+0.01: report.failures.append("%s: local offset %.1f above the cap"%[row.scene,case.local])
        for case in [single,walk1]:
            if case.after > 0.5: report.failures.append("%s: pose did not return (%.2f deg)"%[row.scene,case.after])
    var maxes := {}
    for name in ["single","six","twoCasters","walkSingle","walkSix"]:
        var local := 0.0
        var glob := 0.0
        for row in report.rows:
            local = maxf(local,row[name].local)
            glob = maxf(glob,row[name].global)
        maxes[name] = {"maxLocal":local,"maxGlobal":glob}
    report.maxima = maxes
    report.passed = report.failures.is_empty() and not report.rows.is_empty()
    FileAccess.open(dest.path_join("report-v2.json"),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("Monster hit reaction ",JSON.stringify({"scenes":report.scenes,"measured":report.rows.size(),"noClip":report.noClip.size(),"failures":report.failures,"maxima":maxes,"passed":report.passed}))
    quit(0 if report.passed else 1)

# Contact sheet: one hit on two monsters, 8 frames each, side view, idle frozen so only the reaction moves.
func sheet(stage: Node3D,found: Dictionary,dest: String) -> void:
    var wanted := ["m0007b0001","m0019b0001"]
    var picks := []
    for scene in found:
        for w in wanted:
            if str(scene).contains(w) and picks.size() < 2 and not picks.any(func(p): return str(p).contains(w)): picks.append(scene)
    var size := 300
    var times := [0.0,0.067,0.133,0.2,0.333,0.5,0.8,1.2]
    var viewport := SubViewport.new()
    viewport.size = Vector2i(size,size)
    viewport.own_world_3d = true
    viewport.transparent_bg = false
    viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    root.add_child(viewport)
    var world := Node3D.new()
    viewport.add_child(world)
    var sun := DirectionalLight3D.new()
    sun.rotation_degrees = Vector3(-40,-60,0)
    world.add_child(sun)
    var env := WorldEnvironment.new()
    env.environment = Environment.new()
    env.environment.background_mode = Environment.BG_COLOR
    env.environment.background_color = Color("263143")
    env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.environment.ambient_light_color = Color.WHITE
    world.add_child(env)
    var camera := Camera3D.new()
    camera.projection = Camera3D.PROJECTION_ORTHOGONAL
    world.add_child(camera)
    var out := Image.create(size*times.size(),size*picks.size(),false,Image.FORMAT_RGB8)
    var rows := []
    for r in picks.size():
        var scene: String = picks[r]
        var info: Dictionary = found[scene]
        var visual: Node3D = load(scene).instantiate()
        world.add_child(visual)
        var player := visual.get_node(visual.get_meta("animation_player_path")) as AnimationPlayer
        player.play(info.idle,0.0)
        player.pause()
        var rig := visual.find_children("*","Skeleton3D",true,false)[0] as Skeleton3D
        for i in 3: await process_frame
        var box := AABB(rig.global_transform*rig.get_bone_global_pose(0).origin,Vector3.ZERO)
        for bone in rig.get_bone_count(): box = box.expand(rig.global_transform*rig.get_bone_global_pose(bone).origin)
        camera.size = maxf(box.size.y,maxf(box.size.x,box.size.z))*1.75
        camera.look_at_from_position(box.get_center()+Vector3(box.size.length()*2.0+3.0,0,0),box.get_center())
        player.seek(0.4,true)
        await process_frame
        player.seek(0.4,true)
        await process_frame
        var reference := rotations(rig)
        var peaks := []
        var seen := {"now":0.0}
        var rig_layer_hook := false
        for c in times.size():
            var react: String = HitReaction.react(visual) if c == 0 else "played"
            var layer = rig.get_node_or_null("HitReaction")
            if layer != null:
                layer.set_process(false)
                layer.time = times[c]
                layer.playing = true
            player.seek(0.4,true)    # frozen idle; the seek makes the skeleton update so the modifier runs
            if layer != null and not layer.has_meta("sheet"):
                layer.set_meta("sheet",true)
                layer.modification_processed.connect(func(): seen.now = widest(rotations(rig),reference))
            await process_frame
            player.seek(0.4,true)
            await process_frame
            await RenderingServer.frame_post_draw
            var image := viewport.get_texture().get_image()
            image.convert(Image.FORMAT_RGB8)
            out.blit_rect(image,Rect2i(0,0,size,size),Vector2i(c*size,r*size))
            peaks.append(snappedf(seen.now,0.1))
        rows.append({"scene":scene.get_base_dir().get_file(),"globalDifferenceDegreesPerFrame":peaks,"times":times})
        visual.queue_free()
        await process_frame
    out.save_jpg(dest.path_join("contact-sheet-v2.jpg"),0.9)
    FileAccess.open(dest.path_join("contact-sheet-v2.json"),FileAccess.WRITE).store_string(JSON.stringify(rows,"  "))
    print("contact sheet ",JSON.stringify(rows))
