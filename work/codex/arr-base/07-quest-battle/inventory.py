"""Inventory quest-battle blockers from the fixed Git tree, with a single batch blob reader."""
import collections
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
GIT = ["git", "-c", f"safe.directory={ROOT.as_posix()}", "-C", str(ROOT)]
BASE = "47afe28"
QB = "data/original-client/quest-battles/"
MODEL = "work/codex/arr-base/roadmap.json"
PLAY = "data/original-client/quests/playable.json"


def documents(paths):
    payload = "".join(f"{BASE}:{p}\n" for p in paths).encode()
    output = subprocess.check_output([*GIT, "cat-file", "--batch"], input=payload)
    pos = 0
    for path in paths:
        end = output.index(b"\n", pos)
        _, kind, size = output[pos:end].split()
        if kind != b"blob":
            raise ValueError(path)
        pos = end + 1
        yield path, json.loads(output[pos:pos + int(size)])
        pos += int(size) + 1
    assert pos == len(output)


tree = subprocess.check_output([*GIT, "ls-tree", "-r", "--name-only", BASE, "--", QB]).decode().splitlines()
paths = [MODEL, PLAY] + [p for p in tree if Path(p).stem.isdigit() and p.endswith(".json")]
docs = dict(documents(paths))
listed = {q["questId"] for q in docs.pop(PLAY)["quests"]}
nodes = [q for q in docs.pop(MODEL)["input_graph"] if "quest-battle" in q["missing"]]
battles = collections.defaultdict(list)
for path, b in docs.items():
    quest = b.get("quest") or {}
    if not quest.get("id"):
        continue
    entry = b.get("entry") or {}
    actor = entry.get("actor") or {}
    battles[quest["id"]].append({
        "battle": b["questBattleId"], "entry_seq": entry.get("questSequence"),
        "actor": actor.get("id"), "head": entry.get("headScene"), "prompt": entry.get("promptScene"),
        "confidence": entry.get("confidence"), "result_seq": b.get("resultSequence"),
        "layout_rows": len((b.get("enemies") or {}).get("layout") or []),
    })
rows = [{"quest": q["id"], "name": q["name"], "listed": q["id"] in listed,
         "other_gaps": sorted(set(q["missing"]) - {"quest-battle"}),
         "definitions": sorted(battles[q["id"]], key=lambda b: b["battle"])} for q in sorted(nodes, key=lambda q:q["id"])]
singles = [r for r in rows if not r["other_gaps"]]
out = {"base": subprocess.check_output([*GIT, "rev-parse", BASE]).decode().strip(),
       "blockers": len(rows), "sole_gap": [r["quest"] for r in singles],
       "listed_sole_gap": [r["quest"] for r in singles if r["listed"]],
       "with_definition": sum(bool(r["definitions"]) for r in rows), "rows": rows}
(HERE / "inventory.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(out["blockers"], out["with_definition"], out["sole_gap"], out["listed_sole_gap"])
