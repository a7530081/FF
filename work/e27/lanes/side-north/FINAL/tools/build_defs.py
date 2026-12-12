"""E27 lane side-north: regenerate data/original-client/quests/e27-side-north/* (2.0 side quests issued in 庫爾札斯中央高地 155 and 摩杜納 156, Lv<=50).

Usage (venv python, isolated):
  python -I -B -X utf8 build_defs.py --repo <repo root, read only> --tc <TC install root, read only> --work <scratch dir> --out <defs dir>   (all required; FINAL/tools copy, no machine defaults)
Inputs (read only): data/story/quests-index.json + data/story/quests/quests/<id>.json + data/story/scenes/<id>.json (decoded TC Quest sheet and quest Lua),
  data/original-client/{npcs,spawns,quest-battles,quests/playable.json,quests/coverage-arr.json,quests/quest-exp.json}, the evidence pack under work/world-evidence-pack,
  the installed TC EXD sheets (Quest/Level/ENpcResident/BNpcName/Item/EventItem via the vendored pipeline, TerritoryType/Map/MapMarker/PlaceName here).
The pipeline/ folder holds vendored copies of the repo's own quest-record builder, scene mapper and plan builder (PIPELINE-DIFF.txt lists every changed line).
Nothing is written outside --work and --out. Needs the TC install; check_defs.py does not.
Labels: MEASURED (sheet row / file read), INFERRED (reasoning from those), OPEN (needs a live session or a design decision)."""
import argparse
import collections
import json
import math
import os
import re
import runpy
import shutil
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("--repo", required=True)
ap.add_argument("--tc", required=True, help="TC install root (read only), e.g. the folder holding 素材提取/named_tables/exd")
ap.add_argument("--work", required=True)
ap.add_argument("--out", required=True)
args = ap.parse_args()
REPO = Path(args.repo).resolve()
WORK = Path(args.work).resolve()
OUT = Path(args.out).resolve()
os.environ["E27SN_REPO"] = str(REPO)
os.environ["E27SN_OUT"] = str(WORK)
os.environ["E27SN_TC"] = str(Path(args.tc).resolve())
WORK.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(HERE / "pipeline"))
sys.stdout.reconfigure(encoding="utf-8")

TERRITORIES = {155: "庫爾札斯中央高地", 156: "摩杜納"}
SERVED = ["cutscene", "guild-join", "hand-over", "scene-zone-move"]     # work/original-client-run/event_flow.py:376 SUPPORTED_CAPABILITIES = ClientQuests.cs:105
MODELLED_CATEGORIES = {1: "所有職業", 34: "戰鬥精英 魔法導師"}               # categories that ClientQuests.CategoryJobs does not restrict (so the rules' accept gate is exact enough)
# Quests another lane already defines (file or register entry). Evidence = the lane's own patch / register.json (scanned 2026-12-12).
OVERLAP = {
    65630: ("gap-unlock-1", "e27-gap-unlock-1/65630.json, held"), 65893: ("gap-unlock-1", "e27-gap-unlock-1/65893.json, held"),
    65966: ("gap-unlock-1", "e27-gap-unlock-1/65966.json, held"), 66677: ("gap-unlock-1", "e27-gap-unlock-1/66677.json, held"),
    66752: ("gap-unlock-1", "e27-gap-unlock-1/66752.json, register"), 66946: ("gap-unlock-1", "e27-gap-unlock-1/66946.json, held"),
    67062: ("gap-unlock-1", "e27-gap-unlock-1/67062.json, held"),
    66515: ("gap-unlock-2", "e27-gap-unlock-2/66515.json, held"), 66947: ("gap-unlock-2", "e27-gap-unlock-2/66947.json, held"),
    65632: ("gap-unlock-2", "register.json held (no file)"), 65894: ("gap-unlock-2", "register.json held (no file)"),
    65896: ("gap-unlock-2", "register.json held (no file)"), 65967: ("gap-unlock-2", "register.json held (no file)"),
    67061: ("gap-unlock-2", "register.json held (no file)"),
    66751: ("gap-data-2", "e27-gap-data-2/66751.json (also gap-data-3 register, gap-unlock-2 covered)"),
}
# Lanes that touch a quest of ours only through a data table (the quest itself stays defined here).
RELATED = {
    65552: "open-levequest leve-unlock-table (camp leve unlock quest)", 65553: "open-levequest leve-unlock-table", 65554: "open-levequest leve-unlock-table",
    66957: "open-glamour dossier (prism quests; no definition file there)", 66958: "open-glamour dossier (prism quests; no definition file there)",
    67094: "open-dye (dye table; quest not defined there)", 66528: "c5-sys-hunts (hunting log mention)", 67017: "c5-sys-achievements (mention)",
    65968: "c5-sys-achievements (mention)", 66031: "c5-sys-achievements (mention)", 65700: "leve / c5-sys-leves (mention)",
    66030: "duty2x-c (CFC clear sequence)", 66736: "duty2x-c (mention)", 66737: "duty2x-c (CFC clear sequence)", 66738: "duty2x-c (CFC clear sequence)",
    66739: "duty2x-c (CFC clear sequence)", 66844: "duty2x-c (CFC clear sequence)", 66845: "duty2x-c (CFC clear sequence)", 67010: "duty2x-c (CFC clear sequence)",
    67095: "duty2x-c (CFC clear sequence)",
}


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf8"))


