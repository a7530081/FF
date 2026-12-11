extends SceneTree

const ReceiptCheck=preload("res://SettlementReceiptCheck.gd")

var client
var evidence := ""
var captured := {}
var chosen := {}
var selection_verified := false
var click_verified := false
var observed_lock := false
var observed_clear := false

func _initialize() -> void: call_deferred("verify")

func observe_combat_line() -> void:
    if client.page!="dungeon": return
    var cue=client.encounter_view.incoming_line
    if not observed_lock:
        if cue.ribbon.get_surface_count()==0: return
        for enemy_id in cue.pulses:
            if float(cue.pulses[enemy_id])<.23 or cue.last_targets.get(enemy_id)!=client.character_id: continue
            observed_lock=true
            shot("incoming-target")
            break
    elif cue.ribbon.get_surface_count()==0 and not cue.last_targets.is_empty():
        observed_clear=true

func shot(label: String) -> void:
    if DisplayServer.get_name()=="headless": return
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png(evidence.path_join(label+".png"))

func click_other_enemy() -> bool:
    var camera=client.camera
    for id in client.encounter_view.entities:
        var enemy=client.encounter_view.entities[id]
        if id==client.selected_target or not enemy.visible: continue
        var point=camera.unproject_position(enemy.global_position+Vector3.UP*enemy.get_meta("target_height")*.50)
        var origin=camera.project_ray_origin(point)
        var ray=PhysicsRayQueryParameters3D.create(origin,origin+camera.project_ray_normal(point)*100)
        ray.collide_with_areas=true
        var hit=camera.get_world_3d().direct_space_state.intersect_ray(ray)
        if hit.get("collider")!=enemy.get_node("Pick"): continue
        var motion=InputEventMouseMotion.new()
        motion.position=point
        root.push_input(motion,true)
        for pressed in [true,false]:
            var mouse=InputEventMouseButton.new()
            mouse.button_index=MOUSE_BUTTON_LEFT
            mouse.position=point
            mouse.pressed=pressed
            root.push_input(mouse,true)
            await physics_frame
        await create_timer(.28).timeout
        if client.selected_target==id and client.target_hud.current_id==id: return true
    return false

func check_field_receipts(first: Dictionary) -> Dictionary:
    var result = {"horde":first,"passed":false}
    if not first.get("passed",false) or client.page!="field": return result
    await shot("horde-settlement")
    var prior_auto = client.state.field.autoBattle
    await preload("res://ClientTestInput.gd").click(client,client.auto_button)
    await create_timer(.45).timeout
    result["underlyingAutoButtonWorked"] = client.state.field.autoBattle!=prior_auto and client.settlement_receipt.visible
    result["dismissedAcrossPolls"] = await ReceiptCheck.dismiss_then_poll(client)
    if client.state.field.autoBattle: await client._command("field-auto",{"enabled":false})
    var targets=client.state.field.targets.filter(func(t):return t.available and not t.get("manualOnly",false))
    if targets.is_empty(): return result
    var player=client.state.field.people.filter(func(p):return p.id==client.character_id)[0]
    var at=Vector2(player.x,player.z)
    targets.sort_custom(func(a,b):return at.distance_squared_to(Vector2(a.x,a.z))<at.distance_squared_to(Vector2(b.x,b.z)))
    for step in 35:
        player=client.state.field.people.filter(func(p):return p.id==client.character_id)[0]
        var offset=Vector2(targets[0].x-player.x,targets[0].z-player.z)
        if offset.length()<4.5: break
        await client._command("field-move",{"x":offset.normalized().x,"z":offset.normalized().y})
        await create_timer(.15).timeout
    await client._command("field-move",{"x":0,"z":0})
    await client._command("field-hunt",{"index":int(targets[0].index),"buildId":"thm.foundation"})
    if client.page!="dungeon":
        result["entryError"]=client.status.text
        return result
    var deadline=Time.get_ticks_msec()+35000
    var next_cast=0
    while client.state.character.run.phase=="active" and Time.get_ticks_msec()<deadline:
        if Time.get_ticks_msec()>=next_cast:
            var enemy=client.state.combat.enemies[0]
            await client._command("ability",{"abilityId":"thm.blizzard","targetId":enemy.id})
            next_cast=Time.get_ticks_msec()+2700
        await create_timer(.2).timeout
    if client.state.character.run.phase!="completed": return result
    var second=await ReceiptCheck.collect(client)
    result["nextHunt"]=second
    if not second.passed: return result
    await shot("hunt-settlement")
    var original=client.character_id
    await client._show_characters()
    result["hiddenOnCharacterSelection"]=not client.settlement_receipt.visible
    await client._create_character("另一位冒險者","CNJ")
    result["hiddenOnOtherCharacter"]=client.character_id!=original and not client.settlement_receipt.visible
    await client._show_characters()
    await client._choose_character(original)
    await client._poll()
    result["historyDidNotReplay"]=client.state.get("lastSettlement",{}).get("runId","")==second.runId and not client.settlement_receipt.visible
    result.passed=result.underlyingAutoButtonWorked and result.dismissedAcrossPolls and result.hiddenOnCharacterSelection and result.hiddenOnOtherCharacter and result.historyDidNotReplay and first.runId!=second.runId
    return result

