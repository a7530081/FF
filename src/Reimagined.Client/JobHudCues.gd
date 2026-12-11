extends VBoxContainer

# Generic job feedback under the job HUD, driven only by the authority's actor snapshot:
#   resources        {id: {value, maximum}}   -> one labelled bar per gauge (skips the ids that already have
#                                                their own display: BLM's native gauge, the stance line, MP)
#   effectStatuses   [{name, stacks, expiresAt, sourceStatusId, targetId, ...}] -> chips with the native status
#                                                icon when its row is in status_icons, otherwise the TC name
#   animationLockUntil / nextCastAt           -> "weave" cue: the window between two GCD skills in which an
#                                                off-GCD (gameplay.ogcd) ability fits, only for actors that own one
#   comboLast / comboUntil                    -> combo cue naming the owned abilities that continue it
# Bars and labels are the HUD's shared parts (BattleUiStyle, JobHud._bar_style look). No job gauge art is
# drawn: only jobhudblm0/1 are bound to ULD parts (docs/client-v31.md, "No-chore interface").
# Local ticks are extrapolated from the snapshot arrival like the recast views, so timers do not step at 20 Hz.

const Style = preload("BattleUiStyle.gd")
const SKIP := ["astralFire", "umbralIce", "umbralHearts", "polyglot", "astralSoul", "paradox", "mana"]
const GAUGE_COLOR := Color("e3c27a")
const READY_COLOR := Color("9de9c6")

var catalog: Dictionary = {}
var status_icons: Dictionary = {}
var project_root := ""
var kit_names: Dictionary = {}          # job id -> {resource id: TC name}
var gaps: Array = []                    # {job, resource, reason}: gauges drawn with the shared bar only
var gauge_box := VBoxContainer.new()
var rows: Dictionary = {}               # resource id -> {bar, value}
var effects := HFlowContainer.new()
var effect_views: Array = []            # {expires, label, base}
var effect_signature := ""
var weave := Label.new()
var combo := Label.new()
var actor: Dictionary = {}
var base_tick := 0
var received_ms := 0
var owns_ogcd := false
var animation_lock := 0.6
var weave_state := ""
var combo_state := ""

func _init() -> void:
    name = "JobCues"
    add_theme_constant_override("separation", 4)
    gauge_box.name = "JobGauges"
    gauge_box.add_theme_constant_override("separation", 3)
    add_child(gauge_box)
    effects.name = "EffectStatuses"
    effects.add_theme_constant_override("h_separation", 6)
    effects.add_theme_constant_override("v_separation", 3)
    add_child(effects)
    var timing := VBoxContainer.new()   # weave and combo cues on separate lines
    timing.add_theme_constant_override("separation", 2)
    add_child(timing)
    weave = Style.label("", 14, READY_COLOR)
    weave.name = "WeaveCue"
    timing.add_child(weave)
    combo = Style.label("", 14, Style.GOLD)
    combo.name = "ComboCue"
    timing.add_child(combo)
    hide()

func configure(root: String) -> void:
    project_root = root

func _names_for(job: String) -> Dictionary:
    if kit_names.has(job): return kit_names[job]
    var names: Dictionary = {}
    var path := project_root.path_join("data/jobs/curated/%s.kit.json" % job.to_lower())
    if not project_root.is_empty() and FileAccess.file_exists(path):
        var kit = JSON.parse_string(FileAccess.get_file_as_string(path))
        if kit is Dictionary:
            animation_lock = float(kit.get("animationLockSeconds", animation_lock))
            for resource in kit.get("resources", []):
                names[str(resource.get("id", ""))] = str(resource.get("name", ""))
    kit_names[job] = names
    return names

func sync(value: Dictionary, tick: int) -> void:
    actor = value
    base_tick = tick
    received_ms = Time.get_ticks_msec()
    var job := str(value.get("jobId", ""))
    var names := _names_for(job)
    _sync_gauges(value, job, names)
    _sync_effects(value, tick)
    owns_ogcd = false
    for id in value.get("abilities", {}):
        if catalog.get(id, {}).get("gameplay", {}).get("ogcd", false):
            owns_ogcd = true
            break
    visible = not rows.is_empty() or not effect_views.is_empty() or owns_ogcd or str(value.get("comboLast", "")) != ""
    _process(0.0)

