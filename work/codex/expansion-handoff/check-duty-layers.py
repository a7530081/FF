"""Compare generic observation proposals with the separately verified duty result contracts."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
CODEX = HERE.parent


def added_documents(patch):
    target = None
    body = []
    for line in patch.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("diff --git "):
            if target is not None:
                yield target, json.loads("\n".join(body))
            target = None
            body = []
        elif line.startswith("+++ b/"):
            target = line[6:]
        elif target is not None and line.startswith("+"):
            body.append(line[1:])
    if target is not None:
        yield target, json.loads("\n".join(body))


def compare(tag, folder):
    source = CODEX / f"{tag}-base"
    _, observations = next(added_documents(source / "abilities/05-instance-duty.patch"))
    rows = {row["quest"]: row for row in observations}
    gaps = []
    checked = 0
    for patch in sorted((source / folder).glob("cfc-*.patch")):
        for target, contract in added_documents(patch):
            if "clearSequence" not in contract:
                continue
            checked += 1
            cfc = contract["cfc"]
            for sequence in contract["clearSequence"]:
                matched = any(record["content"] == cfc and sequence in record["sequences"]
                              and contract["territory"] in record["territories"]
                              for record in rows[contract["quest"]]["records"])
                if not matched:
                    gaps.append({"quest": contract["quest"], "sequence": sequence, "cfc": cfc,
                                 "territory": contract["territory"], "contract": target})
    assert checked > 0
    return {"contracts": checked, "specializedOnly": gaps}


if __name__ == "__main__":
    audit = {tag: compare(tag, "duties" if tag == "sb" else "duty-results")
             for tag in ("sb", "shb", "ew", "dt")}
    (HERE / "duty-layer-diff.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf8")
    print([(tag, row["contracts"], len(row["specializedOnly"])) for tag, row in audit.items()])