def jdump(p, obj):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")


# ------------------------------------------------------------------ selection (data/story/quests-index.json = decoded TC Quest sheet)
qindex = jload(REPO / "data/story/quests-index.json")["quests"]
SEL = [x for x in qindex if (x["issuer"] or {}).get("territoryId") in TERRITORIES and x["expansion"] == "新生艾奧傑亞" and x["level"] <= 50
       and not x["inMsq"] and x["section"] not in ("職業任務", "")]
SEL.sort(key=lambda x: x["id"])
ALL_IDS = [x["id"] for x in SEL]
by_idx = {x["id"]: x for x in qindex}
DEF_IDS = [i for i in ALL_IDS if i not in OVERLAP]

# ------------------------------------------------------------------ pipeline: records -> scenes -> plans
import common as C            # noqa: E402  (vendored)
import build_quest_steps as B  # noqa: E402
ctx = B.load_ctx()
records = {}
for i in ALL_IDS:
    records[str(i)] = B.build_record(ctx, i, [{"group": "side", "name": "north"}], None)
jdump(WORK / "records.json", records)
import build_scenes as BS     # noqa: E402
import sapphire_ref as SR     # noqa: E402
BS.OUT.mkdir(parents=True, exist_ok=True)
by_sapphire = SR.load_methods()
for i in ALL_IDS:
    scene = BS.M.load_scene(i)
    if scene:
        jdump(BS.OUT / f"{i}.json", BS.build_one(str(i), records[str(i)], scene, by_sapphire, None))
import contextlib   # noqa: E402
with contextlib.redirect_stdout(open(os.devnull, "w")):   # the vendored script prints its before/after summary
    runpy.run_path(str(HERE / "pipeline/build_playable_general.py"), run_name="__e27sn__")
allp = jload(WORK / "pg/allplans.json")
plans, caps_of, why_of = ({int(k): v for k, v in allp[n].items()} for n in ("plans", "caps", "why"))
blocked_ids = {b["questId"] for b in jload(WORK / "pg/playable-blocked.json")["blocked"]}


# ------------------------------------------------------------------ sheets read here: TerritoryType/Map/MapMarker/PlaceName, BNpcName, ENpcResident, EventItem
EXD = C.EXD
S = C.S
tt = S.read(EXD, "TerritoryType", REPO / "state/test-work/story-schemas/TerritoryType.yml", rows=set(TERRITORIES))
placename = S.read(EXD, "PlaceName", None, want={"Column0"})
mapsheet = S.read(EXD, "Map", None, rows={tt[t]["Map"] for t in TERRITORIES})


def marker_rows(range_id):
    data = (EXD / "MapMarker_0.exd").read_bytes()
    isz = struct.unpack_from(">I", data, 8)[0]
    for rid, off in struct.iter_unpack(">II", data[32:32 + isz]):
        if rid != range_id:
            continue
        size, sub = struct.unpack_from(">IH", data, off)
        body = data[off + 6:off + 6 + size]
        stride = len(body) // sub
        out = []
        for k in range(sub):
            b = body[k * stride + 2:(k + 1) * stride]
            icon, pn = struct.unpack_from(">HH", b, 0)
            x, y = struct.unpack_from(">hh", b, 6)
            out.append({"x": x, "y": y, "icon": icon, "placeNameId": pn, "type": b[10], "dataType": b[13], "tail": b[15]})
        return out
    raise KeyError(range_id)


