extends PanelContainer

signal choice_requested(choice_id: String, option: String)

const Style = preload("BattleUiStyle.gd")
const SAFE = Color("98c7d3")
const TRIAL = Color("e9b379")
var presentation: RefCounted
var body := VBoxContainer.new()
var choice_id := ""
var choice_status := ""
var next_name := ""
var deadline_ms := 0
var final_bonus_xp := 0
var clock_label: Label
var queue_note: Label
var submitting := false
var action_buttons: Array[Button] = []

func _ready() -> void:
    name = "IntermissionPanel"
    # The panel is a notice over the battle screen: only its choice buttons take the mouse, the empty parts and the compact result let
    # clicks through to the hotbar below (spell-chain k11-us6: the panel at 944,38 466x463 blocked out-of-combat ability clicks).
    mouse_filter = Control.MOUSE_FILTER_IGNORE
    anchor_left = 1.0
    anchor_right = 1.0
    offset_left = -496
    offset_right = -30
    custom_minimum_size.x = 466
    var border = Style.panel(Color("12202c"),Color("776b54"),10,16)
    border.shadow_size = 9
    border.shadow_color = Color(0,0,0,0.43)
    add_theme_stylebox_override("panel",border)
    body.name = "Body"
    body.add_theme_constant_override("separation",10)
    add_child(body)
    minimum_size_changed.connect(_fit_content)
    hide()
    set_process(false)

func sync_run(run, encounter_name: String) -> bool:
    var decision = run.get("intermission") if run is Dictionary and str(run.get("mode","")).to_lower() != "fixedchallenge" else null
    var id = str(decision.get("id","")) if decision is Dictionary else ""
    var phase = str(decision.get("status","")).to_lower() if decision is Dictionary else ""
    var bonus = int(decision.get("finalBonusCareerXp",0)) if decision is Dictionary else 0
    var is_pending = phase == "pending"
    if id != choice_id or phase != choice_status or encounter_name != next_name or bonus != final_bonus_xp:
        choice_id = id
        choice_status = phase
        next_name = encounter_name
        final_bonus_xp = bonus
        submitting = false
        clock_label = null
        queue_note = null
        action_buttons.clear()
        for child in body.get_children():
            body.remove_child(child)
            child.queue_free()
        visible = not id.is_empty() and phase in ["pending","trial","safe","succeeded","failed"]
        set_process(visible and is_pending)
        if visible:
            if is_pending: _offer()
            else: _result()
            _fit_content.call_deferred()
    if visible and is_pending:
        deadline_ms = int(decision.get("deadlineUtcMs",0))
        queue_note.visible = run.get("offers") is Dictionary
        _update_clock()
    return visible and is_pending

func _offer() -> void:
    anchor_top = 0.0
    anchor_bottom = 0.0
    offset_top = 38
    offset_bottom = 38
    var heading := HBoxContainer.new()
    body.add_child(heading)
    var title = Style.label("關間抉擇",25,Style.GOLD)
    title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    heading.add_child(title)
    clock_label = Style.label("",15,Style.GOLD)
    clock_label.name = "IntermissionCountdown"
    heading.add_child(clock_label)
    var next = _text("下一戰　" + next_name,15,Style.MUTED)
    body.add_child(next)
    _option("safe","整備","立即增加 1 次能力重抽。","選擇整備",SAFE)
    var reward = "結算時領取職業經驗 +%d。" % final_bonus_xp if final_bonus_xp > 0 else "額外從三項能力選一項。"
    _option("trial","歷練","放棄這次重抽。存活通關並避開本場所有可躲避的地面預警，即可"+reward+"未達條件則沒有額外獎勵。","接受歷練",TRIAL)
    body.add_child(_text("到時自動選擇整備。隊友會繼續戰鬥。",14,Style.MUTED))
    queue_note = _text("另有待選能力，完成此次抉擇後即可選取。",14,Style.GOLD)
    body.add_child(queue_note)

