extends "check_combat_controls.gd"

const Test=preload("res://ClientTestInput.gd")
var helper=preload("res://ClientRunCheck.gd").new()
var observed={}
var stages=[]
var bosses=[]

func run()->void:
    client=load("res://Main.tscn").instantiate()
    client.api.free();client.api=RecordedApi.new()
    root.add_child(client);client.automated_check=true
    client.api.base_url=OS.get_cmdline_user_args()[0].trim_prefix("--authority=")
    output=client.project_root.path_join("evidence/client/duty-clear")
    DirAccess.make_dir_recursive_absolute(output)
    var own=await create(client.api,"THM","千獄行者")
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for a in client.catalog.abilities:client.abilities[a.id]=a
    await client._choose_character(own)
    observed.departure=place()
    if not check(await helper._visit(client,"route"),"walked to town duty counter"):await finish();return
    var route=client.panel.find_child("DungeonRoute",true,false)
    if not check(route!=null,"normal route selector"):await finish();return
    for i in route.item_count:
        if route.get_item_metadata(i)=="totorak.study" and route.selected!=i:
            await Test.select_option(client,route,i)
            break
    var btn=client.panel.find_children("*","Button",true,false).filter(func(b):return b.text.begins_with("出發 ·"))
    if not check(not btn.is_empty() and await Test.click(client,btn[0]),"click town departure"):await finish();return
    if not await until(func():return client.page=="dungeon" and client.state.character.run.dungeonId=="totorak.study","normal town party entered Toto-Rak study"):await finish();return
    var duty=client.duty_completion
    var id=client.state.character.run.id
    check(not client.settle_button.is_visible_in_tree() and not duty.banner.visible,"no exit or banner during live duty")
    var deadline=Time.get_ticks_msec()+220000
    var before=false
    var previous_direction=Vector2.ZERO
    while Time.get_ticks_msec()<deadline:
        var state=client.state
        var run_state=state.character.run
        var combat=state.combat
        if combat.encounterId not in stages:stages.append(combat.encounterId)
        for event in combat.events:
            if event.kind=="enemy-defeated" and event.targetId in run_state.requiredBossIds and not bosses.has(event.targetId):
                bosses.append(event.targetId)
        if run_state.phase in ["completed","failed"]:break
        if not before and combat.encounterId=="totorak.graffias":
            var last=combat.enemies.filter(func(e):return e.id=="graffias" and e.health>0)
            if not last.is_empty():
                observed.before={"location":state.location,"boss":last[0].name,"bossHp":last[0].health,"maxHp":last[0].maxHealth,"phase":run_state.phase,"exitVisible":client.settle_button.visible}
                await screenshot("before-final-defeat")
                before=true
        var step=helper._avoid(combat,own)
        if step!=Vector2.ZERO or previous_direction!=Vector2.ZERO:await client._command("move",{"x":step.x,"z":step.y})
        previous_direction=step
        if run_state.get("intermission") is Dictionary and run_state.intermission.status=="pending":
            await client._command("intermission",{"choiceId":run_state.intermission.id,"option":"safe"})
        elif run_state.get("offers") is Dictionary:
            var choices=run_state.offers.options
            var option=choices[0]
            for cand in choices:
                if cand.abilityId=="thm.fire":option=cand;break
            var args={"offerId":run_state.offers.id,"abilityId":option.abilityId}
            if option.replacementRequired:args.replacementAbilityId=option.replaceableAbilityIds[0]
            await client._command("select",args)
        await create_timer(.08).timeout
    if not check(client.state.character.run.phase=="completed" and bosses.size()==3 and stages.size()==3,"three required bosses killed in the three ordinary rooms"):await finish();return
    if not await until(func():return duty.banner.visible and duty.banner.modulate.a>.98,"TC banner on actual completion"):await finish();return
    observed.cleared={"location":client.state.location,"run":id,"position":str(client.actors[own].global_position),"stages":stages,"bosses":bosses,
        "button":client.settle_button.text,"nativeSize":str(duty.banner.texture.get_size())}
    await screenshot("duty-complete")
    if not check(client.page=="dungeon" and client.settle_button.text=="退出任務" and client.settle_button.is_visible_in_tree() and not client.settlement_receipt.visible,"completed player remains in instance until confirming exit"):await finish();return
    if not await until(func():return not duty.banner.visible,"banner ends without settling"):await finish();return
    await client._poll()
    check(duty.banner_count==1,"repeated finished snapshots do not replay")
    await Test.click(client,client.settle_button)
    if not check(duty.shield.is_visible_in_tree() and commands("settle").is_empty(),"first exit click only asks for confirmation"):await finish();return
    await screenshot("confirm-exit")
    await Test.click(client,duty.cancel)
    check(not duty.shield.visible and client.state.character.run.id==id and commands("settle").is_empty(),"cancel stays in the same duty without a settlement")
    await Test.click(client,client.settle_button)
    await Test.click(client,duty.confirm)
    if not await until(func():return client.page=="town" and client.settlement_receipt.visible,"confirmation returns to origin with settlement"):await finish();return
    var receipt=client.state.lastSettlement
    var panel=client.settlement_receipt
    check(commands("settle").size()==1 and receipt.runId==id and receipt.characterId==own and receipt.cleared and receipt.dungeonId=="totorak.study","receipt belongs to this player and clear")
    var reward=panel.find_child("CareerReward",true,false)
    check(reward.text=="永久經驗 +%d"%receipt.careerExperienceAwarded,"town panel displays authoritative permanent experience")
    observed.returned=place()
    observed.receipt=receipt
    await screenshot("returned-with-receipt")
    await Test.click(client,panel.find_child("Dismiss",true,false))
    await client._choose_character(own)
    var reload=client.state
    check(reload.lastSettlement.runId==id and int(reload.character.career.dungeonClears["totorak.study"])==1 and reload.character.run==null and not panel.visible and not duty.banner.visible,"reselect persists one clear and does not reopen receipt or banner")
    observed.reloaded=place()
    await screenshot("reselected")
    await finish()

func place()->Dictionary:
    return {"server":client.state.location,"screen":client.page,"townId":client.town.origin_town_id,"position":str(client.town_position),"nativeSpawn":str(client.town.spawn_position()),"selectedJob":client.state.character.career.selectedJobId}

func finish()->void:
    var result={"passed":issues.is_empty(),"checks":results,"issues":issues,"observed":observed,"screenshots":shots}
    FileAccess.open(output.path_join("check.json" if DisplayServer.get_name()=="headless" else "render.json"),FileAccess.WRITE).store_string(JSON.stringify(result,"  "))
    print("DUTY CLEAR ",JSON.stringify(issues))
    await release_client()
    quit(0 if issues.is_empty() else 1)
