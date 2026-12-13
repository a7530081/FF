"""blk-territories-arr: territory coverage of every 2.0 (ARR) quest, and the generator for the missing placement files.

Read-only on the repository. Nothing is started; no game, no server, no listener.

  python -I -B -X utf8 blk_territories.py analyze [STAGE_DIR]   -> writes coverage.json next to this file (or prints with --stdout)
  python -I -B -X utf8 blk_territories.py generate SCRATCH_DIR  -> copies work/lane-world-data tools+build to SCRATCH_DIR/lwd (paths patched,
                                                               nothing in the repo is written), runs the EXISTING generators there and writes
                                                               SCRATCH_DIR/stage/<repo-relative paths> (the files of the patch)

Scope (fixed): quests of expansion 新生艾奧傑亞 whose journal section is one of the five below, plus the quests whose section is empty
(category 無效分類; 14 of them are in the project's own 521-quest ARR list). Seasonal / event quests (section 其他: festivals, 313 quests) are counted
apart; their layers are skipped by the placement generator on purpose (layer class festival) and they never block anything here.
Needs = issuer/target placement and todo Level rows of type 8 (ENpc) and 45 (EObj); scriptActors / scriptEventObjects candidates are NOT needs
(a script actor lists every Level row that shares its Object, not the ones the quest uses).
"""
from __future__ import annotations
import re, collections, glob, hashlib, json, os, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(os.environ["BLK_ROOT"]).resolve() if os.environ.get("BLK_ROOT") else next(p for p in HERE.parents if (p / "data/story/quests").is_dir())
sys.dont_write_bytecode = True
QUESTS = ROOT / "data/story/quests/quests"
SECTIONS = {"主線任務1(新生/蒼天/紅蓮/漆黑/曉月)": "main", "職業任務": "class-job", "支線任務": "side",
            "友好部族任務1(新生/蒼天/紅蓮/漆黑/曉月)": "tribal", "編年史任務": "chronicle", "": "no-section"}
COUNTED_APART = {"其他": "seasonal-or-other"}
# TerritoryIntendedUse values whose meaning the repository itself records (served-index.json description / build_territory_demand.py
# QUEST_BATTLE_USE / territories-supplement.json). Everything else keeps the bare number.
USE_LABEL = {0: "town", 1: "field", 3: "instance (dungeon/raid/trial/quest battle, served-index reason text)", 6: "opening",
             9: "quest-battle variant (build_territory_demand.py QUEST_BATTLE_USE)"}
GROUPS_ORDER = ["main", "class-job", "side", "tribal", "chronicle", "no-section"]


def jl(p):
    return json.load(open(p, encoding="utf8"))


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


# ------------------------------------------------------------------------------------------------ quest scan
def scan_quests():
    """-> (quests, apart): quests = list of dicts with id, name, group, needs and touches."""
    out, apart = [], collections.Counter()
    for f in sorted(glob.glob(str(QUESTS / "*.json"))):
        d = jl(f)
        if d["expansion"]["id"] != 0:
            continue
        sec = d["journal"]["section"]
        if sec not in SECTIONS:
            apart[COUNTED_APART.get(sec, "other-section:" + sec)] += 1
            continue
        npc, eobj, touch, aeth = set(), set(), collections.defaultdict(set), set()
        for t in d.get("territories", []):
            touch[t["id"]].add("territories")
        for k in ("issuer", "target"):
            o = d.get(k) or {}
            p = o.get("placement")
            if p:
                touch[p["territoryId"]].add(k)
                if o.get("kind") == "ENpcResident":
                    npc.add((p["territoryId"], o["id"]))
        for td in d["objectives"]["todos"]:
            for l in td.get("levelDetails", []):
                t, ty = l["territoryId"], l.get("levelType")
                touch[t].add("level%s" % ty)
                if ty == 8:
                    npc.add((t, l["object"]))
                elif ty == 45:
                    eobj.add((t, l["object"]))
                elif ty == 12:
                    aeth.add((t, l["object"]))
        c = d["content"]
        for x in c["popRanges"]:
            touch[x["levelRow"]["territoryId"]].add("popRange")
        for x in c["questBattles"]:
            for t in x["territoryIds"]:
                touch[t].add("questBattle:%d" % x["questBattleId"])
        for x in c["instanceContent"]:
            touch[x["territoryId"]].add("duty:%s" % x["cfcId"])
        for x in c["territoryParams"]:
            touch[x["territoryId"]].add("territoryParam")
        for x in c["aetherytes"]:
            touch[x["territoryId"]].add("aetheryte")
        for e in d.get("enemies", []):
            if e.get("territory"):
                touch[e["territory"]].add("enemy")
        out.append(dict(id=d["id"], name=d["name"], group=SECTIONS[sec], npc=npc, eobj=eobj, aeth=aeth, touch=touch))
    return out, apart


