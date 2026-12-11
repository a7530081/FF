extends RefCounted

static func key(viewport: Viewport,code: Key) -> void:
    for down in [true,false]:
        var event=InputEventKey.new()
        event.physical_keycode=code
        event.keycode=code
        event.pressed=down
        viewport.push_input(event,true)

static func type_name(client: Node,field: LineEdit,text: String) -> void:
    field.grab_focus()
    for letter in text:
        for down in [true,false]:
            var event=InputEventKey.new()
            event.unicode=letter.unicode_at(0)
            event.keycode=event.unicode
            event.physical_keycode=event.keycode
            event.pressed=down
            client.get_viewport().push_input(event,true)
    await client.get_tree().process_frame

static func click(client: Node, button: Button) -> bool:
    if not is_instance_valid(button) or not button.is_visible_in_tree() or button.disabled:
        return false
    var viewport = client.get_viewport()
    await client.get_tree().process_frame
    if not is_instance_valid(button) or not button.is_visible_in_tree() or button.disabled: return false
    var point = button.get_global_rect().get_center()
    var motion = InputEventMouseMotion.new()
    motion.position = point
    motion.global_position = point
    viewport.push_input(motion,true)
    for pressed in [true,false]:
        var event = InputEventMouseButton.new()
        event.button_index = MOUSE_BUTTON_LEFT
        event.position = point
        event.global_position = point
        event.pressed = pressed
        viewport.push_input(event,true)
        await client.get_tree().process_frame
    return true

static func select_option(client: Node, button: OptionButton, index: int) -> bool:
    if index<0 or index>=button.item_count or button.is_item_disabled(index): return false
    if not await click(client,button): return false
    var popup=button.get_popup()
    if not popup.visible: return false
    popup.set_focused_item(index)
    key(client.get_viewport(),KEY_ENTER)
    await client.get_tree().process_frame
    return is_instance_valid(button) and button.selected==index and not popup.visible

static func summon_mount(client: Node,id: int) -> bool:
    await client._command("field-mount",{"mountId":id})
    var end=Time.get_ticks_msec()+5000
    while Time.get_ticks_msec()<end:
        if client.state.field.people.any(func(p):return p.id==client.character_id and int(p.mountId)==id):
            return true
        await client.get_tree().create_timer(.06).timeout
        await client._poll()
    return false
