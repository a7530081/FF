"""blk-npcs-hw checker. Re-derives the generated tables from the TC sheets and the marker caches (never echoes the generator's own counts).

Usage: check.py [<stage dir>] [--write-unblocks]
  stage dir = a tree that contains data/original-client/npcs/*.json and data/original-client/e27-blk-npcs-hw/*
              (default: the repository itself, i.e. after the patch is applied)
Exit code 0 = no problem. Read-only (git ls-tree / git apply --check only read the repository).
"""
import sys, os, json, glob, math, collections, subprocess, tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(os.environ.get("E27_ROOT") or Path(__file__).resolve().parents[3]).resolve()
CACHE = ROOT / "state/conversion-cache/territories"
WORLD_TOOLS = ROOT / "work/lane-world-data/tools"
REQ_TOP = ("schema", "territory", "npcs", "aetherytes", "eobjs", "counts")
FRONT_NPC_KEYS = ("enpcBaseId", "spawn")                 # bridge_front.py / NpcTable: doc['territory'], doc['npcs'], n['enpcBaseId'], n['spawn']['policy'], spawn.questIds
POLICIES = {"standing", "decor", "quest-gated"}
Q_RANGE = (67116, 67900)


class Ctx:
    def __init__(self):
        sys.path.insert(0, str(WORLD_TOOLS))
        sys.path.insert(0, str(WORLD_TOOLS / "npcs"))
        import sh
        sh.S.EXPANDED = Path(tempfile.mkdtemp(prefix="e27chk_"))
        self.sh = sh
        self._res, self._eobj, self._level, self._mk = None, None, None, {}

    def resident(self):
        if self._res is None:
            self._res = {k: (v.get("Singular") or v.get("Column0")) for k, v in self.sh.read("ENpcResident").rows.items()}
        return self._res

    def eobj_name(self):
        if self._eobj is None:
            self._eobj = {k: (v.get("Singular") if "Singular" in v else v.get("Column0")) for k, v in self.sh.read("EObjName").rows.items()}
        return self._eobj

    def level(self):
        if self._level is None:
            self._level = {k: r for k, r in self.sh.read("Level").rows.items()}
        return self._level

    def markers(self, bg):
        if bg not in self._mk:
            p = CACHE / bg / "scene/markers.json"
            self._mk[bg] = json.loads(p.read_text("utf-8")) if p.exists() else None
        return self._mk[bg]


