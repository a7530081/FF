"""Read-only, offline handover audit. Output is Markdown on stdout, no side effects."""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
QUESTS = ROOT / "data/original-client/quests"
BASELINE = {65839, 65916, 65982}
# Keep the 49 rows outside the initial 6-point check for reproducible comparisons.
# Existing branches are conditional. They do not imply end-to-end verification.
SPECIAL = {
    65866: "快遞", 65868: "快遞", 66164: "快遞",
    65808: "交換", 65906: "花束", 66004: "農具", 66273: "酒",
    66279: "贈禮", 66310: "角與藥", 66312: "信件", 66898: "地下信",
    69390: "卵囊", 69396: "紀念物", 69397: "酒",
}


def read(path):
    return json.loads(path.read_bytes())


def single(values, label):
    entries = list(values)
    if len(entries) != 1:
        raise ValueError(f"{label}: expected one entry, found {len(entries)}")
    return entries[0]


def verify(condition, label):
    if not condition:
        raise ValueError(label)


def table(name):
    rows = read(QUESTS / name)["quests"]
    indexed = {r["questId"]: r for r in rows}
    verify(len(indexed) == len(rows), name)
    return indexed


def decode(story, args, seq, actor):
    """Read literal event trades or a single exact, actor-specific helper branch."""
    verify(args[:3] == [{"define": "NPC_TRADE_INVENTORY_MODE_EVENT"}, None, None], "not event trade")
    if len(args) == 6:
        verify(args[5] is False and type(args[4]) is int and args[4] > 0, "literal quantity")
        return "直", [(args[3]["define"], args[4])], 1
    verify(len(args) == 4 and type(args[3]) is int and args[3] > 0, "descriptor shape")
    # SEQ_FINISH is the mapped report step (255). Skip only negated earlier sequences.
    stage = "FINISH" if seq == 255 else str(seq)
    target = rf"(?:not \(p2 == SEQ_\d+\) and )*p2 == SEQ_{stage} and p3 == (ACTOR\d+)"
    branches = []
    for key, hook in story["hooks"].items():
        if key.lower() != "getnpctradeiteminfo":
            continue
        for row in hook["steps"]:
            m = re.fullmatch(target, row.get("condition") or "")
            if m and story["defines"][m[1]]["value"] == actor and row["method"] == "return":
                branches.append(single(row["args"], "trade expression")["expr"])
    expr = single(branches, "helper for stage and actor")
    item = r"(\d+)=\{1=(ITEM\d+), 2=([1-9]\d*), 3=false, 4=0, 5=0, 6=0, 7=0, 8=0\}"
    verify(re.fullmatch(r"\{" + item + "(?:, " + item + r")*\}\[p1\]", expr), "helper item shape")
    found = re.findall(item, expr)
    verify([int(k) for k, _, _ in found] == list(range(1, len(found) + 1)), "helper indices")
    return "表", [(sym, int(quantity)) for _, sym, quantity in found], args[3]


def source(previous):
    actors = "/".join(str(n["enpcBaseId"]) for n in previous["targetEnpc"])
    action = previous["type"]
    if action == "kill":
        return "擊殺" + "/".join(str(k["bnpcNameId"]) for k in previous["kills"])
    if action == "quest-battle":
        return "戰鬥" + str(previous["questBattleId"])
    return {"accept": "接", "talk": "談", "deliver-item": "交"}[action] + actors


def classify(qid, previous, mode, requested, held, width):
    if qid in SPECIAL:
        return "專用", SPECIAL[qid]
    if qid == 66297:
        verify(width == 1 and requested == [("ITEM0", 1)] and held == [("ITEM0", 3)], "multi balance")
        return "多人", "逐人扣件"
    if qid in {69403, 66460, 69404}:
        if width != len(requested):
            return "多件", "欄數矛盾"
        return "多件", "連鎖" if len(requested) == 1 else "雙件"
    if qid == 66094:
        verify(width == 1 and requested == [("ITEM0", 5)] and held == [("ITEM0", 1)], "quantity changed")
        return "數量", "需 5 初值 1"
    verify(len(requested) == width == 1 and held == requested, "single item and matching seed")
    if mode == "直":
        verify(qid in {65864, 66225}, "new direct candidate")
        verify(previous["type"] == "accept", "direct source")
        return "新增", "直接續領" if qid == 66225 else "重驗同件"
    if qid == 66497:
        return "間接", "連續交換"
    if qid == 66226:
        return "間接", "有續領"
    return "間接", {"accept": "接取", "talk": "對話", "kill": "擊殺", "quest-battle": "戰勝"}[previous["type"]]


