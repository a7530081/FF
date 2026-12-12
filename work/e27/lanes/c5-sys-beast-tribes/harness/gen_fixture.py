"""Lane tool (not in the patch): writes stage/work/original-client-run/e27_beast_tribes_replay.json.
Expectations are written out by hand from the rule list in BeastTribeHost.cs, never computed by the C# code.
Quest ids and names are re-read from stage/data/original-client/e27-sys-beast-tribes/beast-tribes.json (TC Quest sheet)."""
import json
from pathlib import Path

LANE = Path(__file__).resolve().parents[1]
STAGE = LANE / "stage"
T = json.loads((STAGE / "data/original-client/e27-sys-beast-tribes/beast-tribes.json").read_text("utf-8"))
Q = {q["quest"]: q for q in T["quests"]}
TR = {t["tribe"]: t for t in T["tribes"]}
REQ = {r["rank"]: r["requiredReputation"] for r in T["ranks"]}

T1_UNLOCK, T1_RANK1 = 66754, 66755             # 灰燼一黨 (rank 0), 孤獨的復仇 (rank 1)
T1_DAILY = [q for q in range(66758, 66768)]     # rank-1 repeatables of tribe 1 (10)
T2_UNLOCK, T2_DAILY = 66789, [66793, 66794]
T1_RANK2_DAILY = 66768
assert Q[T1_UNLOCK]["rankQuest"] and Q[T1_UNLOCK]["rank"] == 0 and Q[T1_RANK1]["rankQuest"] and Q[T1_RANK1]["rank"] == 1
assert all(Q[q]["repeatable"] and Q[q]["rank"] == 1 and Q[q]["reputation"] == 10 and Q[q]["tribe"] == 1 for q in T1_DAILY)
assert Q[T1_RANK2_DAILY]["rank"] == 2 and Q[T2_UNLOCK]["tribe"] == 2 and Q[T2_UNLOCK]["rankQuest"]
assert REQ[1] == 150 and REQ[2] == 360 and T["allowancePerDay"] == 12


def st(op, quest, day, /, **expect):
    s = {"op": op, "questId": quest, "day": day}
    if "host" in expect:
        s["questHostAccepts"] = expect.pop("host")
    s["expect"] = expect.pop("none", False) and None or dict(expect)
    if s["expect"] == {}:
        s["expect"] = None
    return s


def refused(op, quest, day, reason, /):
    return st(op, quest, day, type="quest-result", accepted=False, reason=reason, questId=quest)


def ok(op, quest, day, /, **k):
    return st(op, quest, day, type="tribe-result", op=op, questId=quest, quest=Q[quest]["name"], tribe=Q[quest]["tribe"], **k)


cases = []
s = [refused("accept", T1_DAILY[0], 0, "tribe-locked"),
     ok("accept", T1_UNLOCK, 0, rank=0, reputation=0, allowancesLeft=12),
     ok("complete", T1_UNLOCK, 0, credited=True, rankBefore=0, rank=1, reputation=0, cap=150),
     refused("accept", T1_RANK2_DAILY, 0, "tribe-rank-too-low"),
     ok("accept", T1_DAILY[0], 0, rank=1, allowancesLeft=11),
     ok("complete", T1_DAILY[0], 0, credited=True, gained=10, reputation=10, cap=150),
     refused("accept", T1_DAILY[0], 0, "tribe-quest-done-today"),
     ok("complete", T1_DAILY[1], 0, credited=False, reason="tribe-accept-not-recorded", gained=0, reputation=10),
     refused("accept", T1_RANK1, 0, "tribe-reputation-not-full")]
cases.append({"name": "tribe 1 unlock, rank gate, first daily, duplicate", "steps": s})

s = [ok("accept", T1_UNLOCK, 0), ok("complete", T1_UNLOCK, 0, rank=1)]
for day in range(15):
    s.append(ok("accept", T1_DAILY[0], day, allowancesLeft=11))
    s.append(ok("complete", T1_DAILY[0], day, credited=True, gained=10, reputation=10 * (day + 1)))
s.append(ok("accept", T1_DAILY[0], 15))
s.append(ok("complete", T1_DAILY[0], 15, credited=True, gained=0, reputation=150, cap=150))
s.append(ok("accept", T1_RANK1, 15, allowancesLeft=11))
s.append(ok("complete", T1_RANK1, 15, credited=True, rankBefore=1, rank=2, reputation=0, cap=360))
s.append(ok("accept", T1_RANK2_DAILY, 16, rank=2, allowancesLeft=11))
s.append(ok("complete", T1_RANK2_DAILY, 16, credited=True, gained=Q[T1_RANK2_DAILY]["reputation"], reputation=Q[T1_RANK2_DAILY]["reputation"], cap=360))
cases.append({"name": "tribe 1 bar fills to 150 in 15 days, caps, rank quest to 承認", "steps": s})

