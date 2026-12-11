"""E9 (docs/original-client-play.md E9 item 1): compare every curated-kit catalog ability that names a TC Action row with that row
of the installed TC Action sheet: MP cost, cast time, recast and range, as the rules apply them (defaults included).

Engineering check, read-only: TC sheets from the read-only export (tools/job_audit/local_excel.read_sheet); catalog files from
data/jobs/catalog-manifest.json; curated jobs from data/jobs/curated/*.kit.json. Writes a JSON report (default
work/e9/kit-action-sheet.json) and prints a summary. Exit 1 when a difference is classified as a plain data error.

Rules defaults mirrored here (src/Reimagined.Combat): castSeconds 2 for attack/heal/raise casts and 3.5 for element transitions
(Casting.CastDuration); utilities without potency/heal are instant (BeginAbility -> UseUtility); gcdSeconds 2.5 (Kit.GcdTicks);
rangeMeters 25 (Casting.CanReachSpellTarget); manaCost 0. TC: Cast100ms/Recast100ms in 0.1 s; PrimaryCostType 3 = MP, value x 100
(client cost function 0x8966a0, MEASURED: base cost x 100 / 100 multiplier); type 10 = a required status (value = Status row).
"""
from __future__ import annotations
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from local_excel import read_sheet  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
EXD = Path("D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd")
SCH = Path(__file__).resolve().parent / "schemas"

# Classification of known non-data differences: a rules modifier the client applies in code (or the project applies on purpose).
RULE_NOTES = {
    "range:melee": "TC Range 3 (melee): the rules' melee reach is rangeMeters/3.5 m auto-attack reach; client adds both hitbox radii",
    "cost:status": "TC PrimaryCostType 10: the client requires the named status (e.g. 3870 雲砧) instead of MP; rules: requiresThunderhead etc.",
    "cost:other": "TC PrimaryCostType other than MP/status (job gauge, HP...): rules use gauge keys",
    "cast:element": "THM/BLM: AF3/UI3 halve the opposite element's cast (client 0x895b04/0x895b2b, MEASURED); Firestarter 165 makes Fire III instant",
    "cost:element": "THM/BLM: AF doubles fire cost without hearts, UI zeroes fire, any element zeroes ice (client 0x89695b-0x896982, MEASURED)",
    "recast:level": "value changes with level (kit levelBindings / cooldownByPermanentLevel / trait effects): compare per level, not base",
}


def num(g: dict, key: str, default=None):
    v = g.get(key)
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else default


