"""E27 lane doh-WVR checker. Runs from data/original-client/quests/e27-doh-WVR (records + sheet-snapshot.json) alone: no TC install, no pickles.
Usage: python -I -B -X utf8 tools/e27-doh-WVR/check_defs.py [--repo R] [--report file]
Exit 0 when no issue. The served-capability drift check also reads work/original-client-run/event_flow.py and src/Reimagined.Runs/ClientQuests.cs
when present under --repo (skipped, and reported as skipped, otherwise)."""
import argparse
import json
import re
import sys
from pathlib import Path

QUESTS = [65725, 66070, 66071, 66123, 66125, 66126, 66127, 66128, 66129, 66187, 66188, 66189, 66190]
REGISTRABLE = {65725, 66070}
HELD = [q for q in QUESTS if q not in REGISTRABLE]
UNSERVED_NEEDS = {"hand-over-inventory-item"}


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf8"))


def load(root):
    d = Path(root) / "data/original-client/quests/e27-doh-WVR"
    recs = {q: jload(d / f"{q}.json") for q in QUESTS if (d / f"{q}.json").exists()}
    return {"records": recs, "register": jload(d / "register.json"), "snap": jload(d / "sheet-snapshot.json"),
            "scenes": {q: jload(d / "scenes" / f"{q}.json") for q in REGISTRABLE if (d / "scenes" / f"{q}.json").exists()}}


def served_from_repo(root):
    out, notes = {}, []
    p = Path(root) / "work/original-client-run/event_flow.py"
    if p.exists():
        m = re.search(r"^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", p.read_text(encoding="utf8"), re.M)
        out["event_flow.py"] = set(re.findall(r"'([^']+)'", m.group(1))) if m else None
    else:
        notes.append("event_flow.py not found: drift check skipped")
    p = Path(root) / "src/Reimagined.Runs/ClientQuests.cs"
    if p.exists():
        m = re.search(r"FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}", p.read_text(encoding="utf8"))
        out["ClientQuests.cs"] = set(re.findall(r'"([^"]+)"', m.group(1))) if m else None
    else:
        notes.append("ClientQuests.cs not found: drift check skipped")
    return out, notes


def parse_trade(facts, defines_by_ritem):
    """Independent re-parse of the verbatim Lua facts -> {ritem: (qty, hq)}. NpcTrade direct triples, then GetNpcTradeItemInfo tables."""
    qty, hq = {}, {}
    for call in facts["npcTrade"]:
        a = call["args"][3:]
        j = 0
        while j < len(a):
            t = a[j]
            if isinstance(t, dict) and str(t.get("define", "")).startswith("RITEM"):
                qty[t["define"]] = qty.get(t["define"], 0) + a[j + 1]
                hq[t["define"]] = bool(a[j + 2]) if j + 2 < len(a) else None
                j += 3
            else:
                j += 1
    for ent in facts["getNpcTradeItemInfo"]:
        for m in re.finditer(r"(\d+)=\{1=(RITEM\d+), 2=(\d+), 3=(true|false)", ent["expr"]):
            qty[m.group(2)] = qty.get(m.group(2), 0) + int(m.group(3))
            hq[m.group(2)] = m.group(4) == "true"
    return qty, hq


