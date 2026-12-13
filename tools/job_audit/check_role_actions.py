"""E27 lane data-role-actions: build and check the role-action reference and the rules extension.

  python tools/job_audit/check_role_actions.py [--write] [--sheets <named_tables/exd>]

Reads only local data: data/jobs/generated/<job>/actions.json (TC Action rows flagged roleAction by tools/job_audit/build_skill_defs.py)
and, when --sheets is given, the installed TC Status sheet (Status_0_tc.exd, read-only).
--write regenerates data/jobs/role-actions/role-actions.json; without it the file must equal the regenerated content.
Then data/jobs/role-actions/catalog-extension.json is checked against the generated records (name, level, cast, recast, charges,
range), its status rows against the Status sheet, and every role action of every 2.0 class/job against the hand catalogs plus
the extension (each must have one rules ability). Exit 0 = all checks passed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
JOBS = PROJECT / "data/jobs"
OUT = JOBS / "role-actions/role-actions.json"
EXT = JOBS / "role-actions/catalog-extension.json"
DEFAULT_SHEETS = None

# Role of each class/job abbreviation (the generated job "role" field says "ranged" for casters and physical ranged alike).
ROLE_OF = {**{j: "tank" for j in ("GLA", "PLD", "MRD", "WAR", "DRK", "GNB")},
           **{j: "healer" for j in ("CNJ", "WHM", "SCH", "AST", "SGE")},
           **{j: "melee" for j in ("PGL", "MNK", "LNC", "DRG", "ROG", "NIN", "SAM", "RPR", "VPR")},
           **{j: "physical-ranged" for j in ("ARC", "BRD", "MCH", "DNC")},
           **{j: "caster" for j in ("THM", "BLM", "ACN", "SMN", "RDM", "PCT", "BLU")}}

# PvE Status row per role action: name equal to the action's effect, description agreeing with the action text, Column30 false
# (the rows with Column30 true carry PvP-only descriptions, for example 浴血 1982 「攻擊所造成的傷害提高」). Evidence: Status_0_tc.exd.
STATUS = {
    7542: (84, "浴血", "MEASURED name/description; Column3 = 25"),
    7546: (1250, "真北", "MEASURED name/description"),
    7549: (1195, "牽制", "MEASURED name/description; Column3 = -10"),
    7557: (1199, "速行", "MEASURED name/description (進入戰鬥狀態後效果消失)"),
    7548: (1209, "親疏自行", "MEASURED name/description"),
    7535: (1193, "雪仇", "MEASURED name/description; Column3 = -10"),
    7560: (1203, "昏亂", "MEASURED name/description; Column3 = -5"),
    7562: (1204, "醒夢", "MEASURED name/description"),
    7561: (167, "即刻詠唱", "MEASURED name/description"),
    7559: (160, "沉穩詠唱", "MEASURED name/description"),
    7554: (14, "加重", "INFERRED: lowest of several PvE 加重 rows (14, 240, 1107, ...)"),
    7553: (13, "束縛", "INFERRED: lowest of several PvE 束縛 rows (13, 280, 564, ...)"),
    7863: (2, "眩暈", "INFERRED: lowest of several PvE 眩暈 rows"),
    7540: (2, "眩暈", "INFERRED: lowest of several PvE 眩暈 rows"),
    25880: (3, "睡眠", "INFERRED: lowest of several PvE 睡眠 rows"),
    16560: (3, "睡眠", "INFERRED: lowest of several PvE 睡眠 rows"),
    7531: (1191, "鐵壁", "INFERRED: PvE 鐵壁 rows 71 / 1191 / 4168; 1191 carries the Lv94 healing clause"),
}

# How the automatic rotation uses each action (owner 2026-12-08: best rotation from owned skills). Only where the effect decides it.
AUTO = {
    7541: "existing role.second-wind: in combat below selfHealBelowFraction (0.5)",
    7863: "existing PlanInterrupt: stun an interruptible cast when no interrupt is ready",
    7542: "role.bloodbath (RoleActions.cs PlanRoleActionWeave): in combat, HP below selfHealBelowFraction, within 3.5 m of the enemy",
    7549: "role.feint (PlanRoleActionWeave): an enemy's damaging telegraph resolves within 2 s and threatens a party member (Addle rule)",
    7548: "existing ProtectAgainstWarnings (roleEffect surecast): a knockback/interrupting attack threatens the actor",
    7546: "manual (OPEN: spec rotations would have to say when a positional is missed)",
    7554: "manual (control; no unambiguous trigger)",
    7553: "manual (control; no unambiguous trigger)",
    7557: "manual (movement out of combat; the speed factor is OPEN)",
    7551: "existing PlanInterrupt: interrupt an interruptible cast",
    7531: "existing tank ladder (mitigation)",
    7540: "existing PlanInterrupt: stun",
    7533: "existing tank.provoke-loose",
    7538: "existing PlanInterrupt",
    7535: "existing tank ladder tank.reprisal",
    7537: "manual (existing data; no automatic rule)",
    7560: "existing ProtectAgainstWarnings: Addle before a damaging telegraph",
    25880: "manual",
    16560: "manual",
    7562: "existing role.lucid / BLM planner",
    7561: "existing heal.raise-swift / BLM planner",
    7559: "existing ProtectAgainstWarnings (knockback or interrupting attack)",
    7568: "existing heal.esuna",
    7571: "manual",
}


def generated():
    by_action: dict[int, dict] = {}
    jobs_of: dict[int, list[str]] = {}
    for path in sorted((JOBS / "generated").glob("*/actions.json")):
        data = json.loads(path.read_text("utf-8"))
        job = data["job"]["abbr"]
        for a in data["actions"]:
            if not a["flags"].get("roleAction"):
                continue
            by_action.setdefault(a["id"], a)
            jobs_of.setdefault(a["id"], []).append(job)
    return by_action, jobs_of


def build() -> dict:
    by_action, jobs_of = generated()
    rows = []
    for aid, a in sorted(by_action.items(), key=lambda kv: (kv[1]["sheet"]["unlockLevel"], kv[0])):
        s = a["sheet"]
        jobs = sorted(jobs_of[aid])
        roles = sorted({ROLE_OF.get(j, "OPEN") for j in jobs})
        status = STATUS.get(aid)
        cost = s.get("primaryCost") or None
        rows.append({
            "actionId": aid, "name": a["name"], "roles": roles, "jobs": jobs,
            "unlockLevel": s["unlockLevel"], "category": s["actionCategory"]["name"], "gcd": s["gcd"],
            "castSeconds": s["castSeconds"], "recastSeconds": s["recastSeconds"], "maxCharges": s["maxCharges"],
            "cooldownGroup": s["cooldownGroup"], "rangeMeters": s["rangeMeters"], "effectRangeMeters": s["effectRangeMeters"],
            "castType": s["castType"], "targets": sorted(k for k, v in s["targets"].items() if v),
            "mpCost": (cost or {}).get("interpretation", {}).get("amount") if cost else None,
            "iconId": s["icon"]["id"],
            "text": [{"fromLevel": b["fromLevel"], "toLevel": b["toLevel"], "text": b["text"]} for b in a["parsed"]["levelBrackets"]],
            "status": {"id": status[0], "name": status[1], "evidence": status[2]} if status else None,
            "autoUse": AUTO.get(aid, "OPEN"),
            "source": f"data/jobs/generated/{jobs[0].lower()}/actions.json (TC Action row {aid})",
        })
    return {"schemaVersion": 1,
            "note": "Every role action (ClassJobCategory role rows) of every class/job in the local TC sheets; generated by tools/job_audit/check_role_actions.py --write. rangeMeters -1 = the sheet's weapon-range marker (rules use 3 m melee / 25 m ranged, the existing data convention).",
            "actions": rows}


def status_rows(sheets: Path) -> dict[int, dict]:
    sys.path.insert(0, str(PROJECT / "tools/job_audit"))
    from local_excel import read_sheet  # noqa: E402  (project reader, read-only)
    return read_sheet(sheets, "Status", None).rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--sheets", type=Path, default=DEFAULT_SHEETS)
    args = ap.parse_args()
    errors: list[str] = []
    ref = build()
    text = json.dumps(ref, ensure_ascii=False, indent=1) + "\n"
    if args.write:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(text, "utf-8", newline="\n")
    elif not OUT.exists() or OUT.read_text("utf-8") != text:
        errors.append(f"E-ref {OUT} differs from the regenerated reference (run with --write)")
    by_id = {r["actionId"]: r for r in ref["actions"]}

    ext = json.loads(EXT.read_text("utf-8"))
    for ab in ext["abilities"]:
        aid = ab["sourceActionIds"][0]
        r = by_id.get(aid)
        if r is None:
            errors.append(f"E-ext {ab['id']}: action {aid} is not a role action"); continue
        g = ab["gameplay"]
        if ab["name"] != r["name"]: errors.append(f"E-name {ab['id']}: {ab['name']} != {r['name']}")
        if ab["minPermanentLevel"] != r["unlockLevel"] or ab["sourceUnlockLevel"] != r["unlockLevel"]: errors.append(f"E-level {ab['id']}")
        if abs(g.get("castSeconds", 0) - r["castSeconds"]) > 1e-6: errors.append(f"E-cast {ab['id']}")
        if abs(g.get("cooldownSeconds", -1) - r["recastSeconds"]) > 1e-6: errors.append(f"E-recast {ab['id']}")
        if r["maxCharges"] > 1 and g.get("maxCharges") != r["maxCharges"]: errors.append(f"E-charges {ab['id']}")
        if ab["iconId"] != r["iconId"]: errors.append(f"E-icon {ab['id']}")
        if r["rangeMeters"] > 0 and g.get("rangeMeters", r["rangeMeters"]) != r["rangeMeters"]: errors.append(f"E-range {ab['id']}")
        for st in g.get("applyStatus", []):
            if r["status"] and st.get("sourceStatusId") != r["status"]["id"]: errors.append(f"E-status {ab['id']}: {st.get('sourceStatusId')} != {r['status']['id']}")
            if r["status"] and st.get("name") != r["status"]["name"]: errors.append(f"E-status-name {ab['id']}")
        if not any(set(ab["jobIds"]) & {j.upper() for j in r["jobs"]} for _ in [0]): errors.append(f"E-jobs {ab['id']}")

    # every role action of each hand-catalog job has one rules ability (hand catalogs + extension)
    manifest = json.loads((JOBS / "catalog-manifest.json").read_text("utf-8"))
    abilities, jobs = {}, {}
    for f in manifest["files"]:
        d = json.loads((JOBS / f).read_text("utf-8"))
        for j in d.get("jobs", []): jobs[j["id"]] = j
        for a in d.get("abilities", []): abilities[a["id"]] = a
    for a in ext["abilities"]: abilities[a["id"]] = a
    for w in ext["jobIdAdditions"]: abilities[w["abilityId"]] = {**abilities[w["abilityId"]], "jobIds": abilities[w["abilityId"]]["jobIds"] + w["jobIds"]}
    grants = {g["job"]: g["abilityIds"] for g in ext["grants"]}
    for jid, j in jobs.items():
        owned = set(j.get("requiredRoleAbilityIds", []) + j.get("allowedSkillIds", []) + j.get("coreAbilityIds", []) + grants.get(jid, []))
        owned_actions = {s for o in owned if o in abilities for s in abilities[o].get("sourceActionIds", [])}
        for r in ref["actions"]:
            if jid in r["jobs"] and r["actionId"] not in owned_actions:
                errors.append(f"E-missing {jid}: {r['actionId']} {r['name']} has no rules ability")

    if args.sheets is not None:
        rows = status_rows(args.sheets)
        for r in ref["actions"]:
            if not r["status"]: continue
            row = rows.get(r["status"]["id"])
            if row is None or row.get("Column0") != r["status"]["name"] or row.get("Column30") is not False:
                errors.append(f"E-status-sheet {r['actionId']}: Status {r['status']['id']} is {row and row.get('Column0')} / Column30 {row and row.get('Column30')}")
        if rows.get(84, {}).get("Column3") != 25: errors.append("E-status-sheet 84 Column3 != 25 (bloodbath fraction source)")
    else:
        print("note: Status sheet not found; status rows not re-read")
    for e in errors: print(e)
    print(f"role-actions: {len(ref['actions'])} role actions, {len(ext['abilities'])} new abilities, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
