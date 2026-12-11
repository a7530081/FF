extends Node

var cues: Dictionary = {}
var streams: Dictionary = {}
var duty_routes: Dictionary = {}
var project_path = ""
var decoded_by_path: Dictionary = {}
var duty_run=""
var duty_stage=""
var duty_engaged=false
var duty_boss_engaged=false
var issues: Array[String] = []
var transitions: Array = []
var players: Array[AudioStreamPlayer] = []
var active_player = 0
var cue = ""
var scope = ""
var volume = 0.35
var settings_path = ""
var bus_index = -1
var fade: Tween
var capture: AudioEffectCapture
var captured_frames = 0
var captured_energy = 0.0
var captured_peak = 0.0
# Cues the current place can switch to next (battle, victory, boss) are decoded on worker threads ahead of
# time, so the switch itself does not decode a whole Ogg file on the main thread.
var prefetch_tasks: Dictionary = {}
var prefetched: Dictionary = {}
var prefetch_lock := Mutex.new()

func configure(project_root: String, verify: bool = false) -> void:
    project_path=project_root
    settings_path = project_root+"/state/client-audio.json"
    if FileAccess.file_exists(settings_path):
        var saved = JSON.parse_string(FileAccess.get_file_as_string(settings_path))
        if saved is Dictionary: volume = clampf(float(saved.get("musicVolume",volume)),0.0,1.0)
    for region in ["totorak","areas","duties","bgm"]:
        var path = project_root + "/state/conversion-cache/audio/" + region + "/music-bindings.json"
        if not FileAccess.file_exists(path): continue
        var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
        if not parsed is Dictionary: continue
        cues.merge(parsed.get("cues",{}))
        if region=="duties": duty_routes=parsed.get("routes",{})
    bus_index = AudioServer.bus_count
    AudioServer.add_bus(bus_index)
    var bus_name = "OriginalMusic_"+str(get_instance_id())
    AudioServer.set_bus_name(bus_index,bus_name)
    AudioServer.set_bus_send(bus_index,"Master")
    if verify:
        capture = AudioEffectCapture.new()
        capture.buffer_length = 0.3
        AudioServer.add_bus_effect(bus_index,capture)
        # Engineering runs exercise the audio mixer without emitting sound.
        AudioServer.set_bus_mute(bus_index,true)
    for index in range(2):
        var player = AudioStreamPlayer.new()
        player.bus = bus_name
        player.volume_db = -80.0
        player.finished.connect(_on_player_finished.bind(player))
        add_child(player)
        players.append(player)
    set_volume(volume,false)

func _load_stream(id: String) -> void:
    if streams.has(id) or not cues.has(id): return
    var binding: Dictionary=cues[id]
    if not binding.get("available",false): return
    var output=str(binding.output)
    if not decoded_by_path.has(output):
        var stream: AudioStreamOggVorbis
        if prefetch_tasks.has(output):
            WorkerThreadPool.wait_for_task_completion(prefetch_tasks[output])
            prefetch_tasks.erase(output)
            prefetch_lock.lock()
            stream=prefetched.get(output)
            prefetched.erase(output)
            prefetch_lock.unlock()
        else: stream=AudioStreamOggVorbis.load_from_file(_output_path(output))
        if stream==null:
            issues.append("Cannot decode "+str(binding.nativePath))
            return
        var loop=binding.audio.get("loop")
        if loop is Dictionary and loop.get("endWithinOneSampleOfEos",false):
            stream.loop=true
            stream.loop_offset=float(loop.startSeconds)
        elif loop is Dictionary: issues.append("Interior loop end not yet supported: "+str(binding.nativePath))
        decoded_by_path[output]=stream
    streams[id]=decoded_by_path[output]

# Bindings are project-relative, except some reused Toto-Rak/area outputs that were recorded as absolute paths.
func _output_path(output: String) -> String:
    return output if output.is_absolute_path() else project_path+"/"+output

func _prefetch(ids: Array) -> void:
    for id in ids:
        var binding=cues.get(str(id))
        if not binding is Dictionary or not binding.get("available",false) or streams.has(str(id)): continue
        var output=str(binding.output)
        if decoded_by_path.has(output) or prefetch_tasks.has(output): continue
        prefetch_tasks[output]=WorkerThreadPool.add_task(_decode.bind(output),false,"music prefetch")

func _decode(output: String) -> void:
    var stream=AudioStreamOggVorbis.load_from_file(_output_path(output))
    prefetch_lock.lock()
    prefetched[output]=stream
    prefetch_lock.unlock()

func _exit_tree() -> void:
    for task in prefetch_tasks.values(): WorkerThreadPool.wait_for_task_completion(task)
    prefetch_tasks.clear()

