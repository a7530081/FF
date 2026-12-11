extends SceneTree

# Rendered check of the full-size Ul'dah town (TerritoryTown.gd) through the normal game entrance:
# session -> new Thaumaturge (birth city Ul'dah) -> town, with the server-authoritative Territory location
# (state.territory, `town-move`). From the server spawn it walks a scripted route to each of the 7 original
# ExitRanges of w1t1 (one freshly created character per exit, so every leg starts at the spawn), crosses into
# 131 and back, enters the field through the 140 exit and returns, checks that the 141 exit is refused, and
# checks the town services. The walker drives Main's own town movement (_move_in_town -> town-move to the
# authority + LocalPredictor on TerritoryCollision); it never teleports. Exits/transfers are the server's.
# Routes: tests/client/data/w1t{1,2}-routes.json from `Reimagined.Geometry.Checks --export-routes`
# (A* over the PCB-derived walk graph, every node; engineering data, not a navmesh).
# Run with tools/perf/Run-TerritoryTownCheck.ps1 (starts an isolated authority on 17431). Args after `--`:
#   <base url> [--label=<name>] [--exits=<i,j,..>] [--no-field]
# Writes evidence/territories/w1t1/<label>/check.json and screenshots.

var main
var out_dir := ""
var problems: Array = []
var frames: Array = []          # per-frame samples
var phase := "boot"
var phases: Dictionary = {}
var routes_out: Array = []
var features: Array = []
var shots: Array = []
var last_usec := 0
var floor_max_error := 0.0
var floor_samples := 0
var routes: Dictionary = {}
var arg_exits: Array = []
var skip_field := false
var dungeon_only := false
var shot_dir := ""        # screenshots of another territory go to its own evidence folder (w1t2)
var lying_done := false

func _initialize() -> void:
    call_deferred("_run")

func expect(condition: bool, label: String) -> bool:
    if not condition:
        problems.append(label)
        printerr(label)
    return condition

func frame() -> void:
    await process_frame
    var now := Time.get_ticks_usec()
    var ms := (now - last_usec) / 1000.0 if last_usec > 0 else 0.0
    last_usec = now
    var sample := {"t": now / 1000000.0, "ms": snappedf(ms, 0.01), "phase": phase}
    if main != null:
        # Cover state at the start of this frame = what the previous frame (the one `ms` measures) drew. coverPrev = the frame before that.
        var cover_main: bool = main.scene_cover.visible
        var cover_town: bool = main.town != null and main.town.get("_overlay") != null and main.town._overlay.visible
        sample["page"] = main.page
        sample["cover"] = cover_main or cover_town
        sample["coverMain"] = cover_main
        sample["coverTown"] = cover_town
        if not frames.is_empty(): sample["coverPrev"] = frames[-1].get("cover", false)
    if main != null and main.town != null and main.page == "town" and main.town.has_method("update"):
        var town = main.town
        sample["territory"] = town.current_id
        sample["pos"] = [snappedf(main.town_position.x, 0.001), snappedf(main.town_position.y, 0.001), snappedf(main.town_position.z, 0.001)]
        var stats: Dictionary = town.stream_stats()
        if not stats.get("attachedThisFrame", []).is_empty(): sample["attached"] = stats.attachedThisFrame.size()
        sample["attachMs"] = snappedf(float(stats.get("attachMsecThisFrame", 0.0)), 0.01)
        sample["loading"] = town.loading
        if town.has_method("authority_active") and town.authority_active() and main.predictor.initialized:
            sample["predErr"] = snappedf(main.predictor.last_error, 0.001)
            if phase == "steady":
                var pr = main.predictor
                var server_now: float = main.clock.server_now(main._seconds())
                sample["dbg"] = {"since": snappedf(pr.since_intent_change, 0.001), "ahead": snappedf(server_now - pr.server_tick, 0.01), "svel": str(pr.server_velocity),
                    "spos": str(pr.server_position), "pos": str(pr.position), "rate": main.clock.rate, "delay": snappedf(pr.input_delay, 0.001), "speed": main.local_speed}
        # Drawn character height against the pack floor under it.
        var col = town.collision()
        if not town.loading and col != null and col.is_ready() and main.actors.has(main.character_id):
            var actor: Node3D = main.actors[main.character_id]
            var feet: Vector3 = main.town_position + town.origin
            var y: float = col.floor_below(feet.x, feet.y, feet.z, 0.6, 3.0)
            if is_finite(y):
                var err := absf(actor.position.y + town.origin.y - y)
                floor_samples += 1
                if err > floor_max_error: floor_max_error = err
                sample["floorErr"] = snappedf(err, 0.0001)
    frames.append(sample)

func frames_n(n: int) -> void:
    for i in n: await frame()

func wait_page(page: String, seconds: float = 25.0) -> bool:
    var end := Time.get_ticks_msec() + int(seconds * 1000)
    while main.page != page and Time.get_ticks_msec() < end: await frame()
    return expect(main.page == page, "Expected page %s, got %s (%s)" % [page, main.page, main.status.text])

func wait_loaded(seconds: float = 30.0) -> bool:
    var end := Time.get_ticks_msec() + int(seconds * 1000)
    while (main.town == null or main.town.loading or main.page != "town") and Time.get_ticks_msec() < end: await frame()
    await frames_n(3)
    return expect(main.town != null and not main.town.loading, "Territory did not finish loading")

func photo(name: String) -> void:
    if DisplayServer.get_name() == "headless": return
    for i in 3: await frame()
    # Frames spent saving PNGs are kept out of the walking phases' statistics.
    var resume := phase
    phase = "photo"
    await RenderingServer.frame_post_draw
    var path := (shot_dir if not shot_dir.is_empty() else out_dir) + "/" + name + ".png"
    if expect(root.get_texture().get_image().save_png(path) == OK, "Screenshot " + name):
        shots.append({"file": name + ".png", "territory": main.town.current_id if main.town != null and main.town.has_method("update") else 0,
            "position": str(main.town_position), "page": main.page})
    await frame()
    phase = resume

