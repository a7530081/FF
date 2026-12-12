"""e27 side-lanoscea stage 2: turn the scratch stage.json (build_side_lanoscea.py) into the lane stage tree.
Run: venv python -I -B -X utf8 assemble_side_lanoscea.py <scratch_dir>
Writes ONLY <lane>/stage/data/original-client/quests/e27-side-lanoscea/** (lane-owned). Reads sheets read-only."""
import sys, os, json, re, collections, shutil
from pathlib import Path

ROOT = Path("D:/Download/remake")
HERE = Path(__file__).resolve().parent
SCR = Path(sys.argv[1]).resolve()
REL = "data/original-client/quests/e27-side-lanoscea"
STG = HERE / "stage" / REL
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, str(ROOT / "work/quest-data"))
from common import rd   # read-only sheet reader (tools/story/_msq_schema)

st = json.load(open(SCR / "stage.json", encoding="utf8"))
records = json.load(open(SCR / "records.json", encoding="utf8"))
inv = {x["id"]: x for x in st["inventory"]}
D = {d["questId"]: d for d in st["defs"]}
BLK = {b["questId"]: b["reasons"] for b in st["blocked"]}
SERVED = set(st["frontServed"])
playable = {x["questId"] for x in json.load(open(ROOT / "data/original-client/quests/playable.json", encoding="utf8"))["quests"]}
e25d = {x["questId"]: x for x in json.load(open(ROOT / "data/original-client/quests/definitions-e25d.json", encoding="utf8"))["quests"]}
allq = {q["id"]: q for q in json.load(open(ROOT / "data/story/quests-index.json", encoding="utf8"))["quests"]}
qexp = json.load(open(ROOT / "data/original-client/quests/quest-exp.json", encoding="utf8"))

# ------------------------------------------------------------ cross-lane scan (re-run at assembly; lanes move)
cross = collections.defaultdict(set)
for lane in sorted(os.listdir(HERE.parent)):
    d = HERE.parent / lane
    if not d.is_dir() or lane == "side-lanoscea":
        continue
    for root, _, fs in os.walk(d):
        for f in fs:
            p = Path(root) / f
            if f.endswith((".patch", ".json", ".md")) and p.stat().st_size < 40_000_000:
                t = p.read_text(encoding="utf8", errors="ignore")
                for m in re.finditer(r'(?:quests/e27-[\w-]+/|"questId": ?|\bquestId=)(\d{5})', t):
                    if int(m.group(1)) in inv:
                        cross[int(m.group(1))].add(lane)
CROSS = {k: sorted(v) for k, v in cross.items()}

# ------------------------------------------------------------ sheet columns (Quest)
Q = rd("Quest")
SHEET_FLAT = ["BeastTribe", "BeastReputationRank", "Festival", "FestivalBegin", "FestivalEnd", "DeliveryQuest", "GrandCompany", "GrandCompanyRank",
              "CurrencyReward", "CurrencyRewardCount", "Tomestone", "TomestoneReward", "TomestoneCountReward", "ReputationReward", "EmoteReward", "ActionReward",
              "GCTypeReward", "OtherReward", "InstanceContentUnlock", "MountRequired", "IsHouseRequired", "SatisfactionNpc", "SatisfactionLevel",
              "IsRepeatable", "RepeatIntervalType", "QuestRepeatFlag", "DailyQuestPool", "ItemRewardType", "ClassJobUnlock", "LevelMax", "Type"]
SHEET_IDX = ["SystemReward", "GeneralActionReward", "ItemCatalyst", "QuestLock", "InstanceContent"]


def sheet_cols(qid):
    r = Q[qid]
    out = {}
    for k in SHEET_FLAT:
        v = r.get(k)
        if v not in (0, "", None, False):
            out[k] = v
    for k in SHEET_IDX:
        vs = [r.get(f"{k}[{i}]") for i in range(3)]
        vs = [v for v in vs if v not in (0, "", None, False)]
        if vs:
            out[k] = vs
    return out


