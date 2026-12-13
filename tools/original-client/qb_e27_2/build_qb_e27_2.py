"""Build the e27-2 quest-battle instance data (lane qb-2: quest battles part 2 of 4).

Read-only inputs: installed TC sheets (via work/quest-data/common.py -> tools/story/_msq_schema.py),
data/original-client/quest-battles/<qb>.json (enemies.layout / allies / entry / winLose),
work/quest-data/cache/records.json (quest steps, scene -> questBattleEntry decode),
data/story/quests/quests/<quest>.json (TC quest text sheet export),
work/e26/plan/questbattle-enemies.md (battle order and the R10 route column, clue tier).

Writes ONLY below --out (default: a dry run that prints a summary).  Format: work/e26/specs/wp-quest-battle.md
sections 4.1 (enter-instance answer fields), 4.4 (win / lose), 5 (instance-bindings schema per enemy).
Nothing here is client behaviour; every battle stays closed until each enemy is `bound` and the prompt actor is confirmed.

Run: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/original-client/qb_e27_2/build_qb_e27_2.py --out <dir>
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

PROJECT = Path(os.environ.get("QB_E27_PROJECT") or Path(__file__).resolve().parents[3])
sys.path.insert(0, str(PROJECT / "work" / "quest-data"))
import common as C  # noqa: E402  (read-only sheet reader)

PLAN = PROJECT / "work/e26/plan/questbattle-enemies.md"
QB_DIR = PROJECT / "data/original-client/quest-battles"
QUEST_TEXT = PROJECT / "data/story/quests/quests"
LANE = "e27-2"
PARTS = 4
PART = 2  # 1-based

HELPER_RE = re.compile(r"KEEP_TARGETING|NOTAR|BAIT|LCUT_POS|SHUKUCHI|TOUMEI|RAITON|COMPA|DUMMY|MARKER|POS_")

PLACEMENT_SEARCHED = [
    "data/original-client/spawns/<host field>.json (Codex STATUS B1: QB instance ids absent)",
    "state/conversion-cache/territories/*/scene/layers/*.json (no BattleNPC object type in the export; not proof of absence)",
    "work/world-evidence-pack .../tables/mappy_actor_observations.jsonl.gz (0 rows in QB territories, plan section 4.1)",
    "TC Level sheet (Object = BNpcBase only, never a name)",
]


def battle_order():
    """QB ids in the order of section 2 of the plan (the listed order)."""
    out = []
    for line in PLAN.read_text("utf-8").splitlines():
        m = re.match(r"^### QB(\d+) - ", line)
        if m:
            out.append(int(m.group(1)))
    return out


def split_part(order, parts=PARTS, part=PART):
    """numpy.array_split convention: the first len % parts chunks get one extra item (97 -> 25,24,24,24)."""
    n = len(order)
    base, extra = divmod(n, parts)
    start = 0
    bounds = []
    for i in range(parts):
        size = base + (1 if i < extra else 0)
        bounds.append((start, start + size))
        start += size
    a, b = bounds[part - 1]
    core = order[a:b]
    # Neighbouring lanes may split differently (ceil chunks 25,25,25,22 or 24,24,24,25); the items that move
    # between conventions at our two edges are carried as `boundary` so no battle falls between lanes.
    boundary = [order[a - 1]] if a > 0 else []
    if b < n:
        boundary.append(order[b])
    return core, boundary, (a + 1, b)


def route_column():
    """{(qb, questId): route text} from the plan master table (R10 Questionable route: clue tier)."""
    routes = {}
    for line in PLAN.read_text("utf-8").splitlines():
        if not re.match(r"^\| \d+ \| \d+ ", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 15:
            continue
        qb, quest = int(cells[0]), int(cells[1].split()[0])
        routes[(qb, quest)] = cells[9] or None
    return routes


def strip(row):
    return {k: v for k, v in row.items() if not k.endswith("RawHex")}


def quest_text_rows(qid):
    p = QUEST_TEXT / f"{qid}.json"
    if not p.exists():
        return []
    t = C.jload(p).get("text") or {}
    rows = []
    for key in ("todo", "dialogue", "system", "other", "journal"):
        for r in t.get(key) or []:
            rows.append((t.get("sheet"), r.get("key"), r.get("row"), r.get("text") or ""))
    return rows


def text_hits(name, rows):
    if not name:
        return []
    return [f"{s}#{row} {key}" for s, key, row, text in rows if name in text]


def prompt_steps(rec, qb):
    """Steps whose decoded scenes carry a questBattleEntry for this QB (client-lua-static decode; scene->seq INFERRED)."""
    hits = []
    for st in rec.get("steps") or []:
        for call in (st.get("scenes") or {}).get("calls") or []:
            for e in call.get("questBattleEntry") or []:
                if e.get("questBattleId") == qb:
                    hits.append({
                        "seq": st["seq"], "scene": call["scene"], "define": e.get("define"),
                        "stepType": st.get("type"),
                        "actors": [{"id": a.get("id"), "kind": a.get("kind"), "name": a.get("name")}
                                   for a in st.get("actors") or []],
                        "label": "client-lua-static (YesNoQuestBattle define in the scene) + INFERRED (scene -> sequence mapping: "
                                 + str((st.get("scenes") or {}).get("basis")) + ")",
                    })
    # entry scenes of records.questBattles (client-lua-static) -> steps whose mapped scenes contain them
    for qbrec in rec.get("questBattles") or []:
        if qbrec.get("questBattleId") != qb:
            continue
        for sc in (qbrec.get("entryScenes") or {}).get("scenes") or []:
            for st in rec.get("steps") or []:
                if sc in ((st.get("scenes") or {}).get("mapped") or []) and not any(
                        h["seq"] == st.get("seq") and h["scene"] == sc for h in hits):
                    hits.append({
                        "seq": st.get("seq"), "scene": sc, "define": qbrec.get("instruction"),
                        "stepType": st.get("type"),
                        "actors": [{"id": a.get("id"), "kind": a.get("kind"), "name": a.get("name")}
                                   for a in st.get("actors") or []],
                        "label": "client-lua-static (records.questBattles entryScenes) + INFERRED (scene -> sequence mapping: "
                                 + str((st.get("scenes") or {}).get("basis")) + ")",
                    })
    return hits


def battle_steps(rec):
    out = []
    for st in rec.get("steps") or []:
        if st.get("type") == "quest-battle" or "quest-battle" in (st.get("alsoTypes") or []):
            out.append({"seq": st.get("seq"), "todos": [t.get("text") for t in st.get("todos") or []],
                        "label": "client-sheet (Quest sheet step, type by generator records.json)"
                                 + ("" if st.get("seq") is not None else "; no own sequence number (unsequenced battle row)")})
    return out


def qb29_entry():
    source = QB_DIR.parent / "quests/e27-gap-data-2/66005.json"
    proposal = json.loads(source.read_bytes())
    entry = proposal["questBattleEntry"]
    active = json.loads((QB_DIR / "instance-bindings.json").read_bytes())["battles"]
    binding, = [row for row in active if row["questBattleId"] == 29 and row["questId"] == 66005]
    step, = [row for row in proposal["definition"]["steps"] if row["seq"] == binding["promptSeq"]]
    interaction, = [row for row in step["interactions"] if (row.get("startsQuestBattle") or {}).get("questBattleId") == 29]
    if (entry["questBattleId"] != 29 or entry["seq"] != step["seq"] or
            entry["actorId"] not in binding["promptTargets"]["npcs"] or
            interaction["actorId"] != entry["actorId"] or interaction["headScene"] != entry["scene"]):
        raise ValueError("QB29 prompt sources disagree")
    return {"questSequence": entry["seq"], "actor": {"id": entry["actorId"], "name": entry["actor"]},
            "headScene": entry["scene"], "promptScene": entry["scene"], "scenes": [entry["scene"]],
            "confidence": entry["confidence"], "basis": ["quests/e27-gap-data-2/66005.json", "quest-battles/instance-bindings.json"],
            "label": "INFERRED actor from quest alignment; live prompt OPEN"}


def after_steps(rec, seq):
    if seq is None:
        return []
    out = []
    for st in rec.get("steps") or []:
        if st.get("seq") is not None and st["seq"] > seq:
            out.append({"seq": st["seq"], "type": st.get("type"),
                        "actors": [a.get("name") for a in st.get("actors") or []]})
    return out[:3]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="output root (the repo-relative tree is created below it); omit for a dry run")
    args = ap.parse_args(argv)

    order = battle_order()
    core, boundary, span = split_part(order)
    battles = core + boundary
    routes = route_column()
    recs = C.jload(C.CACHE / "records.json")

    tt = C.rd("TerritoryType")
    cfc = C.rd("ContentFinderCondition", want={"ShortCode", "TerritoryType", "Content", "ContentLinkType",
                                                 "ContentMemberType", "ClassJobLevelSync", "AcceptClassJobCategory"})
    qbs = C.rd("QuestBattle")
    lv = C.rd("Level")
    names = C.rd("BNpcName", schema=False)
    bases = C.rd("BNpcBase", schema=False)
    enpc = C.rd("ENpcResident")
    place = C.rd("PlaceName", schema=False)

    by_territory = {}
    for lid, r in lv.items():
        by_territory.setdefault(r.get("Territory"), []).append((lid, r))

    files = {}
    register = []
    for qb in battles:
        src = C.jload(QB_DIR / f"{qb}.json")
        qrow = strip(qbs[qb])
        params = []
        for i in range(400):
            ins = qrow.get(f"QuestBattleParams[{i}].ScriptInstruction")
            if ins is None:
                break
            if ins:
                params.append((ins, qrow.get(f"QuestBattleParams[{i}].ScriptValue")))
        name_params = [{"param": k, "bnpcNameId": v, "textTC": (names.get(v) or {}).get("Column0"),
                        "label": "MEASURED TC QuestBattle param + BNpcName text",
                        "use": "scriptTalkName/unknown (plan section 3: not an enemy name field; NOT used as a displayed name)"}
                       for k, v in params if k.startswith("BNPC_NAME")]
        terr_rows = [tid for tid, r in tt.items() if r.get("QuestBattle") == qb]
        territory = terr_rows[0] if len(terr_rows) == 1 else None
        trow = strip(tt[territory]) if territory else {}
        cfc_id = trow.get("ContentFinderCondition")
        crow = strip(cfc[cfc_id]) if cfc_id else {}
        quests = sorted({src["quest"]["id"]} | {q for (b, q) in routes if b == qb})
        pops = sorted(by_territory.get(territory, []), key=lambda x: x[0])
        pop_range = [{"levelRow": lid, "position": [round(r["X"], 3), round(r["Y"], 3), round(r["Z"], 3)],
                      "yaw": round(r["Yaw"], 4)} for lid, r in pops if r.get("Type") == 40]

        quest_entries = []
        text_rows = []
        for q in quests:
            rec = recs.get(str(q)) or {}
            text_rows += quest_text_rows(q)
            ps = prompt_steps(rec, qb)
            bs = battle_steps(rec)
            quest_entries.append({
                "questId": q, "name": rec.get("name"), "level": rec.get("level"), "nativeId": rec.get("nativeId"),
                "promptScenes": {"scenes": sorted({sc for b in rec.get("questBattles") or [] if b.get("questBattleId") == qb
                                                   for sc in (b.get("entryScenes") or {}).get("scenes") or []}),
                                 "label": "client-lua-static (records.questBattles entryScenes: scene that asks this QuestBattle)"},
                "promptStepCandidates": ps,
                "battleSteps": bs,
                "battleStepNote": None if any(b["seq"] is not None for b in bs) else "no own quest-battle step in the Quest sheet; the battle sits inside the prompt "
                                                  "step (INFERRED); the step after the win is the next sequence (OPEN, L-3)",
                "afterSteps": after_steps(rec, next((b["seq"] for b in bs if b["seq"] is not None), (ps[0]["seq"] if ps else None))),
                "projectEntry": qb29_entry() if (qb, q) == (29, 66005) else (src.get("entry") if q == src["quest"]["id"] else None),
                **({"supersededEntry": src["entry"]} if (qb, q) == (29, 66005) else {}),
                "routeClue": routes.get((qb, q)),
                "resultListenerRows": (src.get("dutyListenerRows") if q == src["quest"]["id"] else None),
            })

        def bind(entry, role, wave):
            lid = entry["levelRow"]
            lrow = strip(lv.get(lid) or {})
            base_id = entry.get("bnpcBaseId")
            brow = bases.get(base_id) or {}
            nc = entry.get("nameCandidate") or {}
            cand = nc.get("bnpcNameId")
            tc_name = (names.get(cand) or {}).get("Column0") if cand else None
            helper = bool(HELPER_RE.search(entry["param"])) or brow.get("Column5") == 480
            if cand and tc_name:
                status, name_id = "candidate", cand
                tier = "REF (Sapphire 3.3 legacy layout, base id matched) + TC BNpcName text read by id"
            else:
                status, name_id, tier = "open", None, ("REF layout names BNpcName 0/empty" if nc else "no name source")
            hits = text_hits(tc_name, text_rows)
            return {
                "questBattleId": qb, "role": role, "param": entry["param"], "levelRow": lid, "wave": wave,
                "bnpcBaseId": base_id,
                "bnpcNameId": name_id,
                "displayNameTC": tc_name if name_id else None,
                "status": status,
                "evidenceTier": tier + ("; name string found in the quest TC text" if hits else ""),
                "evidencePaths": [f"data/original-client/quest-battles/{qb}.json enemies/allies layout param {entry['param']}",
                                  "tables/sapphire_legacy_layouts.jsonl.gz (world evidence pack, REF)"],
                "placement": {
                    "label": "MEASURED TC Level sheet row (position/type/territory/object); this is base placement, NOT name evidence",
                    "levelType": lrow.get("Type"), "levelTerritory": lrow.get("Territory"), "levelObject": lrow.get("Object"),
                    "position": [round(lrow["X"], 3), round(lrow["Y"], 3), round(lrow["Z"], 3)] if lrow else None,
                    "yaw": round(lrow["Yaw"], 4) if lrow else None,
                    "objectMatchesBase": lrow.get("Object") == base_id,
                    "nameBindingEvidence": None,
                    "searched": PLACEMENT_SEARCHED,
                },
                "identity": {"label": "MEASURED TC BNpcBase row (separate from placement and name)",
                             "modelChara": brow.get("Column5"), "battalion": brow.get("Column1")},
                "referenceLevel": nc.get("level"),
                "referenceLevelLabel": "REF (Sapphire); OPEN for the original",
                "questTextHits": hits[:6],
                "helperSuspect": helper,
                "helperNote": ("param/model looks like a helper or non-hostile actor (plan 4.3 criteria, INFERRED); "
                               "excluded from any kill wave until a source says otherwise") if helper else None,
            }

        enemies = [bind(e, "enemy", e.get("wave")) for e in src["enemies"]["layout"]]
        allies = [bind(a, "scripted-ally", None) for a in src["allies"]["layout"] if a.get("bnpcBaseId")]
        actors = []
        for a in src["allies"]["layout"]:
            if a.get("enpcBaseId"):
                rid = a["enpcBaseId"]
                actors.append({"param": a["param"], "levelRow": a["levelRow"], "enpcResidentId": rid,
                               "nameTC": (strip(enpc.get(rid) or {}).get("Singular")),
                               "label": "MEASURED TC ENpcResident via Level.Object; scene actor, not a combatant"})
        blocking = [e["param"] for e in enemies + allies if e["status"] != "bound"]
        prompt_actor_confirmed = False
        open_items = []
        if not territory:
            open_items.append(f"no unique TerritoryType row with QuestBattle={qb} ({terr_rows})")
        if not pop_range:
            open_items.append("no PopRange (Level type 40) row in the battle territory: player start OPEN")
        if blocking:
            open_items.append(f"{len(blocking)} placement(s) not bound to a BNpcName by placement evidence + client nameplate (L-5)")
        open_items.append("prompt actor unconfirmed (spec 3.1; L-1): promptNpc/promptEobj left unset")
        open_items.append("original wave order, enemy levels and actions OPEN; proposal below is 改編")
        if qrow.get("LevelSync") != crow.get("ClassJobLevelSync"):
            open_items.append("QuestBattle.LevelSync differs from CFC.ClassJobLevelSync")

        doc = {
            "schema": "e27-quest-battle-instance/1",
            "lane": LANE,
            "spec": "work/e26/specs/wp-quest-battle.md (sections 4.1, 4.4, 5)",
            "questBattleId": qb,
            "split": "boundary" if qb in boundary else "core",
            "open": True,
            "closedReason": "enemies-unbound" if blocking else "prompt-actor-unconfirmed",
            "sheet": {"label": "MEASURED TC QuestBattle sheet", "quest": qrow.get("Quest"), "timeLimit": qrow.get("TimeLimit"),
                      "timeLimitUnit": "minutes (INFERRED)", "levelSync": qrow.get("LevelSync"),
                      "questBattleScene": qrow.get("QuestBattleScene")},
            "territory": {"label": "MEASURED TC TerritoryType/ContentFinderCondition rows",
                          "territoryTypeId": territory, "name": trow.get("Name"), "bg": trow.get("Bg"),
                          "placeName": (place.get(trow.get("PlaceName")) or {}).get("Column0"),
                          "territoryIntendedUse": trow.get("TerritoryIntendedUse"), "bgm": trow.get("BGM"),
                          "weatherRate": trow.get("WeatherRate"), "cfc": cfc_id,
                          "cfcShortCode": crow.get("ShortCode"), "cfcTerritoryType": crow.get("TerritoryType"),
                          "cfcContent": crow.get("Content"), "cfcContentLinkType": crow.get("ContentLinkType"),
                          "cfcContentMemberType": crow.get("ContentMemberType"),
                          "cfcClassJobLevelSync": crow.get("ClassJobLevelSync")},
            "enterInstance": {
                "label": "fields of the spec 4.1 enter-instance answer; values MEASURED except where marked",
                "territory": territory, "cfc": cfc_id, "handlerKind": 0x8006,
                "handler": (0x8006 << 16) | qb, "handlerLowBitsLabel": "INFERRED (REF Kawari HandlerId)",
                "start": (dict(pop_range[0], label="first PopRange row (Level type 40) of the territory; INFERRED as the player start")
                          if pop_range else None),
                "popRangeAll": pop_range,
                "timeLimitS": qrow.get("TimeLimit", 0) * 60, "timeLimitSLabel": "INFERRED (minutes x 60)",
                "levelSync": qrow.get("LevelSync"),
                "enemies": "none",
                "enemiesNote": "stage 1: no enemy spawns until every row below is `bound` (spec section 5 gate)",
                "companions": "none (CFC ContentMemberType 1 = solo, MEASURED; scripted allies only after binding)",
            },
            "quests": quest_entries,
            "promptActor": {"promptNpc": None, "promptEobj": None, "confirmed": prompt_actor_confirmed,
                            "note": "candidates are promptStepCandidates[].actors, projectEntry.actor and routeClue (R10, clue); "
                                    "the first live L-1 item decides"},
            "enemies": enemies,
            "scriptedAllies": allies,
            "sceneActors": actors,
            "scriptNameParams": name_params,
            "waves": {"label": "改編 (project adaptedProposal; original order OPEN)",
                      "layoutWaveGroups": src["enemies"].get("waveGroups"),
                      "adaptedProposal": (src.get("adaptedProposal") or {}).get("waves")},
            "victory": {"label": "改編 (spec 4.4)", "rule": "every bound, non-helper enemy of every wave defeated (boss wave last)",
                        "emptyBattle": "zero spawned enemies never wins (phase stays running)",
                        "source": (src.get("winLose") or {}).get("win")},
            "defeat": {"label": "改編 (spec 4.4)",
                       "rules": ["player KO", "time limit reached (timeLimitS)", "stalemate", "abandon (CT 808 p2 0x80000000, OPEN)"],
                       "questEffect": "seq=late: nothing applied; prompt re-offerable",
                       "source": (src.get("winLose") or {}).get("lose")},
            "cutscenes": src.get("cutscenes"),
            "enemyActions": src.get("enemyActions"),
            "openItems": open_items,
        }
        rel = f"data/original-client/quest-battles/{LANE}/qb-{qb}.json"
        files[rel] = doc
        register.append({"questBattleId": qb, "file": f"qb-{qb}.json", "split": doc["split"],
                         "quests": quests, "territory": territory, "cfc": cfc_id,
                         "enemies": len(enemies), "candidate": sum(e["status"] == "candidate" for e in enemies),
                         "open": sum(e["status"] == "open" for e in enemies),
                         "bound": sum(e["status"] == "bound" for e in enemies),
                         "helperSuspect": sum(e["helperSuspect"] for e in enemies),
                         "scriptedAllies": len(allies), "closed": True, "closedReason": doc["closedReason"]})

    reg = {"schema": "e27-quest-battle-register/1", "lane": LANE,
           "split": {"rule": "plan section 2 order, numpy.array_split into 4 (25,24,24,24)", "part": PART,
                     "positions": list(span), "core": core, "boundary": boundary,
                     "boundaryNote": "neighbour items that change lanes under the other two split conventions; dedupe at merge"},
           "switch": "inert: nothing reads this folder until the integrator merges register.json into the quest-battle catalogue; "
                     "every battle is closed",
           "battles": register}
    files[f"data/original-client/quest-battles/{LANE}/register.json"] = reg
    if not args.out:
        print(json.dumps({"core": core, "boundary": boundary, "files": len(files)}, ensure_ascii=False))
        return 0
    root = Path(args.out)
    for rel, doc in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
    print(f"wrote {len(files)} files below {root}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
