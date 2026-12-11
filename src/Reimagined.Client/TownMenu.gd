extends VBoxContainer

signal command_requested(kind: String, args: Dictionary)
signal back_requested
signal route_requested(route_id: String)
signal party_code_edited

const Style = preload("BattleUiStyle.gd")
const CareerDisplay = preload("CareerPresentation.gd")
const GearRoom = preload("GearRoom.gd")
var presentation: RefCounted
var build_choice

var hide_legacy_hint := false
func build(adventure: Dictionary, career: Dictionary, catalog: Dictionary, station: String, selected_route: String, quest_contact: String, route_contact: String) -> void:
    add_theme_constant_override("separation",8)
    if station=="aetheryte":
        _crystal(adventure,career,catalog)
        return
    if station=="aethernet":
        _text("乙太之光網路",18,Style.GOLD)
        _text("可前往同一座城市的其他乙太之光。",14,Style.MUTED)
        return
    var data = adventure.get("content")
    if not data is Dictionary:
        _text("選擇流派",18)
        _builds(career,catalog)
        return
    var level = CareerDisplay.level(career,catalog,career.selectedJobId)
    var job = CareerDisplay.job(catalog,career.selectedJobId)
    _text("%s　%s Lv.%d" % [career.displayName,job.get("name",career.selectedJobId),level],17)
    if station!="gear" and not career.get("pendingRewardChoices",[]).is_empty():
        _text("有 %d 份任務報酬可以在裝備整備處選取。" % career.pendingRewardChoices.size(),14,Style.GOLD)
    match station:
        "quest": _quest(data,career,level)
        "gear":
            var gear = GearRoom.new()
            add_child(gear)
            gear.command_requested.connect(command_requested.emit)
            gear.build(adventure,catalog,career,level)
        "route":
            var toggle=_party_entry(career,catalog)
            var start=get_child_count()
            _route(adventure,career,catalog,level,selected_route)
            if toggle!=null:
                var route_controls=get_children().slice(start)
                toggle.toggled.connect(func(open):
                    for item in route_controls: item.visible=not open)
        _:
            if hide_legacy_hint: return         # the server's main-scenario steps (QuestGuide) replace the old sample-collecting hint
            var quest = data.get("quest")
            var flags: Array = career.get("unlockFlags",[])
            if not quest is Dictionary:
                _text("找引路人查看可前往的地區。",15,Style.MUTED)
            elif "quest."+str(quest.id) in flags:
                _text("巡查完成。找%s可再次出發。" % route_contact,15,Style.MUTED)
            elif career.get("questItems",{}).get(quest.itemId,0) >= quest.quantity:
                _text("把蛛殼樣本交給%s。" % quest_contact,15,Style.GOLD)
            elif "quest.accepted."+str(quest.id) in flags:
                _text("找%s出發，帶回蛛殼樣本。" % route_contact,15,Style.GOLD)
            else:
                _text("向%s領取委託。" % quest_contact,15,Style.GOLD)
            return
    var back = Style.button("返回街道",Style.MUTED)
    back.pressed.connect(func(): back_requested.emit())
    add_child(back)

func _crystal(adventure: Dictionary,career: Dictionary,catalog: Dictionary) -> void:
    for zone in adventure.get("fields",[]):
        if zone.cityId!=CareerDisplay.origin(career):continue
        _text(str(zone.name),18,Style.GOLD)
        var builds:Array=catalog.get("builds",[]).filter(func(b): return career.selectedJobId in b.get("jobIds",[]))
        var selected:=OptionButton.new()
        for build in builds:selected.add_item(str(build.name))
        if builds.size()>1:add_child(selected)
        if not builds.is_empty():
            var challenge=Style.button("挑戰怪潮",Style.GOLD,true)
            challenge.name="TownCrystalHorde"
            challenge.pressed.connect(func(): command_requested.emit("field-horde-teleport",{"buildId":builds[selected.selected].id}))
            add_child(challenge)
        if builds.size()<2:
            selected.visible=false
            add_child(selected)
        var explore=Style.button("自由探索",Style.MUTED)
        explore.name="TownCrystalExplore"
        explore.pressed.connect(func(): command_requested.emit("field-enter",{"zoneId":int(zone.id)}))
        add_child(explore)
        break
    var completed: Array = career.get("mainScenario",{}).get("completedQuestIds",[])
    if completed.any(func(quest): return int(quest)==65781):
        for destination in adventure.get("fields",[]):
            if destination.cityId==CareerDisplay.origin(career): continue
            var travel=Style.button(str(destination.name),Style.MUTED)
            travel.name="CrystalDestination"+str(int(destination.id))
            travel.pressed.connect(command_requested.emit.bind("field-enter",{"zoneId":int(destination.id)}))
            add_child(travel)
    var close=Style.button("關閉",Style.MUTED)
    close.name="TownCrystalClose"
    close.pressed.connect(func(): back_requested.emit())
    add_child(close)

