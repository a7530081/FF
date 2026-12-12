"""E28 lane xdef-sb-3: full quest definitions for Stormblood main story slice 3 of 4 (chain positions 83-123, 68052 .. 68498).

Usage (venv python, -I -B -X utf8):
    build_xdef_sb_3.py <repo root> <stage dir outside the repo> <npc overlay root>
<npc overlay root> = a directory holding data/original-client/npcs/*.json made by applying the blk-npcs-sb patch in scratch
(git apply --directory=<overlay> .../blk-npcs-hw/blk-npcs-sb.patch); tables found there win over the repo's.
Writes only under <stage>/data/original-client/quests/e28-xdef-sb-3/ (definitions, scenes/, register.json, check.py, test_check.py).

Reads (read-only): data/story/** (quest records, decoded Lua, chain, enemy-bindings), TC EXD sheets through the vendored
side-north pipeline (work/e27/lanes/side-north/FINAL/tools/pipeline: build_quest_steps.build_record + build_scenes.build_one,
environment E27SN_REPO/E27SN_OUT point at the repo and at <stage>/_work; nothing is written into the repo),
data/territories/served-index.json, data/original-client/{npcs,spawns,quest-battles}, event_flow.py / ClientQuests.cs (served capabilities).
"""
import json, os, re, sys, shutil, collections
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
STAGE = Path(sys.argv[2]).resolve()
OVERLAY = Path(sys.argv[3]).resolve()
LANE = Path(__file__).resolve().parent
REL = "data/original-client/quests/e28-xdef-sb-3"
OUT = STAGE / REL
WORK = STAGE / "_work"
if str(STAGE).lower().startswith(str(ROOT).lower()):
    sys.exit("stage dir must be outside the repo")
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "scenes").mkdir(exist_ok=True)
WORK.mkdir(parents=True, exist_ok=True)
EXPANSION = "紅蓮解放者"
SIZES = [41, 41, 41, 39]
SLICE = 3
TC = os.environ.get("E27SN_TC") or "D:/Download/FINAL FANTASY XIV TC"
os.environ["E27SN_REPO"] = str(ROOT)
os.environ["E27SN_OUT"] = str(WORK)
os.environ["E27SN_TC"] = TC
sys.path.insert(0, str(ROOT / "work/e27/lanes/side-north/FINAL/tools/pipeline"))
sys.stdout.reconfigure(encoding="utf-8")
import build_quest_steps as B   # noqa: E402
import build_scenes as BS       # noqa: E402
import scene_mapper as M        # noqa: E402
import sapphire_ref as SR       # noqa: E402


def J(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


def W(path, obj):
    p = OUT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


# ------------------------------------------------------------------ order, slice
chain = J("data/story/msq/chain.json")
hw = [q for q in chain["quests"] if q["expansion"] == EXPANSION]
assert len(hw) == sum(SIZES) == 162
ids_all = [q["id"] for q in hw]
pos_of = {i: n + 1 for n, i in enumerate(ids_all)}
ordkey = {q["id"]: q["orderKey"] for q in hw}
start = sum(SIZES[:SLICE - 1])
SLICE_IDS = ids_all[start:start + SIZES[SLICE - 1]]
NEXT_FIRST = ids_all[start + SIZES[SLICE - 1]]
assert SLICE_IDS[0] == 68052 and SLICE_IDS[-1] == 68498 and len(SLICE_IDS) == 41

# ------------------------------------------------------------------ served surface
ef = (ROOT / "work/original-client-run/event_flow.py").read_text(encoding="utf-8")
front_caps = set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES = \{([^}]*)\}", ef, re.M).group(1)))
cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
rules_caps = set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1)))
# the writer added the switch-gated "quest-var-sync" (OF_QUEST_VARS) to ClientQuests.FrontServedCapabilities; it is a variable-sync switch, not a quest-content capability
front_caps.discard("quest-var-sync")
rules_caps.discard("quest-var-sync")
assert front_caps == rules_caps
SERVED_CAPS = sorted(front_caps)
si = J("data/territories/served-index.json")["territories"]
served = {e["territoryId"]: e["served"] for e in si.values() if isinstance(e.get("served"), str)}
spawn_files = {int(p.stem) for p in (ROOT / "data/original-client/spawns").glob("*.json") if p.stem.isdigit()}
_dr = J("work/e27/lanes/c5-sb-duties/FINAL/register.json")
DUTY_REF = {}
for x in _dr["duties"]:
    DUTY_REF[x["cfc"]] = dict(state=x["state"], file="data/original-client/duties/e27-sb/" + x["file"], boss=x["boss"], bossBnpcNameId=x["bnpcNameId"], bossBnpcBase=x["bnpcBase"],
                              party=x["party"], levelSync=x["levelSync"], clearSequence=x["clearSequence"], source="work/e27/lanes/c5-sb-duties/FINAL/register.json", reason="")
for x in _dr["heldOrOpen"]:
    DUTY_REF[x["cfc"]] = dict(state=x["state"], file=None, boss=(x.get("nameCandidate") or {}).get("displayName"), bossBnpcNameId=(x.get("nameCandidate") or {}).get("bnpcNameId"),
                              bossBnpcBase=None, party=None, levelSync=None, clearSequence=None, source="work/e27/lanes/c5-sb-duties/FINAL/register.json", reason=x.get("reason") or "")
QB_REF = {x["arg"]: x for x in _dr["soloBattlesOpen"]}
qb_files = {int(p.stem) for p in (ROOT / "data/original-client/quest-battles").glob("*.json") if p.stem.isdigit()}
enemy_bind = J("data/story/quests/enemy-bindings.json")["quests"]

_tables = {}


def npc_table(t):
    if t not in _tables:
        o = OVERLAY / f"data/original-client/npcs/{t}.json"
        r = ROOT / f"data/original-client/npcs/{t}.json"
        if o.exists():
            _tables[t] = (json.loads(o.read_text(encoding="utf-8")), "blk-npcs-sb patch")
        elif r.exists():
            _tables[t] = (json.loads(r.read_text(encoding="utf-8")), "repo HEAD")
        else:
            _tables[t] = (None, None)
    return _tables[t]


def npc_presence(qid, base, terr, levels):
    """Is the ENpc base placed at one of the Level rows (instanceId) of npcs/<terr>.json and spawned for this quest?"""
    if not terr:
        return dict(status="no-territory")
    tb, src = npc_table(terr)
    if tb is None:
        return dict(status="no-npc-table", territory=terr)
    levels = [l for l in levels if l]
    hit = None
    for n in tb["npcs"]:
        if n["enpcBaseId"] == base and (not levels or n.get("instanceId") in levels):
            hit = n
            pol = n["spawn"]["policy"]
            if pol == "standing" or qid in n["spawn"].get("questIds", []):
                return dict(status="ok", table=src, territory=terr, instanceId=n.get("instanceId"), policy=pol, layer=n.get("layer"))
    if hit:
        return dict(status="placed-not-gated-for-quest", table=src, territory=terr, instanceId=hit.get("instanceId"), policy=hit["spawn"]["policy"],
                    questIds=hit["spawn"].get("questIds", [])[:8])
    return dict(status="not-in-table", table=src, territory=terr)