func _sync_gauges(value: Dictionary, job: String, names: Dictionary) -> void:
    var wanted: Dictionary = {}
    var resources = value.get("resources")
    if resources is Dictionary:
        for id in resources:
            if id in SKIP: continue
            var entry = resources[id]
            if entry is Dictionary and int(entry.get("maximum", 0)) > 0: wanted[id] = entry
    var changed := wanted.keys() != rows.keys()
    if changed:
        for child in gauge_box.get_children():
            gauge_box.remove_child(child)
            child.queue_free()
        rows.clear()
        for id in wanted:
            var label_text: String = str(names.get(id, ""))
            if label_text.is_empty():
                label_text = str(id)
                gaps.append({"job": job, "resource": id, "reason": "no TC name in data/jobs/curated/%s.kit.json" % job.to_lower()})
            var row := HBoxContainer.new()
            row.name = "Gauge_" + str(id)
            row.add_theme_constant_override("separation", 8)
            var caption := Style.label(label_text, 14, GAUGE_COLOR)
            caption.custom_minimum_size.x = 76
            row.add_child(caption)
            var bar := ProgressBar.new()
            bar.show_percentage = false
            bar.custom_minimum_size = Vector2(0, 8)
            bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
            bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
            bar.add_theme_stylebox_override("background", Style.panel(Color("233049"), Color.TRANSPARENT, 3))
            bar.add_theme_stylebox_override("fill", Style.panel(GAUGE_COLOR, Color.TRANSPARENT, 3))
            row.add_child(bar)
            var number := Style.label("", 14)
            number.custom_minimum_size.x = 58
            number.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
            row.add_child(number)
            gauge_box.add_child(row)
            rows[id] = {"bar": bar, "value": number, "caption": caption}
    for id in rows:
        var entry: Dictionary = wanted[id]
        rows[id].bar.max_value = maxf(1.0, float(entry.maximum))
        rows[id].bar.value = float(entry.value)
        rows[id].value.text = "%d / %d" % [int(entry.value), int(entry.maximum)]

func _sync_effects(value: Dictionary, tick: int) -> void:
    var own: Array = []
    var list = value.get("effectStatuses")
    if list is Array:
        for status in list:
            var target := str(status.get("targetId", ""))
            if (target.is_empty() or target == str(value.get("id", ""))) and int(status.get("expiresAt", 0)) > tick: own.append(status)
    var signature := JSON.stringify(own.map(func(s): return [s.get("id"), s.get("stacks"), s.get("expiresAt")]))
    if signature == effect_signature: return
    effect_signature = signature
    for child in effects.get_children():
        effects.remove_child(child)
        child.queue_free()
    effect_views.clear()
    for status in own:
        var chip := PanelContainer.new()
        chip.add_theme_stylebox_override("panel", Style.panel(Color("17243a"), Color("3d5273"), 5, 4))
        var box := HBoxContainer.new()
        box.add_theme_constant_override("separation", 4)
        chip.add_child(box)
        var row_id := int(status.get("sourceStatusId", 0))
        var native = status_icons.get(row_id)
        if native is Dictionary and native.get("texture") != null:
            var icon := TextureRect.new()
            icon.texture = native.texture
            icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
            icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
            icon.custom_minimum_size = Vector2(18, 24)
            box.add_child(icon)
            chip.tooltip_text = "%s\n%s" % [native.get("name", status.get("name", "")), native.get("description", "")]
        else:
            chip.tooltip_text = str(status.get("name", ""))
        var text := Style.label("", 13)
        box.add_child(text)
        effects.add_child(chip)
        effect_views.append({"expires": int(status.get("expiresAt", 0)), "label": text, "name": str(status.get("name", status.get("id", ""))),
            "stacks": int(status.get("stacks", 0)), "icon": native is Dictionary and native.get("texture") != null})

func _now() -> float:
    return base_tick + clampf((Time.get_ticks_msec() - received_ms) * 0.06, 0.0, 60.0)

func _process(_delta: float) -> void:
    if not visible and actor.is_empty(): return
    var now := _now()
    for view in effect_views:
        var left := maxf(0.0, (float(view.expires) - now) / 60.0)
        var stacks: String = " ×%d" % view.stacks if int(view.stacks) > 1 else ""
        # With the native icon the name is in the tooltip; without it the TC name stands in for the icon.
        view.label.text = ("%s%s　%.0f" % ["" if view.icon else str(view.name), stacks, ceilf(left)]) if left >= 1.0 else ("%s%s　%.1f" % ["" if view.icon else str(view.name), stacks, left])
    # Weave cue: locked (animation lock) -> muted; between locks while the GCD rolls -> the window to use an oGCD.
    var lock_left := (float(actor.get("animationLockUntil", 0)) - now) / 60.0
    var gcd_left := (float(actor.get("nextCastAt", 0)) - now) / 60.0
    var next_weave := ""
    var weave_text := ""
    if owns_ogcd and lock_left > 0.0:
        next_weave = "locked"
        weave_text = "動作鎖定　%.1f 秒" % lock_left
    elif owns_ogcd and gcd_left > animation_lock:
        next_weave = "open"
        weave_text = "可穿插能力技　GCD 剩 %.1f 秒" % gcd_left
    weave.text = weave_text
    weave.visible = not weave_text.is_empty()
    if next_weave != weave_state:
        weave_state = next_weave
        weave.add_theme_color_override("font_color", READY_COLOR if next_weave == "open" else Style.MUTED)
    var last = actor.get("comboLast")
    var combo_left := (float(actor.get("comboUntil", 0)) - now) / 60.0
    if last != null and str(last) != "" and combo_left > 0.0:
        var follow: Array = []
        for id in actor.get("abilities", {}):
            if str(catalog.get(id, {}).get("gameplay", {}).get("comboAfter", "")) == str(last): follow.append(str(catalog[id].get("name", id)))
        combo.text = "連擊　%s%s　剩 %.1f 秒" % [str(catalog.get(last, {}).get("name", last)), "　→　" + "／".join(follow) if not follow.is_empty() else "", combo_left]
        combo.visible = true
        combo_state = "on"
    else:
        combo.visible = false
        combo_state = ""
