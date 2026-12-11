extends SceneTree

# Data-level check of WorldClock.gd (no rendering): py/godot --headless --path src/Reimagined.Client --script <abs>/tests/client/WorldClockCheck.gd
# Prints one JSON line and exits 1 on any failed check.
const WC = preload("res://WorldClock.gd")

var failures := []

func _check(ok: bool, what: String) -> void:
	if not ok: failures.append(what)

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	await process_frame
	var root_dir := ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
	_check(is_equal_approx(WC.EORZEA_RATE * 4200.0, 86400.0), "70 real minutes = one Eorzean day")
	WC.set_hour(7.0, true)
	_check(is_equal_approx(WC.now_seconds(), 25200.0) and WC.paused, "set_hour pauses at the hour")
	WC.set_paused(false)
	_check(not WC.paused and absf(WC.now_seconds() - 25200.0) < 60.0, "resume continues from the paused hour")
	_check(WC.format_time(64800.0) == "18:00", "format")
	var daylight = JSON.parse_string(FileAccess.get_file_as_string(root_dir.path_join("config/towns/daylight.json")))
	var report := {}
	for bg in ["w1t1", "w1t2", "w1f1"]:
		var d := WC.load_data(root_dir, bg)
		_check(not d.is_empty(), bg + " has data")
		if d.is_empty(): continue
		var noon := WC.look_for(d, 43200.0)
		_check(absf(noon.sunEnergy - 1.4) < 0.001, bg + " noon sun energy 1.4 (ENVB record)")
		_check(Color8(255, 243, 229).is_equal_approx(noon.sunColor) if bg == "w1f1" else Color8(255, 249, 242).is_equal_approx(noon.sunColor), bg + " noon colour from the ENVB noon key (w1t*: 255/249/242, w1f1: 255/243/229)")
		_check(absf(noon.ambientRatio.x - 1.0) < 1e-4, bg + " ambient ratio 1 at noon (leaves the hand-set value)")
		var midnight := WC.look_for(d, 0.0)
		var wrap := WC.look_for(d, 86399.0)
		_check(absf(midnight.sunEnergy - 0.4) < 0.001 and absf(wrap.sunEnergy - 0.4) < 0.01, bg + " night = moonlight 0.4, wraps over midnight")
		_check(midnight.ambientRatio.x < 0.1, bg + " night ambient ratio small")
		_check(absf(WC.look_for(d, 21600.0).sunEnergy - 0.2) < 0.001, bg + " 06:00 key: sun 0.1 + moon 0.1")
		var mid := WC.look_for(d, 21600.0 + 30.0)
		_check(mid.sunEnergy > 0.2 and mid.sunEnergy < 1.4, bg + " 06:00:30 between keys")
		report[bg] = {"noon": noon.sunEnergy, "midnight": midnight.sunEnergy, "midnightAmbientRatio": midnight.ambientRatio, "skyMidnight": midnight.skyFactor, "fog00": midnight.fogColor}
	_check(absf(float(daylight["uldah"].sun.sunlight.intensity) - 1.4) < 0.001, "noon equals config/towns/daylight.json")
	# Bind to a bare environment and release: the shared values come back.
	var env := Environment.new()
	env.ambient_light_color = Color("bcc5cf")
	env.ambient_light_energy = 0.42
	var sun := DirectionalLight3D.new()
	root.add_child(sun)
	var host := Node3D.new()
	root.add_child(host)
	var clock = WC.attach(host, env, sun, root_dir, "w1t1", null)
	_check(clock != null, "attach")
	if clock != null:
		WC.set_hour(0.0, true)
		clock.apply(0.0)
		_check(env.ambient_light_color.r < 0.05, "night ambient applied")
		host.free()
		_check(env.ambient_light_color.is_equal_approx(Color("bcc5cf")), "ambient restored on exit_tree"); _check(sun.light_color.is_equal_approx(Color.WHITE), "sun colour restored on exit_tree " + str(sun.light_color))
	print(JSON.stringify({"failures": failures, "report": report}))
	quit(1 if not failures.is_empty() else 0)
