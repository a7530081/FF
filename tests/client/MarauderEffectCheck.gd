extends "SkillRenderCheck.gd"

const Weapon = preload("res://MarauderSkill.gd")

func _initialize() -> void:
    call_deferred("exercise")

func exercise() -> void:
    var project: String = OS.get_cmdline_user_args()[0]
    var baseline = await build_stage(project)
    var bus = AudioServer.get_bus_index("OriginalEnemyEffectsTest")
    if bus < 0:
        AudioServer.add_bus()
        bus = AudioServer.bus_count-1
        AudioServer.set_bus_name(bus,"OriginalEnemyEffectsTest")
    AudioServer.set_bus_mute(bus,true)
    var audio_capture = AudioEffectCapture.new()
    audio_capture.buffer_length = 2
    AudioServer.add_bus_effect(bus,audio_capture)
    var sound_samples = {}
    var sample_counts = {}
    var throw_progress: float = -1
    for name in Weapon.IDS:
        var id = int(Weapon.IDS[name])
        var defensive = name in ["defiance","rampart"]
        var event = {"actorId":"caster","targetId":"target","sourceActionId":id,"instanceId":"native-"+str(id),"tick":0,
            "origin":{"x":-1.8,"z":0},"targetPosition":{"x":1.8,"z":0},"resolvesAt":0,"amount":240}
        event.kind = "utility-used" if defensive else "cast-completed"
        if defensive: event.targetPosition = null
        fx.present_event(event,{},people,0)
        if not defensive:
            event.kind = "damage"
            fx.present_event(event,{},people,0)
        var hit_frame = Weapon.lookup(fx.marauder_sources,name,"impact").frame
        var elapsed = 0.0
        if not defensive:
            var first = float(Weapon.lookup(fx.marauder_sources,name,"release").frame)/30.0
            elapsed = first + 0.12
            var expect = -1.8
            if name == "tomahawk":
                elapsed = lerpf(first,float(hit_frame)/30.0,0.72)
                expect = lerpf(-1.8,1.8,0.72)
            fx._process(elapsed)
            if name == "tomahawk":
                for cue in fx.effects:
                    if cue.element == name and cue.phase == "release" and cue.visible:
                        throw_progress = (cue.global_position.x + 1.8) / 3.6
                        passed = passed and cue.layers.any(func(layer): return layer.particle.model != null and layer.node.mesh is ArrayMesh and layer.mat.albedo_texture != null)
                passed = passed and absf(throw_progress - 0.72) < 0.02
            await capture(baseline,name,"release",expect)
        var last = float(hit_frame)/30.0+0.35
        fx._process(last-elapsed)
        await capture(baseline,name,"impact",-1.8 if defensive else 1.8)
        await create_timer(1.35).timeout
        var samples = audio_capture.get_buffer(audio_capture.get_frames_available())
        var peak = 0.0
        for frame in samples: peak = maxf(peak,maxf(absf(frame.x),absf(frame.y)))
        sound_samples[name] = peak
        sample_counts[name] = samples.size()
        passed = passed and peak>0.00001
        fx.clear()
    var evidence = fx.evidence()
    var played = []
    for voice in evidence.weaponAudio:
        for sound in voice.history: played.append(sound.native_path)
    passed = passed and played.size()==8 and evidence.weaponSourceEffects==13
    var report = {"passed":passed,"frames":captures,"sounds":played,"mixedPeak":sound_samples,"tomahawkFlightFraction":throw_progress,
        "mixedFrames":sample_counts,"visiblePhases":evidence.visiblePhases,
        "sourceEffectCount":evidence.weaponSourceEffects,
        "scope":"Isolated GPU-rendered source skill events and muted audio mixer. Source frame offsets use the local 30 Hz presentation clock. Partial native particle/material reproduction."}
    FileAccess.open(out_dir+"/marauder-effects.json",FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("MARAUDER_RENDER ",passed," frames ",captures.size()," sounds ",played.size())
    quit(0 if passed else 1)
