extends SceneTree

# Rendered check of the seamless field (Western Thanalan 140 / w1f1) as a player meets it:
# Ul'dah spawn -> walk out of the 2377075 gate -> loading cover -> field arrival -> walk to a monster
# (drawn idle with its converted model and TC name) -> target it (fought in place, no page switch) ->
# walk across cell boundaries -> leave with the field UI button -> walk out again -> walk back through the
# field ExitRange 2369965. Records frames, hitches, cell attaches, memory, prediction and floor errors.
#   tools/perf/Run-TerritoryTownCheck.ps1 -Script TerritoryFieldCheck.gd -Label <label> -Port <port>
# Output: evidence/territories/w1f1/<label>/check.json + screenshots. Engineering + rendered evidence only;
# not human playtesting.

var main
var out_dir := ""
var problems: Array = []
var frames: Array = []
var phase := "boot"
var features: Array = []
var shots: Array = []
var memory: Array = []
var last_usec := 0
var routes: Dictionary = {}
var pages_seen: Dictionary = {}
var captured_actor: Dictionary = {}   # the player's real combat actor from the last field fight snapshot
var captured_tick := 0
var exit_territory := 140             # --exit-territory=141 takes the 141 exit (field w1f2) and looks at its monsters

func _initialize() -> void:
    call_deferred("_run")

func expect(condition: bool, label: String) -> bool:
    if not condition:
        problems.append(label)
        printerr(label)
    return condition

func _own_native() -> Vector3:
    if main.page == "town" and main.town != null and main.town.has_method("update"): return main.town_position + main.town.origin
    # _own_draw_position: the mount's feet while riding (the rider is reparented onto the mount's seat), else the actor's.
    if main.actors.has(main.character_id): return main._own_draw_position() + main.map_center
    return Vector3.ZERO

func frame() -> void:
    await process_frame
    var now := Time.get_ticks_usec()
    var ms := (now - last_usec) / 1000.0 if last_usec > 0 else 0.0
    last_usec = now
    var sample := {"t": now / 1000000.0, "ms": snappedf(ms, 0.01), "phase": phase, "page": main.page if main != null else ""}
    if main != null:
        pages_seen[phase + ":" + str(main.page)] = true
        var p := _own_native()
        sample["pos"] = [snappedf(p.x, 0.001), snappedf(p.y, 0.001), snappedf(p.z, 0.001)]
        var stream = main.dungeon_stream if main.page == "dungeon" else null
        if main.page == "town" and main.town != null and main.town.has_method("stream_stats"):
            var stats: Dictionary = main.town.stream_stats()
            sample["attachMs"] = snappedf(float(stats.get("attachMsecThisFrame", 0.0)), 0.01)
            sample["loading"] = main.town.loading
        elif stream != null and is_instance_valid(stream):
            sample["attachMs"] = snappedf(float(stream.stats.get("attachMsecThisFrame", 0.0)), 0.01)
            if not stream.stats.get("attachedThisFrame", []).is_empty(): sample["attached"] = stream.stats.attachedThisFrame.size()
            sample["cells"] = stream.loaded_cells().size()
            sample["loading"] = main.scene_cover.active
        if main.predictor.initialized: sample["predErr"] = snappedf(main.predictor.last_error, 0.001)
        var col = main.dungeon_collision
        if main.page == "dungeon" and col != null and col.is_ready() and not main.scene_cover.active and main.actors.has(main.character_id):
            var y: float = col.floor_below(p.x, p.y, p.z, 0.6, 3.0)
            if is_finite(y): sample["floorErr"] = snappedf(absf(p.y - y), 0.0001)
    frames.append(sample)
    if frames.size() % 60 == 0: _memory("frame")

func _memory(label: String) -> void:
    var entry := {"label": label, "t": Time.get_ticks_msec() / 1000.0, "phase": phase,
        "staticMB": snappedf(Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0, 0.1),
        "videoMB": snappedf(Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0, 0.1),
        "textureMB": snappedf(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED) / 1048576.0, 0.1),
        "bufferMB": snappedf(Performance.get_monitor(Performance.RENDER_BUFFER_MEM_USED) / 1048576.0, 0.1),
        "objects": Performance.get_monitor(Performance.OBJECT_COUNT)}
    var stream = main.dungeon_stream if main != null else null
    if stream != null and is_instance_valid(stream):
        entry["cellsAttached"] = stream.loaded_cells().size()
        entry["cellsUnloaded"] = int(stream.stats.get("cellsUnloaded", 0))
        entry["modelsLoaded"] = int(stream.stats.get("modelsLoaded", 0))
    memory.append(entry)

func frames_n(n: int) -> void:
    for i in n: await frame()

func wait_for(condition: Callable, seconds: float) -> bool:
    var end := Time.get_ticks_msec() + int(seconds * 1000)
    while not condition.call() and Time.get_ticks_msec() < end: await frame()
    return condition.call()

func photo(name: String) -> void:
    if DisplayServer.get_name() == "headless": return
    for i in 3: await frame()
    var resume := phase
    phase = "photo"
    await RenderingServer.frame_post_draw
    var path := out_dir + "/" + name + ".png"
    if expect(root.get_texture().get_image().save_png(path) == OK, "Screenshot " + name):
        shots.append({"file": name + ".png", "position": str(_own_native()), "page": main.page})
    await frame()
    phase = resume

func _phase(name: String) -> void:
    phase = name

func in_world() -> bool:
    return main.page == "dungeon" and main._in_world()

func world() -> Dictionary:
    return main.state.get("world") if main.state.get("world") is Dictionary else {}

func town_ready() -> bool:
    return main.page == "town" and main.town != null and not main.town.loading and main.predictor.initialized

# Town walking with Main's own town movement (input to the authority plus prediction).
func town_walk(points: Array, label: String) -> Dictionary:
    var town = main.town
    var rec := {"label": label, "ended": "route-end", "stuck": 0}
    var index := 1
    var started := Time.get_ticks_msec()
    var last_pos: Vector3 = main.town_position
    var last_progress := Time.get_ticks_msec()
    while index < points.size():
        if main.page != "town" or town.loading:
            rec.ended = "left-territory"
            break
        if Time.get_ticks_msec() - started > 180000:
            rec.ended = "timeout"
            break
        var target: Vector3 = Vector3(points[index][0], points[index][1], points[index][2]) - town.origin
        var flat := Vector2(target.x - main.town_position.x, target.z - main.town_position.z)
        if flat.length() < 0.1:
            index += 1
            continue
        var dt := clampf(main.get_process_delta_time(), 0.001, 0.1)
        var amount := minf(1.0, flat.length() / (maxf(main.local_speed, 1.0) * dt))
        main._move_in_town(flat.normalized() * amount, dt)
        if main.town_position.distance_to(last_pos) > 0.05:
            last_pos = main.town_position
            last_progress = Time.get_ticks_msec()
        elif Time.get_ticks_msec() - last_progress > 2000:
            rec.stuck += 1
            index += 1
            last_progress = Time.get_ticks_msec()
        await frame()
    if main.page == "town": main._move_in_town(Vector2.ZERO, 0.016)
    rec["seconds"] = (Time.get_ticks_msec() - started) / 1000.0
    return rec

# Walkable waypoints (native) on the loaded w1f1 collision from `from` to within `reach` (planar) of `goal`: A* over
# `step`-metre mover steps (the same CharacterMover port the server uses, so a found path is walkable there too).
# Engineering helper for the automated walker, not a navmesh; the search frame is tagged phase "pathing".
func field_path(from: Vector3, goal: Vector3, reach: float = 1.5, avoid: Array = [], step: float = 0.5, limit: int = 80000) -> Array:
    var col = main.dungeon_collision
    if col == null or not col.is_ready(): return []
    var saved := phase
    _phase("pathing")
    var key0 := Vector2i(0, 0)
    var parent := {key0: key0}
    var at := {key0: from}
    var cost := {key0: 0.0}
    var heap: Array = [[Vector2(goal.x - from.x, goal.z - from.z).length(), key0]]
    var closed := {}
    var found = null
    var dirs := [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(-1, -1)]
    while not heap.is_empty() and closed.size() < limit:
        var top: Array = _heap_pop(heap)
        var k: Vector2i = top[1]
        if closed.has(k): continue
        closed[k] = true
        var p: Vector3 = at[k]
        if Vector2(p.x - goal.x, p.z - goal.z).length() <= reach:
            found = k
            break
        for d in dirs:
            var n: Vector2i = k + d
            if closed.has(n): continue
            var want := from + Vector3(n.x * step, 0, n.y * step)
            # Each edge is walked in authority-tick moves (4.5 m/s / 60 ticks = 0.075 m), as the server moves; the
            # shared mover has step-length dependent dead stops on w1f1 slopes (docs/client-v31.md).
            if avoid.any(func(v): return Vector2(v.x - want.x, v.z - want.z).length() < 1.0): continue
            var q: Vector3 = p
            var dir := Vector2(want.x - p.x, want.z - p.z)
            var full := int(dir.length() / 0.075)
            dir = dir.normalized()
            for s_i in full: q = col.move(q, Vector3(dir.x * 0.075, 0, dir.y * 0.075))
            q = col.move(q, Vector3(want.x - q.x, 0, want.z - q.z))
            if Vector2(q.x - want.x, q.z - want.z).length() > 0.05: continue
            var g: float = cost[k] + step * (1.4142 if d.x != 0 and d.y != 0 else 1.0)
            if cost.has(n) and cost[n] <= g: continue
            cost[n] = g
            parent[n] = k
            at[n] = q
            _heap_push(heap, [g + Vector2(goal.x - q.x, goal.z - q.z).length(), n])
    var points := []
    if found != null:
        var k: Vector2i = found
        while true:
            points.push_front(at[k])
            if k == key0: break
            k = parent[k]
    path_log.append({"from": str(from), "goal": str(goal), "found": found != null, "expanded": closed.size(), "points": points.size()})
    _phase(saved)
    last_usec = 0
    return _thin(points)

