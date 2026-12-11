extends PanelContainer

signal changed(values: Dictionary)
signal closed
signal view_angle_requested(angle: float)
const Style=preload("BattleUiStyle.gd")
const Colors=preload("PlayerColors.gd")
const Identities=preload("CreationIdentities.gd")
const GROUPS={"faceId":"臉型","hairId":"髮型","skinTone":"膚色","hairColor":"髮色","eyeColor":"瞳色","hairHighlightColor":"挑染"}
var group:=OptionButton.new()
var grid:=GridContainer.new()
var scroll:=ScrollContainer.new()
var selection:=Label.new()
var values: Dictionary={}
var race:=OptionButton.new()
var tribe:=OptionButton.new()
var gender:=OptionButton.new()
var portraits: Dictionary={}
var portrait_index: Dictionary={}
var art: Dictionary={}
var tile_frame:=StyleBoxTexture.new()
var tile_focus:=StyleBoxTexture.new()

func _ready() -> void:
    name="AppearancePanel"
    var index_file=ProjectSettings.globalize_path("res://../../state/conversion-cache/creation/portraits/index.json")
    if FileAccess.file_exists(index_file):
        portrait_index=JSON.parse_string(FileAccess.get_file_as_string(index_file))
    anchor_left=1
    anchor_right=1
    anchor_bottom=1
    offset_left=-365
    offset_right=-24
    offset_top=36
    offset_bottom=-96
    var path=ProjectSettings.globalize_path("res://../../state/conversion-cache/creation/appearance-panel/")
    for piece in ["panel-shade","heading-square","heading-line","portrait-frame","selected","confirm"]:
        var file=path.path_join(piece+".png")
        if FileAccess.file_exists(file): art[piece]=ImageTexture.create_from_image(Image.load_from_file(file))
    var backdrop:=StyleBoxTexture.new()
    backdrop.texture=art.get("panel-shade")
    tile_frame.texture=art.get("portrait-frame")
    tile_focus.texture=art.get("selected")
    tile_focus.modulate_color=Color(1,1,1,.46)
    for side in [SIDE_LEFT,SIDE_TOP,SIDE_RIGHT,SIDE_BOTTOM]:
        backdrop.set_content_margin(side,14)
        tile_frame.set_content_margin(side,0)
        tile_focus.set_content_margin(side,0)
    add_theme_stylebox_override("panel",backdrop)
    var layout=VBoxContainer.new()
    layout.add_theme_constant_override("separation",8)
    add_child(layout)
    var heading=HBoxContainer.new()
    heading.add_theme_constant_override("separation",3)
    layout.add_child(heading)
    var mark=TextureRect.new()
    mark.texture=art.get("heading-square")
    mark.custom_minimum_size=Vector2(24,24)
    mark.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    mark.mouse_filter=Control.MOUSE_FILTER_IGNORE
    heading.add_child(mark)
    heading.add_child(Style.label("角色外觀",22,Style.TEXT))
    var rule=NinePatchRect.new()
    rule.texture=art.get("heading-line")
    rule.patch_margin_left=10
    rule.patch_margin_right=1
    rule.custom_minimum_size.y=12
    rule.mouse_filter=Control.MOUSE_FILTER_IGNORE
    layout.add_child(rule)
    var identity_line=HBoxContainer.new()
    identity_line.add_theme_constant_override("separation",4)
    layout.add_child(identity_line)
    for control in [[race,"Race","種族"],[tribe,"Tribe","部族"],[gender,"Gender","性別"]]:
        control[0].name=control[1]
        control[0].tooltip_text=control[2]
        control[0].accessibility_name=control[2]
        control[0].size_flags_horizontal=Control.SIZE_EXPAND_FILL
        identity_line.add_child(control[0])
    race.item_selected.connect(func(i): _choose_identity("raceId",int(race.get_item_metadata(i))))
    tribe.item_selected.connect(func(i): _choose_identity("tribeId",int(tribe.get_item_metadata(i))))
    gender.item_selected.connect(func(i): _choose_identity("gender",int(gender.get_item_metadata(i))))
    group.name="AppearanceGroup"
    for id in GROUPS:
        group.add_item(GROUPS[id])
        group.set_item_metadata(group.item_count-1,id)
    group.item_selected.connect(func(_i): _show_options())
    layout.add_child(group)
    var views=HBoxContainer.new()
    for direction in [["正面",0.0],["側面",PI/2],["背面",PI]]:
        var view=Button.new()
        view.text=direction[0]
        view.size_flags_horizontal=Control.SIZE_EXPAND_FILL
        view.pressed.connect(view_angle_requested.emit.bind(direction[1]))
        views.add_child(view)
    layout.add_child(views)
    grid.add_theme_constant_override("h_separation",5)
    grid.add_theme_constant_override("v_separation",5)
    scroll.size_flags_vertical=Control.SIZE_EXPAND_FILL
    scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
    scroll.add_child(grid)
    layout.add_child(scroll)
    layout.add_child(selection)
    var done=Button.new()
    done.text="完成外觀"
    done.icon=art.get("confirm")
    done.flat=true
    done.add_theme_constant_override("icon_max_width",38)
    done.size_flags_horizontal=Control.SIZE_SHRINK_END
    done.name="ConfirmAppearance"
    done.pressed.connect(func(): hide(); closed.emit())
    layout.add_child(done)
    hide()