func set_volume(value: float, save: bool = true) -> void:
    volume = clampf(value,0.0,1.0)
    if bus_index >= 0:
        AudioServer.set_bus_volume_db(bus_index,linear_to_db(maxf(volume,0.00001)))
    if save and not settings_path.is_empty():
        var file = FileAccess.open(settings_path,FileAccess.WRITE)
        if file != null: file.store_string(JSON.stringify({"musicVolume":volume}))

func update_state(state: Dictionary) -> void:
    if territory_mode:
        _territory_update_state(state)
        return
    var character = state.get("character",{})
    var run = character.get("run")
    if not run is Dictionary:
        var career = character.get("career",{})
        var field=state.get("field")
        if field is Dictionary:
            var ride=""
            for person in field.people:
                if person.id==career.get("characterId","") and int(person.mountId)>0:
                    ride="mount.%d"%int(person.mountId)
                    break
            var area="field.%d.exploration"%int(field.zoneId)
            _prefetch(["field.%d.battle"%int(field.zoneId),"victory",area])
            select_cue(ride if cues.has(ride) else area if cues.has(area) else "","")
            return
        var town = "town." + str(career.get("originTownId","uldah"))
        select_cue(town if cues.has(town) else "","")
        return
    var dungeon=str(run.get("dungeonId",""))
    if duty_routes.has(dungeon):
        var route: Dictionary=duty_routes[dungeon]
        var upcoming: Array=[route.get("battle",""),route.get("victory","")]
        for boss in route.get("bossByStage",{}).values(): upcoming.append(boss.get("cue",""))
        _prefetch(upcoming)
        select_cue(_duty_cue(duty_routes[dungeon],run,state.get("combat")),str(run.get("id","")))
        return
    var is_field=dungeon.begins_with("field-hunt.") or dungeon.begins_with("field-horde.")
    if dungeon!="totorak.study" and not is_field:
        select_cue("",str(run.get("id","")))
        return
    var next = "" if is_field else "exploration"
    var phase = str(run.get("phase","")).to_lower()
    if phase == "completed": next = "victory"
    elif phase == "failed": next = ""
    elif state.get("combat") is Dictionary:
        var route=str(run.get("dungeonId","")).split(".")
        next="field.%s.battle"%route[1] if route.size()>1 and route[0] in ["field-hunt","field-horde"] else "battle"
    select_cue(next,str(run.get("id","")))

func _duty_cue(route: Dictionary,run: Dictionary,combat) -> String:
    match str(run.get("phase","")).to_lower():
        "completed": return str(route.get("victory",""))
        "failed": return ""
    if not combat is Dictionary: return str(route.get("exploration",""))
    var boss: Dictionary=route.get("bossByStage",{}).get(str(combat.encounterId),{})
    if boss.is_empty(): return str(route.get("battle",""))
    if duty_run!=run.id or duty_stage!=combat.encounterId:
        duty_run=run.id
        duty_stage=combat.encounterId
        duty_engaged=false
        duty_boss_engaged=false
    var living={}
    for enemy in combat.get("enemies",[]):
        if enemy.health<=0: continue
        living[enemy.id]=true
        if enemy.health<enemy.maxHealth:
            duty_engaged=true
            if enemy.id==boss.enemyId: duty_boss_engaged=true
    for event in combat.get("events",[]):
        if event.kind not in ["cast-started","damage","enemy-telegraph","enemy-hit"]: continue
        if living.has(event.actorId) or living.has(event.targetId): duty_engaged=true
        if living.has(boss.enemyId) and event.targetId==boss.enemyId and event.kind in ["cast-started","damage"]:
            duty_boss_engaged=true
    if living.has(boss.enemyId) and duty_boss_engaged: return str(boss.cue)
    return str(route.battle if duty_engaged else route.exploration)

func select_cue(next: String, run_scope: String) -> void:
    if next == cue and run_scope == scope: return
    _load_stream(next)
    var previous = cue
    cue = next
    scope = run_scope
    transitions.append({"cue":cue,"previousCue":previous,"runId":scope,"atMsec":Time.get_ticks_msec(),
        "nativePath":cues.get(cue,{}).get("nativePath",""),"available":streams.has(cue)})
    if fade != null: fade.kill()
    var old = players[active_player]
    active_player = 1-active_player
    var current = players[active_player]
    current.stop()
    current.volume_db = -80.0
    if streams.has(cue):
        current.stream = streams[cue]
        current.play()
    # Crossfade is a local presentation choice, not a recovered native cue command.
    fade = create_tween().set_parallel(true)
    fade.tween_property(old,"volume_db",-80.0,0.4)
    if current.playing: fade.tween_property(current,"volume_db",0.0,0.4)
    fade.chain().tween_callback(old.stop)

