extends SceneTree

# End-to-end rendered run of the first main-scenario stretch from the normal entry (docs/client-v31.md "Story chain in the client"):
# character creation -> Ul'dah spawn -> 66130 (talk to the issuer, offer, scenes, Momodi turn-in) -> 66106 (aetheryte, two talks in 130 and
# 131, report) -> walk out to 141 -> 66131 -> 66207 -> 66086 (blocked reason or the quest battle's launch).
# Everything goes through Main's own paths against a real authority (npc-interact / scene-result / story-goto / cancel-interaction): no
# talk hook. Movement is the check's walker driving Main's town / field movement (A* over the territory collision; engineering helper);
# the scene windows are answered through real input events (Space, mouse clicks on the answer buttons). Not human play.
# Args after `--`: <base url> --out=<dir> [--until=<step>] [--only-entry] [--seed-char=<id> --seed-token=<token>]
# Writes <out>/check.json (steps, gaps, interaction log) and PNG frames.

const TerritoryTown = preload("res://TerritoryTown.gd")
var main
var out_dir := ""
var problems: Array = []
var gaps: Array = []
var steps: Array = []
var shots: Array = []
var last_usec := 0
var phase := "boot"
var frames: Array = []
var until_step := ""
var cur: Dictionary = {}            # the step record being filled
var shot_counter := 0
var scene_texts: Array = []

func _initialize() -> void:
    call_deferred("_run")

func expect(condition: bool, label: String) -> bool:
    if not condition:
        problems.append(label)
        printerr(label)
    return condition

func gap(text: String) -> void:
    gaps.append({"step": cur.get("name", phase), "gap": text})
    print("GAP [%s] %s" % [cur.get("name", phase), text])

func frame() -> void:
    await process_frame
    var now := Time.get_ticks_usec()
    var ms := (now - last_usec) / 1000.0 if last_usec > 0 else 0.0
    last_usec = now
    if main != null and frames.size() < 40000:
        frames.append([snappedf(ms, 0.1), phase])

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
    shot_counter += 1
    var file := "%02d-%s.png" % [shot_counter, name]
    if expect(root.get_texture().get_image().save_png(out_dir + "/" + file) == OK, "Screenshot " + name):
        shots.append({"file": file, "page": main.page, "territory": _territory_id(), "step": cur.get("name", "")})
        if not cur.is_empty(): cur.frames.append(file)
    await frame()
    phase = resume

func _key(code: Key, down: bool) -> void:
    var event := InputEventKey.new()
    event.physical_keycode = code
    event.keycode = code
    event.pressed = down
    Input.parse_input_event(event)

func tap(code: Key) -> void:
    _key(code, true)
    await frame()
    _key(code, false)
    await frame()

func click_at(at: Vector2) -> void:
    var move := InputEventMouseMotion.new()
    move.position = at
    move.global_position = at
    Input.parse_input_event(move)
    await frame()
    var event := InputEventMouseButton.new()
    event.button_index = MOUSE_BUTTON_LEFT
    event.position = at
    event.global_position = at
    event.pressed = true
    Input.parse_input_event(event)
    await frame()
    event = event.duplicate()
    event.pressed = false
    Input.parse_input_event(event)
    await frame()

func click_control(node: Control) -> void:
    await click_at(node.get_global_rect().get_center())

# ------------------------------------------------------------------ state helpers
func in_world() -> bool:
    return main.page == "dungeon" and main._in_world()

func _territory_id() -> int:
    return main._own_territory_id() if main != null and main.state.has("character") else 0

func own_native() -> Vector3:
    return main._own_native_position()

func own_authority() -> Vector3:
    var t = main.state.get("territory") if main.page == "town" else main.state.get("world")
    var s = t.get("self") if t is Dictionary else null
    if s is Dictionary and s.has("x"): return Vector3(float(s.x), float(s.y), float(s.z))
    return own_native()

func quests() -> Dictionary:
    var q = main.state.get("quests")
    return q if q is Dictionary else {}

func quest_view() -> Dictionary:
    var q := quests()
    var active: Array = (q.get("active", []) as Array).map(func(e): return {"id": e.get("id"), "name": e.get("name"), "ready": e.get("readyToTurnIn"),
        "objectives": (e.get("objectives", []) as Array).map(func(o): return {"i": o.get("todoIndex"), "text": o.get("text"), "progress": o.get("progress"), "count": o.get("count"), "type": o.get("type"), "target": o.get("targetName"), "territory": o.get("territoryId")})})
    var g = q.get("guide")
    return {"active": active, "available": (q.get("available", []) as Array).map(func(e): return e.get("id")),
        "guide": {"quest": g.get("questId"), "text": g.get("text"), "type": g.get("type"), "target": g.get("targetName"), "territory": g.get("territoryId"), "distance": g.get("distance")} if g is Dictionary else null,
        "blocked": q.get("blocked"), "completedOnRoute": q.get("completedOnRoute"), "interactive": q.get("interactive"),
        "recent": (q.get("recent", []) as Array).slice(-3).map(func(r): return {"kind": r.get("kind"), "quest": r.get("questId"), "text": r.get("text")})}

func npc_entry_by_id(npc_id: int) -> Dictionary:
    var t = main.state.get("territory") if main.page == "town" else main.state.get("world")
    if not t is Dictionary: return {}
    for n in t.get("npcs", []):
        if int(n.get("id", 0)) == npc_id: return n
    for st in t.get("stations", []) if t.get("stations") is Array else []:
        if int(st.get("npcId", 0)) == npc_id: return {"id": npc_id, "instanceId": st.instanceId, "x": st.position.x, "y": st.position.y, "z": st.position.z, "name": st.name, "station": true}
    return {}

func town_ready() -> bool:
    return main.page == "town" and main.town != null and not main.town.loading and main.predictor.initialized

func world_ready() -> bool:
    return in_world() and not main.scene_cover.active and main.actors.has(main.character_id) and main.actors[main.character_id].has_meta("combat_placed")

func ready_anywhere() -> bool:
    return town_ready() or world_ready()

# ------------------------------------------------------------------ step bookkeeping
func begin(name: String, did: String) -> void:
    phase = name
    cur = {"name": name, "didPlayer": did, "serverAnswered": [], "frames": [], "stateBefore": quest_view(), "log0": main.interaction_log.size(), "goto0": main.goto_log.size(),
        "travel0": main.travel_log.size(), "applied": [], "notes": [], "startedMs": Time.get_ticks_msec()}
    print("== step %s: %s" % [name, did])

func end_step() -> void:
    cur["serverAnswered"] = main.interaction_log.slice(cur.log0)
    cur["gotoAnswered"] = main.goto_log.slice(cur.goto0)
    cur["travelAnswered"] = main.travel_log.slice(cur.travel0)
    cur["stateAfter"] = quest_view()
    cur["territory"] = _territory_id()
    cur["toast"] = main.toast_label.text if main.toast_label != null and main.toast_label.visible else ""
    cur["seconds"] = (Time.get_ticks_msec() - cur.startedMs) / 1000.0
    cur.erase("log0")
    cur.erase("goto0")
    cur.erase("travel0")
    steps.append(cur)
    cur = {}

func stop_here(name: String) -> bool:
    return until_step == name

# ------------------------------------------------------------------ walking
func town_walk(points: Array, label: String, stop_when: Callable = Callable()) -> Dictionary:
    var town = main.town
    var rec := {"label": label, "ended": "route-end", "stuck": 0, "waypoints": points.size()}
    var index := 1
    var started := Time.get_ticks_msec()
    var last_pos: Vector3 = main.town_position
    var last_progress := Time.get_ticks_msec()
    var start_territory: int = town.current_id
    while index < points.size():
        if stop_when.is_valid() and stop_when.call():
            rec.ended = "event"
            break
        if main.page != "town" or town.current_id != start_territory or town.loading:
            rec.ended = "left-territory"
            break
        if Time.get_ticks_msec() - started > 240000:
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
        elif Time.get_ticks_msec() - last_progress > 2500:
            rec.stuck += 1
            index += 1
            last_progress = Time.get_ticks_msec()
        await frame()
    if main.page == "town": main._move_in_town(Vector2.ZERO, 0.016)
    rec["seconds"] = (Time.get_ticks_msec() - started) / 1000.0
    rec["end"] = str(own_native()) if main.page == "town" else main.page
    return rec

