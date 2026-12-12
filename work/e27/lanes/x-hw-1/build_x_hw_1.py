"""E27 lane x-hw-1: Heavensward main story, slice 1 of 4. Read-only builder.

Usage (venv python, -I -B -X utf8):
    build_x_hw_1.py <repo root> <stage dir outside the repo>
Writes under <stage>/data/original-client/quests/e27-x-hw-1/: inventory.json, register.json, 67136.json (playable-entry
shape), scenes/67136.json (scene-map shape) and a copy of check.py / test_check.py from this lane folder (src/).
Reads only: data/story/msq/chain.json, data/story/msq/scene-map.json, data/story/quests/quests/<id>.json,
data/story/scenes/<id>.json, data/territories/served-index.json, data/original-client/npcs/*.json,
data/original-client/spawns/*.json, data/original-client/travel/territories.json, data/original-client/quests/playable.json,
work/original-client-run/event_flow.py (SUPPORTED_CAPABILITIES) and src/Reimagined.Runs/ClientQuests.cs (FrontServedCapabilities).
Nothing in the repo is written.
"""
import json, re, sys, shutil
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
STAGE = Path(sys.argv[2]).resolve()
LANE = Path(__file__).resolve().parent
REL = "data/original-client/quests/e27-x-hw-1"
OUT = STAGE / REL
if str(OUT).lower().startswith(str(ROOT).lower()):
    sys.exit("stage dir must be outside the repo")
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "scenes").mkdir(exist_ok=True)
EXPANSION = "蒼天伊修加爾德"
SIZES = [35, 35, 34, 34]
SLICE = 1


def J(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


def W(name, obj):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- order and slice
chain = J("data/story/msq/chain.json")
hw = [q for q in chain["quests"] if q["expansion"] == EXPANSION]
assert len(hw) == sum(SIZES) == 138, len(hw)
ids = [q["id"] for q in hw]
pos = {i: n for n, i in enumerate(ids)}
for q in hw:                                     # topological: every in-expansion previous quest comes earlier
    for p in q["prev"]:
        if p in pos:
            assert pos[p] < pos[q["id"]], (p, q["id"])
start = sum(SIZES[:SLICE - 1])
slice_ids = ids[start:start + SIZES[SLICE - 1]]
next_id = ids[start + SIZES[SLICE - 1]]

# ---------------------------------------------------------------- served surface (MEASURED from files)
ef = (ROOT / "work/original-client-run/event_flow.py").read_text(encoding="utf-8")
front_caps = set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES = \{([^}]*)\}", ef, re.M).group(1)))
cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
rules_caps = set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1)))
assert front_caps == rules_caps, (front_caps, rules_caps)
SERVED_CAPS = sorted(front_caps)
si = J("data/territories/served-index.json")["territories"]
served_map = {e["territoryId"]: (bg, e["served"]) for bg, e in si.items() if isinstance(e.get("served"), str)}
npc_files = {int(p.stem) for p in (ROOT / "data/original-client/npcs").glob("*.json") if p.stem.isdigit()}
spawn_files = {int(p.stem) for p in (ROOT / "data/original-client/spawns").glob("*.json") if p.stem.isdigit()}
sys.path.insert(0, str(ROOT / "tools/story"))
import _msq_schema as S  # noqa: E402  (sheet reader; read-only)
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
_tt = S.read(EXD, "TerritoryType", ROOT / "state/test-work/story-schemas/TerritoryType.yml")
_pn = S.read(EXD, "PlaceName", None, rows={v["PlaceName"] for v in _tt.values()})


def _pname(pid):
    return next((v for k, v in _pn.get(pid, {}).items() if isinstance(v, str) and not k.endswith("RawHex")), None)


travel = {t: dict(name=_pname(v["PlaceName"]), bgCode=v["Name"], intendedUse=v["TerritoryIntendedUse"]) for t, v in _tt.items()}   # client-sheet
playable = {q["questId"]: q for q in J("data/original-client/quests/playable.json")["quests"]}
story_map = J("data/story/msq/scene-map.json")["quests"]
_tables = {}