def inspect(row, definition, variables):
    i, seq, npc = (int(row[k]) for k in ("quest", "seq", "npc"))
    story = read(ROOT / f"data/story/scenes/{i}.json")
    mapped = read(QUESTS / (f"trial/scenes/{i}.json" if i == 65808 else f"scenes/{i}.json"))
    verify(all(doc["questId"] == i for doc in (story, mapped, definition, variables)), "id mismatch")
    verify(not variables["introOwned"] and not variables["tradeMultiOwned"], "competing var owner")
    step = single((s for s in definition["steps"] if s["seq"] == seq), "step")
    previous = max((s for s in definition["steps"] if s["seq"] < seq), key=lambda s: s["seq"])
    verify(step["type"] == row["type"], "stage type")
    target = single((t for t in step["targetEnpc"] if t["enpcBaseId"] == npc), "recipient")
    if seq == 255:
        verify(npc == int(row["reportNpc"]) == definition["receiver"]["enpcBaseId"], "report npc")
    x = single((x for x in mapped["interactions"] if x["sequence"] == seq
                and x["actor"]["id"] == npc and x["handsOverItems"]), "interaction")
    defs = story["defines"]
    verify(defs[x["actor"]["define"]]["value"] == npc, "story npc")
    z = single((z for z in x["scenes"] if z["handsOverItems"]), "scene")
    verify(z["role"] == "item-hand-over", "scene role")
    scene = single((s for s in story["scenes"] if s["scene"] == z["scene"]), "raw scene")
    call = single((s for s in scene["steps"] if s.get("method") == "NpcTrade"), "NpcTrade")
    mode, requested, width = decode(story, call["args"], seq, npc)
    ret = [json.loads(r["args"]) for r in z["returns"]]
    verify([len(a) for a in ret] == [4 if mode == "直" else 1, 0], "return shape")
    verify(ret[0][0] == {"result": call["id"]}, "trade result ref")
    if mode == "直":
        verify(ret[0][1:] == [{"expr": f"ret#{call['id']}[{j}]"} for j in (1, 2, 3)], "trade return fields")
    verify(z["returns"][0]["cond"] == f"ret#{call['id']} == 1", "trade condition")
    follow = single((p for p in x["playPlan"] if p["playAfter"] == z["scene"]), "continuation")
    verify((follow["when"]["returnIndex"], follow["when"]["op"], follow["when"]["value"]) == (0, "==", 1),
           "handover continuation")
    qv = single((v for v in variables["seqs"] if v["seq"] == seq), "counter stage")
    if i == 66297:
        verify(qv["kind"] == "per-target" and len(qv["targets"]) == 3 and
               single((t for t in qv["targets"] if t["id"] == npc), "per-target")["tradeCount"] == 1,
               "per-target debit")
    mapped_vars = {(d["define"], d["eventItemId"], d["var"]) for v in mapped["eventItemVars"]
                   if v["sequence"] == seq for d in v["items"]}
    held, items, refs = [], [], []
    for sym, count in requested:
        event = defs[sym]["value"]
        verify(type(event) is int and event >= 2000000, "event item")
        items.append(f"{event}×{count}")
        matching = [v for v in qv["items"] if v["define"] == sym and v["eventItemId"] == event]
        if not matching and width != len(requested):
            refs.append("缺")
            continue
        v = single(matching, "counter")
        if (i, seq) == (66497, 3):
            conditional = single((c for c in story["hooks"]["GetEventItems"]["steps"]
                                  if c.get("condition", "").endswith(" == SEQ_3")), "conditional item")
            verify(conditional["args"] == [
                {"select": {"if": "p1:GetQuestUI8AL(p0:GetQuestId()) < 1",
                            "then": {"define": sym}, "else": {"define": "ITEM1"}}},
                {"expr": "p1:GetQuestUI8BH(p0:GetQuestId())"}, False], "exchange gate")
        else:
            verify((sym, event, v["var"]) in mapped_vars, "scene item var")
        verify(any(a["eventItemId"] == event for a in x["tradeItems"]), "descriptor ref")
        held.append((sym, v["seed"]))
        refs.append(f"{v['var']}={v['seed']}")
    if i in {65864, 66225}:
        verify(len(qv["items"]) == 1 and refs == ["UI8BH=1"], "direct source counter")
        verify(held == [("ITEM0", 1)] and seq == 255 and not previous["seq"], "direct source stage")
        verify(len(step["targetEnpc"]) == 1 and x["headScene"] == z["scene"], "direct recipient")
        verify([a["eventItemId"] for a in x["tradeItems"]] == [event, event], "duplicate references")
        verify(any(t.get("condition") == "p1:GetQuestSequence(p0:GetQuestId()) == SEQ_FINISH"
                   and t["args"] == [{"define": "ITEM0"}, {"expr": "p1:GetQuestUI8BH(p0:GetQuestId())"}, False]
                   for t in story["hooks"]["GetEventItems"]["steps"]), "direct holding source")
    group, reason = classify(i, previous, mode, requested, held, width)
    literal = f"{z['scene']}→{follow['scene']} {mode}"
    site = f"{target['territoryId']}/{target['levelRow']}"
    return (group, f"{i}/{seq}", source(previous), str(npc), site, literal,
            "、".join(items), "、".join(refs), reason)


