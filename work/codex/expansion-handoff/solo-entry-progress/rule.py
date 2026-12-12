"""Prevent a solo duty's source interaction from passing its quest stage."""
from copy import deepcopy
import json
from pathlib import Path

_ENTRIES = json.loads(Path(__file__).with_name("entries.json").read_bytes())


def project_entrances(definitions, *, enabled=False):
    if enabled is not True:
        return definitions
    result = deepcopy(definitions)
    for quest in result["quests"]:
        entry = _ENTRIES.get(str(quest["questId"]))
        if entry is None:
            continue
        steps = [s for s in quest["steps"] if s["seq"] == entry["sequence"]]
        if len(steps) != 1:
            raise ValueError(f"expected one solo entrance stage: {quest['questId']}")
        step = steps[0]
        if entry["originalType"] == "unresolved":
            if step["type"] != "unresolved":
                raise ValueError("previously unresolved entrance changed")
            continue
        if step["type"] not in (entry["originalType"], "solo-duty-entry"):
            raise ValueError("entrance type changed; recheck the current definition")
        if entry["originalType"] == "talk":
            objects = [target["enpcBaseId"] for target in step["targetEnpc"]]
        else:
            objects = [target.get("eobjId", target.get("eobjBaseId")) for target in step["targetEobj"]]
            if len(step["targetEobj"]) != 1 or step["targetEobj"][0].get("levelRow") != entry["level"]:
                raise ValueError("entrance placement changed")
        if objects != [entry["actor"]]:
            raise ValueError("entrance targets changed")
        step["type"] = "solo-duty-entry"
    return result