def npc_table(t):
    if t not in _tables:
        p = ROOT / f"data/original-client/npcs/{t}.json"
        _tables[t] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    return _tables[t]


def placed(qid, base, terr, level):
    """NPC presence on the front: npcs/<terr>.json has the base at that Level row and spawns it for this quest."""
    tb = npc_table(terr) if terr else None
    if tb is None:
        return "no-npc-file"
    for n in tb["npcs"]:
        if n["enpcBaseId"] == base and (level is None or n.get("instanceId") == level):
            pol = n["spawn"]["policy"]
            if pol == "standing" or qid in n["spawn"].get("questIds", []):
                return "ok"
            return "placed-not-gated-for-quest"
    return "not-in-npc-file"


# ---------------------------------------------------------------- per quest
CONTENT_RESULT = 5020000   # pseudo listener 'content/battle result' (data/story/quests todos)
ENEMY_GROUP = 5000000


def step_kinds(todo):
    ks = set()
    for a in todo["targets"]:
        k = a["kind"]
        if k == "ENpcResident":
            ks.add("talk")
        elif k == "EObj":
            ks.add("interact-eobj")
        elif k == "BNpcBase":
            ks.add("kill")
        elif k == "special" and a["id"] == CONTENT_RESULT:
            ks.add("zone-arrival")
        elif k == "special" and a["id"] == ENEMY_GROUP:
            ks.add("kill")
        else:
            ks.add("other:" + k)
    if "情感動作" in todo["text"]:
        ks.add("emote")
    return ks


def scene_has(sc, method):
    return any(s.get("method") == method for s in sc.get("steps", []))


def accept_event_order(lua):
    """(seq define, actor define) pairs in IsAcceptEvent order whose branch returns true (client-lua-static)."""
    out = []
    for s in lua["hooks"].get("IsAcceptEvent", {}).get("steps", []):
        c = s.get("condition") or ""
        if s.get("args") != [True]:
            continue
        seqs = re.findall(r"GetQuestSequence\(p0:GetQuestId\(\)\) == (SEQ_\w+)", c)
        acts = re.findall(r"(?<!not \()p3 == ((?:ACTOR|EOBJECT)\d+)", c)
        if not seqs or not acts:
            return None
        pair = (seqs[-1], acts[-1])
        if pair not in out:
            out.append(pair)
    return out


def seq_value(lua, define):
    if define == "SEQ_FINISH":
        return 255
    m = re.fullmatch(r"SEQ_(\d+)", define)
    return int(m.group(1)) if m else None


def align(qid, d, lua):
    """Order-exact alignment of IsAcceptEvent listeners to OnScene handlers (same rule as lane-scenes 'order-exact':
    heads count == slots count). Returns (mapping list, issues)."""
    issues = []
    order = accept_event_order(lua)
    if not order:
        return None, ["IsAcceptEvent listener order not readable"]
    scenes = sorted(lua["scenes"], key=lambda s: s["scene"])
    nums = [s["scene"] for s in scenes]
    if nums != list(range(len(nums))):
        issues.append("scene numbers not contiguous")
    if not scenes or not scene_has(scenes[0], "QuestOffer"):
        return None, ["scene 0 is not the QuestOffer scene"]
    units = [[0]]
    rest = nums[1:]
    if rest and scene_has(scenes[1], "QuestAccepted"):
        units[0].append(1)
        rest = rest[1:]
    units += [[n] for n in rest]
    if len(units) != len(order):
        return None, [f"{len(order)} IsAcceptEvent listeners vs {len(units)} scene units: not order-exact"]
    defs = lua["defines"]
    out = []
    for (sq, ad), unit in zip(order, units):
        a = defs.get(ad, {})
        out.append(dict(seq=seq_value(lua, sq), define=ad, actorId=a.get("value"), actorName=a.get("name"), kind=a.get("kind"), scenes=unit))
    return out, issues


