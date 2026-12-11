extends "check_focus_target.gd"

var captures={}

func run() -> void:
    var fixture=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.automated_check=true
    client.api.base_url=fixture.url;client.api.token=fixture.token
    output=client.project_root+"/evidence/client/enemy-names"
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for a in client.catalog.abilities:client.abilities[a.id]=a
    await client._choose_character(fixture.id)
    await client._command("enter",{"buildId":"thm.foundation","routeId":"windcut.quarry"})
    if not await capture("quarry-forecourt","quarry-forewatch","伴星蛛蠍",443):await done();return
    await client._command("autocast",{"enabled":true})
    if not await next_stage("windcut.ridge"):await done();return
    await client._command("autocast",{"enabled":false})
    if not await capture("quarry-ridge","quarry-ridgeback","霸星蛛蠍",444):await done();return
    await client._command("autocast",{"enabled":true})
    if not await next_stage("completed"):await done();return
    await client._command("settle")
    await client._command("field-enter",{"zoneId":140})
    if not check(client.page=="field","entered home territory Central Thanalan"):await done();return
    await client._command("field-auto",{"enabled":false})
    await key(KEY_TAB)
    await key(KEY_F,true)
    var hud=client.target_hud
    if check(hud.focus_name.text==hud.selected_name.text and hud.selected_name.text in ["星點栗鼠","花甲蟲"],"field target and focus use TC resident name"):
        captures["outdoors"]={"target":hud.selected_name.text,"focus":hud.focus_name.text,"nativePreview":client.field_world.target_preview.selected}
        await screenshot("outdoor-focus")
    await client._command("field-horde",{"buildId":"thm.foundation"})
    await client._command("autocast",{"enabled":true})
    if not await next_stage("field-horde.140.wave3"):await done();return
    if not await capture("horde-strong","field-horde.140.w3.7","星點栗鼠",262):await done();return
    check(int(captures["horde-strong"].maxHp)==460,"final high-health reinforced individual")
    await done()

func offers() -> void:
    var run=client.state.character.get("run")
    if not run is Dictionary:return
    if run.get("intermission") is Dictionary and str(run.intermission.status)=="pending":
        await client._command("intermission",{"choiceId":run.intermission.id,"option":"safe"})
    elif run.get("offers") is Dictionary:
        for option in run.offers.options:
            if not option.get("replacementRequired",false):
                await client._command("select",{"offerId":run.offers.id,"abilityId":option.abilityId})
                break

func next_stage(id:String)->bool:
    var end=Time.get_ticks_msec()+115000
    while Time.get_ticks_msec()<end:
        if not client.state.character.get("run") is Dictionary:return check(false,"run active for "+id)
        if client.state.character.run.phase=="completed":return check(id=="completed","reached "+id)
        if client.state.combat.encounterId==id:return true
        if client.state.character.run.phase=="failed":break
        await offers()
        await create_timer(.045).timeout
    return check(false,"reached "+id+" from "+str(client.state.combat.encounterId))

func capture(label:String,id:String,expected:String,source:int)->bool:
    var hud=client.target_hud
    await offers()
    if not check(client.encounter_view.buttons.has(id),label+" rendered"):return false
    var row:Button=client.encounter_view.buttons[id]
    if not await show_row(hud,row,label+" before selection"):return false
    await click(row.get_global_rect().get_center())
    if not await until(func():return hud.current_id==id,label+" selected"):return false
    var end=Time.get_ticks_msec()+6000
    while client.upgrades.visible or (client.intermission.visible and client.intermission.choice_status=="pending"):
        if Time.get_ticks_msec()>end:break
        await offers()
        await create_timer(.05).timeout
    if hud.focus_id!=id:await key(KEY_F,true)
    if hud.focus_id!=id:
        print("Focus ",id," current=",hud.current_id," focus=",hud.focus_id," offers=",client.upgrades.visible," decision=",client.intermission.visible," page=",client.page," q=",client.journal.visible)
    if not check(hud.focus_id==id,label+" set focus on actual target"):return false
    var plate=client.encounter_view.entities[id].get_node("Nameplate")
    var original_row=client.state.combat.enemies.filter(func(e): return e.id==id)[0]
    if hud.popup.visible:await click(hud.chooser.get_global_rect().get_center())
    await screenshot(label+"-focus")
    if not await show_row(hud,row,label+" before screenshot"):return false
    var facts={"target":hud.selected_name.text,"focus":hud.focus_name.text,"nameplate":plate.text.split("\n")[0],"list":row.text,
        "enemyId":id,"bnpcName":source,"snapshot":original_row.name,"maxHp":original_row.maxHealth,"tick":client.state.combat.tick}
    captures[label]=facts
    if not check(facts.target==expected and facts.focus==expected and facts.nameplate==expected and facts.snapshot==expected and
            facts.list.contains(expected) and not facts.list.contains("強韌") and not hud.current.name.contains("（"),label+" matches installed name in all four controls"):return false
    await screenshot(label)
    if hud.popup.visible:await click(hud.chooser.get_global_rect().get_center())
    return true

func show_row(hud,row:Button,label:String)->bool:
    if not hud.popup.visible:await click(hud.chooser.get_global_rect().get_center())
    await process_frame
    await process_frame
    var viewport_area=hud.scroll.get_global_rect()
    var center=row.get_global_rect().get_center()
    if not viewport_area.has_point(center):
        hud.scroll.scroll_vertical+=roundi(center.y-viewport_area.get_center().y)
        await process_frame
    return check(hud.popup.is_visible_in_tree() and hud.scroll.get_global_rect().has_point(row.get_global_rect().get_center()),label+" visible on screen")

func done()->void:
    var report={"passed":issues.is_empty(),"checks":results,"captures":captures,"issues":issues,"screenshots":shots}
    FileAccess.open(output.path_join("render.json" if DisplayServer.get_name()!="headless" else "check.json"),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("NAMES ",JSON.stringify(report.issues))
    await release_client()
    quit(0 if issues.is_empty() else 1)
