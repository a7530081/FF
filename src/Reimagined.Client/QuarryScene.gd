extends Node3D

const NativeScene = preload("NativeScene.gd")
const DISTRICTS = {"windcut.forecourt":"forecourt","windcut.ridge":"ridge","drill.towers-stack":"forecourt"}

var environment: Environment
var cache: String
var current_district = ""
var scenery: Node3D
var source_lights: Array = []

func build(project_root: String, _bounds: Dictionary) -> void:
    cache = project_root.path_join("state/conversion-cache/copperbell")
    environment = Environment.new()
    environment.background_mode = Environment.BG_COLOR
    environment.background_color = Color("2d2c30")
    environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    environment.ambient_light_color = Color("e3d7ca")
    environment.ambient_light_energy = 0.85
    environment.fog_enabled = true
    environment.fog_light_color = Color("5a5150")
    environment.fog_density = 0.012

func show_encounter(encounter_id: String) -> void:
    var district: String = DISTRICTS.get(encounter_id,"")
    if district.is_empty() or district == current_district: return
    current_district = district
    if scenery != null:
        remove_child(scenery)
        scenery.queue_free()
        scenery = null
    var manifest = cache.path_join(district + ".json")
    var lookup = cache.path_join("models/model-lookup.json")
    if not FileAccess.file_exists(manifest) or not FileAccess.file_exists(lookup):
        push_error("缺少銅鈴銅山場景：" + district)
        return
    var region = JSON.parse_string(FileAccess.get_file_as_string(manifest))
    if not region is Dictionary or region.get("center",[]).size() != 3:
        push_error("銅鈴銅山定位資料無法讀取：" + district)
        return
    var center = Vector3(region.center[0],region.center[1],region.center[2])
    scenery = NativeScene.new()
    add_child(scenery)
    scenery.load_manifest(manifest,lookup,center,INF)
    source_lights = preload("NativeEnvironment.gd").add_local_lights(scenery,region.get("lights",[]),center)