def flag(g: dict, key: str) -> bool:
    return g.get(key) is True


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work/e9/kit-action-sheet.json"
    data = ROOT / "data/jobs"
    curated = sorted(p.name.split(".")[0].upper() for p in (data / "curated").glob("*.kit.json"))
    files = json.loads((data / "catalog-manifest.json").read_text("utf-8"))["files"]
    abilities = []
    for f in files:
        doc = json.loads((data / f).read_text("utf-8"))
        for a in doc.get("abilities", []):
            if a.get("sourceActionIds") and set(a.get("jobIds", [])) & set(curated) and a.get("category") != "limit":
                abilities.append((f, a))
    ids = {i for _, a in abilities for i in a["sourceActionIds"]}
    sheet = read_sheet(EXD, "Action", SCH, row_ids=ids)
    rows, diffs = [], []
    for f, a in abilities:
        g = a.get("gameplay") or {}
        cat = a.get("category")
        transition = cat == "innate" and (num(g, "grantsAstralFire", 0) > 0 or num(g, "grantsUmbralIce", 0) > 0)
        attack = num(g, "potency", 0) > 0
        heal = num(g, "healPotency", 0) > 0
        raise_ = flag(g, "raise")
        # E10 role-sleep-cast-v1 (Casting.cs CastRole): a sleep role effect with castSeconds takes the spell path
        cast_role = g.get("roleEffect") == "sleep" and num(g, "castSeconds", 0) > 0
        casts = attack or heal or transition or raise_ or cast_role
        ogcd = flag(g, "ogcd")
        # Gameplay.UsesSharedRecast (+ raises, BeginAbility): attack, heal, transition, raise or useOutsideCombat (not charged arrows)
        shared = num(g, "arrowChargeGroup", 0) == 0 and (attack or heal or transition or raise_ or cast_role or flag(g, "useOutsideCombat"))
        charged = num(g, "arrowChargeGroup", 0) > 0
        utility = not casts         # BeginAbility -> UseUtility: instant, no MP charged, cooldownSeconds only
        for aid in a["sourceActionIds"]:
            r = sheet.rows.get(aid)
            if r is None:
                diffs.append(dict(ability=a["id"], action=aid, field="row", kind="data", note="no TC Action row"))
                continue
            tc_cast = r["Cast100ms"] / 10
            tc_recast = r["Recast100ms"] / 10
            tc_range = r["Range"]
            cost_type, cost_value = r["PrimaryCostType"], r["PrimaryCostValue"]
            rec = dict(ability=a["id"], file=f, action=aid, name=r["Name"], level=r["ClassJobLevel"], category=r["ActionCategory"],
                       tc=dict(cast=tc_cast, recast=tc_recast, range=tc_range, costType=cost_type, costValue=cost_value,
                               cooldownGroup=r["CooldownGroup"], maxCharges=r["MaxCharges"], aspect=r["Aspect"]),
                       rules={})
            # cast
            r_cast = num(g, "castSeconds", (3.5 if transition else 2) if casts else 0)
            if num(g, "instantAtPermanentLevel") is not None:
                rec["rules"]["instantAtPermanentLevel"] = g["instantAtPermanentLevel"]
            rec["rules"]["cast"] = r_cast
            if abs(r_cast - tc_cast) > 0.01:
                kind, note = "data", "castSeconds" + ("" if "castSeconds" in g else " (rules default)")
                if num(g, "castTimeMultiplier") is not None or num(g, "instantAtPermanentLevel") is not None:
                    kind = "rule"
                elif utility:
                    kind, note = "rule", "engine: a utility (no potency/heal) is instant; TC casts it"
                diffs.append(dict(ability=a["id"], action=aid, field="cast", rules=r_cast, tc=tc_cast, kind=kind, note=note))
            # recast
            tc_gcd = r["ActionCategory"] in (2, 3) and r["CooldownGroup"] == 58
            if ogcd or not shared:
                r_recast = num(g, "cooldownSeconds", 0)
                key = "cooldownSeconds"
            else:
                r_recast = num(g, "gcdSeconds", 2.5)
                key = "gcdSeconds"
            rec["rules"]["recast"] = r_recast
            rec["rules"]["onSharedGcd"] = bool(shared and not ogcd)
            if abs(r_recast - tc_recast) > 0.01 or tc_gcd != bool(shared and not ogcd):
                kind = "rule" if ("cooldownByPermanentLevel" in g or "chargesByJobLevel" in g or "baseCharges" in g or charged) else "data"
                note = key + ("" if key in g else " (rules default)") + (" " + RULE_NOTES["recast:level"] if kind == "rule" else "")
                if tc_gcd and not (shared and not ogcd) and utility:
                    kind, note = "rule", "engine: a GCD utility (TC CooldownGroup 58) is off the rules' shared GCD; cooldownSeconds " + str(r_recast)
                diffs.append(dict(ability=a["id"], action=aid, field="recast", rules=r_recast, tc=tc_recast, kind=kind, note=note))
            # range (enemy/ally-targeted only: TC Range 0 = self/area on self)
            r_range = num(g, "rangeMeters", 25)
            rec["rules"]["range"] = r_range
            if tc_range > 0 and not flag(g, "areaCenteredOnCaster") and abs(r_range - tc_range) > 0.01:
                kind = "rule" if tc_range <= 3 and "rangeMeters" not in g else "data"
                diffs.append(dict(ability=a["id"], action=aid, field="range", rules=r_range, tc=tc_range, kind=kind,
                                  note=("rangeMeters" + ("" if "rangeMeters" in g else " (rules default 25)")) +
                                  (" " + RULE_NOTES["range:melee"] if kind == "rule" else "")))
            # cost
            r_cost = num(g, "manaCost", 0)
            rec["rules"]["manaCost"] = r_cost
            if cost_type == 3:
                if abs(r_cost - cost_value * 100) > 0.5 and g.get("manaCostMode") != "all":
                    diffs.append(dict(ability=a["id"], action=aid, field="manaCost", rules=r_cost, tc=cost_value * 100,
                                      kind="rule" if utility else "data",
                                      note="engine: a utility's manaCost is never charged" if utility else "manaCost"))
                elif utility and r_cost:
                    diffs.append(dict(ability=a["id"], action=aid, field="manaCost", rules=f"{r_cost} (not charged)", tc=cost_value * 100,
                                      kind="rule", note="engine: a utility's manaCost is never charged"))
            elif cost_type == 10:
                diffs.append(dict(ability=a["id"], action=aid, field="cost", rules=r_cost, tc=f"status {cost_value}", kind="rule", note=RULE_NOTES["cost:status"]))
            elif cost_type not in (0,):
                if r_cost:
                    diffs.append(dict(ability=a["id"], action=aid, field="cost", rules=r_cost, tc=f"type {cost_type} value {cost_value}", kind="data",
                                      note="rules charge MP where TC charges another resource"))
                else:
                    diffs.append(dict(ability=a["id"], action=aid, field="cost", rules=None, tc=f"type {cost_type} value {cost_value}", kind="rule", note=RULE_NOTES["cost:other"]))
            elif r_cost:
                diffs.append(dict(ability=a["id"], action=aid, field="manaCost", rules=r_cost, tc=0, kind="data", note="rules charge MP, TC costs nothing"))
            rows.append(rec)
    report = dict(tool="tools/job_audit/check_kit_action_sheet.py", jobs=curated, sheetSources=sheet.sources,
                  abilities=len(abilities), actionRows=len(rows),
                  modifiersApplyingOnTop=[RULE_NOTES["cast:element"], RULE_NOTES["cost:element"],
                                          "152 Fire III <-> Status 165 Firestarter (client 0x89679c, 0x8952ee); 135 Cure II <-> Status 155 Freecure (client 0x89678f)"],
                  differences=diffs, rows=rows)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), "utf-8")
    data_err = [d for d in diffs if d["kind"] == "data"]
    print(f"kit vs TC Action: {len(abilities)} abilities, {len(rows)} action rows, {len(diffs)} differences "
          f"({len(data_err)} data, {len(diffs) - len(data_err)} rule) -> {out}")
    for d in diffs:
        print(f"  [{d['kind']}] {d['ability']} (Action {d['action']}) {d['field']}: rules {d.get('rules')} vs TC {d.get('tc')} - {d.get('note', '')}")
    return 1 if data_err else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
