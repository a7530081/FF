"""Prepare scratch-only rules checks. No save files or client data read."""
import hashlib
import json
from pathlib import Path
import sys
import shutil
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
Q = ROOT / "data/original-client/quests"
BASE = ROOT / "work/e27/suite/tmp"
FILES = [Q / "playable.json", Q / "intro-tour.json", Q / "trial/65643.json", Q / "e27-gap-data-2/65645.json"]


def load(path):
    return json.loads(path.read_bytes())


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def hashes():
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in FILES}


def stage():
    p, intro, trial, alternative = map(load, FILES)
    active = {q["questId"]: q for q in p["quests"]}
    variant = alternative["introTourRow"]
    candidate = alternative["definition"]
    route = {65643: trial, 65644: active[65644], 65645: candidate, 65998: active[65998]}
    catalog = {c["id"]: c for c in load(Q.parent / "catalogue/msq.json")["quests"]}
    need(not {65643, 65645} & active.keys() and len(active) == 189, "re-audit formal list")
    need(len(intro["quests"]) == 7 and variant["questId"] == 65645, "re-audit intro")
    for qid, q in route.items():
        c, req = catalog[qid], q["requirements"]
        need(qid == q["questId"] and q["name"] == c["name"] and q["level"] == c["level"], qid)
        need(req["previous"] == c["previousQuests"] and req["previousJoin"] ==
             {"OR": "any", "AND": "all"}[c["previousQuestJoin"]], qid)
        need(q["issuer"]["enpcBaseId"] == c["issuer"]["enpcResident"] and
             q["receiver"]["enpcBaseId"] == c["receiver"]["enpcResident"], qid)
    need(route[65998]["requirements"]["previous"] == [65644, 65645] and
         route[65998]["requirements"]["previousJoin"] == "any" and route[65998]["level"] == 4, "join")
    for qid, class_id in [(65644, 3), (65645, 26)]:
        req = route[qid]["requirements"]
        need(req["previous"] == [65643] and req["startClassJobId"] == class_id, qid)
    BASE.mkdir(exist_ok=True, parents=True)
    tmp = Path(tempfile.mkdtemp(prefix="arr-limsa-", dir=BASE))
    data = tmp / Q.relative_to(ROOT)
    data.joinpath("trial").mkdir(parents=True)
    shutil.copyfile(FILES[2], data / "trial/65643.json")
    # Trial-file format only. No scene mapping, no production registration.
    candidate["trial"] = {"status": "OPEN scratch only", "source": "e27-gap-data-2/65645.json#definition"}
    intro["quests"].append(variant)
    (data / "trial/65645.json").write_text(json.dumps(candidate), "utf8")
    (data / "intro-tour.json").write_text(json.dumps(intro), "utf8")
    (tmp / "before.json").write_text(json.dumps(hashes()), "utf8")
    runs = ROOT / "src/Reimagined.Runs"
    dest = tmp / "src/Reimagined.Runs"
    dest.mkdir(parents=True)
    for f in [*runs.glob("*.cs"), runs / "Reimagined.Runs.csproj"]:
        shutil.copyfile(f, dest / f.name)
    test = tmp / "tests/Limsa"
    test.mkdir(parents=True)
    for cs in ("QuestTrial.cs", "OpeningData.cs"):
        shutil.copyfile(ROOT / "src/Reimagined.OriginalFront" / cs, test / cs)
    shutil.copyfile(HERE / "Program.cs.inc", test / "Program.cs")
    (test / "Limsa.csproj").write_text("""<Project Sdk="Microsoft.NET.Sdk">
<PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework>
<Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings></PropertyGroup>
<ItemGroup><ProjectReference Include="../../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup>
</Project>""", "utf8")
    (tmp / "NuGet.Config").write_text("<configuration><packageSources><clear/></packageSources></configuration>", "utf8")
    print(tmp.relative_to(ROOT).as_posix())


def check(folder):
    need(folder.parent == BASE.resolve() and folder.name.startswith("arr-limsa-"), "scratch mismatch")
    need(hashes() == load(folder / "before.json"), "source changed")
    results = load(folder / "result.json")
    need(len(results) == 12, "missing tests")
    for job, intro, first, follow in [("MRD", 65644, 65847, 65848), ("ACN", 65645, 65989, 65990)]:
        counts = [row for row in results if row["job"] == job]
        need(sorted(row["order"] for row in counts) == ["agm", "amg", "gam", "gma", "mag", "mga"], job)
        for r in counts:
            need((r["intro"], r["side"], r["follow"]) == (intro, first, follow), "branch changed")
            need([r[k] for k in ("initial", "firstLevel", "introLevel", "classLevel", "finalLevel")] == [1,2,3,3,4], "level drift")
            need([r[k] for k in ("firstExp", "introExp", "sideExp", "followExp")] == [133,178,190,190], "experience drift")
            need(r["blockedAfterStarter"] == "level" and r["next"] == "accepted" and r["complete65998"], job)
    if "--emit" in sys.argv:
        data = {"scope": "offline synthetic rules only; no live verification", "inputSha256": hashes(), "cases": results}
        (HERE / "results.json").write_bytes((json.dumps(data,indent=2) + "\n").encode())
    print("PASS 12/12 via starter + follow-up, 65998 complete, 65999 accepted, four input hashes unchanged")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        stage()
    else:
        check(Path(sys.argv[1]).resolve())
