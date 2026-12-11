extends VBoxContainer

signal command_requested(kind: String,args: Dictionary)
const Style=preload("BattleUiStyle.gd")
const SLOTS={"weapon":"主手","offhand":"副手","head":"頭部","body":"身體","hands":"手臂","legs":"腿部","boots":"腳部","ears":"耳部","neck":"頸部","wrists":"腕部","ring":"戒指","soul":"靈魂水晶","accessory":"飾品"}
var career: Dictionary
var items: Dictionary={}
var rewards: Dictionary={}
var quests: Dictionary={}
var level: int
var details:=VBoxContainer.new()
var category:=OptionButton.new()
var slot_filter:=OptionButton.new()
var icons: Dictionary={}
var selection:=OptionButton.new()

func restore_selection(saved: Dictionary) -> void:
    if saved.is_empty(): return
    var group=int(saved.get("category",0))
    if group<0 or group>=category.item_count: return
    category.select(group)
    for i in range(1,slot_filter.item_count):
        if slot_filter.get_item_metadata(i)==saved.get("slot"):
            slot_filter.select(i)
            break
    _list(group)
    for i in selection.item_count:
        if selection.get_item_metadata(i)==saved.get("item"):
            selection.select(i)
            _show(i)
            break

func build(adventure: Dictionary,catalog: Dictionary,person: Dictionary,rank: int) -> void:
    career=person
    level=rank
    for item in adventure.get("equipment",[]): items[item.id]=item
    for item in catalog.get("nativeItems",[]): items[item.id]=item
    for quest in catalog.get("questRewards",[]): rewards[int(quest.questId)]=quest
    for quest in catalog.get("jobQuests",[]): quests[int(quest.questId)]=quest.name
    for chapter in adventure.get("mainScenario",{}).get("chapters",[]):
        for quest in chapter.quests: quests[int(quest.id)]=quest.title
    add_child(Style.label("裝備整備",20,Style.GOLD))
    add_child(Style.label("金幣  %d　　已收藏外觀  %d" % [career.get("gil",0),career.get("wardrobe",[]).size()],14,Style.MUTED))
    add_child(category)
    category.add_item("兵裝庫")
    category.add_item("外觀收藏")
    category.add_item("背包")
    category.add_item("待領任務獎勵（%d）" % career.get("pendingRewardChoices",[]).size())
    category.select(3 if not career.get("pendingRewardChoices",[]).is_empty() else 0)
    category.item_selected.connect(_list)
    add_child(slot_filter)
    slot_filter.accessibility_name="穿戴部位"
    slot_filter.add_theme_constant_override("icon_max_width",28)
    slot_filter.add_item("全部部位")
    var owned_slots: Dictionary={}
    for key in career.get("ownedEquipment",[])+career.get("wardrobe",[]):
        var slot=str(items.get(key,{}).get("slot",""))
        if not slot.is_empty() and slot!="soul": owned_slots[slot]=true
    for slot in SLOTS:
        if owned_slots.has(slot):
            slot_filter.add_item(SLOTS[slot])
            var index=slot_filter.item_count-1
            slot_filter.set_item_metadata(index,slot)
            if slot!="accessory":
                slot_filter.set_item_icon(index,Style._window_part("armoury-slots/"+str(slot)))
                slot_filter.get_popup().set_item_icon_max_width(index,28)
    slot_filter.item_selected.connect(func(_index): _list(category.selected))
    add_child(selection)
    selection.fit_to_longest_item=false
    selection.item_selected.connect(_show)
    add_child(details)
    _list(category.selected)

func _list(index: int) -> void:
    selection.clear()
    slot_filter.visible=index<2 and slot_filter.item_count>1
    var slot=slot_filter.get_selected_metadata() if slot_filter.selected>0 and index<2 else null
    var keys: Array=career.get(["ownedEquipment","wardrobe","inventory","pendingRewardChoices"][index],[]) if index!=2 else career.get("inventory",{}).keys()
    for key in keys:
        if index!=3 and not items.has(key): continue
        if index==0 and items[key].get("slot","")=="soul": continue
        if slot!=null and items[key].get("slot","")!=slot: continue
        var title:=str(quests.get(int(key),"任務 %s" % key)) if index==3 else str(items[key].name)
        if index!=3 and int(items[key].get("stain",0))>0: title+=" · 染色 %d" % int(items[key].stain)
        if index==2: title+=" ×%d" % int(career.inventory[key])
        selection.add_item(title)
        if index!=3:
            var icon_id=int(items[key].get("iconId",0))
            if not icons.has(icon_id): icons[icon_id]=item_icon(items[key])
            selection.set_item_icon(selection.item_count-1,icons[icon_id])
        selection.set_item_metadata(selection.item_count-1,key)
    selection.visible=selection.item_count>0
    selection.add_theme_constant_override("icon_max_width",24)
    selection.get_popup().add_theme_constant_override("icon_max_width",24)
    _show(0 if selection.visible else -1)

