extends SceneTree

# Client-path check of the TerritoryLights hook: TerritoryTown (the class Main.gd uses for Ul'dah) builds w1t1, the stream gets a
# TerritoryLights child, and with the camera in the Quicksand the pool fills from the camera-derived focus (no focus_override).
#   Godot --path src/Reimagined.Client --script <abs>/tests/client/TerritoryLightsClientWiring.gd
# Writes evidence/territories/lighting/w1t1/client-wiring.json and client-wiring-seating.png. Rendered window, no game server.

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var project_root := ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
	var out := project_root.path_join("evidence/territories/lighting/w1t1")
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("bcc5cf")
	environment.ambient_light_energy = 0.42
	var world := WorldEnvironment.new()
	world.environment = environment
	root.add_child(world)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-35, -35, 0)
	sun.light_energy = 0.94
	root.add_child(sun)
	var town = load("res://TerritoryTown.gd").new()
	root.add_child(town)
	town.build(project_root, "uldah")
	town.show()
	var entry: Dictionary = town.current()
	var report := {"hasCurrent": not entry.is_empty()}
	if entry.is_empty():
		report["note"] = "TerritoryTown.current() empty after build"
	else:
		var stream = entry.stream
		var lights = stream.get_node_or_null("TerritoryLights")
		report["lightsNodeAttached"] = lights != null
		var seat := Vector3(27.5, 9.2, -103.0)
		var target := Vector3(22.3, 8.2, -108.8)
		stream.set_focus(target)
		var end := Time.get_ticks_msec() + 120000
		var quiet := 0
		while Time.get_ticks_msec() < end and quiet < 40:
			await process_frame
			stream.set_focus(target)
			quiet = quiet + 1 if stream.is_idle() else 0
		var camera := Camera3D.new()
		camera.far = 4000.0
		root.add_child(camera)
		camera.make_current()
		camera.global_position = seat - town.origin
		camera.look_at(target - town.origin)
		for i in 80: await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(out.path_join("client-wiring-seating.png"))
		if lights != null:
			var stats: Dictionary = lights.stats.duplicate()
			stats["focusNative"] = str(stats.focusNative)
			report["stats"] = stats
			report["drawn"] = lights.drawn().size()
		report["streamVisible"] = stream.visible
		report["originTown"] = str(town.origin)
	var file := FileAccess.open(out.path_join("client-wiring.json"), FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "  "))
	file.close()
	print(JSON.stringify(report))
	quit(0)
