extends Control

# Windows of the quest scene interpreter, drawn with the game's own window art (docs/ui-windows.md, data/ui/uld/*.json,
# UldArt.gd): dialogue = Talk, quest offer = JournalAccept, quest reward = JournalResult, menu and yes/no = SelectString.
# A full-screen fade and a subtitle strip serve cutscenes (project style, no original window).
#
# Verified vs not (see docs/client-v31.md): geometry, parts, text sizes and colours come from the parsed ULD nodes. NOT verified:
# the Talk frame variant (part 2:0 is a guess for a normal NPC line), the arrow part meaning (1:1 = next page), timeline states
# (hover/blink), the original font. SelectYesno has no ULD in the local data: yes/no is a SUBSTITUTE layout through the
# SelectString window with two rows, built from verified parts, not the original window.
#
# Conveniences, never a replacement of the original text: advance with click / Space / Enter, auto-advance toggle (A) with an
# adjustable pace, skip-scene key (Tab), in a small strip below the window in project style. Decisions (yes/no, offer, reward)
# are never taken automatically and never skipped.

const Style = preload("BattleUiStyle.gd")
const Art = preload("UldArt.gd")
const TALK_BODY_INSET := 0.0   # set after the first render (docs/client-v31.md)

signal advanced
signal chosen(index: int)
signal skip_requested

var auto_enabled := false
var auto_pace := 1.0
var time_scale := 1.0
var skipping := false
var window := Control.new()               # host of the current original-window layout
var speaker_label := Label.new()
var text_label := Label.new()
var hint_label := Label.new()
var more_label := Label.new()             # kept for compatibility: the next-page arrow is the Talk art
var choice_box := Control.new()
var strip := PanelContainer.new()
var auto_toggle := CheckButton.new()
var pace_slider := HSlider.new()
var skip_button := Button.new()
var fade_rect := ColorRect.new()
var subtitle := Label.new()
var waiting_advance := false
var waiting_choice := false
var cancel_index := -1
var log_lines: Array = []
var project_root := ""
var shell_kind := ""
var uld_missing: Array = []
var select_width := 360.0            # SelectString width (menus with long labels, e.g. travel with fees, ask for more)

func configure(root: String) -> void:
    project_root = root

func _ready() -> void:
    name = "SceneWindow"
    set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    mouse_filter = Control.MOUSE_FILTER_IGNORE
    fade_rect.name = "SceneFade"
    fade_rect.color = Color(0, 0, 0, 0)
    fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
    fade_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    add_child(fade_rect)
    subtitle.name = "CutsceneSubtitle"
    subtitle.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
    subtitle.anchor_left = 0.15
    subtitle.anchor_right = 0.85
    subtitle.anchor_top = 0.78
    subtitle.anchor_bottom = 0.92
    subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    subtitle.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    subtitle.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    subtitle.add_theme_font_size_override("font_size", 24)
    subtitle.add_theme_color_override("font_outline_color", Color("101418"))
    subtitle.add_theme_constant_override("outline_size", 6)
    subtitle.mouse_filter = Control.MOUSE_FILTER_IGNORE
    subtitle.hide()
    add_child(subtitle)

    window.name = "DialogueWindow"
    window.mouse_filter = Control.MOUSE_FILTER_STOP
    window.hide()
    add_child(window)
    window.gui_input.connect(func(e: InputEvent):
        if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT and waiting_advance: advanced.emit())

    strip.name = "SceneControls"
    strip.anchor_left = 0.5
    strip.anchor_right = 0.5
    strip.anchor_top = 1.0
    strip.anchor_bottom = 1.0
    strip.offset_left = -230
    strip.offset_right = 230
    strip.offset_top = -138
    strip.offset_bottom = -108
    strip.add_theme_stylebox_override("panel", Style.window_frame())
    strip.hide()
    add_child(strip)
    var footer := HBoxContainer.new()
    footer.add_theme_constant_override("separation", 10)
    strip.add_child(footer)
    hint_label.text = "點擊 / 空白鍵：下一頁"
    hint_label.add_theme_font_size_override("font_size", 12)
    hint_label.add_theme_color_override("font_color", Style.MUTED)
    hint_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    footer.add_child(hint_label)
    auto_toggle.name = "AutoAdvance"
    auto_toggle.text = "自動前進 (A)"
    auto_toggle.add_theme_font_size_override("font_size", 12)
    auto_toggle.toggled.connect(func(on: bool): auto_enabled = on)
    footer.add_child(auto_toggle)
    pace_slider.name = "AutoPace"
    pace_slider.min_value = 0.5
    pace_slider.max_value = 3.0
    pace_slider.step = 0.1
    pace_slider.value = auto_pace
    pace_slider.custom_minimum_size = Vector2(80, 16)
    pace_slider.tooltip_text = "自動前進的停留時間（左：快，右：慢）"
    pace_slider.value_changed.connect(func(v: float): auto_pace = v)
    footer.add_child(pace_slider)
    skip_button.name = "SkipScene"
    skip_button.text = "跳過 (Tab)"
    skip_button.add_theme_font_size_override("font_size", 12)
    skip_button.pressed.connect(request_skip)
    footer.add_child(skip_button)

