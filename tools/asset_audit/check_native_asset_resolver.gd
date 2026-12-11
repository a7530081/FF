extends SceneTree

const Resolver = preload("res://NativeAssetResolver.gd")
const Visual = preload("res://NativeTimelineVisual.gd")

func _initialize() -> void:
    call_deferred("_check")

func _check() -> void:
    var project_root = ProjectSettings.globalize_path("res://").trim_suffix("/").get_base_dir().get_base_dir()
    var report = {"libraries":{}, "checks":{}, "engine":Engine.get_version_info()}
    var fire: Dictionary
    for family in ["fire","polyglot","overpower","ballad","archer","conjurer","marauder","acid-mist","ley-lines","class-adapters"]:
        var library = Visual.load_library(project_root,family)
        var details: Dictionary = Resolver.reports[project_root.path_join(family)]
        report.libraries[family] = details
        report.checks["import_"+family] = not library.is_empty() and details.status == "verified"
        if family == "fire": fire = library
    var canonical_path = "vfx/action/mgc_fire1/eff/mgc_fire1c0t.avfx"
    if not fire.is_empty():
        var quad = QuadMesh.new()
        var release = Visual.new()
        release.phase = "release"
        report.checks.release = release.prepare_calls(fire,fire.actions["141"].visualCalls.release,false,quad,true)
        report.releaseLayers = release.layers.size()
        release.free()
        var cast: Dictionary = fire.actions["141"]
        report.checks.correctCastSheet = Resolver.linked_visual_call(fire,cast,cast.visualCalls.charge[0])
        var wrong_timeline: Dictionary = cast.visualCalls.release[0].duplicate()
        wrong_timeline.sourceTimeline = cast.start
        report.checks.wrongNativeEventRejected = not Resolver.linked_visual_call(fire,cast,wrong_timeline)
        var missing = Visual.new()
        var unresolved = [{"tag":"C012","time":0,"path":"vfx/unknown/eff/mgc_fire1c0t.avfx"}]
        report.checks.noBasenameSubstitution = not missing.prepare_calls(fire,unresolved,false,quad,true) and missing.layers.is_empty()
        missing.free()
        var raw = fire.sources[canonical_path]
        var root_path = project_root.path_join("state/conversion-cache/vfx/fire/raw")
        report.checks.rawVerified = Resolver.verify_file(root_path,canonical_path,raw.file,raw.sha256).status == "verified"
        report.checks.rawDigestMismatch = Resolver.verify_file(root_path,canonical_path,raw.file,"f".repeat(64)).status == "hash_mismatch"
        report.checks.missingLocalFile = Resolver.verify_file(root_path,canonical_path,"absent.avfx",raw.sha256).status == "local_artifact_missing"
        var converted: Dictionary = fire.textures.values()[0]
        report.checks.convertedDigestMismatch = Resolver.verify_file(converted.resolvedFile.get_base_dir(),canonical_path,converted.file,"f".repeat(64)).status == "hash_mismatch"
        report.checks.pathTraversalRejected = Resolver.verify_file(root_path,canonical_path,"../presentation.json",raw.sha256).status == "path_unmapped"
    report.passed = not report.checks.values().has(false) and report.checks.has("pathTraversalRejected")
    var file = FileAccess.open(project_root.path_join("evidence/asset-audit/resolver-check.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify(report,"  ")+"\n")
    file.close()
    print("Native resolver tests: ",report.checks)
    quit(0 if report.passed else 1)