def eobj_presence(base, terr, level, pos=None, radius=None, ltype=None, extra=(), objx=0):
    """EObj base in the NPC table of the territory. Match order: layout instance id == Level row id; Level row is an area (circle, XZ) containing the EObj;
    Level row of type 45 (Object = this EObj) whose position is within 3 m of the table position. `extra` = further (levelRow, pos, radius, type) rows of the same ToDo."""
    tb, src = npc_table(terr) if terr else (None, None)
    if tb is None:
        return dict(status="no-npc-table", territory=terr)
    rows = [e for e in tb.get("eobjs", []) if e.get("eobjBaseId") == base]
    if not rows:
        return dict(status="not-in-table", table=src, territory=terr)
    exact = [e for e in rows if e.get("instanceId") == level]
    if exact:
        return dict(status="ok", table=src, territory=terr, rows=len(rows), instanceMatch=True)
    for lv, p_, r_, t_, o_ in [(level, pos, radius, ltype, objx)] + list(extra):
        if not p_:
            continue
        if t_ in (51, 3, 11, 40, 8) and r_ and not o_:
            inside = [e for e in rows if ((e["position"][0] - p_[0]) ** 2 + (e["position"][2] - p_[2]) ** 2) ** 0.5 <= r_]
            how = "inside-area"
        elif t_ == 45 and o_ == base:
            inside = [e for e in rows if sum((a - b) ** 2 for a, b in zip(e["position"], p_)) ** 0.5 <= 3.0]
            how = "level-row-type-45-within-3m"
        else:
            continue
        if inside:
            return dict(status="ok", table=src, territory=terr, rows=len(rows), instanceMatch=False, matchedBy=how, levelRow=lv,
                        instanceIds=[e["instanceId"] for e in inside], positions=[round3(e["position"]) for e in inside])
    return dict(status="base-present-other-instance", table=src, territory=terr, rows=len(rows), instanceMatch=False)


# ------------------------------------------------------------------ text macros (BNpcName etc.)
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
    raise ValueError("unsupported int marker %x" % m)


def macros(raw_hex):
    """SE string macros 'Sheet(name, id, ...)' (type 0x28) in order: [(sheet, [ints])]."""
    if not raw_hex:
        return []
    b = bytes.fromhex(raw_hex)
    out = []
    i = 0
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


# ------------------------------------------------------------------ pipeline
print("loading ctx (about a minute)")
ctx = B.load_ctx()
by = SR.load_methods()
NAME_SHEETS = {"BNpcName": ctx.bnpcname, "EObjName": ctx.eobjname, "EventItem": ctx.eitem, "Item": ctx.item}


def sheet_name(sheet, vid):
    t = NAME_SHEETS.get(sheet)
    if t is None or vid not in t:
        return None
    row = t[vid]
    return row.get("Column9") if sheet == "Item" else row.get("Column0")


import sqlite3  # noqa: E402
EV = sqlite3.connect("file:" + (ROOT / "work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/world_evidence.sqlite").as_posix() + "?mode=ro", uri=True)


def observed_names(base, terrs):
    """BNpcName ids seen on this BNpcBase in community runtime observations (mappy / HP observations) of the world-evidence pack.
    Reference-derived, never proof of the TC runtime; names re-read from the installed TC BNpcName sheet."""
    out = {}
    for ds, nid, terr, n in EV.execute(
            "select dataset, bnpc_name_id, territory_id, count(*) from records where bnpc_base_id=? and bnpc_name_id is not null "
            "and dataset in ('mappy_actor_observations','stats_monster_hp_observations_community') group by dataset, bnpc_name_id, territory_id", (base,)):
        e = out.setdefault(nid, dict(bnpcNameId=nid, name=sheet_name("BNpcName", nid), observations=0, territories=set(), datasets=set()))
        e["observations"] += n
        e["territories"].add(terr)
        e["datasets"].add(ds)
    rows = []
    for e in out.values():
        e["territories"] = sorted(t for t in e["territories"] if t is not None)
        e["datasets"] = sorted(e["datasets"])
        e["inQuestTerritory"] = bool(set(e["territories"]) & set(terrs))
        rows.append(e)
    return sorted(rows, key=lambda e: -e["observations"])


def npc_presence_any(qid, base, terrs):
    """ENpc target with no Level row in the quest sheet: look the base up in the NPC tables of the territories the quest uses."""
    best = None
    for t in terrs:
        r = npc_presence(qid, base, t, [])
        if r["status"] == "ok":
            r["note"] = "no Level row in the Quest sheet for this target; matched by ENpcBase in the quest territory table"
            return r
        if best is None or (r["status"] != "no-npc-table" and best["status"] == "no-npc-table") or r["status"] == "placed-not-gated-for-quest":
            best = r
    return best or dict(status="no-territory")


import gzip  # noqa: E402
AKU_REL = "work/world-evidence-pack/v5-objects/aku_track_observations/catalogue/battle_npc_observations.jsonl.gz"
_AKU_RE = re.compile(r'"zone_id":(\d+).*?"base_id":"(\d+)".*?"nid":(\d+).*?"x":(-?[\d.eE+-]+),"y":(-?[\d.eE+-]+),"z":(-?[\d.eE+-]+)')
AKU = collections.defaultdict(list)     # base id -> [(zone, nameId, x, y, z)]
with gzip.open(ROOT / AKU_REL, "rt", encoding="utf-8") as _f:
    for _l in _f:
        if '"objecttype":"BattleNpc"' not in _l:
            continue
        _m = _AKU_RE.search(_l)
        if _m:
            AKU[int(_m.group(2))].append((int(_m.group(1)), int(_m.group(3)), float(_m.group(4)), float(_m.group(5)), float(_m.group(6))))
AKU_POS_M = 5.0   # same position tolerance as blk-qb-enemies (work/e27/lanes/blk-qb-enemies/build_blk_qb_enemies.py POS_M)


def aku_match(base, level_rows, terrs):
    """AkuTrack (international client, public object observations; REF-observation tier, not TW 7.3 verified) rows of this BNpcBase.
    position = observations in the Level row's territory within 5 m (XZ) of a Level row of this step; territory = same territory, any position."""
    allrows = AKU.get(base, [])
    zone = [r for r in allrows if r[0] in set(terrs)]
    pos = []
    for lr in level_rows:
        if not lr.get("position"):
            continue
        for r in zone:
            if r[0] == lr["territoryId"] and ((r[2] - lr["position"][0]) ** 2 + (r[4] - lr["position"][2]) ** 2) ** 0.5 <= AKU_POS_M:
                pos.append(r)
    return dict(total=len(allrows), inTerritory=len(zone), position=sorted({r[1] for r in pos}), positionRows=len(pos), territoryNames=sorted({r[1] for r in zone}),
                zones=sorted({r[0] for r in allrows}))


# unique-name index for plain-text kill names
bn_by_name = collections.defaultdict(list)
for k, v in ctx.bnpcname.items():
    n = v.get("Column0")
    if n:
        bn_by_name[n].append(k)

# ------------------------------------------------------------------ IsAcceptEvent cross-check (client Lua hook order)
def accept_listeners(lua):
    out = []
    for s in lua["hooks"].get("IsAcceptEvent", {}).get("steps", []):
        if s.get("args") != [True]:
            continue
        parts = [p.strip() for p in (s.get("condition") or "").split(" and ")]
        pos = [p for p in parts if not p.startswith("not")]
        seq = [m.group(1) for p in pos for m in [re.fullmatch(r"p1:GetQuestSequence\(p0:GetQuestId\(\)\) == (SEQ_\w+)", p)] if m]
        act = [m.group(1) for p in pos for m in [re.fullmatch(r"p3 == (\w+)", p)] if m]
        if seq and act:
            out.append((seq[-1], act[-1]))
    dedup = []
    for x in out:
        if x not in dedup:
            dedup.append(x)
    return dedup


def seqnum(d):
    return 255 if d == "SEQ_FINISH" else int(d.split("_")[1])


def scene_has(sc, method):
    return any(x.get("method") == method for x in sc.get("steps", []))