func request_skip() -> void:
    skipping = true
    skip_requested.emit()
    advanced.emit()

func _unhandled_input(event: InputEvent) -> void:
    if not window.visible and not subtitle.visible: return
    if event is InputEventKey and event.pressed and not event.echo:
        match event.physical_keycode:
            KEY_SPACE, KEY_ENTER, KEY_KP_ENTER:
                if waiting_advance:
                    advanced.emit()
                    get_viewport().set_input_as_handled()
            KEY_A:
                if window.visible:
                    auto_toggle.button_pressed = not auto_toggle.button_pressed
                    get_viewport().set_input_as_handled()
            KEY_ESCAPE:
                if waiting_choice and cancel_index >= 0:
                    chosen.emit(cancel_index)
                    get_viewport().set_input_as_handled()
            KEY_TAB:
                request_skip()
                get_viewport().set_input_as_handled()
    elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT and waiting_advance:
        advanced.emit()
        get_viewport().set_input_as_handled()

func reading_seconds(text: String) -> float:
    return clampf((1.4 + text.length() * 0.09) * auto_pace, 1.6, 14.0) / maxf(time_scale, 0.01)

# ----------------------------------------------------------------------------------------------- shells

func _uld(name: String) -> Dictionary:
    var uld := Art.load_uld(project_root, name)
    if uld.is_empty() and not uld_missing.has(name): uld_missing.append(name)
    return uld

func _label(parent: Control, rect: Rect2, size: int, color: Color, align := HORIZONTAL_ALIGNMENT_LEFT, outline := false) -> Label:
    var label := Label.new()
    label.position = rect.position
    label.size = rect.size
    label.add_theme_font_size_override("font_size", size)
    label.add_theme_color_override("font_color", color)
    if outline:
        label.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
        label.add_theme_constant_override("outline_size", 4)
    label.horizontal_alignment = align
    label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
    label.mouse_filter = Control.MOUSE_FILTER_IGNORE
    label.clip_text = true
    parent.add_child(label)
    return label

func _reset_host(size: Vector2, centre: bool) -> void:
    for child in window.get_children():
        window.remove_child(child)
        child.queue_free()
    window.anchor_left = 0.5
    window.anchor_right = 0.5
    window.anchor_top = 0.5 if centre else 1.0
    window.anchor_bottom = 0.5 if centre else 1.0
    window.offset_left = -size.x / 2.0
    window.offset_right = size.x / 2.0
    if centre:
        window.offset_top = -size.y / 2.0 - 20.0
        window.offset_bottom = size.y / 2.0 - 20.0
    else:
        window.offset_top = -150.0 - size.y
        window.offset_bottom = -150.0
    window.show()
    # The auto / skip strip sits against the window (below a centred menu, above the bottom-anchored talk window), never over the hotbar.
    var anchor := 0.5 if centre else 1.0
    strip.anchor_top = anchor
    strip.anchor_bottom = anchor
    if centre:
        strip.offset_top = window.offset_bottom + 8.0
        strip.offset_bottom = strip.offset_top + 30.0
    else:
        strip.offset_bottom = window.offset_top - 8.0
        strip.offset_top = strip.offset_bottom - 30.0
    strip.show()
    choice_box = Control.new()
    choice_box.name = "Choices"
    choice_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
    speaker_label = Label.new()
    text_label = Label.new()

