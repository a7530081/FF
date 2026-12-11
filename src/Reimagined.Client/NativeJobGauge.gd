extends Control

# Native atlas regions and hierarchical transforms come from the original ULD.
# Runtime state selects layers; native transition timelines are not yet emulated.
var layouts: Array[Dictionary] = []
var actor: Dictionary = {}

func configure(project_root: String) -> void:
    for kind in ["jobhudblm0", "jobhudblm1"]:
        var path = project_root + "/state/conversion-cache/ui/gauges/" + kind + "-layout.json"
        var layout: Dictionary = {}
        if FileAccess.file_exists(path):
            layout = JSON.parse_string(FileAccess.get_file_as_string(path))
            layout["textures"] = {}
            for atlas in layout.atlas:
                if FileAccess.file_exists(atlas.path):
                    layout.textures[int(atlas.Id)] = ImageTexture.create_from_image(Image.load_from_file(atlas.path))
            layout["widget_nodes"] = _index(layout.widgets[0].Nodes if layout.widgets is Array else layout.widgets.Nodes)
            layout["component_nodes"] = {}
            for component in layout.components:
                layout.component_nodes[int(component.Id)] = _index(component.Nodes)
            layout["part_lists"] = {}
            for parts in layout.parts:
                layout.part_lists[int(parts.Id)] = parts.Parts
        layouts.append(layout)
    position = Vector2(176,654)
    custom_minimum_size = Vector2(214,224)
    mouse_filter = Control.MOUSE_FILTER_IGNORE
    visible = false

func _index(nodes: Array) -> Dictionary:
    var result = {}
    for node in nodes: result[int(node.NodeId)] = node
    return result

func update_actor(value: Dictionary) -> void:
    actor = value
    visible = true
    queue_redraw()

func _draw() -> void:
    if layouts.size() != 2 or layouts[0].is_empty() or actor.is_empty(): return
    var known: Dictionary = actor.get("abilities",{})
    var fire = int(actor.get("astralFire",0))
    var ice = int(actor.get("umbralIce",0))
    var enochian = bool(actor.get("enochianActive",known.has("blm.enochian") and maxi(fire,ice) > 0))
    var enochian_eligible = bool(actor.get("enochianEligible",known.has("blm.enochian")))
    var polyglot_max = int(actor.get("polyglotMaximum",0))
    if enochian_eligible:
        _image_node(0,32)
        _image_node(0,31 if enochian else 30)
    if polyglot_max > 0:
        for index in range(polyglot_max):
            var node_id = 6+index
            _image_node(0,node_id,7,Color.WHITE if index < actor.get("polyglot",0) else Color(0.42,0.42,0.42,1))
            if index < actor.get("polyglot",0): _image_node(0,node_id,5)
        var progress = clampf(float(actor.get("polyglotProgressTicks",0))/1800.0,0,1)
        _image_node(0,4,2,Color.WHITE,-1,progress*90.0)
    _image_node(0,26)
    if bool(actor.get("paradoxEligible",known.has("blm.paradox"))):
        _image_node(0,25)
        if actor.get("paradox",false): _image_node(0,23,10)
    _image_node(0,13,0,Color.WHITE,2 if fire > 0 else 1 if ice > 0 else 24)
    for index in range(maxi(fire,ice)):
        _image_node(0,15+index,6 if fire > 0 else 11)
    var hearts_max = int(actor.get("umbralHeartsMaximum",3 if known.has("blm.umbral_hearts") else 0))
    for index in range(hearts_max):
        _image_node(0,19+index,4)
        if index < actor.get("umbralHearts",0): _image_node(0,19+index,3)
    var soul_max = int(actor.get("astralSoulMaximum",6 if known.has("blm.astral_soul") else 0))
    if soul_max > 0 and not layouts[1].is_empty():
        _image_node(1,14)
        for index in range(soul_max):
            _image_node(1,8+index,4,Color.WHITE if index < actor.get("astralSoul",0) else Color(0.22,0.22,0.22,1))
    draw_set_transform_matrix(Transform2D.IDENTITY)

func _transform(nodes: Dictionary,id: int,extra_rotation: float = 0.0) -> Transform2D:
    if id == 0 or not nodes.has(id): return Transform2D.IDENTITY
    var n: Dictionary = nodes[id]
    var origin = Vector2(n.OriginX,n.OriginY)
    var local = Transform2D(deg_to_rad(float(n.Rotation)+extra_rotation),Vector2(n.ScaleX,n.ScaleY),0,Vector2(n.X,n.Y)+origin)
    local.origin -= local.basis_xform(origin)
    return _transform(nodes,int(n.ParentId))*local

func _image_node(layout_id: int,widget_id: int,component_node_id: int = 0,tint: Color = Color.WHITE,part_override: int = -1,extra_rotation: float = 0.0) -> void:
    var layout: Dictionary = layouts[layout_id]
    var nodes: Dictionary = layout.widget_nodes
    var node: Dictionary = nodes[widget_id]
    var transform = _transform(nodes,widget_id)
    if layout_id == 1: transform = Transform2D(0,Vector2(-140,54))*transform
    if component_node_id > 0:
        var component: Dictionary = layout.component_nodes[int(node.NodeType)]
        transform *= _transform(component,component_node_id,extra_rotation)
        node = component[component_node_id]
    var image_data: Dictionary = node.get("Node",{})
    if not image_data.has("PartListId"): return
    var parts: Array = layout.part_lists[int(image_data.PartListId)]
    var part: Dictionary = parts[part_override if part_override >= 0 else int(image_data.PartId)]
    var texture: Texture2D = layout.textures.get(int(part.TextureId))
    if texture == null: return
    var size = Vector2(node.W,node.H)
    var uv = Rect2(part.U,part.V,part.W,part.H)
    draw_set_transform_matrix(transform)
    draw_texture_rect_region(texture,Rect2(Vector2.ZERO,size),uv,tint)