# A* in the town to within `reach` of a native goal, then the walk. Returns the record.
func town_goto(goal_native: Vector3, reach: float, label: String, stop_when: Callable = Callable()) -> Dictionary:
    var town = main.town
    var from_local: Vector3 = main.town_position
    var t0 := Time.get_ticks_msec()
    phase = "pathing"
    var local_path: Array = town.path_astar(from_local, goal_native - town.origin, reach, 200000)
    phase = label
    last_usec = 0
    if local_path.is_empty():
        gap("%s: no walkable path found to %s within reach %.1f (A* budget)" % [label, str(goal_native), reach])
        return {"label": label, "ended": "no-path"}
    var points: Array = local_path.map(func(p): return [p.x + town.origin.x, p.y + town.origin.y, p.z + town.origin.z])
    var rec := await town_walk(points, label, stop_when)
    rec["pathMs"] = Time.get_ticks_msec() - t0 - int(rec.get("seconds", 0.0) * 1000)
    return rec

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

# Field A* (same as TerritoryFieldCheck.field_path, weighted heuristic for long legs).
func field_path(from: Vector3, goal: Vector3, reach: float, avoid: Array = [], step: float = 1.0, limit: int = 120000) -> Array:
    var col = main.dungeon_collision
    if col == null or not col.is_ready(): return []
    var saved := phase
    phase = "pathing"
    var key0 := Vector2i(0, 0)
    var parent := {key0: key0}
    var at := {key0: from}
    var cost := {key0: 0.0}
    var heap: Array = [[Vector2(goal.x - from.x, goal.z - from.z).length() * 1.3, key0]]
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
            if avoid.any(func(v): return Vector2(v.x - want.x, v.z - want.z).length() < 1.5): continue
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
            _heap_push(heap, [g + Vector2(goal.x - q.x, goal.z - q.z).length() * 1.3, n])
    var points := []
    if found != null:
        var k: Vector2i = found
        while true:
            points.push_front(at[k])
            if k == key0: break
            k = parent[k]
    phase = saved
    last_usec = 0
    return _thin(points)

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

func field_walk(target: Vector3, label: String, reach: float, seconds: float, stop_when: Callable = Callable(), stuck_after: float = 2.5) -> Dictionary:
    var rec := {"label": label, "ended": "timeout", "target": str(target)}
    var started := Time.get_ticks_msec()
    var last_pos := own_native()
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
        var here := own_native()
        var flat := Vector2(target.x - here.x, target.z - here.z)
        if flat.length() < reach:
            rec.ended = "reached"
            break
        if k % 3 == 0:
            var d := flat.normalized()
            main._send_move("move", {"x": d.x, "z": d.y})
        k += 1
        await frame()
        var now_pos := own_native()
        metres += Vector2(now_pos.x - here.x, now_pos.z - here.z).length()
        if now_pos.distance_to(last_pos) > 0.05:
            last_pos = now_pos
            last_progress = Time.get_ticks_msec()
        elif Time.get_ticks_msec() - last_progress > int(stuck_after * 1000):
            rec.ended = "stuck"
            break
    if in_world(): main._send_move("move", {"x": 0.0, "z": 0.0})
    rec["metres"] = snappedf(metres, 0.1)
    rec["seconds"] = (Time.get_ticks_msec() - started) / 1000.0
    return rec

func field_goto(target: Vector3, reach: float, label: String, seconds: float = 300.0, stop_when: Callable = Callable()) -> Dictionary:
    var started := Time.get_ticks_msec()
    var rec := {"label": label, "ended": "no-path", "replans": 0, "metres": 0.0}
    var avoid: Array = []
    var tries := 0
    while tries < 8 and in_world():
        tries += 1
        var path := field_path(own_authority(), target, maxf(reach, 1.0), avoid)
        if path.is_empty():
            gap("%s: field A* found no path to %s" % [label, str(target)])
            break
        rec.ended = "reached"
        var i := 1
        while i < path.size():
            var left := seconds - (Time.get_ticks_msec() - started) / 1000.0
            if left <= 0.0:
                rec.ended = "timeout"
                break
            var last := i == path.size() - 1
            var leg := await field_walk(path[i], label, 0.4 if not last else maxf(reach, 1.0), left, stop_when, 2.0)
            rec.metres += float(leg.metres)
            rec.ended = leg.ended
            if leg.ended != "reached": break
            i += 1
        if rec.ended in ["reached", "event", "left-field", "timeout"]: break
        rec.replans += 1
        avoid.append(own_authority())
        var away := Vector2(target.x - own_authority().x, target.z - own_authority().z).normalized().rotated(PI * (0.6 if tries % 2 == 1 else -0.6))
        var t0 := Time.get_ticks_msec()
        var k := 0
        while Time.get_ticks_msec() - t0 < 600 and in_world():
            if k % 3 == 0: main._send_move("move", {"x": away.x, "z": away.y})
            k += 1
            await frame()
        main._send_move("move", {"x": 0.0, "z": 0.0})
        await frames_n(6)
    rec["seconds"] = (Time.get_ticks_msec() - started) / 1000.0
    rec["metres"] = snappedf(rec.metres, 0.1)
    rec["end"] = str(own_native())
    return rec

# Walk anywhere (town or field) to a native goal.
func goto(goal: Vector3, reach: float, label: String, stop_when: Callable = Callable()) -> Dictionary:
    if main.page == "town": return await town_goto(goal, reach, label, stop_when)
    if in_world(): return await field_goto(goal, reach, label, 300.0, stop_when)
    return {"ended": "no-page"}

# ------------------------------------------------------------------ scenes
# Answers every window of an interaction: Space for pages, a click on the chosen answer button for questions. Records every line shown.
func drive_scene(tag: String, answer_index: int = 0, max_seconds: float = 150.0) -> Dictionary:
    var rec := {"tag": tag, "pages": 0, "asks": [], "shots": 0, "ended": "done"}
    var started := Time.get_ticks_msec()
    var seen_pages := 0
    var seen_asks := 0
    var logged: int = main.scene_window.log_lines.size()
    # Wait for the interaction to begin (the npc-interact round trip) or to end without a scene.
    await wait_for(func(): return main.scene_interpreter.running or not main.interaction_busy, 8.0)
    while (main.scene_interpreter.running or main.interaction_busy) and Time.get_ticks_msec() - started < int(max_seconds * 1000):
        var sw = main.scene_window
        if sw.waiting_choice:
            var buttons: Array = sw.choice_box.get_children().filter(func(b): return b is Button)
            seen_asks += 1
            if rec.shots < 8: await photo("%s-ask%d" % [tag, seen_asks]); rec.shots += 1
            var pick := clampi(answer_index, 0, maxi(buttons.size() - 1, 0))
            rec.asks.append({"answers": buttons.map(func(b): return b.text), "picked": pick, "shell": sw.shell_kind})
            if buttons.is_empty(): await tap(KEY_ESCAPE)
            else: await click_control(buttons[pick])
            await frames_n(3)
        elif sw.waiting_advance:
            seen_pages += 1
            rec.pages += 1
            if seen_pages <= 2 or seen_pages % 12 == 0:
                if rec.shots < 8: await photo("%s-line%d" % [tag, seen_pages]); rec.shots += 1
            await tap(KEY_SPACE)
            await frames_n(2)
        else:
            await frame()
    if main.scene_interpreter.running or main.interaction_busy:
        rec.ended = "timeout"
        gap("%s: the scene did not finish within %d s" % [tag, int(max_seconds)])
    var lines: Array = main.scene_window.log_lines.slice(logged)
    rec["lines"] = lines.map(func(l): return {"speaker": l.get("speaker", ""), "text": str(l.get("text", l.get("question", l.get("subtitle", "")))).left(60), "ask": l.has("ask") or l.has("question")})
    return rec