def isaccept_pins(lua):
    """x-hw-1 rule: IsAcceptEvent true-branch listeners (script order) == OnScene units in number order (offer+accepted merged), only when the counts are equal.
    Returns ({(seq, actorDefine): [scenes]}, note)."""
    lst = accept_listeners(lua)
    if not lst:
        return None, "IsAcceptEvent listener order not readable"
    scs = sorted(lua["scenes"], key=lambda s: s["scene"])
    nums = [s["scene"] for s in scs]
    if nums != list(range(len(nums))) or not scs or not scene_has(scs[0], "QuestOffer"):
        return None, "scene numbering is not 0..n-1 starting with QuestOffer"
    units = [[0]]
    rest = nums[1:]
    if rest and scene_has(scs[1], "QuestAccepted"):
        units[0].append(1)
        rest = rest[1:]
    units += [[n] for n in rest]
    if len(units) != len(lst):
        return None, "%d IsAcceptEvent listeners vs %d scene units: counts differ" % (len(lst), len(units))
    return {(seqnum(a), b): u for (a, b), u in zip(lst, units)}, "equal counts (%d)" % len(lst)


def cross_check(doc, lua):
    lst = accept_listeners(lua)
    if not lst:
        return dict(rule="IsAcceptEvent true-branch listener order vs pipeline head-scene order", listeners=0, readable=False, orderConsistent=None, violations=[])
    idx = {(seqnum(a), b): n for n, (a, b) in enumerate(lst)}
    keyed = []
    for m in doc["interactions"]:
        d = m["actor"]["define"]
        if m["trigger"] == "talk-issuer":
            continue
        k = (m["sequence"], d)
        if k in idx:
            keyed.append((m["headScene"], k, idx[k], m["confidence"]))
    keyed.sort()
    viol = []
    last = -1
    for sc, k, ix, conf in keyed:
        if ix < last:
            viol.append(dict(scene=sc, sequence=k[0], actorDefine=k[1], confidence=conf))
        last = max(last, ix)
    return dict(rule="IsAcceptEvent true-branch listener order vs pipeline head-scene order", listeners=len(lst), readable=True, compared=len(keyed),
                orderConsistent=not viol, violations=viol,
                listenerOrder=[dict(sequence=seqnum(a), actorDefine=b) for a, b in lst])


# ------------------------------------------------------------------ per quest
GATE_KINDS = {"territory-not-served", "quest-battle-data"}


def kinds_of_todo(t):
    ks = set()
    for a in t["targets"]:
        k = a["kind"]
        if k == "ENpcResident":
            ks.add("talk")
        elif k == "EObj":
            ks.add("interact-eobj")
        elif k == "BNpcBase":
            ks.add("kill")
        elif k == "special" and a["id"] == 5020000:
            ks.add("zone-arrival")
        elif k == "special" and a["id"] == 5000000:
            ks.add("kill")
        else:
            ks.add("other:" + str(k))
    if "情感動作" in t["text"]:
        ks.add("emote")
    return ks


def round3(v):
    return [round(x, 3) for x in v] if v else v