def rewards(qid, rec):
    r = Q[qid]
    lv = r["ClassJobLevel[0]"]
    ef = r["ExpFactor"]
    i = max(1, min(60, lv)) - 1
    orig = ef * qexp["scaledQuestXp"][i] * qexp["questExpModifier"][i] // 100
    return dict(gil=r["GilReward"], expFactor=ef, expFactorLabel="MEASURED client-sheet Quest.ExpFactor",
                expOriginal=orig, expOriginalLabel="INFERRED: floor(ExpFactor*ScaledQuestXP(Lq)*QuestExpModifier(Lq)/100), tables data/original-client/quests/quest-exp.json (community formula shape over TC ParamGrow columns), Lq=ClassJobLevel[0]=%d" % lv,
                items=rec["rewards"]["items"], optionalItems=rec["rewards"]["optionalItems"], itemRewardType=r["ItemRewardType"],
                label="MEASURED client-sheet Quest GilReward / Reward[n] / ItemCountReward[n] / OptionalItemReward[n]; item names via Item sheet")


def classify(text):
    t = text
    if re.search(r"has no BNpcName", t): return "NAME"
    if re.search(r"no spawn dataset", t): return "SPAWN"
    if re.search(r"not placed|not in the placement files|has no placement|placed in territory|no EObj", t): return "PLACEMENT"
    if re.search(r"no scene mapping|no scene map", t): return "SCENE-MAP"
    if re.search(r"order alone", t): return "SCENE-ORDER-DP"
    if re.search(r"counter var|no UI8 counter", t): return "COUNTER"
    if re.search(r"event enem", t): return "EVENT-ENEMY"
    if re.search(r"grand company", t): return "GRAND-COMPANY"
    if re.search(r"quest battle", t): return "QUEST-BATTLE"
    return "OTHER"


PLAIN_KINDS = {"side", "side-feature"}


def hand_over_shape_ok(d):
    """served hand-over = one event item, one NPC per trade step (QuestTradeMulti.cs:10 comment, doh lanes); INFERRED shape rule"""
    for stp in d["steps"]:
        if stp["type"] != "deliver-item" and not any(i["handsOverItems"] for i in stp["interactions"]):
            continue
        its = [i for i in stp["interactions"] if i["handsOverItems"]]
        if len(its) != 1 or len(its[0]["tradeItems"]) != 1:
            return False, "step %d: %d hand-over interaction(s), %s event item(s); served shape is exactly one event-item trade" % (stp["seq"], len(its), [len(i["tradeItems"]) for i in its])
    return True, None


# ------------------------------------------------------------ per quest
if STG.exists():   # lane-owned stage: rebuild from scratch so a quest that became crossLane leaves no stale file
    for f in list(STG.glob("*.json")) + list((STG / "scenes").glob("*.json")):
        f.unlink()