HUBS = {}   # territory -> list of (placeNameId, name, px, py)
MAPCHECK = {}
for t in TERRITORIES:
    m = mapsheet[tt[t]["Map"]]
    size_factor, off_x, off_y, rng = m["Column7"], m["Column8"], m["Column9"], m["Column5"]
    assert size_factor == 100 and off_x == 0 and off_y == 0, (t, size_factor, off_x, off_y)
    rows = marker_rows(rng)
    HUBS[t] = [(r["placeNameId"], placename[r["placeNameId"]]["Column0"], r["x"], r["y"]) for r in rows
               if r["placeNameId"] and r["icon"] and r["dataType"] == 0 and r["tail"] == 0 and placename[r["placeNameId"]]["Column0"] and r["placeNameId"] != 593]
    npcs_t = jload(REPO / f"data/original-client/npcs/{t}.json")
    aeth = npcs_t["aetherytes"][0]["position"]
    apx = (aeth[0] + 1024, aeth[2] + 1024)
    nearest = min((math.hypot(r["x"] - apx[0], r["y"] - apx[1]), r) for r in rows if r["icon"] == 60453 or r["placeNameId"] == 0 and r["icon"] in (60453, 60434))
    MAPCHECK[t] = {"mapId": tt[t]["Map"], "mapMarkerRange": rng, "sizeFactor": size_factor, "offsets": [off_x, off_y], "formula": "pixel = world(x or z) + 1024 (SizeFactor 100, offsets 0): INFERRED",
                   "aetheryteWorld": aeth, "aetheryteMarkerDistancePx": round(nearest[0], 1), "markerCount": len(rows)}


def hub_of(territory, pos):
    px, py = pos[0] + 1024, pos[2] + 1024
    d, pid, name, hx, hy = min((math.hypot(x - px, y - py), pid, name, x, y) for pid, name, x, y in HUBS[territory])
    return {"placeNameId": pid, "name": name, "distancePx": round(d, 1), "markerPx": [hx, hy]}


bnpc = S.read(EXD, "BNpcName", None, want={"Column0"})
enpc = ctx.enpc
eitem = ctx.eitem
exp_tab = jload(REPO / "data/original-client/quests/quest-exp.json")


def original_exp(factor, level):
    if not factor:
        return 0
    return math.floor(factor * exp_tab["scaledQuestXp"][level - 1] * exp_tab["questExpModifier"][level - 1] / 100)


playable_cur = {q["questId"] for q in jload(REPO / "data/original-client/quests/playable.json")["quests"]}
coverage = {q["questId"]: q for q in jload(REPO / "data/original-client/quests/coverage-arr.json")["quests"]}
npc_files = {t: jload(REPO / f"data/original-client/npcs/{t}.json") for t in TERRITORIES}
npc_all = {}
for f in (REPO / "data/original-client/npcs").glob("*.json"):
    d = jload(f)
    for n in d["npcs"]:
        npc_all.setdefault(n["enpcBaseId"], []).append((d["territory"], n))


def npc_presence(qid, base):
    out = []
    for t, n in npc_all.get(base, []):
        linked = [h for h in n.get("handlers", []) if h.get("questId") == qid]
        out.append({"territory": t, "spawnPolicy": n["spawn"]["policy"], "questGateIds": n["spawn"].get("questIds", []), "instanceId": n["instanceId"], "questHandler": [h["role"] for h in linked]})
    return out


# ------------------------------------------------------------------ classification
def eff_caps(i):
    """The pipeline's capability tags, unchanged. Precedent: the pipeline tags hand-over only for deliver-item steps; a trade inside a report scene (32 quests already in
    playable.json, e.g. 66460, 65864) carries no tag. Such quests get e27.reportTradeScenes instead (answer carrier of NpcTrade is OPEN, M2)."""
    return sorted(caps_of.get(i, []))


def report_trades(i):
    return [{"seq": s["seq"], "stepType": s["type"], "actor": it["actorName"], "scene": it["headScene"], "eventItems": sorted({t["name"] for t in it["tradeItems"]})}
            for s in plans[i]["steps"] for it in s["interactions"] if (it["handsOverItems"] or it["tradeItems"]) and s["type"] != "deliver-item"]


