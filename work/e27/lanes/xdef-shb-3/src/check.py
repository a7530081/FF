"""Read-only checker for data/original-client/quests/e28-xdef-shb-3 (E28 lane xdef-shb-3: Shadowbringers main story slice 3 of 4, 39 definitions).

Usage (venv python, from anywhere):
    python -I -B -X utf8 <lane dir>/check.py [repo root] [--npcs <root>] [--exd <named_tables/exd>]
  repo root  default = the repo the lane folder sits in (data/original-client/quests/e28-xdef-shb-3 -> parents[3]); pass it when the folder is checked in scratch
  --npcs     extra root holding data/original-client/npcs/*.json that wins over the repo's (the blk-npcs-ew then blk-npcs-shb patches applied in scratch); env E28_NPCS
  --exd      TC sheet folder; env E28_EXD / E27_EXD; default D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd
Exit 0 = no problem. Writes nothing. Independent of the builder: re-reads Quest, ENpcResident, BNpcName, Level (installed TC sheets, tools/story/_msq_schema.py),
data/story quest records and decoded scripts, the NPC tables, served-index.json and the served capability sets.
"""
import json, math, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXPANSION = "漆黑反叛者"
SLICE = 3
QUEST_SCHEMA = "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"
ENPC_SCHEMA = "tools/engine_route/town_schemas/ENpcResident.yml"
LEVEL_SCHEMA = "tools/engine_route/town_schemas/Level.yml"
CAP_TOKENS = {"cutscene", "guild-join", "hand-over", "scene-zone-move", "eobj-interact", "event-enemies", "emote", "quest-battle", "instance-duty", "attune", "use-action"}
OPEN_KINDS = {"scene-pin-open", "kill-name-open", "kill-target-open", "npc-not-placed", "hand-over-item", "eobj-not-placed", "emote-binding-open"}
GATE_KINDS = {"territory-not-served", "quest-battle-data", "area-step-trigger"}
STEP_KINDS = {"talk", "interact-eobj", "kill", "zone-arrival", "emote", "duty-result"}
PINNED = {"structure", "join", "order-exact", "reference"}
NAME_STATUS = {"bound-text-macro", "pair-unique-community", "todo-name-only", "candidate-unique-text-name", "ambiguous", "unresolved"}