func _find_list(uld: Dictionary, texture_name: String) -> int:
    for list_id in uld.lists:
        var first: Dictionary = uld.lists[list_id].get(0, {})
        if str(first.get("texturePath", "")).contains(texture_name): return int(list_id)
    return 0

func _fallback_shell(size: Vector2, centre: bool) -> void:
    # ULD data or textures missing: the project's window style (gap recorded in uld_missing).
    _reset_host(size, centre)
    var panel := Panel.new()
    panel.add_theme_stylebox_override("panel", Style.window_frame())
    panel.size = size
    panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
    window.add_child(panel)

# Talk: dialogue line.
func _show_talk(speaker: String, text: String, last_page: bool) -> void:
    shell_kind = "talk"
    var uld := _uld("talk")
    var size := Vector2(680, 180)
    # Node 10 (frame group, 544 x 144 at 68, 18) is stored with scale 1.25 about its centre (origin 272, 72): its drawn rectangle is
    # (0, 0, 680, 180), the whole window, and every child (frame image node 11 = part 2:0, name plate node 12) is scaled with it.
    # The earlier build drew the group unscaled (68, 18, 544, 144) and so put node 3's text over the frame's border.
    var group: Dictionary = uld.nodes.get(10, {}) if not uld.is_empty() else {}
    var scale := float(group.get("scaleX", 1.0))
    var group_at := Vector2(float(group.get("x", 0)), float(group.get("y", 0)))
    var origin := Vector2(float(group.get("originX", 0)), float(group.get("originY", 0)))
    var to_window := func(local: Rect2) -> Rect2:
        return Rect2(group_at + origin + (local.position - origin) * scale, local.size * scale)
    if uld.is_empty() or Art.part(uld, 2, 0) == null or group.is_empty():
        _fallback_shell(size, false)
    else:
        _reset_host(size, false)
        var frame := Art.image_rect(uld, 2, 0, to_window.call(Rect2(0, 0, 544, 144)))   # variant 2:0 is a guess for a normal NPC line (unverified)
        window.add_child(frame)
        if not last_page:
            var arrow := Art.image_rect(uld, 1, 1, Rect2(616, 107, 16, 24))   # 1:1 = next page (unverified)
            if arrow != null: window.add_child(arrow)
        # Name plate: node 12 (NineGrid part 1:0, 288 x 36 at 18, 0 in the group, grid left 50 / right 1, scaled with the group), behind the
        # speaker text; drawn only when there is a speaker.
        if not speaker.is_empty():
            var plate := Art.slice_nine(uld, 1, 0, to_window.call(Rect2(18, 0, 288, 36)), {"left": roundi(50 * scale), "right": maxi(1, roundi(scale))})
            if plate != null: window.add_child(plate)
    speaker_label = _label(window, Rect2(60, 2, 556, 36), 18, Color.WHITE, HORIZONTAL_ALIGNMENT_LEFT, true)
    speaker_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    speaker_label.text = speaker
    # Body text: node 3 (62, 42, 556 x 90, 18 px, line spacing 28) plus TALK_BODY_INSET on the left and right, the one deviation
    # from the node data (the unexported timeline may reposition the frame; the inset keeps the text off the frame's rounded ends).
    text_label = _label(window, Rect2(62 + TALK_BODY_INSET, 42, 556 - 2 * TALK_BODY_INSET, 100), 18, Color.BLACK)
    text_label.add_theme_constant_override("line_spacing", 4)
    text_label.text = text
    window.add_child(choice_box)

