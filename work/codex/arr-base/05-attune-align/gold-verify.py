"""Replay the four local JobSim golden suites before and after the ARR layer patch."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "d86be35176e597a04b7242ca8226a2ba806575a6"
MODES = {"golden": 736, "rotation": 12, "roles": 26, "starters": 27}


def run(args, cwd, env=None):
    done = subprocess.run(list(map(str, args)), cwd=cwd, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, check=False)
    message = done.stdout.decode("utf-8", errors="replace")
    if done.returncode:
        raise RuntimeError(message)
    return message


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label", help="New run directory name")
    parser.add_argument("--patch", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,30}", args.label):
        parser.error("Use a short alphanumeric label")
    patch = args.patch.resolve(strict=True)
    run_dir = HERE / "gold-local" / args.label
    run_dir.mkdir(parents=True, exist_ok=False)
    checkout = run_dir / "src"
    git = ["git", "-c", f"safe.directory={ROOT.as_posix()}"]
    run([*git, "clone", "--local", "--shared", "--no-checkout", ROOT, checkout], run_dir)
    clone_git = ["git", "-c", f"safe.directory={checkout.as_posix()}"]
    run([*clone_git, "config", "core.autocrlf", "false"], checkout)
    patch_files = run([*clone_git, "apply", "--numstat", patch], checkout).splitlines()
    dirs = {"src", "tests/Reimagined.JobSim", "data/jobs"}
    dirs.update(str(Path(row.split("\t", 2)[2]).parent).replace("\\", "/") for row in patch_files)
    run([*clone_git, "sparse-checkout", "set", "--cone", *sorted(dirs)], checkout)
    run([*clone_git, "checkout", "--detach", BASE], checkout)
    offline = run_dir / "NuGet.Config"
    offline.write_text("<configuration><packageSources><clear/></packageSources></configuration>")
    dotnet = ROOT / "work/engine_route/dotnet/dotnet.exe"
    temp = run_dir / "tmp"
    temp.mkdir()
    env = dict(os.environ, TEMP=str(temp), TMP=str(temp), DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(run_dir / "cli"),
               NUGET_PACKAGES=str(run_dir / "packages"), DOTNET_NOLOGO="1",
               DOTNET_CLI_TELEMETRY_OPTOUT="1", DOTNET_SKIP_FIRST_TIME_EXPERIENCE="1",
               MSBUILDDISABLENODEREUSE="1", MSBuildEnableWorkloadResolver="false",
               DOTNET_CLI_UI_LANGUAGE="en")
    project = checkout / "tests/Reimagined.JobSim/Reimagined.JobSim.csproj"
    historical = json.loads((HERE.parents[1] / "takeover/03-golden-hashes.json").read_text())
    result = {"base": BASE, "patch_sha256": sha(patch), "scenarios": MODES, "runs": {}}
    for stage in ("base", "layer"):
        if stage == "layer":
            run([*clone_git, "apply", "--check", patch], checkout)
            run([*clone_git, "apply", patch], checkout)
        art = run_dir / stage
        run([dotnet, "build", project, "--configfile", offline, "--artifacts-path", art, "-c",
             "Release", "-m:1", "--disable-build-servers", "-p:UseSharedCompilation=false"], checkout, env)
        dll = art / "bin/Reimagined.JobSim/release/Reimagined.JobSim.dll"
        jobs = checkout / "evidence/jobs"
        jobs.mkdir(parents=True, exist_ok=True)
        files = {"golden": art / "golden.txt", "rotation": jobs / "rotation-golden-thm-blm.txt",
                 "roles": jobs / "rotation-golden-roles.txt", "starters": jobs / "rotation-golden-starters.txt"}
        measured = {}
        for mode, count in MODES.items():
            arguments = [files[mode]] if mode == "golden" else []
            summary = run([dotnet, dll, mode, checkout, *arguments], checkout, env)
            if not re.search(rf"\b{count} scenarios\b", summary):
                raise RuntimeError(summary)
            measured[mode] = {"sha256": sha(files[mode]), "bytes": files[mode].stat().st_size}
        result["runs"][stage] = measured
    result["identical"] = historical == result["runs"]["base"] == result["runs"]["layer"]
    (run_dir / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if not result["identical"]:
        raise RuntimeError("Golden outputs differ; inspect results.json")


if __name__ == "__main__":
    main()