func _process(_delta: float) -> void:
    if territory_mode: _territory_tick()
    if capture == null: return
    var frames = capture.get_buffer(capture.get_frames_available())
    captured_frames += frames.size()
    for frame in frames:
        captured_energy += frame.length_squared()
        captured_peak = maxf(captured_peak,maxf(absf(frame.x),absf(frame.y)))

func evidence() -> Dictionary:
    var player = players[active_player] if not players.is_empty() else null
    return {"cue":cue,"playing":player != null and player.playing,
        "playbackSeconds":player.get_playback_position() if player != null else 0.0,
        "loadedCues":streams.keys(),"transitions":transitions.duplicate(true),"issues":issues,
        "mixedFrames":captured_frames,"mixedRms":sqrt(captured_energy/maxf(1.0,captured_frames*2.0)),
        "mixedPeak":captured_peak,"originalBossCueRoutingVerified":false}


# ---- Position-based territory music (docs/territory-music.md) ----------------------------------------------
# Scene code: enter_territory() once on zone-in, update_listener() every frame, leave_territory() on zone-out.
# While territory mode is on, update_state() only handles mounts; the legacy cue selection is skipped.
const TerritoryMusic = preload("res://TerritoryMusic.gd")
const TERRITORY_SCOPE := "territory"
const EVAL_INTERVAL := 0.25            # seconds between selections (4 per second)
const PREFETCH_RADIUS := 150.0         # metres around the listener whose range tracks are decoded ahead
const PREFETCH_RESCAN_DISTANCE := 40.0
const DEFAULT_REPLAY_PAUSE := 60.0     # ASSUMED fallback when a track has no DisableRestartResetTime

var territory_mode := false
var territory_bg := ""
var territory_helper = null
var territory_entries: Dictionary = {}     # "<bg>/<id>" -> entry, loaded once
var eorzea_hour := 12.0                    # no game clock in the client yet: default day
var festivals_active: Dictionary = {}
var battle_enter_delay := 0.3              # combat must hold this long before battle music (seconds)
var battle_exit_delay := 4.0               # and must be gone this long before it ends
var replay_pause_override := -1.0          # >=0 replaces the per-track pause between play-once plays
var territory_selection: Dictionary = {}   # last selection result (evidence / debugging)
var territory_ride := ""
var _listener_pos := Vector3.ZERO
var _combat_raw := false
var _combat_effective := false
var _combat_changed_at := 0.0
var _last_eval := -1000.0
var _territory_dirty := true
var _prefetch_origin := Vector3(1e9, 1e9, 1e9)
var _replay_at := -1.0
var _replay_cue := ""
var _reported_missing: Dictionary = {}
var clock_override := -1.0                 # tests: fixed clock in seconds (>=0)

func _now() -> float:
    return clock_override if clock_override >= 0.0 else Time.get_ticks_msec() / 1000.0

# Eorzea-time hour of day, 0..24. UNVERIFIED day/night hours: see TerritoryMusic.DAY_START/DAY_END.
func set_eorzea_hour(hour: float) -> void:
    var wrapped := fposmod(hour, 24.0)
    if wrapped != eorzea_hour: _territory_dirty = true
    eorzea_hour = wrapped

# Festival ids whose MapRangeBGM ranges are active (empty by default: festival ranges are ignored).
func set_festivals_active(ids: Array) -> void:
    festivals_active = {}
    for id in ids: festivals_active[int(id)] = true
    _territory_dirty = true

func set_replay_pause(seconds: float) -> void:
    replay_pause_override = seconds

func enter_territory(bg_name: String, territory_id: int) -> bool:
    var key := "%s/%d" % [bg_name, territory_id]
    if not territory_entries.has(key):
        territory_entries[key] = TerritoryMusic.load_entry(project_path, bg_name, territory_id)
    var entry: Dictionary = territory_entries[key]
    if entry.is_empty():
        issues.append("No territory music for "+key)
        leave_territory()
        return false
    var helper = TerritoryMusic.new()
    helper.setup(entry)
    territory_helper = helper
    territory_bg = bg_name
    territory_mode = true
    territory_selection = {}
    territory_ride = ""
    _combat_raw = false
    _combat_effective = false
    _last_eval = -1000.0
    _territory_dirty = true
    _prefetch_origin = Vector3(1e9, 1e9, 1e9)
    _replay_at = -1.0
    _prefetch(_cue_ids(helper.base_track_ids()))
    return true

func leave_territory() -> void:
    if territory_mode and scope == TERRITORY_SCOPE: select_cue("","")
    territory_mode = false
    territory_helper = null
    territory_selection = {}
    territory_ride = ""
    _replay_at = -1.0