# ------------------------------------------------------------------------------------------------ placement data
def placed(doc):
    s = set()
    for n in doc.get("npcs", []) + doc.get("levelOnlyNpcs", []):
        s.add(("npc", n["enpcBaseId"]))
    for e in doc.get("eobjs", []) + doc.get("levelOnlyEobjs", []):
        s.add(("eobj", e["eobjBaseId"]))
    return s


def load_have(stage: Path | None, excluded=frozenset()):
    """-> have[territory] = {key: set(source tags)}, files[territory] = tag. Sources: main file, main additions, stage new file, stage additions."""
    have = collections.defaultdict(lambda: collections.defaultdict(set))
    files = {}
    for f in glob.glob(str(ROOT / "data/original-client/npcs/*.json")):
        if Path(f).relative_to(ROOT).as_posix() in excluded:
            continue
        d = jl(f)
        files[d["territory"]] = "main"
        for k in placed(d):
            have[d["territory"]][k].add("main")
    for f in glob.glob(str(ROOT / "data/original-client/npcs-additions/*.json")):
        if Path(f).relative_to(ROOT).as_posix() in excluded:
            continue
        d = jl(f)
        for k in placed(d):
            have[d["territory"]][k].add("main-additions")
    if stage is not None:
        for f in glob.glob(str(stage / "data/original-client/npcs/*.json")):
            d = jl(f)
            t = d["territory"]
            if t in files:
                raise SystemExit("stage file %s would overwrite an existing placement file" % f)
            files[t] = "stage-new"
            for k in placed(d):
                have[t][k].add("stage-new")
        for f in glob.glob(str(stage / "data/original-client/npcs-additions/*.json")):
            d = jl(f)
            for k in placed(d):
                have[d["territory"]][k].add("stage-additions")
    return have, files


# ------------------------------------------------------------------------------------------------ travel data
def travel():
    tt = {x["territory"]: x for x in jl(ROOT / "data/original-client/travel/territories.json")["territories"]}
    zl = jl(ROOT / "data/original-client/travel/zone-lines.json")
    ae = jl(ROOT / "data/original-client/travel/aetherytes.json")["aetherytes"]
    served = jl(ROOT / "data/territories/served-index.json")["territories"]
    return tt, zl, ae, served


