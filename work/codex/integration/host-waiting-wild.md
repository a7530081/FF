# 野外擊殺、交件與等待

封裝 `v2-5f9f1f451bc8677f` 已通過 1,536 項主機自測及 117 項服務驗收。5 筆全數由隔離角色在伺服器取得獎勵並拒絕重領。共 29 次操作、190 次拒絕檢查、0 異常。只測變動的 5 筆，沿用其餘 718 筆的歷史結果，主機載入一次，用時 27.175 秒。723 筆中預設通過數從 327 變成 332。另 5 筆舊版潛水證據獨立列示。

| 任務 | 已核對的行為 | 操作 | 拒絕檢查 | 同角色接取下一筆 |
| --- | --- | ---: | ---: | --- |
| 68019 寄宿萬物之神明 | 在 613 區確認擊殺，登記一件物品，場景 16、17 交件 | 5 | 29 | 潛水教學另驗 |
| 68037 白月節 | 在 622 區取得兩件，先交件再對話，最後一場影片結算 | 4 | 27 | 68038 |
| 69960 被定義的生命 | 兩個不同物件各一次，對話後用 961 區落點 9055194 | 7 | 37 | 69961 |
| 70434 森林獵人——靈豹之民 | 接取場 2 只發生一次，場 3 影片落到 10307193，四個目標及一次等待 | 8 | 71 | 70435 |
| 70836 遙遠的記憶 | 等待、兩段對話、領獎後落到 11546335，不假設兩扇門自動通行 | 5 | 26 | 領獎後有移動，未共用下一筆驗證 |

遊戲行為另對照 [68019](https://www.thonky.com/final-fantasy-xiv/quests/of-kojin-and-kami)、[68037](https://www.thonky.com/final-fantasy-xiv/quests/a-season-for-war)、[70434](https://www.thonky.com/final-fantasy-xiv/quests/village-of-the-hunt) 及 [70836](https://www.thonky.com/final-fantasy-xiv/quests/memories-of-a-bygone-age)。具體場景、物品、生成點與移動落點只採本機資料。擊殺給予任務物品沿用現有規則，未確認原版掉率。

## 可重跑驗證

參考 [差異驗證](msq-delta/README.md)。用實際伺服器規則與測試角色，在每站附近定位後走入範圍。測試模擬場景回覆，沒有啟動原版遊戲。場景前端另有 26 次局部互動重播。

```powershell
pwsh -NoProfile -NonInteractive -File work/codex/integration/msq-delta/check.ps1 -Stage v2-c98voh5s -Mode Delta -Prior msq-host-fc73e63d3a964a4685b54d4fa903f25b -WithHandoffs
```

本機收據存於 `work/e27/suite/results/msq-host-5a6f0c9bb53c449bb64cbcb6644d5f8b` 的 delta.json、handoff.json 和 baseline.json。建置前另核對索引、伺服器、前端與版本核對程式的摘要，避免索引不同步仍進行完整建置。

## 留待一次實機確認

- 69960 的首個已完成物件是否正確改變外觀。
- 70434 在接取後播放影片，移動後顯示正確進度且不重複接取。
- 70836 兩道門的手動通行及四個選項的畫面。只在需要核對原版呈現時安排。
