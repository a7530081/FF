extends PanelContainer

signal policy_chosen(policy: String)
const Style=preload("BattleUiStyle.gd")
const POLICIES=["contextual","cooldown","manual"]
var anchor_button: Button
var hud: Control
var policy=OptionButton.new()
var hide_solo=CheckButton.new()
var auto_pick=CheckButton.new()   # career.autoPickEnabled (command auto-pick)
var party_code: String=""
var copy_code: Button
var actions=VBoxContainer.new()
var options=VBoxContainer.new()
var reserved=Rect2()

func _ready() -> void:
    name="CombatTactics"
    z_index=4
    custom_minimum_size.x=308
    var frame=Style.panel(Color("121e2c"),Color("7c7763"),7,12)
    frame.shadow_color=Color(0,0,0,.46)
    frame.shadow_size=7
    add_theme_stylebox_override("panel",frame)
    add_child(options)
    options.add_theme_constant_override("separation",8)
    var row=HBoxContainer.new()
    options.add_child(row)
    var title=Style.label("戰術設定",18,Style.GOLD)
    title.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    row.add_child(title)
    var close=Style.button("×",Style.MUTED)
    close.name="CloseCombatTactics"
    close.tooltip_text="關閉戰術設定"
    close.pressed.connect(hide)
    row.add_child(close)
    var burst_row=HBoxContainer.new()
    options.add_child(burst_row)
    burst_row.add_child(Style.label("爆發策略",15,Style.MUTED))
    policy.name="BurstPolicy"
    for label in ["依戰況使用","冷卻完成時使用","僅手動使用"]: policy.add_item(label)
    policy.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    policy.item_selected.connect(func(index): policy_chosen.emit(POLICIES[index]))
    burst_row.add_child(policy)
    hide_solo.name="HideSoloPartyList"
    hide_solo.text="未組隊時隱藏小隊列表"
    hide_solo.set_pressed_no_signal(true)
    options.add_child(hide_solo)
    auto_pick.name="AutoPickChoices"
    auto_pick.text="自動選擇能力（倒數後由推薦構築代選）"
    auto_pick.set_pressed_no_signal(true)
    options.add_child(auto_pick)
    copy_code=Style.button("複製隊伍碼",Style.MUTED)
    copy_code.name="CopyPartyCode"
    copy_code.tooltip_text="隊友可在城鎮副本櫃檯使用隊伍碼加入"
    copy_code.hide()
    copy_code.pressed.connect(func():
        DisplayServer.clipboard_set(party_code)
        copy_code.text="已複製隊伍碼")
    options.add_child(copy_code)
    options.add_child(actions)
    hide()

func sync_policy(value: String) -> void:
    var index=POLICIES.find("contextual" if value=="situational" else value)
    if index>=0 and policy.selected!=index: policy.select(index)

func set_party_code(code: String) -> void:
    if party_code==code: return
    party_code=code
    copy_code.text="複製隊伍碼"
    copy_code.visible=not code.is_empty()
    call_deferred("reposition")

func toggle() -> void:
    if visible: hide(); return
    if not hud.is_visible_in_tree(): return
    show()
    reposition()
    call_deferred("reposition")

func reposition() -> void:
    if not visible: return
    reset_size()
    var panel=hud.get_global_rect()
    var view=get_viewport_rect().size
    var at=Vector2(clampf(panel.end.x-size.x,8,maxf(8,view.x-size.x-8)),maxf(8,panel.position.y-size.y-8))
    if reserved.intersects(Rect2(at,size)): at.x=maxf(8.0,reserved.position.x-size.x-10.0)
    position=at

func _input(event: InputEvent) -> void:
    if not visible: return
    if event is InputEventKey and event.pressed and event.physical_keycode==KEY_ESCAPE:
        hide()
        get_viewport().set_input_as_handled()
    elif event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_LEFT:
        if policy.get_popup().visible: return
        var pointer: Vector2=event.position
        if not get_global_rect().has_point(pointer) and not anchor_button.get_global_rect().has_point(pointer): hide()
