"""Build the ordered main scenario quest (MSQ) chain from local TC sheets only.

Inputs (read-only): exported TC EXH/EXD under 素材提取/named_tables/exd (Quest, ScenarioTree,
JournalGenre/Category/Section, Level, ENpcResident, EObj/EObjName, EventItem, Item,
InstanceContent, ContentFinderCondition, QuestBattle, TerritoryType, PlaceName, Cutscene,
ClassJobCategory, GrandCompany, Emote, GeneralAction, Action, QuestRewardOther, and
the per-quest text sheets quest/<nnn>/<Id>), plus already-built scene marker files
(state/conversion-cache/territories/*/scene/markers.json) for placement cross-checks.

Column names: Quest/Level/ENpcResident/InstanceContent/ContentFinderCondition/
QuestBattle/TerritoryType/Cutscene use the pinned EXDSchema files already stored in the
project (commit 04c6c083, whose Quest header layout tools/story/tc-layout.json verified).
Sheets without a stored schema use physical source-column names (ColumnN, the
tools/job_audit/local_excel.py convention) and each mapping is proven by CHECKS below.

Every emitted field is tagged by provenance in the per-quest "provenance" map:
  local-sheet  value read directly from a local sheet column
  derived      computed from local sheet values by a documented rule
  unknown      not present in local data (server-side quest script, etc.)

Outputs: data/story/msq/chain.json, data/story/msq/quests/<id>.json,
         evidence/story/msq-build.json
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _msq_schema as S  # noqa: E402

PROJECT = Path(__file__).resolve().parents[2]
INSTALL = Path("D:/Download/FINAL FANTASY XIV TC")
EXD = INSTALL / "素材提取/named_tables/exd"
SCHEMAS = {
    "Quest": PROJECT / "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml",
    "Level": PROJECT / "tools/engine_route/town_schemas/Level.yml",
    "ENpcResident": PROJECT / "tools/engine_route/town_schemas/ENpcResident.yml",
    "InstanceContent": PROJECT / "state/test-work/story-schemas/InstanceContent.yml",
    "ContentFinderCondition": PROJECT / "state/test-work/story-schemas/ContentFinderCondition.yml",
    "QuestBattle": PROJECT / "state/test-work/story-schemas/QuestBattle.yml",
    "TerritoryType": PROJECT / "state/test-work/story-schemas/TerritoryType.yml",
    "Cutscene": PROJECT / "state/test-work/story-schemas/Cutscene.yml",
}
TC_LAYOUT = PROJECT / "tools/story/tc-layout.json"
OUT = PROJECT / "data/story/msq"
EVIDENCE = PROJECT / "evidence/story/msq-build.json"
BRANCH = {0: "shared", 1: "limsa", 2: "gridania", 3: "uldah"}  # ScenarioTree Column0 (proved in CHECKS)
SPECIAL_LISTENERS = {5000000: "enemy group (pseudo listener; see ENEMY# layout instances)", 5010000: "duty-or-battle-entry (pseudo listener)", 5020000: "content/battle result (pseudo listener)"}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rd(name, rows=None, want=None, schema=True):
    return S.read(EXD, name, SCHEMAS.get(name) if schema else None, rows=rows, want=want)


def arr(row, prefix, n):
    return [row[f"{prefix}[{i}]"] for i in range(n)]


class Checks:
    def __init__(self):
        self.items = []

    def add(self, name, ok, detail):
        self.items.append({"check": name, "ok": bool(ok), "detail": detail})
        return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--all-quests", action="store_true",
                    help="build the per-quest record of every quest that has an Id (not only the MSQ chain); needs --out; writes no chain.json")
    ap.add_argument("--out", help="output directory for the quest records (default data/story/msq)")
    ap.add_argument("--evidence", help="evidence file (default evidence/story/msq-build.json)")
    args = ap.parse_args()
    global OUT, EVIDENCE
    if args.all_quests and not args.out:
        sys.exit("--all-quests needs --out (data/story/msq belongs to the main-scenario build)")
    if args.out:
        OUT = Path(args.out)
    if args.evidence:
        EVIDENCE = Path(args.evidence)
    chk = Checks()
    unresolved = collections.defaultdict(list)

    # ---------------- schema verification -----------------------------------------------
    fixed, qcols, _, _ = S.named_columns(EXD, "Quest", SCHEMAS["Quest"])
    byname = {c[0]: (c[1], c[2]) for c in qcols}
    layout = json.loads(TC_LAYOUT.read_text("utf-8"))["sheets"]["Quest"]["fields"]
    alias = lambda k: re.sub(r"\.(\d)$", r"[\1]", k)
    mism = [k for k, v in layout.items() if byname.get(alias(k)) != tuple(v)]
    chk.add("Quest schema offsets equal tc-layout.json verified offsets", not mism,
            f"{len(layout) - len(mism)}/{len(layout)} fields equal; mismatches={mism}")
    src = {c[0]: c[3] for c in qcols}
    chk.add("Quest reward columns agree with tools/job_audit/build_quest_rewards.py source columns",
            src["GilReward"] == 1442 and [src[f"Reward[{i}]"] for i in range(7)] == list(range(1452, 1459))
            and [src[f"OptionalItemReward[{i}]"] for i in range(5)] == list(range(1480, 1485)),
            "GilReward=src1442, Reward[0..6]=src1452..1458, OptionalItemReward[0..4]=src1480..1484 (independently used by data/jobs/quest-rewards.json)")

    # ---------------- sheets -------------------------------------------------------------
    quests = rd("Quest")
    tree = rd("ScenarioTree", schema=False)
    jg = rd("JournalGenre", schema=False)
    jc = rd("JournalCategory", schema=False)
    js = rd("JournalSection", schema=False)
    tt = rd("TerritoryType")
    pn = rd("PlaceName", schema=False, want={"Column0"})
    cjc = rd("ClassJobCategory", schema=False, want={"Column0"})
    gc = rd("GrandCompany", schema=False, want={"Column0"})
    ic = rd("InstanceContent")
    cfc = rd("ContentFinderCondition")
    ctype = rd("ContentType", schema=False, want={"Column0"})
    qb = rd("QuestBattle")
    cut = rd("Cutscene")
    exv = rd("ExVersion", schema=False, want={"Column0"})
    item = rd("Item", schema=False, want={"Column9"})
    eitem = rd("EventItem", schema=False, want={"Column0", "Column14"})
    emote = rd("Emote", schema=False, want={"Column0"})
    gact = rd("GeneralAction", schema=False, want={"Column0"})
    qro = rd("QuestRewardOther", schema=False)
    eobj = rd("EObj", schema=False, want={"Column9"})
    eobjn = rd("EObjName", schema=False, want={"Column0"})
    bnpcn = rd("BNpcName", schema=False, want={"Column0"})
    try:
        action = S.read(EXD, "Action", None, want={"Column0"})
    except Exception as e:  # noqa: BLE001
        action = {}
        unresolved["sheets"].append(f"Action names unreadable: {e}")
    aeth = rd("Aetheryte", schema=False, want={"Column8", "Column10"})
    cjob = rd("ClassJob", schema=False, want={"Column0", "Column1"})
    level = rd("Level")
    enpc = rd("ENpcResident", want={"Singular", "Title"})

    def pname(i):
        return pn.get(i, {}).get("Column0", "") if i else ""

    def tname(t):
        r = tt.get(t)
        return pname(r["PlaceName"]) if r else ""

    # ---------------- column-mapping cross-checks (known quests) ------------------------
    q = quests
    chk.add("Quest 66130 is 歡迎來到沙漠之都 issued by ENpcResident 1003987 維蒙德 and ended at 1003988 莫莫蒂",
            q[66130]["Name"] == "歡迎來到沙漠之都" and enpc[q[66130]["IssuerStart"]]["Singular"] == "維蒙德"
            and enpc[q[66130]["TargetEnd"]]["Singular"] == "莫莫蒂",
            {"name": q[66130]["Name"], "issuer": enpc[q[66130]["IssuerStart"]]["Singular"], "target": enpc[q[66130]["TargetEnd"]]["Singular"]})
    lv = level[q[66130]["IssuerLocation"]]
    chk.add("Level row of 66130 IssuerLocation points to its issuer in an Ul'dah territory sharing the w1t1 scene with TerritoryType 130 (182 is the opening variant)",
            lv["Object"] == q[66130]["IssuerStart"] and tt[lv["Territory"]]["Bg"].split("/level/")[0] == tt[130]["Bg"].split("/level/")[0],
            {"level": q[66130]["IssuerLocation"], "object": lv["Object"], "territory": lv["Territory"], "place": tname(lv["Territory"])})
    chk.add("JournalGenre Column1 -> JournalCategory and JournalCategory Column3 -> JournalSection (0 = 主線任務1, 1 = 主線任務2)",
            jg[1]["Column1"] == 1 and jc[1]["Column3"] == 0 and js[0]["Column0"].startswith("主線任務") and jc[13]["Column3"] == 1,
            {"genre1": jg[1]["Column3"], "category1": jc[1]["Column0"], "section0": js[0]["Column0"], "category13": jc[13]["Column0"], "section1": js[1]["Column0"]})
    st_open = {k: tree[k]["Column0"] for k in (65575, 65643, 66130)}
    chk.add("ScenarioTree Column0 is the start-city branch (2 Gridania 65575, 1 Limsa 65643, 3 Ul'dah 66130); Column6 is the order key",
            st_open == {65575: 2, 65643: 1, 66130: 3}, st_open)
    nonmono = [(k, p) for k in tree for p in arr(q[k], "PreviousQuest", 3) if p in tree and tree[p]["Column6"] >= tree[k]["Column6"]]
    chk.add("Every MSQ predecessor link has a smaller ScenarioTree Column6", not nonmono, f"violations={nonmono[:10]}")
    chk.add("Item Column9 is the item name (66064 reward 6213 is a minion item)", item[6213]["Column9"] == "無敵號模型", item[6213]["Column9"])
    chk.add("EventItem Column0 is the key-item name and Column14 the owning quest (66064 letters)",
            eitem[2000445]["Column14"] == 66064 and "親筆信" in eitem[2000445]["Column0"], eitem[2000445])
    chk.add("EObj Column9 is the event data link (2001854 -> quest 66196)", eobj[2001854]["Column9"] == 66196, eobj[2001854])
    chk.add("InstanceContent 4 links to ContentFinderCondition 沙斯塔夏 (Quest 65781 INSTANCEDUNGEON0=4)",
            "沙斯塔夏" in cfc[ic[4]["ContentFinderCondition"]]["Name"], cfc[ic[4]["ContentFinderCondition"]]["Name"])
    chk.add("GrandCompany Column0 names", [gc[i]["Column0"] for i in (1, 2, 3)] == ["黑渦團", "雙蛇黨", "不滅隊"], [gc[i]["Column0"] for i in (1, 2, 3)])

    # ---------------- listener field semantics check -----------------------------------
    # Schema names QuestListenerParams fields Listener, ConditionValue, Behavior, ActorSpawnSeq, ActorDespawnSeq ...
    # Observed: ActorSpawnSeq holds the sequence (1..n, 255 final) and ActorDespawnSeq the ToDo index
    # (255 = not a ToDo target). Verified below: for targets, Level[ToDoLocation].Object == Listener.
    def listeners(row):
        out = []
        for i in range(64):
            lid = row[f"QuestListenerParams[{i}].Listener"]
            if not lid:
                continue
            out.append({"listener": lid, "seq": row[f"QuestListenerParams[{i}].ActorSpawnSeq"],
                        "todoIndex": row[f"QuestListenerParams[{i}].ActorDespawnSeq"],
                        "uint8A": row[f"QuestListenerParams[{i}].QuestUInt8A"],
                        "conditionType": row[f"QuestListenerParams[{i}].ConditionType"],
                        "conditionValue": row[f"QuestListenerParams[{i}].ConditionValue"],
                        "behavior": row[f"QuestListenerParams[{i}].Behavior"]})
        return out

    def todos(row):
        out = []
        for i in range(24):
            locs = [row[f"TodoParams[{i}].ToDoLocation[{j}]"] for j in range(8)]
            seq = row[f"TodoParams[{i}].ToDoCompleteSeq"]
            if not seq and not any(locs):
                continue
            out.append({"index": i, "completesSeq": seq, "qty": row[f"TodoParams[{i}].ToDoQty"],
                        "countableNum": row[f"TodoParams[{i}].CountableNum"], "levels": [x for x in locs if x]})
        return out

    # ---------------- MSQ set and order ---------------------------------------------------
    def section_of(qid):
        g = q[qid]["JournalGenre"]
        c = jg.get(g, {}).get("Column1")
        return jc.get(c, {}).get("Column3") if c is not None else None

    msq_ids = sorted(set(tree) & set(q), key=lambda k: (tree[k]["Column6"], tree[k]["Column0"], k))
    genre_msq = {k for k in q if section_of(k) in (0, 1)}
    chk.add("ScenarioTree rows == quests whose JournalGenre->Category->Section is a main-scenario section, plus the 3 opening quests",
            set(tree) - genre_msq == {65575, 65643, 66130} and genre_msq <= set(tree),
            {"tree": len(tree), "genreMsq": len(genre_msq), "treeOnly": sorted(set(tree) - genre_msq), "genreOnly": sorted(genre_msq - set(tree))[:20]})

    # ---------------- placement indices ---------------------------------------------------
    by_object = collections.defaultdict(list)
    for lid, r in level.items():
        if r["Object"]:
            by_object[r["Object"]].append(lid)
    built, markers_by_instance, enpc_markers = {}, {}, collections.defaultdict(list)
    terr_dirs = PROJECT / "state/conversion-cache/territories"
    in_progress = {}
    for d in sorted(terr_dirs.iterdir()) if terr_dirs.exists() else []:
        mfile = d / "scene/markers.json"
        bg_code = d.name
        tts = [t for t, r in tt.items() if r["Bg"] and r["Bg"].split("/level/")[0].endswith("/" + bg_code)]
        if mfile.exists():
            m = json.loads(mfile.read_text("utf-8"))
            for t in m.get("territoryTypes", []):
                built[t] = {"scene": d.name, "markers": str(mfile.relative_to(PROJECT)).replace("\\", "/")}
            for kind in ("eventNpcs", "eventObjects", "popRanges", "aetherytes"):
                for mk in m["markers"].get(kind, []):
                    markers_by_instance[mk["InstanceId"]] = (d.name, kind, mk)
                    base = (((mk.get("nativeData") or {}).get("ParentData") or {}).get("ParentData") or {}).get("BaseId") \
                        or ((mk.get("nativeData") or {}).get("ParentData") or {}).get("BaseId")
                    if base and kind in ("eventNpcs", "eventObjects"):
                        enpc_markers[base].append((d.name, mk["InstanceId"], mk["position"]))
        else:
            for t in tts:
                in_progress[t] = {"scene": d.name, "parts": sorted(p.name for p in d.iterdir())}
    level_marker_checks = []
    spawn_index = {}
    base_index = collections.defaultdict(collections.Counter)
    for sf in terr_dirs.glob("*/spawns/spawns.json") if terr_dirs.exists() else []:
        sd = json.loads(sf.read_text("utf-8"))
        for g in sd.get("groups", []):
            for pt in g.get("points", []):
                spawn_index[pt["instanceId"]] = {"bnpcName": g["bnpcName"]["id"], "territory": sd["territory"]["territoryType"],
                                                 "position": pt["position"], "layer": pt.get("layer"), "category": g.get("category"),
                                                 "bnpcBase": g["bnpcBase"]["id"]}
            base_index[g["bnpcBase"]["id"]][(g["bnpcName"]["id"], g["bnpcName"]["tcName"], sd["territory"]["territoryType"], g.get("category"))] += g.get("count", 0)

    def base_candidates(base, territories=()):
        """BNpcBase -> BNpcName candidates from captured spawn groups (reference-derived pairing)."""
        cands = [{"bnpcNameId": n, "name": bnpcn.get(n, {}).get("Column0", nm), "territoryId": t, "category": c, "count": k}
                 for (n, nm, t, c), k in base_index.get(base, {}).items()]
        local = [c for c in cands if c["territoryId"] in territories]
        return local or cands

    def place(level_id):
        r = level.get(level_id)
        if not r:
            return None
        res = {"levelId": level_id, "territoryId": r["Territory"], "territoryName": tname(r["Territory"]),
               "mapId": r["Map"], "position": [round(r["X"], 3), round(r["Y"], 3), round(r["Z"], 3)],
               "radius": round(r["Radius"], 3), "levelType": r["Type"], "object": r["Object"]}
        mk = markers_by_instance.get(level_id)
        if mk:
            d = math.dist(mk[2]["position"], [r["X"], r["Y"], r["Z"]])
            res["sceneMarker"] = {"scene": mk[0], "kind": mk[1], "instanceId": level_id, "distanceToLevel": round(d, 3)}
            level_marker_checks.append(d)
        return res

    def obj_kind(oid):
        if oid in SPECIAL_LISTENERS:
            return "special"
        if oid in enpc:
            return "ENpcResident"
        if oid in eobj:
            return "EObj"
        return "unknown"

    def obj_name(oid):
        k = obj_kind(oid)
        if k == "ENpcResident":
            return enpc[oid]["Singular"]
        if k == "EObj":
            return eobjn.get(oid, {}).get("Column0", "")
        if k == "special":
            return SPECIAL_LISTENERS[oid]
        return ""

    def actor(oid, level_id=None, hint_territories=()):
        res = {"id": oid, "kind": obj_kind(oid), "name": obj_name(oid)}
        if res["kind"] == "ENpcResident" and enpc[oid].get("Title"):
            res["title"] = enpc[oid]["Title"]
        if level_id:
            p = place(level_id)
            if p:
                res["placement"] = p
                res["placementBasis"] = "local-sheet: Quest Level row"
                if p["object"] != oid:
                    res["placementNote"] = f"Level.Object={p['object']} differs from actor"
        if "placement" not in res and oid in by_object:
            cands = [place(l) for l in by_object[oid]]
            pref = [c for c in cands if c["territoryId"] in hint_territories] or cands
            res["placementCandidates"] = pref[:6]
            res["placementBasis"] = "derived: Level rows whose Object equals this actor" + (" (filtered to quest territories)" if pref is not cands else "")
        if oid in enpc_markers:
            res["sceneInstances"] = [{"scene": s, "instanceId": i, "position": [round(x, 3) for x in p]} for s, i, p in enpc_markers[oid][:6]]
        if "placement" not in res and "placementCandidates" not in res and "sceneInstances" not in res:
            res["placementBasis"] = "unknown: no Level row or built-scene marker"
        return res

    # ---------------- text sheets ----------------------------------------------------------
    text_root = EXD / "quest"

    def text_sheet(native):
        try:
            serial = int(native.rsplit("_", 1)[1])
        except (IndexError, ValueError):
            return None, []
        name = f"quest/{serial // 100:03}/{native}"
        if not (EXD / (name + ".exh")).exists():
            return name, None
        rows = S.read(EXD, name)
        out = []
        for rid, r in sorted(rows.items()):
            key, txt = r.get("Column0", ""), r.get("Column1", "")
            out.append({"row": rid, "key": key, "text": txt, "rawHex": r.get("Column1RawHex", "")})
        return name, out

    def classify(native, key):
        k = key[len("TEXT_" + native.upper() + "_"):] if key.upper().startswith("TEXT_" + native.upper() + "_") else key
        if k.startswith("SEQ_"):
            return "journal", k
        if k.startswith("TODO_"):
            return "todo", k
        if k.startswith(("SYSTEM", "POP", "QST", "CHOICE", "DIALOG", "VOICEMAN", "Q1", "Q2", "Q3", "A1", "A2", "A3")):
            return "system", k
        if re.fullmatch(r"[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*_\d{3}(?:_\d+)?", k):
            return "dialogue", k
        return "other", k

    # ---------------- per quest ------------------------------------------------------------
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "quests").mkdir(exist_ok=True)
    census = collections.Counter()
    chain, terr_first = [], {}
    stats = collections.Counter()
    listener_ok = listener_bad = listener_area = 0
    mismatch_kinds = collections.Counter()
    loop_ids = sorted(k for k, r in q.items() if r["Id"]) if args.all_quests else msq_ids
    for order, qid in enumerate(loop_ids):
        row = q[qid]
        native = row["Id"]
        prov = {}
        params = [(row[f"QuestParams[{i}].ScriptInstruction"], row[f"QuestParams[{i}].ScriptArg"]) for i in range(50)
                  if row[f"QuestParams[{i}].ScriptInstruction"]]
        for ins, _ in params:
            census[re.sub(r"\d+$", "#", re.sub(r"_?\d+$", "#", ins))] += 1
        pmap = collections.defaultdict(list)
        for ins, v in params:
            pmap[re.sub(r"_?\d+$", "", ins)].append((ins, v))
        terr_params = [v for _, v in pmap.get("TERRITORYTYPE", [])]
        td = todos(row)
        lis = listeners(row)
        # listener roles. Observed field use (QuestListenerParams): ActorSpawnSeq = sequence, ActorDespawnSeq = ToDo index
        # (255 = not a ToDo target). Kill listeners carry a BNpcBase id in Listener and the layout instance in ConditionValue
        # (ConditionType 3), e.g. 66039: Listener 187 / ConditionValue 3952090 = captured spawn of 棱柱礦爬蟲.
        terr_hint = set(terr_params)
        for li in lis:
            lid = li["listener"]
            t = next((x for x in td if x["index"] == li["todoIndex"]), None) if li["todoIndex"] != 255 else None
            lv_rows = [level.get(l, {}) for l in (t["levels"] if t else [])]
            objs = {r.get("Object") for r in lv_rows} - {0, None}
            terr_hint |= {r.get("Territory") for r in lv_rows if r}
            if lid in SPECIAL_LISTENERS:
                li["role"], li["kind"] = ("enemy-group" if lid == 5000000 else "content-result"), "special"
            elif lid < 1000000:
                if any(r.get("Object") == lid and r.get("Type") == 12 for r in lv_rows):
                    li["role"], li["kind"] = "target", "Aetheryte"
                else:
                    li["kind"] = "BNpcBase"
                    li["role"] = "enemy" if li["conditionType"] == 3 or li["todoIndex"] == 255 else "enemy-target"
                    sp = spawn_index.get(li["conditionValue"])
                    if sp:
                        li["bnpcName"] = {"id": sp["bnpcName"], "name": bnpcn.get(sp["bnpcName"], {}).get("Column0", ""),
                                          "basis": "exact layout instance in captured spawn list (reference-derived pairing)"}
                    else:
                        li["bnpcNameCandidates"] = base_candidates(lid, terr_hint)[:6]
            elif li["todoIndex"] == 255:
                li["role"], li["kind"] = "present", obj_kind(lid)
            else:
                li["kind"] = obj_kind(lid)
                if not objs:
                    li["role"] = "area-target"  # ToDo marker is an area (Level.Object 0, Level.Type 51)
                    listener_area += 1
                elif lid in objs:
                    li["role"] = "target"
                    listener_ok += 1
                else:
                    li["role"] = "present-indexed"  # e.g. the issuer standing by during seq 1 (66104 莫莫蒂)
                    listener_bad += 1
                    mismatch_kinds[(li["kind"], lid == row["IssuerStart"])] += 1
        # issuer / target
        issuer = actor(row["IssuerStart"], row["IssuerLocation"])
        final_levels = [l for t in td if t["completesSeq"] == 255 for l in t["levels"]]
        tgt_level = next((l for l in final_levels if level.get(l, {}).get("Object") == row["TargetEnd"]), None)
        target = actor(row["TargetEnd"], tgt_level, terr_params)
        if not tgt_level and final_levels:
            target["finalTodoLevels"] = [place(l) for l in final_levels]
        prov.update({"name": "local-sheet", "issuer": "local-sheet (Quest.IssuerStart/IssuerLocation -> Level)",
                     "target": "local-sheet (Quest.TargetEnd); placement derived from final ToDo Level whose Object==TargetEnd"})
        # sequences
        seqs = collections.OrderedDict()
        for li in lis:
            seqs.setdefault(li["seq"], []).append(li)
        def lref(li):
            r = {"id": li["listener"], "kind": li["kind"], "role": li["role"],
                 "name": obj_name(li["listener"]) if li["kind"] in ("ENpcResident", "EObj", "special") else ""}
            if li["kind"] == "BNpcBase":
                r["layoutInstanceId"] = li["conditionValue"]
                if "bnpcName" in li:
                    r["bnpcName"] = li["bnpcName"]
                else:
                    r["bnpcNameCandidates"] = li.get("bnpcNameCandidates", [])
                    r["bnpcNameBasis"] = ("unresolved: BNpcBase shared by several captured BNpcNames; not bound" if len(r["bnpcNameCandidates"]) > 1
                                          else "single captured candidate for this BNpcBase (reference-derived; placement not confirmed)" if r["bnpcNameCandidates"]
                                          else "unknown: no captured spawn for this BNpcBase")
            if li["kind"] == "Aetheryte":
                r["placeName"] = pname(aeth.get(li["listener"], {}).get("Column8"))
            return r
        todo_out = []
        for t in td:
            lvls = [place(l) for l in t["levels"]]
            mine = [li for li in lis if li["todoIndex"] == t["index"] or (li["kind"] == "BNpcBase" and li["seq"] == t["completesSeq"])]
            todo_out.append({**t, "levelDetails": [x for x in lvls if x],
                             "targets": [lref(li) for li in mine if li["role"] in ("target", "area-target", "enemy-target", "enemy", "enemy-group", "content-result")],
                             "standingBy": [lref(li) for li in mine if li["role"] == "present-indexed"]})
        seq_out = []
        for s, ls in seqs.items():
            seq_out.append({"seq": s, "listeners": [{**lref(li), "todoIndex": li["todoIndex"], "uint8A": li["uint8A"]} for li in ls]})
        # content links
        content = {"instanceContent": [], "questBattles": [], "territoryParams": [], "popRanges": []}
        for ins, v in pmap.get("INSTANCEDUNGEON", []):
            c = ic.get(v)
            ent = {"instruction": ins, "instanceContentId": v}
            if c:
                cf = cfc.get(c["ContentFinderCondition"], {})
                ent.update(cfcId=c["ContentFinderCondition"], name=cf.get("Name", ""), territoryId=cf.get("TerritoryType"),
                           territoryName=tname(cf.get("TerritoryType")), contentType=ctype.get(cf.get("ContentType"), {}).get("Column0", ""),
                           levelRequired=cf.get("ClassJobLevelRequired"), bossBNpcBase=c.get("BNpcBaseBoss"))
            else:
                unresolved["instanceContent"].append({"quest": qid, "id": v})
            content["instanceContent"].append(ent)
        for c_id in arr(row, "InstanceContent", 3):
            if c_id and c_id not in [x["instanceContentId"] for x in content["instanceContent"]]:
                c = ic.get(c_id, {})
                cf = cfc.get(c.get("ContentFinderCondition"), {})
                content["instanceContent"].append({"instruction": "Quest.InstanceContent", "instanceContentId": c_id, "cfcId": c.get("ContentFinderCondition"),
                                                   "name": cf.get("Name", ""), "territoryId": cf.get("TerritoryType"), "territoryName": tname(cf.get("TerritoryType"))})
        for ins, v in pmap.get("QUESTBATTLE", []):
            b = qb.get(v)
            ent = {"instruction": ins, "questBattleId": v}
            bt = [t for t, r in tt.items() if r["QuestBattle"] == v]
            ent.update(territoryIds=bt, territoryNames=[tname(t) for t in bt])
            if b:
                ent["linkedQuest"] = b.get("Quest")
            else:
                ent["note"] = "no QuestBattle sheet row with this id" + ("; TerritoryType.QuestBattle back-link found" if bt else "")
                if not bt:
                    unresolved["questBattle"].append({"quest": qid, "id": v})
            content["questBattles"].append(ent)
        for ins, v in pmap.get("TERRITORYTYPE", []):
            content["territoryParams"].append({"instruction": ins, "territoryId": v, "name": tname(v), "bg": tt.get(v, {}).get("Bg", "")})
        content["aetherytes"] = [{"instruction": ins, "aetheryteId": v, "territoryId": aeth.get(v, {}).get("Column10"),
                                  "placeName": pname(aeth.get(v, {}).get("Column8")),
                                  "basis": "local-sheet Aetheryte Column10 territory / Column8 PlaceName (mapping checked on row 9 = Ul'dah 130)"}
                                 for ins, v in pmap.get("AETHERYTE", [])]
        for ins, v in pmap.get("POPRANGE", []):
            p = place(v)
            mk = markers_by_instance.get(v)
            content["popRanges"].append({"instruction": ins, "id": v, "levelRow": p,
                                         "sceneMarker": {"scene": mk[0], "kind": mk[1], "position": mk[2]["position"]} if mk else None})
        enemies = []
        for ins, v in pmap.get("ENEMY", []):
            ent = {"instruction": ins, "layoutInstanceId": v}
            sp = spawn_index.get(v)
            if v < 1000000:
                ent = {"instruction": ins, "bnpcBaseId": v, "bnpcNameCandidates": base_candidates(v, terr_hint)[:6],
                       "basis": "small ENEMY value is a BNpcBase id (same id space as kill listeners); names are spawn-capture candidates, not bound"}
                stats["enemyBaseIds"] += 1
            elif sp:
                ent.update(bnpcNameId=sp["bnpcName"], name=bnpcn.get(sp["bnpcName"], {}).get("Column0", ""), territory=sp["territory"],
                           position=sp["position"], layer=sp["layer"], bnpcBaseId=sp["bnpcBase"],
                           basis="reference-derived instance->BNpcName (Sapphire spawn capture); name local-sheet BNpcName")
                stats["enemyInstancesResolved"] += 1
            else:
                ent["basis"] = "unknown: quest BNpc layout instance not in any captured spawn list; BNpcName lives in the quest LGB layer"
                stats["enemyInstancesUnresolved"] += 1
            enemies.append(ent)
        # cutscenes
        cuts = []
        for ins, v in params:
            if re.match(r"^(?:NCUT_|CUT_|CUTSCENE)", ins):
                path = cut.get(v, {}).get("Path") if v else None
                cuts.append({"instruction": ins, "cutsceneId": v, "path": ("cut/" + path + ".cutb") if path else None})
                stats["cutsceneRefs"] += 1
                stats["cutsceneRefsWithPath"] += bool(path)
        # items in params
        items_used = []
        for ins, v in pmap.get("ITEM", []):
            if v in eitem:
                items_used.append({"instruction": ins, "eventItemId": v, "name": eitem[v]["Column0"]})
            elif v in item:
                items_used.append({"instruction": ins, "itemId": v, "name": item[v]["Column9"]})
            else:
                items_used.append({"instruction": ins, "id": v})
        unlock_params = [{"instruction": ins, "value": v} for ins, v in params if ins.startswith(("UNLOCK", "COLLECT_", "SCREEN_IMAGE", "SCREENIMAGE", "HOWTO", "HOW_TO", "CONTENTSTUTORIAL", "REWARD_"))]
        # rewards
        rtype = row["ItemRewardType"]
        fixed_items = []
        for i in range(7):
            rid = row[f"Reward[{i}]"]
            if not rid:
                continue
            if rtype in (1, 3, 5):
                fixed_items.append({"itemId": rid, "name": item.get(rid, {}).get("Column9", ""), "count": row[f"ItemCountReward[{i}]"], "stain": row[f"RewardStain[{i}]"]})
            else:
                fixed_items.append({"linkType": rtype, "id": rid, "count": row[f"ItemCountReward[{i}]"], "note": "QuestClassJobReward/BeastRankBonus link (subrow sheet, not expanded)"})
        opt_items = [{"itemId": rid, "name": item.get(rid, {}).get("Column9", ""), "count": row[f"OptionalItemCountReward[{i}]"], "hq": row[f"OptionalItemIsHQReward[{i}]"]}
                     for i in range(5) if (rid := row[f"OptionalItemReward[{i}]"])]
        rewards = {"gil": row["GilReward"], "expFactor": row["ExpFactor"], "items": fixed_items, "optionalItems": opt_items,
                   "currency": {"itemId": row["CurrencyReward"], "count": row["CurrencyRewardCount"]} if row["CurrencyReward"] else None,
                   "emote": {"id": row["EmoteReward"], "name": emote.get(row["EmoteReward"], {}).get("Column0", "")} if row["EmoteReward"] else None,
                   "action": {"id": row["ActionReward"], "name": action.get(row["ActionReward"], {}).get("Column0", "")} if row["ActionReward"] else None,
                   "generalActions": [{"id": g, "name": gact.get(g, {}).get("Column0", "")} for g in arr(row, "GeneralActionReward", 2) if g],
                   "systemReward": [s for s in arr(row, "SystemReward", 2) if s],
                   "otherReward": {"id": row["OtherReward"], "name": qro.get(row["OtherReward"], {}).get("Column1", "")} if row["OtherReward"] else None,
                   "instanceContentUnlock": None, "gcTypeReward": row["GCTypeReward"] or None,
                   "expAmount": None}
        if row["InstanceContentUnlock"]:
            c = ic.get(row["InstanceContentUnlock"], {})
            cf = cfc.get(c.get("ContentFinderCondition"), {})
            rewards["instanceContentUnlock"] = {"instanceContentId": row["InstanceContentUnlock"], "cfcId": c.get("ContentFinderCondition"),
                                                "name": cf.get("Name", ""), "territoryId": cf.get("TerritoryType")}
        # Unlocks. CFC.UnlockQuest is NOT used: 84 CFC rows carry a value but none of the verified story dungeons
        # (Sastasha/Tam-Tara/Copperbell, Lakshmi CFC 263) do, so that column is unverified for this purpose.
        unlocks = []
        if rewards["instanceContentUnlock"]:
            unlocks.append({"kind": "instance", "name": rewards["instanceContentUnlock"]["name"], "basis": "local-sheet Quest.InstanceContentUnlock"})
        if any(i.startswith("UNLOCK_ADD_NEW_CONTENT_TO_CF") for i, _ in params):
            for c_ in content["instanceContent"]:
                unlocks.append({"kind": "instance", "name": c_.get("name", ""), "cfcId": c_.get("cfcId"),
                                "basis": "derived: INSTANCEDUNGEON# param + UNLOCK_ADD_NEW_CONTENT_TO_CF instruction"})
        for a_ in content["aetherytes"]:
            unlocks.append({"kind": "aetheryte", "name": a_["placeName"], "aetheryteId": a_["aetheryteId"], "basis": "derived: AETHERYTE# param (attunement step)"})
        for ins, v in params:
            if ins.startswith("UNLOCK_") and not ins.startswith("UNLOCK_ADD_NEW_CONTENT_TO_CF") and not ins.startswith("UNLOCK_IMAGE"):
                unlocks.append({"kind": "system", "instruction": ins, "value": v, "basis": "local-sheet QuestParams instruction name (meaning from the name only)"})
        for e_ in ("emote", "action", "otherReward"):
            if rewards[e_]:
                unlocks.append({"kind": e_, "name": rewards[e_].get("name", ""), "basis": "local-sheet Quest reward column"})
        rewards["unlocks"] = unlocks
        prov["rewards"] = "local-sheet (Quest reward columns); unlocks derived from params; expAmount unknown (needs ParamGrow formula, not mapped)"
        # requirements
        prev = [p for p in arr(row, "PreviousQuest", 3) if p]
        req = {"previousQuests": [{"id": p, "name": q.get(p, {}).get("Name", ""), "isMsq": p in tree} for p in prev],
               "previousQuestJoin": row["PreviousQuestJoin"], "previousQuestJoinMeaning": {1: "all", 2: "any"}.get(row["PreviousQuestJoin"], "unknown"),
               "questLock": [x for x in arr(row, "QuestLock", 2) if x],
               "classJobLevel": row["ClassJobLevel[0]"], "classJobLevel2": row["ClassJobLevel[1]"],
               "classJobCategory": {"id": row["ClassJobCategory0"], "name": cjc.get(row["ClassJobCategory0"], {}).get("Column0", "")},
               "classJobCategory1": {"id": row["ClassJobCategory1"], "name": cjc.get(row["ClassJobCategory1"], {}).get("Column0", "")} if row["ClassJobCategory1"] else None,
               "classJobRequired": row["ClassJobRequired"] or None,
               "grandCompany": {"id": row["GrandCompany"], "name": gc.get(row["GrandCompany"], {}).get("Column0", "")} if row["GrandCompany"] else None,
               "grandCompanyRank": row["GrandCompanyRank"] or None,
               "startClassVariant": {"classJobId": row["ClassJobUnlock"], "name": cjob.get(row["ClassJobUnlock"], {}).get("Column0", ""),
                                     "basis": "local-sheet Quest.ClassJobUnlock; equals the guild named in ToDo text on all 8 start variants (CHECKS); used by 24 quests in total"} if row["ClassJobUnlock"] else None,
               "acceptChecks": [{"instruction": ins, "questId": v, "name": q.get(v, {}).get("Name", "")} for ins, v in params if ins.startswith("QST_ACCEPT_CHECK")]}
        prov["requirements"] = "local-sheet; previousQuestJoin meaning (1 all / 2 any) derived from opening variants (CHECKS)"
        # text
        tname_sheet, trows = text_sheet(native)
        text = {"sheet": tname_sheet, "present": trows is not None}
        if trows is not None:
            groups = collections.defaultdict(list)
            for r in trows:
                kind, k = classify(native, r["key"])
                if r["text"] in ("無", "空"):
                    continue
                ent = {"row": r["row"], "key": k, "text": r["text"]}
                if "〔…〕" in r["text"]:
                    ent["rawHex"] = r["rawHex"]
                    stats["textRowsWithDynamicMacros"] += 1
                groups[kind].append(ent)
            text.update({"journal": [x for x in groups["journal"] if x["text"]], "todo": [x for x in groups["todo"] if x["text"]],
                         "dialogue": [x for x in groups["dialogue"] if x["text"]], "system": [x for x in groups["system"] if x["text"]],
                         "other": [x for x in groups["other"] if x["text"]]})
            speakers = collections.Counter(re.sub(r"_\d{3}(?:_\d+)?$", "", x["key"]) for x in text["dialogue"])
            text["speakers"] = dict(speakers)
            for kind in ("journal", "todo", "dialogue", "system", "other"):
                stats["textRows_" + kind] += len(text[kind])
            stats["textRows"] += sum(1 for r in trows if r["text"])
        else:
            unresolved["textSheets"].append({"quest": qid, "sheet": tname_sheet})
        if trows is not None:
            todo_text = {x["key"]: x["text"] for x in text["todo"]}
            for t in todo_out:
                t["text"] = todo_text.get(f"TODO_{t['index']:02}", "")
        prov["text"] = "local-sheet (quest/<nnn>/<Id> text sheet)" if trows is not None else "unknown (text sheet not exported)"
        prov["objectives"] = "local-sheet (TodoParams, QuestListenerParams); listener field meaning derived (seq/todo-index verified against Level.Object)"
        prov["stepLogic"] = "unknown (quest Lua/server script not in local data)"
        prov.update({
            "scenarioTree": "local-sheet (ScenarioTree; column meaning derived, CHECKS)",
            "journal": "local-sheet (JournalGenre/Category/Section; column meaning derived, CHECKS)",
            "expansion": "local-sheet (Quest.Expansion -> ExVersion)",
            "placeName": "local-sheet (Quest.PlaceName -> PlaceName)",
            "territories": "derived (union of issuer/target/ToDo Level territories, TERRITORYTYPE# params, instance and QuestBattle territories); sceneMarkers/sceneWorkStarted from project scene caches",
            "content": "local-sheet (INSTANCEDUNGEON#/QUESTBATTLE#/TERRITORYTYPE#/AETHERYTE#/POPRANGE# params resolved through their sheets; Aetheryte columns derived)",
            "enemies": "local-sheet ids; BNpcName only via captured spawn instances (reference-derived pairing), else candidates/unknown",
            "cutscenes": "local-sheet (CUT*/NCUT* params -> Cutscene.Path; playback unknown)",
            "itemsUsed": "local-sheet (ITEM# -> EventItem/Item names)",
            "unlockParams": "local-sheet (QuestParams instruction names; meaning from the name only)",
            "scriptActors": "local-sheet ids/names; placement local-sheet when a Level row exists, derived candidates otherwise",
            "scriptEventObjects": "local-sheet (EOBJECT# -> EObjName, often empty in TC)",
            "questParams": "local-sheet (raw)",
        })
        # territories referenced
        terrs = []
        for t in [issuer.get("placement", {}).get("territoryId"), target.get("placement", {}).get("territoryId")] + \
                 [d["territoryId"] for t_ in todo_out for d in t_["levelDetails"]] + terr_params + \
                 [c.get("territoryId") for c in content["instanceContent"]] + [t for b in content["questBattles"] for t in b.get("territoryIds", [])]:
            if t and t not in terrs:
                terrs.append(t)
        for t in terrs:
            terr_first.setdefault(t, qid)
        st = tree.get(qid)
        rec = {"id": qid, "order": order, "nativeId": native, "name": row["Name"],
               "scenarioTree": {"orderKey": st["Column6"], "branch": BRANCH.get(st["Column0"], st["Column0"]), "chapterGroup": st["Column3"],
                                "indexInGroup": st["Column5"], "displayIndex": st["Column1"], "imageKey": st["Column4"]} if st else None,
               "journal": {"genreId": row["JournalGenre"], "genre": jg.get(row["JournalGenre"], {}).get("Column3", ""),
                           "categoryId": jg.get(row["JournalGenre"], {}).get("Column1"),
                           "category": jc.get(jg.get(row["JournalGenre"], {}).get("Column1"), {}).get("Column0", ""),
                           "section": js.get(section_of(qid), {}).get("Column0", "") if section_of(qid) is not None else ""},
               "expansion": {"id": row["Expansion"], "name": exv.get(row["Expansion"], {}).get("Column0", "")},
               "placeName": {"id": row["PlaceName"], "name": pname(row["PlaceName"])},
               "requirements": req, "issuer": issuer, "target": target,
               "territories": [{"id": t, "name": tname(t), "sceneMarkers": t in built, "sceneWorkStarted": t in in_progress} for t in terrs],
               "rewards": rewards, "content": content, "enemies": enemies, "itemsUsed": items_used, "unlockParams": unlock_params,
               "cutscenes": cuts,
               "objectives": {"todoCount": len(todo_out), "todos": todo_out, "sequences": seq_out},
               "scriptActors": [actor(v, None, terr_params) for ins, v in params if re.fullmatch(r"ACTOR\d+", ins) and v],
               "scriptEventObjects": [{"instruction": ins, "id": v, "name": obj_name(v)} for ins, v in params if ins.startswith("EOBJECT")],
               "questParams": [{"instruction": a, "value": b} for a, b in params],
               "text": text, "provenance": prov}
        if args.all_quests:
            rec["inMsq"] = st is not None
            (OUT / "quests" / f"{qid}.json").write_text(json.dumps(rec, ensure_ascii=False, separators=(",", ":")), "utf-8")
        else:
            (OUT / "quests" / f"{qid}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1), "utf-8")
        all_built = bool(terrs) and all(t in built for t in terrs)
        if st is None:
            stats["quests"] += 1
            stats["issuerPlaced"] += "placement" in issuer
            stats["targetPlaced"] += "placement" in target
            stats["withInstance"] += bool(content["instanceContent"])
            stats["withQuestBattle"] += bool(content["questBattles"])
            stats["withCutscene"] += bool(cuts)
            continue
        chain.append({"order": order, "id": qid, "name": row["Name"], "branch": rec["scenarioTree"]["branch"],
                      "orderKey": st["Column6"], "expansion": rec["expansion"]["name"], "genre": rec["journal"]["genre"],
                      "level": row["ClassJobLevel[0]"], "prev": prev, "prevJoin": rec["requirements"]["previousQuestJoinMeaning"],
                      "classJobCategory": rec["requirements"]["classJobCategory"]["name"],
                      "grandCompany": (req["grandCompany"] or {}).get("name"),
                      "issuer": {"id": issuer["id"], "name": issuer["name"], "territoryId": issuer.get("placement", {}).get("territoryId")},
                      "target": {"id": target["id"], "name": target["name"], "territoryId": target.get("placement", {}).get("territoryId")},
                      "todoCount": len(todo_out), "territories": terrs, "allTerritoriesHaveSceneMarkers": all_built,
                      "instances": [c.get("name") for c in content["instanceContent"]], "questBattles": [b["questBattleId"] for b in content["questBattles"]],
                      "unlocks": [u.get("name") or u.get("instruction") for u in unlocks], "gil": row["GilReward"], "textPresent": trows is not None})
        stats["quests"] += 1
        stats["issuerPlaced"] += "placement" in issuer
        stats["targetPlaced"] += "placement" in target
        stats["targetPlacedAny"] += any(k in target for k in ("placement", "placementCandidates", "finalTodoLevels"))
        stats["allTerritoriesHaveSceneMarkers"] += all_built
        stats["withInstance"] += bool(content["instanceContent"])
        stats["withQuestBattle"] += bool(content["questBattles"])
        stats["withCutscene"] += bool(cuts)
    if args.all_quests:
        ev_all = {"generatedBy": "tools/story/build_msq.py --all-quests", "installedBuild": (INSTALL / "game/ffxivgame.ver").read_text().strip(),
                  "quests": stats["quests"], "inMsq": len(msq_ids), "checks": chk.items, "counts": dict(stats),
                  "unresolved": {k: v[:50] for k, v in unresolved.items()}, "unresolvedCounts": {k: len(v) for k, v in unresolved.items()}}
        EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
        EVIDENCE.write_text(json.dumps(ev_all, ensure_ascii=False, indent=1), "utf-8")
        if not args.quiet:
            print(json.dumps({"counts": dict(stats), "unresolvedCounts": ev_all["unresolvedCounts"]}, ensure_ascii=False))
        if not all(c["ok"] for c in chk.items):
            sys.exit(2)
        return
    chk.add("QuestListener (seq, todo-index) reading: ToDo-indexed ENpc/EObj listeners equal Level.Object of that ToDo (statistical, not proof)",
            listener_bad <= listener_ok * 0.05, {"match": listener_ok, "standingByWithTodoIndex": listener_bad,
                                                 "areaMarkerTodos (Level.Object 0, not comparable)": listener_area,
                                                 "standingByKinds [kind, isIssuer]": {f"{k[0]}|issuer={k[1]}": v for k, v in mismatch_kinds.items()}})
    q65865 = json.loads((OUT / "quests/65865.json").read_text("utf-8"))
    e0 = q65865["enemies"][0] if q65865["enemies"] else {}
    names = {c["name"] for c in e0.get("bnpcNameCandidates", [])}
    chk.add("Small ENEMY#/listener ids are BNpcBase ids: 65865 ENEMY0=136 is not BNpcName (row 136 = 污濁的水元精) but its captured BNpcBase group is 光蚊群, matching ToDo 討伐光蚊群",
            e0.get("bnpcBaseId") == 136 and bnpcn.get(136, {}).get("Column0") != "光蚊群" and "光蚊群" in names and "光蚊群" in q65865["objectives"]["todos"][0].get("text", ""),
            {"enemy0": e0, "BNpcName[136]": bnpcn.get(136, {}).get("Column0"), "todo": q65865["objectives"]["todos"][0].get("text"),
             "note": "BNpcBase->BNpcName pairing comes from the Sapphire spawn capture (reference-derived); a base can map to several names (187 -> four 礦爬蟲 names), so names are bound only for exact layout instances"})
    if level_marker_checks:
        chk.add("Quest Level rows with the same InstanceId in built scene markers lie at the same position",
                max(level_marker_checks) < 1.0, {"compared": len(level_marker_checks), "maxDistance": round(max(level_marker_checks), 4)})

    # ---------------- routes, territory order, coverage --------------------------------
    by_id = {c["id"]: c for c in chain}
    # Route = quests reachable from the city's opening through PreviousQuest links (join 1 = all, 2 = any),
    # restricted to ScenarioTree branch shared/city. ScenarioTree tags only the opening stretch with a city,
    # so the city-specific convergence quests (e.g. 66064 vs 66043/66082) are separated by reachability.
    routes, route_excluded = {}, {}
    for city in ("uldah", "gridania", "limsa"):
        done, route = set(), []
        for c in chain:
            if c["branch"] not in ("shared", city):
                continue
            pre = [p for p in c["prev"] if p in tree]
            ok = (not pre) if not c["prev"] else (all(p in done for p in pre) if c["prevJoin"] == "all" else any(p in done for p in pre))
            if c["prev"] and not pre:
                ok = True  # predecessor outside the MSQ tree (none observed); recorded below
                unresolved["prevOutsideTree"].append(c["id"])
            if ok:
                done.add(c["id"])
                route.append(c["id"])
        routes[city] = route
        route_excluded[city] = [c["id"] for c in chain if c["branch"] in ("shared", city) and c["id"] not in done]
    per_exp = collections.OrderedDict()
    for c in chain:
        e = per_exp.setdefault(c["genre"], {"quests": 0, "allTerritoriesHaveSceneMarkers": 0, "textPresent": 0, "withInstance": 0})
        e["quests"] += 1
        e["allTerritoriesHaveSceneMarkers"] += c["allTerritoriesHaveSceneMarkers"]
        e["textPresent"] += c["textPresent"]
        e["withInstance"] += bool(c["instances"])
    variants = collections.defaultdict(list)
    for c in chain:
        variants[(c["orderKey"], c["branch"])].append(c["id"])
    alt = {f"{k[0]}:{k[1]}": v for k, v in variants.items() if len(v) > 1}
    class_names = {v["Column0"]: v["Column1"] for k, v in cjob.items() if 1 <= k <= 7 or k in (26, 29)}
    gc_names = [gc[i]["Column0"] for i in (1, 2, 3)]
    for k, ids in alt.items():
        for i in ids:
            by_id[i]["alternativeGroup"] = k
            detail = json.loads((OUT / "quests" / f"{i}.json").read_text("utf-8"))
            texts = " ".join(t.get("text", "") for t in detail["objectives"]["todos"]) + " " + detail["name"]
            hint = [abbr for nm, abbr in class_names.items() if nm + "行會" in texts] or [g for g in gc_names if g in texts]
            by_id[i]["variantHint"] = {"value": hint, "basis": "derived: start-class guild or Grand Company name in the quest name/ToDo text; the selection rule itself is server script (unknown)"}
    terr_order = []
    seen = set()
    uldah_set = set(routes["uldah"])
    for c in chain:
        if c["id"] not in uldah_set:
            continue
        for t in c["territories"]:
            if t not in seen:
                seen.add(t)
                r = tt.get(t, {})
                terr_order.append({"territoryId": t, "name": tname(t), "bg": r.get("Bg", ""), "firstQuestId": c["id"], "firstQuestName": c["name"],
                                   "firstQuestOrder": c["order"], "expansion": c["expansion"], "intendedUse": r.get("TerritoryIntendedUse"),
                                   "sceneMarkers": t in built, "sceneWorkStarted": t in in_progress,
                                   "viaAlternative": c.get("alternativeGroup"),
                                   "firstNonAlternativeQuest": next(({"id": x["id"], "name": x["name"], "order": x["order"]} for x in chain
                                                                     if x["id"] in uldah_set and t in x["territories"] and not x.get("alternativeGroup")), None)})
    variants8 = {i: by_id[i]["variantHint"]["value"] for g in alt.values() for i in g if by_id[i]["variantHint"]["value"] and by_id[i]["variantHint"]["value"][0] in class_names.values()}
    cls_abbr = {k: v["Column1"] for k, v in cjob.items()}
    agree = {i: (h[0], cls_abbr.get(q[i]["ClassJobUnlock"])) for i, h in variants8.items()}
    chk.add("Quest.ClassJobUnlock equals the start class named in the ToDo guild text on every start-class variant",
            len(agree) == 8 and all(a == b for a, b in agree.values()), agree)
    joins = []
    for c in chain:
        for g in alt.values():
            if len(set(c["prev"]) & set(g)) >= 2:
                joins.append((c["id"], c["prevJoin"]))
    chk.add("PreviousQuestJoin 2 = any: every quest whose predecessors include 2+ mutually exclusive variants uses join 2",
            joins and all(j == "any" for _, j in joins), joins)
    lv9 = level.get(3885037, {})
    chk.add("Aetheryte Column10 is the territory (row 9 = 130) and Level 3885037 (66104 ToDo 0) is Type 12 with Object 9 in 130",
            aeth.get(9, {}).get("Column10") == 130 and lv9.get("Type") == 12 and lv9.get("Object") == 9 and lv9.get("Territory") == 130,
            {"aetheryte9": aeth.get(9), "level": {k: lv9.get(k) for k in ("Type", "Object", "Territory")}})
    camp = json.loads((PROJECT / "config/story/campaign.json").read_text("utf-8"))
    camp_cut = next((cs["path"] for ch in camp["chapters"] for qq in ch["quests"] if qq["id"] == 66130 for cs in qq["cutscenes"]), None)
    mine = json.loads((OUT / "quests/66130.json").read_text("utf-8"))["cutscenes"]
    chk.add("Cutscene.Path resolution agrees with the independently verified campaign.json CUTB path (66130 CUT_EVENT 188)",
            camp_cut is not None and any(c_["cutsceneId"] == 188 and c_["path"] == camp_cut for c_ in mine), {"campaign": camp_cut, "msq": mine})
    chain_doc = {"schemaVersion": 1, "installedBuild": (INSTALL / "game/ffxivgame.ver").read_text().strip(),
                 "generatedBy": "tools/story/build_msq.py",
                 "ordering": "ScenarioTree Column6 order key (verified monotone over all PreviousQuest links), then branch, then id. Quests sharing one orderKey and branch are alternatives (start class or Grand Company variants); see alternativeGroups.",
                 "branches": "shared + one start-city branch (ScenarioTree Column0: 1 limsa, 2 gridania, 3 uldah)",
                 "routes": routes, "routeExcluded": route_excluded, "alternativeGroups": alt, "quests": chain,
                 "uldahTerritoryOrder": terr_order}
    (OUT / "chain.json").write_text(json.dumps(chain_doc, ensure_ascii=False, indent=1), "utf-8")
    npc_ids = {c["issuer"]["id"] for c in chain} | {c["target"]["id"] for c in chain}
    evidence = {"generatedBy": "tools/story/build_msq.py", "installedBuild": chain_doc["installedBuild"],
                "inputs": {"exdRoot": str(EXD), "schemas": {k: {"path": str(v.relative_to(PROJECT)).replace("\\", "/"), "sha256": sha(v)} for k, v in SCHEMAS.items()},
                           "questExh": {"sha256": sha(EXD / "Quest.exh")}, "scenesWithMarkers": sorted({v["scene"] for v in built.values()}),
                           "scenesStartedWithoutMarkers": sorted({v["scene"] for v in in_progress.values()}), "missingExdPages": S.MISSING_PAGES},
                "checks": chk.items, "counts": dict(stats), "perJournalGenre": per_exp,
                "routes": {k: len(v) for k, v in routes.items()}, "alternativeGroups": len(alt),
                "routeQuestsPerCharacter": {k: len(v) - sum(len(set(g) & set(v)) - 1 for g in alt.values() if set(g) & set(v)) for k, v in routes.items()},
                "distinctIssuerTargetNpcs": len(npc_ids),
                "sceneMarkerTerritories": sorted(built), "sceneWorkStartedTerritories": sorted(in_progress),
                "sceneMarkersDefinition": "sceneMarkers = a state/conversion-cache/territories/<bg>/scene/markers.json exists for the TerritoryType's scene. It means placement data exists, NOT that the map is finished or client-verified (Western Thanalan 140 has markers but is still in progress).",
                "uldahRouteTerritories": len(terr_order),
                "questParamInstructionCensus": dict(census.most_common()),
                "unresolved": {k: v[:50] for k, v in unresolved.items()}, "unresolvedCounts": {k: len(v) for k, v in unresolved.items()},
                "notInLocalData": ["quest step logic (server-side quest scripts)", "exact EXP amounts (ParamGrow formula not mapped)",
                                   "BNpcName of kill targets: Quest data gives BNpcBase ids (kill listeners, small ENEMY#) and quest-layer layout instances (large ENEMY#, listener ConditionValue); the instance->BNpcName binding lives in the quest LGB layer and is resolved here only where a spawn capture exists",
                                   f"QuestBattle rows {sorted({u['id'] for u in unresolved.get('questBattle', [])})[:3]}... (ids >= 5000) are referenced by quests but the local QuestBattle sheet only holds rows {min(qb)}-{max(qb)}",
                                   "solo-duty internals (QuestBattle params only list script instructions; wave logic is server-side)",
                                   "cutscene playback (CUTB references only)"]}
    EVIDENCE.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE.write_text(json.dumps(evidence, ensure_ascii=False, indent=1), "utf-8")
    if not args.quiet:
        print(json.dumps({"counts": dict(stats), "routes": evidence["routes"], "checks": [(c["check"][:70], c["ok"]) for c in chk.items],
                          "unresolvedCounts": evidence["unresolvedCounts"]}, ensure_ascii=False, indent=1))
    if not all(c["ok"] for c in chk.items):
        sys.exit(2)


if __name__ == "__main__":
    main()
