extends SceneTree
# Headless, no server. Run:
#   Godot --headless --path src/Reimagined.Client --script ../../tests/client/TerritoryMusicCheck.gd
# Moves a synthetic listener through the real w1t1 and w1f1 music.json, asserts the selected BGM ids and that
# the chosen streams really decode and mix audio. Writes evidence/client/territory-music-check.json.
# Engineering check only: nothing here is heard in the real client.

var root_dir := ""
var music
var problems: Array = []
var steps: Array = []
var FAR := Vector3(0, -5000, 0)

func _initialize() -> void:
    call_deferred("_run")

func expect(condition: bool, label: String) -> void:
    if not condition:
        problems.append(label)
        printerr("FAIL: " + label)

func _read(path: String) -> Dictionary:
    return JSON.parse_string(FileAccess.get_file_as_string(root_dir + "/" + path))

# Independent containment (Projection, not the helper code) for expected values.
func _inside(r: Dictionary, p: Vector3) -> bool:
    var m: Array = r.inverseMatrix
    var proj := Projection(Vector4(m[0], m[1], m[2], m[3]), Vector4(m[4], m[5], m[6], m[7]),
        Vector4(m[8], m[9], m[10], m[11]), Vector4(m[12], m[13], m[14], m[15]))
    var l := proj * Vector4(p.x, p.y, p.z, 1.0)
    if absf(l.y) > 1.0: return false
    if str(r.shape).ends_with("Cylinder"): return l.x * l.x + l.z * l.z <= 1.0
    return absf(l.x) <= 1.0 and absf(l.z) <= 1.0

func _mix_ok(id: String) -> bool:
    if not music.streams.has(id): return false
    var playback = music.streams[id].instantiate_playback()
    playback.start()
    var frames = playback.mix_audio(1.0, 4096)
    var energy := 0.0
    for f in frames: energy += f.length_squared()
    return frames.size() == 4096 and energy > 0.0

# Feed one listener state `dt` seconds later than the previous call, then record what was selected.
var clock := 10.0
func step(label: String, pos: Vector3, combat: bool, expected_bgm: int, dt: float = 1.0, hold_combat_s: float = 5.0) -> void:
    clock += dt
    music.update_listener(pos, combat, clock)
    if combat != music._combat_effective:   # let hysteresis settle for the scenario
        clock += hold_combat_s
        music.update_listener(pos, combat, clock)
    var sel: Dictionary = music.territory_selection
    var got := int(sel.get("bgmId", -1)) if not bool(sel.get("silent", true)) else 0
    var cue_id: String = music.cue
    var want_cue := "bgm.%d" % expected_bgm if expected_bgm > 0 else ""
    var ok := got == expected_bgm and cue_id == want_cue
    var audio := true
    if expected_bgm > 0:
        audio = _mix_ok(want_cue) and music.players[music.active_player].playing
    expect(ok, "%s: expected bgm %d got %d (cue '%s')" % [label, expected_bgm, got, cue_id])
    expect(audio, label + ": stream has no audio / not playing")
    steps.append({"step": label, "position": [pos.x, pos.y, pos.z], "combat": combat,
        "eorzeaHour": music.eorzea_hour, "expectedBgm": expected_bgm, "selectedBgm": got, "cue": cue_id,
        "slot": sel.get("slot", ""), "source": sel.get("source", ""), "rangeId": sel.get("rangeId", ""),
        "situation": sel.get("situation", 0), "audible": audio, "passed": ok and audio})

func _ranges(bg: String, tid: int) -> Array:
    return _read("state/conversion-cache/territories/%s/music/music.json" % bg).territories[str(tid)].ranges

func _centre(r: Dictionary) -> Vector3:
    return Vector3(r.position[0], r.position[1], r.position[2])

# Highest-priority base range containing p, computed independently of TerritoryMusic.gd.
func _expected_range(ranges: Array, p: Vector3) -> Dictionary:
    var best := {}
    for r in ranges:
        if r.activation != "base" or not r.enabled or not r.bgmEnabled or r.zoneInOnly: continue
        if _inside(r, p) and (best.is_empty() or r.priority > best.priority): best = r
    return best

