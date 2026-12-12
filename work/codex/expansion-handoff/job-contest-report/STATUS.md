# 70393 比試數量與回報

MEASURED　基準 259e2005。接在 job-herb-search/herbs.patch 後試套 [contest.patch](contest.patch)，依賴 job-drop-report 的回報檢查。兩個觀測入口預設關閉。根目錄依序執行 `py -3 -B work/codex/expansion-handoff/job-contest-report/verify.py` 及同目錄的 rollup.py。

- 第 4 段監聽列 28 指向區域 613 的怯懦的海盜眾 1049802。場景 41 的 GetNumOfItems 查 ITEM2 2003502。指令 57、66、68 與文字鍵尾碼對應，8 件以上為 113，6 至 7 件為 112，更少為 111。
- 第 4 段與 255 均以 UI8BL 記 ITEM2、UI8BH 記 ITEM3。getNpcTradeItemInfo 只在回報列出 ITEM3 2003501 一件，對象為區域 628 的煩惱的商人 1049803。場景 45 有 NpcTrade。[本機核對](verified.json)

INFERRED　要求宿主回報場景 41 成功、旗標變更、對話與數量相符，並另證 ITEM3 持有一件。ITEM2 餘額採宿主觀測，不自行扣除。保守限制為正數且餘額不超過原數量。進入 255 後保留待交付紀錄，即使重開也不能提前回報。交易成功才釋放回報限制。既有未帶紀錄的進度不變。

MEASURED　從第 4 段夾具以 5、6、7、8、9 件重播，175 項檢查含 120 次負例，測試餘額為合成值。原 240 個缺規則階段均有條件式提案。此統計不含另列的守門階段，未證明 153 件任務能自然串接。

OPEN　實際數量範圍、ITEM2 消耗與 ITEM3 取得時點、場景派發、獎勵金額及實機。
