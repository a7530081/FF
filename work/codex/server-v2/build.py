"""Build and verify a versioned offline host. Never starts the network listener."""
import argparse
import ast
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


# External runtime inputs, never copied into releases. Keep this profile immutable:
# a different set needs a new profile. Do not derive paths from a manifest or glob.
PROFILE = "arr-duty-v1"
ZONES = (1036, 1037, 1038, 1039, 1040, 1041, 1042, 1043, 1044, 1045, 1046, 1047, 1048)
DUTY_FILES = tuple(sorted("data/original-client/" + name for name in (
    "monster-hp-v3.json",
    "monster-skills.json",
    *(f"duties/cfc-{cfc}.json" for cfc in (1, 2, 3, 4, 6, 8, 11, 15, 16, 56, 57, 58, 830)),
    "encounters/e28-arr-d1/cfc2-tam-tara.json",
    "encounters/e28-arr-d1/cfc3-copperbell.json",
    "encounters/e28-arr-d2/enc-1.json",
    "encounters/e28-arr-d2/enc-6.json",
    "encounters/e28-arr-d3/cfc-11.json",
    "encounters/e28-arr-d3/cfc-58.json",
    "encounters/e28-arr-d4/15.json",
    "encounters/e28-arr-d4/16.json",
    "spawns/encounters/1036.hp.json",
    "spawns/encounters/duty-hp-reference.json",
    "spawns/encounters/duty-hp-cohorts.json",
    "spawns/encounters/duty-cast-rules.json",
    *(f"spawns/encounters/{zone}.json" for zone in ZONES),
)))


def duty_hashes(root):
    hashes = {}
    for name in DUTY_FILES:
        path = root / name
        try:
            if path.resolve(strict=True) != path or not path.is_file() or not path.stat().st_size:
                raise SystemExit("Empty or redirected duty dependency: " + name)
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            hashes[name] = digest.hexdigest()
        except (OSError, RuntimeError) as error:
            raise SystemExit("Missing or unreadable duty dependency: " + name) from error
    # Per-placement HP shadows the reference model. Do not accept a new
    # override in an existing profile, even if every pinned file still matches.
    for zone in ZONES:
        sidecar = f"data/original-client/spawns/encounters/{zone}.hp.json"
        if sidecar not in hashes and (root / sidecar).exists():
            raise SystemExit("Unexpected duty HP override: " + sidecar)
    return hashes


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def msq_preflight(root):
    """Check the optional batch's three source pins without importing either Python source."""
    path = root / "data/original-client/quests/msq-batch"
    try:
        if path.resolve() != path:
            raise SystemExit("Redirected MSQ batch directory")
        try:
            path.lstat()
        except FileNotFoundError:
            return  # A core checkout can omit the entire batch.
        path = path / "index.json"
        if path.resolve(strict=True) != path or not path.is_file() or not 0 < path.stat().st_size <= 4096:
            raise SystemExit("Invalid MSQ batch index.json")
        # Match MsqBatchCatalog.Verified and msq_runtime._source on Windows checkouts.
        digest = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        for name, key in (
            ("src/Reimagined.Runs/MsqBatchCatalog.cs", "IndexHash"),
            ("work/original-client-run/msq_runtime.py", "INDEX_SHA256"),
            ("work/codex/integration/dependencies/verify.py", "MSQ_CURRENT_INDEX"),
        ):
            path = root / name
            if path.resolve(strict=True) != path or not path.is_file():
                raise SystemExit("Invalid MSQ pin source: " + name)
            source = path.read_text(encoding="utf-8-sig")
            if path.suffix == ".cs":
                pins = re.findall(r'^\s*public\s+const\s+string\s+IndexHash\s*=\s*"([^"]*)"\s*;', source, re.M)
            else:
                pins = [node.value.value if isinstance(node.value, ast.Constant) else None
                        for node in ast.parse(source, filename=name).body if isinstance(node, ast.Assign)
                        for target in node.targets if isinstance(target, ast.Name) and target.id == key]
            if pins != [digest]:
                raise SystemExit(f"MSQ index.json mismatch: {name} {key} must match SHA-256 {digest}")
    except (OSError, RuntimeError, UnicodeError, SyntaxError) as error:
        raise SystemExit(f"Missing or unreadable MSQ input: {path.relative_to(root)}") from error


