extends "check_creation_identities.gd"

func verify():
    var client=load("res://Main.gd").new()
    root.add_child(client)
    var project: String=client.project_root
    client.catalog=JSON.parse_string(FileAccess.get_file_as_string(project+"/data/jobs/blackmage-v31.json"))
    for starter in ["conjurer-starter","marauder-starter","archer-starter"]:
        var expansion=JSON.parse_string(FileAccess.get_file_as_string(project+"/data/jobs/%s.json"%starter))
        for group in ["jobs","builds","abilities"]: client.catalog[group].append_array(expansion.get(group,[]))
    for ability in client.catalog.abilities: client.abilities[ability.id]=ability
    client._show_create()
    var jobs=client.panel.find_child("StarterJob",true,false)
    var toggle=client.panel.find_child("PreviewOutfit",true,false)
    var results=[]
    var errors=[]
    var folder=project+"/evidence/client/creation/job-outfits/"
    DirAccess.make_dir_recursive_absolute(folder)
    var identities=JSON.parse_string(FileAccess.get_file_as_string(project+"/config/characters/appearance.json")).identities
    var editor=client.appearance_panel
    for row in identities:
        var menu=int(row.sourceMenuId)
        client.panel.find_child("CustomizeAppearance",true,false).pressed.emit()
        var selected=choose(editor.race,int(row.raceId)) and choose(editor.tribe,int(row.tribeId)) and choose(editor.gender,int(row.gender))
        editor.closed.emit()
        editor.hide()
        if not selected or client.actors.preview.get_meta("creation_menu")!=menu:
            errors.append("identity mismatch %d"%menu)
            continue
        await check_jobs(client,jobs,toggle,menu,folder,results,errors)
    var passed=results.size()==128 and errors.is_empty()
    var file=FileAccess.open(folder+"checks.json",FileAccess.WRITE)
    file.store_string(JSON.stringify({"passed":passed,"jobs":results,"errors":errors},"  "))
    file.close()
    quit(0 if passed else 1)

func check_jobs(client,jobs,toggle,menu,folder,results,errors):
    for i in jobs.item_count:
        if jobs.is_item_disabled(i): continue
        jobs.select(i)
        jobs.item_selected.emit(i)
        var job=str(jobs.get_item_metadata(i))
        if toggle.disabled:
            errors.append(job+" unavailable")
            continue
        var saved_appearance=client.preview_appearance.duplicate(true)
        toggle.button_pressed=true
        var actor: Node3D=client.actors.preview
        var applied=actor.get_meta("native_worn_items",{}).duplicate()
        if applied!=client.profession_outfits[job]: errors.append(job+" missing native part")
        await process_frame
        await RenderingServer.frame_post_draw
        if menu in [0,9,22,27,31]:
            var filename=job+".png" if menu==0 else "%02d-%s.png"%[menu,job]
            if root.get_texture().get_image().save_png(folder+filename)!=OK: errors.append(job+" screenshot")
        client._set_creation_closeup(true)
        toggle.button_pressed=false
        client._set_creation_closeup(false)
        if not actor.get_meta("native_worn_items",{}).is_empty() or not actor.find_child("WeaponSocket",true,false).visible:
            errors.append(job+" starter equipment restoration")
        if saved_appearance!=client.preview_appearance: errors.append(job+" appearance changed")
        results.append({"menu":menu,"job":job,"applied":applied})