def speaker_checks(lua, mapping, issuer_name, receiver_name):
    """Every resolved speaker of a 'target' Talk must equal the mapped actor name. Keys spoken by the issuer in its accepted
    scene count as that name (structure join). Returns (consistent count, contradictions, neutral list)."""
    byn = {s["scene"]: s for s in lua["scenes"]}
    keyname = {}
    first = mapping[0]
    for n in first["scenes"]:
        for st in byn[n]["steps"]:
            if st.get("method") == "Talk" and st.get("actor") == "target" and st.get("speakerKey") and not st.get("speaker"):
                keyname[st["speakerKey"]] = (issuer_name, "structure: spoken by the issuer in its offer/accepted unit")
    ok, bad, neutral = 0, [], []
    for m in mapping:
        for n in m["scenes"]:
            for st in byn[n]["steps"]:
                if st.get("method") != "Talk" or st.get("actor") != "target":
                    continue
                name = st.get("speaker") or keyname.get(st.get("speakerKey"), (None,))[0]
                if name is None:
                    neutral.append(dict(scene=n, speakerKey=st.get("speakerKey"), actor=m["actorName"]))
                elif name == m["actorName"]:
                    ok += 1
                else:
                    bad.append(dict(scene=n, speaker=name, actor=m["actorName"]))
    return ok, bad, neutral, keyname


