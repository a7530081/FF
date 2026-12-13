"""Check data/original-client/duties/e27-2x-a/duty-<cfc>.json (CFC 17-25) against the installed TC sheets.

Read-only. Names are compared verbatim with BNpcName Column0 (same rule as tools/job_audit/check_enemy_names.py).
Usage: python -I -B -X utf8 tools/e27/check_e27_2x_a.py [--dir <folder holding the duty files>] [--repo <repo root>]
$E27_EXD overrides the sheet folder; $E27_QUEST_SCHEMA overrides the pinned Quest schema path (default <repo>/state/test-work/...).
Exit 0 = no issue. Prints a JSON report.
"""
import argparse, json, os, sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[2] / "data/original-client/duties/e27-2x-a"  # duty files (moved out of data/: *.py there is git-ignored)
TC = Path(os.environ.get("E27_TC") or Path(__file__).resolve().parents[2].parent / "FINAL FANTASY XIV TC")
TABLES = Path(os.environ.get("E27_EXD") or os.environ.get("TC_EXD") or TC / "素材提取/named_tables/exd").resolve()
QUEST_SCHEMA = "state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml"
HELPER_MODEL = 480
CFCS = range(17, 26)
STATES = {"registered-inert", "held"}


def find_repo(start):
    """Repo root = first parent holding tools/job_audit/local_excel.py: the folder itself, then the cwd, then $E27_REPO."""
    import os
    extra = [Path(os.environ["E27_REPO"])] if os.environ.get("E27_REPO") else []
    for p in [start] + list(start.parents) + [Path.cwd()] + list(Path.cwd().parents) + extra:
        if (p / "tools/job_audit/local_excel.py").exists():
            return p
    raise SystemExit("repo root not found")


class Ctx:
    def __init__(self, repo):
        sys.path.insert(0, str(repo / "tools/job_audit"))
        sys.path.insert(0, str(repo / "tools/story"))
        from local_excel import read_sheet
        self.ic = read_sheet(TABLES, "InstanceContent")
        self.txt = read_sheet(TABLES, "InstanceContentTextData")
        self.names = read_sheet(TABLES, "BNpcName", source_columns={0})
        self.bases = read_sheet(TABLES, "BNpcBase")
        self.models = read_sheet(TABLES, "ModelChara")
        self.cat = {d["id"]: d for d in json.loads((repo / "data/original-client/catalogue/duties.json").read_text("utf-8"))["duties"]}
        self.quests = None
        schema = Path(os.environ["E27_QUEST_SCHEMA"]) if os.environ.get("E27_QUEST_SCHEMA") else repo / QUEST_SCHEMA
        if schema.exists():
            import _msq_schema as ms
            self.quests = ms.read(TABLES, "Quest", schema, want={
                "Name", "InstanceContentUnlock", "InstanceContent[0]", "PreviousQuest[0]", "PreviousQuest[1]", "PreviousQuest[2]"})


