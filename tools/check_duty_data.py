"""Engineering checks of data/original-client/duties/*.json against the installed TC sheets. Run: python -B tools/check_duty_data.py [duties-dir]
Reads via the project story and job audit sheet decoders (read-only)."""
import json, os, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent  # E16 merge: project root relative to tools/
sys.path.insert(0, str(ROOT / "tools/story"))
import _msq_schema as S  # noqa: E402
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

EXD = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or os.environ.get("E27_TC_EXD")
           or ROOT.parent / "素材提取/named_tables/exd")
SD = ROOT / "tools/job_audit/schemas"


def read_actions():
    # The project already pins the TC 70-column Action adaptation. Resolve the
    # physical fields by name so we never depend on a state/test-work copy.
    columns = read_sheet(EXD, "Action", SD, row_ids=set()).columns
    wanted = {c["sourceColumn"] for c in columns if c["name"] in {"Name", "Cast100ms"}}
    if len(wanted) != 2:
        raise ValueError("Expected Name and Cast100ms in Action")
    return read_sheet(EXD, "Action", SD, source_columns=wanted).rows


duties = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data/original-client/duties"
bnn = S.read(EXD, "BNpcName"); eobj = S.read(EXD, "EObjName")
act = read_actions()
n = ok = 0
def check(name, cond):
    global n, ok
    n += 1; ok += bool(cond)
    if not cond: print("FAIL", name)
idx = json.load(open(duties / "index.json", encoding="utf8"))
check("index lists 6 duties (CFC1 added by Codex layer 15)", len(idx["duties"]) == 6)
for e in idx["duties"]:
    d = json.load(open(duties / e["file"], encoding="utf8"))
    c = d["duty"]["cfc"]
    check(f"{c} name is the catalogue name", d["duty"]["tcName"] and d["duty"]["nameSource"] == "client_sheet")
    check(f"{c} every group name equals TC BNpcName", all(g["placement"]["tcName"] == bnn[g["placement"]["bnpcNameId"]]["Column0"] for g in d["monsterGroups"]))
    check(f"{c} no group with empty name", all(g["placement"]["tcName"] for g in d["monsterGroups"]))
    check(f"{c} boss names equal TC", all(b.get("tcName") == bnn[b["bnpcNameId"]]["Column0"] for b in d["bosses"] if b.get("bnpcNameId")))
    check(f"{c} EObj names equal TC EObjName (blank stays blank)", all((e2["tcName"] or "") == (eobj.get(e2["eobjBase"], {}).get("Column0") or "") for e2 in d["eventObjects"]))
    check(f"{c} action names equal TC Action", all(m["tcAction"].get("tcName") == (act[m["tcAction"]["actionId"]]["Name"] or None) for b in d["bosses"] for m in (b.get("bossMod") or {}).get("mechanics", []) if m["tcAction"]["tcRow"]))
    check(f"{c} every mechanic states a source for timing", all(m["mechanicSource"]["timing_phase_ai_targeting"].startswith("none") for b in d["bosses"] for m in (b.get("bossMod") or {}).get("mechanics", [])))
    check(f"{c} adapted scripts are labelled 改編", all(b["adaptedScript"]["label"].startswith("改編") for b in d["bosses"] if "adaptedScript" in b))
    check(f"{c} placement statuses present", all(g["placement"]["status"] for g in d["monsterGroups"]))
    check(f"{c} counts match", d["counts"]["monsterGroups"] == len(d["monsterGroups"]) and d["counts"]["bosses"] == len(d["bosses"]))
    tr = d["coffers"]["markers"]
    check(f"{c} coffer markers all classified; counts add up", all(t.get("observed") in ("matched", "row-seen-position-differs", "layout-only") for t in tr)
          and d["counts"]["coffersInLayout"] == len(tr) == d["counts"]["coffersMatchedToObservation"] + d["counts"]["coffersLayoutOnly"] + sum(1 for t in tr if t["observed"] == "row-seen-position-differs"))
    check(f"{c} layout-only coffers carry the sibling-territory caveat", all("sibling territory" in t.get("layoutOnlyNote", "") for t in tr if t["observed"] == "layout-only"))
    check(f"{c} entrance block present and labelled INFERRED", d["entrance"]["tier"] == "INFERRED" and d["entrance"]["marker"] and d["entrance"]["marker"].get("position"))
    check(f"{c} text rows from sheet", d["text"]["tier"] == "client_sheet" and len(d["text"]["instanceContentTextData"]) >= 1)
check("legacy-only Copperbell groups are flagged", sum(1 for g in json.load(open(duties / "cfc-3.json", encoding="utf8"))["monsterGroups"] if g["placement"]["status"].startswith("legacy-only")) == 6)
print(f"{ok}/{n}")
sys.exit(0 if ok == n else 1)
