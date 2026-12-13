"""Build the e27 open-guildhest tables from existing local data (DATA ONLY, deterministic, writes only --out).

  python build_guildhest_tables.py --out <dir>

Inputs (read-only): data/original-client/catalogue/duties.json, data/original-client/npcs/*.json, data/original-client/quests/playable*.json,
data/story/quests/quests/<id>.json, data/story/scenes/<id>.json, installed TC sheets (ContentFinderCondition, InstanceContent,
InstanceContentTextData, TerritoryType, GuildOrder, GuildOrderGuide, GuildOrderOfficer, ENpcResident, ENpcBase, QuestRewardOther, HowTo).
Evidence labels: MEASURED (row read), INFERRED (rule written in the note), OPEN (not known).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _common as C  # noqa: E402

UNLOCK_QUESTS = [65594, 65595, 65596]
LEVE_UNLOCK = {65594: 66223, 65595: 66229, 65596: 65756}      # previousQuests of each 行會特令 (MEASURED in data/story quest record)
OFFICER_VARIANTS = [1004742, 1004744, 1004746, 1006743, 1006745]   # GuildOrder.Column0 values (instance-side captain, ENpcBase Column2 = 0x18xxxx)
FIELD_OFFICERS = [1004741, 1004743, 1004745, 1006742, 1006744]     # ENpcBase Column2 = 0x17xxxx (GuildOrderGuide), same name+title
OFFICER_PAIR = {1004742: 1004741, 1004744: 1004743, 1004746: 1004745, 1006743: 1006742, 1006745: 1006744}


def duties():
    cat = C.jload(C.REPO / "data/original-client/catalogue/duties.json")["duties"]
    return {d["id"]: d for d in cat if d.get("dutyClass") == "guildhest"}


def build():
    cat = duties()
    assert sorted(cat) == list(range(C.CFC_FIRST, C.CFC_LAST + 1)), sorted(cat)
    cfc = {k: C.clean(v) for k, v in C.read_sheet("ContentFinderCondition", set(cat), "ContentFinderCondition.yml").items()}
    ic_rows = {cat[c]["instanceContent"]["id"] for c in cat}
    ic = {k: C.clean(v) for k, v in C.read_sheet("InstanceContent", ic_rows, "InstanceContent.yml").items()}
    terr = {k: C.clean(v) for k, v in C.read_sheet("TerritoryType", {cat[c]["territoryType"] for c in cat}, "TerritoryType.yml").items()}
    go = {k: C.clean(v) for k, v in C.read_sheet("GuildOrder", set(range(1, 15))).items()}
    text_ids = set()
    for r in ic.values():
        text_ids |= set(range(r["InstanceContentTextDataObjectiveStart"], r["InstanceContentTextDataObjectiveEnd"] + 1))
    ictd = {k: C.clean(v)["Column0"] for k, v in C.read_sheet("InstanceContentTextData", text_ids).items()}

    reward_cols = [k for k in next(iter(ic.values())) if k.startswith(("NewPlayerBonus", "FinalBoss", "BossExp", "BossCurrency", "InstanceClear", "InstanceContentRewardItem"))]
    all_ids = OFFICER_VARIANTS + FIELD_OFFICERS
    er = {k: C.clean(v) for k, v in C.read_sheet("ENpcResident", set(all_ids), str(C.ENPC_SCHEMA)).items()}
    eb = {k: C.clean(v) for k, v in C.read_sheet("ENpcBase", set(all_ids)).items()}
    place = C.npc_placements(all_ids)
    guide = {k: C.clean(v) for k, v in C.read_sheet("GuildOrderGuide").items()}
    officer = {k: C.clean(v) for k, v in C.read_sheet("GuildOrderOfficer").items()}

    # ---- guildhest table
    rows = []
    for c in sorted(cat):
        d, n = cat[c], C.ROW_OF_CFC[c]
        r_ic, g = ic[d["instanceContent"]["id"]], go[n]
        t = terr[d["territoryType"]]
        bgp = t["Bg"].split("/")[-1][:2] if t["Bg"] else None
        lo, hi = r_ic["InstanceContentTextDataObjectiveStart"], r_ic["InstanceContentTextDataObjectiveEnd"]
        rows.append({
            "cfc": c, "tcName": cfc[c]["Name"], "shortCode": cfc[c]["ShortCode"],
            "territoryType": d["territoryType"], "territoryName": t["Name"], "bg": t["Bg"], "bgPrefix": bgp, "placeName": d["placeName"],
            "levelRequired": cfc[c]["ClassJobLevelRequired"], "levelSync": cfc[c]["ClassJobLevelSync"],
            "contentMemberTypeId": cfc[c]["ContentMemberType"], "totalPlayers": d["members"]["totalPlayers"],
            "partiesFromCatalogue": d["members"]["parties"], "acceptClassJobCategory": cfc[c]["AcceptClassJobCategory"],
            "instanceContentRow": d["instanceContent"]["id"], "timeLimitMin": r_ic["TimeLimitmin"], "bgm": r_ic["BGM"], "winBgm": r_ic["WinBGM"],
            "instanceContentType": r_ic["InstanceContentType"], "sortKey": r_ic["SortKey"],
            "roulette": {"GuildHestRoulette": cfc[c]["GuildHestRoulette"], "MentorRoulette": cfc[c]["MentorRoulette"]},
            "cfcUnlockQuest": cfc[c]["UnlockQuest"], "reqInstance": r_ic["ReqInstance"],
            "instanceContentRewardColumnsAllZero": all(not r_ic[k] for k in reward_cols),
            "unlockedByRewardOfQuests": UNLOCK_QUESTS if c == 42 else [],
            "guildOrderRow": n, "guildOrderRowLink": "INFERRED (row n <-> CFC 41+n; no linking column read; keyword cross-check in check_open_guildhest.py)",
            "guildOrder": {"officerEnpcBase": g["Column0"], "objective": g["Column1"], "hint1": g["Column2"], "hint2": g["Column3"], "description": g["Column4"],
                           "rawNumbers": {f"Column{i}": g[f"Column{i}"] for i in range(5, 15)},
                           "rawBooleans": {"Column15": g["Column15"], "Column16": g["Column16"]},
                           "numbersNote": "Column5-8 look like first-clear/clear reward amounts (e.g. 1640/330/1120/50 on row 1); meaning INFERRED, unnamed in the sheet; Column9-14 are 0 in all 14 rows"},
            "objectiveTextRange": [lo, hi],
            "objectiveText": {str(i): ictd.get(i) for i in range(lo, hi + 1)},
            "objectiveTextNote": "InstanceContentTextData lines verbatim; '〔…〕' is an unresolved BNpcName macro, not a name",
            "regionOfBg": C.BG_REGION.get(bgp),
            "placementData": {"npcs": False, "spawns": False, "encounters": False,
                              "note": "no data/original-client/{npcs,spawns,spawns/encounters}/<territory>.json exists for this instanced territory (MEASURED by file existence)"},
            "enemies": "OPEN: prose names in GuildOrder text are not BNpcName bindings; no layout/BNpc placement for the instanced zone is held locally",
            "closed": True,
        })
    # ---- officers
    off = []
    for vid in OFFICER_VARIANTS + FIELD_OFFICERS:
        h = eb[vid]["Column2"]
        row = {"enpcBaseId": vid, "name": er[vid]["Singular"], "title": er[vid]["Title"],
               "role": "instance-side captain (named by GuildOrder.Column0)" if vid in OFFICER_VARIANTS else "field/city captain",
               "eventHandlerFromENpcBase_Column2": h, "handlerKind": hex(h >> 16), "handlerRow": h & 0xFFFF, "questHandlerColumn3": eb[vid].get("Column3", 0),
               "pairedWith": OFFICER_PAIR.get(vid) or next((k for k, v in OFFICER_PAIR.items() if v == vid), None),
               "placements": place[vid], "usedByGuildOrderRows": [n for n, g in sorted(go.items()) if g["Column0"] == vid]}
        sheet = guide if vid in FIELD_OFFICERS else officer
        row["handlerSheet"] = "GuildOrderGuide" if vid in FIELD_OFFICERS else "GuildOrderOfficer"
        row["handlerSheetRow"] = {k: v for k, v in sheet[h].items()}
        row["handlerSheetRowMeaning"] = "OPEN: six numeric columns; not named in the sheet, no local reader found"
        off.append(row)
    # ---- unlock quests
    pb = C.jload(C.REPO / "data/original-client/quests/playable-blocked.json")["blocked"]
    pbm = {e.get("questId"): e for e in pb}
    pl = {q["questId"]: q for q in C.jload(C.REPO / "data/original-client/quests/playable.json")["quests"]}
    rwo = {k: C.clean(v) for k, v in C.read_sheet("QuestRewardOther", {7}).items()}
    howto = {k: C.clean(v) for k, v in C.read_sheet("HowTo", {71, 134}).items()}
    uq = []
    for q in UNLOCK_QUESTS:
        rec = C.jload(C.REPO / f"data/story/quests/quests/{q}.json")
        leve = C.jload(C.REPO / f"data/story/quests/quests/{LEVE_UNLOCK[q]}.json")
        msq = leve["requirements"]["previousQuests"][0]["id"]
        scene = C.jload(C.REPO / f"data/story/scenes/{q}.json")
        rq = rec["requirements"]
        kinds = {s["scene"]: [st["kind"] for st in s["steps"] if st["kind"] not in ("return",)] for s in scene["scenes"]}
        uq.append({
            "questId": q, "tcName": rec["name"], "level": rq["classJobLevel"], "classJobCategory": rq["classJobCategory"]["name"],
            "journalGenre": rec["journal"]["genre"], "previous": rq["previousQuests"], "previousJoin": rq["previousQuestJoinMeaning"],
            "issuer": {"enpcBaseId": rec["issuer"]["id"], "name": rec["issuer"]["name"], "title": rec["issuer"]["title"], "placement": rec["issuer"]["placement"]},
            "target": {"enpcBaseId": rec["target"]["id"], "name": rec["target"]["name"], "title": rec["target"]["title"], "placement": rec["target"]["placement"]},
            "todos": [t["text"] for t in rec["objectives"]["todos"]],
            "rewards": {"gil": rec["rewards"]["gil"], "expFactor": rec["rewards"]["expFactor"], "optionalItems": rec["rewards"]["optionalItems"],
                        "systemReward": rec["rewards"]["systemReward"], "systemRewardNames": [rwo[7]["Column1"]] if rec["rewards"]["systemReward"] == [7] else None,
                        "instanceContentUnlock": rec["rewards"]["instanceContentUnlock"]},
            "unlockParams": rec["unlockParams"],
            "howToRows": {str(k): (howto[k].get("Column0") or "(blank name in sheet)") for k in (134, 71) if k in howto},
            "sceneKinds": kinds,
            "prerequisiteChain": [{"questId": msq, "role": "story quest before the leve unlock (quest battle)", "inPlayableJson": msq in pl,
                                   "blockedReasons": (pbm.get(msq) or {}).get("reasons")},
                                  {"questId": LEVE_UNLOCK[q], "tcName": leve["name"], "role": "leve unlock quest (embeds a battle leve; closed by the open-levequest lane)",
                                   "inPlayableJson": LEVE_UNLOCK[q] in pl}],
            "inPlayableJson": q in pl, "registerable": False,
            "capabilityNeeds": ["prerequisite chain (quest-battle + leve run loop)", "duty-unlock reward path (Quest.InstanceContentUnlock -> duty list)",
                                "QuestReward system reward 7 (no grant path known)", "ScreenImage/HowTo/SystemTalk scene steps (served status OPEN)"],
        })
    return rows, off, uq


SERVED_AT_BUILD = ["guild-join", "scene-zone-move", "hand-over", "cutscene", "quest-var-sync", "quest-battle", "event-abort-cleanup"]

BLOCKED = [
    {"id": "G1", "area": "unlock path", "what": "Quest.InstanceContentUnlock: 65594 / 65595 / 65596 (one per city, any one suffices) unlock CFC 42 only",
     "missing": "DutyDef.UnlockQuest is a single int taken from duty.unlock.msqQuest (ClientDuties.cs); DutyHost.Unlocked() tests QuestsSeen.Contains(UnlockQuest) && Level >= LevelRequired. No any-of / reward-unlock path exists.",
     "label": "MEASURED (source text); fix is a code change, not data"},
    {"id": "G2", "area": "unlock rule for CFC 43-55", "what": "no quest in data/story (5262 records) lists CFC 43-55 as InstanceContentUnlock; CFC.UnlockQuest = 0 and InstanceContent.ReqInstance = 0 for all 14",
     "missing": "the real availability rule of the later guildhests is not in any local sheet read (level only? after the first unlock?). Kept OPEN; no value invented.", "label": "OPEN"},
    {"id": "G3", "area": "merge hazard", "what": "if these 14 duties were added to data/original-client/duties/index.json as ordinary duty files, UnlockQuest would be 0 and all 14 would open by level alone (DutyHost.Unlocked)",
     "missing": "do not merge as-is; wait for G1/G2", "label": "MEASURED (source text)"},
    {"id": "G4", "area": "duty list / finder packets", "what": "Duty Finder window, register request, unlock bitmask (PlayerSetup or per duty), CFNotify payload",
     "missing": "TC client opcodes and payloads unrecorded (docs/original-client-features.md U8/U12; work/e26/specs/duty-packets.md section 0: C2S 330/635/797/929 unhandled)", "label": "OPEN"},
    {"id": "G5", "area": "captain event handlers", "what": "field captains (ENpcBase Column2 = 0x17xxxx GuildOrderGuide rows 1-5) and instance captains (0x18xxxx GuildOrderOfficer rows 1-5)",
     "missing": "event_packets.HANDLER_TYPE has no 0x17 / 0x18: a talk starts and finishes without a scene (event_flow.on_talk route None). No scene/menu contents known; GuildOrderGuide / GuildOrderOfficer columns unnamed; no luab for these handlers read.", "label": "MEASURED (HANDLER_TYPE) + OPEN (contents)"},
    {"id": "G6", "area": "instance zones", "what": "territories 190 191 192 214 215 216 219 220 221 222 223 298 299 300 (go001-go014)",
     "missing": "no data/original-client/{npcs,spawns,spawns/encounters}/<territory>.json; TerritoryType.Bg points at field backgrounds (190=219 f1f1, 192=220 f1f3, 223=298 r1f1, 299=300 l1f1 share a bg) so the instance layers (BNpc layout, captain placement, gimmick objects, boundaries) are not extracted or indexed locally",
     "label": "MEASURED (file existence)"},
    {"id": "G7", "area": "enemies and mechanics", "what": "monsters named only in GuildOrder prose (e.g. 古卜, 波克曼, 金幣龜, 布拉奇希奧, 暗影魔爪, 炸彈女王) and waves, links, timers, win conditions",
     "missing": "no BNpcName binding or placement evidence; docs/gap-ledger.md Q07 (instance mechanics are server-side, blocked external). Names in prose are NOT bindings.", "label": "OPEN"},
    {"id": "G8", "area": "rewards", "what": "GuildOrder.Column5-8 (e.g. 1640 / 330 / 1120 / 50 on row 1), InstanceContent reward columns are 0 for all 14",
     "missing": "meaning of the four numbers (INFERRED: reward amounts incl. first-clear bonus); project currency rule 'guildhest base 20' (ClientStore.cs) is a project rule, not a source", "label": "INFERRED / OPEN"},
    {"id": "G9", "area": "prerequisite chain of the unlock quests", "what": "65594-65596 need 挑戰理符任務 (66223 / 66229 / 65756), which embed a battle leve, which need a story quest battle (65856 / 66005 / 65665)",
     "missing": "Both capability lists include quest-battle. The battle leve prerequisite, three city unlock chains and reward delivery still need verification.", "label": "OPEN"},
    {"id": "G10", "area": "unlock quest scene steps", "what": "scene 2 of each 行會特令 uses QuestReward, ScreenImage x2 (21, 91), LogMessage, SystemTalk x2, HowTo (134 blank name, 71 行會令), systemReward 7 (天書奇談)",
     "missing": "served status of these scene kinds and the grant of system reward 7 are unmeasured", "label": "OPEN"},
]


def build_register():
    return {"schema": "e27-open-guildhest-register/1", "enabled": False, "register": [], "quests": [], "duties": [], "capabilities": [],
            "servedCapabilitiesAtBuild": SERVED_AT_BUILD, "blocked": BLOCKED,
            "note": "Nothing is registerable: the unlock chain is closed and the 14 instance zones have no layout data. The integrator should merge nothing from this folder until G1/G6/G9 change."}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows, off, uq = build()
    out = Path(a.out)
    if out.exists() and any(out.iterdir()):
        raise SystemExit("use an empty scratch directory")
    out.mkdir(parents=True, exist_ok=True)

    def w(name, obj):
        with open(out / name, "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=False)
            f.write("\n")
    meta = {"schema": "e27-open-guildhest/1", "status": "DATA ONLY; inert; nothing in src/ or the front reads it; nothing run in a client",
            "labels": "MEASURED = sheet row or repo data read; INFERRED = rule in the note; OPEN = unknown"}
    w("guildhest-table.json", {**meta, "count": len(rows), "guildhests": rows})
    w("officer-table.json", {**meta, "count": len(off), "officers": off})
    w("unlock-quests.json", {**meta, "count": len(uq), "quests": uq})
    w("register.json", build_register())


if __name__ == "__main__":
    main()
