"""Offline diagnostic. Never selects a spawn, even for an exact position."""
import json
import math
from pathlib import Path

KEYS = {"run", "actor", "instance", "cfc", "content", "zone", "build"}
PHASES = ("freshAllocation", "initialZoneLoad", "firstPlayerPosition")


def positive(value):
    return type(value) is int and 0 < value < 2**64


def rejected(reason):
    return {"result": "REJECTED", "reason": reason, "entrance": "OPEN"}


def compare(binding, events, *, enabled=False):
    """binding comes from the expected allocation, never from the observation itself."""
    if enabled is not True:
        return {"result": "OFF", "entrance": "OPEN"}
    if type(binding) is not dict or binding.keys() != KEYS:
        return rejected("binding")
    if (not all(positive(binding[k]) for k in KEYS - {"build"})
            or type(binding["build"]) is not str or not binding["build"].strip()):
        return rejected("identity")
    if type(events) is not list or len(events) != len(PHASES):
        return rejected("incomplete-or-extra")
    for n, (event, phase) in enumerate(zip(events, PHASES)):
        fields = KEYS | {"ordinal", "phase"}
        if n == 2:
            fields.update({"layerSet", "position", "pop", "beforeControl"})
        if type(event) is not dict or event.keys() != fields:
            return rejected("schema")
        if any(type(event[k]) is not type(binding[k]) or event[k] != binding[k] for k in KEYS):
            return rejected("cross-allocation")
        if type(event["ordinal"]) is not int or event["ordinal"] != n or event["phase"] != phase:
            return rejected("not-first")
    if event["beforeControl"] is not True:
        return rejected("after-control")
    xyz = event["position"]
    if (type(xyz) is not list or len(xyz) != 3
            or not all(type(f) in (float, int) and -3.403e38 < f < 3.403e38 for f in xyz)):
        return rejected("position")
    pop = event["pop"]
    if pop is not None and not positive(pop):
        return rejected("pop")
    audit = json.loads(Path(__file__).with_name("verified.json").read_bytes())
    duty = audit["duties"].get(str(binding["cfc"]))
    if not duty or any(binding[k] != duty[k] for k in ("zone", "content")):
        return rejected("duty")
    if not positive(event["layerSet"]) or event["layerSet"] != duty["layerSet"]:
        return rejected("layer-set")
    layout = audit["layouts"][duty["background"]]
    candidates = {}
    for layer in layout["layers"]:
        category = ("LISTED" if event["layerSet"] in layer["ids"]
                    else "OTHER_SET" if layer["ids"] else "INCLUDE_EMPTY")
        for marker in layer["pops"]:
            candidates[marker["instance"]] = {
                "reference": category,
                "distance": math.dist(xyz, marker["position"]),
                "layerId": layer["layerId"],
            }
    given = candidates.get(pop, {"reference": "UNLISTED" if pop else "NOT_RECORDED"})
    # Report every distance. No ranking or proximity threshold is evidence of the entrance.
    return {
        "result": "COMPARED", "entrance": "OPEN", "reportedPop": given,
        "allPops": candidates,
        "landmarks": {o["instance"]: math.dist(xyz, o["position"]) for o in duty["landmarks"]},
        "exit": math.dist(xyz, duty["exit"]["position"]),
    }
