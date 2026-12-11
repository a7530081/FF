extends SceneTree

class RecordedApi:
    extends "res://Authority.gd"
    var commands=[]
    func request(path: String, body=null) -> Dictionary:
        var record={}
        if path=="/api/command":
            record={"kind":body.kind,"args":body.args}
            commands.append(record)
        var reply=await super.request(path,body)
        if not record.is_empty(): record.accepted=reply.get("accepted",false)
        return reply

var client
var buddy
var output=""
var issues=[]
var shots=[]
var results={}

func _initialize() -> void: call_deferred("run")

func check(test: bool,label: String) -> bool:
    results[label]=test
    if not test: issues.append(label)
    return test

func until(condition: Callable,label: String) -> bool:
    var deadline=Time.get_ticks_msec()+9000
    while not condition.call() and Time.get_ticks_msec()<deadline: await process_frame
    return check(condition.call(),label)

func create(api,job: String,nickname: String) -> String:
    var session=await api.request("/api/session",{})
    api.token=session.token
    var reply=await api.request("/api/characters",{"jobId":job,"name":nickname,"requestId":api.operation_id()})
    return reply.career.characterId

func screenshot(filename: String) -> void:
    if DisplayServer.get_name()=="headless": return
    await RenderingServer.frame_post_draw
    await RenderingServer.frame_post_draw
    if root.get_texture().get_image().save_png(output+"/"+filename+".png")==OK: shots.append(filename)

func actor_state(id: String) -> Dictionary:
    if not client.state.get("combat") is Dictionary: return {}
    for actor in client.state.combat.actors:
        if actor.id==id: return actor
    return {}

func commands(kind: String):
    return client.api.commands.filter(func(c): return c.kind==kind)

func run() -> void:
    client=load("res://Main.tscn").instantiate()
    client.api.free()
    client.api=RecordedApi.new()
    root.add_child(client)
    client.automated_check=true
    buddy=preload("res://Authority.gd").new()
    root.add_child(buddy)
    var url=OS.get_cmdline_user_args()[0].trim_prefix("--authority=")
    client.api.base_url=url
    buddy.base_url=url
    output=client.project_root+"/evidence/client/controls"
    DirAccess.make_dir_recursive_absolute(output)
    var own=await create(client.api,"CNJ","晨葉")
    var other=await create(buddy,"THM","夜星")
    client.character_id=own
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    await client._command("field-enter",{"zoneId":148})
    if not check(client.page=="field" and client.job_hud.field_mode and client.job_hud.visible,"field shows compact career and AUTO"): finish(); return
    check(not client.job_hud.bars.visible and not client.job_hud.slots.visible and not client.tactics_menu.visible,"field conceals absent combat resources and actions")
    await screenshot("field-auto-on")
    client.auto_button.pressed.emit()
    client.auto_button.pressed.emit()
    await until(func():return not client.auto_request_pending and client.state.field.get("autoBattle")==false,"field AUTO disabled on authority")
    check(commands("field-auto").size()==1,"duplicate field toggle suppressed")
    await client._command("field-leave")
    await client._command("field-enter",{"zoneId":148})
    check(client.state.field.get("autoBattle")==false and not client.auto_button.get_meta("auto_active"),"field AUTO survives leaving and returning")
    await screenshot("field-auto-off")
    client.auto_button.pressed.emit()
    await until(func():return not client.auto_request_pending and client.state.field.get("autoBattle")==true,"field AUTO re-enabled on authority")
    await client._command("field-leave")
    await client._command("enter",{"buildId":"cnj.foundation"})
    if not check(client.page=="dungeon","entered dungeon"): finish(); return
    var joined=await buddy.request("/api/command",{"kind":"party-join","characterId":other,"requestId":buddy.operation_id(),
        "args":{"partyId":client.state.partyId,"buildId":"thm.foundation"}})
    if not check(joined.get("accepted",false),"two owners in same party"): finish(); return
    await client._poll()
    await until(func():return actor_state(other).has("autoCast"),"party member displayed")
    check(client.auto_button.text=="AUTO" and client.auto_button.is_visible_in_tree() and not client.backdrop.visible and not client.tactics_menu.visible,"one compact automatic control")
    check(client.job_hud.native_frame!=null and client.job_hud.tactics_button.icon!=null,"native hotbar assets")
    await screenshot("auto-on")
    client.auto_button.pressed.emit()
    client.auto_button.pressed.emit()
    await until(func():return not client.auto_request_pending and actor_state(own).get("autoCast")==false,"AUTO disabled on authority")
    check(commands("autocast").size()==1 and actor_state(other).get("autoCast")==true,"repeat press suppressed and teammate unaffected")
    await until(func(): return not client.job_hud.cast_panel.visible,"readout hidden while idle")
    await screenshot("auto-off")
    client.job_hud.tactics_button.pressed.emit()
    var menu=client.tactics_menu
    check(menu.visible,"one button opens tactics")
    menu.policy.select(2)
    menu.policy.item_selected.emit(2)
    await until(func():return not menu.policy.disabled and actor_state(own).get("burstPolicy")=="manual","manual burst policy synchronized")
    var picker=menu.find_child("PartyRecipient",true,false)
    if not check(picker!=null,"party recipient picker"): finish();return
    for i in picker.item_count:
        if picker.get_item_metadata(i)==other:
            picker.select(i)
            picker.item_selected.emit(i)
            break
    check(client.party_target==other,"teammate selected without switching enemy")
    await screenshot("party-tactics")
    menu.find_child("CloseCombatTactics",true,false).pressed.emit()
    await create_timer(2.8).timeout
    var hotbar=client.job_hud.manual_buttons.get("cnj.cure")
    if not check(hotbar!=null and not hotbar.disabled,"original cure icon available for manual cast"): finish();return
    hotbar.pressed.emit()
    await until(func():return not client.manual_request_pending and not commands("ability").is_empty(),"manual ability returned")
    var last=commands("ability").back()
    check(last.get("accepted",false) and last.args.get("targetId")==other,"original icon cast accepted for selected ally")
    if await until(func():return client.job_hud.cast_panel.visible,"cast time only while casting"): await screenshot("manual-cast")
    client.auto_button.pressed.emit()
    await until(func():return not client.auto_request_pending and actor_state(own).get("autoCast")==true,"AUTO re-enabled")
    check(commands("autocast").size()==2 and client.job_hud.manual_buttons["cnj.cure"].disabled,"automatic idle guard restored")
    finish()

func finish() -> void:
    var report={"passed":issues.is_empty(),"checks":results,"issues":issues,"screenshots":shots,"localCommands":client.api.commands}
    var filename="battle-hud-headless.json" if DisplayServer.get_name()=="headless" else "battle-hud.json"
    FileAccess.open(output.path_join(filename),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("BATTLE HUD ",JSON.stringify(issues))
    await release_client()
    quit(0 if issues.is_empty() else 1)

func release_client() -> void:
    client.set_process(false)
    client.encounter_view.reset_run()
    client.spell_effects.clear()
    client.native_music.select_cue("","")
    await create_timer(.6).timeout
    client.queue_free()
    if is_instance_valid(buddy): buddy.queue_free()
    await process_frame
