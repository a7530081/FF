"""E27 lane rotation-ACN: every number in data/jobs/arcanist-rotation.json against the installed TC Action / ActionTransient rows.

Read-only: TC sheets from the read-only export (tools/job_audit/local_excel.read_sheet). Checked per ability: name (verbatim), unlock
level (ClassJobLevel), cast (Cast100ms), the GCD it starts (Recast100ms, gcdSeconds or 2.5) or cooldownSeconds, MP cost (PrimaryCostType 3
x 100), the gauge it spends (PrimaryCostType 71 arcanum / 72-74 attunement / 30 aetherflow), UnlockLink -> requiredQuestId, radius
(EffectRange) and potency / attunement stacks / durations quoted from the ActionTransient text. Exit 1 on a mismatch.
Run: python -I -B -X utf8 tools/job_audit/check_acn_rotation_sheet.py [repo root]
"""
from __future__ import annotations
import json, os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from local_excel import read_sheet, decode_text  # noqa: E402

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
TC = Path(os.environ.get("E27_TC") or ROOT.parent / "FINAL FANTASY XIV TC")
EXD = Path(os.environ.get("E27_EXD") or os.environ.get("E27_TC_EXD") or TC / "素材提取/named_tables/exd")
SCH = Path(__file__).resolve().parent / "schemas"
COST = {71: {1: "rubyFavour", 2: "topazFavour", 3: "emeraldFavour"}, 72: "fireAttunement", 73: "earthAttunement", 74: "windAttunement"}
# Accepted, documented differences (work/e27/lanes/rotation-ACN/STATUS.md): the engine quest lock reads only generated Action records
# (JobData.ApplyQuestLocks), and 25809 has none; 黃寶石毀滅 is still unreachable without 66639 because its earth attunement comes only
# from 黃寶石召喚 (25803, UnlockLink 66639).
ACCEPTED = {("acn.topaz_ruin", "quest")}
STACK = {"火屬性乙太": "fireAttunement", "土屬性乙太": "earthAttunement", "風屬性乙太": "windAttunement"}


def text(v) -> str:
    return decode_text(v) if isinstance(v, (bytes, bytearray)) else str(v or "")


def main() -> int:
    doc = json.loads((ROOT / "data/jobs/arcanist-rotation.json").read_text("utf-8"))
    ids = {a["sourceActionIds"][0] for a in doc["abilities"]}
    action = read_sheet(EXD, "Action", SCH, row_ids=ids)
    transient = read_sheet(EXD, "ActionTransient", SCH, row_ids=ids)
    bad, ok = [], 0
    # Level-bracketed tooltip values (the TC text carries level conditionals): data/jobs/generated/<job>/actions.json levelBrackets.
    brackets = {}
    for job in ("acn", "smn"):
        for rec in json.loads((ROOT / "data/jobs/generated" / job / "actions.json").read_text("utf-8"))["actions"]:
            brackets.setdefault(rec["id"], rec["parsed"]["levelBrackets"])

    def expect(aid: str, what: str, got, want) -> None:
        nonlocal ok
        if isinstance(want, float) or isinstance(got, float):
            same = got is not None and want is not None and abs(float(got) - float(want)) < 1e-6
        else:
            same = got == want
        if same or (aid, what) in ACCEPTED: ok += 1
        else: bad.append(f"{aid} {what}: data {got!r} != sheet {want!r}")

    for a in doc["abilities"]:
        rid = a["sourceActionIds"][0]
        r = action.rows[rid]
        g = a["gameplay"]
        desc = text(next(iter(transient.rows[rid].values())))
        expect(a["id"], "name", a["name"], text(r["Name"]))
        expect(a["id"], "level", a["minPermanentLevel"], r["ClassJobLevel"])
        if "castSeconds" in g: expect(a["id"], "cast", float(g["castSeconds"]), r["Cast100ms"] / 10)
        if "cooldownSeconds" in g: expect(a["id"], "recast", float(g["cooldownSeconds"]), r["Recast100ms"] / 10)
        elif "potency" in g or "healPotency" in g: expect(a["id"], "gcd", float(g.get("gcdSeconds", 2.5)), r["Recast100ms"] / 10)
        ct, cv = r["PrimaryCostType"], r["PrimaryCostValue"]
        if ct == 3: expect(a["id"], "mp", g.get("manaCost"), cv * 100)
        elif ct == 71: expect(a["id"], "favour", g.get("gaugeCost"), {COST[71][cv]: 1})
        elif ct in (72, 73, 74): expect(a["id"], "attunement cost", g.get("gaugeCost"), {COST[ct]: 1})
        else: expect(a["id"], "no cost", any(k in g for k in ("manaCost", "gaugeCost")), False)
        expect(a["id"], "quest", a.get("requiredQuestId", 0), r["UnlockLink"] or 0)
        if r["EffectRange"]: expect(a["id"], "radius", g.get("radiusMeters"), r["EffectRange"])
        if "potency" in g:
            at = [b for b in brackets.get(rid, []) if b["fromLevel"] <= a["minPermanentLevel"] <= b["toLevel"]]
            if at and "potency" in at[0]["values"]:
                expect(a["id"], "potency (generated bracket)", g["potency"], at[0]["values"]["potency"]["value"])
            else:
                m = re.search(r"威力：(\d+)", desc)
                expect(a["id"], "potency", g["potency"], int(m.group(1)) if m else None)
        if "healPotency" in g:
            m = re.search(r"恢復力：(\d+)", desc)
            expect(a["id"], "heal", g["healPotency"], int(m.group(1)) if m else None)
        for n, name in re.findall(r"附加(\d)階(\S{2}屬性乙太)", desc):
            expect(a["id"], "attunement gain", g.get("gaugeGain", {}).get(STACK[name]), int(n))
        if "applyStatus" in g:
            m = re.search(r"持續時間：(\d+)秒", desc)
            expect(a["id"], "status seconds", g["applyStatus"]["seconds"], int(m.group(1)) if m else None)
        if "durationSeconds" in g:
            m = re.search(r"持續時間：(\d+)秒", desc)
            expect(a["id"], "duration", g["durationSeconds"], int(m.group(1)) if m else None)
    for b in bad: print("MISMATCH", b)
    print(f"{ok} values match the TC Action/ActionTransient rows, {len(bad)} mismatches ({len(doc['abilities'])} abilities)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