def release_id(hashes, duty=None):
    # The exact old digest remains valid only for packages without a data profile.
    if duty is not None:
        hashes = {"profile": PROFILE, "sha256": hashes, "externalSha256": duty}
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


def manifest_object(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise SystemExit("Duplicate manifest key")
    return record


def verify_package(target, root=ROOT):
    names = {"Reimagined." + m + ".dll" for m in run.SERVER_MODULES if m != "Domain"}
    names.update((HOST + ".deps.json", HOST + ".runtimeconfig.json"))
    if target.resolve() != target or not target.is_dir() or {p.name for p in target.iterdir()} != names | {"manifest.json"}:
        raise SystemExit("Missing or unexpected release contents")
    for p in target.iterdir():
        if p.resolve() != p or not p.is_file():
            raise SystemExit("Unexpected package entry " + p.name)
    try:
        manifest = json.loads((target / "manifest.json").read_text(encoding="utf-8"), object_pairs_hook=manifest_object)
    except (ValueError, OSError) as error:
        raise SystemExit("Unreadable manifest") from error
    fields = {"release", "sha256", "selftest", "runtime"}
    if not isinstance(manifest, dict) or set(manifest) not in (fields, fields | {"profile", "externalSha256"}):
        raise SystemExit("Unexpected release metadata")
    external = None
    if "profile" in manifest:
        external = manifest["externalSha256"]
        if manifest["profile"] != PROFILE or not isinstance(external, dict) or set(external) != set(DUTY_FILES):
            raise SystemExit("Incomplete or unexpected duty data profile")
    hashes = {name: sha(target / name) for name in sorted(names)}
    if release_id(hashes, external) != target.name or manifest.get("release") != target.name or manifest.get("sha256") != hashes:
        raise SystemExit("Release ID or file digest mismatch")
    if external is not None:
        for name, digest in duty_hashes(root).items():
            if external[name] != digest:
                raise SystemExit("External duty dataset mismatch: " + name)
        print("Verified external profile", PROFILE, len(external), "files")
    else:
        print("Legacy host only: no external dataset pinned")
    if not isinstance(manifest["selftest"], str):
        raise SystemExit("Invalid selftest metadata")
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
    msq_preflight(ROOT)
    external = duty_hashes(ROOT)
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
    build("build", ROOT / "src" / HOST / (HOST + ".csproj"))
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
    release = release_id(hashes, external)
    check = call("selftest", run.DOTNET, package / (HOST + ".dll"), "--project-root", ROOT, "--self-test")
    passed = re.search(r"^SELFTEST (\d+)/(\d+)\s*$", check, re.M)
    if not passed or passed[1] != passed[2] or int(passed[1]) < 384:
        raise SystemExit("Incomplete host selftest")
    manifest = dict(release=release, sha256=hashes, selftest=passed[0].strip(), runtime="dotnet8 + aspnetcore8",
                    profile=PROFILE, externalSha256=external)
    (package / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    if any(sha(package / name) != digest for name, digest in hashes.items()):
        raise SystemExit("Package changed during verification")
    if duty_hashes(ROOT) != external:
        raise SystemExit("External duty dataset changed during build or selftest")
    if args.publish:
        target = release_path(release)
        server = target.parent.parent
        if not target.exists():
            staging = Path(tempfile.mkdtemp(prefix=".pending-", dir=server))
            for name in [*names, "manifest.json"]:
                shutil.copyfile(package / name, staging / name)
                if sha(package / name) != sha(staging / name):
                    raise SystemExit("Staging mismatch " + name)
            if duty_hashes(ROOT) != external:
                raise SystemExit("External duty dataset changed during staging")
            target.parent.mkdir(exist_ok=True)
            staging.rename(target)
        verify_package(target)
        for name in [*names, "manifest.json"]:
            if sha(package / name) != sha(target / name):
                raise SystemExit("Release mismatch " + name)
        print("Verified release", target)


if __name__ == "__main__":
    main()
