extends Control

# Main-scenario journal and guidance on the server's step runtime (docs/server-v31.md "Main scenario step runtime", `state.quests`):
#  - tracker (top right): the quest of `guide`, its current objective text, progress, distance, a 前往 button and the blocked reason;
#  - journal window (J): every active quest with its objectives, every quest that can be accepted (issuer, place), the blocked reason
#    of the route and a 前往 button per quest;
#  - world marker: a diamond with the target's name and the live distance (own position against the target; drawn by this control).
# `story-goto` (read-only) is asked by Main; the answer arrives in `show_route` and is turned into one-click travel offers (aethernet,
# teleport with its fee, territory-go) or a marker only (walk, exit, warp). Nothing here completes a step.

signal goto_requested(quest_id: int)
signal travel_requested(kind: String, args: Dictionary)
signal legacy_requested

const Style = preload("BattleUiStyle.gd")
const TRACKER_WIDTH := 360

var quests: Dictionary = {}
var route: Dictionary = {}               # last story-goto result (view)
var marker_native := Vector3.INF         # target, native world metres
var marker_label := ""
var marker_territory := 0
var marker_key := ""                     # "questId:todoIndex" the route was asked for
var own_native := Vector3.INF
var own_territory := 0
var camera: Camera3D = null
var native_to_world: Callable = Callable()
var route_note := ""                     # server refusal / blocked text of the last 前往
var travel_offers: Array = []            # [{label, kind, args}] of the current route
var signature := ""
var tracker := PanelContainer.new()
var tracker_body := VBoxContainer.new()
var window := PanelContainer.new()
var window_body := VBoxContainer.new()
var window_scroll := ScrollContainer.new()
var log_lines: Array = []

func _ready() -> void:
    name = "QuestGuide"
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    mouse_filter = Control.MOUSE_FILTER_IGNORE
    tracker.name = "QuestTracker"
    tracker.set_anchors_preset(Control.PRESET_TOP_RIGHT)
    tracker.offset_left = -TRACKER_WIDTH - 24
    tracker.offset_right = -24
    tracker.offset_top = 24
    tracker.add_theme_stylebox_override("panel", Style.window_frame())
    tracker.mouse_filter = Control.MOUSE_FILTER_STOP
    tracker.add_child(tracker_body)
    tracker_body.add_theme_constant_override("separation", 5)
    add_child(tracker)
    tracker.hide()
    window.name = "QuestJournal"
    window.set_anchors_preset(Control.PRESET_TOP_RIGHT)
    window.offset_left = -560
    window.offset_right = -24
    window.offset_top = 24
    window.add_theme_stylebox_override("panel", Style.window_frame())
    window.mouse_filter = Control.MOUSE_FILTER_STOP
    var column := VBoxContainer.new()
    window.add_child(column)
    var header := HBoxContainer.new()
    column.add_child(header)
    var title := Style.label("任務日誌", 24, Style.GOLD)
    title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    header.add_child(title)
    var other := Style.button("職業任務", Style.MUTED)
    other.name = "OpenJobQuests"
    other.pressed.connect(func(): hide_window(); legacy_requested.emit())
    header.add_child(other)
    var close := Style.button("關閉　J", Style.MUTED)
    close.name = "CloseGuideJournal"
    close.pressed.connect(hide_window)
    header.add_child(close)
    column.add_child(Style.title_rule())
    window_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
    window_scroll.custom_minimum_size = Vector2(510, 560)
    window_body.add_theme_constant_override("separation", 8)
    window_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    window_scroll.add_child(window_body)
    column.add_child(window_scroll)
    add_child(window)
    window.hide()

func window_visible() -> bool:
    return window.visible

func toggle_window() -> void:
    if window.visible: hide_window()
    else:
        window.show()
        _render_window()

func hide_window() -> void:
    window.hide()

# ---------------------------------------------------------------- data

