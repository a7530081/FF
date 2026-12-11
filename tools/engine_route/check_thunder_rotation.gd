extends "check_combat_controls.gd"

func run() -> void:
    var fixture=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    var own:String=fixture.id
    client=load("res://Main.tscn").instantiate()
    client.api.free()
    client.api=RecordedApi.new()
    root.add_child(client)
    client.automated_check=true
    buddy=preload("res://Authority.gd").new()
    root.add_child(buddy)
    client.api.base_url=fixture.url
    client.api.token=fixture.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities:client.abilities[ability.id]=ability
    output=client.project_root.path_join("evidence/combat")
    await client._choose_character(own)
    await client._command("select",{"offerId":"thunder-test-offer","abilityId":"thm.thunder"})
    if await until(func():return client.page=="dungeon" and client.auto_button.is_visible_in_tree() and actor_state(own).get("autoCast")==false,"quarry combat ready"):
        client.auto_button.pressed.emit()
        await until(func():return actor_state(own).get("autoCast",false),"automatic casting enabled on the HUD")
        await until(func():return (client.state.combat.events as Array).any(func(e):
            return e.get("actorId")==own and e.get("kind")=="utility-used" and e.get("sourceActionId")==149),
            "automatic Transpose appeared in the combat feed")
        var reached=client.state.combat.events.filter(func(e):
            return e.get("actorId")==own and e.get("kind")=="cast-completed" and e.get("sourceActionId")==144)
        check(reached.size()>=2 and reached[0].targetId!=reached[1].targetId,"Thunder struck two distinct enemies")
        check(commands("ability").is_empty() and commands("autocast").size()==1,"after selecting Thunder the only combat input was AUTO")
        if issues.is_empty():await screenshot("thunder-rotation")
    FileAccess.open(output.path_join("thunder-rotation-hud.json"),FileAccess.WRITE).store_string(
        JSON.stringify({"passed":issues.is_empty(),"checks":results,"commands":client.api.commands,"screenshots":shots},"  "))
    print("THUNDER ROTATION ",JSON.stringify(issues))
    await release_client()
    quit(0 if issues.is_empty() else 1)
