"""Tests for tools/claude. Run from the repo root:  python -m unittest discover -s tools/claude/tests -v"""
from __future__ import annotations

import datetime as dt
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import _common  # noqa: E402
import backup_save  # noqa: E402
import find_hardcoded_paths  # noqa: E402
import patch_audit  # noqa: E402
import folder_sizes  # noqa: E402
import precommit_report  # noqa: E402
import run_codex  # noqa: E402
import unlock_rank  # noqa: E402
import unlock_sim  # noqa: E402
import validate_mob_data  # noqa: E402


# Built from pieces so this file never contains a user-folder path or a secret-looking literal,
# which would make the upload check flag its own tests.
USERS = "Us" + "ers"
WIN_USER = "C:\\" + USERS + "\\somebody"
SECRET_LINE = "TOK" + "EN = " + '"abcdefgh' + '12345678"'


def write(path: str, data: str | bytes) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    mode = "wb" if isinstance(data, bytes) else "w"
    kw = {} if isinstance(data, bytes) else {"encoding": "utf-8"}
    with open(path, mode, **kw) as fh:
        fh.write(data)


def slurp(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def link_or_skip(test: unittest.TestCase, target: str, link: str) -> None:
    """Windows needs a privilege to create symlinks; skip there when it is missing."""
    try:
        os.symlink(target, link)
    except (OSError, NotImplementedError):
        test.skipTest("這台電腦不允許建立符號連結")


def quiet(fn, *a, **k):
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = fn(*a, **k)
    return rc, buf.getvalue()


class CommonTests(unittest.TestCase):
    def test_redact_user_spellings(self):
        for raw in (WIN_USER + "\\Documents\\x", f"C:/{USERS}/somebody/x", f"C:\\\\{USERS}\\\\somebody\\\\x",
                    f"/c/{USERS}/somebody/x", f"/mnt/c/{USERS}/somebody/x"):
            red = _common.redact_user(raw)
            self.assertNotIn("somebody", red, raw)
            self.assertIn(_common.USER_PLACEHOLDER, red)
        self.assertEqual(_common.redact_user(r"D:\Download\remake"), r"D:\Download\remake")

    def test_tree_size_skips_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "a", "f.txt"), "12345")
            write(os.path.join(tmp, "outside", "big.bin"), b"x" * 1000)
            link_or_skip(self, os.path.join(tmp, "outside"), os.path.join(tmp, "a", "link"))
            size, files, links = _common.tree_size(os.path.join(tmp, "a"))
            self.assertEqual((size, files, len(links)), (5, 1, 1))

    def test_read_text_rejects_binary(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "b.bin")
            write(p, b"\x00\x01\x02abc")
            self.assertIsNone(_common.read_text(p))
            q = os.path.join(tmp, "t.txt")
            write(q, "繁體中文")
            self.assertEqual(_common.read_text(q), "繁體中文")