def jl(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def read_int(b, i):
    m = b[i]
    if m < 0xD0:
        return m - 1, i + 1
    if m >= 0xF0:
        fl = (m + 1) & 0xF
        i += 1
        v = 0
        for bit, sh in ((8, 24), (4, 16), (2, 8), (1, 0)):
            if fl & bit:
                v |= b[i] << sh
                i += 1
        return v, i
    raise ValueError("int marker")


def macros(raw_hex):
    if not raw_hex:
        return []
    b = bytes.fromhex(raw_hex)
    out, i = [], 0
    while i < len(b):
        if b[i] != 0x02:
            i += 1
            continue
        try:
            typ = b[i + 1]
            ln, j = read_int(b, i + 2)
            payload = b[j:j + ln]
            if b[j + ln] != 0x03:
                i += 1
                continue
            if typ == 0x28 and payload and payload[0] == 0xFF:
                sl, k = read_int(payload, 1)
                name = payload[k:k + sl].decode("ascii", "replace")
                k += sl
                vals = []
                while k < len(payload):
                    v, k = read_int(payload, k)
                    vals.append(v)
                out.append((name, vals))
            i = j + ln + 1
        except Exception:  # noqa: BLE001
            i += 1
    return out


def seqnum(d):
    return 255 if d == "SEQ_FINISH" else int(d.split("_")[1])


def accept_listeners(lua):
    out = []
    for st in lua["hooks"].get("IsAcceptEvent", {}).get("steps", []):
        if st.get("args") != [True]:
            continue
        parts = [p.strip() for p in (st.get("condition") or "").split(" and ")]
        pos = [p for p in parts if not p.startswith("not")]
        sq = [m.group(1) for p in pos for m in [re.fullmatch(r"p1:GetQuestSequence\(p0:GetQuestId\(\)\) == (SEQ_\w+)", p)] if m]
        ac = [m.group(1) for p in pos for m in [re.fullmatch(r"p3 == (\w+)", p)] if m]
        if sq and ac and (sq[-1], ac[-1]) not in out:
            out.append((sq[-1], ac[-1]))
    return out


def isaccept_pairing(lua):
    """{(seq, actorDefine): [scene numbers]} when listener count == OnScene unit count (offer+accepted merged), else None."""
    lst = accept_listeners(lua)
    scs = sorted(lua["scenes"], key=lambda s: s["scene"])
    nums = [s["scene"] for s in scs]

    def has(sc, meth):
        return any(x.get("method") == meth for x in sc.get("steps", []))
    if not lst or nums != list(range(len(nums))) or not has(scs[0], "QuestOffer"):
        return None
    units, rest = [[0]], nums[1:]
    if rest and has(scs[1], "QuestAccepted"):
        units[0].append(1)
        rest = rest[1:]
    units += [[n] for n in rest]
    if len(units) != len(lst):
        return None
    return {(seqnum(a), b): u for (a, b), u in zip(lst, units)}


def order_consistent(d, lua):
    lst = accept_listeners(lua)
    if not lst:
        return None
    idx = {(seqnum(a), b): n for n, (a, b) in enumerate(lst)}
    keyed = sorted((i["headScene"], idx[(s["seq"], i["actorDefine"])]) for s in d["steps"] for i in s["interactions"]
                   if i["trigger"] != "talk-issuer" and (s["seq"], i["actorDefine"]) in idx)
    last = -1
    for _, ix in keyed:
        if ix < last:
            return False
        last = max(last, ix)
    return True


def load(root, lane=HERE, npcs=None, exd=None):
    root = Path(root)
    exd = Path(exd or os.environ.get("E28_EXD") or os.environ.get("E27_EXD") or "D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
    ctx = dict(root=root, lane=Path(lane), npcsRoot=Path(npcs) if npcs else None)
    ctx["register"] = jl(ctx["lane"] / "register.json")
    ids = ctx["register"]["slice"]["ids"]
    ctx["defs"] = {q: jl(ctx["lane"] / f"{q}.json") for q in ids if (ctx["lane"] / f"{q}.json").exists()}
    ctx["maps"] = {q: jl(ctx["lane"] / "scenes" / f"{q}.json") for q in ids if (ctx["lane"] / "scenes" / f"{q}.json").exists()}
    ctx["chain"] = jl(root / "data/story/msq/chain.json")
    ctx["served"] = jl(root / "data/territories/served-index.json")["territories"]
    ef = (root / "work/original-client-run/event_flow.py").read_text(encoding="utf-8")
    ctx["frontCaps"] = set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES = \{([^}]*)\}", ef, re.M).group(1))) - {"quest-var-sync"}
    cs = (root / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
    ctx["rulesCaps"] = set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1))) - {"quest-var-sync"}
    sys.path.insert(0, str(root / "tools/story"))
    import _msq_schema as S
    ctx["quest"] = S.read(exd, "Quest", root / QUEST_SCHEMA, rows=set(ids))
    actors, levels, bnames = set(), set(), set()
    for d in ctx["defs"].values():
        for r in [d["issuer"], d["receiver"]] + [n for s in d["steps"] for n in s["targetEnpc"]] + d["sceneActors"]:
            if not 2000000 <= r["enpcBaseId"] < 3000000:
                actors.add(r["enpcBaseId"])
            if r.get("levelRow"):
                levels.add(r["levelRow"])
        for s in d["steps"]:
            for e in s["targetEobj"]:
                for lr in e["levelRows"]:
                    levels.add(lr["levelRow"])
            for k in s["kills"]:
                for n in k["names"]:
                    bnames.add(n["bnpcNameId"])
                for lr in k["placement"]["levelRows"]:
                    levels.add(lr["levelRow"])
    ctx["enpc"] = S.read(exd, "ENpcResident", root / ENPC_SCHEMA, rows=actors)
    ctx["level"] = S.read(exd, "Level", root / LEVEL_SCHEMA, rows=levels)
    ctx["bnpc"] = S.read(exd, "BNpcName", None, rows=bnames, want={"Column0"})
    eobjs = {e["eobjId"] for d in ctx["defs"].values() for s in d["steps"] for e in s["targetEobj"]} | {d["receiver"]["enpcBaseId"] for d in ctx["defs"].values() if d["receiver"].get("kind") == "EObj"}
    ctx["eobjname"] = S.read(exd, "EObjName", None, rows=eobjs, want={"Column0"})
    ctx["emote"] = S.read(exd, "Emote", None, want={"Column0"})
    ctx["lua"] = {q: jl(root / f"data/story/scenes/{q}.json") for q in ctx["defs"]}
    ctx["text"] = {q: jl(root / f"data/story/quests/quests/{q}.json")["text"] for q in ctx["defs"]}
    ctx["pairs"] = {e["Base"]: e["Names"] for e in jl(root / "work/world-evidence-pack/v2/research_missing_rules/aggro/sources/xivstats/website/static/data/BnpcPairsSimple.json")}
    ctx["tables"] = {}
    return ctx


