extends SceneTree

var client
var preview
var evidence: String
var result: Dictionary={}
var failure: String=""

func _initialize() -> void: call_deferred("run_check")

func check(condition: bool,message: String) -> void:
    if not condition and failure.is_empty():
        failure=message
        push_error(message)

func verify_preview_hud() -> void:
    var hud=client.target_hud
    var row=preview.current_row()
    check(hud.visible and hud.selected_name.text==row.name,"Field target name was not shown")
    check(row.health>0 and hud.hp_value.visible and hud.hp_value.text=="%d / %d"%[row.health,row.maxHealth],"Field HP did not match the authority")
    check(not hud.chooser.visible and not hud.right.visible and not hud.windup.visible and hud.current_id.is_empty(),"Field preview leaked battle widgets")

func settle_view() -> void:
    for i in 4: await process_frame

func screenshot(name: String) -> void:
    if DisplayServer.get_name()=="headless": return
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png(evidence.path_join(name+".png"))

func press(key: int,reverse: bool=false) -> void:
    var event=InputEventKey.new()
    event.physical_keycode=key
    event.keycode=key
    event.shift_pressed=reverse
    for down in [true,false]:
        event.pressed=down
        root.push_input(event,true)
    await settle_view()

func click_screen(point: Vector2) -> void:
    var motion=InputEventMouseMotion.new()
    motion.position=point
    motion.global_position=point
    root.push_input(motion,true)
    for down in [true,false]:
        var mouse=InputEventMouseButton.new()
        mouse.button_index=MOUSE_BUTTON_LEFT
        mouse.position=point
        mouse.global_position=point
        mouse.pressed=down
        root.push_input(mouse,true)
        await physics_frame
    await settle_view()

