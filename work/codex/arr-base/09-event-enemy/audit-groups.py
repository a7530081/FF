"""Produce the task-09 group audit from fixed Git blobs and the read-only quest cache."""
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "605a2adbe3421252ab12d272e226e8f4390a2c36"
fingerprints = {}


def read(path, tracked=True):
    if tracked:
        raw = subprocess.check_output(["git", "-c", "safe.directory=" + ROOT.as_posix(),
                                       "-C", str(ROOT), "show", f"{BASE}:{path}"])
    else:
        raw = (ROOT / path).read_bytes()
    fingerprints[path] = hashlib.sha256(raw).hexdigest()
    return json.loads(raw)


def compact_todos(st):
    return [{"index": t["todoIndex"], "qty": t["qty"], "text": t.get("text"),
             "raw_counter": (t.get("luaCounter") or {}).get("var")} for t in st.get("todos", [])]


rec = read("work/quest-data/cache/records.json", tracked=False)
assert fingerprints["work/quest-data/cache/records.json"] == "d45e3f7e537a68496a570a75d60b4f0e59949885bbcd3175f613adc73a74530c"
groups = read("data/original-client/quests/spawn-groups-e25d.json")["groups"]
bindings = read("data/original-client/quests/kill-bindings.json")["bindings"]
definitions = {q["questId"]: q for q in read("data/original-client/quests/definitions-e25d.json")["quests"]}
ready = {q["questId"]: q for q in read("data/original-client/quests/data-ready-e25d.json")["quests"]}
scope = read("work/codex/takeover/event-scope.json")["quests"]
candidates = {q["questId"] for q in scope}
assert len(candidates) == 35

# Each tuple is independently resolved from the quest file's local Lua defines.
cnj_quest_steps = {}
for qid, pairs in {65584: [(2, 0)], 65629: [(1, 0), (3, 1), (5, 2)]}.items():
    lua = read(f"data/story/scenes/{qid}.json")
    symbols = {k: v.get("value") for k, v in lua["defines"].items()}
    by_scene = {s["scene"]: s for s in lua["scenes"]}
    for seq, slot in pairs:
        prefix = f"SEQ_{seq}_EOBJECT{slot}"
        scenes = {name: symbols[prefix + suffix] for name,suffix in [
            ("start", ""), ("success", "_EVENTACTIONOK"), ("cancel", "_EVENTACTIONNO")]}
        actor = symbols[f"EOBJECT{slot}"]
        enemy = symbols[f"ENEMY{slot}"]
        acceptance = lua["hooks"]["IsAcceptEvent"]["steps"]
        assert any(f"SEQ_{seq}" in h.get("condition","") and f"p3 == EOBJECT{slot}" in h.get("condition","")
                   and h.get("args")==[True] for h in acceptance)
        rec_step = next(s for s in rec[str(qid)]["steps"] if s.get("seq")==seq)
        areas = [l for t in rec_step["todos"] for l in t.get("areaLevelRows", [])]
        cnj_quest_steps[qid,seq] = {
            "eobj": actor, "enemy_level": enemy, "event_action": symbols["EVENT_ACTION_SEARCH"],
            "client_scene_constants": scenes,
            "methods": {name:[s["method"] for s in by_scene[n]["steps"]] for name,n in scenes.items()},
            "area_level_ids": [l["levelId"] for l in areas],
            "area_types": [l["levelType"] for l in areas],
            "completion_carrier": None, "triggerable_in_verified_original_session": False,
        }

ordinary = []
for g in groups:
    if g["kind"] == "event-enemy":
        continue
    qid, seq = g["questId"], g["seq"]
    st = next(st for st in rec[str(qid)]["steps"] if st.get("seq") == seq)
    plan = next(st for st in definitions[qid]["steps"] if st["seq"] == seq)
    matches = [k for k in plan["kills"] if k["bnpcNameId"] == g["bnpcNameId"]]
    pl = g["placements"]
    rows = Counter(p["levelRow"] for p in pl if p["levelRow"] is not None)
    known_slots = sorted(set(p["bnpcBaseId"] for p in pl))
    relevant = [k for k in st["kill"] if k["bnpcBaseId"] in known_slots]
    checks = []
    for row in rows:
        same = [k for k in relevant if k.get("layoutLevelRow") == row]
        for k in same:
            p = k["layoutLevelRowDetail"]
            checks.append(p["levelType"] == 9 and p["levelId"] == row and p["object"] == k["bnpcBaseId"]
                          and p["territoryId"] == g["territoryId"])
        assert same and all(checks)
    bindings_here = [b for b in bindings if b["questId"] == qid and b["seq"] == seq
                     and b["bnpcNameId"] == g["bnpcNameId"] and b["bnpcBaseId"] in known_slots]
    record = {
        "quest": qid, "name": g["quest"], "seq": seq, "kind": g["kind"], "candidate_04": qid in candidates,
        "territory": g["territoryId"], "base": known_slots, "name_id": g["bnpcNameId"], "tc_name": g["tcName"],
        "name_tier_in_group": g["nameEvidence"],
        "separate_bindings": [{"tier": b.get("tier"), "label": b.get("label"), "evidence": b["evidence"]} for b in bindings_here],
        "row_occurrences": dict(rows), "unique_level_rows": len(rows), "placement_records": len(pl),
        "positive_todos_from_definition": [{"qty": k["qty"], "counter": k.get("counter"), "index": k.get("todoIndex")}
                                         for k in matches],
        "raw_todos": compact_todos(st), "matching_native_type_base_territory": bool(checks) and all(checks),
        "distinct_positions": len({tuple(p["position"]) for p in pl}),
        "field_positions": [{"xyz": p["position"], "source": p["evidence"]} for p in pl if p["levelRow"] is None],
        "field_name_warning": g.get("note"), "trigger_status": "OPEN",
        "verified_client_branch": cnj_quest_steps.get((qid,seq)),
        "amount_exceeds_distinct_placed_rows": any(k["qty"] > len(rows) for k in matches),
    }
    ordinary.append(record)

