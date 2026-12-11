#!/usr/bin/env python3
"""存檔備份：把存檔資料夾複製到專案外面帶日期的資料夾，保留最近幾份。

預設是預演，只列出會做什麼。加上 --apply 才真的複製。來源只讀，永遠不改。

用法（在專案根目錄）：
    python tools/claude/backup_save.py --dest D:/FF-backups            # 預演
    python tools/claude/backup_save.py --dest D:/FF-backups --apply    # 真的複製
    python tools/claude/backup_save.py --dest D:/FF-backups --source state/server-v31 --apply

--apply 時會刪除目的地裡超過保留份數的舊備份。只刪名稱符合「<來源名稱>-日期-時間」的資料夾，
不碰目的地裡的其他東西。目的地必須在專案資料夾外面。
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import human, is_reparse_point  # noqa: E402


def list_files(src: str) -> tuple[list[tuple[str, int]], list[str]]:
    """Relative paths and sizes under src. Reparse points are reported, not entered."""
    out: list[tuple[str, int]] = []
    links: list[str] = []
    for cur, dirs, files in os.walk(src):
        keep = []
        for d in dirs:
            p = os.path.join(cur, d)
            if is_reparse_point(p):
                links.append(os.path.relpath(p, src))
            else:
                keep.append(d)
        dirs[:] = keep
        for fn in files:
            p = os.path.join(cur, fn)
            if is_reparse_point(p):
                links.append(os.path.relpath(p, src))
                continue
            out.append((os.path.relpath(p, src), os.path.getsize(p)))
    return sorted(out), sorted(links)


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def is_inside(child: str, parent: str) -> bool:
    child = os.path.normcase(os.path.realpath(child))
    parent = os.path.normcase(os.path.realpath(parent))
    try:
        return os.path.commonpath([child, parent]) == parent
    except ValueError:  # different drives
        return False


def existing_backups(dest: str, prefix: str) -> list[str]:
    pat = re.compile(re.escape(prefix) + r"-\d{8}-\d{6}$")
    if not os.path.isdir(dest):
        return []
    return sorted(d for d in os.listdir(dest)
                  if pat.match(d) and os.path.isdir(os.path.join(dest, d))
                  and not is_reparse_point(os.path.join(dest, d)))


def run(root: str, source: str, dest: str, keep: int, apply: bool, now: dt.datetime | None = None) -> int:
    src = os.path.join(root, source)
    if not os.path.isdir(src):
        print(f"找不到來源資料夾：{source}")
        return 2
    if is_inside(dest, root):
        print("目的地在專案資料夾裡面。請選專案外面的位置。")
        return 2
    if keep < 1:
        print("保留份數至少是 1。")
        return 2
    prefix = os.path.basename(os.path.normpath(source))
    stamp = (now or dt.datetime.now()).strftime("%Y%m%d-%H%M%S")
    target = os.path.join(dest, f"{prefix}-{stamp}")
    files, links = list_files(src)
    total = sum(s for _, s in files)
    old = existing_backups(dest, prefix)
    after = old + [os.path.basename(target)]
    prune = after[:-keep] if len(after) > keep else []

    print(f"來源：{source}（{len(files)} 個檔案，{human(total)}）")
    print(f"目的地：{target}")
    if links:
        print(f"略過 {len(links)} 個連結點：" + "、".join(links[:5]))
    print(f"現有備份 {len(old)} 份，保留最近 {keep} 份，會刪除 {len(prune)} 份舊備份")
    for p in prune:
        print(f"  刪除 {p}")
    if not apply:
        print("這是預演，沒有複製也沒有刪除。加上 --apply 才會執行。")
        return 0

    if os.path.exists(target):
        print("目的地已經存在同名資料夾，停止。")
        return 2
    os.makedirs(target)
    for relp, _ in files:
        dst = os.path.join(target, relp)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(src, relp), dst)
    bad = [relp for relp, size in files
           if not os.path.isfile(os.path.join(target, relp))
           or os.path.getsize(os.path.join(target, relp)) != size
           or sha256(os.path.join(target, relp)) != sha256(os.path.join(src, relp))]
    if bad:
        print(f"驗證失敗，{len(bad)} 個檔案與來源不一致。新備份保留在原地供檢查，舊備份沒有刪除。")
        for b in bad[:10]:
            print(f"  {b}")
        return 1
    for p in prune:
        shutil.rmtree(os.path.join(dest, p))
    print(f"完成：{len(files)} 個檔案已複製並逐一驗證，刪除 {len(prune)} 份舊備份。")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="專案根目錄")
    ap.add_argument("--source", default="state/original-client", help="要備份的資料夾，相對於專案根目錄")
    ap.add_argument("--dest", required=True, help="備份放哪裡，必須在專案外面")
    ap.add_argument("--keep", type=int, default=10, help="保留最近幾份，預設 10")
    ap.add_argument("--apply", action="store_true", help="真的複製。不加就只預演")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass
    return run(os.path.abspath(args.root), args.source, os.path.abspath(args.dest), args.keep, args.apply)


if __name__ == "__main__":
    sys.exit(main())
