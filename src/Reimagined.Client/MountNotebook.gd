extends VBoxContainer

const Style = preload("BattleUiStyle.gd")
const ART = "state/conversion-cache/ui/windows/mountnotebook/entries"
const FAVORITE_LIMIT = 25

var host
var rides: Array
var prefs: ConfigFile
var preferences_path: String
var favorites: Array
var favorites_only := false
var selected := 0
var buttons := {}
var labels := {}
var descriptions := {}
var all_tab: Button
var favorites_tab: Button
var empty: Label
var description: Label
var favorite_action: Button
static var textures := {}

func _texture(file: String) -> Texture2D:
    var path: String=host.project_root.path_join(file)
    if not textures.has(path) and FileAccess.file_exists(path):
        textures[path]=ImageTexture.create_from_image(Image.load_from_file(path))
    return textures.get(path)

func _art(key: String) -> Texture2D:
    return _texture(ART.path_join(key+".png"))

func build(client, unlocked: Array, settings: ConfigFile, path: String) -> void:
    host=client
    rides=unlocked
    prefs=settings
    preferences_path=path
    favorites=prefs.get_value("mount","favorites",[]).duplicate()
    var file: String=host.project_root.path_join(ART+"/collection.json")
    if FileAccess.file_exists(file):
        var data=JSON.parse_string(FileAccess.get_file_as_string(file))
        labels=data.labels
        descriptions=data.descriptions
    var tabs=HBoxContainer.new()
    add_child(tabs)
    all_tab=_tab(tabs,"AllMounts",labels.get("8480","全部"),"mount-tab",false)
    favorites_tab=_tab(tabs,"FavoriteMounts",labels.get("8487","常用列表"),"favorites-tab",true)
    for ride in rides:
        _add_entry(ride)
    empty=Style.label("尚未添加常用坐騎",14,Style.MUTED)
    add_child(empty)
    description=Style.label("",14)
    description.name="MountDescription"
    description.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
    description.custom_minimum_size=Vector2(260,42)
    add_child(description)
    favorite_action=Style.button("",Style.GOLD)
    favorite_action.name="ToggleFavoriteMount"
    favorite_action.pressed.connect(_toggle_favorite)
    add_child(favorite_action)
    _filter(false)

func _tab(tabs: HBoxContainer, node_name: String, title: String, art: String, limited: bool) -> Button:
    var button=Style.button(title,Style.GOLD)
    button.name=node_name
    button.icon=_art(art)
    button.add_theme_constant_override("icon_max_width",24)
    button.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    button.toggle_mode=true
    button.pressed.connect(_filter.bind(limited))
    tabs.add_child(button)
    return button

func _decoration(parent: Control, node_name: String, art: String, offset: Vector2, extent: Vector2) -> TextureRect:
    var icon=TextureRect.new()
    icon.name=node_name
    icon.texture=_art(art)
    icon.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    icon.mouse_filter=Control.MOUSE_FILTER_IGNORE
    parent.add_child(icon)
    icon.position=offset
    icon.size=extent
    return icon

func _row_style(key: String) -> StyleBox:
    var box: StyleBox
    if key.is_empty():
        box=StyleBoxEmpty.new()
    else:
        var image=StyleBoxTexture.new()
        image.texture=_art(key)
        for side in [SIDE_LEFT,SIDE_RIGHT,SIDE_TOP,SIDE_BOTTOM]:
            image.set_texture_margin(side,10)
        box=image
    for side in [SIDE_LEFT,SIDE_RIGHT,SIDE_TOP,SIDE_BOTTOM]:
        box.set_content_margin(side,4)
    return box

