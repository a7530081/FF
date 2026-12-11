"""lane-world-data: out/quest-kills.json — every kill/enemy target of the 2.0 main story (219 quests), the ARR class/job quests and the 21 kill-only first-slice leves:
BNpcName (TC name verbatim), BNpcBase, level, count (+ tag), counter variable, spawn points (+ tier) and the resolution tier.
Inputs read-only: work/lane-msq/out/msq-2.0-plan.json, work/lane-jobquests/out/jobquests-*.json, work/lane-leves/out/first-slice.json,
data/story/quests/quests/<id>.json (per-quest records: ENEMY instruction -> Level row -> capture-bound BNpcName), data/original-client/spawns/<T>.json,
work/spawn_refs/sapphire-620aed1/*.json (3.x spawn captures, reference tier), TC sheets BNpcName/Level, decoded Lua D:/Download/nj4h96/scripts_readable/game_script/quest/.
Count rule (tags): sheet = Quest ToDoQty; script(GetTodoArgs max) = Lua counter max; script(IsAcceptEvent threshold) = comparison constant against the UI8 counter
in the ENEMYk branch; missing otherwise.
Resolution tiers of a name: sheet (listener row ConditionType 1 carries the BNpcName row id / leve slot BNpcName column), reference-bound (per-quest record / capture
instance id with the same BNpcBase and position, Sapphire 3.x, not 7.3-verified), candidate-* (inferred only: base seen with one name in captures, name found in ToDo text),
missing.
"""
import sys, re, glob, collections, os
sys.path.insert(0, "D:/Download/remake/work/lane-world-data/tools")
from common import *
import sh

LUA = Path("D:/Download/nj4h96/scripts_readable/game_script/quest")
names = {k: v["Column0"] for k, v in sh.raw("BNpcName").rows.items() if v.get("Column0")}
lv = level_rows()

# ------------------------------------------------------------------ captures (reference tier)
cap_dir = ROOT / "work/spawn_refs/sapphire-620aed1"
cap_by_iid, base_names, cap_points = {}, collections.defaultdict(collections.Counter), collections.defaultdict(list)
for p in sorted(cap_dir.glob("*.json")):
    if p.name in ("retrieved.json", "w1f1_paths.json"):
        continue
    d = jl(p)
    for layer, grp in d.items():
        for iid, b in grp.get("bnpcs", {}).items():
            bi = b["baseInfo"]
            cap_by_iid[int(iid)] = dict(bg=p.stem, layer=layer, baseId=bi["baseId"], nameId=bi["nameId"], level=bi["level"], position=bi["position"])
            if bi["nameId"]:
                base_names[bi["baseId"]][bi["nameId"]] += 1
            cap_points[(p.stem, bi["baseId"], bi["nameId"])].append(dict(instanceId=int(iid), layer=layer, position=[r4(x) for x in bi["position"]], level=bi["level"]))

# ------------------------------------------------------------------ existing spawn datasets (legacy candidate tier)
spawn_groups = collections.defaultdict(list)       # (territory, nameId) -> [group records]
for f in glob.glob(str(ROOT / "data/original-client/spawns/*.json")):
    b = os.path.basename(f)
    if not b[:-5].isdigit():
        continue
    T = int(b[:-5])
    d = jl(f)
    for a in d.get("ambient", []):
        spawn_groups[(T, a["bnpcName"]["id"]["value"])].append(dict(kind="ambient", groupKey=a["groupKey"], base=a["bnpcBase"]["value"], level=a["levelRange"]["value"], count=a["count"],
                                                                 points=[dict(position=p["position"], level=p["level"], instanceId=p["instanceId"]) for p in a["points"]]))
    for k in ("legacyQuest", "legacyFate", "legacyGuard", "legacyOther"):
        for a in d.get("separate", {}).get(k, []):
            nid = a["bnpcName"]["id"]["value"] if isinstance(a["bnpcName"].get("id"), dict) else a["bnpcName"].get("id")
            spawn_groups[(T, nid)].append(dict(kind=k, groupKey=a["groupKey"], base=a["bnpcBase"]["value"], level=a["levelRange"], count=a["count"],
                                               points=[dict(position=p["position"], level=p["level"], instanceId=p["instanceId"]) for p in a["points"]]))


