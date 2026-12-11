extends Control

signal member_chosen(id: String)
const Style=preload("BattleUiStyle.gd")
const PREFS="user://party-list.cfg"
var rows=VBoxContainer.new()
var entries={}
var art={}
var icons={}
var project=""
var preferences=ConfigFile.new()
var owner_id=""
var hide_solo=true
var focus_id=""
var original_origin=Vector2(22,80)
var row_step=40
var ballad_icon:Texture2D
var paean_icon:Texture2D

func configure(project_root:String) -> void:
    project=project_root
    ballad_icon=_texture(project.path_join("state/conversion-cache/ui/status/212603.png"))
    paean_icon=_texture(project.path_join("state/conversion-cache/ui/status/212611.png"))
    preferences.load(PREFS)
    var folder=project.path_join("state/conversion-cache/ui/party")
    var manifest=folder.path_join("manifest.json")
    if not FileAccess.file_exists(manifest): return
    var source=JSON.parse_string(FileAccess.get_file_as_string(manifest))
    original_origin=Vector2(source.widgetOrigin[0],source.widgetOrigin[1])
    row_step=int(source.rowStep)
    for key in source.parts: art[key]=_texture(folder.path_join(key+".png"))

func _texture(path:String) -> Texture2D:
    if not FileAccess.file_exists(path): return null
    var image=Image.load_from_file(path)
    return ImageTexture.create_from_image(image) if image!=null else null

func _ready() -> void:
    name="PartyList"
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    var background=NinePatchRect.new()
    background.texture=art.get("background")
    background.patch_margin_left=22
    background.patch_margin_right=8
    background.patch_margin_top=6
    background.patch_margin_bottom=6
    background.mouse_filter=Control.MOUSE_FILTER_IGNORE
    add_child(background)
    background.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    rows.add_theme_constant_override("separation",0)
    add_child(rows)
    hide()

func set_hide_solo(value:bool) -> void:
    if owner_id.is_empty(): return
    hide_solo=value
    preferences.set_value(owner_id,"hide_solo",value)
    preferences.save(PREFS)

func _image(value:Texture2D,pos:Vector2,dimensions:Vector2) -> TextureRect:
    var image=TextureRect.new()
    image.texture=value
    image.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    image.stretch_mode=TextureRect.STRETCH_SCALE
    image.position=pos
    image.size=dimensions
    image.mouse_filter=Control.MOUSE_FILTER_IGNORE
    return image

func _label(pos:Vector2,dimensions:Vector2,font_size:int) -> Label:
    var label=Style.label("",font_size)
    label.position=pos
    label.size=dimensions
    label.text_overrun_behavior=TextServer.OVERRUN_TRIM_ELLIPSIS
    label.add_theme_color_override("font_outline_color",Color("111928"))
    label.add_theme_constant_override("outline_size",4)
    label.mouse_filter=Control.MOUSE_FILTER_IGNORE
    return label

func _gauge(row:Control,x:int,tint:Color) -> Dictionary:
    var host=_image(art.get("gauge"),Vector2(x,20),Vector2(96,16))
    row.add_child(host)
    var fill=NinePatchRect.new()
    fill.texture=art.get("fill")
    fill.patch_margin_left=6
    fill.patch_margin_right=6
    fill.position=Vector2(0,0)
    fill.modulate=tint
    fill.mouse_filter=Control.MOUSE_FILTER_IGNORE
    host.add_child(fill)
    var number=_label(Vector2(x,16),Vector2(96,20),13)
    number.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    row.add_child(number)
    return {"host":host,"fill":fill,"number":number}

func _row(id:String) -> Dictionary:
    var button=Button.new()
    button.custom_minimum_size=Vector2(250,row_step)
    button.flat=true
    button.add_theme_stylebox_override("normal",StyleBoxEmpty.new())
    button.add_theme_stylebox_override("hover",Style.panel(Color(.23,.34,.43,.45),Color(.52,.70,.79,.5),4))
    button.add_theme_stylebox_override("focus",Style.panel(Color.TRANSPARENT,Color("b5dbea"),4))
    button.pressed.connect(func():member_chosen.emit(id))
    rows.add_child(button)
    var icon=_image(null,Vector2(7,6),Vector2(30,30))
    button.add_child(icon)
    var title=_label(Vector2(44,0),Vector2(198,22),15)
    button.add_child(title)
    var row={"button":button,"icon":icon,"title":title,"hp":_gauge(button,41,Color("a8e9df")),
        "mp":_gauge(button,143,Color("d0b6ed"))}
    var effect=_image(ballad_icon,Vector2(241,3),Vector2(24,32))
    effect.name="MagesBallad"
    button.add_child(effect)
    effect.hide()
    row.song=effect
    var ward=_image(paean_icon,Vector2(266,3),Vector2(24,32))
    ward.name="WardensPaean"
    button.add_child(ward)
    ward.hide()
    row.ward=ward
    entries[id]=row
    return row

