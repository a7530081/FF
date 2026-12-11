extends SceneTree

const Click=preload("res://ClientTestInput.gd")
var client
var stills: Dictionary={}
var out: String
var role: String

func _initialize() -> void: call_deferred("run")

func shot(name: String) -> void:
    if DisplayServer.get_name()=="headless" or stills.has(name):return
    await RenderingServer.frame_post_draw
    stills[name]=root.get_texture().get_image()

func run() -> void:
    var spec=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    role=spec.view
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check=true
    client.api.base_url=spec.url
    client.api.token=spec.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for a in client.catalog.abilities: client.abilities[a.id]=a
    await client._choose_character(spec.id)
    out=client.project_root.path_join("evidence/client/bard")
    var bus=AudioServer.get_bus_index("OriginalEnemyEffectsTest")
    if bus<0:
        AudioServer.add_bus()
        bus=AudioServer.bus_count-1
        AudioServer.set_bus_name(bus,"OriginalEnemyEffectsTest")
    var capture=AudioEffectCapture.new()
    capture.buffer_length=2
    AudioServer.add_bus_effect(bus,capture)
    if role=="peer":
        FileAccess.open(spec.ready,FileAccess.WRITE).store_string("ready")
    var report={"observer":role,"device":RenderingServer.get_video_adapter_name(),"buttonIcons":{},
        "clicked":[],"instances":{},"motions":{},"visuals":{},"sounds":{},"beneficiaries":{},
        "songSeen":false,"mixerPeak":0.0,"songAttachedToBard":true}
    var deadline=Time.get_ticks_msec()+22000
    var song_clicked_at=0
    var frames=[]
    var previous_frame=-200
    var audio_frames=PackedVector2Array()
    var record=role=="bard" and DisplayServer.get_name()!="headless"
    var target="quarry-forewatch"
    while Time.get_ticks_msec()<deadline:
        var actor=client.actors.get(spec.bard)
        if not is_instance_valid(actor):
            await process_frame
            continue
        if role=="bard" and FileAccess.file_exists(spec.ready):
            var song_ready=report.clicked.is_empty()
            var arrow_ready=report.clicked.size()==1 and Time.get_ticks_msec()-song_clicked_at>2250
            if song_ready or arrow_ready:
                var id="brd.mages_ballad" if song_ready else "arc.bloodletter"
                var button=client.job_hud.manual_buttons.get(id)
                if is_instance_valid(button) and not button.disabled:
                    var source=client.job_hud.presentation.icons.get(id,{})
                    if client.job_hud.presentation.icon(id)!=null: report.buttonIcons[id]=source.get("sourceIconId",0)
                    if await Click.click(client,button):
                        report.clicked.append(id)
                        if song_ready:
                            song_clicked_at=Time.get_ticks_msec()
                            capture.clear_buffer()
        var delay=Time.get_ticks_msec()-song_clicked_at
        if record and song_clicked_at>0 and delay<=5400 and delay-previous_frame>=130:
            var image=root.get_texture().get_image()
            image.resize(832,520,Image.INTERPOLATE_BILINEAR)
            frames.append({"time":delay,"image":image})
            previous_frame=delay
        var player: AnimationPlayer=actor.get_node(actor.get_meta("animation_player_path"))
        if str(player.current_animation).begins_with("ballad/"):report.motions[str(player.current_animation)]=true
        for a in client.state.combat.actors:
            if a.id==spec.bard and a.get("bardSong") is Dictionary:report.songSeen=true
            for status in a.get("statuses",[]):
                if status.id=="mages-ballad" and status.get("sourceId")==spec.bard and int(status.get("sourceStatusId",0))==2217:
                    report.beneficiaries[a.id]=status
        for event in client.state.combat.events:
            if event.actorId!=spec.bard: continue
            if event.kind=="utility-used" and int(event.get("sourceActionId",0))==114:
                report.instances["114"]=event.instanceId
            elif event.kind=="damage" and int(event.get("sourceActionId",0))==110 and event.targetId==target and event.amount>0:
                report.instances["110"]=event.instanceId
        for cue in client.spell_effects.effects:
            if cue.element=="bloodletter" and cue.phase=="flight":
                report.arrowTravelSeconds=cue.lifetime
            if cue.element not in ["mages_ballad","bloodletter"] or not cue.visible or not("layers" in cue): continue
            var key=cue.element+"/"+cue.phase
            if not report.visuals.has(key):report.visuals[key]={}
            for layer in cue.layers:
                if layer.node.visible and layer.mat.albedo_color.a>.035:report.visuals[key][layer.path]=true
            if cue.element=="mages_ballad":
                report.songAttachedToBard=report.songAttachedToBard and cue.tracked_actor==actor
                if report.visuals[key].has("vfx/action/mgc_2bw_008/eff/mgc_bw008c0p.avfx") and cue.age>.65:await shot("ballad")
            elif cue.phase=="impact" and not report.visuals[key].is_empty() and cue.age>.10:await shot("bloodletter")
        for voice in client.spell_effects.weapon_voices:
            if str(voice).begins_with("ballad.") or str(voice).begins_with("bloodletter."):
                var history=client.spell_effects.weapon_voices[voice].diagnostics().history
                if not history.is_empty():report.sounds[voice]=history
        var mixed=capture.get_buffer(capture.get_frames_available())
        if record and song_clicked_at>0: audio_frames.append_array(mixed)
        for sample in mixed:report.mixerPeak=maxf(report.mixerPeak,maxf(absf(sample.x),absf(sample.y)))
        var enough=report.visuals.get("bloodletter/impact",{}).has("vfx/ws/wbw_bloodletter/eff/wbw_blle1t0v.avfx") and report.sounds.size()==3
        if enough and (DisplayServer.get_name()=="headless" or stills.has("bloodletter")) and (not record or delay>5400):break
        await process_frame
    var song=report.visuals.get("mages_ballad/release",{})
    var hits=report.visuals.get("bloodletter/impact",{})
    var releases=report.visuals.get("bloodletter/release",{})
    var correct_buttons=role=="peer" or (report.buttonIcons.get("brd.mages_ballad")==2602 and report.buttonIcons.get("arc.bloodletter")==361 and report.clicked.size()==2)
    var sounds_ok=report.sounds.size()==3
    for key in report.sounds:
        var events: Array=report.sounds[key]
        sounds_ok=sounds_ok and events.size()==1 and int(events[0].native_frame)==(16 if str(key).begins_with("ballad.") else 46 if str(key).ends_with(".impact") else 1)
    report.passed=correct_buttons and report.motions.size()==2 and report.instances.size()==2 and sounds_ok and is_equal_approx(float(report.get("arrowTravelSeconds",0)),1.0/30) and report.mixerPeak>.001 and report.songSeen and report.beneficiaries.has(spec.bard) and report.beneficiaries.has(spec.peer) and report.songAttachedToBard and song.has("vfx/action/mgc_2bw_008/eff/mgc_bw008c0p.avfx") and song.has("vfx/common/eff/cmsn_shoot1c.avfx") and hits.has("vfx/ws/wbw_bloodletter/eff/wbw_blle1t0v.avfx") and releases.has("vfx/ws/wbw_bloodletter/eff/wbw_blle1c0c.avfx")
    if record:
        var bytes=PackedByteArray()
        bytes.resize(audio_frames.size()*4)
        for index in audio_frames.size():
            bytes.encode_s16(index*4,roundi(clampf(audio_frames[index].x,-1,1)*32767))
            bytes.encode_s16(index*4+2,roundi(clampf(audio_frames[index].y,-1,1)*32767))
        var wav=AudioStreamWAV.new()
        wav.format=AudioStreamWAV.FORMAT_16_BITS
        wav.stereo=true
        wav.mix_rate=roundi(AudioServer.get_mix_rate())
        wav.data=bytes
        wav.save_to_wav(out.path_join("performance-audio.wav"))
        for frame in frames:frame.image.save_png(str(spec.frames).path_join("performance-%04d.png"%frame.time))
    FileAccess.open(out.path_join(role+".json"),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    for label in stills:stills[label].save_png(out.path_join(role+"-"+label+".png"))
    print("BARD PARTY ",role," ",report.passed," motion=",report.motions," sounds=",report.sounds.keys(),
        " status=",report.beneficiaries.keys()," spells=",report.instances," buttons=",report.clicked)
    client.set_process(false)
    client.spell_effects.clear()
    client.encounter_view.reset_run()
    client.native_music.select_cue("","")
    client.queue_free()
    await process_frame
    quit(0 if report.passed else 1)
