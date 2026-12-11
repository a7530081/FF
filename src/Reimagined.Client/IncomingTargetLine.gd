extends MeshInstance3D

# A short local alert when an enemy first turns to this player.
const DURATION := 0.65
const SEGMENTS := 16
var last_targets: Dictionary = {}
var pulses: Dictionary = {}
var enemy_nodes: Dictionary = {}
var recipient: Node3D
var first_snapshot := true
var ribbon := ImmediateMesh.new()

func configure(project_root: String) -> void:
    var dir=project_root.path_join("state/conversion-cache/ui/targetcursor")
    var arrow=Image.load_from_file(dir.path_join("target-line.png"))
    var glow=Image.load_from_file(dir.path_join("target-line-glow.png"))
    if arrow==null or glow==null: return
    var shader=Shader.new()
    shader.code="""shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
uniform sampler2D arrow;
uniform sampler2D halo;
void fragment() {
    float ink=texture(arrow,UV).a;
    float light=texture(halo,UV).a;
    ALBEDO=mix(vec3(0.96,0.035,0.012),vec3(1.0,0.40,0.27),ink*0.58);
    ALPHA=max(ink,light*0.42)*COLOR.a;
}"""
    var ink=ShaderMaterial.new()
    ink.shader=shader
    ink.set_shader_parameter("arrow",ImageTexture.create_from_image(arrow))
    ink.set_shader_parameter("halo",ImageTexture.create_from_image(glow))
    material_override=ink
    mesh=ribbon
    cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func reset() -> void:
    last_targets.clear()
    pulses.clear()
    enemy_nodes={}
    recipient=null
    first_snapshot=true
    ribbon.clear_surfaces()

func sync(rows: Array, nodes: Dictionary, player: Node3D, player_id: String, tick: int) -> void:
    enemy_nodes=nodes
    recipient=player
    var next: Dictionary={}
    for enemy in rows:
        if enemy.health<=0: continue
        var id=str(enemy.id)
        var aimed_at=enemy.get("enmityTargetId")
        next[id]=aimed_at
        if aimed_at!=player_id:
            pulses.erase(id)
        elif last_targets.get(id)!=player_id and (not first_snapshot or tick<60):
            pulses[id]=0.0
    for id in pulses.keys():
        if not next.has(id): pulses.erase(id)
    last_targets=next
    first_snapshot=false

func _process(delta: float) -> void:
    ribbon.clear_surfaces()
    if pulses.is_empty() or not is_instance_valid(recipient): return
    var camera=get_viewport().get_camera_3d()
    if camera==null: return
    var drawing=false
    for id in pulses.keys():
        var age=float(pulses[id])+delta
        var enemy=enemy_nodes.get(id)
        if age>=DURATION or not is_instance_valid(enemy) or not enemy.is_visible_in_tree():
            pulses.erase(id)
            continue
        pulses[id]=age
        var start=to_local(enemy.global_position)+Vector3.UP*clampf(enemy.get_meta("target_height",1.4)*0.65,0.35,2.1)
        var finish=to_local(recipient.global_position)+Vector3.UP
        var span=finish-start
        if span.length_squared()<0.01: continue
        if not drawing:
            ribbon.surface_begin(Mesh.PRIMITIVE_TRIANGLES)
            drawing=true
        var lift=clampf(span.length()*0.18,0.5,2.0)
        var travel=minf(1.0,age/(DURATION*0.43))
        var alpha=1.0-smoothstep(DURATION*0.59,DURATION,age)
        var left=Vector3.ZERO
        var right=Vector3.ZERO
        for i in SEGMENTS+1:
            var uv_t=float(i)/SEGMENTS
            var t=uv_t*travel
            var pos=start.lerp(finish,t)+Vector3.UP*(4*t*(1-t)*lift)
            var tangent=span+Vector3.UP*(4*(1-2*t)*lift)
            var side=tangent.cross(to_local(camera.global_position)-pos).normalized()*0.32
            var a=pos-side
            var b=pos+side
            if i>0:
                var old_t=float(i-1)/SEGMENTS
                for v in [[left,0,old_t],[right,1,old_t],[a,0,uv_t],[a,0,uv_t],[right,1,old_t],[b,1,uv_t]]:
                    ribbon.surface_set_color(Color(1,1,1,alpha))
                    ribbon.surface_set_uv(Vector2(v[1],1.0-v[2]))
                    ribbon.surface_add_vertex(v[0])
            left=a
            right=b
    if drawing: ribbon.surface_end()
