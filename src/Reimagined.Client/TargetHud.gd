extends Control

signal cycle_requested
signal focus_requested
signal focus_current_requested
const Style=preload("BattleUiStyle.gd")
const THREAT_LABELS={"threat-low":"低","threat-rising":"上升中","threat-high":"高","threat-self":"最高"}
var art={}
var current_id=""
var current={}
var source_actors={}
var selected_name: Label
var hp_value: Label
var subject_name: Label
var subject_role: Label
var other_threat: Label
var subject_id=""
var enemy_bar={}
var subject_bar={}
var right=HBoxContainer.new()
var chooser: Button
var popup=PanelContainer.new()
var scroll=ScrollContainer.new()
var list: VBoxContainer
var contents=HBoxContainer.new()
var selected_mark: TextureRect
var enemy_block=VBoxContainer.new()
var cycle=Button.new()
var windup=HBoxContainer.new()
var cast_gauge=TextureProgressBar.new()
var cast_time: Label
var frame=NinePatchRect.new()
var focus_id: String=""
var encounter_scope: String=""
var focus_button=Button.new()
var focus_name: Label
var focus_health={}
var focus_cast=TextureProgressBar.new()
var focus_status: Label
var focus_menu=PanelContainer.new()
var focus_set: Button
var focus_clear: Button

func configure(project: String,targets: VBoxContainer) -> void:
    list=targets
    for key in ["hp-border","hp-empty","hp-fill","target-link","selection","enemy-bar","cast-fill","cast-border","list-focus"]+THREAT_LABELS.keys():
        var path=project.path_join("state/conversion-cache/ui/target/"+key+".png")
        if FileAccess.file_exists(path):
            var img=Image.load_from_file(path)
            if img!=null: art[key]=ImageTexture.create_from_image(img)

func _ready() -> void:
    name="TargetHud"
    anchor_left=.5
    anchor_right=.5
    offset_left=-340
    offset_right=340
    offset_top=16
    offset_bottom=82
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    frame.texture=art.get("enemy-bar")
    frame.patch_margin_left=40
    frame.patch_margin_right=4
    frame.patch_margin_top=8
    frame.patch_margin_bottom=8
    frame.modulate=Color(1,1,1,.80)
    frame.mouse_filter=Control.MOUSE_FILTER_IGNORE
    add_child(frame)
    frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    add_child(contents)
    contents.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    contents.offset_left=10
    contents.offset_right=-10
    contents.add_theme_constant_override("separation",6)
    selected_mark=_image("selection",Vector2(24,24))
    contents.add_child(selected_mark)
    enemy_block.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    enemy_block.size_flags_vertical=Control.SIZE_SHRINK_CENTER
    enemy_block.add_theme_constant_override("separation",0)
    contents.add_child(enemy_block)
    var info=HBoxContainer.new()
    enemy_block.add_child(info)
    selected_name=_label(22,Color("fff1db"))
    selected_name.name="SelectedEnemyName"
    selected_name.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    selected_name.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
    info.add_child(selected_name)
    hp_value=_label(14,Color("f6d8bf"))
    info.add_child(hp_value)
    enemy_bar=_gauge(enemy_block,Color("f08b78"))
    enemy_block.add_child(windup)
    windup.add_theme_constant_override("separation",6)
    cast_time=_label(12,Color("ffdb9e"))
    windup.add_child(cast_time)
    cast_gauge.nine_patch_stretch=true
    cast_gauge.texture_under=art.get("cast-border")
    cast_gauge.texture_progress=art.get("cast-fill")
    cast_gauge.tint_progress=Color("faca76")
    cast_gauge.custom_minimum_size=Vector2(115,10)
    cast_gauge.mouse_filter=Control.MOUSE_FILTER_IGNORE
    windup.add_child(cast_gauge)
    contents.add_child(right)
    right.size_flags_vertical=Control.SIZE_SHRINK_CENTER
    right.add_theme_constant_override("separation",4)
    right.add_child(_image("target-link",Vector2(35,17)))
    var receiver=VBoxContainer.new()
    receiver.custom_minimum_size.x=133
    receiver.add_theme_constant_override("separation",0)
    right.add_child(receiver)
    var receiving=HBoxContainer.new()
    receiving.add_theme_constant_override("separation",3)
    receiver.add_child(receiving)
    subject_role=_label(12,Color("d4ddea"))
    receiving.add_child(subject_role)
    subject_name=_label(16,Color("d5e9ff"))
    subject_name.name="TargetsTargetName"
    subject_name.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
    receiver.add_child(subject_name)
    subject_bar=_gauge(receiver,Color("9ac0e6"))
    other_threat=_label(12,Color("ede1b9"))
    receiver.add_child(other_threat)
    chooser=Style.button("",Style.MUTED)
    chooser.name="ToggleEnemyList"
    chooser.size_flags_vertical=Control.SIZE_SHRINK_CENTER
    chooser.tooltip_text="展開敵對列表，點選敵人切換目標"
    if art.has("list-focus"):
        var hover=StyleBoxTexture.new()
        hover.texture=art["list-focus"]
        hover.texture_margin_left=20
        hover.texture_margin_right=20
        hover.texture_margin_top=10
        hover.texture_margin_bottom=10
        chooser.add_theme_stylebox_override("hover",hover)
    chooser.pressed.connect(func(): popup.visible=not popup.visible)
    contents.add_child(chooser)
    add_child(popup)
    popup.position=Vector2(413,70)
    popup.z_index=3
    popup.add_theme_stylebox_override("panel",Style.panel(Color("101c2b"),Style.BORDER,6,6))
    scroll.name="EnemyListScroll"
    scroll.custom_minimum_size=Vector2(255,120)
    scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
    var entries=VBoxContainer.new()
    popup.add_child(entries)
    entries.add_child(scroll)
    scroll.add_child(list)
    list.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    cycle.name="HordeNextTarget"
    cycle.text="下一個目標　[R]"
    cycle.tooltip_text="切換到下一隻存活的野怪"
    cycle.pressed.connect(func(): popup.hide(); cycle_requested.emit())
    entries.add_child(cycle)
    popup.hide()
    _build_focus()
    visibility_changed.connect(func():
        if not visible: popup.hide())
    hide()

