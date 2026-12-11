extends SceneTree

# Standalone rendered check of the Eorzea-time look (WorldClock.gd + TerritoryLights.gd). No game server.
#   Godot --path src/Reimagined.Client --script <abs>/tests/client/DayNightCheck.gd -- <scene> <lamps on|off> <tag> [hours csv]
#   scene  w1t1 | w1t2 | w1f1       hours default 6,12,18,0 (Eorzea time, clock paused)
# The rig mirrors Main.gd's town block (town sky, hand-set ambient, Ul'dah fog, sun energy from data) and, for w1f1, the client's
# _set_world_environment (the same town rig). Writes evidence/territories/lighting/daynight/<scene>-<view>-<hh>.png and <tag>.json.
# Rendered engineering check; no parity claim.

const TL = preload("res://TerritoryLights.gd")
const NBM = preload("res://NativeBgMaterial.gd")
const WC = preload("res://WorldClock.gd")

var project_root := ""
var camera: Camera3D
var sun: DirectionalLight3D
var environment: Environment

var views := {
	"w1t1": {
		"aetheryte": [Vector3(-138.0, 1.9, -159.0), Vector3(-144.5, 1.0, -169.7)],   # the aetheryte hall (inside an EnvSet volume)
		"plaza": [Vector3(-69.9, 5.7, -117.4), Vector3(-69.9, 5.5, -127.4)],         # open plaza, found by the candidate search (NPC/object spots with 3+ lamps within 12 m)
		"street": [Vector3(67.4, 5.7, -124.7), Vector3(67.4, 5.5, -134.7)],          # lamp-pole street
		"quicksand": [Vector3(24.5, 9.3, -94.0), Vector3(21.07, 8.2, -79.0)],
		"lamp": [Vector3(63.0, 7.0, -130.0), Vector3(68.9, 9.5, -125.8)],                 # lamp prop w1t0_a0_lmp2 at (68.9, 10.0, -125.8)
		"window": [Vector3(39.0, 9.5, -111.0), Vector3(42.2, 9.0, -106.5)],          # w1t0_ia1_lit1 (glas1_h, constant 0.21/0.30/0.64)
		"anvil": [Vector3(-28.0, 9.5, -119.0), Vector3(-31.0, 8.2, -115.6)],         # w_anv_001 (non-lamp emissive materials)
		"street1": [Vector3(67.4, 5.7, -124.7), Vector3(67.4, 5.5, -134.7)],
	},
	"w1t2": {"arrival": [Vector3(119.0, 10.5, 25.0), Vector3(113.3, 9.5, 15.8)]},    # PopRange (113.3, 8.0, 15.8)
	"s1t1": {"arrival": [Vector3(16.0, 42.5, 24.0), Vector3(10.2, 41.5, 14.5)]},     # Limsa Lominsa PopRange (10.2, 40.0, 14.5); no TerritoryLights there (CLIENT_TERRITORIES)
	"w1f1": {
		"gate": [Vector3(451.6, 99.9, 168.4), Vector3(461.6, 96.9, 158.4)],
		"tower": [Vector3(456.0, 97.0, 192.0), Vector3(441.8, 96.5, 179.0)],        # w1f1_b8_wtwr2 (win01a, constant 0.46/0.56/0.46)
		"lantern": [Vector3(424.0, 98.0, 172.0), Vector3(429.5, 95.5, 162.5)],      # w1f0_a0_lmp01 (lanth1a, constant 1/0.77/0.25)
		"fence": [Vector3(447.0, 98.5, 166.0), Vector3(453.0, 97.0, 167.0)],        # w1f1_b1_fnc3a (mtst1a, constant 1/0.71/0.17: a non-lamp emissive material)
	},
}
var focus_start := {"w1t1": Vector3(21.07, 7.45, -78.78), "w1f1": Vector3(461.6, 95.9, 158.4), "w1t2": Vector3(113.3, 8.0, 15.8), "s1t1": Vector3(10.2, 40.0, 14.5)}

func _initialize() -> void:
	call_deferred("_run")

func _rig() -> void:
	var settings := Environment.new()
	settings.background_mode = Environment.BG_SKY
	settings.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sun = DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, -35, 0)
	root.add_child(sun)
	var sky := Sky.new()
	var sky_material := ProceduralSkyMaterial.new()
	sky_material.sky_top_color = Color("557d9a")
	sky_material.sky_horizon_color = Color("c0c6b3")
	sky_material.ground_horizon_color = Color("b1b6a2")
	sky_material.ground_bottom_color = Color("62705f")
	sky.sky_material = sky_material
	settings.sky = sky
	settings.ambient_light_color = Color("bcc5cf")
	settings.ambient_light_energy = 0.42
	load("res://NativeEnvironment.gd").configure_town_fog(settings, "uldah", project_root + "/config/towns/daylight.json")
	sun.light_energy = 0.94
	sun.shadow_enabled = true
	TL.apply_environment(settings, sun, project_root + "/config/towns/daylight.json", "uldah", false)
	environment = settings
	var world := WorldEnvironment.new()
	world.environment = settings
	root.add_child(world)
	camera = Camera3D.new()
	camera.far = 4000.0
	root.add_child(camera)
	camera.make_current()

