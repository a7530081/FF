"""Apply Codex arr-base layers to the main tree in order (CRLF-safe, same method as Codex prepare.py). Stops at first failure."""
import subprocess, sys, json, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ARR = ROOT / "work/codex/arr-base"
STACK = ["05-attune-align/05-attune-align.patch","06-scene-order/06-scene-order.patch","07-quest-battle/07-quest-battle.patch",
 "08-eobj/08-eobj.patch","07-quest-battle/catalog-sync/07b-catalog-sync.patch","09-event-enemy/09-event-enemy.patch",
 "10-kill-binding/10-kill-binding.patch","10-kill-binding/placement-sync/10b-placement-sync.patch","11-instance-duty/11-instance-duty.patch",
 "10-kill-binding/legacy-name-sync/10c-legacy-names.patch","07-quest-battle/entry-supplement/07c-entry-supplement.patch",
 "07-quest-battle/entry-supplement/catalog-sync/07d-e25d-prompts.patch","quest-battle-coverage/07e-battle-results.patch",
 "15-duty-coverage/15-duty-coverage.patch","quest-objects/16-eobj-placement.patch"]
def git(*a, stdin=None):
    return subprocess.run(["git","-C",str(ROOT),*a],input=stdin,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
start = int(sys.argv[1]) if len(sys.argv)>1 else 0
log=[]
for i,rel in enumerate(STACK):
    if i<start: continue
    patch=ARR/rel; canon=patch.read_bytes().replace(b"\r\n",b"\n")
    files=[l.split("\t",2)[2] for l in git("apply","--numstat",str(patch)).stdout.decode().splitlines()]
    saved={}
    for f in files:
        p=ROOT/f
        if p.is_file():
            raw=p.read_bytes(); lf=raw.replace(b"\r\n",b"\n")
            if b"\r\n" in raw and raw==lf.replace(b"\n",b"\r\n"):
                saved[f]=raw; p.write_bytes(lf)
    chk=git("-c","core.autocrlf=false","apply","--check","-",stdin=canon)
    if chk.returncode:
        for f,raw in saved.items(): (ROOT/f).write_bytes(raw)
        print(f"FAIL {i} {rel}\n{chk.stderr.decode('utf-8','replace')}"); break
    ap=git("-c","core.autocrlf=false","apply","-",stdin=canon)
    assert ap.returncode==0, ap.stderr
    for f in saved:
        p=ROOT/f; lf=p.read_bytes(); assert b"\r" not in lf, f; p.write_bytes(lf.replace(b"\n",b"\r\n"))
    log.append({"i":i,"patch":rel,"sha256":hashlib.sha256(canon).hexdigest(),"files":files,"crlf":sorted(saved)})
    print(f"OK {i} {rel} files={len(files)}")
(ROOT/"work/e26/apply-stack-log.json").write_text(json.dumps(log,indent=1),encoding="utf-8")
