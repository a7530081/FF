"""Test original and corrected handoff data with the production quest engine."""
from collections import Counter
import io
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
HANDOFF = HERE.parent
CODEX = HANDOFF.parent
ROOT = CODEX.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")


def run(*args, cwd, env=None):
    result = subprocess.run(list(map(str, args)), cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(result.stdout.decode("utf8", "replace")[-2400:])
    return result.stdout


def main():
    reference = read(HANDOFF / "r10-roundcheck/waypoints/verified.json")["rows"]
    base = run("git", "rev-parse", "origin/main", cwd=ROOT).decode().strip()
    with TemporaryDirectory(dir=HERE) as tmp:
        tree = Path(tmp)
        run("git", "init", "-q", cwd=tree)
        archive = run("git", "archive", "--format=zip", base, "src/Reimagined.Runs", cwd=ROOT)
        with ZipFile(io.BytesIO(archive)) as z:
            z.extractall(tree)
        all_defs = json.loads(run("git", "show", base + ":data/original-client/quests/definitions-e25d.json", cwd=ROOT))["quests"]
        for path in [CODEX / "hw-base/01-definitions/01-definitions.patch", CODEX / "hw-base/02-post-definitions/02-post-definitions.patch",
                     *(CODEX / f"{v}-base/definitions/definitions.patch" for v in ("sb", "shb", "ew", "dt"))]:
            run("git", "apply", path, cwd=tree)
        for path in sorted((tree / "data/original-client/quests/proposals").glob("*.json")):
            all_defs.extend(read(path)["quests"])
        ids = {r["quest"] for r in reference}
        definitions = {"quests": [q for q in all_defs if q["questId"] in ids]}
        by_id = {q["questId"]: q for q in definitions["quests"]}
        assert len(by_id) == len(definitions["quests"]) == len(reference) == 33
        entries = {}
        for ref in reference:
            q, seq = ref["quest"], ref["sequence"]
            step, = [s for s in by_id[q]["steps"] if s["seq"] == seq]
            assert step["type"] in ("unresolved", "interact-eobj", "talk")
            entries[q] = dict(sequence=seq, originalType=step["type"], actor=ref["actor"], level=ref["nearestNative"][0][1],
                              territory=ref["zone"], cfc=ref["cfc"])
        body = []
        for fname, text in (("entrance_projection.py", (HERE / "rule.py").read_text(encoding="utf8")),
                            ("entries.json", json.dumps(entries, indent=1))):
            path = "tools/solo-source-quest-steps/" + fname
            lines = text.splitlines()
            body.extend([f"diff --git a/{path} b/{path}", "new file mode 100644", "--- /dev/null", "+++ b/" + path,
                         f"@@ -0,0 +1,{len(lines)} @@"] + ["+" + line for line in lines])
        patch = HERE / "source-steps.patch"
        patch.write_text("\n".join(body) + "\n", encoding="utf8", newline="\n")
        run("git", "apply", patch, cwd=tree)
        run("git", "apply", HANDOFF / "r10-roundcheck/waypoints/entrances.patch", cwd=tree)
        sys.path[:0] = [str(tree / "tools/solo-source-quest-steps"), str(tree / "tools/solo-entrance-observation")]
        from entrance_projection import project_entrances
        from entrance_observation import match_entrance
        assert project_entrances(definitions) is definitions
        proposal = project_entrances(definitions, enabled=True)
        assert project_entrances(proposal, enabled=True) == proposal
        for adjusted in proposal["quests"]:
            original = by_id[adjusted["questId"]]
            e = entries[adjusted["questId"]]
            assert match_entrance(adjusted["questId"], e["sequence"], e["territory"], e["actor"], e["level"], enabled=True) == e["cfc"]
            for a, b in zip(original["steps"], adjusted["steps"], strict=True):
                assert a == (b | {"type": a["type"]})
                if a["seq"] == e["sequence"]:
                    assert b["type"] == ("unresolved" if a["type"] == "unresolved" else "solo-duty-entry")
                else:
                    assert a == b
        save(tree / "before.json", definitions)
        save(tree / "after.json", proposal)
        save(tree / "entries.json", entries)
        # A different target list in a future patch requires review rather than suppressing a new interaction.
        altered = read(tree / "before.json")
        stage = next(s for q in altered["quests"] if q["questId"] == 70058 for s in q["steps"] if s["seq"] == 6)
        stage["targetEnpc"].append({"enpcBaseId": -1})
        try:
            project_entrances(altered, enabled=True)
        except ValueError:
            pass
        else:
            raise AssertionError("changed source targets accepted")

        probe = tree / "probe"
        probe.mkdir()
        (probe / "Program.cs").write_bytes((HERE / "Checks.cs").read_bytes())
        (probe / "Check.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>', encoding="utf8")
        config = tree / "offline.config"
        config.write_text('<configuration><packageSources><clear/></packageSources></configuration>', encoding="utf8")
        sdk = ROOT / "work/engine_route/dotnet/dotnet.exe"
        env = os.environ | {"DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "false", "DOTNET_CLI_HOME":str(tree / "cli"), "NUGET_PACKAGES":str(tree / "packages"),
                            "DOTNET_CLI_TELEMETRY_OPTOUT":"1", "DOTNET_NOLOGO":"1"}
        run(sdk, "restore", "--configfile", config, "--disable-build-servers", "-p:NuGetAudit=false", cwd=probe, env=env)
        output = run(sdk, "run", "--no-restore", "--disable-build-servers", "-p:UseSharedCompilation=false", "--",
                     tree / "before.json", tree / "after.json", tree / "entries.json", cwd=probe, env=env)
        tests = json.loads(output.decode("utf8").splitlines()[-1])
    counts = Counter(r["type"] for r in tests)
    result = dict(base=base, counts=counts, beforeAdvance=sum(r["seq"] != r["beforeSequence"] for r in tests),
                  afterAdvance=sum(r["seq"] != r["guardedSequence"] for r in tests), tests=tests)
    save(HERE / "verified.json", result)
    print(counts, result["beforeAdvance"], result["afterAdvance"])


if __name__ == "__main__":
    main()