func _option(option: String,title: String,description: String,verb: String,accent: Color) -> void:
    var frame := PanelContainer.new()
    var style = Style.panel(Color("172937"),accent.darkened(0.57),7,10)
    style.border_width_left = 3
    frame.add_theme_stylebox_override("panel",style)
    body.add_child(frame)
    var row := HBoxContainer.new()
    row.add_theme_constant_override("separation",12)
    frame.add_child(row)
    var icon = Style.icon(presentation.icon("intermission."+option),46,accent)
    icon.name = "SafeIcon" if option == "safe" else "TrialIcon"
    icon.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
    row.add_child(icon)
    var words := VBoxContainer.new()
    words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    words.add_theme_constant_override("separation",5)
    row.add_child(words)
    words.add_child(Style.label(title,20,accent))
    words.add_child(_text(description,15,Style.TEXT))
    var action = Style.button(verb,accent,true)
    action.name = "ChooseSafe" if option == "safe" else "ChooseTrial"
    action.size_flags_horizontal = Control.SIZE_SHRINK_END
    action.pressed.connect(_choose.bind(option))
    words.add_child(action)
    action_buttons.append(action)

func _choose(option: String) -> void:
    if submitting or choice_status != "pending": return
    submitting = true
    for button in action_buttons: button.disabled = true
    choice_requested.emit(choice_id,option)

func choice_finished(id: String) -> void:
    if id != choice_id or choice_status != "pending": return
    submitting = false
    for button in action_buttons: button.disabled = false

func _result() -> void:
    # The compact result has its own place below the ability drawer and above volume.
    anchor_top = 1.0
    anchor_bottom = 1.0
    offset_top = -143
    offset_bottom = -74
    var title: String
    var detail: String
    var icon_name := "trial"
    var accent := TRIAL
    match choice_status:
        "safe":
            title = "整備完成"
            detail = "已獲得 1 次能力重抽。"
            icon_name = "safe"
            accent = SAFE
        "trial":
            title = "歷練中　·　" + next_name
            detail = "存活通關並避開地面預警，結算時領取職業經驗 +%d。" % final_bonus_xp if final_bonus_xp > 0 else "存活通關並避開地面預警，可額外選一次能力。"
        "succeeded":
            title = "歷練成功"
            detail = "職業經驗 +%d，將於本局結算時領取。" % final_bonus_xp if final_bonus_xp > 0 else "已獲得一次額外能力選擇。"
        "failed":
            title = "歷練未完成"
            detail = "未達成存活與迴避條件，本次沒有額外獎勵。"
    var row := HBoxContainer.new()
    row.add_theme_constant_override("separation",10)
    body.add_child(row)
    var icon = Style.icon(presentation.icon("intermission."+icon_name),38,accent)
    icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
    row.add_child(icon)
    var words := VBoxContainer.new()
    words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    row.add_child(words)
    var heading = Style.label(title,17,accent)
    heading.name = "IntermissionResult"
    words.add_child(heading)
    words.add_child(_text(detail,14,Style.TEXT))

func _text(value: String,font_size: int,color: Color) -> Label:
    var label = Style.label(value,font_size,color)
    label.custom_minimum_size.x = 322
    label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    return label

func _fit_content() -> void:
    if visible:
        size.y = get_combined_minimum_size().y
        _release_mouse(self)

func _process(_delta: float) -> void:
    _update_clock()

func _update_clock() -> void:
    if not is_instance_valid(clock_label): return
    var seconds = ceili((deadline_ms - Time.get_unix_time_from_system()*1000.0)/1000.0)
    clock_label.text = "剩 %d 秒" % seconds if seconds > 0 else "等待整備結算"

# Containers and labels do not take the mouse; only buttons do (see _ready).
func _release_mouse(node: Node) -> void:
    for child in node.get_children():
        if child is Control and not child is BaseButton: child.mouse_filter = Control.MOUSE_FILTER_IGNORE
        _release_mouse(child)
