extends "NativeSkillVisual.gd"

const IDS = {"heavy_swing":31,"maim":37,"tomahawk":46,"defiance":48,"rampart":7531}
# Each basename must occur in this Action's own release TMB. Indices address its
# native AVFX particles and their own model/texture slots.
const EFFECTS = {
    "heavy_swing":{"release":["wax_heavy1c0h",[0,1]],"impact":["wax_heavy1t0h",[2,4,0,3,3,3]]},
    "maim":{"release":["wax_mame1c0t",[0,1]],"impact":["wax_mame1t0t",[0,2,3,1,6]]},
    "tomahawk":{"windup":["wax_axts1c0s",[0,1]],"release":["wax_axts1c1s",[0,2,1]],"impact":["wax_axts1t0s",[2,5,1,6]]},
    "defiance":{"impact":["abi_veng1c0s",[0,3,6,9,7]]},
    "rampart":{"impact":["pc_rol001c0c",[1,2,3,4]]}
}
var start_point: Vector3
var end_point: Vector3
var facing: float

static func lookup(data: Dictionary, skill: String, kind: String) -> Dictionary:
    if data.is_empty() or not EFFECTS[skill].has(kind): return {}
    var action: Dictionary = data.actions[str(IDS[skill])]
    var definition: Array = EFFECTS[skill][kind]
    for event in data.timelines[action.release]:
        if event.tag == "C012" and str(event.path).get_file().get_basename() == definition[0]:
            return {"path":event.path, "indices":definition[1], "frame":int(event.time)+int(event.get("actorTime",0))+int(event.get("trackTime",0))}
    return {}

func prepare(kind: String, skill: String, start: Vector3, end: Vector3, seconds: float,
        data: Dictionary, quad: QuadMesh) -> bool:
    phase = kind
    element = skill
    lifetime = seconds
    start_point = start
    end_point = end
    var vector = end-start
    facing = atan2(vector.x,vector.z) if vector.length_squared()>0.001 else 0.0
    var source = lookup(data,skill,kind)
    if source.is_empty(): return false
    for i in range(source.indices.size()):
        _layer(data,source.path,int(source.indices[i]),kind,quad,i)
    if skill == "heavy_swing" and kind == "release":
        var action: Dictionary = data.actions[str(IDS[skill])]
        for event in data.timelines[action.release]:
            if event.tag != "C012" or not str(event.path).ends_with("/wax_heavy1c1h.avfx"): continue
            var particle: Dictionary = data.effects[event.path].particles[0]
            _layer(data,event.path,0,"ribbon",quad,0)
            var trail: Dictionary = layers.back()
            trail.node.mesh = _swing_ribbon(int(particle.linePoints))
            trail.mat.billboard_mode = BaseMaterial3D.BILLBOARD_DISABLED
    return not layers.is_empty()

func _swing_ribbon(count: int) -> ArrayMesh:
    var mesh = SurfaceTool.new()
    mesh.begin(Mesh.PRIMITIVE_TRIANGLES)
    for segment in range(count-1):
        for corner in [Vector2(0,0),Vector2(0,1),Vector2(1,1),Vector2(0,0),Vector2(1,1),Vector2(1,0)]:
            var t = (segment+corner.x)/float(count-1)
            var angle = lerpf(-1.35,1.35,t)
            var radius = 0.48+corner.y*0.9
            mesh.set_uv(Vector2(t,corner.y))
            mesh.add_vertex(Vector3(sin(angle)*radius,-t*0.5,cos(angle)*radius))
    return mesh.commit()

func draw_frame() -> void:
    var t = clampf(age/lifetime,0,1)
    var is_throw = element == "tomahawk" and phase == "release"
    if is_throw:
        position = start_point.lerp(end_point,t) + Vector3.UP*sin(PI*t)*0.28
    elif is_instance_valid(tracked_actor):
        position = tracked_actor.position + Vector3.UP*1.16
    else:
        position = end_point if phase == "impact" else start_point
    rotation.y = facing
    for layer in layers:
        var i: int = layer.copy
        var node: MeshInstance3D = layer.node
        var p: Dictionary = layer.particle
        var turn = i*2.39996
        var size = 1.0
        if layer.motion == "ribbon":
            node.rotation = Vector3(0.52,lerpf(-0.64,0.64,t),-0.43)
            size = 1.0+0.15*sin(t*PI)
        elif is_throw:
            node.rotation = Vector3(0.25,turn+t*TAU*1.3,0.34)
            size = 0.72 if i != 2 else 0.52
        elif phase != "impact":
            node.position = Vector3(sin(turn+t*PI)*0.34,0.1*sin(t*PI),0.38)
            node.rotation = Vector3(0.25,-1.35+t*2.7,0.32)
            size = 0.7+sin(t*PI)*0.45
        elif element in ["rampart","defiance"]:
            node.rotation = Vector3(0,turn+t*1.75,0)
            node.position.y = -0.45+t*0.55
            size = 0.68+0.35*sin(t*PI)
        else:
            node.rotation = Vector3(0.15,turn+t*0.5,0.4)
            if p.model == null and i>2:
                node.position = Vector3(cos(turn),0.52+0.11*i,sin(turn))*(t*0.88)
                size = 0.85-t*0.5
            else:
                size = (0.62+sin(PI*t)*0.35) if element == "tomahawk" else (0.7+0.32*sin(PI*t))
        node.scale = Vector3.ONE*size
        var frame = t*float(p.life)
        var alpha = _channel(p.alphaKeys,frame,2,1.0)*(1.0-smoothstep(0.78,1.0,t))
        layer.mat.albedo_color = Color(_channel(p.rgbKeys,frame,0,1),_channel(p.rgbKeys,frame,1,1),_channel(p.rgbKeys,frame,2,1),alpha)
