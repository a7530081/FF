#!/usr/bin/env python
"""E27 c5-sys-retainers: derive the venture (探索委託) catalogue from the read-only TC sheets.

DATA ONLY. Runs nothing, opens no socket, writes only the --out file.
Inputs (read-only, already extracted; nothing is rescanned):
  <exd>/RetainerTask*.exh/.exd             TC named_tables export (default: E27_EXD or TC named_tables/exd)
  <tables>/Item.json ClassJobCategory.json ClassJob.json RetainerTask*.json
                                           second export used for names and a value cross-check
                                           (default nj4h96/tables, env E27_TABLES)
Column NAMES are INFERRED (community EXDSchema names as carried by the R10 clue package; the package itself says
"schema_semantics_are_community_inferences"). Column index/type/offset triples are hardcoded below and asserted
against each EXH, so a layout drift stops the build. Values are MEASURED sheet cells.

Usage (repo root):  python -I -B -X utf8 work/original-client-run/e27_retainers_build.py --out <file> [--tables DIR] [--exd DIR]
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "store"))
import exdio  # noqa: E402

SCHEMA = "e27-sys-retainers/1/ventures"
DEFAULT_TABLES = Path(os.environ.get("E27_TABLES") or ROOT.parent / "nj4h96/tables")
TC = Path(os.environ.get("E27_TC") or ROOT.parent / "FINAL FANTASY XIV TC")
DEFAULT_EXD = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or TC / "素材提取/named_tables/exd")

# (name, column index, type code, offset). Names INFERRED; triples MEASURED against the EXH by layout().
COLUMNS = {
    "RetainerTask": [
        ("IsRandom", 0, 25, 24), ("ClassJobCategory", 1, 3, 20), ("RetainerLevel", 2, 3, 21),
        ("Unknown0", 3, 5, 4), ("RetainerTaskParameter", 4, 5, 6), ("VentureCost", 5, 5, 8),
        ("MaxTimemin", 6, 5, 10), ("Experience", 7, 6, 0), ("RequiredItemLevel", 8, 5, 12),
        ("ConditionParam0", 9, 3, 22), ("ConditionParam1", 10, 3, 23), ("RequiredGathering", 11, 5, 14),
        ("Unknown1", 12, 5, 16), ("Task", 13, 5, 18)],
    "RetainerTaskNormal": [
        ("Item", 0, 6, 0), ("Quantity[0]", 1, 3, 8), ("Quantity[1]", 2, 3, 9), ("Quantity[2]", 3, 3, 10),
        ("Quantity[3]", 4, 3, 11), ("Quantity[4]", 5, 3, 12), ("GatheringLog", 6, 4, 4), ("FishingLog", 7, 4, 6)],
    "RetainerTaskParameter": [
        ("ItemLevelDoW[%d]" % i, i, 4, 2 * i) for i in range(4)] + [
        ("PerceptionDoL[%d]" % i, 4 + i, 4, 8 + 2 * i) for i in range(4)] + [
        ("PerceptionFSH[%d]" % i, 8 + i, 4, 16 + 2 * i) for i in range(4)],
    "RetainerTaskRandom": [("Name", 0, 0, 0), ("Requirement", 1, 4, 4)],
}
# Columns whose meaning the clue schema itself marks unresolved, or whose use is not known: a task with any nonzero
# value here stays CLOSED (not offered by the rules) until a live measurement explains it.
UNRESOLVED = ("Unknown0", "ConditionParam0", "ConditionParam1", "Unknown1")
VENTURE_ITEM = 21072  # 探險幣; that VentureCost is paid in this item is INFERRED (open-retainer: quest reward 探險幣 x6)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def layout(sheet, exd):
    h = exdio.Exh(sheet, exd)
    for name, idx, t, off in COLUMNS[sheet]:
        if h.cols[idx] != (t, off):
            raise SystemExit("layout drift %s.%s col %d: exh %r != %r" % (sheet, name, idx, h.cols[idx], (t, off)))
    if len(h.cols) != len(COLUMNS[sheet]):
        raise SystemExit("column count drift %s: %d" % (sheet, len(h.cols)))
    return h


def sheet_rows(sheet, exd):
    h = layout(sheet, exd)
    out, files = {}, {}
    p = Path(exd) / (sheet + ".exh")
    files[p.name] = sha(p)
    for start, _ in h.pages:
        _, path, _, rows = exdio.load_page(sheet, start, root=exd)
        files[Path(path).name] = sha(path)
        for key, _, _, _, body in rows:
            out[key] = [exdio.read_col(h, body, c[1], 0) for c in COLUMNS[sheet]]
    return out, files


def jrows(tables, name):
    with open(os.path.join(tables, name + ".json"), encoding="utf8") as f:
        d = json.load(f)
    return {r[0]: r[1:] for r in d["rows"]}


def build(tables=DEFAULT_TABLES, exd=None):
    exd = exd or str(DEFAULT_EXD)
    sources, data = {}, {}
    for sheet in COLUMNS:
        data[sheet], files = sheet_rows(sheet, exd)
        sources.update(files)
        # second export cross-check: the nj4h96 JSON rows carry the cells in column-index order
        second = jrows(tables, sheet)
        if set(second) != set(data[sheet]):
            raise SystemExit("row set differs between exports: " + sheet)
        for key, vals in data[sheet].items():
            for (name, idx, _, _), v in zip(COLUMNS[sheet], vals):
                if second[key][idx] != v:
                    raise SystemExit("value differs %s %d %s: %r vs %r" % (sheet, key, name, v, second[key][idx]))
    items, cats, jobs = jrows(tables, "Item"), jrows(tables, "ClassJobCategory"), jrows(tables, "ClassJob")
    for n in ("Item", "ClassJobCategory", "ClassJob"):
        sources["tables/%s.json" % n] = sha(os.path.join(tables, n + ".json"))
    task, normal, param, rnd = (data[s] for s in COLUMNS)
    tcol = [c[0] for c in COLUMNS["RetainerTask"]]
    T = lambda r, n: r[tcol.index(n)]  # noqa: E731

    used_items, used_cats, open_ids, closed = set(), set(), [], {}
    for key in sorted(task):
        r = task[key]
        if T(r, "IsRandom"):
            if T(r, "Task") not in rnd:
                raise SystemExit("random task %d -> missing RetainerTaskRandom %d" % (key, T(r, "Task")))
            closed[key] = "random"
            continue
        n = normal.get(T(r, "Task"))
        if n is None:
            raise SystemExit("task %d -> missing RetainerTaskNormal %d" % (key, T(r, "Task")))
        if T(r, "RetainerTaskParameter") not in param:
            raise SystemExit("task %d -> missing RetainerTaskParameter" % key)
        cat = T(r, "ClassJobCategory")
        if cat not in cats:
            raise SystemExit("task %d -> missing ClassJobCategory %d" % (key, cat))
        if n[0] > 0:
            if n[0] not in items or not items[n[0]][0]:
                raise SystemExit("task %d reward item %d has no TC name" % (key, n[0]))
            used_items.add(n[0])
        used_cats.add(cat)
        why = [u for u in UNRESOLVED if T(r, u)]
        if cat == 0:
            why.append("ClassJobCategory=0")
        if n[0] <= 0 or not all(n[1:6]):
            why.append("no reward row")
        if T(r, "MaxTimemin") <= 0:
            why.append("MaxTimemin=0")
        if why:
            closed[key] = ",".join(why)
        else:
            open_ids.append(key)
    used_items.add(VENTURE_ITEM)
    jobname = {k: v[0] for k, v in jobs.items()}
    categories = {}
    for c in sorted(used_cats):
        members = [j for j in sorted(jobname) if j > 0 and 1 + j < len(cats[c]) and cats[c][1 + j] is True]
        categories[str(c)] = {"name": cats[c][0], "classJobs": members}
    return {
        "schema": SCHEMA,
        "status": "DATA ONLY; nothing here was run in the client or the server",
        "labels": {
            "values": "MEASURED (TC named_tables EXD cells; cross-checked cell by cell with nj4h96/tables)",
            "columnNames": "INFERRED (community EXDSchema names via the R10 clue package; meaning not proven locally)",
            "ventureItem": "INFERRED (VentureCost paid in item %d)" % VENTURE_ITEM,
            "openTasks": "rule choice: non-random, category>0, reward row present, MaxTimemin>0, unresolved columns all 0",
        },
        "sources": dict(sorted(sources.items())),
        "columns": {s: [c[0] for c in COLUMNS[s]] for s in COLUMNS},
        "unresolvedColumns": list(UNRESOLVED),
        "ventureItem": {"id": VENTURE_ITEM, "name": items[VENTURE_ITEM][0]},
        "tasks": [[k] + task[k] for k in sorted(task)],
        "normal": [[k] + normal[k] for k in sorted(normal)],
        "parameter": [[k] + param[k] for k in sorted(param)],
        "random": [[k] + rnd[k] for k in sorted(rnd)],
        "items": {str(i): items[i][0] for i in sorted(used_items)},
        "classJobs": {str(j): jobname[j] for j in sorted(jobname) if j > 0 and jobname[j]},
        "categories": categories,
        "openTasks": open_ids,
        "closedTasks": {str(k): v for k, v in sorted(closed.items())},
    }


def dumps(doc):
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":"), sort_keys=False).replace("],[", "],\n[") + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--tables", default=DEFAULT_TABLES)
    ap.add_argument("--exd", default=None)
    a = ap.parse_args()
    if Path(a.out).exists() or Path(a.out).is_symlink():
        raise SystemExit("use a fresh scratch file")
    doc = build(a.tables, a.exd)
    Path(a.out).write_text(dumps(doc), encoding="utf8", newline="\n")
    print("tasks %d open %d closed %d" % (len(doc["tasks"]), len(doc["openTasks"]), len(doc["closedTasks"])))


if __name__ == "__main__":
    main()