func sync(incoming) -> void:
    quests = incoming if incoming is Dictionary else {}
    var sig := JSON.stringify([quests.get("active", []).map(func(q): return [q.get("id"), q.get("readyToTurnIn"), q.get("objectives", []).map(func(o): return [o.get("todoIndex"), o.get("progress"), o.get("text")])]),
        quests.get("available", []).map(func(q): return q.get("id")), quests.get("guide", {}).get("questId") if quests.get("guide") is Dictionary else null,
        quests.get("blocked", {}).get("id") if quests.get("blocked") is Dictionary else null])
    if sig == signature: return
    signature = sig
    # A route answered for an objective that is no longer the guide is stale.
    var guide = quests.get("guide")
    var key := "%s:%s" % [guide.get("questId"), guide.get("todoIndex")] if guide is Dictionary else ""
    if not marker_key.is_empty() and key != marker_key:
        clear_route()
    _render_tracker()
    if window.visible: _render_window()

var asked_territory := 0
func set_own(native: Vector3, territory: int) -> void:
    own_native = native
    # A route answered in another territory is stale once the player has crossed over: ask again for the same quest (no-chore).
    if territory != 0 and own_territory != 0 and territory != own_territory and marker_key != "":
        var quest := int(route.get("questId", 0))
        own_territory = territory
        clear_route()
        if quest > 0: goto_requested.emit(quest)
        return
    own_territory = territory

func clear_route() -> void:
    route = {}
    marker_native = Vector3.INF
    marker_label = ""
    marker_key = ""
    route_note = ""
    travel_offers = []
    if is_inside_tree():
        _render_tracker()
        queue_redraw()

# The goto result (story-goto `result`) with the marker position and the offers Main resolved from the territory state.
func show_route(result: Dictionary, marker: Vector3, label: String, offers: Array) -> void:
    route = result
    marker_native = marker
    marker_label = label
    marker_territory = int(result.get("territoryId", 0))
    marker_key = "%s:%s" % [result.get("questId"), result.get("todoIndex")]
    travel_offers = offers
    route_note = ""
    log_lines.append("route %s kind %s offers %d" % [marker_key, str(route.get("route", {}).get("kind")), offers.size()])
    _render_tracker()
    if window.visible: _render_window()
    queue_redraw()

func show_refusal(reason: String, detail: String) -> void:
    route = {}
    marker_native = Vector3.INF
    travel_offers = []
    # The blocked line is already shown once (tracker / journal); the refusal that only repeats it adds nothing.
    route_note = "" if (reason in ["story-goto-nothing", "story-blocked"] and not blocked().is_empty()) else (detail if not detail.is_empty() else reason)
    log_lines.append("refusal %s: %s" % [reason, detail])
    _render_tracker()
    if window.visible: _render_window()
    queue_redraw()

func blocked() -> Dictionary:
    var b = quests.get("blocked")
    return b if b is Dictionary else {}

func guide_objective() -> Dictionary:
    var g = quests.get("guide")
    return g if g is Dictionary else {}

func blocked_text() -> String:
    var b := blocked()
    if b.is_empty(): return ""
    return blocked_line(b)

# One short Traditional Chinese line for the player, from the server's blocked fields: quest name, the ToDo text in parentheses and the
# cause class read from the reason (`state.quests.blocked.reason` is one diagnostic string: "ToDo N (text): <cause>"). The full
# diagnostic stays in the journal's detail line.
static func blocked_line(b: Dictionary) -> String:
    var reason := str(b.get("reason", ""))
    var todo := ""
    var cause := reason
    var rx := RegEx.new()
    rx.compile("^ToDo (\\d+) \\((.*?)\\): (.*)$")
    var m := rx.search(reason)
    if m != null:
        todo = m.get_string(2)
        cause = m.get_string(3)
    var why := "目前無法進行"
    if cause.begins_with("instanced battle"): why = "任務戰鬥尚未開放"
    elif cause.begins_with("kill target"): why = "討伐目標尚未綁定"
    elif cause.contains("is not placed in the served"): why = "討伐目標尚未配置於此區域"
    elif cause.contains("not built on the server") or cause.contains("territory that is not built"): why = "所在區域尚未開放"
    var line := "主線在「%s」暫停：%s" % [str(b.get("name", "")), why]
    if not todo.is_empty(): line += "（%s）" % todo
    return line

