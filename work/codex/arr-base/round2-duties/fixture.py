"""Project per-duty native result contracts into a private QuestCatalog input."""
import json
from pathlib import Path
def fixture(root):
    records = [json.loads(p.read_bytes()) for p in (root/"data/original-client/duties/result-contracts").glob("*.json")]
    qids = {r["quest"] for r in records}
    defs = json.loads((root/"data/original-client/quests/definitions-e25d.json").read_bytes())
    selected = [q for q in defs["quests"] if q["questId"] in qids]
    assert {q["questId"] for q in selected} == qids
    (root/"fixture-native.json").write_text(json.dumps({"quests":selected,"aliases":{}},ensure_ascii=False),encoding="utf8")
    for q in selected:
        for s in q["steps"]:

            matched = [r["cfc"] for r in records if r["quest"]==q["questId"] and s["seq"] in r["clearSequence"]]
            if matched: s["type"] = "instance-entry"
            if s["type"] != "instance-entry": continue
            if len(matched)>1: raise ValueError("ambiguous result")
            s["dutyClearCfcId"] = matched[0] if matched else 0
    out=root/"fixture.json"
    out.write_text(json.dumps({"quests":selected,"aliases":{}},ensure_ascii=False),encoding="utf8")
if __name__=="__main__":
    import sys
    root=Path(sys.argv[1]).resolve()
    if not root.is_relative_to(Path(__file__).resolve().parent/"local"):
        raise ValueError("private fixture directory required")
    fixture(root)
