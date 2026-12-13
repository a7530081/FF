"""Checker for data/original-client/encounters/e28-x2-d1/<cfc>.json (lane enc-x2-d1). python -I -B -X utf8 tools/e27/check_enc_x2_d1.py [--dir D]
Env: E27_EXD overrides the TC sheet root. Rules: default-off; names == BNpcName Column0 verbatim; helper base 434 never in trash or placement;
every tcActionId exists in the Action sheet with a TC name; fallback ids come from listed abilities; held finals never role 'final'; web-only abilities carry no id."""
import json, os, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EXD = Path(os.environ.get("E27_EXD") or REPO.parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd")
sys.path.insert(0, str(REPO / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402


def check_file(doc, names, bases, actions):
    errs = []
    E = errs.append
    if doc.get("registered") is not False or doc.get("enabled") is not False:
        E("not default-off")
    if doc["territoryType"] not in (160, 349, 350, 362, 360, 363, 361, 373, 365):
        E("territory outside 17-25")
    seen = set()
    for p in doc["trashPacks"]:
        for m in p["members"]:
            if m["bnpcBase"] == 434:
                E(f"helper base 434 in trash {m['instanceId']}")
            if names.get(m["bnpcNameId"]) != m["tcName"] or not m["tcName"]:
                E(f"trash name {m['bnpcNameId']} != sheet")
            if m["instanceId"] in seen:
                E(f"duplicate instance {m['instanceId']}")
            seen.add(m["instanceId"])
            if m["bnpcBase"] not in bases:
                E(f"base {m['bnpcBase']} not in sheet")
            if len(m["position"]) != 3:
                E("bad position")
    for i, b in enumerate(doc["bosses"]):
        if b["order"] != i:
            E("boss order")
        if names.get(b["bnpcNameId"]) != b["tcName"]:
            E(f"boss name {b['bnpcNameId']} != sheet")
        if b["role"] == "final" and not doc["winCondition"]["finalBoss"]:
            E("role final without a bound final body")
        if b["role"] == "final-held" and doc["winCondition"]["finalBoss"]:
            E("held boss but final bound")
        for p in b["placement"]:
            if p["bnpcBase"] == 434 or p["bnpcBase"] not in bases:
                E(f"boss placement base {p['bnpcBase']}")
        for a in b["adds"]:
            if a["bnpcBase"] == 434 and not a["helperNeverCreditsDeath"]:
                E("helper add not flagged")
            if names.get(a["bnpcNameId"]) != a["tcName"]:
                E(f"add name {a['bnpcNameId']} != sheet")
        if b["hp"]["value"] is not None or not b["hp"]["label"].startswith("OPEN"):
            E("boss hp must stay OPEN with a labelled fallback")
        ids = set()
        for a in b["abilities"]:
            if not a["tcActionIds"] and a["evidence"] != "web-sourced, to verify; tcActionId OPEN":
                E("web-only ability evidence label")
            for x in a.get("actions", []):
                ids.add(x["tcActionId"])
                if x["tcActionId"] not in actions or not actions[x["tcActionId"]]:
                    E(f"action {x['tcActionId']} missing/unnamed in sheet")
                elif actions[x["tcActionId"]] != x["tcName"]:
                    E(f"action {x['tcActionId']} name drift")
        if not set(b["fallback"]["abilityActionIds"]) <= ids:
            E("fallback ids not from listed abilities")
        if "改編" not in b["fallback"]["label"]:
            E("fallback not labelled 改編")
        for t in b["timeline"]:
            if t["tSec"] is not None and not t["evidence"]:
                E("timed entry without evidence")
    if doc["territoryType"] == 365 and doc["trashPacks"]:
        E("365 has no layout rows; trash must be empty")
    return errs


def load_sheets(doc_list):
    ids = {x["tcActionId"] for d in doc_list for b in d["bosses"] for a in b["abilities"] for x in a.get("actions", [])} | {870}
    names = read_sheet(EXD, "BNpcName", source_columns={0}).rows
    bases = read_sheet(EXD, "BNpcBase").rows
    act = read_sheet(EXD, "Action", REPO / "tools/job_audit/schemas", row_ids=ids).rows
    return ({k: v["Column0"] for k, v in names.items()}, bases, {k: (v.get("Name") or None) for k, v in act.items()})


def main():
    d = Path(sys.argv[sys.argv.index("--dir") + 1]) if "--dir" in sys.argv else REPO / "data/original-client/encounters/e28-x2-d1"
    docs = [json.loads(Path(p).read_text(encoding='utf8')) for p in sorted(d.glob("*.json"), key=lambda p: int(p.stem))]
    n, b, a = load_sheets(docs)
    bad = 0
    for doc in docs:
        for e in check_file(doc, n, b, a):
            bad += 1; print(doc["cfc"], e)
    print(f"{len(docs)} files, {bad} issues")
    return 1 if bad or len(docs) != 9 else 0


if __name__ == "__main__":
    sys.exit(main())
