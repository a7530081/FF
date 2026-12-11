class_name NativeEnemyAudio
extends Node3D

signal sound_started(details: Dictionary)

const Assets = preload("NativeAssetResolver.gd")
var _enemy_id := ""
var _bindings: Dictionary = {}
var _decoded_sections: Dictionary = {}
var _has_section_catalog := false
var _options: Dictionary = {}
var _queued: Array[Dictionary] = []
var _seen: Dictionary = {}
var _seen_order: Array[String] = []
var _voices: Array[AudioStreamPlayer3D] = []
var _streams: Dictionary = {}
var _history: Array[Dictionary] = []
var _skip_history: Array[Dictionary] = []
var _manifest_metadata: Dictionary = {}
var _bus := "OriginalEnemyEffects"
var _accepted := 0
var _played := 0
var _duplicates := 0
var _skipped := 0
var _clock_fps := 30.0
var _manifest_dir := ""
var _project_root := ""
# Parsed manifests and decoded streams are shared by every voice: parsing a manifest or hashing and loading
# a WAV once per enemy or receiver stalled the frame in which the voice was created or first played.
static var _manifest_cache: Dictionary = {}
static var _shared_streams: Dictionary = {}
static var _warm_tasks: Dictionary = {}
static var _warm_lock := Mutex.new()
static var _warm_ready: Dictionary = {}

static func _manifest(manifest_path: String) -> Dictionary:
    var modified := FileAccess.get_modified_time(manifest_path)
    var cached: Dictionary = _manifest_cache.get(manifest_path,{})
    if not cached.is_empty() and cached.modified == modified: return cached
    var source_text := FileAccess.get_file_as_string(manifest_path)
    var data: Variant = JSON.parse_string(source_text)
    cached = {"modified":modified,"data":data,"sha256":source_text.sha256_text()}
    _manifest_cache[manifest_path] = cached
    return cached

static func _local_output(path: String, manifest_dir: String, project_root: String) -> String:
    # Manifests written by the shared action builder use paths relative to their folder. Older manifests hold
    # absolute paths from the machine location where they were built; use this project's copy when it exists.
    if path.is_relative_path(): return manifest_dir.path_join(path)
    var normal := path.replace("\\","/")
    var at := normal.find("/state/conversion-cache/")
    if at >= 0 and not project_root.is_empty() and not normal.begins_with(project_root):
        var local := project_root + normal.substr(at)
        if FileAccess.file_exists(local): return local
    return path

# Decode the given bindings' WAV files on worker threads before they are needed.
static func prewarm(manifest_path: String, keys: Array) -> void:
    if not FileAccess.file_exists(manifest_path): return
    var data = _manifest(manifest_path).data
    if not data is Dictionary: return
    var folder := manifest_path.get_base_dir()
    var normal := manifest_path.replace("\\","/")
    var at := normal.find("/state/conversion-cache/")
    var project := normal.substr(0,at) if at >= 0 else ""
    for key in keys:
        for event in data.get("bindings",{}).get(str(key),{}).get("release",{}).get("events",[]):
            var audio = event.get("decodedAudio")
            if not audio is Dictionary or not audio.has("output"): continue
            var path := _local_output(str(audio.output),folder,project)
            var stream_key: String = path + "|" + str(audio.get("decodedSha256",""))
            if _shared_streams.has(stream_key) or _warm_tasks.has(stream_key): continue
            _warm_tasks[stream_key] = WorkerThreadPool.add_task(_warm.bind(stream_key,path,str(audio.get("decodedSha256",""))),false,"effect sound")

static func _warm(stream_key: String, path: String, digest: String) -> void:
    var stream: AudioStreamWAV = null
    if FileAccess.file_exists(path) and (digest.length() != 64 or FileAccess.get_sha256(path) == digest.to_lower()):
        stream = AudioStreamWAV.load_from_file(path)
    _warm_lock.lock()
    _warm_ready[stream_key] = stream
    _warm_lock.unlock()

static func _adopt_warm(stream_key: String) -> void:
    if not _warm_tasks.has(stream_key): return
    WorkerThreadPool.wait_for_task_completion(_warm_tasks[stream_key])
    _warm_tasks.erase(stream_key)
    _warm_lock.lock()
    var stream = _warm_ready.get(stream_key)
    _warm_ready.erase(stream_key)
    _warm_lock.unlock()
    if stream != null: _shared_streams[stream_key] = stream