# Click an NPC on screen (real input path: npcs.pick -> talk_to); falls back to the key F when it cannot be picked.
func click_npc(instance_id: int) -> String:
    var node: Node3D = main.npcs.node_for(instance_id)
    if node == null: return "not-drawn"
    var camera: Camera3D = main.camera
    var world := node.global_position + Vector3.UP * 0.95
    if camera.is_position_behind(world): return "behind-camera"
    var at := camera.unproject_position(world)
    if not Rect2(Vector2.ZERO, root.get_visible_rect().size).has_point(at): return "off-screen"
    await click_at(at)
    return "clicked"

# The orbit camera is turned (yaw_delta, as a right-drag would) so the still looks from the player toward the NPC.
func face_camera_to(instance_id: int) -> void:
    var node: Node3D = main.npcs.node_for(instance_id)
    if node == null or not main.actors.has(main.character_id): return
    var d: Vector3 = node.global_position - main.actors[main.character_id].global_position
    main.orbit.yaw_delta = atan2(-d.x, -d.z)
    await frames_n(40)

# NPCs within `radius` of the player as the authority lists them, with what is drawn.
func npcs_near(radius: float) -> Array:
    var t = main.state.get("territory") if main.page == "town" else main.state.get("world")
    var out: Array = []
    if not t is Dictionary: return out
    var me := own_native()
    for n in t.get("npcs", []):
        var d := Vector2(float(n.x) - me.x, float(n.z) - me.z).length()
        if d <= radius:
            out.append({"id": n.id, "instanceId": n.instanceId, "name": n.get("name"), "d": snappedf(d, 0.1), "visible": n.get("visible"), "pop": str(n.get("pop", "")).left(50),
                "drawn": main.npcs.node_for(int(n.instanceId)) != null, "plateOnly": main.npcs.plate_only.has(int(n.instanceId))})
    return out

# The whole talk: walk close, photo, click (or F), drive the scenes, record. Returns the drive record.
func talk_to(npc_id: int, label: String, answer_index: int = 0, reach: float = 2.2, need_entry: Dictionary = {}) -> Dictionary:
    var entry := npc_entry_by_id(npc_id)
    var rec := {"npc": npc_id, "label": label}
    if entry.is_empty():
        gap("%s: NPC %d is not listed by the authority at this place (not visible / out of its 40 m list)" % [label, npc_id])
        return rec
    var goal := Vector3(float(entry.x), float(entry.y), float(entry.z))
    rec["walk"] = await goto(goal, reach, label + "-walk")
    await frames_n(20)
    # The NPC body may need a moment to stream in.
    await wait_for(func(): return main.npcs.node_for(int(entry.instanceId)) != null, 6.0)
    rec["drawn"] = main.npcs.node_for(int(entry.instanceId)) != null
    rec["plateOnly"] = main.npcs.plate_only.has(int(entry.instanceId))
    rec["npcsNear"] = npcs_near(6.0)
    await face_camera_to(int(entry.instanceId))
    await photo(label + "-near")
    var how := await click_npc(int(entry.instanceId))
    if how != "clicked":
        rec["clickFallback"] = how
        main.talk_to(int(entry.instanceId))
    rec["input"] = how
    rec["scene"] = await drive_scene(label, answer_index)
    await frames_n(10)
    await photo(label + "-after")
    return rec


# ------------------------------------------------------------------ arrival check (collision under the feet + rendered terrain at that column)
var _tri_cache: Dictionary = {}

func _stream_and_collision() -> Array:
    if main.page == "town" and main.town != null:
        var e: Dictionary = main.town.current()
        return [e.get("stream"), e.get("collision")]
    return [main.dungeon_stream, main.dungeon_collision]

# Rendered surface heights (native y) at the column x,z from the attached cells: every triangle of every drawn instance
# whose bounds contain the column, found by walking a vertical ray down through the instance's triangle mesh.
func rendered_heights(stream, x: float, z: float, y_top: float, y_bottom: float) -> Array:
    var hits: Array = []
    if stream == null: return hits
    for cell in stream.get_children():
        for mmi in cell.get_children():
            if not (mmi is MultiMeshInstance3D) or not mmi.visible or mmi.multimesh == null or mmi.multimesh.mesh == null: continue
            var mesh: Mesh = mmi.multimesh.mesh
            var lbox: AABB = mesh.get_aabb()
            var tri: TriangleMesh = _tri_cache.get(mesh)
            for i in mmi.multimesh.instance_count:
                var t: Transform3D = mmi.transform * mmi.multimesh.get_instance_transform(i)
                var wbox: AABB = t * lbox
                if x < wbox.position.x or x > wbox.end.x or z < wbox.position.z or z > wbox.end.z or wbox.end.y < y_bottom or wbox.position.y > y_top: continue
                if tri == null:
                    tri = mesh.generate_triangle_mesh()
                    _tri_cache[mesh] = tri
                if tri == null: continue
                var inv := t.affine_inverse()
                var from_w := Vector3(x, y_top, z)
                var guard := 0
                while guard < 40:
                    guard += 1
                    var hit: Dictionary = tri.intersect_ray(inv * from_w, (inv.basis * Vector3.DOWN).normalized())
                    if hit.is_empty(): break
                    var hw: Vector3 = t * hit.position
                    if hw.y < y_bottom: break
                    hits.append(snappedf(hw.y, 0.01))
                    from_w = Vector3(x, hw.y - 0.02, z)
    hits.sort()
    return hits

# The arrival is valid when walkable collision lies under the feet (within `near` below, at most a lip above) and a rendered surface
# is within 0.3 m of that collision height at the player's column. A start with ground only above the feet is a bad start.
func arrival_check(label: String) -> Dictionary:
    var sc := _stream_and_collision()
    var stream = sc[0]
    var col = sc[1]
    var feet := own_native()
    var rec := {"label": label, "feet": [snappedf(feet.x, 0.01), snappedf(feet.y, 0.01), snappedf(feet.z, 0.01)], "territory": _territory_id()}
    if col == null or not col.is_ready():
        rec["ok"] = false
        rec["why"] = "collision not ready"
        return rec
    var below: float = col.floor_below(feet.x, feet.y + 0.6, feet.z, 0.5, 3.0)
    var above: float = col.floor_below(feet.x, feet.y + 80.0, feet.z, 0.0, 80.6)
    rec["floorBelowWithin3m"] = snappedf(below, 0.01) if is_finite(below) else null
    rec["highestGroundAbove"] = snappedf(above, 0.01) if is_finite(above) else null
    var ref := below if is_finite(below) else feet.y
    var surfaces := rendered_heights(stream, feet.x, feet.z, ref + 12.0, ref - 12.0)
    rec["renderedSurfacesNear"] = surfaces
    var near_ok := false
    var nearest := INF
    for h in surfaces:
        nearest = minf(nearest, absf(float(h) - ref))
        if absf(float(h) - ref) <= 0.3: near_ok = true
    rec["nearestRenderedDelta"] = snappedf(nearest, 0.01) if is_finite(nearest) else null
    rec["walkableUnderFeet"] = is_finite(below)
    rec["renderedWithin0.3m"] = near_ok
    rec["badStart"] = (not is_finite(below)) and is_finite(above) and above > feet.y + 0.5
    rec["ok"] = is_finite(below) and near_ok
    return rec


