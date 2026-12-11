extends PanelContainer

signal skill_pressed(ability_id: String)
const Style = preload("BattleUiStyle.gd")
const Career=preload("CareerPresentation.gd")
const HEALTH_COLOR = Color("79d6a5")
const MANA_COLOR = Color("9eb3ff")

var presentation: RefCounted
var catalog: Dictionary = {}
var body = VBoxContainer.new()
var title: Label
var stance: Label
var stance_icon = TextureRect.new()
var hp = ProgressBar.new()
var mp = ProgressBar.new()
var hp_value: Label
var mp_value: Label
var cast = ProgressBar.new()
var cast_panel=PanelContainer.new()
var cast_icon = TextureRect.new()
var cast_name: Label
var cast_detail: Label
var cast_fill: StyleBoxFlat
var slots = VBoxContainer.new()
var slot_signature = ""
const SkillRecast = preload("SkillRecast.gd")
var recast_frames: Array = []
var cooldown_views: Dictionary = {}
var mana_cost_labels: Dictionary = {}
var recast_tick := 0
var recast_received_ms := 0
var cast_id = ""
var cast_snapshot_ms = 0
var cast_saved_ticks = 0.0
var cast_speed = 0
var resources: Label
var auto_button := Button.new()
var tactics_button := Button.new()
var auto_light := Panel.new()
var auto_state := -1
var field_mode:=false
var job_catalog: Dictionary={}
var identity=HBoxContainer.new()
var bars=HBoxContainer.new()
var manual_buttons: Dictionary={}
var blocked_skills: Array=[]
var automatic:=true
var weapon_ready:=true
var weapon_hint:=Style.label("",14,Color("f1b985"))
var native_frame: AtlasTexture
var native_gear: AtlasTexture
var status_icons: Dictionary={}
var bind_display:=HBoxContainer.new()
var bind_icon:=TextureRect.new()
var bind_text: Label
var bind_expires_at:=0
var paean_icon:=TextureRect.new()
var bard_gauge=preload("BardGauge.gd").new()
var cues=preload("JobHudCues.gd").new()    # generic gauges, effect statuses, weave and combo cues

func configure_hotbar(project_root: String) -> void:
    bard_gauge.configure(project_root)
    cues.configure(project_root)
    var statuses=project_root.path_join("state/conversion-cache/ui/status")
    var manifest=statuses.path_join("statuses.json")
    if FileAccess.file_exists(manifest):
        var source=JSON.parse_string(FileAccess.get_file_as_string(manifest))
        for key in source.statuses:
            var record: Dictionary=source.statuses[key]
            var bitmap=Image.load_from_file(statuses.path_join(record.filename))
            if bitmap!=null:
                record.texture=ImageTexture.create_from_image(bitmap)
                status_icons[int(key)]=record
    var folder=project_root.path_join("state/conversion-cache/ui/hotbar")
    var layout=folder.path_join("actionbar-layout.json")
    if not FileAccess.file_exists(layout): return
    var data=JSON.parse_string(FileAccess.get_file_as_string(layout))
    for sheet in data.atlas:
        if not str(sheet.nativePath).to_lower().ends_with("/icona_frame.tex"): continue
        var image=Image.load_from_file(folder.path_join(str(sheet.path).replace("\\","/").get_file()))
        if image==null: return
        var atlas=ImageTexture.create_from_image(image)
        for group in data.parts:
            for uv in group.Parts:
                if uv.TextureId!=sheet.Id: continue
                var origin=Vector2i(int(uv.U),int(uv.V))
                if origin not in [Vector2i.ZERO,Vector2i(192,96)]: continue
                var part=AtlasTexture.new()
                part.atlas=atlas
                part.region=Rect2(uv.U,uv.V,uv.W,uv.H)
                part.filter_clip=true
                if origin==Vector2i.ZERO: native_frame=part
                else: native_gear=part
        return

