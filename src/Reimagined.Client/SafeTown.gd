extends Node3D

const SPAWN = Vector3(0,0,5.0)
const INTERACTION_RANGE = 2.5
const GATE_ENTRY_Z = -7.95
const STATIONS = {
    "quest": {"role":"冒險委託","position":Vector3(-4.4,0,-2.1),"accent":Color("e9be7c")},
    "gear": {"role":"裝備整備","position":Vector3(4.4,0,1.5),"accent":Color("8acbe4")},
    "route": {"role":"出發","position":Vector3(0,0,-6.9),"accent":Color("b0d9a2")},
}

var people: Dictionary = {}
var residents: Dictionary = {}
var markers: Dictionary = {}
var props_loaded: Array[String] = []
var surfaces_loaded: Array[String] = []
var origin_town_id = ""
var scene_issues: Array[String] = []
var height_grid: Dictionary = {}
var native_instances = 0
var travel: Dictionary = {}
var travel_root := ""
var gate_scene: Node3D
var inside_gate := false

func build(project_root: String, city_id: String = "uldah") -> void:
    origin_town_id = city_id
    var root = project_root.path_join("state/conversion-cache/towns").path_join(city_id)
    var manifest = root.path_join("district.json")
    if not FileAccess.file_exists(manifest):
        scene_issues.append("缺少城鎮場景資料：" + city_id)
        return
    var district = JSON.parse_string(FileAccess.get_file_as_string(manifest))
    if not district is Dictionary or district.get("city") != city_id:
        scene_issues.append("城鎮資料不符：" + city_id)
        return
    var document = GLTFDocument.new()
    var data = GLTFState.new()
    if document.append_from_file(root.path_join("models/district.gltf"),data) != OK:
        scene_issues.append("城鎮模型讀取失敗：" + city_id)
        return
    var streets = document.generate_scene(data) as Node3D
    if streets == null:
        scene_issues.append("城鎮場景載入失敗：" + city_id)
        return
    _filter_materials(streets,_water_materials(district.get("waterInputs",[]),root,data))
    var c: Array = district.center
    var shift = Vector3(c[0],c[1],c[2])
    if int(district.facing) == -1:
        streets.rotation.y = PI
    streets.position = -(streets.transform.basis * shift)
    add_child(streets)
    height_grid = district.heightGrid
    native_instances = streets.find_children("*","MeshInstance3D",true,false).size()
    props_loaded.assign(district.modelPaths)
    surfaces_loaded.assign(district.materials)
    var resident_root = root.path_join("npcs")
    var roster = resident_root.path_join("roster.json")
    if FileAccess.file_exists(roster):
        var entries = JSON.parse_string(FileAccess.get_file_as_string(roster))
        if entries is Dictionary: residents = entries
    for id in STATIONS:
        _station(id,resident_root)
    travel_root = root.path_join("travel")
    if FileAccess.file_exists(travel_root.path_join("travel.json")):
        travel = JSON.parse_string(FileAccess.get_file_as_string(travel_root.path_join("travel.json")))
        _build_travel_points()
    hide()

func _travel_label(title: String,at: Vector3) -> Label3D:
    var label := Label3D.new()
    label.text=title
    label.billboard=BaseMaterial3D.BILLBOARD_ENABLED
    label.font_size=32
    label.pixel_size=0.006
    label.outline_size=9
    label.modulate=Color("9ddde7")
    label.position=at
    add_child(label)
    return label

func _build_travel_points() -> void:
    var crystal := station_position("aetheryte")
    if not bool(travel.crystalInOriginalPlacement):
        var marker := preload("NativeScene.gd").new()
        marker.name="NativeAethernetShard"
        marker.position=crystal+Vector3(-0.2,0,-0.85)
        marker.position.y=surface_height(marker.position)
        add_child(marker)
        marker.load_manifest(travel_root.path_join("crystal.json"),travel_root.path_join("model-lookup.json"),_vec(travel.crystalNative),INF,true)
        native_instances+=marker.loaded_instances
    markers["aetheryte"]=_travel_label(crystal_name(),crystal+Vector3.UP*2.45)
    var gate_hint:=gate_approach_position()
    _travel_label("城門　"+field_name(),gate_hint+Vector3.UP*2.8)