# What draws the floor under the feet: for every drawn instance whose triangles the vertical line at x,z crosses within `tolerance` of
# `floor_y`, the model path, surface index, material name, bg_variant meta and the material's albedo (colour, texture size).
func floor_surfaces(stream, x: float, z: float, floor_y: float, tolerance: float = 0.3) -> Array:
    var out: Array = []
    if stream == null: return out
    var models: Array = stream.manifest.get("models", [])
    for cell in stream.get_children():
        for mmi in cell.get_children():
            if not (mmi is MultiMeshInstance3D) or not mmi.visible or mmi.multimesh == null or mmi.multimesh.mesh == null: continue
            var mesh: Mesh = mmi.multimesh.mesh
            var lbox: AABB = mesh.get_aabb()
            for i in mmi.multimesh.instance_count:
                var t: Transform3D = mmi.transform * mmi.multimesh.get_instance_transform(i)
                var wbox: AABB = t * lbox
                if x < wbox.position.x or x > wbox.end.x or z < wbox.position.z or z > wbox.end.z or wbox.end.y < floor_y - tolerance or wbox.position.y > floor_y + tolerance: continue
                var inv := t.affine_inverse()
                for surface in mesh.get_surface_count():
                    var arrays := mesh.surface_get_arrays(surface)
                    var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
                    var idx = arrays[Mesh.ARRAY_INDEX]
                    var count: int = idx.size() if idx != null and idx.size() > 0 else verts.size()
                    for k in range(0, count, 3):
                        var a: Vector3 = t * verts[idx[k] if idx != null and idx.size() > 0 else k]
                        var b: Vector3 = t * verts[idx[k + 1] if idx != null and idx.size() > 0 else k + 1]
                        var c: Vector3 = t * verts[idx[k + 2] if idx != null and idx.size() > 0 else k + 2]
                        var hit = _vertical_hit(a, b, c, x, z)
                        if hit == null or absf(float(hit) - floor_y) > tolerance: continue
                        var material: Material = mesh.surface_get_material(surface)
                        var row := {"model": int(mmi.get_meta("model", -1)), "surface": surface, "y": snappedf(float(hit), 0.01),
                            "material": material.resource_name if material != null else "", "variant": str(material.get_meta("bg_variant", "")) if material != null else "",
                            "class": material.get_class() if material != null else ""}
                        var mi := int(mmi.get_meta("model", -1))
                        if mi >= 0 and mi < models.size(): row["path"] = str(models[mi].get("path", models[mi].get("gltf", "")))
                        if material is BaseMaterial3D:
                            row["albedo"] = material.albedo_color.to_html(false)
                            row["albedoTexture"] = str(material.albedo_texture.get_size()) if material.albedo_texture != null else "none"
                        elif material is ShaderMaterial:
                            row["shader"] = material.shader.resource_name if material.shader != null else ""
                            var tex = material.get_shader_parameter("albedo_texture") if material.shader != null else null
                            row["albedoTexture"] = str(tex.get_size()) if tex is Texture2D else "n/a"
                        if not out.any(func(r): return r.model == row.model and r.surface == row.surface): out.append(row)
                        break
    return out

func _vertical_hit(a: Vector3, b: Vector3, c: Vector3, x: float, z: float):
    # Barycentric test of the vertical line through (x, z) against triangle abc (projected on XZ); returns y or null.
    var d := (b.z - c.z) * (a.x - c.x) + (c.x - b.x) * (a.z - c.z)
    if absf(d) < 1e-9: return null
    var u := ((b.z - c.z) * (x - c.x) + (c.x - b.x) * (z - c.z)) / d
    var v := ((c.z - a.z) * (x - c.x) + (a.x - c.x) * (z - c.z)) / d
    var w := 1.0 - u - v
    if u < 0.0 or v < 0.0 or w < 0.0: return null
    return u * a.y + v * b.y + w * c.y

func _luma(rect: Rect2 = Rect2(0, 0, 1, 1)) -> float:
    var img := root.get_texture().get_image()
    img.resize(160, 100)
    var total := 0.0
    var n := 0
    for y in range(int(rect.position.y * 100), int(rect.end.y * 100)):
        for x in range(int(rect.position.x * 160), int(rect.end.x * 160)):
            var c := img.get_pixel(x, y)
            total += 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b
            n += 1
    return total / maxf(n, 1)

# Lighting variants at the arrival (cause analysis of dark rooms): as is / ambient 1.0 / sun shadows off / the pack's LayLight lights
# attached by hand (TerritoryLights.attach only serves its CLIENT_TERRITORIES list; this opens the node directly, the file is not edited).
func light_variants(label: String) -> Dictionary:
    var rec := {}
    var env: Environment = main.view_environment.environment
    var sun: DirectionalLight3D = main.preview_light
    var ambient: float = env.ambient_light_energy
    var shadow: bool = sun.shadow_enabled
    rec["asIs"] = {"ambient": ambient, "sunEnergy": sun.light_energy, "sunShadow": shadow, "ambientColour": env.ambient_light_color.to_html(false), "bg": env.background_mode,
        "lumaAll": snappedf(_luma(), 0.001), "lumaFloorHalf": snappedf(_luma(Rect2(0, 0.55, 1, 0.45)), 0.001)}
    await photo(label + "-v0-as-is")
    env.ambient_light_energy = 1.0
    await frames_n(4)
    rec["ambient1"] = {"lumaAll": snappedf(_luma(), 0.001), "lumaFloorHalf": snappedf(_luma(Rect2(0, 0.55, 1, 0.45)), 0.001)}
    await photo(label + "-v1-ambient-1")
    env.ambient_light_energy = ambient
    sun.shadow_enabled = false
    await frames_n(4)
    rec["noShadow"] = {"lumaAll": snappedf(_luma(), 0.001), "lumaFloorHalf": snappedf(_luma(Rect2(0, 0.55, 1, 0.45)), 0.001)}
    await photo(label + "-v2-sun-shadows-off")
    sun.shadow_enabled = shadow
    var stream = _stream_and_collision()[0]
    var existing = stream.get_node_or_null("TerritoryLights") if stream != null else null
    rec["lightsNodeAlreadyAttached"] = existing != null
    if stream != null and existing == null:
        var node: Node3D = load("res://TerritoryLights.gd").new()
        node.name = "TerritoryLights"
        var bg: String = str(stream.name).trim_prefix("Territory_")
        if node.open(stream, main.project_root, bg):
            stream.add_child(node)
            await frames_n(30)
            node.refresh()
            await frames_n(8)
            rec["lightsHandAttached"] = {"lumaAll": snappedf(_luma(), 0.001), "lumaFloorHalf": snappedf(_luma(Rect2(0, 0.55, 1, 0.45)), 0.001), "stats": node.stats}
            await photo(label + "-v3-lights-attached")
            node.queue_free()
        else:
            rec["lightsHandAttached"] = "open() failed (no sidecar)"
            node.free()
    await frames_n(4)
    return rec

# ------------------------------------------------------------------ run
func _run() -> void:
    var args := OS.get_cmdline_user_args()
    for a in args:
        if a.begins_with("--out="): out_dir = a.trim_prefix("--out=")
        if a.begins_with("--until="): until_step = a.trim_prefix("--until=")
    DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
    main = load("res://Main.tscn").instantiate()
    root.add_child(main)
    main.automated_check = true
    main.api.base_url = args[0]
    DirAccess.make_dir_recursive_absolute(out_dir)
    var resume_token := ""
    var resume_character := ""
    for a in args:
        if a.begins_with("--resume-token="): resume_token = a.trim_prefix("--resume-token=")
        if a.begins_with("--resume-character="): resume_character = a.trim_prefix("--resume-character=")
    var login = await main.api.request("/api/session", {"resumeToken": resume_token} if not resume_token.is_empty() else {})
    main.api.token = login.token
    main.catalog = await main.api.request("/api/catalog")
    main.adventure = await main.api.request("/api/adventure")
    for skill in main.catalog.abilities: main.abilities[skill.id] = skill
    if resume_character.is_empty():
        await _entry()
        _save_resume()
        if _arg("--mode=") == "packs-fresh": await _packs_fresh()
        elif _arg("--mode=") == "limit-break": await _limit_break()
        elif not stop_here("entry"): await _story()
    else:
        begin("resume", "Resumed a saved character (state kept from an earlier run of this check).")
        await main._choose_character(resume_character)
        await wait_for(ready_anywhere, 90.0)
        await frames_n(60)
        await photo("resumed")
        end_step()
        await _after_resume(args)
        await _resume_continue()
    await finish()

