"""Lane qb-4 (E27): instance data for quest battles, part 4 of 4 of work/e26/plan/questbattle-enemies.md.

Read-only generator. Inputs:
  - work/e26/plan/questbattle-enemies.md  (battle order of section 2; helper rows of section 4.3)
  - data/original-client/quest-battles/<qb>.json and index.json  (project files, earlier build)
  - work/quest-data/cache/records.json  (quest steps from the Quest sheet, earlier build)
  - data/story/quests/quests/<quest>.json  (local TC quest text export)
  - installed TC sheets (QuestBattle, TerritoryType, ContentFinderCondition, PlaceName, Level,
    BNpcName, BNpcBase) through work/quest-data/common.py -> tools/story/_msq_schema.py (read only)
Writes only into the --out folder (default data/original-client/quest-battles/e27-4).
No name is invented: a BNpcName is written only as a REFERENCE candidate whose text is read from the
TC BNpcName sheet; every binding stays candidate/open until placement evidence and a client check exist.

Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/quest-battles/e27_4/build.py [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PROJECT = Path(sys.argv[sys.argv.index("--project") + 1]) if "--project" in sys.argv else Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT / "work" / "quest-data"))
import common as C  # noqa: E402  (sheet reader; writes nothing)

PLAN = PROJECT / "work/e26/plan/questbattle-enemies.md"
QBDIR = PROJECT / "data/original-client/quest-battles"
RECORDS = PROJECT / "work/quest-data/cache/records.json"
QTEXT = PROJECT / "data/story/quests/quests"
SCHEMA = "e27-quest-battle-instance/1"
LANE = "qb-4"
PART, PARTS = 4, 4
TC_EXD = "素材提取/named_tables/exd"


STORY_SCHEMAS = PROJECT / "state/test-work/story-schemas"


def rd_story(name, want):
    """Sheets whose pinned schema lives in state/test-work/story-schemas (not in common.SCHEMAS)."""
    return C.S.read(C.EXD, name, STORY_SCHEMAS / f"{name}.yml", want=want)


def plan_order():
    """Battles in the listed order of section 2 (headings '### QBn - ...')."""
    ids = []
    for line in PLAN.read_text("utf-8").splitlines():
        m = re.match(r"^### QB(\d+) - ", line)
        if m:
            ids.append(int(m.group(1)))
    return ids


def split_part(ids, part=PART, parts=PARTS):
    """numpy.array_split convention: the first len%parts parts get one extra item (97 -> 25,24,24,24)."""
    n, k = len(ids), parts
    base, extra = divmod(n, k)
    start = 0
    for p in range(1, k + 1):
        size = base + (1 if p <= extra else 0)
        if p == part:
            return ids[start:start + size], (start, start + size)
        start += size
    raise ValueError(part)


def helper_rows():
    """Section 4.3 of the plan: placements that look like helpers/non-hostile actors (INFERRED there)."""
    out = {}
    for line in PLAN.read_text("utf-8").splitlines():
        m = re.match(r"^- QB(\d+) (\S+) \(Level (\d+)\)", line)
        if m:
            out[(int(m.group(1)), int(m.group(3)))] = m.group(2)
    return out


def text_rows(qid):
    p = QTEXT / f"{qid}.json"
    if not p.exists():
        return None, []
    d = json.loads(p.read_text("utf-8"))
    t = d.get("text") or {}
    rows = []

    def walk(node):
        if isinstance(node, dict):
            if isinstance(node.get("text"), str) and "key" in node:
                rows.append((node.get("key"), node.get("row"), node["text"]))
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(t)
    return t.get("sheet"), rows


def step_view(s):
    if s is None:
        return None
    return {
        "seq": s.get("seq"),
        "type": s.get("type"),
        "actors": [{"id": a.get("id"), "name": a.get("name"), "kind": a.get("kind")} for a in s.get("actors", [])],
        "todos": [t.get("text") if isinstance(t, dict) else t for t in s.get("todos", [])],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(QBDIR / "e27-4"))
    ap.add_argument("--project", default=str(PROJECT))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    order = plan_order()
    mine, (a, b) = split_part(order)
    helpers = helper_rows()
    index = json.loads((QBDIR / "index.json").read_text("utf-8"))
    records = json.loads(RECORDS.read_text("utf-8"))

    qb_sheet = C.rd("QuestBattle", want={"TimeLimit", "LevelSync", "QuestBattleScene", "Quest"})
    tt = C.rd("TerritoryType", want={"Name", "Bg", "PlaceName", "ContentFinderCondition", "QuestBattle"})
    cfc = C.rd("ContentFinderCondition", want={"ShortCode", "TerritoryType", "Content", "ContentLinkType",
                                               "ContentMemberType", "ClassJobLevelSync", "AcceptClassJobCategory"})
    place = rd_story("PlaceName", {"Name"})
    level = C.rd("Level", schema=True)
    bname = rd_story("BNpcName", {"Singular"})
    bbase = rd_story("BNpcBase", {"ModelChara", "Battalion"})

    by_terr_pop = {}
    for rid, r in level.items():
        if r.get("Type") == 40:
            by_terr_pop.setdefault(r.get("Territory"), []).append(rid)

    summary = []
    bindings_all = []
    for qb in mine:
        src = json.loads((QBDIR / f"{qb}.json").read_text("utf-8"))
        sheet = qb_sheet.get(qb, {})
        terr_rows = sorted(t for t, r in tt.items() if r.get("QuestBattle") == qb)
        closed = []
        territories = []
        for t in terr_rows:
            r = tt[t]
            c = cfc.get(r.get("ContentFinderCondition"), {})
            pops = []
            for lid in sorted(by_terr_pop.get(t, [])):
                L = level[lid]
                pops.append({"levelRow": lid, "position": [round(L["X"], 3), round(L["Y"], 3), round(L["Z"], 3)],
                             "yaw": round(L["Yaw"], 4)})
            territories.append({
                "territoryTypeId": t, "name": r.get("Name"), "bg": r.get("Bg"),
                "placeNameId": r.get("PlaceName"), "placeName": place.get(r.get("PlaceName"), {}).get("Name"),
                "cfc": r.get("ContentFinderCondition"),
                "cfcRow": {k: c.get(k) for k in ("ShortCode", "TerritoryType", "Content", "ContentLinkType",
                                                  "ContentMemberType", "ClassJobLevelSync", "AcceptClassJobCategory")},
                "popRange": pops,
                "label": "MEASURED (TC TerritoryType / ContentFinderCondition / PlaceName / Level Type 40 rows)",
            })
        if len(territories) != 1:
            closed.append(f"territory-rows={len(territories)}")
        terr = territories[0] if territories else None
        tid = terr["territoryTypeId"] if terr else None
        if terr and not terr["popRange"]:
            closed.append("no-poprange-start")
        cfc_sync = terr["cfcRow"]["ClassJobLevelSync"] if terr else None

        quests = []
        for ent in [e for e in index["battles"] if e["questBattleId"] == qb]:
            qid = ent["questId"]
            rec = records.get(str(qid)) or {}
            steps = rec.get("steps", [])
            battle_steps = [s for s in steps if s.get("type") == "quest-battle"]
            ent_seq = (src.get("entry") or {}).get("questSequence") if (src.get("quest") or {}).get("id") == qid else None
            prompt = next((s for s in steps if s.get("seq") == ent_seq), None) if ent_seq is not None else None
            seqs = [s.get("seq") for s in steps if isinstance(s.get("seq"), int)]
            after = None
            if ent_seq is not None:
                later = sorted(x for x in seqs if x > ent_seq)
                after = next((s for s in steps if later and s.get("seq") == later[0]), None)
            quests.append({
                "questId": qid, "name": rec.get("name") or ent.get("quest"), "level": rec.get("level"),
                "nativeId": rec.get("nativeId"),
                "promptStep": {
                    "step": step_view(prompt),
                    "projectEntry": src.get("entry") if (src.get("quest") or {}).get("id") == qid else None,
                    "label": "INFERRED (project entry alignment, quest-battles/<qb>.json entry.confidence); prompt actor OPEN until L-1",
                },
                "battleSteps": [step_view(s) for s in battle_steps],
                "battleStepNote": ("quest-battle step(s) present in the Quest sheet (records.json)" if battle_steps
                                   else "no quest-battle step; the battle follows the prompt step (INFERRED)"),
                "afterStep": step_view(after),
                "questLogRule": "seq=late (wp-quest-battle.md 3.2): nothing changes at Yes; only a win applies the prompt step then QuestBattleResult",
                "label": "MEASURED steps (work/quest-data/cache/records.json from the Quest sheet) ; alignment INFERRED",
            })
        if not quests:
            closed.append("no-quest")
        if (src.get("entry") or {}).get("questSequence") is None:
            closed.append("prompt-step-unaligned")
        closed.append("prompt-actor-unconfirmed")

        qtexts = {q["questId"]: text_rows(q["questId"]) for q in quests}

        def actor(e, role):
            lr = e.get("levelRow")
            L = level.get(lr)
            base_id = e.get("bnpcBaseId")
            B = bbase.get(base_id, {})
            nc = e.get("nameCandidate") or {}
            cand = nc.get("bnpcNameId") or 0
            tc_text = bname.get(cand, {}).get("Singular") if cand else None
            hits = []
            if tc_text:
                for q, (sh, rows) in qtexts.items():
                    for key, row, text in rows:
                        if tc_text in text:
                            hits.append({"questId": q, "sheet": sh, "key": key, "row": row})
            helper = helpers.get((qb, lr))
            placement = {
                "levelRow": lr,
                "levelSheet": None if L is None else {
                    "territory": L.get("Territory"), "type": L.get("Type"), "object": L.get("Object"),
                    "position": [round(L["X"], 3), round(L["Y"], 3), round(L["Z"], 3)], "yaw": round(L["Yaw"], 4)},
                "levelTerritoryIsBattle": None if L is None else L.get("Territory") == tid,
                "levelObjectMatchesProjectId": None if L is None else L.get("Object") == base_id,
                "evidenceTier": "MEASURED (TC Level row = QuestBattle param value; client-sheet)",
                "note": "the Level row places a BNpcBase only; it carries no BNpcName (placement-name evidence absent)",
            }
            base = {"bnpcBaseId": base_id, "modelChara": B.get("ModelChara"), "battalion": B.get("Battalion"),
                    "label": "MEASURED (TC BNpcBase)", "note": "kept separate from the name: unrelated monsters can share a base/model"}
            if cand and tc_text:
                status = "candidate"
                tier = "REFERENCE (Sapphire 3.3 legacy layout via quest-battles/<qb>.json nameCandidate)"
            else:
                status = "open"
                tier = "none" if not cand else "REFERENCE with BNpcName 0/empty"
            name = {
                "bnpcNameId": None,
                "candidateBnpcNameId": cand or None,
                "candidateTextTC": tc_text,
                "candidateTextMatchesProjectFile": (tc_text == nc.get("displayNameTC")) if cand else None,
                "candidateLevelRef": nc.get("level"),
                "tier": tier,
                "questTextHits": hits,
                "questTextHitsLabel": "MEASURED text occurrence; links the name to the quest, not to the Level row (INFERRED)",
            }
            binding = {
                "questBattleId": qb, "param": e.get("param"), "levelRow": lr, "bnpcBaseId": base_id,
                "bnpcNameId": None, "candidateBnpcNameId": cand or None, "role": role,
                "evidenceTier": tier,
                "evidencePaths": [f"data/original-client/quest-battles/{qb}.json", f"{TC_EXD}/Level", f"{TC_EXD}/BNpcName"],
                "status": status,
            }
            rec = {"param": e.get("param"), "role": role, "wave": e.get("wave"), "placement": placement,
                   "base": base, "name": name, "binding": binding}
            if helper:
                rec["helperLike"] = {"param": helper, "label": "INFERRED (plan section 4.3); not a kill target without a source"}
            return rec

        enemies = [actor(e, "enemy") for e in (src.get("enemies") or {}).get("layout", [])]
        allies = [actor(e, "ally") for e in (src.get("allies") or {}).get("layout", [])]
        others = [actor(e, "other") for e in (src.get("otherLayout") or []) if isinstance(e, dict) and e.get("levelRow")]
        unbound = [x["param"] for x in enemies if x["binding"]["status"] != "bound"]
        if unbound:
            closed.append(f"enemies-unbound={len(unbound)}/{len(enemies)}")
        if not enemies:
            closed.append("no-enemy-placements")
        bad_lvl = [x["param"] for x in enemies + allies if x["placement"]["levelSheet"] is None]
        if bad_lvl:
            closed.append(f"level-row-missing={len(bad_lvl)}")
        for x in enemies + allies + others:
            bindings_all.append(x["binding"])

        wl = src.get("winLose") or {}
        doc = {
            "schema": SCHEMA,
            "lane": LANE,
            "questBattleId": qb,
            "status": "closed",
            "closedReasons": closed,
            "planOrder": {"source": "work/e26/plan/questbattle-enemies.md section 2", "index": order.index(qb) + 1, "of": len(order)},
            "quests": quests,
            "territory": terr,
            "territoryRows": len(territories),
            "levelSync": {"questBattle": sheet.get("LevelSync"), "cfcClassJobLevelSync": cfc_sync,
                          "agree": sheet.get("LevelSync") == cfc_sync, "label": "MEASURED (QuestBattle / ContentFinderCondition)"},
            "timeLimit": {"value": sheet.get("TimeLimit"), "unit": "minutes (INFERRED)", "label": "MEASURED value (QuestBattle.TimeLimit)"},
            "questBattleScene": sheet.get("QuestBattleScene"),
            "start": {
                "position": terr["popRange"][0]["position"] if terr and terr["popRange"] else None,
                "yaw": terr["popRange"][0]["yaw"] if terr and terr["popRange"] else None,
                "candidates": len(terr["popRange"]) if terr else 0,
                "label": "INFERRED (first Level Type 40 row of the battle territory; which layer set the client uses is OPEN)",
            },
            "enemies": enemies,
            "allies": allies,
            "otherActors": others,
            "waves": {
                "groups": (src.get("enemies") or {}).get("waveGroups"),
                "adaptedProposal": (src.get("adaptedProposal") or {}).get("waves"),
                "label": "groups = param-name grouping (INFERRED); order 改編 (adapted); original order OPEN",
            },
            "victory": {"original": "OPEN (no local source)", "adapted": (wl.get("win") or {}).get("adapted"), "label": "改編"},
            "defeat": {"original": "OPEN (no local source)", "adapted": (wl.get("lose") or {}).get("adapted"),
                       "timeout": "改編: TimeLimit expiry counts as defeat", "label": "改編"},
            "instanceMode": {
                "switch": "OF_QUEST_BATTLE=instance (wp-quest-battle.md section 6); inert until registered",
                "enemiesSpawn": False,
                "gate": "only binding.status == 'bound' spawns; 'candidate' only with OF_QB_WIRE names=candidate (TEST AID)",
                "companions": "none by default (CFC ContentMemberType checked above; coordinator decision for qb-companions-v1)",
            },
            "sources": {
                "project": f"data/original-client/quest-battles/{qb}.json",
                "records": "work/quest-data/cache/records.json",
                "sheets": TC_EXD,
                "plan": "work/e26/plan/questbattle-enemies.md",
            },
        }
        (out / f"qb-{qb}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
        summary.append({"questBattleId": qb, "quests": [q["questId"] for q in quests], "territory": tid,
                        "enemies": len(enemies), "candidate": sum(1 for x in enemies if x["binding"]["status"] == "candidate"),
                        "open": sum(1 for x in enemies if x["binding"]["status"] == "open"),
                        "allies": len(allies), "status": "closed", "file": f"qb-{qb}.json"})

    reg = {
        "schema": "e27-lane-register/1",
        "lane": LANE,
        "part": f"{PART}/{PARTS}",
        "split": {"rule": "numpy.array_split order of plan section 2 (97 -> 25,24,24,24)", "headingIndexes": [a + 1, b],
                  "first": mine[0], "last": mine[-1]},
        "questBattleIds": mine,
        "battles": summary,
        "bindingsForInstanceBindingsJson": bindings_all,
        "mergeNote": "Evidence only. Convert each verified record to the current battles[] schema after confirming start and nameplates. No automatic merge.",
        "playable": [],
    }
    (out / "register.json").write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    print(json.dumps({"battles": len(mine), "first": mine[0], "last": mine[-1],
                      "enemies": sum(s["enemies"] for s in summary),
                      "candidate": sum(s["candidate"] for s in summary), "open": sum(s["open"] for s in summary)}))


if __name__ == "__main__":
    main()