func _ready() -> void:
    anchor_top = 1.0
    anchor_bottom = 1.0
    anchor_left=0.5
    anchor_right=0.5
    offset_left = -300.0
    offset_right = 300.0
    offset_top = -188.0
    offset_bottom = -27.0
    grow_vertical = Control.GROW_DIRECTION_BEGIN
    var style = Style.panel(Color(0.04,0.067,0.112,0.97),Color("44516a"),11,11)
    style.shadow_color = Color(0,0,0,0.45)
    style.shadow_size = 9
    style.shadow_offset = Vector2(0,3)
    add_theme_stylebox_override("panel",style)
    body.add_theme_constant_override("separation",7)
    add_child(body)

    title = Style.label("",18)
    title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    title.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
    identity.add_child(title)
    bind_display.name="PlayerBindStatus"
    bind_display.add_theme_constant_override("separation",4)
    bind_icon.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    bind_icon.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    bind_icon.custom_minimum_size=Vector2(24,32)
    bind_display.add_child(bind_icon)
    bind_text=Style.label("",15,Color.WHITE)
    bind_display.add_child(bind_text)
    bind_display.hide()
    identity.add_child(bind_display)
    paean_icon.name="PlayerWardensPaean"
    paean_icon.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    paean_icon.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    paean_icon.custom_minimum_size=Vector2(24,32)
    paean_icon.hide()
    identity.add_child(paean_icon)
    stance_icon.custom_minimum_size = Vector2(24,24)
    stance_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    stance_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    stance_icon.hide()
    identity.add_child(stance_icon)
    stance = Style.label("",15,Style.GOLD)
    identity.add_child(stance)
    body.add_child(identity)
    body.add_child(bard_gauge)
    body.add_child(cues)

    bars.add_theme_constant_override("separation",9)
    body.add_child(bars)
    hp_value = _meter(bars,"HP",hp,HEALTH_COLOR)
    auto_button.name="AutoCast"
    auto_button.text="AUTO"
    auto_button.custom_minimum_size=Vector2(83,38)
    auto_button.size_flags_vertical=Control.SIZE_SHRINK_CENTER
    auto_button.add_theme_font_size_override("font_size",16)
    var focus=Style.panel(Color.TRANSPARENT,Style.GOLD,6)
    focus.set_border_width_all(2)
    auto_button.add_theme_stylebox_override("focus",focus)
    bars.add_child(auto_button)
    auto_light.mouse_filter=Control.MOUSE_FILTER_IGNORE
    auto_light.position=Vector2(9,15)
    auto_light.size=Vector2(8,8)
    auto_button.add_child(auto_light)
    set_auto_state(false,false)
    mp_value = _meter(bars,"MP",mp,MANA_COLOR)
    tactics_button.name="CombatTacticsToggle"
    tactics_button.tooltip_text="戰術設定與手動技能"
    tactics_button.accessibility_name="戰術設定"
    tactics_button.icon=native_gear
    tactics_button.text="戰術" if native_gear==null else ""
    tactics_button.alignment=HORIZONTAL_ALIGNMENT_CENTER
    tactics_button.icon_alignment=HORIZONTAL_ALIGNMENT_CENTER
    tactics_button.custom_minimum_size=Vector2(38,38)
    tactics_button.size_flags_vertical=Control.SIZE_SHRINK_CENTER
    tactics_button.add_theme_stylebox_override("normal",Style.panel(Color("192535"),Style.BORDER,5))
    tactics_button.add_theme_stylebox_override("hover",Style.panel(Color("314052"),Style.GOLD,5))
    tactics_button.add_theme_stylebox_override("focus",focus)
    bars.add_child(tactics_button)

    cast_panel.name="CastReadout"
    cast_panel.add_theme_stylebox_override("panel",Style.panel(Color("101b2b"),Color("2b3950"),6,6))
    body.add_child(cast_panel)
    body.move_child(cast_panel,0)
    cast_panel.hide()
    var cast_stack = VBoxContainer.new()
    cast_stack.add_theme_constant_override("separation",3)
    cast_panel.add_child(cast_stack)
    var cast_heading = HBoxContainer.new()
    cast_heading.add_theme_constant_override("separation",7)
    cast_stack.add_child(cast_heading)
    cast_icon.custom_minimum_size = Vector2(23,23)
    cast_icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
    cast_icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    cast_heading.add_child(cast_icon)
    cast_name = Style.label("",15)
    cast_name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    cast_heading.add_child(cast_name)
    cast_detail = Style.label("",14,Style.MUTED)
    cast_heading.add_child(cast_detail)
    cast_fill = _bar_style(cast,Style.GOLD,5)
    cast_stack.add_child(cast)

    slots.add_theme_constant_override("separation",3)
    weapon_hint.name="WeaponRequirement"
    weapon_hint.hide()
    body.add_child(weapon_hint)
    body.add_child(slots)
    resources = Style.label("",13,Style.MUTED)
    resources.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    body.add_child(resources)
    minimum_size_changed.connect(func(): call_deferred("_fit_to_bottom"))
    hide()

