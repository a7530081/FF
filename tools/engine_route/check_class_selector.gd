extends SceneTree

func _initialize() -> void: call_deferred("verify")

func verify() -> void:
    var client=load("res://Main.gd").new()
    root.add_child(client)
    var project: String=client.project_root
    client.catalog=JSON.parse_string(FileAccess.get_file_as_string(project+"/data/jobs/blackmage-v31.json"))
    for starter in ["conjurer-starter","marauder-starter","archer-starter"]:
        var catalogue=JSON.parse_string(FileAccess.get_file_as_string(project+"/data/jobs/"+starter+".json"))
        client.catalog.jobs.append_array(catalogue.jobs)
    client._show_create()
    var guide=client.creation_guide
    var toggle=client.panel.find_child("JobGuideToggle",true,false)
    toggle.pressed.emit()
    guide.open_job("THM")
    var checks={"starter":guide.visible and guide.apply_job.visible and "烏爾達哈" in guide.detail.text,
        "availableStarters":guide.available.size()==4 and guide.entries.item_count==8}
    var art={"heading-mark":guide.find_child("ClassHeadingMark",true,false).texture,
        "heading-rule":guide.find_child("ClassHeadingRule",true,false).texture,
        "class-row":guide.entries.get_theme_stylebox("selected_focus").texture}
    for name in art:
        var file=project.path_join("state/conversion-cache/ui/windows/charamake_classselector/"+name+".png")
        checks[name]=art[name]!=null and art[name].get_image().get_data()==Image.load_from_file(file).get_data()
    var out=project.path_join("evidence/client/creation")
    await process_frame
    await RenderingServer.frame_post_draw
    checks.picture=root.get_texture().get_image().save_png(out.path_join("native-class-selector.png"))==OK
    guide.open_job("BLM")
    checks.job=guide.selected_id=="BLM" and not guide.apply_job.visible and "任務" in guide.detail.text
    var report=FileAccess.open(out.path_join("class-selector.json"),FileAccess.WRITE)
    report.store_string(JSON.stringify(checks,"  "))
    report.close()
    quit(1 if false in checks.values() else 0)