func tracker_text() -> String:
    var g := guide_objective()
    if g.is_empty(): return blocked_text()
    return "%s　%s" % [str(g.get("questName", "")), _objective_line(g)]

func _objective_line(o: Dictionary) -> String:
    var text := str(o.get("text", ""))
    if str(o.get("type", "")) == "accept": return "前往接取：%s" % str(o.get("targetName", ""))
    var count := int(o.get("count", 1))
    if count > 1: text += "　%d / %d" % [int(o.get("progress", 0)), count]
    return text

# ---------------------------------------------------------------- tracker

func _render_tracker() -> void:
    for old in tracker_body.get_children():
        tracker_body.remove_child(old)
        old.queue_free()
    var g := guide_objective()
    var b := blocked()
    if g.is_empty() and b.is_empty() and route_note.is_empty():
        tracker.hide()
        return
    tracker.show()
    var head := HBoxContainer.new()
    tracker_body.add_child(head)
    var title := Style.label(str(g.get("questName", "主線任務")) if not g.is_empty() else "主線任務", 17, Style.GOLD)
    title.name = "TrackerTitle"
    title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    head.add_child(title)
    if not g.is_empty():
        var level := _level_of(int(g.get("questId", 0)))
        if level > 0: head.add_child(Style.label("Lv.%d" % level, 14, Style.MUTED))
        var line := Style.label(_objective_line(g), 15)
        line.name = "TrackerObjective"
        line.custom_minimum_size.x = TRACKER_WIDTH - 40
        line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        tracker_body.add_child(line)
        var place := str(route.get("placeName", ""))
        var where := Style.label(_where_line(g), 13, Style.MUTED)
        where.name = "TrackerWhere"
        where.custom_minimum_size.x = TRACKER_WIDTH - 40
        where.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        tracker_body.add_child(where)
        var row := HBoxContainer.new()
        tracker_body.add_child(row)
        var go := Style.button("前往　G", Style.GOLD, true)
        go.name = "GuideGoto"
        go.pressed.connect(func(): goto_requested.emit(int(g.get("questId", 0))))
        row.add_child(go)
        var journal_button := Style.button("日誌　J", Style.MUTED)
        journal_button.name = "GuideJournal"
        journal_button.pressed.connect(toggle_window)
        row.add_child(journal_button)
        for offer in travel_offers: _offer_button(tracker_body, offer)
        if not route.is_empty() and route.get("route", {}).get("note") != null and str(route.route.get("kind", "")) in ["aethernet", "go", "none", "exit", "warp"]:
            var note := Style.label(_route_hint(), 13, Style.MUTED)
            note.name = "RouteHint"
            note.custom_minimum_size.x = TRACKER_WIDTH - 40
            note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
            tracker_body.add_child(note)
    else:
        var journal_button := Style.button("日誌　J", Style.MUTED)
        journal_button.name = "GuideJournal"
        journal_button.pressed.connect(toggle_window)
        tracker_body.add_child(journal_button)
    if not b.is_empty() and (g.is_empty() or int(b.get("order", 0)) <= 0):
        tracker_body.add_child(_blocked_label(b))
    if not route_note.is_empty():
        var warn := Style.label(route_note, 14, Color("f0b070"))
        warn.name = "RouteRefusal"
        warn.custom_minimum_size.x = TRACKER_WIDTH - 40
        warn.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        tracker_body.add_child(warn)

func _blocked_label(b: Dictionary) -> Label:
    var label := Style.label(blocked_line(b), 14, Color("f0b070"))
    label.name = "BlockedReason"
    label.custom_minimum_size.x = TRACKER_WIDTH - 40
    label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    return label

func _level_of(quest_id: int) -> int:
    for q in quests.get("active", []) + quests.get("available", []):
        if int(q.get("id", 0)) == quest_id: return int(q.get("level", 0))
    return 0