func _entry() -> void:
    begin("entry", "Opened the game, went to the character list, opened the creation page and created a Thaumaturge (Ul'dah birth city).")
    await main._show_characters()
    await frames_n(10)
    await photo("character-list")
    main._show_create()
    await frames_n(20)
    await photo("creation")
    await main._create_character("故事驗證", "THM")
    if not expect(await wait_for(town_ready, 90.0), "Ul'dah did not finish loading from the normal entry"):
        end_step()
        return
    await frames_n(60)
    await photo("spawn")
    var q := quests()
    if q.is_empty(): gap("state.quests is missing at the spawn")
    if main.guide.visible and main.guide.tracker.visible: cur.notes.append("tracker visible at spawn: " + main.guide.tracker_text())
    else: gap("the tracker is not visible at the spawn although quest 66130 is available")
    var music: Dictionary = main.native_music.territory_selection
    cur.notes.append("music at spawn: " + JSON.stringify(music))
    end_step()

# G (the guide's 前往): real key event, then the frame with the marker. Returns the last goto_log row.
func press_goto(label: String) -> Dictionary:
    var n: int = main.goto_log.size()
    await tap(KEY_G)
    await wait_for(func(): return main.goto_log.size() > n, 8.0)
    await frames_n(12)
    await photo(label)
    if main.goto_log.size() <= n:
        gap("%s: G did not reach story-goto" % label)
        return {}
    var row: Dictionary = main.goto_log[-1]
    if not row.accepted: gap("%s: story-goto refused: %s / %s" % [label, row.get("reason"), row.get("detail")])
    elif main.guide.marker_native == Vector3.INF and str(row.get("kind", "")) in ["here", "aethernet"]: gap("%s: route %s but no world marker was set" % [label, row.get("kind")])
    return row

func journal_frame(label: String) -> void:
    await tap(KEY_J)
    await frames_n(10)
    await photo(label)
    var texts: Array = []
    for c in main.guide.window_body.get_children():
        if c is Label: texts.append(c.text)
    cur.notes.append("journal " + label + ": " + " | ".join(texts.slice(0, 14)))
    await tap(KEY_J)
    await frames_n(5)

# Walks to the guide's marker (native position of the target) and talks to the target NPC.
func goto_and_talk(npc_id: int, label: String, answer_index: int = 0) -> Dictionary:
    var marker: Vector3 = main.guide.marker_native
    var rec := {"label": label}
    if npc_entry_by_id(npc_id).is_empty() and marker != Vector3.INF:
        rec["approach"] = await goto(marker, 2.4, label + "-approach", func(): return not npc_entry_by_id(npc_id).is_empty() and Vector2(own_native().x - float(npc_entry_by_id(npc_id).x), own_native().z - float(npc_entry_by_id(npc_id).z)).length() < 12.0)
    rec["talk"] = await talk_to(npc_id, label, answer_index)
    return rec

func expect_quest(id: int, active: bool, why: String) -> void:
    var found := false
    for q in quests().get("active", []):
        if int(q.get("id", 0)) == id: found = true
    if found != active: gap("%s: quest %d %s in state.quests.active (expected %s)" % [why, id, "is" if found else "is not", "present" if active else "absent"])

func guide_key() -> String:
    var g = quests().get("guide")
    return "%s:%s:%s:%s" % [g.get("questId"), g.get("todoIndex"), g.get("text"), g.get("target")] if g is Dictionary else ""

# Crosses to another territory by the route the server named (exit): walks to the exit marker and waits for the new territory.
func cross_by_exit(label: String) -> bool:
    var from_territory := _territory_id()
    var marker: Vector3 = main.guide.marker_native
    if marker == Vector3.INF:
        gap("%s: the route is an exit but no marker position was resolved" % label)
        return false
    var rec := await goto(marker, 0.7, label + "-to-exit", func(): return _territory_id() != from_territory)
    cur.notes.append("exit walk: " + JSON.stringify(rec))
    var changed := await wait_for(func(): return _territory_id() != from_territory, 20.0)
    if not changed:
        gap("%s: walked to the exit but the territory stayed %d" % [label, from_territory])
        return false
    var started := Time.get_ticks_msec()
    var ready := await wait_for(ready_anywhere, 120.0)
    cur.notes.append("arrival in %d: ready %s after %.1f s, page %s" % [_territory_id(), str(ready), (Time.get_ticks_msec() - started) / 1000.0, main.page])
    await frames_n(60)
    await photo(label + "-arrived-%d" % _territory_id())
    return ready

# One objective of the chain: ask the guide (G), follow its route (exit hops), then act on the target.
func do_objective(label: String) -> bool:
    var g = quests().get("guide")
    if not g is Dictionary: return false
    var npc_id := int(g.get("targetId", 0))
    var kind_name := str(g.get("targetKind", ""))
    var before := guide_key()
    for hop in 5:
        var row := await press_goto("%s-g%d" % [label, hop])
        if row.is_empty() or not row.accepted: return false
        if bool(row.get("sameTerritory", false)): break
        var kind := str(row.get("kind", ""))
        if kind == "exit":
            if not await cross_by_exit(label): return false
        elif kind == "teleport" and not main.guide.travel_offers.is_empty():
            var offer: Dictionary = main.guide.travel_offers[0]
            cur.notes.append("teleport offer: " + str(offer.label))
            await main._guide_travel(str(offer.kind), offer.args)
            await wait_for(ready_anywhere, 120.0)
        else:
            gap("%s: route kind '%s' cannot be followed by the check" % [label, kind])
            return false
    if kind_name in ["ENpcResident", "ENpc"]:
        var rec := await goto_and_talk(npc_id, label, 0)
        cur["detail"] = rec
    else:
        var marker: Vector3 = main.guide.marker_native
        if marker == Vector3.INF:
            gap("%s: no marker for a %s target" % [label, kind_name])
            return false
        var rec := await goto(marker, 5.0 if kind_name == "Aetheryte" else 3.0, label + "-walk")
        await frames_n(40)
        cur["detail"] = rec
        await photo(label + "-reached")
    await wait_for(func(): return guide_key() != before or quests().get("guide") == null, 6.0)
    await frames_n(20)
    return true

func _chain(first_name: String) -> void:
    var done_keys: Dictionary = {}
    for n in 14:
        var g = quests().get("guide")
        if not g is Dictionary:
            cur = {}
            begin("chain-end", "No runnable objective is left.")
            cur.notes.append("blocked: " + JSON.stringify(quests().get("blocked")))
            await journal_frame("chain-end-journal")
            await press_goto("chain-end-goto")
            await photo("chain-end")
            end_step()
            return
        var key := guide_key()
        var label := "q%s-t%s" % [str(int(g.get("questId", 0))), str(g.get("todoIndex"))]
        if done_keys.get(key, 0) >= 2:
            gap("%s: the objective '%s' did not advance after two tries" % [label, str(g.get("text"))])
            return
        done_keys[key] = int(done_keys.get(key, 0)) + 1
        begin(label, "Followed the guide to: %s (%s %s)." % [str(g.get("text")), str(g.get("targetKind")), str(g.get("targetName"))])
        var ok := await do_objective(label)
        end_step()
        if not ok: return
        if stop_here(label): return

