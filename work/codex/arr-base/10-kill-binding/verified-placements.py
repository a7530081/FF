"""Export verified ordinary quest placements, without installing them or enabling quests."""
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "186bee62e940c3e4fd26746cda8b5bd18d9b93b2"
native = json.loads((HERE/"native-levels.json").read_bytes())
by_key = {(row["quest"],row["seq"],row["base"]):row for row in native["rows"]}
sources = {}
def tracked(path):
    b = subprocess.check_output(["git","-c","safe.directory="+ROOT.as_posix(),"-C",str(ROOT),"show",f"{BASE}:{path}"])
    sources[path]=hashlib.sha256(b).hexdigest()
    return json.loads(b)

groups=tracked("data/original-client/quests/spawn-groups-e25d.json")["groups"]
lua={}
approved=[]
excluded=[]
for group in groups:
    if group["kind"]=="event-enemy":
        continue
    key={"quest":group["questId"],"seq":group["seq"],"territory":group["territoryId"]}
    if group["kind"]!="quest-placed kill":
        excluded.append(dict(key,reason="field positions without native Level identities"));continue
    qid,seq=key["quest"],key["seq"]
    bases={p["bnpcBaseId"] for p in group["placements"]}
    if len(bases)!=1:
        excluded.append(dict(key,reason="ambiguous original base"));continue
    base=bases.pop()
    if qid not in lua:
        lua[qid]=tracked(f"data/story/scenes/{qid}.json")
    source=lua[qid]
    symbols={k:v.get("value") for k,v in source["defines"].items() if re.fullmatch(r"ENEMY\d+",k)}
    relevant=set()
    for step in source["hooks"]["IsAcceptEvent"]["steps"]:
        if step["args"] != [True]:
            continue
        # Exact positive final branch prevents a negated preceding ENEMY test from matching.
        term=re.fullmatch(rf"p1:GetQuestSequence\(p0:GetQuestId\(\)\) == SEQ_{seq} and (?:.* and )?p4 == (ENEMY\d+)",step.get("condition",""))
        if term:
            relevant.add(symbols[term[1]])
    raw=by_key[qid,seq,base]
    passed={}
    expected={r["ConditionValue"] for r in raw["slots"] if r["ActorSpawnSeq"]==seq}
    if not expected or relevant!=expected:
        excluded.append(dict(key,base=base,reason="positive client membership and same-stage raw slots differ"));continue
    for r in raw["slots"]:
        if r["ActorSpawnSeq"]!=seq:continue
        level=r["level"]
        pos=[level[k] for k in ("X","Y","Z")]
        if (not r["type_base_match"] or level["Territory"]!=key["territory"]
                or not all(math.isfinite(x) for x in pos) or r["Listener"]!=base or r["ConditionType"]!=3):
            break
        lv=r["ConditionValue"]
        passed[lv]={"quest":qid,"seq":seq,"bnpcBaseId":base,"levelRow":lv,"territoryId":level["Territory"],"position":pos,
                    "yaw":level["Yaw"],"mapId":level["Map"],"radius":level["Radius"],
                    "rawSlot":r["index"],"actorSpawnSeq":r["ActorSpawnSeq"],"actorDespawnSeq":r["ActorDespawnSeq"],
                    "nativeSymbol":next(s for s,n in symbols.items() if n==lv)}
    if set(passed)!=expected:
        excluded.append(dict(key,base=base,reason="invalid or ambiguous native Level"));continue
    original=[p["levelRow"] for p in group["placements"]]
    approved.append(dict(key,bnpcBaseId=base,originalRows=original,verifiedPlacements=[passed[k] for k in sorted(passed)],
                         needsReplacement=(sorted(original)!=sorted(passed))))
out={"scope":"Only the 15 ordinary quest groups in the pinned generated data. No runtime install, name adoption, trigger, counters, K1 changes or capability enablement.",
     "base":BASE,"sources":sources,"native_evidence_sha256":hashlib.sha256((HERE/"native-levels.json").read_bytes()).hexdigest(),
     "verified_groups":len(approved),"verified_placements":sum(len(g["verifiedPlacements"]) for g in approved),
     "groups_needing_replacement":sum(g["needsReplacement"] for g in approved),"groups":approved,"excluded":excluded}
assert (out["verified_groups"],out["verified_placements"],out["groups_needing_replacement"],len(excluded))==(15,21,7,1)
(HERE/"verified-placements.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(out["verified_groups"],out["verified_placements"],out["groups_needing_replacement"])

