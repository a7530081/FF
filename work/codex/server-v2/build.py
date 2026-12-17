"""Build and verify a versioned offline host. Never starts the network listener."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/suite"))
import run

HOST = "Reimagined.OriginalFront"
BASE = ROOT / "work/e27/suite"
CACHE = ROOT / "work/engine_route/nuget"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def release_id(hashes):
    return "v2-" + hashlib.sha256(json.dumps(hashes, sort_keys=True).encode()).hexdigest()[:16]


def release_path(release):
    if not re.fullmatch(r"v2-[0-9a-f]{16}", release):
        raise SystemExit("Invalid release ID")
    server = ROOT.parent / "server"
    if ROOT.name.lower() != "codex" or not server.is_dir() or server.resolve() != server:
        raise SystemExit("Expected codex beside an existing local server directory")
    target = server / "releases" / release
    if target.resolve() != target:
        raise SystemExit("Unsafe release path")
    return target


def verify_package(target):
    names = {"Reimagined." + m + ".dll" for m in run.SERVER_MODULES if m != "Domain"}
    names.update((HOST + ".deps.json", HOST + ".runtimeconfig.json"))
    if not target.is_dir() or {p.name for p in target.iterdir()} != names | {"manifest.json"}:
        raise SystemExit("Missing or unexpected release contents")
    for p in target.iterdir():
        if p.resolve() != p or not p.is_file():
            raise SystemExit("Unexpected package entry " + p.name)
    manifest = json.loads((target / "manifest.json").read_text(encoding="utf-8"))
    hashes = {name: sha(target / name) for name in sorted(names)}
    if release_id(hashes) != target.name or manifest.get("release") != target.name or manifest.get("sha256") != hashes:
        raise SystemExit("Release ID or file digest mismatch")
    check = re.fullmatch(r"SELFTEST ([0-9]+)/([0-9]+)", manifest.get("selftest", ""))
    if not check or check[1] != check[2] or int(check[1]) < 384 or manifest.get("runtime") != "dotnet8 + aspnetcore8":
        raise SystemExit("Incomplete release metadata")
    print("Verified package", target.name, len(names), "files, recorded", check[0])


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--verify", metavar="RELEASE", help="check an installed package without executing it")
    modes.add_argument("--publish", action="store_true", help="copy a verified release to sibling server/releases")
    args = parser.parse_args()
    if args.verify is not None:
        verify_package(release_path(args.verify))
        return
    env = run.base_env()
    env.update(NuGetAudit="false", RestoreSources=str(CACHE), DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE="true",
               OF_PARALLEL_WALK_GRAPH="1")
    BASE.mkdir(parents=True, exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="v2-", dir=BASE))
    print("Output", output, flush=True)
    def call(name, *cmd):
        log = output / (name + ".log")
        with log.open("wb") as stream:
            result = subprocess.run(cmd, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT,
                                    stdin=subprocess.DEVNULL)
        text = log.read_text(encoding="utf-8-sig", errors="replace")
        if result.returncode:
            raise SystemExit(f"{name} failed ({result.returncode}), see {log}")
        print(name, text.strip().splitlines()[-1], flush=True)
        return text

    def build(name, project, *extra):
        call(name, run.DOTNET, "build", project, "-c", "Release", "--artifacts-path", output,
             "--source", CACHE, "--disable-build-servers", "-p:UseSharedCompilation=false",
             "-p:NuGetAudit=false", "-v:q", "-p:PathMap=" + str(output) + "=" + str(BASE / "v2-host"), *extra)

    build("bench-build", Path(__file__).parent / "bench/Bench.csproj")
    bench = call("benchmark", run.DOTNET, output / "bin/Bench/release/Bench.dll")
    if "PASS byte equality" not in bench:
        raise SystemExit("Missing byte equality check")
    build("build", ROOT / "src" / HOST / (HOST + ".csproj"), "-p:ServerV2=true")
    modules = [run.bin_dll("Reimagined." + m, str(output)) for m in run.SERVER_MODULES if m != "Domain"]
    _, errors = run.server_inventory(modules)
    if errors:
        raise SystemExit(str(errors))
    source = Path(modules[0]).parent
    names = [Path(p).name for p in modules] + [HOST + ".deps.json", HOST + ".runtimeconfig.json"]
    package = output / "package"
    package.mkdir()
    for name in names:
        shutil.copyfile(source / name, package / name)
    hashes = {name: sha(package / name) for name in names}
    release = release_id(hashes)
    check = call("selftest", run.DOTNET, package / (HOST + ".dll"), "--project-root", ROOT, "--self-test")
    passed = re.search(r"^SELFTEST (\d+)/(\d+)\s*$", check, re.M)
    if not passed or passed[1] != passed[2] or int(passed[1]) < 384:
        raise SystemExit("Incomplete host selftest")
    manifest = dict(release=release, sha256=hashes, selftest=passed[0].strip(), runtime="dotnet8 + aspnetcore8")
    (package / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    if any(sha(package / name) != digest for name, digest in hashes.items()):
        raise SystemExit("Package changed during verification")
    if args.publish:
        target = release_path(release)
        server = target.parent.parent
        if not target.exists():
            staging = Path(tempfile.mkdtemp(prefix=".pending-", dir=server))
            for name in [*names, "manifest.json"]:
                shutil.copyfile(package / name, staging / name)
                if sha(package / name) != sha(staging / name):
                    raise SystemExit("Staging mismatch " + name)
            target.parent.mkdir(exist_ok=True)
            staging.rename(target)
        verify_package(target)
        for name in [*names, "manifest.json"]:
            if sha(package / name) != sha(target / name):
                raise SystemExit("Release mismatch " + name)
        print("Verified release", target)


if __name__ == "__main__":
    main()
