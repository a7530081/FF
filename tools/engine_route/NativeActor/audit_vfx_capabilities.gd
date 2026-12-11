extends SceneTree
const Interpreter = preload("NativeVfxFrameInterpreter.gd")
func _initialize() -> void:
    var args := OS.get_cmdline_user_args()
    var contract: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    var reports := {}
    for path in contract["effects"]:
        var interpreter := Interpreter.new()
        root.add_child(interpreter)
        var report: Dictionary = interpreter.configure(contract["effects"][path], true)
        report["eventBindings"] = []
        for event in interpreter.events:
            if not report["eventBindings"].has([event["emitter"], event["particle"], event["binder"]]):
                report["eventBindings"].append([event["emitter"], event["particle"], event["binder"]])
        reports[path] = report
        print(path, " events=", interpreter.events.size(), " bindings=", report["eventBindings"])
        interpreter.free()
    FileAccess.open(args[1], FileAccess.WRITE).store_string(JSON.stringify(reports, "  "))
    quit()
