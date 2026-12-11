extends "check_combat_controls.gd"

var character=""
var times=[]
var source={}
var shown=false
var cleared=false

func run() -> void:
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.automated_check=true
    client.api.base_url=OS.get_cmdline_user_args()[0].trim_prefix("--authority=")
    client.spell_effects.weapon_audio_test=true
    buddy=preload("res://Authority.gd").new()
    root.add_child(buddy)
    character=await create(client.api,"CNJ","束縛觀察")
    client.character_id=character
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities:client.abilities[ability.id]=ability
    output=client.project_root.path_join("evidence/client/controls")
    await client._command("field-enter",{"zoneId":148})
    await client._command("field-auto",{"enabled":false})
    var practice=client.state.field.targets.filter(func(t):return t.get("manualOnly",false) and t.get("preview") is Dictionary and t.preview.name=="神槍昆古尼爾")
    if not check(practice.size()==1,"correct Central Shroud practice destination"):await report();return
    var target=practice.front()
    for step in 65:
        if client.field_world.nearby_practice==int(target.index):break
        var actor=client.state.field.people.filter(func(person):return person.id==character)[0]
        var direction=Vector2(target.x-actor.x,target.z-actor.z).normalized()
        await client._command("field-move",{"x":direction.x,"z":direction.y})
        await create_timer(.13).timeout
    await client._command("field-move",{"x":0,"z":0})
    if not check(client.field_world.shortcut(KEY_E),"engaged by pressing E"):await report();return
    if not await until(func():return client.page=="dungeon","entered actual practice encounter"):await report();return
    var status=client.job_hud.bind_display
    check(not status.visible,"indicator hidden before hit")
    var deadline=Time.get_ticks_msec()+28000
    while Time.get_ticks_msec()<deadline and not cleared:
        var active=actor_state(character).get("statuses",[])
        var matches=active.filter(func(e):return e.id=="bind") if active is Array else []
        if status.visible:
            if matches.is_empty():issues.append("HUD displayed stale Bind");break
            var effect=matches.front()
            var left=ceili((float(effect.expiresAt)-float(client.state.combat.tick))/60.0)
            var digits=int(client.job_hud.bind_text.text.split("　")[-1].get_slice(" ",0))
            if not times.has(digits): times.append(digits)
            if not shown:
                source=effect.duplicate()
                check(int(effect.sourceStatusId)==13 and int(effect.expiresAt)-int(effect.startedAt)==300,"source Status 13 has five authoritative seconds")
                check(client.job_hud.bind_icon.texture==client.job_hud.status_icons[13].texture and client.job_hud.bind_icon.texture.get_size()==Vector2(48,64),"native 215003 HD mask displayed")
                check(digits==left or digits==left-1,"countdown agrees with authority tick")
                shown=true
                await screenshot("player-bind-active")
        elif shown and matches.is_empty():
            cleared=true
            await screenshot("player-bind-cleared")
        await process_frame
    check(shown and cleared,"status shown during bind and removed at expiry")
    check(times.size()>=4 and times.has(1),"countdown visibly advances to the last second")
    await report()

func report() -> void:
    var result={"passed":issues.is_empty(),"issues":issues,"checks":results,"status":source,"displayedSeconds":times,"screenshots":shots}
    var name="player-bind.json" if DisplayServer.get_name()!="headless" else "player-bind-headless.json"
    FileAccess.open(output.path_join(name),FileAccess.WRITE).store_string(JSON.stringify(result,"  "))
    print("PLAYER BIND ",JSON.stringify(issues))
    await release_client()
    quit(0 if issues.is_empty() else 1)

