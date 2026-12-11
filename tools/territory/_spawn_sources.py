"""Placement references for build_spawns.py.

Only small per-territory data files are downloaded into work/spawn_refs/, never executables.
The Sapphire dataset is the one this project already pinned for Toto-Rak (docs/asset-formats.md),
Bard 35 (tools/job_audit/source-data/bard35-spawns.json) and job trials (build_job_trials.py).
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REFS = ROOT / "work/spawn_refs"

SAPPHIRE_COMMIT = "620aed104d06943b229c1dd2d18e60fd5088d76d"
SAPPHIRE_RAW = f"https://raw.githubusercontent.com/SapphireServer/Sapphire/{SAPPHIRE_COMMIT}"
SAPPHIRE_DIR = REFS / f"sapphire-{SAPPHIRE_COMMIT[:7]}"
SAPPHIRE_INFO = {
    "name": "Sapphire server emulator, data/bnpcs/<bg-name>/<bg-name>.json",
    "repository": "https://github.com/SapphireServer/Sapphire",
    "commit": SAPPHIRE_COMMIT,
    "commitDate": "2026-11-26T22:23:15Z",
    "licence": "AGPL-3.0 (LICENSE.md at the same commit, saved beside the data)",
    "declaredClientVersion": "README at this commit: 'This branch currently targets FFXIV 3.3' (Game 2016.07.05.0000.0001). The installed TC client is 7.3.",
    "captureMethod": "Not documented in the repository; the layer/group names and ids match the TC client's planmap/planevent LGB layers (checked per run).",
    "semanticsSource": {
        "SenseType enum": f"https://github.com/SapphireServer/Sapphire/blob/{SAPPHIRE_COMMIT}/src/common/Common.h#L2021",
        "ActiveType==1 passive": f"https://github.com/SapphireServer/Sapphire/blob/{SAPPHIRE_COMMIT}/src/world/Actor/BNpc.cpp#L884",
        "aggressionMode = ActiveType": f"https://github.com/SapphireServer/Sapphire/blob/{SAPPHIRE_COMMIT}/src/world/Actor/BNpc.cpp#L84",
        "sense range / level difference / 75 degree vision cone": f"https://github.com/SapphireServer/Sapphire/blob/{SAPPHIRE_COMMIT}/src/world/Actor/BNpc.cpp#L878-L1060",
        "WanderingRange 0 => immobile": f"https://github.com/SapphireServer/Sapphire/blob/{SAPPHIRE_COMMIT}/src/world/Actor/BNpc.cpp#L124",
    },
}
SENSE = {0: "none", 1: "vision", 2: "hearing", 3: "presence", 4: "vitality", 5: "magic", 6: "ability",
         7: "weaponskill", 8: "poison"}


def _fetch(url: str, target: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "generic-data-client"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read()
    if len(data) > 8 * 1024 * 1024:
        raise ValueError(f"refusing unexpectedly large reference file {url}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)


def sapphire(bg_name: str, allow_download: bool) -> tuple[dict | None, dict]:
    """Return (data, provenance). Downloads <bg>.json and LICENSE.md once, then reuses the local copy."""
    target = SAPPHIRE_DIR / f"{bg_name}.json"
    licence = SAPPHIRE_DIR / "LICENSE.md"
    url = f"{SAPPHIRE_RAW}/data/bnpcs/{bg_name}/{bg_name}.json"
    retrieved = SAPPHIRE_DIR / "retrieved.json"
    log = json.loads(retrieved.read_text("utf-8")) if retrieved.exists() else {}
    if not target.exists() and allow_download:
        try:
            _fetch(url, target)
            log[target.name] = {"url": url, "retrieved": date.today().isoformat()}
        except Exception as error:  # absent dataset for this territory is a recorded gap
            return None, {**SAPPHIRE_INFO, "url": url, "status": f"unavailable: {error}"}
        if not licence.exists():
            _fetch(f"{SAPPHIRE_RAW}/LICENSE.md", licence)
            log["LICENSE.md"] = {"url": f"{SAPPHIRE_RAW}/LICENSE.md", "retrieved": date.today().isoformat()}
        retrieved.write_text(json.dumps(log, indent=1), "utf-8")
    if not target.exists():
        return None, {**SAPPHIRE_INFO, "url": url, "status": "not downloaded"}
    raw = target.read_bytes()
    prov = {**SAPPHIRE_INFO, "url": url, "localCopy": str(target.relative_to(ROOT)).replace("\\", "/"),
            "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
            "retrieved": log.get(target.name, {}).get("retrieved", "unknown (no retrieval log entry)"),
            "licenceCopy": str(licence.relative_to(ROOT)).replace("\\", "/") if licence.exists() else None,
            "licenceSha256": hashlib.sha256(licence.read_bytes()).hexdigest() if licence.exists() else None,
            "status": "available"}
    return json.loads(raw.decode("utf-8")), prov