inventory = []
terr_use = {}
for n, qid in enumerate(slice_ids, start=start + 1):
    d = J(f"data/story/quests/quests/{qid}.json")
    ch = hw[pos[qid]]
    lua = J(f"data/story/scenes/{qid}.json")
    issuer = d["issuer"]; target = d["target"]
    ip = issuer.get("placement") or {}; tp = target.get("placement") or {}
    actors = [dict(role="issuer", seq=0, id=issuer["id"], name=issuer["name"], territoryId=ip.get("territoryId"), levelRow=ip.get("levelId"))]
    steps = {}
    for t in d["objectives"]["todos"]:
        s = steps.setdefault(t["completesSeq"], dict(seq=t["completesSeq"], kinds=set(), targets=[], todo=[]))
        s["kinds"] |= step_kinds(t)
        s["todo"].append(dict(index=t["index"], text=t["text"], qty=t["qty"]))
        for a in t["targets"]:
            lv = [x for x in t["levelDetails"] if x and x.get("object") == a["id"]]
            rec = dict(kind=a["kind"], id=a["id"], name=a.get("name"))
            if lv:
                rec.update(territoryId=lv[0]["territoryId"], levelRow=lv[0]["levelId"])
            s["targets"].append(rec)
            if a["kind"] == "ENpcResident":
                actors.append(dict(role="report" if t["completesSeq"] == 255 else "target", seq=t["completesSeq"], id=a["id"], name=a.get("name"),
                                   territoryId=rec.get("territoryId"), levelRow=rec.get("levelRow")))
    content = d["content"]
    qbs = [dict(questBattleId=b["questBattleId"], territories=b.get("territoryIds", []), territoryNames=b.get("territoryNames", [])) for b in content["questBattles"]]
    ics = [dict(instanceContentId=i.get("instanceContentId"), cfcId=i.get("cfcId"), name=i.get("name"), territoryId=i.get("territoryId")) for i in content["instanceContent"]]
    trade_scenes = [s["scene"] for s in lua["scenes"] if scene_has(s, "NpcTrade")]
    cut_scenes = [s["scene"] for s in lua["scenes"] if scene_has(s, "PlayCutScene")]
    kinds_all = set().union(*[s["kinds"] for s in steps.values()]) if steps else set()
    caps = set()
    if d["cutscenes"] or cut_scenes:
        caps.add("cutscene")
    if trade_scenes:
        caps.add("hand-over")
    if "interact-eobj" in kinds_all:
        caps.add("eobj-interact")
    if "kill" in kinds_all:
        caps.add("event-enemies")
    if "emote" in kinds_all:
        caps.add("emote")
    if "zone-arrival" in kinds_all:
        caps.add("scene-zone-move")
    if qbs:
        caps.add("quest-battle")
    if ics:
        caps.add("instance-duty")
    closed = sorted(caps - set(SERVED_CAPS))
    terrs = sorted({t["id"] for t in d["territories"]} | {a["territoryId"] for a in actors if a["territoryId"]}
                   | {t for b in qbs for t in b["territories"]} | {i["territoryId"] for i in ics if i["territoryId"]})
    for t in terrs:
        terr_use.setdefault(t, []).append(qid)
    unserved = [t for t in terrs if t not in served_map]
    no_npc = sorted({a["territoryId"] for a in actors if a["territoryId"] and a["territoryId"] not in npc_files})
    presence = []
    for a in actors:
        st = placed(qid, a["id"], a["territoryId"], a["levelRow"]) if a["territoryId"] else "no-level-row"
        a["frontPresence"] = st
        if st != "ok":
            presence.append(f"{a['role']} {a['id']} {a['name']} @ {a['territoryId']}: {st}")
    kill_terr = sorted({x["territoryId"] for s in steps.values() if "kill" in s["kinds"] for x in s["targets"] if x.get("territoryId")})
    no_spawn = [t for t in kill_terr if t not in spawn_files]
    mapping, align_issues = align(qid, d, lua)
    sm = story_map.get(str(qid)) or {}
    blockers, kinds = [], []
    if unserved:
        kinds.append("territory-not-served")
        blockers.append("territory not in data/territories/served-index.json: " + ", ".join(f"{t} {travel.get(t, {}).get('name')}" for t in unserved))
    if no_npc:
        kinds.append("no-npc-data")
        blockers.append("actor territory without data/original-client/npcs/<t>.json (front spawns no NPC, bridge_front.py:818-821): " + ", ".join(f"{t} {travel.get(t, {}).get('name')}" for t in no_npc))
    other_presence = [p for p in presence if not p.endswith("no-npc-file")]
    if other_presence:
        kinds.append("actor-not-placed")
        blockers.append("actor not spawned for this quest by the NPC table: " + "; ".join(other_presence))
    if closed:
        kinds.append("unserved-capability")
        blockers.append("closed capability: " + ", ".join(closed))
    if qbs:
        blockers.append("quest battle: " + ", ".join(f"QB{b['questBattleId']} in {b['territories']}" for b in qbs))
    if ics:
        blockers.append("instance content: " + ", ".join(f"IC{i['instanceContentId']} CFC{i['cfcId']} {i['name']}" for i in ics))
    if no_spawn:
        kinds.append("no-spawn-data")
        blockers.append("kill step in a territory without data/original-client/spawns/<t>.json: " + ", ".join(map(str, no_spawn)))
    if "hand-over" in caps:
        blockers.append("hand-over needs OF_QUEST_ALLOW_HANDOVER=1 and an item source for the step (event item proven from the script): not authored in this lane")
        kinds.append("hand-over-not-authored")
    if mapping is None:
        kinds.append("scene-dispatch-open")
        blockers.append("scene dispatch OPEN: " + "; ".join(align_issues) + f" (story scene-map complete={sm.get('complete')})")
    sp = speaker_checks(lua, mapping, issuer["name"], target["name"]) if mapping else None
    if sp and sp[1]:
        kinds.append("scene-dispatch-contradicted")
        blockers.append("order-exact alignment contradicted by speakers: " + json.dumps(sp[1], ensure_ascii=False))
    row = dict(
        position=n, id=qid, name=d["name"], nativeId=d["nativeId"], level=d["requirements"]["classJobLevel"],
        genre=d["journal"]["genre"], journalCategory=d["journal"]["category"], orderKey=ch["orderKey"],
        previous=[p["id"] for p in d["requirements"]["previousQuests"]], previousJoin=d["requirements"]["previousQuestJoinMeaning"],
        issuer=dict(id=issuer["id"], name=issuer["name"], territoryId=ip.get("territoryId"), levelRow=ip.get("levelId")),
        receiver=dict(id=target["id"], name=target["name"], territoryId=tp.get("territoryId"), levelRow=tp.get("levelId")),
        steps=[dict(seq=s["seq"], kinds=sorted(s["kinds"]), todo=s["todo"],
                    targets=[dict((k, v) for k, v in x.items()) for x in s["targets"] if x["kind"] in ("ENpcResident", "EObj") or x["kind"] == "BNpcBase"])
               for s in sorted(steps.values(), key=lambda s: (s["seq"] == 255, s["seq"]))],
        actors=actors, territories=terrs, unservedTerritories=unserved, territoriesWithoutNpcData=no_npc,
        capabilitiesRequired=sorted(caps), closedCapabilities=closed,
        questBattles=qbs, instances=ics, cutscenes=[dict(id=c["cutsceneId"], path=c["path"]) for c in d["cutscenes"]],
        tradeScenes=trade_scenes, eventItems=[dict(eventItemId=i["eventItemId"], name=i["name"]) for i in d["itemsUsed"]],
        dispatch=dict(rule="order-exact (IsAcceptEvent listener order == OnScene unit order)" if mapping else None,
                      issues=align_issues, storySceneMapComplete=sm.get("complete"),
                      speakerConsistent=sp[0] if sp else None, speakerNeutral=len(sp[2]) if sp else None),
        inPlayable=qid in playable, blockerKinds=sorted(set(kinds)), blockers=blockers,
        evidence=dict(name="client-sheet (data/story/quests; re-read from Quest sheet by check.py)", order="client-sheet ScenarioTree order key (chain.json)",
                      capabilities="INFERRED from todo target kinds + Lua calls", presence="MEASURED data/original-client/npcs tables"))
    row["_mapping"] = mapping
    row["_speakers"] = sp
    inventory.append(row)

