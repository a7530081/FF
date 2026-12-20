# 跨版本主線的隔離主機驗收

驗收使用專案內建的 .NET SDK、本機套件、`chapters-batch` 與 `systems`。每次執行都在 `work/e27/suite/results/msq-host-<GUID>` 建立獨立目錄。沒有既有存檔、連線、接聽埠、遊戲或前端視窗。指定 `-Stage` 時，比對封裝清單、載入時和結束時的五個正式 DLL。指定 `-Source` 時，建置輸出也在該目錄。

## 執行

在專案根目錄用 PowerShell 7 執行，將第一行換成要驗收的封裝目錄名稱。

```powershell
$stage = 'v2-hds_3smu'
$check = 'work/codex/integration/msq-host/check.ps1'
& $check -Stage $stage -Mode Smoke
```

先從六個版本各選一筆路徑完整的任務。確認成功後，把第一個指令輸出的結果目錄名稱填入下方。指令只測剩下的項目。合併前會核對封裝版本、五個 DLL、設定、索引、任務集合和已通過的冒煙測試。

```powershell
& $check -Stage $stage -Mode Remaining -Workers 2 -IncludeSmoke 'msq-host-<GUID>'
```

個別修正只需指定受影響的 ID。全批重大變更可改用 `-Mode All`。僅檢查能否編譯時使用 `-CompileOnly`。

```powershell
& $check -Source -Mode Selected -Ids '65899,67199,69307'
& $check -Stage $stage -Mode Terrain -Ids '68023'
```

`Terrain` 單獨計算接取站點到碰撞面的最近距離並列出共用該點的階段，輸出 `terrain.json`，不進行任務操作。

## 判讀

- `summary.json` 的 `registered` 要求真實主機載入的任務具有批次標記，且等級、前置、任務階段一致。`offerMapServed` 另查主機是否掛載入口地圖。
- 每筆以全新 THM 角色和起始武器進場，只補指定等級、歷史通關與合法前置。測試角色沒有預設該任務已完成，並獨立驗證欠前置、超出範圍、錯誤實例、取消、遺漏過場及重送。特殊條件的反例每次只缺一項。
- 正向操作走 `Bridge.Load` 及 `Bridge.Handle` 的 `quest-op`。角色透過主機的移動函式輔助定位，落地用正式碰撞資料檢查。`accepted` 必須有成功回覆及下一階段的實際角色紀錄。`progress` 逐步記載已核對的操作、落腳、場景與下一階段。
- `paid` 要求結案旗標、角色已完成清單、領獎紀錄、經驗、金幣與物品數量和品質均吻合。有自選獎勵時選第一項。`claimReplayRejected` 要求以新識別碼重送仍拒領，且角色狀態未變。
- `open` 保留第一個不能前進的序號、地圖和原因。對話、劇情回傳由測試建構，沒有驗收客戶端顯示、NPC 可點擊性、實際行走路線、劇情播放或整條任務鏈連續推進。專屬護送 66726 不由此批通用入口代管。未支援的步驟不提前完成。