definitions, scene_docs, inventory = {}, {}, []
for qid in SLICE_IDS:
    d = J(f"data/story/quests/quests/{qid}.json")
    lua = J(f"data/story/scenes/{qid}.json")
    rec = B.build_record(ctx, qid, [], None)
    doc = BS.build_one(qid, rec, M.load_scene(qid), by, None)
    cc = cross_check(doc, lua)
    xp, xp_note = isaccept_pins(lua)
    cc["exactPairing"] = xp_note
    lua_scene = {x["scene"]: x for x in lua["scenes"]}
    for m in doc["interactions"]:
        m["pipelineConfidence"] = m["confidence"]
        k = (m["sequence"], m["actor"]["define"])
        if xp and k in xp and m["confidence"] == "order-dp":
            if cc.get("orderConsistent") is False:
                m["isAcceptConflict"] = dict(reason="listener order inconsistent with the pipeline head-scene order for this quest; no pin")
            elif xp[k][0] != m["headScene"]:
                m["isAcceptConflict"] = dict(isAcceptScenes=xp[k], pipelineHead=m["headScene"], reason="pairing disagrees with the pipeline")
            else:
                bad = []
                for sc_n in m["scenes"]:
                    for st in lua_scene[sc_n["scene"]].get("steps", []):
                        if st.get("method") == "Talk" and st.get("actor") == "target" and st.get("speaker") and m["actor"]["name"] and st["speaker"] != m["actor"]["name"]:
                            bad.append(dict(scene=sc_n["scene"], speaker=st["speaker"], actor=m["actor"]["name"]))
                if bad:
                    m["isAcceptConflict"] = dict(isAcceptScenes=xp[k], speakerContradictions=bad, reason="named speaker of a target Talk line differs from the mapped actor")
                else:
                    m["isAcceptPin"] = dict(rule="IsAcceptEvent true-branch listener i <-> OnScene unit i, equal counts (x-hw-1 rule)", scenes=xp[k], listeners=len(xp),
                                            label="INFERRED; not covered by the lane-scenes validation; no speaker contradiction")
    cc["isAcceptPins"] = sum(1 for m in doc["interactions"] if m.get("isAcceptPin"))
    cc["conflicts"] = [dict(sequence=m["sequence"], actorDefine=m["actor"]["define"], **m["isAcceptConflict"]) for m in doc["interactions"] if m.get("isAcceptConflict")]
    RANK = {"structure": 4, "join": 3, "reference": 2, "order-exact": 2, "order-dp": 1, "none": 0}
    weak = []
    for sq in sorted({m["sequence"] for m in doc["interactions"] if m["completesStep"]}):
        if max((2 if m.get("isAcceptPin") else RANK[m["confidence"]]) for m in doc["interactions"] if m["sequence"] == sq and m["completesStep"]) < 2:
            weak.append(sq)
    doc["readiness"]["stepsWithOrderDpOnly"] = weak
    doc["readiness"]["mappedForPlay"] = not doc["readiness"]["stepsWithoutMapping"] and not weak
    doc["readiness"]["mappedButUnconfirmed"] = not doc["readiness"]["stepsWithoutMapping"] and bool(weak)
    doc["readiness"]["note"] = "recomputed by e28: an interaction with e28IsAcceptPin counts as pinned; confidence fields keep the pipeline value"
    for m in doc["interactions"]:
        if m.get("isAcceptPin"):
            m["e28IsAcceptPin"] = m.pop("isAcceptPin")
            m["isAcceptPin"] = True
    eb = (enemy_bind.get(str(qid)) or {}).get("enemies", {})
    todo_text = {t["key"]: t for t in d["text"]["todo"]}
    journal = {t["key"]: t for t in d["text"]["journal"]}
    open_items, gates = [], []

    def OPEN(kind, datum, **kw):
        (gates if kind in GATE_KINDS else open_items).append(dict(kind=kind, datum=datum, **kw))

    # ---- todos (sheet) with text macros
    todos = {}
    for t in d["objectives"]["todos"]:
        key = "TODO_%02d" % t["index"]
        mc = macros((todo_text.get(key) or {}).get("rawHex"))
        mac = []
        for sh, vals in mc:
            vid = vals[0] if vals else None
            mac.append(dict(sheet=sh, id=vid, name=sheet_name(sh, vid) if vid is not None else None, raw=vals))
        todos[t["index"]] = dict(index=t["index"], completesSeq=t["completesSeq"], qty=t["qty"], text=t["text"], textMacros=mac, kinds=sorted(kinds_of_todo(t)),
                                 targets=t["targets"], levelDetails=[x for x in t["levelDetails"] if x])
    by_seq = collections.defaultdict(list)
    for t in todos.values():
        by_seq[t["completesSeq"]].append(t)

    rec_steps = {s["seq"]: s for s in rec["steps"] if s["seq"] is not None}
    all_seqs = sorted(rec_steps, key=lambda v: (v == 255, v))
    seq_ordinal = {s: i for i, s in enumerate(all_seqs)}
    interactions_by_seq = collections.defaultdict(list)
    for m in doc["interactions"]:
        interactions_by_seq[m["sequence"]].append(m)

    steps_out = []
    caps = set()
    terr_all = set()
    for seq in all_seqs:
        rs = rec_steps[seq]
        td = sorted(by_seq.get(seq, []), key=lambda t: t["index"])
        kinds = sorted(set().union(*[set(t["kinds"]) for t in td]) if td else set())
        # NPC targets
        tnpc, teobj, areas = [], [], []
        seen_npc, seen_eobj = set(), set()
        if seq == 0:
            iss = d["issuer"]
            ip = iss.get("placement") or {}
            lv = [ip.get("levelId")]
            tnpc.append(dict(enpcBaseId=iss["id"], name=iss["name"], territoryId=ip.get("territoryId"), levelRow=ip.get("levelId"), position=round3(ip.get("position")),
                             role="issuer", evidence="client-sheet", npcTable=npc_presence(qid, iss["id"], ip.get("territoryId"), lv)))
        for t in td:
            for a in t["targets"]:
                lvd = [x for x in t["levelDetails"] if x.get("object") == a["id"]]
                if a["kind"] == "ENpcResident" and a["role"] == "area-target":
                    # the ToDo Level row is a type-51 area; the NPC stands at a Level row whose Object is the actor (script actors)
                    k = (a["id"], "area")
                    if k in seen_npc:
                        continue
                    seen_npc.add(k)
                    terrs = {x["territoryId"] for x in t["levelDetails"]}
                    cs = next((x.get("placementCandidates") or [] for x in d["scriptActors"] if x["id"] == a["id"]), [])
                    cs = [c for c in cs if c["territoryId"] in terrs] or cs
                    pres = [(c, npc_presence(qid, a["id"], c["territoryId"], [c["levelId"]])) for c in cs]
                    okc = [x for x in pres if x[1]["status"] == "ok"]
                    c0, pr0 = (okc or pres or [(None, None)])[0]
                    tnpc.append(dict(enpcBaseId=a["id"], name=a.get("name"), territoryId=c0["territoryId"] if c0 else None, levelRow=c0["levelId"] if c0 else None,
                                     position=round3(c0["position"]) if c0 else None, role=a["role"], todoIndex=t["index"],
                                     levelRowCandidates=[c["levelId"] for c in cs], areaRows=[x["levelId"] for x in t["levelDetails"]],
                                     evidence="client-sheet Level row (Object = actor, from the quest script actors); the ToDo row itself is a type-51 area" if c0 else "unknown",
                                     npcTable=pr0 or dict(status="no-level-row-candidate")))
                elif a["kind"] == "ENpcResident":
                    k = (a["id"], lvd[0]["levelId"] if lvd else None)
                    if k in seen_npc:
                        continue
                    seen_npc.add(k)
                    L = lvd[0] if lvd else None
                    tnpc.append(dict(enpcBaseId=a["id"], name=a.get("name"), territoryId=L["territoryId"] if L else None, levelRow=L["levelId"] if L else None,
                                     position=round3(L["position"]) if L else None, role=a["role"], todoIndex=t["index"], evidence="client-sheet" if L else "unknown",
                                     npcTable=npc_presence(qid, a["id"], L["territoryId"], [L["levelId"]]) if L else npc_presence_any(qid, a["id"], sorted({t["id"] for t in d["territories"]}))))
                elif a["kind"] == "EObj":
                    rows = [x for x in t["levelDetails"]]
                    key = (a["id"], tuple(x["levelId"] for x in rows))
                    if key in seen_eobj:
                        continue
                    seen_eobj.add(key)
                    teobj.append(dict(eobjId=a["id"], name=a.get("name"), role=a["role"], todoIndex=t["index"],
                                      levelRows=[dict(levelRow=x["levelId"], territoryId=x["territoryId"], position=round3(x["position"]), radius=x["radius"],
                                                      levelType=x["levelType"], eobjObject=x["object"]) for x in rows],
                                      npcTable=[eobj_presence(a["id"], rows[0]["territoryId"], rows[0]["levelId"], rows[0]["position"], rows[0]["radius"], rows[0]["levelType"], [(x["levelId"], x["position"], x["radius"], x["levelType"], x["object"]) for x in rows[1:]], rows[0]["object"])] if rows else [], evidence="client-sheet"))
            for x in t["levelDetails"]:
                if x["levelType"] in (51, 3, 11, 40, 8) and x.get("object") == 0:
                    areas.append(dict(todoIndex=t["index"], levelRow=x["levelId"], territoryId=x["territoryId"], position=round3(x["position"]), radius=x["radius"],
                                      levelType=x["levelType"], evidence="client-sheet"))
        for e_ in teobj:
            for pr in e_["npcTable"]:
                if pr["status"] != "ok":
                    rows_ = [dict(levelRow=l["levelRow"], levelType=l["levelType"], eobjObject=l["eobjObject"]) for l in e_["levelRows"]]
                    OPEN("eobj-not-placed", f"seq {seq} EObj {e_['eobjId']} {e_['name']}: ToDo Level row(s) {rows_} do not match an instance in the territory table ({pr['status']}, base rows in table {pr.get('rows')}); the interaction point is unknown",
                         eobjId=e_["eobjId"], levelRows=rows_)
        for r in tnpc:
            if r.get("territoryId"):
                terr_all.add(r["territoryId"])
            if r["npcTable"]["status"] != "ok":
                OPEN("npc-not-placed", f"seq {seq} {r['role']} ENpcResident {r['enpcBaseId']} {r['name']} Level row {r['levelRow']} territory {r['territoryId']}: {r['npcTable']['status']}",
                     enpcBaseId=r["enpcBaseId"], levelRow=r["levelRow"], territoryId=r["territoryId"])
        # kills
        kills = []
        kill_todos = [t for t in td if "kill" in t["kinds"]]
        killrecs = rs.get("kill") or []
        groups = collections.OrderedDict()      # BNpcBase -> {listener row index: row} of THIS sequence (actorSpawnSeq == seq)
        for kr in killrecs:
            for rr in kr.get("rawListenerRows", []):
                if rr["listener"] == kr["bnpcBaseId"] and rr["actorSpawnSeq"] == seq:
                    groups.setdefault(kr["bnpcBaseId"], {})[rr["index"]] = rr
        kill_idx = {t["index"] for t in kill_todos}
        todo_of = {}
        for base in groups:
            tidx = None
            for e in eb.values():
                if (e.get("bnpcBaseId") or e.get("bNpcBaseId")) == base and (e.get("todo") or {}).get("index") in kill_idx:
                    tidx = e["todo"]["index"]
                    break
            if tidx is None and len(kill_todos) == 1:
                tidx = kill_todos[0]["index"]
            todo_of[base] = tidx
        bases_per_todo = collections.Counter(v for v in todo_of.values() if v is not None)
        for base, rawrows in groups.items():
            rows = {}
            for rr in rawrows.values():
                if rr["conditionType"] == 3:
                    lr = B.level_row(ctx, rr["conditionValue"]) or {}
                    rows[rr["conditionValue"]] = dict(levelRow=rr["conditionValue"], territoryId=lr.get("territoryId"), position=round3(lr.get("position")),
                                                      radius=lr.get("radius"), levelType=lr.get("levelType"), levelObject=lr.get("object"), listenerRow=rr["index"],
                                                      evidence="client-sheet Quest listener row (ConditionType 3 = Level row, ActorSpawnSeq = this step) + Level sheet (type 9, Object = BNpcBase)")
            terr_cand = sorted({c for e in eb.values() if (e.get("bnpcBaseId") or e.get("bNpcBaseId")) == base for c in (e.get("territory") or {}).get("candidates", [])})
            tidx = todo_of[base]
            todo = todos.get(tidx) if tidx is not None else None
            names, nm_basis = [], None
            if todo is not None:
                bns = [m for m in todo["textMacros"] if m["sheet"] == "BNpcName" and m["name"]]
                ids_ = sorted({m["id"] for m in bns})
                if len(ids_) == 1:
                    names = [dict(bnpcNameId=ids_[0], name=bns[0]["name"])]
                    nm_basis = "quest TODO text macro BNpcName (client-sheet Quest text row TODO_%02d) -> BNpcName sheet row" % todo["index"]
                elif len(ids_) > 1:
                    names = [dict(bnpcNameId=m["id"], name=m["name"]) for m in bns]
                    nm_basis = "several BNpcName macros in the todo text; pairing with BNpcBase not unique"
                else:
                    plain = re.sub(r"[〔〕…]", "", todo["text"])
                    cands = [(n, ids2) for n, ids2 in bn_by_name.items() if n and len(n) >= 2 and n in plain]
                    if cands:
                        cands.sort(key=lambda x: -len(x[0]))
                        n, ids2 = cands[0]
                        names = [dict(bnpcNameId=i, name=n) for i in sorted(ids2)]
                        nm_basis = "plain todo text contains the BNpcName text; %d sheet row(s) carry exactly this text" % len(ids2)
            lcv = sorted({r["conditionValue"] for r in rawrows.values() if r["conditionType"] == 1})
            if len(names) == 1 and lcv and nm_basis and nm_basis.startswith("quest TODO text macro"):
                nm_basis += "; Quest sheet listener ConditionValue (type 1) %s %s the macro id" % (lcv, "equals" if lcv == [names[0]["bnpcNameId"]] else "DIFFERS FROM")
            if len(names) == 1 and not lcv and nm_basis and nm_basis.startswith("quest TODO text macro"):
                nm_basis += "; listener ConditionValue is 0 for this row: no second source, the pairing rests on one BNpcBase for this todo"
            macro_one = len(names) == 1 and nm_basis and nm_basis.startswith("quest TODO text macro")
            pair_ok = macro_one and (bases_per_todo[tidx] == 1 or lcv == [names[0]["bnpcNameId"]])
            bound = pair_ok
            if macro_one and not pair_ok:
                nm_basis += "; %d BNpcBase groups share this todo, so the pairing base -> name is not unique (name belongs to the todo)" % bases_per_todo[tidx]
            uniq_text = len(names) == 1 and nm_basis and nm_basis.startswith("plain")
            status = "bound-text-macro" if bound else ("todo-name-only" if macro_one else ("candidate-unique-text-name" if uniq_text else ("ambiguous" if names else "unresolved")))
            obs = []
            if not bound:
                qterrs = sorted({r["territoryId"] for r in rows.values() if r["territoryId"]} | {t["id"] for t in d["territories"]} | set(terr_cand))
                ebn = [e for e in eb.values() if (e.get("bnpcBaseId") or e.get("bNpcBaseId")) == base and str(e.get("status", "")).startswith("name-bound")]
                if ebn and ebn[0].get("bnpcNameId"):
                    nid = ebn[0]["bnpcNameId"]
                    names = [dict(bnpcNameId=nid, name=sheet_name("BNpcName", nid))]
                    nm_basis = "data/story/quests/enemy-bindings.json status %s (spawn capture join), name re-read from the TC BNpcName sheet" % ebn[0]["status"]
                    status = "bound-reference-binding"
                else:
                    aku = aku_match(base, list(rows.values()), qterrs)
                    akunames = [dict(bnpcNameId=i, name=sheet_name("BNpcName", i)) for i in aku["position"]]
                    obs = observed_names(base, qterrs)
                    inq = [e for e in obs if e["inQuestTerritory"]]
                    if len(aku["position"]) == 1 and akunames[0]["name"] and not macro_one:
                        names = akunames
                        nm_basis = ("AkuTrack BattleNpc observations (%s; international client, REF-observation tier, not TW 7.3 verified): %d observation(s) of BNpcBase %d within %.0f m of the Level row in "
                                    "territory %s, all with NameId %d; name text re-read from the TC BNpcName sheet; nameplate check in the client OPEN") % (AKU_REL, aku["positionRows"], base, AKU_POS_M, sorted({r["territoryId"] for r in rows.values()}), aku["position"][0])
                        status = "bound-reference-observation"
                        obs = [dict(source="AkuTrack", **aku)]
                    elif len(aku["position"]) > 1 and not macro_one:
                        names = akunames
                        nm_basis = "AkuTrack: several NameIds within %.0f m of the Level row %s; not unique" % (AKU_POS_M, aku["position"])
                        status = "ambiguous"
                        obs = [dict(source="AkuTrack", **aku)]
                    elif len(aku["territoryNames"]) >= 1 and not aku["position"] and not macro_one:
                        # same BNpcBase seen in the quest territory but not at this Level row: candidate only
                        names = [dict(bnpcNameId=i, name=sheet_name("BNpcName", i)) for i in aku["territoryNames"]]
                        nm_basis = "AkuTrack: BNpcBase %d observed in the territory with NameId(s) %s but none within %.0f m of this step's Level row; candidate only" % (base, aku["territoryNames"], AKU_POS_M)
                        status = "ambiguous"
                        obs = [dict(source="AkuTrack", **aku)]
                    elif len(inq) == 1 and not macro_one:
                        names = [dict(bnpcNameId=inq[0]["bnpcNameId"], name=inq[0]["name"])]
                        nm_basis = ("community runtime observations (world-evidence-pack mappy_actor_observations / HP observations, %d rows, territories %s): BNpcBase %d carries exactly one "
                                    "BNpcName in the quest territory; name text from the TC BNpcName sheet; reference-derived, not seen in the TC client") % (inq[0]["observations"], inq[0]["territories"], base)
                        status = "bound-reference-observation"
                    elif (len(obs) > 1 or len(inq) > 1) and not macro_one:
                        names = [dict(bnpcNameId=e["bnpcNameId"], name=e["name"]) for e in obs]
                        nm_basis = "several BNpcName ids observed on this BNpcBase; not unique"
                        status = "ambiguous"
            obs_sql = observed_names(base, [])
            aku_all = aku_match(base, list(rows.values()), sorted({r["territoryId"] for r in rows.values()} | set(terr_cand)))
            kills.append(dict(bnpcBaseId=base, qty=(todo or {}).get("qty") if todo else None, todoIndex=tidx, listenerRows=sorted(rawrows),
                              names=names, nameStatus=status, nameEvidence=nm_basis, listenerConditionValues=lcv, observedNames=obs,
                              placement=dict(levelRows=list(rows.values()), instances=len(rows), territoryCandidates=terr_cand,
                                         evidence="client-sheet Level rows (type 9)" if rows else "no Level row: BNpcBase-only drop listener; territory candidates from enemy-bindings.json (spawn-capture derived)"),
                              spawnFile={str(t): (t in spawn_files) for t in sorted({r["territoryId"] for r in rows.values() if r["territoryId"]} | set(terr_cand))},
                              bindingReference=dict(file="data/story/quests/enemy-bindings.json", status=[e.get("status") for e in eb.values() if e.get("bnpcBaseId") == base][:1])))
            if status not in ("bound-text-macro", "bound-reference-binding", "bound-reference-observation"):
                OPEN("kill-name-open", f"seq {seq} BNpcBase {base} (todo {kills[-1]['todoIndex']} '{(todo or {}).get('text')}'): BNpcName row not determinable ({status}); checked: todo text macros BNpcName={[m['id'] for m in (todo or {}).get('textMacros', []) if m['sheet'] == 'BNpcName']}, plain todo text vs BNpcName sheet, Quest listener ConditionValue {lcv}, data/story/quests/enemy-bindings.json status {kills[-1]['bindingReference']['status']}, world_evidence.sqlite records with this base (named rows: {len(obs_sql)}), AkuTrack battle_npc_observations rows of this base: {aku_all['total']} (zones {aku_all['zones']}, within 5 m of the Level row: {aku_all['position']}); Level rows {list(rows)}",
                     bnpcBaseId=base, status=status, candidates=names)
        for t in td:
            if "kill" in t["kinds"] and not killrecs:
                OPEN("kill-target-open", f"seq {seq} todo {t['index']} {t['text']}: no BNpcBase listener row in the Quest sheet (enemy group 5000000 or use-action)", todoIndex=t["index"])
        # emote ToDo: the emote is named in the todo text, the Emote sheet carries the rows with that name
        emotes = []
        for t in td:
            if "emote" in t["kinds"]:
                mm = re.search(r"「([^」]+)」", t["text"])
                nm = mm.group(1) if mm else None
                ids_ = sorted(ctx.emoteByName.get(nm, [])) if nm else []
                emotes.append(dict(todoIndex=t["index"], name=nm, emoteRows=ids_, status="bound" if len(ids_) == 1 else ("ambiguous" if ids_ else "unresolved"),
                                   targets=[dict(enpcBaseId=x["enpcBaseId"], name=x["name"]) for x in tnpc if x.get("todoIndex") == t["index"]],
                                   evidence="client-sheet: ToDo text 「name」 -> Emote sheet rows whose text is exactly this name; the Quest listener rows carry no emote id"))
                if len(ids_) != 1:
                    OPEN("emote-binding-open", f"seq {seq} todo {t['index']} '{t['text']}': Emote sheet rows named {nm!r}: {ids_}", todoIndex=t["index"], candidates=ids_)
        # scenes / interactions
        its = interactions_by_seq.get(seq, [])
        inter_out = []
        ambient = []
        for m in its:
            pinned = m["confidence"] in ("structure", "join", "order-exact", "reference") or bool(m.get("isAcceptPin"))
            inter_out.append(dict(pipelineConfidence=m["pipelineConfidence"], isAcceptConflict=m.get("isAcceptConflict"), actorId=m["actor"]["id"], actorName=m["actor"]["name"], actorDefine=m["actor"]["define"], listenerKind=m["actor"]["listenerKind"],
                                  trigger=m["trigger"], headScene=m["headScene"], scenes=[x["scene"] for x in m["scenes"]], sceneRoles=[x["role"] for x in m["scenes"]],
                                  confidence=m["confidence"], basis=m["basis"], pinned=pinned, isAcceptPin=m.get("e28IsAcceptPin"), completesStep=m["completesStep"],
                                  nextSequenceOnComplete=m["nextSequenceOnComplete"], playPlan=m["playPlan"], hasCutscene=m["hasCutscene"],
                                  needsFadeOrZoneMove=m["needsFadeOrZoneMove"], handsOverItems=m["handsOverItems"], tradeItems=m["tradeItems"],
                                  startsQuestBattle=m["startsQuestBattle"]))
            if not pinned and not m["completesStep"]:
                ambient.append(dict(actorId=m["actor"]["id"], actorName=m["actor"]["name"], actorDefine=m["actor"]["define"], candidateScenes=[x["scene"] for x in m["scenes"]],
                                    confidence=m["confidence"], reason="listener does not complete the step (present-only / flavour actor): scene choice only matters for staging"))
            if not pinned and m["completesStep"]:
                OPEN("scene-pin-open", f"seq {seq} actor {m['actor']['name']} ({m['actor']['define']}): alignment is order-dp only, candidate scene run {[x['scene'] for x in m['scenes']]}",
                     sequence=seq, actorId=m["actor"]["id"], candidateScenes=[x["scene"] for x in m["scenes"]])
        need_scene = [x for x in td if ("talk" in x["kinds"] or "interact-eobj" in x["kinds"]) and "kill" not in x["kinds"]]
        if seq in doc["readiness"]["stepsWithoutMapping"] and not (set(kinds) & {"talk", "interact-eobj"}):
            OPEN("scene-pin-open", f"seq {seq} ({'/'.join(kinds) or rs['type']}): no listener row aligned to a scene run; candidate unused scenes {[u['scene'] for u in doc['unusedScenes']]}", sequence=seq,
                 candidateScenes=[u["scene"] for u in doc["unusedScenes"]])
        jt = (journal.get("SEQ_%02d" % seq_ordinal[seq]) or {}).get("text")
        if seq != 0 and (set(kinds) & {"talk", "interact-eobj"}):
            need = {n["enpcBaseId"] for n in tnpc} | {e_["eobjId"] for e_ in teobj}
            if not any(i["pinned"] and i["actorId"] in need for i in inter_out) and not any(o["kind"] == "scene-pin-open" and o.get("sequence") == seq for o in open_items):
                cand = [dict(actorId=i["actorId"], actorName=i["actorName"], scenes=i["scenes"], confidence=i["confidence"]) for i in inter_out if i["actorId"] in need]
                OPEN("scene-pin-open", f"seq {seq} ({'/'.join(kinds)}): no pinned interaction for the step's target actor(s) {sorted(need)}; candidates {cand}",
                     sequence=seq, candidateScenes=[c for x in cand for c in x["scenes"]])
        steps_out.append(dict(
            seq=seq, type=rs["type"], alsoTypes=rs.get("alsoTypes", []), kinds=kinds, journalText=jt,
            journalKey="SEQ_%02d" % seq_ordinal[seq], journalMapping="INFERRED: nn-th distinct sequence ascending, 255 last (same rule as work/quest-data/build_quest_steps.py)",
            todos=[dict(index=t["index"], text=t["text"], qty=t["qty"],
                        textMacros=t["textMacros"]) for t in td],
            unpinnedAmbient=ambient,
            counters=[dict(todoIndex=x["todoIndex"], var=(x.get("luaCounter") or {}).get("var"), max=(x.get("luaCounter") or {}).get("max"), label="client-lua-static")
                      for x in (rs.get("todos") or [])],
            targetEnpc=tnpc, targetEobj=teobj, kills=kills, areaRows=areas, emotes=emotes, interactions=inter_out,
            scenes=[dict(scene=s, role=ro) for i in inter_out if i["pinned"] for s, ro in zip(i["scenes"], i["sceneRoles"])],
            candidateScenes=[dict(scene=s, role=ro, confidence=i["confidence"]) for i in inter_out if not i["pinned"] for s, ro in zip(i["scenes"], i["sceneRoles"])]))
        for t in td:
            for kd in t["kinds"]:
                if kd == "interact-eobj":
                    caps.add("eobj-interact")
                elif kd == "kill":
                    caps.add("event-enemies")
                elif kd == "emote":
                    caps.add("emote")
                elif kd == "zone-arrival":
                    caps.add("scene-zone-move")
    # ---- quest level
    content = d["content"]
    qbs = []
    for b in rec["questBattles"]:
        ref = QB_REF.get(b["questBattleId"])
        tids = list(b["territoryIds"]) or ([ref["territoryType"]] if ref and ref.get("quest") == qid else [])
        qbs.append(dict(questBattleId=b["questBattleId"], territoryIds=tids, territorySource="client-sheet TerritoryType.QuestBattle" if b["territoryIds"] else ("c5-sb-duties FINAL register soloBattlesOpen (arg %d -> TerritoryType %s, CFC %s)" % (b["questBattleId"], ref["territoryType"], ref["cfc"]) if tids else "none"),
                        c5Ref=dict(cfc=ref["cfc"], cfcName=ref["cfcName"], territoryType=ref["territoryType"], source="work/e27/lanes/c5-sb-duties/FINAL/register.json soloBattlesOpen") if ref and ref.get("quest") == qid else None, linkedQuest=b.get("linkedQuest"), entryScenes=(b.get("entryScenes") or {}).get("scenes"),
                        entryEvidence="client-lua-static (YesNoQuestBattle scene) + client-sheet (QuestBattle row)", layoutRows=len(b.get("layoutRows") or []),
                        layoutParams=[dict(param=r["param"], levelRow=r["levelRowId"], levelType=r["levelType"], bnpcBaseOrObject=r["bnpcBaseOrObject"], position=r["position"])
                                      for r in (b.get("layoutRows") or [])],
                        dataFile="data/original-client/quest-battles/%d.json" % b["questBattleId"], dataFilePresent=b["questBattleId"] in qb_files))
        caps.add("quest-battle")
        for t in tids:
            terr_all.add(t)
        if b["questBattleId"] not in qb_files:
            OPEN("quest-battle-data", f"QuestBattle {b['questBattleId']} (territory {tids}): no data/original-client/quest-battles/{b['questBattleId']}.json; enemy names, waves, actions not authored (blk-qb-enemies covers QB 2-101 only); NPC table rows of the territory(ies): {[(t, len((npc_table(t)[0] or {}).get('npcs', [])), len((npc_table(t)[0] or {}).get('eobjs', []))) for t in tids]} (territory, npcs, eobjs; 0/0 = layout not in the completed index)",
                 questBattleId=b["questBattleId"])
    ics = []
    for i in content["instanceContent"]:
        dref = DUTY_REF.get(i.get("cfcId"))
        ics.append(dict(instanceContentId=i.get("instanceContentId"), cfcId=i.get("cfcId"), name=i.get("name"), territoryId=i.get("territoryId"), dutyRef=dref))
        if dref is None:
            OPEN("duty-data", f"CFC {i.get('cfcId')} {i.get('name')}: not in the c5-sb-duties register (no duty file, final boss BNpcName/placement not bound)", cfcId=i.get("cfcId"))
        elif dref["state"] != "registered-inert":
            OPEN("duty-boss-open", f"CFC {i.get('cfcId')} {i.get('name')}: c5-sb-duties state {dref['state']} ({dref['reason'][:160]})", cfcId=i.get("cfcId"))
        caps.add("instance-duty")
    trade_scenes = [s["scene"] for s in lua["scenes"] if any(x.get("method") == "NpcTrade" for x in s.get("steps", []))]
    cut_scenes = [s["scene"] for s in lua["scenes"] if any(x.get("method") == "PlayCutScene" for x in s.get("steps", []))]
    if d["cutscenes"] or cut_scenes:
        caps.add("cutscene")
    if trade_scenes:
        caps.add("hand-over")
    kinds_q = {k for s in steps_out for k in s["kinds"]}
    if "zone-arrival" in kinds_q:
        caps.add("scene-zone-move")
    for s in steps_out:
        for t in s["targetEnpc"]:
            pass
    terr_all |= {t["id"] for t in d["territories"]}
    unserved = sorted(t for t in terr_all if t not in served)
    for t in unserved:
        OPEN("territory-not-served", f"territory {t} not in data/territories/served-index.json (field/town/indoor served list)", territoryId=t)
    no_table = sorted(t for t in terr_all if npc_table(t)[0] is None)
    closed = sorted(caps - set(SERVED_CAPS))
    # scene actors (present only): script actors with a Level candidate in a quest territory
    scene_actors = []
    for a in d["scriptActors"]:
        cands = a.get("placementCandidates") or []
        if not cands:
            continue
        c0 = [c for c in cands if c["territoryId"] in terr_all] or cands
        pres = [npc_presence(qid, a["id"], c["territoryId"], [c["levelId"]]) for c in c0[:1]]
        scene_actors.append(dict(enpcBaseId=a["id"], name=a["name"] or None, levelRow=c0[0]["levelId"], territoryId=c0[0]["territoryId"], position=round3(c0[0]["position"]),
                                 npcTable=pres[0], evidence="client-sheet Level row (Object = actor)"))
    eventitems = [dict(eventItemId=i["eventItemId"], name=i["name"], instruction=i["instruction"], evidence="client-sheet (Quest params + EventItem sheet)") for i in d["itemsUsed"]]
    for tr in doc["interactions"]:
        pass
    trade = [dict(sequence=m["sequence"], actorDefine=m["actor"]["define"], scenes=[x["scene"] for x in m["scenes"] if x["handsOverItems"]], items=m["tradeItems"])
             for m in doc["interactions"] if m["handsOverItems"]]
    if trade_scenes and not eventitems and not any(t["items"] for t in trade):
        OPEN("hand-over-item", f"NpcTrade in scene(s) {trade_scenes}: no event item in the quest params and no GetNpcTradeItems list; the item handed over is unknown", scenes=trade_scenes)
    if "hand-over" in caps and not eventitems:
        pass
    rw = d["rewards"]
    # step coverage: every non-zero sequence has a step
    seqs_sheet = sorted({t["completesSeq"] for t in d["objectives"]["todos"]} | {0}, key=lambda v: (v == 255, v))
    assert seqs_sheet == all_seqs, (qid, seqs_sheet, all_seqs)
    rq = d["requirements"]
    prev = [dict(id=p["id"], name=p["name"]) for p in rq["previousQuests"]]
    issuer = d["issuer"]; target = d["target"]
    ip = issuer.get("placement") or {}; tp = target.get("placement") or {}
    ent = dict(
        schema="e28-xdef-sb-3-quest/1", lane="xdef-sb-3",
        questId=qid, name=d["name"], nativeId=d["nativeId"], level=rq["classJobLevel"], genre=d["journal"]["genre"], journalCategory=d["journal"]["category"],
        groups=["msq:stormblood"],
        chain=dict(position=pos_of[qid], of=len(ids_all), slice=SLICE, orderKey=ordkey[qid], label="client-sheet ScenarioTree order key (data/story/msq/chain.json)"),
        requirements=dict(categoryName=rq["classJobCategory"]["name"], categoryId=rq["classJobCategory"]["id"], startClassJobId=None, previous=[p["id"] for p in prev],
                          previousNames=[p["name"] for p in prev], previousJoin=rq["previousQuestJoinMeaning"], questLock=rq["questLock"], acceptChecks=rq["acceptChecks"],
                          classJobLevel=rq["classJobLevel"], evidence="client-sheet"),
        issuer=dict(enpcBaseId=issuer["id"], name=issuer["name"], territoryId=ip.get("territoryId"), levelRow=ip.get("levelId"), position=round3(ip.get("position")),
                    evidence="client-sheet", npcTable=npc_presence(qid, issuer["id"], ip.get("territoryId"), [ip.get("levelId")])),
        receiver=dict(enpcBaseId=target["id"], name=target["name"], kind="EObj" if 2000000 <= target["id"] < 3000000 else "ENpcResident",
                      territoryId=tp.get("territoryId"), levelRow=tp.get("levelId"), position=round3(tp.get("position")), evidence="client-sheet",
                      npcTable=(eobj_presence(target["id"], tp.get("territoryId"), tp.get("levelId")) if 2000000 <= target["id"] < 3000000
                                else npc_presence(qid, target["id"], tp.get("territoryId"), [tp.get("levelId")]))),
        steps=steps_out,
        sceneActors=scene_actors,
        zone=dict(territoryParams=content["territoryParams"], popRanges=[dict(instruction=p["instruction"], levelRow=p["id"], territoryId=(p.get("levelRow") or {}).get("territoryId"),
                                                                            position=round3((p.get("levelRow") or {}).get("position"))) for p in content["popRanges"]],
                  aetherytes=content["aetherytes"], evidence="client-sheet (Quest params -> TerritoryType / Level)"),
        items=dict(eventItems=eventitems, tradeScenes=trade_scenes, trade=trade, eventItemVars=doc["eventItemVars"],
                   rewards=dict(gil=rw["gil"], expFactor=rw["expFactor"], items=rw["items"], optionalItems=rw["optionalItems"], currency=rw["currency"], emote=rw["emote"],
                                action=rw["action"], generalActions=rw["generalActions"], systemReward=rw["systemReward"], instanceContentUnlock=rw["instanceContentUnlock"],
                                unlocks=rw["unlocks"], evidence="client-sheet")),
        instances=dict(questBattles=qbs, instanceContent=ics, label="referenced by id; duty files are owned by c5-sb-duties (register.json FINAL), not authored here"),
        cutscenes=[dict(instruction=c["instruction"], cutsceneId=c["cutsceneId"], path=c["path"], evidence="client-sheet Cutscene row") for c in d["cutscenes"]],
        sceneDispatch=dict(map="scenes/%d.json" % qid, schema="original-client-quest-scenes/1", method="side-north pipeline (QuestListenerParams slots + Lua scene runs, monotone alignment)",
                           confidenceCounts=dict(collections.Counter(m["confidence"] for m in doc["interactions"])),
                           isAcceptPins=sum(1 for m in doc["interactions"] if m.get("isAcceptPin")), readiness=doc["readiness"],
                           unusedScenes=doc["unusedScenes"], noScene=[dict(sequence=n["sequence"], actor=n["actor"], stepType=n["stepType"]) for n in doc["noScene"]],
                           crossCheck=cc, rule="pinned = structure | join | order-exact | reference | e28 isAcceptPin; plain order-dp is a candidate, never a pin"),
        capabilities=sorted(caps), closedCapabilities=closed, servedCapabilities=SERVED_CAPS,
        territories=dict(all=sorted(terr_all), notServed=unserved, withoutNpcTable=no_table),
        definition=dict(complete=not open_items, openCount=len(open_items), open=open_items,
                        note="open = a datum the definition lacks; playGates = what the served surface lacks before the quest can run"),
        playGates=dict(closedCapabilities=closed, territoriesNotServed=unserved, territoriesWithoutNpcTable=no_table, items=gates),
        e28=dict(lane="xdef-sb-3", status="engineering data; never seen in the client", registered=False, supersedes="work/e27/lanes/x-sb-3 (inventory, draft definitions and scene maps of this id; folder e27-x-sb-3)"),
    )
    definitions[qid] = ent
    doc2 = dict(doc)
    doc2["e28"] = dict(lane="xdef-sb-3", crossCheck=cc, note="pipeline scene map; confidence fields are the pipeline values (work/lane-scenes/PATCH.md); e28IsAcceptPin marks an extra pin of an order-dp interaction; remaining order-dp interactions are candidates only")
    scene_docs[qid] = doc2
    inventory.append(dict(id=qid, name=d["name"], position=pos_of[qid], level=rq["classJobLevel"], previous=[p["id"] for p in prev], capabilities=sorted(caps),
                          closedCapabilities=closed, openKinds=dict(collections.Counter(o["kind"] for o in open_items)), openCount=len(open_items),
                          territories=sorted(terr_all), unservedTerritories=unserved, withoutNpcTable=no_table, questBattles=[b["questBattleId"] for b in qbs],
                          confidence=dict(collections.Counter(m["confidence"] for m in doc["interactions"]))))
    print(qid, d["name"], "open", len(open_items), dict(collections.Counter(o["kind"] for o in open_items)))