func _fit_to_bottom() -> void:
    offset_top=offset_bottom-get_combined_minimum_size().y

func _field_mode(enabled: bool) -> void:
    if field_mode==enabled: return
    field_mode=enabled
    auto_button.reparent(identity if enabled else bars,false)
    if not enabled: bars.move_child(auto_button,1)
    bars.visible=not enabled
    slots.visible=not enabled
    offset_left=-178 if enabled else -300
    offset_right=178 if enabled else 300
    call_deferred("_fit_to_bottom")

func update_field(career: Dictionary,enabled: bool) -> void:
    bard_gauge.hide()
    cues.hide()
    cues.actor={}
    weapon_ready=true
    weapon_hint.hide()
    _field_mode(true)
    bind_expires_at=0
    bind_display.hide()
    paean_icon.hide()
    var job_id=str(career.get("selectedJobId",""))
    title.text="%s　%s Lv.%d" % [career.get("displayName",""),Career.job(job_catalog,job_id).get("name",job_id),Career.level(career,job_catalog,job_id)]
    stance.hide()
    stance_icon.hide()
    cast_panel.hide()
    cast_id=""
    resources.hide()
    set_auto_state(enabled,auto_button.disabled)
    show()

func set_auto_state(enabled: bool,pending: bool) -> void:
    auto_button.disabled=pending
    var waiting=enabled and not weapon_ready
    var signature=int(enabled)+int(pending)*2+int(waiting)*4
    if auto_state==signature: return
    auto_state=signature
    var color=Color("f1b985") if waiting else Color("9de9c6") if enabled else Color("96a2b1")
    var surface=Style.panel(Color("463324") if waiting else Color("163d36") if enabled else Color("232c37"),color.darkened(.4),6)
    surface.set_content_margin(SIDE_LEFT,16)
    var hover: StyleBoxFlat=surface.duplicate()
    hover.border_color=color
    hover.bg_color=surface.bg_color.lightened(.08)
    for key in ["normal","pressed","disabled"]: auto_button.add_theme_stylebox_override(key,surface)
    auto_button.add_theme_stylebox_override("hover",hover)
    auto_button.add_theme_color_override("font_color",color)
    auto_button.add_theme_color_override("font_disabled_color",color.darkened(.18))
    var mark=Style.panel(color if enabled else Color.TRANSPARENT,color,4)
    auto_light.add_theme_stylebox_override("panel",mark)
    auto_button.set_meta("auto_active",enabled)
    auto_button.accessibility_name="自動戰鬥，已開啟" if enabled else "自動戰鬥，已關閉"
    auto_button.tooltip_text="正在同步自動戰鬥設定" if pending else ("自動戰鬥已開啟 · 點選關閉" if enabled else "自動戰鬥已關閉 · 點選開啟")
    if waiting and not pending:
        auto_button.accessibility_name="自動戰鬥已開啟，正在等待職業武器"
        auto_button.tooltip_text="自動戰鬥等待相符的主手武器 · 點選關閉"

func _meter(parent: Control, label_text: String, bar: ProgressBar, color: Color) -> Label:
    var panel = PanelContainer.new()
    panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    panel.add_theme_stylebox_override("panel",Style.panel(Color("111c2d"),Color("2b3950"),6,7))
    parent.add_child(panel)
    var stack = VBoxContainer.new()
    stack.add_theme_constant_override("separation",4)
    panel.add_child(stack)
    var labels = HBoxContainer.new()
    stack.add_child(labels)
    var name = Style.label(label_text,14,color)
    name.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    labels.add_child(name)
    var numeric = Style.label("",15)
    labels.add_child(numeric)
    _bar_style(bar,color,7)
    stack.add_child(bar)
    return numeric

func _bar_style(bar: ProgressBar,color: Color,height: int) -> StyleBoxFlat:
    bar.show_percentage = false
    bar.custom_minimum_size.y = height
    bar.add_theme_stylebox_override("background",Style.panel(Color("233049"),Color.TRANSPARENT,3))
    var fill = Style.panel(color,Color.TRANSPARENT,3)
    bar.add_theme_stylebox_override("fill",fill)
    return fill

