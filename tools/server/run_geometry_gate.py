"""Known geometry-gate defects of the served packs, for the authority's `defects` lists and the bake side.

Runs `Reimagined.Geometry.Checks --real <state/conversion-cache/territories/<bg>/collision/gate-input.json>` (diagnostic mode:
prints PASS/FAIL lines, writes nothing) for every pack data/territories/served-index.json serves, one process at a time, and
records the FAIL lines. Also copies the exits-reached summary of the cached gate-report.json (read-only).
Output: data/territories/geometry-gate.json (read by TerritoryCatalog.Load).

Run: py -3 tools/server/run_geometry_gate.py <Reimagined.Geometry.Checks.dll> [bg ...]
The checks dll must be built outside the shared bin/obj (e.g. into a scratch directory).
"""
from __future__ import annotations

import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
CACHE = PROJECT / "state/conversion-cache/territories"
DOTNET = PROJECT / "work/engine_route/dotnet/dotnet.exe"
OUT = PROJECT / "data/territories/geometry-gate.json"


def classify(line: str) -> str:
    low = line.lower()
    if "wall" in low:
        return "walls"
    if "npc" in low or "enpc" in low:
        return "npc-floors"
    if "exit" in low:
        return "walk-to-exit"
    if "level" in low:
        return "level-points"
    return "other"


def exits_summary(bg: str):
    report = CACHE / bg / "collision/gate-report.json"
    if not report.exists():
        return None
    data = json.loads(report.read_text("utf-8"))
    final = next((v for v in data.get("variants", []) if v.get("name") == "final"), None)
    if not final:
        return None
    exits = final.get("exits", [])
    return {"exits": len(exits), "reachedStrict": final.get("exitsReachedStrict"),
            "unreached": [e.get("id") or e.get("instanceId") for e in exits if not e.get("reached", e.get("reachedStrict", True))]}


def main() -> int:
    dll = Path(sys.argv[1])
    only = set(sys.argv[2:])
    index = json.loads((PROJECT / "data/territories/served-index.json").read_text("utf-8"))["territories"]
    previous = json.loads(OUT.read_text("utf-8"))["packs"] if OUT.exists() else {}
    env = dict(os.environ, DOTNET_ADD_GLOBAL_TOOLS_TO_PATH="false", DOTNET_CLI_HOME=str(PROJECT / "work/engine_route/dotnet-home"), DOTNET_NOLOGO="1")
    packs = dict(previous)
    for bg, entry in index.items():
        if not entry.get("served") or (only and bg not in only):
            continue
        gate = CACHE / bg / "collision/gate-input.json"
        if not gate.exists():
            packs[bg] = {"ran": False, "reason": "gate-input.json missing", "failures": []}
            continue
        start = time.time()
        run = subprocess.run([str(DOTNET), str(dll), "--real", str(gate)], cwd=PROJECT, env=env, capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=1800)
        lines = run.stdout.splitlines()
        fails = [l for l in lines if l.startswith("FAIL")]
        passes = [l for l in lines if l.startswith("PASS")]
        packs[bg] = {"ran": True, "exitCode": run.returncode, "seconds": round(time.time() - start, 1), "passed": len(passes),
                     "failures": [{"kind": classify(l), "line": l[5:].strip()} for l in fails],
                     "gateReportExits": exits_summary(bg)}
        print(f"{bg}: {len(passes)} pass, {len(fails)} fail ({packs[bg]['seconds']} s)", flush=True)
        for l in fails:
            print("   ", l, flush=True)
    doc = {"schema": 1, "generated": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
           "generatedBy": "tools/server/run_geometry_gate.py (Reimagined.Geometry.Checks --real per served pack; writes nothing in the cache)",
           "description": "FAIL lines of the real-data geometry checks per served pack. The authority lists them as known defects "
                          "(state.territory.defects / state.world.defects); they do not hold a pack back.",
           "packs": dict(sorted(packs.items()))}
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
