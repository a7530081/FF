extends SceneTree

const Click=preload("res://ClientTestInput.gd")

func _initialize() -> void: call_deferred("verify")

func verify() -> void:
    var config=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    var client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check=true
    client.api.base_url=config.url
    client.api.token=config.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    await client._choose_character(config.id)
    var target="quarry-forewatch"
    await client._command("target",{"targetId":target})
    var dir=client.project_root.path_join("evidence/client/fire")
    var report={"clicked":false,"phases":{},"frames":{},"audible":{},"damage":0,"sourceSocket":false,
        "minTravel":1.0,"maxTravel":0.0,"genericEffects":0,"device":RenderingServer.get_video_adapter_name()}
    var shot={}
    var timing={"runId":client.state.character.run.id,"authorityHz":60}
    var display_clock=Time.get_ticks_usec()
    var initial_hp=-1
    var limit=Time.get_ticks_msec()+7200
    while Time.get_ticks_msec()<limit:
        if not report.clicked:
            var btn=client.job_hud.manual_buttons.get("thm.fire")
            if is_instance_valid(btn) and not btn.disabled: report.clicked=await Click.click(client,btn)
        var combat=client.state.combat
        var observed_us=Time.get_ticks_usec()-display_clock
        for enemy in combat.enemies:
            if enemy.id!=target: continue
            if initial_hp<0: initial_hp=int(enemy.health)
            if int(enemy.health)<initial_hp and not timing.has("hpSnapshot"):
                timing.hpSnapshot={"tick":combat.tick,"observedUs":observed_us,"hp":enemy.health}
        var displayed_hp=client.target_hud.hp_value.text
        if timing.has("hpSnapshot") and not timing.has("hpHud"):
            if displayed_hp.begins_with(str(int(timing.hpSnapshot.hp))+" / "):
                timing.hpHud={"observedUs":observed_us,"text":displayed_hp}
        for event in combat.events:
            if int(event.get("sourceActionId",0))!=141 or event.actorId!=config.id or event.targetId!=target: continue
            if event.kind in ["cast-completed","damage"] and not timing.has(event.kind):
                timing[event.kind]={"tick":event.tick,"castId":event.instanceId,"observedUs":observed_us,"amount":event.amount}
            if event.kind=="damage": report.damage=event.amount
        for cue in client.spell_effects.effects:
            if cue.element!="fire" or not cue.visible: continue
            if not ("layers" in cue):
                report.genericEffects+=1
                continue
            for layer in cue.layers:
                if not layer.node.visible or layer.mat.albedo_color.a<.045: continue
                var phase=str(cue.phase)
                if not report.phases.has(phase):report.phases[phase]={}
                report.phases[phase][layer.path]=true
                var progress=0.0
                if layer.has("flight_keys") and layer.has("weapon_node") and is_instance_valid(cue.flight_goal):
                    var start=layer.weapon_node.to_global(layer.offset)
                    var goal=cue.flight_goal.global_position
                    var dir_to_goal: Vector3=goal-start
                    progress=(layer.node.global_position-start).dot(dir_to_goal)/dir_to_goal.length_squared()
                    report.minTravel=minf(report.minTravel,progress)
                    report.maxTravel=maxf(report.maxTravel,progress)
                    report.sourceSocket=layer.bind_id==5
                    if progress>=.95 and not timing.has("flightContact"):
                        timing.flightContact={"observedUs":observed_us,"snapshotTick":combat.tick,"progress":progress}
                if phase=="impact" and not timing.has("impactCue"):
                    timing.impactCue={"observedUs":observed_us,"snapshotTick":combat.tick}
                var capture=phase=="charge" and cue.age>.18 or phase=="release" and progress>.32 and progress<.83 or phase=="impact" and cue.age>.12
                if capture and not shot.has(phase) and DisplayServer.get_name()!="headless":
                    await RenderingServer.frame_post_draw
                    shot[phase]=true
                    var caster_screen: Vector2=client.camera.unproject_position(client.actors[config.id].global_position)
                    var target_screen: Vector2=client.camera.unproject_position(client.encounter_view.entities[target].global_position)
                    report.frames[phase]={"caster":[caster_screen.x,caster_screen.y],"target":[target_screen.x,target_screen.y],"age":cue.age}
                    root.get_texture().get_image().save_png(dir.path_join(phase+".png"))
        for voice in client.spell_effects.weapon_voices:
            if not str(voice).begins_with("fire."): continue
            var history=client.spell_effects.weapon_voices[voice].diagnostics().history
            if not history.is_empty(): report.audible[voice]=history
        if report.audible.size()==2 and report.damage>0 and timing.has("flightContact") and (shot.size()==3 or DisplayServer.get_name()=="headless"): break
        await process_frame
    report.passed=report.clicked and report.damage>0 and report.phases.size()==3 and report.genericEffects==0 and report.sourceSocket and report.minTravel<.3 and report.maxTravel>.9 and report.audible.size()==2 and (shot.size()==3 or DisplayServer.get_name()=="headless")
    timing.sameCast=timing.get("cast-completed",{}).get("castId","")!="" and timing.get("cast-completed",{}).get("castId")==timing.get("damage",{}).get("castId")
    timing.sameSnapshot=timing.get("damage",{}).get("observedUs",-1)==timing.get("hpSnapshot",{}).get("observedUs",-2)
    if timing.has("flightContact") and timing.has("hpHud"):
        timing.contactAfterHudMs=(timing.flightContact.observedUs-timing.hpHud.observedUs)/1000.0
    report.timing=timing
    report.passed=report.passed and timing.sameCast and timing.has("contactAfterHudMs")
    report.fixture="Level-8 THM, Fire preselected in a disposable quarry save; normal hotbar, combat authority and camera."
    FileAccess.open(dir.path_join("play.json"),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("Native Fire ",JSON.stringify(report))
    client.set_process(false)
    client.spell_effects.clear()
    client.encounter_view.reset_run()
    client.native_music.select_cue("","")
    client.queue_free()
    await process_frame
    quit(0 if report.passed else 1)
