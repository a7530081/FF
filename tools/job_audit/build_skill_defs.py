"""Generate machine-readable skill definitions for every TC combat class/job.

Reads only the exported TC sheets (read-only). Outputs:
  data/jobs/generated/<abbr>/actions.json, traits.json, statuses.json
  data/jobs/generated/index.json, data/jobs/generated/resources.json
  evidence/jobs/skill-defs-build.json

Provenance convention in every record:
  sheet     -> value read from a local sheet column (column mapping in evidence)
  parsed    -> value parsed from evaluated description text (with confidence and
               the verbatim source span)
  inferred  -> value derived by a documented rule across sheets/text
Values that local data cannot provide are emitted as
{"value": null, "status": "not-derivable-from-local-sheets"} with a note.

Run: python tools/job_audit/build_skill_defs.py
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _skilldefs_sheets import DEFAULT_SCHEMAS, DEFAULT_TABLES, load, load_raw, read_subrow_sheet  # noqa: E402
from _skilldefs_sestr import Evaluation, PARAM_LEVEL, text as se_text  # noqa: E402
from _skilldefs_parse import LineParser  # noqa: E402
from _skilldefs_resources import build_resource_inventory  # noqa: E402
from local_excel import read_sheet  # noqa: E402

PROJECT = Path(__file__).resolve().parents[2]
CLIENT_VERSION = "2026.11.05.0000.0000"
GCD_GROUP = 58
MAX_LEVEL = 100
NOT_DERIVABLE = "not-derivable-from-local-sheets"
VALUE_KINDS = {"potency", "comboPotency", "positionalPotency", "comboPositionalPotency", "conditionalPotency",
               "dotPotency", "perStackPotency", "healPotency", "hotPotency", "conditionalHealPotency", "duration",
               "charges", "maxStacks"}
ROLE_NAMES = {1: "tank", 2: "melee", 3: "ranged", 4: "healer"}
CAST_TYPE_SHAPES = {1: "single-target", 2: "circle", 3: "cone", 4: "line", 7: "ground-circle", 10: "circle-variant"}


class Checks:
    def __init__(self):
        self.items = []

    def add(self, sheet, column, meaning, check, expected, observed, *, source_column=None, offset=None):
        ok = expected == observed
        self.items.append({"sheet": sheet, "column": column, "sourceColumn": source_column, "offset": offset,
                           "meaning": meaning, "check": check, "expected": expected, "observed": observed, "pass": ok})
        return ok

    def ratio(self, sheet, column, meaning, check, matched, total, threshold):
        ok = total > 0 and matched / total >= threshold
        self.items.append({"sheet": sheet, "column": column, "meaning": meaning, "check": check,
                           "matched": matched, "total": total, "ratio": round(matched / total, 4) if total else None,
                           "threshold": threshold, "pass": ok})
        return ok


def col_meta(sheet, name):
    for c in sheet.columns:
        if c["name"] == name:
            return {"source_column": c["sourceColumn"], "offset": c["offset"]}
    return {}


def icon_path(icon):
    return f"ui/icon/{icon // 1000 * 1000:06d}/{icon:06d}.tex" if icon else None


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tables", type=Path, default=DEFAULT_TABLES)
    ap.add_argument("--schemas", type=Path, default=DEFAULT_SCHEMAS)
    ap.add_argument("--output", type=Path, default=PROJECT / "data/jobs/generated")
    ap.add_argument("--evidence", type=Path, default=PROJECT / "evidence/jobs/skill-defs-build.json")
    args = ap.parse_args()
    T, S = args.tables, args.schemas
    checks = Checks()

    # ------------------------------------------------------------------ sheets
    sh = {}
    for name in ["Action", "Trait", "TraitTransient", "ClassJobCategory", "ActionTimeline", "ActionCastTimeline",
                 "ActionCastVFX", "ActionIndirection"]:
        sh[name] = load(T, name, S)
    for name in ["ActionTransient", "ClassJob", "Status", "ActionProcStatus", "ActionCategory", "ActionSetting", "VFX"]:
        sh[name] = load_raw(T, name)
    sh["ReplaceAction"] = read_subrow_sheet(T, "ReplaceAction")
    sh["ClassJobActionUI"] = read_subrow_sheet(T, "ClassJobActionUI")
    A, AT = sh["Action"].rows, sh["ActionTransient"].rows
    TR, TT = sh["Trait"].rows, sh["TraitTransient"].rows
    CJ, CJC, ST = sh["ClassJob"].rows, sh["ClassJobCategory"].rows, sh["Status"].rows
    APS, ACAT = sh["ActionProcStatus"].rows, sh["ActionCategory"].rows
    ATL, ACTL, ACVFX, VFX = sh["ActionTimeline"].rows, sh["ActionCastTimeline"].rows, sh["ActionCastVFX"].rows, sh["VFX"].rows
    AIND, ASET = sh["ActionIndirection"].rows, sh["ActionSetting"].rows
    RA, CJUI = sh["ReplaceAction"].rows, sh["ClassJobActionUI"].rows
    schema_notes = {
        "Action": sh["Action"].adaptation,
        "ReplaceAction": "Shipped schemas/ReplaceAction.yml declares 12 fields; the local sheet has 15 columns and is a "
                         "subrow (variant 2) sheet. The schema is not used; columns are mapped by the checks below.",
        "unschemaedNaming": "ColumnN = N-th column in physical (offset, type) order, as in local_excel.read_sheet; "
                            "sourceColumn/offset are recorded in columnMappings.",
    }

    # ------------------------------------------------------------------ Action column checks (schema adaptation)
    for aid, field, exp in [(141, "ClassJob", 7), (141, "ClassJobLevel", 2), (3577, "ClassJobLevel", 60),
                            (29649, "IsPvP", True), (141, "IsPvP", False), (7560, "IsRoleAction", True),
                            (3561, "UnlockLink", 66622), (141, "PrimaryCostType", 3), (141, "PrimaryCostValue", 8),
                            (37, "ActionCombo", 31), (42, "ActionCombo", 37), (152, "Cast100ms", 35)]:
        checks.add("Action", field, field, f"Action[{aid}].{field}", exp, A[aid][field], **col_meta(sh["Action"], field))

    # ------------------------------------------------------------------ ClassJob mapping
    cjm = sh["ClassJob"]
    for rid, col, exp, meaning in [
        (25, "Column0", "黑魔道士", "Name"), (25, "Column1", "BLM", "Abbreviation"), (19, "Column1", "PLD", "Abbreviation"),
        (25, "Column37", 7, "ClassJobParent"), (19, "Column37", 1, "ClassJobParent"), (36, "Column37", 36, "ClassJobParent"),
        (19, "Column38", 1, "Role (1 tank)"), (24, "Column38", 4, "Role (4 healer)"), (22, "Column38", 2, "Role (2 melee)"),
        (25, "Column28", 203, "LimitBreak1"), (25, "Column29", 204, "LimitBreak2"), (25, "Column30", 205, "LimitBreak3"),
        (19, "Column28", 197, "LimitBreak1"), (40, "Column42", 70, "StartingLevel"), (41, "Column42", 80, "StartingLevel"),
        (25, "Column6", 66609, "UnlockQuest (matches blackmage-v31 requiredUnlocks jobquest.66609)"),
        (19, "Column34", 1, "ReplaceAction row index"), (25, "Column34", 7, "ReplaceAction row index"),
        (40, "Column34", 19, "ReplaceAction row index"), (36, "Column34", 0, "ReplaceAction row index (BLU has none)"),
    ]:
        checks.add("ClassJob", col, meaning, f"ClassJob[{rid}].{col}", exp, CJ[rid][col], **col_meta(cjm, col))
    checks.add("ClassJob", "Column49", "IsLimitedJob (only BLU true)", "rows with Column49 true", [36],
               sorted(r for r, v in CJ.items() if v["Column49"]), **col_meta(cjm, "Column49"))
    combat_ids = sorted(j for j, v in CJ.items() if j and v["Column38"] in ROLE_NAMES)
    out_of_scope = sorted(j for j, v in CJ.items() if j and v["Column0"] and j not in combat_ids)
    assert len(combat_ids) == 31, combat_ids
    checks.add("ClassJob", "Column38", "combat rows (role 1-4)", "count", 31, len(combat_ids))

    def job_info(j):
        v = CJ[j]
        parent = v["Column37"]
        return {"id": j, "abbr": v["Column1"], "name": v["Column0"], "nameEnglish": v["Column4"],
                "role": ROLE_NAMES[v["Column38"]], "parentId": parent if parent != j else None,
                "parentAbbr": CJ[parent]["Column1"] if parent != j else None,
                "isBaseClass": parent == j and any(CJ[k]["Column37"] == j and k != j for k in combat_ids),
                "startingLevel": v["Column42"], "unlockQuestId": v["Column6"] or None, "soulCrystalItemId": v["Column5"] or None,
                "limitBreakActionIds": [v["Column28"], v["Column29"], v["Column30"]],
                "replaceActionRow": v["Column34"] or None, "isLimitedJob": bool(v["Column49"])}

    jobs = {j: job_info(j) for j in combat_ids}
    abbr_of = {j: jobs[j]["abbr"] for j in jobs}

    # ------------------------------------------------------------------ Status mapping
    stm = sh["Status"]
    for rid, col, exp, meaning in [(161, "Column0", "雷電", "Name"), (1211, "Column7", 3, "MaxStacks"),
                                   (1368, "Column7", 4, "MaxStacks"), (1177, "Column7", 3, "MaxStacks"),
                                   (1368, "Column8", 20, "ClassJobCategory (20 = 騎士)"),
                                   (2217, "Column8", 24, "ClassJobCategory (24 = 吟遊詩人)"),
                                   (161, "Column9", 2, "StatusCategory (2 detrimental)"),
                                   (76, "Column9", 1, "StatusCategory (1 beneficial)"),
                                   (161, "Column2", 210457, "Icon")]:
        checks.add("Status", col, meaning, f"Status[{rid}].{col}", exp, ST[rid][col], **col_meta(stm, col))
    checks.add("ClassJobCategory", "Name", "row 20 name", "ClassJobCategory[20].Name", "騎士", CJC[20]["Name"])
    checks.add("ClassJobCategory", "Name", "row 24 name", "ClassJobCategory[24].Name", "吟遊詩人", CJC[24]["Name"])
    status_by_name = defaultdict(list)
    for sid, v in ST.items():
        if v["Column0"]:
            status_by_name[v["Column0"]].append(sid)

    def status_brief(sid):
        v = ST.get(sid)
        if not v:
            return {"id": sid, "status": "missing-row"}
        return {"id": sid, "name": v["Column0"]}

    def cjc_has(cat_id, abbr):
        return bool(CJC.get(cat_id, {}).get(abbr))

    # ------------------------------------------------------------------ ActionIndirection / ActionSetting checks
    checks.add("ActionIndirection", "Name/PreviousComboAction", "follow-up action and its predecessor",
               "row with Name=25748 has PreviousComboAction", 16459,
               next((v["PreviousComboAction"] for v in AIND.values() if v["Name"] == 25748), None))
    aset_pairs = {(v["Column0"], v["Column1"]) for v in ASET.values() if v["Column0"]}
    checks.add("ActionSetting", "Column0->Column1", "base action enables follow-up action", "(3573,36988) present",
               True, (3573, 36988) in aset_pairs)
    checks.add("ActionSetting", "Column0->Column1", "base action enables follow-up action", "(136,37009) present",
               True, (136, 37009) in aset_pairs)

    # ------------------------------------------------------------------ membership
    def cat_member(aid, abbr):
        a = A[aid]
        return (not a["IsPvP"]) and a["IsPlayerAction"] and a["ClassJobLevel"] > 0 and bool(a["Name"]) \
            and cjc_has(a["ClassJobCategory"], abbr)

    members: dict[int, dict[int, list[str]]] = {j: {} for j in combat_ids}
    for aid, a in A.items():
        if a["IsPvP"] or not a["IsPlayerAction"] or a["ClassJobLevel"] <= 0 or not a["Name"]:
            continue
        cat = CJC.get(a["ClassJobCategory"], {})
        for j in combat_ids:
            if cat.get(abbr_of[j]):
                members[j].setdefault(aid, []).append("classJobCategory-flag")
    for j in combat_ids:
        for tier, lb in enumerate(jobs[j]["limitBreakActionIds"], 1):
            if lb:
                members[j].setdefault(lb, []).append(f"classJob-limitBreak-{tier}")
    # ACN split check: SMN and SCH must not receive each other's own actions
    smn_own = {a for a in members[27] if A[a]["ClassJob"] == 27}
    sch_own = {a for a in members[28] if A[a]["ClassJob"] == 28}
    checks.add("Action", "ClassJobCategory", "membership isolation", "SMN-owned in SCH / SCH-owned in SMN",
               [0, 0], [len(smn_own & set(members[28])), len(sch_own & set(members[27]))])

    # ReplaceAction: row key -> job (ClassJob Column34). Verify base actions are members.
    row_to_job = {jobs[j]["replaceActionRow"]: j for j in combat_ids if jobs[j]["replaceActionRow"]}
    ra_total = ra_member = 0
    replace_entries = defaultdict(list)
    for row, subs in RA.items():
        j = row_to_job.get(row)
        for sub, v in subs.items():
            base = v["Column0"]
            if not base or base not in A:
                continue
            if j is None:
                replace_entries[None].append((row, sub, v))
                continue
            ra_total += 1
            ra_member += bool(base in members[j])
            replace_entries[j].append((row, sub, v))
    checks.ratio("ReplaceAction", "row key", "row key equals ClassJob.Column34 (Column33 includes BLU and misaligns from row 16)",
                 "base action (Column0) is a member of the keyed job", ra_member, ra_total, 0.95)

    # For every type value: how often is param a Trait of the job family, a Status named in the
    # base/replacement text, a small index (<= 10) or zero.
    type_eval = defaultdict(Counter)
    for j, entries in replace_entries.items():
        if j is None:
            continue
        family = {j, jobs[j]["parentId"]}
        for row, sub, v in entries:
            for k in range(4):
                target, param, typ = v[f"Column{1 + k}"], v[f"Column{5 + k}"], v[f"Column{9 + k}"]
                if not target:
                    continue
                e = type_eval[typ]
                e["total"] += 1
                e["zero"] += param == 0
                e["smallIndex"] += 0 < param <= 10
                e["trait"] += param in TR and TR[param]["ClassJob"] in family
                name = ST.get(param, {}).get("Column0", "") if param > 10 else ""
                txt = "".join(se_text(AT[x]["Column0RawHex"], j, 100) for x in (target, v["Column0"])
                              if AT.get(x, {}).get("Column0RawHex"))
                e["statusNamed"] += bool(name) and name in txt
    replace_type_meaning = {}
    for typ, e in sorted(type_eval.items()):
        nonzero = e["total"] - e["zero"]
        if e["trait"] and e["trait"] / e["total"] >= 0.9:
            meaning = "trait"
        elif nonzero and e["statusNamed"] / nonzero >= 0.95:
            meaning = "status" if not e["zero"] else "status-or-none (param 0 = condition stated only in text)"
            if e["statusNamed"] + e["zero"] < e["total"]:
                meaning += f" ({e['statusNamed']} of {nonzero} non-zero params name a status found in the action text)"
        elif e["smallIndex"] == e["total"]:
            meaning = "small-index (job state / combo stage; semantics unresolved)"
        elif e["zero"] == e["total"]:
            meaning = "none (condition stated only in description text)"
        else:
            meaning = "unresolved"
        replace_type_meaning[typ] = meaning
        checks.items.append({"sheet": "ReplaceAction", "column": f"Column9-12 type {typ}", "meaning": meaning,
                             "check": "param classification counts", **dict(e),
                             "pass": None if meaning.startswith(("small-index", "none", "unresolved")) else True})

    # conditional membership: replacements / follow-ups not flagged as player actions
    def add_conditional(j, aid, reason):
        if aid in A and not A[aid]["IsPvP"] and A[aid]["Name"] and cjc_has(A[aid]["ClassJobCategory"], abbr_of[j]):
            members[j].setdefault(aid, []).append(reason)
    for j in combat_ids:
        for row, sub, v in replace_entries.get(j, []):
            for k in range(4):
                if v[f"Column{1 + k}"]:
                    add_conditional(j, v[f"Column{1 + k}"], "replaceAction-target")
        for v in AIND.values():
            if v["PreviousComboAction"] in members[j]:
                add_conditional(j, v["Name"], "actionIndirection-followUp")
        for v in ASET.values():
            if v["Column0"] in members[j]:
                add_conditional(j, v["Column1"], "actionSetting-followUp")

    # ClassJobActionUI check: row = ClassJob id
    ui_total = ui_member = 0
    for row, subs in CJUI.items():
        if row not in jobs:
            continue
        for v in subs.values():
            if v["Column0"] in A:
                ui_total += 1
                ui_member += v["Column0"] in members[row]
    checks.ratio("ClassJobActionUI", "row key/Column0", "row key = ClassJob id; Column0 = action in the job's action list UI",
                 "Column0 is a member of the keyed job", ui_member, ui_total, 0.9)
    ui_root = defaultdict(dict)
    for row, subs in CJUI.items():
        for v in subs.values():
            if v["Column0"] in A and v["Column1"] in A and v["Column1"] != v["Column0"]:
                ui_root[row][v["Column0"]] = v["Column1"]

    # ActionProcStatus check
    aps_total = aps_ok = 0
    for aid, a in A.items():
        if a["ActionProcStatus"] and not a["IsPvP"] and a["IsPlayerAction"]:
            sid = APS.get(a["ActionProcStatus"], {}).get("Column0")
            if sid and sid in ST:
                aps_total += 1
                aps_ok += bool(ST[sid]["Column0"]) and ST[sid]["Column0"] in AT.get(aid, {}).get("Column0", "")
    checks.ratio("ActionProcStatus", "Column0", "status id that lights the action (proc)",
                 "Status name appears in the action's own description", aps_ok, aps_total, 0.5)

    # GCD group check
    cd = Counter()
    for aid, a in A.items():
        if a["IsPlayerAction"] and not a["IsPvP"] and a["ActionCategory"] in (2, 3) and a["ClassJob"] in jobs:
            cd[a["CooldownGroup"] == GCD_GROUP or a["AdditionalCooldownGroup"] == GCD_GROUP] += 1
    checks.ratio("Action", "CooldownGroup", "58 = shared global recast for spells/weaponskills",
                 "spell/weaponskill rows with CooldownGroup or AdditionalCooldownGroup 58", cd[True], cd[True] + cd[False], 0.9)
    tg_ok = tg_total = 0
    for aid_, a_ in A.items():
        if a_["SecondaryCostType"] in (62, 63) and a_["IsPlayerAction"] and not a_["IsPvP"]:
            tg_total += 1
            v_ = a_["SecondaryCostValue"]
            owner_ = a_["ClassJob"]
            fam_ = {owner_} | {k for k, info_ in jobs.items() if info_.get("parentId") == owner_}
            tg_ok += v_ in TR and TR[v_]["ClassJob"] in fam_
    checks.ratio("Action", "SecondaryCostType 62/63", "SecondaryCostValue is a Trait id of the owning class or its job (trait gate, not a resource)",
                 "player actions with secondary cost type 62/63 whose value is a Trait of the owner family", tg_ok, tg_total, 0.9)
    checks.add("ActionCategory", "Column0", "category names", "rows 2/3/4/9/15",
               ["魔法", "戰技", "能力", "極限爆發", "極限爆發"], [ACAT[i]["Column0"] for i in (2, 3, 4, 9, 15)])

    # ------------------------------------------------------------------ quests referenced
    quest_ids = {a["UnlockLink"] for a in A.values() if a["UnlockLink"] >= 65536} | \
                {t["Quest"] for t in TR.values() if t["Quest"]} | {jobs[j]["unlockQuestId"] for j in jobs if jobs[j]["unlockQuestId"]}
    quest_sheet = read_sheet(T, "Quest", row_ids=quest_ids)
    quests = quest_sheet.rows
    sh["Quest(subset)"] = quest_sheet
    checks.add("Quest", "Column0", "Name", "Quest[66622] name present", True, bool(quests.get(66622, {}).get("Column0")))

    def quest_ref(qid):
        if not qid:
            return None
        q = quests.get(qid)
        return {"id": qid, "name": q["Column0"] if q else None, "status": "ok" if q else "not-a-quest-row"}

    # ------------------------------------------------------------------ text evaluation helpers
    sestr_issues = Counter()
    sestr_issue_rows = defaultdict(set)

    def brackets_for(raw_hex, job_id, start_level):
        """[(from, to, text)] collapsing identical evaluations across levels, plus SeString issues."""
        start = max(1, start_level)
        ev0 = Evaluation()
        first = se_text(raw_hex, job_id, start, ev0)
        issues = Counter(ev0.issues)
        if PARAM_LEVEL not in ev0.params:
            return [(start, MAX_LEVEL, first)], issues
        out = []
        cur_from, cur_text = start, first
        for lv in range(start + 1, MAX_LEVEL + 1):
            ev = Evaluation()
            t = se_text(raw_hex, job_id, lv, ev)
            issues.update(ev.issues)
            if t != cur_text:
                out.append((cur_from, lv - 1, cur_text))
                cur_from, cur_text = lv, t
        out.append((cur_from, MAX_LEVEL, cur_text))
        return out, issues

    def timeline_key(tid):
        r = ATL.get(tid)
        return {"rowId": tid, "key": r["Key"] if r else None} if tid else None

    def vfx_key(vid):
        r = VFX.get(vid)
        return {"rowId": vid, "key": r["Column0"] if r else None} if vid else None

    def presentation(a):
        ct = ACTL.get(a["AnimationStart"]) if a["AnimationStart"] else None
        cv = ACVFX.get(a["VFX"]) if a["VFX"] else None
        return {
            "castTimeline": {"actionCastTimelineRow": a["AnimationStart"],
                             "timeline": timeline_key(ct["Name"]) if ct else None,
                             "vfx": vfx_key(ct["VFX"]) if ct else None} if a["AnimationStart"] else None,
            "castVfx": {"actionCastVfxRow": a["VFX"], "vfx": vfx_key(cv["VFX"]) if cv else None} if a["VFX"] else None,
            "animationEnd": timeline_key(a["AnimationEnd"]),
            "hitTimeline": timeline_key(a["ActionTimelineHit"]),
            "omenRow": a["Omen"] or None,
            "playbackVerified": False,
        }

    def summarize(items):
        """Compact value summary of one bracket (first occurrence per kind/position/condition)."""
        s = {}
        for it in items:
            k = it["kind"]
            if k not in VALUE_KINDS:
                continue
            if k in ("positionalPotency", "comboPositionalPotency"):
                key = f"{k}.{it.get('position')}"
            elif k in ("conditionalPotency", "conditionalHealPotency"):
                key = f"{k}.{it.get('condition')}"
            elif k == "duration":
                key = f"duration.{it.get('subject') or 'unattached'}"
            elif k == "maxStacks":
                key = f"maxStacks.{it.get('subject') or 'unattached'}"
            else:
                key = k
            val = it.get("value", it.get("seconds", "permanent" if it.get("permanent") else None))
            if k == "duration" and it.get("permanent"):
                val = "permanent"
            entry = {"value": val, "confidence": it["confidence"]}
            if it.get("valueMax") is not None:
                entry["valueMax"] = it["valueMax"]
            s.setdefault(key, entry)
        return s

    # ------------------------------------------------------------------ build per job
    stats = {}
    index_jobs = []
    unresolved_global = []
    all_resource_rows = {}
    stack_statuses = {}
    all_status_names = set(status_by_name)

    for j in combat_ids:
        info = jobs[j]
        abbr = info["abbr"]
        parser = LineParser(status_names=all_status_names, action_names={A[a]["Name"] for a in members[j]})
        action_name_ids = defaultdict(list)
        for aid in members[j]:
            action_name_ids[A[aid]["Name"]].append(aid)
        trait_ids = sorted(t for t, v in TR.items() if v["Name"] and v["Level"] > 0 and
                           (cjc_has(v["ClassJobCategory"], abbr) or v["ClassJob"] == j))
        traits_by_level = defaultdict(list)
        for t in trait_ids:
            traits_by_level[TR[t]["Level"]].append(t)

        def candidates_for_status(name):
            ids = status_by_name.get(name, [])
            specific = [s for s in ids if ST[s]["Column8"] != 1 and cjc_has(ST[s]["Column8"], abbr)]
            general = [s for s in ids if ST[s]["Column8"] == 1]
            return specific, general, ids

        statuses_used = defaultdict(lambda: {"links": []})
        actions_out = []
        resource_hints = []
        line_stats = Counter()
        value_stats = Counter()
        job_unresolved = []

        for aid in sorted(members[j], key=lambda x: (A[x]["ClassJobLevel"], x)):
            a = A[aid]
            raw = AT.get(aid, {}).get("Column0RawHex", "")
            unlock = a["ClassJobLevel"]
            br_list, issues = brackets_for(raw, j, unlock) if raw else ([], Counter())
            for k, c in issues.items():
                sestr_issues[k] += c
                sestr_issue_rows[k].add(aid)
            brackets = []
            for (lo, hi, txt) in br_list:
                parsed = parser.parse(txt)
                all_durs = [it for it in parsed["items"] if it["kind"] == "duration"]
                if len(all_durs) == 1 and not all_durs[0].get("subject") and \
                        not any(it["kind"] == "grantsEffect" for it in parsed["items"]):
                    all_durs[0].update(subject=a["Name"], confidence="high",
                                       subjectRule="only duration clause and no other named effect: the action's own effect")
                for ln in parsed["lines"]:
                    line_stats[ln["state"]] += 1
                for it in parsed["items"]:
                    if it["kind"] in VALUE_KINDS:
                        value_stats["total"] += 1
                        value_stats[it["confidence"]] += 1
                b = {"fromLevel": lo, "toLevel": hi, "text": txt, "values": summarize(parsed["items"]),
                     "items": parsed["items"],
                     "lineCoverage": dict(Counter(l["state"] for l in parsed["lines"])),
                     "unparsedFragments": [{"line": l["text"], "residue": l.get("residue"), "state": l["state"]}
                                           for l in parsed["lines"] if l["state"] != "full"]}
                if lo > max(1, unlock) and traits_by_level.get(lo):
                    b["bracketStartTraitCandidates"] = [{"traitId": t, "name": TR[t]["Name"]} for t in traits_by_level[lo]]
                brackets.append(b)
            # ---- statuses
            granted, required, consumed = [], [], []
            if a["StatusGainSelf"]:
                granted.append({**status_brief(a["StatusGainSelf"]), "via": "Action.StatusGainSelf", "provenance": "sheet", "confidence": "high"})
            proc = None
            if a["ActionProcStatus"]:
                sid = APS.get(a["ActionProcStatus"], {}).get("Column0")
                if sid:
                    proc = {**status_brief(sid), "via": "Action.ActionProcStatus->ActionProcStatus.Column0", "provenance": "sheet",
                            "meaning": "status that highlights/enables this action"}
            names_seen = set()
            for b in brackets:
                for it in b["items"]:
                    if it["kind"] == "grantsEffect" and it["name"] not in names_seen:
                        names_seen.add(it["name"])
                        spec, gen, allids = candidates_for_status(it["name"])
                        cand = spec or gen
                        link = {"name": it["name"], "stacks": it.get("stacks"), "chancePercent": it.get("chancePercent"),
                                "statusCandidates": [status_brief(s) for s in cand][:8],
                                "allNameMatches": len(allids), "provenance": "parsed-from-description",
                                "confidence": "high" if len(cand) == 1 else "medium" if cand else "low",
                                "sourceSpan": it["sourceSpan"], "fromLevel": b["fromLevel"]}
                        durs = [x for x in b["items"] if x["kind"] == "duration" and x.get("subject") == it["name"]]
                        if durs:
                            link["durationSeconds"] = durs[0].get("seconds")
                            link["permanent"] = durs[0].get("permanent")
                        granted.append(link)
                        for s in cand:
                            statuses_used[s]["links"].append({"actionId": aid, "relation": "granted-by-text", "confidence": link["confidence"],
                                                              "durationSeconds": link.get("durationSeconds"), "fromLevel": b["fromLevel"]})
                        if not cand:
                            job_unresolved.append({"actionId": aid, "issue": "effect-name-without-status-row", "name": it["name"]})
                    elif it["kind"] == "requirement":
                        for c in it.get("conditions", []):
                            if c["type"] in ("statusPresent", "statusAbsent") and c["status"] not in names_seen:
                                names_seen.add(c["status"])
                                spec, gen, allids = candidates_for_status(c["status"])
                                cand = spec or gen
                                required.append({"name": c["status"], "type": c["type"], "statusCandidates": [status_brief(s) for s in cand][:8],
                                                 "provenance": "parsed-from-description", "confidence": "high" if len(cand) == 1 else "medium" if cand else "low"})
                                for s in cand:
                                    statuses_used[s]["links"].append({"actionId": aid, "relation": "required-by-text"})
                    elif it["kind"] == "gaugeSpend":
                        consumed.append({"resource": it["resource"], "amount": it["amount"], "sourceSpan": it["sourceSpan"],
                                         "provenance": "parsed-from-description"})
            # status that carries the action's own name (DoT/HoT/self-buff rows are usually named after the action)
            spec_own, _, _ = candidates_for_status(a["Name"])
            if spec_own and a["Name"] not in names_seen and not any(g.get("id") in spec_own for g in granted):
                over_time = [it for b in brackets for it in b["items"]
                             if it["kind"] in ("dotPotency", "hotPotency") or
                             (it["kind"] == "duration" and it.get("subject") in ("dot", "hot"))]
                durs = [it.get("seconds") for b in brackets[-1:] for it in b["items"]
                        if it["kind"] == "duration" and it.get("subject") in ("dot", "hot", None)]
                link = {"name": a["Name"], "statusCandidates": [status_brief(s) for s in spec_own][:8],
                        "allNameMatches": len(status_by_name.get(a["Name"], [])),
                        "provenance": "inferred", "rule": "Status row with the action's own name in the job's ClassJobCategory",
                        "confidence": "high" if len(spec_own) == 1 and over_time and len(status_by_name[a["Name"]]) == 1 else "medium",
                        "overTimeEffect": bool(over_time), "durationSeconds": durs[0] if durs else None}
                granted.append(link)
                for s in spec_own:
                    statuses_used[s]["links"].append({"actionId": aid, "relation": "same-name-as-action", "confidence": link["confidence"],
                                                      "durationSeconds": link["durationSeconds"]})
            for g in granted:
                if g.get("via") == "Action.StatusGainSelf":
                    statuses_used[g["id"]]["links"].append({"actionId": aid, "relation": "StatusGainSelf"})
            if proc:
                statuses_used[proc["id"]]["links"].append({"actionId": aid, "relation": "ActionProcStatus"})
            # ---- gauge hints (deduplicated across brackets by kind+span)
            seen, hints = set(), []
            for b in brackets:
                for it in b["items"]:
                    keep = it["kind"] in ("gaugeGain", "gaugeSpend", "gaugeDrain", "potencyScalesWith", "maxStacks") or (
                        it["kind"] == "requirement" and any(c["type"] in ("resourceAtLeast", "resourceBelow") for c in it.get("conditions", []))) or (
                        it["kind"] == "grantsEffect" and it.get("stacks") and not status_by_name.get(it["name"]))
                    if not keep or (it["kind"], it["sourceSpan"]) in seen:
                        continue
                    seen.add((it["kind"], it["sourceSpan"]))
                    hints.append({"fromLevel": b["fromLevel"], "toLevel": b["toLevel"], **it, "provenance": "parsed-from-description"})
            for h in hints:
                resource_hints.append({"actionId": aid, "actionName": a["Name"], **h})

            # ---- costs
            def cost(side):
                t, v = a[f"{side}CostType"], a[f"{side}CostValue"]
                if not t:
                    return None
                out = {"type": t, "value": v, "provenance": "sheet"}
                interp = None
                last_text = brackets[-1]["text"] if brackets else ""
                last_items = brackets[-1]["items"] if brackets else []
                if side == "Primary" and t == 3:
                    interp = {"resource": "MP", "amount": v * 100, "rule": "type 3 = MP, value x100 (Action[141] Fire 8 -> 800 MP)", "confidence": "high"}
                elif side == "Primary" and t == 4:
                    interp = {"resource": "MP", "amount": "all", "minimumMp": v * 100, "rule": "type 4 = all remaining MP (Flare/Despair); value x100 = minimum", "confidence": "medium"}
                elif side == "Secondary" and t in (62, 63) and v in TR and TR[v]["ClassJob"] in (
                        {j, info["parentId"], a["ClassJob"]} | {k for k, i_ in jobs.items() if i_.get("parentId") == a["ClassJob"]}):
                    interp = {"traitGate": {"id": v, "name": TR[v]["Name"], "level": TR[v]["Level"]},
                              "rule": "secondary cost types 62/63 hold a Trait id of the owning class/job (62: trait that grants the action, 63: trait that upgrades/replaces it); not a resource",
                              "confidence": "medium"}
                elif v > 10 and v in ST and ST[v]["Column0"] and ST[v]["Column0"] in last_text:
                    interp = {"requiresStatus": status_brief(v), "rule": "value is a Status id whose name appears in the action text", "confidence": "medium"}
                else:
                    reqs = [c for it in last_items if it["kind"] == "requirement" for c in it.get("conditions", []) if c["type"] == "resourceAtLeast"]
                    match = [c for c in reqs if c["amount"] == v]
                    spends = [it for it in last_items if it["kind"] == "gaugeSpend"]
                    if match:
                        interp = {"resource": match[0]["resource"], "amount": v, "unit": match[0]["unit"],
                                  "rule": "requirement text names a resource with the same amount", "confidence": "high"}
                    elif len(reqs) == 1:
                        interp = {"resource": reqs[0]["resource"], "amount": v, "rule": "single resource requirement in text; amount differs",
                                  "confidence": "low"}
                    elif spends:
                        interp = {"resource": spends[0]["resource"], "amount": v, "rule": "spend clause in text", "confidence": "low"}
                if interp:
                    out["interpretation"] = {**interp, "provenance": "inferred"}
                return out
            pc, sc = cost("Primary"), cost("Secondary")
            combo = a["ActionCombo"]
            parsed_pred = next((it["names"] for b in brackets for it in b["items"] if it["kind"] == "comboPredecessor"), None)
            combo_conf = None
            if combo:
                combo_conf = "high" if parsed_pred and A.get(combo, {}).get("Name") in parsed_pred else "medium"
            lb_tier = next((i + 1 for i, x in enumerate(info["limitBreakActionIds"]) if x == aid), None)
            # ---- replacements from all sources
            repl = []
            for row, sub, v in replace_entries.get(j, []):
                if v["Column0"] == aid or aid in [v[f"Column{1 + k}"] for k in range(4)]:
                    for k in range(4):
                        tgt = v[f"Column{1 + k}"]
                        if not tgt:
                            continue
                        typ, param = v[f"Column{9 + k}"], v[f"Column{5 + k}"]
                        meaning = replace_type_meaning.get(typ, "unresolved")
                        entry = {"base": {"id": v["Column0"], "name": A[v["Column0"]]["Name"]},
                                 "replacement": {"id": tgt, "name": A.get(tgt, {}).get("Name")},
                                 "type": typ, "param": param, "typeMeaning": meaning, "source": f"ReplaceAction[{row}].{sub}",
                                 "provenance": "sheet"}
                        if meaning == "trait" and param in TR:
                            entry["trait"] = {"id": param, "name": TR[param]["Name"], "level": TR[param]["Level"]}
                        elif meaning.startswith("status") and param and param in ST:
                            entry["status"] = status_brief(param)
                        repl.append(entry)
            follow = [{"id": v["Name"], "name": A.get(v["Name"], {}).get("Name"), "source": "ActionIndirection"}
                      for v in AIND.values() if v["PreviousComboAction"] == aid]
            follow += [{"id": v["Column1"], "name": A.get(v["Column1"], {}).get("Name"), "source": "ActionSetting"}
                       for v in ASET.values() if v["Column0"] == aid and v["Column1"]]
            preceded = [{"id": v["PreviousComboAction"], "name": A.get(v["PreviousComboAction"], {}).get("Name"), "source": "ActionIndirection"}
                        for v in AIND.values() if v["Name"] == aid]
            preceded += [{"id": v["Column0"], "name": A.get(v["Column0"], {}).get("Name"), "source": "ActionSetting"}
                         for v in ASET.values() if v["Column1"] == aid]
            root = ui_root.get(j, {}).get(aid) or (ui_root.get(info["parentId"], {}).get(aid) if info["parentId"] else None)
            rec = {
                "id": aid, "name": a["Name"],
                "owner": {"classJobId": a["ClassJob"], "abbr": CJ.get(a["ClassJob"], {}).get("Column1") if a["ClassJob"] > 0 else None,
                          "ownedByThisJob": a["ClassJob"] == j, "ownedByBaseClass": a["ClassJob"] == info["parentId"]},
                "membership": sorted(set(members[j][aid])),
                "flags": {"roleAction": a["IsRoleAction"], "limitBreakTier": lb_tier,
                          "conditionalOnly": not cat_member(aid, abbr) and lb_tier is None,
                          "isPlayerAction": a["IsPlayerAction"], "limitedJob": info["isLimitedJob"]},
                "sheet": {
                    "unlockLevel": unlock, "unlockLink": a["UnlockLink"] or None,
                    "unlockQuest": quest_ref(a["UnlockLink"]) if a["UnlockLink"] >= 65536 else None,
                    "actionCategory": {"id": a["ActionCategory"], "name": ACAT.get(a["ActionCategory"], {}).get("Column0")},
                    "gcd": a["CooldownGroup"] == GCD_GROUP or a["AdditionalCooldownGroup"] == GCD_GROUP,
                    "castSeconds": a["Cast100ms"] / 10, "extraCastSeconds": a["ExtraCastTime100ms"] / 10,
                    "recastSeconds": a["Recast100ms"] / 10, "cooldownGroup": a["CooldownGroup"],
                    "additionalCooldownGroup": a["AdditionalCooldownGroup"] or None, "maxCharges": a["MaxCharges"],
                    "primaryCost": pc, "secondaryCost": sc,
                    "rangeMeters": a["Range"], "effectRangeMeters": a["EffectRange"], "xAxisModifier": a["XAxisModifier"],
                    "castType": a["CastType"], "aspect": a["Aspect"], "attackType": a["AttackType"],
                    "targets": {k: a[k] for k in ("CanTargetSelf", "CanTargetParty", "CanTargetAlliance", "CanTargetHostile",
                                                  "CanTargetAlly", "TargetArea", "CanTargetOwnPet", "CanTargetPartyPet")},
                    "requiresLineOfSight": a["RequiresLineOfSight"], "needToFaceTarget": a["NeedToFaceTarget"],
                    "affectsPosition": a["AffectsPosition"], "preservesCombo": a["PreservesCombo"],
                    "comboPredecessor": {"id": combo, "name": A.get(combo, {}).get("Name")} if combo else None,
                    "statusGainSelf": status_brief(a["StatusGainSelf"]) if a["StatusGainSelf"] else None,
                    "procStatus": proc,
                    "icon": {"id": a["Icon"], "path": icon_path(a["Icon"])},
                    "presentation": presentation(a),
                    "behaviourType": a["BehaviourType"],
                },
                "inferred": {
                    "targetShape": {"castTypeShape": CAST_TYPE_SHAPES.get(a["CastType"], "unknown"),
                                    "descriptionShape": next((it.get("shape") for b in brackets for it in b["items"] if it["kind"] == "attack"), None),
                                    "rule": "CastType -> shape by agreement with description wording (evidence castTypeEvidence)"},
                    "rangeNote": "Range -1: the equipped weapon's auto-attack range (melee or bow/gun); metres not stored in the sheet" if a["Range"] == -1 else None,
                    "comboConfidence": combo_conf,
                    "comboWindowSeconds": {"value": None, "status": NOT_DERIVABLE,
                                           "note": "combo window is server behaviour; take it from the official job guide"} if combo else None,
                    "uiFamilyRoot": {"id": root, "name": A[root]["Name"], "source": "ClassJobActionUI.Column1"} if root else None,
                },
                "parsed": {"levelBrackets": brackets, "comboPredecessorText": parsed_pred},
                "statuses": {"granted": granted, "required": required, "consumedResources": consumed},
                "gaugeHints": hints,
                "replacements": {"replaceAction": repl, "followUps": follow, "followsFrom": preceded},
                "traitLinks": [],
            }
            if not raw:
                rec["parsed"]["note"] = "no ActionTransient description text"
            actions_out.append(rec)

        # ---- traits
        traits_out = []
        rec_by_id = {r["id"]: r for r in actions_out}
        names_sorted = sorted(action_name_ids, key=len, reverse=True)
        for t in trait_ids:
            tv = TR[t]
            raw = TT.get(t, {}).get("DescriptionRawHex", "")
            ev = Evaluation()
            txt = se_text(raw, j, MAX_LEVEL, ev) if raw else ""
            for k, c in ev.issues.items():
                sestr_issues["trait:" + k] += c
            parsed = parser.parse(txt) if txt else {"items": [], "lines": []}
            masked, mentions = txt, []
            for nm in names_sorted:
                if nm and nm in masked:
                    mentions.append({"name": nm, "actionIds": sorted(action_name_ids[nm])})
                    masked = masked.replace(nm, "\0" * len(nm))
            mods = []
            for m in re.finditer(r"(?P<a>[^\s，。、「」]+?)的(?P<what>威力|持續傷害威力|恢復力|持續時間|複唱時間|冷卻時間|詠唱時間|MP消耗量|效果時間)"
                                 r"(?:提升|提高|延長|縮短|減少|降低|變為|增加)?至(?P<v>\d+(?:\.\d+)?)(?P<u>秒|%)?", txt):
                ids = action_name_ids.get(m.group("a"), [])
                val = float(m.group("v")) if "." in m.group("v") else int(m.group("v"))
                mods.append({"actionName": m.group("a"), "actionIds": ids, "field": m.group("what"), "value": val,
                             "unit": m.group("u"), "sourceSpan": m.group(0), "provenance": "parsed-from-description",
                             "confidence": "high" if ids else "medium"})
            for m in re.finditer(r"(?P<a>[^\s，。、「」]+?)(?:會)?變為(?P<b>[^\s，。、「」]+)", txt):
                mods.append({"kind": "replacementText", "fromName": m.group("a"), "toName": m.group("b"),
                             "fromIds": action_name_ids.get(m.group("a"), []), "toIds": action_name_ids.get(m.group("b"), []),
                             "sourceSpan": m.group(0), "provenance": "parsed-from-description", "confidence": "medium"})
            ra_links = []
            for row, sub, v in replace_entries.get(j, []):
                for k in range(4):
                    if v[f"Column{9 + k}"] == 3 and v[f"Column{5 + k}"] == t and v[f"Column{1 + k}"]:
                        ra_links.append({"base": {"id": v["Column0"], "name": A[v["Column0"]]["Name"]},
                                         "replacement": {"id": v[f"Column{1 + k}"], "name": A.get(v[f"Column{1 + k}"], {}).get("Name")},
                                         "source": f"ReplaceAction[{row}].{sub}", "provenance": "sheet"})
            for mnt in mentions:
                for aid in mnt["actionIds"]:
                    if aid in rec_by_id:
                        rec_by_id[aid]["traitLinks"].append({"traitId": t, "name": tv["Name"], "level": tv["Level"], "relation": "mentioned-in-trait-text"})
            for ln in ra_links:
                for aid in (ln["base"]["id"], ln["replacement"]["id"]):
                    if aid in rec_by_id:
                        rec_by_id[aid]["traitLinks"].append({"traitId": t, "name": tv["Name"], "level": tv["Level"], "relation": "ReplaceAction-upgrade"})
            traits_out.append({
                "id": t, "name": tv["Name"],
                "sheet": {"level": tv["Level"], "classJobId": tv["ClassJob"], "classJobCategory": tv["ClassJobCategory"],
                          "quest": quest_ref(tv["Quest"]), "icon": {"id": tv["Icon"], "path": icon_path(tv["Icon"])},
                          "value": tv["Value"]},
                "description": txt,
                "parsed": {"mentionsActions": mentions, "modifications": mods, "items": parsed["items"],
                           "unparsedFragments": [{"line": l["text"], "residue": l.get("residue"), "state": l["state"]}
                                                 for l in parsed["lines"] if l["state"] != "full"]},
                "replaceActionUpgrades": ra_links,
            })

        # ---- statuses
        statuses_out = []
        for sid in sorted(statuses_used):
            v = ST.get(sid)
            if not v:
                continue
            statuses_out.append({
                "id": sid, "name": v["Column0"],
                "sheet": {"description": v["Column1"], "icon": {"id": v["Column2"], "path": icon_path(v["Column2"])},
                          "maxStacks": v["Column7"], "classJobCategory": {"id": v["Column8"], "name": CJC.get(v["Column8"], {}).get("Name")},
                          "statusCategory": {1: "beneficial", 2: "detrimental"}.get(v["Column9"], v["Column9"])},
                "durationSeconds": {"value": None, "status": NOT_DERIVABLE,
                                    "note": "Status rows carry no duration; see links[].durationSeconds parsed from action text"},
                "links": statuses_used[sid]["links"],
            })

        # ---- job files
        provenance_legend = {"sheet": "read from a local TC sheet column (see evidence columnChecks)",
                             "parsed": "parsed from SeString-evaluated description text at the bracket's job/level",
                             "inferred": "derived by a documented rule; check rule/confidence",
                             NOT_DERIVABLE: "local data does not carry this value; take it from the official guide"}
        common = {"schemaVersion": 1, "sourceClientVersion": CLIENT_VERSION, "job": info,
                  "provenanceLegend": provenance_legend, "generatedBy": "tools/job_audit/build_skill_defs.py",
                  "draftPoolWarning": "Complete source inventory. Never use this list directly as a draft pool."}
        out_dir = args.output / abbr.lower()
        write_json(out_dir / "actions.json", {**common, "actions": actions_out})
        write_json(out_dir / "traits.json", {**common, "traits": traits_out})
        write_json(out_dir / "statuses.json", {**common, "statuses": statuses_out})

        total_lines = sum(line_stats.values())
        stats[abbr] = {
            "classJobId": j, "actions": len(actions_out), "jobOwnActions": sum(r["owner"]["ownedByThisJob"] for r in actions_out),
            "baseClassActions": sum(r["owner"]["ownedByBaseClass"] for r in actions_out),
            "roleActions": sum(r["flags"]["roleAction"] for r in actions_out),
            "limitBreaks": sum(bool(r["flags"]["limitBreakTier"]) for r in actions_out),
            "conditionalOnlyActions": sum(r["flags"]["conditionalOnly"] for r in actions_out),
            "traits": len(traits_out), "statuses": len(statuses_out),
            "levelBrackets": sum(len(r["parsed"]["levelBrackets"]) for r in actions_out),
            "descriptionLines": dict(line_stats),
            "lineCoverageFull": round(line_stats["full"] / total_lines, 4) if total_lines else None,
            "valueItems": dict(value_stats),
            "valueHighConfidenceShare": round(value_stats["high"] / value_stats["total"], 4) if value_stats["total"] else None,
            "unresolvedCount": len(job_unresolved),
        }
        unresolved_global.append({"job": abbr, "items": job_unresolved[:200], "truncated": len(job_unresolved) > 200})
        all_resource_rows[abbr] = resource_hints
        stack_statuses[abbr] = [{"statusId": s["id"], "name": s["name"], "maxStacks": s["sheet"]["maxStacks"],
                                 "classJobCategory": s["sheet"]["classJobCategory"],
                                 "linkedActions": sorted({l["actionId"] for l in s["links"] if l.get("actionId")}),
                                 "provenance": "sheet (Status.MaxStacks)"}
                                for s in statuses_out if (s["sheet"]["maxStacks"] or 0) > 1 and s["sheet"]["classJobCategory"]["id"] != 1]
        index_jobs.append({**info, "files": {k: f"{abbr.lower()}/{k}.json" for k in ("actions", "traits", "statuses")},
                           "counts": {k: stats[abbr][k] for k in ("actions", "traits", "statuses")},
                           "flags": ["limited-job: own learning system; generated but excluded from generic pools until curated"]
                           if info["isLimitedJob"] else []})
        print(abbr, json.dumps({k: stats[abbr][k] for k in ("actions", "traits", "statuses", "lineCoverageFull", "valueHighConfidenceShare")}))

    # ------------------------------------------------------------------ anchors (task-stated sheet facts)
    cache = {}

    def bracket_value(abbr, aid, level, key):
        if abbr not in cache:
            cache[abbr] = json.loads((args.output / abbr.lower() / "actions.json").read_text("utf-8"))
        rec = next(r for r in cache[abbr]["actions"] if r["id"] == aid)
        for b in rec["parsed"]["levelBrackets"]:
            if b["fromLevel"] <= level <= b["toLevel"]:
                v = b["values"].get(key)
                return v["value"] if v else None
        return None
    anchors = [("MRD", 31, 1, "potency", 150), ("WAR", 31, 84, "potency", 200), ("WAR", 31, 94, "potency", 240),
               ("MRD", 37, 4, "potency", 100), ("MRD", 37, 4, "comboPotency", 250),
               ("WAR", 42, 26, "potency", 100), ("WAR", 42, 26, "comboPotency", 380), ("WAR", 42, 83, "comboPotency", 380),
               ("CNJ", 120, 2, "healPotency", 450), ("THM", 144, 6, "dotPotency", 45), ("THM", 144, 6, "potency", 100),
               ("DRG", 88, 80, "dotPotency", 40)]
    for abbr, aid, lv, key, exp in anchors:
        checks.add("ActionTransient(parsed)", key, "task anchor", f"{abbr} {aid} Lv{lv} {key}", exp, bracket_value(abbr, aid, lv, key))
    for aid, owner_abbr, level in [(135, "CNJ", 30), (42, "MRD", 26)]:
        checks.add("Action", "ClassJob/ClassJobLevel", "owner class and level", f"Action[{aid}] owner/level",
                   [owner_abbr, level], [CJ[A[aid]["ClassJob"]]["Column1"], A[aid]["ClassJobLevel"]])

    # ------------------------------------------------------------------ CastType evidence
    cast_ev = defaultdict(Counter)
    for abbr in stats:
        data = cache.get(abbr) or json.loads((args.output / abbr.lower() / "actions.json").read_text("utf-8"))
        cache[abbr] = data
        for r in data["actions"]:
            cast_ev[r["sheet"]["castType"]][r["inferred"]["targetShape"]["descriptionShape"] or "no-attack-clause"] += 1

    # ------------------------------------------------------------------ resource inventory
    resources = build_resource_inventory(all_resource_rows, cache, stack_statuses)
    write_json(args.output / "resources.json", resources)

    # ------------------------------------------------------------------ index + evidence
    index = {"schemaVersion": 1, "sourceClientVersion": CLIENT_VERSION, "generatedBy": "tools/job_audit/build_skill_defs.py",
             "combatJobCount": len(combat_ids), "jobs": index_jobs,
             "outOfScope": [{"id": j, "abbr": CJ[j]["Column1"], "name": CJ[j]["Column0"], "reason": "crafter/gatherer (role 0)"}
                            for j in out_of_scope],
             "resources": "resources.json",
             "overrides": "overrides/ (curated layer; see docs/job-data-pipeline.md)",
             "note": "Generated data is the source layer. The engine merges a curated override layer over it. "
                     "Generated actions are NOT a draft pool."}
    write_json(args.output / "index.json", index)
    totals = Counter()
    for s in stats.values():
        for k in ("actions", "traits", "statuses", "levelBrackets"):
            totals[k] += s[k]
        for k, v in s["descriptionLines"].items():
            totals["lines." + k] += v
        for k, v in s["valueItems"].items():
            totals["values." + k] += v
    sources = []
    for name, sheet in sh.items():
        sources.extend(sheet.sources)
    all_lines = sum(v for k, v in totals.items() if k.startswith("lines."))
    evidence = {
        "schemaVersion": 1, "generatedBy": "tools/job_audit/build_skill_defs.py", "sourceClientVersion": CLIENT_VERSION,
        "tablesRoot": str(T), "schemaNotes": schema_notes,
        "sourceFiles": sources,
        "columnMappings": {name: [{k: c[k] for k in ("name", "sourceColumn", "type", "offset")} for c in sheet.columns]
                           for name, sheet in sh.items() if name in ("ClassJob", "Status", "ReplaceAction", "ClassJobActionUI",
                                                                       "ActionSetting", "ActionProcStatus", "ActionCategory", "VFX")},
        "columnChecks": checks.items,
        "checksFailed": [c for c in checks.items if c.get("pass") is False],
        "replaceActionTypeMeaning": {str(k): v for k, v in replace_type_meaning.items()},
        "castTypeEvidence": {str(k): dict(v) for k, v in sorted(cast_ev.items())},
        "seStringIssues": {k: {"count": c, "actions": sorted(sestr_issue_rows.get(k, []))[:50]} for k, c in sestr_issues.items()},
        "perJob": stats, "totals": dict(totals),
        "totalsDerived": {"lineCoverageFull": round(totals["lines.full"] / all_lines, 4) if all_lines else None,
                          "lineCoverageFullOrPartial": round((totals["lines.full"] + totals["lines.partial"]) / all_lines, 4) if all_lines else None,
                          "valueHighConfidenceShare": round(totals["values.high"] / totals["values.total"], 4) if totals["values.total"] else None},
        "unresolved": unresolved_global,
        "notDerivable": [
            "Status durations (Status rows carry none; only durations stated in action text are parsed)",
            "Combo window length", "Job gauge caps/decay unless stated in text", "Proc rates unless stated in text",
            "Server-side damage formula, potency-to-damage scaling, enmity values",
            "Class level cap (classes are evaluated to Lv100 like jobs; text is level-conditioned only)",
            "Animation/VFX/sound playback timing (keys only; playbackVerified=false)",
            "Job gauge HUD layout/names from ULD (not read in this task; names come from description text)",
        ],
        "limits": [
            "Status links by name are constrained by Status.ClassJobCategory; multiple candidates are listed, not resolved.",
            "ActionComboRoute is not used for PvE combos (PvE rows hold placeholder 17355); Action.ActionCombo is used.",
            "JobHudManual is a HUD tutorial table, not a gauge definition; not used.",
            "Generated actions are a complete source inventory and must never be used directly as a draft pool.",
        ],
    }
    write_json(args.evidence, evidence)
    failed = evidence["checksFailed"]
    print("checks:", len(checks.items), "failed:", len(failed))
    for f in failed:
        print("  FAILED", json.dumps(f, ensure_ascii=False))
    print("totals", json.dumps(evidence["totalsDerived"]))
    if any(c["sheet"] in ("ActionTransient(parsed)", "Action", "ClassJob", "Status") for c in failed):
        sys.exit(2)


if __name__ == "__main__":
    main()
