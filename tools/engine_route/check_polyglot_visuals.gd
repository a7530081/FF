extends SceneTree

const Click=preload("res://ClientTestInput.gd")
var client
var config
var output: String
var school: String

func _initialize() -> void: call_deferred("run")

func actor() -> Dictionary:
    for a in client.state.combat.actors:
        if a.id==config.id:return a
    return {}

func shot(label: String) -> void:
    if DisplayServer.get_name()=="headless":return
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png(output.path_join(school+("-70" if config.hardcast else "")+"-"+label+".png"))

func inspect_layers(cue) -> void:
    var folder=client.project_root.path_join("state/test-work/polyglot-layers")
    DirAccess.make_dir_recursive_absolute(folder)
    paused=true
    var active=cue.layers.filter(func(l):return l.node.visible)
    for l in active:l.node.hide()
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png(folder.path_join("base.png"))
    for l in active:
        l.node.show()
        await RenderingServer.frame_post_draw
        root.get_texture().get_image().save_png(folder.path_join("%s.png"%l.particle_index))
        l.node.hide()
    for l in active:l.node.show()
    paused=false

func run() -> void:
    config=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check=true
    client.api.base_url=config.url
    client.api.token=config.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for a in client.catalog.abilities:client.abilities[a.id]=a
    await client._choose_character(config.id)
    school=str(config.skill).get_slice(".",1)
    output=client.project_root.path_join("evidence/client/polyglot")
    DirAccess.make_dir_recursive_absolute(output)
    var before=actor().polyglot
    var activated=false
    var until=Time.get_ticks_msec()+7500
    var evidence={"phases":{},"sounds":{},"events":[],"draft":config.draft,"gaugeBefore":before,"motion":"","castMotion":{}}
    while Time.get_ticks_msec()<until:
        var id=str(config.skill)
        if not activated and actor().nextCastAt<=client.state.combat.tick and client.job_hud.manual_buttons.has(id):
            var button=client.job_hud.manual_buttons[id]
            if not button.disabled:
                activated=await Click.click(client,button)
        var body=client.actors[config.id]
        var motion: AnimationPlayer=body.get_node(body.get_meta("animation_player_path"))
        if motion.current_animation=="polyglot/cbbm_mgc_blk_3":evidence.motion=motion.current_animation
        if motion.current_animation in ["polyglot/cbbm_mgc_blk_1","polyglot/cbbm_mgc_blk_2lp"]:evidence.castMotion[motion.current_animation]=true
        for cue in client.spell_effects.effects:
            if cue.element!=school or cue.age<.08 or cue.get_meta("actor_id")!=config.id:continue
            var delay=.67 if cue.phase=="impact" else .14
            if evidence.phases.has(cue.phase) or cue.age<delay: continue
            var paths={}
            for layer in cue.layers:
                if layer.node.visible and layer.mat.albedo_color.a>.04:
                    paths[layer.path]=int(paths.get(layer.path,0))+1
            if paths.is_empty():continue
            evidence.phases[cue.phase]={"paths":paths,"ageSeconds":cue.age,"position":str(cue.position)}
            if cue.phase=="impact":
                await shot("impact")
                if config.layerDiagnostics:await inspect_layers(cue)
            elif cue.phase=="release":await shot("release")
            elif cue.phase=="charge":await shot("charge")
        var sounds=client.spell_effects.weapon_voices
        for voice in sounds:
            if str(voice).begins_with("polyglot"):
                var playing=sounds[voice].diagnostics()
                if playing.played_sounds>0: evidence.sounds[voice]=playing.history
        evidence.events=client.state.combat.events.filter(func(e):return e.actorId==config.id and e.abilityId==id)
        var phases=evidence.phases
        if phases.has("release") and phases.has("impact") and (school=="xenoglossy" or phases.has("hit")) and not evidence.sounds.is_empty():
            if school=="xenoglossy" or evidence.sounds.keys().any(func(k):return str(k).begins_with("polyglot.hit.")):break
        await process_frame
    var hits=evidence.events.filter(func(e):return e.kind=="damage")
    var actual=evidence.events.filter(func(e):return e.kind=="cast-completed")
    evidence.gaugeAfter=actor().polyglot
    evidence.clickedHotbar=activated
    var correct_hits=hits.size()>=2 if school=="foul" else hits.size()==1
    var expected_sounds=hits.size()+1 if school=="foul" else 1
    evidence.passed=activated and before>0 and evidence.gaugeAfter==before-1 and actual.size()==1 and correct_hits and evidence.phases.has("impact") and evidence.phases.has("release") and not evidence.motion.is_empty() and evidence.sounds.size()==expected_sounds
    evidence.fixture="Level 86 Black Mage and deterministic quarry draw seed. A live enemy defeat earned the draft and Amplifier supplied the charge. The real Godot hotbar cast the spell."
    if config.hardcast:
        evidence.fixture="Level 70 Black Mage entered the quarry with Foul already learned for the test. Blizzard enabled Enochian and 30 seconds of combat naturally produced its Polyglot charge."
        evidence.passed=evidence.passed and not evidence.castMotion.is_empty() and evidence.phases.has("charge") and actual[0].resolvesAt-actual[0].castStartedAt==120
    else:
        evidence.passed=evidence.passed and actual[0].resolvesAt==actual[0].castStartedAt
    FileAccess.open(output.path_join(school+("-70" if config.hardcast else "")+".json"),FileAccess.WRITE).store_string(JSON.stringify(evidence,"  "))
    print("POLYGLOT ",school," passed ",evidence.passed," phases ",evidence.phases.keys()," audio ",evidence.sounds.keys()," damage events ",hits.size()," note ",client.status.text)
    client.set_process(false)
    client.encounter_view.reset_run()
    client.spell_effects.clear()
    client.native_music.select_cue("","")
    await create_timer(.6).timeout
    client.queue_free()
    await process_frame
    quit(0 if evidence.passed else 1)
