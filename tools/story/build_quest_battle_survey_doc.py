"""Markdown table of every QuestBattle of the A Realm Reborn chain from the survey and the adaptations (docs/server-v31.md "Quest battle survey").
Run after survey_quest_battles.py and build_quest_battle_adaptations.py; prints the table to stdout."""
import json
from pathlib import Path

P = Path(__file__).resolve().parents[2]
survey = json.loads((P / "data/story/msq/quest-battle-survey.json").read_text(encoding="utf-8"))["battles"]
ad = json.loads((P / "data/story/msq/quest-battle-adaptations.json").read_text(encoding="utf-8"))
adapted = {b["questBattleId"]: b for b in ad["battles"]}
unres = {u["questBattleId"]: u for u in ad["unresolved"]}
print("| order | quest | QB | TT / pack | pack | Lv | enemy / party / notar placements | LGB hits | status | note |")
print("|---|---|---|---|---|---|---|---|---|---|")
for r in survey:
    if r["expansion"] != 0:
        continue
    c = r.get("counts")
    tt = "%s / %s" % (r["territoryTypeId"], r.get("bgKey")) if r["territoryTypeId"] else "none"
    pack = ("baked, served " + str(r.get("served"))) if r.get("baked") else "not baked" if r["territoryTypeId"] else "-"
    cnt = "%d / %d / %d" % (c["enemy"], c["party"], c["enemy-untargetable"] + c["party-untargetable"]) if c else "-"
    hits = "%d/%d" % (r["lgbLayerHits"]["withInstanceInLayers"], r["lgbLayerHits"]["placements"]) if "lgbLayerHits" in r else "-"
    a = adapted.get(r["questBattleId"])
    if a:
        status = "adapted (%s launch; waves %s; win %d placement(s); names %s)" % (a.get("launchKind", "npc"), "/".join(str(len(w["members"])) for w in a["waves"]),
                                                                              len(a["win"]["params"]), ",".join(sorted({e["nameStatus"] for e in a["enemies"]})))
        note = "%d party NPC(s); %d notUsed entries" % (len(a.get("allies") or ([a["ally"]] if a.get("ally") else [])), len(a["notUsed"]))
    else:
        status = "unresolved"
        note = unres.get(r["questBattleId"], {}).get("reason", "")[:150]
    print("| %s | %s %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (r["order"], r["questId"], r["questName"], r["questBattleId"], tt, pack, r["questLevel"], cnt, hits, status, note))