def audit():
    with (HERE.parent / "handover-guard/scope.csv").open(encoding="utf-8-sig", newline="") as stream:
        scope = list(csv.DictReader(stream))
    verify(len(scope) == len({(r["quest"], r["seq"], r["npc"]) for r in scope}) == 55, "scope")
    book, vars_, multi = [table(n) for n in ("playable.json", "quest-vars.json", "trade-multi.json")]
    out = []
    for row in scope:
        i = int(row["quest"])
        verify(i not in multi and "hand-over-multi" not in book[i]["capabilities"], "multi owner")
        if i in BASELINE:
            continue
        try:
            out.append(inspect(row, book[i], vars_[i]))
        except Exception as ex:
            raise ValueError(f"{i}/{row['seq']}/{row['npc']} {ex}") from ex
    verify(len(out) == 49 and len({r[1].split("/")[0] for r in out}) == 39, "remaining rows")
    verify(Counter(r[0] for r in out) == {"新增": 2, "間接": 19, "專用": 19, "多人": 3, "多件": 5, "數量": 1},
           "group counts")
    check_receipts(scope, out)
    return out


def check_receipts(scope, out):
    directory = HERE.parent / "handover-guard"
    proof, old = (read(directory / name) for name in ("proposal.json", "original.json"))
    def keys(rows):
        return {(r["quest"], r["seq"], r["expectedNpc"]) for r in rows}
    covered = BASELINE | {65864, 66225}
    expected = {tuple(int(r[key]) for key in ("quest", "seq", "npc")) for r in scope if int(r["quest"]) in covered}
    verify(keys(proof["host"]) == keys(old["host"]) == expected and
           len(expected) == len(proof["host"]) == len(old["host"]) == 8, "receipt coverage")
    verify(proof["syntheticSettlements"] == 5 and proof["wrongItemAccepted"] == 47 and
           old["wrongItemAccepted"] == 55 and all(t["wrongItemAccepted"] for t in old["host"]) and
           not any(t["wrongItemAccepted"] for t in proof["host"]), "receipt results")
    for t in proof["host"]:
        if t["quest"] not in BASELINE:
            row = single((r for r in out if r[1] == f"{t['quest']}/{t['seq']}"), "verified route")
            verify(row[0] == "新增" and row[5].startswith(f"{t['scene']}→") and
                   row[6] == f"{t['item']}×1" and t["otherBadInputsRefused"] >= 22, "receipt identity")


