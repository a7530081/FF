"""E27 lane doh-LTW checker. Run: venv python -I -B -X utf8 tools/e27-doh-ltw/check_doh_ltw.py [--register PATH] [--no-sheet] [--json]
Exit 0 = no ISSUE, 1 = issues, 2 = inputs missing. Reads only; nothing is written.
Checks: served capability lists equal (rules vs front); every Lv1-50 chain quest accounted for once (defined or blocked); the register `quests` list holds
only gate-free definitions; each definition file agrees with the register; NPC placements (instanceId + position) against npcs/<territory>.json; the
file:line evidence still contains its needle; the gates scene-map-missing / class-12-not-modelled are still true; item requirements equal the quest
script params; with the sheets: the register equals a fresh rebuild (stale detection), RecipeLookup agrees with Recipe.ItemResult, Codex pack diffs are 0.
"""
from __future__ import annotations
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402



def run(register: Path, use_sheets: bool):
    issues, notes = [], []
    if not register.exists():
        return None, ["register missing: %s" % register], notes
    reg = json.loads(register.read_text(encoding="utf-8"))
    folder = register.parent
    rules, front = C.served_capabilities()
    if rules != front:
        issues.append(f"served capability lists differ: rules {rules} front {front}")
    if reg["servedCapabilities"] != {"rulesSide": rules, "frontSide": front}:
        issues.append("register servedCapabilities is stale against ClientQuests.cs / event_flow.py")
    defined = {d["questId"]: d for d in reg["defined"]}
    blocked = {d["questId"]: d for d in reg["blocked"]}
    for qid in C.CHAIN_IDS_LE50:
        n = (qid in defined) + (qid in blocked)
        if n != 1:
            issues.append(f"chain quest {qid} accounted {n} times (need exactly once)")
    if C.GUILD_JOIN_QUEST not in defined:
        issues.append("guild-join quest 65724 missing from defined")
    # register list vs definition files
    for e in reg["quests"]:
        d = defined.get(e)
        if d is None or d["gates"]:
            issues.append(f"quest {e} is registered but has open gates or no definition")
    for qid, d in defined.items():
        f = folder / d["file"]
        if not f.exists():
            issues.append(f"definition file missing: {d['file']}")
            continue
        j = json.loads(f.read_text(encoding="utf-8"))
        if j["questId"] != qid or [g["id"] for g in j["gates"]] != d["gates"]:
            issues.append(f"definition {qid} disagrees with the register entry")
        if any(g["state"] != "open" for g in j["gates"]) and qid in reg["quests"]:
            issues.append(f"definition {qid} registered with a non-open gate state")
        if set(j["capabilities"]) - set(rules):
            issues.append(f"definition {qid} needs capabilities the rules do not serve: {sorted(set(j['capabilities']) - set(rules))}")
        # placements
        for st in j["steps"]:
            for t in st["targets"]:
                pl = t.get("placement")
                if pl is None:
                    issues.append(f"{qid} step {st['seq']}: {t['name']} {t['enpcBaseId']} has no placement")
                    continue
                npcs = json.loads((C.ROOT / f"data/original-client/npcs/{pl['territory']}.json").read_text(encoding="utf-8"))["npcs"]
                hit = [n for n in npcs if n["enpcBaseId"] == t["enpcBaseId"] and n["instanceId"] == pl["instanceId"]]
                if not hit or any(abs(a - b) > 0.01 for a, b in zip(hit[0]["position"], pl["position"])):
                    issues.append(f"{qid} step {st['seq']}: placement of {t['name']} does not match npcs/{pl['territory']}.json")
                elif hit[0]["name"] != t["name"]:
                    issues.append(f"{qid}: NPC name {t['name']} != npcs file name {hit[0]['name']}")
        # item requirements vs script params
        if qid != C.GUILD_JOIN_QUEST:
            want = [c["value"] for c in C.quest_record(qid)["questParams"] if c["instruction"].startswith("RITEM")]
            if [i["itemId"] for i in j["itemRequirements"]] != want:
                issues.append(f"{qid}: itemRequirements differ from RITEM params {want}")
    # evidence lines
    for name, ev in reg["evidenceRefs"].items():
        line = C.grep_line(ev["file"], ev["needle"])
        if line != ev["line"]:
            issues.append(f"evidence {name}: needle now at line {line}, register says {ev['line']} ({ev['file']})")
    # gates still true
    for qid in list(defined) + list(blocked):
        if (C.ROOT / f"data/original-client/quests/scenes/{qid}.json").exists():
            issues.append(f"gate scene-map-missing is stale for {qid}: a scene map now exists")
    cs = (C.ROOT / "src/Reimagined.Runs/ClientQuests.cs").read_text(encoding="utf-8")
    m = re.search(r"CombatClassIds = new Dictionary<string, int>\s*\{(.*?)\};", cs, re.S)
    if not m or not ('ClassJobIds => DohEnabled ? AllClassIds : CombatClassIds' in cs
             and 'CategoryJobs => QuestCatalog.DohEnabled ? AllCategories : CombatCategories' in cs
             and 'GetEnvironmentVariable("OF_DOH") == "1"' in cs
             and '("LTW", 12, "' in cs):
        issues.append("expected combat-only defaults and opt-in LTW lookup")
    elif re.search(r'\["(LTW|CRP|BSM|ARM|GSM|WVR|ALC|CUL)"\]', m.group(1)):
        issues.append("gate class-12-not-modelled is stale: ClassJobIds now has a crafter")
    gj = json.loads((C.ROOT / "data/original-client/quests/guild-join-results.json").read_text(encoding="utf-8"))["classes"]
    if "LTW" in gj:
        issues.append("guild-join-results.json now has an LTW row: guildJoinProposal is stale")
    tm = json.loads((C.ROOT / "data/original-client/quests/trade-multi.json").read_text(encoding="utf-8")) if (C.ROOT / "data/original-client/quests/trade-multi.json").exists() else {"quests": []}
    if any(q["questId"] in blocked for q in tm.get("quests", [])):
        notes.append("trade-multi.json now lists a blocked LTW quest: re-evaluate hand-over-multi")
    notes.append(f"defined {len(defined)}, blocked {len(blocked)}, registered {len(reg['quests'])}, beyond50 {len(reg['beyond50'])}")
    if use_sheets:
        if not C.sheets_available():
            notes.append("sheet checks skipped: install tables not found")
        else:
            import build_register as B
            S = C.sheets()
            fresh, files = B.build(S)
            fresh["codex"] = B.codex_compare(S)
            if json.dumps(fresh, ensure_ascii=False, sort_keys=True) != json.dumps(reg, ensure_ascii=False, sort_keys=True):
                issues.append("register differs from a fresh rebuild (stale): rerun build_register.py --out <folder>")
            for qid, d in files.items():
                f = folder / f"{qid}.json"
                if f.exists() and json.dumps(json.loads(f.read_text(encoding="utf-8")), sort_keys=True) != json.dumps(d, sort_keys=True):
                    issues.append(f"definition {qid} differs from a fresh rebuild (stale)")
            for it, g in S["RecipeLookup"].items():
                r = g["LTW"]
                if r and S["Recipe"][r]["ItemResult"] != it:
                    issues.append(f"RecipeLookup {it} LTW {r} disagrees with Recipe.ItemResult")
            if reg["codex"]["diffs"]:
                issues.append(f"Codex pack samples differ from the sheets: {reg['codex']['diffs'][:2]}")
            for it, g in reg["itemGraph"].items():
                if S["Item"][int(it)]["Name"] != g["name"]:
                    issues.append(f"item {it} name differs from the Item sheet")
            notes.append("sheet checks done: names, RecipeLookup, rebuild, Codex samples")
    return reg, issues, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--register", default=str(C.REG_DIR / "register.json"))
    ap.add_argument("--no-sheet", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    reg, issues, notes = run(Path(a.register), not a.no_sheet)
    if reg is None:
        print("\n".join(issues))
        return 2
    if a.json:
        print(json.dumps({"issues": issues, "notes": notes}, ensure_ascii=False))
    else:
        for i in issues:
            print("ISSUE", i)
        for n in notes:
            print("note", n)
        print("issues", len(issues))
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
