extends SceneTree

# Before/after screenshots for TerritoryStream.hide_lod_dummy (the town hides `lod_dummy*.mtrl` surfaces:
# bg.shpk with the 4x4 white bgcommon dummy textures, docs/territory-pipeline.md "Probable white polygons").
# Needs a real rendered window (no server):
#   Godot --path src/Reimagined.Client --script <abs>/tests/client/TerritoryLodDummyCheck.gd -- [w1t1] [x,y,z]
# Loads the scene around the focus (default: the server town spawn) once with and once without the flag,
# frames the lod_dummy instance nearest the focus from the same eye plus a top-down view, and writes
# evidence/territories/<bg>/lod-dummy/{before,after}-{near,top}.png + lod-dummy.json.
# Rendered engineering comparison only; it does not judge the rest of the scene.

var project_root := ""
var camera: Camera3D
var out_dir := ""
var scene_name := "w1t1"
var origin := Vector3(-47, 4, -141)
var focus := Vector3(-47, 4, -136)

func _initialize() -> void:
	call_deferred("_run")

func _setup_view() -> void:
	var settings := Environment.new()
	settings.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	var sky := Sky.new()
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color("557d9a")
	sky_material.sky_horizon_color = Color("c0c6b3")
	sky_material.ground_horizon_color = Color("b1b6a2")
	sky_material.ground_bottom_color = Color("62705f")
	sky.sky_material = sky_material
	settings.sky = sky
	settings.background_mode = Environment.BG_SKY
	settings.ambient_light_color = Color("bcc5cf")
	settings.ambient_light_energy = 0.42
	load("res://NativeEnvironment.gd").configure_town_fog(settings, "uldah", project_root + "/config/towns/daylight.json")
	var world := WorldEnvironment.new()
	world.environment = settings
	root.add_child(world)
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-35, -35, 0)
	light.light_energy = 0.94
	light.shadow_enabled = true
	root.add_child(light)
	camera = Camera3D.new()
	camera.far = 4000.0
	root.add_child(camera)
	camera.make_current()

func _load(hide: bool):
	var stream = load("res://TerritoryStream.gd").new()
	stream.hide_lod_dummy = hide
	root.add_child(stream)
	stream.open(project_root.path_join("state/conversion-cache/territories").path_join(scene_name).path_join("scene/manifest.json"), origin)
	stream.set_focus(focus)
	camera.global_position = focus - origin + Vector3(0, 6, 12)
	var end := Time.get_ticks_msec() + 60000
	var quiet := 0
	while Time.get_ticks_msec() < end and quiet < 60:
		await process_frame
		stream.set_focus(focus)
		quiet = quiet + 1 if stream._pending.is_empty() and stream._attach_queue.is_empty() else 0
	return stream

func _shot(file: String) -> void:
	for i in 4: await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out_dir.path_join(file))

func _run() -> void:
	project_root = ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
	var args := OS.get_cmdline_user_args()
	if args.size() > 0: scene_name = args[0]
	if args.size() > 1:
		var p := args[1].split(",")
		focus = Vector3(float(p[0]), float(p[1]), float(p[2]))
	out_dir = project_root.path_join("evidence/territories").path_join(scene_name).path_join("lod-dummy")
	DirAccess.make_dir_recursive_absolute(out_dir)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	_setup_view()
	var before = await _load(false)
	# lod_dummy instances among the attached cells.
	var instances := []
	for mmi in before.find_children("*", "MultiMeshInstance3D", true, false):
		var mid := int(mmi.get_meta("model", -1))
		if not before.lod_dummy_models.has(mid): continue
		var mm: MultiMesh = mmi.multimesh
		var centre := mm.mesh.get_aabb().get_center()
		for i in mm.instance_count:
			var at: Vector3 = mmi.global_transform * (mm.get_instance_transform(i) * centre)
			instances.append({"model": mid, "path": before.lod_dummy_models[mid], "local": at, "size": mm.mesh.get_aabb().size.length()})
	var focus_local := focus - origin
	instances.sort_custom(func(a, b): return a.local.distance_to(focus_local) < b.local.distance_to(focus_local))
	var report := {"tool": "tests/client/TerritoryLodDummyCheck.gd", "bg": scene_name, "focusNative": str(focus),
		"scope": "Rendered TerritoryStream with/without hide_lod_dummy from identical cameras; not the game client.",
		"lodDummyModelsSeen": before.lod_dummy_models.size(), "lodDummyInstancesAttached": instances.size()}
	var target := focus_local + Vector3(0, 1, 0)
	if not instances.is_empty():
		target = instances[0].local
		report["nearestInstance"] = {"model": instances[0].model, "path": instances[0].path, "native": str(instances[0].local + origin),
			"distanceFromFocusM": snappedf(instances[0].local.distance_to(focus_local), 0.1)}
	var near_eye := target + Vector3(9, 6, 9)
	var top_eye := target + Vector3(0, 70, 0.01)
	camera.global_position = near_eye
	camera.look_at(target)
	await _shot("before-near.png")
	camera.global_position = top_eye
	camera.look_at(target)
	await _shot("before-top.png")
	report["before"] = before.stats.duplicate()
	before.queue_free()
	await process_frame
	var after = await _load(true)
	camera.global_position = near_eye
	camera.look_at(target)
	await _shot("after-near.png")
	camera.global_position = top_eye
	camera.look_at(target)
	await _shot("after-top.png")
	report["after"] = after.stats.duplicate()
	report["screenshots"] = ["before-near.png", "after-near.png", "before-top.png", "after-top.png"]
	var file := FileAccess.open(out_dir.path_join("lod-dummy.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "  "))
	file.close()
	print(JSON.stringify({"models": report.lodDummyModelsSeen, "instances": report.lodDummyInstancesAttached, "nearest": report.get("nearestInstance"), "out": out_dir}))
	quit(0)
