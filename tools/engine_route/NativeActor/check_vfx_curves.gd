extends SceneTree
const Curves = preload("NativeVfxCurves.gd")
func _initialize() -> void:
    var args := OS.get_cmdline_user_args()
    var cases: Array = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
    var result: Array = []
    for item in cases:
        result.append(Curves.evaluate(item["curve"], float(item["frame"])))
    FileAccess.open(args[1], FileAccess.WRITE).store_string(JSON.stringify(result))
    print("Native curve cases evaluated: ", result.size())
    quit()
