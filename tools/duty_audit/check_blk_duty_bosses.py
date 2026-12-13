"""Checker for data/original-client/duties/blk-duty-bosses/boss-<cfc>.json (lane blk-duty-bosses).

Rules (same name rule as tools/job_audit/check_enemy_names.py): tcName == BNpcName Column0 of the bound row;
every credit base exists, is not a ModelChara 480 helper, rank 2 for the final and 6 for a mid boss (pattern measured on
these 14 duties); placeNameId == TerritoryType Column9; a web id decodes to base*10^10+name with the boss's name id and
its zone match flag agrees with the sheet; objective texts equal InstanceContentTextData Column0; loader filter
(ClientDuties.cs: bnpcNameId > 0 and tcName present) holds; exactly one final; inert state (registered false,
trigger OPEN, finalDeathBinding null); with --repo, credit bases are observed for that name in duties/cfc-N.json.
"""
from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

TC = Path(os.environ.get("E27_TC") or ROOT.parent / "FINAL FANTASY XIV TC")
TABLES = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or TC / "素材提取/named_tables/exd").resolve()
DIR = "data/original-client/duties/blk-duty-bosses"
EXPECTED = {15, 16, 27, 32, 57, 58, 59, 60, 61, 72, 77, 79, 830, 84}
HELPER_MODEL = 480
RANK = {"final": 2, "mid": 6}


class Sheets:
    def __init__(self, tables: Path, text_rows: set[int]):
        self.names = read_sheet(tables, "BNpcName", source_columns={0}).rows
        self.bases = read_sheet(tables, "BNpcBase").rows
        self.terr = read_sheet(tables, "TerritoryType").rows
        self.cfc = read_sheet(tables, "ContentFinderCondition").rows
        self.text = read_sheet(tables, "InstanceContentTextData", row_ids=text_rows or {0}).rows


def text_rows(docs):
    return {o["textRow"] for d in docs for o in d["sequenceEvidence"]["objectives"]}


