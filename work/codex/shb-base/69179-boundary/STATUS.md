# 69179 第 5 段的勝利證據缺口

**保留拒絕，停在第 5 段。** 第 3 段 CFC 659 有末項候選。第 5 段 CFC 666 雖能核對入口、場次登記和內容回呼，仍缺最後目標與死亡身分。現有雙場核對在此應回覆 `unverified-objective`。不得重試較寬鬆的入口或跳到 255。這層只核對靜態證據，[前段、返區與後續候選](../69179-intro/STATUS.md) 沒有變更。

## 台服與 R10

- 台服 ContentFinderCondition 666 對應區域 846、InstanceContent 20064。69179 第 5 段槽 26，內容回呼 PC 28 只足以辨別本場。InstanceContent 欄 13、64、70 都是 0。[原有目標清單第 39 行](../../expansion-handoff/duty-objective-roles/matrix.md#L39) 也無 ContentTodo 或末項候選。文字 22400–22414 中只有 22412 提到名字。這些文字沒有建立目標與死亡個體的對應。
- [本地 8 人場觀察](../duty-results/cfc-666.patch) 有四組 BNpcName 8353 同名資料。bosses、monsterGroups 皆空。觀察列數不等於獨立場次數，移動樣本無法證實生成位置或出場順序。
- R10 `legacy/r6/encounters/data/cfc_evidence.jsonl.gz` 第 450 行只有兩個後版候選，7.3 直接配對為 0。R10 未驗圖層啟用、完整行為或實機通關。與 [既有比對第 40 行](../../expansion-handoff/duty-identity/candidates.md#L40) 相符。

|BNpcBase|台服 ModelChara|Rank|觀察列數|R10 同組來源|
|---:|---:|---:|---:|---|
|9020|480|0|13|無|
|10491|2514|2|7|bossmod_current、reborn_current|
|10494|2515|2|17|bossmod_current|
|11245|1862|0|2|無|

## 不能改用入場回執的原因

1. [一般雙場入場核對](../../expansion-handoff/duty-admission/verified.json) 曾合成推進到 255，該例僅驗證入場與先前回執。不能用來證明末項與死亡。
2. [目標規則](../../expansion-handoff/duty-evidence/objective-win.patch#L22) 只有 659 對應此任務。第 51–53 行找不到 666 就回傳 null。[雙場交集](../../expansion-handoff/duty-paired-evidence/paired-objective.patch#L32) 第 32–36 行先查入場，再要求目標回覆嚴格為真，拒絕在唯一勝利呼叫之前。
3. [原合成反例](../../expansion-handoff/duty-paired-evidence/Probe.cs#L106) 使用另一個角色，第 118–120 行先確認第二場入場正確，再驗拒絕與階段不變。[原結果](../../expansion-handoff/duty-paired-evidence/verified.json) 中 659 接受、666 拒絕。這是兩個獨立對照，沒有把失敗交易延伸為成功。

**仍缺的證據** 包括台服此場可核實的終局判定、對應分段及目標清單、唯一實體或形態轉換規則、同一場次中出現和死亡的執行期識別，以及獨立派送的成功結果。若討伐戰沒有 ContentTodo，須另有能驗證終局的原生資料與宿主事件，不能假造清單或沿用首場目標。角色、接取和兩個相異場次的證明仍需各自保存。

## 重跑

基準 `8e74e4f`。從專案根執行 `py -3 -B -X utf8 work/codex/shb-base/69179-boundary/verify.py`。主代理靜態核對通過，文字命中 22412，四個同名實體，拒絕碼與停點均符合預期。[核對程式](verify.py) 記錄三份原檔以 LF 正規化的 SHA-256 與拒絕分支，另比對本機表、R10 及既有合成歷史，結果見 [verified.json](verified.json)。不套修補、不建置、不執行原測試或遊戲。