func _build_focus() -> void:
    focus_button.name="FocusTargetInfo"
    focus_button.position=Vector2(460,102)
    focus_button.size=Vector2(216,59)
    focus_button.focus_mode=Control.FOCUS_NONE
    focus_button.flat=true
    focus_button.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
    focus_button.tooltip_text="點擊或按 F10 選取焦點目標，Shift＋F 設定或解除"
    focus_button.add_theme_stylebox_override("hover",Style.panel(Color("24201790"),Color("d2b47980"),3,2))
    focus_button.pressed.connect(func():focus_requested.emit())
    add_child(focus_button)
    focus_menu.z_index=5
    focus_menu.add_theme_stylebox_override("panel",Style.panel(Color("101c2b"),Style.BORDER,4,3))
    var actions=VBoxContainer.new()
    focus_menu.add_child(actions)
    focus_set=Style.button("設為焦點目標",Style.GOLD)
    focus_clear=Style.button("解除焦點目標",Style.MUTED)
    actions.add_child(focus_set)
    actions.add_child(focus_clear)
    focus_set.pressed.connect(func():focus_menu.hide();focus_current_requested.emit())
    focus_clear.pressed.connect(clear_focus)
    add_child(focus_menu)
    focus_menu.hide()
    var stack=VBoxContainer.new()
    stack.position=Vector2(6,0)
    stack.size=Vector2(204,56)
    stack.add_theme_constant_override("separation",-2)
    stack.mouse_filter=Control.MOUSE_FILTER_IGNORE
    focus_button.add_child(stack)
    var caption=_label(13,Color("ffe6a6"))
    caption.text="焦點目標"
    stack.add_child(caption)
    focus_name=_label(17,Color("fff0bd"))
    focus_name.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
    stack.add_child(focus_name)
    focus_health=_gauge(stack,Color("ffdc78"))
    focus_health.host.custom_minimum_size.y=10
    focus_cast.custom_minimum_size.y=9
    focus_cast.nine_patch_stretch=true
    focus_cast.texture_under=art.get("cast-border")
    focus_cast.texture_progress=art.get("cast-fill")
    focus_cast.tint_progress=Color("ffd184")
    focus_cast.mouse_filter=Control.MOUSE_FILTER_IGNORE
    stack.add_child(focus_cast)
    focus_status=_label(12,Color("ffe2a6"))
    stack.add_child(focus_status)
    focus_button.hide()

func clear_focus() -> void:
    focus_id=""
    focus_button.hide()
    focus_menu.hide()
    if not contents.visible: hide()

func toggle_focus(id: String,row: Dictionary,tick: int=0) -> void:
    if id.is_empty() or id==focus_id:
        clear_focus()
        return
    focus_id=id
    refresh_focus(row,tick)

