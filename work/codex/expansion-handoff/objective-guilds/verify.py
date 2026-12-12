"""Reconcile every quest without a local objective callback against native ToDo slots."""
from pathlib import Path
import gzip
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
CODEX = HERE.parents[1]
ROOT = CODEX.parents[1]
R10 = ROOT.parent / "FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10"
sys.path.insert(0, str(CODEX / "systems/solo-round2"))
from native import rows
sys.path.insert(0, str(ROOT / "tools/story"))
from luab_decode import parse, iter_protos, decode_ins


def read(path):
    return json.loads(path.read_bytes())


def main():
    sources = read(HERE.parent / "objective-args/sources.json")
    scope = {int(q) for q, r in sources.items() if not r.get("arms")}
    guilds = {r["questId"]: (job, r) for job, r in read(ROOT / "data/original-client/quests/guild-join-results.json")["classes"].items()}
    assert len(scope) == 9 and scope == guilds.keys()
    slot_fields = [field["name"] for field in read(R10 / "legacy/r6/catalog/schema/Quest.json")["fields"]
                   if field["name"].startswith("TodoParams[")]
    native = rows("Quest", ["Name", "IssuerStart", *slot_fields], scope)
    archive = {}
    with gzip.open(R10 / "modules/quest_execution/data/quest_progress_execution.jsonl.gz", "rt", encoding="utf8") as f:
        for line, text in enumerate(f, 1):
            rec = json.loads(text)
            if rec["quest_id"] in scope:
                archive[rec["quest_id"]] = (line, rec)
    report = []
    assert len(slot_fields) == 24 * 11
    for q in sorted(scope):
        job, guild = guilds[q]
        row = native[q]
        for column in slot_fields:
            assert row[column] == (255 if column.endswith(".CountableNum") else 0)
        assert row["Name"] == guild["name"] and row["IssuerStart"] == guild["issuerEnpcBaseId"]
        source = sources[str(q)]
        raw = (ROOT.parent / "nj4h96" / source["raw"]).read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        funcs = {f.path: f for f in iter_protos(parse(raw))}
        attached = []
        for f in funcs.values():
            ops = [decode_ins(i) for i in f.code]
            for inst, after in zip(ops, ops[1:]):
                if inst[0] == "CLOSURE" and after[0] == "SETTABLE" and after[3] == inst[1] and after[2] >= 256:
                    attached.append((f.consts[after[2]-256], funcs[f"{f.path}.{inst[2]}"]))
        assert len(attached) == 1 and attached[0][0] == "OnScene00000"
        scene = attached[0][1]
        calls = [(pc, code) for pc, instruction in enumerate(scene.code) if (code := decode_ins(instruction))[0] == "SELF"
                 and code[3] >= 256 and scene.consts[code[3]-256] == "YesNo"]
        assert len(calls) == 1
        line, ref = archive[q]
        assert ref["callback_source_hashes"] == [digest] and source["sha256"] == digest
        assert ref["todo_count"] == 0 and ref["raw_todos"] == [] and ref["callback_members"] == ["OnScene00000"]
        assert ref["official_server_progression_verified"] is False
        report.append(dict(quest=q, job=job, name=row["Name"], issuer=row["IssuerStart"], raw=source["raw"],
                           sha256=digest, handler=scene.path, yesNoPc=calls[0][0], r10Line=line))
    verified = dict(scoped=len(sources), withObjectiveHandler=len(sources)-len(scope), dialogueOnly=len(report),
                    fieldsChecked=len(scope)*len(slot_fields), rows=report)
    (HERE / "verified.json").write_text(json.dumps(verified, ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf8", newline="\n")
    print(verified["dialogueOnly"], verified["fieldsChecked"], report[1]["name"])


if __name__ == "__main__":
    main()
