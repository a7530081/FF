#!/usr/bin/env python3
"""上傳前檢查：列出 git 會提交哪些檔案，找出不該上傳的東西。只讀，不改任何檔案。

用法（在專案根目錄）：
    python tools/claude/precommit_report.py --out work/codex/precommit.md
    python tools/claude/precommit_report.py --ignored-sizes   # 另外算被排除資料夾的大小

結束代碼：0 表示沒有擋路的發現，1 表示有（禁止的檔案、疑似密碼、超過大小上限）。
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import emit, has_user_path, human, read_text, tree_size  # noqa: E402

FORBIDDEN_EXT = {
    ".exe", ".dll", ".dat", ".index", ".index2", ".exd", ".exh", ".exl", ".scd", ".tex",
    ".mdl", ".mtrl", ".lgb", ".sgb", ".zip", ".7z", ".rar", ".nupkg", ".png", ".jpg",
    ".jpeg", ".bmp", ".pcap", ".pcapng", ".dmp", ".log", ".pyc",
}
FORBIDDEN_PARTS = {
    "data", "state", "evidence", "sqpack", "movie", "nj4h96", "bin", "obj", "logs",
    "userdata", ".venv", "venv", "__pycache__",
}
FORBIDDEN_PREFIXES = (
    "work/original-client-run/game/", "work/engine_route/", "work/world-evidence-pack/",
    "work/original-client-study/web/", "work/spawn_refs/", "work/original-front-build/",
)
SECRET_PATTERNS = [
    ("私密金鑰", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("GitHub 權杖", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{30,}\b")),
    ("API 金鑰", re.compile(r"\bsk-[A-Za-z0-9_\-]{20,}\b|\bAKIA[0-9A-Z]{16}\b")),
    ("寫死的密碼或權杖", re.compile(
        r"(?i)\b(?:password|passwd|pwd|secret|token|api[_-]?key)\b\s*[:=]\s*[\"'][^\"'\s]{8,}[\"']")),
]


def candidate_files(root: str) -> list[str]:
    """Files `git add -A` would stage: tracked plus untracked-and-not-ignored."""
    res = subprocess.run(
        ["git", "-C", root, "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        capture_output=True, check=True)
    names = [n for n in res.stdout.decode("utf-8", errors="replace").split("\0") if n]
    return sorted(set(names))


def ignored_top(root: str) -> list[str]:
    res = subprocess.run(
        ["git", "-C", root, "ls-files", "--others", "--ignored", "--exclude-standard",
         "--directory", "-z"], capture_output=True, check=True)
    return [n for n in res.stdout.decode("utf-8", errors="replace").split("\0") if n]


def classify(name: str) -> str | None:
    low = name.lower()
    ext = os.path.splitext(low)[1]
    if ext in FORBIDDEN_EXT:
        return f"副檔名 {ext}"
    parts = low.split("/")[:-1]
    for p in parts:
        if p in FORBIDDEN_PARTS:
            return f"資料夾 {p}/"
    for pre in FORBIDDEN_PREFIXES:
        if low.startswith(pre):
            return f"路徑 {pre}"
    return None


def build_report(root: str, max_mb: float, with_ignored_sizes: bool) -> tuple[str, bool]:
    files = candidate_files(root)
    sized: list[tuple[int, str]] = []
    missing = 0
    for name in files:
        try:
            sized.append((os.path.getsize(os.path.join(root, name)), name))
        except OSError:
            missing += 1
    total = sum(s for s, _ in sized)
    limit = int(max_mb * 1024 * 1024)

    forbidden = [(n, why) for _, n in sized if (why := classify(n))]
    too_big = [(s, n) for s, n in sized if s > limit]
    secrets: list[tuple[str, str, int]] = []
    user_path_files: list[str] = []
    for _, name in sized:
        text = read_text(os.path.join(root, name))
        if text is None:
            continue
        if has_user_path(text):
            user_path_files.append(name)
        for label, pat in SECRET_PATTERNS:
            hits = len(pat.findall(text))
            if hits:
                secrets.append((name, label, hits))

    by_top: dict[str, list[int]] = {}
    for s, n in sized:
        top = n.split("/")[0] if "/" in n else "(根目錄)"
        agg = by_top.setdefault(top, [0, 0])
        agg[0] += 1
        agg[1] += s

    blocking = bool(forbidden or too_big or secrets)
    L: list[str] = []
    L.append("# 上傳前檢查\n")
    L.append(f"結論：{'有擋路的發現，先處理再提交' if blocking else '沒有擋路的發現'}\n")
    L.append(f"- 會被提交的檔案：{len(sized)} 個，合計 {human(total)}")
    if missing:
        L.append(f"- 清單裡有 {missing} 個檔案讀不到大小")
    L.append(f"- 不該上傳的檔案：{len(forbidden)} 個")
    L.append(f"- 超過 {max_mb:g} MB 的檔案：{len(too_big)} 個")
    L.append(f"- 疑似密碼或權杖：{len(secrets)} 處（只列檔名與種類，不列內容）")
    L.append(f"- 內容含 Windows 使用者資料夾路徑的檔案：{len(user_path_files)} 個\n")

    L.append("## 各頂層資料夾\n\n| 資料夾 | 檔案數 | 大小 |\n| --- | ---: | ---: |")
    for top, (cnt, sz) in sorted(by_top.items(), key=lambda kv: -kv[1][1]):
        L.append(f"| {top} | {cnt} | {human(sz)} |")

    L.append("\n## 最大的 20 個檔案\n\n| 大小 | 檔案 |\n| ---: | --- |")
    for s, n in sorted(sized, reverse=True)[:20]:
        L.append(f"| {human(s)} | {n} |")

    def section(title: str, rows: list[str], empty: str = "沒有。") -> None:
        L.append(f"\n## {title}\n")
        L.extend(rows if rows else [empty])

    section("不該上傳的檔案", [f"- {n}（{why}）" for n, why in forbidden[:200]]
            + ([f"- 另有 {len(forbidden) - 200} 個未列出"] if len(forbidden) > 200 else []))
    section(f"超過 {max_mb:g} MB", [f"- {human(s)} {n}" for s, n in sorted(too_big, reverse=True)])
    section("疑似密碼或權杖", [f"- {n}：{label} {hits} 處" for n, label, hits in secrets])
    section("內容含使用者資料夾路徑的檔案", [f"- {n}" for n in user_path_files[:100]]
            + ([f"- 另有 {len(user_path_files) - 100} 個未列出"] if len(user_path_files) > 100 else []))

    ign = ignored_top(root)
    L.append("\n## 被排除的資料夾與檔案（頂層）\n")
    tops = sorted({n.split("/")[0] + ("/" if "/" in n else "") for n in ign})
    if not tops:
        L.append("沒有。")
    for t in tops:
        if with_ignored_sizes and t.endswith("/"):
            size, cnt, links = tree_size(os.path.join(root, t))
            extra = f"，含 {len(links)} 個連結點（未進入）" if links else ""
            L.append(f"- {t} {human(size)}，{cnt} 個檔案{extra}")
        else:
            L.append(f"- {t}")
    return "\n".join(L) + "\n", blocking


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="專案根目錄（預設為目前資料夾）")
    ap.add_argument("--max-mb", type=float, default=20.0, help="單檔大小上限，預設 20 MB")
    ap.add_argument("--ignored-sizes", action="store_true", help="計算被排除資料夾的大小（較慢）")
    ap.add_argument("--out", help="把報告寫到這個檔案，不給就印在畫面上")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    report, blocking = build_report(root, args.max_mb, args.ignored_sizes)
    emit(report, args.out)
    return 1 if blocking else 0


if __name__ == "__main__":
    sys.exit(main())
