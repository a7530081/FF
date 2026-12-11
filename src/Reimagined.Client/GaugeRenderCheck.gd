extends SceneTree

func _initialize() -> void:
    call_deferred("_capture")

func _capture() -> void:
    var project_root = ProjectSettings.globalize_path("res://../..").simplify_path()
    var canvas = Control.new()
    root.add_child(canvas)
    var background = ColorRect.new()
    background.color = Color("17243a")
    background.size = Vector2(1440,900)
    canvas.add_child(background)
    var states = [
        {"title":"Lv.1 · 靈極冰一階","astralFire":0,"umbralIce":1,"elementalMaximum":1},
        {"title":"Lv.56 · 天語","astralFire":3,"umbralIce":0,"enochianEligible":true,"enochianActive":true},
        {"title":"Lv.70 · 靈極心與通曉","astralFire":0,"umbralIce":3,"enochianEligible":true,"enochianActive":true,"umbralHeartsMaximum":3,"umbralHearts":3,"polyglotMaximum":1,"polyglot":1,"polyglotProgressTicks":900},
        {"title":"Lv.100 · 全部職業資源","astralFire":3,"umbralIce":0,"enochianEligible":true,"enochianActive":true,"umbralHeartsMaximum":3,"umbralHearts":2,"polyglotMaximum":3,"polyglot":3,"polyglotProgressTicks":1200,"paradoxEligible":true,"paradox":true,"astralSoulMaximum":6,"astralSoul":6}
    ]
    for index in range(states.size()):
        var offset = Vector2(120+(index%2)*670,90+(index/2)*370)
        var label = Label.new()
        label.position = offset
        label.text = states[index].title
        label.add_theme_font_size_override("font_size",24)
        canvas.add_child(label)
        var gauge = load("res://NativeJobGauge.gd").new()
        canvas.add_child(gauge)
        gauge.configure(project_root)
        gauge.position = offset+Vector2(160,60)
        gauge.update_actor(states[index])
    var notice = Label.new()
    notice.text = "原始 TEX / ULD 介面檢視 · 固定狀態測試，非角色解鎖或遊玩驗收"
    notice.position = Vector2(120,840)
    canvas.add_child(notice)
    await process_frame
    await RenderingServer.frame_post_draw
    var folder = project_root+"/evidence/client"
    root.get_texture().get_image().save_png(folder+"/native-job-gauges.png")
    quit()
