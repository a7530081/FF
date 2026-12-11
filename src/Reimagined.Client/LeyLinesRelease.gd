extends "NativeSkillVisual.gd"

const SCREEN_BLEND=preload("HealingParticle.gdshader")
const ACTION="3573"
const CASTER_EFFECT="/abi_thm_abl012c4m.avfx"

func prepare(data: Dictionary,quad: QuadMesh) -> bool:
    if not data.get("actions",{}).has(ACTION): return false
    var timeline=data.actions[ACTION].release
    phase="release"
    element="ley_lines"
    for event in data.timelines[timeline]:
        if event.tag!="C012" or not str(event.path).ends_with(CASTER_EFFECT): continue
        var onset=int(event.time)+int(event.get("actorTime",0))+int(event.get("trackTime",0))
        var source: Dictionary=data.effects[event.path]
        for birth in source.births:
            var index=int(birth.particle)
            var particle: Dictionary=source.particles[index]
            if particle.model==null or source.meshes[int(particle.model)]==null: continue
            _layer(data,event.path,index,"caster",quad)
            var layer: Dictionary=layers.back()
            layer.start_frame=onset+int(birth.frame)
            var material=ShaderMaterial.new()
            material.shader=SCREEN_BLEND
            material.set_shader_parameter("source_texture",data.textures[particle.texture].texture)
            material.set_shader_parameter("screen_blend",int(particle.blend)==4)
            material.set_shader_parameter("billboard",false)
            layer.node.material_override=material
            layer.material=material
            lifetime=maxf(lifetime,(layer.start_frame+particle.life)/30.0)
    return not layers.is_empty()

func draw_frame() -> void:
    if is_instance_valid(tracked_actor): global_position=tracked_actor.global_position
    for layer in layers:
        var p: Dictionary=layer.particle
        var frame=age*30.0-float(layer.start_frame)
        var node: MeshInstance3D=layer.node
        node.visible=frame>=0 and frame<float(p.life)
        if not node.visible: continue
        var scale_x=maxf(0.001,_channel(p.scaleTracks.get("X",[]),frame,2,1))
        var scale_y=maxf(0.001,_channel(p.scaleTracks.get("Y",[]),frame,2,scale_x))
        var scale_z=maxf(0.001,_channel(p.scaleTracks.get("Z",[]),frame,2,scale_x))
        node.scale=Vector3(scale_x,scale_y,scale_z)
        node.position.y=_channel(p.verticalKeys,frame,2,0)
        node.rotation=Vector3(_channel(p.rotationKeys.get("X",[]),frame,2,0),
            _channel(p.rotationKeys.get("Y",[]),frame,2,0),_channel(p.rotationKeys.get("Z",[]),frame,2,0))
        var tint=Color(_channel(p.rgbKeys,frame,0,1),_channel(p.rgbKeys,frame,1,1),
            _channel(p.rgbKeys,frame,2,1),_channel(p.alphaKeys,frame,2,1))
        layer.material.set_shader_parameter("tint",tint)
        layer.material.set_shader_parameter("brightness",_channel(p.brightnessKeys,frame,2,1))

