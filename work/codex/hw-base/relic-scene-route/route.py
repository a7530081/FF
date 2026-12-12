"""Optional in-memory route. Expects authoritative current role, placement and quest log."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ROW = json.loads((ROOT/"evidence.json").read_bytes())
QUEST = ROW["quest"]


def endpoint(territory, instance, actor, sequence, job, *, enabled=False):
    """Return exactly one placement and only for the expected quest phase."""
    if enabled is not True or any(type(x) is not int for x in (territory, instance, actor, sequence, job)):
        return None
    if sequence == 0 and job not in ROW["jobs"]:
        return None
    for row in ROW["placements"]:
        if (territory, instance, actor, sequence) == (row["territoryId"], row["levelRow"], row["enpcBaseId"], row["stage"]):
            return row.copy()
    return None


def eligible_talk(table, mirror, target, *, enabled=False):
    if enabled is not True or type(target) is not int or target < 1:
        return False
    resolved = table.resolve_target(target)
    if not resolved or resolved[0] != "npc" or QUEST in mirror.completed:
        return False
    npc = resolved[1]
    if target not in table.spawned and target != ((1 << 32) | npc["instanceId"]):
        return False
    current = mirror.active.get(QUEST)
    if current is None:
        if mirror.level < ROW["minimumLevel"] or not set(ROW["previous"]).issubset(mirror.completed):
            return False
        stage = 0
    else:
        stage = current["seq"]
        if stage != 255 or current.get("acceptJob") not in ROW["jobs"]:
            return False
    return endpoint(table.territory,npc["instanceId"],npc["enpcBaseId"],stage,
                    mirror.job_id,enabled=True) is not None


def dispatch(flow, target, *, enabled=False):
    """Preflight before opening this proposal. None means the host must decline the event."""
    if not eligible_talk(flow.table, flow.mirror, target, enabled=enabled):
        return None
    return flow.on_talk(target, QUEST)