class PrecommitTests(unittest.TestCase):
    def make_repo(self, tmp: str) -> None:
        subprocess.run(["git", "init", "-q", tmp], check=True)
        write(os.path.join(tmp, ".gitignore"), "state/\n*.log\n")
        write(os.path.join(tmp, "src", "ok.cs"), "class A {}\n")
        write(os.path.join(tmp, "state", "save.json"), "{}")
        write(os.path.join(tmp, "run.log"), "x")

    def test_clean_repo_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_repo(tmp)
            report, blocking = precommit_report.build_report(tmp, 20, True)
            self.assertFalse(blocking, report)
            self.assertIn("src", report)
            self.assertIn("state/", report)
            self.assertNotIn("save.json", report)

    def test_flags_forbidden_secret_big_and_user_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_repo(tmp)
            write(os.path.join(tmp, "work", "x", "game.exe"), b"MZ")
            write(os.path.join(tmp, "data", "table.json"), "{}")
            write(os.path.join(tmp, "tools", "cfg.py"), SECRET_LINE + '\nP = r"' + WIN_USER + '\\x"\n')
            write(os.path.join(tmp, "docs", "big.txt"), "a" * (1024 * 1024 + 10))
            report, blocking = precommit_report.build_report(tmp, 1, False)
            self.assertTrue(blocking)
            self.assertIn("work/x/game.exe（副檔名 .exe）", report)
            self.assertIn("data/table.json（資料夾 data/）", report)
            self.assertIn("tools/cfg.py：寫死的密碼或權杖 1 處", report)
            self.assertIn("docs/big.txt", report)
            self.assertNotIn("somebody", report)
            self.assertNotIn("abcdefgh12345678", report)
            self.assertIn("內容含 Windows 使用者資料夾路徑的檔案：1 個", report)

    def test_cjk_filename(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_repo(tmp)
            write(os.path.join(tmp, "docs", "進度.md"), "ok")
            report, _ = precommit_report.build_report(tmp, 20, False)
            self.assertIn("會被提交的檔案：3 個", report)


class PathScanTests(unittest.TestCase):
    def test_finds_and_classifies(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = os.path.join(tmp, "remake")
            write(os.path.join(root, "tools", "a.ps1"),
                  '$root = "D:\\Download\\remake\\data"\n$pack = "E:\\assets\\nj4h96\\x"\n'
                  '$doc = "' + WIN_USER + '\\Documents\\My Games"\n$url = "https://example.com/a/b"\n')
            write(os.path.join(root, "src", "b.json"), '{"p": "D:\\\\Download\\\\remake\\\\state"}\n')
            write(os.path.join(root, "work", "c.sh"), 'cd /d/Download/remake/work\nX=$HOME/x\n')
            write(os.path.join(root, "bin", "skip.txt"), "D:\\skipped\\dir")
            write(os.path.join(root, "logs", "skip.txt"), "D:\\skipped\\dir")
            rows = find_hardcoded_paths.scan(root, find_hardcoded_paths.DEFAULT_EXCLUDES,
                                             dict(find_hardcoded_paths.DEFAULT_MARKS), ["remake"])
            got = {(r["file"], r["line"], r["target"]) for r in rows}
            self.assertIn(("tools/a.ps1", 1, "專案自己"), got)
            self.assertIn(("tools/a.ps1", 2, "素材包"), got)
            self.assertIn(("tools/a.ps1", 3, "使用者資料夾"), got)
            self.assertIn(("src/b.json", 1, "專案自己"), got)
            self.assertIn(("work/c.sh", 1, "專案自己"), got)
            self.assertIn(("work/c.sh", 2, "使用者資料夾"), got)
            self.assertFalse([r for r in rows if "example.com" in r["path"] or "skip" in r["file"]])
            text = find_hardcoded_paths.render(rows)
            self.assertNotIn("somebody", text)


class FolderSizeTests(unittest.TestCase):
    def test_sizes_links_and_refs(self):
        with tempfile.TemporaryDirectory() as tmp:
            write(os.path.join(tmp, "work", "old", "a.bin"), b"x" * 300)
            write(os.path.join(tmp, "work", "new", "b.bin"), b"x" * 100)
            write(os.path.join(tmp, "src", "use.cs"), 'var p = "work/old/a.bin";\n')
            write(os.path.join(tmp, "elsewhere", "game", "big.bin"), b"x" * 5000)
            link_or_skip(self, os.path.join(tmp, "elsewhere", "game"), os.path.join(tmp, "work", "new", "game"))
            write(os.path.join(tmp, "cands.txt"), "# c\nwork/old\nwork/missing\n")
            out = os.path.join(tmp, "report.md")
            rc, _ = quiet(folder_sizes.main, ["--root", tmp, "--deep", "work", "--refs",
                                              os.path.join(tmp, "cands.txt"), "--scan", "src", "--out", out])
            self.assertEqual(rc, 0)
            text = slurp(out)
            self.assertIn("| 300 B | 1 | work/old/ |", text)
            self.assertIn("| 100 B | 1 | work/new/ |", text)
            self.assertIn("work/new/game →", text)
            self.assertIn("| work/old | 300 B | 1 | src/use.cs |", text)
            self.assertIn("| work/missing | 不存在 | 0 |", text)


class BackupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "proj")
        self.dest = os.path.join(self.tmp.name, "backups")
        write(os.path.join(self.root, "state", "original-client", "a.dat"), b"abc")
        write(os.path.join(self.root, "state", "original-client", "sub", "b.dat"), b"defgh")

    def tearDown(self):
        self.tmp.cleanup()

    def snapshot(self):
        src = os.path.join(self.root, "state", "original-client")
        return sorted((p, os.path.getsize(os.path.join(src, p)), os.path.getmtime(os.path.join(src, p)))
                      for p, _ in backup_save.list_files(src)[0])

    def test_dry_run_changes_nothing(self):
        rc, out = quiet(backup_save.run, self.root, "state/original-client", self.dest, 10, False)
        self.assertEqual(rc, 0)
        self.assertIn("預演", out)
        self.assertFalse(os.path.exists(self.dest))

    def test_apply_copies_verifies_and_prunes(self):
        before = self.snapshot()
        base = dt.datetime(2026, 12, 11, 20, 0, 0)
        for i in range(4):
            rc, out = quiet(backup_save.run, self.root, "state/original-client", self.dest, 3, True,
                            base + dt.timedelta(minutes=i))
            self.assertEqual(rc, 0, out)
        write(os.path.join(self.dest, "unrelated", "keep.txt"), "x")
        kept = sorted(os.listdir(self.dest))
        self.assertEqual(kept, ["original-client-20261211-200100", "original-client-20261211-200200",
                                "original-client-20261211-200300", "unrelated"])
        with open(os.path.join(self.dest, kept[-2], "sub", "b.dat"), "rb") as fh:
            self.assertEqual(fh.read(), b"defgh")
        self.assertEqual(before, self.snapshot())

    def test_refuses_dest_inside_project_and_missing_source(self):
        rc, out = quiet(backup_save.run, self.root, "state/original-client",
                        os.path.join(self.root, "work", "bk"), 10, True)
        self.assertEqual(rc, 2)
        self.assertIn("專案資料夾裡面", out)
        rc, _ = quiet(backup_save.run, self.root, "state/nope", self.dest, 10, True)
        self.assertEqual(rc, 2)


class MobDataTests(unittest.TestCase):
    def test_examples_pass(self):
        rc, out = quiet(validate_mob_data.main, ["--self-test"])
        self.assertEqual(rc, 0, out)

    def good(self):
        skills = {"damage_tiers": {"light": 10}, "skills": [
            {"id": 351, "name": "甲", "cast_seconds": 3.0, "shape": "circle", "range": 6,
             "damage_tier": "light", "basis": {"range": "MEASURED-static", "damage_tier": "INFERRED"}}]}
        timeline = {"content_id": 4, "territory": 1036, "boss": {"name": "乙"}, "phases": [{"name": "p1"}],
                    "expect": {"retreat_hp_below": 50},
                    "entries": [{"when": {"t": 5}, "skill": 351, "target": "self", "basis": "INFERRED"},
                                {"when": {"hp_below": 50}, "retreat": True, "basis": "INFERRED"}]}
        return skills, timeline

    def run_on(self, skills, timeline):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = os.path.join(tmp, "s.json"), os.path.join(tmp, "t.json")
            write(a, json.dumps(skills, ensure_ascii=False))
            write(b, json.dumps(timeline, ensure_ascii=False))
            return validate_mob_data.validate([a, b])

    def test_good_data(self):
        self.assertEqual(self.run_on(*self.good()), [])

    def test_catches_errors(self):
        skills, timeline = self.good()
        skills["skills"][0]["range"] = None                      # missing range without OPEN
        skills["skills"][0]["basis"]["damage_tier"] = "MEASURED"  # tier is a design choice
        skills["skills"].append({"id": 556, "name": "丙", "cast_seconds": 3.5, "shape": "cone", "range": 8,
                                 "basis": {"range": "猜的"}})      # no angle, bad label
        timeline["entries"][0]["skill"] = 999                    # unknown skill
        timeline["entries"][1]["when"] = {"hp_below": 40}        # retreat threshold moved
        timeline["entries"].append({"when": {"t": 1, "every": 2}, "skill": 351, "basis": "OPEN"})
        errs = "\n".join(self.run_on(skills, timeline))
        for needle in ("需要 range", "不能標成 MEASURED", "需要 0 到 360 之間的 angle", "猜的",
                       "技能 999 不在技能表裡", "預期在血量 50% 撤退一次", "剛好一種觸發條件"):
            self.assertIn(needle, errs)

    def test_open_basis_allows_null_range(self):
        skills, timeline = self.good()
        skills["skills"][0]["range"] = None
        skills["skills"][0]["basis"]["range"] = "OPEN"
        self.assertEqual(self.run_on(skills, timeline), [])


FAKE_CODEX = r'''
import sys, json
args = sys.argv[1:]
prompt = sys.stdin.buffer.read().decode("utf-8")
out = args[args.index("-o") + 1]
sys.stderr.write("progress line\n")
if "--model" in args and args[args.index("--model") + 1] == "bad-model":
    sys.stderr.write("unknown model\n"); sys.exit(3)
with open(out, "w", encoding="utf-8") as fh:
    fh.write(json.dumps({"args": args, "prompt": prompt}, ensure_ascii=False))
'''


class RunCodexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        tdir = os.path.join(self.root, "docs", "claude", "codex-tasks")
        write(os.path.join(tdir, "00-common-rules.txt"), "共用規則內容")
        write(os.path.join(tdir, "01-inventory.txt"), "任務 1：盤點")
        write(os.path.join(tdir, "02-baseline.txt"), "任務 2：基線")
        self.fake = os.path.join(self.root, "fake_codex.py")
        write(self.fake, FAKE_CODEX)

    def tearDown(self):
        self.tmp.cleanup()

    def runs(self):
        d = os.path.join(self.root, "work", "codex", "_runs")
        return sorted(os.listdir(d)) if os.path.isdir(d) else []

    def test_dry_run_writes_prompt_only(self):
        rc, out = quiet(run_codex.main, ["--root", self.root, "--tasks", "1", "2", "--dry-run"])
        self.assertEqual(rc, 0)
        files = self.runs()
        self.assertEqual(len(files), 1)
        text = slurp(os.path.join(self.root, "work", "codex", "_runs", files[0]))
        self.assertTrue(text.startswith("共用規則內容\n\n任務 1：盤點\n\n任務 2：基線"))
        self.assertIn("只做上面列出的任務 1、任務 2", text)

    def test_runs_codex_with_model_effort_and_stdin(self):
        rc, out = quiet(run_codex.main, ["--root", self.root, "--tasks", "2", "--effort", "high",
                                         "--codex-bin", self.fake])
        self.assertEqual(rc, 0, out)
        last = [f for f in self.runs() if f.endswith(".last.txt")][0]
        got = json.loads(slurp(os.path.join(self.root, "work", "codex", "_runs", last)))
        a = got["args"]
        self.assertEqual(a[0], "exec")
        self.assertEqual(a[a.index("--model") + 1], "gpt-6.1-sol")
        self.assertEqual(a[a.index("--sandbox") + 1], "workspace-write")
        self.assertIn("model_reasoning_effort=high", a)
        self.assertEqual(a[-1], "-")
        self.assertIn("任務 2：基線", got["prompt"])
        self.assertNotIn("任務 1：盤點", got["prompt"])

    def test_failure_shows_log_tail_and_code(self):
        rc, out = quiet(run_codex.main, ["--root", self.root, "--tasks", "1", "--model", "bad-model",
                                         "--codex-bin", self.fake])
        self.assertEqual(rc, 3)
        self.assertIn("unknown model", out)

    def test_check_uses_read_only(self):
        rc, out = quiet(run_codex.main, ["--root", self.root, "--check", "--codex-bin", self.fake])
        self.assertEqual(rc, 0)
        last = [f for f in self.runs() if f.endswith(".last.txt")][0]
        got = json.loads(slurp(os.path.join(self.root, "work", "codex", "_runs", last)))
        self.assertEqual(got["args"][got["args"].index("--sandbox") + 1], "read-only")

    def test_no_danger_sandbox_option(self):
        with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
            quiet(run_codex.main, ["--root", self.root, "--tasks", "1", "--sandbox", "danger-full-access"])

    def test_find_codex_order(self):
        local = os.path.join(self.root, "AppData", "Local")
        env = {"PATH": os.path.join(self.root, "nowhere"), "LOCALAPPDATA": local}
        self.assertIsNone(run_codex.find_codex(None, env))
        old = os.path.join(local, "OpenAI", "Codex", "bin", "aaa", "codex.exe")
        new = os.path.join(local, "OpenAI", "Codex", "bin", "bbb", "codex.exe")
        write(old, "x")
        write(new, "x")
        os.utime(old, (1000, 1000))
        os.utime(new, (2000, 2000))
        path, where = run_codex.find_codex(None, env)
        self.assertEqual(path, new)
        self.assertIn("桌面版", where)
        cli = os.path.join(local, "Programs", "OpenAI", "Codex", "bin", "codex.exe")
        write(cli, "x")
        self.assertEqual(run_codex.find_codex(None, env)[0], cli)
        self.assertEqual(run_codex.find_codex(None, dict(env, CODEX_BIN="C:/x/codex.exe"))[1], "環境變數 CODEX_BIN 指定")
        self.assertEqual(run_codex.find_codex(self.fake, env), (self.fake, "--codex-bin 指定"))

    def test_missing_codex_message_points_to_dry_run(self):
        env = {"PATH": os.path.join(self.root, "nowhere")}
        saved = dict(os.environ)
        os.environ.clear()
        os.environ.update(env)
        try:
            with self.assertRaises(SystemExit) as cm:
                quiet(run_codex.main, ["--root", self.root, "--tasks", "1"])
        finally:
            os.environ.clear()
            os.environ.update(saved)
        self.assertIn("--dry-run", str(cm.exception))


class UnlockRankTests(unittest.TestCase):
    def q(self, qid, requires=(), missing=(), kind="main", live=False):
        return {"id": qid, "name": f"q{qid}", "kind": kind, "requires": list(requires),
                "missing": list(missing), "live_verified": live}

    def test_reachable_needs_whole_chain(self):
        res = unlock_rank.analyse([self.q(1, missing=["a"]), self.q(2, [1]), self.q(3, [2])], {})
        self.assertEqual(res["totals"]["playable"], 2)
        self.assertEqual(res["totals"]["reachable"], 0)
        self.assertEqual(res["order"][0]["token"], "a")
        self.assertEqual(res["order"][0]["reachable_after"], 3)
        self.assertEqual(res["walls"][0]["id"], 1)
        self.assertEqual(res["walls"][0]["behind"], 2)

    def test_order_prefers_bigger_gain(self):
        quests = [self.q(1, missing=["small"]), self.q(2, [1]),
                  self.q(10, missing=["big"]), self.q(11, [10]), self.q(12, [11]), self.q(13, [12])]
        order = [s["token"] for s in unlock_rank.analyse(quests, {})["order"]]
        self.assertEqual(order, ["big", "small"])

    def test_weight_changes_order(self):
        quests = [self.q(1, missing=["m"], kind="main"),
                  self.q(10, missing=["c"], kind="class"), self.q(11, [10], kind="class")]
        self.assertEqual(unlock_rank.analyse(quests, {})["order"][0]["token"], "c")
        self.assertEqual(unlock_rank.analyse(quests, {"main": 5})["order"][0]["token"], "m")

    def test_pair_needed_is_marked(self):
        quests = [self.q(1, missing=["a", "b"]), self.q(2, [1])]
        res = unlock_rank.analyse(quests, {})
        self.assertEqual(len(res["order"]), 2)
        self.assertFalse(res["order"][0]["alone"])
        self.assertEqual(res["order"][1]["reachable_after"], 2)
        only = {r["token"]: r["only_blocker"] for r in res["tokens"]}
        self.assertEqual(only, {"a": 0, "b": 0})

    def test_unknown_prerequisite_counts_as_done(self):
        res = unlock_rank.analyse([self.q(2, [999])], {})
        self.assertEqual(res["totals"]["reachable"], 1)
        self.assertEqual(res["unknown_requires"], [{"quest": 2, "requires": 999}])

    def test_cycle_reported_not_hung(self):
        res = unlock_rank.analyse([self.q(1, [2]), self.q(2, [1]), self.q(3)], {})
        self.assertEqual(res["totals"]["reachable"], 1)
        self.assertEqual(res["never_reachable"], [1, 2])

    def test_cli_writes_report_and_json(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "quests.json")
            write(src, json.dumps({"quests": [self.q(1, missing=["過場動畫"]), self.q(2, [1], live=True)]},
                                  ensure_ascii=False))
            out, js = os.path.join(d, "o", "rank.md"), os.path.join(d, "o", "rank.json")
            rc, _ = quiet(unlock_rank.main, [src, "--out", out, "--json", js])
            self.assertEqual(rc, 0)
            self.assertIn("| 1 | 過場動畫 | 2 | 2 |", slurp(out))
            self.assertEqual(json.loads(slurp(js))["totals"]["live_verified"], 1)

    def test_bad_input_returns_2(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "quests.json")
            write(src, json.dumps({"quests": [{"id": 1}, {"id": 1}]}))
            with redirect_stderr(io.StringIO()) as err:
                rc, _ = quiet(unlock_rank.main, [src])
            self.assertEqual(rc, 2)
            self.assertIn("重複", err.getvalue())

    def test_example_file_loads(self):
        here = os.path.dirname(os.path.abspath(unlock_rank.__file__))
        quests = unlock_rank.load(os.path.join(here, "examples", "unlock", "quests.example.json"))
        self.assertEqual(unlock_rank.analyse(quests, {})["totals"]["quests"], 8)


class PatchAuditTests(unittest.TestCase):
    """A throw-away repository with four patches: one applies alone, one is already in,
    one needs the first, and one needs the first but is in no recorded order."""

    def git(self, *args):
        return subprocess.run(["git", "-C", self.repo] + list(args), check=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.decode()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        self.git("init", "-q")
        self.git("config", "user.email", "t@example.invalid")
        self.git("config", "user.name", "t")
        self.git("config", "core.autocrlf", "false")
        write(os.path.join(self.repo, "src/a.txt"), "one\ntwo\nthree\n")
        self.git("add", "src/a.txt")
        self.git("commit", "-q", "-m", "base")

        def make(new_text, name, keep=False):
            write(os.path.join(self.repo, "src/a.txt"), new_text)
            diff = self.git("diff")
            write(os.path.join(self.repo, "props", name), diff.encode())
            if not keep:
                self.git("checkout", "-q", "--", "src/a.txt")

        make("one\ntwo\nthree\nfour\n", "p0/done.patch", keep=True)      # committed below: already in
        self.git("add", "src/a.txt")
        self.git("commit", "-q", "-m", "four")
        make("one\nTWO\nthree\nfour\n", "p1/first.patch", keep=True)      # applies alone
        self.git("add", "src/a.txt")
        base_two = "one\nTWO\nthree\nfour\n"
        make("one\nTWO!\nthree\nfour\n", "p2/second.patch", keep=True)    # needs first (diff vs index)
        write(os.path.join(self.repo, "src/a.txt"), base_two)
        make("one\nTWO?\nthree\nfour\n", "p3/orphan.patch", keep=True)    # needs first, no recorded order
        self.git("reset", "-q", "--hard")
        write(os.path.join(self.repo, "props/p2/apply-order.md"),
              "# order\n\n1. [first](../p1/first.patch)\n2. [second](second.patch)\n")
        write(os.path.join(self.repo, "props/p2/verified.json"), json.dumps({"patches": ["p1/first.patch", "p2/second.patch"]}))
        self.git("add", "props")
        self.git("commit", "-q", "-m", "proposals")

    def tearDown(self):
        self.tmp.cleanup()

    def test_categories_orders_and_no_side_effects(self):
        before = self.git("status", "--porcelain")
        r = patch_audit.run(self.repo, "HEAD", "props")
        cats = r["categories"]
        self.assertEqual(cats["props/p0/done.patch"], "applied")
        self.assertEqual(cats["props/p1/first.patch"], "direct")
        self.assertEqual(cats["props/p2/second.patch"], "stacked")
        self.assertEqual(cats["props/p3/orphan.patch"], "stacked")
        self.assertEqual(r["counts"], {"direct": 1, "ws": 0, "applied": 1, "stacked": 2})
        self.assertTrue(r["stacks"] and all(s["result"] == {"clean": 2} for s in r["stacks"]))
        self.assertEqual(r["stackedCoverage"]["replayed"], ["props/p2/second.patch"])
        self.assertEqual(r["stackedCoverage"]["no-recorded-order"], ["props/p3/orphan.patch"])
        self.assertEqual(self.git("status", "--porcelain"), before)
        self.assertIn("in no recorded order: 1", patch_audit.to_md(r))

    def test_commit_order_keeps_what_stacks(self):
        r = patch_audit.run(self.repo, "HEAD", "props", commit_order=["props/"])
        f = r["commitOrder"][0]
        self.assertEqual(f["candidates"], 3)
        self.assertEqual(f["placed"], ["props/p1/first.patch", "props/p2/second.patch"])
        self.assertEqual(f["left"], ["props/p3/orphan.patch"])
        self.assertEqual(r["presence"]["props/p3/orphan.patch"]["targetFilesAbsent"], 0)
        self.assertIn("Replay in commit order: props/", patch_audit.to_md(r))


class UnlockSimTests(unittest.TestCase):
    def quests(self):
        def q(i, state, station, pre=(), tokens=(), kind="main"):
            return {"id": i, "name": "q%d" % i, "kind": kind, "level": station, "cities": {"uldah": station, "gridania": station, "limsa": station},
                    "state": state, "closedTokens": list(tokens), "prerequisites": list(pre), "prerequisiteJoin": "all",
                    "inPlayableJson": state.startswith("playable-"), "definitionFile": None}
        return [q(1, "playable-live-verified", 1), q(2, "waiting-capability:a", 2, [1], ["a"]),
                q(3, "playable-untested", 3, [2]), q(4, "waiting-capability:a,b", 4, [3], ["a", "b"]),
                q(5, "missing-data", 5, [4]), q(6, "needs-live-measurement", 6, [5])]

    def test_prefix_and_reach_follow_opened_tokens(self):
        qs = self.quests()
        lines = {c: unlock_sim.city_line(qs, c) for c in unlock_sim.CITIES}
        base = unlock_sim.scenario(qs, lines, frozenset(), False)
        self.assertEqual(base["cities"]["uldah"]["all"]["stations"], 1)
        self.assertEqual(base["cities"]["uldah"]["all"]["blockers"][0]["id"], 2)
        self.assertEqual(base["naturallyReachable"], 1)
        a = unlock_sim.scenario(qs, lines, frozenset(["a"]), False)
        self.assertEqual((a["cities"]["limsa"]["all"]["stations"], a["freedWaiting"], a["naturallyReachable"]), (3, 1, 3))
        ab = unlock_sim.scenario(qs, lines, frozenset(["a", "b"]), True)
        self.assertEqual(ab["cities"]["gridania"]["all"]["stations"], 4)   # missing-data never passes, even in the wide count
        self.assertEqual(ab["cities"]["gridania"]["all"]["blockers"][0]["state"], "missing-data")

    def test_greedy_takes_the_token_that_extends_the_line_first(self):
        qs = self.quests()
        lines = {c: unlock_sim.city_line(qs, c) for c in unlock_sim.CITIES}
        steps = unlock_sim.greedy(qs, lines, ["a", "b"], False)
        self.assertEqual([t for t, _ in steps], ["a", "b"])

    def test_assume_treats_named_quests_as_passable(self):
        with tempfile.TemporaryDirectory() as root:
            write(os.path.join(root, "work/e27/lanes/arr-quest-status-v2.json"),
                  json.dumps({"date": "x", "servedCapabilities": [], "quests": self.quests()}))
            js = os.path.join(root, "o.json")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(unlock_sim.main(["--root", root, "--assume", "2,4,5", "--json", js]), 0)
            with open(js, encoding="utf-8") as fh:
                r = json.load(fh)
            self.assertEqual([a["id"] for a in r["assumed"]], [2, 4, 5])
            self.assertEqual(r["scenarios"]["strict"]["base"]["cities"]["uldah"]["all"]["stations"], 5)
            self.assertEqual(r["scenarios"]["strict"]["base"]["cities"]["uldah"]["all"]["blockers"][0]["id"], 6)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(unlock_sim.main(["--root", root, "--json", js]), 0)   # the assumption does not leak into the next run
            with open(js, encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["scenarios"]["strict"]["base"]["cities"]["uldah"]["all"]["stations"], 1)

    def test_tree_overlay_reclassifies_and_cli_writes(self):
        with tempfile.TemporaryDirectory() as root:
            qs = self.quests()
            write(os.path.join(root, "work/e27/lanes/arr-quest-status-v2.json"),
                  json.dumps({"date": "x", "servedCapabilities": ["cutscene"], "quests": qs}))
            write(os.path.join(root, "data/original-client/quests/playable.json"), json.dumps({"quests": [{"questId": 1}, {"questId": 3}]}))
            write(os.path.join(root, "data/original-client/quests/e27-x/5.json"),
                  json.dumps({"questId": 5, "level": 9, "capabilities": ["cutscene", "b"], "gates": []}))
            new, changes = unlock_sim.tree_overlay(qs, root, ["cutscene"])
            self.assertEqual(changes[0]["to"], "waiting-capability:b")
            self.assertEqual(qs[4]["state"], "missing-data")                 # the input list is not modified
            md, js = os.path.join(root, "o.md"), os.path.join(root, "o.json")
            with redirect_stdout(io.StringIO()):
                rc = unlock_sim.main(["--root", root, "--tree-overlay", "--md", md, "--json", js])
            self.assertEqual(rc, 0)
            with open(js, encoding="utf-8") as fh:
                r = json.load(fh)
            self.assertEqual(r["scenarios"]["strict"]["all"]["cities"]["uldah"]["all"]["stations"], 5)
            self.assertEqual(r["playableDrift"]["playableNow"], 2)
            with open(md, encoding="utf-8") as fh:
                self.assertIn("能力放行模擬", fh.read())


if __name__ == "__main__":
    unittest.main()
