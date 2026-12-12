"""Apply Codex round2-fixes delivery (combined.json order) with plain git apply. Skips failures, logs result."""
import subprocess, json, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
D = json.loads((ROOT/"work/codex/arr-base/round2-fixes/combined.json").read_text(encoding="utf-8"))
PROT = ["data/original-client/duties/index.json","data/original-client/spawns/encounters/1040.json",
 "data/original-client/spawns/encounters/1041.json","data/original-client/quests/definitions-e25d.json",
 "data/original-client/quests/playable.json"]
def sha(p): return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def git(*a, stdin=None): return subprocess.run(["git","-C",str(ROOT),*a],input=stdin,capture_output=True)
before={p:sha(p) for p in PROT}; log=[]; added=[]
for e in D["patches"]:
    f=ROOT/"work/codex"/e["path"]; raw=f.read_bytes(); canon=raw.replace(b"\r\n",b"\n")
    ok = e["sha256"] in (hashlib.sha256(raw).hexdigest(), hashlib.sha256(canon).hexdigest())
    files=[l.split("\t",2)[2] for l in git("apply","--numstat","-",stdin=canon).stdout.decode().splitlines()]
    if not ok: log.append({"patch":e["path"],"status":"SKIP sha mismatch"}); print("SKIP sha",e["path"]); continue
    chk=git("-c","core.autocrlf=false","apply","--check","-",stdin=canon)
    if chk.returncode: log.append({"patch":e["path"],"status":"SKIP check","err":chk.stderr.decode("utf-8","replace")}); print("SKIP",e["path"],chk.stderr.decode()); continue
    ap=git("-c","core.autocrlf=false","apply","-",stdin=canon); assert ap.returncode==0, ap.stderr
    log.append({"patch":e["path"],"status":"OK","files":files}); added+=files; print("OK",e["path"],len(files))
after={p:sha(p) for p in PROT}
res={"log":log,"protected_unchanged":before==after,"before":before,"after":after,"added":added}
(ROOT/"work/e27/codex-round2-apply-log.json").write_text(json.dumps(res,indent=1,ensure_ascii=False),encoding="utf-8")
print("protected unchanged:",before==after,"files",len(added))
