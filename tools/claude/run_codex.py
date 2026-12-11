#!/usr/bin/env python3
"""把 docs/claude/codex-tasks 裡的任務交給 Codex 非互動執行，給負責調度的一方用。

它做三件事：把共用規則和選定的任務接成一份提示詞，用指定的模型與推理強度執行 codex exec，
把過程紀錄與最後回覆存成檔案。畫面上只印摘要，調度的一方不必把整段過程讀進對話。

用法（在專案根目錄）：
    python tools/claude/run_codex.py --check                 # 只確認 codex 找得到、模型可用
    python tools/claude/run_codex.py --tasks 1 2             # 任務 1、2，預設模型與強度
    python tools/claude/run_codex.py --tasks 5 --effort high
    python tools/claude/run_codex.py --tasks 4 11 --dry-run  # 只產生提示詞檔，不執行
    python tools/claude/run_codex.py --prompt-file docs/claude/drafts/codex-takeover-prompt.txt

找 codex 的順序：--codex-bin、環境變數 CODEX_BIN、PATH、Windows 上命令列工具的預設安裝位置、
Codex 桌面版留在使用者資料夾的那一份。都找不到時不會安裝，請改用 --dry-run 產生提示詞檔，由擁有者貼進 Codex。

沙箱只允許 read-only 或 workspace-write。這支工具不提供放寬沙箱的選項。
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_MODEL = "gpt-6.1-sol"
DEFAULT_EFFORT = "medium"
TASK_DIR = os.path.join("docs", "claude", "codex-tasks")
RUN_DIR = os.path.join("work", "codex", "_runs")


def task_file(root: str, n: int) -> str:
    hits = sorted(glob.glob(os.path.join(root, TASK_DIR, f"{n:02d}-*.txt")))
    if len(hits) != 1:
        raise SystemExit(f"找不到任務 {n} 的檔案（{TASK_DIR}/{n:02d}-*.txt）")
    return hits[0]


def read(path: str) -> str:
    with open(path, encoding="utf-8-sig") as fh:
        return fh.read().strip()


def build_prompt(root: str, tasks: list[int], prompt_file: str | None) -> str:
    if prompt_file:
        return read(os.path.join(root, prompt_file)) + "\n"
    parts = [read(task_file(root, 0))]
    parts += [read(task_file(root, n)) for n in tasks]
    names = "、".join(f"任務 {n}" for n in tasks)
    parts.append(f"這一次只做上面列出的{names}，照列出的順序做。做完更新 work/codex/REPORT.md，"
                 "最後的回覆用十行以內說明：做完哪些、產出檔案的路徑、需要擁有者決定的事。")
    return "\n\n".join(parts) + "\n"


def desktop_candidates(env: dict[str, str] | None = None) -> list[tuple[str, str]]:
    """PATH 以外可能有 codex 的地方，只看 Windows 使用者資料夾底下兩處，不看應用程式套件本身。"""
    env = os.environ if env is None else env
    local = env.get("LOCALAPPDATA", "")
    if not local:
        return []
    out: list[tuple[str, str]] = []
    cli = os.path.join(local, "Programs", "OpenAI", "Codex", "bin", "codex.exe")
    if os.path.isfile(cli):
        out.append((cli, "命令列工具的預設安裝位置"))
    copies = glob.glob(os.path.join(local, "OpenAI", "Codex", "bin", "*", "codex.exe"))
    copies.sort(key=os.path.getmtime, reverse=True)
    out += [(c, "桌面版在使用者資料夾留下的那一份（這個用法沒有官方說明，以 --check 的結果為準）") for c in copies[:1]]
    return out


def find_codex(codex_bin: str | None, env: dict[str, str] | None = None) -> tuple[str, str] | None:
    env = os.environ if env is None else env
    if codex_bin:
        return codex_bin, "--codex-bin 指定"
    if env.get("CODEX_BIN"):
        return env["CODEX_BIN"], "環境變數 CODEX_BIN 指定"
    on_path = shutil.which("codex", path=env.get("PATH"))
    if on_path:
        return on_path, "PATH"
    found = desktop_candidates(env)
    return found[0] if found else None


def codex_command(codex_bin: str | None) -> list[str]:
    hit = find_codex(codex_bin)
    if not hit:
        raise SystemExit("找不到 codex 指令。Codex 命令列工具沒有安裝，或不在 PATH 裡；只裝 Codex 桌面版時通常是這個情況。"
                         "這支工具不會安裝任何東西。請改用 --dry-run 產生提示詞檔，由擁有者貼進 Codex。")
    path, where = hit
    if where != "PATH":
        print(f"codex 來源：{where}")
    return [sys.executable, path] if path.lower().endswith(".py") else [path]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="專案根目錄")
    ap.add_argument("--tasks", type=int, nargs="*", default=[], help="任務編號，對應 docs/claude/codex-tasks 裡的檔名開頭")
    ap.add_argument("--prompt-file", help="改用這個檔案當整份提示詞（不加共用規則）")
    ap.add_argument("--model", default=DEFAULT_MODEL, help=f"Codex 模型，預設 {DEFAULT_MODEL}")
    ap.add_argument("--effort", default=DEFAULT_EFFORT, choices=["low", "medium", "high", "xhigh"],
                    help=f"推理強度，預設 {DEFAULT_EFFORT}")
    ap.add_argument("--sandbox", default="workspace-write", choices=["read-only", "workspace-write"])
    ap.add_argument("--timeout-min", type=float, default=0, help="超過這麼多分鐘就中止，0 表示不限")
    ap.add_argument("--codex-bin", help="codex 執行檔的路徑。沒給時依序找：環境變數 CODEX_BIN、PATH、命令列工具的預設安裝位置、桌面版留在使用者資料夾的那一份")
    ap.add_argument("--dry-run", action="store_true", help="只產生提示詞檔，不執行")
    ap.add_argument("--check", action="store_true", help="用一句話測試 codex 與模型是否可用")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except (AttributeError, ValueError):
        pass
    root = os.path.abspath(args.root)

    if args.check:
        prompt, label, sandbox = "只回答兩個字：正常\n", "check", "read-only"
    else:
        if not args.tasks and not args.prompt_file:
            ap.error("要給 --tasks、--prompt-file 或 --check")
        if any(n < 1 for n in args.tasks):
            ap.error("任務編號從 1 開始")
        prompt = build_prompt(root, args.tasks, args.prompt_file)
        label = "tasks-" + "-".join(str(n) for n in args.tasks) if args.tasks else "prompt"
        sandbox = args.sandbox

    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = os.path.join(root, RUN_DIR)
    os.makedirs(run_dir, exist_ok=True)
    base = os.path.join(run_dir, f"{stamp}-{label}")
    prompt_path, last_path, log_path = base + ".prompt.txt", base + ".last.txt", base + ".progress.txt"
    with open(prompt_path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(prompt)
    print(f"提示詞：{os.path.relpath(prompt_path, root)}（{len(prompt)} 字）")
    if args.dry_run:
        print("這是預演，沒有執行 codex。")
        return 0

    cmd = codex_command(args.codex_bin) + [
        "exec", "--sandbox", sandbox, "--model", args.model,
        "-c", f"model_reasoning_effort={args.effort}", "--cd", root, "-o", last_path, "-",
    ]
    print(f"模型 {args.model}，推理強度 {args.effort}，沙箱 {sandbox}")
    started = time.time()
    with open(log_path, "wb") as log:
        try:
            proc = subprocess.run(cmd, input=prompt.encode("utf-8"), stdout=subprocess.DEVNULL, stderr=log,
                                  cwd=root, timeout=args.timeout_min * 60 if args.timeout_min > 0 else None)
            code = proc.returncode
        except subprocess.TimeoutExpired:
            code = 124
            print(f"超過 {args.timeout_min:g} 分鐘，已中止。")
    minutes = (time.time() - started) / 60
    print(f"結束代碼 {code}，用時 {minutes:.1f} 分鐘")
    print(f"過程紀錄：{os.path.relpath(log_path, root)}（很長，需要時才讀）")
    if os.path.isfile(last_path):
        print(f"最後回覆：{os.path.relpath(last_path, root)}")
        with open(last_path, encoding="utf-8", errors="replace") as fh:
            lines = fh.read().strip().splitlines()
        print("\n".join(lines[:40]))
        if len(lines) > 40:
            print(f"（還有 {len(lines) - 40} 行在檔案裡）")
    elif code != 0:
        with open(log_path, encoding="utf-8", errors="replace") as fh:
            tail = fh.read().strip().splitlines()[-20:]
        print("沒有最後回覆。過程紀錄的最後幾行：")
        print("\n".join(tail))
    return code


if __name__ == "__main__":
    sys.exit(main())
