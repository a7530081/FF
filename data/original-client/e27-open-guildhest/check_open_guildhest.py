"""Checker for the e27 open-guildhest data (read-only; exit 0 = no issue).

  python check_open_guildhest.py [--no-sheet] [--data <dir>]

--no-sheet skips the rebuild-from-sheets comparison (the install tables are needed for it); every structural check still runs.
"""
from __future__ import annotations

import argparse
import glob
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

# city captain name by background prefix (checked against the table: MEASURED per row; the rule itself is INFERRED)
OFFICER_NAME_BY_BG = {"s1": "提落落", "f1": "里巴爾德", "w1": "羅斯特・拉比特", "r1": "西多妮亞", "l1": "阿奇姆巴爾特"}
# keyword that must occur in the CFC name AND in the GuildOrder row text: backs the INFERRED row n <-> CFC 41+n link
KEYWORDS = {42: "集團", 43: "死靈", 44: "關門", 45: "金幣龜", 46: "妖花", 47: "寄生蜂團", 48: "布拉奇希奧", 49: "哥布林", 50: "污染", 51: "妖異",
            52: "眷屬", 53: "炸彈", 54: "特殊", 55: "巨人族"}
UNLOCK_QUESTS = [65594, 65595, 65596]
INSTANCE_TERRITORIES = [190, 191, 192, 214, 215, 216, 219, 220, 221, 222, 223, 298, 299, 300]


def load(data: Path):
    def j(n):
        with open(data / n, encoding="utf-8") as f:
            return json.load(f)
    return j("guildhest-table.json"), j("officer-table.json"), j("unlock-quests.json"), j("register.json")