func _meter(bar:Dictionary,amount:int,maximum:int) -> void:
    bar.host.visible=maximum>0
    bar.number.visible=maximum>0
    if maximum<=0:return
    bar.number.text=str(amount)
    bar.fill.visible=amount>0
    bar.fill.size=Vector2(96*clampf(float(amount)/maximum,0,1),16)

func update_list(career:Dictionary,members:Array,combat,cover:Rect2) -> void:
    var id=str(career.characterId)
    if owner_id!=id:
        owner_id=id
        focus_id=""
        hide_solo=bool(preferences.get_value(id,"hide_solo",true))
    var ordered=[{"actorId":id,"name":career.displayName,"jobId":career.selectedJobId}]
    for m in members:
        if m.actorId!=id:ordered.append(m)
    visible=ordered.size()>1 or not hide_solo
    if not visible:
        focus_id=""
        return
    var actors={}
    if combat is Dictionary:
        for actor in combat.actors:actors[actor.id]=actor
    var ids=ordered.map(func(m):return m.actorId)
    for key in entries.keys():
        if not ids.has(key):
            rows.remove_child(entries[key].button)
            entries[key].button.queue_free()
            entries.erase(key)
    if not ids.has(focus_id):focus_id=""
    for i in ordered.size():
        var m=ordered[i]
        var actor:Dictionary=actors.get(m.actorId,{})
        var row:Dictionary=entries[m.actorId] if entries.has(m.actorId) else _row(m.actorId)
        if row.button.get_index()!=i:rows.move_child(row.button,i)
        if not icons.has(m.jobId):icons[m.jobId]=_texture(project.path_join("state/conversion-cache/creation/jobs/"+str(m.jobId)+".png"))
        row.icon.texture=icons[m.jobId]
        row.title.text=str(m.name)
        row.title.modulate=Style.GOLD if m.actorId==focus_id else Color.WHITE
        row.button.disabled=not actor.is_empty() and int(actor.health)<=0
        row.icon.modulate=Color("9096a1") if row.button.disabled else Color.WHITE
        row.title.position.y=0 if not actor.is_empty() else 8
        row.button.set_meta("actor_id",m.actorId)
        row.button.tooltip_text=str(m.name) if actor.is_empty() else "%s　HP %d / %d　MP %d / %d"%[m.name,actor.health,actor.maxHealth,actor.mana,actor.maxMana]
        row.song.hide()
        row.ward.hide()
        for effect in actor.get("statuses",[]) if actor.get("statuses") is Array else []:
            if effect.get("sourceStatusId")==null or int(effect.expiresAt)<=int(combat.tick): continue
            if int(effect.sourceStatusId)==2217:
                row.song.show()
                row.song.set_meta("source_id",effect.sourceId)
                row.button.tooltip_text+="　賢者的敘事謠　傷害提高 1%"
            elif int(effect.sourceStatusId)==866:
                row.ward.show()
                row.ward.set_meta("source_id",effect.sourceId)
                row.button.tooltip_text+="　光陰神的禮讚凱歌　抵擋一次可解除的弱化效果"
        row.ward.position.x=266 if row.song.visible else 241
        row.button.accessibility_name=row.button.tooltip_text
        _meter(row.hp,int(actor.get("health",0)),int(actor.get("maxHealth",0)))
        _meter(row.mp,int(actor.get("mana",0)),int(actor.get("maxMana",0)))
    size=Vector2(250,ordered.size()*row_step)
    position=original_origin
    if cover.has_area() and cover.intersects(Rect2(position,size)):
        position.x=clampf(cover.end.x+8,0,maxf(0,get_viewport_rect().size.x-size.x))