for qid in SLICE_IDS:
    W(f"{qid}.json", definitions[qid])
    W(f"scenes/{qid}.json", scene_docs[qid])

# ------------------------------------------------------------------ register
terr_rows = {}
for e in inventory:
    for t in e["territories"]:
        terr_rows.setdefault(t, []).append(e["id"])
tt = B.rd("TerritoryType")
pn = B.rd("PlaceName", schema=False, want={"Column0"})
trows = []
for t in sorted(terr_rows):
    row = tt.get(t, {})
    tb, src = npc_table(t)
    trows.append(dict(territoryId=t, name=(pn.get(row.get("PlaceName"), {}) or {}).get("Column0") or None, bg=row.get("Name"), served=served.get(t), npcTable=src,
                      npcRows=len(tb["npcs"]) if tb else 0, eobjRows=len(tb.get("eobjs", [])) if tb else 0, spawnFile=t in spawn_files, quests=terr_rows[t]))
register = dict(
    schema="e28-xdef-sb-3-register/1", lane="xdef-sb-3", registered=False, enabled=False, live=False,
    note="Inert definitions. Nothing reads data/original-client/quests/e28-xdef-sb-3 (no recursive loader of data/original-client/quests).",
    slice=dict(expansion=EXPANSION, number=SLICE, of=4, sizes=SIZES, total=len(ids_all), firstPosition=start + 1, lastPosition=start + len(SLICE_IDS), ids=SLICE_IDS,
               nextSliceFirst=NEXT_FIRST, joins={str(q["id"]): q["prev"] for q in hw[start:start + SIZES[SLICE - 1]] if len(q["prev"]) > 1 and q["prevJoin"] == "all"},
               knownProblems=dict(
                   q67150="not in this slice: Heavensward quest (position 35 of the Heavensward chain, owned by xdef-hw-1); it never appears in the 紅蓮解放者 chain",
                   q67181="not in this slice: Heavensward quest (chain position 70, owned by the xdef-hw lane that covers position 70); no Stormblood id is affected",
                   q68498="chain position %d of 162 = LAST quest of this slice (83-123, floor-39 sizes [41,41,41,39]); defined HERE. x-sb-3 (inventory only) and x-sb-4 (ceil slices) also list it; a definition of 68498 must be merged from exactly one lane: this one" % pos_of.get(68498, -1))),
    servedCapabilities=SERVED_CAPS,
    npcOverlay="blk-npcs-sb patch (work/e27/lanes/blk-npcs-sb/blk-npcs-sb.patch) applied in scratch; every npcTable presence claim in the definitions assumes it is merged",
    quests=[dict(id=e["id"], name=e["name"], file=f"{e['id']}.json", sceneMap=f"scenes/{e['id']}.json", position=e["position"], level=e["level"], previous=e["previous"],
                 capabilities=e["capabilities"], closedCapabilities=e["closedCapabilities"], openCount=e["openCount"], openKinds=e["openKinds"],
                 definitionComplete=e["openCount"] == 0) for e in inventory],
    territories=trows,
    totals=dict(quests=len(inventory), definitionComplete=sum(1 for e in inventory if e["openCount"] == 0), openItems=sum(e["openCount"] for e in inventory),
                openByKind=dict(collections.Counter(k for e in inventory for k, n in e["openKinds"].items() for _ in range(n)))),
    merge=["git apply the blk-npcs-sb patch first (NPC tables for 612 614 620 621 622 628 635 639 and the other Stormblood territories); optional, read-only references: blk-qb-enemies and c5-sb-duties FINAL patches",
           "git apply work/e27/lanes/xdef-sb-3/0001-e28-xdef-sb-3.patch (new files only)",
           "run: python -I -B -X utf8 data/original-client/quests/e28-xdef-sb-3/check.py [repo root]",
           "do NOT also merge work/e27/lanes/x-sb-3 as definitions (folder e27-x-sb-3 holds 9 earlier drafts; superseded by definitions + scenes/<id>.json here; folders differ so both coexist as inert data)",
           "68498 is defined only here; x-sb-4 / xdef-sb-4 must not define it again"])
W("register.json", register)
for f in ("check.py", "test_check.py"):
    shutil.copyfile(LANE / "src" / f, OUT / f)
json.dump(inventory, open(WORK / "inventory.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("slice", SLICE_IDS[0], "..", SLICE_IDS[-1], "defined", len(definitions), "complete", register["totals"]["definitionComplete"], "open", register["totals"]["openItems"])
