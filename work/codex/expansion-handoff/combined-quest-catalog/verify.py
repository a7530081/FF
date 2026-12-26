"""Build and load an unregistered all-version quest catalog; optional export follows all checks."""
import argparse
import hashlib
import importlib.util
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


def run(*args, cwd, env=None):
    result = subprocess.run(list(map(str, args)), cwd=cwd, env=env, capture_output=True)
    if result.returncode:
        raise RuntimeError((result.stdout + result.stderr).decode("utf8", "replace")[-2400:])
    return result.stdout


def main(export=None):
    if export:
        export = Path(export).resolve()
        if export.suffix.lower() != ".json" or CODEX not in export.parents or not export.parent.is_dir() or export.exists():
            raise ValueError("use a new .json path under work/codex")
    base = run("git", "rev-parse", "origin/main", cwd=ROOT).decode().strip()
    spec = importlib.util.spec_from_file_location("new_arr", HANDOFF / "arr-catalog-521/project.py")
    arr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(arr)
    with TemporaryDirectory(dir=HERE) as tmp:
        tree = Path(tmp)
        run("git", "init", "-q", cwd=tree)
        packed = run("git", "archive", "--format=zip", base, "src/Reimagined.Runs", "data/original-client/quests/playable.json", cwd=ROOT)
        with ZipFile(io.BytesIO(packed)) as z:
            z.extractall(tree)
        existing_file = tree / "data/original-client/quests/playable.json"
        existing = read(existing_file)
        published = {q["questId"]: q for q in existing["quests"]}
        master = arr.project(ROOT, tree / "arr.json")
        expected = {r["id"] for r in read(CODEX / "arr-base/quest-status.json")}
        assert {q["questId"] for q in master["quests"]} == expected and len(master["quests"]) == len(expected) == 521
        assert published.keys() <= expected
        # The shipped version of a row has priority over an earlier derived definition.
        combined = [published.get(q["questId"], q) for q in master["quests"]]
        for tag, patches in (("hw", ["01-definitions/01-definitions.patch", "02-post-definitions/02-post-definitions.patch"]),
                             *((t, ["definitions/definitions.patch"]) for t in ("sb","shb","ew","dt"))):
            additions = []
            for path in patches:
                patch = CODEX / f"{tag}-base" / path
                run("git", "apply", patch, cwd=tree)
                destinations = [line[6:] for line in patch.read_text(encoding="utf8").splitlines() if line.startswith("+++ b/")]
                dest, = [name for name in destinations if name.startswith("data/original-client/quests/proposals/") and name.endswith(".json")]
                additions.extend(read(tree / dest)["quests"])
            route = {r["id"] for r in read(CODEX / f"{tag}-base/quest-status.json") if r["group"] == "main"}
            assert {q["questId"] for q in additions} == route and len(route) == len(additions) and not (route & expected)
            expected |= route
            combined.extend(q | {"enabled": False} for q in additions)
        assert len(expected) == len(combined) == 1258
        before = dict(schema=existing["schema"], status="offline-proposal", registered=False, count=len(combined),
                      aliases=existing["aliases"], uiVarNibbles=existing["uiVarNibbles"], quests=combined)
        run("git", "apply", HANDOFF / "solo-entry-progress/source-steps.patch", cwd=tree)
        sys.path.insert(0, str(tree / "tools/solo-source-quest-steps"))
        from entrance_projection import project_entrances
        assert project_entrances(before) is before
        after = project_entrances(before, enabled=True)
        for quest in after["quests"]:
            if quest["questId"] in published:
                assert quest == published[quest["questId"]]
            else:
                assert quest["enabled"] is False
        save = lambda doc: (json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf8")
        original_path = tree / "before.json"
        candidate_path = tree / "candidate.json"
        original_path.write_bytes(save(before))
        output = save(after)
        candidate_path.write_bytes(output)
        locations = tree / "sources.json"
        locations.write_bytes(save(read(HANDOFF / "r10-roundcheck/waypoints/verified.json")["rows"]))
        probe = tree / "probe"
        probe.mkdir()
        (probe / "Program.cs").write_bytes((HERE / "CheckCatalog.cs").read_bytes())
        (probe / "Catalog.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><ImplicitUsings>enable</ImplicitUsings></PropertyGroup><ItemGroup><ProjectReference Include="../src/Reimagined.Runs/Reimagined.Runs.csproj"/></ItemGroup></Project>', encoding="utf8")
        config = tree / "offline.config"
        config.write_text("<configuration><packageSources><clear/></packageSources></configuration>", encoding="utf8")
        sdk = ROOT / "work/engine_route/dotnet/dotnet.exe"
        env = os.environ | {"DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "false", "DOTNET_CLI_HOME":str(tree / "cli"), "NUGET_PACKAGES":str(tree / "packages"),
                            "DOTNET_CLI_TELEMETRY_OPTOUT":"1", "DOTNET_NOLOGO":"1"}
        run(sdk, "restore", "--configfile", config, "--disable-build-servers", "-p:NuGetAudit=false", cwd=probe, env=env)
        result = run(sdk, "run", "--no-restore", "--disable-build-servers", "-p:UseSharedCompilation=false", "--",
                     existing_file, original_path, candidate_path, locations, cwd=probe, env=env)
        results = json.loads(result.decode("utf8").splitlines()[-1])
        summary = dict(base=base, arr=521, expansion=737, bytes=len(output), sha256=hashlib.sha256(output).hexdigest(), replay=results)
        (HERE / "verified.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf8", newline="\n")
        if export is not None:
            os.link(candidate_path, export)
        print(summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export", help="optional new JSON filename under work/codex")
    main(parser.parse_args().export)