func key(code: int) -> void:
    var event := InputEventKey.new()
    event.physical_keycode = code
    event.pressed = true
    main._unhandled_input(event)

# Walk a list of native waypoints with Main's town movement. Returns a record.
func walk(points: Array, label: String, stop_when: Callable = Callable()) -> Dictionary:
    var town = main.town
    var record := {"label": label, "waypoints": points.size(), "stuck": [], "metres": 0.0, "seconds": 0.0, "ended": "route-end"}
    var started := Time.get_ticks_msec()
    var index := 1
    var last_progress := Time.get_ticks_msec()
    var last_pos: Vector3 = main.town_position
    var stucks := 0
    var mid_taken := false
    var start_territory: int = town.current_id
    while index < points.size():
        if stop_when.is_valid() and stop_when.call():
            record.ended = "event"
            break
        if main.page != "town" or town.current_id != start_territory or town.loading:
            record.ended = "left-territory"
            break
        if Time.get_ticks_msec() - started > 180000:
            record.ended = "timeout"
            break
        var target: Vector3 = Vector3(points[index][0], points[index][1], points[index][2]) - town.origin
        var flat := Vector2(target.x - main.town_position.x, target.z - main.town_position.z)
        # With the authority the predicted position is reconciled every frame; 0.1 m keeps it from circling.
        if flat.length() < (0.1 if authority() else 0.01):
            index += 1
            if not mid_taken and index >= points.size() / 2:
                mid_taken = true
                await photo(label + "-mid")
            continue
        var dt := clampf(main.get_process_delta_time(), 0.001, 0.1)   # the engine frame delta (last_usec was just reset by frame())
        var speed: float = main.local_speed if authority() and main.local_speed > 0.0 else town.SPEED
        var amount := minf(1.0, flat.length() / (speed * dt))
        var before: Vector3 = main.town_position
        main._move_in_town(flat.normalized() * amount, dt)
        record.metres += before.distance_to(main.town_position)
        if main.town_position.distance_to(last_pos) > 0.05:
            last_pos = main.town_position
            last_progress = Time.get_ticks_msec()
        elif Time.get_ticks_msec() - last_progress > 2000:
            record.stuck.append({"waypoint": index, "at": str(main.town_position + town.origin), "target": points[index]})
            stucks += 1
            index += 1
            last_progress = Time.get_ticks_msec()
            if stucks >= 3:
                record.ended = "stuck"
                break
        await frame()
    record.seconds = (Time.get_ticks_msec() - started) / 1000.0
    record.metres = snappedf(record.metres, 0.1)
    record.end = str(main.town_position + town.origin) if main.page == "town" else main.page
    if authority():
        main._move_in_town(Vector2.ZERO, 0.016)
        var own = main.state.get("territory", {}).get("self", {}) if main.state.get("territory") is Dictionary else {}
        if own is Dictionary and own.has("x"): record["authorityEnd"] = str(Vector3(own.x, own.y, own.z))
    return record

func authority() -> bool:
    return main.town != null and main.town.has_method("authority_active") and main.town.authority_active()

# Every exit leg starts at the server spawn: a new character enters the town normally (same account).
var character_count := 0
func fresh_character() -> bool:
    character_count += 1
    await main._create_character("全城驗證%d" % character_count, "THM")
    var end := Time.get_ticks_msec() + 30000
    while Time.get_ticks_msec() < end:
        await frame()
        var t = main.state.get("territory")
        if main.page == "town" and t is Dictionary and str(main.state.character.career.characterId) == main.character_id \
                and main.predictor.initialized and not main.town.loading and int(t.territoryId) == main.town.current_id \
                and (main.town_position + main.town.origin).distance_to(Vector3(t.self.x, t.self.y, t.self.z)) < 0.05:
            await frames_n(10)
            return true
    return expect(false, "Fresh character %d did not reach the town spawn" % character_count)

func route_to(bg: String, start_index: int, exit_id: String) -> Array:
    for route in routes[bg].starts[start_index].routes:
        if str(route.exit) == exit_id: return route.points
    return []

func _phase(name: String) -> void:
    phase = name
    if not phases.has(name): phases[name] = true

