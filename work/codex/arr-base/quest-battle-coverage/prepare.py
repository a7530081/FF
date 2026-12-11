"""Prepare a private B2 worktree from the published 07d stack; keeps shared main read-only."""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import shutil

HERE = Path(__file__).resolve().parent
ARR = HERE.parent
ROOT = HERE.parents[3]
ENTRY = ARR / "07-quest-battle/entry-supplement"
spec = importlib.util.spec_from_file_location("arr_stack", ENTRY / "prepare.py")
replay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(replay)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("--base", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+",args.label) or not re.fullmatch("[0-9a-f]{7,40}",args.base):
        parser.error("Expected simple label and Git commit")
    base=replay.git(ROOT,"rev-parse",f"{args.base}^{{commit}}").decode().strip()
    delta=replay.git(ROOT,"diff","--name-only","c3050c6",base).decode().splitlines()
    if any(not f.startswith("work/codex/") for f in delta):
        raise ValueError("Re-review non-Codex source delta")
    tree=HERE/("verify-"+args.label)
    if tree.exists():
        raise ValueError("Use a fresh clone label")
    replay.git(ROOT,"clone","--local","--shared","--no-checkout","--no-tags",ROOT,tree)
    replay.git(tree,"config","core.autocrlf","true")
    stack=[ARR/rel for rel in replay.STACK]+[ENTRY/"07c-entry-supplement.patch",ENTRY/"catalog-sync/07d-e25d-prompts.patch"]
    targets={p:replay.paths(p) for p in stack}
    sparse={"/"+name for names in targets.values() for name in names}
    sparse.update(["/data/","/src/","/config/","/tests/","/docs/MASTER-SPEC-V3.1.md","/work/e25d/tools/",
                   "/work/original-client-run/","/work/e15/premerge-scenes/"])
    replay.git(tree,"sparse-checkout","set","--no-cone","--stdin",stdin=("\n".join(sorted(sparse))+"\n").encode())
    replay.git(tree,"checkout","--detach",base)
    for p in stack:
        replay.apply(tree,p,targets[p])
        replay.git(tree,"add","--",*targets[p])
    for rel in replay.FIXTURES:
        dest=tree/rel
        dest.parent.mkdir(parents=True,exist_ok=True)
        if not dest.exists():shutil.copyfile(ROOT/rel,dest)
    (tree/"b2-base.json").write_text(json.dumps({"base":base,"stack":[p.relative_to(ARR).as_posix() for p in stack]},indent=2)+"\n",encoding="utf8")
    print(base,len(stack))


if __name__ == "__main__":
    main()
