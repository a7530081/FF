# 第三波 34 件缺資料的交叉核對

MEASURED　snapshot.json 僅記當時 521 件的編號、狀態及缺資料原因。用本機原生 Quest 表和場景輸出 34 件的前置、接取、回報、等級、職業、金額、場景呼叫與提示常數。66053、66280、66282 缺完整定義，先交欄位證據。此資料不能直接掛入 playable。

70127 的場景 2 雖名為 YesNoQuestBattle，IsAcceptDirectorResult 在第 1 段要求 InstanceContent 5063，反查 CFC 885、區域 1068。70058 第 6 段同理為 5061、867、1052。兩個編號均不在 QuestBattle。這些結果不證明入口物件或回程，不能把 70127 第 2 段補成入口。

MEASURED　核對時 v2 已由 19 件待整合、277 件等能力改為 15 和 281。66406、66515、66925、66947 轉為 waiting-capability:duty-unlock-effect。另有實機 3、可玩未測 175、缺資料 34、需量測 8、範圍外 5。34 份場景共見 27 個 YesNoQuestBattle 呼叫。

OPEN　重複提示、場景分派、擊殺目標、消耗與生成仍需獨立證據。原表狀態不變。重產快照需本機第三波 v2，平時重驗直接讀此處精簡快照。

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/missing-34/verify.py`。用 --emit 重產提案與 verified.json。雜湊以 LF 正規化。只做靜態檢查，未執行原線程式或實機。
