"""Aggregate per-job gauge/resource evidence from generated action records.

Sources, in order of strength:
  1. Action Primary/Secondary cost type + value (sheet), named through the
     action's own requirement text when the amounts agree (inferred, high);
  2. description clauses: 獲得N點X / 消耗N點X / 消耗全部的X / 發動條件：X N點 /
     最大階數 / 最多可以累積N階 (parsed);
Caps, decay and out-of-combat behaviour are only reported when text states them.
"""
from __future__ import annotations

from collections import defaultdict
import re

NOT_RESOURCE = {"", "MP"}


def _norm(name: str | None) -> str:
    n = (name or "").strip()
    n = re.sub(r"^(自身處於戰鬥狀態且|自身|且)", "", n)
    n = re.sub(r"(狀態中|的?效果|狀態|以上|不足|各)$", "", n)
    return n.strip("，、 ")


def _names(name: str | None) -> list[str]:
    """Split joint phrasing such as 黑魔元、白魔元各 / 黑魔元與白魔元各 into resource names."""
    n = _norm(name)
    parts = [p for p in re.split(r"[、與]", n) if p]
    if len(parts) > 1 and all(2 <= len(p) <= 6 for p in parts):
        return [_norm(p) for p in parts]
    return [n]


def build_resource_inventory(rows_by_job: dict, actions_by_job: dict, stack_statuses: dict | None = None) -> dict:
    result = {
        "schemaVersion": 1, "generatedBy": "tools/job_audit/build_skill_defs.py",
        "legend": {
            "provenBy": "evidence kinds found in local data for the resource name",
            "needsGuide": "properties local sheets do not carry unless the text states them",
            "costTypes": "Action PrimaryCostType/SecondaryCostType numbers whose value matched a named requirement",
        },
        "jobs": {},
    }
    for abbr, rows in rows_by_job.items():
        data = actions_by_job[abbr]
        res = defaultdict(lambda: {"gains": [], "spends": [], "requirements": [], "caps": [], "costTypes": set(), "scales": []})
        for h in rows:
            k = h["kind"]
            base = {"actionId": h["actionId"], "action": h["actionName"], "fromLevel": h["fromLevel"], "span": h["sourceSpan"]}
            if k == "gaugeGain":
                for n in _names(h["resource"]):
                    res[n]["gains"].append({**base, "amount": h.get("amount"), "onCombo": bool(h.get("combo"))})
            elif k in ("gaugeSpend", "gaugeDrain"):
                for n in _names(h["resource"]):
                    res[n]["spends"].append({**base, "amount": h.get("amount"), "kind": k})
            elif k == "potencyScalesWith":
                for n in _names(h["resource"]):
                    res[n]["scales"].append(base)
            elif k == "requirement":
                for c in h.get("conditions", []):
                    if c["type"] in ("resourceAtLeast", "resourceBelow"):
                        for n in _names(c["resource"]):
                            res[n]["requirements"].append({**base, "type": c["type"], "amount": c["amount"], "unit": c["unit"]})
            elif k == "grantsEffect":
                res[_norm(h["name"])]["gains"].append({**base, "amount": h.get("stacks"), "unit": "階",
                                                       "note": "stack grant of a name with no Status row (gauge-like)"})
            elif k == "maxStacks" and h.get("subject"):
                res[_norm(h["subject"])]["caps"].append({**base, "value": h.get("value")})
        mp_actions, unnamed, trait_gates = [], defaultdict(list), []
        for r in data["actions"]:
            for side in ("primaryCost", "secondaryCost"):
                c = r["sheet"][side]
                if not c:
                    continue
                it = c.get("interpretation") or {}
                if it.get("resource") == "MP":
                    mp_actions.append(r["id"])
                elif it.get("resource") and it.get("confidence") in ("high", "medium"):
                    for n in _names(it["resource"]):
                        res[n]["costTypes"].add(f"{side}:{c['type']}")
                        res[n]["spends"].append({"actionId": r["id"], "action": r["name"], "fromLevel": r["sheet"]["unlockLevel"],
                                                 "span": f"{side} type {c['type']} value {c['value']}", "amount": c["value"],
                                                 "kind": "sheetCost", "provenance": "sheet (cost value); resource name inferred"})
                elif it.get("traitGate"):
                    trait_gates.append({"actionId": r["id"], "action": r["name"], "costSlot": f"{side}:{c['type']}", **it["traitGate"]})
                elif not it.get("requiresStatus"):
                    unnamed[f"{side}:{c['type']}"].append({"actionId": r["id"], "action": r["name"], "value": c["value"],
                                                           "lowConfidenceName": it.get("resource")})
        table, noisy = [], []
        for name, v in res.items():
            if name in NOT_RESOURCE:
                continue
            if len(name) > 8 and not v["costTypes"]:
                noisy.append({"name": name, "spans": [x["span"] for x in v["gains"] + v["spends"] + v["requirements"]][:3]})
                continue
            caps = sorted({c["value"] for c in v["caps"] if c["value"] is not None})
            req_amounts = sorted({r["amount"] for r in v["requirements"]})
            sheet_sp = [s for s in v["spends"] if s.get("kind") == "sheetCost"]
            text_sp = [s for s in v["spends"] if s.get("kind") != "sheetCost"]
            proven = [x for x, ok in (("cost-type", v["costTypes"]), ("gain-text", v["gains"]), ("spend-sheet", sheet_sp), ("spend-text", text_sp),
                                      ("requirement-text", v["requirements"]), ("cap-text", caps)) if ok]
            table.append({
                "resource": name, "costTypes": sorted(v["costTypes"]),
                "gains": v["gains"], "spends": v["spends"], "requirements": v["requirements"], "scalesPotency": v["scales"],
                "capsStatedInText": caps, "requirementAmounts": req_amounts,
                "provenBy": proven,
                "needsGuide": [x for x, ok in (("cap", not caps), ("decay / out-of-combat behaviour", True),
                                              ("passive gain sources (auto-attack, timers, other jobs' effects)", True)) if ok],
                "evidenceWeight": len(v["gains"]) + len(v["spends"]) + len(v["requirements"]) + 3 * len(v["costTypes"]),
            })
        table.sort(key=lambda e: -e["evidenceWeight"])
        if mp_actions:
            table.insert(0, {"resource": "MP", "costTypes": ["primaryCost:3", "primaryCost:4 (all MP)"],
                             "mpActionIds": sorted(set(mp_actions)), "provenBy": ["cost-type"],
                             "needsGuide": ["cap (10000 appears only in BLM text)", "regeneration rate"]})
        result["jobs"][abbr] = {"resources": table,
                                "statusStacks": (stack_statuses or {}).get(abbr, []),
                                "traitGatedCostSlots": trait_gates,
                                "rejectedNames": noisy,
                                "unnamedCostTypes": [{"costType": k, "actions": v} for k, v in sorted(unnamed.items())]}
    return result
