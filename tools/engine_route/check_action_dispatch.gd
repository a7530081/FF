extends SceneTree

class Probe extends "res://SpellEffects.gd":
    var stages: Array=[]
    func _timeline_visual(id: int,source_phase: String,phase: String,at_target: bool,actor: Node3D,_pos: Vector3,
            _offset: Vector3,_actor_id: String,_age: float) -> Node3D:
        stages.append([id,source_phase,phase,at_target,str(actor.name)])
        return null

func _initialize():
    var probe=Probe.new()
    var caster=Node3D.new()
    var enemy=Node3D.new()
    caster.name="Caster"
    enemy.name="Enemy"
    root.add_child(probe)
    root.add_child(caster)
    root.add_child(enemy)
    var event={"actorId":"a","targetId":"e","instanceId":"i","sourceActionId":41,"tick":10,"kind":"damage","amount":0}
    probe.timeline_audio={"overpower":"","ballad":"","fire":""}
    var actors={"a":caster}
    var enemies={"e":enemy}
    probe.present_event(event,{},actors,10,enemies)
    event.amount=1
    probe.present_event(event,{},actors,10,enemies)
    event.sourceActionId=3561
    event.kind="utility-used"
    event.targetId="a"
    probe.present_event(event,{},actors,10,enemies)
    event.sourceActionId=141
    event.kind="cast-completed"
    event.targetId="e"
    probe.present_event(event,{},actors,10,enemies)
    var expected=[[41,"hit","hit",true,"Enemy"],[3561,"release","release",false,"Caster"],
        [3561,"recipient","impact",true,"Caster"],[141,"release","release",false,"Caster"]]
    var catalog={"cure":{"sourceActionIds":[120.0]},"unknown":{"sourceActionIds":[9876]}}
    var exact=probe._element(catalog,"cure",120)=="heal" and probe._element(catalog,"cure",119)=="" and probe._element(catalog,"unknown",9876)==""
    if probe.stages!=expected or not exact:
        push_error(str(probe.stages))
        quit(1)
        return
    print("Passed event routing for damage suppression, enemy contact, ally recipient and caster release")
    quit()
