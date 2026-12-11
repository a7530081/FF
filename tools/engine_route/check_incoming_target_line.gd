extends SceneTree

func _initialize() -> void:
    call_deferred("verify")

func verify() -> void:
    var cue=load("res://IncomingTargetLine.gd").new()
    root.add_child(cue)
    cue.configure(ProjectSettings.globalize_path("res://../..").simplify_path())
    var camera=Camera3D.new()
    root.add_child(camera)
    camera.position=Vector3(0,3,6)
    camera.current=true
    var enemy=Node3D.new()
    var player=Node3D.new()
    root.add_child(enemy)
    root.add_child(player)
    enemy.position=Vector3(3,0,0)
    var nodes={"one":enemy}
    var row={"id":"one","health":100,"enmityTargetId":"ally","attackTargetId":"self"}
    cue.sync([row],nodes,player,"self",0)
    var checks={"scripted cast alone":cue.pulses.is_empty()}
    row.enmityTargetId="self"
    cue.sync([row],nodes,player,"self",6)
    cue._process(.3)
    checks["gaining attention draws original arrow"]=cue.ribbon.get_surface_count()==1 and cue.material_override.get_shader_parameter("arrow")!=null
    var geometry=cue.ribbon.surface_get_arrays(0)
    var ends: PackedVector3Array=geometry[Mesh.ARRAY_VERTEX]
    var uv: PackedVector2Array=geometry[Mesh.ARRAY_TEX_UV]
    checks["art points enemy to me"]=is_equal_approx(uv[0].y,1.0) and is_zero_approx(uv[-1].y) and ends[0].distance_to(enemy.position+Vector3.UP)<1 and ends[-1].distance_to(player.position+Vector3.UP)<1
    cue.sync([row],nodes,player,"self",12)
    cue._process(.4)
    cue.sync([row],nodes,player,"self",48)
    checks["stable threat stays clear"]=cue.pulses.is_empty() and cue.ribbon.get_surface_count()==0
    row.enmityTargetId="ally"
    cue.sync([row],nodes,player,"self",60)
    checks["teammate has no personal warning"]=cue.pulses.is_empty()
    row.enmityTargetId="self"
    cue.sync([row],nodes,player,"self",84)
    checks["a fresh target change can alert again"]=cue.pulses.has("one")
    row.health=0
    cue.sync([row],nodes,player,"self",85)
    cue._process(.1)
    checks["death clears"]=cue.pulses.is_empty() and cue.ribbon.get_surface_count()==0
    cue.reset()
    row.health=100
    cue.sync([row],nodes,player,"self",480)
    checks["late join avoids old alerts"]=cue.pulses.is_empty()
    print(JSON.stringify(checks))
    quit(1 if false in checks.values() else 0)