def analyze(stage: Path | None = None):
    quests, apart = scan_quests()
    have, files = load_have(stage)
    tt, zl, ae, served = travel()
    cs_canon, cs_sib = {}, {}
    for bg, e in served.items():
        if e.get("served"):
            cs_canon[e["territoryId"]] = e["served"]
            for s in e["siblings"]:
                if s != e["territoryId"]:
                    cs_sib[s] = e["territoryId"]
    # zone line graph on canonical ids
    canon_of = {}
    for bg, e in served.items():
        for s in e["siblings"]:
            canon_of[s] = e["territoryId"]
    lines_out, lines_in = collections.Counter(), collections.Counter()
    graph = collections.defaultdict(set)
    for l in zl["zoneLines"]:
        src = l["territory"]
        lines_out[src] += 1
        d = l.get("destTerritory")
        if d:
            lines_in[canon_of.get(d, d)] += 1
            graph[canon_of.get(src, src)].add(canon_of.get(d, d))
    reach = set()
    for start in (128, 130, 132):
        stack = [start]
        while stack:
            x = stack.pop()
            if x in reach:
                continue
            reach.add(x)
            stack += list(graph.get(x, ()))
    aeth_by = collections.defaultdict(list)
    for a in ae:
        aeth_by[a["territory"]].append(dict(id=a["aetheryteId"], teleportListed=a["teleportListed"], requiredQuest=a.get("requiredQuest")))
    warps = jl(ROOT / "data/original-client/travel/warps.json")
    warp_dest = collections.Counter(w["destTerritory"] for w in warps["warps"] if w.get("destTerritory"))
    rooms = jl(ROOT / "data/original-client/travel/room-warps.json")["records"]
    room_dest = collections.Counter(r["destTerritory"] for r in rooms if r.get("destTerritory"))
    duty_terr = {d["territoryType"]: d["cfc"] for d in jl(ROOT / "data/original-client/duties/index.json")["duties"]}
    qb_terr = {}
    for f in glob.glob(str(ROOT / "data/original-client/quest-battles/[0-9]*.json")):
        d = jl(f)
        for t in d["territory"]["territoryTypeIds"]:
            qb_terr.setdefault(t, []).append(d["questBattleId"])

    # duty data that exists: main tree duties/cfc-N.json, or any new file named ...<N>.json under data/original-client/duties/ in a lane patch
    import re
    lane_duty = collections.defaultdict(set)
    for pf in glob.glob(str(ROOT / "work/e27/lanes/*/*.patch")) + glob.glob(str(ROOT / "work/e27/lanes/*/FINAL/*.patch")):
        lane = Path(pf).parent.name if Path(pf).parent.name != "FINAL" else Path(pf).parent.parent.name
        for line in open(pf, encoding="utf8", errors="replace"):
            m = re.match(r"\+\+\+ b/data/original-client/duties/[^/]+/(?:cfc-|duty-|boss-)?(\d+)\.json$", line.strip())
            if m:
                lane_duty[int(m.group(1))].add(lane)
    main_duty = {int(Path(f).stem.split("-")[1]) for f in glob.glob(str(ROOT / "data/original-client/duties/cfc-*.json"))}
    terr = collections.defaultdict(lambda: dict(quests=collections.defaultdict(set), roles=collections.Counter(), needNpc=set(), needEobj=set(), needAeth=set(), cfc=set()))
    for q in quests:
        for t, roles in q["touch"].items():
            r = terr[t]
            r["quests"][q["group"]].add(q["id"])
            for x in roles:
                r["roles"][x.split(":")[0]] += 1
                if x.startswith("duty:"):
                    r["cfc"].add(int(x.split(":")[1]))
        for t, b in q["npc"]:
            terr[t]["needNpc"].add(b)
        for t, b in q["eobj"]:
            terr[t]["needEobj"].add(b)
        for t, b in q["aeth"]:
            terr[t]["needAeth"].add(b)

    rows, blockers = [], []
    for t in sorted(terr):
        r = terr[t]
        x = tt.get(t, {})
        use = x.get("intendedUse")
        miss_npc = sorted(b for b in r["needNpc"] if ("npc", b) not in have[t])
        miss_eobj = sorted(b for b in r["needEobj"] if ("eobj", b) not in have[t])
        src_n = collections.Counter(min(have[t][("npc", b)]) for b in r["needNpc"] if ("npc", b) in have[t])
        src_e = collections.Counter(min(have[t][("eobj", b)]) for b in r["needEobj"] if ("eobj", b) in have[t])
        a_known = {a["id"] for a in aeth_by.get(t, [])}
        a_in_files = set()
        miss_aeth = sorted(b for b in r["needAeth"] if b not in a_known)
        instance_ev = None
        if any(k in r["roles"] for k in ("questBattle", "duty")):
            instance_ev = dict(questBattleFiles=sorted(qb_terr.get(t, [])), dutyCfc=duty_terr.get(t),
                               questDutyCfc={c: ("main" if c in main_duty else sorted(lane_duty[c]) or None) for c in sorted(r["cfc"])})
        row = dict(territory=t, name=x.get("name"), bg=x.get("bgCode"), intendedUse=use, useLabel=USE_LABEL.get(use, "use %s (label not recorded in the repository)" % use),
                   questsByGroup={g: len(r["quests"][g]) for g in GROUPS_ORDER if r["quests"].get(g)}, roles=dict(r["roles"]),
                   authorityCs=dict(canonical=cs_canon.get(t), siblingOf=cs_sib.get(t)),
                   npcFile=files.get(t), needs=dict(npc=len(r["needNpc"]), npcMissing=len(miss_npc), eobj=len(r["needEobj"]), eobjMissing=len(miss_eobj),
                                                    aetheryte=len(r["needAeth"]), aetheryteMissing=len(miss_aeth)),
                   coveredBy=dict(npc=dict(src_n), eobj=dict(src_e)),
                   missing=dict(npc=miss_npc, eobj=miss_eobj, aetheryte=miss_aeth),
                   zoneLines=dict(fromBg=lines_out.get(t, 0), intoCanonical=lines_in.get(canon_of.get(t, t), 0)),
                   aetherytes=aeth_by.get(t, []), warpDest=warp_dest.get(t, 0), roomWarpDest=room_dest.get(t, 0),
                   zoneLineReachableFromCities=(canon_of.get(t, t) in reach), instanceEvidence=instance_ev)
        open_map = use in (0, 1)
        if miss_npc or miss_eobj or miss_aeth:
            row["verdict"] = "GAP"
            blockers.append(t)
        elif r["needNpc"] or r["needEobj"]:
            row["verdict"] = "placement-complete" + (" (needs stage files)" if any("stage" in s for s in list(src_n) + list(src_e)) else "")
        else:
            row["verdict"] = "no-placement-needed"
        if instance_ev:
            qd = instance_ev["questDutyCfc"]
            missing_duty = [c for c, v in qd.items() if not v]
            if "questBattle" in r["roles"] and not instance_ev["questBattleFiles"]:
                row["instanceGap"] = "quest battle touches territory %d but data/original-client/quest-battles has no file for it" % t
            elif missing_duty:
                row["instanceGap"] = "duty data (cfc %s) in neither the main tree nor any e27 lane patch: owned by the duty lanes, not a map or placement gap" % missing_duty
        rows.append(row)
    return dict(schema="blk-territories-arr-coverage/1", scope="expansion 0 quests, sections " + ", ".join(SECTIONS.values()),
                quests=dict(total=len(quests), byGroup=dict(collections.Counter(q["group"] for q in quests)), countedApart=dict(apart)),
                territories=len(rows), blockers=blockers, stage=str(stage) if stage else None, rows=rows)


