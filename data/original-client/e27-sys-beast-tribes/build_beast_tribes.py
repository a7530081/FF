"""E27 c5-sys-beast-tribes: builds beast-tribes.json (友好部族 table) from the read-only TC sheets. Writes only next to this file.

Inputs (read-only):
  TC installation / 素材提取/named_tables/exd  BeastTribe, BeastReputationRank, Quest, Item, HowToPage
  work/lane-leves/schemas/Quest.yml, Item.yml               EXDSchema copies already validated by that lane (column count = local EXH)
  work/world-evidence-pack/.../xivdev__EXDSchema/source/BeastTribe.yml, BeastReputationRank.yml (field names; REFERENCE)
Readers: tools/story/_msq_schema.py (array-flattening EXDSchema reader) and tools/job_audit/local_excel.py (flat sheets).

Every name is the decoded TC text, verbatim (private-use glyph prefixes such as U+E0BE are kept). Nothing is invented: a field that the
sheets do not hold is not emitted. Interpretations (rank ladder, rank quests, pools) are labelled in the "labels" block.

Run: python -I -B -X utf8 build_beast_tribes.py [--root <repo root>] [--exd <named_tables/exd>]
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_ROOT = HERE.parents[2]
def default_exd(root):
    return Path(os.environ.get("TC_EXD") or os.environ.get("E27_EXD") or
                Path(os.environ.get("E27_TC") or Path(root).resolve().parent / "FINAL FANTASY XIV TC") / "素材提取/named_tables/exd")
REF_SCHEMA = Path("work/world-evidence-pack/v2/research_completion/combat_stats/repositories/xivdev__EXDSchema/source")
HOWTO_PAGES = (1440, 1441, 1442, 1450, 1451, 1452, 1780, 1792)
QUEST_FIELDS = {"Name", "Id", "BeastTribe", "BeastReputationRank", "ReputationReward", "BeastReputationValue", "DailyQuestPool",
                "IsRepeatable", "RepeatIntervalType", "ClassJobLevel[0]", "PreviousQuest[0]", "PreviousQuest[1]", "PreviousQuest[2]",
                "PreviousQuestJoin", "IssuerStart", "Expansion", "JournalGenre"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load(root, exd):
    sys.path.insert(0, str(root / "tools/story"))
    sys.path.insert(0, str(root / "tools/job_audit"))
    import _msq_schema as S          # noqa: E402
    from local_excel import read_sheet  # noqa: E402
    tribes = read_sheet(exd, "BeastTribe", root / REF_SCHEMA)
    ranks = read_sheet(exd, "BeastReputationRank", root / REF_SCHEMA)
    howto = read_sheet(exd, "HowToPage", row_ids=set(HOWTO_PAGES))
    quests = S.read(exd, "Quest", root / "work/lane-leves/schemas/Quest.yml", want=QUEST_FIELDS)
    currency = {r["CurrencyItem"] for r in tribes.rows.values() if r["CurrencyItem"]}
    items = S.read(exd, "Item", root / "work/lane-leves/schemas/Item.yml", rows=currency, want={"Name"})
    return tribes, ranks, howto, quests, items


def build(root, exd):
    tribes, ranks, howto, quests, items = load(root, exd)
    rank_rows = [{"rank": k, "name": v["Name"], "alliedName": v["AlliedNames"], "requiredReputation": v["RequiredReputation"]}
                 for k, v in sorted(ranks.rows.items())]
    q_out = []
    for qid, r in sorted(quests.items()):
        if not r.get("BeastTribe"):
            continue
        rank_quest = (not r["IsRepeatable"]) and r["BeastReputationValue"] == 65535
        q_out.append({"quest": qid, "name": r["Name"], "scriptId": r["Id"], "tribe": r["BeastTribe"], "rank": r["BeastReputationRank"],
                      "reputation": r["ReputationReward"], "repeatable": bool(r["IsRepeatable"]),
                      "repeatIntervalType": r["RepeatIntervalType"], "rankQuest": rank_quest, "pool": r["DailyQuestPool"],
                      "level": r["ClassJobLevel[0]"], "issuer": r["IssuerStart"], "journalGenre": r["JournalGenre"],
                      "previous": [p for p in (r["PreviousQuest[0]"], r["PreviousQuest[1]"], r["PreviousQuest[2]"]) if p],
                      "previousJoin": r["PreviousQuestJoin"]})
    t_out = []
    for tid, r in sorted(tribes.rows.items()):
        if not r["Name"]:
            continue
        mine = [q for q in q_out if q["tribe"] == tid]
        ladder = sorted(q["rank"] for q in mine if q["rankQuest"])
        if len(ladder) != len(set(ladder)):
            raise SystemExit(f"tribe {tid}: two rank quests share a rank {ladder}")
        pools = sorted({q["pool"] for q in mine if q["repeatable"] and q["pool"]})
        t_out.append({"tribe": tid, "name": r["Name"], "nameRelation": r["NameRelation"], "expansion": r["Expansion"],
                      "displayOrder": r["DisplayOrder"], "minLevel": r["MinLevel"], "maxRank": r["MaxRank"],
                      "currencyItem": r["CurrencyItem"], "currencyName": items.get(r["CurrencyItem"], {}).get("Name"),
                      "iconReputation": r["IconReputation"], "icon": r["Icon"], "beastRankBonus": r["BeastRankBonus"],
                      "rankQuestLadder": ladder, "dailyPools": pools,
                      "rankQuests": {str(q["rank"]): q["quest"] for q in mine if q["rankQuest"]},
                      "repeatableByRank": {str(k): sum(1 for q in mine if q["repeatable"] and q["rank"] == k)
                                           for k in sorted({q["rank"] for q in mine if q["repeatable"]})}})
    exh = {n: sha(exd / (n + ".exh")) for n in ("BeastTribe", "BeastReputationRank", "Quest", "Item", "HowToPage")}
    pages = {k: {"text": v["Column0"], "rawHex": v["Column0RawHex"]} for k, v in sorted(howto.rows.items())}
    return {
        "schema": "e27-sys-beast-tribes/1",
        "status": "DATA ONLY (default off). Nothing here was sent to or seen in the client.",
        "sources": {"exd": "TC named_tables/exd (read-only)", "exhSha256": exh,
                    "questSchema": "work/lane-leves/schemas/Quest.yml", "itemSchema": "work/lane-leves/schemas/Item.yml",
                    "tribeSchema": str(REF_SCHEMA).replace("\\", "/") + "/BeastTribe.yml (REFERENCE field names)",
                    "builder": "data/original-client/e27-sys-beast-tribes/build_beast_tribes.py"},
        "labels": {
            "allowancePerDay": "MEASURED text HowToPage 1441 (每天能夠接受12個友好部族任務); the number itself is plain text in the row",
            "previousDayBlock": "MEASURED text HowToPage 1441 (前一天的任務沒有完成時無法接受新的任務); scope (one tribe or all) OPEN",
            "rankQuest": "MEASURED marker: non-repeatable tribe quest with BeastReputationValue 65535; meaning (needs a full reputation bar) INFERRED",
            "rankQuestLadder": "MEASURED ranks of the rank quests; completing the one at rank r -> next ladder rank or MaxRank is INFERRED",
            "dailyPools": "MEASURED DailyQuestPool values of the repeatable quests; 'one quest per pool per day per tribe' is INFERRED",
            "requiredReputation": "MEASURED BeastReputationRank.RequiredReputation; per-rank bar (reset to 0 on rank-up, capped) is INFERRED",
            "resetTime": "HowToPage 1792 carries SeString macro 0x06 (SetResetTime, REFERENCE name) with encoded param 0x01; hour OPEN",
        },
        "allowancePerDay": 12,
        "howTo": pages,
        "ranks": rank_rows,
        "tribes": t_out,
        "quests": q_out,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.environ.get("REPO_ROOT", str(DEFAULT_ROOT)))
    ap.add_argument("--exd", default=None)
    ap.add_argument("--out", default=str(HERE / "beast-tribes.json"))
    a = ap.parse_args()
    doc = build(Path(a.root), Path(a.exd) if a.exd else default_exd(a.root))
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"wrote {a.out}: {len(doc['tribes'])} tribes, {len(doc['ranks'])} ranks, {len(doc['quests'])} quests")


if __name__ == "__main__":
    main()
