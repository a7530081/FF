extends SceneTree

const Controls=preload("res://ClientTestInput.gd")
var checks={}
var evidence: String

func _initialize(): call_deferred("verify")

func visible_frame() -> Image:
    await process_frame
    await RenderingServer.frame_post_draw
    return root.get_texture().get_image()

func cyan_edge(image: Image,button: Button) -> int:
    var bounds=Rect2i(button.get_global_rect())
    var count=0
    # The native 112px tile includes transparent padding around the blue rim.
    var band=ceili(bounds.size.y*.16)
    for x in range(bounds.position.x,bounds.end.x):
        for y in range(bounds.position.y,bounds.end.y):
            if bounds.grow(-band).has_point(Vector2i(x,y)): continue
            var c=image.get_pixel(x,y)
            if c.b>.74 and c.g>.45 and c.g>c.r+.14 and c.b>c.g+.04: count+=1
    return count

func marked(button: Button) -> bool:
    return button.button_pressed and button.get_node("ChosenFrame").is_visible_in_tree()

func verify():
    var client=load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    evidence=client.project_root.path_join("evidence/client/creation")
    client.automated_check=true
    for arg in OS.get_cmdline_user_args():
        if arg.begins_with("--authority="): client.api.base_url=arg.trim_prefix("--authority=")
    client.api.token=(await client.api.request("/api/session",{})).token
    client.catalog=await client.api.request("/api/catalog")
    client.adventure=await client.api.request("/api/adventure")
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    await client._show_characters()
    var create=client.panel.find_children("*","Button",true,false).filter(func(b): return b.text=="建立角色")
    checks.create=not create.is_empty() and await Controls.click(client,create[0]) and client.page=="create"
    checks.open=await Controls.click(client,client.panel.find_child("CustomizeAppearance",true,false))
    var editor=client.appearance_panel
    var face: Button=editor.grid.get_node("faceId_4")
    var initial: Image=await visible_frame()
    var old_count=cyan_edge(initial,face)
    checks.face_four_columns=editor.grid.columns==4 and editor.grid.get_child_count()==7
    checks.face_click=await Controls.click(client,face) and int(client.actors.preview.get_meta("appearance_face"))==4
    var face_image: Image=await visible_frame()
    var new_count=cyan_edge(face_image,face)
    checks.face_rendered_glow=new_count>old_count+18 and marked(face) and not marked(editor.grid.get_child(0))
    checks.face_capture=face_image.save_png(evidence.path_join("native-face-grid.png"))==OK
    checks.hair_open=await Controls.select_option(client,editor.group,1)
    var hair: Button=editor.grid.get_node("hairId_4")
    checks.hair_five_columns=editor.grid.columns==5 and editor.grid.get_child_count()==53
    checks.hair_click=await Controls.click(client,hair) and int(client.actors.preview.get_meta("appearance_hair"))==4
    var hair_image: Image=await visible_frame()
    checks.hair_rendered_glow=marked(hair) and cyan_edge(hair_image,hair)>18
    checks.hair_capture=hair_image.save_png(evidence.path_join("native-hair-grid.png"))==OK
    var last: Button=editor.grid.get_child(-1)
    var last_id=int(str(last.name).trim_prefix("hairId_"))
    editor.scroll.ensure_control_visible(last)
    await process_frame
    checks.scrolled_hair=await Controls.click(client,last) and int(client.preview_appearance.hairId)==last_id and marked(last)
    var done=editor.find_child("ConfirmAppearance",true,false)
    var confirm_file=client.project_root.path_join("state/conversion-cache/creation/appearance-panel/confirm.png")
    checks.native_confirm=done.icon!=null and done.icon.get_image().get_data()==Image.load_from_file(confirm_file).get_data()
    checks.done=await Controls.click(client,done) and not editor.visible
    checks.reopen=await Controls.click(client,client.panel.find_child("CustomizeAppearance",true,false))
    await process_frame
    await process_frame
    last=editor.grid.get_child(-1)
    checks.selection_retained=marked(last) and editor.scroll.get_global_rect().has_point(last.get_global_rect().get_center())
    await Controls.click(client,editor.find_child("ConfirmAppearance",true,false))
    await Controls.type_name(client,client.panel.find_child("CharacterName",true,false),"外觀實測")
    checks.submitted=await Controls.click(client,client.panel.find_child("CreateCharacter",true,false))
    for attempt in 100:
        if client.page=="town": break
        await create_timer(.05).timeout
    var person=client.state.get("character",{}).get("career",{}).get("appearance",{})
    checks.town_save=client.page=="town" and int(person.get("faceId",-1))==4 and int(person.get("hairId",-1))==last_id
    var file=FileAccess.open(evidence.path_join("appearance-panel-check.json"),FileAccess.WRITE)
    file.store_string(JSON.stringify({"checks":checks,"gpu":RenderingServer.get_video_adapter_name(),
        "selectedEdgePixelsBefore":old_count,"selectedEdgePixelsAfter":new_count,"savedFace":4,"savedHair":last_id,
        "fixture":"New character on isolated release authority. Clicked the face, hairstyle and confirmation buttons, scrolled to the last hairstyle, reopened and entered town."},"  ")+"\n")
    file.close()
    print(checks)
    for player in client.native_music.players: player.stop()
    client.queue_free()
    await create_timer(.25).timeout
    quit(0 if not false in checks.values() else 1)