func _run() -> void:
    var args := OS.get_cmdline_user_args()
    var label := "town-client"
    for a in args:
        if a.begins_with("--label="): label = a.trim_prefix("--label=")
        if a.begins_with("--exits="):
            for s in a.trim_prefix("--exits=").split(","): arg_exits.append(int(s))
        if a == "--no-field": skip_field = true
        if a == "--dungeon-only": dungeon_only = true
    DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
    main = load("res://Main.tscn").instantiate()
    root.add_child(main)
    main.automated_check = true
    main.api.base_url = args[0]
    out_dir = main.project_root + "/evidence/territories/w1t1/" + label
    DirAccess.make_dir_recursive_absolute(out_dir)
    for bg in ["w1t1", "w1t2"]:
        routes[bg] = JSON.parse_string(FileAccess.get_file_as_string(main.project_root + "/tests/client/data/%s-routes.json" % bg))
    var login = await main.api.request("/api/session", {})
    main.api.token = login.token
    main.catalog = await main.api.request("/api/catalog")
    main.adventure = await main.api.request("/api/adventure")
    for skill in main.catalog.abilities: main.abilities[skill.id] = skill
    _phase("enter")
    var entered := Time.get_ticks_msec()
    await main._create_character("全城驗證", "THM")
    if not await wait_page("town"):
        await finish(label)
        return
    var town = main.town
    if not expect(town.has_method("update"), "Ul'dah did not use TerritoryTown"):
        await finish(label)
        return
    await wait_loaded()
    var t0 = main.state.get("territory")
    features.append({"feature": "server-authoritative position source", "ok": authority(), "territory": t0.get("territoryId") if t0 is Dictionary else null,
        "serverSelf": t0.get("self", {}).duplicate() if t0 is Dictionary else null, "speed": t0.get("speed") if t0 is Dictionary else null})
    expect(authority(), "state.territory is missing: the town runs on the local fallback")
    var spawn_native: Vector3 = main.town_position + town.origin
    features.append({"feature": "normal entry and loading", "ok": not town.loading, "secondsFromCreateToPlayable": (Time.get_ticks_msec() - entered) / 1000.0,
        "loadLog": town.load_log, "spawnNative": str(spawn_native), "territory": town.current_id})
    _phase("spawn")
    await frames_n(30)
    await photo("spawn")
    var music: Dictionary = main.native_music.territory_selection
    features.append({"feature": "territory music at spawn", "ok": main.native_music.territory_mode and int(music.get("bgmId", 0)) == 44,
        "selection": music, "cue": main.native_music.cue})
    expect(int(music.get("bgmId", 0)) == 44, "Spawn plaza music is not BGM 44: %s" % [music])
    # Camera occlusion: the camera eye must not sit behind a solid face from the look point.
    await _services(town)
    await _services_tail(town)
    # Exits.
    var exits: Array = [] if dungeon_only else town.exits()
    for i in exits.size():
        if not arg_exits.is_empty() and not arg_exits.has(i): continue
        var exit: Dictionary = exits[i]
        if skip_field and not town.TERRITORY_BG.has(int(exit.territoryType)): continue
        _phase("reset")
        if not await fresh_character(): continue
        _phase("route-%d-%d" % [i, exit.territoryType])
        var points := route_to("w1t1", 0, exit.id)
        if not expect(not points.is_empty(), "No route to exit %s" % exit.id): continue
        var near_taken := [false]
        var rec := await walk(points, "exit%d-%d" % [i, exit.territoryType], func():
            if not near_taken[0] and Vector2(main.town_position.x + town.origin.x, main.town_position.z + town.origin.z).distance_to(Vector2(exit.centre.x, exit.centre.z)) < 7.0:
                near_taken[0] = true
            return false)
        rec["exit"] = exit.id
        rec["territoryType"] = exit.territoryType
        print("leg %d -> %d walked: %s %s, page %s, territory %d" % [i, exit.territoryType, rec.ended, rec.end, main.page, town.current_id])
        rec["placeName"] = exit.placeName
        await _after_exit(i, exit, rec)
        routes_out.append(rec)
        print("leg %d done: %s" % [i, JSON.stringify(rec).left(300)])
    await _totorak()
    await finish(label)

# Toto-Rak (default route) from town: original f1r1 scene + collision when the route view has the binding.
func _totorak() -> void:
    _phase("dungeon-reset")
    if not await fresh_character(): return
    _phase("dungeon-enter")
    var t0 := Time.get_ticks_msec()
    await main._command("enter", {"buildId": "thm.foundation"})
    if not await wait_page("dungeon", 30.0): return
    var end := Time.get_ticks_msec() + 20000
    while (main.dungeon_collision == null or not main.dungeon_collision.is_ready()) and Time.get_ticks_msec() < end: await frame()
    var collision_s := (Time.get_ticks_msec() - t0) / 1000.0
    # The base pack carries the terrain plates; Toto-Rak has no loading cover, so record how long the arena is
    # shown without its floor and take the shots after it attached.
    await photo("totorak-before-base")
    end = Time.get_ticks_msec() + 30000
    while main.dungeon_stream != null and is_instance_valid(main.dungeon_stream) and not main.dungeon_stream._cells.has("base") and Time.get_ticks_msec() < end: await frame()
    var base_s := (Time.get_ticks_msec() - t0) / 1000.0
    await frames_n(120)
    var rec := {"feature": "Toto-Rak on f1r1 (route collision binding)", "binding": main.dungeon_binding.duplicate(),
        "secondsToCollisionReady": collision_s, "secondsToBaseAttached": base_s,
        "baseAttached": main.dungeon_stream != null and is_instance_valid(main.dungeon_stream) and main.dungeon_stream._cells.has("base"),
        "collisionReady": main.dungeon_collision != null and main.dungeon_collision.is_ready(),
        "streamStats": main.dungeon_stream.stats.duplicate() if main.dungeon_stream != null else {}}
    await photo("totorak-arrival")
    # Walk with the ordinary combat move command and compare the drawn feet with the authority's y.
    _phase("dungeon-walk")
    var worst := 0.0
    var samples := 0
    var enemies_y := []
    for k in 240:
        var dir := Vector2(1, 0).rotated(k / 240.0 * TAU)
        if k % 6 == 0: main._command("move", {"x": dir.x, "z": dir.y})
        await frame()
        if main.actors.has(main.character_id):
            var drawn: float = main.actors[main.character_id].position.y
            worst = maxf(worst, absf(drawn - main.own_server_y))
            samples += 1
    main._command("move", {"x": 0.0, "z": 0.0})
    await frames_n(30)
    for enemy in main.state.get("combat", {}).get("enemies", []):
        enemies_y.append(enemy.position.get("y"))
    rec["ownDrawnVsServerYMaxM"] = snappedf(worst, 0.001)
    rec["samples"] = samples
    rec["enemySnapshotY"] = enemies_y
    rec["ok"] = not main.dungeon_binding.is_empty() and rec.collisionReady and rec.baseAttached
    features.append(rec)
    expect(rec.ok, "Toto-Rak did not use the f1r1 territory")
    expect(rec.baseAttached, "f1r1 base pack (terrain plates) not attached within 30 s of the collision")
    await photo("totorak-walk")