static func _stats(image: Image) -> Dictionary:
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
	return {"meanLuma": snappedf(0.2126 * sum.x + 0.7152 * sum.y + 0.0722 * sum.z, 0.001), "fractionNearBlack": snappedf(float(dark) / n, 0.001), "fractionNearWhite": snappedf(float(bright) / n, 0.001)}

func _run() -> void:
	project_root = ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
	var args := OS.get_cmdline_user_args()
	var scene_name: String = args[0] if args.size() > 0 else "w1t1"
	var lamps: String = args[1] if args.size() > 1 else "on"
	var tag: String = args[2] if args.size() > 2 else "run"
	var hours := PackedStringArray((args[3] if args.size() > 3 else "6,12,18,0").split(","))
	var only_view: String = args[4] if args.size() > 4 else ""
	var out_dir := project_root.path_join("evidence/territories/lighting/daynight")
	DirAccess.make_dir_recursive_absolute(out_dir)
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	# Look switches (project choices / candidates, see WorldClock.gd): DN_BLEND minutes of hand-over blend, DN_KIND9=1 exposure, DN_SUNPATH=0 fixed direction.
	if OS.get_environment("DN_BLEND") != "": WC.handover_blend_seconds = float(OS.get_environment("DN_BLEND")) * 60.0
	if OS.get_environment("DN_KIND9") == "1": WC.exposure_follows_kind9 = true
	if OS.get_environment("DN_SUNPATH") == "0": WC.sun_path = false
	if OS.get_environment("EMISSION") == "off": NBM.emission_enabled = false
	if OS.get_environment("EMISSION") == "layered": NBM.emission_layered = true
	_rig()
	NBM.warm_shaders()
	var stream = load("res://TerritoryStream.gd").new()
	if scene_name == "w1t1" or scene_name == "w1t2": stream.hide_lod_dummy = true
	var override := OS.get_environment("DAYNIGHT_VIEWS")   # JSON {name: [ex,ey,ez,tx,ty,tz]} in native coordinates (candidate search)
	if override != "":
		var parsed: Dictionary = JSON.parse_string(override)
		views[scene_name] = {}
		for key in parsed:
			var a: Array = parsed[key]
			views[scene_name][key] = [Vector3(a[0], a[1], a[2]), Vector3(a[3], a[4], a[5])]
	var origin: Vector3 = focus_start[scene_name]
	root.add_child(stream)
	stream.open(project_root.path_join("state/conversion-cache/territories").path_join(scene_name).path_join("scene/manifest.json"), origin)
	var lights_node = TL.attach(stream, project_root, scene_name)
	if lights_node != null and lamps == "off": lights_node.include_exterior = false
	var clock = WC.attach(stream, environment, sun, project_root, scene_name, lights_node)
	var report := {"tool": "tests/client/DayNightCheck.gd", "scene": scene_name, "lamps": lamps, "tag": tag, "clockAttached": clock != null, "views": {}}
	for view_name in views[scene_name]:
		if only_view != "" and only_view != view_name: continue
		var pair: Array = views[scene_name][view_name]
		var eye: Vector3 = pair[0]
		var target: Vector3 = pair[1]
		stream.set_focus(target)
		var end := Time.get_ticks_msec() + 120000
		var quiet := 0
		while Time.get_ticks_msec() < end and quiet < 40:
			await process_frame
			stream.set_focus(target)
			quiet = quiet + 1 if stream.is_idle() else 0
		camera.global_position = eye - origin
		camera.look_at(target - origin)
		report.views[view_name] = {}
		for h in hours:
			WC.set_hour(float(h), true)
			clock.apply(WC.now_seconds())
			if lights_node != null:
				lights_node.refresh()
				for i in 40: await process_frame
				lights_node.refresh()
			for i in 6: await process_frame
			await RenderingServer.frame_post_draw
			var image := root.get_texture().get_image()
			var hv := float(h)
			var hh := "%02d" % int(hv) if is_equal_approx(hv, floorf(hv)) else "%02d%02d" % [int(hv), int(roundf((hv - floorf(hv)) * 60.0))]
			if OS.get_environment("DAYNIGHT_NOPNG") == "":
				image.save_png(out_dir.path_join("%s-%s-%s-%s.png" % [scene_name, view_name, tag, hh]))
			var entry := {"frame": _stats(image), "applied": str(clock.applied)}
			if lights_node != null:
				var s: Dictionary = lights_node.stats.duplicate()
				s.erase("focusNative")
				entry["lightStats"] = s
			report.views[view_name][hh] = entry
	var file := FileAccess.open(out_dir.path_join("%s-%s.json" % [scene_name, tag]), FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "  "))
	file.close()
	print(JSON.stringify(report))
	stream.queue_free()
	for i in 3: await process_frame
	quit(0)
