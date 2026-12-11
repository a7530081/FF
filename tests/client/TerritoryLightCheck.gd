extends SceneTree

# Standalone rendered check of the territory local lights (docs/territory-pipeline.md, "Lighting"). No game server.
#   Godot --path src/Reimagined.Client --script <abs>/tests/client/TerritoryLightCheck.gd -- <scene> <lights> <env> [tag]
#   scene   w1t1 | w1t2 | w1f1 | f1r1
#   lights  off | on          (on = TerritoryLights attached exactly as the client does; f1r1 attaches nothing)
#   env     hand | data       (hand = the current hand-set town/field rig, mirrored from Main.gd / FieldExploration.gd;
#                              data = TerritoryLights.apply_environment from the game's ENVB records)
# Writes evidence/territories/lighting/<scene>/<tag>-<view>.png and <tag>.json with per-view frame statistics, the light
# budget counters and the average frame time of 90 still frames. Rendered engineering check; no parity claim.

const TL = preload("res://TerritoryLights.gd")
const NBM = preload("res://NativeBgMaterial.gd")

var project_root := ""
var camera: Camera3D
var sun: DirectionalLight3D
var environment: Environment

# Camera / target pairs are in NATIVE territory coordinates. "interior:<n>" = automatic view in the n-th richest volume.
var views := {
	"w1t1": {
		"momodi": [Vector3(24.5, 9.3, -94.0), Vector3(21.07, 8.2, -79.0)],
		"seating": [Vector3(27.5, 9.2, -103.0), Vector3(22.3, 8.2, -108.8)],
		"plaza": [Vector3(-144.3, 18.8, -137.0), Vector3(-144.3, -3.15, -169.0)],
	},
	"w1t2": {"interior": "auto"},
	"w1f1": {"gate": [Vector3(451.6, 99.9, 168.4), Vector3(461.6, 96.9, 158.4)]},
	"f1r1": {"near": [Vector3(233, -35.3, -135), Vector3(224, -38.8, -144)], "floor": [Vector3(218, -37.1, -141), Vector3(228, -39.8, -148)]},
}
var focus_start := {"w1t1": Vector3(21.07, 7.45, -78.78), "w1t2": Vector3.ZERO, "w1f1": Vector3(461.6, 95.9, 158.4), "f1r1": Vector3(224, -39.29175, -144)}

func _initialize() -> void:
	call_deferred("_run")

func _setup_lights(scene_name: String, env_mode: String) -> Dictionary:
	var settings := Environment.new()
	settings.background_mode = Environment.BG_COLOR
	settings.background_color = Color("111b2b")
	settings.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	settings.ambient_light_color = Color("bacce2")
	settings.ambient_light_energy = 0.8
	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, -35, 0)
	root.add_child(sun)
	var note := ""
	if scene_name in ["w1t1", "w1t2"]:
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
		sun.light_energy = 0.94
		sun.shadow_enabled = true
		note = "Main.gd town rig: ambient bcc5cf x0.42, sun 0.94 white at (-35,-35,0), Ul'dah daylight fog"
		if env_mode == "data":
			note = TL.apply_environment(settings, sun, project_root + "/config/towns/daylight.json", "uldah", false)   # as Main.gd
	elif scene_name == "w1f1":
		var path := project_root + "/config/travel/field-daylight.json"
		var source: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))["140"]
		var sunlight: Array = source.sun.sunlight.rgba
		sun.light_color = Color8(sunlight[0], sunlight[1], sunlight[2])
		sun.light_energy = float(source.sun.sunlight.intensity)
		sun.shadow_enabled = true
		var fog: Array = source.fog.fog_color.rgba
		var horizon := Color8(fog[0], fog[1], fog[2])
		var sky_material := ProceduralSkyMaterial.new()
		sky_material.sky_top_color = horizon.darkened(0.22)
		sky_material.sky_horizon_color = horizon
		sky_material.ground_horizon_color = horizon
		sky_material.ground_bottom_color = horizon.darkened(0.35)
		var sky := Sky.new()
		sky.sky_material = sky_material
		settings.sky = sky
		settings.background_mode = Environment.BG_SKY
		settings.ambient_light_color = horizon.lightened(0.65)
		settings.ambient_light_energy = 0.43 * float(source.sun.ambient_light_scale)
		load("res://NativeEnvironment.gd").configure_town_fog(settings, "140", path)
		note = "FieldExploration.gd zone 140 rig"
	else:
		var holder := Node3D.new()
		root.add_child(holder)
		var report: Dictionary = load("res://NativeEnvironment.gd").configure(settings, holder, Vector3(224, -39.29175, -144),
			project_root + "/state/conversion-cache/totorak/arena-source-environment.json")
		sun.light_energy = 0.0 if not report.has("error") else 1.8
		sun.shadow_enabled = false
		note = "Main.gd dungeon view: NativeEnvironment.configure (%d local lights), directional 0" % report.get("local_lights", []).size()
	environment = settings
	var world := WorldEnvironment.new()
	world.environment = settings
	root.add_child(world)
	camera = Camera3D.new()
	camera.far = 4000.0
	root.add_child(camera)
	camera.make_current()
	return {"rig": note}

