"""Read-only objective and actor review, with no runtime or quest side effects.

Run with python -I -S -B -X utf8 boss_sequence.py [--cfc 896] [--native].
The ordinary pass cross-checks e27 against the existing objective and identity
exports. --native also reads the corresponding local TC rows. The TC sheets
verify the text, rank and model, not the NameId/BaseId pairing or a kill.
Reference sections and numbered modules supply order. The first two area
clears do not name bosses. Even the last literal objective cannot grant a win.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct
import sys
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from shared_geometry import ROOT, check, document, one

HAND = HERE.parents[1] / "expansion-handoff"


class Route(NamedTuple):
    tag: str
    zone: int
    content: int
    quest: int
    seq: int
    todo: int
    first: int
    series: str
    pairs: tuple[tuple[int, int], ...]


# Reviewed order, pinned independently of the serialization order of midBosses.
ROUTES = {
    896: Route("ew", 1097, 89, 70210, 3, 58, 35221, "D11",
               ((11992, 15614), (10308, 14705), (11995, 15074))),
    824: Route("dt", 1193, 92, 70427, 1, 72, 38100, "D02",
               ((12699, 16729), (12703, 16733), (12705, 16735))),
    844: Route("ew", 1050, 87, 70065, 1, 45, 32800, "D09",
               ((11241, 14457), (11239, 14444), (11238, 14017))),
}


def sources(cfc):
    check(cfc != 714, "OPEN: first boss names 9260 and 9261 share base 11481")
    check(cfc in ROUTES, "unreviewed duty")
    r = ROUTES[cfc]
    duty = document(ROOT / f"data/original-client/duties/e27-{r.tag}/cfc-{cfc}.json")

    def row(key):
        return one(x for x in document(HAND / key / "verified.json")["rows"] if x["cfc"] == cfc)

    return duty, row("duty-objective-roles"), row("duty-identity")


def reconcile(cfc, duty, roles, identity):
    r = ROUTES[cfc]
    check((duty["cfc"], duty["territoryType"], duty["instanceContent"]) == (cfc, r.zone, r.content)
          and (identity["cfc"], identity["territory"], identity["instanceContent"], identity["quest"]) ==
          (cfc, r.zone, r.content, r.quest) and (roles["cfc"], roles["todo"]) == (cfc, r.todo)
          and roles["binding"] == [r.quest, r.seq, r.content, r.zone], "different duty or quest")
    result = duty["completion"]
    clear = one(result["clearSequence"])
    check((clear["quest"], clear["territory"], clear.get("atSeq", clear.get("completesSeq")),
           clear["listener"]) == (r.quest, r.zone, r.seq, 5010000) and
          result["finalDeathBinding"] is None, "re-review result binding")
    keys = list(range(r.first, r.first + 6))
    titles, objectives = duty["objectiveText"]["rows"], roles["objectives"]
    check([t["id"] for t in titles] == keys and
          [(o["sub"], o["text"]) for o in objectives] == list(enumerate(keys)), "objective order")
    check(all(o["kind"] == "other" and not o["pairs"] for o in objectives[:-1])
          and objectives[-1]["kind"] == "literal", "re-review objective types")
    for title, prefix in zip(titles, ("到達", "突破", "到達", "突破", "到達", "打倒")):
        check(title["text"].startswith(prefix) and len(title["text"]) > len(prefix), "objective type")

    b = duty["boss"]
    refs = b["lodestoneBosses"]
    check([x["section"] for x in refs] == [0, 1, 2], "section order")
    check(len(b["midBosses"]) == 2, "ambiguous mid bosses")
    excluded = {x["bnpcBase"] for x in b["helperBodiesWithBossNames"]} | {9020}
    bosses = []
    for i, (name, base) in enumerate(r.pairs):
        # Never sort by NameId or trust the two middle-body list positions.
        rows = b["midBosses"] if i < 2 else [b["finalBody"]]
        body = one(x for x in rows if x["bnpcNameId"] == name)
        observed = one(x for x in identity["pairs"] if (x["nameId"], x["baseId"]) == (name, base))
        check(body["bnpcBase"] == base and base not in excluded and body["modelChara"] != 480
              and body["kind"] == ("midBoss" if i < 2 else "finalBody"), "wrong body or helper")
        check((body["displayName"], body["modelChara"], body["rank"]) ==
              (observed["tcName"], observed["model"], observed["rank"]) and
              observed["rank"] == (6 if i < 2 else 2) and observed["source"] == "global73"
              and body["akuTrackRows"] == observed["matchingRows"] > 0, "unconfirmed actor pair")
        module = f"{r.series}{i+1}" + refs[i]["en"].replace(" ", "")
        matches = {(x["recordNameId"], x["recordBase"]) for x in b["bossmodReference"]
                   if x["moduleClass"] == module}
        check(matches == {(name, base)}, "section and module disagree")
        bosses.append(dict(order=i+1, nameId=name, baseId=base, name=body["displayName"],
                           model=body["modelChara"], rank=body["rank"], arrivalRow=keys[2*i],
                           objectiveRow=keys[2*i+1], evidence="area-order-inference" if i < 2 else "literal-name"))
    final = list(r.pairs[-1])
    rule = b["deathCreditRule"]
    check(roles["mode"] == "literal" and roles["candidate"] == final and
          objectives[-1]["pairs"] == [final] and objectives[-1]["literal"] == bosses[-1]["name"] and
          titles[-1]["text"] == "打倒" + bosses[-1]["name"] and
          [rule["requireNameId"], rule["requireBaseId"]] == final, "final objective mismatch")
    return dict(cfc=cfc, territory=r.zone, instanceContent=r.content, quest=r.quest, seq=r.seq, todo=r.todo,
                objectives=titles, bosses=bosses, nativeChecked=False, victoryBound=False,
                pairSource="global73 observation and numbered reference modules",
                open=["spawn and encounter groups", "server death to duty clear", "live client"])


def todo_ids(header, page, key):
    """Small reviewed TC ContentTodo variant 2, six ordered subrows of ten bytes."""
    check(len(header) >= 52 and len(page) >= 32 and header[:4] == b"EXHF" and struct.unpack_from(">3H", header, 6) == (8, 5, 1)
          and header[17] == 2 and header[32:52].hex() == "0003000400070000000300050003000600190007"
          and page[:4] == b"EXDF", "unknown ContentTodo layout")
    length, = struct.unpack_from(">I", page, 8)
    check(length % 8 == 0 and 32 + length <= len(page), "bad ContentTodo index")
    offset = one(offset for row, offset in struct.iter_unpack(">II", page[32:32+length]) if row == key)
    check(32 + length <= offset <= len(page) - 66 and
          struct.unpack_from(">IH", page, offset) == (60, 6), "bad ContentTodo group")
    rows = list(struct.iter_unpack(">HI4B", page[offset+6:offset+66]))
    check([(n, a, b, idx, flags) for n, _, a, b, idx, flags in rows] ==
          [(i, 6, 1, i, 0) for i in range(6)], "unexpected objective subrows")
    return [row[1] for row in rows]


def native(reports):
    sys.path.insert(0, str(ROOT / "tools/job_audit"))
    from build_job_trials import TABLES, SCHEMA, read_sheet

    def rows(sheet, keys):
        return read_sheet(TABLES, sheet, SCHEMA, row_ids=set(keys)).rows

    header = (TABLES / "ContentTodo.exh").read_bytes()
    page = (TABLES / "ContentTodo_0.exd").read_bytes()
    instances = rows("InstanceContent", (v["instanceContent"] for v in reports))
    texts = rows("InstanceContentTextData", (t["id"] for v in reports for t in v["objectives"]))
    actors = [x for v in reports for x in v["bosses"]]
    names = rows("BNpcName", (x["nameId"] for x in actors))
    bases = rows("BNpcBase", (x["baseId"] for x in actors))
    for v in reports:
        inst = instances[v["instanceContent"]]
        check((inst["Column47"], inst["Column51"]) == (v["cfc"], v["todo"]), "native duty link")
        ids = todo_ids(header, page, v["todo"])
        check(ids == [t["id"] for t in v["objectives"]] and all(
              inst["Column39"] <= t["id"] <= inst["Column40"] and texts[t["id"]]["Column0"] == t["text"]
              for t in v["objectives"]), "native objectives")
    for x in actors:
        b = bases[x["baseId"]]
        check((names[x["nameId"]]["Column0"], b["Column3"], b["Column10"]) ==
              (x["name"], x["model"], x["rank"]), "native actor fields")
    return [dict(v, nativeChecked=True) for v in reports]


def inspect(cfc):
    return reconcile(cfc, *sources(cfc))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cfc", type=int, choices=tuple(ROUTES))
    parser.add_argument("--native", action="store_true", help="also check matching TC rows from local sheets")
    args = parser.parse_args()
    reports = [inspect(c) for c in ([args.cfc] if args.cfc else ROUTES)]
    print(json.dumps(native(reports) if args.native else reports, ensure_ascii=False))


if __name__ == "__main__":
    main()