func _vec(v: Array) -> Vector3:
    return Vector3(v[0],v[1],v[2])

func field_name() -> String:
    return {"limsa":"中央拉諾西亞","uldah":"西薩納蘭","gridania":"黑衣森林中央林區"}[origin_town_id]

func crystal_name() -> String:
    return "以太之光" if origin_town_id=="gridania" else "小型以太之光"

func gate_approach_position() -> Vector3:
    var at:=Vector3(3.4 if origin_town_id=="gridania" else 0.0,0,GATE_ENTRY_Z)
    at.y=surface_height(at)+0.04
    return at

func gate_position() -> Vector3:
    var at:=gate_approach_position()
    var length:=float(travel.get("gateLength",0))
    at.z-=length
    if not travel.is_empty():
        var i:=floori(length)
        at.y+=lerpf(travel.floor[i][2],travel.floor[i+1][2],length-i)+0.04
    return at

func at_field_exit(at: Vector3) -> bool:
    return inside_gate and at.z<=gate_position().z+0.05

func _gate_mode(active: bool) -> void:
    if active==inside_gate:return
    if active and gate_scene==null:
        var chunk:=preload("NativeScene.gd").new()
        chunk.name="NativeFieldGate"
        var direction:Array=travel.directionXZ
        chunk.rotation.y=atan2(float(direction[0]),-float(direction[1]))
        chunk.position=gate_approach_position()
        chunk.load_manifest(travel_root.path_join("gate.json"),travel_root.path_join("model-lookup.json"),_vec(travel.returnNative),INF,true)
        gate_scene=chunk
        add_child(chunk)
        _show_destination()
    inside_gate=active
    for child in get_children():
        if child is Node3D: child.visible=active if child==gate_scene else not active

func reset_arrival() -> void:
    _gate_mode(false)

func _show_destination() -> void:
    var path:=travel_root.path_join("destination.png")
    if not FileAccess.file_exists(path):return
    var image:=Image.load_from_file(path)
    if image==null:return
    var material:=ShaderMaterial.new()
    material.shader=preload("TownGateVista.gdshader")
    material.set_shader_parameter("destination",ImageTexture.create_from_image(image))
    var mesh:=QuadMesh.new()
    mesh.size=Vector2(100,62.5)
    mesh.material=material
    var vista:=MeshInstance3D.new()
    vista.name="DestinationVista"
    vista.mesh=mesh
    vista.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    gate_scene.add_child(vista)
    vista.global_transform=Transform3D(Basis(),gate_position()+Vector3(0,3,-40))

func _water_materials(inputs: Array,root: String,data: GLTFState) -> Dictionary:
    var result = {}
    var textures = {}
    var materials := data.get_materials()
    for source in inputs:
        var water := ShaderMaterial.new()
        water.shader = preload("TownWater.gdshader")
        for key in ["wave0","wave1"]:
            var path = root.path_join("models").path_join(source[key])
            if not textures.has(path):
                var bitmap = Image.load_from_file(path)
                if bitmap == null: continue
                bitmap.generate_mipmaps()
                textures[path] = ImageTexture.create_from_image(bitmap)
            water.set_shader_parameter(key,textures[path])
        for key in ["tint0","tint1","surfaceTint"]:
            var color: Array = source.get(key,source.tint1)
            water.set_shader_parameter(key,Vector3(color[0],color[1],color[2]))
        result[materials[int(source.material)].get_rid()] = water
    return result

