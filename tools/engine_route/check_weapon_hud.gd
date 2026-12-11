extends SceneTree

const Test=preload("res://ClientTestInput.gd")
const Walk=preload("res://ClientRunCheck.gd")
const Gear=preload("res://GearRoom.gd")
const Authority=preload("res://Authority.gd")
const ABILITY="arc.heavy_shot"
const BOW="item.1889"
const CANE="starter.cnj.cane"
var client: Node
var output: String
var failures: Array[String]=[]
var report={}

func _initialize() -> void: call_deferred("verify")

func check(ok: bool,detail: String) -> void:
    if not ok: failures.append(detail)

func screenshot(file: String) -> void:
    if DisplayServer.get_name()=="headless": return
    await RenderingServer.frame_post_draw
    check(root.get_texture().get_image().save_png(output.path_join(file+".png"))==OK,file)

func actor(state: Dictionary) -> Dictionary:
    for person in state.combat.actors:
        if person.id==client.character_id: return person
    return {}

func combat_costs(person: Dictionary) -> Dictionary:
    return {"mana":person.mana,"nextCastAt":person.nextCastAt,"skillRecasts":person.skillRecasts,
        "abilityCooldowns":person.abilityCooldowns,"cast":person.cast}

func own_actions() -> Array:
    return client.state.combat.events.filter(func(e):return e.actorId==client.character_id and e.kind in ["cast-started","cast-completed"])

func equip(key: String) -> bool:
    if not await Walk.new()._visit(client,"gear"): return false
    for attempt in 4:
        var rooms=client.panel.find_children("*","VBoxContainer",true,false).filter(func(n):return n.get_script()==Gear)
        if rooms.is_empty(): return false
        var room=rooms[0]
        var i=-1
        for index in room.selection.item_count:
            if room.selection.get_item_metadata(index)==key:i=index
        if not await Test.select_option(client,room.selection,i):continue
        var buttons=room.details.find_children("*","Button",true,false).filter(func(b):return b.text=="裝備")
        if buttons.is_empty():continue
        if key==CANE:
            check(room.details.find_children("*","Label",true,false).any(func(n):return "暫停" in n.text),"Foreign weapon gear warning")
        if not await Test.click(client,buttons[0]):continue
        var until=Time.get_ticks_msec()+2200
        while client.state.character.career.equipment.weapon!=key and Time.get_ticks_msec()<until:
            await create_timer(.07).timeout
        if client.state.character.career.equipment.weapon==key: return true
    return false

func offer(run: Dictionary) -> void:
    var draft=run.get("offers")
    if not draft is Dictionary or draft.options.is_empty(): return
    var option=draft.options[0]
    var args={"offerId":draft.id,"abilityId":option.abilityId}
    if option.get("replacementRequired",false):args.replacementAbilityId=option.replaceableAbilityIds[0]
    await client._command("select",args)

func toggle(expected: bool) -> bool:
    if not await Test.click(client,client.auto_button):return false
    var until=Time.get_ticks_msec()+2000
    while (client.auto_request_pending or client._auto_enabled()!=expected) and Time.get_ticks_msec()<until: await process_frame
    return not client.auto_request_pending and client._auto_enabled()==expected

