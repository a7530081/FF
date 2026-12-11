extends "check_target_hud.gd"

const ENEMY="coeurl-nine-tails-1"
var peers=[]
var ids=[]

func command(peer,actor: String,kind: String,args: Dictionary) -> Dictionary:
    return await peer.request("/api/command",{"characterId":actor,"requestId":peer.operation_id(),"kind":kind,"args":args})

func hit(peer,actor: String,ability: String) -> bool:
    var result=await command(peer,actor,"ability",{"abilityId":ability,"targetId":ENEMY})
    if not result.get("accepted",false):
        issues.append("Ability "+ability+" rejected: "+str(result.get("reason")))
        return false
    await create_timer(2.65).timeout
    await client._poll()
    return true

func capture_symbol(key: String) -> bool:
    var target=client.target_hud
    var row=client.encounter_view.buttons.get(ENEMY)
    if not check(row!=null and row.icon!=null and row.icon==target.art[key],key+" displayed on enemy row"): return false
    var enemy: Dictionary=target.current
    var other_snapshot=await buddy.request("/api/state?characterId="+other)
    var from_other=other_snapshot.combat.enemies.filter(func(e):return e.id==ENEMY)[0]
    check(target._personal_threat(from_other,other)!=key,key+" belongs to the viewer")
    frames[key]={"tick":client.state.combat.tick,"enemy":enemy.name,"enemyHP":enemy.health,"playerEnmity":enemy.enmityByActor[own],
        "otherEnmity":enemy.enmityByActor[other],"leader":enemy.enmityTargetId,"viewer":own,"other":other,
        "playerIcon":key,"otherIcon":target._personal_threat(from_other,other),"tooltip":row.tooltip_text}
    if not target.popup.visible: target.chooser.pressed.emit()
    await process_frame
    var rect=row.get_global_rect()
    frames[key]["rowRect"]=[rect.position.x,rect.position.y,rect.size.x,rect.size.y]
    await screenshot("enmity-"+key.trim_prefix("threat-"))
    return true

func run() -> void:
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.automated_check=true
    var url=OS.get_cmdline_user_args()[0].trim_prefix("--authority=")
    client.api.base_url=url
    peers.append(client.api)
    for i in 3:
        var peer=preload("res://Authority.gd").new()
        root.add_child(peer)
        peer.base_url=url
        peers.append(peer)
    buddy=peers[1]
    output=client.project_root+"/evidence/client/controls"
    DirAccess.make_dir_recursive_absolute(output)
    var names=["青潮","碧舟","蒼空","赤砂"]
    for i in peers.size():
        var id=await create(peers[i],"MRD",names[i])
        ids.append(id)
        await command(peers[i],id,"field-enter",{"zoneId":134})
        await command(peers[i],id,"field-auto",{"enabled":false})
        await command(peers[i],id,"field-leave",{})
    own=ids[0]
    other=ids[1]
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    var entered=await command(client.api,own,"enter",{"buildId":"mrd.foundation"})
    if not check(entered.get("accepted",false),"entered dungeon by normal route"): finish();return
    for i in range(1,4):
        var joined=await command(peers[i],ids[i],"party-join",{"partyId":entered.state.partyId,"buildId":"mrd.foundation"})
        if not check(joined.get("accepted",false),"independent owner joined "+str(i)): finish();return
    client.character_id=own
    await client._command("target",{"targetId":ENEMY})
    var target=client.target_hud
    check(target._personal_threat({"enmityTargetId":own},own)=="","absent authority data suppresses symbol")
    check(target._personal_threat(target.current,"absent")=="","absent actor suppresses symbol")
    var deadline=Time.get_ticks_msec()+6000
    var distance=10.0
    while distance>2.5 and Time.get_ticks_msec()<deadline:
        var p=actor_state(own).position
        var e=target.current.position
        var delta_pos=Vector2(e.x-p.x,e.z-p.z)
        distance=delta_pos.length()
        var dir=delta_pos.normalized()
        await client._command("move",{"x":dir.x,"z":dir.y})
        await create_timer(.08).timeout
    await client._command("move",{"x":0,"z":0})
    if not check(distance<=2.5,"player moved into melee range"): finish();return
    # Two equal throws set the other tank's enmity; the viewer uses original
    # Tomahawk (450 relative threat), Heavy Swing (240) and Tomahawk (450).
    for i in 2:
        if not await hit(buddy,other,"mrd.tomahawk"): finish();return
    if not await capture_symbol("threat-low"): finish();return
    for step in [["mrd.tomahawk","threat-rising"],["mrd.heavy_swing","threat-high"],["mrd.tomahawk","threat-self"]]:
        if not await hit(client.api,own,step[0]) or not await capture_symbol(step[1]): finish();return
    finish()

func finish() -> void:
    var report={"passed":issues.is_empty(),"checks":results,"issues":issues,"screenshots":shots,"observations":frames}
    var file="enmity-list-headless.json" if DisplayServer.get_name()=="headless" else "enmity-list.json"
    FileAccess.open(output.path_join(file),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("ENMITY LIST ",JSON.stringify(issues))
    if peers.size()==4:
        peers[2].queue_free()
        peers[3].queue_free()
    await release_client()
    quit(0 if issues.is_empty() else 1)
