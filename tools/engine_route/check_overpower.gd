extends SceneTree

const Click = preload("res://ClientTestInput.gd")
var client
var destination: String
var stills: Dictionary = {}

func _initialize() -> void:
    call_deferred("run")

func capture(label: String) -> void:
    if DisplayServer.get_name()=="headless": return
    await RenderingServer.frame_post_draw
    stills[label]=root.get_texture().get_image()

func run() -> void:
    var settings=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check=true
    client.api.base_url=settings.url
    client.api.token=settings.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for a in client.catalog.abilities: client.abilities[a.id]=a
    await client._choose_character(settings.id)
    destination=client.project_root.path_join("evidence/client/overpower")
    var bus=AudioServer.get_bus_index("OriginalEnemyEffectsTest")
    if bus<0:
        AudioServer.add_bus()
        bus=AudioServer.bus_count-1
        AudioServer.set_bus_name(bus,"OriginalEnemyEffectsTest")
    var capture_audio=AudioEffectCapture.new()
    capture_audio.buffer_length=4
    AudioServer.add_bus_effect(bus,capture_audio)
    var report={"clicked":false,"motion":"","release":{},"hits":{},"audio":{},"events":[],
        "device":RenderingServer.get_video_adapter_name(),"mixerPeak":0.0}
    var until=Time.get_ticks_msec()+15000
    var stopped=false
    var record=DisplayServer.get_name()!="headless" and settings.has("frames")
    var frames: Array=[]
    var start_ms=0
    var last_frame_ms=-100
    while Time.get_ticks_msec()<until:
        var actor=client.actors[settings.id]
        var player: AnimationPlayer=actor.get_node(actor.get_meta("animation_player_path"))
        if not report.clicked and client.job_hud.manual_buttons.has("mrd.overpower"):
            var button=client.job_hud.manual_buttons["mrd.overpower"]
            if not button.disabled:
                var self_row=client.state.combat.actors.filter(func(a): return a.id==settings.id)[0]
                var actual=Vector2(self_row.position.x,self_row.position.z)
                var to_center=Vector2(-2.9,-1.7)-actual
                if to_center.length()>.45:
                    stopped=false
                    var direction=to_center.normalized()
                    await client._command("move",{"x":direction.x,"z":direction.y})
                    await create_timer(.09).timeout
                    continue
                if not stopped:
                    await client._command("move",{"x":0,"z":0})
                    stopped=true
                    continue
                await capture("before")
                if record:
                    start_ms=Time.get_ticks_msec()
                report.clicked=await Click.click(client,button)
        var clock=Time.get_ticks_msec()-start_ms
        if record and report.clicked and clock<=2000 and clock-last_frame_ms>=90:
            var image=root.get_texture().get_image()
            image.resize(864,540,Image.INTERPOLATE_BILINEAR)
            frames.append({"clock":clock,"image":image})
            last_frame_ms=clock
        if player.current_animation=="overpower/cbbm_ws_s12": report.motion=player.current_animation
        var save_hit=false
        for cue in client.spell_effects.effects:
            if cue.element!="overpower" or not cue.visible: continue
            var emitted={}
            for layer in cue.layers:
                if layer.node.visible and layer.mat.albedo_color.a>.03:
                    emitted[layer.path]=int(emitted.get(layer.path,0))+1
            if emitted.is_empty(): continue
            if cue.phase=="release" and cue.age>.52 and report.release.is_empty():
                report.release=emitted
                await capture("swing")
            if cue.phase=="hit" and cue.age>.055 and cue.age<.5 and is_instance_valid(cue.tracked_actor):
                var target=client.encounter_view.entities.find_key(cue.tracked_actor)
                if target!=null and not report.hits.has(target):
                    report.hits[target]={"effects":emitted,"position":str(cue.position)}
                    save_hit=true
        if save_hit and report.hits.size()==2: await capture("impact")
        for key in client.spell_effects.weapon_voices:
            if str(key).begins_with("overpower"):
                var history=client.spell_effects.weapon_voices[key].diagnostics().history
                if not history.is_empty(): report.audio[key]=history
        var samples=capture_audio.get_buffer(capture_audio.get_frames_available())
        for sample in samples:
            report.mixerPeak=maxf(report.mixerPeak,maxf(absf(sample.x),absf(sample.y)))
        var mine=client.state.combat.events.filter(func(e): return e.actorId==settings.id and e.get("sourceActionId")==41)
        if not mine.is_empty(): report.events=mine
        if report.clicked and report.hits.size()==2 and report.audio.size()==3 and not report.release.is_empty() and report.mixerPeak>.001 and (not record or clock>2000):
            break
        await process_frame
    var releases=report.events.filter(func(e): return e.kind=="cast-completed" and e.targetId==settings.id)
    var hits=report.events.filter(func(e): return e.kind=="damage" and e.amount>0)
    var native_hits=report.hits.size()==2
    for enemy in ["quarry-forewatch","quarry-scrambler-west"]:
        var visuals: Dictionary=report.hits.get(enemy,{}).get("effects",{})
        native_hits=native_hits and visuals.has("vfx/ws/wax_overpower/eff/wax_overp1t0m.avfx") and visuals.has("vfx/ws/wax_overpower/eff/wax_overp1t1m.avfx")
    var native_audio=report.audio.size()==3
    for voice in report.audio:
        var rows: Array=report.audio[voice]
        var filename="SE_VFX_Wep_OverPower_t.scd" if ".hit." in voice else "SE_VFX_Wep_OverPower_c.scd"
        native_audio=native_audio and rows.size()==1 and str(rows[0].native_path).get_file()==filename
    var native_swing=report.release.has("vfx/ws/wax_ws_s14/eff/wax_ws_s14c0w.avfx") and report.release.has("vfx/common/eff/cmws_shoot1c.avfx")
    report.passed=report.clicked and not report.motion.is_empty() and native_hits and native_swing and native_audio and releases.size()==1 and hits.size()==2 and report.mixerPeak>.001
    for frame in frames: frame.image.save_png(str(settings.frames).path_join("swing-%04d.png"%frame.clock))
    for label in stills: stills[label].save_png(destination.path_join(label+".png"))
    report.animationFrameTimesMs=frames.map(func(frame): return frame.clock)
    FileAccess.open(destination.path_join("gameplay.json"),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("OVERPOWER ",report.passed," motion=",report.motion," hit=",report.hits.keys()," cues=",report.audio.keys()," peak=",report.mixerPeak," status=",client.status.text)
    client.set_process(false)
    client.spell_effects.clear()
    client.encounter_view.reset_run()
    client.native_music.select_cue("","")
    client.queue_free()
    await process_frame
    quit(0 if report.passed else 1)
