"""lane-world-data: out/spawns/<territory>.json for the plan territories that have no data/original-client/spawns file (sibling event/quest-battle territories,
instance territories): every Level Type 9 row (Object = BNpcBase) of the territory, with the BNpcName binding where one exists.
Binding tiers: reference-bound (3.x capture with the same instance id + BNpcBase, position <= 1 m), quest-battle-pack (data/original-client/quest-battles nameCandidate,
tier as given there), candidate-1-rule (BNpcBase seen with one BNpcName in all captures), missing. Placement evidence is the sheet Level row (kept separate from the model:
BNpcBase -> ModelChara is in out/bnpc-models-additions.json)."""
import sys, glob, math, collections, os
sys.path.insert(0, "D:/Download/remake/work/lane-world-data/tools")
from common import *
import sh
import build_kills as BK   # re-uses captures/names (no side effects beyond a rebuild of quest-kills.json)

plan = jl(ROOT / "work/lane-msq/out/msq-2.0-plan.json")
terr_md = (ROOT / "work/lane-msq/territories.md").read_text(encoding="utf8")
import re
PLAN_T = sorted({int(m) for m in re.findall(r"^\| (\d+) \| ", terr_md, re.M)} | {180})
have = {int(os.path.basename(f)[:-5]) for f in glob.glob(str(ROOT / "data/original-client/spawns/[0-9]*.json"))}
qbn = {}
for f in glob.glob(str(ROOT / "data/original-client/quest-battles/*.json")):
    d = jl(f)
    if "questBattleId" not in d:
        continue
    for side in ("allies", "enemies"):
        for e in d.get(side, {}).get("layout", []):
            qbn[e["levelRow"]] = dict(side=side, param=e.get("param"), questBattleId=d["questBattleId"], questId=d["quest"]["id"], nameCandidate=e.get("nameCandidate"), label=e.get("label"))
tt = sh.read("TerritoryType").rows
res = {}
for T in PLAN_T:
    rows = level_by(T, 9)
    if not rows or (T in have and T != 180):
        continue
    lst, tiers = [], collections.Counter()
    for k, r in sorted(rows):
        b = {"levelRow": k, "bnpcBaseId": r["object"], "position": [r4(r["x"]), r4(r["y"]), r4(r["z"])], "radius": r4(r["radius"]), "yaw": r4(r["yaw"]), "eventIdRaw": r["eventId"],
             "placementEvidence": "sheet(Level Type 9, Territory %d)" % T}
        c = BK.cap_by_iid.get(k)
        qn = qbn.get(k)
        if c and c["baseId"] == r["object"] and math.dist(c["position"], [r["x"], r["y"], r["z"]]) <= 1.0 and BK.names.get(c["nameId"]):
            b["bnpcName"] = dict(id=c["nameId"], tcName=BK.names[c["nameId"]], tier="reference-bound", source="3.x capture %s layer %s" % (c["bg"], c["layer"]), level=c["level"])
        elif qn and qn.get("nameCandidate") and qn["nameCandidate"].get("bnpcNameId") and BK.names.get(qn["nameCandidate"]["bnpcNameId"]):
            nc = qn["nameCandidate"]
            b["bnpcName"] = dict(id=nc["bnpcNameId"], tcName=BK.names[nc["bnpcNameId"]], tier="quest-battle-pack (%s)" % nc.get("tier"), source="data/original-client/quest-battles/%d.json %s" % (qn["questBattleId"], qn["param"]), level=nc.get("level"))
        else:
            bn = BK.base_names.get(r["object"], {})
            if len(bn) == 1:
                nid = next(iter(bn))
                b["bnpcName"] = dict(id=nid, tcName=BK.names.get(nid), tier="candidate-1-rule", source="BNpcBase seen with exactly one BNpcName in %d captured instances" % sum(bn.values()), level=None)
            else:
                b["bnpcName"] = dict(id=None, tcName=None, tier="missing", source="no capture/pack binding; base seen with %d names" % len(bn), level=None)
        if qn:
            b["questBattle"] = dict(questBattleId=qn["questBattleId"], questId=qn["questId"], side=qn["side"], param=qn["param"])
        tiers[b["bnpcName"]["tier"].split(" (")[0]] += 1
        lst.append(b)
    ti = tt.get(T, {})
    doc = dict(schemaVersion=1, tool="lane-world-data/build_spawns.py", territory=dict(territoryType=T, bg=(ti.get("Column1") or "").split("/")[-1], territoryName=ti.get("Column0")),
               status="candidate-data; nothing is official; runtime_ready=false", note="Level Type 9 rows only (sheet). The installed client layout holds no BattleNPC instances (data/original-client/spawns/_client-layout-audit.json); ambient spawns of the base field are in the canonical territory file.",
               counts=dict(levelRows=len(lst), nameTiers=dict(tiers)), levelSheet=lst)
    jd(doc, OUT / "spawns" / ("%d.json" % T))
    res[T] = dict(rows=len(lst), tiers=dict(tiers))
print(json.dumps(res))
