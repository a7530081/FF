extends SceneTree

const Click=preload("res://ClientTestInput.gd")
const ABILITY="brd.wardens_paean"
const RELEASE="vfx/action/mgc_2bw_002/eff/mgc_bw002c0c.avfx"
const IMPACT="vfx/action/mgc_2bw_002/eff/mgc_bw002t0c.avfx"

func _initialize() -> void: call_deferred("run")

func run() -> void:
    var spec=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    var client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check=true
    client.api.base_url=spec.url
    client.api.token=spec.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for a in client.catalog.abilities: client.abilities[a.id]=a
    await client._choose_character(spec.id)
    var out=client.project_root.path_join("evidence/client/bard/paean")
    DirAccess.make_dir_recursive_absolute(out)
    var bus=AudioServer.get_bus_index("OriginalEnemyEffectsTest")
    if bus<0:
        AudioServer.add_bus()
        bus=AudioServer.bus_count-1
        AudioServer.set_bus_name(bus,"OriginalEnemyEffectsTest")
    var capture=AudioEffectCapture.new()
    AudioServer.add_bus_effect(bus,capture)
    var report={"observer":spec.view,"device":RenderingServer.get_video_adapter_name(),"instances":{},
        "selectedRecipient":false,"clicked":false,"iconId":0,"songClip":"","casterFx":false,"recipientFx":false,
        "anchorsCorrect":true,"maxSeparation":0.0,"receivedStatus":false,"partyStatusIcon":false,
        "ownStatusIcon":false,"voices":{},"peak":0.0}
    var deadline=Time.get_ticks_msec()+16000
    var shot: Image
    while Time.get_ticks_msec()<deadline:
        var bard=client.actors.get(spec.bard)
        var peer=client.actors.get(spec.peer)
        if not is_instance_valid(bard) or not is_instance_valid(peer):
            await process_frame
            continue
        report.maxSeparation=maxf(report.maxSeparation,peer.position.distance_to(bard.position))
        if spec.view=="peer" and not FileAccess.file_exists(spec.ready):
            FileAccess.open(spec.ready,FileAccess.WRITE).store_string("ready")
        if spec.view=="bard" and FileAccess.file_exists(spec.ready) and not report.clicked:
            if client.party_target!=spec.peer:
                await Click.click(client,client.party_list.entries.get(spec.peer,{}).get("button"))
            report.selectedRecipient=client.party_target==spec.peer
            var button=client.job_hud.manual_buttons.get(ABILITY)
            if report.selectedRecipient and is_instance_valid(button) and not button.disabled:
                if client.job_hud.presentation.icon(ABILITY)!=null:
                    report.iconId=int(client.job_hud.presentation.icons[ABILITY].sourceIconId)
                report.clicked=await Click.click(client,button)
        var motion= bard.get_node(bard.get_meta("animation_player_path")).current_animation
        if motion=="ballad/cbbm_mgc_sng_3b": report.songClip=motion
        for event in client.state.combat.events:
            if event.kind=="utility-used" and event.actorId==spec.bard and event.targetId==spec.peer and int(event.get("sourceActionId",0))==3561:
                report.instances["3561"]=event.instanceId
        for actor in client.state.combat.actors:
            if actor.id!=spec.peer: continue
            for status in actor.statuses:
                if int(status.get("sourceStatusId",0))==866 and status.sourceId==spec.bard: report.receivedStatus=true
        var ward=client.party_list.entries.get(spec.peer,{}).get("ward")
        if is_instance_valid(ward) and ward.is_visible_in_tree() and ward.texture!=null:
            report.partyStatusIcon=true
        if client.job_hud.paean_icon.is_visible_in_tree() and client.job_hud.paean_icon.texture!=null:
            report.ownStatusIcon=true
        for cue in client.spell_effects.effects:
            if cue.element!="wardens_paean" or not cue.visible: continue
            var receiver=cue.phase=="impact"
            var expected=peer if receiver else bard
            report.anchorsCorrect=report.anchorsCorrect and cue.tracked_actor==expected
            for layer in cue.layers:
                if not layer.node.visible or layer.mat.albedo_color.a<.035: continue
                if layer.path==RELEASE and not receiver: report.casterFx=true
                if layer.path==IMPACT and receiver:
                    report.recipientFx=true
                    if shot==null and cue.age>.23 and DisplayServer.get_name()!="headless":
                        await RenderingServer.frame_post_draw
                        shot=root.get_texture().get_image()
        var voice_id="paean."+str(spec.peer)
        if client.spell_effects.weapon_voices.has(voice_id):
            var history=client.spell_effects.weapon_voices[voice_id].diagnostics().history
            if not history.is_empty(): report.voices[voice_id]=history
        for sample in capture.get_buffer(capture.get_frames_available()):
            report.peak=maxf(report.peak,maxf(absf(sample.x),absf(sample.y)))
        if report.recipientFx and report.casterFx and report.receivedStatus and report.partyStatusIcon and (spec.view=="bard" or report.ownStatusIcon) and report.peak>.001 and not report.voices.is_empty() and (shot!=null or DisplayServer.get_name()=="headless"): break
        await process_frame
    var history: Array=report.voices.get("paean."+str(spec.peer),[])
    var sound_ok=history.size()==1 and int(history[0].native_frame)==17
    report.passed=report.instances.size()==1 and report.songClip!="" and report.casterFx and report.recipientFx and report.anchorsCorrect and report.maxSeparation>1 and report.receivedStatus and report.partyStatusIcon and report.ownStatusIcon==(spec.view=="peer") and sound_ok and report.peak>.001 and (spec.view=="peer" or (report.clicked and report.selectedRecipient and report.iconId==2609))
    FileAccess.open(out.path_join(spec.view+".json"),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    if shot!=null: shot.save_png(out.path_join(spec.view+".png"))
    print("Paean ",spec.view," ",JSON.stringify(report))
    client.set_process(false)
    client.spell_effects.clear()
    client.queue_free()
    await process_frame
    quit(0 if report.passed else 1)