NOTES = """# 交件核對新增 2 處，其餘 47 處分流

[舊盤點](../handover-guard/scope.csv) 的 55 處扣除 65839、65916、65982 共 6 處，剩下 39 個任務。**新增 2 處已通過[合成角色重播](../handover-guard/proposal.json)，合計 5 個任務、8 處。** 尚有 47 處未納入這項單件檢查，其中 19 處只有間接規格，19 處有專用檢查，3 處逐人交件，6 處須另處理。沒有啟動遊戲、讀取角色存檔或確認目前運行的開關。

## 交件與重新領獎

- **65864** 的前置是 66159，接取後直接向 1002061 回報。**66225** 的前置是 65950，另有 QB24 試驗路線，見 [QuestTrial.cs](../../../../src/Reimagined.OriginalFront/QuestTrial.cs#L249)。保留 [66225 與 66226 的取消後續領](../../../original-client-run/event_flow.py#L4280)，這段只處理重新開獎勵。
- 兩處 `NpcTrade` 都明寫 `ITEM0×1`，`GetEventItems` 在回報段讀 `UI8BH`，成功回傳 4 欄。場景表各重複引用同道具兩次，數量以原始呼叫為準。[ReadEventItem](../../../../src/Reimagined.OriginalFront/QuestHost.cs#L2227) 核對兩個相同描述、原始回傳和數量，沒有把兩筆相加。已用[前端場景重播](../handover-guard/scene_replay.py) 驗證取消、錯件、重試和結算，65864 需再確認同一件，66225 持有正確證明才直接開獎勵。
- 另有 65866、65868、66164 三處直接交件，[快遞專用入口](../../../../src/Reimagined.OriginalFront/QuestHost.cs#L2471) 已檢查場景、品項與數量。\n- 其餘 44 處採 `getNpcTradeItemInfo` 指定品項，場景成功只回 1 欄。扣除專用、逐人與有衝突的項目，仍有 19 處可做主機規則驗證。其中 9 處接取後直接交件、6 處前一步對話、66079 是 QB35 戰勝、69405 需擊殺三次、66497 兩處交換共用計數。66497 第 3 段另依 `UI8AL < 1` 切換物品。這些場景不能套用四欄收據，也不能把資料表的期望物品當作實際選擇。
- 66079 已有 [勝利後進回報](../../../../src/Reimagined.Runs/RunService.Quests.cs#L860) 和 [交件條件](../../../../src/Reimagined.Runs/StationTurnIn.cs#L32)。找到的 `AllowsTrade` 實際呼叫在 [65951 船材](../../../../src/Reimagined.Runs/StationShipParts.cs#L103)，66079 的交件核對保留 OPEN。
- **另有 6 處要處理。** 66094 需要 5 件，初值僅 1。66460、69404 同次各交兩品。69403 三段為連鎖，第二段雙品，末段場景見 1 欄、輔助表列 2 品，第二品在末段無持有計數，暫不選取。

## 已有規則及限制

[ClientQuests.HandOver](../../../../src/Reimagined.Runs/ClientQuests.cs#L2674) 已有 19 處專用檢查，依各自開關、持有量與步驟生效，強度不一。66004 和 66310 專用分支會另設交件量，表列原始初值並非運行中實際數字。65808 採 [交換專用場景](../../../original-client-run/scene_flow.py#L92)。55 處在 `trade-multi.json` 及 `hand-over-multi` 都沒有命中。66297 走 [逐人計數](../../../../src/Reimagined.Runs/ClientQuests.cs#L3070)，三人各扣一件，[扣減函式](../../../../src/Reimagined.Runs/QuestVars.cs#L158) 會將負值歸零，仍需另驗空手情況。

[主表](../../../../data/original-client/quests/playable.json)、[計數表](../../../../data/original-client/quests/quest-vars.json)、[原始場景](../../../../data/story/scenes) 與 [場景對照](../../../../data/original-client/quests/scenes) 依任務、步驟和 NPC 交叉核對。表中「前一步」只記進入當前段的動作，擊殺列怪名 ID。`UI8` 是 [QuestVars.Seed](../../../../src/Reimagined.Runs/QuestVars.cs#L172) 可寫入的初值，來源含推定，不能證明玩家已取得或扣除。直表示明寫物品，表表示輔助表。實際領取與消耗仍待驗證，全程不推算普通背包格。

在專案根目錄執行 `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/codex/integration/handover-matrix/scan.py --check`，只讀重算並比對本頁。省略 `--check` 將結果輸出至終端。

|分類|任務/段|前一步|收件 NPC|區域/位置列|交件→後續|道具×量|主表初值|處理|
|---|---|---|---|---|---|---|---|---|
"""


def report():
    order = ["新增", "間接", "多件", "數量", "多人", "專用"]
    rows = sorted(audit(), key=lambda r: order.index(r[0]))
    return NOTES + "".join("|" + "|".join(r) + "|\n" for r in rows)


def negative_checks():
    """No writes: perturb only newly loaded fixture objects."""
    fixture = read(ROOT / "data/story/scenes/66516.json")
    args = [{"define": "NPC_TRADE_INVENTORY_MODE_EVENT"}, None, None, 1]
    verify(decode(fixture, args, 1, 1006517) == ("表", [("ITEM0", 1)], 1), "fixture")
    for bad, seq, actor in [(args, 255, 1006517), (args, 1, 1006518), ([None] + args[1:], 1, 1006517)]:
        try:
            decode(fixture, bad, seq, actor)
        except ValueError:
            continue
        raise AssertionError("accepted invalid trade setting")
    for wrong in ([("ITEM0", 0)], [("ITEM0", 2)], [("ITEM1", 1)]):
        try:
            classify(65864, {"type": "accept"}, "直", [("ITEM0", 1)], wrong, 1)
        except ValueError:
            continue
        raise AssertionError("accepted bad direct holding")


if __name__ == "__main__":
    markdown = report()
    if sys.argv[1:] == ["--check"]:
        negative_checks()
        verify((HERE / "README.md").read_text(encoding="utf-8") == markdown, "README drift")
        print("PASS 55 = 8 + 47 | 39 quests after the first 6 | 6 negative checks | README verified")
    elif not sys.argv[1:]:
        print(markdown, end="")
    else:
        raise SystemExit("usage: scan.py [--check]")
