# 05 七筆冒險者入門的目標與交付資料

基準 d86be35。三城大水晶 ID 均有任務專屬的靜態證據。各目標的進度獨立，七個任務都含商人交付事件物品的客戶端場景。從本機資料可判斷「已有任一共鳴，加上找任一 NPC 講一次話」會提早結束這一步。

| 任務 | 大水晶 ID／進度 | 行會 NPC／進度 | 商人 NPC／進度 | 商人收的 ITEM0 |
|---|---|---|---|---:|
| 65621 | 2／UI8AL | 1000251／UI8BH | 1000768／UI8BL | 2000074 |
| 65659 | 2／UI8AL | 1000197／UI8BH | 1000768／UI8BL | 2000119 |
| 65660 | 2／UI8AL | 1000323／UI8BH | 1000768／UI8BL | 2000120 |
| 65644 | 8／UI8BL | 1000926／UI8AL | 1001217／UI8BH | 2000104 |
| 66104 | 9／UI8BL | 1002277／UI8AL | 1003908／UI8BH | 2000386 |
| 66105 | 9／UI8BL | 1001286／UI8AL | 1003908／UI8BH | 2000387 |
| 66106 | 9／UI8BL | 1002279／UI8AL | 1003908／UI8BH | 2000388 |

## 核對位置（MEASURED-static）

- 旅行表的城市對照在 `data/original-client/travel/aetherytes.json:289`（格里達尼亞新街 2）、同檔 913（利姆薩下層甲板 8）與 1017（烏爾達哈現世回廊 9）。任務表能把這些 ID 進一步連到第一個 ToDo。
- 格里達尼亞三筆的 `data/story/msq/quests/{65621,65659,65660}.json:233` 列 Aetheryte 目標，361 列 seq1 listener 與 todoIndex 0，561 起列 ACTOR1=2 和三個 SEQ_1_ACTOR 明文場景號。水晶、行會、商人依次對應場景 1、2、3。585 起列商人交付成功 100、拒絕 99。
- 利姆薩的 `data/story/msq/quests/65644.json:154` 與 487 列 AETHERYTE0=8；223 列目標，344 列 seq1 listener。烏爾達哈三筆的 `data/story/msq/quests/{66104,66105,66106}.json:224` 與 673 列 AETHERYTE0=9；291 列目標，437 列 seq1 listener。
- 七筆的 `data/story/scenes/<任務ID>.json:1` 都是單行 JSON。依鍵查 `defines`、`hooks.IsAcceptEvent.steps`、`hooks.IsAnnounce.steps`、`hooks.GetTodoArgs.steps`。IsAcceptEvent 在 seq1 對每個目標分別測表列 UI8 值是否已達 1，GetTodoArgs 讀對應計數。利姆薩的 ToDo 順序為水晶、商人、行會；另外六筆為水晶、行會、商人。
- 格里達尼亞三筆的 `scenes[scene=3].steps[method=NpcTrade]` 直接帶 ITEM0、數量 1 與事件物品模式。利姆薩與烏爾達哈的場景 4 含 SetNpcTradeItem、NpcTrade，`hooks.GetNpcTradeItemInfo` 以 seq1 及指定商人決定 ITEM0、數量 1。生成後的 playable 步驟對商人交付與場景歸屬有缺漏，例如 66104 的場景 2 對話是奈奈巴露解釋水晶，生成資料卻配給行會 NPC。逐筆重新綁定才可採用。
- 前端 `work/original-client-run/event_flow.py:348` 跳過 seq 非零且無完成標記的互動，953 的普通對話分支也不接受共鳴步驟；規則端 `src/Reimagined.Runs/ClientQuests.cs:454` 只檢查共鳴集合非空，458 只要求一名 NPC。469 附近的 HandOver 限定 deliver-item/report，尚不能記錄這七筆 seq1 的商人進度。

## 待驗

先完成或接任務前已有共鳴時，任務進度的補記時點待驗。UI8 讀值與各 ToDo 能由本機腳本核對；原版伺服器寫入這些值的時序、交付互動成功／取消後的主機回報，以及三項完成後 seq255 的實際切換時點仍待同場驗證。這次沒有執行遊戲。

