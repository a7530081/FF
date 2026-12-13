#!/usr/bin/env python3
"""Audit every patch file under a folder against one commit, without touching the working tree.

For each *.patch under --root at --rev it asks git whether the patch
  direct   applies alone on that commit,
  ws       applies alone only with whitespace differences ignored (CRLF data files),
  applied  is already contained in that commit (the reverse patch applies),
  stacked  needs earlier patches first.
It then collects the apply orders recorded next to the patches
  (apply-order.md numbered lists, and "order" / "patches" lists in verification.json / verified.json),
replays the longest ones in a throw-away index, and reports which "stacked" patches are covered
by a replayed order, only by an order that was not replayed, or by no recorded order at all.
For the ones left over it measures how many of the lines the patch adds are already in the commit
(a patch that was taken in a changed form). With --commit-order PREFIX (repeatable) it also replays
every patch under PREFIX in the order the patch files were first committed, keeping each one that
applies on top of the ones before it: a way to recover an order nobody wrote down, and to see how
much of a folder stacks into one sequence.

Everything is read from git objects (git show REV:path) and applied to a temporary index file
(GIT_INDEX_FILE), so nothing in the working tree or the real index changes and line-ending
conversion of checked-out patch files cannot affect the result.

Standard library only. Example:
  python tools/claude/patch_audit.py --rev origin/main --root work/codex --md out.md --json out.json
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import posixpath
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

CATS = ("direct", "ws", "applied", "stacked")


def git(args, repo, env=None, data=None, check=True):
    p = subprocess.run(["git", "-C", repo] + args, input=data, env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if check and p.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), p.stderr.decode("utf-8", "replace")[:300]))
    return p


class Audit:
    def __init__(self, repo, rev, root):
        self.repo, self.root = repo, root.strip("/")
        self.rev = git(["rev-parse", rev + "^{commit}"], repo).stdout.decode().strip()
        out = git(["-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", "-z", self.rev, "--", self.root], repo).stdout
        self.files = [f for f in out.decode("utf-8", "replace").split("\0") if f]
        self.fileset = set(self.files)
        self.patches = sorted(f for f in self.files if f.endswith(".patch"))
        self._blob = {}

    def blob(self, path):
        if path not in self._blob:
            self._blob[path] = git(["show", "%s:%s" % (self.rev, path)], self.repo).stdout
        return self._blob[path]

    def new_index(self, tmpdir, name):
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmpdir, name))
        git(["read-tree", self.rev], self.repo, env=env)
        return env

    def _apply(self, env, path, extra):
        return git(["apply", "--cached"] + extra + ["-"], self.repo, env=env, data=self.blob(path), check=False).returncode == 0

    def classify(self, env, path):
        if self._apply(env, path, ["--check"]):
            return "direct"
        if self._apply(env, path, ["--check", "--ignore-whitespace"]):
            return "ws"
        if self._apply(env, path, ["--check", "-R"]) or self._apply(env, path, ["--check", "-R", "--ignore-whitespace"]):
            return "applied"
        return "stacked"

    def resolve(self, base_dir, ref):
        """A recorded path may be relative to its own file, to --root, or to the repository."""
        ref = ref.replace("\\", "/")
        for cand in (posixpath.normpath(posixpath.join(base_dir, ref)),
                     posixpath.normpath(posixpath.join(self.root, ref)),
                     posixpath.normpath(ref)):
            if cand in self.fileset:
                return cand
        return None

    def md_order(self, path, seen=()):
        text = self.blob(path).decode("utf-8", "replace")
        base = posixpath.dirname(path)
        out = []
        m = re.search(r"\]\(([^)\s]+apply-order\.md)\)", text.split("\n1.", 1)[0])
        if m:
            pre = self.resolve(base, m.group(1))
            if pre and pre not in seen and pre != path:
                out = self.md_order(pre, seen + (path,))
        for ref in re.findall(r"^\s*\d+\.\s*\[[^\]]*\]\(([^)\s]+\.patch)\)", text, flags=re.M):
            r = self.resolve(base, ref)
            out.append(r if r else "?" + ref)
        return out

    def orders(self):
        found = {}
        for f in self.files:
            name = posixpath.basename(f)
            if name == "apply-order.md":
                seq = self.md_order(f)
                if seq:
                    found[f] = seq
            elif name in ("verification.json", "verified.json"):
                try:
                    j = json.loads(self.blob(f).decode("utf-8-sig"))
                except ValueError:
                    continue
                if not isinstance(j, dict):
                    continue
                for key in ("order", "patches"):
                    v = j.get(key)
                    if isinstance(v, list) and v and all(isinstance(x, str) and x.endswith(".patch") for x in v):
                        base = posixpath.dirname(f)
                        found[f + "#" + key] = [self.resolve(base, x) or "?" + x for x in v]
        return found

    def replay(self, tmpdir, n, seq):
        env = self.new_index(tmpdir, "stack%d" % n)
        res = collections.Counter()
        failed = []
        for p in seq:
            if p.startswith("?"):
                res["missing"] += 1
                failed.append(p)
            elif self._apply(env, p, []):
                res["clean"] += 1
            elif self._apply(env, p, ["--ignore-whitespace"]):
                res["ws"] += 1
            elif self._apply(env, p, ["--check", "-R"]) or self._apply(env, p, ["--check", "-R", "--ignore-whitespace"]):
                res["already"] += 1
            else:
                res["failed"] += 1
                failed.append(p)
        return dict(res), failed


    def presence(self, path):
        """Share of the lines a patch adds (12 characters or longer) that the commit already has in the
        same file. A rough sign that the patch was taken in a changed form; not proof."""
        cur, added = None, {}
        for line in self.blob(path).decode("utf-8", "replace").splitlines():
            if line.startswith("+++ "):
                cur = line[4:].strip()
                cur = cur[2:] if cur.startswith("b/") else cur
                added.setdefault(cur, [])
            elif line.startswith("+") and not line.startswith("+++") and cur:
                t = line[1:].strip()
                if len(t) >= 12:
                    added[cur].append(t)
        total = hit = absent = 0
        for f, lines in added.items():
            if f == "/dev/null":
                continue
            total += len(lines)
            r = git(["show", "%s:%s" % (self.rev, f)], self.repo, check=False)
            if r.returncode != 0:
                absent += 1
                continue
            have = set(x.strip() for x in r.stdout.decode("utf-8", "replace").splitlines())
            hit += sum(1 for t in lines if t in have)
        return {"added": total, "present": hit, "targetFilesAbsent": absent}

    def born(self):
        """First commit time of every patch file, read from the history of the audited commit."""
        if not hasattr(self, "_born"):
            out = git(["-c", "core.quotepath=off", "log", "--diff-filter=A", "--format=@%ct", "--name-only",
                       self.rev, "--", self.root], self.repo).stdout.decode("utf-8", "replace")
            born, t = {}, 0
            for line in out.splitlines():
                if line.startswith("@"):
                    t = int(line[1:])
                elif line.endswith(".patch"):
                    born[line] = min(born.get(line, t), t)
            self._born = born
        return self._born

    def commit_order(self, tmpdir, n, prefix, cats):
        """Replay the patches under prefix (those not already in the commit) in first-commit order,
        keeping each one that applies on top of the ones kept so far; repeat until nothing more applies."""
        born = self.born()
        left = sorted((p for p in self.patches if p.startswith(prefix) and cats[p] != "applied"),
                      key=lambda p: (born.get(p, 0), p))
        total = len(left)
        env = self.new_index(tmpdir, "born%d" % n)
        placed, retried, progress = [], 0, True
        first = True
        while progress and left:
            progress = False
            for p in list(left):
                if self._apply(env, p, []) or self._apply(env, p, ["--ignore-whitespace"]):
                    placed.append(p)
                    left.remove(p)
                    progress = True
                    retried += 0 if first else 1
            first = False
        contained = [p for p in left if self._apply(env, p, ["--check", "-R"])
                     or self._apply(env, p, ["--check", "-R", "--ignore-whitespace"])]
        return {"prefix": prefix, "candidates": total, "placed": placed, "placedOnRetry": retried,
                "containedAfterwards": contained, "left": [p for p in left if p not in contained]}


def run(repo, rev, root, max_stacks=12, jobs=8, commit_order=()):
    a = Audit(repo, rev, root)
    with tempfile.TemporaryDirectory() as tmp:
        env = a.new_index(tmp, "base")
        with ThreadPoolExecutor(max_workers=jobs) as ex:
            cats = dict(zip(a.patches, ex.map(lambda p: a.classify(env, p), a.patches)))
        orders = a.orders()
        # Replay the longest orders first; skip one that is a prefix of an order already replayed.
        ranked = sorted(orders.items(), key=lambda kv: (-len(kv[1]), kv[0]))
        replayed, stacks = [], []
        for name, seq in ranked:
            if len(stacks) >= max_stacks:
                break
            if any(r[:len(seq)] == seq for r in replayed):
                continue
            res, failed = a.replay(tmp, len(stacks), seq)
            replayed.append(seq)
            stacks.append({"source": name, "length": len(seq), "result": res, "failed": failed})
        in_any0 = set()
        for seq in orders.values():
            in_any0 |= set(seq)
        loose = [p for p in a.patches if cats[p] == "stacked" and p not in in_any0]
        presence = {p: a.presence(p) for p in loose}
        families = [a.commit_order(tmp, k, pre, cats)
                    for k, pre in enumerate(commit_order)]
    in_replayed_ok = set()
    for st, seq in zip(stacks, replayed):
        in_replayed_ok |= set(seq) - set(st["failed"])
    in_any = set()
    for seq in orders.values():
        in_any |= set(seq)
    stacked = [p for p in a.patches if cats[p] == "stacked"]
    cover = {"replayed": [p for p in stacked if p in in_replayed_ok],
             "recorded-not-replayed": [p for p in stacked if p not in in_replayed_ok and p in in_any],
             "no-recorded-order": [p for p in stacked if p not in in_any]}
    by_folder = collections.defaultdict(collections.Counter)
    for p, c in cats.items():
        rest = p[len(a.root) + 1:]
        by_folder[rest.split("/")[0] if "/" in rest else "."][c] += 1
    return {"rev": a.rev, "root": a.root, "patches": len(a.patches),
            "counts": {c: sum(1 for v in cats.values() if v == c) for c in CATS},
            "byFolder": {k: dict(v) for k, v in sorted(by_folder.items())},
            "recordedOrders": len(orders), "stacks": stacks,
            "stackedCoverage": cover, "presence": presence, "commitOrder": families,
            "categories": cats}


def _mostly_present(x):
    return x["added"] > 0 and x["present"] * 10 >= x["added"] * 9


def to_md(r):
    c = r["counts"]
    L = ["# Patch audit of %s at %s" % (r["root"], r["rev"][:10]), "",
         "Generated by tools/claude/patch_audit.py. Read from git objects; nothing was applied to a working tree.", "",
         "- patches: %d" % r["patches"],
         "- apply alone: %d (plus %d only with whitespace ignored)" % (c["direct"], c["ws"]),
         "- already contained in this commit: %d" % c["applied"],
         "- need earlier patches first: %d" % c["stacked"], "",
         "## By folder", "", "|folder|alone|whitespace|already in|needs earlier|", "|---|---:|---:|---:|---:|"]
    for k, v in r["byFolder"].items():
        L.append("|%s|%d|%d|%d|%d|" % (k, v.get("direct", 0), v.get("ws", 0), v.get("applied", 0), v.get("stacked", 0)))
    L += ["", "## Recorded orders replayed on this commit (%d recorded, longest first)" % r["recordedOrders"], "",
          "|source|patches|clean|whitespace|already in|failed|missing file|", "|---|---:|---:|---:|---:|---:|---:|"]
    for s in r["stacks"]:
        x = s["result"]
        L.append("|%s|%d|%d|%d|%d|%d|%d|" % (s["source"], s["length"], x.get("clean", 0), x.get("ws", 0),
                                             x.get("already", 0), x.get("failed", 0), x.get("missing", 0)))
        for f in s["failed"][:20]:
            L.append("|　failed: %s|||||||" % f)
    cov = r["stackedCoverage"]
    L += ["", "## Patches that need earlier patches", "",
          "- covered by an order replayed above: %d" % len(cov["replayed"]),
          "- only in a recorded order that was not replayed (raise --max-stacks): %d" % len(cov["recorded-not-replayed"]),
          "- in no recorded order: %d" % len(cov["no-recorded-order"]), "",
          "### In no recorded order", ""]
    pres, fams = r.get("presence", {}), r.get("commitOrder", [])
    where = {}
    for f in fams:
        for k, p in enumerate(f["placed"]):
            where.setdefault(p, "%s: step %d of %d" % (f["prefix"], k + 1, len(f["placed"])))
    if cov["no-recorded-order"]:
        L += ["Added lines already in the commit is a rough sign that the patch was taken in a changed form.",
              "A step is the patch's place in a commit-order replay below.", "",
              "|patch|added lines already in the commit|place in a commit-order replay|", "|---|---:|---|"]
        for p in cov["no-recorded-order"]:
            x = pres.get(p, {"added": 0, "present": 0})
            L.append("|%s|%d of %d|%s|" % (p, x["present"], x["added"],
                                         where.get(p) or ("mostly in the commit already" if _mostly_present(x) else "")))
    else:
        L.append("(none)")
    L += ["", "### Only in an order that was not replayed", ""]
    L += ["- " + p for p in cov["recorded-not-replayed"]] or ["(none)"]
    for f in fams:
        L += ["", "## Replay in commit order: %s" % f["prefix"], "",
              "- candidates (not already in the commit): %d" % f["candidates"],
              "- kept, each applying on top of the ones before: %d (%d only on a later pass)" % (len(f["placed"]), f["placedOnRetry"]),
              "- not kept but contained in the result: %d" % len(f["containedAfterwards"]),
              "- not kept, conflict with the result: %d" % len(f["left"]), ""]
        if len(f["placed"]) <= 120:
            L += ["%d. %s" % (k + 1, p) for k, p in enumerate(f["placed"])]
        else:
            L.append("(the kept sequence is in the JSON output, key commitOrder)")
        if f["left"]:
            L += ["", "Not kept:", ""]
            if len(f["left"]) <= 60:
                L += ["- " + p for p in f["left"]]
            else:
                c = collections.Counter(p[len(r["root"]) + 1:].split("/")[0] for p in f["left"])
                L += ["- %s: %d" % kv for kv in sorted(c.items())]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--repo", default=".")
    ap.add_argument("--rev", default="HEAD")
    ap.add_argument("--root", default="work/codex")
    ap.add_argument("--max-stacks", type=int, default=12)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--commit-order", action="append", default=[], metavar="PREFIX",
                    help="also replay the patches under PREFIX in first-commit order (repeatable)")
    ap.add_argument("--json")
    ap.add_argument("--md")
    a = ap.parse_args(argv)
    r = run(a.repo, a.rev, a.root, a.max_stacks, a.jobs, a.commit_order)
    if a.json:
        with open(a.json, "w", encoding="utf-8", newline="\n") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
    if a.md:
        with open(a.md, "w", encoding="utf-8", newline="\n") as f:
            f.write(to_md(r))
    c = r["counts"]
    cov = r["stackedCoverage"]
    print("patches %d: alone %d, whitespace %d, already in %d, need earlier %d" %
          (r["patches"], c["direct"], c["ws"], c["applied"], c["stacked"]))
    for s in r["stacks"]:
        print("order %s (%d): %s" % (s["source"], s["length"], s["result"]))
    print("need earlier: replayed %d, recorded but not replayed %d, no recorded order %d" %
          (len(cov["replayed"]), len(cov["recorded-not-replayed"]), len(cov["no-recorded-order"])))
    loose = cov["no-recorded-order"]
    mostly = [p for p in loose if _mostly_present(r["presence"][p])]
    print("no recorded order: %d mostly in the commit already" % len(mostly))
    for f in r["commitOrder"]:
        print("commit order %s: kept %d of %d, contained %d, conflict %d" %
              (f["prefix"], len(f["placed"]), f["candidates"], len(f["containedAfterwards"]), len(f["left"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
