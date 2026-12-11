extends SceneTree

# Standalone streaming check for TerritoryStream.gd (no game server).
#   Godot --path src/Reimagined.Client --script <abs>/tests/client/TerritoryStreamCheck.gd -- [w1t1] [--bake] [--speed 10]
# --bake decodes and VRAM-compresses every referenced texture into shared/textures-godot
# (can run --headless). The normal run needs a real rendered window: it flies a camera
# from the aetheryte plaza to every ExitRange of the scene, records frame times, render
# monitors and cell attach events, and saves a screenshot at each exit.

var stream
var camera: Camera3D
var project_root := ""
var scene_name := "w1t1"
var out_dir := ""
var frames: Array = []
var events: Array = []
var problems: Array = []

func _initialize() -> void:
    call_deferred("_run")

func _arg(name: String, default: String) -> String:
    var args := OS.get_cmdline_user_args()
    var i := args.find(name)
    return args[i + 1] if i >= 0 and i + 1 < args.size() else default

func _run() -> void:
    project_root = ProjectSettings.globalize_path("res://").path_join("../..").simplify_path()
    var args := OS.get_cmdline_user_args()
    for a in args:
        if not a.begins_with("--") and args.find(a) == 0:
            scene_name = a
    var scene_dir := project_root.path_join("state/conversion-cache/territories").path_join(scene_name).path_join("scene")
    out_dir = project_root.path_join("evidence/territories").path_join(scene_name)
    DirAccess.make_dir_recursive_absolute(out_dir)
    stream = load("res://TerritoryStream.gd").new()
    stream.name = "TerritoryStream"
    stream.max_tasks = int(_arg("--max-tasks", "3"))
    if "--mask-fallback" in args:
        stream.bg_fallback_opaque = false
    if "--no-compress" in args:
        stream.compress_textures = false
    root.add_child(stream)
    if not stream.open(scene_dir.path_join("manifest.json")):
        printerr(stream.issues)
        quit(2)
        return
    if _arg("--load-radius", "") != "":
        stream.load_radius = float(_arg("--load-radius", "256"))
        stream.unload_radius = stream.load_radius + float(stream.manifest.cellSize)
    if "--bake" in args:
        stream.process_mode = Node.PROCESS_MODE_DISABLED
        var t0 := Time.get_ticks_msec()
        var n: int = stream.preload_all_textures()
        print(JSON.stringify({"baked": n, "seconds": (Time.get_ticks_msec() - t0) / 1000.0, "compressedNow": stream.stats.texturesCompressedOnLoad, "stats": stream.stats, "issues": stream.issues}))
        quit(0)
        return
    if DisplayServer.get_name() == "headless":
        printerr("The streaming performance check needs a rendered window.")
        quit(3)
        return
    await _perf_run(scene_dir)

func _setup_view() -> void:
    # Same exterior set-up as Main.gd's town entry (environment, sky, sun, fog).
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
    var town: String = {"w1t1": "uldah", "w1t2": "uldah"}.get(scene_name, "")
    if town != "":
        load("res://NativeEnvironment.gd").configure_town_fog(settings, town, project_root + "/config/towns/daylight.json")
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

func _route(scene_dir: String) -> Array:
    var markers = JSON.parse_string(FileAccess.get_file_as_string(scene_dir.path_join("markers.json")))
    var start := Vector3.ZERO
    var aetherytes: Array = markers.markers.get("aetherytes", [])
    if not aetherytes.is_empty():
        var p: Array = aetherytes[0].position
        start = Vector3(p[0], p[1], p[2])
    var exits := []
    for e in markers.markers.get("exits", []):
        var m: Array = e.matrix
        exits.append({"id": e.id, "at": Vector3(e.position[0], e.position[1], e.position[2]), "forward": Vector3(m[8], 0, m[10]).normalized(),
            "destination": e.destination.territoryType, "placeName": e.destination.placeName})
    # Nearest-neighbour order from the plaza.
    var ordered := []
    var here := start
    while not exits.is_empty():
        var best := 0
        for i in exits.size():
            if here.distance_to(exits[i].at) < here.distance_to(exits[best].at):
                best = i
        ordered.append(exits[best])
        here = exits[best].at
        exits.remove_at(best)
    return [start, ordered]

func _monitors() -> Dictionary:
    return {"drawCalls": Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
        "objects": Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
        "primitives": Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME),
        "videoMemMB": Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0,
        "textureMemMB": Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0,
        "bufferMemMB": Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1048576.0}

