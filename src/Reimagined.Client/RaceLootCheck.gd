extends RefCounted

const Test=preload("ClientTestInput.gd")
const Gear=preload("GearRoom.gd")
const WALK=preload("ClientRunCheck.gd")
const DROPPED="field.nightwatch-band"
const QUEST_BOOTS="field.trail-boots"

func verify(client: Node,remote: Node,peer_id: String) -> Dictionary:
    var walk=WALK.new()
    var previous={}
    var selected={}
    var enemies={}
    var ready=false
    var deadline=Time.get_ticks_msec()+185000
    while Time.get_ticks_msec()<deadline:
        await client._poll()
        var run=client.state.character.get("run")
        if not run is Dictionary: break
        if str(run.phase).to_lower() in ["completed","failed"]:
            ready=str(run.phase).to_lower()=="completed"
            break
        var combat=client.state.combat
        for event in combat.events:
            if event.kind=="enemy-defeated": enemies[event.targetId]=true
        for id in [client.character_id,peer_id]:
            var motion=walk._avoid(combat,id)
            var owner=client.api if id==client.character_id else remote
            if motion!=previous.get(id,Vector2.ZERO):
                await owner.request("/api/command",{"requestId":owner.operation_id(),"characterId":id,"kind":"move","args":{"x":motion.x,"z":motion.y}})
                previous[id]=motion
            var progress=run
            if id==peer_id:
                var state=await remote.request("/api/state?characterId="+id)
                progress=state.get("character",{}).get("run",{})
            var offers=progress.get("offers") if progress is Dictionary else null
            if not offers is Dictionary or offers.id==selected.get(id) or offers.options.is_empty(): continue
            var option=offers.options[0]
            var args={"abilityId":option.abilityId,"offerId":offers.id}
            if option.get("replacementRequired",false): args.replacementAbilityId=option.replaceableAbilityIds[0]
            await owner.request("/api/command",{"requestId":owner.operation_id(),"characterId":id,"kind":"select","args":args})
            selected[id]=offers.id
        await client.get_tree().create_timer(.2).timeout
    var result={"cleared":ready,"enemyIds":enemies.keys(),"passed":false}
    if not ready or not await Test.click(client,client.settle_button):return result
    if client.duty_completion.shield.visible and not await Test.click(client,client.duty_completion.confirm):return result
    deadline=Time.get_ticks_msec()+8000
    while client.page!="town" and Time.get_ticks_msec()<deadline: await client.get_tree().process_frame
    var receipt=client.state.lastSettlement
    result.loot=receipt.loot
    if int(receipt.loot.get(DROPPED,0))!=1: return result
    var dismiss=client.settlement_receipt.find_child("Dismiss",true,false)
    if dismiss.is_visible_in_tree(): await Test.click(client,dismiss)
    if not await walk._visit(client,"quest"): return result
    var hand_in=client.panel.find_children("*","Button",true,false).filter(func(b):return b.text=="交付樣本")
    if hand_in.is_empty() or not await Test.click(client,hand_in[0]):return result
    deadline=Time.get_ticks_msec()+5000
    while QUEST_BOOTS not in client.state.character.career.ownedEquipment and Time.get_ticks_msec()<deadline:
        await client._poll()
        await client.get_tree().create_timer(.08).timeout
    result.questReward=QUEST_BOOTS in client.state.character.career.ownedEquipment
    if not await walk._visit(client,"gear"): return result
    for item in [DROPPED,QUEST_BOOTS]:
        for attempt in 5:
            if item in client.state.character.career.equipment.values(): break
            await client.get_tree().create_timer(.16).timeout
            var rooms=client.panel.find_children("*","VBoxContainer",true,false).filter(func(n):return n.get_script()==Gear)
            if rooms.is_empty(): continue
            var room=rooms[0]
            var index=-1
            for i in room.selection.item_count:
                if room.selection.get_item_metadata(i)==item:index=i
            if index<0 or not await Test.select_option(client,room.selection,index):continue
            var actions=room.details.find_children("*","Button",true,false).filter(func(b):return b.text=="裝備")
            if actions.is_empty() or not await Test.click(client,actions[0]): continue
            deadline=Time.get_ticks_msec()+1800
            while item not in client.state.character.career.equipment.values() and Time.get_ticks_msec()<deadline:
                await client._poll()
                await client.get_tree().create_timer(.08).timeout
        if item not in client.state.character.career.equipment.values():
            result.unselected=item
            result.note=client.status.text
            return result
    result.equipped=client.state.character.career.equipment.duplicate()
    result.nativeWorn=client.actors[client.character_id].get_meta("native_worn_items",{}).duplicate()
    result.passed=DROPPED in result.equipped.values() and QUEST_BOOTS in result.equipped.values() and "item.3770.d9" in result.nativeWorn.values()
    if DisplayServer.get_name()!="headless":
        await client.get_tree().create_timer(.2).timeout
        await RenderingServer.frame_post_draw
        client.get_viewport().get_texture().get_image().save_png(client.project_root.path_join("evidence/client/creation/identities/earned-equipment.png"))
    return result
