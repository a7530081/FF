結論：基準的允許範圍已逐支執行；未讀真實存檔，未把缺fixture或跳過項目算通過。

起點 main `2311627`（來源程式仍同 d48e4a4／16f0fd6），原先缺的work fixture以只讀來源複製到副本。baseline-results.json是第一次結果；baseline-ready-results.json修正tmp參數並補fixture；baseline-supplement-results.json補最後兩支測試。報告矩陣的基準採最後可核對結果。

第一次誤納test_zone_c：它間接啟動本機測試ZoneServer；記錄確認「PASS all stage-C listening sockets released」。後續明確排除。未啟動遊戲。check_duty_data第一次嘗試缺副本state schema，後續依規則跳過；沒有讀取主資料夾state。

JobEngine的真實存檔migration分支因副本沒有存檔而略過；exit0不代表真實存檔相容性。Quests / Items / Travel / Duty / Store只用新建的scratch測試存檔。

未跑／範圍界線：

- test_bridge：啟動規則主機／監聽。
- test_charamake：啟動規則主機／監聽。
- test_e3：含程序記憶體／Win32測試，避免觸及實機。
- test_lobby_b：大廳監聽。
- test_zone_c：含間接啟動ZoneServer監聽；基準誤納一次，後續排除。
- check_duty_data.py：需要state/test-work/story-schemas；基準確認缺檔，後續不跑。
- Combat：TerritoryChecks.cs:86 讀state碰撞。
- Runs：PersistenceChecks.cs:278 讀真實存檔；套件無選擇器。
- Geometry：讀state碰撞與gate-input。
- Server：HTTP/WebSocket監聽且讀state。
- OriginalFront-self-test：依使用者較嚴格規則，不跑監聽主機。
- test_store_host：HTTP監聽；本機未追蹤、副本無檔。
- test_store_overlay：HTTP與桌面Edge視窗並寫主線profile；本機未追蹤、副本無檔。

主資料夾另有兩支未追蹤測試store_host與store_overlay；已唯讀核對會啟動HTTP／桌面視窗與寫主線profile，因此未複製或執行。完整檔名集合見suite-inventory.json。逐支結果見 [matrix.md](matrix.md)，原始 *.local.log 留本機不上傳。
