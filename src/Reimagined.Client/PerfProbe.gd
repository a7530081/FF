extends Node

# Opt-in frame-time / snapshot-cadence diagnostic. Loaded only with the
# "--perf" user argument (tools/Measure-ClientPerf.ps1). It observes the client
# and issues the same commands at the same cadence as normal play; it never
# changes snapshot handling. Output: evidence/client/perf/<label>.json

class StartStamp extends Node:
    var at := 0
    func _process(_delta: float) -> void:
        at = Time.get_ticks_usec()

var host
var stamp := StartStamp.new()
var frames: Array = []
var marks: Array = []
var phase := "boot"
var last_usec := 0
var last_state = null
var drive := ""
var direction := Vector2.ZERO
var command_elapsed := 0.0
var sent_zero := true
var benchmarks: Dictionary = {}
var enemy_ids: Dictionary = {}
var other_ids: Dictionary = {}
var label := "perf"
var began := 0

func begin(client) -> void:
    host = client
    process_priority = 100000
    stamp.process_priority = -100000
    host.add_child(stamp)
    began = Time.get_ticks_usec()
    for flag in OS.get_cmdline_user_args():
        if flag.begins_with("--perf-label="): label = flag.get_slice("=",1)
    get_tree().create_timer(240.0).timeout.connect(func(): _mark("deadline"); _finish(7))
    _route()

func _mark(name: String) -> void:
    marks.append({"ms":(Time.get_ticks_usec()-began)/1000.0,"frame":frames.size(),"name":name,"page":host.page,"scene":host.scene_key})

func _set_phase(name: String) -> void:
    phase = name
    _mark("phase:"+name)

func _wait(seconds: float) -> void:
    await get_tree().create_timer(seconds).timeout

func _walk(seconds: float, pattern: Array) -> void:
    var each = seconds/pattern.size()
    for step in pattern:
        direction = step
        await _wait(each)
    direction = Vector2.ZERO

func _route() -> void:
    var square = [Vector2(1,0),Vector2(0,1),Vector2(-1,0),Vector2(0,-1)]
    # 1. Town: local movement, no server movement commands.
    await host._create_character("效能量測甲")
    _mark("character-a")
    _set_phase("town-idle")
    await _wait(4.0)
    _set_phase("town-walk")
    drive = "town"
    await _walk(8.0,[Vector2(1,0),Vector2(-1,0),Vector2(-1,0),Vector2(1,0)])
    drive = ""
    await _raw("town-raw")
    # 2. Field: entered the same way as the town gate.
    _set_phase("field-load")
    if host.town != null and not host.town.travel.is_empty():
        host._command("field-enter",{"zoneId":int(host.town.travel.territoryId)})
        var limit = Time.get_ticks_msec()+15000
        while host.page != "field" and Time.get_ticks_msec() < limit: await get_tree().process_frame
    if host.page == "field":
        await _wait(1.5)
        _set_phase("field-idle")
        await _wait(3.0)
        # Automatic engagement is switched off so this phase stays pure field travel.
        await host._command("field-auto",{"enabled":false})
        _set_phase("field-walk")
        drive = "field"
        await _walk(12.0,square)
        drive = ""
        await _wait(0.5)
        _benchmark("field")
        await _raw("field-raw")
        await host._command("field-auto",{"enabled":true})
        _set_phase("field-seek")
        drive = "field"
        var seek = Time.get_ticks_msec()+12000
        var turn = 0
        while host.page == "field" and Time.get_ticks_msec() < seek:
            direction = square[turn%4]
            turn += 1
            await _wait(1.5+turn*0.5)
        drive = ""
        direction = Vector2.ZERO
        if host.page == "dungeon":
            _set_phase("field-combat")
            drive = "dungeon"
            await _walk(12.0,square+square)
            drive = ""
            _benchmark("field-combat")
    else:
        _mark("field-unreachable:"+str(host.status.text))
    # 3. Dungeon: second character entering the default route from town.
    _set_phase("dungeon-load")
    await host._create_character("效能量測乙")
    _mark("character-b")
    await _wait(1.0)
    await host._command("enter",{"buildId":"thm.foundation"})
    _mark("entered:"+str(host.state.get("location")))
    if host.state.get("location") == "dungeon":
        await _wait(2.0)
        _set_phase("dungeon-idle")
        await _wait(10.0)
        _set_phase("dungeon-walk")
        drive = "dungeon"
        await _walk(36.0,square+square+square)
        drive = ""
        await _wait(0.5)
        _benchmark("dungeon")
        await _render_attribution()
    _finish(0)