static func _frame_stats(image: Image) -> Dictionary:
	var sum := Vector3.ZERO
	var dark := 0
	var bright := 0
	var n := 0
	for y in range(0, image.get_height(), 3):
		for x in range(0, image.get_width(), 3):
			n += 1
			var c := image.get_pixel(x, y)
			sum += Vector3(c.r, c.g, c.b)
			var luma := 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b
			if luma < 0.06: dark += 1
			if luma > 0.94: bright += 1
	sum /= n
	return {"meanRGB": [snappedf(sum.x, 0.001), snappedf(sum.y, 0.001), snappedf(sum.z, 0.001)],
		"meanLuma": snappedf(0.2126 * sum.x + 0.7152 * sum.y + 0.0722 * sum.z, 0.001),
		"fractionNearBlack": snappedf(float(dark) / n, 0.001), "fractionNearWhite": snappedf(float(bright) / n, 0.001)}

func _shot(file: String) -> Image:
	for i in 10: await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	image.save_png(file)
	return image

func _load_until_idle(stream, focus: Vector3, seconds: float) -> bool:
	var end := Time.get_ticks_msec() + int(seconds * 1000.0)
	var quiet := 0
	while Time.get_ticks_msec() < end and quiet < 40:
		await process_frame
		stream.set_focus(focus)
		quiet = quiet + 1 if stream.is_idle() else 0
	return quiet >= 40

# Richest interior volumes of a territory (most active interior lights inside, volume centre), for automatic views.
func _auto_views(scene_name: String) -> Dictionary:
	var side: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(TL.sidecar_path(project_root, scene_name)))
	var counts := {}
	for light in side.lights:
		if not (light.gatedOff as Array).is_empty() or int(light.type) not in [2, 3]: continue
		for v in light.volumes:
			counts[int(v)] = int(counts.get(int(v), 0)) + 1
	var order := counts.keys()
	order.sort_custom(func(a, b): return counts[a] > counts[b])
	var result := {}
	var rank := 0
	for v in order:
		var vol: Dictionary = side.volumes[v]
		if bool(vol.seasonal): continue
		if scene_name == "w1f1" and not ("indoor" in str(vol.asset) or "cave" in str(vol.asset)): continue   # the field "down" volumes are open ravines
		var m: Array = vol.matrix
		var centre := Vector3(m[12], m[13], m[14])
		var sx := Vector3(m[0], m[1], m[2]).length()
		var sz := Vector3(m[8], m[9], m[10]).length()
		var sy := Vector3(m[4], m[5], m[6]).length()
		# Eye 1.8 m above the lowest light of the volume, at the volume rim, looking at its centre.
		var low := INF
		for light in side.lights:
			for lv in light.volumes:
				if int(lv) == int(v): low = minf(low, float(light.pos[1]))
		var floor_y := maxf(centre.y - sy, low - 3.0)
		var eye := Vector3(centre.x + minf(sx, 12.0) * 0.7, floor_y + 2.0, centre.z + minf(sz, 12.0) * 0.5)
		result["interior%d" % rank] = [eye, Vector3(centre.x, floor_y + 1.2, centre.z)]
		result["interior%d" % rank + "_info"] = {"volume": v, "lights": counts[v], "asset": str(vol.asset).get_file(), "shape": vol.shapeName}
		rank += 1
		if rank >= 2: break
	return result