func configure(enemy_id: String, manifest_path: String, options: Dictionary = {}) -> Dictionary:
    clear_pending()
    _enemy_id = enemy_id
    _options = options.duplicate(true)
    _bindings = {}
    _manifest_metadata = {}
    _decoded_sections.clear()
    _streams.clear()
    _has_section_catalog = false
    if not FileAccess.file_exists(manifest_path):
        return {"accepted": false, "reason": "missing-original-enemy-audio-manifest"}
    var loaded := _manifest(manifest_path)
    var data: Variant = loaded.data
    _manifest_dir = manifest_path.get_base_dir()
    var normal_path := manifest_path.replace("\\","/")
    var cache_at := normal_path.find("/state/conversion-cache/")
    _project_root = normal_path.substr(0,cache_at) if cache_at >= 0 else ""
    if not data is Dictionary or not data.get("bindings") is Dictionary:
        return {"accepted": false, "reason": "invalid-original-enemy-audio-manifest"}
    _bindings = data["bindings"]
    if data.has("decodedAudio"):
        _has_section_catalog = true
        var catalog = data.decodedAudio
        if catalog is Array:
            for row in catalog:
                _register_section(row.get("nativePath",""),row)
        elif catalog is Dictionary:
            for native_path in catalog:
                _register_section(str(catalog[native_path].get("nativePath",native_path)),catalog[native_path])
        else:
            return {"accepted":false,"reason":"invalid-decoded-audio-catalog"}
    _manifest_metadata = {"path": manifest_path, "sha256": loaded.sha256,
        "modified_unix_seconds": FileAccess.get_modified_time(manifest_path),
        "configured_at_msec": Time.get_ticks_msec(), "decoded_audio_sections": data.get("decodedAudio", []).size()}
    # Five action C010 frame ranges independently agree with evaluated native PAP
    # durations at 30 Hz. This presentation clock is not the combat hit clock;
    # the pod has no independent PAP timing proof. AVFX emitter sounds arrive as AVFX.Sound events.
    _clock_fps = 30.0
    _bus = "OriginalEnemyEffectsTest" if bool(_options.get("test_mode", false)) else String(_options.get("bus", "OriginalEnemyEffects"))
    if AudioServer.get_bus_index(_bus) < 0:
        AudioServer.add_bus()
        AudioServer.set_bus_name(AudioServer.bus_count - 1, _bus)
    if bool(_options.get("test_mode", false)):
        AudioServer.set_bus_mute(AudioServer.get_bus_index(_bus), true)
    return {"accepted": true, "enemy_id": _enemy_id, "binding_count": _bindings.size(), "bus": _bus,
        "clock_fps": _clock_fps, "mix_policy": "Local gain/attenuation choices; native routing and source volume are unverified."}

func _register_section(native_path: String, audio: Dictionary) -> void:
    if not audio.has("index"): return
    var key = "%s#%d" % [native_path,int(audio.index)]
    if _decoded_sections.has(key) and _decoded_sections[key] != audio:
        _decoded_sections[key] = {}
    else:
        _decoded_sections[key] = audio

func play_release(attack_id: String, release_id: String, elapsed_seconds: float = 0.0) -> Dictionary:
    if release_id.is_empty() or not is_finite(elapsed_seconds) or elapsed_seconds < 0:
        return {"accepted": false, "reason": "invalid-release-clock-or-id"}
    if _seen.has(release_id):
        _duplicates += 1
        return {"accepted": false, "reason": "duplicate-release"}
    if not _bindings.has(attack_id):
        return {"accepted": false, "reason": "no-verified-original-sound-binding"}
    var sounds: Array[Dictionary] = []
    _collect(_bindings[attack_id].get("release", {}), 0.0, sounds)
    var maximum := clampi(int(_options.get("max_queued", 64)), 1, 128)
    if _queued.size() + sounds.size() > maximum:
        return {"accepted": false, "reason": "presentation-queue-capacity"}
    _seen[release_id] = true
    _seen_order.append(release_id)
    while _seen_order.size() > clampi(int(_options.get("max_seen_releases", 256)), 16, 1024):
        _seen.erase(_seen_order.pop_front())
    _accepted += 1
    for sound in sounds:
        sound["attack_id"] = attack_id
        sound["release_id"] = release_id
        sound["elapsed"] = elapsed_seconds
        _queued.append(sound)
    _drain(0.0)
    return {"accepted": true, "queued_sounds": sounds.size(), "release_id": release_id}

func _collect(timeline: Dictionary, parent_frame: float, output: Array[Dictionary]) -> void:
    for event: Dictionary in timeline.get("events", []):
        var frame := parent_frame + float(event.get("actorTime", 0)) + float(event.get("trackTime", 0)) + float(event.get("time", 0))
        if event.get("tag") == "C002":
            _collect(event.get("nested", {}), frame, output)
        elif event.get("tag") in ["C063","AVFX.Sound"]:   # TMB sound call, or the sound an AVFX emitter names (SdNm/SdNo)
            var audio = event.get("decodedAudio")
            if not audio is Dictionary or not audio.has("output"):
                _skip("missing-decoded-c063-section", {"native_path": event.get("path", ""),
                    "source_index": event.get("soundIndex", -1), "source_timeline": event.get("sourceTimeline", "")})
                continue
            var native: String = event.get("path","")
            var index: int = int(event.get("soundIndex",-1))
            var entry = {"native_path":native, "source_index":index,
                "source_timeline": event.get("sourceTimeline", ""), "native_frame": frame,
                "delay_seconds": maxf(0.0, frame / _clock_fps), "output": _local_output(str(audio["output"]),_manifest_dir,_project_root)}
            if index < 0 or int(audio.get("index",index)) != index or audio.get("nativePath",native) != native:
                _skip("scd-entry-mismatch",entry)
                continue
            var descriptor: Dictionary = audio.get("soundDescriptor",{})
            if descriptor.get("nativePath",native) != native or descriptor.get("sourceSha256",audio.get("sourceSha256")) != audio.get("sourceSha256"):
                _skip("scd-descriptor-mismatch",entry)
                continue
            var recorded: Dictionary = _decoded_sections.get("%s#%d" % [native,index],{})
            if _has_section_catalog and (recorded.is_empty() or recorded.get("output") != audio.output
                    or recorded.get("sourceSha256") != audio.get("sourceSha256")
                    or recorded.get("decodedSha256") != audio.get("decodedSha256")):
                _skip("scd-entry-not-in-decoded-catalog",entry)
                continue
            if audio.has("decodedSha256"):
                entry["decoded_sha256"] = audio.decodedSha256
            output.append(entry)

