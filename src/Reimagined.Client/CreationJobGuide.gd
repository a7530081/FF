extends PanelContainer

signal starter_selected(id: String)

const Style=preload("BattleUiStyle.gd")
const GROUPS={"starter":"初始職業","guild":"加入行會","job":"戰鬥特職","trade":"製作與採集"}
var rows: Dictionary={}
var available: Dictionary={}
var playable_jobs: Dictionary={}
var icons: Dictionary={}
var groups:=OptionButton.new()
var entries:=ItemList.new()
var detail:=RichTextLabel.new()
var weapon:=HBoxContainer.new()
var weapon_image:=TextureRect.new()
var weapon_name:=Style.label("",15)
var apply_job:=Style.button("選為初始職業",Style.GOLD,true)
var icon_dir: String
var selected_id: String

func _class_art(file: String) -> Texture2D:
    var path=ProjectSettings.globalize_path("res://../../state/conversion-cache/ui/windows/charamake_classselector/"+file+".png")
    return ImageTexture.create_from_image(Image.load_from_file(path)) if FileAccess.file_exists(path) else null

func _ready() -> void:
    name="JobGuide"
    anchor_left=1
    anchor_right=1
    anchor_bottom=1
    offset_left=-374
    offset_right=-24
    offset_top=32
    offset_bottom=-68
    add_theme_stylebox_override("panel",Style.window_frame())
    var layout:=VBoxContainer.new()
    layout.add_theme_constant_override("separation",8)
    add_child(layout)
    var heading=HBoxContainer.new()
    layout.add_child(heading)
    var mark=TextureRect.new()
    mark.name="ClassHeadingMark"
    mark.texture=_class_art("heading-mark")
    mark.stretch_mode=TextureRect.STRETCH_KEEP_CENTERED
    heading.add_child(mark)
    heading.add_child(Style.label("職業圖鑑",22,Style.GOLD))
    var rule=NinePatchRect.new()
    rule.name="ClassHeadingRule"
    rule.texture=_class_art("heading-rule")
    rule.patch_margin_left=10
    rule.patch_margin_right=1
    rule.custom_minimum_size.y=16
    rule.mouse_filter=Control.MOUSE_FILTER_IGNORE
    layout.add_child(rule)
    groups.name="Group"
    for key in GROUPS:
        groups.add_item(GROUPS[key])
        groups.set_item_metadata(groups.item_count-1,key)
    groups.item_selected.connect(_show_group)
    layout.add_child(groups)
    entries.name="Entries"
    var selected_row=StyleBoxTexture.new()
    selected_row.texture=_class_art("class-row")
    entries.add_theme_stylebox_override("selected",selected_row)
    entries.add_theme_stylebox_override("selected_focus",selected_row)
    entries.fixed_icon_size=Vector2i(26,26)
    entries.add_theme_constant_override("v_separation",6)
    entries.size_flags_vertical=Control.SIZE_EXPAND_FILL
    entries.item_selected.connect(_show_entry)
    layout.add_child(entries)
    layout.add_child(HSeparator.new())
    weapon_image.custom_minimum_size=Vector2(32,32)
    weapon_image.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    weapon_image.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    weapon.add_child(weapon_image)
    weapon.add_child(weapon_name)
    layout.add_child(weapon)
    detail.name="Detail"
    detail.bbcode_enabled=true
    detail.custom_minimum_size.y=210
    detail.add_theme_font_size_override("normal_font_size",15)
    layout.add_child(detail)
    apply_job.name="ApplyJob"
    apply_job.pressed.connect(func():starter_selected.emit(selected_id))
    layout.add_child(apply_job)
    hide()

func configure(project_dir: String,jobs: Array) -> void:
    available.clear()
    playable_jobs.clear()
    for job in jobs:
        playable_jobs[job.id]=true
        if job.get("startingTownId") is String and not job.startingTownId.is_empty(): available[job.id]=true
    if not rows.is_empty(): return
    icon_dir=project_dir.path_join("state/conversion-cache/creation/jobs")
    var path=project_dir.path_join("config/jobs/creation-guide.json")
    if not FileAccess.file_exists(path): return
    var data=JSON.parse_string(FileAccess.get_file_as_string(path))
    if data is Dictionary:
        for row in data.get("entries",[]): rows[str(row.id)]=row

func icon(id: String) -> Texture2D:
    if not icons.has(id):
        var file=icon_dir.path_join(id+".png")
        if FileAccess.file_exists(file): icons[id]=ImageTexture.create_from_image(Image.load_from_file(file))
    return icons.get(id)

func profession_names(ids: Array) -> String:
    var names:=PackedStringArray()
    for id in ids: names.append(str(rows.get(str(id),{}).get("name",id)))
    return "／".join(names)

func open_job(id: String) -> void:
    show()
    var group=rows.get(id,{}).get("group","starter")
    for i in groups.item_count:
        if groups.get_item_metadata(i)==group:
            groups.select(i)
            _show_group(i)
            break
    for i in entries.item_count:
        if entries.get_item_metadata(i)==id:
            entries.select(i)
            entries.ensure_current_is_visible()
            _show_entry(i)
            break

func _show_group(index: int) -> void:
    entries.clear()
    for row in rows.values():
        if row.group!=groups.get_item_metadata(index): continue
        var caption=str(row.name)
        if row.group=="starter":
            caption+="　可建立" if available.has(row.id) else "　尚未開放"
        else:
            caption+="　門檻 Lv.%d"%int(row.get("requiredLevel",row.level))
        var slot=entries.add_item(caption,icon(row.id))
        entries.set_item_metadata(slot,row.id)
    if entries.item_count:
        entries.select(0)
        _show_entry(0)

func _show_entry(index: int) -> void:
    selected_id=entries.get_item_metadata(index)
    var row: Dictionary=rows[selected_id]
    weapon.visible=row.has("starterItemId")
    if weapon.visible:
        weapon_name.text="初始武器　"+row.starterItemName
        var path=icon_dir.get_base_dir().path_join("weapons/"+selected_id+".png")
        weapon_image.texture=ImageTexture.create_from_image(Image.load_from_file(path)) if FileAccess.file_exists(path) else null
    var lines:=PackedStringArray(["[color=#ecd6a7][b]%s[/b][/color]　%s"%[row.name,row.role]])
    if row.group=="starter":
        lines.append("出生城鎮　"+str(row.city))
    elif row.get("territoryName","")!="":
        lines.append("取得地點　"+str(row.territoryName))
    if row.get("requires","")!="": lines.append(str(row.requires))
    if row.group=="job":
        lines.append("轉職後承接基礎職業等級" if row.get("inheritsBaseLevel",false) else "取得起始等級　Lv.%d"%int(row.level))
    if row.get("questName","")!="":
        var npc=str(row.get("npc",""))
        lines.append("任務　%s%s"%[row.questName,"　·　"+npc if not npc.is_empty() else ""])
    if not row.get("advancesTo",[]).is_empty(): lines.append("轉職方向　"+profession_names(row.advancesTo))
    if row.get("changes","")!="": lines.append(str(row.changes))
    if row.group=="starter" and not available.has(selected_id): lines.append("本作進度　尚未開放建角")
    elif row.group!="starter" and not playable_jobs.has(selected_id): lines.append("本作進度　職業操作尚未開放")
    detail.text="\n".join(lines)
    detail.scroll_to_line(0)
    apply_job.visible=available.has(selected_id)
