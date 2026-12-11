"""Strictly apply 07d to the installed E25d catalog in an independent Codex checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
CODEX = HERE.parents[3]
TARGET = "data/original-client/quests/definitions-e25d.json"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, required=True)
    args = ap.parse_args()
    tree = args.root.resolve(strict=True)
    if not tree.is_relative_to(CODEX) or not (tree / ".git").is_dir():
        ap.error("Use an independent Git checkout inside work/codex")
    path = tree / TARGET
    before = path.read_bytes()
    source = json.loads(before)
    target = json.loads(before)
    ids = {65592,65612,65975,66103}
    changed = []
    for q in target["quests"]:
        if q["questId"] not in ids:
            continue
        candidates = {(65592,4,2000089):8, (65612,1,2001841):2, (65975,2,1000450):9, (66103,3,1003830):33}
        for step in q["steps"]:
            for it in step.get("interactions", []):
                key = q["questId"],step["seq"],it["actorId"]
                if key in candidates and (it.get("startsQuestBattle") or {}).get("questBattleId") == candidates[key]:
                    it["startsQuestBattle"] = None
                    changed.append(q["questId"])
    if sorted(changed) != sorted(ids):
        raise ValueError("Expected four unique E25d stale prompt bindings")
    patch = (HERE / "07d-e25d-prompts.patch").read_bytes().replace(b"\r\n",b"\n")
    # Apply to an in-memory Git index representation via a private temporary directory; do not touch the tree until verified.
    import tempfile
    with tempfile.TemporaryDirectory(dir=tree) as scratch:
        tmp=Path(scratch)
        f=tmp/TARGET
        f.parent.mkdir(parents=True)
        f.write_bytes(before.replace(b"\r\n",b"\n"))
        for flags in (["--check"],[]):
            subprocess.run(["git","-c","core.autocrlf=false","--git-dir="+str(tree/".git"),"--work-tree="+str(tmp),"apply",*flags,"-"],cwd=tmp,input=patch,check=True)
        logical=f.read_bytes()
    if b"\r" in logical or json.loads(logical)!=target or len(source["quests"])!=len(target["quests"]):
        raise ValueError("Patch unexpectedly changed an unrelated JSON field")
    crlf = b"\r\n" in before and before == before.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
    final = logical.replace(b"\n",b"\r\n") if crlf else logical
    temp = path.with_name(path.name + ".07d.tmp")
    with temp.open("xb") as fp:
        fp.write(final)
    temp.replace(path)
    print(json.dumps({"patch_sha256":sha(patch),"changed":changed,"crlf":crlf,"lf_sha256":sha(logical)}))


if __name__=="__main__":
    main()