def blockers_of(i):
    r = records[str(i)]
    why = why_of.get(i, [])
    caps = eff_caps(i)
    out = []
    step_types = [s["type"] for s in r["steps"]]
    if "unknown" in step_types:
        out.append({"code": "unknown-step-type", "detail": "the record has a step the typer could not classify (step types %s)" % step_types})
    for w in why:
        if w.startswith("kill target BNpcBase"):
            out.append({"code": "kill-unbound", "detail": w})
        elif "has no UI8 counter" in w or w.startswith("kill counter var"):
            out.append({"code": "kill-counter", "detail": w})
        elif "has no spawn dataset group" in w:
            out.append({"code": "kill-no-spawn-group", "detail": w})
        elif "have no scene mapping" in w:
            out.append({"code": "scene-unmapped", "detail": w})
        elif "order alone" in w:
            out.append({"code": "scene-order-dp", "detail": w})
        elif w == "instance entry" or "instance-entry" in w:
            out.append({"code": "instance-duty", "detail": w})
        elif "not in the placement files" in w or "has no placement" in w or "not placed" in w:
            out.append({"code": "npc-placement", "detail": w})
        elif "no EObj target or area row" in w:
            out.append({"code": "eobj-target", "detail": w})
        else:
            out.append({"code": "gate", "detail": w})
    unserved = sorted(set(caps) - set(SERVED))
    for c in unserved:
        out.append({"code": "capability-" + c, "detail": "front serves %s; this quest also needs %s" % (SERVED, c)})
    items = {t["eventItemId"] for s in plans[i]["steps"] for it in s["interactions"] for t in it["tradeItems"]}
    if len(items) > 1 and "hand-over" in caps:
        out.append({"code": "capability-hand-over-multi", "detail": "hand-over of %d different event items %s: only the single-item hand-over (OF_QUEST_ALLOW_HANDOVER=1) is served; the multi-trade table (trade-multi.json, OF_QUEST_TRADE_MULTI=1) lists 66207/65856 only" % (len(items), sorted(items))})
    cat = r["requirements"]["classJobCategory"]
    if cat["id"] not in MODELLED_CATEGORIES:
        out.append({"code": "class-category-unmodelled", "detail": "ClassJobCategory %d %s: ClientQuests.CategoryJobs has no entry (no crafter/gatherer job in the rules), so the rules would let any job accept it" % (cat["id"], cat["name"])})
    # de-duplicate (kill-counter repeats per enemy)
    seen, uniq = set(), []
    for b in out:
        k = (b["code"], b["detail"])
        if k not in seen:
            seen.add(k)
            uniq.append(b)
    return uniq


def prereq_status(p):
    if p in playable_cur:
        return "playable-list (data/original-client/quests/playable.json)"
    if p in OVERLAP:
        return "defined by lane %s" % OVERLAP[p][0]
    if p in STATUS:
        return "side-north %s" % STATUS[p]
    c = coverage.get(p)
    if c:
        return "coverage-arr %s%s" % (c["status"], (": " + ", ".join(c.get("blockedBy", []))) if c.get("blockedBy") else "")
    return "unlisted (not in playable.json, coverage-arr or a side-north definition)"


STATUS = {}
for i in DEF_IDS:
    STATUS[i] = "registrable" if not blockers_of(i) else "held"

# ------------------------------------------------------------------ per-quest definition files
QDIR = OUT
for old in list(QDIR.glob("[0-9]*.json")) + list((QDIR / "scenes").glob("*.json") if (QDIR / "scenes").exists() else []):
    old.unlink()
reference_enemies = {}
for i in DEF_IDS:
    sq = jload(REPO / f"data/story/quests/quests/{i}.json")
    reference_enemies[i] = [{"bnpcNameId": e.get("bnpcNameId"), "name": e.get("name"), "bnpcBaseId": e.get("bnpcBaseId"), "layoutInstanceId": e.get("layoutInstanceId"), "territory": e.get("territory"),
                             "position": e.get("position"), "basis": e.get("basis"), "tier": "REFERENCE (Sapphire spawn capture pairing; not TC placement evidence)"} for e in sq.get("enemies", [])]