func _add_entry(ride: Dictionary) -> void:
    var id=int(ride.id)
    var button=Button.new()
    buttons[id]=button
    button.name="MountEntry%d"%id
    button.text=ride.name
    button.alignment=HORIZONTAL_ALIGNMENT_LEFT
    button.custom_minimum_size.y=48
    button.icon=_texture("state/conversion-cache/mounts/icons/%06d.png"%int(ride.iconId))
    button.add_theme_constant_override("icon_max_width",40)
    button.add_theme_constant_override("h_separation",13)
    button.add_theme_font_size_override("font_size",16)
    button.add_theme_stylebox_override("normal",_row_style(""))
    button.add_theme_stylebox_override("hover",_row_style("row-hover"))
    button.add_theme_stylebox_override("pressed",_row_style("row-selected"))
    button.add_theme_stylebox_override("focus",_row_style("row-selected"))
    var travel_hint="地面速度提升一階" if ride.groundSpeedTier else "可於開放飛行的野外起飛"
    button.tooltip_text="%s　%s\n%s"%[labels.get("8326","召喚"),ride.name,travel_hint]
    button.pressed.connect(host._command.bind("field-mount",{"mountId":id}))
    button.focus_entered.connect(_select.bind(id))
    button.mouse_entered.connect(_select.bind(id))
    add_child(button)
    _decoration(button,"IconFrame","frame",Vector2.ZERO,Vector2(48,48))
    var glow=_decoration(button,"NativeFocus","focus",Vector2(-10,-10),Vector2(68,68))
    glow.visible=false
    var star=_decoration(button,"FavoriteStar","favorite",Vector2(30,0),Vector2(18,18))
    star.visible=id in favorites
    if int(ride.seatCount)>1:
        var seats=HBoxContainer.new()
        seats.name="PassengerCapacity"
        seats.mouse_filter=Control.MOUSE_FILTER_IGNORE
        button.add_child(seats)
        seats.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
        seats.offset_left=-50
        seats.offset_right=-5
        seats.offset_top=-11
        seats.offset_bottom=11
        var badge=TextureRect.new()
        badge.name="PassengerIcon"
        badge.texture=_art("passengers")
        badge.mouse_filter=Control.MOUSE_FILTER_IGNORE
        seats.add_child(badge)
        var count=Style.label(str(int(ride.seatCount)),15,Style.MUTED)
        count.name="Count"
        count.mouse_filter=Control.MOUSE_FILTER_IGNORE
        seats.add_child(count)
        seats.tooltip_text="%d 人共乘"%int(ride.seatCount)

func _filter(limited: bool) -> void:
    favorites_only=limited
    all_tab.set_pressed_no_signal(not limited)
    favorites_tab.set_pressed_no_signal(limited)
    var first=0
    for ride in rides:
        var id=int(ride.id)
        var button: Button=buttons[id]
        button.visible=not limited or id in favorites
        if button.visible and first==0: first=id
    empty.visible=first==0
    description.visible=first!=0
    favorite_action.visible=first!=0
    _select(selected if selected!=0 and buttons[selected].visible else first)

func _select(id: int) -> void:
    selected=id
    for key in buttons:
        buttons[key].get_node("NativeFocus").visible=key==id
    if id==0: return
    description.text=descriptions.get(str(id),str(buttons[id].text))
    var saved=id in favorites
    favorite_action.text=labels.get("8324","從常用列表中刪除") if saved else labels.get("8323","添加到常用列表")
    favorite_action.disabled=not saved and favorites.size()>=FAVORITE_LIMIT
    favorite_action.icon=_art("favorite" if saved else "favorites-tab")
    favorite_action.add_theme_constant_override("icon_max_width",20)

func _toggle_favorite() -> void:
    if selected==0: return
    if selected in favorites:
        favorites.erase(selected)
    elif favorites.size()<FAVORITE_LIMIT:
        favorites.append(selected)
    prefs.set_value("mount","favorites",favorites)
    if prefs.save(preferences_path)!=OK: push_warning("無法儲存坐騎常用列表")
    buttons[selected].get_node("FavoriteStar").visible=selected in favorites
    _filter(favorites_only)
