extends Node3D

const Native=preload("NativeSkillVisual.gd")
const GROUND_MATERIAL=preload("LeyLinesField.gdshader")
var center:=Vector2(INF,INF)
var source_hash: String
var layers=[]
var starts_at:=0
var ends_at:=0
var snapshot_tick:=0
var sample_ms:=0
var model: Dictionary

func configure(library: Dictionary) -> bool:
    var path=library.get("actions",{}).get("3573",{}).get("ground","")
    if path.is_empty(): return false
    var source: Dictionary=library.effects[path]
    source_hash=library.sources[path].sha256
    model=source.models[0]
    for index in [0,1,2]:
        var particle: Dictionary=source.particles[index]
        if int(particle.model)!=0: return false
        var material=ShaderMaterial.new()
        material.shader=GROUND_MATERIAL
        material.set_shader_parameter("primary_map",library.textures[particle.texture].texture)
        material.set_shader_parameter("primary_is_mask",particle.primaryIsMask)
        if particle.secondaryTexture:
            material.set_shader_parameter("secondary_map",library.textures[particle.secondaryTexture].texture)
            material.set_shader_parameter("secondary_is_mask",particle.secondaryIsMask)
            material.set_shader_parameter("use_secondary",true)
        var node=MeshInstance3D.new()
        node.material_override=material
        node.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        add_child(node)
        layers.append({"node":node,"material":material,"particle":particle,"offset":int(source.spawns[str(index)])})
    return true

func sync(actor: Dictionary,tick: int,height_at: Callable) -> void:
    starts_at=int(actor.leyLinesStartedAt)
    ends_at=int(actor.leyLinesUntil)
    snapshot_tick=tick
    sample_ms=Time.get_ticks_msec()
    var point=actor.leyLinesPosition
    var next=Vector2(point.x,point.z)
    if center!=next:
        center=next
        position=Vector3(next.x,height_at.call(next.x,next.y)+0.035,next.y)
        var mesh=_grounded_mesh(height_at)
        for layer in layers:layer.node.mesh=mesh
    _draw(tick)

func _grounded_mesh(height_at: Callable) -> ArrayMesh:
    var vertices=PackedVector3Array()
    var first_uv=PackedVector2Array()
    var second_uv=PackedVector2Array()
    var center_floor=position.y-0.035
    for v in model.positions:
        var floor_y=float(height_at.call(center.x+v[0],center.y+v[2]))
        vertices.append(Vector3(v[0],v[1]+floor_y-center_floor,v[2]))
    for uv in model.uv:first_uv.append(Vector2(uv[0]+0.5,uv[1]+0.5))
    for uv in model.uv2:second_uv.append(Vector2(uv[0]+0.5,uv[1]+0.5))
    var arrays=[]
    arrays.resize(Mesh.ARRAY_MAX)
    arrays[Mesh.ARRAY_VERTEX]=vertices
    arrays[Mesh.ARRAY_TEX_UV]=first_uv
    arrays[Mesh.ARRAY_TEX_UV2]=second_uv
    arrays[Mesh.ARRAY_INDEX]=PackedInt32Array(model.indices)
    var mesh=ArrayMesh.new()
    mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
    return mesh

func _process(_delta: float) -> void:
    _draw(snapshot_tick+(Time.get_ticks_msec()-sample_ms)*0.06)

func _uv_track(components: Dictionary,axis: String,frame: float,fallback: float) -> float:
    if not components.has(axis): return fallback
    var track=components[axis]
    var keys: Array=track.keys
    if keys.size()>1 and int(track.postBehavior)==2 and frame>float(keys.back().time):
        var period=float(keys.back().time)-float(keys.front().time)
        if period>0:
            var elapsed=frame-float(keys.front().time)
            var cycles=floorf(elapsed/period)
            var shift=float(keys.back().data[2])-float(keys.front().data[2])
            return Native._channel(keys,fmod(elapsed,period)+float(keys.front().time),2,fallback)+cycles*shift
    return Native._channel(keys,frame,2,fallback)

func _uv_vector(components: Dictionary,frame: float,fallback: float) -> Vector2:
    return Vector2(_uv_track(components,"X",frame,fallback),_uv_track(components,"Y",frame,fallback))

func _draw(tick: float) -> void:
    visible=tick<ends_at
    if not visible: return
    var age=(tick-starts_at)*0.5
    for layer in layers:
        var phase=age-layer.offset
        layer.node.visible=phase>=0
        if phase<0:continue
        var particle: Dictionary=layer.particle
        var loop_start=float(particle.loopStart)
        var loop_length=float(particle.loopEnd)-loop_start
        var body=loop_start+fmod(phase-loop_start,loop_length) if loop_length>0 and phase>=loop_start else phase
        var color=Color(Native._channel(particle.rgbKeys,body,0,1),Native._channel(particle.rgbKeys,body,1,1),
            Native._channel(particle.rgbKeys,body,2,1),Native._channel(particle.alphaKeys,body,2,1))
        layer.material.set_shader_parameter("tint",color)
        layer.material.set_shader_parameter("brightness",Native._channel(particle.brightnessKeys,body,2,1))
        var uv: Array=particle.uvTransforms
        layer.material.set_shader_parameter("primary_scale",_uv_vector(uv[0].Scl,phase,1))
        layer.material.set_shader_parameter("primary_pan",_uv_vector(uv[0].Scr,phase,0))
        if particle.secondaryTexture:
            layer.material.set_shader_parameter("secondary_scale",_uv_vector(uv[1].Scl,phase,1))
            layer.material.set_shader_parameter("secondary_pan",_uv_vector(uv[1].Scr,phase,0))