def check_npc_doc(doc, T, ctx, head_418_keys=None):
    """Return a list of problem strings for one data/original-client/npcs/<T>.json document."""
    P = []
    for k in REQ_TOP:
        if k not in doc:
            P.append("%d: missing top-level key %s" % (T, k))
    if P:
        return P
    if doc["schema"] != "original-client-npcs/1":
        P.append("%d: schema %r" % (T, doc["schema"]))
    if doc["territory"] != T:
        P.append("%d: territory field %r" % (T, doc["territory"]))
    names = ctx.resident()
    lv = ctx.level()
    seen = set()
    for n in doc["npcs"]:
        iid = n.get("instanceId")
        for k in FRONT_NPC_KEYS:
            if k not in n:
                P.append("%d/%s: npc missing key %s" % (T, iid, k))
        if "spawn" not in n:
            continue
        pol = n["spawn"].get("policy")
        if pol not in POLICIES:
            P.append("%d/%s: policy %r" % (T, iid, pol))
        qids = n["spawn"].get("questIds")
        if pol == "quest-gated" and not (isinstance(qids, list) and qids and all(isinstance(q, int) for q in qids)):
            P.append("%d/%s: quest-gated without integer questIds" % (T, iid))
        if pol != "quest-gated" and qids:
            P.append("%d/%s: questIds on a non-gated row" % (T, iid))
        b = n["enpcBaseId"]
        if names.get(b) != n.get("name") or not n.get("name"):
            P.append("%d/%s: name %r is not ENpcResident %d = %r" % (T, iid, n.get("name"), b, names.get(b)))
        pos = n.get("position")
        if not (isinstance(pos, list) and len(pos) == 3 and all(isinstance(x, (int, float)) and math.isfinite(x) for x in pos)):
            P.append("%d/%s: bad position %r" % (T, iid, pos))
            continue
        key = (b, iid)
        if key in seen:
            P.append("%d/%s: duplicate (base, instance)" % (T, iid))
        seen.add(key)
        # Level row (sheet) agreement
        lr = n.get("levelRow")
        if lr and lr.get("row") in lv:
            r = lv[lr["row"]]
            if r["Object"] != b:
                P.append("%d/%s: Level row %s has Object %s, not %s" % (T, iid, lr["row"], r["Object"], b))
            tol = 0.5 if n.get("layerClass") != "level-only" else 0.01
            if abs(r["X"] - pos[0]) > tol or abs(r["Z"] - pos[2]) > tol:
                P.append("%d/%s: position %s differs from Level row %s (%.3f, %.3f)" % (T, iid, pos, lr["row"], r["X"], r["Z"]))
        elif lr:
            P.append("%d/%s: Level row %s not in the Level sheet" % (T, iid, lr.get("row")))
        if head_418_keys and n.get("layerClass") != "level-only":
            miss = head_418_keys - set(n)
            if miss:
                P.append("%d/%s: keys absent versus 418.json: %s" % (T, iid, sorted(miss)))
    # marker re-derivation (cached bgs only)
    bg = doc.get("bg")
    mk = ctx.markers(bg) if bg else None
    if mk is not None and doc.get("mode") != "level-only":
        mkn = {e["InstanceId"]: e for e in mk["markers"].get("eventNpcs", [])}
        n_src = len(mkn)
        c = doc["counts"]
        if c["sourceMarkers"] != len(mk["markers"].get("eventNpcs", [])) and doc.get("mode") != "level":
            P.append("%d: counts.sourceMarkers %s != eventNpcs in markers.json %d" % (T, c["sourceMarkers"], len(mk["markers"].get("eventNpcs", []))))
        for n in doc["npcs"]:
            if n.get("layerClass") == "level-only":
                continue
            e = mkn.get(n["instanceId"])
            if e is None:
                P.append("%d/%s: instance not in markers.json of %s" % (T, n["instanceId"], bg))
                continue
            if e["nativeData"]["ParentData"]["ParentData"]["BaseId"] != n["enpcBaseId"]:
                P.append("%d/%s: base differs from the marker" % (T, n["instanceId"]))
            if max(abs(a - b) for a, b in zip(e["position"], n["position"])) > 1e-3:
                P.append("%d/%s: position differs from the marker" % (T, n["instanceId"]))
        # counting identity: every source marker is kept, skipped by a named reason or (level mode) dropped as not a member
        kept = sum(1 for n in doc["npcs"] if n.get("layerClass") != "level-only")
        skipped = sum(c["skippedByReason"].values())
        dropped = c.get("droppedNotMember", 0)
        if doc.get("mode") != "level" and kept + skipped + dropped != len(mk["markers"].get("eventNpcs", [])):
            P.append("%d: kept %d + skipped %d + dropped %d != markers %d" % (T, kept, skipped, dropped, len(mk["markers"].get("eventNpcs", []))))
        if doc.get("mode") == "level" and kept + skipped + dropped != len(mk["markers"].get("eventNpcs", [])):
            P.append("%d (level): kept %d + skipped %d + dropped %d != markers %d" % (T, kept, skipped, dropped, len(mk["markers"].get("eventNpcs", []))))
    # eobj names
    en = ctx.eobj_name()
    for e in doc.get("eobjs", []) + doc.get("levelOnlyEobjs", []):
        b = e["eobjBaseId"]
        if e.get("name") and en.get(b) != e["name"]:
            P.append("%d: eobj %s name %r != EObjName %r" % (T, b, e["name"], en.get(b)))
    return P


def check_zone_lines(zl, ctx):
    P = []
    pops = {}
    for f in glob.glob(str(CACHE) + "/*/scene/markers.json"):
        for p in json.load(open(f, encoding="utf-8"))["markers"].get("popRanges", []):
            pops[p["InstanceId"]] = [round(x, 3) for x in p["position"]]
    for r in zl["zoneLines"]:
        mk = ctx.markers(r["bg"])
        ex = next((e for e in mk["markers"]["exits"] if e["InstanceId"] == r["exitInstanceId"]), None) if mk else None
        if ex is None:
            P.append("zone line %s: exit not in markers of %s" % (r["exitInstanceId"], r["bg"]))
            continue
        if ex["nativeData"].get("TerritoryType") != r["destTerritory"]:
            P.append("zone line %s: destTerritory %s != marker %s" % (r["exitInstanceId"], r["destTerritory"], ex["nativeData"].get("TerritoryType")))
        d = pops.get(ex["nativeData"].get("DestInstanceId"))
        if d is None:
            if r["destPosition"] is not None or "gap" not in r:
                P.append("zone line %s: no destination PopRange but no gap record" % r["exitInstanceId"])
        elif r["destPosition"] is None or max(abs(a - b) for a, b in zip(d, r["destPosition"])) > 0.01:
            P.append("zone line %s: destPosition differs from PopRange %s" % (r["exitInstanceId"], ex["nativeData"].get("DestInstanceId")))
    return P


def check_aetherytes(ae, ctx):
    P = []
    AE = ctx.sh.read("Aetheryte").rows
    PN = ctx.sh.read("PlaceName").rows
    for a in ae["aetherytes"]:
        r = AE.get(a["aetheryteId"])
        if not r:
            P.append("aetheryte %s not in the Aetheryte sheet" % a["aetheryteId"]); continue
        want = PN.get(r["PlaceName"], {}).get("Name") if r["PlaceName"] else ""
        if (want or "") != a["placeName"]:
            P.append("aetheryte %s placeName %r != %r" % (a["aetheryteId"], a["placeName"], want))
        if r["Territory"] != a["territory"]:
            P.append("aetheryte %s territory" % a["aetheryteId"])
        if not a["arrival"]:
            P.append("aetheryte %s has no arrival" % a["aetheryteId"])
    return P


