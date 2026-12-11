"""Combine native sheet evidence with independent rule and pure travel-state probes."""
import argparse
import json
from collections import Counter
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
p = argparse.ArgumentParser()
p.add_argument("checkout",type=Path)
tree = p.parse_args().checkout.resolve(strict=True)
assert tree.is_relative_to(HERE) and (tree/"b2-base.json").is_file()
sys.path.insert(0,str(tree/"work/original-client-run"))
from scene_flow import QuestBattleRun

def read(path):
    return json.loads(path.read_bytes())

rows = read(tree/"audit-final/native-matrix.json")
rules = {(r["quest"],r["battle"]):r for r in read(tree/"rule-probe.json")}
counts = Counter()
lines = []
for r in rows:
    q,b = r["quest"],r["battle"]
    probe = rules[q,b].copy()
    del probe["waves"]
    r["rule_probe"] = probe
    doc = read(tree/f"data/original-client/quest-battles/{b}.json")
    anchor = {"test":"caller"}
    accepted = False
    for outcome in ("win","lose","timeout","abandon"):
        run = QuestBattleRun(doc,q,anchor)
        enter = run.enter()
        leave = run.on_result(outcome)
        accepted = bool(enter.travel)
        assert bool(enter.rules) == accepted
        assert bool(leave.travel) == accepted and bool(leave.rules) == (accepted and outcome=="win")
        if accepted:
            assert leave.travel[0]["returnTo"] == anchor
    r["front_probe"] = {"accepts_entry_request":accepted,"synthetic_anchor_returned":accepted,"in_game":False}
    counts["front"] += accepted
    counts["rules"] += probe["complete"]
    counts["native"] += bool(r["native_result_match"])
    counts["win"] += any(s["acceptsWin"] for s in probe["stepChecks"])
    counts["enemyrows"] += len(r["enemies"])
    counts["candidate"] += bool(r["mapped_actor_candidates"])
    counts["listed"] += r["listed"]
    actors = ", ".join(f'{m["actor"]}@{m["seq"]}/s{m["scene"]}' for m in r["mapped_actor_candidates"])
    gaps = []
    if r["file_owner"]!=q:gaps.append("檔案屬於另一任務")
    if not actors:gaps.append("缺物件與場景配對")
    if any(m["entry_held"] for m in r["mapped_actor_candidates"]):gaps.append("入口已保留待測")
    if not accepted:gaps.append("前端拒絕")
    if not probe["complete"]:gaps.append("敵人設定不足")
    if not r["native_result_match"]:gaps.append("缺唯一結果列")
    if not r["listed"]:gaps.append("未列可玩")
    gaps.append("實機觸發、離場點待測")
    r["gaps"] = gaps
    steps = ", ".join(f'{s["seq"]}→{s["afterWin"]}' for s in probe["stepChecks"] if s["acceptsWin"])
    lines.append(f'| {q}/{b} {r["name"]} | {actors or "待查"} | {len(r["wave_members"])}/{len(r["enemies"])} | {probe["startPhase"]}／{"准" if accepted else "拒"} | {steps or "無"} | {"、".join(gaps)} |')
assert len(rows)==len(rules)==103
(HERE/"matrix.json").write_text("[\n"+",\n".join(json.dumps(r,ensure_ascii=False,separators=(",",":")) for r in rows)+"\n]\n",encoding="utf8")
report = f"""# 任務戰鬥覆蓋

103 組涵蓋主線 33 組與職業 70 組，共 99 個任務、100 個戰鬥編號。本地台服 Quest、QuestBattle、Level 與 BNpcName 逐組核對了 {counts['enemyrows']} 筆敵人擺放。12 組能確認原始結果監聽列與任務步驟相符，07e 為完整定義補上其中 11 個戰鬥編號。正式可玩清單的實際規則測試中，{counts['win']} 組接受勝利並前進。可玩清單成員維持原狀。

離線 C# 戰鬥模擬有 {counts['rules']} 組通過敵群完整性檢查並可打完所有波次，含共用戰鬥檔的重複計數。前端純狀態機接受 {counts['front']} 組進場請求。成功受理者驗證勝利送出結果，失敗、逾時與放棄均不送進度，離場傳回呼叫端提供的測試位置。勝負條件、波次與復歸規則沿用專案改編，原版遊戲進場與實際離場座標均未測。

07e 修正 QB12、QB44 的結果步驟，優先採用唯一的 5020000 結果列。正式規則即使已知戰鬥編號也仍要求對應任務已可玩。共用 QB19、50、54 的各兩個任務只各有一份戰鬥檔，另一任務的前端進場遭拒。QB53 的歷史 18 筆擺放包含 16 敵、2 友，台服缺對應 Level 列。外部參考的物件與本地資料相符仍不能證明場景觸發。

每列物件欄為「物件 ID @ 任務序號 / 場景」。波／敵欄計專案定義的波次與敵人擺放。規則／前端欄分別記錄 C# start phase 與 Python enter 是否發出旅行請求。逐筆原始欄位、依據、敵人編號、推定名稱、結果列與試驗後序號見同目錄 matrix.json。

| 任務／戰鬥 | 入口候選 | 波／敵 | 規則／前端 | 正式勝利序號 | 缺口 |
|---|---|---:|---|---|---|
"""
(HERE/"report.md").write_text(report+"\n".join(lines)+"\n",encoding="utf8")
print(dict(counts))
