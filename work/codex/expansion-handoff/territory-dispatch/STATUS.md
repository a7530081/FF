# 返區證據的服務檢查

**合成重播通過，未接線、未實機。** 68089 的兩次返區各有 20 種錯誤或缺漏的觀察，服務共拒絕 40 次，進度均保持原階段。有完整合成證據時可交件，重開後接取 68498，淨增 7,500 Gil，621 風脈由 0／9 到 1／9，未開放飛行。

## 套用與重現

1. 以 3edcf86 為基準執行 `py -3 -B -X utf8 work/codex/expansion-handoff/territory-dispatch/replay.py`。從 [verified.json](verified.json) 的順序在獨立副本驗 18 份修補，保留前版的四人與八人規則、服務關閉重開與單次發獎測試。
2. 在[前 15 份](../../sb-base/68089-replay/STATUS.md)之後，加上 [Python 對照](../territory-branches/branches.patch)、[C# 查詢](dispatch.patch)、[TwoDutyRoute 補強](require-dispatch.patch)。最後一份補上先前缺的玩家事件來源檢查。宿主勿單獨啟用舊版橋接。
3. **MEASURED-static** [前一層](../territory-branches/STATUS.md)的 154 個條件加入 TerritoryDispatch，另 5 個不進表。159 個位置各 19 種輸入，Python 與 C# 以相同的角色和派送前提比對 3,021 次。合計 6,379 次斷言，含規則層 124 個反例與前述服務拒絕測試。
4. 宿主須確認當次角色、任務、階段、接取識別、來源、監聽列、真實派送及 SEQ_0。回傳未知或假時禁止推進。即使為真也只表示條件符合。僅 68089 的第 2、4 階段有額外服務提案。不得直接信任連線輸入。

**OPEN** 派送與常數實值、旗標寫入、兩場副本實際勝利與移動、過場、真實領獎。合成證據的 SEQ_0 用 0 只為測試未命中較早分支的路徑。下一步按五版核對可共用的「勝利後返區」對應，排除空階段與未證明的副本宣告。
