#!/usr/bin/env python
"""E27 c5-sys-retainers offline check + rule-level replay. Runs no game, server, listener or packet.

No retainer packet is documented (docs/original-client-*-packets.md), so the replay is at the rule-message level:
it drives e27_retainers_rules and asserts the module only returns bag item operations (no container, no bytes).
Usage (repo root): python -I -B -X utf8 work/original-client-run/e27_retainers_test.py [--tables DIR] [--exd DIR]
"""
import argparse
import ast
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import e27_retainers_build as build  # noqa: E402
import e27_retainers_rules as rules  # noqa: E402

FAILS, N = [], [0]


def check(name, cond):
    N[0] += 1
    if not cond:
        FAILS.append(name)
        print("FAIL", name)


def refused(name, fn, exc=(ValueError, PermissionError)):
    try:
        fn()
    except exc:
        check(name, True)
        return
    check(name + " (not refused)", False)


def data_checks(tables, exd):
    committed = rules.CATALOG.read_text(encoding="utf8")
    rebuilt = build.dumps(build.build(tables, exd))
    check("committed ventures.json == rebuilt from TC sheets", committed == rebuilt)
    doc = json.loads(committed)
    items = build.jrows(tables, "Item")
    for k, v in doc["items"].items():
        check("item name verbatim %s" % k, items[int(k)][0] == v)
    cats = build.jrows(tables, "ClassJobCategory")
    for k, v in doc["categories"].items():
        check("category name verbatim %s" % k, cats[int(k)][0] == v["name"])
    t = {r[0]: dict(zip(doc["columns"]["RetainerTask"], r[1:])) for r in doc["tasks"]}
    nrm = {r[0]: dict(zip(doc["columns"]["RetainerTaskNormal"], r[1:])) for r in doc["normal"]}
    # Codex README claims, re-measured here (values MEASURED, names INFERRED)
    c1 = t[1]
    check("task 1 = cat 34 / lvl 1 / cost 1 / 60 min / Task 1 / not random",
          (c1["ClassJobCategory"], c1["RetainerLevel"], c1["VentureCost"], c1["MaxTimemin"], c1["Task"], c1["IsRandom"])
          == (34, 1, 1, 60, 1, False))
    n1 = nrm[1]
    check("normal 1 = item 5291 x 5/7/10/12/15",
          [n1["Item"]] + [n1["Quantity[%d]" % i] for i in range(5)] == [5291, 5, 7, 10, 12, 15])
    check("item 5291 name", doc["items"]["5291"] == items[5291][0] == "柔軟的粗皮")
    check("venture item 21072 探險幣", doc["ventureItem"] == {"id": 21072, "name": "探險幣"})
    check("1104 tasks / 125 random", len(doc["tasks"]) == 1104 and sum(1 for r in t.values() if r["IsRandom"]) == 125)
    check("open tasks have no unresolved column set", all(
        not any(t[i][u] for u in doc["unresolvedColumns"]) and not t[i]["IsRandom"] for i in doc["openTasks"]))
    check("open + closed = all", len(doc["openTasks"]) + len(doc["closedTasks"]) == len(doc["tasks"]))


def purity_checks():
    src = (HERE / "e27_retainers_rules.py").read_text(encoding="utf8")
    tree = ast.parse(src)
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            mods.add((node.module or "").split(".")[0])
    check("rules imports only json/os/pathlib (no socket/struct/front)", mods <= {"json", "os", "pathlib"})
    nums = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and type(n.value) is int}
    check("rules name no container id >= 10000", not any(v >= 10000 for v in nums))


def replay():
    os.environ.pop(rules.SWITCH, None)
    cat = rules.Catalog()
    refused("switch off -> Ventures refused", lambda: rules.Ventures(cat), PermissionError)
    os.environ[rules.SWITCH] = "1"
    v = rules.Ventures(cat)
    me = 0x10203040
    gla = rules.Retainer(7, me, 1, 1)           # 劍術士 Lv1
    miner = rules.Retainer(8, me, 16, 1)        # 採掘師 Lv1
    offered = v.offered(me, gla)
    check("task 1 offered to Lv1 劍術士", 1 in offered)
    check("no closed or random task offered", all(i in cat.open for i in offered) and 343 not in offered)
    check("task 1 not offered to 採掘師", 1 not in v.offered(me, miner))
    refused("other actor refused", lambda: v.send(0x99, gla, 1, 100, 5, 0, 0), PermissionError)
    refused("wrong class refused", lambda: v.send(me, miner, 1, 100, 5, 0, 0))
    refused("random task 343 refused", lambda: v.send(me, gla, 343, 100, 5, 0, 0))
    refused("no tokens refused", lambda: v.send(me, gla, 1, 100, 0, 0, 0))
    refused("level too low refused", lambda: v.send(me, gla, 2, 100, 5, 0, 0))
    refused("bool as int refused", lambda: v.send(me, gla, 1, True, 5, 0, 0))
    refused("bool task id refused", lambda: v.send(me, gla, True, 100, 5, 0, 0))
    ops, due = v.send(me, gla, 1, 100, 2, 0, 0)
    check("send debits one 探險幣, due = now + 60 min", ops == [("debit", 21072, 1)] and due == 100 + 3600)
    refused("second venture while active refused", lambda: v.send(me, gla, 1, 100, 2, 0, 0))
    s = gla.active[2]
    os.environ.pop(rules.SWITCH, None)
    refused("off during active venture", lambda: v.collect(me, gla, 3700, 0, lambda i, q: True, s), PermissionError)
    check("off leaves serial unchanged", gla.active[2] == s)
    os.environ[rules.SWITCH] = "1"
    refused("collect before due refused", lambda: v.collect(me, gla, 3699, 0, lambda i, q: True, s))
    refused("tier 5 refused", lambda: v.collect(me, gla, 3700, 5, lambda i, q: True, s))
    refused("tier missing refused", lambda: v.collect(me, gla, 3700, None, lambda i, q: True, s))
    refused("bag full refused", lambda: v.collect(me, gla, 3700, 4, lambda i, q: False, s))
    check("bag full keeps the venture", gla.active is not None and gla.active[2] == s)
    refused("bool serial refused", lambda: v.collect(me, gla, 3700, 0, lambda i, q: True, True))
    refused("stale serial refused", lambda: v.collect(me, gla, 3700, 0, lambda i, q: True, s + 1))
    got, xp = v.collect(me, gla, 3700, 2, lambda i, q: True, s)
    check("collect tier 2 = 10 x 柔軟的粗皮, xp reported 500", got == [("credit", 5291, 10)] and xp == 500)
    refused("duplicate collect refused", lambda: v.collect(me, gla, 3700, 2, lambda i, q: True, s))
    for op in ops + got:
        check("op is (kind, item, qty) only", len(op) == 3 and op[0] in ("debit", "credit") and op[1] in cat.items)
    check("inferred_tier helper (INFERRED) counts DoW thresholds of task 1", rules.inferred_tier(cat, 1, 11) == 2)
    os.environ.pop(rules.SWITCH, None)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tables", default=build.DEFAULT_TABLES)
    ap.add_argument("--exd", default=None)
    a = ap.parse_args()
    reg = json.loads(rules.CATALOG.with_name("register.json").read_bytes())
    check("registry and switch disabled", reg.get("enabled") is False and reg.get("register") == [] and
          reg["switch"] == {"env": rules.SWITCH, "enable": "1", "default": "off"})
    data_checks(a.tables, a.exd)
    purity_checks()
    replay()
    print("%d checks, %d failed" % (N[0], len(FAILS)))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
