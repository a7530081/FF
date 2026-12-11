"""Build a private, layered checkout. A clean worktree is required and every label is single-use."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
ARR = HERE.parents[1]
ROOT = HERE.parents[4]
LAYER = HERE / "07c-entry-supplement.patch"
STACK = [
    "05-attune-align/05-attune-align.patch", "06-scene-order/06-scene-order.patch",
    "07-quest-battle/07-quest-battle.patch", "08-eobj/08-eobj.patch",
    "07-quest-battle/catalog-sync/07b-catalog-sync.patch", "09-event-enemy/09-event-enemy.patch",
    "10-kill-binding/10-kill-binding.patch", "10-kill-binding/placement-sync/10b-placement-sync.patch",
    "11-instance-duty/11-instance-duty.patch", "10-kill-binding/legacy-name-sync/10c-legacy-names.patch",
]
FIXTURES = ["work/e25c/out/playable-before-e25c.json", "work/e25d/out/playable-before-e25d.json",
            "work/e24/quest-tools/out/playable.installed-before-e24.json", "work/quest-data/cache/records.json"]


def git(root, *args, stdin=None):
    proc = subprocess.run(["git", "-c", f"safe.directory={root.as_posix()}", "-C", str(root), *map(str, args)],
                          input=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode:
        raise ValueError(proc.stderr.decode("utf-8", errors="replace"))
    return proc.stdout


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def paths(patch):
    return [line.split("\t", 2)[2] for line in git(ROOT, "apply", "--numstat", patch).decode().splitlines()]


def apply(root, patch, files):
    """Normalize the target text only for exact Git context matching and restore original EOL/BOM."""
    canonical = patch.read_bytes().replace(b"\r\n", b"\n")
    if b"\r" in canonical:
        raise ValueError("Unexpected CR in patch")
    before = {}
    for rel in files:
        p = root / rel
        if p.is_file():
            raw = p.read_bytes()
            lf = raw.replace(b"\r\n", b"\n")
            if b"\r\n" in raw and raw == lf.replace(b"\n", b"\r\n"):
                before[rel] = raw.startswith(b"\xef\xbb\xbf")
                p.write_bytes(lf)
    git(root, "-c", "core.autocrlf=false", "apply", "--check", "-", stdin=canonical)
    git(root, "-c", "core.autocrlf=false", "apply", "-", stdin=canonical)
    for rel, bom in before.items():
        p = root / rel
        lf = p.read_bytes()
        require(b"\r" not in lf and lf.startswith(b"\xef\xbb\xbf") == bom, rel)
        p.write_bytes(lf.replace(b"\n", b"\r\n"))
        require(p.read_bytes().replace(b"\r\n", b"\n") == lf, rel)
    return {"patch": patch.relative_to(ARR).as_posix(), "canonical_sha256": digest(canonical),
            "restored_crlf": sorted(before), "plain_check_on_normalized_targets": True}


def require(condition, explanation):
    if not condition:
        raise ValueError(explanation)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label")
    parser.add_argument("--base", required=True)
    parser.add_argument("--autocrlf", choices=["true", "false"], default="true")
    parser.add_argument("--thin", action="store_true", help="only check the patch stack and EOLs")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.label) or not re.fullmatch(r"[0-9a-f]{7,40}", args.base):
        parser.error("Expected a simple label and a Git commit")
    base = git(ROOT, "rev-parse", f"{args.base}^{{commit}}").decode().strip()
    delta = git(ROOT, "diff", "--name-only", "27f4109", base).decode().splitlines()
    require(all(n.startswith("work/codex/") for n in delta), "Re-review main source changes")
    root = HERE / f"verify-{args.label}"
    require(not root.exists(), "Use a new clone label")
    git(ROOT, "clone", "--local", "--shared", "--no-checkout", "--no-tags", ROOT, root)
    git(root, "config", "core.autocrlf", args.autocrlf)
    stack = [ARR / rel for rel in STACK] + [LAYER]
    targets = {patch: paths(patch) for patch in stack}
    patterns = {"/" + rel for items in targets.values() for rel in items}
    if not args.thin:
        patterns.update(["/docs/MASTER-SPEC-V3.1.md", "/config/", "/data/", "/src/", "/tests/", "/work/original-client-run/", "/work/lane-scenes/*.py",
                         "/work/e15/premerge-scenes/", "/work/e25d/tools/", "/work/e24/quest-tools/out/",
                         "/work/e25c/out/", "/work/e25d/out/", "/tools/story/_msq_schema.py"])
    git(root, "sparse-checkout", "set", "--no-cone", "--stdin", stdin=("\n".join(sorted(patterns)) + "\n").encode())
    git(root, "checkout", "--detach", base)
    history = []
    for patch in stack:
        history.append(apply(root, patch, targets[patch]))
        if patch != LAYER:
            git(root, "add", "--", *targets[patch])
    fixtures = {}
    if not args.thin:
        for rel in FIXTURES:
            src, dest = ROOT / rel, root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                shutil.copyfile(src, dest)
            fixtures[rel] = digest(dest.read_bytes())
            require(fixtures[rel] == digest(src.read_bytes()), f"Historical input conflict: {rel}")
    report = {"base": base, "autocrlf": args.autocrlf, "thin": args.thin, "stack": history, "fixtures": fixtures,
              "layer_paths": {rel: digest((root / rel).read_bytes().replace(b"\r\n", b"\n")) for rel in targets[LAYER]},
              "eol": git(root, "ls-files", "--eol", "--", *targets[LAYER]).decode().splitlines()}
    (root / "07c-stack.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"{base}: {len(history)} patches, {len(report['layer_paths'])} 07c paths")


if __name__ == "__main__":
    main()
