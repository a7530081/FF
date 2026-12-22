"""Verify the source-only paired routes against local inputs, independently of the C# host."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/quest_routes"))
import msq_batch


def paired_ids():
    data = ROOT / "data/original-client"
    duties = json.loads((data / "catalogue/duties.json").read_bytes())["duties"]
    source = (ROOT / "src/Reimagined.Runs/ChapterSolo.cs").read_text(encoding="utf-8-sig")
    found = set()
    for version in range(2, 8):
        volume = json.loads((data / f"quests/msq-batch/{version}x.json").read_bytes())
        for quest in volume["quests"]:
            blocks = [(s["seq"], s["block"]) for s in quest["steps"] if s["block"]]
            if [reason for _, reason in blocks] != ["scene-reply", "quest-battle"]:
                continue
            seq = blocks[0][0]
            qid = quest["id"]
            context = msq_batch.context(ROOT, qid)
            target, = [step for step in context["definition"]["steps"] if step["seq"] == seq]
            actor, = target["targetEnpc"]
            event, = [e for e in context["dispatch"]["interactions"]
                      if e["sequence"] == seq and e["actor"]["id"] == actor["enpcBaseId"]]
            reply, = event["scenes"]
            scene = reply["scene"]
            prompt, = [s for s in context["raw"]["scenes"] if s["scene"] == scene - 1]
            call, = [s for s in prompt["steps"] if s["method"] == "YesNoQuestBattle"]
            duty, = [ref for d in duties for ref in d.get("questBattleReferences", [])
                     if ref["quest"] == qid]
            binding, = [s["startsQuestBattle"] for e in context["dispatch"]["interactions"]
                        for s in e["scenes"] if s["scene"] == scene - 1 and s["startsQuestBattle"]]
            if not (blocks[1][0] == seq + 1 and actor["evidence"] == "client-sheet"
                    and binding["questBattleId"] == duty["arg"] and duty["totalPlayers"] == 1
                    and duty.get("questBattleSheetQuestLink", qid) == qid
                    and call["args"][0]["define"] == duty["param"] and reply["isCutscene"]
                    and [r["args"] for r in reply["returns"]] == ["[true]", "[]"]):
                raise ValueError(f"paired evidence changed for {qid}")
            clips = ",".join(str(x["id"]) for x in reply["cutscenes"])
            xyz = ",".join(str(x)+"f" for x in actor["position"])
            expected = (f"{qid} => new(new(id,{seq},{actor['territoryId']},{actor['enpcBaseId']},"
                        f"{actor['levelRow']},{scene-1},true,true,false,\n"
                        f'            ReplyScene:{scene},ReplyAccepted:true,ClipIds:"{clips}"),'
                        f"{duty['arg']},{duty['cfc']},{duty['territory']},new({xyz})),")
            if not clips or source.count(expected) != 1:
                raise ValueError(f"missing or stale paired route {qid}")
            found.add(qid)
    return found
