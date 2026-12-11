extends Node3D

# Explicitly experimental point-emitter interpretation. Native frame indexing
# and source transforms are deterministic; unknown game creation-mode semantics,
# binder evaluation and shader parity keep whole_effect_verified false.
const Curves = preload("NativeVfxCurves.gd")
const Particle = preload("NativeVfxParticle.gd")
const Bindings = preload("NativeVfxBindings.gd")
var effect: Dictionary
var events: Array = []
var instances: Array = []
var unsupported: Array = []
var pooled_nodes: Dictionary = {}

func configure(source: Dictionary, allow_experimental_generation: bool = false) -> Dictionary:
    for previous in instances:
        previous.free()
    instances.clear()
    pooled_nodes.clear()
    events.clear()
    unsupported.clear()
    effect = source
    if not allow_experimental_generation:
        return {"enabled": false, "reason": "Explicit experimental generation opt-in required", "whole_effect_verified": false}
    for scheduler_index in range(effect["schedulers"].size()):
        var scheduler: Dictionary = effect["schedulers"][scheduler_index]
        for scheduled in scheduler["items"]:
            if not scheduled.get("bEna", 0): continue
            var timeline_index := int(scheduled.get("TlNo", -1))
            if timeline_index < 0 or timeline_index >= effect["timelines"].size():
                unsupported.append({"feature": "invalid timeline index", "scheduler": scheduler_index})
                continue
            var timeline: Dictionary = effect["timelines"][timeline_index]
            if not timeline["clips"].is_empty() or timeline["fields"].get("LpEd", 0) != 0:
                unsupported.append({"feature": "timeline clip/loop", "timeline": timeline_index})
                continue
            for item in timeline["items"]:
                if not item.get("bEna", 0): continue
                var emitter_index := int(item.get("EmNo", -1))
                if emitter_index < 0 or emitter_index >= effect["emitters"].size(): continue
                if item.get("EfNo", -1) >= 0:
                    unsupported.append({"feature": "timeline effector", "timeline": timeline_index})
                    continue
                _plan_emitter(emitter_index, float(scheduled.get("StTm", 0)) + float(item.get("StTm", 0)), float(scheduled.get("StTm", 0)) + float(item.get("EdTm", 0)), int(item.get("BdNo", -1)))
    return {"enabled": true, "events": events.size(), "unsupported": unsupported, "whole_effect_verified": false, "generation_status": "Experimental CrTm1 point-generation interpretation; source-frame comparison pending", "timing_unit": "nativeFrame", "source": effect["nativePath"]}

func _plan_emitter(index: int, start: float, stop: float, binder_index: int = -1) -> void:
    var emitter: Dictionary = effect["emitters"][index]
    if emitter["fields"].get("EVT", -1) != 0 or not emitter["emitterItems"].is_empty():
        unsupported.append({"feature": "non-point or nested emitter", "emitter": index})
        return
    if emitter["fields"].get("EfNo", -1) >= 0 or emitter["fields"].get("LpEd", 0) != 0:
        unsupported.append({"feature": "emitter effector/loop", "emitter": index})
        return
    if emitter["fields"].get("CCOT", 0) != 0:
        unsupported.append({"feature": "emitter coordinate order", "emitter": index})
        return
    for property in ["position", "rotation", "scale"]:
        var curve: Variant = emitter["transform"].get(property)
        if curve != null:
            for axis in ["XR", "YR", "ZR"]:
                if Particle.nonzero_keys(curve.get("components", {}).get(axis)):
                    unsupported.append({"feature": "emitter transform randomness", "emitter": index})
                    return
    if Particle.nonzero_keys(emitter.get("createCountRandom")) or Particle.nonzero_keys(emitter.get("createIntervalRandom")) or emitter["life"].get("random", 0.0) != 0.0:
        unsupported.append({"feature": "random emitter generation", "emitter": index})
        return
    var accepted: Array = []
    for item in emitter["particleItems"]:
        if not item.get("bEnb", 0): continue
        var particle_index := int(item.get("TgtB", -1))
        if particle_index < 0 or particle_index >= effect["particles"].size(): continue
        var capability: Dictionary = Particle.capability(effect, particle_index)
        if not capability["component_supported"]:
            unsupported.append({"feature": "particle capability", "emitter": index, "particle": particle_index, "reasons": capability["unsupported"]})
            continue
        if int(item.get("CrPr", 100)) != 100 or int(item.get("CrTm", 1)) != 1 or int(item.get("PICd", 3)) not in [2, 3] or int(item.get("PICo", 0)) != 0 or int(item.get("bGD", 0)) != 0 or int(item.get("IPbL", 0)) != 0 or int(item.get("bOvr", 0)) != 0:
            unsupported.append({"feature": "particle creation/probability/inheritance mode", "emitter": index, "particle": particle_index})
            continue
        accepted.append(item)
    var end := stop
    if emitter["life"].get("value") != null and float(emitter["life"]["value"]) > 0:
        end = minf(end, start + float(emitter["life"]["value"]))
    var frame := start
    var generations := 0
    while frame < end and generations < 4096:
        var age := frame - start
        var count := Curves.evaluate(emitter["createCount"], age, 2, 1.0)
        var interval := Curves.evaluate(emitter["createInterval"], age, 2, 1.0)
        if interval <= 0 or count < 0 or absf(count - roundf(count)) > 0.00001:
            unsupported.append({"feature": "invalid or fractional generation", "emitter": index, "frame": frame})
            break
        for item in accepted:
            for instance_index in range(int(count) * int(item.get("CrCn", 1))):
                events.append({"emitter": index, "binder": binder_index, "particle": int(item["TgtB"]), "birth": frame + float(item.get("GenD", 0)), "emitterStart": start, "startFrame": float(item.get("StFr", 0)), "inheritance": item, "instance": instance_index})
        frame += interval
        generations += 1