def check_doc(doc, ctx):
    issues = []
    cfc = doc.get("cfc")

    def bad(msg, **kw):
        issues.append(dict(cfc=cfc, issue=msg, **kw))

    if cfc not in CFCS:
        bad("cfc outside 17-25")
        return issues
    c, row = ctx.cat[cfc], ctx.ic.rows[cfc]
    if doc["tcName"] != c["name"] or doc["territoryType"] != c["territoryType"]:
        bad("name/territory differ from catalogue")
    if row["Column47"] != cfc:
        bad("InstanceContent Column47 is not the CFC id")
    p = doc["party"]
    if (p["total"], p["parties"], p["rolesPerParty"]) != (c["members"]["totalPlayers"], c["members"]["parties"], c["members"]["rolesPerParty"]):
        bad("party differs from catalogue")
    if p["total"] != 4 or sum(p["rolesPerParty"].values()) != 4:
        bad("dungeon party must be 4 (1/1/1/1)")
    for k, ck in (("levelRequired", "classJobLevelRequired"), ("levelSync", "levelSync"),
                  ("itemLevelRequired", "itemLevelRequired"), ("itemLevelSync", "itemLevelSync")):
        if doc[k] != c[ck]:
            bad("level/ilvl differs from catalogue", field=k)
    if doc["timeLimitMin"] != row["Column44"]:
        bad("time limit differs from InstanceContent")
    fl = doc["flow"]
    if (fl["winBgm"], fl["bgm"], fl["cutsceneRow"]) != (row["Column46"], row["Column45"], row["Column34"]):
        bad("flow sheet values differ from InstanceContent")
    # registration / completion invariants
    reg, comp, boss = doc["registration"], doc["completion"], doc["boss"]
    if reg["state"] not in STATES:
        bad("unknown registration state")
    if reg["enabled"] is not False or reg["registered"] is not False or comp["enabled"] is not False:
        bad("must stay default-off")
    if comp["finalDeathBinding"] is not None or comp["clearSequence"] != [] or not any(r["status"] == "OPEN" for r in comp["requires"]):
        bad("death binding / clear sequence must stay OPEN")
    # IC objective text rows
    rows = {r["id"]: r["text"] for r in doc["objective"]["textRows"]}
    for i, t in rows.items():
        if ctx.txt.rows.get(i, {}).get("Column0") != t:
            bad("textRow differs from InstanceContentTextData", id=i)
    if doc["objective"]["start"]["id"] != row["Column39"] or doc["objective"]["end"]["id"] != row["Column40"]:
        bad("objective start/end ids differ from IC Column39/40")
    # boss
    link = boss["icLinkColumn38"]
    if link["value"] != row["Column38"] or link["text"] != ctx.names.rows.get(row["Column38"], {}).get("Column0"):
        bad("icLinkColumn38 differs from sheet")

    def nm(i):
        return ctx.names.rows.get(i, {}).get("Column0")

    if boss["bnpcNameId"] is not None:
        if not nm(boss["bnpcNameId"]) or boss["displayName"] != nm(boss["bnpcNameId"]):
            bad("displayName differs from BNpcName Column0", expected=nm(boss["bnpcNameId"]), got=boss["displayName"])
    elif boss["displayName"] is not None:
        bad("displayName set without a name row")
    for r in boss["alsoNameRows"]:
        if nm(r) != boss["displayName"]:
            bad("alsoNameRows text differs", row=r)
    seen = set()

    def body_ok(b, kind):
        base = ctx.bases.rows.get(b["bnpcBase"])
        if base is None:
            bad("base missing in BNpcBase", base=b["bnpcBase"])
            return
        if b["displayName"] != nm(b["bnpcNameId"]):
            bad("body displayName differs from BNpcName", base=b["bnpcBase"])
        if (b["modelChara"], b["rank"]) != (base["Column3"], base["Column10"]):
            bad("modelChara/rank differ from BNpcBase", base=b["bnpcBase"])
        if base["Column3"] not in ctx.models.rows:
            bad("ModelChara row missing", base=b["bnpcBase"])
        if kind != "rejectedBases" and base["Column3"] == HELPER_MODEL:
            bad("helper ModelChara 480 used as a credited body", base=b["bnpcBase"], kind=kind)
        for pl in b.get("placementLegacy", []):
            if not isinstance(pl["layoutInstanceId"], int) or len(pl["position"]) != 3:
                bad("malformed placement", base=b["bnpcBase"])
        seen.add((kind, b["bnpcNameId"], b["bnpcBase"]))

    fb = boss["finalBody"]
    if fb:
        body_ok(fb, "finalBody")
        if fb["rank"] != 2:
            bad("final body is not rank 2", base=fb["bnpcBase"])
        if fb["bnpcNameId"] != boss["bnpcNameId"]:
            bad("final body name row differs from boss name row")
    for kind in ("heldBodies", "midBosses", "rejectedBases"):
        for b in boss[kind]:
            body_ok(b, kind)
    for b in boss["rejectedBases"]:
        if not b.get("reason"):
            bad("rejected base without reason", base=b["bnpcBase"])
    credited = {(n, b) for k, n, b in seen if k in ("finalBody", "heldBodies")}
    for k, n, b in seen:
        if k == "rejectedBases" and (n, b) in credited:
            bad("a rejected base is also credited", base=b)
    if reg["state"] == "held":
        if fb is not None:
            bad("held duty must have no final body")
    else:
        if fb is None:
            bad("registered-inert needs a final body")
        if boss["nameVerdict"].startswith("candidate-conflicting") or boss["nameVerdict"] == "confirmed-name-only":
            bad("conflicting / name-only verdict cannot be registered")
    if not boss["nameBasis"]:
        bad("nameBasis empty")
    # entry quests (Quest sheet, only when the pinned schema is present)
    e = doc["entry"]
    if (e["unlockQuest"] is None) == (e["entryQuest"] is None):
        bad("exactly one of unlockQuest / entryQuest is expected")
    if ctx.quests is not None:
        for key in ("unlockQuest", "entryQuest"):
            q = e[key]
            if q:
                r = ctx.quests.get(q["id"])
                if r is None or r["Name"] != q["tcName"]:
                    bad("quest name differs from Quest sheet", quest=q["id"])
                elif key == "unlockQuest" and r["InstanceContentUnlock"] != cfc:
                    bad("unlock quest does not unlock this CFC", quest=q["id"])
                elif key == "entryQuest" and r["InstanceContentUnlock"] != 0:
                    bad("entry quest unexpectedly unlocks a duty", quest=q["id"])
        for q in e["clearGatedQuests"]:
            r = ctx.quests.get(q["id"])
            if r is None or r["Name"] != q["tcName"] or r["InstanceContent[0]"] != cfc:
                bad("clear-gated quest differs from Quest sheet", quest=q["id"])
    return issues


def check_dir(folder, ctx):
    issues, docs = [], {}
    reg = json.loads((folder / "register.json").read_text("utf-8"))
    if reg.get("enabled") is not False:
        issues.append(dict(issue="register.json must stay default-off"))
    for e in reg["duties"]:
        cid = e["cfc"]
        if type(cid) is not int or cid not in CFCS or cid in docs or e["file"] != f"duty-{cid}.json":
            issues.append(dict(issue="unexpected or duplicate CFC / file"))
            continue
        path = folder / e["file"]
        if not path.is_file() or path.resolve().parent != folder.resolve():
            issues.append(dict(issue="missing or redirected duty file", cfc=cid))
            continue
        doc = json.loads(path.read_text("utf-8"))
        docs[e["cfc"]] = doc
        if doc["cfc"] != e["cfc"] or doc["registration"]["state"] != e["state"]:
            issues.append(dict(cfc=e["cfc"], issue="register.json entry differs from the duty file"))
        issues += check_doc(doc, ctx)
    if sorted(docs) != list(CFCS):
        issues.append(dict(issue="register.json must list exactly CFC 17-25"))
    return issues, docs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(HERE))
    ap.add_argument("--repo", default=None)
    a = ap.parse_args()
    repo = Path(a.repo) if a.repo else find_repo(Path(a.dir).resolve())
    ctx = Ctx(repo)
    issues, docs = check_dir(Path(a.dir), ctx)
    if ctx.quests is None:
        issues.append(dict(issue="pinned Quest schema missing"))
    rep = {"checked": len(docs), "questSheetChecked": ctx.quests is not None, "issues": issues}
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()
