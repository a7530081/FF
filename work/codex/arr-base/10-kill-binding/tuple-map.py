"""Map historical diagnostic tuples into the roadmap; inspect only pinned summary blobs."""
import hashlib
import json
import subprocess
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "186bee62e940c3e4fd26746cda8b5bd18d9b93b2"
sources = {}


def read(path):
    raw = subprocess.check_output(["git","-c","safe.directory=" + ROOT.as_posix(),"-C",str(ROOT),"show",f"{BASE}:{path}"])
    sources[path] = hashlib.sha256(raw).hexdigest()
    return json.loads(raw)


candidate = read("work/codex/kill-binding/candidates.json")
road = read("work/codex/arr-base/roadmap.json")
counters = read("work/codex/kill-binding/counter-findings.json")["rows"]
graph = {q["id"]:q for q in road["input_graph"] if "kill-binding" in q["missing"]}
grouped = defaultdict(list)
for row in candidate["rows"]:
    grouped[row["questId"]].append({
        "seq":row["seq"],"base":row["bnpcBaseId"],"level":row["layoutLevelRow"],
        "level_object":(row["level"] or {}).get("Object"),"base_matches":row["level_object_matches_base"],
        "name_choices":len(row["candidates"]),"original_disposition":row["status"],
    })
extras = set(graph) - set(grouped)
assert set(grouped) <= set(graph) and extras == {65824,65843,69407}
assert len(candidate["rows"]) == 59 and len(grouped) == 34 and len(graph) == 37
assert all(len(q["missing"])>1 for q in graph.values())
assert {c["questId"] for c in counters} == {65824,65843}
assert [row["questId"] for row in candidate["outside_59_none"]] == [69407]
summary = {
    "base":BASE,"source_sha256":sources,
    "counts":{"tuples":59,"tuple_quests":len(grouped),"graph_quests":len(graph),"only_binding_blocked":0,
              "matching_tuple_levels":sum(r["base_matches"] for rows in grouped.values() for r in rows),
              "name_choices_checked":sum(r["name_choices"] for rows in grouped.values() for r in rows)},
    "quests":[{"id":i,"name":graph[i]["name"],"missing":graph[i]["missing"],"tuples":grouped.get(i,[]),
               "outside_tuple_reason":("unresolved-native-counter" if i in {65824,65843} else
                                       "no-level-or-step-name" if i==69407 else None)} for i in sorted(graph)],
    "counter_rows":[{"quest":c["questId"],"seq":c["seq"],"todo":c["todo"][0]["todoIndex"],"qty":c["todo"][0]["qty"],
                     "raw_lua_counter":c["todo"][0]["luaCounter"],"reference_lines":c["server_reference"]["lines"],
                     "recommendation":"block unresolved counter; do not assign a UI8 field/threshold"} for c in counters],
    "r10_scoped_check":{"handler_paths":["modules/quest_dispatch/source/sapphire/src/scripts/quest/classquest/DoW/GLA/ClsGla101.cpp",
                                        "modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/thanalan_central/SubWil064.cpp"],
                        "search_65855":"R10 filenames and three selected quest_dispatch/data JSONL indexes; literal id 65855 or native script ClsExc300 had no hit in this scope.",
                        "indexes":["native_lua_constants","handler_compile_status","community_quest_ir"]},
    "fresh_name_bindings":0,
}
(HERE/"tuple-map.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print(json.dumps(summary["counts"]))