func _filter_materials(streets: Node3D,water: Dictionary) -> void:
    var visited = {}
    var filtered = {}
    for node in streets.find_children("*","MeshInstance3D",true,false):
        for i in range(node.mesh.get_surface_count()):
            var mat = node.get_active_material(i) as StandardMaterial3D
            if mat == null: continue
            if water.has(mat.get_rid()):
                node.mesh.surface_set_material(i,water[mat.get_rid()])
                continue
            if visited.has(mat.get_rid()): continue
            visited[mat.get_rid()] = true
            mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
            var tex = mat.albedo_texture
            if tex == null: continue
            if not filtered.has(tex.get_rid()):
                var bitmap = tex.get_image()
                if bitmap != null and not bitmap.has_mipmaps() and bitmap.generate_mipmaps() == OK:
                    filtered[tex.get_rid()] = ImageTexture.create_from_image(bitmap)
                else:
                    filtered[tex.get_rid()] = tex
            mat.albedo_texture = filtered[tex.get_rid()]

func surface_height(at: Vector3) -> float:
    if height_grid.is_empty(): return NAN
    var width: int = int(height_grid.width)
    var height: int = int(height_grid.height)
    var fx = clampf((at.x-float(height_grid.xMin))/float(height_grid.step),0.0,width-1.0)
    var fz = clampf((at.z-float(height_grid.zMin))/float(height_grid.step),0.0,height-1.0)
    var ix = mini(floori(fx),width-2)
    var iz = mini(floori(fz),height-2)
    var i = iz*width+ix
    var values: Array = height_grid["values"]
    for offset in [0,1,width,width+1]:
        if values[i+offset] == null: return NAN
    return lerpf(lerpf(values[i],values[i+1],fx-ix),lerpf(values[i+width],values[i+width+1],fx-ix),fz-iz)

func spawn_position() -> Vector3:
    var ground = surface_height(SPAWN)
    return SPAWN + Vector3.UP*(ground+0.04) if is_finite(ground) else SPAWN

func camera_offset(at_station: bool) -> Vector3:
    if origin_town_id == "limsa":
        return Vector3(2.6,3.6,5.8) if not at_station else Vector3(1.2,2.9,4.5)
    if origin_town_id == "gridania":
        return Vector3(0.9,3.2,4.8) if not at_station else Vector3(0.7,2.8,4.0)
    return Vector3(1.5,3.8,6.4) if not at_station else Vector3(1.1,3.2,5.2)

func station_position(id: String) -> Vector3:
    if id=="aetheryte":
        var pos:Vector3={"limsa":Vector3(-1.85,0,2.7),"uldah":Vector3(-3.8,0,3.1),"gridania":Vector3(0,0,3.7)}[origin_town_id]
        pos.y=surface_height(pos)
        return pos
    var at: Vector3 = STATIONS[id].position
    if origin_town_id == "limsa":
        at.x = clampf(at.x,-2.1,2.1)
    elif origin_town_id == "gridania" and id == "route":
        at.x = 3.4
    at.y = surface_height(at)
    return at

func resident_name(id: String) -> String:
    if id=="aetheryte":return crystal_name()
    return str(residents.get(id,{}).get("name",STATIONS[id].role))

func _station(id: String,resident_root: String) -> void:
    var data: Dictionary = STATIONS[id]
    var node = Node3D.new()
    node.position = station_position(id)
    add_child(node)
    var path = resident_root.path_join(id + ".scn")
    var resident_scene = load(path) as PackedScene if FileAccess.file_exists(path) else null
    if resident_scene != null and residents.has(id):
        var model = resident_scene.instantiate() as Node3D
        model.scale *= float(residents[id].get("heightScale",1.0))
        node.add_child(model)
        people[id] = model
        if model.has_meta("animation_player_path"):
            var player = model.get_node(model.get_meta("animation_player_path")) as AnimationPlayer
            if player.has_animation("idle"):
                player.play("idle")
                player.advance(0.0)
    else:
        scene_issues.append("缺少居民外觀：" + origin_town_id + "/" + id)
    var marker = Label3D.new()
    marker.position.y = face_position(id).y - node.position.y + 0.4
    marker.text = "%s\n%s" % [resident_name(id),data.role]
    marker.billboard = BaseMaterial3D.BILLBOARD_ENABLED
    marker.font_size = 42
    marker.pixel_size = 0.006
    marker.modulate = data.accent
    marker.outline_size = 12
    node.add_child(marker)
    markers[id] = marker

