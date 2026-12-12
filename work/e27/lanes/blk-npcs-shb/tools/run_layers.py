"""blk-npcs-shb step 1: SceneBridge --full-markers for the plan layers of the unserved bgs, into a SCRATCH cache (never state/).
Usage: python -I -B -X utf8 run_layers.py <scratch_root> <union.json> [bg ...]
Reads one LGB per call through the installed client's index lookups (no archive scan). Records exit code and errors per layer."""
import sys, json, subprocess, os, concurrent.futures as cf
from pathlib import Path
ROOT = Path("D:/Download/remake")
DOTNET = ROOT / "work/engine_route/dotnet10/dotnet.exe"
BRIDGE = ROOT / "tools/scene_bridge/bin/Release/net10.0/SceneBridge.dll"
SQPACK = "D:/Download/FINAL FANTASY XIV TC/game/sqpack"
scratch = Path(sys.argv[1]); union = json.load(open(sys.argv[2], encoding="utf8"))
only = set(sys.argv[3:])
bgs = {}
for t, u in union.items():
    if u["dir"]:
        bgs.setdefault(u["dir"].split("/")[-1], u)
env = dict(os.environ, DOTNET_CLI_HOME=str(ROOT / "work/engine_route/dotnet-home"), DOTNET_NOLOGO="1")
jobs = []
for bg, u in sorted(bgs.items()):
    if only and bg not in only:
        continue
    for lf in ("planevent", "planmap", "planlive", "planner"):
        if not u["exists"].get(lf):
            continue
        out = scratch / "cache" / bg / "scene" / "layers" / (lf + ".json")
        jobs.append((bg, lf, f"{u['dir']}/level/{lf}.lgb", out))

def run(j):
    bg, lf, lgb, out = j
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([str(DOTNET), str(BRIDGE), SQPACK, lgb, str(out), "--full-markers"], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    rec = dict(bg=bg, layer=lf, lgb=lgb, exit=r.returncode)
    try:
        d = json.load(open(out, encoding="utf8")); rec.update(markers=len(d["markers"]), errors=len(d.get("errors") or []), layers=len(d.get("layers") or []))
    except Exception as e:
        rec.update(markers=None, err=str(e)[:200], stderr=(r.stderr or r.stdout)[-300:])
    return rec

with cf.ThreadPoolExecutor(4) as ex:
    res = list(ex.map(run, jobs))
json.dump(res, open(scratch / "layer-runs.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
print(len(res), "layer runs;", sum(1 for r in res if r["exit"] != 0 or r.get("markers") is None), "problems")