func _after_exit(i: int, exit: Dictionary, rec: Dictionary) -> void:
    var town = main.town
    var dest: int = exit.territoryType
    # The authority acts on its own (slightly later) position: give it up to 3 s after the walk ends.
    var settle_end := Time.get_ticks_msec() + 3000
    while Time.get_ticks_msec() < settle_end and main.page == "town" and town.current_id == 130:
        var tt = main.state.get("territory")
        if tt is Dictionary and tt.get("occupiedExit") is Dictionary: break
        await frame()
    if town.TERRITORY_BG.has(dest):
        await frames_n(5)
        rec["transferred"] = town.current_id == dest
        if not expect(town.current_id == dest, "Exit %d did not transfer to %d (ended %s at %s)" % [i, dest, rec.ended, rec.end]): return
        var t0 := Time.get_ticks_msec()
        await wait_loaded()
        rec["transferLoadSeconds"] = (Time.get_ticks_msec() - t0) / 1000.0
        var arrival: Vector3 = main.town_position + town.origin
        var pop: Vector3 = town._pop_native(dest, int(exit.destination.destInstanceId))
        rec["arrivalNative"] = str(arrival)
        rec["arrivalPopRangeDistance"] = snappedf(Vector2(arrival.x, arrival.z).distance_to(Vector2(pop.x, pop.z)), 0.001)
        await frames_n(20)
        await photo("exit%d-arrive-%d" % [i, dest])
        rec["musicAfterTransfer"] = main.native_music.territory_selection.get("bgmId", 0)
        if dest == 131 and not lying_done:
            lying_done = true
            shot_dir = main.project_root + "/evidence/territories/w1t2/" + out_dir.get_file()
            DirAccess.make_dir_recursive_absolute(shot_dir)
            await _posed_closeup(town, 2654305, "lying", "event_base_lie_suffering, base 1001658 (131)")
            shot_dir = ""
            var back_points := _path_to_local(town, pop - town.origin, 0.3)
            if not back_points.is_empty(): await walk(back_points, "back-to-pop")
        # Walk back to 130 through the nearest 131 exit to 130 from this arrival.
        var start_index := -1
        for s in routes["w1t2"].starts.size():
            var st: Array = routes["w1t2"].starts[s].start
            if Vector2(st[0], st[2]).distance_to(Vector2(pop.x, pop.z)) < 0.05: start_index = s
        if not expect(start_index >= 0, "No w1t2 route start for %s" % pop): return
        var best: Array = []
        var best_exit := ""
        for route in routes["w1t2"].starts[start_index].routes:
            if int(route.territoryType) != 130 or not route.ok: continue
            if best.is_empty() or route.points.size() < best.size():
                best = route.points
                best_exit = route.exit
        var back := await walk(best, "exit%d-return" % i)
        back["exit"] = best_exit
        rec["return"] = back
        expect(town.current_id == 130, "Did not return to 130 from exit %d (ended %s)" % [i, back.ended])
        await wait_loaded()
        await frames_n(20)
        await photo("exit%d-back-130" % i)
        rec["returnArrivalNative"] = str(main.town_position + town.origin)
        return
    var ter = main.state.get("territory")
    var occupied = ter.get("occupiedExit") if ter is Dictionary else null
    rec["serverExit"] = occupied.duplicate() if occupied is Dictionary else null
    rec["exitHint"] = main.town_hint.text
    if occupied is Dictionary and str(occupied.get("action", "")) == "unavailable":
        # 141 is not built: the authority refuses it and the character stays in town.
        await frames_n(30)
        rec["refused"] = main.page == "town" and town.current_id == 130
        expect(rec.refused, "Unavailable exit %d moved the character" % i)
        await photo("exit%d-unavailable-%d" % [i, dest])
        return
    # Field exits: the authority performs the field-enter rule. Since 2026-12-05 the 140 exit (action "territory")
    # hands the character to the seamless field world (state.world, mode "field"; docs/server-v31.md). Its client
    # presentation is not part of this town work: record the hand-over and the page Main shows, then leave.
    var t1 := Time.get_ticks_msec()
    var end_ms := t1 + 25000
    while main.page != "field" and not (main.state.get("world") is Dictionary) and Time.get_ticks_msec() < end_ms: await frame()
    var world = main.state.get("world")
    if world is Dictionary:
        rec["seamlessField"] = {"territoryId": int(world.get("territoryId", 0)), "bgName": str(world.get("bgName", "")), "mode": str(main.state.get("mode", "")), "clientPage": main.page,
            "coverUp": main.scene_cover.active,
            "note": "Authority entered the seamless field world; this check leaves at once (mid-load). The field itself is checked by TerritoryFieldCheck.gd."}
        rec["fieldEntered"] = int(world.get("territoryId", 0)) == dest
        expect(rec.fieldEntered, "Exit %d entered field world %s, expected %d" % [i, str(world.get("territoryId")), dest])
        rec["fieldLoadSeconds"] = (Time.get_ticks_msec() - t1) / 1000.0
        await frames_n(30)
        await photo("exit%d-seamless-field-%d" % [i, rec.seamlessField.territoryId])
    else:
        rec["fieldEntered"] = await wait_page("field")
        if not rec.fieldEntered: return
        rec["fieldZone"] = int(main.state.field.zoneId)
        rec["fieldLoadSeconds"] = (Time.get_ticks_msec() - t1) / 1000.0
        await frames_n(30)
        await photo("exit%d-field-%d" % [i, rec.fieldZone])
    await main._command("field-leave")
    if not await wait_page("town"): return
    await wait_loaded()
    var back_native: Vector3 = main.town_position + town.origin
    var pop: Vector3 = town._pop_native(town.current_id, int(exit.destination.returnInstanceId))
    rec["returnPopRangeDistance"] = snappedf(Vector2(back_native.x, back_native.z).distance_to(Vector2(pop.x, pop.z)), 0.001)
    rec["returnTerritory"] = town.current_id
    await frames_n(20)
    await photo("exit%d-field-return" % i)
    expect(not main.town_gate_requested, "Field re-entered on return through exit %d" % i)

