extends RefCounted

# Port of pinned MIT VFXEditor AvfxCurveEvaluator. Native frame coordinates;
# segment-ending key selects interpolation; spline weights quantize to sbyte/15.
static func quantize(weight: float) -> float:
    return float(posmod(int(weight * 15.0) + 128, 256) - 128) / 15.0

static func evaluate(curve: Variant, frame: float, component: int = 2, fallback: float = 1.0, rgb: bool = false) -> float:
    if curve == null or curve.get("keys", []).is_empty():
        return fallback
    var keys: Array = curve["keys"]
    if keys.size() == 1:
        return float(keys[0]["data"][component])
    var first: Dictionary = keys[0]
    var last_key: Dictionary = keys[-1]
    var span := int(float(last_key["time"]) - float(first["time"]))
    var offset := 0.0
    if frame < float(first["time"]):
        if span <= 0:
            return float(first["data"][component])
        var pre: int = int(curve.get("preBehavior", 0))
        if pre == -1:
            return float(last_key["data"][component])
        if pre not in [1, 2]:
            return float(first["data"][component])
        var loops := int(int(float(first["time"]) - frame) / span) + 1
        frame += loops * span
        if pre == 2:
            offset -= (float(last_key["data"][component]) - float(first["data"][component])) * loops
    elif frame > float(last_key["time"]):
        if span <= 0:
            return float(last_key["data"][component])
        var post: int = int(curve.get("postBehavior", 0))
        if post not in [1, 2]:
            return float(last_key["data"][component])
        var loops := int(int(frame - float(last_key["time"])) / span) + 1
        frame -= loops * span
        if post == 2:
            offset += (float(last_key["data"][component]) - float(first["data"][component])) * loops
    var index := 0
    var target := ceilf(frame)
    while index < keys.size() and float(keys[index]["time"]) < target:
        index += 1
    index = clampi(index - 1, 0, keys.size() - 2)
    var a: Dictionary = keys[index]
    var b: Dictionary = keys[index + 1]
    var av := float(a["data"][component])
    var bv := float(b["data"][component])
    var duration := float(b["time"]) - float(a["time"])
    if duration <= 0:
        return bv + offset
    var amount := (frame - float(a["time"])) / duration
    if int(b["type"]) == 1:
        return lerpf(av, bv, amount) + offset
    if int(b["type"]) == 2:
        return (bv if frame >= float(b["time"]) else av) + offset
    var out_a := 1.0 if rgb else quantize(float(a["data"][0]))
    var in_a := 1.0 if rgb else quantize(float(a["data"][1]))
    var out_b := 1.0 if rgb else quantize(float(b["data"][0]))
    var in_b := 1.0 if rgb else quantize(float(b["data"][1]))
    var tangent_a := out_a * (bv - av)
    if index > 0:
        var previous: Dictionary = keys[index - 1]
        var distance := float(b["time"]) - float(previous["time"])
        tangent_a = 0.0 if distance <= 0 else (in_a * (av - float(previous["data"][component])) + tangent_a) * duration / distance
    var tangent_b := in_b * (bv - av)
    if index + 2 < keys.size():
        var next: Dictionary = keys[index + 2]
        var distance := float(next["time"]) - float(a["time"])
        tangent_b = 0.0 if distance <= 0 else (tangent_b + out_b * (float(next["data"][component]) - bv)) * duration / distance
    var t2 := amount * amount
    var t3 := t2 * amount
    return (2 * t3 - 3 * t2 + 1) * av + (t3 - 2 * t2 + amount) * tangent_a + (-2 * t3 + 3 * t2) * bv + (t3 - t2) * tangent_b + offset

static func vector(curve: Variant, frame: float, fallback: Vector3) -> Vector3:
    if curve == null:
        return fallback
    var axes: Dictionary = curve.get("components", {})
    var v := Vector3(evaluate(axes.get("X"), frame, 2, fallback.x), evaluate(axes.get("Y"), frame, 2, fallback.y), evaluate(axes.get("Z"), frame, 2, fallback.z))
    match int(curve.get("axisConnect", 0)):
        1: v.y = v.x; v.z = v.x
        2: v.y = v.x
        3: v.z = v.x
        4: v.x = v.y; v.z = v.y
        5: v.x = v.y
        6: v.z = v.y
        7: v.x = v.z; v.y = v.z
        8: v.x = v.z
        9: v.y = v.z
    return v
