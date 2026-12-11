extends RefCounted

const TownMenu = preload("TownMenu.gd")
const CareerDisplay = preload("CareerPresentation.gd")
const TestInput = preload("ClientTestInput.gd")

static func collect(client: Node) -> Dictionary:
    var panel = client.find_child("SettlementReceipt",true,false)
    var run: Dictionary = client.state.character.run
    var result = {"passed":false,"runId":run.id,"hiddenDuringRun":is_instance_valid(panel) and not panel.visible,
        "clickedSettle":await TestInput.click(client,client.settle_button)}
    if client.duty_completion.shield.visible:
        result["clickedConfirm"]=await TestInput.click(client,client.duty_completion.confirm)
    var deadline = Time.get_ticks_msec()+9000
    while client.page=="dungeon" and Time.get_ticks_msec()<deadline:
        await client.get_tree().create_timer(.05).timeout
    result["returnedTo"]=client.page
    var receipt=client.state.get("lastSettlement")
    if not receipt is Dictionary or not is_instance_valid(panel) or not panel.is_visible_in_tree(): return result
    result["receiptRunMatches"]=receipt.runId==run.id and receipt.characterId==client.character_id
    var job=CareerDisplay.job(client.catalog,receipt.jobId)
    var expected={"Outcome":"討伐完成" if receipt.cleared else "挑戰結束","CareerReward":"永久經驗 +%d"%receipt.careerExperienceAwarded,
        "RunProgress":"局內 Lv.%d　·　構築選擇 %d 次"%[receipt.runLevel,receipt.choicesMade],
        "CareerLevel":"%s Lv.%d"%[job.get("name",receipt.jobId),receipt.permanentLevelAfter]}
    var labels={}
    for key in expected:
        var node=panel.find_child(key,true,false)
        labels[key]=node.text if is_instance_valid(node) else null
    var names={}
    for item in client.catalog.get("nativeItems",[]): names[item.id]=item.name
    for item in client.adventure.get("equipment",[]): names[item.id]=item.name
    var loot=receipt.get("loot") if receipt.get("loot") is Dictionary else {}
    var expected_items=[]
    var displayed_items=[]
    for id in loot:
        expected_items.append("%s ×%d"%[names.get(id,TownMenu.loot_name(client.adventure,id)),loot[id]])
    var loot_list=panel.find_child("Loot",true,false)
    if is_instance_valid(loot_list):
        for label in loot_list.find_children("*","Label",true,false): displayed_items.append(label.text)
    expected_items.sort()
    displayed_items.sort()
    result["displayed"]=labels
    result["displayedItems"]=displayed_items
    result["expectedItems"]=expected_items
    result["authority"]=receipt.duplicate(true)
    var ability_ids=receipt.get("newlyEligibleDraftAbilities")
    if not ability_ids is Array: ability_ids=[]
    var new_abilities=panel.find_child("NewAbilities",true,false)
    var ability_icons=[]
    var icons_match=ability_ids.is_empty() and not is_instance_valid(new_abilities)
    if not ability_ids.is_empty() and is_instance_valid(new_abilities) and new_abilities.get_child_count()==ability_ids.size():
        icons_match=true
        for i in ability_ids.size():
            var ability_id=ability_ids[i]
            var child=new_abilities.get_child(i)
            var images=child.find_children("*","TextureRect",true,false)
            var expected_texture=client.presentation.icon(ability_id)
            var title=client.abilities.get(ability_id,{}).get("name",ability_id)
            var matches=images.size()==1 and images[0].texture!=null and expected_texture!=null
            if matches:
                matches=images[0].texture.get_image().get_data()==expected_texture.get_image().get_data() and child.tooltip_text.begins_with(title)
            ability_icons.append({"abilityId":ability_id,"name":title,"tooltip":child.tooltip_text,"matchesNativeIcon":matches})
            icons_match=icons_match and matches
    result["newAbilityIcons"]=ability_icons
    result["newAbilityIconsMatch"]=icons_match
    var before=panel.find_child("Outcome",true,false)
    if not is_instance_valid(before): return result
    var first_node_id=before.get_instance_id()
    await client._poll()
    await client.get_tree().create_timer(.32).timeout
    var after=panel.find_child("Outcome",true,false)
    result["pollKeptOriginalReceipt"]=panel.visible and is_instance_valid(after) and after.get_instance_id()==first_node_id
    result.passed=result.hiddenDuringRun and result.clickedSettle and result.receiptRunMatches and result.pollKeptOriginalReceipt and labels==expected and displayed_items==expected_items and icons_match
    return result

static func dismiss_then_poll(client: Node) -> bool:
    var panel=client.find_child("SettlementReceipt",true,false)
    if not is_instance_valid(panel) or not await TestInput.click(client,panel.find_child("Dismiss",true,false)): return false
    await client._poll()
    await client.get_tree().create_timer(.4).timeout
    return not panel.visible