# ---------------------------------------------------------------- registration: only quests with no blocker
REG = [r for r in inventory if not r["blockers"]]
assert [r["id"] for r in REG] == [67136], [r["id"] for r in REG]


def npc_ref(a):
    d = J(f"data/story/quests/quests/{a['_qid']}.json")
    return a


def actor_pos(qid, base, terr, level):
    for n in npc_table(terr)["npcs"]:
        if n["enpcBaseId"] == base and n.get("instanceId") == level:
            return n


def ref(base, name, terr, level, position):
    return dict(enpcBaseId=base, name=name, territoryId=terr, levelRow=level, position=position, evidence="client-sheet")


def scene_doc(lua, n, role):
    sc = {s["scene"]: s for s in lua["scenes"]}[n]
    steps = sc["steps"]
    rets = [dict(cond=s.get("condition"), args=json.dumps(s.get("args"), ensure_ascii=False)) for s in steps if s.get("kind") == "return"]
    talks = [s for s in steps if s.get("method") == "Talk"]
    spk = []
    for s in talks:
        k = s.get("speakerKey")
        if k and k not in spk:
            spk.append(k)
    fo = sum(1 for s in steps if s.get("method") == "FadeOut"); fi = sum(1 for s in steps if s.get("method") in ("FadeIn", "WhiteFadeIn"))
    empty = all(s.get("kind") in ("return", "wait") for s in steps)
    return dict(scene=n, role=role, returns=rets, isCutscene=scene_has(sc, "PlayCutScene"), cutscenes=[], fadeOutWithoutFadeIn=fo > fi,
                hasFade=fo + fi > 0, handsOverItems=scene_has(sc, "NpcTrade"), startsQuestBattle=None, speakers=spk, talkLines=len(talks),
                offer=scene_has(sc, "QuestOffer"), accepted=scene_has(sc, "QuestAccepted"), reward=scene_has(sc, "QuestReward"),
                completed=scene_has(sc, "QuestCompleted"), empty=empty)


def role(sd):
    if sd["empty"]:
        return "empty-handler"
    if sd["offer"]:
        return "offer"
    if sd["accepted"] and not sd["reward"]:
        return "accepted"
    if sd["reward"]:
        return "reward"
    return "talk"