s = [ok("accept", T1_UNLOCK, 0), ok("complete", T1_UNLOCK, 0), ok("accept", T2_UNLOCK, 0), ok("complete", T2_UNLOCK, 0, rank=1)]
for n, q in enumerate(T1_DAILY):
    s.append(ok("accept", q, 0, allowancesLeft=11 - n))
s.append(ok("accept", T2_DAILY[0], 0, allowancesLeft=1))
s.append(ok("accept", T2_DAILY[1], 0, allowancesLeft=0))
s.append(refused("accept", T2_DAILY[1] + 1, 0, "tribe-allowances-spent"))
cases.append({"name": "12 accepts per day across tribes (HowToPage 1441)", "steps": s})

s = [ok("accept", T1_UNLOCK, 0), ok("complete", T1_UNLOCK, 0),
     ok("accept", T1_DAILY[0], 0),
     refused("accept", T1_DAILY[1], 1, "tribe-previous-day-unfinished"),
     ok("complete", T1_DAILY[0], 1, credited=True, gained=10),
     ok("accept", T1_DAILY[1], 1, allowancesLeft=11)]
cases.append({"name": "unfinished quest of an earlier day blocks new accepts (HowToPage 1441)", "steps": s})

s = [ok("accept", T1_UNLOCK, 0), ok("complete", T1_UNLOCK, 0)]
s += [ok("accept", q, 0) for q in T1_DAILY[:3]]
s.append(refused("accept", T1_DAILY[3], 0, "tribe-daily-spent"))
cases.append({"name": "optional per-tribe cap (OF_TRIBE_PER_TRIBE_DAILY=3, value OPEN)", "perTribeDaily": 3, "steps": s})

s = [st("accept", T1_UNLOCK, 0, host=False, none=True),
     refused("accept", T1_DAILY[0], 0, "tribe-locked"),
     st("accept", 65685, 0, none=True),
     ok("accept", T1_UNLOCK, 0), ok("complete", T1_UNLOCK, 0),
     ok("accept", T1_DAILY[0], 0, allowancesLeft=11),
     ok("abandon", T1_DAILY[0], 0, allowancesLeft=11),
     ok("accept", T1_DAILY[0], 0, allowancesLeft=10)]
cases.append({"name": "quest host refusal, non-tribe quest, abandon keeps the allowance spent", "steps": s})

doc = {"schema": "e27-beast-tribes-replay/1",
       "status": "engineering fixture; nothing here was sent to or seen in the client",
       "sources": {"table": "data/original-client/e27-sys-beast-tribes/beast-tribes.json (TC BeastTribe / BeastReputationRank / Quest / HowToPage)",
                   "questOp": "src/Reimagined.OriginalFront/QuestHost.cs quest-op / quest-result contract (accept, complete, abandon)",
                   "packet419": "docs/original-client-event-packets.md section 5: QuestCompleteFlag 419, 8 B, +0 quest u16 = row - 0x10000",
                   "dayClock": "case day k = unix 15:00 UTC + k days + 60 s (default reset hour 15, INFERRED)"},
       "hostCases": cases,
       "frontCases": [
           {"name": "complete credited", "msg": cases[0]["steps"][5]["expect"] | {"day": 0, "rank": 1, "rankBefore": 1, "allowancesLeft": 11, "shown": False, "tribeName": TR[1]["name"]},
            "log": "TRIBE complete 66758 收集占卜凶吉之物 tribe 1 蜥蜴人族：灰黨 credited +10 rank 1 10/150 left 11 (not shown: display OPEN)"},
           {"name": "rank up", "msg": cases[1]["steps"][-3]["expect"] | {"day": 15, "allowancesLeft": 11, "gained": 0, "shown": False, "tribeName": TR[1]["name"]},
            "log": "TRIBE complete 66755 孤獨的復仇 tribe 1 蜥蜴人族：灰黨 credited +0 rank 1->2 0/360 left 11 (not shown: display OPEN)"},
           {"name": "accept", "msg": cases[0]["steps"][4]["expect"] | {"day": 0, "reputation": 0, "cap": 150, "shown": False, "tribeName": TR[1]["name"]},
            "log": "TRIBE accept 66758 收集占卜凶吉之物 tribe 1 蜥蜴人族：灰黨 rank 1 0/150 left 11 (not shown: display OPEN)"},
       ],
       "packet419": [{"quest": 66758, "payloadHex": "c6040101" + "00000000"}, {"quest": 66755, "payloadHex": "c3040101" + "00000000"}]}
out = STAGE / "work/original-client-run/e27_beast_tribes_replay.json"
out.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")
print("wrote", out, sum(len(c["steps"]) for c in cases), "host steps")