def quest_actor_placement(files_by_t):
    """For every Heavensward (expansion 1) quest: are its Level-row NPC actors (issuer, target, todo targets) in a table?
    Returns {quest id: [(actor id, territory, ok, why)]}."""
    res = {}
    qdir = ROOT / "data/story/quests/quests"
    for f in sorted(qdir.glob("*.json")):
        q = int(f.stem)
        if not (Q_RANGE[0] <= q <= Q_RANGE[1]):
            continue
        d = json.loads(f.read_text("utf-8"))
        if (d.get("expansion") or {}).get("id") != 1:
            continue
        acts = []
        for role in ("issuer", "target"):
            a = d.get(role)
            if a and a.get("kind") == "ENpcResident" and a.get("placement"):
                acts.append((a["id"], a["placement"]["territoryId"], a["placement"].get("levelId")))
        for td in (d.get("objectives") or {}).get("todos", []):
            for ld in td.get("levelDetails", []):
                if ld.get("levelType") == 8:
                    acts.append((ld["object"], ld["territoryId"], ld["levelId"]))
        rows = []
        for aid, t, lid in dict.fromkeys(acts):
            doc = files_by_t.get(t)
            if doc is None:
                rows.append((aid, t, False, "no npcs/%d.json" % t)); continue
            hit = [n for n in doc["npcs"] if n["enpcBaseId"] == aid and (n["instanceId"] == lid or (n.get("levelRow") or {}).get("row") == lid)]
            if not hit:
                rows.append((aid, t, False, "actor not in the table")); continue
            ok = any(n["spawn"]["policy"] == "standing" or q in n["spawn"].get("questIds", []) for n in hit)
            rows.append((aid, t, ok, "ok" if ok else "gated for other quests only"))
        res[q] = rows
    return res


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT)] + list(a), capture_output=True, text=True, encoding="utf-8")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    stage = Path(args[0]) if args else ROOT
    ctx = Ctx()
    P = []
    npc_dir = stage / "data/original-client/npcs"
    ev = stage / "data/original-client/e27-blk-npcs-hw"
    reg = json.loads((ev / "register.json").read_text("utf-8"))
    k418 = set(json.loads((ROOT / "data/original-client/npcs/418.json").read_text("utf-8"))["npcs"][0])
    mine = sorted(int(p) for p in set(r["file"].split("/")[-1][:-5] for r in reg["territories"] if r["file"]))
    files = {}
    for t in mine:
        p = npc_dir / ("%d.json" % t)
        if not p.exists():
            P.append("register lists %d but %s is missing" % (t, p)); continue
        files[t] = json.loads(p.read_text("utf-8"))
        P += check_npc_doc(files[t], t, ctx, k418)
    for p in sorted(npc_dir.glob("*.json")):
        if int(p.stem) not in mine and stage != ROOT:
            P.append("stray file %s" % p.name)
    zl = json.loads((ev / "zone-lines.json").read_text("utf-8"))
    ae = json.loads((ev / "aetherytes.json").read_text("utf-8"))
    P += check_zone_lines(zl, ctx)
    P += check_aetherytes(ae, ctx)
    if stage != ROOT:
        # every patch path must be absent at HEAD and in the working tree
        for p in list(npc_dir.glob("*.json")) + list(ev.glob("*.json")):
            rel = p.relative_to(stage).as_posix()
            if git("ls-tree", "HEAD", "--", rel).stdout.strip():
                P.append("%s already exists at HEAD" % rel)
    # unblocks: before (repository npcs files) versus after (repository + this lane)
    before_f = {}
    for p in (ROOT / "data/original-client/npcs").glob("*.json"):
        before_f[int(p.stem)] = json.loads(p.read_text("utf-8"))
    after_f = dict(before_f)
    after_f.update(files)
    qb, qa = quest_actor_placement(before_f), quest_actor_placement(after_f)
    full_b = {q for q, r in qb.items() if r and all(x[2] for x in r)}
    full_a = {q for q, r in qa.items() if r and all(x[2] for x in r)}
    newly = sorted(full_a - full_b)
    print("Heavensward quests with Level-row NPC actors: %d; all actors placed before: %d; after: %d; newly complete: %d" % (len(qb), len(full_b), len(full_a), len(newly)))
    named = (67118, 67125, 67132, 67184, 67185, 67186, 67190)
    unb = {"summary": dict(quests=len(qb), fullBefore=len(full_b), fullAfter=len(full_a), newlyComplete=newly),
           "named": {str(q): [dict(actor=a, territory=t, ok=ok, why=w) for a, t, ok, w in qa.get(q, [])] for q in named}}
    for q in named:
        rows = qa.get(q, [])
        print(q, "complete" if q in full_a else "NOT complete", [(a, t, w) for a, t, ok, w in rows if not ok])
    if "--write-unblocks" in sys.argv:
        (ev / "unblocks.json").write_text(json.dumps(unb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for p in P[:60]:
        print("PROBLEM", p)
    print("%d problem(s); %d npc files, %d zone lines, %d aetheryte rows" % (len(P), len(files), len(zl["zoneLines"]), len(ae["aetherytes"])))
    return 1 if P else 0


if __name__ == "__main__":
    sys.exit(main())
