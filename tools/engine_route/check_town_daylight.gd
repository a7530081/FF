extends SceneTree

# Capture through the ordinary client environment and origin camera without a
# server, live input or HUD covering the walls. The fixed timestep also keeps
# the native actor animations at matching times between comparison runs.
func _initialize() -> void:
    call_deferred("_capture")

func _capture() -> void:
    var args := OS.get_cmdline_user_args()
    var transitions := args.size() == 1 and args[0] == "--check-transitions"
    if not transitions and (args.size() != 2 or args[0] not in ["uldah","gridania","limsa"]):
        printerr("Expected city and output PNG path")
        quit(2)
        return
    var client = load("res://Main.tscn").instantiate()
    root.add_child(client)
    client.set_process(false)
    if transitions:
        _check_transitions(client)
        return
    client._enter_town(args[0])
    client.canvas.hide()
    client.actors.preview.hide()
    var weapons := {"uldah":"starter.thm.scepter","gridania":"starter.cnj.cane","limsa":"starter.mrd.axe"}
    var player: Node3D = client._actor("player",weapons[args[0]])
    player.position = client.town_position
    for frame in range(6):
        await RenderingServer.frame_post_draw
    var image := root.get_texture().get_image()
    var environment: Environment = client.view_environment.environment
    print("city=%s fog_mode=%s fog_begin=%s fog_end=%s actor=%s" % [
        args[0],environment.fog_mode,environment.fog_depth_begin,environment.fog_depth_end,player.position])
    if image.is_empty() or image.save_png(args[1]) != OK:
        quit(3)
        return
    quit()

func _check_transitions(client) -> void:
    for city in ["gridania","limsa","uldah"]:
        client._enter_town(city)
        var environment: Environment = client.view_environment.environment
        var tint := Color8(35,109,178) if city == "limsa" else Color8(76,136,191)
        if environment != client.town_environment or environment.fog_mode != Environment.FOG_MODE_DEPTH or not environment.fog_enabled or not environment.fog_light_color.is_equal_approx(tint) or environment.fog_depth_begin != 300.0:
            printerr("Town daylight mismatch: ",city)
            quit(4)
            return
    client._set_dungeon_environment(true)
    if client.source_environment_report.has("error") or client.view_environment.environment != client.dungeon_environment:
        printerr("Dungeon environment did not restore")
        quit(5)
        return
    client._set_dungeon_environment(false)
    if client.view_environment.environment != client.preview_environment or client.preview_environment.fog_enabled:
        printerr("Character preview retained town lighting")
        quit(6)
        return
    print("All three town profiles, dungeon lighting and character preview switched correctly")
    quit()
