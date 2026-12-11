extends SceneTree

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var project_root = ProjectSettings.globalize_path("res://../..").simplify_path()
    var music = load("res://NativeMusic.gd").new()
    root.add_child(music)
    music.configure(project_root,true)
    var reports: Array = []
    var passed = music.issues.is_empty()
    passed=passed and music.streams.is_empty()
    for required in ["exploration","battle","victory","mount.15","mount.222","mount.247","mount.318","field.134.battle","field.140.battle","field.148.battle","field.140.exploration"]:
        passed=passed and music.cues.has(required)
    for id in music.cues:
        if music.cues[id].get("available",false):
            music._load_stream(id)
            passed=passed and music.streams.has(id)
    for cue in music.streams:
        var stream: AudioStreamOggVorbis = music.streams[cue]
        var binding: Dictionary = music.cues[cue]
        var playback = stream.instantiate_playback()
        playback.start()
        var frames = playback.mix_audio(1.0,8192)
        var energy = 0.0
        for frame in frames: energy += frame.length_squared()
        var expected_duration = float(binding.audio.durationSeconds)
        var duration_error = absf(stream.get_length()-expected_duration)
        playback.start(maxf(0.0,stream.get_length()-0.03))
        var boundary_frames = playback.mix_audio(1.0,8192)
        var boundary_position = playback.get_playback_position()
        var loop_passed = playback.get_loop_count() >= 1 and boundary_position >= stream.loop_offset and boundary_position < stream.loop_offset+0.5 if stream.loop else playback.get_loop_count() == 0 and not playback.is_playing()
        var cue_passed = frames.size() == 8192 and energy > 0.0 and duration_error < 0.001 and loop_passed
        passed = passed and cue_passed
        reports.append({"cue":cue,"passed":cue_passed,"nativePath":binding.nativePath,"sha256":binding.sha256,
            "durationSeconds":stream.get_length(),"durationErrorSeconds":duration_error,
            "mixedFrames":frames.size(),"rms":sqrt(energy/(frames.size()*2.0)),
            "loopEnabled":stream.loop,"loopOffsetSeconds":stream.loop_offset,
            "boundaryMixedFrames":boundary_frames.size(),"boundaryLoopCount":playback.get_loop_count(),
            "boundaryPositionSeconds":boundary_position,"boundaryStillPlaying":playback.is_playing()})
    var report = {"passed":passed,"engine":Engine.get_version_info(),"mixerRate":AudioServer.get_mix_rate(),
        "scope":"Actual Godot Vorbis decoding and end/loop transition mixing; does not verify original boss cue selection or human listening.","cues":reports}
    var file = FileAccess.open(project_root+"/evidence/client/native-music-playback.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(report,"  "))
    print(JSON.stringify(report))
    quit(0 if passed else 5)
