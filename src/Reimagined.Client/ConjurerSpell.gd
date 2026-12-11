extends "NativeSkillVisual.gd"

# Each tier uses its own release timeline and target effect from the TC Action row.
const SOURCE_IDS = {"earth":"119", "heal":"120", "wind":"121","cure_ii":"135"}
const HEALING_MATERIAL = preload("HealingParticle.gdshader")
func prepare(kind: String, school: String, start: Vector3, end: Vector3, seconds: float,
        data: Dictionary, quad: QuadMesh) -> bool:
    if not data.get("actions",{}).has(SOURCE_IDS[school]): return false
    phase = kind
    element = school
    lifetime = seconds
    anchor = end if kind == "impact" else start
    var action: Dictionary = data.actions[SOURCE_IDS[school]]
    if kind == "charge":
        _layer(data, action.sharedCast, 1, "glow", quad)
        _layer(data, action.cast, 0, "halo", quad)
        for i in range(4):
            _layer(data, action.sharedCast, 2, "orbit", quad, i)
    elif kind == "release":
        var end_path = ""
        for event in data.timelines[action.release]:
            if event.tag == "C002":
                for shared in data.timelines.get(str(event.path)+".tmb",[]):
                    if shared.tag == "C012": end_path = shared.path
        if end_path.is_empty(): return false
        _layer(data, end_path, 0, "flash", quad)
        for i in range(4):
            _layer(data, end_path, 2, "burst", quad, i)
    else:
        var impact = ""
        for event in data.timelines[action.release]:
            if event.tag == "C012": impact = event.path
        if impact.is_empty(): return false
        match school:
            "earth":
                for i in range(7): _layer(data, impact, 0, "rock", quad, i)
                for i in range(5): _layer(data, impact, 2, "dust", quad, i)
            "heal":
                for p in range(2):
                    var interval=int(data.effects[impact].particles[p].powderIntervalCount)
                    for i in range(interval*3):
                        _healing_layer(data,impact,p,"mote",quad,i)
            "cure_ii":
                for i in range(3): _healing_layer(data,impact,0,"ring",quad,i)
                for p in [1,2]: _healing_layer(data,impact,p,"late_ring",quad)
                _healing_layer(data,impact,3,"late_glow",quad)
                for i in range(3): _healing_layer(data,impact,5,"tier_two_spark",quad,i)
            "wind":
                _layer(data, impact, 0, "wind_glow", quad)
                for i in range(3): _layer(data, impact, i+2, "gust", quad, i)
    return not layers.is_empty()

func _healing_layer(data: Dictionary,path: String,index: int,motion: String,quad: QuadMesh,copy: int=0) -> void:
    _layer(data,path,index,motion,quad,copy)
    var layer=layers.back()
    var p: Dictionary=layer.particle
    var mat=ShaderMaterial.new()
    mat.shader=HEALING_MATERIAL
    mat.set_shader_parameter("source_texture",data.textures[p.texture].texture)
    mat.set_shader_parameter("billboard",p.model==null)
    mat.set_shader_parameter("screen_blend",int(p.blend)==4)
    mat.set_shader_parameter("mirror_quadrants",p.get("windmillUv")==1)
    layer.node.material_override=mat
    layer.healing_material=mat