func _save_resume() -> void:
    var f := FileAccess.open(out_dir + "/resume.json", FileAccess.WRITE)
    f.store_string(JSON.stringify({"token": main.api.token, "characterId": main.character_id}))
    f.close()

func _after_resume(_args: Array) -> void:
    pass

func _resume_continue() -> void:
    var mode := ""
    for a in OS.get_cmdline_user_args():
        if a.begins_with("--mode="): mode = a.trim_prefix("--mode=")
    if mode == "packs": await _packs()
    elif mode == "seeded-warp": await _seeded_warp()
    elif mode == "seeded-kill": await _seeded_kill()
    else: await _chain("resume")

# Travel menu + generic territory entry (tasks 3 and 4): the T menu, one real teleport, then `territory-go` into packs the client never opened.
func _menu_pick(last: bool, label: String) -> Dictionary:
    var rec := {"label": label, "answers": []}
    await wait_for(func(): return main.scene_window.waiting_choice, 6.0)
    var sw = main.scene_window
    if not sw.waiting_choice:
        gap("%s: the menu did not open" % label)
        return rec
    var buttons: Array = sw.choice_box.get_children().filter(func(b): return b is Button)
    rec.answers = buttons.map(func(b): return b.text)
    await photo(label + "-menu")
    if buttons.is_empty(): return rec
    var pick: int = buttons.size() - 1 if last else 0
    rec["picked"] = buttons[pick].text
    await click_control(buttons[pick])
    await frames_n(5)
    return rec

func _dark_fraction() -> float:
    var img := root.get_texture().get_image()
    img.resize(160, 100)
    var dark := 0
    for y in 100:
        for x in 160:
            var c := img.get_pixel(x, y)
            if maxf(c.r, maxf(c.g, c.b)) < 0.04: dark += 1
    return dark / 16000.0

func _arrive(label: String, territory: int) -> void:
    begin(label, "territory-go %d through the client, waited for the loading cover to finish, looked around." % territory)
    var before_log: int = main.travel_log.size()
    await main._guide_travel("territory-go", {"territoryId": territory})
    cur.notes.append("travel: " + JSON.stringify(main.travel_log.slice(before_log)))
    await photo(label + "-cover")
    var ok := await wait_for(func(): return _territory_id() == territory and ready_anywhere(), 120.0)
    if not ok: gap("%s: territory %d not ready (now %d, page %s)" % [label, territory, _territory_id(), main.page])
    await frames_n(90)
    var y0 := own_native().y
    var check := arrival_check(label)
    var feet := own_native()
    check["floorSurfaces"] = floor_surfaces(_stream_and_collision()[0], feet.x, feet.z, float(check.get("floorBelowWithin3m", feet.y)) if check.get("floorBelowWithin3m") != null else feet.y)
    cur["arrivalCheck"] = check
    if not bool(check.ok): gap("%s: arrival check failed: %s" % [label, JSON.stringify(check)])
    await photo(label + "-arrived")
    await frames_n(120)
    var y1 := own_native().y
    cur.notes.append("page %s territory %d y %.2f -> %.2f" % [main.page, _territory_id(), y0, y1])
    var after := arrival_check(label + "-after")
    cur["arrivalCheckAfter"] = after
    if not bool(after.ok): gap("%s: arrival check failed 2 s later: %s" % [label, JSON.stringify(after)])
    cur.notes.append("npcs: " + JSON.stringify(main.npcs.evidence()))
    cur.notes.append("music cue: " + str(main.native_music.cue))
    cur.notes.append("dark pixel fraction %.3f" % _dark_fraction())
    for yaw in [1.6, 3.2, 4.8]:
        main.orbit.yaw_delta = yaw
        await frames_n(20)
        await photo("%s-yaw%.1f" % [label, yaw])
    main.orbit.yaw_delta = 0.0
    if _arg("--light-variants=") == "1": cur["lightVariants"] = await light_variants(label)
    end_step()

func _arg(prefix: String) -> String:
    for a in OS.get_cmdline_user_args():
        if a.begins_with(prefix): return a.trim_prefix(prefix)
    return ""

# Fresh character (from _entry) straight into the listed packs by territory-go: --packs=128,132,145
func _packs_fresh() -> void:
    for id in _arg("--packs=").split(",", false):
        await _arrive("pack-%s" % id, int(id))

# ------------------------------------------------------------------ seeded runs (task 5): lights pair, warp menu, name plates, kill objective, limit break
func _lights_node():
    var stream = _stream_and_collision()[0]
    return stream.get_node_or_null("TerritoryLights") if stream != null else null

# One frame with the pack's field/interior lights attached and one with them disabled through the node's own `enabled` flag.
func lights_pair(label: String, yaw: float = 0.0, zoom: float = 1.0) -> Dictionary:
    var rec := {"label": label}
    main.orbit.yaw_delta = yaw
    main.orbit.zoom_target = zoom
    await frames_n(50)
    var node = _lights_node()
    if node == null:
        rec["error"] = "no TerritoryLights node on this stream"
        gap("%s: %s" % [label, rec.error])
        return rec
    await frames_n(30)
    node.refresh()
    await frames_n(10)
    rec["on"] = {"luma": snappedf(_luma(), 0.001), "drawnOmni": node.stats.get("drawnOmni"), "drawnSpot": node.stats.get("drawnSpot"), "inRange": node.stats.get("inRange"), "interiorCandidates": node.stats.get("interiorCandidates"), "focusVolumes": node.stats.get("focusVolumes")}
    await photo(label + "-lights-on")
    node.enabled = false
    node.refresh()
    await frames_n(10)
    rec["off"] = {"luma": snappedf(_luma(), 0.001), "drawnOmni": node.stats.get("drawnOmni"), "drawnSpot": node.stats.get("drawnSpot")}
    await photo(label + "-lights-off")
    node.enabled = true
    node.refresh()
    main.orbit.zoom_target = 1.0
    await frames_n(10)
    return rec

func placement_position(bg: String, instance_id: int) -> Vector3:
    var data = JSON.parse_string(FileAccess.get_file_as_string(main.project_root + "/data/territories/npcs/%s.json" % bg))
    if data is Dictionary:
        for n in data.get("npcs", []):
            if int(n.instanceId) == instance_id: return Vector3(n.position[0], n.position[1], n.position[2])
    return Vector3.INF

# Talk to an NPC by walking to its placement first (the authority lists only NPCs within 40 m); drives the scene, answering `answer_index`.
func talk_far(npc_id: int, instance_id: int, label: String, answer_index: int = 0) -> Dictionary:
    var rec := {"label": label}
    var at := placement_position(TerritoryTown.bg_for(_territory_id()), instance_id)
    if at == Vector3.INF:
        gap("%s: no placement %d in the npc file" % [label, instance_id])
        return rec
    rec["approach"] = await goto(at, 3.0, label + "-approach", func(): return not npc_entry_by_id(npc_id).is_empty() and Vector2(own_native().x - float(npc_entry_by_id(npc_id).x), own_native().z - float(npc_entry_by_id(npc_id).z)).length() < 12.0)
    rec["talk"] = await talk_to(npc_id, label, answer_index)
    return rec

func _seeded_common_arrival(label: String, territory: int) -> void:
    await main._guide_travel("territory-go", {"territoryId": territory})
    await wait_for(func(): return _territory_id() == territory and ready_anywhere(), 120.0)
    await frames_n(60)
    cur["arrivalCheck-" + label] = arrival_check(label)
    await photo(label + "-arrived")