# kill-target candidates for kills whose BNpcBase has no BNpcName in the quest sheet (rule L2 of work/e25c/tools/kill_bindings.py: the legacy layout spawn groups of
# data/original-client/spawns/<territory>.json that carry the same BNpcBase). A candidate is a CLUE (INFERRED); it never opens a quest.
spawn_by_base = collections.defaultdict(lambda: collections.defaultdict(set))
for f in (REPO / "data/original-client/spawns").glob("*.json"):
    if not f.stem.isdigit():
        continue
    for g in jload(f).get("ambient", []):
        b = g["bnpcBase"]["value"] if isinstance(g["bnpcBase"], dict) else g["bnpcBase"]
        n = g["bnpcName"]["id"]
        n = n["value"] if isinstance(n, dict) else n
        spawn_by_base[int(b)][int(f.stem)].add((int(n), g.get("groupKey")))


def kill_candidates(i):
    out = []
    seen = set()
    for st in plans[i]["steps"]:
        for k in st["kills"]:
            if k.get("bnpcNameId") or (st["seq"], k["bnpcBaseId"]) in seen:
                continue
            seen.add((st["seq"], k["bnpcBaseId"]))
            terr = {t: sorted({n for n, _ in v}) for t, v in spawn_by_base.get(k["bnpcBaseId"], {}).items()}
            home = terr.get(plans[i]["issuer"]["territoryId"], [])
            out.append({"seq": st["seq"], "todoIndex": k["todoIndex"], "bnpcBaseId": k["bnpcBaseId"],
                        "spawnDatasetNamesByTerritory": {str(t): [{"bnpcNameId": n, "name": bnpc[n]["Column0"]} for n in v] for t, v in sorted(terr.items())},
                        "verdict": ("unique name in the issuer's territory" if len(home) == 1 else "ambiguous in the issuer's territory" if home else "no spawn group in the issuer's territory"),
                        "tier": "INFERRED (legacy layout spawn group, tier legacy_layout_candidate); not a binding"})
    return out


