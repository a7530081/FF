extends SceneTree

var client
var output: String
var failures: Array[String]=[]
var results: Dictionary={}
var captures: Dictionary={}
var render:=false

func _initialize() -> void:
    call_deferred("run")

func button(node: Node,key: String) -> bool:
    print("control ",key)
    var item=node.find_child(key,true,false) as Button
    if item==null or not item.is_visible_in_tree() or item.disabled:
        failures.append("Missing active control "+key)
        return false
    item.pressed.emit()
    return true

func until(check: Callable,label: String) -> bool:
    var timeout=Time.get_ticks_msec()+9000
    while not check.call() and Time.get_ticks_msec()<timeout: await process_frame
    if not check.call():
        failures.append(label+" · "+str(client.status.text))
        return false
    return true

func save_frame(key: String) -> void:
    if not render: return
    await RenderingServer.frame_post_draw
    await RenderingServer.frame_post_draw
    var image=client.get_viewport().get_texture().get_image()
    if image.save_png(output+"/"+key+".png")!=OK: failures.append("Capture "+key)
    else: captures[key]=[image.get_width(),image.get_height()]

func pose_sample(actor: Node3D) -> Array:
    var rig=actor.get_node(actor.get_meta("skeleton_path")) as Skeleton3D
    var sample=[]
    for i in rig.get_bone_count(): sample.append(rig.get_bone_pose_rotation(i))
    return sample

func cinematic(cut_id: int) -> void:
    var scene=client.story_scene
    if not scene.playing or scene.current_id!=cut_id:
        failures.append("No playing scene "+str(cut_id))
        return
    scene.set_process(false)
    var cue=scene.active.cues[0]
    var start=float(cue.frame)/30.0
    var window=float(cue.duration)/30.0
    scene.elapsed=start+window*0.12
    scene._pose()
    await process_frame
    var a=pose_sample(scene.speaker)
    scene.elapsed=start+window*0.74
    scene._pose()
    await process_frame
    var b=pose_sample(scene.speaker)
    var changed=0
    for i in a.size():
        if a[i].angle_to(b[i])>0.015: changed+=1
    if changed<2: failures.append("No verified character motion in "+str(cut_id))
    scene.elapsed=maxf(scene.elapsed,float(scene.active.get("subtitleFrame",0))/30.0+0.1)
    scene._pose()
    if str(scene.caption.text).is_empty(): failures.append("Missing source subtitle "+str(cut_id))
    results[str(cut_id)]={"actor":scene.active.speakerId,"speaker":scene.identity.text,"changedBoneRotations":changed,
        "clip":scene.active.cues[0].clip,"sourceLine":scene.caption.text}
    await save_frame("cut-"+str(cut_id))
    button(scene,"SkipCutscene")
    if scene.playing or not client.ui_root.visible: failures.append("Skip did not return to player UI")

