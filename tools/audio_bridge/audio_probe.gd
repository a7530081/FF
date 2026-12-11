extends SceneTree

func _initialize() -> void:
    var arguments := OS.get_cmdline_user_args()
    if arguments.size() != 2:
        printerr("Expected input OGG and evidence JSON paths")
        quit(2)
        return
    var stream := AudioStreamOggVorbis.load_from_file(arguments[0])
    if stream == null:
        printerr("Original OGG failed to load")
        quit(3)
        return
    var playback := stream.instantiate_playback()
    playback.start()
    var frames := playback.mix_audio(1.0, 8192)
    var energy := 0.0
    var peak := 0.0
    for frame in frames:
        energy += frame.x * frame.x + frame.y * frame.y
        peak = maxf(peak, maxf(absf(frame.x), absf(frame.y)))
    var result := {
        "input": arguments[0],
        "engine": Engine.get_version_info(),
        "duration_seconds": stream.get_length(),
        "decoded_frames": frames.size(),
        "decoded_rms": sqrt(energy / maxf(1.0, frames.size() * 2.0)),
        "decoded_peak": peak,
        "scope": "Native SCD to OGG conversion and actual Vorbis decoder mix, not human listening or scene/event timing."
    }
    var evidence := FileAccess.open(arguments[1], FileAccess.WRITE)
    evidence.store_string(JSON.stringify(result, "  "))
    print(JSON.stringify(result))
    quit(0 if frames.size() == 8192 and stream.get_length() > 0.0 and peak > 0.0 else 4)
