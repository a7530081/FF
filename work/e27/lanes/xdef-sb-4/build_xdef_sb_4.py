"""E28 lane xdef-sb-4: full quest definitions for Stormblood main story slice 4 of 4 (x-sb-4 slicing: chain positions 123-162, 68498 .. 68721).

Usage (venv python, -I -B -X utf8):
    build_xdef_sb_4.py <repo root> <stage dir outside the repo> <npc overlay root>
<npc overlay root> = a directory holding data/original-client/npcs/*.json made by applying the blk-npcs-sb patch in scratch
(git apply --directory=<overlay> .../blk-npcs-sb/blk-npcs-sb.patch); tables found there win over the repo's.
Writes only under <stage>/data/original-client/quests/e28-xdef-sb-4/ (definitions, scenes/, register.json, check.py, test_check.py).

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
REL = "data/original-client/quests/e28-xdef-sb-4"
OUT = STAGE / REL
WORK = STAGE / "_work"
if str(STAGE).lower().startswith(str(ROOT).lower()):
    sys.exit("stage dir must be outside the repo")
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "scenes").mkdir(exist_ok=True)
WORK.mkdir(parents=True, exist_ok=True)
EXPANSION = "紅蓮解放者"
SIZES = [41, 41, 40, 40]   # x-sb-4 divmod slicing: slice 4 = positions 123-162 (includes 68498)
SLICE = 4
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
NEXT_FIRST = None   # last slice
assert SLICE_IDS[0] == 68498 and SLICE_IDS[-1] == 68721 and len(SLICE_IDS) == 40

# ------------------------------------------------------------------ served surface
ef = (ROOT / "work/original-client-run/event_flow.py").read_text(encoding="utf-8")
front_caps = set(re.findall(r"'([a-z-]+)'", re.search(r"^SUPPORTED_CAPABILITIES = \{([^}]*)\}", ef, re.M).group(1)))
cs = (ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
rules_caps = set(re.findall(r'"([a-z-]+)"', re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}", cs).group(1)))
assert front_caps == rules_caps
SERVED_CAPS = sorted(front_caps)
si = J("data/territories/served-index.json")["territories"]
served = {e["territoryId"]: e["served"] for e in si.values() if isinstance(e.get("served"), str)}
spawn_files = {int(p.stem) for p in (ROOT / "data/original-client/spawns").glob("*.json") if p.stem.isdigit()}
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


def area_presence(qid, base, terr):
    """Area-target NPC: the sheet gives only a type-51 search area, not a Level row. Every table row of this base in the territory that is standing or
    quest-gated for this quest is listed; the match is INFERRED (base id only) and `ambiguous` when several instances qualify."""
    tb, src = npc_table(terr) if terr else (None, None)
    if tb is None:
        return dict(status="no-npc-table", territory=terr)
    rows = [n for n in tb["npcs"] if n["enpcBaseId"] == base]
    if not rows:
        return dict(status="not-in-table", table=src, territory=terr)
    ok = [n for n in rows if n["spawn"]["policy"] == "standing" or qid in n["spawn"].get("questIds", [])]
    if not ok:
        return dict(status="placed-not-gated-for-quest", table=src, territory=terr, instances=[n.get("instanceId") for n in rows][:8])
    return dict(status="ok", table=src, territory=terr, match="INFERRED: base id only (the sheet gives a search area, not a Level row)", ambiguous=len(ok) > 1,
                instances=[dict(instanceId=n.get("instanceId"), policy=n["spawn"]["policy"], position=round3(n.get("position"))) for n in ok][:6])


def eobj_presence(base, terr, level, level_type=None):
    """EObj base in the territory table. A Level type-45 row must match the table instanceId exactly; a type-51 row is a search/reach area
    (no instance of its own), so the base being placed anywhere in the table is accepted and labelled INFERRED."""
    r = _eobj_presence(base, terr, level)
    if r["status"] == "base-present-other-instance" and level_type == 51:
        r = dict(r, status="ok-area-by-base", match="INFERRED: Level row %s is a type-51 area, not an object instance; EObj base placed in the territory table" % level)
    return r


def _eobj_presence(base, terr, level):
    tb, src = npc_table(terr) if terr else (None, None)
    if tb is None:
        return dict(status="no-npc-table", territory=terr)
    rows = [e for e in tb.get("eobjs", []) if e.get("eobjBaseId") == base]
    if not rows:
        return dict(status="not-in-table", table=src, territory=terr)
    exact = [e for e in rows if e.get("instanceId") == level]
    return dict(status="ok" if exact else "base-present-other-instance", table=src, territory=terr, rows=len(rows), instanceMatch=bool(exact))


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
CFC = B.rd("ContentFinderCondition")


def duty_data(cfc):
    """Where the duty body for a CFC id lives: repo HEAD file, or a sibling lane patch (not merged), or none. Evidence = file listing only."""
    if (ROOT / f"data/original-client/duties/cfc-{cfc}.json").exists():
        return dict(status="at-HEAD", file=f"data/original-client/duties/cfc-{cfc}.json")
    pp = ROOT / "work/e27/lanes/c5-sb-duties/c5-sb-duties.patch"
    if pp.exists() and f"+++ b/data/original-client/duties/e27-sb/cfc-{cfc}.json" in pp.read_text(encoding="utf-8"):
        return dict(status="in-lane-patch-not-merged", lane="c5-sb-duties", file=f"data/original-client/duties/e27-sb/cfc-{cfc}.json")
    stp = ROOT / "work/e27/lanes/c5-sb-duties/STATUS.md"
    if stp.exists():
        for ln in stp.read_text(encoding="utf-8").splitlines():
            if ln.startswith("| %d |" % cfc):
                return dict(status="held-in-c5-sb-duties-status", lane="c5-sb-duties", file="work/e27/lanes/c5-sb-duties/STATUS.md",
                            note="no duty file written by that lane; its table row: " + " ".join(ln.split()))
    return dict(status="absent", note="no duty file at HEAD or in the c5-sb-duties patch or STATUS table")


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
    eb = (enemy_bind.get(str(qid)) or {}).get("enemies", {})
    todo_text = {t["key"]: t for t in d["text"]["todo"]}
    journal = {t["key"]: t for t in d["text"]["journal"]}
    open_items = []
    gates = []

    def OPEN(kind, datum, **kw):
        open_items.append(dict(kind=kind, datum=datum, **kw))

    # alternative head scenes of the sibling lane x-sb-4 (e27 drafts carry no scene maps, so normally empty), keyed by (sequence, actor define)
    alt_p = OVERLAY / f"data/original-client/quests/e27-x-sb-4/scenes/{qid}.json"
    alt = {}
    if alt_p.exists():
        for ai in json.loads(alt_p.read_text(encoding="utf-8"))["interactions"]:
            alt[(ai["sequence"], ai["actor"].get("define"))] = dict(headScene=ai["headScene"], confidence=ai["confidence"], lane="x-sb-4")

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
                    # the todo asks the player to find this NPC inside a Level type-51 search area; the NPC has no Level row of its own
                    ar = [x for x in t["levelDetails"] if x["levelType"] == 51]
                    k = (a["id"], "area", ar[0]["levelId"] if ar else None)
                    if k in seen_npc:
                        continue
                    seen_npc.add(k)
                    A0 = ar[0] if ar else None
                    pres = area_presence(qid, a["id"], A0["territoryId"]) if A0 else dict(status="no-area-row")
                    tnpc.append(dict(enpcBaseId=a["id"], name=a.get("name"), territoryId=A0["territoryId"] if A0 else None, levelRow=None,
                                     areaLevelRow=A0["levelId"] if A0 else None, areaPosition=round3(A0["position"]) if A0 else None,
                                     areaRadius=A0["radius"] if A0 else None, position=None, role="area-target", todoIndex=t["index"],
                                     evidence="client-sheet (todo area row, Level type 51); the NPC position inside the area is not given by the sheet" if A0 else "unknown",
                                     npcTable=pres))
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
                                      npcTable=[eobj_presence(a["id"], x["territoryId"], x["levelId"], x["levelType"]) for x in rows] if rows else [], evidence="client-sheet"))
            for x in t["levelDetails"]:
                if x["levelType"] in (51, 3, 11, 40, 8) and x.get("object") == 0:
                    areas.append(dict(todoIndex=t["index"], levelRow=x["levelId"], territoryId=x["territoryId"], position=round3(x["position"]), radius=x["radius"],
                                      levelType=x["levelType"], evidence="client-sheet"))
        for e_ in teobj:
            for lr_, pr_ in zip(e_["levelRows"], e_["npcTable"]):
                if pr_["status"] not in ("ok", "ok-area-by-base"):
                    OPEN("eobj-not-placed", f"seq {seq} EObj {e_['eobjId']} {e_['name']} Level row {lr_['levelRow']} (type {lr_['levelType']}) territory {lr_['territoryId']}: {pr_['status']}",
                         eobjBaseId=e_["eobjId"], levelRow=lr_["levelRow"], territoryId=lr_["territoryId"])
        for r in tnpc:
            if r.get("territoryId"):
                terr_all.add(r["territoryId"])
            if r["npcTable"]["status"] != "ok":
                OPEN("npc-not-placed", f"seq {seq} {r['role']} ENpcResident {r['enpcBaseId']} {r['name']} Level row {r['levelRow'] or r.get('areaLevelRow')} territory {r['territoryId']}: {r['npcTable']['status']}",
                     enpcBaseId=r["enpcBaseId"], levelRow=r["levelRow"], territoryId=r["territoryId"])
        # kills
        kills = []
        kill_todos = [t for t in td if "kill" in t["kinds"]]
        killrecs = rs.get("kill") or []
        groups = collections.OrderedDict()
        for kr in killrecs:
            groups.setdefault(kr["bnpcBaseId"], []).append(kr)
        for base, krs in groups.items():
            rows = {}
            for kr in krs:
                lr = kr.get("layoutLevelRowDetail") or {}
                rows[kr.get("layoutLevelRow")] = dict(levelRow=kr.get("layoutLevelRow"), territoryId=lr.get("territoryId"), position=round3(lr.get("position")),
                                                       radius=lr.get("radius"), levelType=lr.get("levelType"), evidence="client-sheet Level row (type 9, Object = BNpcBase)")
            # which todo? the enemy-bindings join (ENEMYn -> todo index) by Level row
            tidx = None
            for e in eb.values():
                if e.get("bnpcBaseId") == base or e.get("bNpcBaseId") == base:
                    tidx = (e.get("todo") or {}).get("index")
                    break
            todo = todos.get(tidx) if tidx is not None else (kill_todos[0] if len(kill_todos) == 1 else None)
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
            lcv = sorted({r["conditionValue"] for kr in krs for r in kr.get("rawListenerRows", []) if r["listener"] == base and r["conditionType"] == 1})
            if len(names) == 1 and lcv and nm_basis and nm_basis.startswith("quest TODO text macro"):
                nm_basis += "; Quest sheet listener ConditionValue (type 1) %s %s the macro id" % (lcv, "equals" if lcv == [names[0]["bnpcNameId"]] else "DIFFERS FROM")
            bound = len(names) == 1 and nm_basis and nm_basis.startswith("quest TODO text macro")
            uniq_text = len(names) == 1 and nm_basis and nm_basis.startswith("plain")
            status = "bound-text-macro" if bound else ("candidate-unique-text-name" if uniq_text else ("ambiguous" if names else "unresolved"))
            obs = []
            if not bound:
                qterrs = sorted({r["territoryId"] for r in rows.values() if r["territoryId"]} | {t["id"] for t in d["territories"]})
                ebn = [e for e in eb.values() if (e.get("bnpcBaseId") == base or e.get("bNpcBaseId") == base) and str(e.get("status", "")).startswith("name-bound")]
                if ebn and ebn[0].get("bnpcNameId"):
                    nid = ebn[0]["bnpcNameId"]
                    names = [dict(bnpcNameId=nid, name=sheet_name("BNpcName", nid))]
                    nm_basis = "data/story/quests/enemy-bindings.json status %s (spawn capture join), name re-read from the TC BNpcName sheet" % ebn[0]["status"]
                    status = "bound-reference-binding"
                else:
                    obs = observed_names(base, qterrs)
                    inq = [e for e in obs if e["inQuestTerritory"]]
                    if len(inq) == 1:
                        names = [dict(bnpcNameId=inq[0]["bnpcNameId"], name=inq[0]["name"])]
                        nm_basis = ("community runtime observations (world-evidence-pack mappy_actor_observations / HP observations, %d rows, territories %s): BNpcBase %d carries exactly one "
                                    "BNpcName in the quest territory; name text from the TC BNpcName sheet; reference-derived, not seen in the TC client") % (inq[0]["observations"], inq[0]["territories"], base)
                        status = "bound-reference-observation"
                    elif len(obs) > 1 or len(inq) > 1:
                        names = [dict(bnpcNameId=e["bnpcNameId"], name=e["name"]) for e in obs]
                        nm_basis = "several BNpcName ids observed on this BNpcBase; not unique"
                        status = "ambiguous"
            kills.append(dict(bnpcBaseId=base, qty=(todo or {}).get("qty") if todo else None, todoIndex=tidx if tidx is not None else (todo or {}).get("index"),
                              names=names, nameStatus=status, nameEvidence=nm_basis, observedNames=obs, listenerConditionValues=lcv,
                              placement=dict(levelRows=list(rows.values()), instances=len(rows), evidence="client-sheet Level rows (type 9)"),
                              spawnFile={str(t): (t in spawn_files) for t in sorted({r["territoryId"] for r in rows.values() if r["territoryId"]})},
                              bindingReference=dict(file="data/story/quests/enemy-bindings.json", status=[e.get("status") for e in eb.values() if e.get("bnpcBaseId") == base][:1])))
            if status not in ("bound-text-macro", "bound-reference-binding", "bound-reference-observation"):
                OPEN("kill-name-open", f"seq {seq} BNpcBase {base} (todo {kills[-1]['todoIndex']}): BNpcName not bound ({status}); Level rows {[r for r in rows]}",
                     bnpcBaseId=base, status=status, candidates=names)
        for t in td:
            if "kill" in t["kinds"] and not killrecs:
                OPEN("kill-target-open", f"seq {seq} todo {t['index']} {t['text']}: no BNpcBase listener row in the Quest sheet (enemy group 5000000 or use-action)", todoIndex=t["index"])
        # scenes / interactions
        its = interactions_by_seq.get(seq, [])
        inter_out = []
        for m in its:
            pinned = m["confidence"] in ("structure", "join", "order-exact", "reference")
            inter_out.append(dict(actorId=m["actor"]["id"], actorName=m["actor"]["name"], actorDefine=m["actor"]["define"], listenerKind=m["actor"]["listenerKind"],
                                  trigger=m["trigger"], headScene=m["headScene"], scenes=[x["scene"] for x in m["scenes"]], sceneRoles=[x["role"] for x in m["scenes"]],
                                  confidence=m["confidence"], basis=m["basis"], pinned=pinned, completesStep=m["completesStep"],
                                  nextSequenceOnComplete=m["nextSequenceOnComplete"], playPlan=m["playPlan"], hasCutscene=m["hasCutscene"],
                                  needsFadeOrZoneMove=m["needsFadeOrZoneMove"], handsOverItems=m["handsOverItems"], tradeItems=m["tradeItems"],
                                  startsQuestBattle=m["startsQuestBattle"]))
            a_alt = alt.get((seq, m["actor"]["define"]))
            if a_alt and a_alt["headScene"] != m["headScene"]:
                inter_out[-1]["alternativeHeadScene"] = a_alt
            if not pinned:
                OPEN("scene-pin-open", f"seq {seq} actor {m['actor']['name']} ({m['actor']['define']}): alignment is order-dp only, candidate scene run {[x['scene'] for x in m['scenes']]}"
                     + (f"; lane x-sb-4 puts scene {a_alt['headScene']}" if a_alt and a_alt["headScene"] != m["headScene"] else ""),
                     sequence=seq, actorId=m["actor"]["id"], candidateScenes=[x["scene"] for x in m["scenes"]],
                     **({"alternativeCandidate": a_alt} if a_alt and a_alt["headScene"] != m["headScene"] else {}))
        need_scene = [x for x in td if ("talk" in x["kinds"] or "interact-eobj" in x["kinds"]) and "kill" not in x["kinds"]]
        if seq in doc["readiness"]["stepsWithoutMapping"] or (seq in (255,) and seq in doc["readiness"]["stepsWithoutMapping"]):
            OPEN("scene-pin-open", f"seq {seq}: no interaction aligned to a scene (listener rows vs scene runs); unused scenes {[u['scene'] for u in doc['unusedScenes']]}", sequence=seq,
                 candidateScenes=[u["scene"] for u in doc["unusedScenes"]])
        jt = (journal.get("SEQ_%02d" % seq_ordinal[seq]) or {}).get("text")
        steps_out.append(dict(
            seq=seq, type=rs["type"], alsoTypes=rs.get("alsoTypes", []), kinds=kinds, journalText=jt,
            journalKey="SEQ_%02d" % seq_ordinal[seq], journalMapping="INFERRED: nn-th distinct sequence ascending, 255 last (same rule as work/quest-data/build_quest_steps.py)",
            todos=[dict(index=t["index"], text=t["text"], qty=t["qty"],
                        textMacros=t["textMacros"]) for t in td],
            counters=[dict(todoIndex=x["todoIndex"], var=(x.get("luaCounter") or {}).get("var"), max=(x.get("luaCounter") or {}).get("max"), label="client-lua-static")
                      for x in (rs.get("todos") or [])],
            targetEnpc=tnpc, targetEobj=teobj, kills=kills, areaRows=areas, interactions=inter_out,
            scenes=[dict(scene=s, role=ro) for i in inter_out for s, ro in zip(i["scenes"], i["sceneRoles"])]))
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
        cfc_rows = [dict(cfcId=k, name=v["Name"], territoryType=v["TerritoryType"])
                    for k, v in CFC.items() if v.get("ContentType") == 7 and v.get("Content") == b["questBattleId"]]
        b = dict(b)
        if not b["territoryIds"] and cfc_rows:
            b["territoryIds"] = sorted({r["territoryType"] for r in cfc_rows})
        qbs.append(dict(questBattleId=b["questBattleId"], territoryIds=b["territoryIds"], linkedQuest=b.get("linkedQuest"), entryScenes=(b.get("entryScenes") or {}).get("scenes"),
                        entryEvidence="client-lua-static (YesNoQuestBattle scene) + client-sheet (QuestBattle row)", contentFinder=cfc_rows, contentFinderEvidence="client-sheet ContentFinderCondition: ContentType 7 (quest battle) and Content = QuestBattle id",
                        layoutRows=len(b.get("layoutRows") or []),
                        layoutParams=[dict(param=r["param"], levelRow=r["levelRowId"], levelType=r["levelType"], bnpcBaseOrObject=r["bnpcBaseOrObject"], position=r["position"])
                                      for r in (b.get("layoutRows") or [])],
                        dataFile="data/original-client/quest-battles/%d.json" % b["questBattleId"], dataFilePresent=b["questBattleId"] in qb_files))
        caps.add("quest-battle")
        for t in b["territoryIds"]:
            terr_all.add(t)
        if b["questBattleId"] not in qb_files:
            OPEN("quest-battle-data", f"QuestBattle {b['questBattleId']} (territory {b['territoryIds']}): no data/original-client/quest-battles/{b['questBattleId']}.json; enemy names, waves, actions not authored (blk-qb-enemies covers QB 2-101 only)",
                 questBattleId=b["questBattleId"])
    ics = []
    for i in content["instanceContent"]:
        ics.append(dict(instanceContentId=i.get("instanceContentId"), cfcId=i.get("cfcId"), name=i.get("name"), territoryId=i.get("territoryId"),
                        contentType=i.get("contentType"), levelRequired=i.get("levelRequired"), dutyData=duty_data(i.get("cfcId"))))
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
    # capability basis (every token with the reason it is required)
    cap_basis = collections.defaultdict(list)

    def CAP(tok, why):
        caps.add(tok)
        if why not in cap_basis[tok]:
            cap_basis[tok].append(why)
    for s in steps_out:
        for kd in s["kinds"]:
            if kd == "interact-eobj":
                CAP("eobj-interact", "seq %s: todo targets an EObj / Level area (client-sheet)" % s["seq"])
            elif kd == "kill":
                CAP("event-enemies", "seq %s: todo kills BNpcBase rows (client-sheet)" % s["seq"])
        if s["areaRows"]:
            CAP("eobj-interact", "seq %s: todo is a Level type-51 area (reach/search area) (client-sheet)" % s["seq"])
    for m in doc["interactions"]:
        if m["needsFadeOrZoneMove"]:
            CAP("scene-zone-move", "seq %s scene %s fades out without a fade-in (client-lua-static; mapper rule needsFadeOrZoneMove)" % (m["sequence"], m["headScene"]))
    if content["territoryParams"]:
        CAP("scene-zone-move", "quest has TERRITORYTYPE params %s (client-sheet)" % content["territoryParams"])
    for t in d["objectives"]["todos"]:
        if t["standingBy"]:
            CAP("event-npc", "todo %d standingBy flag %s (client-sheet; INFERRED mapping to event-npc)" % (t["index"], t["standingBy"]))
        if t["text"].startswith("將〔") and "交給" in t["text"]:
            CAP("hand-over", "todo %d text: %s (client-sheet)" % (t["index"], t["text"]))
        if "裝備" in t["text"]:
            CAP("equip-objective", "todo %d text: %s (client-sheet); no front or rules path" % (t["index"], t["text"]))
    if d["cutscenes"] or cut_scenes:
        CAP("cutscene", "Quest CUT params %d, PlayCutScene in scenes %s" % (len(d["cutscenes"]), cut_scenes))
    if trade_scenes:
        CAP("hand-over", "NpcTrade in scene(s) %s (client-lua-static)" % trade_scenes)
    if content["instanceContent"]:
        CAP("instance-duty", "INSTANCEDUNGEON params (client-sheet)")
    if rec["questBattles"]:
        CAP("quest-battle", "QUESTBATTLE params (client-sheet)")
    closed = sorted(caps - set(SERVED_CAPS))
    terr_all |= {t["id"] for t in d["territories"]}
    unserved = sorted(t for t in terr_all if t not in served)
    for t in unserved:
        gates.append(dict(kind="zone-not-served", datum=f"territory {t} not in data/territories/served-index.json (zone terrain/collision not converted; runtime gate, not a definition datum)", territoryId=t))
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
    for n_ in doc["noScene"]:
        OPEN("scene-none", f"seq {n_['sequence']} actor {n_['actor'].get('name')} ({n_['actor'].get('define')}): listener row with no candidate scene in the script (unused scenes {[u['scene'] for u in doc['unusedScenes'] if u['role'] != 'empty-handler']})",
             sequence=n_["sequence"], actorId=n_["actor"]["id"])
    for u_ in doc["unusedScenes"]:
        if u_["role"] != "empty-handler":
            OPEN("scene-unused", f"scene {u_['scene']} ({u_['role']}) of the decoded script is not dispatched to any (sequence, actor)", scene=u_["scene"], sceneRole=u_["role"])
    for v_ in cc["violations"]:
        OPEN("hook-order-violation", f"seq {v_['sequence']} {v_['actorDefine']} head scene {v_['scene']} ({v_['confidence']}): its position contradicts the IsAcceptEvent hook order", sequence=v_["sequence"],
             actorDefine=v_["actorDefine"], scene=v_["scene"])
    # step coverage: every non-zero sequence has a step
    seqs_sheet = sorted({t["completesSeq"] for t in d["objectives"]["todos"]} | {0}, key=lambda v: (v == 255, v))
    assert seqs_sheet == all_seqs, (qid, seqs_sheet, all_seqs)
    rq = d["requirements"]
    prev = [dict(id=p["id"], name=p["name"]) for p in rq["previousQuests"]]
    issuer = d["issuer"]; target = d["target"]
    ip = issuer.get("placement") or {}; tp = target.get("placement") or {}
    _rp = (eobj_presence(target["id"], (target.get("placement") or {}).get("territoryId"), (target.get("placement") or {}).get("levelId"), None)
           if target["id"] >= 2000000 else npc_presence(qid, target["id"], (target.get("placement") or {}).get("territoryId"), [(target.get("placement") or {}).get("levelId")]))
    if _rp["status"] not in ("ok", "ok-area-by-base") and not any(o.get("enpcBaseId") == target["id"] for o in open_items):
        OPEN("npc-not-placed", f"receiver {target['name']} base {target['id']} Level row {(target.get('placement') or {}).get('levelId')}: {_rp['status']}", enpcBaseId=target["id"])
    ent = dict(
        schema="e28-xdef-sb-4-quest/1", lane="xdef-sb-4",
        questId=qid, name=d["name"], nativeId=d["nativeId"], level=rq["classJobLevel"], genre=d["journal"]["genre"], journalCategory=d["journal"]["category"],
        groups=["msq:stormblood"],
        chain=dict(position=pos_of[qid], of=len(ids_all), slice=SLICE, orderKey=ordkey[qid], label="client-sheet ScenarioTree order key (data/story/msq/chain.json)"),
        requirements=dict(categoryName=rq["classJobCategory"]["name"], categoryId=rq["classJobCategory"]["id"], startClassJobId=None, previous=[p["id"] for p in prev],
                          previousNames=[p["name"] for p in prev], previousJoin=rq["previousQuestJoinMeaning"], questLock=rq["questLock"], acceptChecks=rq["acceptChecks"],
                          classJobLevel=rq["classJobLevel"], evidence="client-sheet"),
        issuer=dict(enpcBaseId=issuer["id"], name=issuer["name"], territoryId=ip.get("territoryId"), levelRow=ip.get("levelId"), position=round3(ip.get("position")),
                    evidence="client-sheet", npcTable=npc_presence(qid, issuer["id"], ip.get("territoryId"), [ip.get("levelId")])),
        receiver=dict(enpcBaseId=target["id"], name=target["name"], territoryId=tp.get("territoryId"), levelRow=tp.get("levelId"), position=round3(tp.get("position")),
                      evidence="client-sheet", kind="EObj" if target["id"] >= 2000000 else "ENpcResident",
                      npcTable=(eobj_presence(target["id"], tp.get("territoryId"), tp.get("levelId"), tp.get("levelType")) if target["id"] >= 2000000
                                else npc_presence(qid, target["id"], tp.get("territoryId"), [tp.get("levelId")]))),
        journal=dict(rows=[dict(key=t["key"], text=t["text"]) for t in d["text"]["journal"]],
                     note="client-sheet Quest text rows SEQ_nn; a step without a row has journalText null (the sheet carries no per-step journal line for it)"),
        steps=steps_out,
        sceneActors=scene_actors,
        zone=dict(territoryParams=content["territoryParams"], popRanges=[dict(instruction=p["instruction"], levelRow=p["id"], territoryId=(p.get("levelRow") or {}).get("territoryId"),
                                                                            position=round3((p.get("levelRow") or {}).get("position"))) for p in content["popRanges"]],
                  aetherytes=content["aetherytes"], evidence="client-sheet (Quest params -> TerritoryType / Level)"),
        items=dict(eventItems=eventitems, tradeScenes=trade_scenes, trade=trade, eventItemVars=doc["eventItemVars"],
                   rewards=dict(gil=rw["gil"], expFactor=rw["expFactor"], items=rw["items"], optionalItems=rw["optionalItems"], currency=rw["currency"], emote=rw["emote"],
                                action=rw["action"], generalActions=rw["generalActions"], systemReward=rw["systemReward"], instanceContentUnlock=rw["instanceContentUnlock"],
                                unlocks=rw["unlocks"], evidence="client-sheet")),
        instances=dict(questBattles=qbs, instanceContent=ics, label="referenced by id; no duty data authored here"),
        cutscenes=[dict(instruction=c["instruction"], cutsceneId=c["cutsceneId"], path=c["path"], evidence="client-sheet Cutscene row") for c in d["cutscenes"]],
        sceneDispatch=dict(map="scenes/%d.json" % qid, schema="original-client-quest-scenes/1", method="side-north pipeline (QuestListenerParams slots + Lua scene runs, monotone alignment)",
                           confidenceCounts=dict(collections.Counter(m["confidence"] for m in doc["interactions"])), readiness=doc["readiness"],
                           unusedScenes=doc["unusedScenes"], noScene=[dict(sequence=n["sequence"], actor=n["actor"], stepType=n["stepType"]) for n in doc["noScene"]],
                           crossCheck=cc, rule="pinned = structure | join | order-exact | reference; order-dp is a candidate, never a pin"),
        capabilities=sorted(caps), capabilityBasis={k: v for k, v in sorted(cap_basis.items())}, closedCapabilities=closed, servedCapabilities=SERVED_CAPS,
        territories=dict(all=sorted(terr_all), notServed=unserved, withoutNpcTable=no_table),
        definition=dict(complete=not open_items, openCount=len(open_items), open=open_items, gates=gates, gateCount=len(gates)),
        e28=dict(lane="xdef-sb-4", status="engineering data; never seen in the client", registered=False, supersedes="work/e27/lanes/x-sb-4 (inventory entry, draft definition if any)"),
    )
    definitions[qid] = ent
    doc2 = dict(doc)
    doc2["e28"] = dict(lane="xdef-sb-4", crossCheck=cc, note="pipeline scene map; confidences as in work/lane-scenes/PATCH.md; order-dp interactions are candidates only")
    scene_docs[qid] = doc2
    inventory.append(dict(id=qid, name=d["name"], position=pos_of[qid], level=rq["classJobLevel"], previous=[p["id"] for p in prev], capabilities=sorted(caps),
                          closedCapabilities=closed, openKinds=dict(collections.Counter(o["kind"] for o in open_items)), openCount=len(open_items), gateTerritories=[g["territoryId"] for g in gates],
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
    schema="e28-xdef-sb-4-register/1", lane="xdef-sb-4", registered=False, enabled=False, live=False,
    note="Inert definitions. Nothing reads data/original-client/quests/e28-xdef-sb-4 (no recursive loader of data/original-client/quests).",
    slice=dict(expansion=EXPANSION, number=SLICE, of=4, sizes=SIZES, total=len(ids_all), firstPosition=start + 1, lastPosition=start + len(SLICE_IDS), ids=SLICE_IDS,
               nextSliceFirst=NEXT_FIRST, joins={},
               knownProblems=dict(
                   q67150="Heavensward quest (chain position 35 of 138, xdef-hw-1 slice), not a Stormblood chain quest; not in this slice",
                   q67181="Heavensward quest (xdef-hw lanes), not in this slice",
                   q68498="chain position 123 of 162 = FIRST quest of this slice under the x-sb-4 divmod slicing [41,41,40,40]; defined here. xdef-sb-1/2 use sizes [41,41,41,39] (slice 3 = positions 83-123, slice 4 = 124-162), so a lane xdef-sb-3 built on that rule would define it too: the integrator keeps one copy (folders differ; both inert)")),
    servedCapabilities=SERVED_CAPS,
    npcOverlay="blk-npcs-sb patch (blk-npcs-sb.patch) applied in scratch; every npcTable presence claim in the definitions assumes it is merged",
    quests=[dict(id=e["id"], name=e["name"], file=f"{e['id']}.json", sceneMap=f"scenes/{e['id']}.json", position=e["position"], level=e["level"], previous=e["previous"],
                 capabilities=e["capabilities"], closedCapabilities=e["closedCapabilities"], openCount=e["openCount"], openKinds=e["openKinds"], gateTerritories=e["gateTerritories"],
                 definitionComplete=e["openCount"] == 0) for e in inventory],
    territories=trows,
    totals=dict(quests=len(inventory), definitionComplete=sum(1 for e in inventory if e["openCount"] == 0), openItems=sum(e["openCount"] for e in inventory),
                openByKind=dict(collections.Counter(k for e in inventory for k, n in e["openKinds"].items() for _ in range(n)))),
    merge=["git apply the blk-npcs-sb patch first (NPC tables for 613 614 621 622 635 and the other Stormblood territories)",
           "git apply work/e27/lanes/xdef-sb-4/0001-e28-xdef-sb-4.patch (new files only)",
           "run: python -I -B -X utf8 data/original-client/quests/e28-xdef-sb-4/check.py [repo root]",
           "work/e27/lanes/x-sb-4 drafts (e27-x-sb-4) are superseded by definitions here; folders differ so both can coexist as inert data"])
W("register.json", register)
for f in ("check.py", "test_check.py"):
    shutil.copyfile(LANE / "src" / f, OUT / f)
json.dump(inventory, open(WORK / "inventory.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("slice", SLICE_IDS[0], "..", SLICE_IDS[-1], "defined", len(definitions), "complete", register["totals"]["definitionComplete"], "open", register["totals"]["openItems"])
