extends "check_combat_controls.gd"

const STEP="thm.aetherial_manipulation"
var snapshots=[]
var enemy=""
var own=""
var other=""
var observers=[]

func peer_command(peer,id: String,kind: String,args: Dictionary) -> Dictionary:
    return await peer.request("/api/command",{"requestId":peer.operation_id(),"characterId":id,"kind":kind,"args":args})

func buddy_command(kind: String,args: Dictionary) -> Dictionary:
    return await peer_command(buddy,other,kind,args)

func report() -> void:
    var name="aetherial-step" if DisplayServer.get_name()!="headless" else "aetherial-step-headless"
    var result={"passed":issues.is_empty(),"checks":results,"issues":issues,"actions":snapshots,"screenshots":shots,
        "fixture":"Isolated level-50 BLM career. Run entry, ability grants, companion selection, movement and cooldowns use the real authority."}
    FileAccess.open(output.path_join(name+".json"),FileAccess.WRITE).store_string(JSON.stringify(result,"  "))
    print("AETHERIAL STEP ",JSON.stringify(issues))
    for peer in observers:peer.queue_free()
    await release_client()
    quit(0 if issues.is_empty() else 1)

func pos(id: String) -> Vector2:
    var point=actor_state(id).position
    return Vector2(point.x,point.z)

func checked_jump(button: Button,source: String) -> bool:
    var enemies=client.state.combat.enemies.filter(func(e):return e.health>0)
    if not check(not enemies.is_empty(),source+" living enemy available"):return false
    enemies.sort_custom(func(a,b):return a.health>b.health)
    enemy=enemies[0].id
    await client._command("target",{"targetId":enemy})
    var before=pos(own)
    var destination=pos(other)
    if not check(before.distance_to(destination)>0.3,source+" started at a different position"):return false
    var count=commands("ability").size()
    button.pressed.emit()
    if not await until(func():return commands("ability").size()>count and commands("ability").back().has("accepted"),source+" HTTP completed"):return false
    await client._poll()
    var command=commands("ability").back()
    if not check(command.accepted and command.args.get("targetId")==other,source+" accepted for the chosen party member"):return false
    var actor=actor_state(own)
    var recast=actor.skillRecasts[STEP]
    check(int(recast.readyAt)-int(recast.startedAt)==600,source+" ten second independent cooldown")
    var events=client.state.combat.events.filter(func(e):return e.get("actorId")==own and e.get("abilityId")==STEP and e.get("targetId")==other)
    check(not events.is_empty() and int(events.back().sourceActionId)==155,source+" original Action 155 event")
    check(pos(own).distance_to(destination)<0.02 and actor.targetId==enemy,source+" arrived and retained the enemy target")
    snapshots.append({"source":source,"origin":[before.x,before.y],"destination":[destination.x,destination.y],
        "after":[actor.position.x,actor.position.z],"recast":recast,"sourceActionId":155})
    return issues.is_empty()

func run() -> void:
    var fixture=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    client.api.free()
    client.api=RecordedApi.new()
    root.add_child(client)
    client.automated_check=true
    buddy=preload("res://Authority.gd").new()
    root.add_child(buddy)
    client.api.base_url=fixture.url
    client.api.token=fixture.token
    buddy.base_url=fixture.url
    own=fixture.id
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    output=client.project_root.path_join("evidence/client/controls")
    DirAccess.make_dir_recursive_absolute(output)
    other=await create(buddy,"THM","移步隊友")
    var peer_ids=[]
    for nickname in ["坦克隊友","治療隊友"]:
        var peer=preload("res://Authority.gd").new()
        root.add_child(peer)
        peer.base_url=fixture.url
        observers.append(peer)
        peer_ids.append(await create(peer,"THM",nickname))
    var entry=await peer_command(client.api,own,"enter",{"buildId":"blm.astral_artillery"})
    var party=entry.state.partyId
    await peer_command(client.api,own,"autocast",{"enabled":false})
    var joined=await buddy_command("party-join",{"partyId":party,"buildId":"thm.foundation"})
    if not check(joined.get("accepted",false),"second owner joined"):await report();return
    await buddy_command("autocast",{"enabled":false})
    for i in observers.size():
        var joined_peer=await peer_command(observers[i],peer_ids[i],"party-join",{"partyId":party,"buildId":"thm.foundation"})
        if not check(joined_peer.get("accepted",false),"human observer "+str(i)+" joined"):await report();return
        await peer_command(observers[i],peer_ids[i],"autocast",{"enabled":false})
    client.character_id=own
    await client._poll()
    if not check(client.page=="dungeon" and actor_state(own).get("abilities",{}).has(STEP),"entry granted level-50 Black Mage action"):await report();return
    for e in client.state.combat.enemies:
        if e.health>0: enemy=e.id;break
    await client._command("target",{"targetId":enemy})
    var hotbar=client.job_hud.manual_buttons.get(STEP)
    if not check(hotbar!=null and not hotbar.disabled,"native hotbar icon ready"):await report();return
    hotbar.pressed.emit()
    check(commands("ability").is_empty() and client.tactics_menu.visible,"unconfigured hotbar opens party picker without sending an invalid cast")
    var picker=client.tactics_menu.find_child("PartyRecipient",true,false)
    if not check(picker!=null and not picker.disabled,"living ally picker visible to black mage"):await report();return
    var names=[]
    for i in picker.item_count: names.append(picker.get_item_metadata(i))
    check(not names.has(own) and names.has(other),"self excluded and named teammate selectable")
    var index=names.find(other)
    if index<0:await report();return
    picker.select(index)
    picker.item_selected.emit(index)
    await screenshot("aetherial-step-party")
    var tactical_button=client.tactics_menu.find_child("Use_thm_aetherial_manipulation",true,false)
    if not check(tactical_button!=null and not tactical_button.disabled,"tactical action enabled for selected ally"):await report();return
    if not await checked_jump(tactical_button,"tactical panel"):await report();return
    await client._command("ability",{"abilityId":STEP,"targetId":other})
    check(client.status.text=="cooldown","immediate repeat rejected")
    await buddy_command("move",{"x":1,"z":0})
    await create_timer(.42).timeout
    await buddy_command("move",{"x":0,"z":0})
    client.tactics_menu.hide()
    var cooldown_end=int(actor_state(own).abilityCooldowns[STEP])
    var until_time=Time.get_ticks_msec()+13000
    while int(client.state.combat.tick)<cooldown_end and Time.get_ticks_msec()<until_time:await process_frame
    if not check(int(client.state.combat.tick)>=cooldown_end,"personal cooldown elapsed"):await report();return
    await checked_jump(client.job_hud.manual_buttons[STEP],"hotbar")
    await report()

