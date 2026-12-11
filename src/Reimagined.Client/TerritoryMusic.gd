extends RefCounted
# Pure selection logic for position-based territory music (docs/territory-music.md, rules 1-4 and 8).
# No audio, no scene access: feed it one territory entry of music.json and ask select().
# Slot kinds: "track" plays state/conversion-cache/audio/bgm cue "bgm.<id>"; anything else, or BGM id 0/1, is silence.

# UNVERIFIED (doc rule 2): the local sheets do not hold the day/night switch hours.
# Provisional Eorzea hours: day 06:00-18:00, daybreak slot 05:00-06:00 only when the situation defines one.
const DAY_START := 6.0
const DAY_END := 18.0
const DAYBREAK_START := 5.0

var territory_id := 0
var base: Dictionary = {}
var situations: Dictionary = {}
var ranges: Array = []          # prepared base/festival candidates, file order
# Selection state. select() updates it (priority ties keep the range already chosen; zoneInOnly handling).
var current_range_id := ""
var zone_in_pending := true
var zone_in_locked: Dictionary = {}

func setup(entry: Dictionary) -> void:
    territory_id = int(entry.get("territoryType", 0))
    base = entry.get("base", {}) if entry.get("base") is Dictionary else {}
    situations = entry.get("situations", {}) if entry.get("situations") is Dictionary else {}
    ranges = []
    for raw in entry.get("ranges", []):
        if not raw is Dictionary: continue
        var activation := str(raw.get("activation", ""))
        if activation != "base" and activation != "festival": continue   # temporary ranges are never active
        if not raw.get("enabled", false) or not raw.get("bgmEnabled", false): continue
        var inv = raw.get("inverseMatrix", [])
        if not inv is Array or inv.size() != 16: continue
        var pos = raw.get("position", [0, 0, 0])
        var scale = raw.get("scale", [1, 1, 1])
        var inv_f := PackedFloat64Array()
        for v in inv: inv_f.append(float(v))
        ranges.append({"id": str(raw.get("id", "")), "inv": inv_f, "shape": str(raw.get("shape", "")),
            "priority": int(raw.get("priority", 0)), "zoneInOnly": bool(raw.get("zoneInOnly", false)),
            "festivalId": int(raw.get("festivalId", 0)), "activation": activation,
            "situation": int(raw.get("situation", 0)), "kind": str(raw.get("situationKind", "situation")),
            "center": Vector3(float(pos[0]), float(pos[1]), float(pos[2])),
            "extent": maxf(float(scale[0]), maxf(float(scale[1]), float(scale[2]))) * 0.5})

func reset_state() -> void:
    current_range_id = ""
    zone_in_pending = true
    zone_in_locked = {}

# Row-vector convention (point @ inverseMatrix), the same as build_area_audio.py.
static func local_point(inv: PackedFloat64Array, p: Vector3) -> Vector3:
    return Vector3(
        p.x * inv[0] + p.y * inv[4] + p.z * inv[8] + inv[12],
        p.x * inv[1] + p.y * inv[5] + p.z * inv[9] + inv[13],
        p.x * inv[2] + p.y * inv[6] + p.z * inv[10] + inv[14])

# Cylinder: local x/z inside a circle of radius 1, like the authority's FieldMusicRange.Contains (2026-12-05; it was
# 0.5, which excluded the zone-in PopRange of 140's range 4083218). Box and the y extent stay +-0.5 here, while the
# authority uses +-1 for both (unreconciled, see docs/client-v31.md). None of it is checked against the native volume.
func contains(range_info: Dictionary, p: Vector3) -> bool:
    var l := local_point(range_info.inv, p)
    if absf(l.y) > 1.0: return false
    if str(range_info.shape).ends_with("Cylinder"): return l.x * l.x + l.z * l.z <= 1.0
    return absf(l.x) <= 1.0 and absf(l.z) <= 1.0

func _slot_name(situation: Dictionary, hour: float) -> String:
    if hour >= DAYBREAK_START and hour < DAY_START and _slot_track(situation, "daybreak") >= 2: return "daybreak"
    return "day" if hour >= DAY_START and hour < DAY_END else "night"

static func _slot_track(situation: Dictionary, slot: String) -> int:
    var s = situation.get(slot)
    if not s is Dictionary or str(s.get("kind", "")) != "track": return 0
    var id := int(s.get("bgmId", 0))
    return id if id >= 2 else 0     # BGM 0 = no slot, BGM 1 = BGM_Null silence