# Uncapped frame cost of the current scene: vsync off for a short window, then restored.
func _raw(name: String, seconds: float = 2.5) -> void:
    var mode = DisplayServer.window_get_vsync_mode()
    DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
    _set_phase(name)
    await _wait(seconds)
    DisplayServer.window_set_vsync_mode(mode)

# Temporary A/B toggles for render-cost attribution; every value is restored.
func _render_attribution() -> void:
    var vsync = DisplayServer.window_get_vsync_mode()
    DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
    _set_phase("dungeon-raw")
    await _wait(3.0)
    await _attribution_toggles()
    DisplayServer.window_set_vsync_mode(vsync)
    _set_phase("dungeon-idle-restored")
    await _wait(3.0)

func _attribution_toggles() -> void:
    var lights = host.get_node_or_null("NativeSourceLights")
    if lights != null and lights.visible:
        var shadowed: Array = []
        for light in lights.get_children():
            if light is Light3D and light.shadow_enabled:
                shadowed.append(light)
                light.shadow_enabled = false
        _set_phase("dungeon-ab-no-local-shadows")
        await _wait(4.0)
        lights.visible = false
        _set_phase("dungeon-ab-no-local-lights")
        await _wait(4.0)
        lights.visible = true
        for light in shadowed: light.shadow_enabled = true
        _mark("local-lights:%d shadowed:%d" % [lights.get_child_count(),shadowed.size()])
    if host.scene_map != null and host.scene_map.visible:
        host.scene_map.visible = false
        _set_phase("dungeon-ab-no-map")
        await _wait(3.0)
        host.scene_map.visible = true

# Same payloads and 0.1 s cadence as Main._process / FieldExploration.move_and_follow.
func _drive(delta: float) -> void:
    if drive == "town":
        if host.page == "town" and host.actors.has(host.character_id): host._move_in_town(direction,delta)
        return
    if drive.is_empty(): return
    command_elapsed += delta
    if command_elapsed < 0.1: return
    command_elapsed = 0.0
    if direction == Vector2.ZERO and sent_zero: return
    sent_zero = direction == Vector2.ZERO
    if drive == "field" and host.page == "field": host._command("field-move",{"x":direction.x,"y":0.0,"z":direction.y})
    elif host.page == "dungeon": host._command("move",{"x":direction.x,"z":direction.y})

func _answer_offers() -> void:
    var run = host.state.get("character",{}).get("run")
    if not run is Dictionary: return
    var offer = run.get("offers")
    if offer is Dictionary and not offer.get("options",[]).is_empty() and offer.id != get_meta("offer",""):
        set_meta("offer",offer.id)
        var option = offer.options[0]
        var args = {"offerId":offer.id,"abilityId":option.abilityId}
        if option.get("replacementRequired",false): args.replacementAbilityId = option.replaceableAbilityIds[0]
        _mark("offer-select")
        host._command("select",args)
    var choice = run.get("intermission")
    if choice is Dictionary and str(choice.get("status","")) == "pending" and choice.get("nextEncounterId","") != get_meta("choice",""):
        var button = host.intermission.find_child("ChooseSafe",true,false) as Button
        if button != null and button.is_visible_in_tree() and not button.disabled:
            set_meta("choice",choice.get("nextEncounterId",""))
            _mark("intermission-safe")
            button.pressed.emit()

