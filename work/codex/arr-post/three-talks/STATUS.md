# 其他三人對話的提前推進

**MEASURED-static** 新生 definitions-e25d 中找到 5 個三人對話，三項 ToDoQty 都為 0。正式 QuestRules.Talk 在這 5 個階段各談一人就到 255。4 個能對到現有的逐人場景，隔離提案已驗完 24 種順序。66614 沒有現成選場，整段保持拒絕。**INFERRED** 每位對話成功後只記對應計數，三人齊備才推進。原版結果仍 **OPEN**。

|任務|階段|場景|R10 進度行|驗證深度|
|---|---|---|---|---|
|65855 斬斷宿怨之日|7|24、25、26|320|僅從合成階段驗規則|
|66245 另類的招呼|1|2、3、4|710|正式接取、三人對話至 255|
|66433 四大名門|1|2、3、4|898|正式接取、三人對話至 255|
|66614 黑魔的引導，法師的真實|3|OPEN|1079|6 種排列均不准推進|
|66638 新時代的學者|2|8、9、10|1103|僅從合成階段驗規則|

- R10 `modules/quest_execution/data/quest_progress_execution.jsonl.gz` 的三個互動 NPC 與本機每筆監聽槽、ToDo 及 Level 一致。三個職業任務各有兩個腳本雜湊，依 `modules/quests/data/quest_script_bindings.jsonl.gz` 分開任務和戰鬥，僅採用任務本身的 IsAcceptEvent、IsAnnounce。
- 66614 的原生計數順序為 UI8BL、UI8AL、UI8BH。R10 先列 1007872 再列 1007871，與 ToDo 順序相反。16–18 的對話名稱可當線索，沒有因此寫入場景。其他四筆各按 UI8AL、UI8BH、UI8BL 對應。見 [逐筆資料及檢查結果](verified.json)。
- 基準 f2d0dae。兩筆在 playable.json 的任務以正式服務和合成前置接取，兩筆從指定階段重播的案例不代表前段任務已通。65855 原始第 3–5 段的擊殺名稱空值會令正式載入失敗，沿用 [原有隔離投影](../../expansion-handoff/arr-catalog/project.py) 標示未決，驗證第 7 段未變。沒有給獎。
- 重跑 `py -3 -B -X utf8 work/codex/arr-post/three-talks/verify.py`，1,206 項檢查通過。含同一收據、重複目標、錯誤任務／場景／擺位、取消、提前回報與序列化再讀取。
- [three.patch](three.patch) 只新增 ThreeTalks.cs，預設關閉。交由 Claude Code 依當前角色可信對話完成紀錄呼叫 ThreeTalksConfirmed。只對應表列任務與階段，拒絕時不能退回一般對話。66614 等場景確認後另補。
