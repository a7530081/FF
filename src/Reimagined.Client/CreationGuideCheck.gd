extends RefCounted

const TestInput=preload("ClientTestInput.gd")
const EXPECTED={
    "starter":["GLA","PGL","MRD","LNC","ARC","CNJ","THM","ACN"],
    "guild":["ROG"],
    "job":["PLD","MNK","WAR","DRG","BRD","WHM","BLM","SMN","SCH","NIN","MCH","DRK","AST","SAM","RDM","BLU","GNB","DNC","RPR","SGE","VPR","PCT"],
    "trade":["CRP","BSM","ARM","GSM","LTW","WVR","ALC","CUL","MIN","BTN","FSH"]}
const PLAYABLE=["THM","MRD","CNJ","ARC"]

var failures: Array[String]=[]
var groups={}
var blocked={}
var evidence: String

func check(condition: bool,message: String) -> void:
    if not condition and message not in failures: failures.append(message)

func screenshot(client: Node,id: String) -> void:
    if DisplayServer.get_name()=="headless": return
    await RenderingServer.frame_post_draw
    client.get_viewport().get_texture().get_image().save_png(evidence.path_join(id+".png"))

func select_entry(client: Node,entries: ItemList,index: int) -> bool:
    entries.grab_focus()
    var selected=entries.get_selected_items()
    if selected.is_empty(): return false
    var current=int(selected[0])
    var direction=KEY_DOWN if current<index else KEY_UP
    for step in absi(current-index):
        TestInput.key(client.get_viewport(),direction)
        await client.get_tree().process_frame
    var now=entries.get_selected_items()
    return now.size()==1 and now[0]==index

static func inspect_preview(client: Node,job: String,city: String) -> Dictionary:
    var district=client.panel.find_child("OriginDistrict",true,false)
    var expected=Image.load_from_file(client.project_root.path_join("state/conversion-cache/towns/"+city+"/district-preview.png"))
    var city_matches=is_instance_valid(district) and district.visible and district.texture!=null and expected!=null and expected.get_data()==district.texture.get_image().get_data()
    var model: Node3D=client.actors.preview
    var animator: AnimationPlayer=model.get_node(model.get_meta("animation_player_path"))
    var pose=client.panel.find_child("PreviewPose",true,false)
    var before_pose=animator.current_animation
    await TestInput.click(client,pose)
    var after_pose=animator.current_animation
    var expected_pose="idle" if before_pose=="move_forward" else "move_forward"
    var began=animator.current_animation_position
    await client.get_tree().create_timer(.20).timeout
    var played=after_pose==expected_pose and animator.current_animation_position>began
    var viewport=client.get_viewport()
    var point=viewport.get_visible_rect().size*.5
    var before_rotation=model.rotation.y
    var before_zoom=client.camera.position
    var mouse=InputEventMouseButton.new()
    mouse.position=point
    mouse.button_index=MOUSE_BUTTON_RIGHT
    mouse.pressed=true
    viewport.push_input(mouse,true)
    var motion=InputEventMouseMotion.new()
    motion.relative=Vector2(56,0)
    motion.position=point+motion.relative
    viewport.push_input(motion,true)
    mouse.position=motion.position
    mouse.pressed=false
    viewport.push_input(mouse,true)
    mouse.button_index=MOUSE_BUTTON_WHEEL_UP
    mouse.pressed=true
    viewport.push_input(mouse,true)
    mouse.pressed=false
    viewport.push_input(mouse,true)
    await client.get_tree().process_frame
    var rotated=absf(model.rotation.y-before_rotation)>.2
    var zoomed=client.camera.position.distance_to(before_zoom)>.1
    if DisplayServer.get_name()!="headless":
        await RenderingServer.frame_post_draw
        viewport.get_texture().get_image().save_png(client.project_root.path_join("evidence/client/creation/starter-"+job.to_lower()+".png"))
    return {"passed":city_matches and played and rotated and zoomed,"locationArtMatches":city_matches,
        "poseBefore":before_pose,"poseAfter":after_pose,"animationAdvanced":played,"dragRotated":rotated,"wheelZoomed":zoomed}