var path_log: Array = []
var walk_samples: Array = []

func d_sent(flat: Vector2) -> Array:
    var d := flat.normalized()
    return [snappedf(d.x, 0.01), snappedf(d.y, 0.01)]

# What the authority says while the walker steers: its own position, motion, combat state and target.
func _sample_walk(label: String, sent: Array) -> void:
    var w := world()
    var me = w.get("self", {})
    var c = main.state.get("combat")
    walk_samples.append({"t": snappedf(Time.get_ticks_msec() / 1000.0, 0.01), "label": label, "sent": sent,
        "self": [snappedf(float(me.get("x", 0)), 0.01), snappedf(float(me.get("y", 0)), 0.01), snappedf(float(me.get("z", 0)), 0.01)] if me is Dictionary else [],
        "moving": me.get("moving") if me is Dictionary else null, "inputUntil": me.get("inputUntil") if me is Dictionary else null,
        "combatTick": w.get("combatTick"), "inCombat": w.get("inCombat"), "targetId": c.get("targetId") if c is Dictionary else null,
        "engaged": (c.get("enemies", []) as Array).size() if c is Dictionary and c.get("enemies") is Array else 0, "status": str(main.status.text)})

# Drop collinear waypoints (keeps every turn), so the walker steers along longer straight legs.
func _thin(points: Array) -> Array:
    if points.size() < 3: return points
    var out := [points[0]]
    for i in range(1, points.size() - 1):
        var a: Vector3 = out[-1]
        var b: Vector3 = points[i]
        var c: Vector3 = points[i + 1]
        var d1 := Vector2(b.x - a.x, b.z - a.z).normalized()
        var d2 := Vector2(c.x - b.x, c.z - b.z).normalized()
        if d1.dot(d2) < 0.999 or Vector2(b.x - a.x, b.z - a.z).length() > 8.0: out.append(b)
    out.append(points[-1])
    return out

func _heap_push(heap: Array, item: Array) -> void:
    heap.append(item)
    var i := heap.size() - 1
    while i > 0:
        var p := (i - 1) / 2
        if heap[p][0] <= heap[i][0]: break
        var t = heap[p]
        heap[p] = heap[i]
        heap[i] = t
        i = p

func _heap_pop(heap: Array) -> Array:
    var top: Array = heap[0]
    var last: Array = heap.pop_back()
    if heap.is_empty(): return top
    heap[0] = last
    var i := 0
    while true:
        var l := i * 2 + 1
        var r := l + 1
        var m := i
        if l < heap.size() and heap[l][0] < heap[m][0]: m = l
        if r < heap.size() and heap[r][0] < heap[m][0]: m = r
        if m == i: break
        var t = heap[m]
        heap[m] = heap[i]
        heap[i] = t
        i = m
    return top

# Authority position (native) for path starts; the drawn actor lags by the smoothing.
func _own_authority() -> Vector3:
    var s = world().get("self")
    if s is Dictionary and s.has("x"): return Vector3(float(s.x), float(s.y), float(s.z))
    return _own_native()

# Walk a found path leg by leg (0.25 m reach on turns). When the authority stops making progress (a mover
# dead-stop that depends on the step length, see docs/client-v31.md), back off at an angle for 0.4 s and re-plan
# from the authority's position, at most 6 times. The detours are counted in the record.
func field_route(target: Vector3, label: String, reach: float, seconds: float, stop_when: Callable = Callable()) -> Dictionary:
    var start := _own_authority()
    var rec := {"label": label, "ended": "no-path", "target": str(target), "start": str(start), "waypoints": 0, "metres": 0.0, "replans": 0, "snags": []}
    var started := Time.get_ticks_msec()
    var metres := 0.0
    var avoid: Array = []
    var path := field_path(start, target, maxf(reach, 1.0))
    rec.waypoints = path.size()
    while not path.is_empty():
        var i := 1
        rec.ended = "reached"
        while i < path.size():
            var last: bool = i == path.size() - 1
            var left := seconds - (Time.get_ticks_msec() - started) / 1000.0
            if left <= 0.0:
                rec.ended = "timeout"
                break
            var leg := await field_walk(path[i], label, 0.25 if not last else maxf(reach, 1.0), left, stop_when, 1.5)
            metres += float(leg.metres)
            rec.ended = leg.ended
            if leg.ended != "reached": break
            i += 1
        if rec.ended != "stuck" or rec.replans >= 6: break
        var here := _own_authority()
        rec.snags.append(str(here))
        rec.replans += 1
        var away := Vector2(target.x - here.x, target.z - here.z).normalized().rotated(PI * (0.6 if rec.replans % 2 == 1 else -0.6))
        var t0 := Time.get_ticks_msec()
        var k := 0
        while Time.get_ticks_msec() - t0 < 600 and in_world():
            if k % 3 == 0: main._send_move("move", {"x": away.x, "z": away.y})
            k += 1
            await frame()
        main._send_move("move", {"x": 0.0, "z": 0.0})
        await frames_n(6)
        avoid.append(here)
        path = field_path(_own_authority(), target, maxf(reach, 1.0), avoid)
    if rec.ended == "reached" and reach < 1.0:
        var leg := await field_walk(target, label, reach, maxf(seconds - (Time.get_ticks_msec() - started) / 1000.0, 1.0), stop_when)
        metres += float(leg.metres)
        rec.ended = leg.ended
    rec["end"] = str(_own_native())
    rec["metres"] = snappedf(metres, 0.1)
    rec["seconds"] = (Time.get_ticks_msec() - started) / 1000.0
    return rec

# Field walking with the ordinary combat move command (re-sent every 6 frames; Main predicts on the collision).
func field_walk(target: Vector3, label: String, reach: float, seconds: float, stop_when: Callable = Callable(), stuck_after: float = 3.0) -> Dictionary:
    var rec := {"label": label, "ended": "timeout", "target": str(target), "start": str(_own_native())}
    var started := Time.get_ticks_msec()
    var last_pos := _own_native()
    var last_progress := Time.get_ticks_msec()
    var k := 0
    var metres := 0.0
    while Time.get_ticks_msec() - started < int(seconds * 1000):
        if not in_world():
            rec.ended = "left-field"
            break
        if stop_when.is_valid() and stop_when.call():
            rec.ended = "event"
            break
        var here := _own_native()
        var flat := Vector2(target.x - here.x, target.z - here.z)
        if flat.length() < reach:
            rec.ended = "reached"
            break
        if k % 3 == 0:
            var d := flat.normalized()
            main._send_move("move", {"x": d.x, "z": d.y})
        if k % 30 == 0: _sample_walk(label, d_sent(flat))
        k += 1
        await frame()
        var now_pos := _own_native()
        metres += Vector2(now_pos.x - here.x, now_pos.z - here.z).length()
        if now_pos.distance_to(last_pos) > 0.05:
            last_pos = now_pos
            last_progress = Time.get_ticks_msec()
        elif Time.get_ticks_msec() - last_progress > int(stuck_after * 1000):
            rec.ended = "stuck"
            break
    if in_world(): main._send_move("move", {"x": 0.0, "z": 0.0})
    rec["end"] = str(_own_native())
    rec["metres"] = snappedf(metres, 0.1)
    rec["seconds"] = (Time.get_ticks_msec() - started) / 1000.0
    return rec

func _run() -> void:
    var args := OS.get_cmdline_user_args()
    var label := "field-client"
    for a in args:
        if a.begins_with("--label="): label = a.trim_prefix("--label=")
    DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
    main = load("res://Main.tscn").instantiate()
    root.add_child(main)
    main.automated_check = true
    main.api.base_url = args[0]
    out_dir = main.project_root + "/evidence/territories/w1f1/" + label
    DirAccess.make_dir_recursive_absolute(out_dir)
    routes["w1t1"] = JSON.parse_string(FileAccess.get_file_as_string(main.project_root + "/tests/client/data/w1t1-routes.json"))
    var login = await main.api.request("/api/session", {})
    main.api.token = login.token
    main.catalog = await main.api.request("/api/catalog")
    main.adventure = await main.api.request("/api/adventure")
    for skill in main.catalog.abilities: main.abilities[skill.id] = skill
    var job := "THM"
    var resume_token := ""
    var resume_character := ""
    var mount_run := false
    var npcs_run := OS.get_environment("FIELD_CHECK_NPCS") == "1"
    for a in args:
        if a.begins_with("--job="): job = a.trim_prefix("--job=")
        if a.begins_with("--token="): resume_token = a.trim_prefix("--token=")
        if a.begins_with("--character="): resume_character = a.trim_prefix("--character=")
        if a == "--mount": mount_run = true
        if a == "--npcs": npcs_run = true
        if a.begins_with("--exit-territory="): exit_territory = int(a.trim_prefix("--exit-territory="))
    _phase("enter")
    if resume_character.is_empty():
        await _creation_ui()
        await main._create_character("野外驗證", job)
    else:
        # Mount run: a career seeded by the driver (the mount quest is done) resumed from its session token.
        var again = await main.api.request("/api/session", {"resumeToken": resume_token})
        main.api.token = again.token
        await main._choose_character(resume_character)
    if not expect(await wait_for(town_ready, 60.0), "Town did not load"):
        await finish(label)
        return
    _memory("town-spawn")
    if npcs_run:
        await _npc_phase()
        await finish(label)
        return
    await _real_input("town")
    await _gate_and_field("gate", not mount_run and exit_territory == 140, mount_run)
    await finish(label)