func refresh_focus(row: Dictionary,tick: int) -> void:
    if focus_id.is_empty(): return
    if row.is_empty() or int(row.get("health",1))<=0 or not row.get("targetable",true):
        clear_focus()
        return
    show()
    focus_button.show()
    focus_name.text=str(row.get("name",""))
    _health(focus_health,int(row.get("health",0)),int(row.get("maxHealth",0)))
    var warning=row.get("telegraph")
    focus_cast.visible=warning is Dictionary
    var status=PackedStringArray()
    if warning is Dictionary:
        var duration=maxi(1,int(warning.resolvesAt)-int(warning.startedAt))
        var left=maxi(0,int(warning.resolvesAt)-tick)
        focus_cast.value=100.0*(1.0-clampf(float(left)/duration,0,1))
        status.append("蓄力 %.1f 秒"%(left/60.0))
    if int(row.get("stunnedUntil",0))>tick: status.append("暈眩")
    if int(row.get("vulnerableUntil",0))>tick: status.append("易傷")
    focus_status.text="　".join(status)
    focus_status.visible=not status.is_empty()

func _image(key: String,minimum: Vector2) -> TextureRect:
    var rect=TextureRect.new()
    rect.texture=art.get(key)
    rect.custom_minimum_size=minimum
    rect.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    rect.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    rect.size_flags_vertical=Control.SIZE_SHRINK_CENTER
    rect.mouse_filter=Control.MOUSE_FILTER_IGNORE
    return rect

func _label(size_px: int,color: Color) -> Label:
    var item=Style.label("",size_px,color)
    item.add_theme_color_override("font_outline_color",Color("171a25"))
    item.add_theme_constant_override("outline_size",4)
    return item

func _gauge(parent: Control,color: Color) -> Dictionary:
    var host=Control.new()
    host.custom_minimum_size.y=16
    host.mouse_filter=Control.MOUSE_FILTER_IGNORE
    parent.add_child(host)
    var fill: NinePatchRect
    for key in ["hp-border","hp-empty","hp-fill"]:
        var part=NinePatchRect.new()
        part.mouse_filter=Control.MOUSE_FILTER_IGNORE
        part.texture=art.get(key)
        part.patch_margin_left=5
        part.patch_margin_right=5
        host.add_child(part)
        part.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
        if key=="hp-fill":
            fill=part
            fill.modulate=color
    return {"host":host,"fill":fill}

func _health(bar: Dictionary,remaining: int,maximum: int) -> void:
    bar.host.visible=maximum>0
    bar.fill.visible=remaining>0
    bar.fill.anchor_right=clampf(float(remaining)/maxi(1,maximum),0,1)

func reserve_space(cover: Rect2) -> void:
    var center=get_viewport_rect().size.x*.5
    var shift=0.0
    if cover.has_area() and cover.position.y<offset_bottom:
        shift=minf(0.0,cover.position.x-12.0-center-340.0)
    shift=maxf(shift,12.0-center+340.0)
    offset_left=-340.0+shift
    offset_right=340.0+shift

func _personal_threat(enemy: Dictionary,player: String) -> String:
    var threat=enemy.get("enmityByActor")
    var leader=enemy.get("enmityTargetId")
    if not threat is Dictionary or not threat.has(player) or not threat.has(leader):
        return ""
    if leader==player: return "threat-self"
    var highest=float(threat[leader])
    if highest>0:
        var ratio=float(threat[player])/highest
        if ratio>=0.75: return "threat-high"
        if ratio>=0.5: return "threat-rising"
    return "threat-low"

func update_preview(row: Dictionary) -> void:
    encounter_scope=""
    popup.hide()
    chooser.hide()
    right.hide()
    windup.hide()
    current={}
    current_id=""
    source_actors={}
    subject_id=""
    var title=str(row.get("name",""))
    contents.visible=not title.is_empty()
    frame.visible=contents.visible
    visible=contents.visible or not focus_id.is_empty()
    if not contents.visible: return
    reserve_space(Rect2())
    selected_name.text=title
    selected_mark.show()
    var known=row.get("health")!=null and row.get("maxHealth")!=null and int(row.maxHealth)>0
    hp_value.visible=known
    enemy_bar.host.visible=known
    if known:
        hp_value.text="%d / %d" % [row.health,row.maxHealth]
        _health(enemy_bar,int(row.health),int(row.maxHealth))