func verify() -> void:
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    var setup=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client.automated_check=true
    client.api.base_url=setup.url
    client.api.token=setup.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities:client.abilities[ability.id]=ability
    await client._choose_character(setup.character)
    output=client.project_root.path_join("evidence/client/weapon-requirement")
    DirAccess.make_dir_recursive_absolute(output)
    if not await equip(CANE):
        check(false,"Cane could not be equipped in the town gear UI: "+client.status.text)
        finish();return
    await client._command("enter",{"buildId":"arc.foundation"})
    var player=actor(client.state)
    var hud=client.job_hud
    check(player.get("jobWeaponReady")==false and hud.weapon_hint.is_visible_in_tree(),"Weapon mismatch was not shown")
    check(client.actors[client.character_id].get_meta("display_weapon")==CANE,"Native cane rig missing")
    check(hud.weapon_hint.text.contains("弓術士"),"Wrong warning job")
    check(player.autoCast and "等待" in hud.auto_button.tooltip_text,"AUTO preference did not show waiting")
    var target=client.state.combat.enemies[0].id
    await client._command("target",{"targetId":target})
    check(actor(client.state).targetId==target,"Target selection allowed")
    await create_timer(.65).timeout
    await screenshot("auto-waiting")
    await create_timer(1.1).timeout
    check(own_actions().is_empty(),"Auto cast with a mismatched weapon")
    check(await toggle(false),"AUTO off with wrong weapon")
    check(hud.manual_buttons[ABILITY].disabled,"Manual icon allowed wrong weapon")
    check(await Test.click(client,hud.tactics_button),"Open tactics")
    var tactic=client.tactical.find_child("Use_arc_heavy_shot",true,false)
    check(tactic!=null and tactic.disabled and tactic.tooltip_text==Authority.WEAPON_MISMATCH,"Tactical button state")
    await screenshot("manual-disabled")
    client.tactics_menu.hide()
    var args={"abilityId":ABILITY,"targetId":client.state.combat.enemies[0].id}
    var before=combat_costs(actor(client.state)).duplicate(true)
    var response=await client.api.request("/api/command",{"requestId":client.api.operation_id(),"characterId":client.character_id,"kind":"ability","args":args})
    var after=combat_costs(actor(response.state))
    check(not response.accepted and response.reason=="weapon-job-mismatch" and after==before,"HTTP rejection/costs")
    await client._command("ability",args)
    check(client.status.text==Authority.WEAPON_MISMATCH,"Chinese denial message")
    report.denied={"before":before,"after":after,"reason":response.reason,"message":client.status.text,"job":player.jobId,
        "mainHand":client.state.character.career.equipment.weapon,"shownNativeRig":client.actors[client.character_id].get_meta("display_weapon")}
    await client._command("jump")
    check(actor(client.state).jump is Dictionary,"Jump allowed")
    var start=actor(client.state).position.duplicate()
    await client._command("move",{"x":1,"z":0})
    await create_timer(.22).timeout
    await client._command("move",{"x":0,"z":0})
    check(actor(client.state).position!=start,"Move allowed")
    check(await toggle(true),"AUTO on while blocked")
    var until=Time.get_ticks_msec()+175000
    while Time.get_ticks_msec()<until:
        var run=client.state.character.run
        if str(run.phase).to_lower() in ["failed","completed"]:break
        check(own_actions().is_empty(),"Unexpected player action during AUTO")
        await offer(run)
        await create_timer(.18).timeout
    check(str(client.state.character.run.phase).to_lower() in ["failed","completed"],"Duty settlement timed out")
    await client._command("settle")
    if client.page!="town": check(false,"No return to town");finish();return
    var dismiss=client.settlement_receipt.find_child("Dismiss",true,false)
    if dismiss.is_visible_in_tree():await Test.click(client,dismiss)
    if not await equip(BOW):check(false,"Could not restore bow via town gear UI");finish();return
    await client._command("enter",{"buildId":"arc.foundation"})
    player=actor(client.state)
    check(player.jobWeaponReady and not hud.weapon_hint.visible,"Readiness after replacing weapon")
    check(client.actors[client.character_id].get_meta("display_weapon")==BOW,"Bow native model after return")
    check(await toggle(false),"Disable AUTO after bow restored")
    await offer(client.state.character.run)
    var button=hud.manual_buttons[ABILITY]
    check(not button.disabled,"Correct bow should enable Heavy Shot")
    var previous=own_actions().map(func(e):return e.sequence)
    until=Time.get_ticks_msec()+8500
    var shots=[]
    while shots.is_empty() and Time.get_ticks_msec()<until:
        await Test.click(client,hud.manual_buttons[ABILITY])
        await create_timer(.24).timeout
        shots=own_actions().filter(func(e):return e.sequence not in previous and e.abilityId==ABILITY)
    check(not shots.is_empty(),"Manual bow attack generated no authoritative cast event")
    report.restored={"mainHand":client.state.character.career.equipment.weapon,"shownNativeRig":client.actors[client.character_id].get_meta("display_weapon"),
        "jobWeaponReady":player.jobWeaponReady,"newManualEvents":shots,"after":combat_costs(actor(client.state))}
    await screenshot("bow-restored")
    finish()

func finish() -> void:
    report.failures=failures
    report.passed=failures.is_empty()
    report.fixture="Only the second starter weapon was added to this temporary character's inventory. Both weapons were equipped at the town gear counter."
    FileAccess.open(output.path_join("check.json"),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("WEAPON HUD ",JSON.stringify(failures))
    quit(0 if failures.is_empty() else 1)