def check_doc(d: dict, sh: Sheets, repo: Path | None) -> list[dict]:
    cfc, issues = d.get("cfc"), []

    def bad(field, **kw):
        issues.append(dict(cfc=cfc, field=field, **kw))

    if type(cfc) is not int or cfc not in EXPECTED:
        return [dict(field="unexpected-cfc")]
    if sh.cfc.get(cfc, {}).get("Column0") != d.get("tcName"):
        bad("tcName", expected=sh.cfc.get(cfc, {}).get("Column0"))
    pid = sh.terr.get(d.get("territoryType"), {}).get("Column9")
    if pid != d.get("placeNameId"):
        bad("placeNameId", expected=pid)
    if d.get("registered") is not False or d.get("clear", {}).get("trigger") != "OPEN" or d.get("clear", {}).get("finalDeathBinding") is not None:
        bad("inert-state")
    bosses = d.get("bosses", [])
    if [b.get("role") for b in bosses].count("final") != 1:
        bad("final-count")
    if bosses and bosses[-1].get("role") != "final":
        bad("final-not-last")
    duty = None
    if repo is not None:
        p = repo / f"data/original-client/duties/cfc-{cfc}.json"
        duty = json.loads(p.read_text("utf-8")) if p.exists() else None
        if duty and duty["duty"]["territoryType"] != d.get("territoryType"):
            bad("territoryType", expected=duty["duty"]["territoryType"])
    rejected = {(r["bnpcNameId"], r["bnpcBase"]) for r in d.get("rejectedForDeathCredit", [])}
    for b in bosses:
        nid = b.get("bnpcNameId")
        if not (isinstance(nid, int) and nid > 0 and b.get("tcName")):
            bad("loader-filter", bnpcName=nid)
            continue
        if b.get("role") not in RANK:
            bad("role", role=b.get("role"))
        if sh.names.get(nid, {}).get("Column0") != b["tcName"]:
            bad("tcName-vs-BNpcName", bnpcName=nid, expected=sh.names.get(nid, {}).get("Column0"))
        if not b.get("creditBases"):
            bad("no-credit-base", bnpcName=nid)
        for c in b.get("creditBases", []):
            row = sh.bases.get(c["bnpcBase"])
            if row is None:
                bad("base-missing", base=c["bnpcBase"]); continue
            if row["Column3"] == HELPER_MODEL:
                bad("helper-as-credit", base=c["bnpcBase"])
            if row["Column3"] != c.get("modelChara") or row["Column10"] != c.get("rank"):
                bad("base-columns", base=c["bnpcBase"], modelChara=row["Column3"], rank=row["Column10"])
            if row["Column10"] != RANK.get(b.get("role")):
                bad("rank-vs-role", base=c["bnpcBase"], rank=row["Column10"], role=b.get("role"))
            if (nid, c["bnpcBase"]) in rejected:
                bad("credit-and-rejected", base=c["bnpcBase"])
            if duty is not None:
                seen = {o["bnpcBase"] for o in duty["observedOnlyNames"] if o["bnpcNameId"] == nid}
                seen |= {x for g in duty["monsterGroups"] if g["placement"]["bnpcNameId"] == nid
                         for x in g["model"]["observedBasesForThisName"]}
                if c["bnpcBase"] not in seen:
                    bad("credit-base-not-observed", base=c["bnpcBase"])
        for w in b.get("web", []):
            gid = int(w["garlandMobId"])
            if gid % 10**10 != nid or gid // 10**10 != w["decoded"]["bnpcBase"]:
                bad("web-id-decode", id=w["garlandMobId"])
            if w["zoneEqualsTerritoryPlaceName"] != (w["garlandZonePlaceName"] == pid):
                bad("web-zone-flag", id=w["garlandMobId"])
        v = b.get("nameVerdict", "")
        if duty is not None:
            for k in b.get("sameTextRows", []):
                body = [o["bnpcBase"] for o in duty["observedOnlyNames"] if o["bnpcNameId"] == k
                        and sh.bases.get(o["bnpcBase"], {}).get("Column3") != HELPER_MODEL]
                if body:
                    bad("same-text-row-observed-as-body", bnpcName=k, bases=body)
        if sh.names.get(nid, {}).get("Column0") is not None:
            same = sorted(k for k, r in sh.names.items() if r.get("Column0") == b["tcName"] and k != nid)
            if same != b.get("sameTextRows"):
                bad("sameTextRows", expected=same)
        if v.startswith("confirmed") and v != "confirmed-name-local" and not any(w["zoneEqualsTerritoryPlaceName"] for w in b.get("web", [])):
            bad("confirmed-without-web-zone", bnpcName=nid)
    for r in d.get("rejectedForDeathCredit", []):
        row = sh.bases.get(r["bnpcBase"], {})
        if r["reason"].startswith("ModelChara 480") and row.get("Column3") != HELPER_MODEL:
            bad("helper-claim", base=r["bnpcBase"])
    for o in d["sequenceEvidence"]["objectives"]:
        if sh.text.get(o["textRow"], {}).get("Column0") != o["text"]:
            bad("objective-text", row=o["textRow"])
    return issues


def load_docs(root: Path):
    return [json.loads(p.read_text("utf-8")) for p in sorted((root / DIR).glob("boss-*.json"))]


def check(root: Path, tables: Path = TABLES, repo: Path | None = None):
    docs = load_docs(root)
    if len(docs) != len(EXPECTED) or {d.get("cfc") for d in docs} != EXPECTED:
        return len(docs), [dict(field="missing-or-duplicate-cfc")]
    sh = Sheets(tables, text_rows(docs))
    issues = [i for d in docs for i in check_doc(d, sh, repo)]
    return len(docs), issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--tables", type=Path, default=TABLES)
    ap.add_argument("--no-repo", action="store_true", help="skip the cfc-N.json observation cross-check")
    a = ap.parse_args()
    n, issues = check(a.root, a.tables, None if a.no_repo else a.root)
    print(json.dumps({"checked": n, "issues": issues}, ensure_ascii=False, indent=1))
    return 1 if issues or n == 0 else 0


if __name__ == "__main__":
    sys.exit(main())