# ------------------------------------------------------------------ Lua thresholds
def lua_path(native):
    n = native.lower()
    num = int(n.split("_")[1])
    p = LUA / ("%03d" % (num // 100)) / (n + ".txt")
    return p if p.exists() else None


_lua_cache = {}


def lua_counts(native):
    """-> {(seq, enemyIndex): (var, threshold)} from the IsAcceptEvent/IsAnnounce branches, and {(seq?,todoIndex): max} from GetTodoArgs."""
    if native in _lua_cache:
        return _lua_cache[native]
    p = lua_path(native)
    res = dict(thresholds={}, todoMax={}, file=None)
    if p is None:
        _lua_cache[native] = res
        return res
    res["file"] = str(p).replace("\\", "/")
    txt = p.read_text("utf-8", errors="replace").splitlines()
    fn, seq, enemy, var = None, None, None, None
    for ln in txt:
        m = re.match(r"function (\w+)\(", ln)
        if m:
            fn = m.group(1)
            seq = enemy = var = None
            continue
        if fn in ("IsAcceptEvent", "IsAnnounce"):
            m = re.search(r"\(r\d+ == a0\.SEQ_(\d+)\)", ln)
            if m:
                seq, enemy, var = int(m.group(1)), None, None
            m = re.search(r"\(a\d+ == a0\.ENEMY(\d+)\)", ln)
            if m:
                enemy, var = int(m.group(1)), None
            m = re.search(r"GetQuestUI8([A-H][LH])\(", ln)
            if m and enemy is not None:
                var = m.group(1)
            if enemy is not None and var:
                m = re.search(r"\((\d+) <= r\d+\)", ln) or re.search(r"\(r\d+ >= (\d+)\)", ln)
                if m:
                    key = (seq, enemy)
                    res["thresholds"][key] = (var, max(int(m.group(1)), res["thresholds"].get(key, (var, 0))[1]))
        elif fn == "GetTodoArgs":
            m = re.search(r"if not \(a2 == (\d+)\)", ln)
            if m:
                enemy = int(m.group(1))
            m = re.search(r"return r\d+, (\d+)$", ln.strip())
            if m and enemy is not None:
                res["todoMax"][enemy] = int(m.group(1))
    _lua_cache[native] = res
    return res


# ------------------------------------------------------------------ per-quest records
def record(qid):
    p = ROOT / ("data/story/quests/quests/%d.json" % qid)
    return jl(p) if p.exists() else None


def enemy_index(rec):
    """instruction index -> record enemy entry; layoutInstanceId -> entry"""
    by_instr, by_iid = {}, {}
    for e in rec.get("enemies", []):
        m = re.match(r"ENEMY(\d+)", e["instruction"])
        if m:
            by_instr[int(m.group(1))] = e
        if e.get("layoutInstanceId"):
            by_iid[e["layoutInstanceId"]] = e
    return by_instr, by_iid


def rec_todo(rec, lr, base):
    """(todoIndex, text, qty) of the record ToDo whose targets name this Level row (or, without a Level row, this BNpcBase)."""
    if not rec:
        return None, None, 0
    for t in rec.get("objectives", {}).get("todos", []):
        for tg in t.get("targets", []):
            if (lr and tg.get("layoutInstanceId") == lr) or (not lr and tg.get("kind") == "BNpcBase" and tg.get("id") == base):
                return t["index"], t.get("text"), t.get("qty") or 0
    return None, None, 0


BG_OF = {140: "w1f1", 145: "w1f3", 148: "f1f1", 152: "f1f2", 135: "s1f2", 138: "s1f4", 134: "s1f1", 141: "w1f2", 146: "w1f4", 147: "w1f5", 153: "f1f3", 154: "f1f4", 139: "s1f5", 137: "s1f3", 155: "r1f1", 156: "l1f1", 180: "s1f6"}


def name_of(i):
    return names.get(i)


def todo_text_names(text):
    found = []
    for i, n in sorted(names.items(), key=lambda kv: -len(kv[1])):
        if len(n) >= 2 and n in text:
            found.append(i)
            text = text.replace(n, "\0" * len(n))
        if len(found) >= 3:
            break
    return found


def spawn_for(territory, nameId, base, layout_rows):
    sp = dict(points=[], tier="missing", sources=[])
    pts = []
    for r in layout_rows:
        row = lv.get(r)
        if row and row["type"] == 9:
            pts.append(dict(levelRow=r, position=[r4(row["x"]), r4(row["y"]), r4(row["z"])], radius=r4(row["radius"]), yaw=r4(row["yaw"]), territory=row["territory"], baseId=row["object"]))
    if pts:
        sp.update(points=pts, tier="sheet(Level Type 9 rows named by the quest listener, Object = BNpcBase)", sources=["Level"])
        return sp
    gs = spawn_groups.get((territory, nameId), [])
    if gs:
        sp.update(tier="legacy_layout_candidate (data/original-client/spawns, Sapphire 3.3 reference; not verified for 7.3)",
                  sources=sorted({g["groupKey"] for g in gs}), groups=[dict(groupKey=g["groupKey"], kind=g["kind"], level=g["level"], count=g["count"]) for g in gs],
                  points=[dict(position=p["position"], level=p["level"], instanceId=p["instanceId"]) for g in gs for p in g["points"]][:200],
                  pointCount=sum(len(g["points"]) for g in gs))
        return sp
    return sp


kills = []


def add(**kw):
    kills.append(kw)


# ------------------------------------------------------------------ MSQ
plan = jl(ROOT / "work/lane-msq/out/msq-2.0-plan.json")
order = set(plan["order"])


def resolve_count(native, seq, todoIdx, enemyIdx, sheet_qty, lane_count=None, lane_tag=None):
    if sheet_qty:
        return sheet_qty, "sheet(ToDoQty)"
    if lane_count:
        return lane_count, lane_tag or "script"
    lc = lua_counts(native) if native else None
    if lc and enemyIdx is not None and (seq, enemyIdx) in lc["thresholds"]:
        v, n = lc["thresholds"][(seq, enemyIdx)]
        return n, "script(IsAcceptEvent threshold on UI8%s, %s)" % (v, os.path.basename(lc["file"]))
    return None, "missing"


for q in plan["quests"]:
    qid = q["questId"]
    if qid not in order:
        continue
    rec = record(qid)
    by_instr, by_iid = enemy_index(rec) if rec else ({}, {})
    for s in q["steps"]:
        for k in s.get("kills", []):
            spp = k.get("questSpawnPoint") or {}
            lr = spp.get("levelRow")
            ent = by_iid.get(lr) if lr else None
            # enemy index: match by base + level row
            eidx = None
            for i, e in by_instr.items():
                if (lr and e.get("layoutInstanceId") == lr) or (not lr and e.get("bnpcBaseId") == k["bnpcBaseId"] and not e.get("layoutInstanceId")):
                    eidx = i
                    break
            nid = k.get("bnpcNameId")
            rti, rtxt, rqty = rec_todo(rec, lr, k["bnpcBaseId"])
            cnt, ctag = resolve_count(q["nativeId"], s["seq"], rti if rti is not None else k.get("todoIndex"), eidx, rqty or next((t["qty"] for t in s["todos"] if t["index"] == k.get("todoIndex")), 0), k.get("count"), k.get("countTag"))
            cand = []
            if not nid:
                ent = by_iid.get(lr) if lr else (by_instr.get(eidx) if eidx is not None else None)
                bn = base_names.get(k["bnpcBaseId"], {})
                if ent and ent.get("bnpcNameId"):
                    nid = ent["bnpcNameId"]
                else:
                    txt = todo_text_names(rtxt or "") if rtxt else []
                    if len(bn) == 1:
                        cand.append(dict(bnpcNameId=next(iter(bn)), rule="BNpcBase seen with exactly one BNpcName in %d captured instances" % sum(bn.values())))
                    for t in txt:
                        if t in bn and not any(c["bnpcNameId"] == t for c in cand):
                            cand.append(dict(bnpcNameId=t, rule="BNpcName text appears in the ToDo text and the base is seen with it in captures"))
                        elif t in bn:
                            cand.append(dict(bnpcNameId=t, rule="BNpcName text appears in the ToDo text and the base is seen with it in captures"))
            lc = lua_counts(q["nativeId"])
            thr = lc["thresholds"].get((s["seq"], eidx))
            if nid and k.get("bnpcNameId"):
                tier = "sheet" if "inferred(listener" in str(k.get("nameTag")) or str(k.get("nameTag", "")).startswith("sheet") else "reference-bound"
                ntag0 = k.get("nameTag")
            elif nid:
                tier, ntag0 = "reference-bound", "evidence-pack(per-quest record data/story/quests/quests/%d.json: Level row %s bound by a 3.x spawn capture)" % (qid, lr)
            elif cand:
                ids = {c["bnpcNameId"] for c in cand}
                tier = "candidate-2-rules" if len(ids) == 1 and len(cand) >= 2 else ("candidate-1-rule" if len(ids) == 1 else "candidate-ambiguous")
                ntag0 = "inferred"
            else:
                tier, ntag0 = "missing", "missing"
            sp = spawn_for(k["territory"], nid, k["bnpcBaseId"], [lr] if lr else [])
            add(source="msq", questId=qid, questName=q["name"], seq=s["seq"], todoIndex=rti if rti is not None else k.get("todoIndex"), todoText=rtxt, enemyInstruction=("ENEMY%d" % eidx) if eidx is not None else None,
                territory=k["territory"], bnpcNameId=nid, name=name_of(nid), nameTag=ntag0, nameTier=tier, nameCandidates=[dict(c, name=name_of(c["bnpcNameId"])) for c in cand] or None, bnpcBaseId=k["bnpcBaseId"],
                countScope="total kills of the ToDo (shared by every entry with the same todoIndex)",
                level=(cap_by_iid.get(lr) or {}).get("level") if lr else None, levelTag="evidence-pack(capture level)" if lr and cap_by_iid.get(lr) else "missing",
                count=cnt, countTag=ctag, counter=thr[0] if thr else None, counterTag="script(IsAcceptEvent)" if thr else "missing", spawn=sp)

# ------------------------------------------------------------------ job quests
tiers_cnt = collections.Counter()
for f in sorted(glob.glob(str(ROOT / "work/lane-jobquests/out/jobquests-*.json"))):
    d = jl(f)
    for q in d["quests"]:
        qid = q["questId"]
        rec = record(qid)
        by_instr, by_iid = enemy_index(rec) if rec else ({}, {})
        for s in q["steps"]:
            for grp, bucket in (("kills", False), ("killsUnbound", True)):
                for k in s.get(grp, []):
                    lr = k.get("layoutLevelRow")
                    nid = k.get("bnpcNameId")
                    tier, ntag = ("sheet", "sheet(Quest listener ConditionType 1 value read as BNpcName row; jobquests lane tag %s)" % k.get("nameEvidence")) if nid else (None, None)
                    ent = by_iid.get(lr) if lr else None
                    if not nid and ent and ent.get("bnpcNameId"):
                        nid, tier = ent["bnpcNameId"], "reference-bound"
                        ntag = "evidence-pack(per-quest record %s: Level row %d bound by a 3.x spawn capture instance with the same BNpcBase and position)" % ("data/story/quests/quests/%d.json" % qid, lr)
                    cand = []
                    if not nid:
                        cs = [c["bnpcNameId"] for c in (ent or {}).get("bnpcNameCandidates", [])]
                        bn = base_names.get(k["bnpcBaseId"], {})
                        tt = [t["text"] for t in (rec or {}).get("objectives", {}).get("todos", []) if t["index"] == k["todoIndex"]]
                        txt = todo_text_names(tt[0]) if tt else []
                        if len(bn) == 1:
                            cand.append(dict(bnpcNameId=next(iter(bn)), rule="BNpcBase seen with exactly one BNpcName in %d captured instances" % sum(bn.values())))
                        for t in txt:
                            if t in bn or any(c["bnpcNameId"] == t for c in cand):
                                cand.append(dict(bnpcNameId=t, rule="BNpcName text appears in the ToDo text and the base is seen with it in captures"))
                        if cand:
                            ids = {c["bnpcNameId"] for c in cand}
                            tier = "candidate-2-rules" if len(ids) == 1 and len(cand) >= 2 else ("candidate-1-rule" if len(ids) == 1 else "candidate-ambiguous")
                        else:
                            tier = "missing"
                    lc = lua_counts(q["nativeId"])
                    eidx = None
                    for i, e in by_instr.items():
                        if (lr and e.get("layoutInstanceId") == lr) or (not lr and e.get("bnpcBaseId") == k["bnpcBaseId"] and not e.get("layoutInstanceId")):
                            eidx = i
                            break
                    thr = lc["thresholds"].get((s["seq"], eidx))
                    rti, rtxt, rqty = rec_todo(rec, lr, k["bnpcBaseId"])
                    cnt = k["qty"] or rqty or None
                    ctag = k.get("qtyTag") if k["qty"] else ("sheet(ToDoQty via per-quest record todo %s)" % rti if rqty else "missing")
                    if not cnt and thr:
                        cnt, ctag = thr[1], "script(IsAcceptEvent threshold on UI8%s, %s)" % (thr[0], os.path.basename(lc["file"] or ""))
                    terr = k.get("layoutTerritoryId") or (k["spawnTerritories"][0] if k.get("spawnTerritories") else None)
                    rows = [r["conditionValue"] for r in k.get("rawListenerRows", []) if r["conditionType"] == 3]
                    sp = spawn_for(terr, nid, k["bnpcBaseId"], rows) if (terr or rows) else dict(points=[], tier="missing", sources=[])
                    cname = name_of(nid) if nid else None
                    add(source="job", family=os.path.basename(f)[len("jobquests-"):-5], questId=qid, questName=q["name"], seq=s["seq"], todoIndex=k.get("todoIndex"), todoText=rtxt,
                        countScope="total kills of the ToDo (shared by every entry with the same todoIndex)",
                        enemyInstruction=("ENEMY%d" % eidx) if eidx is not None else None, territory=terr, bnpcNameId=nid, name=cname, nameTag=ntag, nameTier=tier,
                        nameCandidates=[dict(c, name=name_of(c["bnpcNameId"])) for c in cand] or None, bnpcBaseId=k["bnpcBaseId"],
                        level=(cap_by_iid.get(lr) or {}).get("level") if lr else None, levelTag="evidence-pack(capture level)" if lr and cap_by_iid.get(lr) else "missing",
                        count=cnt, countTag=ctag, counter=k.get("counter") or (thr[0] if thr else None), counterTag="script(GetTodoArgs/IsAcceptEvent)" if (k.get("counter") or thr) else "missing",
                        spawn=sp)
                    tiers_cnt[tier] += 1

# ------------------------------------------------------------------ leves (21 kill-only first-slice)
fs = jl(ROOT / "work/lane-leves/out/first-slice.json")["slices"]
for city, items in fs.items():
    for l in items:
        if not l.get("killOnlyRule"):
            continue
        for m in l["monsters"]:
            nid = m["bnpcName"]["id"]
            sp = spawn_for(l["startTerritory"], nid, m["baseId"], [])
            if not sp["points"]:
                # same base in the same territory's ambient groups, then the captures of the bg
                alt = [g for (t, n), gs in spawn_groups.items() if t == l["startTerritory"] for g in gs if g["base"] == m["baseId"]]
                if alt:
                    sp = dict(tier="legacy_layout_candidate (same BNpcBase %d, other BNpcName, in the start territory; the leve name differs from the ambient name)" % m["baseId"],
                              sources=sorted({g["groupKey"] for g in alt}), points=[dict(position=p["position"], level=p["level"], instanceId=p["instanceId"]) for g in alt for p in g["points"]][:200],
                              pointCount=sum(len(g["points"]) for g in alt))
            if not sp["points"]:
                bg = BG_OF.get(l["startTerritory"])
                alt = [p for (b2, base, n2), ps in cap_points.items() if b2 == bg and base == m["baseId"] for p in ps]
                if alt:
                    sp = dict(tier="legacy capture (3.x reference): same BNpcBase %d in the capture of bg %s, any layer/name" % (m["baseId"], bg), sources=["work/spawn_refs/sapphire-620aed1/%s.json" % bg],
                              points=[dict(position=p["position"], level=p["level"], instanceId=p["instanceId"], layer=p["layer"]) for p in alt][:200], pointCount=len(alt))
            add(source="leve", city=city, leveId=l["id"], leveName=l["name"], rule=l["rule"], levemeteNpc=l["levemeteNpc"], territory=l["startTerritory"], bnpcNameId=nid, name=name_of(nid),
                nameTag="sheet(Leve.BNpcName slot)", nameTier="sheet", bnpcBaseId=m["baseId"], level=m["level"], levelTag="sheet(Leve EnemyLevel slot)", count=m["toDo"] or None, countTag=("sheet(ToDoNumberInvolved; " if m["toDo"] else "sheet value 0 (slot is not counted; ") + "NumOfAppearance %s)" % m["count"], spawnCountPerWave=m["count"], counter=None, counterTag="n/a (leve director bytes)", spawn=sp)

# ------------------------------------------------------------------ summary + write
def tally(src):
    ks = [k for k in kills if k["source"] == src]
    return dict(entries=len(ks), nameTiers=dict(collections.Counter(k["nameTier"] for k in ks)), withCount=sum(1 for k in ks if k["count"]), noCount=sum(1 for k in ks if not k["count"]),
                spawnTiers=dict(collections.Counter(k["spawn"]["tier"].split(" (")[0] for k in ks)))


summary = {s: tally(s) for s in ("msq", "job", "leve")}
for k in kills:
    if k["name"] is not None and k["bnpcNameId"] and names.get(k["bnpcNameId"]) != k["name"]:
        raise SystemExit("name mismatch")
jd(dict(schema="original-client-quest-kills/1", status="engineering data; nothing run in a client", summary=summary,
        tierLegend={"sheet": "name from a quest listener ConditionType 1 row / leve slot (installed TC sheet)", "reference-bound": "capture instance id + same BNpcBase + position (Sapphire 3.x, reference tier)",
                    "candidate-2-rules": "inferred by two agreeing rules, not bound", "candidate-1-rule": "inferred by one rule", "candidate-ambiguous": "several candidates", "missing": "no candidate"},
        kills=kills), OUT / "quest-kills.json")
print(json.dumps(summary, ensure_ascii=False, indent=1))
