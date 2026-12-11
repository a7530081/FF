extends Node3D

signal preview_changed(row: Dictionary)

var marks=preload("TargetMarks.gd").new()
var ribbon=ImmediateMesh.new()
var material=ShaderMaterial.new()
var residents: Dictionary={}
var pack_members: Array[String]=[]
var selected: String=""
var pinned:=false
var dismissed:=false
var linked_to: Array[String]=[]
var visitor:=Vector3.ZERO
var on_foot:=true
var inspecting:=true

func build(project_root: String) -> void:
    marks.configure(project_root)
    add_child(marks)
    material.shader=preload("FieldAggroLines.gdshader")
    var display=MeshInstance3D.new()
    display.mesh=ribbon
    display.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(display)

func add_resident(id: String,actor: Node3D,member: bool,info: Dictionary) -> void:
    var bounds=AABB()
    var has_mesh=false
    for part in actor.find_children("*","MeshInstance3D",true,false):
        if part.mesh==null: continue
        var local_box: AABB=global_transform.affine_inverse()*part.global_transform*part.get_aabb()
        bounds=bounds.merge(local_box) if has_mesh else local_box
        has_mesh=true
    var feet=to_local(actor.global_position)
    var height=clampf(bounds.end.y-feet.y,.35,5.5)
    var radius=clampf(maxf(bounds.size.x,bounds.size.z)*.42,.28,3.5)
    actor.set_meta("target_height",height)
    actor.set_meta("target_radius",radius)
    var pick=Area3D.new()
    pick.position=feet
    pick.collision_layer=128
    pick.collision_mask=0
    var shape=CollisionShape3D.new()
    var cylinder=CylinderShape3D.new()
    cylinder.height=height
    cylinder.radius=radius
    shape.shape=cylinder
    shape.position.y=height*.5
    pick.add_child(shape)
    add_child(pick)
    residents[id]={"actor":actor,"pick":pick,"preview":info}
    pick.set_meta("field_target_id",id)
    if member: pack_members.append(id)

func configure_view(position: Vector3,foot: bool,enabled: bool,preview_radius: float,auto_select: bool=false) -> void:
    visitor=position
    on_foot=foot
    inspecting=enabled
    var nearest=""
    var distance=preview_radius
    for id in residents:
        var row: Dictionary=residents[id]
        var available: bool=enabled and row.actor.visible
        row.pick.collision_layer=128 if available else 0
        if not available: continue
        var point: Vector3=row.actor.global_position
        var d=Vector2(visitor.x-point.x,visitor.z-point.z).length()
        if d<distance:
            nearest=id
            distance=d
    if not enabled:
        clear_selection()
        return
    if not selected.is_empty() and not residents[selected].actor.visible:
        pinned=false
    if nearest.is_empty(): dismissed=false
    if not pinned:
        select(nearest if auto_select and foot and not dismissed else "",false)

func select(id: String,by_player: bool) -> void:
    pinned=by_player and not id.is_empty()
    if id==selected: return
    selected=id
    if id.is_empty():
        marks.clear()
    else:
        marks.sync([{"id":id,"health":1}],{id:residents[id].actor},id)
    preview_changed.emit(current_row())

func current_row() -> Dictionary:
    if selected.is_empty(): return {}
    return residents[selected].preview

func clear_selection() -> void:
    select("",false)
    linked_to.clear()
    ribbon.clear_surfaces()

func cancel() -> bool:
    if selected.is_empty(): return false
    dismissed=true
    clear_selection()
    return true

func cycle(camera: Camera3D,step: int) -> bool:
    var candidates: Array=[]
    var rect=get_viewport().get_visible_rect()
    for id in residents:
        var actor: Node3D=residents[id].actor
        if not actor.visible or camera.is_position_behind(actor.global_position): continue
        if rect.has_point(camera.unproject_position(_center(actor))): candidates.append(id)
    if candidates.is_empty(): return false
    candidates.sort_custom(func(a,b):
        return visitor.distance_squared_to(residents[a].actor.global_position)<visitor.distance_squared_to(residents[b].actor.global_position))
    var index=candidates.find(selected)
    var next=posmod(index+step,candidates.size()) if index>=0 else (0 if step>0 else candidates.size()-1)
    select(candidates[next],true)
    return true

func pick(camera: Camera3D,screen: Vector2) -> bool:
    var origin=camera.project_ray_origin(screen)
    var ray=PhysicsRayQueryParameters3D.create(origin,origin+camera.project_ray_normal(screen)*camera.far,128)
    ray.collide_with_areas=true
    ray.collide_with_bodies=false
    var hit=camera.get_world_3d().direct_space_state.intersect_ray(ray)
    if not hit.has("collider"): return false
    var id=str(hit.collider.get_meta("field_target_id",""))
    if not residents.has(id): return false
    select(id,true)
    return true

func _center(actor: Node3D) -> Vector3:
    return actor.global_position+Vector3.UP*(float(actor.get_meta("target_height"))*.56)

func _draw_segment(a: Vector3,b: Vector3,eye: Vector3) -> void:
    var side=(b-a).cross(eye-(a+b)*.5).normalized()*.055
    # A camera-facing ribbon keeps the thin core legible at oblique viewing angles.
    var points=[a-side,a+side,b+side,a-side,b+side,b-side]
    var uvs=[Vector2.ZERO,Vector2(0,1),Vector2.ONE,Vector2.ZERO,Vector2.ONE,Vector2(1,0)]
    for i in points.size():
        ribbon.surface_set_uv(uvs[i])
        ribbon.surface_add_vertex(to_local(points[i]))

func _process(_delta: float) -> void:
    ribbon.clear_surfaces()
    linked_to.clear()
    if not inspecting or not on_foot or selected not in pack_members: return
    var camera=get_viewport().get_camera_3d()
    if camera==null: return
    var source: Node3D=residents[selected].actor
    if not source.is_visible_in_tree(): return
    for id in pack_members:
        if id!=selected and residents[id].actor.is_visible_in_tree(): linked_to.append(id)
    if linked_to.is_empty(): return
    ribbon.surface_begin(Mesh.PRIMITIVE_TRIANGLES,material)
    for id in linked_to:
        _draw_segment(_center(source),_center(residents[id].actor),camera.global_position)
    ribbon.surface_end()
