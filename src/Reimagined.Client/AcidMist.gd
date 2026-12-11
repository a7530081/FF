extends "NativeSkillVisual.gd"

const FOG_SHADER=preload("AcidMist.gdshader")
const EFFECT_SUFFIX="/m0005och01c0t.avfx"

func prepare(data: Dictionary,quad: QuadMesh) -> bool:
    if not data.get("actions",{}).has("364"): return false
    var timeline=data.actions["364"].release
    phase="release"
    element="acid_mist"
    for event in data.timelines[timeline]:
        if event.tag!="C012" or not str(event.path).ends_with(EFFECT_SUFFIX): continue
        var onset=int(event.actorTime)+int(event.trackTime)+int(event.time)
        var effect: Dictionary=data.effects[event.path]
        for birth in effect.births:
            var i=int(birth.particle)
            if i not in [3,4]: continue
            _layer(data,event.path,i,"fog",quad)
            var layer: Dictionary=layers.back()
            var p: Dictionary=layer.particle
            var mat=ShaderMaterial.new()
            mat.shader=FOG_SHADER
            mat.set_shader_parameter("smoke",data.textures[p.texture].texture)
            mat.set_shader_parameter("billboard",i==3)
            if p.has("secondaryTexture"):
                mat.set_shader_parameter("cloud",data.textures[p.secondaryTexture].texture)
                mat.set_shader_parameter("use_cloud",true)
            layer.node.material_override=mat
            layer.material=mat
            layer.start_frame=onset+int(birth.frame)
            lifetime=maxf(lifetime,(layer.start_frame+float(p.life))/30.0)
    return not layers.is_empty()

func uv(track: Dictionary,frame: float,default_value: float) -> Vector2:
    return Vector2(_channel(track.get("X",{}).get("keys",[]),frame,2,default_value),
        _channel(track.get("Y",{}).get("keys",[]),frame,2,default_value))

func draw_frame() -> void:
    for layer in layers:
        var frame=age*30.0-float(layer.start_frame)
        var p: Dictionary=layer.particle
        layer.node.visible=frame>=0 and frame<float(p.life)
        if not layer.node.visible: continue
        var size_x=_channel(p.scaleTracks.X,frame,2,1)
        layer.node.scale=Vector3(size_x,_channel(p.scaleTracks.Y,frame,2,1),size_x)
        layer.node.position.y=_channel(p.verticalKeys,frame,2,0)
        var alpha=_channel(p.alphaKeys,frame,2,1)*_channel(p.alphaMultiplier,frame,2,1)
        layer.material.set_shader_parameter("tint",Color(_channel(p.rgbKeys,frame,0,1),_channel(p.rgbKeys,frame,1,1),
            _channel(p.rgbKeys,frame,2,1),alpha))
        layer.material.set_shader_parameter("brightness",_channel(p.brightnessKeys,frame,2,1))
        layer.material.set_shader_parameter("uv_scale",uv(p.uvStages[0].Scl,frame,1))
        layer.material.set_shader_parameter("uv_scroll",uv(p.uvStages[0].Scr,frame,0))