func update_actor(actor: Dictionary, tick: int, level: int, display_name: String = "", job_name: String = "") -> void:
    _field_mode(false)
    show()
    var job = str(actor.jobId) if job_name.is_empty() else job_name
    weapon_ready=bool(actor.get("jobWeaponReady",true))
    weapon_hint.visible=not weapon_ready
    if not weapon_ready:
        weapon_hint.text="主手武器不符　請裝備%s可使用的武器"%job
    title.text = "%s　%s Lv.%d" % [display_name,job,level] if not display_name.is_empty() else "%s Lv.%d" % [job,level]
    hp.max_value = maxi(1,int(actor.maxHealth))
    hp.value = actor.health
    hp_value.text = "%d / %d" % [actor.health,actor.maxHealth]
    mp.max_value = maxi(1,int(actor.maxMana))
    mp.value = actor.mana
    mp_value.text = "%d / %d" % [actor.mana,actor.maxMana]

    var fire = int(actor.get("astralFire",0))
    var ice = int(actor.get("umbralIce",0))
    var maximum = int(actor.get("elementalMaximum",1))
    stance.visible = actor.jobId in ["THM","BLM"]
    stance.text = "星極火  %d/%d" % [fire,maximum] if fire > 0 else "靈極冰  %d/%d" % [ice,maximum] if ice > 0 else "元素未啟動"
    stance.add_theme_color_override("font_color",Color("ffa877") if fire > 0 else Color("8cddff") if ice > 0 else Style.MUTED)
    stance_icon.visible = actor.jobId == "MRD"
    if actor.jobId == "MRD":
        stance_icon.texture = presentation.icon("mrd.defiance")
        stance_icon.modulate = Color.WHITE if actor.get("tankStanceActive",false) else Color("6f7780")
        stance.visible = true
        stance.text = "守護 · 啟用" if actor.get("tankStanceActive",false) else "守護 · 關閉"
        stance.add_theme_color_override("font_color",Style.GOLD if actor.get("tankStanceActive",false) else Style.MUTED)
    _update_resources(actor,tick)
    bard_gauge.sync(actor,tick)
    cues.catalog=catalog
    cues.status_icons=status_icons
    cues.sync(actor,tick)
    _update_bind(actor,tick)
    var ward_seconds=_status_seconds(actor,"wardens-paean",tick)
    paean_icon.visible=ward_seconds>0 and status_icons.has(866)
    if paean_icon.visible:
        paean_icon.texture=status_icons[866].texture
        paean_icon.tooltip_text="%s　%d 秒\n%s"%[status_icons[866].name,ward_seconds,status_icons[866].description]
    _update_cast(actor,tick)
    var recasts: Dictionary = actor.get("skillRecasts",{})
    var costs: Dictionary = actor.skillManaCosts if actor.get("skillManaCosts") is Dictionary else {}
    _update_slots(actor.get("abilities",{}),recasts,level,costs)
    automatic=bool(actor.get("autoCast",true))
    blocked_skills=actor.get("unsupportedAbilities",[])
    for id in manual_buttons:
        var accessible=weapon_ready and not automatic and id not in blocked_skills
        var ready=weapon_ready
        if id=="arc.straight_shot":
            var hawks_eye=_status_seconds(actor,"hawks-eye",tick)>0
            ready=ready and hawks_eye
            accessible=accessible and hawks_eye
        var icon: Control=manual_buttons[id].get_parent()
        icon.modulate=Color.WHITE if ready else Color("89909b")
        var description=str(icon.get_meta("skill_description"))
        if mana_cost_labels.has(id):
            var price: int = int(costs[id])
            var minimum: int = int(icon.get_meta("minimum_mana",0))
            var can_pay: bool = actor.mana >= maxi(price,minimum)
            var cost_label: Label = mana_cost_labels[id]
            cost_label.text=str(price)
            cost_label.modulate=Color.WHITE if can_pay else Color("ffa898")
            description+="\n目前消耗 %d MP"%price
            if not can_pay: description+="　MP 不足"
        icon.tooltip_text=description if weapon_ready else description+"\n"+preload("Authority.gd").WEAPON_MISMATCH
        manual_buttons[id].tooltip_text=icon.tooltip_text
        manual_buttons[id].disabled=not accessible
        manual_buttons[id].mouse_filter=Control.MOUSE_FILTER_STOP if accessible else Control.MOUSE_FILTER_IGNORE
    recast_tick=tick
    recast_received_ms=Time.get_ticks_msec()
    for id in cooldown_views:
        var cooldown=recasts.get(id,{})
        var view=cooldown_views[id]
        view.started_at=cooldown.get("startedAt",0)
        view.ready_at=cooldown.get("readyAt",0)
        view.update_at(tick)