# --- real input paths (Input.parse_input_event feeds the Input singleton, so Main's _movement_input and OrbitCamera
# see the same events a keyboard and mouse would send) ---
func _key(code: Key, down: bool) -> void:
    var event := InputEventKey.new()
    event.physical_keycode = code
    event.keycode = code
    event.pressed = down
    Input.parse_input_event(event)

func _mouse_button(index: MouseButton, down: bool, at: Vector2 = Vector2(720, 300)) -> void:
    var event := InputEventMouseButton.new()
    event.button_index = index
    event.pressed = down
    event.position = at
    event.global_position = at
    Input.parse_input_event(event)

func _mouse_move(relative: Vector2, at: Vector2) -> void:
    var event := InputEventMouseMotion.new()
    event.position = at
    event.global_position = at
    event.relative = relative
    event.button_mask = MOUSE_BUTTON_MASK_RIGHT
    Input.parse_input_event(event)

func _flat(v: Vector3) -> Vector2:
    return Vector2(v.x, v.z)

# Holds W for `seconds` with automated_check off; returns {dir, metres, expected, cosine}.
func _hold_w(seconds: float) -> Dictionary:
    var base: float = main._dungeon_base_yaw() if in_world() else 0.0
    var expected: Vector2 = main.orbit.to_world(Vector2(0, -1), base) if in_world() else main.orbit.to_world(Vector2(0, -1))
    var from := _flat(_own_native())
    _key(KEY_W, true)
    var end := Time.get_ticks_msec() + int(seconds * 1000)
    while Time.get_ticks_msec() < end: await frame()
    _key(KEY_W, false)
    await frames_n(20)
    var moved := _flat(_own_native()) - from
    var cosine := moved.normalized().dot(expected.normalized()) if moved.length() > 0.01 else -2.0
    return {"metres": snappedf(moved.length(), 0.01), "moved": [snappedf(moved.x, 0.01), snappedf(moved.y, 0.01)],
        "expected": [snappedf(expected.x, 0.001), snappedf(expected.y, 0.001)], "cosine": snappedf(cosine, 0.001)}

# WASD relative to the camera, right-drag orbit, wheel zoom, through real events, in town or in the field.
func _real_input(where: String) -> void:
    _phase("real-input-" + where)
    var was: bool = main.automated_check
    main.automated_check = false
    await frames_n(10)
    var rec := {"feature": "real input (%s): W, right-drag, wheel, W again" % where}
    var yaw0: float = main.orbit.yaw_delta
    rec["firstW"] = await _hold_w(1.2)
    var at := Vector2(720, 260)
    _mouse_button(MOUSE_BUTTON_RIGHT, true, at)
    await frame()
    for i in 6:
        _mouse_move(Vector2(-30, 0), at)
        await frame()
    _mouse_button(MOUSE_BUTTON_RIGHT, false, at)
    await frames_n(5)
    var yaw1: float = main.orbit.yaw_delta
    rec["yawBefore"] = snappedf(yaw0, 0.001)
    rec["yawAfterDrag"] = snappedf(yaw1, 0.001)
    rec["secondW"] = await _hold_w(1.2)
    var zoom0: float = main.orbit.zoom_target
    for i in 3: _mouse_button(MOUSE_BUTTON_WHEEL_UP, true)
    await frames_n(30)
    rec["zoomTargetBefore"] = snappedf(zoom0, 0.001)
    rec["zoomTargetAfter"] = snappedf(main.orbit.zoom_target, 0.001)
    rec["zoomShown"] = snappedf(main.orbit.zoom, 0.001)
    var first: Array = rec.firstW.moved
    var second: Array = rec.secondW.moved
    var turned := Vector2(first[0], first[1]).angle_to(Vector2(second[0], second[1]))
    rec["headingTurnedRad"] = snappedf(turned, 0.001)
    rec["ok"] = rec.firstW.cosine > 0.9 and rec.secondW.cosine > 0.9 and absf(yaw1 - yaw0) > 0.5 and absf(turned) > 0.5 \
        and main.orbit.zoom_target < zoom0 - 0.1 and rec.firstW.metres > 1.0 and rec.secondW.metres > 1.0
    features.append(rec)
    expect(rec.ok, "Real input in %s: %s" % [where, JSON.stringify(rec)])
    main.orbit.yaw_delta = 0.0
    main.orbit.zoom_target = 1.0
    main.automated_check = was
    if in_world(): main._send_move("move", {"x": 0.0, "z": 0.0})
    await frames_n(10)

# Creation UI: GLA is selectable (the selection is then reset to the job the run starts with).
func _creation_ui() -> void:
    main._show_create()
    await frames_n(10)
    var option: OptionButton = main.panel.get_node_or_null("StarterJob")
    var rec := {"feature": "creation UI lists GLA as a selectable starter job"}
    if option == null:
        rec["ok"] = false
    else:
        var index := -1
        var items: Array = []
        for i in option.item_count:
            items.append({"text": option.get_item_text(i), "id": str(option.get_item_metadata(i)), "disabled": option.is_item_disabled(i)})
            if str(option.get_item_metadata(i)) == "GLA": index = i
        rec["items"] = items
        rec["ok"] = index >= 0 and not option.is_item_disabled(index)
        if index >= 0:
            var ClientTestInput = preload("res://ClientTestInput.gd")
            var changed: bool = await ClientTestInput.select_option(main, option, index)
            rec["selectedByClick"] = changed
            await frames_n(30)
            rec["previewJob"] = main.preview_job
            rec["ok"] = rec.ok and main.preview_job == "GLA"
            await photo("creation-gla")
    features.append(rec)
    expect(rec.ok, "Creation UI: GLA not selectable")

func _exit_140() -> Dictionary:
    for exit in main.town.exits():
        if int(exit.territoryType) == exit_territory: return exit
    return {}

# Walk out of the 2377075 gate, then the field sequence. `full` runs monster, cells and both ways back.
func _gate_and_field(prefix: String, full: bool, mount: bool = false) -> void:
    var exit := _exit_140()
    if not expect(not exit.is_empty(), "No 140 exit in the town"): return
    _phase(prefix + "-walk")
    var points: Array = []
    for route in routes.w1t1.starts[0].routes:
        if str(route.exit) == str(exit.id): points = route.points
    if not expect(not points.is_empty(), "No route to the 140 exit"): return
    var rec := await town_walk(points, prefix + "-to-140")
    features.append({"feature": "walk out of the Ul'dah gate to 140", "ok": rec.ended == "left-territory", "walk": rec})
    await _arrive("arrival")
    if not in_world(): return
    if mount:
        await _mount_phase()
        return
    if exit_territory != 140:
        await _view_monsters()
        await _monster("plain")
        return
    if full:
        await _monster("assist")
        await _real_input("field")
        await _monster("touched")
        await _cells()
        await _leave_by_ui()
        await _ui_states()
        await _walk_back()

# Hand-over: page switch, cover, first frame without cover. Records the frame times of the whole hand-over.
func _arrive(name: String) -> void:
    _phase("handover-" + name)
    var t0 := Time.get_ticks_msec()
    var reached := await wait_for(func(): return in_world(), 30.0)
    if not expect(reached, "Field world page not shown after the 140 exit (page %s, location %s)" % [main.page, main.state.get("location")]): return
    var page_s := (Time.get_ticks_msec() - t0) / 1000.0
    var covered: bool = main.scene_cover.active
    await photo(name + "-cover")
    var ready := await wait_for(func(): return not main.scene_cover.active, 60.0)
    var cover_s := (Time.get_ticks_msec() - t0) / 1000.0
    expect(ready, "Loading cover still up after 60 s")
    _phase("field-" + name)
    await frames_n(60)
    _memory(name)
    await photo(name)
    var w := world()
    var music: Dictionary = main.native_music.territory_selection
    features.append({"feature": "field arrival (" + name + ")", "ok": ready and covered, "secondsToFieldPage": page_s, "secondsToCoverDown": cover_s,
        "coverShown": covered, "coverLog": main.scene_cover.load_log.duplicate(), "self": w.get("self", {}).duplicate(),
        "drawnNative": str(_own_native()), "streamStats": main.dungeon_stream.stats.duplicate() if main.dungeon_stream != null else {},
        "music": {"territoryMode": main.native_music.territory_mode, "bg": main.native_music.territory_bg, "selection": music, "serverMusic": w.get("music")},
        "visibleMonsters": w.get("monsters", []).size(), "drawnMonsters": main.encounter_view.entities.size()})
    var expected_bg := "w1f1" if exit_territory == 140 else "w1f2"
    expect(main.native_music.territory_mode and main.native_music.territory_bg == expected_bg, "Field music not in territory mode for " + expected_bg)
    var companions: Array = w.get("companions", []) if w.get("companions") is Array else []
    var drawn_companions: Array = companions.filter(func(c): return main.actors.has(str(c.get("id", ""))) and main.actors[str(c.get("id", ""))].visible)
    features[-1]["companions"] = companions.map(func(c): return {"id": c.get("id"), "jobId": c.get("jobId"), "drawn": main.actors.has(str(c.get("id", "")))})
    expect(companions.size() == 3 and drawn_companions.size() == 3, "%s: %d companions listed, %d drawn" % [name, companions.size(), drawn_companions.size()])
    var server_music = w.get("music")
    var server_range := str(server_music.get("rangeId", "")) if server_music is Dictionary else ""
    expect(str(music.get("rangeId", "")) == server_range, "%s: client music range '%s' differs from the authority's '%s' at %s" % [name, music.get("rangeId", ""), server_range, str(_own_authority())])
    var me := _own_authority()
    if main.native_music.territory_helper != null:
        var inside := {}
        for r in main.native_music.territory_helper.ranges:
            if r.zoneInOnly: inside[r.id] = main.native_music.territory_helper.contains(r, me)
        features[-1]["zoneInRangesContainAuthority"] = inside