var _last_usec := 0
func _frame(phase: String) -> void:
    await process_frame
    var now := Time.get_ticks_usec()
    if _last_usec > 0:
        var m := _monitors()
        m["ms"] = (now - _last_usec) / 1000.0
        m["phase"] = phase
        m["attached"] = stream.stats.attachedThisFrame.duplicate()
        m["attachMs"] = stream.stats.attachMsecThisFrame
        m["cells"] = stream.loaded_cells().size()
        m["camera"] = [snappedf(camera.global_position.x, 0.1), snappedf(camera.global_position.y, 0.1), snappedf(camera.global_position.z, 0.1)]
        frames.append(m)
    _last_usec = now

func _settle(phase: String, max_ms: int) -> int:
    var start := Time.get_ticks_msec()
    while not stream.is_idle() and Time.get_ticks_msec() - start < max_ms:
        await _frame(phase)
    return Time.get_ticks_msec() - start

func _perf_run(scene_dir: String) -> void:
    DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
    Engine.max_fps = 0
    _setup_view()
    var speed := float(_arg("--speed", "10"))
    var route: Array = _route(scene_dir)
    var start: Vector3 = route[0]
    var exits: Array = route[1]
    camera.global_position = start + Vector3(0, 6, 12)
    camera.look_at(start + Vector3(0, 2, 0))
    stream.set_focus(start)
    var t0 := Time.get_ticks_msec()
    var initial_ms: int = await _settle("initial", 120000)
    events.append({"event": "initialLoad", "ms": initial_ms, "cells": stream.loaded_cells().size(), "wallMs": Time.get_ticks_msec() - t0})
    for _i in 30:
        await _frame("warm")
    await _shot("stream-perf%s-spawn.png" % ("" if _arg("--tag", "") == "" else "-" + _arg("--tag", "")))
    var here := start
    var shots := []
    var index := 0
    for exit in exits:
        index += 1
        var target: Vector3 = exit.at
        var distance := here.distance_to(target)
        var travelled := 0.0
        var leg_start := Time.get_ticks_msec()
        while travelled < distance:
            var step := minf(float(frames[-1].ms) / 1000.0 if not frames.is_empty() else 1.0 / 60.0, 1.0 / 30.0) * speed
            travelled = minf(distance, travelled + step)
            var at := here.lerp(target, travelled / distance)
            camera.global_position = at + Vector3(0, 5, 0)
            var ahead := here.lerp(target, minf(1.0, (travelled + 8.0) / distance)) + Vector3(0, 3, 0)
            if Vector2(ahead.x - camera.global_position.x, ahead.z - camera.global_position.z).length() > 0.5:
                camera.look_at(ahead)
            stream.set_focus(at)
            await _frame("route")
        events.append({"event": "arrive", "exit": exit.id, "index": index, "legMs": Time.get_ticks_msec() - leg_start, "legMeters": distance})
        var settle: int = await _settle("settle", 15000)
        # Eye level at the ExitRange centre along its local +Z and -Z, then overhead.
        var forward: Vector3 = exit.forward if exit.forward.length() > 0.1 else Vector3(0, 0, 1)
        var views := [["a", target + Vector3(0, 1.7, 0), target + Vector3(0, 1.5, 0) + forward * 10.0],
            ["b", target + Vector3(0, 1.7, 0), target + Vector3(0, 1.5, 0) - forward * 10.0],
            ["top", target + Vector3(0, 40, 0) - forward * 20.0, target]]
        for view in views:
            camera.global_position = view[1]
            camera.look_at(view[2])
            stream.set_focus(target)
            for _i in 10:
                await _frame("hold")
            var file := "stream-perf%s-exit-%d-%s.png" % ["" if _arg("--tag", "") == "" else "-" + _arg("--tag", ""), index, view[0]]
            await _shot(file)
            shots.append({"file": file, "view": view[0], "exit": exit.id, "destination": exit.destination, "placeName": exit.placeName,
                "position": [target.x, target.y, target.z], "settleMs": settle})
        here = target
    _write(shots)
    quit(0 if problems.is_empty() else 1)

func _shot(file: String) -> void:
    for _i in 3:
        await RenderingServer.frame_post_draw
    var image := root.get_texture().get_image()
    if image == null or image.save_png(out_dir.path_join(file)) != OK:
        problems.append("Screenshot failed: " + file)
    _last_usec = 0   # screenshot readback is not a streamed frame

