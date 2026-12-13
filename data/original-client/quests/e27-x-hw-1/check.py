"""Read-only checker for data/original-client/quests/e27-x-hw-1 (E27 lane x-hw-1, Heavensward main story slice 1 of 4).

Usage (from the repo root, venv python):
    python -I -B -X utf8 data/original-client/quests/e27-x-hw-1/check.py [repo root] [--merged]
Exit 0 = no problem. Writes nothing. Re-reads the installed TC sheets (Quest, ENpcResident, TerritoryType, PlaceName) under
FINAL FANTASY XIV TC/素材提取/named_tables/exd with tools/story/_msq_schema.py; independent of the builder.
--merged: additionally require that playable.json carries 67136 equal to the lane file and quests/scenes/67136.json equals
the lane scene map (run after the integrator merged the folder).
"""
import json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXD = Path(os.environ.get("E27_EXD") or HERE.parents[3].parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd")  # E27_EXD overrides the install path
QUEST_SCHEMA = "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"
TERR_SCHEMA = "state/test-work/story-schemas/TerritoryType.yml"
ENPC_SCHEMA = "tools/engine_route/town_schemas/ENpcResident.yml"
EXPANSION = "蒼天伊修加爾德"
REGISTERED = {67136: [67135]}


def jl(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def load(root, lane=HERE):
    root = Path(root)
    ctx = dict(root=root, lane=Path(lane))
    ctx["register"] = jl(ctx["lane"] / "register.json")
    ctx["inventory"] = jl(ctx["lane"] / "inventory.json")
    ctx["entries"] = {q: jl(ctx["lane"] / f"{q}.json") for q in REGISTERED}
    ctx["maps"] = {q: jl(ctx["lane"] / "scenes" / f"{q}.json") for q in REGISTERED}
    ctx["chain"] = jl(root / "data/story/msq/chain.json")
    ctx["playable"] = jl(root / "data/original-client/quests/playable.json")
    ctx["served"] = jl(root / "data/territories/served-index.json")["territories"]
    ctx["npcFiles"] = {int(p.stem) for p in (root / "data/original-client/npcs").glob("*.json") if p.stem.isdigit()}
    ef = (root / "work/original-client-run/event_flow.py").read_text(encoding="utf-8")
    ctx["frontCaps"] = set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES = \{([^}]*)\}", ef, re.M).group(1)))
    cs = (root / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
    ctx["rulesCaps"] = set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1)))
    sys.path.insert(0, str(root / "tools/story"))
    import _msq_schema as S
    ids = set(ctx["register"]["slice"]["ids"])
    prev_ids = set()
    ctx["quest"] = S.read(EXD, "Quest", root / QUEST_SCHEMA, rows=ids | {r for q in ctx["inventory"]["quests"] for r in q["previous"]})
    actors = {a["id"] for q in ctx["inventory"]["quests"] for a in q["actors"]}
    ctx["enpc"] = S.read(EXD, "ENpcResident", root / ENPC_SCHEMA, rows=actors)
    terrs = {t["territoryId"] for t in ctx["inventory"]["territories"]}
    ctx["terr"] = S.read(EXD, "TerritoryType", root / TERR_SCHEMA, rows=terrs)
    ctx["place"] = S.read(EXD, "PlaceName", None, rows={v["PlaceName"] for v in ctx["terr"].values()})
    ctx["lua"] = {q: jl(root / f"data/story/scenes/{q}.json") for q in REGISTERED}
    ctx["tables"] = {}
    return ctx


def npc_table(ctx, t):
    if t not in ctx["tables"]:
        p = ctx["root"] / f"data/original-client/npcs/{t}.json"
        ctx["tables"][t] = jl(p) if p.exists() else None
    return ctx["tables"][t]


def served_ids(ctx):
    return {e["territoryId"] for e in ctx["served"].values() if isinstance(e.get("served"), str)}