STG.mkdir(parents=True, exist_ok=True)
(STG / "scenes").mkdir(exist_ok=True)
reg, cond, closed, crossl = [], [], [], []
status = {}
files = {}
for qid in sorted(inv):
    row = inv[qid]
    rec = records[str(qid)]
    if qid in CROSS:
        crossl.append(dict(questId=qid, name=row["name"], lanes=CROSS[qid]))
        continue
    sc = sheet_cols(qid)
    hub = dict(territoryId=row["territoryId"], territoryName=row["territoryName"], placeName=rec["placeName"],
               label="MEASURED: issuer territory = Level sheet row of the issuer ENpc (data/story/quests-index.json); placeName = Quest.PlaceName, verbatim")
    d = D.get(qid)
    pipe = list(BLK.get(qid, [])) if d is not None else []
    blockers = []
    if d is None:
        blockers.append(dict(code="STEPS-NOT-TYPED", text="the step builder did not type every step (records completeness.stepsTyped false); the generator emits no definition", label="MEASURED (pipeline)"))
        d = dict(questId=qid, name=row["name"], nativeId=rec["nativeId"], level=row["level"], genre=row["genre"], steps=[], capabilities=[], gates=pipe)
    for g in pipe:
        blockers.append(dict(code=classify(g), text=g, label="MEASURED (e25d gate over this lane's records)"))
    caps = d.get("capabilities", [])
    for c in sorted(set(caps) - SERVED):
        blockers.append(dict(code="CAP-UNSERVED", text="capability %s is not in FrontServedCapabilities" % c, label="MEASURED ClientQuests.cs"))
    if "hand-over" in caps and not pipe:
        ok, why = hand_over_shape_ok(d)
        if not ok:
            blockers.append(dict(code="HAND-OVER-SHAPE", text=why + "; inventory-item or multi-NPC hand-over is not served", label="INFERRED"))
    if "BeastTribe" in sc:
        blockers.append(dict(code="BEAST-TRIBE", text="Quest.BeastTribe=%s BeastReputationRank=%s: reputation / daily allowance system is not served" % (sc["BeastTribe"], sc.get("BeastReputationRank")), label="MEASURED client-sheet"))
    if "Festival" in sc:
        blockers.append(dict(code="FESTIVAL", text="Quest.Festival=%s (begin %s end %s): event window system is not served" % (sc["Festival"], sc.get("FestivalBegin"), sc.get("FestivalEnd")), label="MEASURED client-sheet"))
    if "DeliveryQuest" in sc:
        blockers.append(dict(code="DELIVERY-QUEST", text="Quest.DeliveryQuest=%s (moogle delivery): not served" % sc["DeliveryQuest"], label="MEASURED client-sheet"))
    if "GrandCompany" in sc:
        blockers.append(dict(code="GRAND-COMPANY", text="Quest.GrandCompany=%s rank %s" % (sc["GrandCompany"], sc.get("GrandCompanyRank")), label="MEASURED client-sheet"))
    if "QuestLock" in sc:
        blockers.append(dict(code="QUEST-LOCK", text="Quest.QuestLock=%s: no rule enforces it (src/Reimagined.Runs has no QuestLock reader)" % sc["QuestLock"], label="MEASURED client-sheet; absence of a reader MEASURED by grep"))
    unserved_rewards = sorted(k for k in sc if k in ("CurrencyReward", "CurrencyRewardCount", "Tomestone", "TomestoneReward", "TomestoneCountReward", "ReputationReward", "EmoteReward", "ActionReward",
                                                      "GCTypeReward", "OtherReward", "InstanceContentUnlock", "SystemReward", "GeneralActionReward", "ItemCatalyst", "ItemRewardType"))
    if sc.get("ItemRewardType") == 1:
        unserved_rewards.remove("ItemRewardType")   # 309 of 320 rows; the sole value besides 3; the rules read Reward / OptionalItemReward as listed
    if unserved_rewards:
        blockers.append(dict(code="REWARD-UNSERVED", text="reward columns without a consumer in the rules (QuestRewardDef = gil, expFactor, items, optionalItems): %s" % unserved_rewards, label="MEASURED client-sheet; consumer absence MEASURED ClientQuests.cs:45"))
    if row["kind"] not in PLAIN_KINDS:
        blockers.append(dict(code="KIND-SYSTEM", text="kind %s (genre %s) belongs to a system the route does not serve" % (row["kind"], row["genre"]), label="INFERRED"))
    if row["level"] and Q[qid].get("LevelMax"):
        blockers.append(dict(code="LEVEL-MAX", text="Quest.LevelMax=%s" % Q[qid]["LevelMax"], label="MEASURED"))
    # previous chain
    prev = []
    for p in row["previousQuests"]:
        if p in playable: s = "playable.json"
        elif p in e25d: s = "defined-e25d-not-playable"
        elif p in inv: s = "this-lane"
        elif p in allq: s = "outside (%s; %s)" % (allq[p]["section"], allq[p]["genre"])
        else: s = "unknown"
        prev.append(dict(questId=p, name=(allq.get(p) or {}).get("name"), where=s))
    if not blockers and rec["requirements"].get("questLock"):
        pass
    st_ = "register" if not blockers else ("conditional" if (not pipe and d["steps"]) else "closed")
    status[qid] = st_
    rw = rewards(qid, rec)
    d = dict(d)
    d["e27SideLanoscea"] = dict(schema="e27-side-lanoscea-definition/1", lane="side-lanoscea", kind=row["kind"], hub=hub, status=st_, blockers=blockers,
                                previous=prev, previousJoin=row["previousQuestJoin"], rewardsSheet=rw, sheetColumnsNonZero=sc,
                                classJobCategory=rec["requirements"]["classJobCategory"], sceneMapLabel="INFERRED: lane-scenes mapper (validated on MSQ/class only) run on this quest; no client observation",
                                inventoryRow=dict(genre=row["genre"], section=row["section"], category=row["category"]))
    d["rewards"] = dict(d.get("rewards") or {}, gil=rw["gil"], expFactor=rw["expFactor"], expAmount=rw["expOriginal"], expAmountLabel=rw["expOriginalLabel"])
    if st_ != "closed":
        src = SCR / "scenes" / f"{qid}.json"
        shutil.copyfile(src, STG / "scenes" / f"{qid}.json")
        d["sceneMapFile"] = "e27-side-lanoscea/scenes/%d.json" % qid
    d["gates"] = (["e27 side-lanoscea: %s" % b["code"] + ": " + b["text"] for b in blockers] if st_ != "closed" and blockers else d.get("gates", []))
    (STG / f"{qid}.json").write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    ent = dict(questId=qid, name=row["name"], level=row["level"], kind=row["kind"], hub=row["territoryName"], placeName=rec["placeName"], file=f"e27-side-lanoscea/{qid}.json",
               capabilities=caps, tier=d.get("tier"), previous=[(p["questId"], p["where"]) for p in prev],
               blockerCodes=sorted({b["code"] for b in blockers}), reward=dict(gil=rw["gil"], expFactor=rw["expFactor"], expOriginal=rw["expOriginal"],
                                                                                items=[(i["name"], i["count"]) for i in rec["rewards"]["items"]],
                                                                                optionalItems=[(i["name"], i["count"]) for i in rec["rewards"]["optionalItems"]]))
    {"register": reg, "conditional": cond, "closed": closed}[st_].append(ent)