# ------------------------------------------------------------------------------------------------ generation (existing generators only)
TC = Path(os.getenv("E27_TC") or ROOT.parent / "FINAL FANTASY XIV TC").resolve()
EXD = Path(os.getenv("E27_EXD") or TC / "\u7d20\u6750\u63d0\u53d6/named_tables/exd").resolve()
SQPACK = Path(os.getenv("FFXIV_SQPACK") or TC / "game/sqpack").resolve()
ARR_STAGE = ROOT / "work/e27/lanes/blk-territories-arr/stage"
SB_STAGE = ROOT / "work/e27/lanes/blk-npcs-sb/stage"
GOLD = "data/original-client/npcs/144.json"


def fresh(dest: Path):
    if dest.exists() or dest.is_symlink():
        raise SystemExit("refusing to overwrite scratch: %s" % dest)
    dest = dest.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    return dest


def portable(s, lane=None):
    # Only rewrite the copied tools' legacy path prefixes. Never alter their source tree.
    s = re.sub(r"[A-Za-z]:/Download/FINAL FANTASY XIV TC/[^'\x22]*/named_tables/exd", lambda _: EXD.as_posix(), s)
    if lane:
        s = re.sub(r"[A-Za-z]:/Download/remake/work/lane-world-data", lambda _: lane.as_posix(), s)
    return re.sub(r"[A-Za-z]:/Download/remake\b", lambda _: ROOT.as_posix(), s)


def redirect(s, old, new):
    if s.count(old) != 1:
        raise RuntimeError("unsafe scratch redirection: " + old)
    return s.replace(old, new)


def prep_scratch(dest: Path):
    src = ROOT / "work/lane-world-data"
    lwd = fresh(dest / "lwd")
    shutil.copytree(src / "build", lwd / "build")
    (lwd / "out").mkdir()
    for name in ("common.py", "sh.py", "npcs/_sheets.py", "build_npcs_world.py"):
        p = lwd / "tools" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        s = portable((src / "tools" / name).read_text("utf-8"), lwd)
        if name == "common.py":
            s = redirect(s, 'LANE = ROOT / "work/lane-world-data"', 'LANE = Path(__file__).resolve().parents[1]')
        if name == "build_npcs_world.py":
            s = redirect(s, 'str(srcpath.relative_to(ROOT)).replace("\\\\", "/")',
                         '("work/lane-world-data/" + srcpath.relative_to(LANE).as_posix() if srcpath.is_relative_to(LANE) else srcpath.relative_to(ROOT).as_posix())')
        p.write_text(s, "utf-8")
    return lwd


