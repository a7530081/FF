"""Resolve search areas using the actual objects within each TC Level marker.

The journal lists a circle three times. It is neither a clickable instance
nor a requirement to interact with all three objects. The positive branch
is the one that calls ProgressTodo. Keep each decoy outside the credit set.
"""
import json
import math

from msq_area_evidence import _check, _one
from msq_landing import _digest
from msq_sites import _script, _zone_file, validate_site


# One row per search in script order. Cross-check the location independently
# of the listener order. Coordinates are in displayed map units, not metres.
_ELPIS = (
    (8962187, 8962183, 21.8, 10.4),
    (8962201, 8962198, 25.4, 8.3),
    (8962211, 8962208, 27.5, 6.4),
    (8962215, 8962212, 29.7, 13.0),
)
_SOURCE = "93acb7863871d8a636e293a324d8bf9cbc641e191d2d41b90a48800c0664d9e1"


def _search(ctx, route):
    from msq_steps import _qualification
    _check(_digest([ctx[k] for k in ("raw", "story", "definition", "dispatch")]) == _SOURCE)
    _check([s["seq"] for s in route] == [0, 1, 2, 3, 4, 255] and route[0]["op"] == "accept"
           and route[-1]["op"] == "complete" and all(s["block"] == "special-objective" for s in route[1:-1]))
    events = _script(ctx)
    progress = [n for n, body in events.items() for action in body if action["method"] == "ProgressTodo"]
    _check(progress == [6, 16, 26, 36] and ctx["raw"]["defines"]["EVENTACTION0"]["value"] == 100)
    objects = json.loads(_zone_file(ctx, 961)[0].read_bytes())["eobjs"]
    result = [route[0]]
    for seq, (marker, placement, mx, my) in enumerate(_ELPIS, 1):
        _qualification(ctx, seq)
        source = ctx["definition"]["steps"][seq]
        todo = _one(t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == seq)
        _check(todo["qty"] == 1 and todo["levels"] == [marker]*3 and source["type"] == "interact-eobj")
        area = source["areaRows"][0]
        _check(area["levelType"] == 51 and area["levelRow"] == marker and area["territoryId"] == 961)
        targets = {t["eobjId"] for t in source["targetEobj"]}
        points = [p for p in objects if p["eobjBaseId"] in targets]
        _check(len(points) == len(targets) == 3 and all(p["layer"] == "QST_AktKme117" for p in points))
        # The local map uses scale 100 with no offset. Do not select by proximity to the circle centre.
        point = _one(p for p in points if math.dist(
            (21.5 + p["position"][0]*41/2048, 21.5 + p["position"][2]*41/2048), (mx, my)) < .2)
        _check(point["instanceId"] == placement and math.dist(point["position"], area["position"]) < area["radius"]
               and point["eobjBaseId"] == ctx["raw"]["defines"][f"EOBJECT{(seq-1)*3}"]["value"])
        end = progress[seq-1]
        for n in (end-1, end):
            _check(events[n][-1]["method"] == "return" and events[n][-1]["args"] == []
                   and not any(c["method"] == "CancelEventScene" for c in events[n]))
        site = validate_site(ctx, "eobj", point["eobjBaseId"], placement, 961,
                             point["position"], [end-1, end])
        _check(not site["clips"])
        result.append(dict(seq=seq, op="wait", sites=[dict(site, eventAction=100)], block=""))
    return result + [route[-1]]


def bind(ctx, route):
    if ctx["id"] == 69971:
        try:
            return _search(ctx, route)
        except (KeyError, AttributeError, IndexError, TypeError, ValueError, OSError, OverflowError):
            pass
    return None
