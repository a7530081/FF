"""Tests for doh_cul.py. Run: python -I -B -X utf8 tools/e27-doh-cul/test_doh_cul.py [--root R] [--data DIR]
Positive: the committed data equals a fresh build and the checker passes. Negatives mutate a COPY of the data (tmp dir) and must fail.
Engineering checks of data only; nothing was played in the client."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import doh_cul as M  # noqa: E402

ROOT = Path(sys.argv[sys.argv.index("--root") + 1]) if "--root" in sys.argv else M.repo_root()
DATA = Path(sys.argv[sys.argv.index("--data") + 1]) if "--data" in sys.argv else ROOT / "data/original-client/quests/e27-doh-CUL"
passed, failed = 0, []


def t(name, cond):
    global passed
    if cond:
        passed += 1
    else:
        failed.append(name)


def run(data):
    return M.check(ROOT, M.DEFAULT_EXD, M.DEFAULT_SCHEMA, data)


def mutate(fn):
    tmp = Path(tempfile.mkdtemp(prefix="dohcul-"))
    try:
        d = tmp / "e27-doh-CUL"
        shutil.copytree(DATA, d)
        fn(d)
        return run(d)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def edit(d, name, f):
    p = d / name
    o = json.loads(p.read_text("utf-8"))
    f(o)
    p.write_text(M.dump(o), encoding="utf-8", newline="\n")


# positive
r = run(DATA)
t("positive: check passes", not r.failed and r.passed > 150)
t("positive: no CUL quest is gate-free", all(q["gateFree"] is False for q in json.loads((DATA / "register.json").read_text("utf-8"))["quests"]))
t("positive: register.registered is empty", json.loads((DATA / "register.json").read_text("utf-8"))["registered"] == [])
# determinism
a = M.build(ROOT, M.DEFAULT_EXD, M.DEFAULT_SCHEMA)
b = M.build(ROOT, M.DEFAULT_EXD, M.DEFAULT_SCHEMA)
t("determinism: two builds equal", {k: M.dump(v) for k, v in a.items()} == {k: M.dump(v) for k, v in b.items()})
t("scope: 13 quest files + register", len(a) == 14 and all(f"{q}.json" in a for q in M.SCOPE))
# every hand-over item resolves to exactly one CraftType 7 recipe with the Item-sheet name
t("items: 16 hand-over items", sum(len(tr["items"]) for q in M.SCOPE for tr in a[f"{q}.json"]["handOver"]) == 16)
# negatives
t("neg: registering a gated quest fails", bool(mutate(lambda d: edit(d, "register.json", lambda o: o.update(registered=[65790]))).failed))
t("neg: wrong quest name fails", bool(mutate(lambda d: edit(d, "65791.json", lambda o: o.update(name="X"))).failed))
t("neg: wrong item name fails", bool(mutate(lambda d: edit(d, "65791.json", lambda o: o["handOver"][0]["items"][0].update(name="X"))).failed))
t("neg: enabled quest fails", bool(mutate(lambda d: edit(d, "65790.json", lambda o: o.update(enabled=True))).failed))
t("neg: missing file fails", bool(mutate(lambda d: (d / "65806.json").unlink()).failed))
t("neg: extra file fails", bool(mutate(lambda d: (d / "extra.json").write_text("{}", encoding="utf-8")).failed))
t("neg: stale register fails", bool(mutate(lambda d: edit(d, "register.json", lambda o: o["servedCapabilities"].append("x"))).failed))
# served-set parser
src = 'public static readonly IReadOnlySet<string> FrontServedCapabilities = new HashSet<string>(StringComparer.Ordinal) { "guild-join", "hand-over" };'
t("served_set parses and detects drift", M.served_set(src) == ["guild-join", "hand-over"] and M.served_set(src) != sorted(M.SERVED))
for f in failed:
    print("FAIL", f)
print(f"{passed} passed, {len(failed)} failed")
sys.exit(1 if failed else 0)