func _update_bind(actor: Dictionary,tick: int) -> void:
    bind_expires_at=0
    for effect in actor.get("statuses",[]) if actor.get("statuses") is Array else []:
        if effect.get("id")!="bind" or effect.get("sourceStatusId")==null: continue
        var row_id=int(effect.sourceStatusId)
        var end=int(effect.get("expiresAt",0))
        if not status_icons.has(row_id) or end<=maxi(tick,bind_expires_at): continue
        var native: Dictionary=status_icons[row_id]
        bind_expires_at=end
        bind_icon.texture=native.texture
        bind_display.tooltip_text=native.description
        bind_display.set_meta("status_name",native.name)
    _draw_bind(tick)

func _draw_bind(now: float) -> void:
    bind_display.visible=bind_expires_at>now
    if bind_display.visible:
        var seconds=ceili((bind_expires_at-now)/60.0)
        bind_text.text="%s　%d 秒" % [bind_display.get_meta("status_name"),seconds]

func _status_seconds(actor: Dictionary,id: String,tick: int) -> int:
    for effect in actor.get("statuses",[]) if actor.get("statuses") is Array else []:
        if effect.id==id: return maxi(0,ceili((float(effect.expiresAt)-tick)/60.0))
    return 0

func _update_resources(actor: Dictionary,tick: int) -> void:
    var values: Array[String] = []
    if int(actor.get("umbralHeartsMaximum",0)) > 0:
        values.append("靈極心 %d/%d" % [actor.umbralHearts,actor.umbralHeartsMaximum])
    if int(actor.get("polyglotMaximum",0)) > 0:
        values.append("通曉 %d/%d" % [actor.polyglot,actor.polyglotMaximum])
    if int(actor.get("astralSoulMaximum",0)) > 0:
        values.append("星極魂 %d/%d" % [actor.astralSoul,actor.astralSoulMaximum])
    if actor.get("enochianActive",false): values.append("天語")
    if actor.get("paradox",false): values.append("悖論就緒")
    if actor.get("thunderhead",false): values.append("雲砧就緒")
    if actor.get("firestarter",false): values.append("火苗就緒")
    if actor.get("instantCharges",0) > 0: values.append("瞬發 ×%d" % actor.instantCharges)
    if actor.get("barrier",0) > 0: values.append("護盾 %d" % actor.barrier)
    if actor.jobId in ["ARC","BRD"]:
        if actor.get("arrowCharges") is Dictionary:
            values.append("失血箭　%d/%d"%[actor.arrowCharges.available,actor.arrowCharges.maximum])
        var hawks=_status_seconds(actor,"hawks-eye",tick)
        var raging=_status_seconds(actor,"raging-strikes",tick)
        if hawks>0: values.append("鷹眼 %d 秒%s"%[hawks,"　直線射擊就緒" if actor.abilities.has("arc.straight_shot") else ""])
        if raging>0: values.append("猛者強擊 %d 秒"%raging)
    for status in actor.get("statuses",[]) if actor.get("statuses") is Array else []:
        if status.get("id","") == "poison": values.append("中毒")
    resources.text = "　·　".join(values)
    resources.visible = not values.is_empty()

func _update_cast(actor: Dictionary,tick: int) -> void:
    var casting = actor.get("cast")
    if not casting is Dictionary:
        cast_id = ""
        cast.value = 0
        cast_icon.hide()
        cast_panel.hide()
        return
    cast_panel.show()
    cast_id = str(casting.instanceId)
    var ability = catalog.get(casting.abilityId,{})
    cast_name.text = str(ability.get("name",casting.abilityId))
    cast_icon.texture = presentation.icon(casting.abilityId)
    cast_icon.visible = cast_icon.texture != null
    cast_fill.bg_color = presentation.color(ability)
    cast.max_value = maxf(1.0,casting.completesAt-casting.startedAt)
    cast_saved_ticks = clampf(tick-casting.startedAt,0.0,cast.max_value)
    cast_snapshot_ms = Time.get_ticks_msec()
    cast_speed = roundi(actor.get("movementMultiplier",1.0)*100)
    _draw_cast()

func _process(_delta: float) -> void:
    if not visible: return
    if not cast_id.is_empty(): _draw_cast()
    var now=recast_tick+clampf((Time.get_ticks_msec()-recast_received_ms)*0.06,0,60)
    if bind_expires_at>0: _draw_bind(recast_tick+maxf(0,(Time.get_ticks_msec()-recast_received_ms)*0.06))
    for view in cooldown_views.values(): view.update_at(now)

