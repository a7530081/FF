extends RefCounted

const InputCheck=preload("ClientTestInput.gd")
var failures:Array[String]=[]
var output:String
var phases={}
var capture_pending={}

func check(ok: bool,message: String) -> void:
    if not ok: failures.append(message)

func shot(client: Node,name: String) -> void:
    if DisplayServer.get_name()=="headless": return
    await RenderingServer.frame_post_draw
    check(client.get_viewport().get_texture().get_image().save_png(output.path_join(name+".png"))==OK,"Screenshot "+name)

func material_state(actor: Node) -> Dictionary:
    return {"face":actor.get_meta("appearance_face",0),"hair":actor.get_meta("appearance_hair",0),
        "colors":actor.get_meta("native_color_channels",{}),"weapon":actor.get_meta("display_weapon",""),
        "bow":actor.get_meta("native_asset_manifest",{}).get("appearance_items",{}).get("main_hand",0)}

func on_phase(client: Node,skill: String,phase: String,id: String) -> void:
    if id!=client.character_id or skill!="heavy_shot" or phases.has(phase): return
    phases[phase]=true
    capture_pending[phase]=true
    await shot(client,"heavy-shot-"+phase)
    capture_pending.erase(phase)

func execute(client: Node) -> void:
    output=client.project_root.path_join("evidence/client/archer")
    DirAccess.make_dir_recursive_absolute(output)
    await client._show_characters()
    var open=client.panel.find_children("*","Button",true,false).filter(func(b):return b.text=="建立角色")
    if open.is_empty() or not await InputCheck.click(client,open[0]):
        client.get_tree().quit(1)
        return
    var jobs=client.panel.get_node("StarterJob")
    var row=-1
    for i in jobs.item_count:
        if jobs.get_item_metadata(i)=="ARC": row=i
    check(await InputCheck.select_option(client,jobs,row),"Select Archer")
    check("格里達尼亞" in client.panel.get_node("OriginPreview").text,"Gridania preview")
    check(client.presentation.icon("arc.heavy_shot")!=null,"Source icon")
    var trigger=client.panel.get_node("CustomizeAppearance")
    check(await InputCheck.click(client,trigger),"Open appearance control")
    var looks=client.appearance_panel
    var expected={}
    var choices={"faceId":7,"hairId":4,"skinTone":30,"hairColor":61,"eyeColor":68,"hairHighlightColor":18}
    for i in looks.group.item_count:
        var key=str(looks.group.get_item_metadata(i))
        if not choices.has(key): continue
        check(await InputCheck.select_option(client,looks.group,i),"Choose "+key)
        var choice=choices[key]
        var button=looks.grid.get_node("%s_%d"%[key,choice])
        looks.scroll.ensure_control_visible(button)
        await client.get_tree().process_frame
        check(await InputCheck.click(client,button),"Pick "+key)
        var wanted=choice if key in ["faceId","hairId"] else client.Colors.highlights[choice-1].color if key=="hairHighlightColor" else client.Colors.swatches(looks.values)[key][choice-1].color
        expected[key]=wanted
        check(looks.values[key]==wanted,"Applied "+key)
    var preview=material_state(client.actors.preview)
    await shot(client,"appearance-closeup")
    check(await InputCheck.click(client,looks.find_child("ConfirmAppearance",true,false)),"Close appearance")
    await InputCheck.type_name(client,client.panel.get_node("CharacterName"),"Archery")
    check(await InputCheck.click(client,client.panel.get_node("CreateCharacter")),"Create form")
    var limit=Time.get_ticks_msec()+18000
    while client.page!="town" and Time.get_ticks_msec()<limit: await client.get_tree().process_frame
    if client.page!="town":
        failures.append("Town entry "+client.status.text)
        write({"expected":expected,"preview":preview})
        client.get_tree().quit(1)
        return
    var id=client.character_id
    var stored: Dictionary=client.state.character.career.appearance.duplicate()
    var town=material_state(client.actors[id])
    check(client.town.origin_town_id=="gridania","City state")
    check(client.state.character.career.equipment.weapon=="item.1889","Starter bow")
    await shot(client,"gridania")
    await client._show_characters()
    var selected=client.panel.find_children("*","Button",true,false).filter(func(b):return b.text.begins_with("Archery"))
    check(not selected.is_empty() and await InputCheck.click(client,selected[0]),"Reselect")
    limit=Time.get_ticks_msec()+12000
    while client.page!="town" and Time.get_ticks_msec()<limit: await client.get_tree().process_frame
    var reselected=material_state(client.actors[id])
    for key in expected: check(stored.get(key)==expected[key],"Persist "+key)
    for sample in [preview,town,reselected]:
        check(int(sample.face)==7 and int(sample.hair)==4 and int(sample.bow)==1889,"Native shapes/weapon "+str(sample))
        for key in ["skinTone","hairColor","eyeColor"]:
            check(sample.colors.get(key)==expected[key],"Native material "+key+" "+str(sample.colors))
    var capture=func(s,p,a): on_phase(client,s,p,a)
    client.spell_effects.phase_visible.connect(capture)
    await client._command("enter",{"buildId":"arc.foundation"})
    limit=Time.get_ticks_msec()+18000
    var damage=0
    var motion=false
    while Time.get_ticks_msec()<limit and client.state.location=="dungeon":
        await client._poll()
        var player: AnimationPlayer=client.actors[id].get_node(client.actors[id].get_meta("animation_player_path"))
        var original=client.actors[id].get_meta("native_asset_manifest").action_sequences["97"][0]
        if player.current_animation==original.clip and str(original.clip).ends_with("cbbp_u_ws_s09"): motion=true
        for event in client.state.combat.events:
            if event.actorId==id and event.kind=="damage" and int(event.get("sourceActionId",0))==97: damage=maxi(damage,int(event.amount))
        if damage>0 and phases.size()>=3 and capture_pending.is_empty(): break
        await client.get_tree().create_timer(.07).timeout
    client.spell_effects.phase_visible.disconnect(capture)
    check(damage>0 and phases.has("flight") and phases.has("impact") and phases.has("release"),"Visible shot and native arrow "+str(phases))
    check(motion,"Original shot PAP")
    var replay=await preload("ArcherAbilityReplay.gd").new().verify(client,output)
    check(replay.get("passed",false),"Level-six authority action replay "+str(replay))
    write({"expected":expected,"stored":stored,"preview":preview,"firstTown":town,"reselected":reselected,"damage":damage,"originalShotMotion":motion,"phases":phases,"recordedAbilityPlayback":replay})
    client.get_tree().quit(0 if failures.is_empty() else 1)

func write(record: Dictionary) -> void:
    record.passed=failures.is_empty()
    record.failures=failures
    FileAccess.open(output.path_join("entry.json"),FileAccess.WRITE).store_string(JSON.stringify(record,"  "))
    print("ARCHER CREATION ",JSON.stringify(record))
