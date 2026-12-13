"""Engineering check of data/original-client/encounters/e28-arr-d3/cfc-*.json against the installed TC sheets.

Run: python -I -B -X utf8 tools/e28/enc_arr_d3/check_enc_arr_d3.py [--root <repo>] [--dir <encounter dir>] [--selftest]
Nothing is read from the client; this is an engineering check only.
"""
from __future__ import annotations
import copy, json, sys
import os
from pathlib import Path

ROOT = Path(sys.argv[sys.argv.index("--root") + 1]) if "--root" in sys.argv else Path(__file__).resolve().parents[3]
DIR = Path(sys.argv[sys.argv.index("--dir") + 1]) if "--dir" in sys.argv else ROOT / "data/original-client/encounters/e28-arr-d3"
sys.path.insert(0, str(ROOT / "tools/job_audit"))
from local_excel import read_sheet  # noqa: E402

TABLES = Path(os.environ.get("E27_EXD") or (Path(__file__).resolve().parents[3].parent / "FINAL FANTASY XIV TC/素材提取/named_tables/exd"))
OK_PREFIX = ("MEASURED", "INFERRED", "OPEN", "web-sourced, to verify", "改編", "legacy_layout_candidate", "observation_cluster", "implementation_choice",
             "web/community", "community", "legacy placement level", "candidate data")
EXPECT = {9, 11, 12, 13, 58}
_cache = {}


def sheets():
    if not _cache:
        _cache["act"] = read_sheet(TABLES, "Action", ROOT / "tools/job_audit/schemas")
        _cache["nm"] = read_sheet(TABLES, "BNpcName", source_columns={0})
        _cache["bb"] = read_sheet(TABLES, "BNpcBase")
    return _cache


def walk_labels(node, path, issues):
    if isinstance(node, dict):
        if "label" in node and not str(node["label"]).startswith(OK_PREFIX):
            issues.append(f"{path}: unknown label {node['label']!r}")
        for k, v in node.items():
            walk_labels(v, f"{path}.{k}", issues)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk_labels(v, f"{path}[{i}]", issues)


def check_doc(d, enc_points=None):
    s = sheets(); issues = []
    cfc = d["duty"]["cfc"]
    p = f"cfc{cfc}"
    if d.get("registered") is not False or d.get("enabled") is not False:
        issues.append(f"{p}: file must be inert (registered=false, enabled=false)")
    if not str(d["winCondition"]["label"]).startswith("OPEN"):
        issues.append(f"{p}: winCondition must stay OPEN")
    walk_labels(d, p, issues)
    for b in d["bosses"]:
        bp = f"{p}.boss{b['bnpcNameId']}"
        if b["tcName"] != s["nm"].rows.get(b["bnpcNameId"], {}).get("Column0"):
            issues.append(f"{bp}: name differs from BNpcName Column0")
        if b["winCondition"].get("registered") is not False:
            issues.append(f"{bp}: winCondition.registered must be false")
        v = b["bossBase"].get("value")
        if v is not None and v not in s["bb"].rows:
            issues.append(f"{bp}: base {v} not in BNpcBase")
        if b["hp"]["value"] is None and not str(b["hp"].get("fallback", {}).get("label", "")).startswith("改編"):
            issues.append(f"{bp}: OPEN hp without 改編 fallback")
        for a in b["abilities"]:
            if a.get("actionId") is None:
                if not str(a.get("label", "")).startswith("web-sourced") or not a.get("source"):
                    issues.append(f"{bp}: id-less ability must be web-sourced with a url")
                continue
            row = s["act"].rows.get(a["actionId"])
            if a.get("tcName") is None:
                if row and row["Name"]:
                    issues.append(f"{bp}: action {a['actionId']} has a named sheet row but tcName is null")
                continue
            if not row or row["Name"] != a["tcName"]:
                issues.append(f"{bp}: action {a['actionId']} name differs from TC Action"); continue
            sh = a["sheet"]
            if (sh["castSec"], sh["recastSec"], sh["range"], sh["castType"], sh["effectRange"], sh["xAxisModifier"]) != \
               (row["Cast100ms"] / 10.0, row["Recast100ms"] / 10.0, row["Range"], row["CastType"], row["EffectRange"], row["XAxisModifier"]):
                issues.append(f"{bp}: action {a['actionId']} sheet fields differ")
            if not a.get("evidence", {}).get("line"):
                issues.append(f"{bp}: action {a['actionId']} has no source line")
        for ad in b["addsAndHelpers"]:
            if ad.get("nameId") and ad["tcName"] != s["nm"].rows[ad["nameId"]]["Column0"]:
                issues.append(f"{bp}: add name differs")
        for e in b["adaptedScript"]["entries"]:
            if not str(e["label"]).startswith("改編"):
                issues.append(f"{bp}: adapted entry not labelled 改編")
        if not any(t["label"] == "OPEN" for t in b["timeline"]) and cfc != 58:
            issues.append(f"{bp}: timeline must state what is OPEN")
    for pk in d["trash"]["packs"]:
        for m in pk["members"]:
            if m["tcName"] != s["nm"].rows.get(m["nameId"], {}).get("Column0"):
                issues.append(f"{p}: pack member name differs ({m['nameId']})")
            if enc_points is not None and "instanceId" in m and m["instanceId"] not in enc_points:
                issues.append(f"{p}: pack member instanceId {m['instanceId']} not in the encounter dataset")
    if d["trash"]["abilities"] != [] or not str(d["trash"]["fallback"]["label"]).startswith("OPEN"):
        issues.append(f"{p}: trash abilities must stay empty with an OPEN fallback label")
    if d["trash"]["counts"]["packs"] != len(d["trash"]["packs"]):
        issues.append(f"{p}: pack count mismatch")
    if not d["bosses"] or sum(1 for b in d["bosses"] if b["role"] == "final") != 1:
        issues.append(f"{p}: need exactly one final boss")
    return issues