# Run A (seed with 66064 done + gil): Quicksand interior lights on/off, the lift and airship desk menus, the flight, then w1f1 with its lights and monster plates.
func _seeded_warp() -> void:
    begin("quicksand-lights", "Walked to Momodi's counter in the Quicksand and took one frame with the pack's interior lights on and one with them disabled (debug flag).")
    var entry := npc_entry_by_id(1001353)
    if entry.is_empty(): gap("Momodi is not listed at the spawn")
    else:
        var rec := await goto(Vector3(float(entry.x), float(entry.y), float(entry.z)), 3.0, "to-quicksand")
        cur["walk"] = rec
        await frames_n(40)
        cur["lights"] = await lights_pair("quicksand", PI, 2.2)
    end_step()
    begin("airship-menu", "Walked to the lift attendant (維拉海爾姆), took the lift, walked to the airship desk (艾麗艾諾拉) and opened her menu.")
    var lift := await talk_far(1001834, 3643230, "lift", 0)
    cur["lift"] = lift
    await wait_for(func(): return not main.interaction_busy, 20.0)
    await frames_n(40)
    cur.notes.append("after the lift: territory %d at %s" % [_territory_id(), str(own_native())])
    var desk := await talk_far(1004433, 4077455, "airship", 0)
    cur["desk"] = desk
    await wait_for(func(): return not main.interaction_busy, 30.0)
    await frames_n(60)
    cur.notes.append("after the airship talk: territory %d (page %s) at %s" % [_territory_id(), main.page, str(own_native())])
    await photo("after-airship")
    end_step()
    await _packs_fresh_ids([140])
    begin("w1f1-lights", "Field 140 (w1f1): the field lights attached versus disabled at the arrival.")
    cur["lights"] = await lights_pair("w1f1")
    await _plates_here("w1f1")
    end_step()

func _packs_fresh_ids(ids: Array) -> void:
    for id in ids: await _arrive("pack-%s" % str(id), int(id))

# Name plates on monsters: the nearest monsters of the field world (drawn nodes), distance and a frame close to the first one.
func _plates_here(label: String) -> void:
    var world: Dictionary = main.state.get("world")
    var rows: Array = (world.get("monsters", []) as Array).filter(func(m): return int(m.get("health", 0)) > 0)
    var me := own_native()
    rows.sort_custom(func(a, b): return Vector2(float(a.x) - me.x, float(a.z) - me.z).length() < Vector2(float(b.x) - me.x, float(b.z) - me.z).length())
    cur.notes.append("monsters listed %d; nearest: %s" % [rows.size(), JSON.stringify(rows.slice(0, 4).map(func(m): return {"name": m.get("name"), "d": snappedf(Vector2(float(m.x) - me.x, float(m.z) - me.z).length(), 0.1), "aggro": m.get("aggro"), "questSpawn": m.get("questSpawn")}))])
    if rows.is_empty(): return
    var near: Dictionary = rows[0]
    var d := Vector2(float(near.x) - me.x, float(near.z) - me.z).length()
    if d > 14.0:
        cur["plateWalk"] = await goto(Vector3(float(near.x), float(near.y), float(near.z)), 11.0, label + "-to-monster")
        await frames_n(40)
    var node = main.encounter_view.entities.get(str(near.id))
    if node != null:
        var d3: Vector3 = node.global_position - main.camera.global_position
        main.orbit.yaw_delta = atan2(-(node.global_position.x - main.actors[main.character_id].global_position.x), -(node.global_position.z - main.actors[main.character_id].global_position.z))
        await frames_n(40)
    cur.notes.append("plate frame for %s (%s)" % [str(near.get("name")), str(near.id)])
    await photo(label + "-monster-plate")
    var plates: Array = []
    for ent_id in main.encounter_view.entities:
        var ent = main.encounter_view.entities[ent_id]
        var plate = ent.get_node_or_null("NamePlate")
        if plate != null: plates.append({"id": str(ent_id), "text": plate.text if "text" in plate else "", "pixelSize": plate.pixel_size if "pixel_size" in plate else 0, "fixed": plate.fixed_size if "fixed_size" in plate else null, "visible": plate.visible})
    cur["monsterPlates"] = plates.slice(0, 12)

# Run B (seed-141): into 141, accept 65843 by talk (quest-layer enemies appear), then kill them while the tracker updates.
func _seeded_kill() -> void:
    begin("go-141", "territory-go 141 through the client; tracker and objective state before anything is accepted.")
    await _seeded_common_arrival("141", 141)
    cur.notes.append("tracker: " + main.guide.tracker_text())
    end_step()
    var accepted := false
    for n in 8:
        var g = quests().get("guide")
        if not g is Dictionary: break
        var kind := str(g.get("type", ""))
        if kind == "defeat": break
        var label := "q%s-t%s" % [str(int(g.get("questId", 0))), str(g.get("todoIndex"))]
        begin(label, "Followed the guide to: %s (%s %s)." % [str(g.get("text")), str(g.get("targetKind")), str(g.get("targetName"))])
        var monsters_before: int = ((main.state.get("world", {}) as Dictionary).get("monsters", []) as Array).size()
        var ok := await do_objective(label)
        cur.notes.append("monsters listed before/after: %d / %d" % [monsters_before, ((main.state.get("world", {}) as Dictionary).get("monsters", []) as Array).size()])
        end_step()
        if not ok: return
    var g2 = quests().get("guide")
    if not g2 is Dictionary or str(g2.get("type", "")) != "defeat":
        gap("seeded kill: no defeat objective reached (guide %s)" % JSON.stringify(g2))
        return
    begin("kill-objective", "Defeat objective: %s. Quest-layer enemies listed by the authority, targeted with a click, killed; tracker progress sampled." % str(g2.get("text")))
    await frames_n(60)
    var world: Dictionary = main.state.get("world")
    var quest_rows: Array = (world.get("monsters", []) as Array).filter(func(m): return str(m.get("questSpawn", "")) != "" and m.get("questSpawn") != null)
    cur.notes.append("quest-layer enemies listed: %d %s" % [quest_rows.size(), JSON.stringify(quest_rows.map(func(m): return {"name": m.get("name"), "id": m.get("id"), "level": m.get("level"), "nameStatus": m.get("nameStatus"), "questSpawn": m.get("questSpawn")}))])
    cur.notes.append("tracker before the kills: " + main.guide.tracker_text())
    await photo("kill-before")
    # The quest-layer enemies stand at the objective's position (listed only within the authority's interest radius): G, then walk there.
    var row := await press_goto("kill-g")
    cur.notes.append("goto: " + JSON.stringify(row).left(300))
    if main.guide.marker_native != Vector3.INF:
        cur["approach"] = await goto(main.guide.marker_native, 16.0, "to-kill-objective")
        await frames_n(40)
        var w0: Dictionary = main.state.get("world")
        cur.notes.append("after the approach: monsters listed %d, quest-layer %d" % [(w0.get("monsters", []) as Array).size(), (w0.get("monsters", []) as Array).filter(func(m): return m.get("questSpawn") != null).size()])
        await photo("kill-arrived")
    var progress_samples: Array = []
    var killed := 0
    var started := Time.get_ticks_msec()
    while Time.get_ticks_msec() - started < 240000 and in_world():
        var gg = quests().get("guide")
        if not gg is Dictionary or str(gg.get("type", "")) != "defeat": break
        var w: Dictionary = main.state.get("world")
        var me := own_native()
        var rows: Array = (w.get("monsters", []) as Array).filter(func(m): return int(m.get("health", 0)) > 0 and (str(m.get("name", "")) == str(gg.get("targetName", "")) or m.get("questSpawn") != null))
        rows.sort_custom(func(a, b): return Vector2(float(a.x) - me.x, float(a.z) - me.z).length() < Vector2(float(b.x) - me.x, float(b.z) - me.z).length())
        if rows.is_empty():
            await frames_n(30)
            continue
        var m: Dictionary = rows[0]
        var rec := await goto(Vector3(float(m.x), float(m.y), float(m.z)), 9.0, "to-%s" % str(m.id), func(): return bool(main.state.get("world", {}).get("inCombat", false)))
        var node = main.encounter_view.entities.get(str(m.id))
        var how := "command"
        if node != null and not main.camera.is_position_behind(node.global_position + Vector3.UP):
            var at: Vector2 = main.camera.unproject_position(node.global_position + Vector3.UP * 1.0)
            if Rect2(Vector2.ZERO, root.get_visible_rect().size).has_point(at):
                await click_at(at)
                how = "click"
        if how == "command": main._command("target", {"targetId": str(m.id)})
        cur.notes.append("target %s (%s) by %s after %s" % [str(m.get("name")), str(m.id), how, str(rec.get("ended"))])
        var t0 := Time.get_ticks_msec()
        var shot := false
        while Time.get_ticks_msec() - t0 < 60000 and in_world():
            await frame()
            if not shot and Time.get_ticks_msec() - t0 > 2500:
                shot = true
                await photo("kill-fight-%d" % (killed + 1))
            var ww: Dictionary = main.state.get("world")
            if (ww.get("recentKills", []) as Array).any(func(k): return str(k.get("monsterId", "")) == str(m.id)): break
        killed += 1
        await frames_n(40)
        var q = quests().get("guide")
        progress_samples.append({"kill": killed, "tracker": main.guide.tracker_text(), "progress": q.get("progress") if q is Dictionary else null, "count": q.get("count") if q is Dictionary else null, "type": q.get("type") if q is Dictionary else null})
        await photo("kill-after-%d" % killed)
    cur["progressSamples"] = progress_samples
    cur.notes.append("kills driven: %d; guide after: %s" % [killed, JSON.stringify(quests().get("guide"))])
    await photo("kill-done")
    end_step()