func _run() -> void:
	project_root = ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
	var args := OS.get_cmdline_user_args()
	var scene_name: String = args[0] if args.size() > 0 else "w1t1"
	var lights_mode: String = args[1] if args.size() > 1 else "off"
	var env_mode: String = args[2] if args.size() > 2 else "hand"
	if args.size() > 5: TL.attenuation_mode = args[5]
	var tag: String = args[3] if args.size() > 3 else "%s-%s" % [lights_mode, env_mode]
	var out_dir := project_root.path_join("evidence/territories/lighting").path_join(scene_name)
	DirAccess.make_dir_recursive_absolute(out_dir)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var report := {"tool": "tests/client/TerritoryLightCheck.gd", "scene": scene_name, "lights": lights_mode, "env": env_mode, "tag": tag, "attenuationMode": TL.attenuation_mode,
		"scope": "Standalone rendered window; rig mirrored from the client; not the game client, no parity claim."}
	report.merge(_setup_lights(scene_name, env_mode))
	NBM.warm_shaders()
	var stream = load("res://TerritoryStream.gd").new()
	if scene_name == "w1t1" or scene_name == "w1t2":
		stream.hide_lod_dummy = true   # TerritoryTown._territory
	var scene_views: Dictionary = views[scene_name].duplicate()
	if scene_views.has("interior"):
		scene_views.erase("interior")
		scene_views.merge(_auto_views(scene_name))
	var origin: Vector3 = focus_start[scene_name]
	if scene_name == "w1t2":
		origin = (scene_views["interior0"][1] as Vector3) if scene_views.has("interior0") else origin
	root.add_child(stream)
	stream.open(project_root.path_join("state/conversion-cache/territories").path_join(scene_name).path_join("scene/manifest.json"), origin)
	var lights_node = null
	if lights_mode == "on":
		lights_node = TL.attach(stream, project_root, scene_name)
		report["lightsAttached"] = lights_node != null
	report["views"] = {}
	var names := []
	for name in scene_views:
		if not str(name).ends_with("_info"): names.append(name)
	var frame_hashes := {}
	for name in names:
		var pair: Array = scene_views[name]
		var eye: Vector3 = pair[0]
		var target: Vector3 = pair[1]
		stream.set_focus(target)
		var settled := await _load_until_idle(stream, target, 120.0)
		camera.global_position = eye - origin
		camera.look_at(target - origin)
		if args.size() > 4 and args[4] == "probe":
			var probe_light := OmniLight3D.new()
			probe_light.omni_range = 5.9
			probe_light.omni_attenuation = 0.0
			probe_light.light_energy = 2.2
			root.add_child(probe_light)
			probe_light.global_position = Vector3(30.1, 10.3, -108.0) - origin
		if lights_node != null:
			lights_node.refresh()
			for i in 60: await process_frame   # the pool ramps a new light in over 0.3 s
		var image := await _shot(out_dir.path_join("%s-%s.png" % [tag, name]))
		var entry := {"eyeNative": str(eye), "targetNative": str(target), "settled": settled, "frame": _frame_stats(image),
			"pngMd5": image.save_png_to_buffer().hex_encode().md5_text()}
		if scene_views.has(name + "_info"): entry["auto"] = scene_views[name + "_info"]
		if lights_node != null:
			lights_node.refresh()
			var s: Dictionary = lights_node.stats.duplicate()
			s["focusNative"] = str(s.focusNative)
			entry["lightStats"] = s
			entry["drawn"] = lights_node.drawn().map(func(r): return {"id": str(r.id).get_slice("/", 6) + "/" + str(r.id).get_slice("/", 7), "kind": r.kind, "energy": r.energy, "range": snappedf(float(r.range), 0.1), "global": str(r.global), "now": r.now, "inTree": r.inTree})
		report.views[name] = entry
	# Frame time over 90 still frames from the first view.
	if not names.is_empty():
		var first: Array = scene_views[names[0]]
		camera.global_position = (first[0] as Vector3) - origin
		camera.look_at((first[1] as Vector3) - origin)
		for i in 20: await process_frame
		var started := Time.get_ticks_usec()
		for i in 90: await process_frame
		report["avgFrameMsec90"] = snappedf((Time.get_ticks_usec() - started) / 90000.0, 0.01)
		report["godotProcessesSeen"] = _godot_processes()
	report["streamStats"] = {"cellsAttached": stream.stats.cellsAttached, "groupsAttached": stream.stats.groupsAttached}
	report["fps"] = Performance.get_monitor(Performance.TIME_FPS)
	report["drawCalls"] = Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)
	var file := FileAccess.open(out_dir.path_join(tag + ".json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "  "))
	file.close()
	print(JSON.stringify({"scene": scene_name, "tag": tag, "views": report.views, "avgFrameMsec90": report.get("avgFrameMsec90")}))
	stream.queue_free()
	for i in 3: await process_frame
	quit(0)

func _godot_processes() -> int:
	var out := []
	OS.execute("tasklist", ["/FI", "IMAGENAME eq Godot*", "/NH"], out)
	return str(out[0]).count("Godot_") if out.size() > 0 else -1
