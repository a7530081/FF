extends "check_combat_controls.gd"

func run() -> void:
    var config=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.automated_check=true
    client.api.base_url=config.url
    client.api.token=config.token
    client.character_id=config.id
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities:client.abilities[ability.id]=ability
    buddy=preload("res://Authority.gd").new()
    root.add_child(buddy)
    output=client.project_root.path_join("evidence/client/controls")
    await client._poll()
    if not await until(func():return client.job_hud.manual_buttons.has("blm.ley_lines") and not client.job_hud.manual_buttons["blm.ley_lines"].disabled,"deployment hotbar ready"):
        await release_client();quit(1);return
    var button=client.job_hud.manual_buttons.get("blm.ley_lines")
    button.pressed.emit()
    var deadline=Time.get_ticks_msec()+3500
    var source={}
    while Time.get_ticks_msec()<deadline and source.is_empty():
        for cue in client.spell_effects.effects:
            if cue.element!="ley_lines": continue
            var visible_layers=cue.layers.filter(func(row):return row.node.visible and row.node.mesh is ArrayMesh)
            if visible_layers.size()<3 or cue.age<0.72: continue
            source={"visibleNativeMeshes":visible_layers.size(),"releaseLayers":cue.layers.size(),"ageSeconds":cue.age,
                "caster":cue.get_meta("actor_id")==config.id}
            await screenshot("ley-lines-release")
            break
        await process_frame
    var voices=client.spell_effects.weapon_voices
    var audio=voices.get("ley-lines."+str(config.id))
    var details=audio.diagnostics() if audio!=null else {}
    var heard=int(details.get("played_sounds",0))==1
    var accepted=actor_state(config.id).get("leyLinesUntil",0)>client.state.combat.tick
    var evidence={"passed":not source.is_empty() and heard and accepted,"sourceActionId":3573,"source":source,
        "audio":details,"screenshots":shots,"activeField":accepted,"fixture":"Level 62 Black Mage with Ley Lines already acquired in a disposable run. The normal hotbar issued the ability command."}
    var name="ley-lines-release.json" if DisplayServer.get_name()!="headless" else "ley-lines-release-headless.json"
    FileAccess.open(output.path_join(name),FileAccess.WRITE).store_string(JSON.stringify(evidence,"  "))
    print("LEY LINES RELEASE ",evidence.passed, " ",source," sounds ",details.get("played_sounds",0)," active ",accepted)
    await release_client()
    quit(0 if evidence.passed else 1)

