"""Re-read host-controlled local rows. Validation only, never writes data or executes reference tools."""
from pathlib import Path
import hashlib
import json
import math

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[3] / "data"
CLIENT = DATA / "original-client"
QUESTS = CLIENT / "quests"
LANES = {66957: "north", 68553: "thanalan", 66235: "thanalan"}

def read(path):
    return json.loads(path.read_bytes())

def digest(*paths):
    return hashlib.sha256(b'\0'.join(p.read_text(encoding="utf-8-sig").encode("utf-8") for p in paths)).hexdigest()

def candidate(q, lane):
    folder = QUESTS / ("e27-side-" + lane)
    name = f"{q}.json"
    x = read(folder / name)
    x = x.get("definition", x)
    f = read(folder / "scenes" / name)
    raw = read(DATA / "story" / "scenes" / name)
    if q == 66235:
        dossier = read(CLIENT / "e27-open-dye/dye-table.json")["unlockQuest"]
        assert raw["defines"]["RITEM0"]["value"] == dossier["requiredItem"]["item"] == 4745
        assert raw["defines"]["LOC_GENERAL_ACTION"]["value"] == 15
    else:
        dossier, = (r for r in read(CLIENT / "e27-open-glamour/glamour-dossier.json")["quests"] if r["questId"] == q)
        assert raw["defines"]["ITEM0"]["value"] == dossier["eventItems"][0]["eventItemId"]
        assert raw["defines"]["LOC_GENERAL_ACTION"]["value"] == 22
        assert raw["defines"]["LOC_GENERAL_ACTION_02"]["value"] == 25
        assert dossier["questLock"] == [68553 if q == 66957 else 66957]
    reward, = (r for r in read(CLIENT / "items/quest-rewards.json")["quests"] if r["quest"] == q)
    assert reward["level"] == x["level"] == f["level"] == dossier["level"] == 15
    assert reward["questClassJobCategory"] == x["requirements"]["categoryId"] == dossier["classJobCategory"]["id"] == 1
    assert x["questId"] == raw["questId"] == f["questId"] == q == dossier["questId"]
    assert x["nativeId"] == raw["nativeId"] == f["nativeId"] == dossier["nativeId"]
    assert not reward["options"] and not x["rewards"]["optionalItems"]
    assert [(r["item"],r["qty"]) for r in reward["fixed"]] == [(r["itemId"],r["count"]) for r in x["rewards"]["items"]]
    assert not x["requirements"]["previous"] and not dossier["previousQuests"]
    route = []
    for s in x["steps"]:
        target, = s["targetEnpc"]
        npc = target["enpcBaseId"]
        row = target["levelRow"]
        zone = target["territoryId"]
        pos = target["position"]
        table = read(CLIENT / "npcs" / f"{zone}.json")
        site, = (r for r in table["npcs"] if r["instanceId"] == row and r["enpcBaseId"] == npc)
        link, = (r for r in site["handlers"] if r.get("questId")==q)
        assert link["kind"] == "Quest" and link["handlerId"] == q and link["level"] == 15
        assert link["role"] == ("involved" if s["seq"]==1 else "issuer+target")
        assert site["spawn"]["policy"] == "standing" or (zone,row,npc)==(140,4201198,1004990)
        assert site["levelRow"]["row"] == row and site["levelRow"]["territory"] == zone
        assert math.dist(site["position"],pos)<0.02
        a, = (a for a in s["interactions"] if a["completesStep"])
        check, = (a for a in f["interactions"] if a["sequence"]==s["seq"] and a["actor"]["id"]==npc)
        plan = a["playPlan"]
        ordered = [p["scene"] for p in plan]
        assert a["actorId"]==npc and ordered == [p["scene"] for p in check["scenes"]]
        operation = {"accept":"accept","talk":"talk","report":"complete","deliver-item":"hand-over"}[s["type"]]
        event = a["tradeItems"][0]["eventItemId"] if a["tradeItems"] else 0
        item = 4745 if q==66235 and s["seq"]==255 else 0
        assert bool(event or item) == a["handsOverItems"]
        assert not any(p["isCutscene"] or p.get("fadeOutWithoutFadeIn") for p in check["scenes"])
        route.append(dict(seq=s["seq"],op=operation,npc=npc,instance=row,territory=zone,position=pos,
                          scenes=ordered,playPlan=plan,cutscenes=[],eventItem=event,item=item,qty=1 if item else 0))
    return dict(questId=q,lane=folder.name,level=15,previous=[],excludes=dossier["questLock"],
                capabilities=["hand-over"],optionalItems=[],steps=route)

def render():
    return json.dumps(dict(schema=1,quests=[candidate(q,l) for q,l in LANES.items()]),indent=2,ensure_ascii=False)+"\n"

if __name__=="__main__":
    if not __debug__ or render() != (HERE/"plans.json").read_text(encoding="utf-8"):
        raise SystemExit("Unlock route mismatch")
    print("3 profiles verified against NPC, scenario, trade, prerequisite and reward rows")