# Run C (fresh THM): a Toto-Rak run through the client's own entry command, auto limit break switched off by a click on the toggle, then L
# (the real key) as soon as the gauge shows a filled bar. The gauge is not seeded: it fills from the run's own combat.
func _limit_break() -> void:
    begin("limit-break", "Entered the Toto-Rak run (enter command), clicked the auto limit-break toggle off, waited for a filled bar, pressed L.")
    await main._command("enter", {"buildId": "thm.foundation"})
    await wait_for(func(): return main.page == "dungeon" and main.state.get("combat") is Dictionary, 60.0)
    await wait_for(func(): return main.actors.has(main.character_id) and not main.scene_cover.active, 60.0)
    await frames_n(60)
    var hud = main.limit_hud
    cur.notes.append("limit HUD visible %s; first gauge: %s" % [str(hud.visible), JSON.stringify(((main.state.get("combat") as Dictionary).get("limitBreak", {}) as Dictionary).duplicate())])
    await photo("lb-start")
    if hud.auto_toggle.button_pressed:
        await click_control(hud.auto_toggle)
        await frames_n(10)
    cur.notes.append("auto toggle after the click: %s; career flag %s" % [str(hud.auto_toggle.button_pressed), str(main.state.character.career.get("autoLimitBreakEnabled"))])
    var started := Time.get_ticks_msec()
    var half_shot := false
    var fired := false
    var gauge_log: Array = []
    while Time.get_ticks_msec() - started < 150000 and main.page == "dungeon":
        await frame()
        var cb = main.state.get("combat")
        var lim = cb.get("limitBreak") if cb is Dictionary else null
        if not lim is Dictionary: continue
        if gauge_log.is_empty() or int(gauge_log[-1].value) != int(lim.get("value", 0)) and gauge_log.size() < 60 and int(lim.get("value", 0)) % 2500 < 120:
            gauge_log.append({"ms": Time.get_ticks_msec() - started, "value": int(lim.get("value", 0)), "bars": int(lim.get("barsFilled", 0))})
        if not half_shot and int(lim.get("value", 0)) >= 5000:
            half_shot = true
            await photo("lb-half")
        if hud.ready_to_fire and not fired:
            fired = true
            await photo("lb-ready-button")
            cur.notes.append("ready: gauge %s; button text '%s'" % [JSON.stringify(lim.get("abilities", [])), hud.fire_button.text])
            var events0: int = (cb.get("events", []) as Array).size()
            await tap(KEY_L)
            var seen: Array = []
            var t0 := Time.get_ticks_msec()
            while Time.get_ticks_msec() - t0 < 9000:
                await frame()
                var cb2 = main.state.get("combat")
                if cb2 is Dictionary:
                    for ev in cb2.get("events", []):
                        var k := "%s/%s" % [str(ev.get("kind")), str(ev.get("tick"))]
                        if str(ev.get("kind")).begins_with("limit") and not seen.any(func(x): return x.k == k): seen.append({"k": k, "detail": ev.get("detail"), "actor": ev.get("actorId"), "ability": ev.get("abilityId")})
                if seen.size() > 0 and Time.get_ticks_msec() - t0 > 1200 and not cur.has("castShot"):
                    cur["castShot"] = true
                    await photo("lb-cast")
            cur["limitEvents"] = seen
            await photo("lb-after")
            break
    cur["gaugeLog"] = gauge_log
    cur.notes.append("fired: %s" % str(fired))
    if not fired: gap("the gauge never showed a ready limit break within 150 s")
    end_step()

func _packs() -> void:
    begin("teleport-menu", "Pressed T (teleport list) in the field, took the first row (a real teleport with its fee).")
    await tap(KEY_T)
    var rec := await _menu_pick(false, "teleport")
    cur["detail"] = rec
    await wait_for(func(): return _territory_id() == 130 and ready_anywhere(), 120.0)
    await frames_n(60)
    await photo("teleport-arrived")
    end_step()
    await _arrive("pack-s1t1", 128)
    await _arrive("pack-f1t1", 132)
    await _arrive("pack-s1f1", 134)
    await _arrive("pack-w1f3", 145)

func _story() -> void:
    # ---- 66130
    begin("66130-guide", "Pressed G (前往) and J (journal) with 66130 available; looked at the marker and journal.")
    var row := await press_goto("66130-goto")
    cur.notes.append("goto: " + JSON.stringify(row))
    cur.notes.append("marker: %s label '%s' tracker: %s" % [str(main.guide.marker_native), main.guide.marker_label, main.guide.tracker_text()])
    await journal_frame("66130-journal")
    end_step()
    if stop_here("66130-guide"): return
    begin("66130-accept", "Walked to the issuer, clicked him, answered the offer window (接受) and read the scenes with Space.")
    var rec := await goto_and_talk(1003987, "66130-wymond", 0)
    cur["detail"] = rec
    expect_quest(66130, true, "after accepting")
    var g = quests().get("guide")
    if g is Dictionary: cur.notes.append("guide after accept: %s -> %s (%s)" % [str(g.get("questName")), str(g.get("targetName")), str(g.get("text"))])
    await photo("66130-accepted")
    end_step()
    if stop_here("66130-accept"): return
    begin("66130-turn-in", "Pressed G for the next target, walked to Momodi, clicked her, took the reward window (完成).")
    row = await press_goto("66130-goto-momodi")
    rec = await goto_and_talk(1003988, "66130-momodi", 0)
    cur["detail"] = rec
    expect_quest(66130, false, "after the turn-in")
    await photo("66130-done")
    end_step()
    if stop_here("66130-turn-in"): return
    await _chain("66106")

func finish() -> void:
    var report := {"tool": "tests/client/StoryE2ECheck.gd", "scope": "Rendered Godot client against a real authority (Release server DLL), scripted walking and real input events for scenes. Not human play; timings not judged.",
        "problems": problems, "gaps": gaps, "steps": steps, "shots": shots, "interactionLog": main.interaction_log, "gotoLog": main.goto_log, "travelLog": main.travel_log,
        "readyLog": main.ready_log, "npcStats": main.npcs.evidence(), "frameMsSample": frames.slice(0, 0)}
    var file := FileAccess.open(out_dir + "/check.json", FileAccess.WRITE)
    file.store_string(JSON.stringify(report, " "))
    file.close()
    print(JSON.stringify({"problems": problems, "gaps": gaps.size(), "out": out_dir}))
    await process_frame
    quit(0 if problems.is_empty() else 1)