func open(appearance: Dictionary) -> void:
    values=appearance.duplicate()
    _identity_options()
    show()
    _show_options()

func _identity_options() -> void:
    var current=Identities.resolve(values)
    for spec in [[race,"raceId"],[tribe,"tribeId"],[gender,"gender"]]:
        var control: OptionButton=spec[0]
        var key: String=spec[1]
        var choices={}
        control.clear()
        for row in Identities.rows:
            if key!="raceId" and row.raceId!=current.raceId: continue
            if key=="gender" and row.tribeId!=current.tribeId: continue
            var id=int(row[key])
            if not choices.has(id):
                var text=row.raceName if key=="raceId" else row.tribeName if key=="tribeId" else ("男性" if id==0 else "女性")
                choices[id]={"name":text,"available":false}
            if row.available: choices[id].available=true
        for id in choices:
            control.add_item(choices[id].name)
            var index=control.item_count-1
            control.set_item_metadata(index,id)
            control.set_item_disabled(index,not choices[id].available)
            if int(current[key])==id: control.select(index)

func _choose_identity(key: String,id: int) -> void:
    var current=Identities.resolve(values)
    var candidates=[]
    for row in Identities.rows:
        if not row.available or int(row[key])!=id: continue
        if key=="gender" and int(row.tribeId)!=int(current.tribeId): continue
        candidates.append(row)
    if candidates.is_empty(): return
    var next: Dictionary=candidates[0]
    for candidate in candidates:
        if candidate.gender==current.gender:
            next=candidate
            break
    var old_palette=Colors.swatches(values)
    for field in ["raceId","tribeId","gender"]: values[field]=int(next[field])
    values.modelRaceCode=str(next.modelRaceCode)
    values.faceId=int(next.get("defaultFaceId",next.faceIds[0]))
    values.hairId=Identities.compatible_hair(next,values.faceId)[0]
    var from=Colors.swatches(values)
    for channel in from:
        var entries: Array=old_palette.get(channel,[])
        var index=entries.find_custom(func(it): return it.color==values.get(channel))
        values[channel]=from[channel][maxi(0,index)].color
    _identity_options()
    _show_options()
    changed.emit(values.duplicate())