func _process(delta: float) -> void:
    _drain(delta)

func _drain(delta: float) -> void:
    for index in range(_queued.size() - 1, -1, -1):
        _queued[index]["elapsed"] += delta
        if float(_queued[index]["elapsed"]) >= float(_queued[index]["delay_seconds"]):
            var event: Dictionary = _queued.pop_at(index)
            _play(event)

func _play(event: Dictionary) -> void:
    var path: String = event["output"]
    var key: String = path + "|" + str(event.get("decoded_sha256",""))
    _adopt_warm(key)
    if _shared_streams.has(key): _streams[key] = _shared_streams[key]
    if not _streams.has(key):
        if event.has("decoded_sha256"):
            var resolved = Assets.verify_file(path.get_base_dir(),event.native_path,path.get_file(),event.decoded_sha256)
            if resolved.status != "verified":
                _skip("decoded-wav-"+str(resolved.status),event)
                return
        elif not FileAccess.file_exists(path):
            _skip("missing-decoded-wav-file", event)
            return
        var stream := AudioStreamWAV.load_from_file(path)
        if stream == null:
            _skip("wav-engine-load-failed", event)
            return
        if _streams.size() >= 12:
            _streams.erase(_streams.keys()[0])
        _streams[key] = stream
        _shared_streams[key] = stream
    var stream: AudioStreamWAV = _streams[key]
    var late := maxf(0.0, float(event["elapsed"]) - float(event["delay_seconds"]))
    if late >= stream.get_length():
        var skipped := event.duplicate(true)
        skipped["late_seconds"] = late
        skipped["stream_duration_seconds"] = stream.get_length()
        _skip("release-arrived-after-sound-ended", skipped)
        return
    var voice: AudioStreamPlayer3D = null
    for candidate in _voices:
        if not candidate.playing:
            voice = candidate
            break
    if voice == null and _voices.size() < clampi(int(_options.get("max_voices", 4)), 1, 8):
        voice = AudioStreamPlayer3D.new()
        add_child(voice)
        _voices.append(voice)
    if voice == null:
        voice = _voices[0]
        for candidate in _voices:
            if int(candidate.get_meta("started_at", 0)) < int(voice.get_meta("started_at", 0)):
                voice = candidate
        voice.stop()
    voice.bus = _bus
    voice.volume_db = clampf(float(_options.get("volume_db", -14.0)), -60.0, 0.0)
    voice.unit_size = maxf(0.1, float(_options.get("unit_size", 10.0)))
    voice.max_distance = maxf(1.0, float(_options.get("max_distance", 60.0)))
    voice.stream = stream
    voice.set_meta("started_at", Time.get_ticks_msec())
    voice.play(late)
    _played += 1
    var detail := event.duplicate(true)
    detail["enemy_id"] = _enemy_id
    detail["seek_seconds"] = late
    detail["bus"] = _bus
    _history.append(detail)
    if _history.size() > 64:
        _history.pop_front()
    sound_started.emit(detail)

func _skip(reason: String, event: Dictionary) -> void:
    _skipped += 1
    var detail := event.duplicate(true)
    detail["reason"] = reason
    detail["enemy_id"] = _enemy_id
    _skip_history.append(detail)
    if _skip_history.size() > 64:
        _skip_history.pop_front()

func clear_pending() -> void:
    _queued.clear()
    _seen.clear()
    _seen_order.clear()
    for voice in _voices:
        voice.stop()

func diagnostics() -> Dictionary:
    var playback := []
    for voice in _voices:
        playback.append({"playing": voice.playing, "position_seconds": voice.get_playback_position()})
    return {"enemy_id": _enemy_id, "accepted_releases": _accepted, "played_sounds": _played,
        "duplicates_ignored": _duplicates, "skipped_sounds": _skipped, "queued": _queued.size(),
        "retained_release_ids": _seen.size(), "voice_count": _voices.size(), "voices": playback,
        "bus": _bus, "bus_muted": AudioServer.is_bus_mute(AudioServer.get_bus_index(_bus)) if AudioServer.get_bus_index(_bus) >= 0 else false,
        "history": _history.duplicate(true), "skip_history": _skip_history.duplicate(true),
        "manifest": _manifest_metadata.duplicate(true)}