def play_plan(sds):
    plan = []
    for i, sd in enumerate(sds):
        if i == 0:
            plan.append(dict(scene=sd["scene"], playAfter=None, when=None))
        elif sds[i - 1]["role"] == "offer" and sd["role"] == "accepted":
            plan.append(dict(scene=sd["scene"], playAfter=sds[i - 1]["scene"], when=dict(returnIndex=0, op="==", value=1, meaning="offer accepted")))
        else:
            plan.append(dict(scene=sd["scene"], playAfter=sds[i - 1]["scene"], when=dict(returnIndex=None, op="any", value=None, meaning="after the previous scene returns")))
    return plan


r = REG[0]
qid = r["id"]
d = J(f"data/story/quests/quests/{qid}.json")
lua = J(f"data/story/scenes/{qid}.json")
mapping = r["_mapping"]
ok, bad, neutral, keyname = r["_speakers"]
journal = {t["key"]: t["text"] for t in d["text"]["journal"]}
seqs = sorted({s["seq"] for s in r["steps"]} | {0}, key=lambda v: (v == 255, v))
todo_by_seq = {s["seq"]: s for s in r["steps"]}
targets_by_seq = {s["seq"]: [a for a in r["actors"] if a["seq"] == s["seq"] and a["role"] in ("target", "report")] for s in r["steps"]}

scene_interactions = []
for row_i, m in enumerate(mapping):
    sds = [scene_doc(lua, n, None) for n in m["scenes"]]
    for sd in sds:
        sd["role"] = role(sd)
    seq = m["seq"]
    is_issuer = row_i == 0
    step_targets = [a["id"] for a in targets_by_seq.get(seq, [])]
    completes = is_issuer or m["actorId"] in step_targets
    nxt = None
    if completes:
        i = seqs.index(seq)
        nxt = seqs[i + 1] if i + 1 < len(seqs) else None
    basis = []
    if sds[0]["offer"]:
        basis.append("structure:offer")
    if any(sd["reward"] for sd in sds):
        basis.append("structure:reward")
    basis.append("e27:order-exact: IsAcceptEvent listener %d of %d (%s, %s) <-> OnScene unit %d of %d" % (row_i + 1, len(mapping), "SEQ_FINISH" if seq == 255 else "SEQ_%d" % seq, m["define"], row_i + 1, len(mapping)))
    spk_here = [sd["speakers"] for sd in sds]
    conf = "structure" if (sds[0]["offer"] or any(sd["reward"] for sd in sds)) else "order-exact"
    scene_interactions.append(dict(
        sequence=seq, actor=dict(id=m["actorId"], define=m["define"], name=m["actorName"] or None, listenerKind="offer" if is_issuer else "npc",
                                 listenerRow=None if is_issuer else row_i - 1, condition=None),
        trigger="talk-issuer" if is_issuer else "talk", stepType=("accept" if is_issuer else ("report" if seq == 255 else "talk")),
        headScene=m["scenes"][0], scenes=sds, confidence=conf, basis=basis, alignCost=0.0, completesStep=completes,
        nextSequenceOnComplete=nxt, playPlan=play_plan(sds), hasCutscene=any(sd["isCutscene"] for sd in sds),
        needsFadeOrZoneMove=any(sd["fadeOutWithoutFadeIn"] for sd in sds), handsOverItems=False, tradeItems=[], startsQuestBattle=None,
        label="client-sheet (listener) + client-lua-static (scene, IsAcceptEvent order) + INFERRED (order-exact alignment; e27-x-hw-1)"))

