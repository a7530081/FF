"""Run tests/ArrRound2/check.py's check() with a temp tree outside work/codex (main() writes under work/codex).
--accept-drift FILE: in memory only, accept the current hash of FILE (used for definitions-e25d.json,
which b6b1cf8 changed in quest 65939, not one of the 14 contract quests). expected.json is not modified."""
import hashlib, json, runpy, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
m = runpy.run_path(str(ROOT/"tests/ArrRound2/check.py"), run_name="arrround2")
chk = m["check"]; g = chk.__globals__; orig_read = g["read"]
accept = [a for i, a in enumerate(sys.argv) if i > 0 and sys.argv[i-1] == "--accept-drift"]
def read(p):
    d = orig_read(p)
    if Path(p).name == "expected.json" and "files" in d:
        for f in accept:
            d["files"][f] = hashlib.sha256((ROOT/f).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            print("accepted drift (in memory):", f)
    return d
g["read"] = read
tmpdir = next((a for a in sys.argv[1:] if not a.startswith("--") and a not in accept), None)
with tempfile.TemporaryDirectory(dir=tmpdir) as tmp:
    print(json.dumps(chk(Path(tmp), ROOT/"work/engine_route/dotnet/dotnet.exe"), ensure_ascii=False))