func update_target(combat: Dictionary,selected: String,player: String,members: Array,buttons: Dictionary,horde: bool=false) -> void:
    var scene=str(combat.get("encounterId",""))
    if scene!=encounter_scope:
        clear_focus()
        encounter_scope=scene
    var enemies: Array=combat.get("enemies",[])
    var alive=enemies.filter(func(e):return int(e.health)>0 and e.get("targetable",true))
    if not focus_id.is_empty():
        var match_focus=alive.filter(func(e):return str(e.id)==focus_id)
        refresh_focus({} if match_focus.is_empty() else match_focus[0],int(combat.get("tick",0)))
    if alive.is_empty():
        current_id=""
        current={}
        hide()
        return
    contents.show()
    frame.show()
    show()
    chooser.show()
    if current_id!=selected: popup.hide()
    current_id=selected
    current={}
    var people={}
    for m in members: people[str(m.actorId)]=str(m.name)
    source_actors={}
    for a in combat.get("actors",[]): source_actors[str(a.id)]=a
    for e in alive:
        if str(e.id)==selected: current=e
        var button: Button=buttons.get(str(e.id))
        if button!=null:
            var key=_personal_threat(e,player)
            button.icon=art.get(key)
            button.alignment=HORIZONTAL_ALIGNMENT_LEFT
            button.tooltip_text=str(e.name)+("　你的仇恨："+THREAT_LABELS[key] if THREAT_LABELS.has(key) else "")
            button.add_theme_constant_override("icon_max_width",24)
    chooser.text="敵對 %d ▾" % alive.size()
    cycle.visible=horde
    var list_height=clampi(alive.size(),1,3)*40
    if scroll.custom_minimum_size.y!=list_height:
        scroll.custom_minimum_size.y=list_height
        popup.reset_size()
    selected_mark.visible=not current.is_empty()
    selected_name.text="尚未鎖定目標" if current.is_empty() else str(current.name)
    hp_value.visible=not current.is_empty()
    enemy_bar.host.visible=not current.is_empty()
    var warning=current.get("telegraph")
    windup.visible=warning is Dictionary
    if windup.visible:
        var ticks=maxf(1.0,float(warning.resolvesAt)-float(warning.startedAt))
        var remaining=maxf(0.0,float(warning.resolvesAt)-float(combat.tick))
        cast_time.text="蓄力　%.1f 秒" % (remaining/60.0)
        cast_gauge.value=100.0*(1.0-clampf(remaining/ticks,0,1))
    if current.is_empty(): right.hide(); subject_id="";return
    hp_value.text="%d / %d" % [current.health,current.maxHealth]
    _health(enemy_bar,int(current.health),int(current.maxHealth))
    var aggro=current.get("enmityTargetId")
    var attack=current.get("attackTargetId")
    subject_id=str(attack if attack is String and not attack.is_empty() else aggro if aggro is String else "")
    right.visible=not subject_id.is_empty()
    if not right.visible: return
    var patient=source_actors.get(subject_id,{})
    var name_text=str(people.get(subject_id,"自己" if subject_id==player else "隊友"))
    subject_name.text=name_text+("（你）" if subject_id==player and name_text!="自己" else "")
    subject_name.tooltip_text=subject_name.text
    subject_role.text="本次攻擊目標" if attack==subject_id else "仇恨目標"
    other_threat.visible=aggro is String and not aggro.is_empty() and aggro!=subject_id
    if other_threat.visible: other_threat.text="仇恨　"+str(people.get(aggro,"隊友"))
    _health(subject_bar,int(patient.get("health",0)),int(patient.get("maxHealth",0)))

func _input(event: InputEvent) -> void:
    if focus_menu.is_visible_in_tree():
        if event is InputEventKey and event.pressed and event.physical_keycode==KEY_ESCAPE:
            focus_menu.hide()
            get_viewport().set_input_as_handled()
            return
        if event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_LEFT:
            var point=get_canvas_transform().affine_inverse()*event.position
            if not focus_menu.get_global_rect().has_point(point): focus_menu.hide()
    if is_visible_in_tree() and event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_RIGHT:
        var cursor=get_canvas_transform().affine_inverse()*event.position
        var over_focus=focus_button.is_visible_in_tree() and focus_button.get_global_rect().has_point(cursor)
        if over_focus or (selected_mark.is_visible_in_tree() and enemy_block.get_global_rect().has_point(cursor)):
            focus_set.visible=not over_focus
            focus_clear.visible=not focus_id.is_empty()
            focus_menu.show()
            focus_menu.reset_size()
            focus_menu.global_position=cursor.clamp(Vector2.ZERO,get_viewport_rect().size-focus_menu.size)
            get_viewport().set_input_as_handled()
            return
    if not popup.visible: return
    if event is InputEventKey and event.pressed and event.physical_keycode==KEY_ESCAPE:
        popup.hide()
        get_viewport().set_input_as_handled()
    elif event is InputEventMouseButton and event.pressed and event.button_index==MOUSE_BUTTON_LEFT:
        var cursor=get_canvas_transform().affine_inverse()*event.position
        if not popup.get_global_rect().has_point(cursor) and not chooser.get_global_rect().has_point(cursor):
            popup.hide()
