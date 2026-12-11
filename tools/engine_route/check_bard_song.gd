extends "check_combat_controls.gd"

var observed={}
var first=""
var second=""

func run() -> void:
    var fixture=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    client=load("res://Main.tscn").instantiate()
    client.api.free(); client.api=RecordedApi.new()
    root.add_child(client)
    client.automated_check=true
    client.api.base_url=fixture.url
    client.api.token=fixture.people[0].token
    first=fixture.people[0].id
    buddy=preload("res://Authority.gd").new();root.add_child(buddy)
    buddy.base_url=fixture.url;buddy.token=fixture.people[1].token;second=fixture.people[1].id
    output=client.project_root.path_join("evidence/client/bard")
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for a in client.catalog.abilities:client.abilities[a.id]=a
    await client._choose_character(first)
    var j=client.journal
    var keyboard=InputEventKey.new()
    keyboard.keycode=KEY_J;keyboard.physical_keycode=KEY_J;keyboard.pressed=true
    root.push_input(keyboard);await process_frame
    if not check(j.visible and client.page=="town","town J opens journal"):await finish();return
    j.find_child("JournalTabJob",true,false).pressed.emit()
    var picker=j.find_child("QuestPicker",true,false)
    var index=picker.get_item_index(66621)
    if not check(index>=0,"Bard job quest offered"):await finish();return
    picker.select(index);picker.item_selected.emit(index)
    observed.questAtSelection=j.body.get_children().filter(func(n):return n is Label or n is Button).map(func(n):return n.text)
    observed.conditions={"msq":j.completed,"level":client.state.character.career.progress,"job":client.state.character.career.selectedJobId}
    if not await press(j,"MeetContact") or not await press(j,"AcceptQuest"):await finish();return
    if not await until(func():return j.find_child("AdvanceJobObjective",true,false)!=null,"native step list opened"):await finish();return
    var steps=[]
    for i in 4:
        var step=j.find_child("AdvanceJobObjective",true,false)
        if not check(step!=null,"present step "+str(i)):await finish();return
        steps.append(step.text)
        if i==3: await screenshot("quest-charm")
        step.pressed.emit()
        if not await until(func():return int(client.state.character.career.jobQuests["66621"].stepIndex)>i,"step "+str(i)+" submitted"):await finish();return
    if j.find_child("MeetContact",true,false):await press(j,"MeetContact")
    if not await press(j,"CompleteQuest"):await finish();return
    if not await until(func():return client.state.character.career.selectedJobId=="BRD","quest grants BRD in town"):await finish();return
    observed.steps=steps
    j.hide()
    var leader=await buddy.request("/api/command",{"kind":"enter","args":{"buildId":"cnj.foundation"},"requestId":buddy.operation_id(),"characterId":second})
    if not check(leader.get("accepted",false),"another owner enters dungeon"):await finish();return
    await client._command("party-join",{"partyId":leader.state.partyId,"buildId":"brd.foundation"})
    var gauge=client.job_hud.bard_gauge
    if not await until(func():return gauge.is_visible_in_tree(),"in combat native BRD gauge visible"):await finish();return
    if not await until(func():return client.party_list.entries.has(second) and client.party_list.entries[second].song.visible,"other owner receives the song"):await finish();return
    var active=actor_state(first)
    if not check(active.get("bardSong") is Dictionary and int(active.bardSong.expiresAt)-int(active.bardSong.startedAt)==2700 and gauge.countdown.text.contains("秒"),"original 45s timer bound to singer"):await finish();return
    var recipients=[]
    for m in client.state.members:
        var s=client.party_list.entries[m.actorId].song
        if s.visible and s.texture!=null and s.get_meta("source_id")==first: recipients.append(m.name)
    check(recipients.size()==4,"original 2217 icon on two players and two companions")
    var peer=await buddy.request("/api/state?characterId="+second)
    var ally=peer.combat.actors.filter(func(a):return a.id==second)[0]
    check(ally.statuses.any(func(s):return s.sourceStatusId==2217 and s.sourceId==first),"second account confirms aura")
    observed.recipients=recipients
    observed.timer=gauge.countdown.text
    observed.song=active.bardSong
    await screenshot("ballad-party")
    if await until(func():return gauge.pulse.is_visible_in_tree(),"a real Repertoire event pulses on the staff"):
        observed.charge=actor_state(first).arrowCharges
        await screenshot("ballad-repertoire")
    await finish()

func press(j:Control,id:String)->bool:
    var btn=j.find_child(id,true,false)
    if not check(btn!=null,id+" accessible"):return false
    btn.pressed.emit()
    await process_frame
    return true

func finish()->void:
    var filename="party-render.json" if DisplayServer.get_name()!="headless" else "party-check.json"
    var report={"passed":issues.is_empty(),"checks":results,"issues":issues,"observed":observed,"screenshots":shots}
    FileAccess.open(output.path_join(filename),FileAccess.WRITE).store_string(JSON.stringify(report,"  "))
    print("BARD ",JSON.stringify(issues))
    await release_client()
    quit(0 if issues.is_empty() else 1)