# Journal windows: offer = JournalAccept, reward = JournalResult.
func _show_journal(kind: String, title: String, body: String, rewards: Dictionary, labels: Array) -> void:
    shell_kind = kind
    var uld := _uld("journalaccept" if kind == "accept" else "journalresult")
    var size := Vector2(496, 505 if kind == "accept" else 350)
    if uld.is_empty() or Art.part(uld, 1, 0) == null:
        _fallback_shell(size, true)
    else:
        _reset_host(size, true)
        var skip := {}
        for id in uld.nodes:                      # quest-type icon and level badge: supplied at run time, not drawn
            var n: Dictionary = uld.nodes[id]
            if int(n.type) == 3 and int(n.get("text", {}).get("size", 0)) == 20: skip[int(n.parent)] = true
        skip[3] = kind == "accept"
        Art.build_widget(uld, 1, skip, window)
    var body_y := 132.0 if kind == "result" else 130.0
    var dark := Color(0.16, 0.12, 0.08)
    speaker_label = _label(window, Rect2(74, 72, 340, 44), 18, dark, HORIZONTAL_ALIGNMENT_CENTER)
    speaker_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    speaker_label.text = title
    text_label = _label(window, Rect2(52, body_y, 394, (44 if kind == "result" else 90) if not rewards.is_empty() else 130), 15, dark)
    text_label.text = body
    # Rewards: header + slot template (IconA_Frame 48x48 frame) with the count, from the quest data already shown.
    if not rewards.is_empty():
        var slots := _reward_rows(rewards)
        var header_y := body_y + 48.0 if kind == "result" else body_y + 130.0
        _label(window, Rect2(52, header_y, 200, 22), 15, dark).text = "報酬"
        var frame_list := _find_list(uld, "IconA_Frame")
        var x := 60.0
        for slot in slots:
            if frame_list != 0:
                var tile := Art.image_rect(uld, frame_list, 0, Rect2(x, header_y + 24, 48, 48))
                if tile != null: window.add_child(tile)
            var count := _label(window, Rect2(x, header_y + 54, 46, 16), 12, Color.WHITE, HORIZONTAL_ALIGNMENT_RIGHT, true)
            count.text = str(slot.count)
            _label(window, Rect2(x + 54, header_y + 38, 150, 22), 15, dark).text = str(slot.name)
            x += 210.0
    window.add_child(choice_box)
    # Buttons: component 1001 (ButtonA 100x28, nine-grid 16/16) stretched to 140x28 at (88, y) and (268, y).
    var y := 443.0 if kind == "accept" else 284.0
    var button_list := _find_list(uld, "ButtonA")
    for i in labels.size():
        var button := Button.new()
        button.name = "Answer%d" % i
        button.text = str(labels[i])
        button.position = Vector2(88.0 + i * 180.0, y)
        button.size = Vector2(140, 28)
        button.focus_mode = Control.FOCUS_NONE
        button.add_theme_font_size_override("font_size", 14)
        button.add_theme_color_override("font_color", Color("f2e8d0"))
        button.add_theme_color_override("font_hover_color", Color.WHITE)
        var normal = Art.button_style(uld, button_list, 0, {"left": 16, "right": 16}) if button_list != 0 and not uld.is_empty() else null
        if normal != null:
            var hover: StyleBoxTexture = normal.duplicate()
            hover.modulate_color = Color(1.25, 1.2, 1.1, 1)
            button.add_theme_stylebox_override("normal", normal)
            button.add_theme_stylebox_override("hover", hover)
            button.add_theme_stylebox_override("pressed", hover)
            button.add_theme_stylebox_override("focus", normal)
        choice_box.add_child(button)

func _reward_rows(rewards: Dictionary) -> Array:
    var rows: Array = []
    if int(rewards.get("gil", 0)) > 0: rows.append({"name": "金幣", "count": int(rewards.gil)})
    for item in rewards.get("items", []):
        rows.append({"name": str(item.get("name", "")) if item is Dictionary else str(item), "count": int(item.get("count", 1)) if item is Dictionary else 1})
    return rows

