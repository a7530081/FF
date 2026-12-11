extends SceneTree

# Engineering check (small rendered scene, not the dungeon): the pending IntermissionPanel must not intercept clicks on the
# empty parts of its rectangle (a hotbar button stand-in under it receives them) while its own option buttons still work.
# Run: Godot --path src/Reimagined.Client --script tests/client/IntermissionClickCheck.gd -- <out dir>
const PanelScript = preload("res://IntermissionPanel.gd")
var pressed_under := 0
var chosen := ""

func _initialize() -> void:
    call_deferred("_run")

func _run() -> void:
    var out_dir := OS.get_cmdline_user_args()[0] if not OS.get_cmdline_user_args().is_empty() else "."
    var ui := Control.new()
    ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    root.add_child(ui)
    var panel := PanelScript.new()
    panel.presentation = preload("res://AbilityPresentation.gd").new()
    ui.add_child(panel)
    panel.choice_requested.connect(func(_id, option): chosen = option)
    await process_frame
    var run := {"intermission": {"id": "i1", "status": "pending", "deadlineUtcMs": Time.get_unix_time_from_system() * 1000.0 + 60000, "nextEncounterId": "e2", "finalBonusCareerXp": 0}, "offers": {}}
    panel.sync_run(run, "下一場遭遇戰")
    for i in 6: await process_frame
    var rect := panel.get_global_rect()
    var buttons: Array = panel.find_children("*", "BaseButton", true, false)
    # Empty point inside the panel: not inside a button.
    var spot := Vector2.INF
    var y := rect.position.y + 20.0
    while y < rect.end.y - 10.0 and spot == Vector2.INF:
        var x := rect.position.x + 12.0
        while x < rect.end.x - 10.0:
            var p := Vector2(x, y)
            if not buttons.any(func(b): return b.get_global_rect().has_point(p)):
                spot = p
                break
            x += 14.0
        y += 14.0
    var under := Button.new()
    under.text = "hotbar stand-in"
    under.position = spot - Vector2(30, 12)
    under.size = Vector2(60, 24)
    under.pressed.connect(func(): pressed_under += 1)
    ui.add_child(under)
    ui.move_child(under, 0)    # below the panel in draw / pick order
    for i in 3: await process_frame
    var results := {"panelRect": str(rect), "spot": str(spot), "optionButtons": buttons.size()}
    for down in [true, false]:
        var e := InputEventMouseButton.new()
        e.button_index = MOUSE_BUTTON_LEFT
        e.pressed = down
        e.position = spot
        e.global_position = spot
        root.push_input(e)
        await process_frame
    results["clickReachedUnderlyingButton"] = pressed_under == 1
    if not buttons.is_empty():
        var c: Vector2 = buttons[0].get_global_rect().get_center()
        for down in [true, false]:
            var e := InputEventMouseButton.new()
            e.button_index = MOUSE_BUTTON_LEFT
            e.pressed = down
            e.position = c
            e.global_position = c
            root.push_input(e)
            await process_frame
        results["panelOwnButtonStillWorks"] = not chosen.is_empty() or panel.submitting
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_png(out_dir + "/intermission-click-through.png")
    var f := FileAccess.open(out_dir + "/intermission-click-through.json", FileAccess.WRITE)
    f.store_string(JSON.stringify(results, " "))
    f.close()
    print(JSON.stringify(results))
    quit(0 if results.clickReachedUnderlyingButton else 1)