def build_npc_src(lwd: Path, bgs: dict):
    """Run the existing tools/territory/npcs/build_npcs.py (WP04 source builder) on a scratch copy for bgs that have a pack with markers, layers and
    a gate report but no placement source yet; the output goes to lwd/build/npc-src/<bg>.json (where build_npcs_world.source() looks)."""
    import subprocess
    d = lwd / "npcsrc_tool"
    if d.exists() or d.is_symlink():
        raise SystemExit("refusing to overwrite " + str(d))
    shutil.copytree(ROOT / "tools/territory/npcs", d)
    p = d / "build_npcs.py"
    t = p.read_text("utf-8")
    t = t.replace("ROOT = HERE.parents[2]", 'ROOT = Path("%s")' % str(ROOT).replace("\\", "/"))
    t = t.replace("str(HERE.parent / \"transport\")", 'str(ROOT / "tools/territory/transport")')
    t = redirect(t, 'OUT = ROOT / "data/territories/npcs"', 'OUT = Path("%s")' % str(lwd / "build/npc-src").replace("\\", "/"))
    t = t.replace("EXTRA_BGS = {", "EXTRA_BGS = {%s " % ", ".join('"%s": %d,' % kv for kv in bgs.items()), 1)
    sqlite = Path(os.getenv("E27_ASSET_INDEX") or ROOT.parent / "nj4h96/index/assets.sqlite").resolve()
    t = re.sub(r"^SQLITE = .*$", lambda _: "SQLITE = " + repr(sqlite.as_uri() + "?mode=ro&immutable=1"), t, flags=re.M)
    t = re.sub(r"^INDEX2 = .*$", lambda _: "INDEX2 = Path(%r)" % (SQPACK / "ffxiv/040000.win32.index2").as_posix(), t, flags=re.M)
    t = redirect(t, "EXD = S.EXD", "EXD = S.EXD = Path(%r)" % EXD.as_posix())
    p.write_text(t, "utf-8")
    subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(p), "--bgs", ",".join(bgs)], check=True, stdout=subprocess.PIPE, cwd=str(d))


def levelonly_npc(T, b, name, k, r, quest_ids):
    """One placement record from a TC Level row (Type 8): the record shape of work/lane-world-data/tools/build_levelonly.py."""
    r4 = lambda x: round(x, 4)
    return dict(enpcBaseId=b, name=name, title=None, instanceId=k, levelRow=dict(row=k, territory=T, match="levelRowOnly", distance=0.0, yaw=r["yaw"], eventId=r["eventId"], radius=r["radius"]),
                layer=None, layerClass="level-only", position=[r4(r["x"]), r4(r["y"]), r4(r["z"])], yaw=r["yaw"], scale=1.0,
                spawn=dict(policy="quest-gated", reason="no layout marker/appearance source for this base in territory %d; placement from the TC Level sheet (type 8) only" % T, questIds=quest_ids),
                handlers=[], appearance=None,
                evidence=dict(name="client-sheet", position="sheet(Level)", handlers="missing", appearance="missing", territory="sheet: Level row Territory=%d" % T),
                neededBy=["blk-territories-arr"])


