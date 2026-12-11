extends "check_combat_controls.gd"

var frames={}
var own=""
var other=""

func remote(kind: String,args: Dictionary) -> Dictionary:
    return await buddy.request("/api/command",{"characterId":other,"requestId":buddy.operation_id(),"kind":kind,"args":args})

func capture_target(key: String) -> bool:
    var target=client.target_hud
    var enemy: Dictionary=target.current.duplicate(true)
    var receiver=target.subject_id
    if not receiver or enemy.is_empty(): return false
    var actor=actor_state(receiver)
    if actor.is_empty(): return false
    var real_name="碧舟" if receiver==other else "青潮" if receiver==own else ""
    if not check(real_name!="" and target.subject_name.text.contains(real_name),key+" actual character name"):return false
    check(target.selected_name.text==enemy.name and target.hp_value.text=="%d / %d" % [enemy.health,enemy.maxHealth],key+" actual enemy health")
    check(absf(target.subject_bar.fill.anchor_right-float(actor.health)/actor.maxHealth)<0.001,key+" actual ally health")
    check(receiver==(enemy.attackTargetId if enemy.get("attackTargetId")!=null else enemy.enmityTargetId),key+" locked cast target takes priority")
    frames[key]={"selected":enemy.id,"name":enemy.name,"hp":enemy.health,"maxHp":enemy.maxHealth,"enmityTarget":enemy.enmityTargetId,
        "attackTarget":enemy.get("attackTargetId"),"shown":receiver,"shownName":real_name,"shownHP":actor.health,"shownMaxHP":actor.maxHealth,
        "tick":client.state.combat.tick,"label":target.subject_role.text}
    await screenshot(key)
    return true

func run() -> void:
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.automated_check=true
    buddy=preload("res://Authority.gd").new()
    root.add_child(buddy)
    var url=OS.get_cmdline_user_args()[0].trim_prefix("--authority=")
    client.api.base_url=url
    buddy.base_url=url
    output=client.project_root+"/evidence/client/controls"
    DirAccess.make_dir_recursive_absolute(output)
    own=await create(client.api,"MRD","青潮")
    other=await create(buddy,"MRD","碧舟")
    client.character_id=own
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    await client._command("field-enter",{"zoneId":134})
    await client._command("field-auto",{"enabled":false})
    var target=client.target_hud
    var group: Dictionary=client.state.field.group.members[0]
    target.update_preview({"name":group.name})
    check(target.visible and target.selected_name.text==group.name and not target.hp_value.visible and not target.enemy_bar.host.visible,
        "name-only field preview hides unknown health")
    check(not target.right.visible and not target.chooser.visible and not target.windup.visible and target.current_id.is_empty(),
        "field preview never assigns a combat target or threat")
    target.update_preview({})
    check(not target.visible,"empty field selection hides preview")
    await remote("field-enter",{"zoneId":134})
    await remote("field-auto",{"enabled":false})
    await client._command("field-horde",{"buildId":"mrd.foundation"})
    if not check(client.state.get("combat") is Dictionary,"opened horde from real local field"): finish();return
    var joined=await remote("party-join",{"partyId":client.state.partyId,"buildId":"mrd.foundation"})
    if not check(joined.get("accepted",false),"two independent players joined"): finish();return
    await until(func():return actor_state(other).has("id"),"other owner present in live combat")
    var enemies=client.state.combat.enemies
    check(target.art.size()==13,"loaded original target and enemy list ULD regions")
    check(target.visible and target.chooser.is_visible_in_tree() and not target.popup.visible and enemies.size()>=3,
        "horde starts with collapsed list")
    target.chooser.pressed.emit()
    var chosen=enemies[1].id
    var row=client.encounter_view.buttons[chosen]
    if not check(row.is_visible_in_tree(),"enemy can be selected from disclosure"): finish();return
    await screenshot("horde-enemy-list")
    row.pressed.emit()
    await until(func():return target.current_id==chosen and not target.popup.visible,"authoritative list selection and collapse")
    var deadline=Time.get_ticks_msec()+19000
    var directed=false
    while Time.get_ticks_msec()<deadline and frames.size()<4:
        await process_frame
        var combat=client.state.get("combat")
        if not combat is Dictionary: break
        for enemy in combat.enemies:
            if not enemy.get("enmityTargetId") or int(enemy.health)<=0: continue
            var attack=enemy.get("attackTargetId")
            var receiv=attack if attack!=null else enemy.enmityTargetId
            if receiv not in [own,other]: continue
            var key="horde-attacking" if attack!=null else "horde-target-self" if receiv==own else "horde-target-ally"
            if frames.has(key) and enemy.health<enemy.maxHealth and not frames.has("horde-damaged"): key="horde-damaged"
            if frames.has("horde-target-self") and frames.has("horde-target-ally") and not directed:
                directed=true
                await remote("target",{"targetId":enemy.id})
                await remote("autocast",{"enabled":true})
            if frames.has(key): continue
            if target.current_id!=enemy.id:
                await client._command("target",{"targetId":enemy.id})
            if target.current_id!=enemy.id or target.subject_id!=receiv: continue
            if key!="horde-damaged" and (key=="horde-attacking")!=(target.current.get("attackTargetId")!=null): continue
            if key=="horde-damaged" and target.current.health>=target.current.maxHealth: continue
            await capture_target(key)
            break
    check(frames.has("horde-attacking"),"showed telegraphed attack target")
    check(frames.has("horde-target-self") and frames.has("horde-target-ally"),"both distinct threats observed")
    check(frames.has("horde-damaged"),"selected health changed after real damage")
    finish()

func finish() -> void:
    var report={"passed":issues.is_empty(),"checks":results,"issues":issues,"screenshots":shots,"observations":frames}
    var filename="target-hud-headless.json" if DisplayServer.get_name()=="headless" else "target-hud.json"
    FileAccess.open(output.path_join(filename),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("TARGET HUD ",JSON.stringify(issues))
    await release_client()
    quit(0 if issues.is_empty() else 1)
