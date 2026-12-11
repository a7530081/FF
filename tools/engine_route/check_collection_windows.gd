extends SceneTree

const Test=preload("res://ClientTestInput.gd")
const Walk=preload("res://ClientRunCheck.gd")
const Gear=preload("res://GearRoom.gd")
var checks={}
var output: String

func _initialize() -> void: call_deferred("verify")

func capture(name: String) -> void:
    await process_frame
    await RenderingServer.frame_post_draw
    checks[name]=root.get_texture().get_image().save_png(output.path_join(name+".png"))==OK

func matches_part(texture: Texture2D,project: String,part: String) -> bool:
    return texture!=null and texture.get_image().get_data()==Image.load_from_file(project.path_join("state/conversion-cache/ui/windows/"+part+".png")).get_data()

func verify() -> void:
    var f=JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0]))
    var client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    output=client.project_root.path_join("evidence/client/collection-windows")
    DirAccess.make_dir_recursive_absolute(output)
    client.automated_check=true
    client.api.base_url=f.url
    client.api.token=f.token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for a in client.catalog.abilities: client.abilities[a.id]=a
    await client._choose_character(f.character)
    checks.gear_open=await Walk.new()._visit(client,"gear")
    var rooms=client.panel.find_children("*","VBoxContainer",true,false).filter(func(n):return n.get_script()==Gear)
    if rooms.is_empty(): quit(2); return
    var room=rooms[0]
    var filter=room.slot_filter
    checks.armoury_frame=matches_part(client.backdrop.get_theme_stylebox("panel").texture,client.project_root,"frame")
    checks.dropdown=matches_part(filter.get_theme_stylebox("normal").texture,client.project_root,"dropdown")
    for i in filter.item_count:
        if filter.get_item_metadata(i)=="head":
            checks.head_selected=await Test.select_option(client,filter,i)
            break
    checks.head_only=room.selection.item_count==1 and room.selection.get_selected_metadata()=="item.2655.d5"
    checks.native_item_icon=room.selection.get_item_icon(0)!=null
    await capture("armoury-head")
    client.journal.open_journal()
    var journal=client.journal
    checks.journal_frame=matches_part(journal.get_theme_stylebox("panel").texture,client.project_root,"frame")
    checks.scroll_thumb=matches_part(journal.scroll.get_v_scroll_bar().get_theme_stylebox("grabber").texture,client.project_root,"scroll")
    var job_tab=journal.find_child("JournalTabJob",true,false)
    checks.job_tab=await Test.click(client,job_tab)
    var picker=journal.find_child("QuestPicker",true,false)
    for i in picker.item_count:
        if picker.get_item_id(i)==65883:
            picker.select(i)
            picker.item_selected.emit(i)
            await process_frame
            checks.quest_selected=journal.selected==65883
            break
    var preview=journal.find_child("QuestRewardPreview",true,false)
    if preview!=null:
        checks.reward_preview=await Test.click(client,preview)
        var box=journal.find_child("QuestRewardItems",true,false)
        var labels=box.find_children("*","Label",true,false).map(func(n):return n.text)
        checks.section_strip=matches_part(box.get_child(0).get_theme_stylebox("normal").texture,client.project_root,"section")
        checks.reward_lines=labels
        checks.reward_groups="固定獎勵" in labels and "任選一項" in labels and "獸骨長杖　×1" in labels
        checks.reward_icons=box.find_children("*","TextureRect",true,false).size()==6
        await capture("quest-rewards")
    else: checks.reward_preview=false
    journal.hide()
    await client._command("field-enter",{"zoneId":140})
    checks.mount_menu=client.field_world.shortcut(KEY_M)
    var rides=client.adventure.rides.mounts
    var buttons=client.panel.find_children("*","Button",true,false)
    var button_to_click
    for ride in rides:
        var found=buttons.filter(func(b):return b.text.begins_with(ride.name))
        var path=client.project_root.path_join("state/conversion-cache/mounts/icons/%06d.png"%int(ride.iconId))
        checks[str(ride.name)]=found.size()==1 and found[0].icon!=null and found[0].icon.get_image().get_data()==Image.load_from_file(path).get_data()
        if int(ride.id)==15 and not found.is_empty(): button_to_click=found[0]
    await capture("mount-guide")
    if button_to_click!=null:
        var common_button=client.panel.find_child("ToggleFavoriteMount",true,false)
        checks.mount_button=matches_part(common_button.get_theme_stylebox("normal").texture,client.project_root,"button")
        await Test.click(client,button_to_click)
        for attempt in 30:
            if client.state.field.people.any(func(p):return p.id==client.character_id and int(p.mountId)==15): break
            await create_timer(.1).timeout
    checks.summoned=client.state.field.people.any(func(p):return p.id==client.character_id and int(p.mountId)==15)
    var file=FileAccess.open(output.path_join("check.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify({"checks":checks,"fixture":"Isolated character with headgear and four mount quest completions."},"  "))
    file.close()
    print(checks)
    quit(0 if not false in checks.values() else 1)