scene_map = dict(
    schema="original-client-quest-scenes/1", questId=qid, nativeId=d["nativeId"], name=d["name"], level=r["level"],
    method="work/e27/lanes/x-hw-1/build_x_hw_1.py (IsAcceptEvent listener order aligned to OnScene order; order-exact, no skips)",
    evidence=dict(slots="client-sheet + client-lua-static (IsAcceptEvent)", scenes="client-lua-static", alignment="INFERRED",
                  validationKeys="speaker keys of 'target' Talk lines; no external answer key"),
    sequences=seqs, interactions=scene_interactions, noScene=[], unusedScenes=[],
    readiness=dict(stepsWithoutMapping=[], stepsWithOrderDpOnly=[], mappedForPlay=True, mappedButUnconfirmed=False),
    alignCost=0.0, previousBuildDisagreements=[], override=None, sapphireReferenceChain=None, questBattleIds=[], eventItemVars=[],
    e27=dict(lane="x-hw-1", speakerConsistent=ok, speakerContradictions=bad, speakerNeutral=neutral,
             speakerKeysResolvedByStructure={k: v[0] for k, v in keyname.items()},
             storySceneMap=dict(complete=(story_map.get(str(qid)) or {}).get("complete"), note="data/story/msq/scene-map.json leaves step 1 unassigned (speaker DOUWARE has no data join); this lane maps it by IsAcceptEvent order")))

ordinal = {s: i for i, s in enumerate(seqs)}
steps_out = []
for seq in seqs:
    its = [m for m in scene_interactions if m["sequence"] == seq and m["completesStep"]]
    extra = [m for m in scene_interactions if m["sequence"] == seq and not m["completesStep"]]
    if seq == 0:
        tgt = [ref(r["issuer"]["id"], r["issuer"]["name"], r["issuer"]["territoryId"], r["issuer"]["levelRow"],
                   [round(v, 3) for v in actor_pos(qid, r["issuer"]["id"], r["issuer"]["territoryId"], r["issuer"]["levelRow"])["position"]])]
        todos = []
    else:
        tgt = []
        for a in targets_by_seq[seq]:
            lv = [x for t in d["objectives"]["todos"] if t["completesSeq"] == seq for x in t["levelDetails"] if x and x["object"] == a["id"]]
            tgt.append(ref(a["id"], a["name"], a["territoryId"], a["levelRow"], lv[0]["position"]))
        todos = [dict(index=t["index"], text=t["text"], qty=t["qty"], counter="UI8AL", counterMax=0) for t in todo_by_seq[seq]["todo"]]
    flat = [dict(scene=x["scene"], offer=x["offer"], accepted=x["accepted"], reward=x["reward"], completed=x["completed"]) for x in its[0]["scenes"]] if len(its) == 1 else []
    steps_out.append(dict(
        seq=seq, type="accept" if seq == 0 else ("report" if seq == 255 else "talk"), targetEnpc=tgt, todos=todos, kills=[], scenes=flat,
        interactions=[dict(actorId=m["actor"]["id"], actorName=m["actor"]["name"], trigger=m["trigger"], headScene=m["headScene"], confidence=m["confidence"],
                           playPlan=m["playPlan"], hasCutscene=m["hasCutscene"], handsOverItems=False, tradeItems=[], startsQuestBattle=None,
                           completesStep=m["completesStep"], e27Basis=m["basis"]) for m in its + extra],
        targetEobj=[], areaRows=[], journalText=journal.get("SEQ_%02d" % ordinal[seq]),
        e27JournalKey="SEQ_%02d (ordinal of the sequence; INFERRED, same rule as work/quest-data/build_quest_steps.py journal_rows)" % ordinal[seq]))

rw = d["rewards"]
iss = steps_out[0]["targetEnpc"][0]
rec = steps_out[-1]["targetEnpc"][0]
entry = dict(
    questId=qid, name=d["name"], nativeId=d["nativeId"], level=r["level"], genre=d["journal"]["genre"], groups=["msq:heavensward"],
    requirements=dict(categoryName=d["requirements"]["classJobCategory"]["name"], categoryId=d["requirements"]["classJobCategory"]["id"],
                      startClassJobId=None, previous=r["previous"], previousJoin=r["previousJoin"], evidence="client-sheet"),
    issuer=iss, receiver=rec, steps=steps_out,
    rewards=dict(gil=rw["gil"], expFactor=rw["expFactor"], expAmount=None, items=[], optionalItems=[], systemRewards=[], evidence="client-sheet"),
    sceneDispatch="inferred", clientEvidenceComplete=False, routeOrder=None, questBattles=[], capabilities=[], tier="A",
    sceneMapFile="scenes/%d.json" % qid, sceneSchema=2, order=None, needsTestGrant=[67135], prerequisitesInList=False, instances=[],
    e27=dict(lane="x-hw-1", slicePosition=r["position"], registered=False,
             note="Inert until the integrator appends this object to playable.json (set order) and copies scenes/67136.json to quests/scenes/. "
                  "Lv51 quest: needs career level 51 and 67135 completed (test grant) until 67135 is playable.",
             groupsNote="INFERRED group label (no msq:heavensward consumer found by grep); msq:* labels in playable.json are ARR city routes"))