# One situation -> {"bgmId", "slot", "silent"}. Battle slot only while fighting and only when it has a track
# (ASSUMED: an empty/silent battle slot keeps the day/night track).
func situation_track(situation_id: int, hour: float, in_combat: bool) -> Dictionary:
    var situation = situations.get(str(situation_id))
    if not situation is Dictionary: return {"bgmId": 0, "slot": "", "silent": true, "missing": true}
    if in_combat:
        var battle := _slot_track(situation, "battle")
        if battle > 0: return {"bgmId": battle, "slot": "battle", "silent": false}
    var slot := _slot_name(situation, hour)
    var id := _slot_track(situation, slot)
    return {"bgmId": id, "slot": slot, "silent": id == 0}

func base_track(hour: float, in_combat: bool) -> Dictionary:
    var kind := str(base.get("kind", "none"))
    var value := int(base.get("value", 0))
    match kind:
        "situation": return situation_track(value, hour, in_combat)
        "bgm": return {"bgmId": value if value >= 2 else 0, "slot": "direct", "silent": value < 2}
        "switch":
            # UNVERIFIED: none of the five converted territories use BGMSwitch. Play the subrow-0 default;
            # the quest-driven subrows need server quest state. Accepts base.default as situation or direct BGM id.
            var d := int(base.get("default", 0))
            if situations.has(str(d)): return situation_track(d, hour, in_combat)
            return {"bgmId": d if d >= 2 else 0, "slot": "direct", "silent": d < 2}
    return {"bgmId": 0, "slot": "", "silent": true}

# Full selection. festivals: Dictionary of active festival ids (empty by default). Returns
# {"bgmId","slot","silent","source":"base"|"range","rangeId","situation"}.
func select(p: Vector3, hour: float, in_combat: bool, festivals: Dictionary = {}) -> Dictionary:
    var inside: Array = []
    var still_locked := {}
    for r in ranges:
        if r.activation == "festival" and not festivals.has(r.festivalId): continue
        if not contains(r, p): continue
        if r.zoneInOnly:
            # ASSUMED: a zoneInOnly range applies only to the position the player zoned in at, and stays
            # applicable until the player leaves it.
            if not zone_in_pending and not zone_in_locked.has(r.id): continue
            still_locked[r.id] = true
        inside.append(r)
    zone_in_locked = still_locked
    zone_in_pending = false
    var best: Dictionary = {}
    for r in inside:
        if r.kind != "situation" or not situations.has(str(r.situation)): continue
        if best.is_empty() or r.priority > best.priority \
                or (r.priority == best.priority and r.id == current_range_id and best.id != current_range_id):
            best = r
    if best.is_empty():
        current_range_id = ""
        var b := base_track(hour, in_combat)
        b["source"] = "base"
        b["rangeId"] = ""
        b["situation"] = int(base.get("value", 0))
        return b
    current_range_id = best.id
    var t := situation_track(best.situation, hour, in_combat)
    t["source"] = "range"
    t["rangeId"] = best.id
    t["situation"] = best.situation
    return t

# Tracks of the base situation (all slots) for prefetch on zone-in.
func base_track_ids() -> Array:
    var ids: Array = []
    var kind := str(base.get("kind", "none"))
    var value := int(base.get("value", 0))
    var sit := value
    if kind == "switch": sit = int(base.get("default", 0))
    if (kind == "situation" or kind == "switch") and situations.has(str(sit)):
        ids = _situation_ids(situations[str(sit)])
    elif kind == "bgm" and value >= 2: ids.append(value)
    elif kind == "switch" and sit >= 2: ids.append(sit)
    return ids

static func _situation_ids(situation: Dictionary) -> Array:
    var ids: Array = []
    for slot in ["day", "night", "battle", "daybreak"]:
        var id := _slot_track(situation, slot)
        if id > 0 and id not in ids: ids.append(id)
    return ids

# Tracks of ranges whose volume lies within `radius` of p (rough bounding sphere).
func nearby_track_ids(p: Vector3, radius: float) -> Array:
    var ids: Array = []
    for r in ranges:
        if r.activation == "festival" or not situations.has(str(r.situation)): continue
        if p.distance_to(r.center) - r.extent > radius: continue
        for id in _situation_ids(situations[str(r.situation)]):
            if id not in ids: ids.append(id)
    return ids

static func load_entry(project_root: String, bg_name: String, territory_id_value: int) -> Dictionary:
    var path := project_root + "/state/conversion-cache/territories/" + bg_name + "/music/music.json"
    if not FileAccess.file_exists(path): return {}
    var parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
    if not parsed is Dictionary: return {}
    var entry = parsed.get("territories", {}).get(str(territory_id_value))
    return entry if entry is Dictionary else {}
