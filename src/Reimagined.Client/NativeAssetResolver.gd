extends RefCounted

# External conversion caches are outside res://. Verify the artifact selected by
# its canonical resource path before passing it to an engine loader.
static var reports: Dictionary = {}

static func canonical(path: String) -> bool:
    if path.is_empty() or path.begins_with("/") or path.contains(":") or path.contains("\\"):
        return false
    return path.contains("/") and not path.split("/").has("..") and path.simplify_path() == path

static func valid_digest(value: String) -> bool:
    return value.length() == 64 and value.is_valid_hex_number(false)

static func verify_file(directory: String, native_path: String, filename: String, expected_sha: String) -> Dictionary:
    var entry = {"nativePath": native_path, "status": "path_unmapped"}
    if not canonical(native_path) or filename.is_empty() or filename != filename.get_file() or filename in [".", ".."] or filename.contains(":") or filename.contains("\\"):
        return entry
    entry.file = directory.path_join(filename)
    if not valid_digest(expected_sha):
        entry.status = "hash_unverified"
    elif not FileAccess.file_exists(entry.file):
        entry.status = "local_artifact_missing"
    else:
        entry.sha256 = FileAccess.get_sha256(entry.file)
        entry.status = "verified" if entry.sha256 == expected_sha.to_lower() else "hash_mismatch"
    return entry

static func _record(report: Dictionary, entry: Dictionary) -> bool:
    if entry.status == "verified":
        return true
    report.issues.append(entry)
    return false

static func load_presentation(project_root: String, family: String) -> Dictionary:
    var report = {"status":"container_unparsed", "sources":0, "textures":0, "effects":0, "timelines":0, "issues":[]}
    reports[project_root.path_join(family)] = report
    if family.is_empty() or family != family.get_file() or family.contains(":") or family in [".",".."]:
        return {}
    var base = project_root.path_join("state/conversion-cache/vfx").path_join(family)
    var manifest = base.path_join("presentation.json")
    if not FileAccess.file_exists(manifest):
        _record(report, {"status":"local_artifact_missing", "file":manifest})
        return {}
    var data = JSON.parse_string(FileAccess.get_file_as_string(manifest))
    if not data is Dictionary:
        return {}
    for section in ["sources","textures","effects","timelines","actions"]:
        if not data.get(section) is Dictionary:
            _record(report, {"status":"container_unparsed", "section":section})
            return {}
    for native_path in data.sources:
        var source: Dictionary = data.sources[native_path]
        var entry = verify_file(base.path_join("raw"), native_path, str(source.get("file","")), str(source.get("sha256","")))
        if _record(report, entry):
            report.sources += 1
    for native_path in data.textures:
        var texture: Dictionary = data.textures[native_path]
        if not valid_digest(str(texture.get("sourceSha256",""))):
            _record(report, {"status":"hash_unverified","nativePath":native_path})
            continue
        var entry = verify_file(base.path_join("textures"), native_path, str(texture.get("file","")), str(texture.get("outputSha256","")))
        if _record(report, entry):
            texture.resolvedFile = entry.file
            report.textures += 1
    for native_path in data.effects:
        var effect: Dictionary = data.effects[native_path]
        if not _dependency(data.sources, native_path, native_path, report):
            continue
        for particle in effect.particles:
            if particle.texture != null:
                _dependency(data.textures, native_path, particle.texture, report)
            for channel in particle.get("channels", []):
                _dependency(data.textures, native_path, channel.map, report)
        report.effects += 1
    for native_path in data.timelines:
        if not _dependency(data.sources, native_path, native_path, report):
            continue
        for command in data.timelines[native_path]:
            if command.tag == "C012":
                _dependency(data.effects, native_path, command.path, report)
            elif command.tag == "C002":
                _dependency(data.timelines, native_path, str(command.path) + ".tmb", report)
        report.timelines += 1
    for id in data.actions:
        var action: Dictionary = data.actions[id]
        for key in ["start","release","hit"]:
            if action.get(key): _dependency(data.timelines, "Action/"+str(id), action[key], report)
        for key in ["sharedCast","cast","ground"]:
            if action.get(key): _dependency(data.effects, "Action/"+str(id), action[key], report)
        for calls in action.get("visualCalls",{}).values():
            for command in calls:
                if command.get("tag") == "C012":
                    if not _dependency(data.effects, "Action/"+str(id), command.get("path",""), report):
                        continue
                    if not linked_visual_call(data, action, command):
                        _record(report, {"status":"event_reference_unverified","referencedBy":"Action/"+str(id),
                            "timeline":command.get("sourceTimeline"),"nativePath":command.path})
    if not report.issues.is_empty():
        report.status = "dependencies_unresolved"
        return {}
    report.status = "verified"
    return data

static func _dependency(library: Dictionary, owner: String, path: String, report: Dictionary) -> bool:
    if library.has(path):
        return true
    return _record(report, {"status":"dependency_unmapped","referencedBy":owner,"nativePath":path})

static func linked_visual_call(data: Dictionary, action: Dictionary, call: Dictionary) -> bool:
    # Cast VFX are supplied directly by the native cast sheets. Other flattened
    # calls must point back to a C012 in the timeline that actually invoked them.
    var path: String = call.get("path","")
    if path.is_empty() or call.get("tag") != "C012":
        return false
    if not call.has("sourceTimeline"):
        return path == action.get("sharedCast") or path == action.get("cast")
    for command in data.timelines.get(call.sourceTimeline, []):
        if command.get("tag") == "C012" and command.get("path") == path:
            return true
    return false