def npc_table(ctx, t):
    if t not in ctx["tables"]:
        for base in (ctx["npcsRoot"], ctx["root"]):
            if base is None:
                continue
            p = Path(base) / f"data/original-client/npcs/{t}.json"
            if p.exists():
                ctx["tables"][t] = jl(p)
                break
        else:
            ctx["tables"][t] = None
    return ctx["tables"][t]


def presence_ok(ctx, qid, base, terr, level):
    tb = npc_table(ctx, terr)
    if tb is None:
        return False
    for n in tb["npcs"]:
        if n["enpcBaseId"] == base and (level is None or n.get("instanceId") == level):
            if n["spawn"]["policy"] == "standing" or qid in n["spawn"].get("questIds", []):
                return True
    return False


def served_ids(ctx):
    return {e["territoryId"] for e in ctx["served"].values() if isinstance(e.get("served"), str)}


def check(ctx):
    P = []
    reg = ctx["register"]
    hw = [q for q in ctx["chain"]["quests"] if q["expansion"] == EXPANSION]
    ids = [q["id"] for q in hw]
    sz = reg["slice"]["sizes"]
    if len(ids) != sum(sz) or sz != [40, 39, 39, 39]:
        P.append(f"slice sizes {sz} vs {len(ids)} quests")
    a0 = sum(sz[:SLICE - 1])
    want = ids[a0:a0 + sz[SLICE - 1]]
    if reg["slice"]["ids"] != want:
        P.append("slice ids differ from chain.json order")
    if reg["slice"]["nextSliceFirst"] != ids[a0 + sz[SLICE - 1]]:
        P.append("nextSliceFirst wrong")
    if want[0] != 69157 or want[-1] != 69298 or len(want) != 39:
        P.append("slice 3 must be 69157 .. 69298 (39 quests)")
    if {67150, 67181, 68498} & set(ids):
        P.append("67150 / 67181 / 68498 are not Shadowbringers quests")
    pos = {i: n for n, i in enumerate(ids)}
    if ctx["frontCaps"] != ctx["rulesCaps"]:
        P.append("front and rules capability sets differ")
    if set(reg["servedCapabilities"]) != ctx["frontCaps"]:
        P.append("register servedCapabilities differ from event_flow.SUPPORTED_CAPABILITIES")
    srv = served_ids(ctx)
    # every id defined, once
    if sorted(ctx["defs"]) != sorted(want):
        P.append(f"definitions {sorted(set(want) - set(ctx['defs']))} missing")
    if sorted(ctx["maps"]) != sorted(want):
        P.append("scene maps missing for " + str(sorted(set(want) - set(ctx["maps"]))))
    if [q["id"] for q in reg["quests"]] != want:
        P.append("register quests list differs from slice order")
    for qid in want:
        d = ctx["defs"].get(qid)
        if d is None:
            continue
        row = ctx["quest"].get(qid)
        tag = f"{qid}:"
        if row is None:
            P.append(f"{tag} no Quest row")
            continue
        # --- sheet facts
        if d["questId"] != qid or d["name"] != row["Name"]:
            P.append(f"{tag} name {d['name']!r} != Quest sheet {row['Name']!r}")
        if d["level"] != row["ClassJobLevel[0]"] or d["requirements"]["classJobLevel"] != row["ClassJobLevel[0]"]:
            P.append(f"{tag} level {d['level']} != sheet {row['ClassJobLevel[0]']}")
        prev = [row[f"PreviousQuest[{k}]"] for k in range(3) if row[f"PreviousQuest[{k}]"]]
        if d["requirements"]["previous"] != prev:
            P.append(f"{tag} previous {d['requirements']['previous']} != sheet {prev}")
        for p in prev:
            if p in pos and pos[p] >= pos[qid]:
                P.append(f"{tag} previous {p} not earlier in the chain")
        if row["Expansion"] != 3:
            P.append(f"{tag} Expansion {row['Expansion']} != 3")
        if d["issuer"]["enpcBaseId"] != row["IssuerStart"] or d["receiver"]["enpcBaseId"] != row["TargetEnd"]:
            P.append(f"{tag} issuer/receiver id differ from Quest sheet")
        if d["chain"]["position"] != pos[qid] + 1:
            P.append(f"{tag} chain position {d['chain']['position']} wrong")
        # --- NPC names verbatim, Level rows
        refs = [("issuer", d["issuer"]), ("receiver", d["receiver"])] + [(f"seq {s['seq']} target", n) for s in d["steps"] for n in s["targetEnpc"]] \
            + [("sceneActor", n) for n in d["sceneActors"]]
        for label, r in refs:
            e = ctx["enpc"].get(r["enpcBaseId"])
            if r.get("kind") == "EObj" or 2000000 <= r["enpcBaseId"] < 3000000:
                eo = ctx["eobjname"].get(r["enpcBaseId"])
                e = {"Singular": eo["Column0"]} if eo else None
            if e is None or (r["name"] or "") != e["Singular"]:
                P.append(f"{tag} {label} {r['enpcBaseId']} name {r['name']!r} != ENpcResident {e and e['Singular']!r}")
            lv = r.get("levelRow")
            if lv:
                L = ctx["level"].get(lv)
                if L is None:
                    P.append(f"{tag} {label}: Level row {lv} not in the sheet")
                else:
                    if L["Territory"] != r["territoryId"]:
                        P.append(f"{tag} {label}: Level row {lv} territory {L['Territory']} != {r['territoryId']}")
                    if r.get("position") and max(abs(a - b) for a, b in zip([L["X"], L["Y"], L["Z"]], r["position"])) > 0.01:
                        P.append(f"{tag} {label}: position differs from Level row {lv}")
            # NPC table claim
            nt = r.get("npcTable")
            if nt is not None and r.get("territoryId") and r.get("kind") != "EObj":
                real = presence_ok(ctx, qid, r["enpcBaseId"], r["territoryId"], lv)
                if (nt["status"] == "ok") != real:
                    P.append(f"{tag} {label} {r['enpcBaseId']}: npcTable status {nt['status']} but re-derived presence {real}")
        # the last (255) step must have a report target = receiver
        last = d["steps"][-1]
        if last["seq"] != 255 or not any(n["enpcBaseId"] == d["receiver"]["enpcBaseId"] for n in last["targetEnpc"]) and not last["targetEobj"]:
            P.append(f"{tag} last step is not the report to the receiver")
        if d["steps"][0]["seq"] != 0 or not d["steps"][0]["targetEnpc"] or d["steps"][0]["targetEnpc"][0]["enpcBaseId"] != d["issuer"]["enpcBaseId"]:
            P.append(f"{tag} first step is not the accept at the issuer")
        # --- kill targets bound to BNpcName
        for s in d["steps"]:
            for k in s["kills"]:
                if k["nameStatus"] not in NAME_STATUS:
                    P.append(f"{tag} kill base {k['bnpcBaseId']}: nameStatus {k['nameStatus']}")
                for n in k["names"]:
                    e = ctx["bnpc"].get(n["bnpcNameId"])
                    if e is None or e["Column0"] != n["name"]:
                        P.append(f"{tag} kill base {k['bnpcBaseId']}: BNpcName {n['bnpcNameId']} {n['name']!r} != sheet {e and e['Column0']!r}")
                if k["nameStatus"] == "bound-text-macro":
                    if len(k["names"]) != 1:
                        P.append(f"{tag} kill base {k['bnpcBaseId']}: bound but {len(k['names'])} names")
                    else:
                        key = "TODO_%02d" % k["todoIndex"]
                        t = next((x for x in ctx["text"][qid]["todo"] if x["key"] == key), None)
                        ids_ = [v[0] for nm, v in macros((t or {}).get("rawHex")) if nm == "BNpcName" and v]
                        if k["names"][0]["bnpcNameId"] not in ids_:
                            P.append(f"{tag} kill base {k['bnpcBaseId']}: BNpcName {k['names'][0]['bnpcNameId']} is not a BNpcName macro of {key} ({ids_})")
                        for c in k.get("listenerConditionValues", []):
                            if c != k["names"][0]["bnpcNameId"]:
                                P.append(f"{tag} kill base {k['bnpcBaseId']}: listener ConditionValue {c} != BNpcName id")
                elif k["nameStatus"] == "pair-unique-community":
                    pr = ctx["pairs"].get(k["bnpcBaseId"])
                    if len(k["names"]) != 1 or pr != [k["names"][0]["bnpcNameId"]]:
                        P.append(f"{tag} kill base {k['bnpcBaseId']}: community pair list {pr} does not give exactly the bound BNpcName")
                else:
                    if not any(o["kind"] == "kill-name-open" and o.get("bnpcBaseId") == k["bnpcBaseId"] for o in d["definition"]["open"]):
                        P.append(f"{tag} kill base {k['bnpcBaseId']}: unbound without an open item")
                for lr in k["placement"]["levelRows"]:
                    L = ctx["level"].get(lr["levelRow"])
                    if L is None or L["Type"] != 9 or L["Object"] != k["bnpcBaseId"]:
                        P.append(f"{tag} kill base {k['bnpcBaseId']}: Level row {lr['levelRow']} is not a type 9 row with this base")
                    i_ = lr["listenerRow"]
                    if row.get(f"QuestListenerParams[{i_}].Listener") != k["bnpcBaseId"] or row.get(f"QuestListenerParams[{i_}].ConditionType") != 3 \
                            or row.get(f"QuestListenerParams[{i_}].ConditionValue") != lr["levelRow"] or row.get(f"QuestListenerParams[{i_}].ActorSpawnSeq") != s["seq"]:
                        P.append(f"{tag} seq {s['seq']} kill base {k['bnpcBaseId']}: Level row {lr['levelRow']} is not a listener row of this step (Quest sheet row {i_})")
                for i_ in k["listenerRows"]:
                    if row.get(f"QuestListenerParams[{i_}].Listener") != k["bnpcBaseId"] or row.get(f"QuestListenerParams[{i_}].ActorSpawnSeq") != s["seq"]:
                        P.append(f"{tag} seq {s['seq']} kill base {k['bnpcBaseId']}: listener row {i_} is not of this base/step")
        # --- scenes
        lua = ctx["lua"][qid]
        have = {s["scene"] for s in lua["scenes"]}
        m = ctx["maps"].get(qid)
        pinned_use = {}
        for s in d["steps"]:
            for i in s["interactions"]:
                for sc in i["scenes"]:
                    if sc not in have:
                        P.append(f"{tag} seq {s['seq']}: scene {sc} not in the decoded script")
                if i["confidence"] not in PINNED and i["confidence"] != "order-dp":
                    P.append(f"{tag} seq {s['seq']}: confidence {i['confidence']}")
                if i["pinned"] != (i["confidence"] in PINNED or bool(i.get("isAcceptPin"))):
                    P.append(f"{tag} seq {s['seq']} scene {i['headScene']}: pinned flag disagrees with confidence {i['confidence']} / isAcceptPin")
                if i.get("isAcceptPin"):
                    pairing = isaccept_pairing(lua)
                    oc = order_consistent(d, lua)
                    if i["confidence"] != "order-dp" or pairing is None or oc is False or pairing.get((s["seq"], i["actorDefine"])) != i["scenes"][:len(pairing.get((s["seq"], i["actorDefine"])) or [])] \
                            or pairing[(s["seq"], i["actorDefine"])][0] != i["headScene"]:
                        P.append(f"{tag} seq {s['seq']} scene {i['headScene']}: isAcceptPin not reproduced by the IsAcceptEvent exact pairing")
                    for sc_n in i["scenes"]:
                        for st in next((x for x in lua["scenes"] if x["scene"] == sc_n), {}).get("steps", []):
                            if st.get("method") == "Talk" and st.get("actor") == "target" and st.get("speaker") and i["actorName"] and st["speaker"] != i["actorName"]:
                                P.append(f"{tag} seq {s['seq']} scene {sc_n}: isAcceptPin contradicted by speaker {st['speaker']!r} != {i['actorName']!r}")
                if i["pinned"]:
                    for sc in i["scenes"]:
                        if sc in pinned_use:
                            P.append(f"{tag} scene {sc} pinned twice (seq {pinned_use[sc]} and {s['seq']})")
                        pinned_use[sc] = s["seq"]
                if i["confidence"] == "order-dp" and i["completesStep"] and not i["pinned"] and not any(o["kind"] == "scene-pin-open" and o.get("candidateScenes") == i["scenes"] for o in d["definition"]["open"]):
                    P.append(f"{tag} seq {s['seq']}: order-dp completing interaction without an open item")
        # every talk / eobj step has a pinned interaction of its target or an open scene-pin item
        for s in d["steps"]:
            if s["seq"] != 0 and set(s["kinds"]) & {"talk", "interact-eobj"}:
                need = {n["enpcBaseId"] for n in s["targetEnpc"]} | {e["eobjId"] for e in s["targetEobj"]}
                if not any(i["pinned"] and i["actorId"] in need for i in s["interactions"]) and not any(o["kind"] == "scene-pin-open" and o.get("sequence") == s["seq"] for o in d["definition"]["open"]):
                    P.append(f"{tag} seq {s['seq']}: no pinned interaction for the target and no scene-pin-open item")
        # event objects: name from EObjName; table claim re-derived; open item when not at its instance
        for s in d["steps"]:
            for e in s["targetEobj"]:
                en = ctx["eobjname"].get(e["eobjId"])
                if en is None or en["Column0"] != e["name"]:
                    P.append(f"{tag} seq {s['seq']}: EObj {e['eobjId']} name {e['name']!r} != EObjName {en and en['Column0']!r}")
                trows = [r for r in (npc_table(ctx, e["levelRows"][0]["territoryId"]) or {}).get("eobjs", []) if r.get("eobjBaseId") == e["eobjId"]] if e["levelRows"] else []
                lids = {lr["levelRow"] for lr in e["levelRows"]}
                real = "ok" if any(r.get("instanceId") in lids for r in trows) else None
                if real is None and len(trows) == 1 and trows[0].get("position") and trows[0].get("layer") == "QST_" + d["nativeId"].split("_")[0]:
                    for lr in e["levelRows"]:
                        L = ctx["level"].get(lr["levelRow"])
                        if L and L["Type"] == 51 and L["Radius"] and math.dist(trows[0]["position"], (L["X"], L["Y"], L["Z"])) <= L["Radius"]:
                            real = "ok-area-contained"
                            break
                got = [pr["status"] for pr in e["npcTable"]]
                claimed_ok = bool(got) and all(x in ("ok", "ok-area-contained") for x in got)
                real_ok = real is not None
                if real_ok != claimed_ok or (real_ok and got and got[0] != real):
                    P.append(f"{tag} seq {s['seq']}: EObj {e['eobjId']} table claim {got} but re-derived {real}")
                if not got and e["levelRows"]:
                    P.append(f"{tag} seq {s['seq']}: EObj {e['eobjId']} has Level rows but no table claim")
                if not claimed_ok and not any(o["kind"] == "eobj-not-placed" and o.get("eobjId") == e["eobjId"] for o in d["definition"]["open"]):
                    P.append(f"{tag} seq {s['seq']}: EObj {e['eobjId']} not placed without an open item")
            for em in s["emotes"]:
                rows = sorted(k for k, v in ctx["emote"].items() if v["Column0"] == em["name"]) if em["name"] else []
                if rows != em["emoteRows"]:
                    P.append(f"{tag} seq {s['seq']}: emote {em['name']!r} rows {em['emoteRows']} != Emote sheet {rows}")
                if (len(rows) == 1) != (em["status"] == "bound"):
                    P.append(f"{tag} seq {s['seq']}: emote status {em['status']}")
                if em["status"] != "bound" and not any(o["kind"] == "emote-binding-open" for o in d["definition"]["open"]):
                    P.append(f"{tag} seq {s['seq']}: unbound emote without an open item")
        if m is not None:
            mi = sorted((x["sequence"], x["headScene"], tuple(sc["scene"] for sc in x["scenes"]), x["confidence"]) for x in m["interactions"])
            di = sorted((s["seq"], i["headScene"], tuple(i["scenes"]), i["confidence"]) for s in d["steps"] for i in s["interactions"])
            if mi != di:
                P.append(f"{tag} definition interactions differ from scenes/{qid}.json")
            if m.get("questId") != qid or m.get("schema") != "original-client-quest-scenes/1":
                P.append(f"{tag} scene map header wrong")
            for x in m["interactions"]:
                for sc in x["scenes"]:
                    if sc["scene"] not in have:
                        P.append(f"{tag} scene map scene {sc['scene']} not in the decoded script")
        # --- steps vs sheet sequences
        seqs = sorted({row_s for row_s in (t["completesSeq"] for t in jl(ctx["root"] / f"data/story/quests/quests/{qid}.json")["objectives"]["todos"])} | {0}, key=lambda v: (v == 255, v))
        if [s["seq"] for s in d["steps"]] != seqs:
            P.append(f"{tag} step sequences {[s['seq'] for s in d['steps']]} != sheet {seqs}")
        # --- capabilities
        caps = set(d["capabilities"])
        if not caps <= CAP_TOKENS:
            P.append(f"{tag} unknown capability tokens {sorted(caps - CAP_TOKENS)}")
        if sorted(d["closedCapabilities"]) != sorted(caps - ctx["frontCaps"]):
            P.append(f"{tag} closedCapabilities wrong")
        kinds = {k for s in d["steps"] for k in s["kinds"]}
        for s in d["steps"]:
            for k_ in s["kinds"]:
                if k_ not in STEP_KINDS:
                    P.append(f"{tag} seq {s['seq']}: unmapped step kind {k_!r}")
        if any("duty-result" in s["kinds"] for s in d["steps"]) and not (d["instances"]["instanceContent"] or d["instances"]["questBattles"]):
            P.append(f"{tag} duty-result step without an instance content / quest battle")
        if "interact-eobj" in kinds and "eobj-interact" not in caps:
            P.append(f"{tag} eobj step without eobj-interact")
        if "kill" in kinds and "event-enemies" not in caps:
            P.append(f"{tag} kill step without event-enemies")
        if d["instances"]["questBattles"] and "quest-battle" not in caps:
            P.append(f"{tag} quest battle without capability")
        for b in d["instances"]["questBattles"]:
            if not isinstance(b["questBattleId"], int):
                P.append(f"{tag} quest battle record incomplete")
            if not b["territoryIds"] and not (b.get("sheetRow") is False and any(g["kind"] == "quest-battle-data" and g.get("questBattleId") == b["questBattleId"] for g in d["playGates"]["items"])):
                P.append(f"{tag} quest battle {b['questBattleId']} has no territory and no sheetRow=false + quest-battle-data gate")
        # --- territories / gates
        terr = set(d["territories"]["all"])
        if sorted(d["territories"]["notServed"]) != sorted(t for t in terr if t not in srv):
            P.append(f"{tag} territories.notServed wrong")
        for t in d["territories"]["withoutNpcTable"]:
            if npc_table(ctx, t) is not None:
                P.append(f"{tag} territory {t} listed without an NPC table but one exists")
        for t in terr:
            if npc_table(ctx, t) is None and t not in d["territories"]["withoutNpcTable"]:
                P.append(f"{tag} territory {t} has no NPC table but is not listed")
        # --- open items
        df = d["definition"]
        if df["openCount"] != len(df["open"]) or df["complete"] != (not df["open"]):
            P.append(f"{tag} definition.complete/openCount inconsistent")
        for o in df["open"]:
            if o["kind"] not in OPEN_KINDS or not isinstance(o.get("datum"), str) or len(o["datum"]) < 20:
                P.append(f"{tag} open item without kind/datum: {o.get('kind')}")
        for o in d["playGates"]["items"]:
            if o["kind"] not in GATE_KINDS:
                P.append(f"{tag} gate kind {o['kind']}")
        for s in d["steps"]:
            if s["areaRows"] and not s["targetEobj"] and s["seq"] != 0 and not ({"zone-arrival", "duty-result"} & set(s["kinds"])) and not any(g["kind"] == "area-step-trigger" and g.get("sequence") == s["seq"] for g in d["playGates"]["items"]):
                P.append(f"{tag} seq {s['seq']}: area step without an area-step-trigger gate")
        if d["playGates"]["closedCapabilities"] != d["closedCapabilities"]:
            P.append(f"{tag} playGates.closedCapabilities differ")
        # --- rewards present
        if "rewards" not in d["items"] or d["items"]["rewards"].get("gil") is None:
            P.append(f"{tag} rewards missing")
    # --- register totals
    if reg["totals"]["quests"] != len(want) or reg["totals"]["definitionComplete"] != sum(1 for d in ctx["defs"].values() if d["definition"]["complete"]):
        P.append("register totals wrong")
    if reg["totals"]["openItems"] != sum(d["definition"]["openCount"] for d in ctx["defs"].values()):
        P.append("register openItems total wrong")
    # --- territory rows
    for t in reg["territories"]:
        if (t["served"] is not None) != (t["territoryId"] in srv):
            P.append(f"register territory {t['territoryId']}: served flag wrong")
    return P


def main(argv):
    args = [a for a in argv[1:]]
    npcs = os.environ.get("E28_NPCS")
    exd = None
    if "--npcs" in args:
        i = args.index("--npcs")
        npcs = args[i + 1]
        del args[i:i + 2]
    if "--exd" in args:
        i = args.index("--exd")
        exd = args[i + 1]
        del args[i:i + 2]
    root = Path(args[0]) if args else HERE.parents[3]
    ctx = load(root, HERE, npcs, exd)
    P = check(ctx)
    for p in P:
        print("PROBLEM", p)
    print("e28-xdef-shb-3 check: %d definitions, %d complete, %d open items, %d problems" % (
        len(ctx["defs"]), sum(1 for d in ctx["defs"].values() if d["definition"]["complete"]), sum(d["definition"]["openCount"] for d in ctx["defs"].values()), len(P)))
    return 1 if P else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