# mode "assist": the camera is turned away (programmatically, not as user input) and left alone for > the grace time,
# so the fight camera assist must ease the target into view. mode "touched": the player touches the camera (a real
# wheel event) right before the fight, so the assist must stay out of it.
func _monster(mode: String = "plain") -> void:
    _phase("monster-approach-" + mode)
    var w := world()
    var me := _own_native()
    var best = null
    for m in w.get("monsters", []):
        if str(m.get("aggro", "")) != "passive" or int(m.get("health", 0)) <= 0: continue
        if best == null or Vector2(m.x - me.x, m.z - me.z).length() < Vector2(best.x - me.x, best.z - me.z).length(): best = m
    if not expect(best != null, "No passive monster visible near the arrival (%s)" % mode): return
    var id := str(best.id)
    var FightCameraAssist = preload("res://FightCameraAssist.gd")
    var walk := await field_walk(Vector3(best.x, best.y, best.z), "to-monster", 14.0, 30.0)
    await frames_n(30)
    var entity = main.encounter_view.entities.get(id)
    var plate := str(entity.get_node("Nameplate").text) if entity != null else ""
    var idle := {"feature": "idle monster drawn from state.world", "monsterId": id, "serverName": str(best.name), "bNpcNameId": best.bNpcNameId,
        "modelPath": best.modelPath, "variant": best.variant, "drawn": entity != null, "hasModel": entity != null and entity.get_node_or_null("Visual") != null,
        "nameplate": plate, "walk": walk}
    idle["ok"] = idle.drawn and idle.hasModel and plate.begins_with(str(best.name))
    features.append(idle)
    expect(idle.ok, "Idle monster %s not drawn with its model and TC name (%s)" % [id, plate])
    await photo("monster-idle-" + mode)
    var camera_rec := {"mode": mode}
    if mode != "plain":
        if mode == "assist":
            var idle_wait: int = main.camera_assist.GRACE_MS + 400 - (Time.get_ticks_msec() - int(main.orbit.last_user_input_ms))
            if idle_wait > 0: await wait_for(func(): return false, idle_wait / 1000.0)
        # Turn the camera so the target sits ~155 degrees off the view direction (yaw_delta changes the angle one to one).
        var seen = main.encounter_view.entities.get(id)
        var now_angle: float = FightCameraAssist.angle_to(main.camera, seen.global_position)
        main.orbit.yaw_delta = wrapf(main.orbit.yaw_delta + wrapf(now_angle - 2.7, -PI, PI), -PI, PI)
        if mode == "touched": _mouse_button(MOUSE_BUTTON_WHEEL_UP, true)
        await frames_n(60)
        camera_rec["yawDeltaBeforeFight"] = snappedf(main.orbit.yaw_delta, 0.001)
        var target_entity = main.encounter_view.entities.get(id)
        camera_rec["angleBeforeFight"] = snappedf(FightCameraAssist.angle_to(main.camera, target_entity.global_position), 0.001) if target_entity != null else null
        camera_rec["cameraIdleMsAtTarget"] = Time.get_ticks_msec() - int(main.orbit.last_user_input_ms)
        await photo("camera-before-fight-" + mode)
    var assist_events_from: int = main.camera_assist.events.size()
    _phase("monster-fight-" + mode)
    var pages_before: String = main.page
    main._command("target", {"targetId": id})
    var angle_min := 99.0
    var angle_last := 0.0
    var angle_samples := 0
    var mid_taken := false
    var engaged_seen := false
    var started := Time.get_ticks_msec()
    var enemy_events := {}
    var all_events := {}
    var page_changes := 0
    var last_page: String = main.page
    while Time.get_ticks_msec() - started < 40000:
        await frame()
        if main.page != last_page:
            page_changes += 1
            last_page = main.page
        var ww := world()
        if bool(ww.get("inCombat", false)): engaged_seen = true
        var cs = main.state.get("combat")
        if cs is Dictionary:
            for own in cs.get("actors", []):
                if str(own.get("id", "")) == main.character_id and own.get("abilities") is Dictionary:
                    captured_actor = own.duplicate(true)
                    captured_tick = int(cs.get("tick", 0))
        if cs is Dictionary and cs.get("events") is Array:
            for ev in cs.events:
                var ek := "%s/%s/%s/%s" % [ev.get("kind"), ev.get("tick"), ev.get("actorId"), ev.get("abilityId")]
                if not all_events.has(ek): all_events[ek] = {"kind": ev.get("kind"), "tick": ev.get("tick"), "actorId": ev.get("actorId"), "abilityId": ev.get("abilityId"), "targetId": ev.get("targetId"), "ms": Time.get_ticks_msec() - started}
                if str(ev.get("kind", "")).begins_with("enemy-"):
                    enemy_events["%s/%s/%s" % [ev.get("kind"), ev.get("tick"), ev.get("actorId")]] = {"kind": ev.get("kind"), "tick": ev.get("tick"), "actorId": ev.get("actorId"), "abilityId": ev.get("abilityId")}
        if engaged_seen and mode != "plain":
            var shown = main.encounter_view.entities.get(id)
            if shown != null:
                angle_last = FightCameraAssist.angle_to(main.camera, shown.global_position)
                angle_min = minf(angle_min, absf(angle_last))
                angle_samples += 1
        if engaged_seen and not mid_taken and Time.get_ticks_msec() - started > 3200:
            mid_taken = true
            await photo("monster-fight-" + mode)
        if ww.get("recentKills", []).any(func(k): return str(k.monsterId) == id): break
    var killed: bool = world().get("recentKills", []).any(func(k): return str(k.monsterId) == id)
    await frames_n(90)
    await photo("monster-after-" + mode)
    var clips: Array = []
    for e in main.encounter_view.animation_events:
        if str(e.enemyId) == id: clips.append(str(e.clip))
    var binding: Dictionary = main.encounter_view.lookup.get(preload("res://EncounterView.gd").model_key(str(best.modelPath), int(best.variant)), {}).get("animations", {})
    var fight := {"feature": "fight in place (no page switch)", "monsterId": id, "engaged": engaged_seen, "killed": killed,
        "pageBefore": pages_before, "pageChanges": page_changes, "seconds": (Time.get_ticks_msec() - started) / 1000.0,
        "clipsPlayed": clips, "clipsAvailable": binding, "enemyEvents": enemy_events.values(), "eventOrder": all_events.values(), "fightMonsterAggro": str(best.get("aggro","")), "events": main.spell_effects.presentation_evidence() if main.spell_effects.has_method("presentation_evidence") else {}}
    fight["ok"] = engaged_seen and killed and page_changes == 0
    if mode != "plain":
        camera_rec["angleMinAbsInFight"] = snappedf(angle_min, 0.001)
        camera_rec["angleLastInFight"] = snappedf(angle_last, 0.001)
        camera_rec["samples"] = angle_samples
        camera_rec["assistEvents"] = main.camera_assist.events.slice(assist_events_from)
        var before = camera_rec.get("angleBeforeFight")
        var fight_start = camera_rec.assistEvents.filter(func(e): return e.event == "fight-start")
        var assisted: bool = not fight_start.is_empty() and bool(fight_start[0].assist)
        camera_rec["assisted"] = assisted
        if mode == "assist":
            # The target was behind the camera; the assist must have eased it into the cone (or it was killed first).
            camera_rec["ok"] = before != null and absf(before) > 1.5 and assisted and angle_min < deg_to_rad(30.0)
        else:
            # The player touched the camera: no assist, and the target stays where it was (no snap).
            camera_rec["yawDeltaAfterFight"] = snappedf(main.orbit.yaw_delta, 0.001)
            camera_rec["ok"] = before != null and absf(before) > 1.5 and not assisted and absf(main.orbit.yaw_delta - camera_rec.yawDeltaBeforeFight) < 0.01
        fight["camera"] = camera_rec
        fight["ok"] = fight.ok and camera_rec.ok
    features.append(fight)
    expect(fight.ok, "Field fight: engaged %s killed %s page changes %d" % [engaged_seen, killed, page_changes])

# Walk ~120 m south-west across the x = 384 and z = 128 boundaries of the 128 m cells along the authority's own
# trail of field-client-t3 (it walked (437, 156) -> (350, 101) without stopping; not guaranteed to repeat), and
# record attaches and memory. The 420 m unload radius cannot be reached by this walk.
const CELL_ROUTE := [[437.0, 93.9, 156.2], [422.3, 93.2, 151.3], [403.5, 85.4, 142.2], [386.7, 84.8, 131.5], [372.1, 82.4, 120.2],
    [360.1, 82.1, 109.2], [350.4, 81.4, 100.7]]

