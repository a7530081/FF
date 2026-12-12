# 69189　兩次等待與兩份物品

基準 ca53628a。AttachDeskVisit、VisitDeskVisit 預設關閉。依 verified.json 順序在獨立副本執行 `py -3 -B -X utf8 work/codex/shb-base/desks-69189/verify.py`，再執行同目錄的 rollup.py。

MEASURED　432 項檢查含 336 次預期拒絕，4 次領獎含 0 次 HQ，0 次檔案操作重試。

- 兩次等待目標 2010147、2010148 分別位於 7952532、7952531。GetEventItems 在第 3、4 段查 2002676，到第 6 段、結算改查 2002677。
- 場景 9、44 各有 NpcTrade。getNpcTradeItemInfo 第 26、60 項對回 1027773、1030558，每次一件。拒絕錯物品、數量、交易場景與跨階段重送。
- 四種選配各三件、固定 25188 兩件，重開後確認實際數量與金額。

INFERRED / OPEN　第 1、3、6 段缺直接 IsAcceptEvent，要求主機派送確認。兩次等待配動作 13、12，場景 27 的 2063 配第二次等待。實際取得物品的時機、背包消耗、派送與過場仍待實機。