inventory = []
register, register_scenes, held = [], [], []
for i in ALL_IDS:
    x = by_idx[i]
    r = records[str(i)]
    iss = r["issuer"]
    hub = hub_of(iss["territoryId"], iss["position"])
    sheet_rewards = jload(REPO / f"data/story/quests/quests/{i}.json")["rewards"]
    rw = r["rewards"]
    rewards = {"gil": rw["gil"], "expFactor": rw["expFactor"], "originalExp": original_exp(rw["expFactor"], r["level"]),
               "originalExpNote": "floor(ExpFactor * ScaledQuestXP(Lq) * QuestExpModifier(Lq) / 100) with quest-exp.json (TC ParamGrow columns 6/14, MEASURED); formula shape INFERRED (community datamining), same rule as RunService.Quests.cs original-front-quest-exp-v1",
               "items": [{"itemId": it["itemId"], "name": it["name"], "count": it["count"]} for it in rw["items"]],
               "optionalItems": [{"itemId": it["itemId"], "name": it["name"], "count": it["count"]} for it in rw["optionalItems"]],
               "systemRewards": rw["systemRewards"], "sheetRewards": sheet_rewards, "evidence": "client-sheet"}
    row = {"questId": i, "name": r["name"], "level": r["level"], "genre": r["genre"], "category": x["category"], "section": x["section"],
           "issuerTerritory": iss["territoryId"], "issuerTerritoryName": TERRITORIES[iss["territoryId"]], "hub": hub["name"], "hubPlaceNameId": hub["placeNameId"],
           "issuer": {"id": iss["id"], "name": iss["name"]}, "receiver": {"id": r["receiver"]["id"], "name": r["receiver"]["name"], "territoryId": r["receiver"].get("territoryId")},
           "classJobCategory": r["requirements"]["classJobCategory"]["name"], "previous": [{"id": p["id"], "name": p["name"], "status": None} for p in r["requirements"]["previousQuests"]],
           "stepTypes": [s["type"] for s in r["steps"]], "gil": rw["gil"], "expFactor": rw["expFactor"], "originalExp": rewards["originalExp"],
           "items": rewards["items"], "optionalItems": rewards["optionalItems"]}
    if i in OVERLAP:
        row.update(status="overlap", ownerLane=OVERLAP[i][0], ownerEvidence=OVERLAP[i][1], blockers=[])
        inventory.append(row)
        continue
    st = STATUS[i]
    bl = blockers_of(i)
    for p in row["previous"]:
        p["status"] = prereq_status(p["id"])
    row.update(status=st, blockers=[b["code"] for b in bl])
    if i in RELATED:
        row["relatedLane"] = RELATED[i]
    inventory.append(row)
    plan = plans[i]
    doc = dict(plan)
    doc["rewards"] = {**plan["rewards"], "originalExp": rewards["originalExp"], "originalExpNote": rewards["originalExpNote"], "sheetRewards": sheet_rewards}
    doc["e27"] = {
        "lane": "side-north", "status": st, "hub": hub, "category": x["category"], "section": x["section"], "classJobCategory": r["requirements"]["classJobCategory"],
        "capabilitiesNeeded": sorted(set(eff_caps(i)) - set(SERVED)) + (["hand-over-multi"] if any(b["code"] == "capability-hand-over-multi" for b in bl) else []),
        "servedCapabilities": SERVED, "blockers": bl, "prerequisites": row["previous"],
        "npcPresence": {str(b): npc_presence(i, b) for b in sorted({iss["id"], r["receiver"]["id"]} | {a["enpcBaseId"] for s in plan["steps"] for a in s["targetEnpc"]})},
        "reportTradeScenes": report_trades(i), "killCandidates": kill_candidates(i), "referenceEnemies": reference_enemies[i], "relatedLane": RELATED.get(i),
        "luaEventItems": r["luaBindings"].get("eventItems"),
        "sceneEvidence": {"sceneDispatch": r["completeness"]["sceneDispatch"], "stepListComplete": r["completeness"]["stepListComplete"], "clientEvidenceComplete": r["completeness"]["clientEvidenceComplete"]},
        "open": ["no client evidence for this quest (nothing was run in the client; docs coverage: liveVerified null)"] + [("kill target placement/binding: " + b["detail"]) for b in bl if b["code"] == "kill-unbound"][:1]
        + (["the kill steps use TC BNpcName rows from the quest sheet; placement is the spawn dataset group (data/original-client/spawns), not a per-quest Level row"] if any(s["kills"] for s in plan["steps"]) else []),
    }
    if st == "registrable":
        doc["groups"] = ["side:north"]
        sc = WORK / "scenes" / f"{i}.json"
        (QDIR / "scenes").mkdir(parents=True, exist_ok=True)
        jdump(QDIR / "scenes" / f"{i}.json", jload(sc))
        register.append(doc)
        register_scenes.append(f"scenes/{i}.json")
    else:
        held.append({"questId": i, "name": r["name"], "level": r["level"], "hub": hub["name"], "blockers": [b["code"] for b in bl], "file": f"{i}.json"})
    jdump(QDIR / f"{i}.json", doc)

# ------------------------------------------------------------------ register / inventory / snapshot
hubs_summary = collections.defaultdict(list)
for row in inventory:
    hubs_summary[(row["issuerTerritory"], row["hub"])].append(row["questId"])
order_key = {(155, n): k for k, n in enumerate(sorted({r["hub"] for r in inventory if r["issuerTerritory"] == 155}))}
inv_doc = {
    "schema": "e27-side-north-inventory/1", "lane": "side-north",
    "selection": "data/story/quests-index.json (decoded TC Quest sheet): issuer territory in %s, expansion 新生艾奧傑亞, level <= 50, not in the main scenario, section not 職業任務" % TERRITORIES,
    "hubMethod": "nearest named TC MapMarker (PlaceName verbatim, icon markers only; region-travel markers (DataType 1), markers with a non-zero last byte (接待室, 塞爾法特爾溪谷) and 陸行鳥欄 excluded) to the issuer's Level-row position; world->pixel = +1024 (INFERRED, checked against the aetheryte marker: %s)" % json.dumps({str(t): v["aetheryteMarkerDistancePx"] for t, v in MAPCHECK.items()}),
    "mapCheck": MAPCHECK, "counts": dict(collections.Counter(r["status"] for r in inventory)), "total": len(inventory),
    "hubs": [{"territory": t, "territoryName": TERRITORIES[t], "hub": h, "count": len(v), "questIds": v} for (t, h), v in sorted(hubs_summary.items(), key=lambda kv: (kv[0][0], -len(kv[1]), kv[0][1]))],
    "quests": inventory}