def check(ctx, merged=False):
    P = []
    reg, inv = ctx["register"], ctx["inventory"]
    # 1. order and slice
    hw = [q for q in ctx["chain"]["quests"] if q["expansion"] == EXPANSION]
    ids = [q["id"] for q in hw]
    sz = reg["slice"]["sizes"]
    if len(ids) != sum(sz) or sz != [35, 35, 34, 34]:
        P.append(f"slice sizes {sz} vs {len(ids)} quests")
    want = ids[:sz[0]]
    if reg["slice"]["ids"] != want:
        P.append("slice ids differ from chain.json order")
    if reg["slice"]["nextSliceFirst"] != ids[sz[0]]:
        P.append("nextSliceFirst wrong")
    pos = {i: n for n, i in enumerate(ids)}
    for i in want:
        row = ctx["quest"].get(i)
        if row is None:
            P.append(f"{i}: no Quest row"); continue
        prev = [row[f"PreviousQuest[{k}]"] for k in range(3) if row[f"PreviousQuest[{k}]"]]
        for p in prev:
            if p in pos and pos[p] >= pos[i]:
                P.append(f"{i}: previous {p} not earlier in order")
        if row["Expansion"] != 1 or row["JournalGenre"] not in (3, 4, 5):
            P.append(f"{i}: Expansion/JournalGenre {row['Expansion']}/{row['JournalGenre']}")
    # 2. inventory vs sheets
    if [q["id"] for q in inv["quests"]] != want:
        P.append("inventory ids differ from slice")
    for q in inv["quests"]:
        row = ctx["quest"].get(q["id"])
        if row is None:
            continue
        if q["name"] != row["Name"]:
            P.append(f"{q['id']}: name {q['name']!r} != Quest sheet {row['Name']!r}")
        if q["level"] != row["ClassJobLevel[0]"]:
            P.append(f"{q['id']}: level {q['level']} != sheet {row['ClassJobLevel[0]']}")
        prev = [row[f"PreviousQuest[{k}]"] for k in range(3) if row[f"PreviousQuest[{k}]"]]
        if q["previous"] != prev:
            P.append(f"{q['id']}: previous {q['previous']} != sheet {prev}")
        if q["issuer"]["id"] != row["IssuerStart"] or q["receiver"]["id"] != row["TargetEnd"]:
            P.append(f"{q['id']}: issuer/receiver ids differ from sheet")
        for a in q["actors"]:
            e = ctx["enpc"].get(a["id"])
            if e is None or (a["name"] or "") != e["Singular"]:
                P.append(f"{q['id']}: actor {a['id']} name {a['name']!r} != ENpcResident {e and e['Singular']!r}")
    # 3. territories vs TerritoryType / served-index / npcs
    srv = served_ids(ctx)
    for t in inv["territories"]:
        tr = ctx["terr"].get(t["territoryId"])
        if tr is None:
            P.append(f"territory {t['territoryId']}: no TerritoryType row"); continue
        if t["bg"] != tr["Name"]:
            P.append(f"territory {t['territoryId']}: bg {t['bg']} != TerritoryType Name {tr['Name']}")
        pn = ctx["place"].get(tr["PlaceName"], {})
        pname = next((v for k, v in pn.items() if isinstance(v, str) and not k.endswith("RawHex")), None)
        if t["name"] != pname:
            P.append(f"territory {t['territoryId']}: name {t['name']!r} != PlaceName {pname!r}")
        if (t["served"] is not None) != (t["territoryId"] in srv):
            P.append(f"territory {t['territoryId']}: served flag wrong")
        if t["npcData"] != (t["territoryId"] in ctx["npcFiles"]):
            P.append(f"territory {t['territoryId']}: npcData flag wrong")
    listed_unserved = {t["territoryId"] for t in reg["territoriesNotServed"]}
    if listed_unserved != {t["territoryId"] for t in inv["territories"] if t["territoryId"] not in srv}:
        P.append("territoriesNotServed list incomplete or wrong")
    # 4. capabilities served
    if ctx["frontCaps"] != ctx["rulesCaps"]:
        P.append("front and rules capability sets differ")
    if set(reg["servedCapabilities"]) != ctx["frontCaps"]:
        P.append("register servedCapabilities differ from event_flow.SUPPORTED_CAPABILITIES")
    # 5. every slice quest is either registered or has a verified blocker
    if any(reg.get(k) is not False for k in ("enabled","live","registered")):
        P.append("register must remain inert")
    regd = {q["id"] for q in reg["quests"]}
    nr = {q["id"]: q for q in reg["notRegistered"]}
    if regd != set(REGISTERED):
        P.append(f"registered set {sorted(regd)} != {sorted(REGISTERED)}")
    if regd & set(nr) or (regd | set(nr)) != set(want):
        P.append("registered + notRegistered must partition the slice")
    for q in inv["quests"]:
        if q["id"] in regd:
            continue
        b = nr.get(q["id"])
        if not b or not b["blockers"]:
            P.append(f"{q['id']}: no blocker recorded"); continue
        facts = set()
        terrs = set(q["territories"])
        if terrs - srv:
            facts.add("territory-not-served")
        if {a["territoryId"] for a in q["actors"] if a["territoryId"]} - ctx["npcFiles"]:
            facts.add("no-npc-data")
        if set(q["capabilitiesRequired"]) - ctx["frontCaps"]:
            facts.add("unserved-capability")
        if q["dispatch"]["rule"] is None:
            facts.add("scene-dispatch-open")
        if q["id"] in (67118, 67125, 67132):
            facts.add("candidate-review")
        if q["questBattles"]:
            facts.add("quest-battle-review")
        if q["closedCapabilities"] != sorted(set(q["capabilitiesRequired"]) - ctx["frontCaps"]):
            P.append(f"{q['id']}: closedCapabilities drift")
        kinds = set(b["blockerKinds"])
        if not facts <= kinds:
            P.append(f"{q['id']}: blocker kinds {sorted(kinds)} miss re-derived {sorted(facts - kinds)}")
        if not facts and not kinds & {"actor-not-placed", "no-spawn-data", "hand-over-not-authored", "scene-dispatch-contradicted"}:
            P.append(f"{q['id']}: no re-derivable blocker")
        for t in q["questBattles"]:
            if "quest-battle" not in q["capabilitiesRequired"]:
                P.append(f"{q['id']}: quest battle without capability")
    # 6. registered entries
    pl_keys = None
    for e in ctx["playable"]["quests"]:
        pl_keys = set(e) if pl_keys is None else pl_keys & set(e)
    for qid, grants in REGISTERED.items():
        e, m, lua = ctx["entries"][qid], ctx["maps"][qid], ctx["lua"][qid]
        q = next(x for x in inv["quests"] if x["id"] == qid)
        if not pl_keys <= set(e):
            P.append(f"{qid}: entry misses playable keys {sorted(pl_keys - set(e))}")
        row = ctx["quest"][qid]
        if e["name"] != row["Name"] or e["level"] != row["ClassJobLevel[0]"] or e["requirements"]["previous"] != [row["PreviousQuest[0]"]]:
            P.append(f"{qid}: entry name/level/previous differ from Quest sheet")
        if e["issuer"]["enpcBaseId"] != row["IssuerStart"] or e["receiver"]["enpcBaseId"] != row["TargetEnd"]:
            P.append(f"{qid}: entry issuer/receiver differ from Quest sheet")
        if set(e["capabilities"]) - ctx["frontCaps"] or set(q["capabilitiesRequired"]) - ctx["frontCaps"]:
            P.append(f"{qid}: capability not served")
        if e["needsTestGrant"] != grants:
            P.append(f"{qid}: needsTestGrant {e['needsTestGrant']} != {grants}")
        for g in grants:
            if g in {x["questId"] for x in ctx["playable"]["quests"]} and e["prerequisitesInList"] is False:
                P.append(f"{qid}: prerequisite {g} now in playable.json; update prerequisitesInList/needsTestGrant")
        if qid in {x["questId"] for x in ctx["playable"]["quests"]} and not merged:
            P.append(f"{qid}: already in playable.json (merged? run with --merged)")
        for st in e["steps"]:
            for t in st["targetEnpc"]:
                if t["territoryId"] not in srv:
                    P.append(f"{qid} seq {st['seq']}: target territory {t['territoryId']} not served")
                tb = npc_table(ctx, t["territoryId"])
                hit = [n for n in (tb or {}).get("npcs", []) if n["enpcBaseId"] == t["enpcBaseId"] and n.get("instanceId") == t["levelRow"]]
                if not hit:
                    P.append(f"{qid} seq {st['seq']}: target {t['enpcBaseId']} not at Level row {t['levelRow']} in npcs/{t['territoryId']}.json")
                elif hit[0]["spawn"]["policy"] != "standing" and qid not in hit[0]["spawn"].get("questIds", []):
                    P.append(f"{qid} seq {st['seq']}: target {t['enpcBaseId']} not spawned for the quest")
                elif max(abs(a - b) for a, b in zip(hit[0]["position"], t["position"])) > 0.01:
                    P.append(f"{qid} seq {st['seq']}: target position differs from the NPC table")
                if ctx["enpc"].get(t["enpcBaseId"], {}).get("Singular") != t["name"]:
                    P.append(f"{qid} seq {st['seq']}: target name {t['name']!r} differs from ENpcResident")
            for it in st["interactions"]:
                if it["confidence"] not in ("structure", "join", "order-exact"):
                    P.append(f"{qid} seq {st['seq']}: interaction confidence {it['confidence']}")
            if not any(it["completesStep"] for it in st["interactions"]):
                P.append(f"{qid} seq {st['seq']}: no completing interaction")
        # scene map re-derived from the Lua: IsAcceptEvent listener order == OnScene unit order
        order = []
        for s in lua["hooks"]["IsAcceptEvent"]["steps"]:
            if s.get("args") != [True]:
                continue
            c = s.get("condition") or ""
            sq = re.findall(r"GetQuestSequence\(p0:GetQuestId\(\)\) == (SEQ_\w+)", c)[-1]
            ac = re.findall(r"(?<!not \()p3 == (ACTOR\d+)", c)[-1]
            if (sq, ac) not in order:
                order.append((sq, ac))
        sc = {s["scene"]: s for s in lua["scenes"]}
        nums = sorted(sc)
        units = [[0, 1]] + [[n] for n in nums[2:]]
        has = lambda n, meth: any(x.get("method") == meth for x in sc[n]["steps"])
        if not (has(0, "QuestOffer") and has(1, "QuestAccepted")) or len(units) != len(order):
            P.append(f"{qid}: Lua no longer gives an order-exact alignment")
        else:
            got = [(mm["sequence"], mm["actor"]["define"], [x["scene"] for x in mm["scenes"]]) for mm in m["interactions"]]
            exp = [(255 if sq == "SEQ_FINISH" else int(sq[4:]), ac, u) for (sq, ac), u in zip(order, units)]
            if got != exp:
                P.append(f"{qid}: scene map interactions differ from the IsAcceptEvent alignment")
            for mm in m["interactions"]:
                if lua["defines"][mm["actor"]["define"]]["value"] != mm["actor"]["id"]:
                    P.append(f"{qid}: define {mm['actor']['define']} value differs")
                for x in mm["scenes"]:
                    if x["reward"] != has(x["scene"], "QuestReward") or x["offer"] != has(x["scene"], "QuestOffer"):
                        P.append(f"{qid}: scene {x['scene']} offer/reward flags wrong")
                    if x["handsOverItems"] or has(x["scene"], "NpcTrade") or has(x["scene"], "PlayCutScene"):
                        P.append(f"{qid}: scene {x['scene']} needs an unclaimed capability")
            rew = [mm for mm in m["interactions"] if any(x["reward"] for x in mm["scenes"])]
            if len(rew) != 1 or rew[0]["actor"]["id"] != e["receiver"]["enpcBaseId"] or rew[0]["sequence"] != 255:
                P.append(f"{qid}: reward scene not bound to the receiver at SEQ_FINISH")
            for st in e["steps"]:
                for it in st["interactions"]:
                    mm = next((x for x in m["interactions"] if x["sequence"] == st["seq"] and x["actor"]["id"] == it["actorId"]), None)
                    if mm is None or mm["headScene"] != it["headScene"] or mm["completesStep"] != it["completesStep"]:
                        P.append(f"{qid} seq {st['seq']}: entry interaction {it['actorId']} differs from the scene map")
            if m["e27"]["speakerContradictions"]:
                P.append(f"{qid}: speaker contradictions {m['e27']['speakerContradictions']}")
    # 7. inertness: nothing in the code names the folder
    for base in ("src", "work/original-client-run"):
        for dp, dn, fn in os.walk(ctx["root"] / base):
            dn[:] = [d for d in dn if d not in ("bin", "obj", "game", "__pycache__", "node_modules")]
            for f in fn:
                if f.endswith((".cs", ".py")):
                    try:
                        if "e27-x-hw-1" in Path(dp, f).read_text(encoding="utf-8", errors="ignore"):
                            P.append(f"reader of the lane folder: {Path(dp, f)}")
                    except OSError:
                        pass
    # 8. merged
    if merged:
        for qid in REGISTERED:
            pe = next((x for x in ctx["playable"]["quests"] if x["questId"] == qid), None)
            le = {k: v for k, v in ctx["entries"][qid].items() if k not in ("e27", "order")}
            if pe is None or {k: v for k, v in pe.items() if k not in ("e27", "order")} != le:
                P.append(f"{qid}: playable.json entry missing or different from the lane file")
            sp = ctx["root"] / f"data/original-client/quests/scenes/{qid}.json"
            if not sp.exists() or jl(sp) != ctx["maps"][qid]:
                P.append(f"{qid}: quests/scenes/{qid}.json missing or different from the lane map")
    return P


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    root = Path(args[0]) if args else HERE.parents[3]
    ctx = load(root)
    P = check(ctx, merged="--merged" in argv)
    for p in P:
        print("PROBLEM", p)
    inv = ctx["inventory"]["quests"]
    print("x-hw-1: %d quests, %d registered, %d open, %d problems" % (len(inv), len(ctx["register"]["quests"]), len(ctx["register"]["notRegistered"]), len(P)))
    return 1 if P else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
