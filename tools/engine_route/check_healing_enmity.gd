extends "check_enmity_list.gd"

var chosen_enemy: String=""

func live_enemies(snapshot: Dictionary) -> Array:
    return snapshot.combat.enemies.filter(func(e):return e.health>0 and e.get("enmityByActor") is Dictionary)

func threat_table(snapshot: Dictionary) -> Dictionary:
    var table={}
    for enemy in live_enemies(snapshot):
        table[enemy.id]={"healer":enemy.enmityByActor[own],"leader":enemy.enmityTargetId,"lockedAttack":enemy.attackTargetId,
            "amounts":enemy.enmityByActor.duplicate(),"health":enemy.health}
    return table

func field_heal(recipient: String) -> Dictionary:
    var previous_sequence=0
    for event in client.state.combat.events: previous_sequence=maxi(previous_sequence,int(event.sequence))
    var accepted=await command(client.api,own,"ability",{"abilityId":"cnj.cure","targetId":recipient})
    if not check(accepted.get("accepted",false),"authority accepted Cure on "+recipient): return {}
    var deadline=Time.get_ticks_msec()+4700
    while Time.get_ticks_msec()<deadline:
        await client._poll()
        for event in client.state.combat.events:
            if event.sequence>previous_sequence and event.kind=="healed" and event.actorId==own and event.targetId==recipient and event.abilityId=="cnj.cure":
                return event.duplicate(true)
        await create_timer(.08).timeout
    check(false,"observed source 120 Cure resolve")
    return {}