candidate_rows = []
for entry in scope:
    qid = entry["questId"]
    steps = []
    for ev in ready[qid]["eventEnemyGroups"]:
        seq = ev["seq"]
        st = next(s for s in rec[str(qid)]["steps"] if s.get("seq") == seq)
        ps = next(s for s in definitions[qid]["steps"] if s["seq"] == seq)
        member_rows = [m.get("levelRow") for m in ev["members"]]
        related = [g for g in groups if g["questId"] == qid and g["seq"] == seq]
        raw_rows = [p["levelRow"] for g in related for p in g["placements"] if p.get("levelRow")]
        row_counts = Counter(raw_rows)
        checked = []
        for m in ev["members"]:
            lr = m["levelRow"]
            details = [k["layoutLevelRowDetail"] for k in st["kill"] if k.get("layoutLevelRow") == lr]
            assert details, (qid,seq,lr)
            template = details[0]
            checked.append({"level_row": lr, "territory": template["territoryId"], "base": m["bnpcBaseId"],
                            "name_id": m["bnpcNameId"], "name": m.get("name"), "placement_occurrences": row_counts[lr],
                            "type_base_position_match": template["levelType"] == 9 and template["object"] == m["bnpcBaseId"]
                            and template["levelId"] == lr and template["territoryId"] == (m.get("placement") or m)["territoryId"]
                            and tuple(template["position"]) == tuple((m.get("placement") or m)["position"]),
                            "name_binding_label": sorted({g["nameEvidence"] or "unknown" for g in related
                                                        if g["bnpcNameId"] == m["bnpcNameId"]})})
        steps.append({
            "seq": seq, "kind": ev["kind"], "members": checked, "raw_listener_placement_rows": len(raw_rows),
            "unique_level_rows": len(set(member_rows)), "target_eobjs": sorted(set(ev["stepEobjTargets"])),
            "todos": compact_todos(st), "definition_kills": [{"name_id": k["bnpcNameId"], "qty": k["qty"],
            "todo_index": k.get("todoIndex"), "counter": k.get("counter"), "member_row": (k.get("eventEnemy") or {}).get("levelRow")}
            for k in ps["kills"]], "activation_status": "OPEN: no same-session confirmed object response",
            "verified_client_branch": cnj_quest_steps.get((qid,seq)),
        })
    candidate_rows.append({"quest": qid, "name": entry["name"], "waits_for": ready[qid]["waitsForFront"],
                           "steps": steps, "verified_original_client_route": False})

steps = [s for q in candidate_rows for s in q["steps"]]
assert all(s["target_eobjs"] for s in steps)
counts = {
    "candidates": len(candidate_rows), "ordinary_candidate_quests": len({g["quest"] for g in ordinary if g["candidate_04"]}),
    "candidate_steps": len(steps), "candidate_steps_with_eobj": sum(bool(s["target_eobjs"]) for s in steps),
    "candidate_member_identity_discrepancies": sum(not m["type_base_position_match"] for s in steps for m in s["members"]),
    "ordinary_group_count": sum(g["kind"] == "quest-placed kill" for g in ordinary),
    "ordinary_placement_records": sum(g["placement_records"] for g in ordinary if g["kind"] == "quest-placed kill"),
    "ordinary_unique_quest_seq_level_keys": sum(g["unique_level_rows"] for g in ordinary if g["kind"] == "quest-placed kill"),
    "field_groups": sum(g["kind"] == "quest-gated field group" for g in ordinary),
}
payload = {"base": BASE, "sources_sha256": fingerprints, "counts": counts,
           "note": "Level列身分、模型、位置、放置次數與ToDo數量分開列示。K1的ToDo文字/數量可能描述物件收集；不能把它當原生敵人數。時間、重生與完成事件仍待核對。",
           "ordinary_and_field": ordinary, "draft_candidates": candidate_rows}
(HERE / "group-audit.json").write_text(json.dumps(payload,ensure_ascii=False,indent=2) + "\n",encoding="utf-8")
print(json.dumps(counts))

