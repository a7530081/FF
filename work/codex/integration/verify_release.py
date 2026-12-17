"""Match an installed offline release to *all* host scenarios, not just the build number.

Inputs are identifiers only. This audit never opens character data, executes a
candidate, contacts a service, or follows paths embedded in a report.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify_host as host
from dependencies import verify as inputs

spec = importlib.util.spec_from_file_location("server_release", HERE.parent / "server-v2/build.py")
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


class Invalid(ValueError):
    pass


def require(ok, field):
    if not ok:
        raise Invalid(field)


def directory(parent, label, pattern):
    require(isinstance(label, str) and re.fullmatch(pattern, label), "invalid local result identifier")
    path = parent / label
    require(path.resolve(strict=True) == path and path.is_dir(), "redirected or missing result")
    return path


def read(path, limit):
    require(path.resolve(strict=True) == path and path.is_file() and not path.is_symlink(),
            "redirected or missing file")
    require(0 < path.stat().st_size <= limit, "invalid file size")
    with path.open("rb") as f:
        data = f.read(limit+1)
    require(0 < len(data) <= limit, "unexpected size change")
    return data


def document(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=package.manifest_object,
                      parse_constant=lambda value: require(False, "invalid number"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate_scenarios(report, modules):
    require(isinstance(report, dict) and set(report) == {"modules", "scenarios"}, "host report structure")
    require(modules and report["modules"] == modules, "host module digest mismatch")
    rows = report["scenarios"]
    require(isinstance(rows, list) and len(rows) == len(host.NAMES), "incomplete scenario list")
    require(all(isinstance(row, dict) for row in rows), "malformed scenario")
    by_name = {row["name"]: row for row in rows}
    require(len(by_name) == len(rows) and set(by_name) == set(host.NAMES), "invalid or repeated scenario")
    for name, row in by_name.items():
        require(row.get("errors") == [] and not host.validate(name, row), "failed scenario " + name)
    return by_name


def inspect_release(release, stage, results, expected, profile, revision):
    require(re.fullmatch(r"[0-9a-f]{64}", expected), "invalid input fingerprint")
    require(re.fullmatch(r"(?:[0-9a-f]{8}|[0-9a-f]{40})", revision), "invalid source label")
    installed = package.release_path(release)
    package.verify_package(installed)
    built = directory(host.SUITE, stage, r"v2-[a-z0-9_]{8}") / "package"
    logs = directory(host.SUITE / "results", results, r"services-[a-z0-9_]{8}")
    manifest = read(installed / "manifest.json", 128*1024)
    require(read(built / "manifest.json", 128*1024) == manifest, "release and tested manifests differ")
    doc = document(manifest)
    hashes = doc["sha256"]
    require(built.resolve(strict=True) == built and {p.name for p in built.iterdir()} == set(hashes) | {"manifest.json"},
            "unexpected staged contents")
    for filename, sha in hashes.items():
        require(digest(read(built / filename, 64*1024*1024)) == sha, "staged file changed")
    modules = {k: v for k, v in hashes.items() if k.endswith(".dll")}
    raw = read(logs / "checks.json", 64*1024*1024)
    scenarios = validate_scenarios(document(raw), modules)
    for name, row in scenarios.items():
        records = [line[15:] for line in read(logs / (name + ".log"), 8*1024*1024).splitlines()
                   if line.startswith(b"SERVICE_REPORT ")]
        require(len(records) == 1 and document(records[0]) == {k: v for k, v in row.items()
                if k not in {"name", "errors"}}, "source report mismatch " + name)
    index = inputs.snapshot(release, profile)
    require(inputs.token(index) == expected, "external inputs changed")
    # Verify again after hashing dependencies. Never accept a mixture of two package revisions.
    package.verify_package(installed)
    require(read(installed / "manifest.json", 128*1024) == manifest, "release changed during audit")
    combined = scenarios["combined"]
    return {
        "schema": "offline-release-v1",
        "sourceLabel": revision,
        "release": release,
        "verifiedFiles": len(hashes),
        "verifiedModules": len(modules),
        "releaseManifestSha256": digest(manifest),
        "dutyProfile": doc["profile"],
        "dutyInputs": len(doc["externalSha256"]),
        "externalProfile": profile,
        "externalSha256": expected,
        "externalFiles": len(index["files"]),
        "externalBytes": sum(v["bytes"] for v in index["files"].values()),
        "expectedAbsent": len(index["absent"]),
        "selftest": doc["selftest"],
        "scenarioCount": len(scenarios),
        "scenarioReportSha256": digest(raw),
        "combinedPreflight": {k: combined[k] for k in ("chapterRegistered", "difficultyRows", "expansionRows")},
        "routeProfiles": {
            k: {
                "chapters": v["chapterRegistered"], "questDefinitions": v["attached"]["questDefinitions"],
                "dutyDefinitions": v["attached"]["dutyDefinitions"], "contest": v["contest"],
                "actorTrials": len(v["requested"])
            } for k, v in scenarios.items() if k in host.MIGRATED
        },
        "verifiedClientSession": False,
        "activatedByAudit": False,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--release", required=True)
    ap.add_argument("--stage", required=True, help="versioned suite build ID")
    ap.add_argument("--results", required=True, help="isolated services result ID")
    ap.add_argument("--expect", required=True, help="expected external data digest for this release")
    ap.add_argument("--profile", choices=inputs.PROFILES, default=inputs.PROFILE)
    ap.add_argument("--source-label", required=True, help="user-supplied commit label, not a content proof")
    ap.add_argument("--compare", action="store_true", help="match the reviewed verification.json")
    opts = ap.parse_args()
    try:
        summary = inspect_release(opts.release, opts.stage, opts.results, opts.expect, opts.profile, opts.source_label)
        if opts.compare:
            require(document(read(HERE / "verification.json", 64*1024)) == summary, "summary changed")
        print(json.dumps(summary, sort_keys=True, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError, AttributeError, inputs.CheckError) as exc:
        print("Candidate audit refused:", str(exc) if isinstance(exc, Invalid) else type(exc).__name__, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