func _cells() -> void:
    _phase("cells")
    _memory("cells-start")
    var me := _own_native()
    var cell_before: Array = main.dungeon_stream.loaded_cells().duplicate() if main.dungeon_stream != null else []
    var legs: Array = []
    for point in CELL_ROUTE:
        var leg := await field_route(Vector3(point[0], point[1], point[2]), "cells-%d-%d" % [point[0], point[2]], 2.0, 60.0)
        legs.append({"to": point, "ended": leg.ended, "end": leg.get("end", ""), "seconds": leg.get("seconds", 0.0), "waypoints": leg.waypoints, "replans": leg.replans, "snags": leg.snags})
        if leg.ended != "reached": break
    await frames_n(30)
    _memory("cells-end")
    await photo("cells-end")
    var cell_after: Array = main.dungeon_stream.loaded_cells().duplicate() if main.dungeon_stream != null else []
    var end := _own_native()
    var crossed := int(floor(me.x / 128.0)) != int(floor(end.x / 128.0)) or int(floor(me.z / 128.0)) != int(floor(end.z / 128.0))
    features.append({"feature": "walk across cell boundaries", "ok": crossed and legs.all(func(l): return l.ended == "reached"), "legs": legs,
        "start": str(me), "end": str(end), "cellsBefore": cell_before.size(), "cellsAfter": cell_after.size(),
        "newCells": cell_after.filter(func(c): return not cell_before.has(c)), "droppedCells": cell_before.filter(func(c): return not cell_after.has(c)),
        "unloaded": int(main.dungeon_stream.stats.get("cellsUnloaded", 0)) if main.dungeon_stream != null else -1})
    expect(features[-1].ok, "Cell-boundary walk failed: " + JSON.stringify(legs.filter(func(l): return l.ended != "reached")))
    # Let a fight that started on the way finish before leaving (the authority refuses to leave in combat).
    await wait_for(func(): return not bool(world().get("inCombat", false)), 40.0)

func _leave_by_ui() -> void:
    _phase("leave-ui")
    var button = main.settle_button
    var shown: bool = button != null and is_instance_valid(button) and button.visible
    expect(shown, "Field leave button not visible")
    await photo("leave-ui-before")
    var t0 := Time.get_ticks_msec()
    var button_text: String = str(button.text) if shown else ""
    if shown: button.pressed.emit()
    var back := await wait_for(town_ready, 60.0)
    var t = main.state.get("territory")
    features.append({"feature": "leave by the field UI button", "ok": back, "buttonText": button_text, "seconds": (Time.get_ticks_msec() - t0) / 1000.0,
        "townSelf": t.get("self", {}).duplicate() if t is Dictionary else {}, "townTerritory": t.get("territoryId") if t is Dictionary else null})
    expect(back, "Leaving by the UI did not return to town")
    _memory("town-after-ui")
    await photo("back-town-ui")

# From the return PopRange, out through the gate again, then back on foot through the field ExitRange 2369965.
func _walk_back() -> void:
    _phase("walk-back")
    var exit := _exit_140()
    var start: Vector3 = main.town_position
    var goal: Vector3 = Vector3(exit.centre.x, exit.centre.y, exit.centre.z) - main.town.origin
    var path: Array = main.town.path_to(start, goal, 1.0, 40.0)
    var points: Array = [[start.x + main.town.origin.x, start.y + main.town.origin.y, start.z + main.town.origin.z]]
    for p in path: points.append([p.x + main.town.origin.x, p.y + main.town.origin.y, p.z + main.town.origin.z])
    points.append([exit.centre.x, exit.centre.y, exit.centre.z])
    var rec := await town_walk(points, "again-to-140")
    await _arrive("arrival-2")
    if not in_world(): return
    var field_exit = null
    for e in world().get("exits", []):
        if int(e.get("destinationTerritoryId", 0)) == 130: field_exit = e
    if not expect(field_exit != null, "No field exit to 130"): return
    _phase("walk-back-exit")
    var centre := Vector3(field_exit.centre.x, field_exit.centre.y, field_exit.centre.z)
    var walk := await field_route(centre, "to-field-exit", 0.3, 60.0, func(): return main.page == "town" or str(main.state.get("location", "")) == "town")
    var back := await wait_for(town_ready, 60.0)
    var t = main.state.get("territory")
    features.append({"feature": "walk back through the field exit", "ok": back, "gateWalk": rec, "fieldWalk": walk, "exit": field_exit,
        "townSelf": t.get("self", {}).duplicate() if t is Dictionary else {}})
    expect(back, "Walking through the field exit did not return to town (%s)" % walk.ended)
    _memory("town-after-walk")
    await photo("back-town-walk")

# Fixed-state captures of the no-chore UI on the real Main widgets (town page, state stream paused so the next
# snapshot does not redraw them): the job HUD with the player's real combat actor from the last field fight (its own
# resources, abilities) plus fixed cue fields, and the choice drawer on a fixed offer. Fixed data is labelled as such.
func _ui_states() -> void:
    _phase("ui-states")
    var rec := {"feature": "no-chore UI on fixed states (job HUD cues, choice drawer)", "fixedData": true}
    main.stream.set_process(false)
    main.polling = true   # Main._poll returns at once: no snapshot redraws the fixed widgets
    await frames_n(5)
    var tick := captured_tick if captured_tick > 0 else 1000
    var actor := captured_actor.duplicate(true)
    rec["capturedActorJob"] = actor.get("jobId")
    rec["capturedResources"] = actor.get("resources")
    rec["capturedEffectStatuses"] = actor.get("effectStatuses")
    if actor.is_empty():
        rec["gap"] = "no combat actor captured from the field fight"
    else:
        var combo_last := ""
        for id in actor.get("abilities", {}):
            for other in actor.abilities:
                if str(main.abilities.get(other, {}).get("gameplay", {}).get("comboAfter", "")) == str(id): combo_last = str(id)
        if actor.get("effectStatuses") is Array and actor.effectStatuses.is_empty() and not main.job_hud.status_icons.is_empty():
            actor["effectStatuses"] = [{"id": "check.fixed", "name": "固定驗證狀態", "sourceStatusId": main.job_hud.status_icons.keys()[0], "stacks": 2, "targetId": "", "expiresAt": tick + 900}]
        if combo_last != "":
            actor["comboLast"] = combo_last
            actor["comboUntil"] = tick + 780
        # The field combat actor of a level-1 character has no gauge, off-GCD ability or combo: fixed WAR data stands in
        # (beast gauge from data/jobs/curated/war.kit.json, a combo pair and an oGCD from the catalog), labelled fixed.
        if combo_last == "" or str(actor.get("jobId")) == "GLA":
            var follower := ""
            var ogcd := ""
            for id in main.abilities:
                var gameplay: Dictionary = main.abilities[id].get("gameplay", {})
                if follower == "" and str(gameplay.get("comboAfter", "")).begins_with("mrd.") and main.abilities.has(str(gameplay.comboAfter)): follower = str(id)
                if ogcd == "" and bool(gameplay.get("ogcd", false)) and str(id).begins_with("mrd."): ogcd = str(id)
            if follower != "":
                combo_last = str(main.abilities[follower].gameplay.comboAfter)
                actor["jobId"] = "WAR"
                actor["abilities"] = {follower: 1, combo_last: 1}
                if ogcd != "": actor.abilities[ogcd] = 1
                actor["resources"] = {"mana": {"value": 10000, "maximum": 10000}, "beastGauge": {"value": 60, "maximum": 100}}
                actor["comboLast"] = combo_last
                actor["comboUntil"] = tick + 780
                rec["fixedJobStandIn"] = {"jobId": "WAR", "follower": follower, "comboLast": combo_last, "ogcd": ogcd}
        actor["animationLockUntil"] = tick + 40
        actor["nextCastAt"] = tick + 150
        rec["fixedCueFields"] = {"comboLast": combo_last, "animationLockUntil": "tick+40", "nextCastAt": "tick+150", "tick": tick}
        main.job_hud.update_actor(actor, tick, 1, "野外驗證", str(actor.get("jobId")))
        main.job_hud.show()
        await frames_n(10)
        var cues = main.job_hud.cues
        rec["hudLocked"] = {"weaveText": cues.weave.text, "weaveVisible": cues.weave.visible, "comboText": cues.combo.text, "comboVisible": cues.combo.visible,
            "gaugeRows": cues.rows.keys(), "effects": cues.effect_views.map(func(v): return v.label.text), "gaps": cues.gaps}
        await photo("hud-locked")
        actor["animationLockUntil"] = tick - 5
        main.job_hud.update_actor(actor, tick, 1, "野外驗證", str(actor.get("jobId")))
        await frames_n(10)
        rec["hudOpen"] = {"weaveText": cues.weave.text, "weaveVisible": cues.weave.visible}
        await photo("hud-weave-open")
        main.job_hud.hide()
    # Choice drawer on a fixed offer.
    var ids: Array = ["thm.fire", "thm.blizzard_ii", "thm.thunder"].filter(func(id): return main.abilities.has(id))
    var sent: Array = []
    for connection in main.upgrades.command_requested.get_connections(): main.upgrades.command_requested.disconnect(connection.callable)
    for connection in main.upgrades.auto_pick_toggled.get_connections(): main.upgrades.auto_pick_toggled.disconnect(connection.callable)
    main.upgrades.command_requested.connect(func(kind, args): sent.append({"kind": kind, "args": args, "ms": Time.get_ticks_msec()}))
    main.upgrades.auto_pick_toggled.connect(func(enabled): sent.append({"kind": "auto-pick-toggled", "enabled": enabled}))
    var options: Array = ids.map(func(id): return {"abilityId": id, "replacementRequired": false})
    var run := {"level": 3, "rerollsRemaining": 1, "offers": {"id": "fixed-1", "options": options, "hasRerollAlternatives": true}, "abilities": {}}
    main.upgrades.set_auto_pick(true)
    main.upgrades.set_offer(run)
    main.upgrades.show()
    await frames_n(20)
    var drawer := {"compactBlocksPlay": main.upgrades.blocks_play(), "countdown": main.upgrades.countdown_label.text if main.upgrades.countdown_label != null else "",
        "quickButtons": main.upgrades.quick_row.get_children().map(func(b): return b.text) if main.upgrades.quick_row != null else [], "size": [main.upgrades.size.x, main.upgrades.size.y]}
    await photo("choice-compact")
    _key(KEY_2, true)
    _key(KEY_2, false)
    await frames_n(5)
    drawer["keyTwoSent"] = sent.filter(func(c): return c.kind == "select").map(func(c): return c.args)
    drawer["keyTwoExpected"] = ids[1] if ids.size() > 1 else ""
    # Countdown: a new offer, left alone, resolves once after 8 s.
    sent.clear()
    run.offers.id = "fixed-2"
    main.upgrades.set_offer(run)
    var t0 := Time.get_ticks_msec()
    await wait_for(func(): return sent.any(func(c): return c.kind == "resolve-choices"), 12.0)
    drawer["resolveAfterSeconds"] = snappedf((Time.get_ticks_msec() - t0) / 1000.0, 0.1)
    await frames_n(30)
    drawer["resolveCommands"] = sent.filter(func(c): return c.kind == "resolve-choices").map(func(c): return c.args)
    # Expanding the drawer blocks play and pauses the countdown; the toggle emits auto-pick off.
    run.offers.id = "fixed-3"
    main.upgrades.set_offer(run)
    await frames_n(10)
    var fold = main.upgrades.find_child("FoldChoices", true, false)
    var ClientTestInput = preload("res://ClientTestInput.gd")
    if fold != null: await ClientTestInput.click(main, fold)
    await frames_n(20)
    drawer["expandedBlocksPlay"] = main.upgrades.blocks_play()
    drawer["expandedCountdown"] = main.upgrades.countdown_label.text if main.upgrades.countdown_label != null else ""
    await photo("choice-expanded")
    var toggle = main.upgrades.find_child("AutoPickToggle", true, false)
    sent.clear()
    if toggle != null: await ClientTestInput.click(main, toggle)
    drawer["toggleEmitted"] = sent.filter(func(c): return c.kind == "auto-pick-toggled")
    # Auto-pick off (career setting): the cards open by default and nothing is chosen for the player.
    main.upgrades.set_auto_pick(false)
    run.offers.id = "fixed-4"
    main.upgrades.set_offer(run)
    await frames_n(20)
    drawer["manualBlocksPlay"] = main.upgrades.blocks_play()
    drawer["manualHasCountdown"] = main.upgrades.countdown_label != null
    await photo("choice-manual")
    rec["drawer"] = drawer
    rec["ok"] = actor.is_empty() == false and drawer.keyTwoSent.size() == 1 and drawer.keyTwoSent[0].get("abilityId") == drawer.keyTwoExpected \
        and not drawer.compactBlocksPlay and drawer.resolveCommands.size() == 1 and drawer.expandedBlocksPlay and not drawer.toggleEmitted.is_empty() \
        and drawer.manualBlocksPlay and not drawer.manualHasCountdown
    features.append(rec)
    expect(rec.ok, "UI states: " + JSON.stringify(drawer))
    main.upgrades.set_auto_pick(true)
    main.upgrades.signature = ""
    main.upgrades.hide()
    main.stream.set_process(true)
    main.polling = false