func _run() -> void:
    root_dir = ProjectSettings.globalize_path("res://../..").simplify_path()
    music = load("res://NativeMusic.gd").new()
    root.add_child(music)
    music.configure(root_dir, true)
    music.clock_override = -1.0
    for id in [16, 42, 44, 45, 46, 47, 49, 52, 55, 65, 118, 148]:
        expect(music.cues.has("bgm.%d" % id), "bgm region merged: bgm.%d" % id)
    expect(music.cues.has("exploration") and music.cues.has("field.140.battle"), "existing regions still merged")

    # ---- w1f1 West Thanalan (140): silent base, music only inside MapRangeBGM volumes ----
    var f1 := _ranges("w1f1", 140)
    expect(music.enter_territory("w1f1", 140), "enter w1f1")
    expect(music.territory_mode, "territory mode on")
    music.set_replay_pause(0.0)
    # zone-in position: outside everything -> silent base by day
    music.set_eorzea_hour(12.0)
    step("w1f1 far outside, day (silent base)", FAR, false, 0)
    music.set_eorzea_hour(23.0)
    step("w1f1 far outside, night (silent base)", FAR, false, 0)
    music.set_eorzea_hour(12.0)
    step("w1f1 far outside, day, combat -> field battle 52", FAR, true, 52)
    step("w1f1 far outside, combat over -> silent again", FAR, false, 0, 1.0, 5.0)

    # Every distinct non-festival situation: stand at the centre of its first range.
    var seen := {}
    var targets: Array = []
    for r in f1:
        if r.activation == "base" and not r.zoneInOnly and not seen.has(r.situation):
            seen[r.situation] = true
            targets.append(r)
    for r in targets:
        var p := _centre(r)
        var top := _expected_range(f1, p)
        var sit: Dictionary = _read("state/conversion-cache/territories/w1f1/music/music.json").territories["140"].situations[str(int(top.situation))]
        var day := int(sit.day.bgmId) if sit.day.kind == "track" else 0
        var night := int(sit.night.bgmId) if sit.night.kind == "track" else 0
        var battle := int(sit.battle.bgmId) if sit.battle.kind == "track" else 0
        music.set_eorzea_hour(12.0)
        step("w1f1 centre of situation %d (top range sit %d) day" % [r.situation, top.situation], p, false, day)
        music.set_eorzea_hour(22.0)
        step("w1f1 centre of situation %d night" % r.situation, p, false, night)
        music.set_eorzea_hour(12.0)
        step("w1f1 centre of situation %d combat" % r.situation, p, true, battle if battle > 0 else day)
        step("w1f1 centre of situation %d combat over" % r.situation, p, false, day)

    # Literal facts from docs/territory-music.md (1089 = Con_Teikoku_01 148 at day, night and battle).
    var teikoku := {}
    for r in f1:
        if r.situation == 1089: teikoku = r
    if not teikoku.is_empty():
        var tp := _centre(teikoku)
        var top := _expected_range(f1, tp)
        if int(top.get("situation", 0)) == 1089:
            music.set_eorzea_hour(12.0)
            step("w1f1 Con_Teikoku day (literal 148)", tp, false, 148)
            music.set_eorzea_hour(23.0)
            step("w1f1 Con_Teikoku night (literal 148)", tp, false, 148)
            step("w1f1 Con_Teikoku combat (literal 148)", tp, true, 148)
            step("w1f1 Con_Teikoku combat over", tp, false, 148)
    # Priority between nested ranges: the highest-priority containing range must win at every range centre.
    var nested := 0
    for r in f1:
        if r.activation != "base" or r.zoneInOnly: continue
        var p2 := _centre(r)
        var containing := 0
        for q in f1:
            if q.activation == "base" and not q.zoneInOnly and _inside(q, p2): containing += 1
        if containing > 1:
            nested += 1
            music.set_eorzea_hour(12.0)
            var top2 := _expected_range(f1, p2)
            var sit2 = _read("state/conversion-cache/territories/w1f1/music/music.json").territories["140"].situations[str(int(top2.situation))]
            step("w1f1 nested centre %s priority %d" % [r.id.get_file(), top2.priority], p2, false,
                int(sit2.day.bgmId) if sit2.day.kind == "track" else 0)
    steps.append({"step": "nested range centres exercised", "count": nested, "passed": true})
    # Overlap sampling: points on segments between range centres lying inside >= 2 ranges of different priority.
    var sampled := 0
    var base_ranges: Array = []
    for r in f1:
        if r.activation == "base" and not r.zoneInOnly: base_ranges.append(r)
    for i in base_ranges.size():
        for j in base_ranges.size():
            for k in range(0, 64):
                var sp: Vector3 = _grid_point(base_ranges[i], k * 8 + j)
                var hits: Array = []
                for q in base_ranges:
                    if _inside(q, sp): hits.append(q)
                if hits.size() < 2 or sampled >= 6: continue
                var prios := {}
                for q in hits: prios[q.priority] = true
                if prios.size() < 2: continue
                sampled += 1
                var topq := _expected_range(f1, sp)
                var sitq = _sit_data("w1f1", "140")[str(int(topq.situation))]
                music.set_eorzea_hour(12.0)
                step("w1f1 overlap of %d ranges, top priority %d (sit %d)" % [hits.size(), topq.priority, topq.situation], sp, false,
                    int(sitq.day.bgmId) if sitq.day.kind == "track" else 0)
    steps.append({"step": "overlap points exercised", "count": sampled, "passed": true})
    # Priority and tie rules on a synthetic entry (the real w1f1/w1t1 data has no overlap of different priority).
    var sits: Dictionary = _sit_data("w1f1", "140")
    var syn_ranges: Array = []
    for spec in [[1040, 100, 10.0, 0.0], [1043, 120, 4.0, 0.0], [1089, 120, 4.0, 3.0]]:
        var s: float = spec[2]
        var ox: float = spec[3]
        syn_ranges.append({"id": "syn%d" % int(spec[0]), "activation": "base", "enabled": true, "bgmEnabled": true,
            "shape": "TriggerBoxShapeBox", "priority": spec[1], "zoneInOnly": false, "situation": spec[0], "situationKind": "situation",
            "position": [ox, 0, 0], "scale": [s, s, s],
            "inverseMatrix": [2.0 / s, 0, 0, 0, 0, 2.0 / s, 0, 0, 0, 0, 2.0 / s, 0, -2.0 * ox / s, 0, 0, 1]})
    var syn = load("res://TerritoryMusic.gd").new()
    syn.setup({"territoryType": 1, "base": {"kind": "none", "value": 0}, "situations": sits, "ranges": syn_ranges})
    syn.zone_in_pending = false
    var sres: Dictionary = syn.select(Vector3(-4, 0, 0), 12.0, false)
    expect(int(sres.bgmId) == 49 and sres.rangeId == "syn1040", "synthetic: only the big priority-100 box contains x=-4 -> 49")
    sres = syn.select(Vector3(0.5, 0, 0), 12.0, false)
    expect(sres.rangeId == "syn1043" and int(sres.bgmId) == 55, "synthetic: nested higher priority 120 wins over 100 -> 55")
    sres = syn.select(Vector3(2.0, 0, 0), 12.0, false)     # inside syn1043 (-2..2) and syn1089 (1..5): tie, first stays
    expect(sres.rangeId == "syn1043", "synthetic: tie keeps the range already playing (1043)")
    sres = syn.select(Vector3(4.0, 0, 0), 12.0, false)     # only syn1089 (and the big box)
    expect(sres.rangeId == "syn1089" and int(sres.bgmId) == 148, "synthetic: leaving 1043 into 1089 -> 148")
    sres = syn.select(Vector3(1.5, 0, 0), 12.0, false)     # tie again: now 1089 is playing and keeps it
    expect(sres.rangeId == "syn1089", "synthetic: tie keeps the range already playing (1089)")
    steps.append({"step": "synthetic priority/tie rules", "passed": true})
    if sampled == 0: print("note: no overlapping ranges with different priorities found")

    # 1037 is zoneInOnly: not applied once the player has moved on (assumed rule), so its cylinder centre
    # falls back to the (silent) base after the first evaluation.
    for r in f1:
        if r.zoneInOnly:
            music.set_eorzea_hour(12.0)
            var zp := _centre(r)
            if _expected_range(f1, zp).is_empty():
                step("w1f1 zoneInOnly range centre after zone-in (ignored, silent base)", zp, false, 0)
            break
    # zone-in AT a zoneInOnly range applies it until the player leaves
    for r in f1:
        if r.zoneInOnly and music.enter_territory("w1f1", 140):
            music.set_eorzea_hour(12.0)
            var sit3 = _read("state/conversion-cache/territories/w1f1/music/music.json").territories["140"].situations[str(int(r.situation))]
            step("w1f1 zone in inside zoneInOnly range", _centre(r), false, int(sit3.day.bgmId))
            step("w1f1 still inside zoneInOnly range", _centre(r), false, int(sit3.day.bgmId))
            step("w1f1 left zoneInOnly range", FAR, false, 0)
            # With the +-1 volumes another base range may now contain the centre: expect that one, or silence.
            var back_top := _expected_range(f1, _centre(r))
            var back_bgm := 0
            if not back_top.is_empty():
                var back_sit = _read("state/conversion-cache/territories/w1f1/music/music.json").territories["140"].situations[str(int(back_top.situation))]
                back_bgm = int(back_sit.day.bgmId) if back_sit.day.kind == "track" else 0
            step("w1f1 back in zoneInOnly range (no longer applies)", _centre(r), false, back_bgm)
            break

    # ---- throttle and combat hysteresis (explicit clock) ----
    music.enter_territory("w1f1", 140)
    music.set_eorzea_hour(12.0)
    var p46 := Vector3.ZERO
    for r in f1:
        if r.situation == 1040:
            p46 = _centre(r)
            break
    clock = 1000.0
    music.update_listener(FAR, false, clock)
    var before: Dictionary = music.territory_selection.duplicate()
    music.update_listener(p46, false, clock + 0.05)
    expect(music.territory_selection == before, "throttle: evaluation skipped inside 0.25 s")
    music.update_listener(p46, false, clock + 0.30)
    expect(music.territory_selection != before, "throttle: evaluation runs after 0.25 s")
    clock += 10.0
    music.update_listener(FAR, false, clock)
    music.update_listener(FAR, true, clock + 1.0)     # starts
    music.update_listener(FAR, false, clock + 1.1)    # flicker 0.1 s: ignored
    music.update_listener(FAR, false, clock + 2.0)
    expect(not music._combat_effective and int(music.territory_selection.get("bgmId", 0)) != 52 or music.territory_selection.get("silent", false), "hysteresis: 0.1 s combat flicker ignored")
    music.update_listener(FAR, true, clock + 3.0)
    music.update_listener(FAR, true, clock + 3.5)
    expect(music._combat_effective and int(music.territory_selection.bgmId) == 52, "hysteresis: sustained combat -> battle 52")
    music.update_listener(FAR, false, clock + 4.0)
    music.update_listener(FAR, false, clock + 6.0)
    expect(music._combat_effective and music.cue == "bgm.52", "hysteresis: battle music held 2 s after combat ends")
    music.update_listener(FAR, true, clock + 6.5)     # flicker back on
    music.update_listener(FAR, false, clock + 7.0)
    music.update_listener(FAR, false, clock + 11.5)
    expect(not music._combat_effective and music.cue == "", "hysteresis: battle ends 4 s after combat gone")
    steps.append({"step": "throttle and hysteresis", "passed": true})

    # ---- play-once restart (assumed pause) and no-restart of an already playing track ----
    music.enter_territory("w1f1", 140)
    music.clock_override = 500.0
    music.set_replay_pause(5.0)
    music.set_eorzea_hour(12.0)
    var once_pos := Vector3.ZERO
    for r in f1:
        if r.situation == 1043:
            once_pos = _centre(r)
            break
    music.update_listener(once_pos, false)
    var once_cue: String = music.cue
    expect(once_cue == "bgm.55", "play-once track selected (Field_Safe1 55), got " + once_cue)
    var transitions_before: int = music.transitions.size()
    music._territory_dirty = true
    music.update_listener(once_pos, false)
    expect(music.transitions.size() == transitions_before, "selecting the playing track again does not restart it")
    expect(not music.streams[once_cue].loop, "bgm.55 is play-once")
    music._on_player_finished(music.players[music.active_player])
    expect(is_equal_approx(music._replay_at, 505.0), "replay scheduled after the configured pause")
    music.players[music.active_player].stop()
    music.clock_override = 504.0
    music._territory_tick()
    expect(not music.players[music.active_player].playing, "no replay before the pause is over")
    music.clock_override = 506.0
    music._territory_tick()
    expect(music.players[music.active_player].playing, "play-once track replays after the pause")
    steps.append({"step": "play-once restart", "pauseSeconds": 5.0, "passed": true})
    music.leave_territory()
    expect(not music.territory_mode and music.cue == "", "leave_territory stops territory music")
    music.clock_override = -1.0

    # ---- w1t1 Ul'dah (130): day 44, night 45, battle 52; box 1054 = Company_Uru 65 ----
    var t1 := _ranges("w1t1", 130)
    expect(music.enter_territory("w1t1", 130), "enter w1t1")
    music.set_eorzea_hour(12.0)
    step("w1t1 outside ranges, day -> Town_Uru_Day 44", FAR, false, 44)
    music.set_eorzea_hour(22.0)
    step("w1t1 outside ranges, night -> Town_Uru_Night 45", FAR, false, 45)
    music.set_eorzea_hour(12.0)
    step("w1t1 outside ranges, combat -> Battle_Uru_01 52", FAR, true, 52)
    var company := {}
    for r in t1:
        if r.activation == "base": company = r
    expect(not company.is_empty(), "w1t1 has a base range")
    if not company.is_empty():
        var cp := _centre(company)
        step("w1t1 inside Company_Uru box, combat over -> 65", cp, false, 65)
        music.set_eorzea_hour(22.0)
        step("w1t1 inside Company_Uru box, night -> 65 (no night variant)", cp, false, 65)
        step("w1t1 inside Company_Uru box, combat -> 52", cp, true, 52)
        step("w1t1 leave box, combat over, night -> 45", FAR, false, 45)
    # Box edges: just inside / just outside along each local axis of the first base box.
    var edge := {}
    for r in t1:
        if r.activation == "base" and str(r.shape).ends_with("Box"):
            edge = r
            break
    if not edge.is_empty():
        music.set_eorzea_hour(12.0)
        var half := Vector3(edge.scale[0], edge.scale[1], edge.scale[2]) * 0.5
        var c := _centre(edge)
        var helper = music.territory_helper
        expect(helper.contains(helper.ranges[0], c), "box contains its centre")
        expect(not helper.contains(helper.ranges[0], c + Vector3(0, half.y + 5.0, 0)), "box excludes point above")
        expect(not helper.contains(helper.ranges[0], c + Vector3(0, -half.y - 5.0, 0)), "box excludes point below")
        expect(not helper.contains(helper.ranges[0], c + Vector3(half.x + half.z + 20.0, 0, 0)), "box excludes far point")
    # Festival ranges are ignored until the festival set says otherwise.
    var festival := {}
    for r in t1:
        if r.activation == "festival" and r.enabled and r.bgmEnabled and _expected_range(t1, _centre(r)).is_empty():
            festival = r
            break
    if not festival.is_empty():
        var fp := _centre(festival)
        music.set_eorzea_hour(12.0)
        step("w1t1 festival range centre, festival inactive -> base 44", fp, false, 44)
        music.set_festivals_active([festival.festivalId])
        music.update_listener(fp, false, clock + 20.0)
        var fsel: Dictionary = music.territory_selection
        expect(fsel.get("source", "") == "range" and int(fsel.get("situation", 0)) == int(festival.situation),
            "festival active: range selected (situation %d)" % int(festival.situation))
        steps.append({"step": "festival range selected only when active", "situation": int(festival.situation),
            "festivalId": int(festival.festivalId), "bgmId": int(fsel.get("bgmId", 0)),
            "cueConverted": music.cues.has("bgm.%d" % int(fsel.get("bgmId", 0))), "passed": true})
        music.set_festivals_active([])
    music.leave_territory()

    # ---- legacy path unchanged outside territory mode ----
    music.update_state({"character": {"career": {"originTownId": "uldah"}}})
    expect(music.cue == ("town.uldah" if music.cues.has("town.uldah") else ""), "legacy update_state still selects town cue")
    # ---- missing territory ----
    var issues_before: int = music.issues.size()
    expect(not music.enter_territory("w1t2", 9999), "unknown territory id rejected")
    expect(music.issues.size() == issues_before + 1, "unknown territory recorded in issues")

    var passed := problems.is_empty()
    var report := {"passed": passed, "problems": problems,
        "scope": "Headless territory music selection and Godot Vorbis mixing for w1t1 (130) and w1f1 (140) from the real music.json; synthetic listener, no server, nothing heard in the real client. Day/night hours, zoneInOnly, cylinder shape, battle fallback, hysteresis and replay pause are assumed rules.",
        "engine": Engine.get_version_info(), "steps": steps, "issues": music.issues}
    var file := FileAccess.open(root_dir + "/evidence/client/territory-music-check.json", FileAccess.WRITE)
    file.store_string(JSON.stringify(report, "  "))
    file.close()
    print("territory music check passed=%s steps=%d problems=%d" % [passed, steps.size(), problems.size()])
    music.queue_free()
    quit(0 if passed else 5)

var _sit_cache := {}
func _sit_data(bg: String, tid: String) -> Dictionary:
    if not _sit_cache.has(bg):
        _sit_cache[bg] = _read("state/conversion-cache/territories/%s/music/music.json" % bg).territories[tid].situations
    return _sit_cache[bg]

# World point inside range r from a deterministic local-space grid (row-vector matrix, same convention).
func _grid_point(r: Dictionary, n: int) -> Vector3:
    var m: Array = r.matrix
    var local := Vector3((n % 4) / 3.0 - 0.5, ((n / 4) % 4) / 3.0 - 0.5, ((n / 16) % 4) / 3.0 - 0.5) * 0.98
    return Vector3(local.x * m[0] + local.y * m[4] + local.z * m[8] + m[12],
        local.x * m[1] + local.y * m[5] + local.z * m[9] + m[13], local.x * m[2] + local.y * m[6] + local.z * m[10] + m[14])