jdump(OUT / "inventory.json", inv_doc)
reg_doc = {
    "schema": "e27-side-north-register/1", "lane": "side-north", "registered": False, "enabled": False,
    "note": "inert data; nothing reads this folder. Integration = merge `register` into data/original-client/quests/playable.json (work/e24/quest-tools/merge_install.py recomputes order/needsTestGrant/prerequisitesInList) and copy scenes/*.json to data/original-client/quests/scenes/. hand-over quests also need OF_QUEST_ALLOW_HANDOVER=1 on the front.",
    "servedCapabilities": SERVED, "register": [{k: v for k, v in q.items() if k != "e27"} for q in register],
    "registerSceneFiles": register_scenes, "held": held,
    "overlaps": [{"questId": i, "name": by_idx[i]["name"], "ownerLane": OVERLAP[i][0], "evidence": OVERLAP[i][1]} for i in sorted(OVERLAP)],
    "counts": {"inventory": len(ALL_IDS), "defined": len(DEF_IDS), "registrable": len(register), "held": len(held), "overlapOtherLane": len(OVERLAP)}}
jdump(OUT / "register.json", reg_doc)

snap = {"schema": "e27-side-north-sheet-snapshot/1", "note": "values the checker re-verifies without a TC install; every value was read by build_defs.py from the named sheet or file",
        "territories": {str(k): v for k, v in TERRITORIES.items()}, "served": SERVED, "mapCheck": MAPCHECK, "questExpTables": {"scaledQuestXp": exp_tab["scaledQuestXp"], "questExpModifier": exp_tab["questExpModifier"]},
        "hubMarkers": {str(t): [{"placeNameId": pid, "name": n, "px": [x, y]} for pid, n, x, y in v] for t, v in HUBS.items()},
        "bnpcNames": {}, "enpcNames": {}, "eventItemNames": {}, "quests": {}}
for i in ALL_IDS:
    r = records[str(i)]
    snap["quests"][str(i)] = {"name": r["name"], "level": r["level"], "nativeId": r["nativeId"], "previous": [p["id"] for p in r["requirements"]["previousQuests"]],
                              "issuer": {"id": r["issuer"]["id"], "name": r["issuer"]["name"], "territoryId": r["issuer"]["territoryId"], "position": r["issuer"]["position"]},
                              "receiver": {"id": r["receiver"]["id"], "name": r["receiver"]["name"]}, "gil": r["rewards"]["gil"], "expFactor": r["rewards"]["expFactor"],
                              "items": [[it["itemId"], it["name"], it["count"]] for it in r["rewards"]["items"]], "optionalItems": [[it["itemId"], it["name"], it["count"]] for it in r["rewards"]["optionalItems"]],
                              "classJobCategoryId": r["requirements"]["classJobCategory"]["id"]}
    for s in plans[i]["steps"]:
        for k in s["kills"]:
            if k["bnpcNameId"]:
                snap["bnpcNames"][str(k["bnpcNameId"])] = bnpc[k["bnpcNameId"]]["Column0"]
        for a in s["targetEnpc"]:
            snap["enpcNames"][str(a["enpcBaseId"])] = enpc[a["enpcBaseId"]]["Singular"]
        for it in s["interactions"]:
            for t in it["tradeItems"]:
                snap["eventItemNames"][str(t["eventItemId"])] = eitem[t["eventItemId"]]["Column0"]
    if i in DEF_IDS:
        for kc in kill_candidates(i):
            for names_ in kc["spawnDatasetNamesByTerritory"].values():
                for nm_ in names_:
                    snap["bnpcNames"][str(nm_["bnpcNameId"])] = nm_["name"]
    snap["enpcNames"][str(r["issuer"]["id"])] = enpc[r["issuer"]["id"]]["Singular"]
    snap["enpcNames"][str(r["receiver"]["id"])] = enpc[r["receiver"]["id"]]["Singular"] if r["receiver"]["id"] in enpc else None
jdump(OUT / "sheet-snapshot.json", snap)
print(json.dumps({"counts": inv_doc["counts"], "registrable": [q["questId"] for q in register]}, ensure_ascii=False))
