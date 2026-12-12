"""Verify duty identity, timing and base-Gil fields against both raw TC rows and R10 projections."""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CODEX = HERE.parents[2]
ROOT = CODEX.parents[1]
R10 = ROOT.parent / "FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10"
sys.path.insert(0, str(CODEX / "systems/solo-round2"))
from native import rows
from exdio import EXD


def read(p):
    return json.loads(p.read_bytes())


def crosscheck(sheet, columns, ids, archive):
    schema = read(R10 / f"legacy/r6/catalog/schema/{sheet}.json")
    digest = hashlib.sha256((Path(EXD) / (sheet + ".exh")).read_bytes()).hexdigest()
    assert digest == schema["header_sha256"]
    by_name = {field["name"]: field["original_index"] for field in schema["fields"]}
    native = rows(sheet, columns, ids)
    seen = {}
    with gzip.open(R10 / ("legacy/r6/catalog/data/rows/" + archive), "rt", encoding="utf8") as f:
        for line, text in enumerate(f, 1):
            raw = json.loads(text)
            i = raw["row_id"]
            if i in ids:
                assert i not in seen and raw["subrow_id"] is None
                for key in columns:
                    assert raw["values"][by_name[key]] == native[i][key], (sheet, i, key)
                seen[i] = [line, raw["page_row_offset"]]
    assert native.keys() == seen.keys() == ids
    return native, seen, digest


def main():
    groups = {
        "arr": read(CODEX / "arr-base/15-duty-coverage/coverage.json")["rows"],
        "hw": read(CODEX / "hw-base/duties/inventory.json")["assignments"],
    }
    for tag in ("sb", "shb", "ew", "dt"):
        groups[tag] = read(CODEX / f"{tag}-base/routes/duties.json")
    tags = defaultdict(set)
    for version, refs in groups.items():
        for ref in refs:
            tags[ref["cfc"]].add(version)
    cf_fields = {"territory_id": "TerritoryType", "content_id": "Content", "content_link_type": "ContentLinkType",
                 "level_required": "ClassJobLevelRequired", "level_sync": "ClassJobLevelSync",
                 "item_level_required": "ItemLevelRequired", "item_level_sync": "ItemLevelSync",
                 "content_member_type_id": "ContentMemberType", "allow_undersized_schema_flag": "AllowUndersized"}
    cfc, cf_locs, cf_hash = crosscheck("ContentFinderCondition", list(cf_fields.values()), set(tags),
                                       "contentfindercondition_tc.jsonl.gz")
    fields = ["TimeLimitmin", "InstanceClearGil", "NewPlayerBonusGil", "ContentFinderCondition"]
    instances, ic_locs, ic_hash = crosscheck("InstanceContent", fields, {r["Content"] for r in cfc.values()},
                                             "instancecontent.jsonl.gz")
    names = rows("ContentFinderCondition", ["Name"], set(tags))
    for refs in groups.values():
        for r in refs:
            native = cfc[r["cfc"]]
            assert native["TerritoryType"] == r["territory"] and native["Content"] == r["instance"]
    route_evidence = {}
    source = "modules/duties/data/required_cfc_evidence.jsonl.gz"
    with gzip.open(R10 / source, "rt", encoding="utf8") as f:
        for line, text in enumerate(f, 1):
            r = json.loads(text)
            i = r["cfc_id"]
            assert i in tags and i not in route_evidence and names[i]["Name"] == r["name_tw"]
            for key, field in cf_fields.items():
                assert cfc[i][field] == r[key], (i, key)
            route_evidence[i] = dict(line=line, routes=r["route_count"], steps=r["route_steps"], liveClears=r["live_clears"])
    assert set(route_evidence) == set(read(R10 / "modules/duties/data/arr_route_scope.json")["cfc_ids"])
    data = {}
    evidence = {}
    for i, cf in sorted(cfc.items()):
        instance = cf["Content"]
        terms = instances[instance]
        assert cf["ContentLinkType"] == 1 and terms["ContentFinderCondition"] == i
        data[i] = dict(territory=cf["TerritoryType"], instance=instance, **{key: terms[key] for key in fields[:3]})
        evidence[i] = dict(name=names[i]["Name"], versions=sorted(tags[i]), terms=data[i],
                           cfcLineAndOffset=cf_locs[i], instanceLineAndOffset=ic_locs[instance],
                           routeCoverage=route_evidence.get(i))
    assert len(data) == 95
    patch = HERE / "terms.patch"
    chunks = []
    for filename, value in (("duty_terms.py", (HERE / "rule.py").read_text(encoding="utf8")),
                            ("terms.json", json.dumps(data, indent=1))):
        path = "tools/quest-duty-terms/" + filename
        lines = value.splitlines()
        chunks.extend([f"diff --git a/{path} b/{path}", "new file mode 100644", "--- /dev/null",
                       "+++ b/" + path, f"@@ -0,0 +1,{len(lines)} @@"] + ["+" + line for line in lines])
    patch.write_text("\n".join(chunks) + "\n", encoding="utf8", newline="\n")
    with TemporaryDirectory(dir=HERE) as tmp:
        subprocess.run(["git", "apply", "--no-index", str(patch)], check=True, cwd=tmp,
                       env=os.environ | {"GIT_CEILING_DIRECTORIES": str(HERE)})
        sys.path.insert(0, str(Path(tmp) / "tools/quest-duty-terms"))
        from duty_terms import duty_terms
        for i, r in data.items():
            args = [i, r["territory"], r["instance"]]
            assert tuple(duty_terms(*args, enabled=True)) == tuple(r[k] for k in fields[:3])
            assert duty_terms(*args) is None
            for n in range(3):
                wrong = args.copy()
                wrong[n] = -1
                assert duty_terms(*wrong, enabled=True) is None
                wrong[n] = True
                assert duty_terms(*wrong, enabled=True) is None
    counts = dict(unique=len(data), inArchiveScope=len(route_evidence), missingFromScope=len(data)-len(route_evidence),
                  liveClears=sum(r["liveClears"] for r in route_evidence.values()),
                  positiveBaseGil=sum(r["InstanceClearGil"] > 0 for r in data.values()),
                  positiveBonusGil=sum(r["NewPlayerBonusGil"] > 0 for r in data.values()),
                  timeLimits=sorted({r["TimeLimitmin"] for r in data.values()}),
                  uniquePerVersion={v: len({r["cfc"] for r in a}) for v, a in groups.items()})
    verified = dict(headers={"ContentFinderCondition": cf_hash, "InstanceContent": ic_hash},
                    source=source, counts=counts, rows=evidence)
    (HERE / "verified.json").write_text(json.dumps(verified, ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf8", newline="\n")
    print(counts)
    for i in (4, 16, 58, 61, 830):
        print(i, evidence[i]["name"], data[i], evidence[i]["routeCoverage"])


if __name__ == "__main__":
    main()
