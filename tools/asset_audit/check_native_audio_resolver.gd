extends SceneTree

const Audio = preload("res://NativeEnemyAudio.gd")

func _initialize() -> void:
    call_deferred("_check")

func _check() -> void:
    var project_root = ProjectSettings.globalize_path("res://").trim_suffix("/").get_base_dir().get_base_dir()
    var cache = project_root.path_join("state/conversion-cache")
    var banks = {"enemy-legacy-array":cache.path_join("enemies/animated-effects/enemy-effects.json")}
    for family in ["archer","ballad","class-adapters","fire","ley-lines","marauder","overpower","polyglot"]:
        banks[family]=cache.path_join("vfx/%s/audio-bindings.json"%family)
    var report={"banks":{}, "checks":{},"clock":"Each verified native cue is opened by Godot and started at its authored time; dummy audio output."}
    for key in banks:
        var source = JSON.parse_string(FileAccess.get_file_as_string(banks[key]))
        var emitter = Audio.new()
        root.add_child(emitter)
        var configured = emitter.configure(key,banks[key],{"test_mode":true})
        var count = 0
        var all_open = true
        for binding in source.bindings.values():
            var events: Array[Dictionary] = []
            emitter._collect(binding.get("release",{}),0.0,events)
            for event in events:
                event.elapsed = event.delay_seconds
                var before: int = emitter.diagnostics().played_sounds
                emitter._play(event)
                all_open = all_open and emitter.diagnostics().played_sounds == before+1
                count += 1
        var details = emitter.diagnostics()
        report.banks[key] = {"played":details.played_sounds,"requested":count,"skipReasons":details.skip_history,
                             "catalogType":"array" if source.decodedAudio is Array else "dictionary", "manifestSha256":details.manifest.sha256}
        report.checks[key] = configured.accepted and count>0 and all_open and details.skipped_sounds==0
        if key=="fire":
            var command: Dictionary=source.bindings["141.release"].release.events[0]
            var mutated = command.duplicate(true)
            mutated.soundIndex = 1
            var buffer: Array[Dictionary]=[]
            emitter._collect({"events":[mutated]},0.0,buffer)
            report.checks.wrongSoundEntryRejected = buffer.is_empty() and emitter.diagnostics().skip_history.back().reason=="scd-entry-mismatch"
            mutated=command.duplicate(true)
            mutated.path="sound/vfx/magic/wrong.scd"
            emitter._collect({"events":[mutated]},0.0,buffer)
            report.checks.wrongNativeSourceRejected = buffer.is_empty() and emitter.diagnostics().skip_history.back().reason=="scd-descriptor-mismatch"
            mutated=command.duplicate(true)
            mutated.decodedAudio.decodedSha256="f".repeat(64)
            emitter._collect({"events":[mutated]},0.0,buffer)
            report.checks.changedCatalogDigestRejected = buffer.is_empty() and emitter.diagnostics().skip_history.back().reason=="scd-entry-not-in-decoded-catalog"
            emitter._collect({"events":[command]},0.0,buffer)
            var verified_event: Dictionary=buffer[0]
            verified_event.elapsed=verified_event.delay_seconds
            verified_event.decoded_sha256="f".repeat(64)
            emitter._play(verified_event)
            report.checks.cachedWavCannotBypassDigest = emitter.diagnostics().skip_history.back().reason=="decoded-wav-hash_mismatch"
        emitter.free()
    report.passed = not report.checks.values().has(false)
    var file = FileAccess.open(project_root.path_join("evidence/asset-audit/audio-resolver-check.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify(report,"  ")+"\n")
    file.close()
    print("Native WAV and SCD checks: ",report.checks)
    quit(0 if report.passed else 1)