func _draw_cast() -> void:
    var projected = (Time.get_ticks_msec()-cast_snapshot_ms)*0.06
    cast.value = minf(cast.max_value,cast_saved_ticks+minf(projected,18.0))
    cast_detail.text = "%.1f 秒  ·  移動 %d%%" % [(cast.max_value-cast.value)/60.0,cast_speed]

func _update_slots(known: Dictionary,recasts: Dictionary,level: int,costs: Dictionary) -> void:
    var signature = JSON.stringify([known,recasts.keys(),level,costs.keys()])
    if signature == slot_signature: return
    slot_signature = signature
    cooldown_views.clear()
    mana_cost_labels.clear()
    manual_buttons.clear()
    for child in slots.get_children():
        slots.remove_child(child)
        child.queue_free()
    for passive in [false,true]:
        var ids: Array[String] = []
        for key in known:
            var kind = catalog.get(key,{}).get("category","")
            if passive and kind in ["passive","relic"]: ids.append(str(key))
            elif not passive and (recasts.has(key) or kind in ["active","evolution","tactical"]): ids.append(str(key))
        if ids.is_empty(): continue
        var lane=HBoxContainer.new()
        lane.add_theme_constant_override("separation",9)
        slots.add_child(lane)
        var caption=Style.label("被動" if passive else "技能",14,Style.MUTED)
        lane.add_child(caption)
        var row = HFlowContainer.new()
        row.size_flags_horizontal=Control.SIZE_EXPAND_FILL
        row.add_theme_constant_override("h_separation",5)
        row.add_theme_constant_override("v_separation",3)
        lane.add_child(row)
        for id in ids:
            var ability = catalog.get(id,{"id":id})
            var rank = int(known[id])
            var name = str(ability.get("name",id))
            var icon = Style.icon(presentation.icon(id),30 if passive else 44,presentation.color(ability),name.left(1))
            if native_frame!=null:
                var rim=TextureRect.new()
                rim.texture=native_frame
                rim.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
                rim.stretch_mode=TextureRect.STRETCH_SCALE
                rim.mouse_filter=Control.MOUSE_FILTER_IGNORE
                icon.add_child(rim)
            icon.tooltip_text = "%s · Lv.%d\n%s" % [name,rank,presentation.describe(ability,rank,level,false)]
            icon.set_meta("skill_description",icon.tooltip_text)
            if not passive:
                var overlay=SkillRecast.new()
                overlay.frames=recast_frames
                icon.add_child(overlay)
                cooldown_views[id]=overlay
                if costs.has(id):
                    var cost=Style.label("",12,Color.WHITE)
                    cost.name="ManaCost"
                    cost.add_theme_color_override("font_outline_color",Color("17121e"))
                    cost.add_theme_constant_override("outline_size",3)
                    cost.mouse_filter=Control.MOUSE_FILTER_IGNORE
                    cost.size_flags_horizontal=Control.SIZE_SHRINK_BEGIN
                    cost.size_flags_vertical=Control.SIZE_SHRINK_END
                    icon.add_child(cost)
                    icon.set_meta("minimum_mana",ability.get("gameplay",{}).get("minimumMana",0))
                    mana_cost_labels[id]=cost
            if rank > 1:
                var tag = Style.label(str(rank),11,Color.WHITE)
                tag.add_theme_color_override("font_shadow_color",Color.BLACK)
                tag.add_theme_constant_override("shadow_offset_x",1)
                tag.add_theme_constant_override("shadow_offset_y",1)
                tag.mouse_filter = Control.MOUSE_FILTER_IGNORE
                tag.size_flags_horizontal = Control.SIZE_SHRINK_END
                tag.size_flags_vertical = Control.SIZE_SHRINK_BEGIN
                icon.add_child(tag)
            if not passive:
                var activate=Button.new()
                activate.name="Hotbar_"+id.replace(".","_")
                activate.flat=true
                activate.accessibility_name="施放"+name
                activate.tooltip_text=icon.tooltip_text
                activate.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND
                activate.pressed.connect(func(): skill_pressed.emit(id))
                var hover=Style.panel(Color(1,1,1,.065),Style.GOLD,4)
                activate.add_theme_stylebox_override("hover",hover)
                activate.add_theme_stylebox_override("focus",hover)
                activate.add_theme_stylebox_override("disabled",StyleBoxEmpty.new())
                icon.add_child(activate)
                manual_buttons[id]=activate
            row.add_child(icon)