func hud_state() -> Dictionary:
    var hud=client.target_hud
    var row=client.encounter_view.buttons[chosen_enemy]
    var icon=""
    for key in ["threat-low","threat-rising","threat-high","threat-self"]:
        if row.icon==hud.art[key]: icon=key
    return {"tick":client.state.combat.tick,"selected":hud.current_id,"enemy":hud.selected_name.text,"enemyHP":hud.hp_value.text,
        "rowIcon":icon,"tooltip":row.tooltip_text,"who":hud.subject_id,"shown":hud.subject_name.text,"role":hud.subject_role.text}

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
    output=client.project_root+"/evidence/client/healing"
    DirAccess.make_dir_recursive_absolute(output)
    var names=["青葉","秋樹","春草","夏苗"]
    for i in peers.size():
        var id=await create(peers[i],"CNJ",names[i])
        ids.append(id)
        await command(peers[i],id,"field-enter",{"zoneId":148})
        await command(peers[i],id,"field-auto",{"enabled":false})
    own=ids[0]
    other=ids[1]
    client.character_id=own
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for spell in client.catalog.abilities: client.abilities[spell.id]=spell
    await client._command("field-horde",{"buildId":"cnj.foundation"})
    if not check(client.state.get("combat") is Dictionary,"entered Black Shroud horde"): await finish();return
    for i in range(1,4):
        var joined=await command(peers[i],ids[i],"party-join",{"partyId":client.state.partyId,"buildId":"cnj.foundation"})
        if not check(joined.get("accepted",false),"real party owner joined "+str(i)): await finish();return
    await client._poll()
    check(client.state.members.all(func(m):return not m.isAi) and client.state.combat.actors.all(func(a):return not a.autoCast),
        "four independent owners with automatic skills disabled")
    # Stand clear of the other three so the first cast can land as pure overheal.
    for i in 4:
        await client._command("move",{"x":0,"z":1})
        await create_timer(.16).timeout
    await client._command("move",{"x":0,"z":0})
    var zero_before=threat_table(client.state)
    check(actor_state(own).health==actor_state(own).maxHealth,"healer at full health before overheal")
    var overheal=await field_heal(own)
    if overheal.is_empty(): await finish();return
    var zero_after=threat_table(client.state)
    check(overheal.amount==0 and overheal.sourceActionId==120,"overheal event reports zero actual healing")
    for enemy_id in zero_before:
        check(zero_before[enemy_id].healer==zero_after[enemy_id].healer,"overheal adds no threat to "+str(enemy_id))
    frames["overheal"]={"event":overheal,"before":zero_before,"after":zero_after}
    var patient: Dictionary={}
    var deadline=Time.get_ticks_msec()+13000
    while patient.is_empty() and Time.get_ticks_msec()<deadline:
        await client._poll()
        for actor in client.state.combat.actors:
            if actor.id!=own and actor.health>0 and actor.health<actor.maxHealth:
                patient=actor.duplicate(true)
                break
        if patient.is_empty(): await create_timer(.09).timeout
    if not check(not patient.is_empty(),"another owner injured naturally by a real attack"): await finish();return
    var candidates=live_enemies(client.state).filter(func(e):return e.enmityTargetId!=own)
    if not check(candidates.size()>0,"found a living enemy targeting someone other than the healer"): await finish();return
    chosen_enemy=candidates[0].id
    await client._command("target",{"targetId":chosen_enemy})
    var hud=client.target_hud
    if not hud.popup.visible: hud.chooser.pressed.emit()
    await process_frame
    await screenshot("cure-enmity-before")
    var before=threat_table(client.state)
    var before_hud=hud_state()
    check(before_hud.selected==chosen_enemy and before_hud.rowIcon=="threat-low","before heal selected enemy showed healer's low threat symbol")
    check(before_hud.who!=own,"before heal target info named a different player")
    var restored=await field_heal(patient.id)
    if restored.is_empty(): await finish();return
    var after=threat_table(client.state)
    check(restored.amount>0 and restored.sourceActionId==120,"Cure restored missing HP to injured teammate")
    check(after.size()==3,"three living and threatening enemies")
    var share=float(restored.amount)*.5/after.size()
    for enemy_id in after:
        check(is_equal_approx(after[enemy_id].healer-before[enemy_id].healer,share),"half effective healing shared on "+str(enemy_id))
        check(after[enemy_id].leader==own,"healer became enmity leader on "+str(enemy_id))
        for actor_id in ids:
            if actor_id!=own:
                check(after[enemy_id].amounts[actor_id]==before[enemy_id].amounts[actor_id],"other actor threat unchanged on "+str(enemy_id)+" for "+str(actor_id))
    var seen_by_patient=await peers[ids.find(patient.id)].request("/api/state?characterId="+str(patient.id))
    var same=threat_table(seen_by_patient)
    check(same.keys()==after.keys() and same.keys().all(func(id):return same[id].amounts==after[id].amounts),"independent recipient sees identical per-enemy threat tables")
    var landed=hud_state()
    var authority=client.target_hud.current
    var expected=authority.attackTargetId if authority.attackTargetId!=null else authority.enmityTargetId
    check(landed.who==expected,"landing HUD respects pre-existing attack lock")
    await until(func():return hud.current_id==chosen_enemy and hud.subject_id==own,"target info switched to healer once previous attack lock released")
    var final_hud=hud_state()
    check(final_hud.rowIcon=="threat-self" and final_hud.shown.contains(names[0]),"enemy row and target information show healer at highest threat")
    if not hud.popup.visible: hud.chooser.pressed.emit()
    await process_frame
    await screenshot("cure-enmity-after")
    frames["effective"]={"healer":own,"patient":patient.id,"patientHPBefore":patient.health,"patientMaxHP":patient.maxHealth,
        "event":restored,"expectedPerOpponent":share,"before":before,"after":after,"hudBefore":before_hud,"hudAtHealing":landed,"hudAfter":final_hud}
    await finish()

func finish() -> void:
    var report={"passed":issues.is_empty(),"checks":results,"issues":issues,"screenshots":shots,"observations":frames}
    var name="cure-enmity-headless.json" if DisplayServer.get_name()=="headless" else "cure-enmity.json"
    FileAccess.open(output.path_join(name),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("CURE ENMITY ",JSON.stringify(issues))
    if peers.size()==4:
        peers[2].queue_free()
        peers[3].queue_free()
    await release_client()
    quit(0 if issues.is_empty() else 1)
