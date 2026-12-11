extends "check_combat_controls.gd"

var observations={}
var companions=[]

func member_command(peer: Dictionary,kind: String,args: Dictionary) -> Dictionary:
    return await peer.api.request("/api/command",{"characterId":peer.id,"requestId":peer.api.operation_id(),"kind":kind,"args":args})

func key(code: Key,shift: bool=false) -> void:
    for down in [true,false]:
        var e=InputEventKey.new()
        e.keycode=code
        e.physical_keycode=code
        e.pressed=down
        e.shift_pressed=shift
        root.push_input(e,true)
    await process_frame

func click(point: Vector2,button: MouseButton=MOUSE_BUTTON_LEFT) -> void:
    var motion=InputEventMouseMotion.new()
    motion.position=point
    motion.global_position=point
    root.push_input(motion,true)
    for down in [true,false]:
        var mouse=InputEventMouseButton.new()
        mouse.button_index=button
        mouse.position=point
        mouse.global_position=point
        mouse.pressed=down
        root.push_input(mouse,true)
        await process_frame

func run() -> void:
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.automated_check=true
    client.api.base_url=OS.get_cmdline_user_args()[0].trim_prefix("--authority=")
    output=client.project_root+"/evidence/client/controls"
    DirAccess.make_dir_recursive_absolute(output)
    client.character_id=await create(client.api,"ARC","秋聲")
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    await client._command("field-enter",{"zoneId":148})
    await client._command("field-auto",{"enabled":false})
    var hud=client.target_hud
    var preview=client.field_world.target_preview
    await key(KEY_TAB)
    var wild: String=preview.selected
    if not check(not wild.is_empty(),"field Tab selected a rendered enemy"): finish_focus(); return
    await key(KEY_F,true)
    check(hud.focus_id==wild and hud.focus_button.is_visible_in_tree(),"Shift+F pins selected field resident")
    await key(KEY_ESCAPE)
    check(preview.selected.is_empty() and hud.focus_button.is_visible_in_tree() and not hud.contents.visible,
        "field focus survives clearing current selection")
    await key(KEY_F10)
    check(preview.selected==wild,"F10 reselects exact field resident")
    await click(hud.focus_button.get_global_rect().get_center(),MOUSE_BUTTON_RIGHT)
    check(hud.focus_clear.is_visible_in_tree() and hud.focus_clear.text=="解除焦點目標","right-click opens focused resident submenu")
    await click(hud.focus_clear.get_global_rect().get_center())
    check(hud.focus_id.is_empty(),"context menu clears focused resident")
    if hud.focus_menu.visible: hud.focus_menu.hide()
    await click(hud.enemy_block.get_global_rect().get_center(),MOUSE_BUTTON_RIGHT)
    check(hud.focus_set.is_visible_in_tree() and hud.focus_set.text=="設為焦點目標","right-click current name offers focus")
    await click(hud.focus_set.get_global_rect().get_center())
    check(hud.focus_id==wild,"context menu sets focus to field resident")
    await key(KEY_TAB)
    check(preview.selected!=wild and hud.focus_id==wild,"field focus survives target cycle")
    await screenshot("focus-field")
    await key(KEY_F10)
    await key(KEY_F,true)
    check(hud.focus_id.is_empty() and not hud.focus_button.visible,"Shift+F again removes focus")
    await key(KEY_F,true)
    # Four independent players hold fire so the marked enemy can finish its approach and cast.
    for nickname in ["春曉","夏林","冬岳"]:
        var api=preload("res://Authority.gd").new()
        root.add_child(api)
        api.base_url=client.api.base_url
        var peer={"api":api,"id":await create(api,"ARC",nickname)}
        await member_command(peer,"field-enter",{"zoneId":148})
        await member_command(peer,"field-auto",{"enabled":false})
        companions.append(peer)
    await client._command("field-horde",{"buildId":"arc.foundation"})
    if not check(client.page=="dungeon" and hud.focus_id.is_empty(),"encounter entry clears field focus"): finish_focus(); return
    await client._command("autocast",{"enabled":false})
    for peer in companions:
        var joined=await member_command(peer,"party-join",{"partyId":client.state.partyId,"buildId":"arc.foundation"})
        if not check(joined.get("accepted",false),"field partner joined "+peer.id): finish_focus(); return
    await client._poll()
    var enemies: Array=client.state.combat.enemies
    if not check(enemies.size()>=2,"live encounter with two targets"): finish_focus(); return
    var marked: Dictionary=enemies[0]
    var alternate: Dictionary=enemies[1]
    await client._command("target",{"targetId":marked.id})
    await key(KEY_F,true)
    await client._command("target",{"targetId":alternate.id})
    check(hud.current_id==alternate.id and hud.focus_id==marked.id and hud.focus_name.text==marked.name,
        "independent authoritative current enemy and pinned enemy")
    observations={"focusId":marked.id,"focusName":marked.name,"currentId":alternate.id,"currentName":alternate.name}
    await screenshot("focus-switched")
    await key(KEY_F10)
    if not await until(func():return hud.current_id==marked.id,"combat F10 reselects through authority"):finish_focus();return
    await client._command("target",{"targetId":alternate.id})
    await click(hud.focus_button.get_global_rect().get_center())
    if not await until(func():return hud.current_id==marked.id,"clicking focus reselects through authority"):finish_focus();return
    await client._command("target",{"targetId":null})
    check(hud.current_id.is_empty() and hud.focus_id==marked.id and hud.focus_button.visible,"empty current leaves combat focus visible")
    await key(KEY_F10)
    await until(func():return hud.current_id==marked.id,"reselect focused enemy after clearing")
    await client._command("ability",{"abilityId":"arc.heavy_shot","targetId":marked.id})
    await until(func():return hud.current_id==marked.id and int(hud.current.health)<int(marked.health),"real shot damages focused enemy")
    if not hud.current.is_empty():
        check(is_equal_approx(hud.focus_health.fill.anchor_right,float(hud.current.health)/hud.current.maxHealth),
            "focus HP matches the live injured enemy")
    await client._command("target",{"targetId":alternate.id})
    var cast_seen=false
    var deadline=Time.get_ticks_msec()+12500
    while not cast_seen and Time.get_ticks_msec()<deadline:
        await process_frame
        cast_seen=hud.focus_cast.is_visible_in_tree() and hud.focus_status.text.contains("蓄力")
    check(cast_seen,"pinned enemy cast visible while another enemy is current")
    if cast_seen: await screenshot("focus-casting")
    await key(KEY_F10)
    await until(func():return hud.current_id==marked.id,"return to pinned enemy for defeat")
    await client._command("autocast",{"enabled":true})
    await until(func():return hud.focus_id.is_empty() and not hud.focus_button.visible,"defeated enemy releases focus")
    finish_focus()

func finish_focus() -> void:
    var report={"passed":issues.is_empty(),"checks":results,"issues":issues,"screenshots":shots,"independentTargets":observations}
    var file="focus-target-headless.json" if DisplayServer.get_name()=="headless" else "focus-target.json"
    FileAccess.open(output.path_join(file),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("FOCUS TARGET ",JSON.stringify(issues))
    for peer in companions: peer.api.queue_free()
    await release_client()
    quit(0 if issues.is_empty() else 1)