func _process(delta: float) -> void:
    if host == null: return
    # Drive first: the town walk moves the character here, so the recorded position and deltaMs of a frame
    # belong to the same step (recording first paired each step with the next frame's delta).
    _drive(delta)
    var now = Time.get_ticks_usec()
    var snapshot = not is_same(host.state,last_state)
    last_state = host.state
    if snapshot: _answer_offers()
    var player = host.actors.get(host.character_id)
    var at = player.global_position if is_instance_valid(player) else Vector3.ZERO
    var eye = host.camera.global_position
    var server = Vector2.ZERO
    var tick = int(host.state.get("serverTick",0))
    var combat = host.state.get("combat")
    if combat is Dictionary:
        for actor in combat.get("actors",[]):
            if actor.id == host.character_id: server = Vector2(actor.position.x,actor.position.z)
    elif host.state.get("field") is Dictionary:
        for person in host.state.field.people:
            if person.id == host.character_id: server = Vector2(person.x,person.z)
    var enemies: Array = []
    for id in host.encounter_view.entities:
        if enemies.size() >= 8: break
        var node: Node3D = host.encounter_view.entities[id]
        if not node.visible: continue
        if not enemy_ids.has(id): enemy_ids[id] = enemy_ids.size()
        enemies.append([enemy_ids[id],snappedf(node.global_position.x,0.0001),snappedf(node.global_position.z,0.0001)])
    # Rendered positions of other characters (companions, other players), as drawn this frame.
    var others: Array = []
    for id in host.actors:
        if others.size() >= 8: break
        if id == host.character_id or id == "preview": continue
        var other: Node3D = host.actors[id]
        if not is_instance_valid(other) or not other.is_visible_in_tree(): continue
        if not other_ids.has(id): other_ids[id] = other_ids.size()
        others.append([other_ids[id],snappedf(other.global_position.x,0.0001),snappedf(other.global_position.z,0.0001)])
    frames.append([
        snappedf((now-began)/1000.0,0.001),
        snappedf((now-last_usec)/1000.0,0.001) if last_usec > 0 else 0.0,
        snappedf((now-stamp.at)/1000.0,0.001),
        phase,host.page,1 if snapshot else 0,tick,
        snappedf(at.x,0.0001),snappedf(at.y,0.0001),snappedf(at.z,0.0001),
        snappedf(eye.x,0.0001),snappedf(eye.y,0.0001),snappedf(eye.z,0.0001),
        snappedf(server.x,0.0001),snappedf(server.y,0.0001),
        int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)),
        int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
        int(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)),
        int(Performance.get_monitor(Performance.RENDER_TOTAL_PRIMITIVES_IN_FRAME)),
        host.actors.size(),host.encounter_view.entities.size(),host.scene_key,enemies,
        int(combat.get("tick",0)) if combat is Dictionary else 0,
        others,1 if host.stream.healthy() else 0,snappedf(host.clock.delay_ms(),0.1),snappedf(host.predictor.last_error,0.0001),
        snappedf(delta*1000.0,0.001),_sections()])
    last_usec = now

# Named main-thread sections (ms) the host timed since the previous frame; only sections over 1 ms are kept.
func _sections() -> Dictionary:
    var out := {}
    for key in host.perf_sections:
        if float(host.perf_sections[key]) >= 1.0: out[key] = snappedf(float(host.perf_sections[key]),0.01)
    host.perf_sections.clear()
    return out

# Direct cost of the per-snapshot work on the live state of this scene.
func _benchmark(name: String) -> void:
    if not host.state.has("character"): return
    var text = JSON.stringify(host.state)
    var result = {"page":host.page,"scene":host.scene_key,"stateJsonBytes":text.to_utf8_buffer().size(),"nodes":int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT))}
    var samples: Array = []
    for i in 20:
        var t = Time.get_ticks_usec()
        JSON.parse_string(text)
        samples.append((Time.get_ticks_usec()-t)/1000.0)
    result["jsonParseMs"] = samples
    samples = []
    for i in 20:
        var t = Time.get_ticks_usec()
        host._refresh()
        samples.append((Time.get_ticks_usec()-t)/1000.0)
    result["refreshMs"] = samples
    benchmarks[name] = result
    _mark("benchmark:"+name)

func _finish(code: int) -> void:
    if host == null: return
    var client = host
    var host_stream = client.stream.diagnostics()
    host = null
    var folder = client.project_root+"/evidence/client/perf"
    DirAccess.make_dir_recursive_absolute(folder)
    var report = {"scope":"Rendered Godot client, scripted route at normal command cadence; not human play",
        "meta":{"renderer":ProjectSettings.get_setting("rendering/renderer/rendering_method"),"adapter":RenderingServer.get_video_adapter_name(),
            "vsyncMode":DisplayServer.window_get_vsync_mode(),"screenRefresh":DisplayServer.screen_get_refresh_rate(),
            "windowSize":[get_window().size.x,get_window().size.y],"windowMode":get_window().mode,"maxFps":Engine.max_fps,
            "displayServer":DisplayServer.get_name(),"exitCode":code,"args":OS.get_cmdline_user_args()},
        "columns":["ms","frameMs","processMs","phase","page","snapshot","serverTick","px","py","pz","cx","cy","cz","sx","sz","nodes","drawCalls","objects","primitives","actors","entities","scene","enemies","combatTick","others","stream","renderDelayMs","predictionError","deltaMs","sections"],
        "marks":marks,"benchmarks":benchmarks,"stream":host_stream,"frames":frames}
    var file = FileAccess.open(folder+"/"+label+".json",FileAccess.WRITE)
    file.store_string(JSON.stringify(report))
    file.close()
    print(JSON.stringify({"perfFrames":frames.size(),"file":folder+"/"+label+".json","exit":code}))
    get_tree().quit(code)
