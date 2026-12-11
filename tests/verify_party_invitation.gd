extends SceneTree

const Controls=preload("res://ClientTestInput.gd")
const Walk=preload("res://ClientRunCheck.gd")
var client
var f: Dictionary
var checks: Array[String]=[]

func _initialize(): call_deferred("verify")

func require_ok(ok: bool,what: String) -> bool:
    if ok: checks.append(what)
    else:
        push_error("%s: %s"%[f.role,what])
        quit(1)
    return ok

func ready_file(name_: String,text: String="ready") -> void:
    FileAccess.open(f.directory.path_join(name_),FileAccess.WRITE).store_string(text)

func wait_for(predicate: Callable,seconds: int) -> bool:
    var end=Time.get_ticks_msec()+seconds*1000
    while Time.get_ticks_msec()<end:
        if predicate.call(): return true
        await create_timer(.08).timeout
    return false

func shot(name_: String) -> void:
    await process_frame
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png(f.evidence.path_join(name_+".png"))

func verify() -> void:
    f=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    client.automated_check=true
    client.api.base_url=f.url
    client.api.token=f.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities:client.abilities[ability.id]=ability
    await client._choose_character(f.id)
    if not require_ok(await Walk.new()._visit(client,"route"),"walked to native duty contact"):return
    if f.role=="leader":
        var route=client.panel.find_child("DungeonRoute",true,false)
        var index=-1
        for i in route.item_count:
            if route.get_item_metadata(i)=="windcut.quarry":index=i
        if not require_ok(index>=0,"quarry available at duty counter"):return
        if route.selected!=index:
            await Controls.select_option(client,route,index)
        if not require_ok(await wait_for(func():return FileAccess.file_exists(f.directory.path_join("guest-ready")),45),"guest ready at other city's duty counter"):return
        var enter: Array=client.panel.find_children("*","Button",true,false).filter(func(b):return b.text.begins_with("出發 ·"))
        if not require_ok(enter.size()==1 and await Controls.click(client,enter[0]),"clicked warrior dungeon entry"):return
        if not require_ok(await wait_for(func():return client.page=="dungeon",15),"warrior entered the dungeon"):return
        if not require_ok(await Controls.click(client,client.job_hud.tactics_button),"opened combat tactics"):return
        var copy=client.tactics_menu.copy_code
        var pressed: bool=await Controls.click(client,copy)
        if not pressed or DisplayServer.clipboard_get()!=client.state.partyId:
            print("COPY UI ",JSON.stringify({"pressed":pressed,"buttonText":copy.text,"visible":copy.is_visible_in_tree(),
                "rect":str(copy.get_global_rect()),"phase":client.state.character.run.phase,"route":client.state.character.run.dungeonId,
                "tactics":client.tactics_menu.visible,"buttonCodeMatches":client.tactics_menu.party_code==client.state.partyId,
                "hovered":str(client.get_viewport().gui_get_hovered_control())}))
            await shot("copy-debug")
            require_ok(false,"copied exact authority party code")
            return
        checks.append("copied exact authority party code")
        ready_file("copied",client.state.partyId)
        await shot("leader-copied")
        client.tactics_menu.hide()
    else:
        var toggle=client.panel.find_child("OpenPartyJoin",true,false)
        if not require_ok(await Controls.click(client,toggle),"opened join form at duty counter"):return
        var code=client.panel.find_child("PartyCodeInput",true,false)
        var join=client.panel.find_child("JoinParty",true,false)
        if not require_ok(code.has_focus() and join.disabled,"focused empty field disables joining"):return
        await Controls.type_name(client,code,"missing-party")
        if not require_ok(await Controls.click(client,join),"submitted a nonexistent code"):return
        if not require_ok(await wait_for(func():return client.status.text.contains("找不到這支隊伍"),5) and client.page=="town","rejected code leaves the character at the counter with a readable error"):return
        await shot("guest-invalid-code")
        code.grab_focus()
        code.select_all()
        ready_file("guest-ready")
        if not require_ok(await wait_for(func():return FileAccess.file_exists(f.directory.path_join("copied")),45),"leader shared their party code"):return
        for pressed in [true,false]:
            var paste=InputEventKey.new()
            paste.keycode=KEY_V
            paste.physical_keycode=KEY_V
            paste.ctrl_pressed=true
            paste.pressed=pressed
            client.get_viewport().push_input(paste,true)
        await process_frame
        if not require_ok(code.text==FileAccess.get_file_as_string(f.directory.path_join("copied")) and not join.disabled and client.status.text.is_empty(),"pasted the corrected code with Ctrl+V and cleared the previous error"):return
        await shot("guest-counter")
        if not require_ok(await Controls.click(client,join),"clicked join with white mage build"):return
    if not require_ok(await wait_for(func():return client.page=="dungeon" and client.state.members.filter(func(m):return not m.isAi).size()==2,25),"both real actors received from authority"):return
    if not require_ok(client.party_list.visible and client.party_list.rows.get_child_count()==client.state.members.size(),"party list shows all participants"):return
    await shot(f.role+"-party")
    var real=client.state.members.filter(func(m):return not m.isAi).map(func(m):return m.jobId)
    real.sort()
    var result={"checks":checks,"role":f.role,"characterId":f.id,"job":f.job,"partyId":client.state.partyId,
        "realMembers":real,"build":client.state.character.run.buildId,"route":client.state.character.run.dungeonId,
        "encounter":client.state.combat.encounterId,"nativeUiRows":client.party_list.rows.get_child_count()}
    ready_file(f.role+".result",JSON.stringify(result))
    quit(0)
