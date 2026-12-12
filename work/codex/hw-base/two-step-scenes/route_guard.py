"""Only the current authoritative session may supply placement, character and log."""
import json
from pathlib import Path

ROWS={int(k):v for k,v in json.loads((Path(__file__).parent/"checkpoints.json").read_bytes()).items()}


def eligible(quest,table,mirror,target,*,enabled=False):
    if enabled is not True or type(quest) is not int or type(target) is not int:
        return False
    row=ROWS.get(quest)
    if row is None or quest in mirror.completed or not set(row["previous"]).issubset(mirror.completed):
        return False
    active=mirror.active.get(quest)
    if active is None:
        if mirror.job_id not in row["jobs"] or mirror.level<row["level"]:
            return False
        actor=row["issuer"]
    else:
        if active["seq"]!=255 or active.get("acceptJob") not in row["jobs"]:
            return False
        actor=row["receiver"]
    if table.territory!=actor["territoryId"] or target!=((1<<32)|actor["levelRow"]):
        return False
    resolved=table.resolve_target(target)
    return bool(resolved and resolved[0]=="npc" and resolved[1]["enpcBaseId"]==actor["enpcBaseId"]
                and resolved[1].get("instanceId")==actor["levelRow"])


def permitted(quest,table,mirror,target,request,*,enabled=False):
    """Fail closed for non-service careers and for all extra rewards pending host integration."""
    if not eligible(quest,table,mirror,target,enabled=enabled):
        return False
    row=ROWS[quest]
    if row["kind"]!="service" or request.get("type")!="quest-op" or request.get("questId")!=quest:
        return False
    report=quest in mirror.active
    if request.get("op")!=("complete" if report else "accept"):
        return False
    if report and (type(request.get("choice")) is not int or request["choice"]!=0):
        return False
    return request.get("npc")==row["receiver" if report else "issuer"]["enpcBaseId"]