func _quest(data: Dictionary,career: Dictionary,level: int) -> void:
    var quest = data.get("quest")
    if not quest is Dictionary:
        _text("目前沒有委託。",15,Style.MUTED)
        return
    var flags: Array = career.get("unlockFlags",[])
    var count = int(career.get("questItems",{}).get(quest.itemId,0))
    _text(str(quest.name),20,Style.GOLD)
    if "quest."+str(quest.id) in flags:
        _text("樣本已送去查驗。這雙巡徑短靴是你的報酬，到裝備整備處就能換上。",15,Style.MUTED)
        return
    _text("這幾晚洞口飄出了毒霧。請去看看，在裡頭找一份蛛殼帶回來。",15,Style.MUTED)
    if "quest.accepted."+str(quest.id) not in flags:
        _action("接受委託","quest-accept",{"questId":quest.id},level>=quest.requiredLevel)
        return
    _text("%s  %d / %d" % [quest.itemName,mini(count,int(quest.quantity)),quest.quantity],16,Style.GOLD)
    for item in data.get("equipment",[]):
        if item.id == quest.rewardEquipmentId:
            _text("獎勵　%s" % item.name,15,Style.MUTED)
            break
    _action("交付樣本","quest-turn-in",{"questId":quest.id},count>=quest.quantity and level>=quest.requiredLevel)

func _route(adventure: Dictionary,career: Dictionary,catalog: Dictionary,level: int,selected_route: String) -> void:
    var routes: Array = adventure.get("routes",[adventure])
    if routes.is_empty(): return
    var active: Dictionary = routes[0]
    if routes.size() > 1:
        var location = OptionButton.new()
        location.name="DungeonRoute"
        location.custom_minimum_size.y = 34
        var selected = 0
        for index in range(routes.size()):
            var route: Dictionary = routes[index]
            var route_data = route.get("content")
            var name = str(route_data.get("routeName",route.routeId)) if route_data is Dictionary else str(route.routeId)
            var locked = "　未開放" if level < route.minimumLevel else ""
            location.add_item(name+locked)
            location.set_item_metadata(index,route.routeId)
            if route.routeId == selected_route:
                active = route
                selected = index
        location.select(selected)
        location.item_selected.connect(func(index): route_requested.emit(str(location.get_item_metadata(index))))
        add_child(location)
    var data = active.get("content")
    if not data is Dictionary:
        _builds(career,catalog,level>=active.minimumLevel,str(active.routeId))
        return
    _text(str(data.routeName),20,Style.GOLD)
    var recommended = int(active.get("recommendedLevel",active.minimumLevel))
    _text("最低職業 Lv.%d　建議 Lv.%d" % [active.minimumLevel,recommended],15,Style.MUTED)
    if not str(data.get("description","")).is_empty(): _text(str(data.description),14,Style.MUTED)
    for stage in active.get("stages",[]):
        _text("%s　建議局內 Lv.%d" % [stage.name,stage.recommendedRunLevel],14,Style.MUTED)
    var reference = data.get("reference")
    if reference is Dictionary:
        _text("參照 %s　Lv.%d／同步 %d" % [reference.name,reference.entryLevel,reference.syncLevel],13,Style.MUTED)
    _equipment_drops(data,catalog,str(career.selectedJobId))
    if level < active.minimumLevel: _text("目前職業 Lv.%d，尚未達入場門檻。" % level,14,Style.GOLD)
    _builds(career,catalog,level>=active.minimumLevel,str(active.routeId))

func _equipment_drops(data: Dictionary,catalog: Dictionary,job: String) -> void:
    var items={}
    for item in catalog.get("nativeItems",[]): items[item.id]=item
    var entries=VBoxContainer.new()
    for drop in data.get("drops",[]):
        var item=items.get(drop.loot.itemId)
        if not drop.loot.equipment or not item is Dictionary: continue
        if drop.get("onlyForCurrentJob",false) and job not in item.allowedJobs: continue
        var odds=float(drop.get("chancePerThousand",1000))/10.0
        var rate="必定取得" if odds==100 else "%s%%" % str(odds).trim_suffix(".0")
        var text="%s　%s" % [item.name,rate]
        var row=Style.label(text,14,Style.TEXT)
        row.tooltip_text="%s　穿戴 Lv.%d" % [GearRoom.SLOTS.get(item.slot,item.slot),item.requiredLevel]
        var line=HBoxContainer.new()
        var texture=GearRoom.item_icon(item)
        if texture:
            var icon=TextureRect.new()
            icon.texture=texture
            icon.custom_minimum_size=Vector2(24,24)
            icon.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
            icon.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
            line.add_child(icon)
        line.add_child(row)
        entries.add_child(line)
    if entries.get_child_count()==0:
        entries.free()
        return
    var toggle=Style.button("查看裝備掉落率",Style.MUTED)
    toggle.name="EquipmentDropRates"
    toggle.toggle_mode=true
    toggle.toggled.connect(func(open): entries.visible=open)
    var section=VBoxContainer.new()
    add_child(section)
    section.add_child(toggle)
    entries.add_child(Style.label("本作個人掉率，每次擊倒對應敵人判定。",13,Style.MUTED))
    section.add_child(entries)
    entries.hide()

