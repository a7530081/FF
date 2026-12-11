extends "check_combat_controls.gd"

var own=""
var other=""
var observed={}

func run() -> void:
    var url=OS.get_cmdline_user_args()[0].trim_prefix("--authority=")
    client=load("res://Main.tscn").instantiate()
    client.api.free()
    client.api=RecordedApi.new()
    root.add_child(client)
    client.automated_check=true
    client.api.base_url=url
    buddy=preload("res://Authority.gd").new()
    root.add_child(buddy)
    buddy.base_url=url
    output=client.project_root.path_join("evidence/client/controls")
    own=await create(client.api,"CNJ","青葉")
    other=await create(buddy,"MRD","海嵐")
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities:client.abilities[ability.id]=ability
    await client._choose_character(own)
    await client._command("field-enter",{"zoneId":148})
    await client._command("field-auto",{"enabled":false})
    await client._command("field-hunt",{"index":0,"buildId":"cnj.foundation"})
    var list=client.party_list
    if not check(client.page=="dungeon" and client.state.members.size()==1 and not list.visible,"solo hunting hides one-member list by default"):
        await finish();return
    await screenshot("party-list-default-solo")
    client.job_hud.tactics_button.pressed.emit()
    var setting=client.tactics_menu.hide_solo
    check(setting.is_visible_in_tree() and setting.button_pressed,"setting defaults to hidden while solo")
    setting.button_pressed=false
    client.tactics_menu.hide()
    await process_frame
    check(list.visible and list.rows.get_child_count()==1 and list.rows.get_child(0).get_meta("actor_id")==own,"solo visibility can be enabled")
    var prefs=ConfigFile.new()
    prefs.load(list.PREFS)
    check(prefs.get_value(own,"hide_solo",true)==false,"local character setting saved")
    await screenshot("party-list-solo")
    setting.button_pressed=true
    check(not list.visible,"restoring the default immediately hides the list")
    await client._command("autocast",{"enabled":true})
    var deadline=Time.get_ticks_msec()+22000
    while Time.get_ticks_msec()<deadline and client.state.character.run.phase!="completed":await process_frame
    if not check(client.state.character.run.phase=="completed","solo hunt completed"):await finish();return
    await client._command("settle")
    await client._command("field-leave")
    var leader=await remote("enter",{"buildId":"mrd.foundation"})
    if not check(leader.get("accepted",false),"other owner formed the duty party"):await finish();return
    await remote("autocast",{"enabled":false})
    await client._command("party-join",{"partyId":leader.state.partyId,"buildId":"cnj.foundation"})
    await client._command("autocast",{"enabled":false})
    if not await until(func():return list.visible and list.rows.get_child_count()==4,"joining restores four-party list"):await finish();return
    var order=[]
    for row in list.rows.get_children():order.append(str(row.get_meta("actor_id")))
    check(client.state.members[0].actorId==other and order[0]==own,"joining character is first even when server roster starts with the leader")
    check(order.has(other) and client.state.members.filter(func(m):return m.isAi).size()==2,"two real characters and two AI are displayed")
    var target=client.state.combat.enemies[0].id
    await client._command("target",{"targetId":target})
    var hp=actor_state(other).health
    var member=list.entries[other]
    check(member.icon.texture!=null and member.hp.host.texture!=null and member.hp.fill.texture!=null and int(member.hp.number.text)==hp,
        "native party gauge and job icon accompany authoritative HP")
    member.button.pressed.emit()
    check(client.party_target==other and list.focus_id==other and actor_state(own).targetId==target,"selecting ally preserves enemy target")
    var button=client.job_hud.manual_buttons.get("cnj.cure")
    if check(button!=null and not button.disabled,"Cure ready from the normal hotbar"):
        button.pressed.emit()
        await until(func():return commands("ability").size()>0 and commands("ability").back().get("accepted",false),"ally-directed Cure accepted")
        check(commands("ability").back().args.get("targetId")==other,"party row selects the actual Cure recipient")
    observed={"authorityFirst":client.state.members[0].name,"screenFirst":list.entries[order[0]].title.text,
        "members":order.map(func(id):return list.entries[id].title.text),"sourceHP":hp,"shownHP":int(member.hp.number.text),"healingRecipient":member.title.text}
    await screenshot("party-list-mixed")
    list.entries[own].button.pressed.emit()
    check(client.party_target.is_empty() and list.focus_id==own,"selecting own row restores self as the healing target")
    await finish()

func remote(kind:String,args:Dictionary) -> Dictionary:
    return await buddy.request("/api/command",{"kind":kind,"requestId":buddy.operation_id(),"characterId":other,"args":args})

func finish() -> void:
    var name="party-list-headless.json" if DisplayServer.get_name()=="headless" else "party-list.json"
    var result={"passed":issues.is_empty(),"checks":results,"issues":issues,"screenshots":shots,"observed":observed}
    FileAccess.open(output.path_join(name),FileAccess.WRITE).store_string(JSON.stringify(result,"  "))
    print("PARTY LIST ",JSON.stringify(issues))
    await release_client()
    quit(0 if issues.is_empty() else 1)