const STATION_IDS := ["quest", "guild", "gear", "route", "aetheryte"]

# Native waypoints for walk() from the character's feet to within `reach` metres of a town-local goal (A* on the territory's
# collision; engineering helper, see TerritoryTown.path_astar). Empty when none was found.
func _path_to_local(town, goal: Vector3, reach: float) -> Array:
    var start: Vector3 = main.town_position
    var path: Array = town.path_astar(start, goal, reach)
    var points: Array = []
    if path.is_empty(): return points
    points.append([start.x + town.origin.x, start.y + town.origin.y, start.z + town.origin.z])
    for q in path: points.append([q.x + town.origin.x, q.y + town.origin.y, q.z + town.origin.z])
    return points

func _server_station(id: String) -> Dictionary:
    if main.state.get("territory") is Dictionary:
        for st in main.state.territory.get("stations", []):
            if str(st.id) == id: return st.duplicate()
    return {}

func _station_marker_check(town, id: String) -> Dictionary:
    # The prompt marker / resident of the station stands at the server position (town-local).
    var target: Vector3 = town.station_position(id)
    var node = town._home_root.get_node_or_null("Station_" + id) if town._home_root != null else null
    var marker = town.markers.get(id)
    var at: Vector3 = node.position if node != null else (marker.position - Vector3.UP * 6.5 if id == "aetheryte" and marker != null else Vector3.INF)
    return {"stationLocal": str(target), "markerNodeLocal": str(at), "markerOffsetM": snappedf(Vector2(at.x - target.x, at.z - target.z).length(), 0.001) if at != Vector3.INF else null,
        "adoptedOriginalNpc": town.adopted.has(id), "markerText": marker.text if marker != null else ""}

func _services(town) -> void:
    _phase("services")
    # Refusal first: from the spawn the aethernet shard 33 is far out of range; the authority's one-line detail is shown.
    await main._command("town-aethernet", {"aetheryteId": 33})
    await frames_n(5)
    features.append({"feature": "town-aethernet refusal shown as one line", "ok": not main.status.text.is_empty() and main.page == "town" and main.api.last_reason == "aethernet-not-in-range",
        "reason": main.api.last_reason, "statusText": main.status.text})
    expect(main.api.last_reason == "aethernet-not-in-range" and not main.status.text.is_empty(), "Out-of-range aethernet: reason '%s', status '%s'" % [main.api.last_reason, main.status.text])
    await photo("aethernet-refusal")
    var plaza_back: Array = []
    for id in STATION_IDS:
        var target: Vector3 = town.station_position(id)
        var server_station := _server_station(id)
        var rng := float(server_station.get("range", 2.5))
        var rec := {"id": id, "serverStation": server_station, "marker": _station_marker_check(town, id)}
        _phase("services-walk")
        var points := _path_to_local(town, target, maxf(rng * 0.6, 1.0))    # the walker may stop up to ~1 m short of the path end
        rec["pathPoints"] = points.size()
        if points.is_empty():
            rec["note"] = "no walkable path within the search bound to %s of the server point" % str(rng)
            features.append({"feature": "station " + id, "ok": false, "walk": rec})
            expect(false, "No path to station %s" % id)
            continue
        var leg := await walk(points, "station-" + id)
        rec["walk"] = leg
        _phase("services")
        var in_range_wait := Time.get_ticks_msec()
        await frames_n(30)
        while town.nearest_station(main.town_position) != id and Time.get_ticks_msec() - in_range_wait < 3000:
            main._move_in_town(Vector2.ZERO, 0.016)
            await frame()
        rec["inRangeWaitSeconds"] = (Time.get_ticks_msec() - in_range_wait) / 1000.0
        var nearest: String = town.nearest_station(main.town_position)
        rec["marker"] = _station_marker_check(town, id)
        rec["hint"] = main.town_hint.text
        rec["distanceToServerPointM"] = snappedf(Vector2(main.town_position.x - target.x, main.town_position.z - target.z).length(), 0.01)
        key(KEY_E)
        await frames_n(40)
        var ok: bool = main.town_station == id
        var detail := {}
        if id == "gear":
            var gear_found := false
            for section in main.panel.find_children("*", "VBoxContainer", true, false):
                if section.get_script() == preload("res://GearRoom.gd"): gear_found = true
            detail["gearRoom"] = gear_found
            ok = ok and gear_found
        if id == "aetheryte":
            detail["exploreButton"] = main.panel.find_child("TownCrystalExplore", true, false) != null
            detail["hordeButton"] = main.panel.find_child("TownCrystalHorde", true, false) != null
            detail["aethernetMenuOpen"] = main.aethernet_menu_open
            detail["menuRows"] = main.scene_window.choice_box.get_children().filter(func(c): return c is Button).map(func(c): return c.text)
            ok = ok and detail.exploreButton and detail.aethernetMenuOpen and detail.menuRows.size() >= 3
        await photo("station-" + id)
        features.append({"feature": "station " + id, "ok": ok, "nearest": nearest, "walk": rec, "detail": detail, "header": main.header.text, "serverStation": _server_station(id)})
        expect(ok, "Station %s did not open (nearest=%s)" % [id, nearest])
        if id == "aetheryte":
            await _aethernet_tour(town)
        else:
            key(KEY_ESCAPE)
            await frames_n(5)
        if id == "guild": await _posed_closeup(town, 3840437, "doze", "emote/s_doze, 凱凱扎尼 1001678")
    key(KEY_ESCAPE)
    await frames_n(5)