def check(data, repo=None):
    issues, info = [], []
    recs, reg, snap, scenes = data["records"], data["register"], data["snap"], data["scenes"]
    served = set(reg.get("servedCapabilities", []))
    if repo:
        lit, notes = served_from_repo(repo)
        info += notes
        for k, v in lit.items():
            if v is None:
                issues.append(f"served literal not parsable in {k}")
            elif v != served:
                issues.append(f"served-capability drift: {k} has {sorted(v)} but register.json says {sorted(served)}")
    if sorted(recs) != sorted(QUESTS):
        issues.append(f"record set differs: {sorted(set(QUESTS) ^ set(recs))}")
    res = snap["enpcResident"]
    for q, r in recs.items():
        sq = snap["quests"].get(str(q))
        if not sq:
            issues.append(f"{q}: not in snapshot")
            continue
        if r["questId"] != q or r["name"] != sq["Name"] or r["nativeId"] != sq["Id"]:
            issues.append(f"{q}: name/nativeId differs from the sheet row ({r['name']!r} vs {sq['Name']!r})")
        if r["level"] != sq["ClassJobLevel[0]"]:
            issues.append(f"{q}: level {r['level']} != sheet {sq['ClassJobLevel[0]']}")
        prev = r["requirements"]["previous"]
        if prev != ([sq["PreviousQuest[0]"]] if sq["PreviousQuest[0]"] else []):
            issues.append(f"{q}: previous {prev} != sheet {sq['PreviousQuest[0]']}")
        if r["rewards"]["gil"] != sq["GilReward"] or r["rewards"]["expFactor"] != sq["ExpFactor"]:
            issues.append(f"{q}: reward gil/expFactor differ from the sheet")
        for who in ("issuer", "receiver"):
            a = r[who]
            if str(a["enpcBaseId"]) in res and res[str(a["enpcBaseId"])] != a["name"]:
                issues.append(f"{q}: {who} name {a['name']!r} != ENpcResident {res[str(a['enpcBaseId'])]!r}")
        if r["issuer"]["enpcBaseId"] != sq["IssuerStart"]:
            issues.append(f"{q}: issuer {r['issuer']['enpcBaseId']} != Quest.IssuerStart {sq['IssuerStart']}")
        if r["issuer"]["levelRow"] != sq["IssuerLocation"]:
            issues.append(f"{q}: issuer Level row {r['issuer']['levelRow']} != Quest.IssuerLocation {sq['IssuerLocation']}")
        if r["receiver"]["enpcBaseId"] != sq["TargetEnd"]:
            issues.append(f"{q}: receiver {r['receiver']['enpcBaseId']} != Quest.TargetEnd {sq['TargetEnd']}")
        pres = (r.get("npcPresence") or r.get("e27", {}).get("npcPresence") or {})
        for a, v in pres.items():
            for f in v["npcFile"]:
                if "inNpcFile" in f:
                    issues.append(f"{q}: actor {a} {v['name']} has no row in data/original-client/npcs/{f['territory']}.json (event-npc blocker)")
    # ---- held records
    for q in HELD:
        r = recs.get(q)
        if r is None:
            continue
        if r.get("status") != "held" or r.get("registrable"):
            issues.append(f"{q}: must be held")
        if not r.get("blockers"):
            issues.append(f"{q}: held without blockers")
        need = set(r.get("capabilitiesNeeded", []))
        if not (need & UNSERVED_NEEDS):
            issues.append(f"{q}: held but needs no unserved capability {sorted(need)}")
        if need <= served:
            issues.append(f"{q}: open/held record whose capabilities {sorted(need)} are all served")
        ir = r.get("itemRequirements")
        if not ir:
            issues.append(f"{q}: no itemRequirements")
            continue
        lua = snap["lua"][str(q)]
        defines = {x["ritem"]: x for x in ir["items"]}
        qty, hq = parse_trade(lua, defines)
        for x in ir["items"]:
            if qty.get(x["ritem"]) != x["qty"]:
                issues.append(f"{q}: {x['ritem']} qty {x['qty']} != Lua {qty.get(x['ritem'])}")
            lh = hq.get(x["ritem"])
            if lh is not None and lh != x["hqRequired"]:
                issues.append(f"{q}: {x['ritem']} hqRequired {x['hqRequired']} != Lua {lh}")
            it = snap["items"].get(str(x["item"]))
            if not it or it["name"] != x["name"]:
                issues.append(f"{q}: item {x['item']} name {x['name']!r} != Item sheet {it and it['name']!r}")
            if x["hqRequired"] and it and not it["canBeHq"]:
                issues.append(f"{q}: HQ required but item {x['item']} cannot be HQ")
            tree = ir["craftTrees"].get(str(x["item"]))
            if not tree or not tree.get("recipes"):
                issues.append(f"{q}: item {x['item']} {x['name']} has no recipe in its craft tree")
                continue
            for rid in tree["recipes"]:
                row = snap["recipes"].get(str(rid))
                if not row or row["result"] != x["item"]:
                    issues.append(f"{q}: recipe {rid} does not produce {x['item']}")
                elif row["gates"]:
                    issues.append(f"{q}: recipe {rid} has gates {row['gates']}")
        if (q in snap["codexCheck"]["hqRequiredQuests"]) != any(x["hqRequired"] for x in ir["items"]):
            issues.append(f"{q}: hq quest list differs")
        ids = {b["id"] for b in r["blockers"]}
        if "hand-over-inventory-item" not in ids:
            issues.append(f"{q}: blocker hand-over-inventory-item missing")
        if any(x["hqRequired"] for x in ir["items"]) and "hq-output" not in ids:
            issues.append(f"{q}: HQ quest without hq-output blocker")
        if q == 66127 and not (ir.get("meldedItemRequired") or {}).get("value"):
            issues.append("66127: melded item requirement lost")
        if q != 66127 and (ir.get("meldedItemRequired") or {}).get("value"):
            issues.append(f"{q}: melded requirement claimed without Lua tail")
    # recipe table closure
    for rid, row in snap["recipes"].items():
        for m in row["materials"]:
            if 2 <= m["item"] <= 19:
                if str(m["item"]) not in snap["crystals"]:
                    issues.append(f"recipe {rid}: crystal {m['item']} unnamed")
            elif str(m["item"]) not in snap["items"]:
                issues.append(f"recipe {rid}: material {m['item']} not in item table")
    for i, lf in snap["leaves"].items():
        for g in lf.get("gather", []):
            for p in g["plainPoints"]:
                if p["territory"] <= 1:
                    issues.append(f"leaf {i}: point {p['point']} in territory {p['territory']} counted as availability")
    # ---- register
    ids = [e["questId"] for e in reg["register"]]
    if sorted(ids) != sorted(REGISTRABLE):
        issues.append(f"register ids {ids} != {sorted(REGISTRABLE)}")
    for e in reg["register"]:
        caps = set(e.get("capabilities", []))
        if not caps <= served:
            issues.append(f"register {e['questId']}: unserved capability {sorted(caps - served)}")
        if e["questId"] in HELD:
            issues.append(f"register: held quest {e['questId']} registered")
        sc = scenes.get(e["questId"])
        if sc is None:
            issues.append(f"register {e['questId']}: scene file missing")
            continue
        have = {s["scene"] for it in sc["interactions"] for s in it["scenes"]}
        for st in e["steps"]:
            for s in st["scenes"]:
                if s["scene"] not in have:
                    issues.append(f"register {e['questId']}: step {st['seq']} scene {s['scene']} not in scene file")
        if e["questId"] == 66070 and e["requirements"]["previous"] != [65725]:
            issues.append("66070 must require 65725")
    held_ids = sorted(h["questId"] for h in reg["held"])
    if held_ids != sorted(HELD):
        issues.append(f"held list {held_ids} != {sorted(HELD)}")
    for h in reg["held"]:
        if set(h["capabilitiesNeeded"]) <= served:
            issues.append(f"held {h['questId']}: needs only served capabilities")
    # ---- codex pack facts
    cc = snap["codexCheck"]
    if cc["craftingSample"]["mismatchVsSheet"] or cc["gatheringSample"]["mismatchVsSheet"]:
        issues.append("codex sample rows differ from the sheets: " + json.dumps(cc["craftingSample"]["mismatchVsSheet"] + cc["gatheringSample"]["mismatchVsSheet"]))
    if cc["questTreeRecipes"]["inCodexSample"]:
        issues.append("a quest-tree recipe is in the Codex sample (check premise changed)")
    return issues, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=str(Path(__file__).resolve().parents[2]))
    ap.add_argument("--literals", default=None, help="repo root to read event_flow.py / ClientQuests.cs from (default: --repo)")
    ap.add_argument("--report", default=None)
    a = ap.parse_args()
    issues, info = check(load(a.repo), a.literals or a.repo)
    out = {"issues": issues, "info": info, "records": len(QUESTS)}
    if a.report:
        Path(a.report).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf8", newline="\n")
    for i in info:
        print("INFO", i)
    for i in issues:
        print("ISSUE", i)
    print(f"{len(issues)} issue(s) over {len(QUESTS)} records")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
