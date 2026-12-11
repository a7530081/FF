extends Node3D

var phase="flight"
var element: String
var age: float
var lifetime: float
var source: Node3D
var target: Node3D
var start: Vector3
var end: Vector3
var launched=false
var target_offset: Vector3
const ARROW_AXIS=Vector3(-1.0156,0,.081)
static var mesh: Mesh

static func configure(project: String) -> void:
    if mesh!=null: return
    var path=project.path_join("state/conversion-cache/quest-gear/parts/w0601b0001-v0008/arrow.gltf")
    if not FileAccess.file_exists(path): return
    var importer=GLTFDocument.new()
    var state=GLTFState.new()
    if importer.append_from_file(path,state)!=OK: return
    var model=importer.generate_scene(state)
    var parts=model.find_children("*","MeshInstance3D",true,false)
    if not parts.is_empty(): mesh=parts[0].mesh
    model.free()

func _ready() -> void:
    var arrow=MeshInstance3D.new()
    var nocked=nocked_on(source)
    arrow.mesh=nocked.mesh if nocked!=null else mesh
    arrow.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(arrow)

func draw_frame() -> void:
    if not launched:
        if is_instance_valid(source):
            var nocked=nocked_on(source)
            if nocked is MeshInstance3D: start=nocked.global_transform*nocked.get_aabb().get_center()
        launched=true
    if is_instance_valid(target): end=target.global_position+target_offset
    var direction=start.direction_to(end)
    if direction.length_squared()>.9: quaternion=Quaternion(ARROW_AXIS.normalized(),direction)
    position=start.lerp(end,clampf(age/lifetime,0,1))

static func nocked_on(actor: Node3D) -> MeshInstance3D:
    if not is_instance_valid(actor): return null
    if actor.has_meta("equipped_arrow"): return actor.get_meta("equipped_arrow")
    return actor.find_child("NockedArrow",true,false) as MeshInstance3D