def encounter_points(terr):
    e = json.loads(Path(ROOT / f"data/original-client/spawns/encounters/{terr}.json").read_text(encoding='utf8'))
    return {pt["instanceId"] for g in e["ambient"] for pt in g["points"]}


def run(dir_=DIR):
    files = sorted(dir_.glob("cfc-*.json")); issues = []
    got = {int(f.stem.split("-")[1]) for f in files}
    if got != EXPECT:
        issues.append(f"expected files for {sorted(EXPECT)}, found {sorted(got)}")
    for f in files:
        d = json.loads(Path(f).read_text(encoding='utf8'))
        issues += check_doc(d, encounter_points(d["duty"]["territoryType"]))
    return files, issues


def selftest():
    files, _ = run()
    base = json.loads(Path(next(f for f in files if f.stem.endswith("-11"))).read_text(encoding='utf8'))
    ok = 0; cases = []
    def mut(label, fn):
        d = copy.deepcopy(base); fn(d); cases.append((label, bool(check_doc(d))))
    mut("registered flag", lambda d: d.__setitem__("registered", True))
    mut("boss name", lambda d: d["bosses"][0].__setitem__("tcName", "X"))
    mut("action name", lambda d: d["bosses"][0]["abilities"][1].__setitem__("tcName", "X"))
    mut("sheet cast", lambda d: d["bosses"][0]["abilities"][2]["sheet"].__setitem__("castSec", 99.0))
    mut("unknown label", lambda d: d["bosses"][0]["abilities"][1].__setitem__("label", "VERIFIED"))
    mut("hp without fallback", lambda d: d["bosses"][2]["hp"]["fallback"].__setitem__("label", "x"))
    mut("trash ability", lambda d: d["trash"].__setitem__("abilities", [1]))
    mut("win registered", lambda d: d["bosses"][2]["winCondition"].__setitem__("registered", True))
    bad = [l for l, caught in cases if not caught]
    print(f"selftest {len(cases) - len(bad)}/{len(cases)} negative controls detected", ("FAIL " + str(bad)) if bad else "")
    return not bad


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    files, issues = run()
    for i in issues:
        print("ISSUE", i)
    print(f"{len(files)} files checked, {len(issues)} issues")
    st = selftest() if "--selftest" in sys.argv else True
    sys.exit(0 if not issues and st else 1)
