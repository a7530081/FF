extends SceneTree

# Client-path check of the WorldClock hook: a real TerritoryTown (as Main.gd builds it) gets WorldClock.attach_town; the clock resolves the
# current territory's bg and its TerritoryLights node, applies the hour to the shared sun/environment, passes time_seconds to the lights and
# restores sun colour and ambient when the town is hidden. Standalone window, no server.
#   Godot --path src/Reimagined.Client --script <abs>/tests/client/WorldClockTownWiring.gd
const WC = preload("res://WorldClock.gd")

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var project_root := ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
	var env := Environment.new()
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color("bcc5cf")
	env.ambient_light_energy = 0.42
	var world := WorldEnvironment.new()
	world.environment = env
	root.add_child(world)
	var sun := DirectionalLight3D.new()
	root.add_child(sun)
	var town = load("res://TerritoryTown.gd").new()
	root.add_child(town)
	town.build(project_root, "uldah")
	town.show()
	WC.set_hour(0.0, true)
	var clock = WC.attach_town(town, env, sun, project_root)
	var report := {"clock": clock != null}
	if clock != null:
		report["bg"] = clock.bg
		report["lightsFound"] = clock.lights != null
		for i in 10: await process_frame
		report["night"] = {"ambient": str(env.ambient_light_color), "sunEnergy": sun.light_energy, "lightsTime": clock.lights.time_seconds if clock.lights != null else -1.0}
		WC.set_hour(12.0, true)
		for i in 10: await process_frame
		report["noon"] = {"ambient": str(env.ambient_light_color), "sunEnergy": sun.light_energy, "lightsTime": clock.lights.time_seconds if clock.lights != null else -1.0}
		town.hide()
		for i in 5: await process_frame
		report["afterHide"] = {"ambient": str(env.ambient_light_color), "sunColor": str(sun.light_color)}
		town.show()
		for i in 5: await process_frame
		report["afterShow"] = {"sunEnergy": sun.light_energy, "active": WC._active == clock}
	print(JSON.stringify(report))
	var file := FileAccess.open(project_root.path_join("evidence/territories/lighting/daynight/clock-town-wiring.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "  "))
	file.close()
	quit(0)