# Menu / yes-no: SelectString (WindowA frame, list rows). Yes/no is a substitute layout (no SelectYesno ULD locally).
func _show_select(question: String, answers: Array) -> void:
    shell_kind = "select"
    var uld := _uld("selectstring")
    var inner := select_width - 40.0
    var lines := maxi(1, ceili(question.length() * 16.0 / inner) + question.count("\n"))
    var question_h := 12.0 + lines * 22.0
    var list_y := 21.0 + question_h + 8.0
    var size := Vector2(select_width, list_y + answers.size() * 26.0 + 26.0)
    if uld.is_empty() or Art.part(uld, 4, 0) == null:
        _fallback_shell(size, true)
    else:
        _reset_host(size, true)
        var normal := Art.frame_nine(uld, 4, 0, size)
        window.add_child(normal)
        window.add_child(Art.frame_nine(uld, 5, 0, size, 0.5))
    speaker_label = Label.new()
    text_label = _label(window, Rect2(22, 21, inner, question_h), 16, Color("f4efe4"))
    text_label.text = question
    window.add_child(choice_box)
    for i in answers.size():
        var button := Button.new()
        button.name = "Answer%d" % i
        button.text = str(answers[i])
        button.position = Vector2(22, list_y + i * 26.0)
        button.size = Vector2(inner, 24)
        button.alignment = HORIZONTAL_ALIGNMENT_LEFT
        button.focus_mode = Control.FOCUS_NONE
        button.add_theme_font_size_override("font_size", 16)
        button.add_theme_color_override("font_color", Color("f4efe4"))
        button.add_theme_color_override("font_hover_color", Color("ffe9a8"))
        var row = Art.button_style(uld, 2, 0, {"left": 16, "right": 1}, 0.7) if not uld.is_empty() else null
        var row_hover = Art.button_style(uld, 2, 1, {"left": 16, "right": 1}, 1.0) if not uld.is_empty() else null
        if row != null and row_hover != null:
            row.content_margin_left = 12
            row_hover.content_margin_left = 12
            button.add_theme_stylebox_override("normal", row)
            button.add_theme_stylebox_override("hover", row_hover)
            button.add_theme_stylebox_override("pressed", row_hover)
            button.add_theme_stylebox_override("focus", row)
        choice_box.add_child(button)

# ----------------------------------------------------------------------------------------------- API

# One page of dialogue; returns when the player advanced, the auto timer ran out or the scene is skipped.
func line(speaker: String, text: String, last_page: bool) -> void:
    if skipping: return
    _show_talk(speaker, text, last_page)
    hint_label.text = "點擊 / 空白鍵：下一頁"
    waiting_advance = true
    var timer := get_tree().create_timer(reading_seconds(text))
    timer.timeout.connect(func(): if auto_enabled and waiting_advance: advanced.emit())
    log_lines.append({"speaker": speaker, "text": text, "lastPage": last_page})
    await advanced
    waiting_advance = false

func close_window() -> void:
    window.hide()
    strip.hide()
    waiting_advance = false

# Question with answer buttons; returns the chosen index. shell: "select" (menu, yes/no), "accept" (quest offer),
# "result" (quest reward; `title` is the quest name, `question` the description, `rewards` the reward dictionary).
func ask(title: String, question: String, answers: Array, default_index: int = -1, shell: String = "select", rewards: Dictionary = {}, cancel_with: int = -1) -> int:
    cancel_index = cancel_with       # Escape answers with this index (menus the player may close); -1: Escape does nothing
    match shell:
        "accept": _show_journal("accept", title, question, rewards, answers)
        "result": _show_journal("result", title, question, rewards, answers)
        _: _show_select(("%s\n" % title if not title.is_empty() else "") + question, answers)
    hint_label.text = "請選擇"
    waiting_choice = true
    skipping = false
    for button in choice_box.get_children():
        if button is Button:
            var i := int(str(button.name).trim_prefix("Answer"))
            button.pressed.connect(func(): chosen.emit(i))
    log_lines.append({"ask": title, "question": question, "answers": answers, "shell": shell})
    var index: int = await chosen
    waiting_choice = false
    close_window()
    return index

func fade_to(alpha: float, seconds: float) -> void:
    if skipping or seconds <= 0.0:
        fade_rect.color.a = alpha
        return
    var tween := create_tween()
    tween.tween_property(fade_rect, "color:a", alpha, seconds / maxf(time_scale, 0.01))
    await tween.finished

func show_subtitle(speaker: String, text: String, seconds: float) -> void:
    subtitle.text = ("%s　" % speaker if not speaker.is_empty() else "") + text
    subtitle.show()
    log_lines.append({"subtitle": text, "speaker": speaker})
    if not skipping: await get_tree().create_timer(seconds / maxf(time_scale, 0.01)).timeout
    subtitle.hide()
