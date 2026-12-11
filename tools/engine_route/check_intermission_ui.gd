extends SceneTree

var failures: Array[String] = []
var captures: Array[String] = []
var clicked: Array = []
var panel_bounds: Dictionary = {}

func _initialize() -> void:
    call_deferred("run_check")

func run_check() -> void:
    var client = load("res://Main.tscn").instantiate()
    root.add_child(client)
    await process_frame
    var project = client.project_root
    var out = project+"/evidence/client/intermission"
    DirAccess.make_dir_recursive_absolute(out)
    var end = roundi(Time.get_unix_time_from_system()*1000)+12000
    var run = {"mode":"roguelike","dungeonId":"preview","level":2,"rerollsRemaining":0,"abilities":{},
               "offers":{"id":"existing","options":[{"abilityId":"cnj.stone","replacementRequired":false},{"abilityId":"cnj.cure","replacementRequired":false},{"abilityId":"cnj.aero","replacementRequired":false}]},
               "intermission":{"id":"check","nextEncounterId":"second","status":"pending","deadlineUtcMs":end}}
    client.catalog = {}
    client.adventure = {"routes":[{"routeId":"preview","stages":[{"id":"second","name":"毒蠍巢穴"}]}]}
    for ability in JSON.parse_string(FileAccess.get_file_as_string(project+"/data/jobs/conjurer-starter.json")).abilities:
        client.abilities[ability.id] = ability
    client.intermission.choice_requested.disconnect(client._choose_intermission)
    client.intermission.choice_requested.connect(func(id,option): clicked.append([id,option]))
    client._refresh_offers(run)
    await process_frame
    var intermission = client.intermission
    var safe = intermission.find_child("ChooseSafe",true,false)
    var trial = intermission.find_child("ChooseTrial",true,false)
    _check(intermission.visible and safe != null and trial != null,"missing decision controls")
    _check(intermission.next_name == "毒蠍巢穴","stage name lookup")
    _check(not client.upgrades.visible,"decision overlaps the level-up drawer")
    _check(intermission.find_child("IntermissionCountdown",true,false).text.begins_with("剩 "),"missing deadline")
    for name in ["SafeIcon","TrialIcon"]:
        var image = intermission.find_child(name,true,false).get_child(0)
        _check(image is TextureRect and image.texture != null and image.texture.get_width() == 80,"missing native "+name)
    await _capture(out,"pending")
    panel_bounds.pending = str(intermission.get_global_rect())
    _check(intermission.size.y < 620,"decision drawer extends beyond its content")
    safe.pressed.emit()
    trial.pressed.emit()
    _check(clicked == [["check","safe"]],"duplicate command accepted")
    intermission.choice_finished("check")
    trial.pressed.emit()
    _check(clicked.back() == ["check","trial"],"trial command not emitted")
    for phase in ["trial","failed","succeeded","safe"]:
        run.intermission.status = phase
        if phase == "safe": run.rerollsRemaining = 1
        client._refresh_offers(run)
        await process_frame
        _check(intermission.find_child("IntermissionResult",true,false) != null,"missing "+phase)
        _check(client.upgrades.visible and not intermission.get_global_rect().intersects(client.upgrades.get_global_rect()),"result overlaps upgrade panel")
        if phase == "trial":
            await _capture(out,"trial-with-upgrade")
            panel_bounds.trial = str(intermission.get_global_rect())
    _check(not client.upgrades.reroll_button.disabled and "1" in client.upgrades.reroll_button.text,"safe reroll lost on same offer")
    run.intermission.finalBonusCareerXp = 25
    for phase in ["pending","trial","succeeded"]:
        run.intermission.status = phase
        client._refresh_offers(run)
        await process_frame
        var matching = intermission.find_children("*","Label",true,false).filter(func(label): return "+25" in label.text and "結算" in label.text)
        _check(matching.size() == 1,"final reward missing in "+phase)
        if phase == "pending": await _capture(out,"final-boss-experience")
    run.mode = "fixedChallenge"
    run.intermission.status = "pending"
    client._refresh_offers(run)
    _check(not intermission.visible,"fixed-mode panel visible")
    client._refresh_offers(null)
    _check(not intermission.visible and not client.upgrades.visible,"town reset retained battle controls")
    var result = {"pass":failures.is_empty(),"errors":failures,"clicks":clicked,"captures":captures,"panelBounds":panel_bounds,
                  "gpu":RenderingServer.get_video_adapter_name(),"scope":"Godot production controls with a local test state. Authority integration is checked separately."}
    var file = FileAccess.open(out+"/panel-check.json",FileAccess.WRITE)
    file.store_string(JSON.stringify(result,"  "))
    print(JSON.stringify(result))
    quit(0 if failures.is_empty() else 1)

func _check(ok: bool,message: String) -> void:
    if not ok: failures.append(message)

func _capture(out: String,filename: String) -> void:
    if DisplayServer.get_name() == "headless": return
    await process_frame
    await RenderingServer.frame_post_draw
    var path = out+"/"+filename+".png"
    root.get_texture().get_image().save_png(path)
    captures.append(path)