func _show_options() -> void:
    for old in grid.get_children():
        grid.remove_child(old)
        old.queue_free()
    var key=str(group.get_selected_metadata())
    var shape=key in ["faceId","hairId"]
    grid.columns=(4 if key=="faceId" else 5) if shape else 8
    var identity=Identities.resolve(values)
    var options=identity.get("faceIds",[]) if key=="faceId" else Identities.compatible_hair(identity,int(values.faceId)) if key=="hairId" else Colors.swatches(values).get(key,[])
    var shared=ButtonGroup.new()
    var active: Button
    if key=="hairHighlightColor":
        options=Colors.highlights
        var off=Button.new()
        off.name="NoHighlight"
        off.text="無"
        off.tooltip_text="關閉挑染"
        off.toggle_mode=true
        off.button_group=shared
        off.button_pressed=values.get(key)==null
        if off.button_pressed: selection.text="目前選擇　無挑染"
        off.pressed.connect(func():
            values.erase(key)
            selection.text="目前選擇　無挑染"
            changed.emit(values.duplicate()))
        grid.add_child(off)
    for row in options:
        var value=int(row) if shape else row.color
        var index=int(row if shape else row.index)+int(not shape)
        var text="%s %d"%[GROUPS[key],index]
        var button=Button.new()
        button.name="%s_%d"%[key,index]
        button.toggle_mode=true
        button.button_group=shared
        if key=="faceId": button.disabled=Identities.compatible_hair(identity,int(value)).is_empty()
        button.accessibility_name=text
        button.tooltip_text=text
        if shape:
            var identity_key="%d-%d"%[int(values.get("tribeId",1)),int(values.get("gender",0))]
            var stem=str(int(portrait_index.get(identity_key,{}).get(key,{}).get(str(index),0)))
            if not portraits.has(stem):
                var file=ProjectSettings.globalize_path("res://../../state/conversion-cache/creation/portraits/"+stem+".png")
                if FileAccess.file_exists(file): portraits[stem]=ImageTexture.create_from_image(Image.load_from_file(file))
            button.icon=portraits.get(stem)
            _portrait_style(button,key=="faceId")
        else:
            var swatch=Color(row.swatch)
            button.custom_minimum_size=Vector2(29,26)
            button.add_theme_stylebox_override("normal",Style.panel(swatch,Color("51535d"),2))
            button.add_theme_stylebox_override("hover",Style.panel(swatch,Color.WHITE,2))
            var checked=Style.panel(swatch,Style.GOLD,2)
            checked.set_border_width_all(3)
            button.add_theme_stylebox_override("pressed",checked)
            button.add_theme_stylebox_override("hover_pressed",checked)
        button.button_pressed=str(values.get(key))==str(value)
        if button.button_pressed:
            selection.text="目前選擇　"+text
            active=button
        button.pressed.connect(func():
            values[key]=value
            if key=="faceId":
                var matching=Identities.compatible_hair(identity,int(value))
                if not matching.has(int(values.hairId)): values.hairId=matching[0]
            selection.text="目前選擇　"+text
            changed.emit(values.duplicate()))
        grid.add_child(button)
    scroll.scroll_vertical=0
    if active!=null and shape:
        _reveal_option.call_deferred(active)

func _reveal_option(button: Variant) -> void:
    if is_instance_valid(button) and button.get_parent()==grid:
        scroll.ensure_control_visible(button)

func _portrait_style(button: Button,face: bool) -> void:
    # TC uses 96/112 for face portraits and 80/88 for hairstyles.
    var width:=68 if face else 55
    button.custom_minimum_size=Vector2(width,width)
    button.icon_alignment=HORIZONTAL_ALIGNMENT_CENTER
    button.add_theme_constant_override("icon_max_width",58 if face else 50)
    for state in ["normal","hover","pressed","hover_pressed","disabled"]:
        button.add_theme_stylebox_override(state,tile_frame)
    button.add_theme_stylebox_override("focus",tile_focus)
    var chosen=TextureRect.new()
    chosen.name="ChosenFrame"
    chosen.texture=art.get("selected")
    chosen.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    chosen.mouse_filter=Control.MOUSE_FILTER_IGNORE
    button.add_child(chosen)
    chosen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    chosen.visible=false
    button.toggled.connect(func(selected: bool): chosen.visible=selected)