def check(gt, ot, uq, reg, *, repo: Path = None, sheet_rebuild=None):
    """Return (issues, notes). Pure function over the loaded documents (tests mutate copies)."""
    repo = repo or C.REPO
    issues, notes = [], []
    rows = gt["guildhests"]
    if [r["cfc"] for r in rows] != list(range(42, 56)):
        issues.append("guildhest table must hold CFC 42..55 in order")
    for r in rows:
        c = r["cfc"]
        tag = f"cfc {c}"
        if r["guildOrderRow"] != c - 41:
            issues.append(f"{tag}: guildOrderRow != cfc-41")
        kw = KEYWORDS.get(c)
        text = "".join(str(r["guildOrder"][k]) for k in ("objective", "hint1", "hint2", "description"))
        if kw is None or kw not in r["tcName"] or kw not in text:
            issues.append(f"{tag}: keyword {kw!r} must occur in the CFC name and in the GuildOrder text (row link unproven)")
        if r["territoryName"] != "go%03d" % (c - 41) or r["shortCode"] != r["territoryName"]:
            issues.append(f"{tag}: territory name / short code != go{c - 41:03d}")
        if r["territoryType"] not in INSTANCE_TERRITORIES:
            issues.append(f"{tag}: unexpected territory {r['territoryType']}")
        if OFFICER_NAME_BY_BG.get(r["bgPrefix"]) is None:
            issues.append(f"{tag}: unknown bg prefix {r['bgPrefix']}")
        else:
            off = next((o for o in ot["officers"] if o["enpcBaseId"] == r["guildOrder"]["officerEnpcBase"]), None)
            if off is None or off["name"] != OFFICER_NAME_BY_BG[r["bgPrefix"]]:
                issues.append(f"{tag}: GuildOrder officer is not the {r['bgPrefix']} captain")
        if r["cfcUnlockQuest"] != 0 or r["reqInstance"] != 0:
            issues.append(f"{tag}: CFC.UnlockQuest / ReqInstance no longer 0: re-derive the unlock rule")
        if not r["instanceContentRewardColumnsAllZero"]:
            issues.append(f"{tag}: InstanceContent reward columns not all zero: re-read rewards")
        if r["unlockedByRewardOfQuests"] != (UNLOCK_QUESTS if c == 42 else []):
            issues.append(f"{tag}: unlockedByRewardOfQuests must be {UNLOCK_QUESTS} for 42 only")
        if r.get("closed") is not True:
            issues.append(f"{tag}: must stay closed (no layout, enemies or placement)")
        if r["totalPlayers"] != (8 if c == 55 else 4):
            issues.append(f"{tag}: totalPlayers")
        if r["timeLimitMin"] != 30:
            issues.append(f"{tag}: timeLimitMin")
        # placementData is a MEASURED claim about repo files: verify it against the disk
        t = r["territoryType"]
        for kind, rel in (("npcs", f"data/original-client/npcs/{t}.json"), ("spawns", f"data/original-client/spawns/{t}.json"),
                          ("encounters", f"data/original-client/spawns/encounters/{t}.json")):
            if (repo / rel).exists() and not r["placementData"][kind]:
                issues.append(f"{tag}: {rel} now exists but the table says no placement data (stale)")
            if not (repo / rel).exists() and r["placementData"][kind]:
                issues.append(f"{tag}: table claims {kind} data but {rel} does not exist")
    # officers
    by = {o["enpcBaseId"]: o for o in ot["officers"]}
    if len(by) != 10:
        issues.append("officer table must hold 10 captains")
    for vid, fid in ((1004742, 1004741), (1004744, 1004743), (1004746, 1004745), (1006743, 1006742), (1006745, 1006744)):
        a, b = by.get(vid), by.get(fid)
        if not a or not b:
            issues.append(f"officer pair {vid}/{fid} missing")
            continue
        if (a["name"], a["title"]) != (b["name"], b["title"]):
            issues.append(f"officer pair {vid}/{fid}: name/title differ")
        if a["handlerKind"] != "0x18" or b["handlerKind"] != "0x17" or a["handlerRow"] != b["handlerRow"]:
            issues.append(f"officer pair {vid}/{fid}: handler kinds/rows (expected 0x18 / 0x17 with the same row)")
        if not a["usedByGuildOrderRows"] or b["usedByGuildOrderRows"]:
            issues.append(f"officer pair {vid}/{fid}: GuildOrder.Column0 must name the 0x18 variant only")
    quest_handlers = {o["questHandlerColumn3"] for o in ot["officers"] if o["questHandlerColumn3"]}
    if quest_handlers != set(UNLOCK_QUESTS):
        issues.append(f"field captain quest handlers {sorted(quest_handlers)} != {UNLOCK_QUESTS}")
    for o in ot["officers"]:
        for p in o["placements"]:
            if p["position"] is None or len(p["position"]) != 3:
                issues.append(f"officer {o['enpcBaseId']}: placement without a position")
    # unlock quests
    qs = {q["questId"]: q for q in uq["quests"]}
    if sorted(qs) != UNLOCK_QUESTS:
        issues.append("unlock-quests must hold 65594 65595 65596")
    for q in qs.values():
        if q["tcName"] != "行會特令" or q["level"] != 10:
            issues.append(f"quest {q['questId']}: name/level")
        if (q["rewards"]["instanceContentUnlock"] or {}).get("cfcId") != 42:
            issues.append(f"quest {q['questId']}: must unlock CFC 42")
        if q["rewards"]["systemReward"] != [7] or q["rewards"]["systemRewardNames"] != ["天書奇談"]:
            issues.append(f"quest {q['questId']}: system reward 7 / 天書奇談")
        if q["registerable"] is not False:
            issues.append(f"quest {q['questId']}: registerable must stay false")
        if q["target"]["enpcBaseId"] not in by or by[q["target"]["enpcBaseId"]]["questHandlerColumn3"] != q["questId"]:
            issues.append(f"quest {q['questId']}: target captain's ENpcBase quest handler mismatch")
        if q["inPlayableJson"]:
            notes.append(f"quest {q['questId']} is now in playable.json: re-evaluate G9")
    # register
    if reg.get("enabled") is not False or any(reg.get(k) != [] for k in ("quests", "duties", "capabilities", "register")):
        issues.append("register.json must stay enabled:false with empty quests/duties/capabilities")
    if [x["id"] for x in reg.get("blocked", [])] != [f"G{i}" for i in range(1, 11)]:
        issues.append("register.json must list the blockers")
    # source-text facts quoted in register.blocked (informational: a change turns the note into a prompt to re-check)
    try:
        ev = (repo / "work/original-client-run/event_packets.py").read_text(encoding="utf-8")
        types = {int(m, 16) for m in re.findall(r"'[A-Za-z]+':\s*(0x[0-9A-Fa-f]+)", ev.split("HANDLER_TYPE")[1].split("}")[0])}
        if 0x17 in types or 0x18 in types:
            notes.append("event_packets.HANDLER_TYPE now lists 0x17 or 0x18: re-check G5")
        else:
            notes.append("G5 holds: HANDLER_TYPE has no 0x17 / 0x18")
    except Exception as e:  # noqa: BLE001
        notes.append(f"G5 not re-checked ({e.__class__.__name__})")
    try:
        cd = (repo / "src/Reimagined.Runs/ClientDuties.cs").read_text(encoding="utf-8")
        notes.append("G1 holds: single-int UnlockQuest" if "int UnlockQuest" in cd else "G1: DutyDef.UnlockQuest signature changed, re-check")
    except Exception as e:  # noqa: BLE001
        notes.append(f"G1 not re-checked ({e.__class__.__name__})")
    caps = reg["servedCapabilitiesAtBuild"]
    for src, pattern, literal in [
        ("src/Reimagined.Runs/ClientQuests.cs", r"FrontServedCapabilities\s*=[^{]*\{([^}]*)\}", r'"([^"]+)"'),
        ("work/original-client-run/event_flow.py", r"SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}", r"'([^']+)'"),
    ]:
        m = re.search(pattern, (repo / src).read_text(encoding="utf-8"))
        if not m or len(caps) != 7 or sorted(re.findall(literal, m[1])) != sorted(caps):
            issues.append(f"capability mismatch: {src}")
    if sheet_rebuild is not None:
        want = sheet_rebuild()
        for name, got, exp in (("guildhest-table", gt["guildhests"], want[0]), ("officer-table", ot["officers"], want[1]), ("unlock-quests", uq["quests"], want[2])):
            if json.dumps(got, ensure_ascii=False, sort_keys=True) != json.dumps(exp, ensure_ascii=False, sort_keys=True):
                issues.append(f"{name}: stale against the sheets/repo data (rebuild with build_guildhest_tables.py)")
    return issues, notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-sheet", action="store_true")
    ap.add_argument("--data", default=str(Path(__file__).resolve().parent))
    a = ap.parse_args()
    gt, ot, uq, reg = load(Path(a.data))
    rebuild = None
    if not a.no_sheet:
        import build_guildhest_tables as B
        rebuild = B.build
    issues, notes = check(gt, ot, uq, reg, sheet_rebuild=rebuild)
    for n in notes:
        print("NOTE", n)
    for i in issues:
        print("ISSUE", i)
    print("issues %d notes %d sheetChecked %s" % (len(issues), len(notes), not a.no_sheet))
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
