"""Run the offline 07c regression suites and rehash layer 10c's JobSim outputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ARR = HERE.parents[1]
ROOT = HERE.parents[4]
FILES = {"golden": "verification/build/golden.txt", "rotation": "evidence/jobs/rotation-golden-thm-blm.txt",
         "roles": "evidence/jobs/rotation-golden-roles.txt", "starters": "evidence/jobs/rotation-golden-starters.txt"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def git(cwd, *args):
    return subprocess.check_output(["git", "-c", f"safe.directory={cwd.as_posix()}", "-C", str(cwd), *args]).decode().strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--gold-source", type=Path, required=True, help="Verified 10c layer checkout")
    args = parser.parse_args()
    root = args.checkout.resolve(strict=True)
    before = args.gold_source.resolve(strict=True)
    check(root.is_relative_to(HERE) and (root / ".git").is_dir(), "Private 07c clone required")
    check((root / "docs/MASTER-SPEC-V3.1.md").is_file(), "Quests FindUp marker missing from private root")
    prior = ARR / "10-kill-binding/legacy-name-sync"
    check(before.is_relative_to(prior) and (before / ".git").is_dir(), "Verified private 10c checkout required")
    scores = json.loads((prior / "gold-results.json").read_bytes())
    check(scores["identical"], "10c golden verification incomplete")
    source_base = git(before, "rev-parse", "HEAD")
    base = git(root, "rev-parse", "HEAD")
    watch = ["src", "data/jobs", "tests/Reimagined.JobSim", ":(top,glob)*.props", ":(top,glob)*.targets",
             ":(top)global.json", ":(top)NuGet.Config"]
    check(not git(ROOT, "diff", "--name-only", source_base, base, "--", *watch), "JobSim base inputs differ")
    changed = sorted(set(git(before, "diff", "--name-only", "HEAD", "--", *watch).splitlines()) |
                     set(git(root, "diff", "--name-only", "HEAD", "--", *watch).splitlines()))
    for rel in changed:
        check((before / rel).read_bytes().replace(b"\r\n", b"\n") ==
              (root / rel).read_bytes().replace(b"\r\n", b"\n"), "Changed JobSim input: " + rel)
    check(not git(root, "diff", "--name-only", "--", *watch), "07c modifies JobSim inputs")
    measured = {}
    for mode, rel in FILES.items():
        raw = (before / rel).read_bytes()
        measured[mode] = {"bytes": len(raw), "sha256": sha(raw)}
    check(measured == scores["measured"], "Historical JobSim trace mismatch")
    gold = {"independent_07c_jobsim_run": False, "compared_10c_base": source_base, "verified_07c_base": base,
            "checked_scope": watch, "changed_from_base_paths_compared": changed, "source": before.relative_to(ARR).as_posix(),
            "trace_paths": FILES, "rehashed": measured, "identical_to_10c": True}
    (root / "07c-gold-check.json").write_text(json.dumps(gold, indent=2) + "\n", encoding="utf8")
    out = root / "07c-tests"
    out.mkdir(exist_ok=False)
    tmp = out / "tmp"
    tmp.mkdir()
    env = dict(os.environ, TEMP=str(tmp), TMP=str(tmp), PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1",
               DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(out / "cli"), NUGET_PACKAGES=str(out / "nuget"), DOTNET_NOLOGO="1",
               REIMAGINED_QUESTS_TMP=str(out / "lane-events/quests"), DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true",
               MSBUILDDISABLENODEREUSE="1", MSBuildEnableWorkloadResolver="false")
    results = {}
    def run(name, args):
        done = subprocess.run(list(map(str, args)), cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (out / f"{name}.log").write_bytes(done.stdout)
        text = done.stdout.decode("utf-8", errors="replace")
        check(done.returncode == 0, text[-2000:])
        results[name] = text.strip().splitlines()[-1]
        print(name, results[name], flush=True)
        return text
    python = [sys.executable, "-B", "-X", "utf8"]
    run("native-evidence", [*python, HERE / "verify-native.py"])
    run("prompt-regressions", [*python, HERE / "verify-layer.py", root])
    run("catalog-generation", [*python, HERE / "verify-generation.py", root, before])
    for suite in ("scene_flow", "event_flow", "quest_battle_result", "duty_flow"):
        run(suite, [*python, root / f"work/original-client-run/test_{suite}.py"])
    sdk = ROOT / "work/engine_route/dotnet/dotnet.exe"
    project = root / "tests/Reimagined.Quests.Checks/Reimagined.Quests.Checks.csproj"
    cfg = out / "NuGet.Config"
    cfg.write_text("<configuration><packageSources><clear/></packageSources></configuration>")
    run("Quests-build", [sdk, "build", project, "--configfile", cfg, "--artifacts-path", out / "art",
                         "-c", "Release", "-m:1", "--disable-build-servers", "-p:UseSharedCompilation=false"])
    text = run("Quests", [sdk, out / "art/bin/Reimagined.Quests.Checks/release/Reimagined.Quests.Checks.dll"])
    match = re.search(r"CHECKS (\d+)/(\d+)", text)
    check(match and match[1] == match[2] and int(match[1]) >= 55, "Incomplete Quests suite")
    results["Quests"] = match[0]
    summary = json.loads(run("route", [*python, ARR / "08-eobj/recount.py", root]))["after"]
    check(summary == json.loads((prior / "route.json").read_bytes())["after"], "Route changed")
    (root / "07c-suites.json").write_text(json.dumps({"base":base, "patch_sha256": sha((HERE/"07c-entry-supplement.patch").read_bytes().replace(b"\r\n",b"\n")),
              "results": {n:v for n,v in results.items() if n not in ("route", "Quests-build")},
              "route":summary}, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