func run() -> void:
    render=DisplayServer.get_name()!="headless"
    client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    output=client.project_root+"/evidence/client/story"
    DirAccess.make_dir_recursive_absolute(output)
    client.api.base_url="http://127.0.0.1:17669"
    for arg in OS.get_cmdline_user_args():
        if arg.begins_with("--authority="): client.api.base_url=arg.trim_prefix("--authority=")
    var session=await client.api.request("/api/session",{})
    if not session.has("token"):
        push_error(client.api.last_error)
        quit(2)
        return
    client.api.token=session.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    print("verified catalogs: ",client.catalog.get("jobQuests",[]).size())
    for spec in [["THM",66130,188],["CNJ",65575,29],["MRD",65643,202]]:
        await client._show_characters()
        client._show_create()
        var picker=client.panel.find_child("StarterJob",true,false)
        for i in picker.item_count:
            if str(picker.get_item_metadata(i))==spec[0]:
                picker.select(i)
                picker.item_selected.emit(i)
        client.panel.find_child("CharacterName",true,false).text="旅者"+str(spec[0])
        if not button(client.panel,"CreateCharacter") or not await until(func(): return client.page=="town","Create "+spec[0]): break
        if not button(client.panel,"OpenJournal"): break
        var journal=client.journal
        if journal.selected!=spec[1]: failures.append("Origin MSQ "+spec[0]); break
        button(journal,"MeetContact")
        if spec[0]=="THM": await save_frame("journal-main")
        if not button(journal,"AcceptQuest") or not await until(func(): return client.state.mainScenario.activeQuestId==spec[1],"MSQ acceptance"): break
        journal.hide()
        var visitor=preload("res://ClientRunCheck.gd").new()
        if not await visitor._visit(client,"quest"):
            failures.append("Failed to reach source city guildmaster")
            break
        if not button(client.panel,"TalkQuestContact") or not button(journal,"CompleteQuest"): break
        if not await until(func(): return client.story_scene.playing,"MSQ hand-in and source scene"): break
        await cinematic(int(spec[2]))
        await process_frame
        button(journal,"JournalTabArchive")
        if not button(journal,"ReplayQuestScene"): break
        button(client.story_scene,"SkipCutscene")
        await process_frame
        button(journal,"JournalTabJob")
        await process_frame
        var picks=journal.find_child("QuestPicker",true,false)
        var first=0
        for q in client.catalog.jobQuests:
            if q.baseJobId==spec[0] and q.requiredLevel==1 and q.kind=="class":
                first=int(q.questId)
                break
        if first==0: failures.append("Missing Lv1 job quest"); break
        var index=picks.get_item_index(first)
        if index<0: failures.append("Missing job quest in class tab "+str(first)); break
        picks.select(index)
        picks.item_selected.emit(index)
        if not button(journal,"MeetContact"): break
        if spec[0]=="THM": await save_frame("journal-job")
        if not button(journal,"AcceptQuest") or not await until(func(): return client.state.character.career.jobQuests.has(str(first)),"Job acceptance"): break
        var receiver=journal.find_child("MeetContact",true,false)
        if receiver: receiver.pressed.emit()
        if not button(journal,"CompleteQuest") or not await until(func(): return client.state.character.career.jobQuests[str(first)].status=="completed","Job delivery"): break
        results[spec[0]]={"msq":spec[1],"jobQuest":first,"physicalResident":int(client.town.residents.quest.baseId),"archiveReplay":true}
    var coverage={}
    if client.page=="town":
        # The archive preview uses an in-memory snapshot. The three origin hand-ins
        # above go through the normal authority and prove that actual completion unlocks replay.
        client.set_process(false)
        await until(func(): return not client.polling,"Drain the last authority refresh before the archive preview")
        var preview=client.state.duplicate(true)
        var selection={}
        for chapter in client.journal.chapters:
            var clips=[]
            for quest in chapter.quests:
                var cut_id=client.journal._playable_cut(int(quest.id),quest)
                if cut_id:
                    clips.append(cut_id)
                    if not results.has(str(cut_id)):
                        selection[int(quest.id)]=cut_id
                        preview.mainScenario.completedQuestIds.append(int(quest.id))
            coverage[chapter.id]=clips
            if clips.is_empty(): failures.append("Chapter without a rendered excerpt: "+str(chapter.id))
        client.journal.sync_data(client.adventure,client.catalog,preview,client.story_scene.entries)
        client.journal.open_journal()
        button(client.journal,"JournalTabArchive")
        for quest_id in selection:
            var picker=client.journal.find_child("QuestPicker",true,false)
            var position=picker.get_item_index(quest_id)
            if position<0: failures.append("Missing archive quest "+str(quest_id)); continue
            picker.select(position)
            picker.item_selected.emit(position)
            if not button(client.journal,"ReplayQuestScene"): break
            await cinematic(selection[quest_id])
            await process_frame
        client.journal.sync_data(client.adventure,client.catalog,client.state,client.story_scene.entries)
    if coverage.size()!=12: failures.append("Expected 12 source chapters")
    var report={"authority":"isolated localhost authority /api/command","archivePreview":"In-memory completion fixture for the later chapters; origin hand-ins run on the live authority.",
        "render":render,"chapters":coverage,"results":results,"captures":captures,"failures":failures}
    var file=FileAccess.open(output+("/client-render-check.json" if render else "/client-headless-check.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify(report,"  "))
    file.close()
    print(JSON.stringify(report))
    client.native_music.select_cue("","")
    await create_timer(0.6).timeout
    client.queue_free()
    await process_frame
    quit(0 if failures.is_empty() else 1)