func _where_line(g: Dictionary) -> String:
    var target := str(g.get("targetName", ""))
    var parts: Array = []
    if not target.is_empty(): parts.append(target)
    if not route.is_empty() and str(route.get("placeName", "")) != "": parts.append(str(route.placeName))
    var distance := _live_distance()
    if distance >= 0.0: parts.append("距離 %d 公尺" % int(round(distance)))
    elif g.get("distance") != null and int(g.get("territoryId", 0)) == own_territory: parts.append("距離約 %d 公尺" % int(g.distance))
    return "　".join(parts)

func _route_hint() -> String:
    var kind := str(route.get("route", {}).get("kind", ""))
    match kind:
        "aethernet": return "可在乙太之光／水晶旁使用乙太之光網路；也可直接步行（標記）。"
        "exit": return "目標在另一個區域：沿標記走到出口，經 %s。" % _hops_text()
        "warp": return "目標區域需搭乘：與標記處的人物交談。"
        "go": return "原作沒有對應的移動方式，只能用專案指令直接前往。"
        "none": return "目標區域尚未開放。"
    return ""

func _hops_text() -> String:
    var hops = route.get("route", {}).get("hops")
    return " → ".join((hops as Array).map(func(h): return str(h))) if hops is Array else ""

func _offer_button(parent: Control, offer: Dictionary) -> void:
    var button := Style.button(str(offer.label), Style.GOLD)
    button.name = "Travel_" + str(offer.kind)
    button.pressed.connect(func(): travel_requested.emit(str(offer.kind), offer.get("args", {})))
    parent.add_child(button)

func _live_distance() -> float:
    if marker_native == Vector3.INF or own_native == Vector3.INF: return -1.0
    if marker_territory != 0 and own_territory != 0 and marker_territory != own_territory and str(route.get("route", {}).get("kind", "")) not in ["exit", "aethernet", "warp"]: return -1.0
    return Vector2(marker_native.x - own_native.x, marker_native.z - own_native.z).length()

# ---------------------------------------------------------------- journal window

func _render_window() -> void:
    for old in window_body.get_children():
        window_body.remove_child(old)
        old.queue_free()
    var active: Array = quests.get("active", [])
    var available: Array = quests.get("available", [])
    var g := guide_objective()
    if active.is_empty() and available.is_empty():
        window_body.add_child(_line("目前沒有進行中或可接取的主線任務。", 16, Style.MUTED))
    if not active.is_empty(): window_body.add_child(Style.journal_section("進行中"))
    for quest in active:
        var id := int(quest.get("id", 0))
        var head := HBoxContainer.new()
        window_body.add_child(head)
        var title := Style.label("%s　Lv.%d" % [str(quest.get("name", "")), int(quest.get("level", 0))], 18, Style.GOLD)
        title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
        title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        head.add_child(title)
        var go := Style.button("前往", Style.GOLD)
        go.name = "JournalGoto_%d" % id
        go.pressed.connect(func(): goto_requested.emit(id))
        head.add_child(go)
        var status := "可交付" if bool(quest.get("readyToTurnIn", false)) else "進行中"
        window_body.add_child(_line(status, 13, Style.MUTED))
        for objective in quest.get("objectives", []):
            var done := int(objective.get("progress", 0)) >= int(objective.get("count", 1)) and int(objective.get("count", 1)) > 0
            var current := not g.is_empty() and int(g.get("questId", 0)) == id and int(g.get("todoIndex", -9)) == int(objective.get("todoIndex", -8))
            var mark := "✓ " if done else ("◆ " if current else "· ")
            window_body.add_child(_line(mark + _objective_line(objective), 15, Style.MUTED if done else Style.TEXT))
        var journal = quest.get("journal")
        if journal is Dictionary and not str(journal.get("text", "")).is_empty():
            window_body.add_child(_line(str(journal.text), 13, Style.MUTED))
        var rewards = quest.get("rewards")
        if rewards is Dictionary: window_body.add_child(_line(_reward_line(rewards), 13, Style.GOLD))
    if not available.is_empty(): window_body.add_child(Style.journal_section("可接取"))
    for quest in available:
        var id := int(quest.get("id", 0))
        var head := HBoxContainer.new()
        window_body.add_child(head)
        var title := Style.label("%s　Lv.%d" % [str(quest.get("name", "")), int(quest.get("level", 0))], 18, Style.TEXT)
        title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
        title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
        head.add_child(title)
        var go := Style.button("前往", Style.GOLD)
        go.name = "JournalGoto_%d" % id
        go.pressed.connect(func(): goto_requested.emit(id))
        head.add_child(go)
        var issuer = quest.get("issuer")
        if issuer is Dictionary: window_body.add_child(_line("派任者　%s" % str(issuer.get("targetName", "")), 14, Style.MUTED))
    var b := blocked()
    if not b.is_empty():
        var pause_header := Style.journal_section("主線暫停")
        pause_header.custom_minimum_size.y = 28
        window_body.add_child(pause_header)
        window_body.add_child(_blocked_label(b))
        var detail := _line("詳細：%s" % str(b.get("reason", "")), 12, Style.MUTED)
        detail.name = "BlockedDetail"
        window_body.add_child(detail)
    if not route.is_empty() or not route_note.is_empty() or not travel_offers.is_empty():
        window_body.add_child(Style.journal_section("前往"))
        if not route.is_empty(): window_body.add_child(_line(_where_line(g if not g.is_empty() else route), 14, Style.MUTED))
        for offer in travel_offers: _offer_button(window_body, offer)
        if not route_note.is_empty(): window_body.add_child(_line(route_note, 14, Color("f0b070")))

