# 八個起始職業 Lv1

**交件前查目前職涯進度。** 在 cab26b2 獨立副本，八個職業從 Lv3 的 109/300 交件後都是 299/300，110/300 才到 Lv4 的 0/400。沒有多給經驗，也未假設殺怪經驗。以下數字限正常公式，舊版 OF_QUEST_EXP_V0=1 不適用。實機 OPEN。

- 原本 playable.json 已有八個起始任務和 24 件後加行會支線。不重複註冊；新入口只處理出生本職八件，不能把同名加入分支當起始。原行會分支未改。
- `git apply --check work/codex/arr-base/round2-fixes/jobs/starter.patch`。新增 RunService 選用方法，預設停用，不改前端。重跑 `py -3 -B -X utf8 work/codex/arr-base/round2-fixes/jobs/verify.py` 會把原版規則和補丁置於隔離副本，只在副本加入合成 Lv3 角色。禁止將 StarterFixture.cs.in 套入主程式。
- 宿主用 StarterRoute(job,true) 取得接取、導師、回報的場景首號與各目標。登入者本職接取、交談與回報成功後，才呼叫 StarterVisit，stage 依序 0、1、255。未確認或取消交 false。職業和任務操作由宿主提供，勿信任客戶端自報。僅在測試選用 enabled=true。
- 階段 2 的宿主擊殺權威結果使用 StarterDefeat，deathId 必須是該角色當次任務中唯一正整數，重送沿用同一操作。核對 BNpcName、Base、候選區、去重及計數，沿用 QuestRules.Kill 一併處理其餘已接任務。切勿再發一次 QuestKill。前端若沿用原服務則不呼叫新方法。主程式未自動接線。

|本職|任務|首場景 0／1／255|特別觀察|
|---|---:|---|---|
|GLA|65789|0、1、5|131 露露茨 1002277，導師與回報 1001739，141 三類各三隻|
|PGL|66069|0、3、4|與 GLA 同組擊殺|
|MRD|65847|0、3、4|兩隻、兩隻、一隻|
|LNC|65559|0、1、2|三類各三隻|
|ARC|65557|0、1、2|三類各三隻|
|CNJ|65558|0、1、2|三類各三隻|
|THM|65881|0、3、4|導師 1001709、回報 1001708 不同|
|ACN|65989|0、2、3|ToDo 數量欄零，Lua 三個計數上限各三|

[逐職業證據](verified.json)取 data/original-client/quests/class-*.json、playable.json 及 quest-exp.json。原生任務獎勵 400 × 50 × 2 ÷ 100 = 400。ClientQuests.cs QuestExpTable.Career 依角色等級換算 round(400 × 300 ÷ 630) = 190，RunService.Quests.cs QuestComplete 結算。768 檢查、136 次合成擊殺、16 次實際規則結算與重開後重送，8 次升級。名稱與生成區配對仍含推定，場景只驗第一個編號與宿主成功訊號。實際出生、派送、戰鬥、操作封包、系統解鎖與其他職業入會均未測。
