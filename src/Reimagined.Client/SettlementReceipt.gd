extends PanelContainer

const Style=preload("BattleUiStyle.gd")
const TownMenu=preload("TownMenu.gd")
const CareerDisplay=preload("CareerPresentation.gd")

var content:=VBoxContainer.new()

func _ready() -> void:
    name="SettlementReceipt"
    set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
    grow_horizontal=Control.GROW_DIRECTION_BEGIN
    grow_vertical=Control.GROW_DIRECTION_BOTH
    offset_right=-20
    offset_left=-320
    mouse_filter=Control.MOUSE_FILTER_IGNORE
    add_theme_stylebox_override("panel",Style.panel(Color("10202af5"),Style.GOLD.darkened(.35),7,14))
    content.add_theme_constant_override("separation",6)
    add_child(content)
    hide()

func present(receipt: Dictionary,adventure: Dictionary,catalog: Dictionary,route: Dictionary,presentation,abilities: Dictionary) -> void:
    for child in content.get_children():
        content.remove_child(child)
        child.queue_free()
    var top:=HBoxContainer.new()
    content.add_child(top)
    var outcome=Style.label("討伐完成" if receipt.cleared else "挑戰結束",23,Style.GOLD)
    outcome.name="Outcome"
    outcome.size_flags_horizontal=Control.SIZE_EXPAND_FILL
    top.add_child(outcome)
    var dismiss=Style.button("關閉",Style.MUTED)
    dismiss.name="Dismiss"
    dismiss.focus_mode=Control.FOCUS_NONE
    dismiss.pressed.connect(hide)
    top.add_child(dismiss)
    var info=route.get("content")
    if info is Dictionary and info.get("routeName","")!="":
        content.add_child(Style.label(info.routeName,16))
    var run_progress=Style.label("局內 Lv.%d　·　構築選擇 %d 次"%[receipt.runLevel,receipt.choicesMade],15,Style.MUTED)
    run_progress.name="RunProgress"
    content.add_child(run_progress)
    content.add_child(HSeparator.new())
    var reward=Style.label("永久經驗 +%d"%receipt.careerExperienceAwarded,20,Style.GOLD)
    reward.name="CareerReward"
    content.add_child(reward)
    var job=CareerDisplay.job(catalog,str(receipt.jobId))
    var level=Style.label("%s Lv.%d"%[job.get("name",receipt.jobId),receipt.permanentLevelAfter],16)
    level.name="CareerLevel"
    content.add_child(level)
    var unlocked=receipt.get("newlyEligibleDraftAbilities")
    if unlocked is Array and not unlocked.is_empty():
        content.add_child(Style.label("新增局內抽選資格",15,Style.GOLD))
        var icons:=HFlowContainer.new()
        icons.name="NewAbilities"
        content.add_child(icons)
        for id in unlocked:
            var ability: Dictionary=abilities.get(id,{})
            var title=str(ability.get("name",id))
            var icon=Style.icon(presentation.icon(id),30,Style.GOLD,title.left(1))
            icon.tooltip_text=title if ability.is_empty() else title+"　"+presentation.describe(ability,0,int(receipt.permanentLevelAfter))
            icons.add_child(icon)
    var loot=receipt.get("loot")
    if loot is Dictionary and not loot.is_empty():
        var scroll:=ScrollContainer.new()
        scroll.horizontal_scroll_mode=ScrollContainer.SCROLL_MODE_DISABLED
        scroll.custom_minimum_size.y=mini(4,loot.size())*32
        content.add_child(scroll)
        var list:=VBoxContainer.new()
        list.name="Loot"
        list.add_theme_constant_override("separation",2)
        scroll.add_child(list)
        var items: Dictionary={}
        for item in catalog.get("nativeItems",[]): items[item.id]=item
        for item in adventure.get("equipment",[]): items[item.id]=item
        if info is Dictionary and info.get("materials") is Array:
            for item in info.materials: items[item.id]=item
        for id in loot:
            var row:=HBoxContainer.new()
            list.add_child(row)
            var item: Dictionary=items.get(id,{})
            var texture=preload("GearRoom.gd").item_icon(item)
            if texture: row.add_child(Style.icon(texture,28,Style.BORDER))
            var title=str(item.get("name",TownMenu.loot_name(adventure,id)))
            row.add_child(Style.label("%s ×%d"%[title,loot[id]],15))
    show()
