"""Offline quest definition view. Never writes the generated base or the offer list."""
import json
from pathlib import Path


def read_definitions(path, *, supplemental=False):
    path = Path(path)
    root = json.loads(path.read_bytes())
    records = {q["questId"]: q for q in root["quests"]}
    if len(records) != len(root["quests"]):
        raise ValueError("duplicate base quest")
    if not supplemental:
        return records
    folder = path.parent / "e27-blk-msq-missing"
    index = json.loads((folder / "register.json").read_bytes())
    if index["enabled"] or index["register"]:
        raise ValueError("unexpected live registration")
    for kind in ("blocked", "killNameDefinitions"):
        for row in index[kind]:
            qid = int(row["questId"])
            extra = json.loads((folder / f"{qid}.json").read_bytes())
            if extra["questId"] != qid:
                raise ValueError(f"wrong definition {qid}")
            if kind == "blocked":
                if qid in records:
                    raise ValueError(f"duplicate supplement {qid}")
                records[qid] = extra
                continue
            target = records[qid]
            by_seq = {s["seq"]: s for s in target["steps"]}
            for step in extra["steps"]:
                if not step["kills"]:
                    continue
                before = by_seq[step["seq"]]
                if before["type"] != step["type"]:
                    raise ValueError(f"changed objective type {qid}")
                before["kills"] = step["kills"]
    return records


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[3] / "data/original-client/quests/definitions-e25d.json"
    original = read_definitions(base)
    merged = read_definitions(base, supplemental=True)
    assert len(original) == 518 and len(merged) == 521
    assert merged.keys() - original.keys() == {66280, 66282, 66053}
    touched = {i for i in original if original[i] != merged[i]}
    assert touched == {65610, 65801, 65855, 66601, 66611, 66613, 66617, 66629}, touched
    count = 0
    for i in touched:
        for a, b in zip(original[i]["steps"], merged[i]["steps"], strict=True):
            if a != b:
                assert dict(a, kills=b["kills"]) == b
                for kill in b["kills"]:
                    assert kill["bnpcNameId"] > 0 and kill["name"]
                    count += 1
    print(f"PASS 518 + 3 definitions, {len(touched)} kill-only overlays, {count} named targets")