# Key press through the viewport (the window and every _unhandled_input see it, unlike key(), which calls Main directly).
func _real_key(code: Key) -> void:
    for down in [true, false]:
        var event := InputEventKey.new()
        event.physical_keycode = code
        event.keycode = code
        event.pressed = down
        Input.parse_input_event(event)
    await frame()

func _aethernet_entry(point_id: int) -> Dictionary:
    if main.state.get("territory") is Dictionary:
        for p in main.state.territory.get("aethernet", []):
            if int(p.aetheryteId) == point_id: return p.duplicate()
    return {}

# Picks `point_id` in the open aethernet menu and follows the travel: authority position, predicted position, cover.
func _aethernet_choose(town, point_id: int, label: String) -> Dictionary:
    var here: int = town.aethernet_here()
    var targets: Array = town.aethernet_targets(here)
    var index := -1
    for i in targets.size():
        if int(targets[i].id) == point_id: index = i
    var rec := {"from": here, "to": point_id, "rows": targets.map(func(p): return p.name), "index": index, "menuOpen": main.aethernet_menu_open}
    if index < 0:
        rec["error"] = "destination not listed"
        return rec
    var log_before: int = main.aethernet_log.size()
    var t0 := Time.get_ticks_msec()
    main.scene_window.chosen.emit(index)
    var end := t0 + 10000
    while main.aethernet_log.size() <= log_before and Time.get_ticks_msec() < end: await frame()
    rec["command"] = main.aethernet_log[-1] if main.aethernet_log.size() > log_before else {}
    # Settled: not loading and the predicted position agrees with the authority's.
    var settle_end := Time.get_ticks_msec() + 15000
    var max_gap := 0.0
    while Time.get_ticks_msec() < settle_end:
        await frame()
        var t = main.state.get("territory")
        if not t is Dictionary: continue
        var gap: float = (main.town_position + town.origin).distance_to(Vector3(t.self.x, t.self.y, t.self.z))
        max_gap = maxf(max_gap, gap)
        if not town.loading and gap < 0.3 and Time.get_ticks_msec() - t0 > 600: break
    rec["settleSeconds"] = (Time.get_ticks_msec() - t0) / 1000.0
    var self_now: Dictionary = main.state.territory.self
    var entry := _aethernet_entry(point_id)
    rec["serverSelf"] = [self_now.x, self_now.y, self_now.z]
    rec["distanceToPointM"] = entry.get("distance")
    rec["pointRange"] = entry.get("range")
    rec["inRangeAfter"] = entry.get("inRange")
    rec["predictedMinusServerM"] = snappedf((main.town_position + town.origin).distance_to(Vector3(self_now.x, self_now.y, self_now.z)), 0.01)
    rec["coverDuringTravel"] = frames.slice(-int((Time.get_ticks_msec() - t0) / 8.0)).any(func(f): return f.get("cover", false)) if false else null
    rec["maxPredictedGapM"] = snappedf(max_gap, 0.1)
    await frames_n(30)
    await photo(label)
    return rec

func _aethernet_tour(town) -> void:
    _phase("aethernet")
    var tour := {"feature": "aethernet menu (SelectString shell) and travel", "legs": []}
    var rows: Array = main.scene_window.choice_box.get_children().filter(func(c): return c is Button).map(func(c): return c.text)
    tour["menuAtCrystal"] = rows
    tour["shellKind"] = main.scene_window.shell_kind
    # Escape closes the menu (through the viewport, not Main directly), E opens it again.
    await _real_key(KEY_ESCAPE)
    await frames_n(5)
    tour["escapeClosed"] = not main.aethernet_menu_open
    key(KEY_E)
    await frames_n(10)
    tour["reopened"] = main.aethernet_menu_open
    var leg1 := await _aethernet_choose(town, 33, "aethernet-arrived-33")
    tour.legs.append(leg1)
    await frames_n(30)
    # At the shard: its own prompt, then the menu with the other points.
    var wait_end := Time.get_ticks_msec() + 3000
    while town.nearest_station(main.town_position) != "aethernet" and Time.get_ticks_msec() < wait_end:
        main._move_in_town(Vector2.ZERO, 0.016)
        await frame()
    tour["nearestAtShard33"] = town.nearest_station(main.town_position)
    tour["hintAtShard33"] = main.town_hint.text
    key(KEY_E)
    await frames_n(30)
    tour["shardMenuOpen"] = main.aethernet_menu_open
    tour["shardMenuRows"] = main.scene_window.choice_box.get_children().filter(func(c): return c is Button).map(func(c): return c.text)
    await photo("aethernet-shard-menu")
    if main.aethernet_menu_open:
        var leg2 := await _aethernet_choose(town, 34, "aethernet-arrived-34")
        tour.legs.append(leg2)
        # Same point: refused by the authority with its own one-line hint.
        await frames_n(30)
        await main._command("town-aethernet", {"aetheryteId": 34})
        tour["sameCommand"] = {"reason": main.api.last_reason, "status": main.status.text}
        await frames_n(5)
        await photo("aethernet-same-point")
    var ok: bool = tour.get("escapeClosed", false) and tour.get("reopened", false) and tour.legs.size() == 2 and tour.legs.all(func(l): return l.get("command", {}).get("accepted", false) and l.get("distanceToPointM", 99.0) < 12.0)
    tour["ok"] = ok
    features.append(tour)
    expect(ok, "Aethernet tour: " + JSON.stringify(tour).left(600))
    if main.aethernet_menu_open: await _real_key(KEY_ESCAPE)