func _reward_line(rewards: Dictionary) -> String:
    var parts: Array = []
    if int(rewards.get("gil", 0)) > 0: parts.append("金幣 %d" % int(rewards.gil))
    if int(rewards.get("experience", 0)) > 0: parts.append("經驗值 %d" % int(rewards.experience))
    var items = rewards.get("items")
    if items is Array and not items.is_empty(): parts.append("道具 %d 項" % items.size())
    return "報酬　" + "　".join(parts) if not parts.is_empty() else ""

func _line(text: String, size: int, color: Color) -> Label:
    var label := Style.label(text, size, color)
    label.custom_minimum_size.x = 470
    label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    return label

# ---------------------------------------------------------------- marker

func _process(_delta: float) -> void:
    if marker_native != Vector3.INF:
        # Reaching the target removes the marker (the step itself is the server's).
        if own_native != Vector3.INF and own_territory == marker_territory and Vector2(marker_native.x - own_native.x, marker_native.z - own_native.z).length() < 2.5:
            clear_route()
        else:
            queue_redraw()
    if tracker.visible and marker_native != Vector3.INF:
        var where := tracker_body.get_node_or_null("TrackerWhere") as Label
        if where != null: where.text = _where_line(guide_objective())

func _draw() -> void:
    if marker_native == Vector3.INF or camera == null or not native_to_world.is_valid(): return
    var world: Vector3 = native_to_world.call(marker_native)
    var size_px := get_viewport_rect().size
    var behind := camera.is_position_behind(world)
    var point := camera.unproject_position(world + Vector3.UP * 2.2)
    if behind:
        point = Vector2(size_px.x - point.x, size_px.y - 40.0)
    point.x = clampf(point.x, 40.0, size_px.x - 40.0)
    point.y = clampf(point.y, 70.0, size_px.y - 120.0)
    var gold := Color("f3d28a")
    var shape := PackedVector2Array([point + Vector2(0, -13), point + Vector2(11, 0), point + Vector2(0, 13), point + Vector2(-11, 0)])
    draw_colored_polygon(shape, Color(gold.r, gold.g, gold.b, 0.92))
    draw_polyline(PackedVector2Array([shape[0], shape[1], shape[2], shape[3], shape[0]]), Color("2b2111"), 2.0)
    var font := ThemeDB.fallback_font
    var text := marker_label
    var distance := _live_distance()
    if distance >= 0.0: text += "　%d m" % int(round(distance))
    var width := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x
    var origin := point + Vector2(-width * 0.5, 34)
    draw_string_outline(font, origin, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, 5, Color("141820"))
    draw_string(font, origin, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, gold)