func face_position(id: String) -> Vector3:
    var actor = people.get(id) as Node3D
    if actor != null and actor.has_meta("skeleton_path"):
        var skeleton = actor.get_node_or_null(actor.get_meta("skeleton_path")) as Skeleton3D
        if skeleton != null:
            var head = skeleton.find_bone("j_kao")
            if head >= 0:
                return to_local(skeleton.to_global(skeleton.get_bone_global_pose(head).origin)) + Vector3.UP * 0.08
    return station_position(id) + Vector3.UP * 1.6

func show_station_labels(except_id: String) -> void:
    for id in markers:
        markers[id].visible = id != except_id

func nearest_station(at: Vector3) -> String:
    if inside_gate:return ""
    var result = ""
    var nearest = INTERACTION_RANGE
    for id in STATIONS.keys()+([] if travel.is_empty() else ["aetheryte"]):
        var target = station_position(id)
        var distance = Vector2(at.x,at.z).distance_to(Vector2(target.x,target.z))
        if distance < nearest:
            nearest = distance
            result = id
    return result

func move_player(at: Vector3, input: Vector2, delta: float) -> Vector3:
    var distance = input * 4.0 * delta
    if not travel.is_empty():
        var approach:=gate_approach_position()
        if not inside_gate and at.z+distance.y<=GATE_ENTRY_Z and absf(at.x-approach.x)<1.9 and distance.y<0:
            _gate_mode(true)
        if inside_gate:
            if at.z>=GATE_ENTRY_Z-0.02 and distance.y>0:
                _gate_mode(false)
            else:
                var x:=clampf(at.x+distance.x-approach.x,-1.5,1.5)
                var d:=clampf(GATE_ENTRY_Z-at.z-distance.y,0,float(travel.gateLength))
                var ix:=floori(x)+2
                var iz:=floori(d)
                var data:Array=travel.floor
                if data[iz][ix]==null or data[iz][ix+1]==null or data[iz+1][ix]==null or data[iz+1][ix+1]==null:return at
                var y:=lerpf(lerpf(data[iz][ix],data[iz][ix+1],x-floorf(x)),lerpf(data[iz+1][ix],data[iz+1][ix+1],x-floorf(x)),d-iz)
                return Vector3(approach.x+x,approach.y+y+0.04,GATE_ENTRY_Z-d)
    var side_limit = 2.45 if origin_town_id == "limsa" else 5.6
    var next = Vector3(clampf(at.x+distance.x,-side_limit,side_limit),0,clampf(at.z+distance.y,-8.1,7.4))
    var ground = surface_height(next)
    if not is_finite(ground): return at
    next.y = ground+0.04
    return next

func turn_to_player(id: String,at: Vector3,delta: float) -> void:
    if not people.has(id): return
    var direction: Vector3 = at - station_position(id)
    if direction.length_squared() < 0.001: return
    var actor: Node3D = people[id]
    actor.rotation.y = lerp_angle(actor.rotation.y,atan2(direction.x,direction.z),1.0-exp(-delta*9.0))

func greet(id: String) -> void:
    if not people.has(id): return
    var model: Node3D = people[id]
    if model.has_meta("animation_player_path"):
        var player = model.get_node(model.get_meta("animation_player_path")) as AnimationPlayer
        if player.has_animation("greet"):
            player.play("greet",0.15)
            player.queue("idle")