def generate(dest: Path, baseline=None):
    dest = fresh(dest)
    # Replay before application by excluding exactly the original stage files in memory.
    excluded = {p.relative_to(baseline).as_posix() for p in baseline.rglob("*.json")} if baseline else set()
    lwd = prep_scratch(dest)
    sys.path.insert(0, str(lwd / "tools"))
    import build_npcs_world as B                     # existing generator (work/lane-world-data/tools), patched copy
    from common import level_rows, jl as cjl, jd, r4
    import sh
    stage = dest / "stage"
    if stage.exists() or stage.is_symlink():
        raise SystemExit("refusing to overwrite " + str(stage))
    (stage / "data/original-client/npcs").mkdir(parents=True)
    (stage / "data/original-client/npcs-additions").mkdir(parents=True)

    quests, _ = scan_quests()
    have, files = load_have(None, excluded)
    need_npc, need_eobj, touched = collections.defaultdict(set), collections.defaultdict(set), set()
    nq = collections.defaultdict(set)
    for q in quests:
        touched |= set(q["touch"])
        for t, b in q["npc"]:
            need_npc[t].add(b); nq[(t, b)].add(q["id"])
        for t, b in q["eobj"]:
            need_eobj[t].add(b)

    # 0. bgs with a complete pack (markers, layers, gate report) but no placement source: build it with the existing source builder (339 s1h1)
    build_npc_src(lwd, {"s1h1": 339})
    B.CFG[339] = ("s1h1", "level")
    # 1. the whole existing generator, unchanged (reproducible byte-for-byte against work/lane-world-data/out, checked by the checker)
    for T in sorted(B.CFG):
        B.build(T)
    B.build_additions()
    out_npcs = lwd / "out/npcs"
    out_add = lwd / "out/npcs-additions"

    # 2. new full files: generator output for a touched territory that has no file in the main tree
    # Optional group (stage-siblings): these satisfy no quest need (checker 2/5 hold without them); a file makes the host build an event flow for that
    # exact territory id, an integrator decision (see READY.md).
    sib = dest / "stage-siblings"
    if sib.exists() or sib.is_symlink():
        raise SystemExit("refusing to overwrite " + str(sib))
    (sib / "data/original-client/npcs").mkdir(parents=True)
    new_files = []
    for f in sorted(out_npcs.glob("*.json")):
        T = int(f.stem)
        if T in files or T not in touched:
            continue
        needed = T in need_npc or T in need_eobj
        shutil.copyfile(f, (stage if needed else sib) / "data/original-client/npcs" / f.name)
        new_files.append(T)

    # 3. additions of the generator for main files (existing build_additions output): only entries that a needed placement uses
    #    are not filtered; the file is shipped whole (it is the generator's own product, schema original-client-npcs-additions/1)
    add_ts = []
    for f in sorted(out_add.glob("*.json")):
        shutil.copyfile(f, stage / "data/original-client/npcs-additions" / f.name)
        add_ts.append(int(f.stem))

    # 4. what is still missing after 2+3: (a) territories with a main file: regenerate that territory in mode 'level' with the same builder
    #    and take only the entries of the missing ids; (b) territories without any file or layout: Level-sheet-only file
    after, _f = load_have(stage, excluded)
    rev = {v: k for k, v in B.EXISTING.items()}
    pending_main = collections.defaultdict(lambda: dict(npc=set(), eobj=set()))
    pending_new = collections.defaultdict(lambda: dict(npc=set(), eobj=set()))
    for T, bs in need_npc.items():
        for b in bs:
            if ("npc", b) not in after[T]:
                (pending_main if T in _f else pending_new)[T]["npc"].add(b)
    for T, bs in need_eobj.items():
        for b in bs:
            if ("eobj", b) not in after[T]:
                (pending_main if T in _f else pending_new)[T]["eobj"].add(b)
    other_out = lwd / "out_level"
    (other_out / "npcs").mkdir(parents=True, exist_ok=True)
    keep_out = B.OUT
    B.OUT = other_out
    adds = {}
    for T, p in sorted(pending_main.items()):
        if T not in rev:
            adds[T] = dict(note="territory has a main file but no builder bg mapping", npc=sorted(p["npc"]), eobj=sorted(p["eobj"]))
            continue
        B.CFG[T] = (rev[T], "level")
        B.build(T)
        r = cjl(other_out / "npcs" / ("%d.json" % T))
        e = dict(schema="original-client-npcs-additions/1", territory=T, bg=rev[T], appendTo="data/original-client/npcs/%d.json" % T,
                 note="regenerated with build_npcs_world.build(%d, mode level); only the entries of placements a 2.0 quest needs and no other file holds" % T,
                 npcs=[n for n in r["npcs"] if n["enpcBaseId"] in p["npc"]], levelOnlyNpcs=[n for n in r.get("levelOnlyNpcs", []) if n["enpcBaseId"] in p["npc"]],
                 eobjs=[o for o in r["eobjs"] if o["eobjBaseId"] in p["eobj"]], levelOnlyEobjs=[o for o in r.get("levelOnlyEobjs", []) if o["eobjBaseId"] in p["eobj"]])
        # a base that is both a promoted npc and a levelOnly record is already complete in npcs
        e["levelOnlyNpcs"] = [n for n in e["levelOnlyNpcs"] if not n.get("promotedToNpcs")]
        # the host reads npcs[] only: a level-only record without appearance source becomes an npcs[] record of the build_levelonly shape
        lo_rows = level_rows()
        lo_names = sh.read("ENpcResident", {n["enpcBaseId"] for n in e["levelOnlyNpcs"]}).rows if e["levelOnlyNpcs"] else {}
        for n in e["levelOnlyNpcs"]:
            b = n["enpcBaseId"]
            nm = lo_names.get(b, {}).get("Singular") or lo_names.get(b, {}).get("Column0")
            e["npcs"].append(levelonly_npc(T, b, nm, n["levelRow"], lo_rows[n["levelRow"]], sorted(nq[(T, b)])))
        e["levelOnlyNpcs"] = []
        # keep the earlier generator additions of the same territory (same file name): merge, not overwrite
        prev = stage / "data/original-client/npcs-additions" / ("%d.json" % T)
        if prev.exists():
            pd = jl(prev)
            have_inst = {n["instanceId"] for n in pd["npcs"]}
            pd["npcs"] += [n for n in e["npcs"] if n["instanceId"] not in have_inst]
            for k in ("levelOnlyNpcs", "eobjs", "levelOnlyEobjs"):
                pd[k] = e[k]
            pd["note"] = e["note"]
            e = pd
        jd(e, stage / "data/original-client/npcs-additions" / ("%d.json" % T), 1)
        adds[T] = dict(npcs=len(e["npcs"]), levelOnlyNpcs=len(e["levelOnlyNpcs"]), eobjs=len(e["eobjs"]), levelOnlyEobjs=len(e["levelOnlyEobjs"]))
    B.OUT = keep_out

    # (b) Level-sheet-only files (same record shape as build_levelonly.py; that script reads the lane needs, so its body is reused
    #     here on this lane's own need set)
    rows = level_rows()
    lv_made = {}
    for T, p in sorted(pending_new.items()):
        ids = sorted(p["npc"])
        res = sh.read("ENpcResident", set(ids)).rows if ids else {}
        npcs, miss = [], []
        for b in ids:
            nm = res.get(b, {}).get("Singular") or res.get(b, {}).get("Column0")
            lr = [(k, r) for k, r in rows.items() if r["type"] == 8 and r["object"] == b and r["territory"] == T]
            if not lr:
                miss.append(dict(enpcBaseId=b, name=nm, reason="no Level type 8 row for this base in territory %d" % T))
                continue
            npcs += [levelonly_npc(T, b, nm, k, r, sorted(nq[(T, b)])) for k, r in lr]
        eob = []
        for b in sorted(p["eobj"]):
            for k, r in sorted(rows.items()):
                if r["type"] == 45 and r["object"] == b and r["territory"] == T:
                    eob.append(dict(levelRow=k, eobjBaseId=b, position=[r4(r["x"]), r4(r["y"]), r4(r["z"])], radius=r4(r["radius"]),
                                    evidence="sheet(Level Type 45, Territory %d)" % T))
        jd(dict(schema="original-client-npcs/1", territory=T, bg=None, territoryTypes=[T], mode="level-only", status="engineering data; nothing spawned or seen in the client",
                note="No layout cache for this territory in the repository: only Level-sheet placements of the placements 2.0 quests need; handlers/appearance missing "
                     "(read ENpcBase when this territory is built). Generated like work/lane-world-data/tools/build_levelonly.py.",
                counts=dict(npcs=len(npcs), missing=len(miss), levelOnlyEobjs=len(eob)), npcs=npcs, aetherytes=[], eobjs=[], levelOnlyNpcs=[], levelOnlyEobjs=eob,
                unattributed=[], missing=miss),
           stage / "data/original-client/npcs" / ("%d.json" % T), 1)
        lv_made[T] = dict(npcs=len(npcs), missing=miss, eobjs=len(eob))
    summary = dict(newFromGenerator=new_files, additionsFromGenerator=add_ts, additionsRegenerated=adds, levelOnlyFiles=lv_made, travel=travel_delta(dest, stage))
    json.dump(summary, open(dest / "generate-summary.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    return summary


# ------------------------------------------------------------------------------------------------ travel data of the bgs without a pack
NEW_BGS = ["w1eb", "s1p1", "f1h1", "w1h1", "w1ed"]   # 144 Gold Saucer, 250 Wolves' Den Pier, 340 Lavender Beds, 341 Goblet, 388 Chocobo Square


def travel_delta(dest: Path, stage: Path):
    """Bake the missing markers into dest/travel/cache (single-LGB SceneBridge lookups, scratch), run a scratch copy of the existing
    tools/original-client/travel/build_travel_data.py over cache + scratch cache, and keep only what is new against the main-tree files."""
    import subprocess
    tr = dest / "travel"
    if tr.exists() or tr.is_symlink():
        raise SystemExit("refusing to overwrite " + str(tr))
    (tr / "tools").mkdir(parents=True)
    (tr / "out").mkdir()
    subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(HERE / "bake_scratch_markers.py"), str(dest)] + NEW_BGS, check=True, stdout=subprocess.PIPE)
    for n in ("_sheets.py", "build_travel_data.py"):
        shutil.copyfile(ROOT / "tools/original-client/travel" / n, tr / "tools" / n)
    new = str(tr).replace("\\", "/")
    a = (tr / "tools/_sheets.py").read_text("utf-8")
    a = redirect(portable(a), 'EXPANDED = ROOT / "work" / "lane-travel" / "build" / "schemas_expanded"', 'EXPANDED = Path("%s/schemas_expanded")' % new)
    (tr / "tools/_sheets.py").write_text(a, "utf-8")
    b = (tr / "tools/build_travel_data.py").read_text("utf-8")
    b = redirect(portable(b), 'OUT = os.path.join(ROOT, "work/lane-travel/changed/data/original-client/travel")', 'OUT = "%s/out"' % new)
    b = redirect(b, 'for f in sorted(glob.glob(ROOT + "/state/conversion-cache/territories/*/scene/markers.json")):',
                  'for f in sorted(glob.glob(ROOT + "/state/conversion-cache/territories/*/scene/markers.json") + glob.glob("%s/cache/*/scene/markers.json")):' % new)
    (tr / "tools/build_travel_data.py").write_text(b, "utf-8")
    subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(tr / "tools/build_travel_data.py")], check=True, stdout=subprocess.PIPE, cwd=str(tr / "tools"))
    base = ROOT / "data/original-client/travel"
    # the regenerated files must equal the main-tree ones except for what the new markers add
    same = {n: (tr / "out" / n).read_bytes() == (base / n).read_bytes() for n in ("warps.json", "territories.json", "flight.json")}
    zo, zn = jl(base / "zone-lines.json"), jl(tr / "out/zone-lines.json")
    ao, an = jl(base / "aetherytes.json"), jl(tr / "out/aetherytes.json")
    known = {l["exitInstanceId"] for l in zo["zoneLines"]}
    zadd = [l for l in zn["zoneLines"] if l["exitInstanceId"] not in known]
    old_a = {x["aetheryteId"]: x for x in ao["aetherytes"]}
    aadd = [x for x in an["aetherytes"] if json.dumps(old_a[x["aetheryteId"]], sort_keys=True) != json.dumps(x, sort_keys=True)]
    # warp rows whose destination territory is one of the new bgs: PopRange arrival from the same markers
    pops = {}
    for bg in NEW_BGS:
        m = jl(tr / "cache" / bg / "scene/markers.json")
        for p in m["markers"].get("popRanges", []):
            import math
            mt = p["matrix"]
            pops[p["InstanceId"]] = dict(bg=bg, territoryCandidates=m["territoryTypes"], position=[round(x, 3) for x in p["position"]], facing=round(math.atan2(mt[8], mt[10]), 4), layer=p.get("layer"))
    wo = jl(base / "warps.json")["warps"]
    warr = [dict(warpRow=w["warpRow"], name=w["name"], destTerritory=w["destTerritory"], popRange=w["popRange"], arrival=pops[w["popRange"]],
                 label="client-layout (PopRange marker with this InstanceId); Warp row from client-sheet") for w in wo if w.get("popRange") in pops]
    d = stage / "data/original-client/travel/blk-territories-arr"
    d.mkdir(parents=True, exist_ok=True)
    note = ("generated by work/e27/lanes/blk-territories-arr (blk_territories.py generate): tools/original-client/travel/build_travel_data.py re-run on a scratch copy "
            "of the marker cache plus markers of bgs %s baked with single-LGB SceneBridge lookups; only what is NEW against the main-tree file is kept. "
            "Nothing run in a client." % NEW_BGS)
    json.dump(dict(schema="blk-territories-arr-zone-lines-added/1", appendTo="data/original-client/travel/zone-lines.json -> zoneLines[]", note=note, zoneLines=zadd),
              open(d / "zone-lines-added.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    json.dump(dict(schema="blk-territories-arr-aetherytes-arrival/1", replaces="data/original-client/travel/aetherytes.json -> aetherytes[] rows with the same aetheryteId (arrival/levels/crystal filled)", note=note, aetherytes=aadd),
              open(d / "aetherytes-arrival.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    json.dump(dict(schema="blk-territories-arr-warp-arrivals/1", note=note, warps=warr), open(d / "warp-arrivals.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    return dict(sameAsMain=same, zoneLinesAdded=len(zadd), aetherytesChanged=[x["aetheryteId"] for x in aadd], warpArrivals=len(warr),
                withoutArrivalBefore=ao["counts"]["withoutArrival"], withoutArrivalAfter=an["counts"]["withoutArrival"],
                markerCounts={bg: jl(tr / "cache" / bg / "scene/markers.json")["counts"] for bg in NEW_BGS})


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "analyze"
    if mode == "analyze":
        stage = Path(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None
        cov = analyze(stage)
        if "--stdout" in sys.argv:
            print(json.dumps({k: v for k, v in cov.items() if k != "rows"}, ensure_ascii=False))
        else:
            name = "coverage-after.json" if stage else "coverage-before.json"
            with (HERE / name).open("x", encoding="utf-8") as output:
                print(json.dumps(cov, ensure_ascii=False, indent=1), file=output)
            print(name, cov["territories"], "territories; blockers:", cov["blockers"])
    elif mode == "generate":
        print(json.dumps(generate(Path(sys.argv[2]), Path(sys.argv[4]) if sys.argv[3:4] == ["--baseline"] else None), ensure_ascii=False))