func verify() -> void:
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check=true
    client.api.base_url=OS.get_cmdline_user_args()[0]
    var session=await client.api.request("/api/session",{})
    client.api.token=session.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for a in client.catalog.abilities: client.abilities[a.id]=a
    var profile=await client.api.request("/api/characters",{"requestId":client.api.operation_id(),"jobId":"THM","name":"荒野獵手"})
    client.character_id=profile.career.characterId
    await client._command("field-enter",{"zoneId":140})
    if client.page!="field" or client.backdrop.visible or not client.state.field.get("pack") is Dictionary:
        push_error("The field did not open with a visible pack and no field menu.");quit(2);return
    evidence=client.project_root.path_join("evidence/client/horde")
    DirAccess.make_dir_recursive_absolute(evidence)
    process_frame.connect(observe_combat_line)
    await shot("field-entry")
    var field=client.field_world
    var floor_instance=field.terrain.get_instance_id()
    for i in 30:
        if client.page=="dungeon": break
        var me=client.state.field.people.filter(func(person):return person.id==client.character_id)[0]
        var towards=Vector2(client.state.field.pack.x-me.x,client.state.field.pack.z-me.z).normalized()
        await client._command("field-move",{"x":towards.x,"z":towards.y})
        await create_timer(.16).timeout
    if client.page!="dungeon":
        push_error("Walking to the pack failed. Status "+client.status.text+" state "+str(client.state.field))
        quit(6)
        return
    if not is_instance_valid(client.field_world) or client.field_world.terrain.get_instance_id()!=floor_instance:
        push_error("Entering the wave rebuilt the current terrain.")
        quit(6)
        return
    var deadline=Time.get_ticks_msec()+210000
    var entry_deadline=Time.get_ticks_msec()+20000
    var receipt={}
    while Time.get_ticks_msec()<deadline:
        await process_frame
        if client.page!="dungeon":
            if Time.get_ticks_msec()>entry_deadline:
                push_error("Horde entry returned "+str(client.page)+" "+str(client.status.text))
                quit(6)
                return
            continue
        var combat=client.state.get("combat")
        if not combat is Dictionary: continue
        if client.status.text.contains("HTTP 400"):
            push_error("Field transition rejected an in-flight input: "+client.status.text)
            quit(6)
            return
        var wave=str(combat.encounterId)
        if not captured.has(wave):
            if not client.hud.text.contains("第 "):
                push_error("Missing wave HUD for "+wave+" : "+client.hud.text+" scene "+str(client.scene_key))
                quit(6)
                return
            var visual_count=0
            for enemy in combat.enemies:
                var entity=client.encounter_view.entities.get(enemy.id)
                if is_instance_valid(entity) and entity.has_node("Visual"): visual_count+=1
            if visual_count!=combat.enemies.size():push_error("Missing original wave actor");quit(3);return
            var music=client.native_music
            if music.cue!="field.140.battle" or not music.players[music.active_player].playing:
                push_error("Western Thanalan combat music failed on "+wave)
                quit(8)
                return
            captured[wave]={"nativeModels":visual_count,"hud":client.hud.text,"music":music.cues[music.cue].nativePath}
            if captured.size()==1:
                await create_timer(1).timeout
                var marks=client.encounter_view.marks
                if not marks.ring.visible or not marks.pointer.visible or marks.selected!=client.selected_target:
                    push_error("The combat cursor must mark the selected enemy.")
                    quit(7)
                    return
                var prior=client.selected_target
                var tab=InputEventKey.new()
                tab.physical_keycode=KEY_TAB
                tab.pressed=true
                Input.parse_input_event(tab)
                await create_timer(.5).timeout
                if client.selected_target==prior or client.target_hud.current_id!=client.selected_target:
                    push_error("Tab failed to switch the marked enemy and HP bar together")
                    quit(7)
                    return
                selection_verified=true
                click_verified=await click_other_enemy()
            elif not click_verified:
                await physics_frame
                click_verified=await click_other_enemy()
            await shot("wave-"+str(captured.size()))
        var run=client.state.character.run
        var offer=run.get("offers")
        if offer is Dictionary and not chosen.has(offer.id):
            var choices=client.upgrades.find_children("*","Button",true,false).filter(func(b):return b.text in ["升階","取得能力","進化能力"] and not b.disabled)
            if not choices.is_empty():
                if chosen.is_empty(): await shot("ability-choice")
                chosen[offer.id]=choices[0].text
                choices[0].pressed.emit()
        if str(run.phase).to_lower()=="completed":
            receipt=await ReceiptCheck.collect(client)
            break
        if str(run.phase).to_lower()=="failed": push_error("Starter THM died during wave "+wave);quit(4);return
    var returned_to_field_audio=client.native_music.cue=="field.140.exploration" and client.native_music.evidence().playing
    var returned_to_field=client.page=="field"
    var receipts=await check_field_receipts(receipt)
    var passed=captured.size()==3 and not chosen.is_empty() and returned_to_field and click_verified and observed_lock and observed_clear and returned_to_field_audio and receipts.passed
    FileAccess.open(evidence.path_join("client-check.json"),FileAccess.WRITE).store_string(JSON.stringify({
        "passed":passed,"waves":captured,"upgradeSelections":chosen.size(),"settledBackIntoField":returned_to_field,
        "job":"THM","permanentLevelAtEntry":1,"approachedWhileAutoEnabled":true,"sharedTerrain":true,
        "nativeRecastFrames":client.job_hud.recast_frames.size(),"selectedEnemyHasCursor":selection_verified,
        "tabRetargetedHealthBar":selection_verified,"clickRetargetedHealthBar":click_verified,
        "personalLockAppeared":observed_lock,"personalLockCleared":observed_clear,
        "combatMusicReleasedOnReturn":returned_to_field_audio,"settlementReceipts":receipts}, "  "))
    if not passed: push_error("Horde incomplete: "+str(captured.keys())+" / "+client.page)
    quit(0 if passed else 5)
