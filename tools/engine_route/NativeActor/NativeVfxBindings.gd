extends RefCounted

# Strict original reference resolution: caller supplies measured native-space
# anchors. Never substitute actor origin for a missing damage-circle/bone point.
const Curves = preload("NativeVfxCurves.gd")
const VERIFIED_BONE_IDS := {1: "j_kao", 28: "j_sebo_c", 29: "n_root", 30: "n_hara", 31: "j_kosi", 32: "j_te_r", 33: "j_te_l", 71: "n_root", 77: "n_buki_r", 78: "n_buki_l", 107: "n_throw"}

static func event_context(event: Dictionary, entities: Dictionary) -> Dictionary:
    var result := {}
    for binding in [1, 2]:
        var source: Dictionary = event.get("bind%d" % binding, {})
        var origin := int(source.get("origin", 255))
        var entity_name := "caster" if origin == 1 else "target" if origin == 2 else "default" if origin == 0 else "disabled"
        if not entities.has(entity_name):
            return {"supported": false, "reason": "Missing C012 binding entity " + entity_name}
        var entity: Dictionary = entities[entity_name]
        var kind := int(source.get("type", 255))
        if kind == 1:
            if not entity.has("weapon"): return {"supported": false, "reason": "Missing original main-hand weapon binding"}
            entity = entity["weapon"]
        elif kind != 0:
            return {"supported": false, "reason": "Unsupported C012 offhand/summon binding type " + str(kind)}
        if int(source.get("id", -1)) != -1:
            return {"supported": false, "reason": "Explicit C012 bind ID resolution not implemented"}
        result["caster" if binding == 1 else "target"] = entity
    result["supported"] = true
    return result

static func point(binder: Dictionary, context: Dictionary, native_frame: float) -> Dictionary:
    if int(binder["fields"].get("BnVr", -1)) != 0:
        return {"supported": false, "reason": "Non-point native binder"}
    var properties: Dictionary = binder["properties"]["PrpS"]
    var fields: Dictionary = properties["fields"]
    if int(fields.get("bRng", 0)) != 0:
        return {"supported": false, "reason": "Native ring binder"}
    var entity_name := "caster" if int(fields.get("BPT", -1)) == 0 else "target" if int(fields.get("BPT", -1)) == 1 else "unknown"
    if not context.has(entity_name):
        return {"supported": false, "reason": "Missing AVFX point entity " + entity_name}
    var entity: Dictionary = context[entity_name]
    var target_kind := int(fields.get("BPTP", -1))
    var anchor_name := "origin" if target_kind == 0 else "fit_ground" if target_kind == 1 else "damage_circle" if target_kind == 2 else "bone" if target_kind == 3 else "unsupported"
    var anchor: Transform3D
    if target_kind == 3:
        var bone_name: Variant = properties.get("name")
        if bone_name == null or bone_name == "null" or bone_name == "":
            bone_name = VERIFIED_BONE_IDS.get(int(fields.get("BPID", -1)))
        if bone_name == null or not entity.get("bones", {}).has(bone_name):
            return {"supported": false, "reason": "Missing original named/numbered bone anchor", "bone": bone_name}
        anchor = entity["bones"][bone_name]
    elif target_kind in [0, 1, 2] and entity.has(anchor_name):
        anchor = entity[anchor_name]
    else:
        return {"supported": false, "reason": "Missing exact native anchor " + anchor_name}
    var position := Curves.vector(properties.get("position"), native_frame, Vector3.ZERO)
    anchor = anchor * Transform3D(Basis.IDENTITY, position)
    return {"supported": true, "transform": anchor, "entity": entity_name, "anchor": anchor_name, "reference_only": true, "nativeSpatialParityAccepted": false}