# Close-up from the side of a posed NPC (instance id), with the lowest joint height above the collision floor as the measure of
# floating or sinking, photographed with a test camera at the NPC's side near the ground.
func _posed_closeup(town, instance: int, label: String, note: String) -> void:
    _phase("posed-" + label)
    var p: Dictionary = main.npcs.placement_for(instance)
    if p.is_empty():
        features.append({"feature": "posed NPC " + label, "ok": false, "error": "no placement in the manifest of " + main.npcs.bg})
        expect(false, "No placement %d" % instance)
        return
    var goal: Vector3 = Vector3(float(p.position[0]), float(p.position[1]), float(p.position[2])) - town.origin
    var points := _path_to_local(town, goal, 3.2)
    var rec := {"feature": "posed NPC " + label, "note": note, "instance": instance, "name": p.get("name"), "pose": p.get("pose"), "placementNative": p.position}
    if not points.is_empty(): rec["walk"] = await walk(points, "posed-" + label)
    var drawn: bool = await _wait_until(func(): return main.npcs.node_for(instance) != null, 20.0)
    rec["drawn"] = drawn
    if not drawn:
        features.append(rec)
        expect(false, "Posed NPC %s not drawn" % label)
        return
    await frames_n(60)
    var holder: Node3D = main.npcs.node_for(instance)
    var visual: Node3D = holder.get_node("Visual")
    var col = town.collision()
    var floor_y: float = col.floor_below(float(p.position[0]), float(p.position[1]) + 0.3, float(p.position[2]), 0.6, 3.0)
    var skeleton: Skeleton3D = null
    if visual.has_meta("skeleton_path"): skeleton = visual.get_node_or_null(visual.get_meta("skeleton_path")) as Skeleton3D
    var lowest := INF
    var highest := -INF
    if skeleton != null:
        for b in skeleton.get_bone_count():
            var y: float = (skeleton.global_transform * skeleton.get_bone_global_pose(b).origin).y + town.origin.y
            lowest = minf(lowest, y)
            highest = maxf(highest, y)
    var clip := ""
    if visual.has_meta("animation_player_path"): clip = (visual.get_node(visual.get_meta("animation_player_path")) as AnimationPlayer).current_animation
    rec["clip"] = clip
    rec["placementY"] = snappedf(float(p.position[1]), 0.001)
    rec["collisionFloorY"] = snappedf(floor_y, 0.001) if is_finite(floor_y) else null
    rec["holderNativeY"] = snappedf(holder.global_position.y + town.origin.y, 0.001)
    rec["lowestJointY"] = snappedf(lowest, 0.001) if is_finite(lowest) else null
    rec["highestJointY"] = snappedf(highest, 0.001) if is_finite(highest) else null
    rec["lowestJointAboveFloorM"] = snappedf(lowest - floor_y, 0.001) if is_finite(lowest) and is_finite(floor_y) else null
    rec["placementAboveFloorM"] = snappedf(float(p.position[1]) - floor_y, 0.001) if is_finite(floor_y) else null
    # Side view: the camera stands on the NPC's right-hand side (holder +X), low, looking along the ground.
    var side: Vector3 = holder.global_transform.basis.x.normalized()
    var centre: Vector3 = holder.global_position + Vector3.UP * (0.35 if str(p.get("pose", "")).contains("lie") else 0.75)
    for k in [["a", 2.4], ["b", 1.3]]:
        var cam := Camera3D.new()
        main.add_child(cam)
        cam.fov = 38.0
        cam.look_at_from_position(centre + side * float(k[1]) + Vector3.UP * 0.12, centre)
        cam.make_current()
        await frames_n(6)
        await photo("posed-%s-side-%s" % [label, k[0]])
        cam.queue_free()
        main.camera.make_current()
        await frames_n(2)
    rec["ok"] = drawn and is_finite(floor_y)
    features.append(rec)
    expect(rec.ok, "Posed NPC %s: drawn %s floor %s" % [label, drawn, floor_y])

func _wait_until(cond: Callable, seconds: float) -> bool:
    var end := Time.get_ticks_msec() + int(seconds * 1000)
    while not cond.call() and Time.get_ticks_msec() < end: await frame()
    return cond.call()

func _services_tail(town) -> void:
    # Journal.
    key(KEY_J)
    await frames_n(10)
    features.append({"feature": "story journal (J)", "ok": main.journal.visible})
    expect(main.journal.visible, "Journal did not open")
    await photo("journal")
    key(KEY_J)
    await frames_n(5)
    # Camera occlusion sample: look point to eye must be clear of solid faces after following.
    var col = town.collision()
    # The orbit's own look point (TOWN_LOOK, turned by the orbit yaw).
    var tl: Vector3 = main.TOWN_LOOK
    var look: Vector3 = main.town_position + Vector3(tl.x, 0, tl.z).rotated(Vector3.UP, main.orbit.yaw_delta) + Vector3.UP * tl.y + town.origin
    var eye: Vector3 = main.camera.position + town.origin
    # From the character's head (the hook's ray origin), as the player sees it.
    look = main.town_position + Vector3.UP * 1.5 + town.origin
    var hit: bool = col.raycast(look, eye)
    features.append({"feature": "camera occlusion hook", "ok": main.orbit.occlusion.is_valid() and not hit, "eyeClearAtPlaza": not hit,
        "hitDistanceM": snappedf(col.ray_fraction * look.distance_to(eye), 0.01) if hit else null, "eyeDistanceM": snappedf(look.distance_to(eye), 0.01)})
    await _other_player(town)
    await _steady_walk(town)

