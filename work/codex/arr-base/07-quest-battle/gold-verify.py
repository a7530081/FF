"""Replay layer 07 JobSim and compare with the verified 06 output."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "47afe283d8441ce6d27431c9d57612488ac8bfde"
PREVIOUS = HERE.parent / "06-scene-order"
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
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,30}", args.label):
        parser.error("Use a short alphanumeric label")
    run_dir = HERE / "gold-local" / args.label
    run_dir.mkdir(parents=True, exist_ok=False)
    checkout = run_dir / "src"
    git = ["git", "-c", f"safe.directory={ROOT.as_posix()}"]
    previous = json.loads((PREVIOUS / "gold-results.json").read_text(encoding="utf-8"))
    first = HERE.parent / "05-attune-align/05-attune-align.patch"
    second = PREVIOUS / "06-scene-order.patch"
    patches = (first, second, HERE / "07-quest-battle.patch")
    if not previous["identical"] or any(sha(p) != previous["patch_sha256"][p.name] for p in patches[:2]):
        raise RuntimeError("The earlier patches or verified result differ")
    # Includes all transitive ProjectReferences of JobSim, scripts and asset inputs.
    inputs = ["src", "tests/Reimagined.JobSim", "data/jobs", ":(top,glob)*.props",
              ":(top,glob)*.targets", ":(top)global.json", ":(top)NuGet.Config"]
    run([*git, "diff", "--exit-code", previous["base"], BASE, "--", *inputs], ROOT)
    run([*git, "clone", "--local", "--shared", "--no-checkout", ROOT, checkout], run_dir)
    clone_git = ["git", "-c", f"safe.directory={checkout.as_posix()}"]
    run([*clone_git, "config", "core.autocrlf", "false"], checkout)
    dirs = {"src", "tests/Reimagined.JobSim", "data/jobs"}
    for patch in patches:
        rows = run([*clone_git, "apply", "--numstat", patch], checkout).splitlines()
        dirs.update(Path(row.split("\t", 2)[2]).parent.as_posix() for row in rows)
    run([*clone_git, "sparse-checkout", "set", "--cone", *sorted(dirs)], checkout)
    run([*clone_git, "checkout", "--detach", BASE], checkout)
    eol_evidence = {}
    for patch in patches:
        # A Windows checkout of the published patch may use CRLF. Apply canonical LF bytes.
        patch_raw = patch.read_bytes().replace(b"\r\n", b"\n")
        if b"\r" in patch_raw:
            raise RuntimeError("Unexpected bare CR in patch")
        lf_patch = run_dir / patch.name
        lf_patch.write_bytes(patch_raw)
        rows = run([*clone_git, "apply", "--numstat", lf_patch], checkout).splitlines()
        restore = {}
        for row in rows:
            name = row.split("\t", 2)[2]
            path = checkout / name
            if path.exists():
                raw = path.read_bytes()
                if b"\r\n" in raw and not any(c in raw.replace(b"\r\n", b"") for c in (b"\r", b"\n")):
                    restore[name] = raw.startswith(b"\xef\xbb\xbf")
                    path.write_bytes(raw.replace(b"\r\n", b"\n"))
        # Match exact context on normalized text. No ignored whitespace.
        run([*clone_git, "apply", "--check", lf_patch], checkout)
        run([*clone_git, "apply", lf_patch], checkout)
        for name, bom in restore.items():
            path = checkout / name
            logical = path.read_bytes()
            if b"\r" in logical or logical.startswith(b"\xef\xbb\xbf") != bom:
                raise RuntimeError("Unexpected EOL or BOM for " + name)
            path.write_bytes(logical.replace(b"\n", b"\r\n"))
            if path.read_bytes().replace(b"\r\n", b"\n") != logical:
                raise RuntimeError("CRLF restoration changed logical bytes in " + name)
        eol_evidence[patch.name] = {"canonical_sha256": sha(lf_patch), "restored_crlf": sorted(restore)}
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
    art = run_dir / "build"
    project = checkout / "tests/Reimagined.JobSim/Reimagined.JobSim.csproj"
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
    result = {"base": BASE, "patch_sha256": {p.name: sha(p) for p in patches},
              "eol": eol_evidence, "previous_base": previous["base"], "unchanged_base_inputs": inputs,
              "reference": "../06-scene-order/gold-results.json#measured",
              "scenarios": MODES, "measured": measured, "identical": measured == previous["measured"]}
    (run_dir / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if not result["identical"]:
        raise RuntimeError("Golden outputs differ; inspect results.json")


if __name__ == "__main__":
    main()
