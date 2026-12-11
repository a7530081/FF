#!/usr/bin/env python3
"""資料夾大小與候選引用統計，給「可以刪除的東西清單」用。只讀，不刪除、不搬動任何東西。

用法（在專案根目錄）：
    python tools/claude/folder_sizes.py --out work/codex/cleanup/sizes.md
    python tools/claude/folder_sizes.py --deep work state data --refs tools/claude/cleanup_candidates.txt

不會進入連結點（junction、symlink），只把它們列出來。
引用統計只是文字搜尋，用來縮小範圍。要不要刪仍要看現行入口實際讀什麼。
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import (DEFAULT_SKIP_DIRS, emit, human, is_reparse_point, link_target, read_text,  # noqa: E402
                     redact_user, rel, tree_size)

# This toolkit's own folders mention every candidate by name, so they are not evidence of use.
OWN_DIRS = {"docs/claude", "tools/claude", "work/codex"}
NEVER_DELETE = ["data", "state/original-client", "state/server-v31", "work/engine_route/dotnet",
                "work/original-client-run", "playable-e14.json"]


def children_sizes(root: str, sub: str) -> tuple[list[tuple[int, int, str]], list[str]]:
    base = os.path.join(root, sub) if sub else root
    rows: list[tuple[int, int, str]] = []
    links: list[str] = []
    try:
        entries = sorted(os.scandir(base), key=lambda e: e.name.lower())
    except OSError:
        return rows, links
    for e in entries:
        if e.name == ".git":
            continue
        if is_reparse_point(e.path):
            links.append(e.path)
            continue
        if e.is_dir(follow_symlinks=False):
            size, cnt, inner = tree_size(e.path)
            links += inner
        else:
            try:
                size, cnt = e.stat(follow_symlinks=False).st_size, 1
            except OSError:
                continue
        rows.append((size, cnt, rel(e.path, root) + ("/" if e.is_dir(follow_symlinks=False) else "")))
    rows.sort(reverse=True)
    return rows, links


def load_candidates(path: str) -> list[str]:
    with open(path, encoding="utf-8") as fh:
        return [ln.strip().replace("\\", "/").strip("/") for ln in fh
                if ln.strip() and not ln.lstrip().startswith("#")]


def count_refs(root: str, candidates: list[str], scan_dirs: list[str]) -> dict[str, list[str]]:
    """For each candidate, the files outside it whose text mentions its path."""
    needles: dict[str, list[str]] = {}
    for c in candidates:
        variants = {c.lower(), c.lower().replace("/", "\\"), c.lower().replace("/", "\\\\")}
        needles[c] = sorted(variants)
    hits: dict[str, list[str]] = {c: [] for c in candidates}
    for sd in scan_dirs:
        start = os.path.join(root, sd) if sd != "." else root
        if os.path.isfile(start):
            walker = [(os.path.dirname(start), [], [os.path.basename(start)])]
        else:
            walker = os.walk(start)
        for cur, dirs, files in walker:
            dirs[:] = [d for d in dirs if d not in DEFAULT_SKIP_DIRS and d != "logs"
                       and rel(os.path.join(cur, d), root).lower() not in OWN_DIRS
                       and not is_reparse_point(os.path.join(cur, d))]
            for fn in files:
                full = os.path.join(cur, fn)
                relfile = rel(full, root)
                text = read_text(full, limit=1024 * 1024)
                if text is None:
                    continue
                low = text.lower()
                for c, vs in needles.items():
                    inside = relfile.lower() == c.lower() or relfile.lower().startswith(c.lower() + "/")
                    if not inside and any(v in low for v in vs):
                        hits[c].append(relfile)
    return hits


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--deep", nargs="*", default=["work", "state", "data"], help="要再往下列一層的資料夾")
    ap.add_argument("--refs", help="候選清單檔。給了就統計每個候選被哪些檔案提到")
    ap.add_argument("--scan", nargs="*", default=["src", "tests", "tools", "work/original-client-run",
                    "docs", "AGENTS.md", "Play-Original.ps1", "Play-Original.cmd"],
                    help="引用統計要搜尋的資料夾與檔案")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)

    L = ["# 資料夾大小\n", "不含連結點指向的內容。大小是檔案內容的位元組數，不是佔用的磁碟空間。\n"]
    all_links: list[str] = []
    for sub in [""] + [d for d in args.deep if os.path.isdir(os.path.join(root, d))]:
        rows, links = children_sizes(root, sub)
        all_links += links
        L.append(f"## {sub or '專案根目錄'}\n\n| 大小 | 檔案數 | 路徑 |\n| ---: | ---: | --- |")
        L += [f"| {human(s)} | {c} | {p} |" for s, c, p in rows]
        L.append(f"\n合計 {human(sum(s for s, _, _ in rows))}\n")

    L.append("## 連結點\n")
    if all_links:
        L.append("刪除含連結點的資料夾之前，先移除連結點本身，否則有些刪除方式會順著刪到它指向的地方。\n")
        L += [f"- {rel(p, root)} → {redact_user(link_target(p))}" for p in sorted(set(all_links))]
    else:
        L.append("沒有找到。")

    if args.refs:
        cands = load_candidates(args.refs)
        hits = count_refs(root, cands, [s for s in args.scan if os.path.exists(os.path.join(root, s))])
        L.append("\n## 候選的大小與引用\n\n| 候選 | 大小 | 被幾個檔案提到 | 前幾個 |\n| --- | ---: | ---: | --- |")
        for c in cands:
            full = os.path.join(root, c)
            if not os.path.lexists(full):
                size = "不存在"
            elif is_reparse_point(full):
                size = "連結點"
            elif os.path.isdir(full):
                size = human(tree_size(full)[0])
            else:
                size = human(os.path.getsize(full))
            files = sorted(set(hits[c]))
            L.append(f"| {c} | {size} | {len(files)} | {'、'.join(files[:4])} |")
        L.append("\n被提到 0 次不代表沒人用：程式可能用組出來的路徑讀它。被提到也不代表還在用：提到它的可能是舊文件。")
        L.append("\n一律不刪：" + "、".join(NEVER_DELETE) + "。")
    emit("\n".join(L) + "\n", args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