# Prediction error under a constant held direction (what a held key produces), separate from the route
# walker, which re-aims every frame and so keeps the predictor's settle window open.
func _steady_walk(town) -> void:
    if not authority(): return
    _phase("steady")
    var dir := Vector2(1, 0)
    var errors := []
    var started := Time.get_ticks_msec()
    while Time.get_ticks_msec() - started < 5000:
        var dt := clampf(main.get_process_delta_time(), 0.001, 0.1)   # the engine frame delta (last_usec was just reset by frame())
        main._move_in_town(dir if Time.get_ticks_msec() - started < 2500 else -dir, dt)
        await frame()
        if Time.get_ticks_msec() - started > 600 and absf(Time.get_ticks_msec() - started - 2500) > 600:
            errors.append(main.predictor.last_error)
    main._move_in_town(Vector2.ZERO, 0.016)
    errors.sort()
    var tt = main.state.get("territory")
    features.append({"feature": "prediction error, constant held direction (2 x 2.5 s)", "ok": not errors.is_empty() and errors[errors.size() / 2] < 0.1,
        "samples": errors.size(), "medianM": errors[errors.size() / 2] if errors.size() else null, "p95M": errors[int(errors.size() * 0.95)] if errors.size() else null,
        "maxM": errors[-1] if errors.size() else null, "snapshotTick": tt.get("snapshotTick") if tt is Dictionary else null, "serverTick": main.state.get("serverTick")})

# Another character of the same account standing in town must appear through state.territory.people
# (SnapshotBuffer playback). It is created and walked over the API, not through this client.
func _other_player(town) -> void:
    _phase("people")
    var other = await main.api.request("/api/characters", {"requestId": main.api.operation_id(), "name": "同城旅人", "jobId": "THM", "appearance": {}})
    var other_id := str(other.get("career", {}).get("characterId", ""))
    var seen := false
    var moved := false
    var first := Vector3.INF
    if expect(not other_id.is_empty(), "Second character not created: %s" % main.api.last_error):
        var end := Time.get_ticks_msec() + 12000
        while Time.get_ticks_msec() < end:
            main.api.request("/api/command", {"requestId": main.api.operation_id(), "characterId": other_id, "kind": "town-move", "args": {"x": 0.0, "z": 1.0}})
            for k in 6: await frame()
            var node = main.actors.get("town:" + other_id)
            if node != null:
                seen = true
                if first == Vector3.INF: first = node.position
                elif node.position.distance_to(first) > 0.5: moved = true
            if moved: break
        main.api.request("/api/command", {"requestId": main.api.operation_id(), "characterId": other_id, "kind": "town-move", "args": {"x": 0.0, "z": 0.0}})
        await frames_n(10)
        await photo("other-player")
    var people = main.state.get("territory", {}).get("people", []) if main.state.get("territory") is Dictionary else []
    features.append({"feature": "other player in town (state.territory.people via SnapshotBuffer)", "ok": seen and moved, "drawn": seen, "drawnMoving": moved,
        "peopleInSnapshot": people.size()})

func finish(label: String) -> void:
    # Frame statistics per phase (vsync off; another process may load the CPU, see report).
    var by_phase := {}
    var all_ms: Array = []
    for f in frames:
        if f.ms <= 0: continue
        all_ms.append(f.ms)
        var key_name := str(f.phase)
        if not by_phase.has(key_name): by_phase[key_name] = []
        by_phase[key_name].append(f)
    var summary := {}
    for name in by_phase:
        var list: Array = by_phase[name]
        var ms: Array = list.map(func(x): return x.ms)
        ms.sort()
        var median: float = ms[ms.size() / 2]
        var threshold := maxf(33.3, 2.0 * median)
        var hitches := list.filter(func(x): return x.ms > threshold)
        summary[name] = {"frames": ms.size(), "medianMs": median, "p95Ms": ms[int(ms.size() * 0.95)], "p99Ms": ms[int(ms.size() * 0.99)], "maxMs": ms[-1],
            "hitchThresholdMs": threshold, "hitches": hitches.size(), "hitchesWithCellAttach": hitches.filter(func(x): return x.has("attached")).size(),
            "attachFrames": list.filter(func(x): return x.has("attached")).size()}
    var report := {"tool": "tests/client/TerritoryTownCheck.gd", "label": label, "renderer": RenderingServer.get_current_rendering_driver_name(),
        "adapter": RenderingServer.get_video_adapter_name(), "vsync": DisplayServer.window_get_vsync_mode(),
        "scope": "Rendered Godot client against a local authority: normal entry, town services, scripted walks to every original exit with the client movement rule. Engineering plus rendered evidence; no human playtest.",
        "features": features, "routes": routes_out, "screenshots": shots, "phases": summary,
        "floorErrorMaxM": floor_max_error, "floorSamples": floor_samples, "townIssues": main.town.scene_issues if main.town != null else [],
        "problems": problems, "longFrames": frames.filter(func(f): return f.ms > 100.0 and f.phase != "photo").map(func(f): return {"phase": f.phase, "ms": f.ms, "page": f.get("page"), "coverDrawn": f.get("cover"), "coverBefore": f.get("coverPrev"), "loading": f.get("loading"), "territory": f.get("territory")}), "frames": frames}
    var file := FileAccess.open(out_dir + "/check.json", FileAccess.WRITE)
    file.store_string(JSON.stringify(report, " "))
    file.close()
    print(JSON.stringify({"problems": problems, "routes": routes_out.map(func(r): return [r.label, r.ended, r.stuck.size(), r.get("transferred", r.get("fieldEntered"))]), "out": out_dir}))
    main.queue_free()
    await process_frame
    quit(0 if problems.is_empty() else 1)