func run_check() -> void:
    var f=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check=true
    client.api.base_url=f.baseUrl
    client.api.token=f.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for a in client.catalog.abilities: client.abilities[a.id]=a
    client.character_id=f.characterId
    await client._poll()
    if client.page!="field": push_error("Field entry failed");quit(1);return
    evidence=client.project_root.path_join("evidence/client/field")
    var field=client.field_world
    preview=field.target_preview
    await create_timer(1.0).timeout
    check(preview.pack_members.size()==3 and preview.residents.size()==6,"Missing actual first-wave group and independent targets")
    check(preview.selected in preview.pack_members and not preview.pinned,"Approaching did not select a real group member")
    check(preview.marks.ring.visible and preview.marks.pointer.visible,"No original selection art on approached target")
    check(preview.linked_to.size()==2 and preview.ribbon.get_surface_count()==1,"No pair of enemy-to-enemy links on group selection")
    result["nearbyMember"]=preview.selected
    result["linkedMembers"]=preview.linked_to.duplicate()
    verify_preview_hud()
    result["groupHud"]={"name":client.target_hud.selected_name.text,"hp":client.target_hud.hp_value.text}
    await screenshot("aggro-group-preview")
    await press(KEY_ESCAPE)
    check(preview.selected.is_empty() and preview.linked_to.is_empty() and not preview.marks.ring.visible,"Escape failed to clear selection and links")
    check(not client.target_hud.visible,"Escape left target info visible")
    await client._poll()
    await settle_view()
    check(preview.selected.is_empty(),"Polling reacquired a dismissed selection at the same position")
    await client._command("field-auto",{"enabled":false})
    check(preview.selected.is_empty(),"Manual controls acquired an unselected enemy")
    var member=preview.pack_members[0]
    var pos=client.camera.unproject_position(preview._center(preview.residents[member].actor))
    await click_screen(pos)
    check(preview.selected==member and preview.pinned and preview.linked_to.size()==2,"Physical mouse click missed the group member or its links")
    result["clickedMember"]=preview.selected
    await screenshot("aggro-group-selected")
    var others=preview.linked_to.duplicate()
    var current=preview.selected
    await press(KEY_TAB)
    check(preview.selected!=current and preview.pinned,"Tab did not select another visible enemy")
    await press(KEY_TAB,true)
    check(preview.selected==current,"Shift+Tab failed to select previous visible enemy")
    for i in 8:
        if preview.selected.begins_with("wild."): break
        await press(KEY_TAB)
    check(preview.selected.begins_with("wild.") and preview.linked_to.is_empty() and preview.marks.pointer.visible,"Independent enemy incorrectly joined the group or lost its target cursor")
    result["selectedSingle"]=preview.selected
    verify_preview_hud()
    result["singleHud"]={"id":preview.current_row().id,"name":client.target_hud.selected_name.text,"hp":client.target_hud.hp_value.text}
    await screenshot("aggro-single-selected")
    var empty=Vector2(root.get_visible_rect().size.x*.19,root.get_visible_rect().size.y*.28)
    await click_screen(empty)
    check(preview.selected.is_empty() and preview.linked_to.is_empty() and not preview.marks.pointer.visible,"Clicking empty terrain did not clear selection and its cursor")
    check(not client.target_hud.visible,"Clicking empty terrain left the preview open")
    await screenshot("aggro-cleared")
    await click_screen(pos)
    check(preview.selected==member and preview.linked_to==others,"Click failed to restore the same two group links")
    await client._command("field-leave",{})
    check(client.page=="town" and not client.target_hud.visible,"Returning to town left field target info visible")
    await client._command("field-enter",{"zoneId":140})
    preview=client.field_world.target_preview
    check(not client.target_hud.visible and preview.selected.is_empty(),"Re-entered the field with stale target info")
    # Approach through the same ordinary control path, then enter the real encounter with E.
    for i in 28:
        var me=client.state.field.people.filter(func(p):return p.id==client.character_id)[0]
        if client.state.field.contact!=null: break
        var delta=Vector2(client.state.field.pack.x-me.x,client.state.field.pack.z-me.z).normalized()
        await client._command("field-move",{"x":delta.x,"z":delta.y})
        await create_timer(.16).timeout
    if client.state.field.contact==null: check(false,"Could not enter pack contact")
    else:
        await client._command("field-move",{"x":0,"z":0})
        await press(KEY_E)
        for i in 50:
            if client.page=="dungeon": break
            await create_timer(.05).timeout
        if client.page!="dungeon": check(false,"Manual E entry failed")
        else:
            var battle_ids=[]
            for foe in client.state.combat.enemies: battle_ids.append(str(foe.id))
            result["encounterRoster"]=battle_ids
            check(preview.pack_members.all(func(id):return id in battle_ids),"Marked residents did not become the actual first-wave enemies")
            check(not preview.is_visible_in_tree() and preview.linked_to.is_empty(),"Field lines leaked into combat")
            check(client.target_hud.visible and client.target_hud.chooser.visible,"Combat did not regain target and enemy-list controls")
            await click_screen(client.target_hud.chooser.get_global_rect().get_center())
            check(client.target_hud.popup.visible,"Combat enemy list did not open")
            var first_enemy=client.encounter_view.buttons[battle_ids[0]]
            await screenshot("aggro-combat-list")
            result["combatList"]={"button":str(first_enemy.get_global_rect()),"popup":str(client.target_hud.popup.get_global_rect()),"buttonVisible":first_enemy.is_visible_in_tree()}
            first_enemy.pressed.connect(func(): result["combatList"]["buttonPressed"]=true)
            client.encounter_view.target_requested.connect(func(id): result["combatList"]["targetRequested"]=id)
            await click_screen(first_enemy.get_global_rect().get_center())
            for i in 20:
                if client.target_hud.current_id==battle_ids[0]: break
                await create_timer(.05).timeout
            result["combatList"]["afterSelection"]=client.target_hud.current_id
            result["combatList"]["popupAfterClick"]=client.target_hud.popup.visible
            result["combatList"]["status"]=client.status.text
            check(client.target_hud.current_id==battle_ids[0],"Combat enemy list did not select a valid combat target")
            await screenshot("aggro-combat-selected")
    result["passed"]=failure.is_empty()
    result["failure"]=failure
    var file=FileAccess.open(evidence.path_join("aggro-interaction.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify(result,"  "))
    file.close()
    client.set_process(false)
    client.encounter_view.reset_run()
    client.spell_effects.clear()
    client.native_music.select_cue("","")
    await create_timer(.6).timeout
    client.queue_free()
    await process_frame
    quit(0 if failure.is_empty() else 2)
