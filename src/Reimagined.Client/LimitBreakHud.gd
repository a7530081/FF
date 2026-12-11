extends PanelContainer

# Limit-break gauge (docs/server-v31.md "Limit break"): `state.combat.limitBreak` {value, maximum, bars, barsFilled, unitsPerBar, abilities[]}
# drawn as `bars` segments below the party list, with the auto-limit-break toggle (`auto-limit-break {enabled}`, career.autoLimitBreakEnabled,
# null = on) and, when the own ability is ready, a button / the L key that sends `limit-break {abilityId}`. No original gauge art is bound:
# the bar is the project's own style (same gap as the job gauges, docs/client-v31.md).

signal command_requested(kind: String, args: Dictionary)

const Style = preload("BattleUiStyle.gd")
const WIDTH := 250.0

var title := Style.label("極限技", 14, Style.GOLD)
var segments := HBoxContainer.new()
var bars: Array = []
var value_label := Style.label("", 12, Style.MUTED)
var auto_toggle := CheckButton.new()
var fire_button := Style.button("", Style.GOLD, true)
var ability_id := ""
var ready_to_fire := false
var syncing := false
var log_lines: Array = []

func _ready() -> void:
    name = "LimitBreakHud"
    mouse_filter = Control.MOUSE_FILTER_STOP
    add_theme_stylebox_override("panel", Style.panel(Color(0.06, 0.08, 0.12, 0.82), Color("34445f"), 4, 6))
    custom_minimum_size = Vector2(WIDTH, 0)
    var column := VBoxContainer.new()
    column.add_theme_constant_override("separation", 3)
    add_child(column)
    var head := HBoxContainer.new()
    column.add_child(head)
    title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    head.add_child(title)
    head.add_child(value_label)
    segments.add_theme_constant_override("separation", 3)
    segments.custom_minimum_size = Vector2(WIDTH - 12, 12)
    column.add_child(segments)
    auto_toggle.text = "自動極限技"
    auto_toggle.name = "AutoLimitBreak"
    auto_toggle.add_theme_font_size_override("font_size", 13)
    auto_toggle.focus_mode = Control.FOCUS_NONE
    auto_toggle.toggled.connect(func(on): if not syncing: command_requested.emit("auto-limit-break", {"enabled": on}))
    column.add_child(auto_toggle)
    fire_button.name = "LimitBreakFire"
    fire_button.pressed.connect(fire)
    column.add_child(fire_button)
    hide()

# Returns true when the gauge is shown. `names`: catalog ability id -> {name}. `own`: the own actor id.
func update_from(combat, career: Dictionary, own: String, names: Dictionary, below: Vector2) -> bool:
    var limit = combat.get("limitBreak") if combat is Dictionary else null
    if not limit is Dictionary or int(limit.get("bars", 0)) <= 0:
        ready_to_fire = false
        hide()
        return false
    show()
    position = below
    var bar_count := int(limit.bars)
    while bars.size() < bar_count:
        var bar := ProgressBar.new()
        bar.custom_minimum_size = Vector2((WIDTH - 12 - 3 * (bar_count - 1)) / bar_count, 10)
        bar.show_percentage = false
        bar.min_value = 0
        bar.max_value = 1
        bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
        bar.add_theme_stylebox_override("background", Style.panel(Color("182030"), Color("34445f"), 2, 0))
        bar.add_theme_stylebox_override("fill", Style.panel(Color("e8b34a"), Color("e8b34a"), 2, 0))
        segments.add_child(bar)
        bars.append(bar)
    while bars.size() > bar_count:
        var extra: Node = bars.pop_back()
        segments.remove_child(extra)
        extra.queue_free()
    var per_bar := maxf(1.0, float(limit.get("unitsPerBar", 10000)))
    var value := float(limit.get("value", 0))
    for i in bars.size():
        bars[i].value = clampf((value - i * per_bar) / per_bar, 0.0, 1.0)
        bars[i].modulate = Color.WHITE if bool(limit.get("inCombat", false)) or value > 0 else Color(1, 1, 1, 0.6)
    var filled := int(limit.get("barsFilled", 0))
    value_label.text = "%d / %d" % [filled, bar_count]
    syncing = true
    var on: bool = career.get("autoLimitBreakEnabled") == null or bool(career.get("autoLimitBreakEnabled"))
    auto_toggle.button_pressed = on
    syncing = false
    # The own highest ready ability.
    ability_id = ""
    var label := ""
    var best_tier := 0
    for ability in limit.get("abilities", []):
        if str(ability.get("actorId", "")) != own: continue
        var tier := int(ability.get("tier", 0))
        if bool(ability.get("ready", false)) and tier >= best_tier:
            best_tier = tier
            ability_id = str(ability.get("abilityId", ""))
            label = str(names.get(ability_id, {}).get("name", ability_id))
    ready_to_fire = not ability_id.is_empty() and filled >= 1
    fire_button.visible = ready_to_fire
    fire_button.text = "%s　L" % label
    return true

func fire() -> void:
    if not ready_to_fire or ability_id.is_empty(): return
    log_lines.append("fire %s" % ability_id)
    command_requested.emit("limit-break", {"abilityId": ability_id})
