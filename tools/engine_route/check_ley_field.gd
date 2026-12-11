extends "check_combat_controls.gd"

var own=""
var readings=[]
var field_node

func move(x: float,z: float,seconds: float) -> void:
    var until_ms=Time.get_ticks_msec()+int(1000*seconds)
    while Time.get_ticks_msec()<until_ms:
        await client._command("move",{"x":x,"z":z})
        await create_timer(.15).timeout
    await client._command("move",{"x":0,"z":0})

func at(id: String) -> Vector2:
    var pos=actor_state(own).get(id)
    return Vector2(pos.x,pos.z) if pos is Dictionary else Vector2(INF,INF)

func finish_field() -> void:
    var name="ley-lines-ground.json" if DisplayServer.get_name()!="headless" else "ley-lines-ground-headless.json"
    var result={"passed":issues.is_empty(),"checks":results,"readings":readings,"issues":issues,"screenshots":shots,
        "fixture":"A level-96 Black Mage with an isolated legal acquired loadout. All commands and positions use the running authority."}
    FileAccess.open(output.path_join(name),FileAccess.WRITE).store_string(JSON.stringify(result,"  "))
    print("LEY FIELD ",JSON.stringify(issues))
    await release_client()
    quit(0 if issues.is_empty() else 1)

func run() -> void:
    var config=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.automated_check=true
    client.api.base_url=config.url
    client.api.token=config.token
    client.character_id=config.id
    own=config.id
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities:client.abilities[ability.id]=ability
    buddy=preload("res://Authority.gd").new()
    root.add_child(buddy)
    output=client.project_root.path_join("evidence/client/controls")
    await client._poll()
    if not await until(func():return client.job_hud.manual_buttons.has("blm.ley_lines") and not client.job_hud.manual_buttons["blm.ley_lines"].disabled,"deployment hotbar ready"):await finish_field();return
    check(actor_state(own).get("leyLinesPosition")==null and not client.spell_effects.ley_fields.has(own),"no center or circle before deployment")
    var button=client.job_hud.manual_buttons.get("blm.ley_lines")
    button.pressed.emit()
    if not await until(func():return client.spell_effects.ley_fields.has(own),"circle present after normal deployment"):await finish_field();return
    field_node=client.spell_effects.ley_fields[own]
    var start=int(actor_state(own).leyLinesStartedAt)
    var end=int(actor_state(own).leyLinesUntil)
    var first=at("leyLinesPosition")
    check(end-start==1200 and field_node.center==first and at("position")==first,"20-second field at caster's initial coordinates")
    await move(.9,-.3,1.65)
    await client._poll()
    if not check(at("position").distance_to(first)>3.2 and at("leyLinesPosition")==first and field_node.center==first,"walking outside the 3 m radius does not drag the artwork"):await finish_field();return
    check(field_node.layers.size()==3 and field_node.layers.all(func(layer):return layer.node.is_visible_in_tree() and layer.node.mesh.get_faces().size()==1896 and layer.material.get_shader_parameter("primary_map") is Texture2D),"three textured native 632-triangle crest layers visible")
    await screenshot("ley-lines-ground-stationary")
    readings.append({"startTick":start,"expiresTick":end,"first":[first.x,first.y],"movedCaster":[at("position").x,at("position").y]})
    var retrace=client.job_hud.manual_buttons.get("blm.retrace")
    if not check(retrace!=null and not retrace.disabled,"Retrace hotbar ready"):await finish_field();return
    retrace.pressed.emit()
    if not await until(func():return at("leyLinesPosition")!=first,"authority relocated the field"):await finish_field();return
    var second=at("leyLinesPosition")
    check(second==at("position") and field_node.center==second and client.spell_effects.ley_fields.size()==1,"one circle at new caster position")
    check(int(actor_state(own).leyLinesStartedAt)==start and int(actor_state(own).leyLinesUntil)==end,"Retrace preserves original duration and phase")
    await screenshot("ley-lines-ground-retraced")
    readings.append({"relocated":[second.x,second.y],"retraceExpiresTick":int(actor_state(own).leyLinesUntil),
        "triangles":field_node.model.indices.size()/3,"sourceSha256":field_node.source_hash})
    await move(-.8,0,1.2)
    var back=client.job_hud.manual_buttons.get("blm.between_lines")
    if not check(back!=null and not back.disabled,"Between the Lines hotbar ready"):await finish_field();return
    back.pressed.emit()
    if not await until(func():return at("position").distance_to(second)<.01,"Between the Lines returns to the displayed center"):await finish_field();return
    var deadline=Time.get_ticks_msec()+21000
    while client.spell_effects.ley_fields.has(own) and Time.get_ticks_msec()<deadline:await process_frame
    check(not client.spell_effects.ley_fields.has(own) and actor_state(own).get("leyLinesPosition")==null and actor_state(own).get("leyLinesStartedAt")==null,"render and active center removed at expiry")
    await screenshot("ley-lines-ground-expired")
    await finish_field()