static func emitter_transform(emitter: Dictionary, frame: float) -> Transform3D:
    var source: Dictionary = emitter["transform"]
    var position := Curves.vector(source["position"], frame, Vector3.ZERO)
    var scale := Curves.vector(source["scale"], frame, Vector3.ONE)
    var rotation := Curves.vector(source["rotation"], frame, Vector3.ZERO)
    var orders := [EULER_ORDER_XYZ, EULER_ORDER_YZX, EULER_ORDER_ZXY, EULER_ORDER_XZY, EULER_ORDER_YXZ, EULER_ORDER_ZYX]
    var order: int = orders[clampi(int(emitter["fields"].get("ROT", 0)), 0, 5)]
    return Transform3D(Basis.from_euler(rotation, order).scaled_local(scale), position)

func advance_native_frame(frame: float, native_context: Dictionary = {}) -> Dictionary:
    for previous in instances:
        previous.visible = false
    var visible_instances := 0
    var unresolved_bindings: Array = []
    for event_index in range(events.size()):
        var event: Dictionary = events[event_index]
        var age: float = frame - float(event["birth"]) + float(event["startFrame"])
        var particle_data: Dictionary = effect["particles"][int(event["particle"])]
        if age < 0 or age > float(particle_data["life"]["value"]): continue
        var anchor := Transform3D.IDENTITY
        if not native_context.is_empty() and int(event["binder"]) >= 0:
            var resolved: Dictionary = Bindings.point(effect["binders"][int(event["binder"])], native_context, frame)
            if not resolved["supported"]:
                unresolved_bindings.append(resolved)
                continue
            anchor = resolved["transform"]
        var container: Node3D
        if pooled_nodes.has(event_index):
            container = pooled_nodes[event_index]
        else:
            container = Node3D.new()
            add_child(container)
            var created := Particle.new()
            container.add_child(created)
            if created.configure(effect, int(event["particle"])) != OK:
                container.free()
                continue
            pooled_nodes[event_index] = container
            instances.append(container)
        container.visible = true
        var parent_age: float = frame - float(event["emitterStart"]) if event["inheritance"].get("PICd") == 2 else float(event["birth"]) - float(event["emitterStart"])
        container.transform = anchor * emitter_transform(effect["emitters"][int(event["emitter"])], parent_age)
        var particle: MeshInstance3D = container.get_child(0)
        particle.advance_native_frame(age)
        visible_instances += 1
    return {"nativeFrame": frame, "activeSourceComponents": visible_instances, "pooledNodes": pooled_nodes.size(), "totalPlanned": events.size(), "bindingMode": "isolated-source-frame-space" if native_context.is_empty() else "strict-provided-native-anchors", "unresolvedBindings": unresolved_bindings, "whole_effect_verified": false}
