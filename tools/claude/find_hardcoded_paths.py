#!/usr/bin/env python3
"""找出寫死的絕對路徑（磁碟代號、使用者資料夾）。只讀，不改任何檔案。

用法（在專案根目錄）：
    python tools/claude/find_hardcoded_paths.py --out work/codex/paths/scan.md
    python tools/claude/find_hardcoded_paths.py --json work/codex/paths/scan.json
    python tools/claude/find_hardcoded_paths.py --mark 遊戲安裝=FF14 --exclude work/spawn_refs

報告裡使用者資料夾的帳號名稱一律改寫成 <使用者>。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _common import DEFAULT_SKIP_DIRS, emit, is_reparse_point, read_text, redact_user, rel  # noqa: E402

# D:\x, D:/x, and the doubled backslashes of JSON or C# strings. Not URLs (x://).
DRIVE = re.compile(r"(?<![A-Za-z0-9])([A-Za-z]):(?:\\\\|\\|/)(?![/\\])[^\s\"'<>|*?`,;)\]}]+")
# Git Bash and WSL spellings: /d/Download/…, /mnt/d/…
MSYS = re.compile(r"(?:(?<=[\s\"'=(:])|^)/(?:mnt/)?([a-zA-Z])/[A-Za-z0-9_.\-\u4e00-\u9fff]+/[^\s\"'<>|*?`,;)\]}]+")
ENV = re.compile(r"(?i)%USERPROFILE%|%APPDATA%|%LOCALAPPDATA%|\$env:(?:USERPROFILE|APPDATA|LOCALAPPDATA)|\$HOME\b")

TEXT_EXT_SKIP = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".ico", ".zip", ".7z", ".rar", ".dll",
                 ".exe", ".pdb", ".dat", ".index", ".index2", ".pcap", ".pcapng", ".dmp", ".pyc"}
DEFAULT_MARKS = {"素材包": "nj4h96", "素材提取": "素材提取"}
DEFAULT_EXCLUDES = ["logs", "work/engine_route", "work/world-evidence-pack", "work/spawn_refs",
                    "work/original-client-study/web", "work/original-front-build",
                    "work/original-client-run/game", "work/original-client-run/userdata",
                    "work/codex", "docs/claude", "tools/claude"]


def scan(root: str, excludes: list[str], marks: dict[str, str], project_names: list[str]) -> list[dict]:
    ex = {e.strip("/").replace("\\", "/").lower() for e in excludes}
    rows: list[dict] = []
    for cur, dirs, files in os.walk(root):
        relcur = rel(cur, root)
        keep = []
        for d in dirs:
            rp = (d if relcur == "." else f"{relcur}/{d}").lower()
            if d in DEFAULT_SKIP_DIRS or rp in ex or is_reparse_point(os.path.join(cur, d)):
                continue
            keep.append(d)
        dirs[:] = keep
        for fn in files:
            if os.path.splitext(fn)[1].lower() in TEXT_EXT_SKIP:
                continue
            full = os.path.join(cur, fn)
            text = read_text(full)
            if text is None:
                continue
            relfile = rel(full, root)
            for no, line in enumerate(text.splitlines(), 1):
                if len(line) > 4000:
                    continue
                for kind, pat in (("磁碟代號", DRIVE), ("bash 寫法", MSYS), ("環境變數", ENV)):
                    for m in pat.finditer(line):
                        raw = m.group(0)
                        rows.append({
                            "file": relfile, "line": no, "kind": kind,
                            "path": redact_user(raw), "target": classify(raw, marks, project_names),
                        })
    return rows


def classify(raw: str, marks: dict[str, str], project_names: list[str]) -> str:
    low = raw.replace("\\\\", "/").replace("\\", "/").lower()
    if "/users/" in low or raw.startswith(("%", "$")):
        return "使用者資料夾"
    for label, needle in marks.items():
        if needle.lower() in low:
            return label
    for name in project_names:
        if f"/{name.lower()}" in low:
            return "專案自己"
    return "其他"


def render(rows: list[dict]) -> str:
    L = ["# 寫死的路徑掃描\n", f"共 {len(rows)} 處，分布在 {len({r['file'] for r in rows})} 個檔案。\n"]
    by_target: dict[str, int] = {}
    by_top: dict[str, int] = {}
    for r in rows:
        by_target[r["target"]] = by_target.get(r["target"], 0) + 1
        top = r["file"].split("/")[0] if "/" in r["file"] else "(根目錄)"
        by_top[top] = by_top.get(top, 0) + 1
    L.append("## 指向哪裡\n\n| 指向 | 處數 |\n| --- | ---: |")
    L += [f"| {k} | {v} |" for k, v in sorted(by_target.items(), key=lambda kv: -kv[1])]
    L.append("\n## 各頂層資料夾\n\n| 資料夾 | 處數 |\n| --- | ---: |")
    L += [f"| {k} | {v} |" for k, v in sorted(by_top.items(), key=lambda kv: -kv[1])]
    L.append("\n## 明細\n\n| 檔案 | 行 | 種類 | 指向 | 路徑 |\n| --- | ---: | --- | --- | --- |")
    for r in sorted(rows, key=lambda r: (r["file"], r["line"])):
        path = r["path"].replace("|", "\\|")
        L.append(f"| {r['file']} | {r['line']} | {r['kind']} | {r['target']} | `{path}` |")
    L.append("\n「專案自己」的路徑應該改成相對於專案根目錄。「素材包」「素材提取」與遊戲安裝資料夾的位置應該集中到一個設定檔。")
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--exclude", action="append", default=[], help="額外排除的資料夾（相對路徑，可重複）")
    ap.add_argument("--no-default-excludes", action="store_true")
    ap.add_argument("--mark", action="append", default=[], help="標籤=關鍵字，例如 遊戲安裝=FF14（可重複）")
    ap.add_argument("--project-name", action="append", default=[],
                    help="專案資料夾的名稱，預設取根目錄的資料夾名（可重複）")
    ap.add_argument("--out", help="Markdown 報告的路徑")
    ap.add_argument("--json", dest="json_out", help="另外輸出 JSON 明細")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    marks = dict(DEFAULT_MARKS)
    for m in args.mark:
        label, _, needle = m.partition("=")
        if needle:
            marks[label] = needle
    names = args.project_name or [os.path.basename(root)]
    excludes = list(args.exclude) + ([] if args.no_default_excludes else DEFAULT_EXCLUDES)
    rows = scan(root, excludes, marks, names)
    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)) or ".", exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(rows, fh, ensure_ascii=False, indent=1)
    emit(render(rows), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
