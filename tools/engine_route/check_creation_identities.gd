extends SceneTree

func _initialize():
    call_deferred("verify")

func choose(option: OptionButton,value: int) -> bool:
    for i in option.item_count:
        if int(option.get_item_metadata(i))!=value: continue
        if option.is_item_disabled(i): return false
        if option.selected!=i:
            option.select(i)
            option.item_selected.emit(i)
        return true
    return false

func verify():
    var client=load("res://Main.gd").new()
    root.add_child(client)
    var project: String=client.project_root
    var folder=project+"/evidence/client/creation/identity-selection/"
    DirAccess.make_dir_recursive_absolute(folder)
    client.catalog=JSON.parse_string(FileAccess.get_file_as_string(project+"/data/jobs/blackmage-v31.json"))
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    client._show_create()
    client.panel.find_child("CustomizeAppearance",true,false).pressed.emit()
    var editor=client.appearance_panel
    var result=[]
    var passed=true
    var configs=JSON.parse_string(FileAccess.get_file_as_string(project+"/config/characters/appearance.json"))
    for row in configs.identities:
        if not row.available: continue
        var selected=choose(editor.race,int(row.raceId)) and choose(editor.tribe,int(row.tribeId)) and choose(editor.gender,int(row.gender))
        var consistent=selected and editor.values.get("modelRaceCode")==row.modelRaceCode and int(editor.values.get("tribeId",1))==int(row.tribeId) and int(editor.values.get("gender",0))==int(row.gender)
        var actor: Node3D=client.actors.preview
        var actor_info: Dictionary=actor.get_meta("native_asset_manifest")
        var menu:=int(row.sourceMenuId)
        var expected_scale=lerpf(row.heightMin,row.heightMax,client.preview_height)
        var source_ok=menu==int(actor_info.get("character_menu_id",0)) and is_equal_approx(actor.scale.x,expected_scale)
        var icons_ok=true
        for button in editor.grid.get_children():
            if button.icon==null: icons_ok=false
        client._set_creation_closeup(false)
        await process_frame
        await RenderingServer.frame_post_draw
        var image=root.get_texture().get_image()
        var saved=image.save_png(folder+"menu-%02d.png"%menu)==OK
        passed=passed and consistent and source_ok and saved and icons_ok
        result.append({"row":menu,"name":row.raceName,"clan":row.tribeName,"gender":row.gender,
            "selected":consistent,"modelAndHeightMatch":source_ok,"portraitsLoaded":icons_ok,"saved":saved})
    var file=FileAccess.open(folder+"checks.json",FileAccess.WRITE)
    file.store_string(JSON.stringify({"passed":passed and result.size()==32,"identities":result}, "  "))
    file.close()
    quit(0 if passed and result.size()==32 else 1)
