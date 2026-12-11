"""Lane-events: select the "simple shape" quests from the 112 stepListComplete records and write the plan data the flow and rules read.

Inputs (read-only): work/quest-data/cache/records.json (all 521 records; same data as data/original-client/quests/*.json),
data/original-client/quests/{index-quests,index-by-bnpcname}.json, data/story/msq/chain.json (route order),
data/original-client/spawns/*.json (kill targets must have an ambient group), work/lane-events/changed/data/original-client/npcs/*.json
(issuer/receiver ENpc placements).
Outputs: work/lane-events/changed/data/original-client/quests/playable.json   (plans of the selected quests, ordered)
         work/lane-events/changed/data/original-client/quests/playable-blocked.json (every other stepListComplete quest + reason)
Evidence tiers follow docs/original-client-quests.md. Selection thresholds are implementation_choice.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "work/lane-events/changed/data/original-client/quests"
NPCS = ROOT / "work/lane-events/changed/data/original-client/npcs"
OUT.mkdir(parents=True, exist_ok=True)

records = json.load(open(ROOT / "work/quest-data/cache/records.json", encoding="utf8"))
index = {q["questId"]: q for q in json.load(open(ROOT / "data/original-client/quests/index-quests.json", encoding="utf8"))["quests"]}
byname = json.load(open(ROOT / "data/original-client/quests/index-by-bnpcname.json", encoding="utf8"))["byBnpcName"]
chain = json.load(open(ROOT / "data/story/msq/chain.json", encoding="utf8"))
route = {q: i for i, q in enumerate(chain["routes"]["uldah"])}

# THM-compatible ClassJobCategory ids: 1 = all jobs, 8 = 咒術士 (names checked below), "所有（除設限特職）" matched by name
THM_CATEGORY_NAMES = {"所有職業", "咒術士", "所有（除設限特職）"}
UI8_VARS = ["UI8AL", "UI8AH", "UI8BL", "UI8BH", "UI8CL", "UI8CH", "UI8DL", "UI8DH", "UI8EL", "UI8EH", "UI8FL", "UI8FH"]
MAX_LEVEL = 20

npc_by_base = {}
for f in NPCS.glob("*.json"):
    d = json.load(open(f, encoding="utf8"))
    for n in d["npcs"]:
        npc_by_base.setdefault(n["enpcBaseId"], []).append((d["territory"], n))
spawn_terr = {}
for f in (ROOT / "data/original-client/spawns").glob("*.json"):
    if f.stem.isdigit():
        d = json.load(open(f, encoding="utf8"))
        for g in d.get("ambient", []):
            bn = g["bnpcName"]["id"]; bn = bn["value"] if isinstance(bn, dict) else bn; spawn_terr.setdefault(int(bn), set()).add(int(f.stem))


def mapped_scenes(step):
    s = step.get("scenes")
    return list(s["mapped"]) if isinstance(s, dict) else []


def scene_calls(step):
    s = step.get("scenes")
    return {c["scene"]: c for c in (s.get("calls") or [])} if isinstance(s, dict) else {}


def npc_ref(a):
    return dict(enpcBaseId=a["id"], name=a.get("name"), territoryId=a.get("territoryId"), levelRow=a.get("levelId"), position=a.get("position"),
                evidence=a.get("placementLabel"))


def evaluate(qid, r):
    why = []
    ix = index[qid]
    groups = {m["group"] + ":" + m["name"] for m in r["memberships"]}
    if not groups & {"class:THM-BLM", "msq:uldah"}:
        why.append("not on a THM-in-Ul'dah path (groups %s)" % sorted(groups))
    types = [s["type"] for s in r["steps"]]
    if not set(types) <= {"accept", "talk", "kill", "report", "accept-and-complete"}:
        why.append("step types %s need systems not available (%s)" % (sorted(set(types) - {"accept", "talk", "kill", "report"}), "deliver/interact/battle/instance"))
    if r["questBattles"]:
        why.append("quest battle")
    if r.get("instances"):
        why.append("instance entry")
    if r["level"] > MAX_LEVEL:
        why.append("level %d > %d (outside the first list)" % (r["level"], MAX_LEVEL))
    cat = r["requirements"]["classJobCategory"]["name"]
    scv = r["requirements"].get("startClassVariant")
    if cat not in THM_CATEGORY_NAMES:
        why.append("class category %s is not THM-compatible" % cat)
    if scv and scv["classJobId"] != 7:
        why.append("start-class variant of job %s" % scv["classJobId"])
    if r["requirements"].get("grandCompany"):
        why.append("grand company requirement")
    # scenes
    summ = {s["scene"]: s for s in r.get("scenesSummary", [])}
    mapped = set()
    for st in r["steps"]:
        mapped |= set(mapped_scenes(st))
        if st["type"] in ("accept", "report") and not mapped_scenes(st):
            why.append("%s step has no mapped scene" % st["type"])
    for sc, s in summ.items():
        if sc in mapped:
            if s.get("cutscenes"):
                why.append("mapped scene %d plays a cutscene" % sc)
        elif s.get("cutscenes") or s.get("questBattle"):
            why.append("unmapped scene %d has a cutscene/battle (could be played during the quest, mapping unknown)" % sc)
    if ix["sceneDispatch"] == "incomplete":
        why.append("scene dispatch incomplete")
    # actors
    for role in ("issuer", "receiver"):
        a = r.get(role)
        if not a or not a.get("territoryId") or not a.get("position"):
            why.append("%s has no placement" % role)
            continue
        placed = [t for t, n in npc_by_base.get(a["id"], []) if t == a["territoryId"] or True]
        if not placed:
            why.append("%s ENpc %s (%s) is not in the placement files (territory %s)" % (role, a["id"], a.get("name"), a["territoryId"]))
        elif a["territoryId"] not in {t for t, _ in npc_by_base[a["id"]]}:
            why.append("%s ENpc %s is placed in territory %s but the quest row sits in %s (opening/instance variant)" % (
                role, a["id"], sorted({t for t, _ in npc_by_base[a['id']]}), a["territoryId"]))
    for st in r["steps"]:
        if st["type"] == "talk":
            for a in st["actors"]:
                if a.get("role") == "target" and a["id"] not in npc_by_base:
                    why.append("talk target %s not placed" % a["id"])
        for k in st.get("kill") or []:
            nid = k.get("bnpcNameId")
            if not nid:
                why.append("kill target BNpcBase %s has no BNpcName" % k["bnpcBaseId"])
            elif nid not in spawn_terr:
                why.append("kill target %s (BNpcName %s) has no spawn dataset group" % (k.get("bnpcName"), nid))
        if st["type"] == "kill":
            for t in st["todos"]:
                v = (t.get("luaCounter") or {}).get("var")
                if v not in UI8_VARS:
                    why.append("kill counter var %r not a UI8 nibble" % v)
    return why


def plan(qid, r):
    steps = []
    for st in r["steps"]:
        calls = scene_calls(st)
        steps.append(dict(
            seq=st["seq"], type=st["type"],
            targetEnpc=[npc_ref(a) for a in st["actors"] if a.get("role") in ("issuer", "target") and a.get("kind") == "ENpcResident"],
            todos=[dict(index=t["todoIndex"], text=t["text"], qty=t["qty"], counter=(t.get("luaCounter") or {}).get("var"),
                        counterMax=(t.get("luaCounter") or {}).get("max")) for t in st["todos"]],
            kills=[dict(bnpcNameId=k["bnpcNameId"], name=k["bnpcName"], qty=k["toDoQty"], todoIndex=k["todoIndex"],
                        counter=next((t["luaCounter"]["var"] for t in st["todos"] if t["todoIndex"] == k["todoIndex"]), None),
                        bnpcBaseId=k["bnpcBaseId"], nameEvidence=k.get("bnpcNameLabel"),
                        spawnTerritories=sorted(spawn_terr.get(k["bnpcNameId"], [])))
                   for k in (st.get("kill") or [])],
            scenes=[dict(scene=sc, offer=bool(calls.get(sc, {}).get("questOffer")), accepted=bool(calls.get(sc, {}).get("questAccepted")),
                         reward=bool(calls.get(sc, {}).get("questReward")), completed=bool(calls.get(sc, {}).get("questCompleted")))
                    for sc in mapped_scenes(st)],
            sceneBasis=(st["scenes"].get("basis") if isinstance(st.get("scenes"), dict) else None),
            journalText=(st.get("journalText") or {}).get("text")))
    return dict(
        questId=qid, name=r["name"], nativeId=r["nativeId"], level=r["level"], genre=r["genre"],
        groups=[m["group"] + ":" + m["name"] for m in r["memberships"]],
        requirements=dict(categoryName=r["requirements"]["classJobCategory"]["name"], categoryId=r["requirements"]["classJobCategory"]["id"],
                          startClassJobId=(r["requirements"].get("startClassVariant") or {}).get("classJobId"),
                          previous=[p["id"] for p in r["requirements"]["previousQuests"] if p and p.get("id")],
                          previousJoin=r["requirements"]["previousQuestJoin"], evidence="client-sheet"),
        issuer=npc_ref(r["issuer"]), receiver=npc_ref(r["receiver"]),
        steps=steps,
        rewards=dict(gil=r["rewards"]["gil"], expFactor=r["rewards"]["expFactor"], expAmount=None,
                     items=[dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in r["rewards"]["items"]],
                     optionalItems=[dict(itemId=i["itemId"], name=i["name"], count=i["count"]) for i in r["rewards"]["optionalItems"]],
                     systemRewards=r["rewards"]["systemRewards"], evidence="client-sheet"),
        sceneDispatch=index[qid]["sceneDispatch"], clientEvidenceComplete=index[qid]["clientEvidenceComplete"],
        routeOrder=route.get(qid))


playable, blocked = [], []
ids = set()
for qid in sorted(int(k) for k in records):
    if not index[qid]["stepListComplete"]:
        continue
    r = records[str(qid)]
    why = evaluate(qid, r)
    (blocked if why else playable).append(plan(qid, r) if not why else dict(questId=qid, name=r["name"], level=r["level"], reasons=why,
                                                                              groups=[m["group"] + ":" + m["name"] for m in r["memberships"]]))

ids = {q["questId"] for q in playable}
# alias: sibling variants (same name, same class group) satisfy each other's prerequisites. implementation_choice, see PATCH.md.
by_name = {}
for q in playable:
    by_name.setdefault((q["name"], tuple(q["groups"])), []).append(q["questId"])
# the THM guild pair is not both in the playable set (65880 maps to a different step shape): build the alias from the whole record set
aliases = {}
for qid, r in records.items():
    scv = r["requirements"].get("startClassVariant")
    if scv:
        for oid, o in records.items():
            if oid != qid and o["name"] == r["name"] and o["issuer"]["id"] == r["issuer"]["id"] and not o["requirements"].get("startClassVariant"):
                aliases.setdefault(int(oid), set()).add(int(qid))
                aliases.setdefault(int(qid), set()).add(int(oid))
# the join variant (65880) is for a character that arrives from another class; a THM starter takes its start-class variant (65881)
variant_dropped = []
for q in list(playable):
    for o in aliases.get(q["questId"], []):
        if o in ids and records[str(o)]["requirements"].get("startClassVariant") and not records[str(q["questId"])]["requirements"].get("startClassVariant"):
            playable.remove(q); variant_dropped.append(dict(questId=q["questId"], name=q["name"], alternativeOf=o,
                                                            why="join variant for a character coming from another class; the THM start-class variant is %d" % o))
            ids.discard(q["questId"])
# order: MSQ route order for quests on the Ul'dah route, class quests by (level, chain order of their group); prerequisites first
def key(q):
    if q["routeOrder"] is not None:
        return (q["level"], 0, q["routeOrder"], q["questId"])
    return (q["level"], 1, 0, q["questId"])

ordered, seen = [], set()
def visit(q):
    if q["questId"] in seen:
        return
    seen.add(q["questId"])
    for p in q["requirements"]["previous"]:
        for cand in [p] + sorted(aliases.get(p, [])):
            if cand in ids and cand not in seen:
                visit(next(x for x in playable if x["questId"] == cand))
    ordered.append(q)
for q in sorted(playable, key=key):
    visit(q)
done = set()
for i, q in enumerate(ordered):
    need = []
    for p in q["requirements"]["previous"]:
        eq = {p} | aliases.get(p, set())
        if not (eq & done):
            need.append(p)
    join_any = q["requirements"]["previousJoin"] == "any"
    prev = q["requirements"]["previous"]
    q["order"] = i
    q["needsTestGrant"] = [] if (not prev or (join_any and len(need) < len(prev))) else need
    q["prerequisitesInList"] = not q["needsTestGrant"]
    done.add(q["questId"])
doc = dict(schema="original-client-playable-quests/1", status="engineering data; selection thresholds are implementation_choice; no scene was played",
           selection=dict(maxLevel=MAX_LEVEL, classCategories=sorted(THM_CATEGORY_NAMES), stepTypes=["accept", "talk", "kill", "report"],
                          excludes="quest battle, instance, cutscene in a mapped scene, unmapped cutscene scene, incomplete scene dispatch, unplaced issuer/receiver/target, "
                                   "kill target without BNpcName or spawn dataset group, issuer placed only in another territory variant"),
           uiVarNibbles=dict(order=UI8_VARS, tier="REFERENCE: Sapphire Common.h QuestData.b packs 12 nibbles into 6 bytes (AL = byte0 low nibble); TC entry bytes +0xa..+0xf; consistent with ToDo max 3"),
           variantsNotListed=variant_dropped,
           aliases={str(k): sorted(v) for k, v in aliases.items() if k in ids or any(x in ids for x in v)},
           quests=ordered)
json.dump(doc, open(OUT / "playable.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
path_incomplete = []
for qid in sorted(int(k) for k in records):
    r = records[str(qid)]
    g = {m["group"] + ":" + m["name"] for m in r["memberships"]}
    if index[qid]["stepListComplete"] or not g & {"class:THM-BLM", "msq:uldah"} or r["level"] > MAX_LEVEL:
        continue
    path_incomplete.append(dict(questId=qid, name=r["name"], level=r["level"], groups=sorted(g), sceneDispatch=index[qid]["sceneDispatch"],
                                steps=[s["type"] for s in r["steps"]], missing=index[qid]["missing"]))
json.dump(dict(schema="original-client-playable-blocked/1", count=len(blocked), blocked=blocked, pathNotStepListComplete=path_incomplete), open(OUT / "playable-blocked.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print("stepListComplete", len(playable) + len(blocked), "playable", len(playable), "blocked", len(blocked))
for q in ordered:
    print(q["order"], q["questId"], q["name"], "Lv", q["level"], q["groups"], "grant", q["needsTestGrant"], q["sceneDispatch"])