func _party_entry(career: Dictionary,catalog: Dictionary) -> Button:
    var builds: Array=catalog.get("builds",[]).filter(func(b):return career.selectedJobId in b.get("jobIds",[]))
    if builds.is_empty(): return null
    var toggle=Style.button("加入現有隊伍",Style.MUTED)
    toggle.name="OpenPartyJoin"
    toggle.toggle_mode=true
    add_child(toggle)
    var form=VBoxContainer.new()
    form.hide()
    add_child(form)
    var code=LineEdit.new()
    code.name="PartyCodeInput"
    code.placeholder_text="貼上隊友分享的隊伍碼"
    code.max_length=64
    code.add_theme_font_size_override("font_size",14)
    form.add_child(code)
    var choices=OptionButton.new()
    for build in builds: choices.add_item(str(build.name))
    choices.visible=builds.size()>1
    form.add_child(choices)
    var join=Style.button("加入隊伍",Style.GOLD,true)
    join.name="JoinParty"
    join.disabled=true
    form.add_child(join)
    code.text_changed.connect(func(value):
        join.disabled=value.strip_edges().is_empty()
        party_code_edited.emit())
    join.pressed.connect(func(): command_requested.emit("party-join",{"partyId":code.text.strip_edges(),"buildId":builds[choices.selected].id}))
    code.text_submitted.connect(func(_value): if not join.disabled: join.pressed.emit())
    toggle.toggled.connect(func(open):
        form.visible=open
        toggle.text="返回副本選擇" if open else "加入現有隊伍"
        if open: code.grab_focus())
    return toggle

func _builds(career: Dictionary,catalog: Dictionary,enabled: bool = true,route_id: String = "") -> void:
    var options: Array=catalog.get("builds",[]).filter(func(b):return career.selectedJobId in b.get("jobIds",[]) or b.get("jobId","")==career.selectedJobId)
    if career.selectedJobId=="BLM" and options.size()>1 and presentation!=null:
        var skills: Dictionary={}
        for ability in catalog.get("abilities",[]):skills[ability.id]=ability
        build_choice=preload("DutyBuildChoice.gd").new()
        add_child(build_choice)
        build_choice.configure(options,skills,presentation,CareerDisplay.level(career,catalog,career.selectedJobId),enabled,
            str(career.get("buildByJob",{}).get(str(career.selectedJobId),"")))
        build_choice.enter_requested.connect(func(build_id):
            var args={"buildId":build_id}
            if not route_id.is_empty():args["routeId"]=route_id
            command_requested.emit("enter",args))
        return
    # The job's last build (career.buildByJob) comes first and is marked, so repeating a run is one press.
    var last_build := str(career.get("buildByJob",{}).get(str(career.selectedJobId),""))
    options = options.duplicate()
    options.sort_custom(func(a,b): return str(a.id)==last_build and str(b.id)!=last_build)
    for build in options:
        var args = {"buildId":build.id}
        if not route_id.is_empty(): args["routeId"] = route_id
        _action("出發 · " + str(build.name) + ("（上次）" if str(build.id)==last_build else ""),"enter",args,enabled)

static func loot_name(adventure: Dictionary, item_id: String) -> String:
    for route in adventure.get("fieldRoutes",[]):
        var details=route.get("content")
        if details is Dictionary and details.get("materials") is Array:
            for material in details.materials:
                if material.id==item_id: return str(material.name)
    var content = adventure.get("content")
    var quests = adventure.get("quests",[content.get("quest")] if content is Dictionary else [])
    for quest in quests:
        if quest is Dictionary and quest.itemId == item_id: return str(quest.itemName)
    for item in adventure.get("equipment",content.get("equipment",[]) if content is Dictionary else []):
        if item.id == item_id: return str(item.name)
    return item_id

func _text(value: String,size: int,color: Color = Style.TEXT) -> void:
    var row = Style.label(value,size,color)
    row.custom_minimum_size.x = 278
    row.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    add_child(row)

func _action(title: String,kind: String,args: Dictionary,enabled: bool) -> void:
    var action = Style.button(title,Style.GOLD,true)
    action.disabled = not enabled
    action.pressed.connect(func(): command_requested.emit(kind,args))
    add_child(action)