# Field other than w1f1: every monster the authority lists is drawn with its converted model (or, for the placeholder
# models m0153 and m0020, with the mesh hidden and the name plate kept); the nearest one is approached for a close look.
func _view_monsters() -> void:
    _phase("view-monsters")
    await frames_n(60)
    var w := world()
    var rows: Array = []
    var drawn := 0
    var with_model := 0
    var without_model: Array = []
    var hidden: Array = []
    for m in w.get("monsters", []):
        var entity = main.encounter_view.entities.get(str(m.id))
        var visual = entity.get_node_or_null("Visual") if entity != null else null
        var plate := str(entity.get_node("Nameplate").text) if entity != null else ""
        if entity != null: drawn += 1
        if visual != null and visual.visible: with_model += 1
        elif visual != null: hidden.append(str(m.modelPath).get_slice("/", 2))
        else: without_model.append({"id": m.id, "name": m.name, "modelPath": m.modelPath, "variant": m.variant})
        rows.append({"id": m.id, "name": m.name, "bNpcNameId": m.bNpcNameId, "modelPath": m.modelPath, "variant": m.variant, "drawn": entity != null,
            "meshShown": visual != null and visual.visible, "nameplate": plate.get_slice("
", 0)})
    var fixed_rows: Array = []
    if rows.is_empty() or OS.get_environment("FIELD_CHECK_FIXED") == "1":   # env switch: also draw the fixed rows beside the authority's
        # The authority lists no monster for this field (no spawns.json for it yet, see docs/client-v31.md): every converted
        # model of the territory's cache (+ the two placeholder models of w1f3) is added as a FIXED idle row ahead of the
        # player through Main.test_monster_rows, to see the client lookup and drawing. Fixed data, not authority data.
        var keys: Array = []
        var cache: String = main.project_root + "/state/conversion-cache/territory-monsters/"
        var own = JSON.parse_string(FileAccess.get_file_as_string(cache + ("w1f2" if exit_territory == 141 else "w1f1") + "/enemies.json"))
        keys.append_array(own.keys())
        var other = JSON.parse_string(FileAccess.get_file_as_string(cache + "w1f3/enemies.json"))
        for key in other.keys():
            if (key.contains("/m0153/") or key.contains("/m0020/")) and not keys.has(key): keys.append(key)
        var forward: Vector3 = -main.camera.global_transform.basis.z
        forward.y = 0.0
        forward = forward.normalized()
        var side := forward.cross(Vector3.UP)
        var origin: Vector3 = main._own_draw_position()
        var index := 0
        for key in keys:
            var path: String = key.get_slice("@v", 0)
            var variant := int(key.get_slice("@v", 1)) if key.contains("@v") else 1
            var at: Vector3 = origin + forward * (9.0 + float(index / 6) * 4.5) + side * (float(index % 6 - 3) * 4.0)
            fixed_rows.append({"id": "fixed." + str(index), "name": "固定列 " + path.get_slice("/", 2), "health": 95, "maxHealth": 95,
                "position": {"x": at.x, "y": origin.y, "z": at.z}, "facing": PI, "nativeModelPath": path, "nativeMaterialVariant": variant,
                "modelScale": 1.0, "targetable": false, "listed": false, "telegraph": null})
            index += 1
        main.test_monster_rows = fixed_rows
        await frames_n(90)
        for row in fixed_rows:
            var entity = main.encounter_view.entities.get(str(row.id))
            var visual = entity.get_node_or_null("Visual") if entity != null else null
            if entity != null: drawn += 1
            if visual != null and visual.visible: with_model += 1
            elif visual != null: hidden.append(str(row.nativeModelPath).get_slice("/", 2))
            else: without_model.append({"id": row.id, "modelPath": row.nativeModelPath, "variant": row.nativeMaterialVariant})
    var isolated: Array = []
    if OS.get_environment("FIELD_CHECK_ISOLATE") == "1" and not fixed_rows.is_empty():
        # One fixed row at a time, 7 m ahead: near-black pixel fraction of the model's own screen box (pure black < 0.02).
        var all_rows := fixed_rows.duplicate()
        for row in all_rows:
            var single: Dictionary = row.duplicate(true)
            var forward2: Vector3 = -main.camera.global_transform.basis.z
            forward2.y = 0.0
            var base: Vector3 = main._own_draw_position() + forward2.normalized() * 7.0
            single.position = {"x": base.x, "y": main._own_draw_position().y, "z": base.z}
            main.test_monster_rows = [single]
            await frames_n(45)
            var entity = main.encounter_view.entities.get(str(single.id))
            if entity == null or entity.get_node_or_null("Visual") == null or not entity.get_node("Visual").visible:
                isolated.append({"modelPath": single.nativeModelPath, "variant": single.nativeMaterialVariant, "meshShown": false})
                continue
            var shot2: Image = root.get_texture().get_image()
            var centre: Vector2 = main.camera.unproject_position(entity.global_position + Vector3.UP * 1.0)
            var dark := 0
            var seen := 0
            for dy in range(-120, 120, 3):
                for dx in range(-120, 120, 3):
                    var px := int(centre.x) + dx
                    var py := int(centre.y) + dy
                    if px < 0 or py < 0 or px >= shot2.get_width() or py >= shot2.get_height(): continue
                    var col := shot2.get_pixel(px, py)
                    seen += 1
                    if col.r < 0.02 and col.g < 0.02 and col.b < 0.02: dark += 1
            isolated.append({"modelPath": single.nativeModelPath, "variant": single.nativeMaterialVariant, "meshShown": true, "pureBlackFraction": snappedf(float(dark) / maxf(1.0, float(seen)), 0.001)})
            if dark > seen / 25: await photo("isolated-" + str(single.nativeModelPath).get_slice("/", 2) + "-v" + str(single.nativeMaterialVariant))
        main.test_monster_rows = fixed_rows
        await frames_n(60)
    await photo("field-monsters-arrival")
    # Black-silhouette finder: near-black pixel fraction in a 140 x 140 px box around each fixed row's body (screen space).
    var black_rows: Array = []
    if not fixed_rows.is_empty():
        var shot: Image = root.get_texture().get_image()
        for row in fixed_rows:
            var entity = main.encounter_view.entities.get(str(row.id))
            if entity == null or not entity.visible: continue
            var at: Vector3 = entity.global_position + Vector3.UP * 1.2
            if main.camera.is_position_behind(at): continue
            var screen: Vector2 = main.camera.unproject_position(at)
            var black := 0
            var total := 0
            for dy in range(-70, 70, 4):
                for dx in range(-70, 70, 4):
                    var x := int(screen.x) + dx
                    var y := int(screen.y) + dy
                    if x < 0 or y < 0 or x >= shot.get_width() or y >= shot.get_height(): continue
                    var c := shot.get_pixel(x, y)
                    total += 1
                    if c.r < 0.03 and c.g < 0.03 and c.b < 0.03: black += 1
            black_rows.append({"modelPath": row.nativeModelPath, "variant": row.nativeMaterialVariant, "screen": [int(screen.x), int(screen.y)], "blackFraction": snappedf(float(black) / maxf(1.0, float(total)), 0.001), "meshShown": entity.get_node("Visual").visible if entity.get_node_or_null("Visual") != null else false})
        black_rows.sort_custom(func(a, b): return a.blackFraction > b.blackFraction)
    var me := _own_native()
    var best = null
    for m in w.get("monsters", []):
        var entity = main.encounter_view.entities.get(str(m.id))
        var visual = entity.get_node_or_null("Visual") if entity != null else null
        if visual == null or not visual.visible: continue
        if best == null or Vector2(m.x - me.x, m.z - me.z).length() < Vector2(best.x - me.x, best.z - me.z).length(): best = m
    var walk := {}
    if best != null:
        walk = await field_walk(Vector3(best.x, best.y, best.z), "to-nearest-monster", 10.0, 25.0)
        await frames_n(40)
        await photo("field-monsters-close")
    features.append({"feature": "field %d monsters drawn from the territory-monsters cache" % exit_territory, "ok": drawn > 0 and with_model > 0,
        "listed": rows.size(), "fixedRowsAdded": fixed_rows.size(), "drawn": drawn, "meshShown": with_model, "withoutModel": without_model, "placeholderHidden": hidden,
        "placeholderCounters": main.encounter_view.placeholder_hidden.duplicate(), "blackFinder": black_rows.slice(0, 8), "isolated": isolated, "monsters": rows, "walk": walk})
    expect(drawn > 0 and with_model > 0, "Field %d: %d listed, %d drawn, %d with a mesh" % [exit_territory, rows.size(), drawn, with_model])

# --- standing NPCs and quest scenes (town w1t1). The talk goes through Main.talk_hook, a LOCAL hook that plays quest 66130's
# scene files: the authority's talk command does not exist yet. The key F and the window buttons are real input events. ---
const NPC_WYMOND := 2360548
const NPC_MOMODI := 3146810
var other_godot_at_start := -1

func _godot_count() -> int:
    var out: Array = []
    OS.execute("tasklist", ["/FI", "IMAGENAME eq Godot_v4.7.2-stable_win64_console.exe", "/NH"], out)
    var n := 0
    for line in str(out[0] if not out.is_empty() else "").split("\n"):
        if line.contains("Godot_v4.7.2"): n += 1
    return n

func _walk_to_npc(instance: int, label: String) -> Dictionary:
    await wait_for(func(): return main.npcs.bg == "w1t1" and main.npcs.by_instance.has(instance), 30.0)
    var p: Dictionary = main.npcs.placement_for(instance)
    if p.is_empty(): return {"ended": "no placement"}
    var goal: Vector3 = Vector3(float(p.position[0]), float(p.position[1]), float(p.position[2])) - main.town.origin
    var start: Vector3 = main.town_position
    var path: Array = main.town.path_to(start, goal, 2.3, 220.0)
    var points: Array = [[start.x + main.town.origin.x, start.y + main.town.origin.y, start.z + main.town.origin.z]]
    for q in path: points.append([q.x + main.town.origin.x, q.y + main.town.origin.y, q.z + main.town.origin.z])
    _phase("npc-walk-" + label)
    var rec: Dictionary = await town_walk(points, label)
    rec["pathPoints"] = path.size()
    rec["endDistanceToNpc"] = snappedf(Vector2(main.town_position.x + main.town.origin.x - float(p.position[0]), main.town_position.z + main.town.origin.z - float(p.position[2])).length(), 0.01)
    return rec

func _face_camera_to(instance: int) -> void:
    var FightCameraAssist = preload("res://FightCameraAssist.gd")
    for i in 3:
        var node = main.npcs.node_for(instance)
        if node == null: return
        main.orbit.yaw_delta = wrapf(main.orbit.yaw_delta + FightCameraAssist.angle_to(main.camera, node.global_position), -PI, PI)
        await frames_n(30)

# Presses F next to an NPC and drives the scene with real key presses and clicks, photographing each kind of window.
func _drive_scene(tag: String) -> Dictionary:
    var window = main.scene_window
    window.time_scale = 10.0
    var rec := {"tag": tag, "photos": []}
    _key(KEY_F, true)
    _key(KEY_F, false)
    var started := await wait_for(func(): return main.scene_interpreter.running, 6.0)
    rec["startedByKeyF"] = started
    if not started: return rec
    var last_text := ""
    var t0 := Time.get_ticks_msec()
    var ClientTestInput = preload("res://ClientTestInput.gd")
    var line_photos := 0
    var asks := 0
    var sub_photos := 0
    while main.scene_interpreter.running and Time.get_ticks_msec() - t0 < 150000:
        await frame()
        if window.waiting_choice:
            asks += 1
            if asks > 8:
                rec["askLoop"] = true
                window.chosen.emit(0)
                continue
            var name := "%s-ask-%d" % [tag, asks]
            rec["askDebug"] = {"windowVisible": window.window.visible, "inTree": window.window.is_visible_in_tree(), "rect": str(window.window.get_global_rect()), "parent": str(window.get_parent().name), "answers": window.choice_box.get_child_count()}
            await photo(name)
            rec.photos.append({"file": name, "kind": "choice", "text": window.text_label.text, "title": window.speaker_label.text})
            var button = window.choice_box.get_node_or_null("Answer0")
            var clicked: bool = await ClientTestInput.click(main, button)
            rec["clickedAnswer"] = clicked
            if not clicked: window.chosen.emit(0)
            await frames_n(5)
        elif window.waiting_advance and window.text_label.text != last_text:
            last_text = window.text_label.text
            if line_photos < 2:
                line_photos += 1
                var name := "%s-line-%d" % [tag, line_photos]
                await photo(name)
                rec.photos.append({"file": name, "kind": "line", "speaker": window.speaker_label.text, "text": last_text})
            if last_text.length() > 0:
                _key(KEY_SPACE, true)
                _key(KEY_SPACE, false)
        elif window.subtitle.visible and window.subtitle.text != last_text:
            last_text = window.subtitle.text
            if sub_photos < 2:
                sub_photos += 1
                var name := "%s-subtitle-%d" % [tag, sub_photos]
                await photo(name)
                rec.photos.append({"file": name, "kind": "subtitle", "text": last_text})
    rec["report"] = main.scene_report.duplicate(true)
    rec["fadeAlphaAfter"] = window.fade_rect.color.a
    return rec

func _npc_phase() -> void:
    other_godot_at_start = _godot_count() - 1
    var quest = JSON.parse_string(FileAccess.get_file_as_string(main.project_root + "/data/story/scenes/66130.json"))
    var meta = JSON.parse_string(FileAccess.get_file_as_string(main.project_root + "/data/story/msq/quests/66130.json"))
    quest["name"] = meta.get("name", "")
    quest["text"] = meta.get("text", {})
    var queue: Array = []
    main.talk_hook = func(_id: int) -> Dictionary:
        if queue.is_empty(): return {}
        var item = queue.pop_front()
        if item is Dictionary: return {"quest": item.quest, "scene": item.scene, "rewards": {}}
        return {"quest": quest, "scene": item, "rewards": meta.get("rewards", {})}
    var rec := {"feature": "standing NPCs and quest 66130 scenes (local hook, not the authority)", "localHook": true, "otherGodotAtStart": other_godot_at_start, "scenes": []}
    _phase("npc-spawn")
    await wait_for(func(): return main.npcs.bg == "w1t1" and main.npcs.drawn_count() > 0, 60.0)
    await frames_n(120)
    rec["atSpawn"] = main.npcs.evidence()
    _memory("npc-spawn")
    await photo("npc-town-spawn")
    var walk_w: Dictionary = await _walk_to_npc(NPC_WYMOND, "wymond")
    rec["walkToWymond"] = {"ended": walk_w.get("ended"), "seconds": walk_w.get("seconds"), "endDistance": walk_w.get("endDistanceToNpc"), "stuck": walk_w.get("stuck"), "points": walk_w.get("pathPoints")}
    _phase("npc-wymond")
    await wait_for(func(): return main.npcs.node_for(NPC_WYMOND) != null, 30.0)
    await _face_camera_to(NPC_WYMOND)
    _memory("npc-wymond")
    var wy = main.npcs.node_for(NPC_WYMOND)
    rec["wymond"] = {"drawn": wy != null, "nameplate": wy.get_node("Nameplate").text if wy != null else "", "idle": wy != null and main.npcs.play(NPC_WYMOND, "idle")}
    await photo("npc-wymond")
    for scene_number in [0, 1, 2]:
        queue.append(scene_number)
        rec.scenes.append(await _drive_scene("q66130-s%d" % scene_number))
        await frames_n(20)
    queue.append(4)
    rec.scenes.append(await _drive_scene("q66130-s4"))
    rec["atWymond"] = main.npcs.evidence()
    var walk_m: Dictionary = await _walk_to_npc(NPC_MOMODI, "momodi")
    rec["walkToMomodi"] = {"ended": walk_m.get("ended"), "seconds": walk_m.get("seconds"), "endDistance": walk_m.get("endDistanceToNpc"), "stuck": walk_m.get("stuck"), "points": walk_m.get("pathPoints")}
    _phase("npc-momodi")
    await wait_for(func(): return main.npcs.node_for(NPC_MOMODI) != null, 30.0)
    await _face_camera_to(NPC_MOMODI)
    _memory("npc-momodi")
    var mo = main.npcs.node_for(NPC_MOMODI)
    rec["momodi"] = {"drawn": mo != null, "nameplate": mo.get_node("Nameplate").text if mo != null else "", "idle": mo != null and main.npcs.play(NPC_MOMODI, "idle")}
    await photo("npc-momodi")
    queue.append(5)
    rec.scenes.append(await _drive_scene("q66130-s5"))
    for other in [["65590", 7, "yesno"], ["66001", 2, "menu"]]:
        var other_path: String = main.project_root + "/data/story/msq/quests/%s.json" % other[0]
        var other_meta = JSON.parse_string(FileAccess.get_file_as_string(other_path))
        var other_quest = JSON.parse_string(FileAccess.get_file_as_string(main.project_root + "/data/story/scenes/%s.json" % other[0]))
        other_quest["name"] = other_meta.get("name", "")
        other_quest["text"] = other_meta.get("text", {})
        queue.append({"quest": other_quest, "scene": other[1]})
        rec.scenes.append(await _drive_scene("q%s-s%d-%s" % [other[0], other[1], other[2]]))
    rec["atMomodi"] = main.npcs.evidence()
    rec["extras"] = []
    for extra in [[3840437, "doze"], [2464057, "sword"], [4172477, "moogle"], [2464961, "chocobo"], [3643207, "monster"]]:
        var walk_e: Dictionary = await _walk_to_npc(int(extra[0]), "x-" + extra[1])
        await wait_for(func(): return main.npcs.node_for(int(extra[0])) != null, 30.0)
        await _face_camera_to(int(extra[0]))
        var en = main.npcs.node_for(int(extra[0]))
        var clip_now := _clip_of(en.get_node("Visual")) if en != null else ""
        if en == null and main.npcs.missing.has(int(extra[0])): clip_now = "missing: " + str(main.npcs.missing[int(extra[0])])
        rec.extras.append({"label": extra[1], "instance": extra[0], "drawn": en != null, "clip": clip_now, "ended": walk_e.get("ended"), "endDistance": walk_e.get("endDistanceToNpc"),
            "nativeY": snappedf(float(main.npcs.placement_for(int(extra[0])).position[1]), 0.01), "worldY": snappedf(en.global_position.y, 0.01) if en != null else null})
        await photo("npc-extra-" + extra[1])
    rec["npcLog"] = main.npcs.log_lines.slice(-30)
    rec["ok"] = rec.wymond.drawn and rec.momodi.drawn and rec.scenes.all(func(s): return s.get("startedByKeyF", false))
    features.append(rec)
    expect(rec.ok, "NPC phase: Wymond drawn %s, Momodi drawn %s, scenes started %s" % [rec.wymond.drawn, rec.momodi.drawn, rec.scenes.map(func(s): return s.get("startedByKeyF"))])

func _clip_of(node) -> String:
    if node == null or not is_instance_valid(node) or not node.has_meta("animation_player_path"): return ""
    return (node.get_node(node.get_meta("animation_player_path")) as AnimationPlayer).current_animation

# Field mount (server commands territory-mount / territory-dismount) on a career whose mount quest is done:
# the leader and riding companions are drawn on the mount, the mount moves with the character, dismount removes it.
func _mount_phase() -> void:
    _phase("mount")
    var rec := {"feature": "field mount presentation (territory-mount, ride, territory-dismount)"}
    await main._command("territory-mount", {})
    var mounted := await wait_for(func(): return int(world().get("self", {}).get("mountId", 0)) > 0 and main.world_mounts.riding(main.character_id), 20.0)
    var me: Dictionary = world().get("self", {})
    rec["mounted"] = mounted
    rec["self"] = {"mountId": me.get("mountId"), "movement": me.get("movement"), "mountCallCompletesAt": me.get("mountCallCompletesAt")}
    await frames_n(40)
    rec["ridersDrawn"] = main.world_mounts.mounts.keys()
    rec["companionsRiding"] = world().get("companions", []).filter(func(c): return bool(c.get("riding", false))).size()
    await photo("mount-standing")
    var before := _own_native()
    var t0 := Time.get_ticks_msec()
    var walk := await field_walk(before + Vector3(8, 0, 0), "mounted-walk", 1.5, 12.0)
    await frames_n(10)
    var vehicle = main.world_mounts.mounts.get(main.character_id)
    rec["walk"] = {"ended": walk.get("ended"), "metres": walk.get("metres"), "seconds": walk.get("seconds"),
        "mountClipNow": _clip_of(vehicle)}
    rec["drawnVsServer"] = snappedf(Vector2(float(world().self.x) - _own_native().x, float(world().self.z) - _own_native().z).length(), 0.01)
    await photo("mount-walk")
    await main._command("territory-dismount", {})
    var dismounted := await wait_for(func(): return not main.world_mounts.riding(main.character_id) and int(world().get("self", {}).get("mountId", 0)) == 0, 20.0)
    rec["dismounted"] = dismounted
    rec["events"] = main.world_mounts.events.duplicate()
    await frames_n(40)
    await photo("mount-dismounted")
    rec["ok"] = mounted and dismounted and rec.companionsRiding >= 0 and rec.drawnVsServer < 3.0 and walk.get("metres", 0.0) > 3.0
    features.append(rec)
    expect(rec.ok, "Field mount: " + JSON.stringify({"mounted": mounted, "dismounted": dismounted, "drawnVsServer": rec.drawnVsServer, "walk": rec.walk}))

func _phase_stats() -> Dictionary:
    var by_phase := {}
    for f in frames:
        if f.ms <= 0.0: continue
        if not by_phase.has(f.phase): by_phase[f.phase] = []
        by_phase[f.phase].append(f)
    var out := {}
    for name in by_phase:
        var list: Array = by_phase[name]
        var ms: Array = list.map(func(f): return f.ms)
        ms.sort()
        var hitches := list.filter(func(f): return f.ms > 33.3)
        out[name] = {"frames": ms.size(), "medianMs": ms[ms.size() / 2], "p95Ms": ms[int(ms.size() * 0.95)], "p99Ms": ms[int(ms.size() * 0.99)], "maxMs": ms[-1],
            "hitches": hitches.size(), "hitchesWithCellAttach": hitches.filter(func(f): return f.has("attached")).size(),
            "maxAttachMs": list.reduce(func(a, f): return maxf(a, float(f.get("attachMs", 0.0))), 0.0)}
    return out

func finish(label: String) -> void:
    # Field monster walk/idle clip starts (the walk-clip flicker regression: 62 restarts in 30 s before the hysteresis).
    var clip_stats: Dictionary = main.encounter_view.clip_stats.duplicate(true)
    var worst := 0
    for id in clip_stats: worst = maxi(worst, int(clip_stats[id].moveStarts))
    features.append({"feature": "field monster walk clips are not restarted repeatedly", "ok": worst <= 15, "monstersCounted": clip_stats.size(),
        "worstMoveStartsOfOneMonster": worst, "clipStats": clip_stats})
    expect(worst <= 15, "A field monster restarted its walk clip %d times" % worst)
    features.append({"feature": "territory-ready sent when the loading cover came down", "ok": main.ready_log.any(func(r): return r.accepted), "readyLog": main.ready_log.duplicate()})
    var pred: Array = frames.filter(func(f): return f.has("predErr") and str(f.phase).begins_with("monster-approach") or (f.has("predErr") and str(f.phase) == "cells")).map(func(f): return f.predErr)
    pred.sort()
    var floor_err: Array = frames.filter(func(f): return f.has("floorErr")).map(func(f): return f.floorErr)
    floor_err.sort()
    var report := {"tool": "tests/client/TerritoryFieldCheck.gd", "label": label, "scope": "Rendered Godot client against an isolated local authority; scripted input. Not human playtesting.",
        "problems": problems, "features": features, "phases": _phase_stats(), "memory": memory, "paths": path_log, "walkSamples": walk_samples, "shots": shots, "pagesSeen": pages_seen.keys(),
        "fieldPredErr": {"samples": pred.size(), "median": pred[pred.size() / 2] if not pred.is_empty() else null, "p95": pred[int(pred.size() * 0.95)] if not pred.is_empty() else null, "max": pred[-1] if not pred.is_empty() else null},
        "fieldFloorErr": {"samples": floor_err.size(), "median": floor_err[floor_err.size() / 2] if not floor_err.is_empty() else null, "p99": floor_err[int(floor_err.size() * 0.99)] if not floor_err.is_empty() else null, "max": floor_err[-1] if not floor_err.is_empty() else null, "over5cm": floor_err.filter(func(e): return e > 0.05).size()},
        "frames": frames}
    var file := FileAccess.open(out_dir + "/check.json", FileAccess.WRITE)
    file.store_string(JSON.stringify(report, " "))
    file.close()
    print(JSON.stringify({"problems": problems, "out": out_dir}))
    await process_frame
    quit(0 if problems.is_empty() else 1)
