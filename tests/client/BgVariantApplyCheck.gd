extends SceneTree

# Headless check of NativeBgMaterial.apply() (the NativeScene path used by SafeTown, QuarryScene, TrialField and
# the legacy Main scene) and of classify() against tests/client/bg_material_census.py's mirror.
#   Godot --headless --path src/Reimagined.Client --script <abs>/tests/client/BgVariantApplyCheck.gd -- [f1r1 w1f1 ...]
# For each scene, imports up to 6 models per material outcome from the shared store with GLTFDocument (as
# NativeScene does), runs apply(), and checks: every sidecar bg/bgprop surface with a ColorMap0 gets the adapter,
# every other surface gets a labelled fallback, the reported variant matches classify(), and no issue other
# than unsupported shaders is reported. Engineering check only; nothing is rendered.

const NBM = preload("res://NativeBgMaterial.gd")

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var project_root := ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
	var args := OS.get_cmdline_user_args()
	var scenes: Array = args if args.size() > 0 else ["f1r1", "w1f1"]
	var failures: Array[String] = []
	var summary := {}
	for scene_name in scenes:
		var scene_dir := project_root.path_join("state/conversion-cache/territories").path_join(scene_name).path_join("scene")
		var manifest: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(scene_dir.path_join("manifest.json")))
		var shared := scene_dir.path_join(str(manifest.get("sharedRoot", "../../../shared"))).simplify_path()
		# Pick models so that every outcome is covered.
		var picked := {}
		var per_outcome := {}
		for mid in manifest.models.size():
			var info: Dictionary = manifest.models[mid]
			if info.get("status") != "converted": continue
			var sidecar := shared.path_join(info.gltf).get_base_dir().path_join("bg-materials.json")
			if not FileAccess.file_exists(sidecar): continue
			var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(sidecar))
			for source in data.materials:
				var reason: String = NBM.classify(source).reason
				if per_outcome.get(reason, 0) < 6:
					per_outcome[reason] = per_outcome.get(reason, 0) + 1
					picked[mid] = true
		var counts := {}
		for mid in picked:
			var gltf_path := shared.path_join(manifest.models[mid].gltf)
			var document := GLTFDocument.new()
			var state := GLTFState.new()
			if document.append_from_file(gltf_path, state) != OK:
				failures.append("glTF import failed: " + gltf_path)
				continue
			var model := document.generate_scene(state)
			var sources := {}
			var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(gltf_path.get_base_dir().path_join("bg-materials.json")))
			for source in data.materials:
				sources[source.name] = source
			var report: Dictionary = NBM.apply(model, gltf_path)
			for issue in report.get("issues", []):
				if not str(issue).begins_with("fallback:shader "):
					failures.append(scene_name + ": unexpected issue " + str(issue))
			for mesh in model.find_children("*", "MeshInstance3D", true, false):
				for surface in mesh.mesh.get_surface_count():
					var source_name: String = mesh.mesh.surface_get_material(surface).resource_name if mesh.mesh.surface_get_material(surface) != null else ""
					var active: Material = mesh.get_active_material(surface)
					if active == null or not active.has_meta("bg_variant"):
						failures.append(scene_name + ": unlabelled surface " + source_name + " in " + gltf_path)
						continue
					var label := str(active.get_meta("bg_variant"))
					counts[label] = counts.get(label, 0) + 1
					if sources.has(source_name):
						var info := NBM.classify(sources[source_name])
						if info.draw and (not active is ShaderMaterial or label != info.reason):
							failures.append(scene_name + ": " + source_name + " expected " + str(info.reason) + " got " + label)
						if not info.draw and not label.begins_with("fallback:"):
							failures.append(scene_name + ": " + source_name + " should fall back, got " + label)
						if info.draw and active is ShaderMaterial and active.get_shader_parameter("color0") == null:
							failures.append(scene_name + ": " + source_name + " has no color0 texture")
			model.free()
		summary[scene_name] = {"modelsImported": picked.size(), "surfacesByLabel": counts}
	print(JSON.stringify({"ok": failures.is_empty(), "summary": summary, "failures": failures.slice(0, 20)}))
	quit(0 if failures.is_empty() else 1)