# Cheap per-frame call. world_position is in the same coordinate space as the MapRangeBGM markers
# (the game-space `position` fields of music.json). Selection runs at most EVAL_INTERVAL apart, or at once when
# the effective combat state, the Eorzea hour or the festival set changes. now_sec is for tests only.
func update_listener(world_position: Vector3, in_combat: bool, now_sec: float = -1.0) -> void:
    if not territory_mode or territory_helper == null: return
    var t := now_sec if now_sec >= 0.0 else _now()
    _listener_pos = world_position
    if in_combat != _combat_raw:
        _combat_raw = in_combat
        _combat_changed_at = t
    var held := t - _combat_changed_at
    if _combat_raw and not _combat_effective and held >= battle_enter_delay:
        _combat_effective = true
        _territory_dirty = true
    elif not _combat_raw and _combat_effective and held >= battle_exit_delay:
        _combat_effective = false
        _territory_dirty = true
    if not _territory_dirty and t - _last_eval < EVAL_INTERVAL: return
    evaluate_territory(t)

func evaluate_territory(t: float = -1.0) -> Dictionary:
    if not territory_mode or territory_helper == null: return {}
    _last_eval = t if t >= 0.0 else _now()
    _territory_dirty = false
    if _listener_pos.distance_to(_prefetch_origin) >= PREFETCH_RESCAN_DISTANCE:
        _prefetch_origin = _listener_pos
        _prefetch(_cue_ids(territory_helper.nearby_track_ids(_listener_pos, PREFETCH_RADIUS)))
    var result: Dictionary = territory_helper.select(_listener_pos, eorzea_hour, _combat_effective, festivals_active)
    territory_selection = result
    if territory_ride == "": _apply_territory_track(result)
    return result

func _cue_ids(bgm_ids: Array) -> Array:
    var out: Array = []
    for id in bgm_ids: out.append("bgm.%d" % int(id))
    return out

func _apply_territory_track(result: Dictionary) -> void:
    var want := ""
    if not bool(result.get("silent", true)):
        want = "bgm.%d" % int(result.bgmId)
        if not cues.has(want) or not cues[want].get("available", false):
            if not _reported_missing.has(want):
                _reported_missing[want] = true
                issues.append("Territory music cue unavailable: "+want)
            want = ""
    # Different BGM ids can share one converted file (46 and 169): do not restart it.
    if want != "" and cue != "" and scope == TERRITORY_SCOPE and cues.has(cue) \
            and str(cues[cue].output) == str(cues[want].output):
        want = cue
    if want != cue or scope != TERRITORY_SCOPE: _replay_at = -1.0
    select_cue(want, TERRITORY_SCOPE)

# Mounts keep the existing cue logic (docs/territory-music.md rule 7); everything else is position-driven.
func _territory_update_state(state: Dictionary) -> void:
    var field = state.get("field")
    var ride := ""
    if field is Dictionary:
        var career = state.get("character", {}).get("career", {})
        for person in field.get("people", []):
            if person.id == career.get("characterId", "") and int(person.get("mountId", 0)) > 0:
                ride = "mount.%d" % int(person.mountId)
                break
    if not cues.has(ride): ride = ""
    if ride == territory_ride: return
    territory_ride = ride
    if ride != "": select_cue(ride, TERRITORY_SCOPE)
    else: _territory_dirty = true; if not territory_selection.is_empty(): _apply_territory_track(territory_selection)

# Play-once (untagged) tracks: wait, then replay. ASSUMED pause, see _replay_pause().
func _on_player_finished(player: AudioStreamPlayer) -> void:
    if not territory_mode or scope != TERRITORY_SCOPE or cue == "" or player != players[active_player]: return
    if player.stream is AudioStreamOggVorbis and player.stream.loop: return
    _replay_cue = cue
    _replay_at = _now() + _replay_pause(cue)

func _replay_pause(cue_id: String) -> float:
    if replay_pause_override >= 0.0: return replay_pause_override
    var reset := float(cues.get(cue_id, {}).get("bgmRow", {}).get("DisableRestartResetTime", 0.0))
    return reset if reset > 0.0 else DEFAULT_REPLAY_PAUSE

func _territory_tick() -> void:
    if _replay_at < 0.0 or _now() < _replay_at: return
    _replay_at = -1.0
    if cue != _replay_cue or scope != TERRITORY_SCOPE or players.is_empty(): return
    var current := players[active_player]
    if current.playing or not streams.has(cue): return
    current.stream = streams[cue]
    current.volume_db = -80.0
    current.play()
    if fade != null: fade.kill()
    fade = create_tween()
    fade.tween_property(current, "volume_db", 0.0, 0.4)
    transitions.append({"cue":cue,"previousCue":cue,"runId":scope,"atMsec":Time.get_ticks_msec(),
        "nativePath":cues.get(cue,{}).get("nativePath",""),"available":true,"replay":true})