# prerequisite reachability among served quests (iterate): playable.json entries with served caps are reachable roots
pl = {x["questId"]: x for x in json.load(open(ROOT / "data/original-client/quests/playable.json", encoding="utf8"))["quests"]}
reach = {q for q, x in pl.items() if set(x["capabilities"]) <= SERVED}
regid = {e["questId"]: e for e in reg}
changed = True
while changed:
    changed = False
    for q, e in regid.items():
        if q in reach: continue
        join = inv[q]["previousQuestJoin"]
        prevs = inv[q]["previousQuests"]
        ok = (not prevs) or (any(p in reach for p in prevs) if join == "any" else all(p in reach for p in prevs))
        if ok:
            reach.add(q); changed = True
for e in reg:
    e["reachableOnceRegistered"] = e["questId"] in reach

blockers_count = collections.Counter(c for e in cond + closed for c in e["blockerCodes"])
hubs = collections.OrderedDict()
for q in sorted(inv, key=lambda i: (inv[i]["territoryId"], inv[i]["level"], i)):
    hubs.setdefault(inv[q]["territoryName"], {"territoryId": inv[q]["territoryId"], "ids": []})["ids"].append(q)
register = dict(
    schema="e27-side-lanoscea-register/1", lane="side-lanoscea",
    note="Engineering data only. Nothing here was observed in the client. Inert until an integrator merges `register` into playable.json (see HOOKS.md); no shipped code reads this folder.",
    labels=dict(MEASURED="sheet row, decoded script or file:line", INFERRED="derived by a written rule", OPEN="not determined"),
    predicate=dict(source="data/story/quests-index.json (derived from the Quest sheet)", territories={str(k): v for k, v in sorted({128: "利姆薩・羅敏薩上層甲板", 129: "利姆薩・羅敏薩下層甲板", 181: "利姆薩・羅敏薩", 134: "中拉諾西亞", 135: "拉諾西亞低地", 137: "東拉諾西亞", 138: "西拉諾西亞", 139: "拉諾西亞高地", 180: "拉諾西亞外地"}.items())},
                   rule="issuer.territoryId in territories and level <= 50 and not inMsq and section != 職業任務 and id not in definitions-e25d and id not in playable.json",
                   total=len(inv)),
    servedCapabilities=sorted(SERVED), servedCapabilitiesSource="src/Reimagined.Runs/ClientQuests.cs FrontServedCapabilities",
    switches="none: the folder is inert; registering = appending `definition` files to playable.json + loading scenes (HOOKS.md)",
    counts=dict(inventory=len(inv), register=len(reg), conditional=len(cond), closed=len(closed), crossLane=len(crossl)),
    hubs={k: dict(territoryId=v["territoryId"], count=len(v["ids"]), ids=v["ids"]) for k, v in hubs.items()},
    kinds=dict(collections.Counter(inv[q]["kind"] for q in inv)),
    register=reg, conditional=cond, closed=closed, crossLane=crossl,
    blockerCodeCounts=dict(blockers_count),
)
(STG / "register.json").write_text(json.dumps(register, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
print(json.dumps(register["counts"], ensure_ascii=False), dict(blockers_count))
print("reachable registered:", sum(1 for e in reg if e["reachableOnceRegistered"]), "of", len(reg))
