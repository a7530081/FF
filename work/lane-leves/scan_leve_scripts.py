"""Digest of the decoded client leve scripts (read-only: D:/Download/nj4h96/scripts_readable/game_script/leve/*.txt, produced earlier by the nj4h96 lua pipeline from the installed client's game_script/leve/*.luab).
For each script: the functions it defines and which director variable bytes (GetUI8xx) / native calls it uses.  python -I -B scan_leve_scripts.py -> out/leve-scripts.json"""
import re, json, sys
from pathlib import Path
D = Path("D:/Download/nj4h96/scripts_readable/game_script/leve")
HERE = Path(__file__).resolve().parent
out = {}
for f in sorted(D.glob("*.txt")):
    t = f.read_text("utf-8")
    funcs = {}
    cur = None
    for line in t.splitlines():
        m = re.match(r"function (\S+)\(", line)
        if m:
            cur = m.group(1); funcs[cur] = {"ui8": [], "calls": [], "levels": 0}; continue
        if cur:
            funcs[cur]["ui8"] += re.findall(r"Get(UI8[A-Z]{1,2}|I8[A-Z]|UI8[A-Z]|UI[0-9A-Z]+)\(", line)
            funcs[cur]["calls"] += re.findall(r":([A-Z][A-Za-z0-9]+)\(", line)
    for k, v in funcs.items():
        v["ui8"] = sorted(set(v["ui8"])); v["calls"] = sorted(set(v["calls"]))
    consts = re.findall(r"^\s+\w+\.([A-Z_0-9]+) = (\d+)", t, re.M)
    out[f.stem] = {"bytes": len(t), "functions": {k: v for k, v in funcs.items() if k.startswith(("get", "On", "select", "trade", "explain", "check"))}, "constants": dict(consts)}
json.dump({"source": "nj4h96/scripts_readable/game_script/leve (static decode of installed client Lua; nothing executed)", "scripts": out}, open(HERE / "out/leve-scripts.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in out.items():
    print(k, {f: (x["ui8"], [c for c in x["calls"] if c not in ("Wait",)][:8]) for f, x in v["functions"].items() if x["ui8"] or x["calls"]})