func _show(index: int) -> void:
    for child in details.get_children():
        details.remove_child(child)
        child.queue_free()
    if index<0:
        details.add_child(Style.label(["尚無可更換的裝備","尚未收藏外觀","背包是空的","所有獎勵均已領取"][category.selected],14,Style.MUTED))
        return
    var key=selection.get_item_metadata(index)
    if category.selected==3:
        var options: Array=rewards.get(int(key),{}).get("options",[])
        details.add_child(Style.label("選擇一項獎勵",16,Style.GOLD))
        for grant in options:
            var item: Dictionary=items[grant.itemKey]
            var button:=Style.button("%s ×%d" % [item.name,grant.quantity],Style.GOLD)
            button.icon=item_icon(item)
            button.add_theme_constant_override("icon_max_width",28)
            button.pressed.connect(command_requested.emit.bind("quest-reward-choose",{"questId":int(key),"itemId":item.id}))
            details.add_child(button)
        return
    var item: Dictionary=items[key]
    var slot=str(item.get("slot",""))
    var line:=HBoxContainer.new()
    details.add_child(line)
    var tex:=item_icon(item)
    if tex:
        var cell:=Control.new()
        cell.mouse_filter=Control.MOUSE_FILTER_IGNORE
        line.add_child(cell)
        var icon:=_icon_layer(cell,tex)
        if category.selected<2:
            cell.custom_minimum_size=Vector2(48,48)
            icon.position=Vector2(4,3)
            icon.size=Vector2(40,40)
            var frame:=_icon_layer(cell,Style._window_part("armoury-slots/item-frame"))
            frame.name="ArmouryItemFrame"
            frame.size=cell.custom_minimum_size
        else:
            cell.custom_minimum_size=Vector2(42,42)
            icon.size=cell.custom_minimum_size
    var title:=Style.label(item.name,16,Style.TEXT)
    title.autowrap_mode=TextServer.AUTOWRAP_WORD_SMART
    title.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    line.add_child(title)
    if category.selected==2: return
    var allowed=item.get("allowedJobs")
    var usable=career.selectedJobId in allowed if allowed is Array else slot!="weapon"
    var stats="%s · Lv.%d" % [SLOTS.get(slot,slot),item.get("requiredLevel",1)]
    if int(item.get("weaponPower",0))>0: stats+=" · 武器性能 %d" % item.weaponPower
    if int(item.get("defense",0))>0: stats+=" · 物防 %d／魔防 %d" % [item.physicalDefense,item.magicalDefense]
    if int(item.get("bonusHealth",0))>0: stats+=" · HP +%d" % item.bonusHealth
    details.add_child(Style.label(stats,14,Style.MUTED))
    var appearance=category.selected==1
    var foreign_weapon=not appearance and slot=="weapon" and not usable
    if foreign_weapon:
        details.add_child(Style.label("裝備後將暫停目前職業的技能",14,Style.GOLD))
    elif not usable:
        details.add_child(Style.label("目前職業無法穿戴",14,Style.MUTED))
    var current=career.get("wornAppearances" if appearance else "equipment",{}).get(slot,"")==key
    var action:=Style.button(("恢復裝備外觀" if current else "套用外觀") if appearance else ("已裝備" if current else "裝備"),Style.GOLD,true)
    action.disabled=(not usable and not foreign_weapon) or level<item.get("requiredLevel",1) or (not appearance and current)
    action.pressed.connect(command_requested.emit.bind("wardrobe" if appearance else "equip",{"slot":slot,"itemId":null if appearance and current else key}))
    details.add_child(action)

static func _icon_layer(cell: Control,texture: Texture2D) -> TextureRect:
    var icon:=TextureRect.new()
    icon.texture=texture
    icon.expand_mode=TextureRect.EXPAND_IGNORE_SIZE
    icon.stretch_mode=TextureRect.STRETCH_KEEP_ASPECT_CENTERED
    icon.mouse_filter=Control.MOUSE_FILTER_IGNORE
    cell.add_child(icon)
    return icon

static func item_icon(item: Dictionary) -> Texture2D:
    var file:=ProjectSettings.globalize_path("res://../../state/conversion-cache/quest-gear/icons/%06d.png" % int(item.get("iconId",0))).simplify_path()
    if not FileAccess.file_exists(file): return null
    var picture:=Image.load_from_file(file)
    return ImageTexture.create_from_image(picture) if picture and not picture.is_empty() else null
