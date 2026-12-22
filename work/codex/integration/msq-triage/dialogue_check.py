"""Check provisional dialogue contacts against local definitions and raw scene calls."""
from paired import ROOT, msq_batch


def verify_dialogue(receipt, routes):
    source = (ROOT / "src/Reimagined.Runs/ChapterDialogue.cs").read_text(encoding="utf-8-sig")
    checked = set()
    total = 0
    for result in receipt["results"]:
        qid = result["id"]
        if qid in checked or not result["paid"] or not result["replayDenied"]:
            raise ValueError(f"unverified dialogue {qid}")
        checked.add(qid)
        ctx = msq_batch.context(ROOT, qid)
        steps = routes[qid]["steps"]
        count = 0
        for stage, following in zip(steps, steps[1:]):
            if not stage["block"]:
                if stage["op"] not in ("accept", "talk"):
                    raise ValueError(f"unexpected operation {qid}")
                continue
            seq = stage["seq"]
            step, = [s for s in ctx["definition"]["steps"] if s["seq"] == seq]
            todo, = [t for t in ctx["story"]["objectives"]["todos"] if t["completesSeq"] == seq]
            events = [e for e in ctx["dispatch"]["interactions"] if e["sequence"] == seq and e["completesStep"]]
            if (step["kinds"] != ["talk"] or len(events) != todo["qty"]
                    or len({e["actor"]["id"] for e in events}) != len(events)):
                raise ValueError(f"invalid contact set {qid}/{seq}")
            for event in events:
                npc = event["actor"]["id"]
                target, = [x for x in step["targetEnpc"] if x["enpcBaseId"] == npc]
                site = target["levelRow"]
                zone = target["territoryId"]
                point, = [p for p in todo["levelDetails"] if p["levelId"] == site and p["object"] == npc]
                scene, = event["scenes"]
                number = event["headScene"]
                raw, = [x for x in ctx["raw"]["scenes"] if x["scene"] == number]
                if (point["territoryId"] != zone or scene["scene"] != number or scene["startsQuestBattle"]
                        or scene["handsOverItems"] or target["evidence"] != "client-sheet"
                        or [r["args"] for r in scene["returns"]] != ["[]"]):
                    raise ValueError(f"scene evidence changed {qid}/{seq}")
                ops = {x["method"] for x in raw["steps"]}
                flags = ",".join(str(bool(ops & methods)).lower() for methods in
                                 ({"Menu","YesNo"}, {"LoadMovePosition","WaitForMove"}))
                clips = ",".join(str(x["id"]) for x in scene["cutscenes"])
                xyz = ",".join(str(v)+"f" for v in point["position"])
                signature = (f"new({qid},{seq},{following['seq']},{zone},{npc},{site},{number},"
                             f'"{clips}",{flags},new({xyz})),')
                if source.count(signature) != 1:
                    raise ValueError(f"stale contact {qid}/{seq}/{site}")
                count += 1
        if count == 0 or count != result["contacts"] or result["denied"] != count * 10:
            raise ValueError(f"missing refusal checks {qid}")
        total += count
    if source.count("        new(") != total:
        raise ValueError("incomplete dialogue coverage")
    return checked