func _draw_healing(layer: Dictionary) -> void:
    var p: Dictionary=layer.particle
    var node: MeshInstance3D=layer.node
    var i: int=layer.copy
    var frame=age*30.0
    var theta=i*2.399963
    if layer.motion=="mote":
        var interval=int(p.powderIntervalCount)
        var burst=floori(float(i)/interval)
        frame-=burst*float(p.powderIntervalLife)+i%interval
        theta+=0.8 if float(p.life)<20.0 else 0.0
        var height=float(i%interval)/maxf(1.0,interval-1.0)
        var radius=0.74+0.55*sin(height*PI)
        node.position=Vector3(cos(theta)*radius,-0.65+1.9*height,sin(theta)*radius)
        node.position.y+=_channel(p.verticalKeys,frame,2,0.0)
    elif layer.motion in ["late_ring","late_glow"]:
        frame-=9.0
    elif layer.motion=="tier_two_spark":
        node.position=Vector3(cos(theta),0.35+0.22*i,sin(theta))*0.88
    node.visible=frame>=0.0 and frame<float(p.life)
    if not node.visible: return
    var size=_channel(p.scaleKeys,frame,2,1.0)
    node.scale=Vector3.ONE*maxf(size,0.001)
    var rotation_keys: Dictionary=p.rotationKeys
    if p.model!=null:
        node.rotation=Vector3(_channel(rotation_keys.get("X",[]),frame,2,0.0),
            _channel(rotation_keys.get("Y",[]),frame,2,0.0),_channel(rotation_keys.get("Z",[]),frame,2,0.0))
        if layer.motion=="ring": node.rotation.z+=i*1.256637
    else:
        layer.healing_material.set_shader_parameter("turn",theta+_channel(rotation_keys.get("Y",[]),frame,2,0.0))
    var tint=Color(_channel(p.rgbKeys,frame,0,1.0),_channel(p.rgbKeys,frame,1,1.0),
        _channel(p.rgbKeys,frame,2,1.0),_channel(p.alphaKeys,frame,2,1.0))
    layer.healing_material.set_shader_parameter("tint",tint)
    layer.healing_material.set_shader_parameter("brightness",_channel(p.brightnessKeys,frame,2,1.0))

func draw_frame() -> void:
    var u = clampf(age/lifetime,0.0,1.0)
    position = tracked_actor.position + Vector3.UP*1.2 if is_instance_valid(tracked_actor) else anchor
    for layer in layers:
        if layer.has("healing_material"):
            _draw_healing(layer)
            continue
        var node: MeshInstance3D = layer.node
        var i: int = layer.copy
        var theta = i * 2.399963
        var axis = Vector3(cos(theta),0,sin(theta))
        var t = u
        var size = 1.0
        match layer.motion:
            "glow","halo":
                t = minf(0.8,0.14 + 0.64*u)
                size = (1.1+u*0.62) if layer.motion == "glow" else (0.61+0.25*u)
                node.rotation.y = age*2.2
            "orbit":
                theta += age*3.4
                node.position = Vector3(cos(theta),0.2*sin(theta*2.0),sin(theta)) * (0.9-0.55*u)
                size = 0.38
            "flash","burst":
                size = 1.45 + 0.65*u if layer.motion == "flash" else 0.52
                if layer.motion == "burst": node.position = axis*u*0.95 + Vector3.UP*(0.3*u)
            "rock":
                node.position = axis*(0.16 + (0.8+0.15*(i%3))*sqrt(u)) + Vector3.UP*(-0.93+sin(PI*u)*(0.8+0.4*(i%3)))
                node.rotation = Vector3(theta+u*3.3,i*1.1-u*1.9,u*2.1)
                size = (1.0+0.16*(i%3))*(1.0-smoothstep(0.64,1.0,u))
            "dust":
                node.position = axis*(0.27+0.87*u) + Vector3.UP*(-0.7+u*0.5)
                size = 0.65+u
            "gust":
                node.position.y = -0.3+0.9*u
                node.rotation = Vector3(0.25*(i-1),theta+u*TAU*(1.2+i*0.2),0.32*(i-1))
                size = 1.4+u*0.65
            "wind_glow":
                size = 1.6+u*0.8
        node.scale = Vector3.ONE*maxf(0.001,size)
        var p: Dictionary = layer.particle
        var frame = t * float(p.life)
        var opacity = _channel(p.alphaKeys,frame,2,1.0)
        if phase == "impact" and element == "earth": opacity *= 1.0-smoothstep(0.73,1.0,u)
        layer.mat.albedo_color = Color(_channel(p.rgbKeys,frame,0,1.0),_channel(p.rgbKeys,frame,1,1.0),
            _channel(p.rgbKeys,frame,2,1.0),opacity)
