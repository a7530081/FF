"""Replay an ARR layer patch stack and compare JobSim with the preceding verified layer."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ARR = HERE.parent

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
    parser.add_argument("--layer", default=HERE.name, help="ARR layer directory containing gold-stack.json")
    parser.add_argument("--check-stack", action="store_true", help="Validate stack and inputs without running JobSim")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9]{2}-[a-z0-9-]+", args.layer):
        parser.error("Invalid layer directory")
    layer = ARR / args.layer
    settings = json.loads((layer / "gold-stack.json").read_text(encoding="utf-8-sig"))
    base = settings["base"]
    stack = settings["stack"]
    if not re.fullmatch("[a-f0-9]{40}", base) or not isinstance(stack, list) or len(stack) < 2:
        parser.error("Expected a full Git commit and ordered stack")
    if not all(re.fullmatch(r"[0-9]{2}-[a-z0-9-]+", name) for name in stack):
        parser.error("Invalid layer in stack")
    if stack[-1] != layer.name or len(set(stack)) != len(stack):
        parser.error("Stack must end at the requested layer without duplicates")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,30}", args.label):
        parser.error("Use a short alphanumeric label")

    git = ["git", "-c", f"safe.directory={ROOT.as_posix()}"]
    previous = json.loads((ARR / stack[-2] / "gold-results.json").read_text(encoding="utf-8"))
    # Optional corrective patches are applied immediately before the indicated layer.
    before_layer = settings.get("before_layer", {})
    if not isinstance(before_layer, dict) or not set(before_layer).issubset(stack):
        parser.error("before_layer must refer to layers in stack")
    patches = []
    inherited = {}
    for name in stack:
        extras = before_layer.get(name, [])
        if not isinstance(extras, list):
            parser.error("Expected ordered list of corrective patch paths")
        for relative in extras:
            if not re.fullmatch(r"[a-z0-9-]+(?:/[a-z0-9-]+)+\.patch", relative):
                parser.error("Corrective patch must be a relative ARR patch path")
            path = (ARR / relative).resolve(strict=True)
            if not path.is_relative_to(ARR.resolve()):
                parser.error("Corrective patch path escapes arr-base")
            blob = f"{base}:{path.relative_to(ROOT).as_posix()}"
            committed = subprocess.run([*git, "show", blob], cwd=ROOT, stdout=subprocess.PIPE, check=True).stdout
            if committed != path.read_bytes().replace(b"\r\n", b"\n"):
                raise RuntimeError("Corrective patch differs from committed canonical bytes: " + relative)
            patches.append(path)
        patches.append(ARR / name / f"{name}.patch")
        if name == stack[-2]:
            inherited = {p.name: hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
                         for p in patches}
    if len({p.name for p in patches}) != len(patches):
        parser.error("Patch names must be unique within the stack")
    if not previous["identical"] or inherited != previous["patch_sha256"]:
        raise RuntimeError("The earlier patches or verified result differ")
    # Includes all transitive ProjectReferences of JobSim, scripts and asset inputs.
    inputs = ["src", "tests/Reimagined.JobSim", "data/jobs", ":(top,glob)*.props",
              ":(top,glob)*.targets", ":(top)global.json", ":(top)NuGet.Config"]
    run([*git, "diff", "--exit-code", previous["base"], base, "--", *inputs], ROOT)
    if args.check_stack:
        print(json.dumps([p.relative_to(ARR).as_posix() for p in patches]))
        return
    run_dir = layer / "gold-local" / args.label
    run_dir.mkdir(parents=True, exist_ok=False)
    checkout = run_dir / "src"
    run([*git, "clone", "--local", "--shared", "--no-checkout", ROOT, checkout], run_dir)
    clone_git = ["git", "-c", f"safe.directory={checkout.as_posix()}"]
    run([*clone_git, "config", "core.autocrlf", "false"], checkout)
    dirs = {"src", "tests/Reimagined.JobSim", "data/jobs"}
    for patch in patches:
        rows = run([*clone_git, "apply", "--numstat", patch], checkout).splitlines()
        dirs.update(Path(row.split("\t", 2)[2]).parent.as_posix() for row in rows)
    run([*clone_git, "sparse-checkout", "set", "--cone", *sorted(dirs)], checkout)
    run([*clone_git, "checkout", "--detach", base], checkout)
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
    result = {"base": base, "stack": [p.relative_to(ARR).as_posix() for p in patches], "patch_sha256": {name: row["canonical_sha256"] for name, row in eol_evidence.items()},
              "eol": eol_evidence, "previous_base": previous["base"], "unchanged_base_inputs": inputs,
              "reference": f"../{stack[-2]}/gold-results.json#measured",
              "scenarios": MODES, "measured": measured, "identical": measured == previous["measured"]}
    (run_dir / "results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if not result["identical"]:
        raise RuntimeError("Golden outputs differ; inspect results.json")


if __name__ == "__main__":
    main()