func verify(client: Node) -> Dictionary:
    evidence=client.project_root.path_join("evidence/client/creation")
    DirAccess.make_dir_recursive_absolute(evidence)
    await client._show_characters()
    var enter_buttons=client.panel.find_children("*","Button",true,false).filter(func(b):return b.text=="建立角色")
    if enter_buttons.is_empty() or not await TestInput.click(client,enter_buttons[0]):
        return {"passed":false,"failures":["Could not click the character creation entry"]}
    var starter=client.panel.find_child("StarterJob",true,false)
    var toggle=client.panel.find_child("JobGuideToggle",true,false)
    var guide=client.find_child("JobGuide",true,false)
    if not is_instance_valid(guide) or not is_instance_valid(toggle) or not is_instance_valid(starter):
        return {"passed":false,"failures":["Missing creation controls"]}
    var data_file=client.project_root.path_join("config/jobs/creation-guide.json")
    if not FileAccess.file_exists(data_file): return {"passed":false,"failures":["Missing TC creation guide data"]}
    var data=JSON.parse_string(FileAccess.get_file_as_string(data_file))
    var rows={}
    for row in data.entries: rows[row.id]=row
    var starter_state={}
    for i in starter.item_count:
        var id=str(starter.get_item_metadata(i))
        starter_state[id]={"enabled":not starter.is_item_disabled(i),"name":starter.get_item_text(i),"icon":starter.get_item_icon(i)!=null}
        check(starter_state[id].enabled==(id in PLAYABLE) and starter_state[id].icon,"Creation availability/icon mismatch for "+id)
    check(starter_state.size()==8,"Expected eight original starter classes")
    var selected_id = str(starter.get_selected_metadata())
    for id in EXPECTED.starter: check(starter_state.has(id),"Missing original starter "+id)
    check(not guide.visible and await TestInput.click(client,toggle) and guide.visible,"The guide did not open from its control")
    var group=guide.find_child("Group",true,false)
    var entries=guide.find_child("Entries",true,false)
    var detail=guide.find_child("Detail",true,false)
    var apply=guide.find_child("ApplyJob",true,false)
    if not is_instance_valid(group) or not is_instance_valid(entries) or not is_instance_valid(detail) or not is_instance_valid(apply):
        return {"passed":false,"failures":["Missing guide selection, detail or apply controls"]}
    for group_index in group.item_count:
        var category=str(group.get_item_metadata(group_index))
        groups[category]={}
        if not await TestInput.select_option(client,group,group_index):
            check(false,"Could not operate category dropdown for "+category)
            continue
        for i in entries.item_count:
            var id=str(entries.get_item_metadata(i))
            if not await select_entry(client,entries,i) or not rows.has(id):
                check(false,"Could not select original guide row "+id)
                continue
            var text=detail.get_parsed_text()
            var row=rows[id]
            var allows=apply.is_visible_in_tree()
            var item_icon=entries.get_item_icon(i)
            var icon_path=client.project_root.path_join("state/conversion-cache/creation/jobs/"+id+".png")
            var original_icon=Image.load_from_file(icon_path) if FileAccess.file_exists(icon_path) else null
            var native_match=original_icon!=null and item_icon!=null and item_icon.get_image().get_data()==original_icon.get_data()
            check(native_match,"Native displayed icon mismatch for "+id)
            check(str(row.name) in text and str(row.role) in text,"Missing name/role for "+id)
            for field in ["city","requires","changes"]:
                if row.get(field,"")!="": check(str(row[field]) in text,"Missing "+field+" for "+id)
            for advance in row.get("advancesTo",[]): check(str(rows[advance].name) in text,"Missing profession path "+id+" to "+str(advance))
            check(allows==(id in PLAYABLE),"Guide applied an unavailable class or hid a playable class: "+id)
            check(str(starter.get_selected_metadata())==selected_id,"Inspecting "+id+" changed the selected starter")
            groups[category][id]={"detail":text,"canApply":allows,"nativeIcon":native_match}
            if id in ["ACN","PCT","ROG","FSH"]: await screenshot(client,"guide-"+id.to_lower())
        check(category in EXPECTED and groups[category].size()==EXPECTED.get(category,[]).size(),"Incorrect count in "+category)
        for id in EXPECTED.get(category,[]): check(groups[category].has(id),"Missing class in "+category+": "+id)
    check(groups.size()==4,"Incorrect number of guide categories")
    var branched=groups.get("starter",{}).get("ACN",{}).get("detail","")
    check("召喚" in branched and "學者" in branched,"Arcanist's two job paths are not visible")
    for spec in [["BLM",30],["DRK",50],["PCT",80]]:
        var text=str(groups.get("job",{}).get(spec[0],{}).get("detail",""))
        check(str(spec[1]) in text,"Missing prerequisite level for "+str(spec[0]))
    var group_index=-1
    for i in group.item_count:
        if group.get_item_metadata(i)=="starter": group_index=i
    var applied=false
    if await TestInput.select_option(client,group,group_index):
        var intended="MRD" if selected_id!="MRD" else "CNJ"
        for i in entries.item_count:
            if entries.get_item_metadata(i)==intended and await select_entry(client,entries,i):
                applied=await TestInput.click(client,apply) and not guide.visible and starter.get_selected_metadata()==intended
                break
    check(applied,"ApplyJob did not select the inspected playable class")
    await screenshot(client,"creation")
    var before=await client.api.request("/api/characters")
    for id in ["GLA","ROG","PCT","FSH"]:
        var attempt=await client.api.request("/api/characters",{"jobId":id,"name":"圖鑑檢查","requestId":client.api.operation_id()})
        blocked[id]=not attempt.has("career")
        check(blocked[id],"Authority allowed an unavailable initial class "+id)
    var after=await client.api.request("/api/characters")
    check(before.get("characters",[]).size()==after.get("characters",[]).size(),"Browsing or invalid submission created a career")
    var result={"passed":failures.is_empty(),"failures":failures,"starterOptions":starter_state,"categories":groups,
        "applyChangedStarter":applied,"authorityRejected":blocked}
    var out=FileAccess.open(evidence.path_join("guide-check.json"),FileAccess.WRITE)
    out.store_string(JSON.stringify(result,"  "))
    return result