assert set(r["capabilitiesRequired"]) <= set(SERVED_CAPS)

W(f"{qid}.json", entry)
W(f"scenes/{qid}.json", scene_map)

# ---------------------------------------------------------------- inventory, territories, register
for row in inventory:
    row.pop("_mapping"); row.pop("_speakers")
terr_rows = []
for t in sorted(terr_use):
    tv = travel.get(t, {})
    terr_rows.append(dict(territoryId=t, name=tv.get("name"), bg=tv.get("bgCode"), intendedUse=tv.get("intendedUse"),
                          served=served_map.get(t, (None, None))[1], npcData=t in npc_files, spawnData=t in spawn_files, quests=terr_use[t]))
W("inventory.json", dict(schema="e27-x-hw-1-inventory/1", lane="x-hw-1", quests=inventory, territories=terr_rows))
register = dict(
    schema="e27-x-hw-1-register/1", lane="x-hw-1", registered=False, enabled=False, live=False,
    note="Inert data. Nothing reads data/original-client/quests/e27-x-hw-1 (no recursive loader of data/original-client/quests).",
    slice=dict(expansion=EXPANSION, of=4, number=SLICE, sizes=SIZES, total=len(ids), firstPosition=start + 1, lastPosition=start + len(slice_ids),
               ids=slice_ids, previousSliceLast=None, nextSliceFirst=next_id,
               order="data/story/msq/chain.json quests with expansion 蒼天伊修加爾德 (ScenarioTree order key; journal categories 蒼天伊修加爾德/龍詩戰爭終章/龍詩戰爭尾聲主線任務)",
               joins={"67133": [67125, 67132], "67159": [67156, 67157, 67158]}),
    servedCapabilities=SERVED_CAPS,
    quests=[dict(id=r["id"], name=r["name"], file=f"{r['id']}.json", sceneMap=f"scenes/{r['id']}.json", needsTestGrant=[67135], minLevel=r["level"],
                 switches=["OF_SCENES_NEW=1 optional (scene map supplied); hand-over not needed"])],
    notRegistered=[dict(id=x["id"], name=x["name"], blockerKinds=x["blockerKinds"], blockers=x["blockers"]) for x in inventory if x["blockers"]],
    onlyNpcDataBlocked=[dict(id=x["id"], name=x["name"], territories=x["territoriesWithoutNpcData"]) for x in inventory
                        if x["blockerKinds"] == ["no-npc-data"]],
    alignedButBlocked=[x["id"] for x in inventory if x["blockers"] and x["dispatch"]["rule"]],
    territoriesNotServed=[t for t in terr_rows if t["served"] is None],
    territoriesServedWithoutNpcData=[t for t in terr_rows if t["served"] is not None and not t["npcData"]],
    merge=["append 67136.json (without the e27 key, or keep it: loaders ignore unknown keys) to data/original-client/quests/playable.json `quests`, set `order`",
           "copy scenes/67136.json to data/original-client/quests/scenes/67136.json (new file; no existing map)",
           "run: python -I -B -X utf8 data/original-client/quests/e27-x-hw-1/check.py --merged"])
W("register.json", register)
for f in ("check.py", "test_check.py"):
    shutil.copyfile(LANE / "src" / f, OUT / f)
print("slice", slice_ids[0], "..", slice_ids[-1], "next", next_id, "registered", [r["id"] for r in REG],
      "open", sum(1 for x in inventory if x["blockers"]), "territories", len(terr_rows))
