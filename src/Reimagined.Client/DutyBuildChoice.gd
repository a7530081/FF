extends VBoxContainer

signal enter_requested(build_id: String)

const Style=preload("BattleUiStyle.gd")
const PROFILES={
    "blm.astral_artillery":{
        "color":Color("e9a485"),"icon":"thm.fire","focus":"火系單體與爆發",
        "plan":"取得火系攻擊後，在星極火中消耗 MP。低魔力時優先用已取得的終結技，再轉入靈極冰回魔。",
        "picks":["thm.fire","blm.ley_lines","blm.astral_focus"]},
    "blm.umbral_tempest":{
        "color":Color("9dd7f3"),"icon":"thm.blizzard_ii","focus":"冰系控場與防守",
        "plan":"維持靈極冰回復 MP。取得冰寒後，兩隻小怪聚集時就會施放範圍冰法，控制敵人並累積靈極心。",
        "picks":["thm.blizzard_ii","blm.freeze","blm.ice_shatter"]},
    "blm.thunder_weaver":{
        "color":Color("cab1f3"),"icon":"thm.thunder","focus":"持續傷害與移動施法",
        "plan":"進入或切換火冰可取得雲砧，優先對未中雷或效果將盡的敵人補雷。移動時可用已取得的瞬發通曉法術。",
        "picks":["thm.thunder","blm.storm_conduction","blm.mobile_weave"]}
}

var builds: Array=[]
var abilities: Dictionary
var presentation: RefCounted
var level: int
var entered: Button
var buttons: Array[Button]=[]
var details:=VBoxContainer.new()
var selected:=0
var previews: Dictionary={}
var preview_received:=false
var permitted:=true
var showing_grants:=false

func configure(options: Array,skills: Dictionary,presenter: RefCounted,permanent_level: int,available: bool,last_build: String = "") -> void:
    builds=options
    abilities=skills
    presentation=presenter
    level=permanent_level
    permitted=available
    name="DutyBuildChoice"
    custom_minimum_size.x=344
    add_theme_constant_override("separation",7)
    add_child(Style.label("入場流派",16,Style.GOLD))
    var tabs=HBoxContainer.new()
    tabs.add_theme_constant_override("separation",4)
    add_child(tabs)
    var group=ButtonGroup.new()
    for i in builds.size():
        var b=builds[i]
        var profile: Dictionary=PROFILES.get(b.id,{})
        var color: Color=profile.get("color",Style.GOLD)
        var tab=Style.button(str(b.name),color)
        tab.icon=presentation.icon(str(profile.get("icon","")))
        tab.add_theme_constant_override("icon_max_width",17)
        tab.add_theme_color_override("font_pressed_color",color)
        tab.add_theme_color_override("font_hover_pressed_color",color)
        tab.name="Choose_"+str(b.id).replace(".","_")
        tab.toggle_mode=true
        tab.button_group=group
        tab.size_flags_horizontal=Control.SIZE_EXPAND_FILL
        tab.pressed.connect(_select.bind(i))
        tabs.add_child(tab)
        buttons.append(tab)
    details.name="BuildDetails"
    details.add_theme_constant_override("separation",5)
    add_child(details)
    entered=Style.button("",Style.GOLD,true)
    entered.name="EnterSelectedBuild"
    entered.disabled=not permitted
    entered.pressed.connect(func():enter_requested.emit(str(builds[selected].id)))
    add_child(entered)
    # The job's last build is preselected (career.buildByJob).
    var preselect := 0
    for i in builds.size():
        if str(builds[i].id)==last_build: preselect=i
    _select(preselect)

func set_previews(loadouts: Dictionary) -> void:
    previews=loadouts
    preview_received=true
    _show_details()

func _select(index: int) -> void:
    selected=index
    showing_grants=false
    buttons[index].set_pressed_no_signal(true)
    _show_details()

func _show_details() -> void:
    for child in details.get_children():
        details.remove_child(child)
        child.queue_free()
    var build: Dictionary=builds[selected]
    var profile: Dictionary=PROFILES.get(build.id,{})
    var tint: Color=profile.get("color",Style.GOLD)
    var loadout=previews.get(build.id)
    var start: Array=build.get("startingAbilityIds",[])
    var names: Array[String]=[]
    for id in start:names.append(str(abilities.get(id,{}).get("name",id)))
    var top=HBoxContainer.new()
    top.add_theme_constant_override("separation",7)
    var art=presentation.icon(str(profile.get("icon","")))
    if art!=null:top.add_child(Style.icon(art,36,tint))
    var heading=VBoxContainer.new()
    heading.add_theme_constant_override("separation",0)
    heading.add_child(Style.label(str(profile.get("focus",build.name)),16,tint))
    var opening=Style.label("局內起始技能　"+"、".join(names),14,Style.TEXT)
    opening.name="StartingSkills"
    heading.add_child(opening)
    top.add_child(heading)
    details.add_child(top)
    var toggle_text="目前無法讀取入場能力" if preview_received else "讀取本等級入場能力"
    if loadout is Dictionary:
        toggle_text="返回流派說明" if showing_grants else "查看本等級全部入場能力（%d）"%loadout.size()
    var toggle=Style.button(toggle_text,Style.MUTED)
    toggle.name="ShowStartingLoadout"
    toggle.disabled=not loadout is Dictionary
    toggle.pressed.connect(func():showing_grants=not showing_grants;_show_details())
    if showing_grants and loadout is Dictionary:
        _show_loadout(loadout)
    else:
        var strategy=Style.label(str(profile.get("plan","")),14,Style.TEXT)
        strategy.name="AutoStrategy"
        strategy.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
        details.add_child(strategy)
        details.add_child(Style.label("升級抽選偏好　·　隨機出現",13,Style.MUTED))
        var picks=HBoxContainer.new()
        picks.name="DraftPreferences"
        picks.add_theme_constant_override("separation",8)
        details.add_child(picks)
        for id in profile.get("picks",[]):
            if id not in build.get("abilityPriority",[]):continue
            var info: Dictionary=abilities.get(id,{})
            var preview=VBoxContainer.new()
            preview.size_flags_horizontal=Control.SIZE_EXPAND_FILL
            preview.add_theme_constant_override("separation",0)
            var line=HBoxContainer.new()
            var texture=presentation.icon(id)
            if texture!=null:line.add_child(Style.icon(texture,23,tint))
            var label=Style.label(str(info.get("name",id)),13,Style.TEXT)
            line.add_child(label)
            preview.add_child(line)
            var min_level=int(info.get("minPermanentLevel",1))
            if min_level>level:preview.add_child(Style.label("職業 Lv.%d"%min_level,12,Style.MUTED))
            preview.tooltip_text=presentation.describe(info,0,level)
            picks.add_child(preview)
    details.add_child(toggle)
    entered.text="以%s出發"%build.name

func _show_loadout(loadout: Dictionary) -> void:
    var scroller=ScrollContainer.new()
    scroller.custom_minimum_size.y=128
    scroller.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
    scroller.name="StartingLoadout"
    details.add_child(scroller)
    var grid=GridContainer.new()
    grid.columns=2
    grid.add_theme_constant_override("h_separation",10)
    scroller.add_child(grid)
    for id in loadout:
        var info: Dictionary=abilities.get(id,{})
        var row=HBoxContainer.new()
        row.set_meta("ability_id",id)
        var texture=presentation.icon(id)
        if texture!=null:row.add_child(Style.icon(texture,21,Style.MUTED))
        row.add_child(Style.label(str(info.get("name",id)),13,Style.TEXT))
        row.tooltip_text=presentation.describe(info,int(loadout[id]),level,false)
        grid.add_child(row)