func _summary(list: Array) -> Dictionary:
    if list.is_empty():
        return {}
    var ms := []
    for f in list:
        ms.append(float(f.ms))
    ms.sort()
    var total := 0.0
    for v in ms:
        total += v
    var pick := func(q: float) -> float: return ms[mini(ms.size() - 1, int(floor(q * ms.size())))]
    var over := func(limit: float) -> int: return ms.filter(func(v): return v > limit).size()
    var dc := 0.0
    var obj := 0.0
    var vmax := 0.0
    var dcmax := 0.0
    for f in list:
        dc += f.drawCalls
        obj += f.objects
        vmax = maxf(vmax, f.videoMemMB)
        dcmax = maxf(dcmax, f.drawCalls)
    return {"frames": ms.size(), "avgMs": total / ms.size(), "p50Ms": pick.call(0.5), "p95Ms": pick.call(0.95),
        "p99Ms": pick.call(0.99), "maxMs": ms[-1], "over16_7ms": over.call(16.7), "over33ms": over.call(33.3),
        "avgDrawCalls": dc / list.size(), "maxDrawCalls": dcmax, "avgObjects": obj / list.size(), "maxVideoMemMB": vmax}

func _write(shots: Array) -> void:
    var route := frames.filter(func(f): return f.phase == "route")
    var attach_frames := route.filter(func(f): return not f.attached.is_empty())
    var quiet := route.filter(func(f): return f.attached.is_empty())
    var hitches := []
    var quiet_summary := _summary(quiet)
    var limit: float = maxf(33.3, 2.0 * float(quiet_summary.get("p50Ms", 16.7)))
    for f in route:
        if float(f.ms) > limit:
            hitches.append({"ms": f.ms, "attached": f.attached, "attachMs": f.attachMs, "cells": f.cells, "camera": f.camera})
    var report := {
        "scope": "Standalone TerritoryStream prototype in a real rendered window, scripted camera; not the game client, no characters/UI/server. Engineering measurement, not visual acceptance.",
        "scene": scene_name, "measuredAt": Time.get_datetime_string_from_system(),
        "hardware": {"adapter": RenderingServer.get_video_adapter_name(), "vendor": RenderingServer.get_video_adapter_vendor(),
            "api": RenderingServer.get_video_adapter_api_version(), "renderer": ProjectSettings.get_setting("rendering/renderer/rendering_method"),
            "cpu": OS.get_processor_name(), "cpuThreads": OS.get_processor_count(),
            "window": [root.size.x, root.size.y], "renderedImage": [root.get_texture().get_width(), root.get_texture().get_height()], "vsync": "disabled", "maxFps": 0},
        "settings": {"loadRadius": stream.load_radius, "unloadRadius": stream.unload_radius, "cellSize": stream.manifest.cellSize,
            "maxTasks": stream.max_tasks, "frameBudgetUsec": stream.frame_budget_usec, "compressTextures": stream.compress_textures,
            "shadows": stream.cast_shadows, "bgFallbackOpaque": stream.bg_fallback_opaque, "speedMetersPerSecond": float(_arg("--speed", "10"))},
        "route": _summary(route), "routeFramesWithCellAttach": _summary(attach_frames), "routeFramesWithoutAttach": quiet_summary,
        "all": _summary(frames), "byPhase": {"initial": _summary(frames.filter(func(f): return f.phase == "initial")), "warm": _summary(frames.filter(func(f): return f.phase == "warm")), "settle": _summary(frames.filter(func(f): return f.phase == "settle")), "hold": _summary(frames.filter(func(f): return f.phase == "hold"))}, "hitchThresholdMs": limit, "hitches": hitches, "events": events, "screenshots": shots,
        "streamStats": stream.stats.duplicate(), "issues": stream.issues, "problems": problems,
        "frameSamples": frames.filter(func(f): return f.phase == "route").map(func(f): return [snappedf(f.ms, 0.01), f.drawCalls, f.objects, snappedf(f.videoMemMB, 0.1), f.cells, f.attached.size()])}
    report.streamStats.erase("attachedThisFrame")
    var tag := _arg("--tag", "")
    var file := FileAccess.open(out_dir.path_join("stream-perf%s.json" % ("" if tag == "" else "-" + tag)), FileAccess.WRITE)
    file.store_string(JSON.stringify(report, " "))
    file.close()
    print(JSON.stringify({"route": report.route, "hitches": hitches.size(), "initial": events[0], "adapter": report.hardware.adapter, "issues": stream.issues.size()}))
