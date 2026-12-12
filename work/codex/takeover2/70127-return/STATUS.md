# 70127 結果及區域事件

MEASURED　原始腳本的場景 2 PC29–34 詢問 QUESTBATTLE0。IsAcceptDirectorResult PC6、11、14 核對第 1 段、InstanceContent 及 5063。CFC 885 對區域 1068。取消不應推進。

MEASURED　IsAcceptEvent PC59–84 在第 2 段按槽 6 的 5020000 篩選。玩家分支先確認當前區域 155，再查 GetQuestBitFlag8 第 1 位為 false。場景 JSON 中的簡化條件漏了最後一項。非玩家分支直接回傳真，不能當成已抵達或領獎的證據。PC 為解碼後零起算。

OPEN　誰派送場景 2、實際返回位置、旗標寫入時點、後續場景均未確認。本資料不推進任務。

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/takeover2/70127-return/verify.py`。用 --emit 重產提案與 verified.json。雜湊以 LF 正規化。只做靜態檢查，未執行原線程式或實機。
