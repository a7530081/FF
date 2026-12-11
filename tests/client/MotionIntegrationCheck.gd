extends SceneTree

# Server-free runtime exercise of the motion integration inside the real Main scene: synthetic authority
# states drive the dungeon (own prediction, companion and enemy interpolation, cached warnings), the field
# (own prediction on foot and mounted, another player on foot, camera ground clamp) and the town orbit camera.
# It catches script errors in the per-frame paths and checks drawn motion; it is not rendered acceptance.
# Run: Godot --headless --path src/Reimagined.Client --script res://../../tests/client/MotionIntegrationCheck.gd
# Needs the local conversion caches (field terrain, actors, mount 15). Writes evidence/client/perf/motion-integration-check.json

var main
var failures: Array = []
var report: Dictionary = {"scope":"Main.tscn with synthetic states, headless, no server; engineering check only"}

func _initialize() -> void: call_deferred("run")

func check(ok: bool, message: String) -> void:
    if not ok: failures.append(message)

func frames(count: int) -> void:
    for i in count: await process_frame

func run() -> void:
    main = load("res://Main.tscn").instantiate()
    main.stream.disabled = true
    # No authority: the fallback poll must not reach a real server on the default port.
    main.api.base_url = "http://127.0.0.1:1"
    root.add_child(main)
    main.automated_check = true
    await process_frame
    main.character_id = "me"
    await dungeon()
    await field()
    await town()
    await music()
    report["failures"] = failures
    report["passed"] = failures.is_empty()
    DirAccess.make_dir_recursive_absolute(main.project_root+"/evidence/client/perf")
    var file := FileAccess.open(main.project_root+"/evidence/client/perf/motion-integration-check.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(report,"  "))
    file.close()
    print(JSON.stringify(report,"  "))
    quit(0 if failures.is_empty() else 1)

# Music cues decoded ahead on worker threads must play exactly as cues decoded on demand.
func music() -> void:
    var music = main.native_music
    var cue := "field.140.battle"
    if not music.cues.has(cue) or not music.cues[cue].get("available",false):
        report["music"] = {"skipped":"cue %s not available locally" % cue}
        return
    music._prefetch([cue,"victory"])
    var pending: int = music.prefetch_tasks.size()
    var began := Time.get_ticks_usec()
    music.select_cue(cue,"check")
    var switch_ms := (Time.get_ticks_usec()-began)/1000.0
    var last: Dictionary = music.evidence().transitions[-1]
    report["music"] = {"prefetchTasks":pending,"switchMs":switch_ms,"available":last.available,"loop":music.streams[cue].loop if music.streams.has(cue) else null,
        "issues":music.issues}
    check(pending >= 1,"music: prefetch started no worker decode")
    check(music.streams.has(cue) and bool(last.available),"music: prefetched cue %s did not load" % cue)
    check(music.streams.has(cue) and music.streams[cue].get_length() > 1.0,"music: prefetched cue has no audio")
    music.select_cue("","check")

func dungeon() -> void:
    main.page = "dungeon"
    for id in ["me","ally"]:
        var node := Node3D.new()
        main.add_child(node)
        main.actors[id] = node
    var tick := 5000
    var seen_ally: Array = []
    var started := Time.get_ticks_msec()
    var last_frame := Time.get_ticks_msec()
    var sent := 0.0
    while Time.get_ticks_msec()-started < 3000:
        var now := Time.get_ticks_msec()
        sent += (now-last_frame)/1000.0
        last_frame = now
        if sent >= 0.05:
            sent = 0.0
            tick = 5000+int((now-started)*0.06)
            var x: float = (tick-5000)*4.5/60.0
            var s := {"serverTick":tick,"location":"dungeon","character":{"career":{"characterId":"me"},"run":{"id":"r"}},
                "combat":{"tick":tick,"encounterId":"e","actors":[{"id":"me","position":{"x":0,"z":0},"health":100,"movementMultiplier":1.0},
                    {"id":"ally","position":{"x":x,"z":1},"health":100}],
                    "enemies":[{"id":"foe","name":"foe","position":{"x":-x,"z":2},"health":10,"maxHealth":10,
                        "telegraph":{"instanceId":"t","shape":"circle","radius":3,"origin":{"x":0,"z":0},"direction":{"x":0,"z":1},"startedAt":tick-10,"resolvesAt":tick+50}}]}}
            main.state = s
            main._ingest_motion(s)
            main.encounter_view.update_enemies(s.combat.enemies,"",tick)
            main._sync_warnings([[s.combat.enemies[0].telegraph,Color(1,0.3,0,0.3),""]])
        await process_frame
        seen_ally.append(main.actors.ally.position.x)
    var mesh = main.warning_nodes.values()[0] if not main.warning_nodes.is_empty() else null
    report["dungeon"] = {"allyX":seen_ally[-1],"foeX":main.encounter_view.entities.foe.position.x,"warningMeshes":main.warnings_root.get_child_count(),
        "renderDelayMs":main.clock.delay_ms()}
    check(seen_ally[-1] > 5.0,"dungeon: companion did not follow its snapshots")
    check(main.warnings_root.get_child_count() == 1 and mesh != null,"dungeon: warning mesh rebuilt or missing")
    # The own character must react to the commanded intent at once (prediction).
    main.commanded_intent = Vector3(1,0,0)
    main.commanded_at = main._seconds()
    var before: float = main.actors.me.position.x
    await frames(3)
    report["dungeon"]["ownMovedAfter3Frames"] = main.actors.me.position.x-before
    check(main.actors.me.position.x > before,"dungeon: own character did not move immediately on input")
    main.commanded_intent = Vector3.ZERO
    # A finished encounter: serverTick keeps counting but combat.tick stops, so the authority no longer moves
    # anyone and the own character must not be predicted forward from held input.
    check(main.local_speed > 4.0,"dungeon: live encounter predicted at %.2f m/s" % main.local_speed)
    var frozen: int = tick
    for step in range(1,5):
        var s := {"serverTick":frozen+step*3,"location":"dungeon","character":{"career":{"characterId":"me"},"run":{"id":"r"}},
            "combat":{"tick":frozen,"encounterId":"e","actors":[{"id":"me","position":{"x":0,"z":0},"health":100,"movementMultiplier":1.0}],"enemies":[]}}
        main._ingest_motion(s)
    report["dungeon"]["pausedEncounterSpeed"] = main.local_speed
    check(main.local_speed == 0.0,"dungeon: paused encounter still predicted at %.2f m/s" % main.local_speed)
    # _actor input cache: a second identical call returns without re-dressing.
    main.state = {"character":{"career":{"characterId":"me","appearance":{},"equipment":{},"selectedJobId":"THM"}},"members":[]}
    var first = main._actor("cache-probe","")
    first.set_meta("probe",true)
    var second = main._actor("cache-probe","")
    check(first == second and second.has_meta("actor_input_key"),"actor cache: second call rebuilt the actor")
    main._remove_actor("cache-probe")
    for id in ["me","ally"]: main._remove_actor(id)
    main.encounter_view.reset_run()
    main._sync_warnings([])

func field() -> void:
    var zones = JSON.parse_string(FileAccess.get_file_as_string(main.project_root+"/config/travel/fields.json"))
    var mounts = JSON.parse_string(FileAccess.get_file_as_string(main.project_root+"/config/travel/mounts.json"))
    var zone: Dictionary = zones[0]
    main.adventure = {"rides":mounts,"fields":zones}
    main.catalog = {}
    main.page = "field"
    main.field_world = load("res://FieldExploration.gd").new()
    main.add_child(main.field_world)
    main.field_world.build(main,zone)
    var career := {"characterId":"me","selectedJobId":"THM","mainScenario":{"completedQuestIds":[]},"appearance":{},"equipment":{}}
    var tick := 20000
    var started := Time.get_ticks_msec()
    var mount_id := 0
    var samples: Array = []
    var other_x: Array = []
    var phase_change := false
    while Time.get_ticks_msec()-started < 4000:
        var elapsed := (Time.get_ticks_msec()-started)/1000.0
        if elapsed > 2.0 and not phase_change:
            phase_change = true
            mount_id = 15 if FileAccess.file_exists(main.project_root+"/state/conversion-cache/mounts/15/mount.scn") else 0
        var new_tick := 20000+int(elapsed*60.0)
        if new_tick-tick >= 3:
            tick = new_tick
            var other := 4.0*((tick-20000)/60.0)/4.0
            var s := {"serverTick":tick,"location":"field","character":{"career":career},
                "field":{"zoneId":zone.id,"snapshotTick":tick,"flightUnlocked":false,"autoBattle":false,"targets":[],"contact":null,
                    "people":[{"id":"me","name":"me","job":"THM","weapon":"","x":0.0,"z":2.0,"altitude":0.0,"heading":0.0,"mountId":mount_id,"driver":null,"seat":0,"boarding":false,"moving":false},
                        {"id":"other","name":"other","job":"THM","weapon":"","x":other,"z":-1.0,"altitude":0.0,"heading":1.57,"mountId":0,"driver":null,"seat":0,"boarding":false,"moving":true}]}}
            main.state = s
            main._ingest_motion(s)
            main.field_world.refresh(s.field,career)
        main.commanded_intent = Vector3(0,0,-1) if fmod(elapsed,2.0) < 1.0 else Vector3.ZERO
        main.commanded_at = main._seconds()
        await process_frame
        if main.actors.has("me"): samples.append(main.actors.me.global_position)
        if main.actors.has("other"): other_x.append(main.actors.other.position.x)
    var vehicle = main.field_world.vehicles.get("me")
    report["field"] = {"ownSamples":samples.size(),"otherFinalX":other_x[-1] if not other_x.is_empty() else null,
        "mountTried":mount_id,"vehicle":vehicle != null,"riders":main.field_world.riders.keys(),
        "cameraAboveGround":main.camera.position.y-main.field_world.terrain.height_at(main.camera.position.x,main.camera.position.z)}
    check(samples.size() > 10,"field: own actor never drawn")
    check(not other_x.is_empty() and other_x[-1] > 1.0,"field: other player did not move")
    check(report.field.cameraAboveGround >= 0.39,"field: camera below the ground clearance")
    main.field_world.clear_riders()
    main.field_world.queue_free()
    main.field_world = null
    for id in main.actors.keys(): main._remove_actor(id)
    await process_frame

func town() -> void:
    main.page = "town"
    main.state = {"character":{"career":{"characterId":"me","appearance":{},"equipment":{},"selectedJobId":"THM"}},"members":[]}
    main._enter_town("uldah")
    main._actor("me","")
    var start: Vector3 = main.camera.position
    main.orbit.yaw_delta = 0.8
    await frames(5)
    var turned: Vector3 = main.camera.position
    main.orbit.reset_view()
    await frames(60)
    report["town"] = {"cameraStart":str(start),"afterYaw":str(turned),"afterReset":str(main.camera.position),
        "groundAtCamera":main._town_ground(main.camera.position.x,main.camera.position.z)}
    check(start.distance_to(turned) > 0.5,"town: orbit yaw did not move the camera")
    check(main.camera.position.distance_to(start) < 0.05,"town: reset did not return to the default framing")
