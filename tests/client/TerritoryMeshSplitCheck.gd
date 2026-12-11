extends SceneTree

# Builds every converted model of the given territory packs through TerritoryStream._model_mesh (headless is enough) and checks that
# no glTF primitive is lost to the ArrayMesh surface limit (256): total glTF primitives == total surfaces built (before the lod-dummy
# removal), no MAX_MESH_SURFACES error in the log, and counts the models that were split.
#   Godot --headless --path src/Reimagined.Client --script <abs>/tests/client/TerritoryMeshSplitCheck.gd -- s1t1 f1t1 w1t1 [--out=<json>]
# Engineering check of the mesh code only.

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var root := ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
    var report := {"tool": "tests/client/TerritoryMeshSplitCheck.gd", "scope": "headless model build through TerritoryStream._model_mesh; engineering check, not rendered", "packs": {}}
    var out := ""
    var failures: Array = []
    for a in OS.get_cmdline_user_args():
        if a.begins_with("--out="): out = a.trim_prefix("--out=")
    for bg in OS.get_cmdline_user_args():
        if bg.begins_with("--"): continue
        var stream = load("res://TerritoryStream.gd").new()
        var manifest: String = root.path_join("state/conversion-cache/territories").path_join(bg).path_join("scene/manifest.json")
        if not stream.open(manifest):
            failures.append("cannot open " + manifest)
            continue
        var built := 0
        var null_meshes := 0
        var t0 := Time.get_ticks_msec()
        for mid in stream.manifest.models.size():
            if stream.manifest.models[mid].get("status") != "converted": continue
            if stream._model_mesh(mid) == null: null_meshes += 1
            else: built += 1
        var extra_surfaces := 0
        var max_surfaces := 0
        for mid in stream._meshes:
            max_surfaces = maxi(max_surfaces, stream._meshes[mid].get_surface_count())
        for mid in stream._extra_meshes:
            for part in stream._extra_meshes[mid]: max_surfaces = maxi(max_surfaces, part.get_surface_count())
        var st: Dictionary = stream.stats
        var row := {"modelsBuilt": built, "modelsNull": null_meshes, "gltfPrimitives": st.gltfPrimitives, "surfacesBuilt": st.surfacesBuilt, "modelsSplit": st.modelsSplit,
            "splitParts": st.splitParts, "maxSurfacesInOneMesh": max_surfaces, "issues": stream.issues, "seconds": (Time.get_ticks_msec() - t0) / 1000.0}
        report.packs[bg] = row
        if int(st.gltfPrimitives) != int(st.surfacesBuilt): failures.append("%s: %d primitives, %d surfaces" % [bg, st.gltfPrimitives, st.surfacesBuilt])
        if max_surfaces > 256: failures.append("%s: a mesh holds %d surfaces" % [bg, max_surfaces])
        if not stream.issues.is_empty(): failures.append("%s: issues %s" % [bg, str(stream.issues.slice(0, 3))])
        print(bg, " ", JSON.stringify(row))
        stream.free()
    report["failures"] = failures
    if not out.is_empty():
        var f := FileAccess.open(out, FileAccess.WRITE)
        f.store_string(JSON.stringify(report, " "))
        f.close()
    print("failures: ", failures)
    quit(0 if failures.is_empty() else 1)
