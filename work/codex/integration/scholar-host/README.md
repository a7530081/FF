# 學者轉職與技能授權

這個測試在同一程序呼叫正式 `Bridge.Load`、`Handle` 與 `Drain`。角色都由測試新建，啟動時沒有任何玩家存檔。保留核對戰場技能、轉職、更換裝備與重新讀取的結果。未啟動遊戲、服務或連線。

## 哪一步有問題

學者 30 級的[鼓舞激勵之策 185](../../../../data/jobs/generated/sch/actions.json#L2631)要求完成 66633。35 級的[士氣高揚之策 186](../../../../data/jobs/generated/sch/actions.json#L3038)另外要求 66634。前者在[本機技能表](../../../../data/jobs/curated/sch.kit.json#L7)為 `sch.adloquium`，屬於[戰術技能](../../../../data/jobs/curated/sch.json#L109)。

原設定列出 185 的技能資料與可用職業，卻漏掉[學者應持有的技能](../../../../data/jobs/arcanist-starter.json#L96)。[正式技能發放](../../../../src/Reimagined.Runs/RunService.cs#L491)分開處理一般動作和[指定技能](../../../../src/Reimagined.Runs/RunService.cs#L1111)。因此有資格的學者可以穿上水晶，但進入野外後沒有 185。修正只在 `SCH.requiredRoleAbilityIds` 補上 `sch.adloquium`。沿用既有等級、任務和裝備限制，未改動技能威力、觸發方式或隨機池。

## 2026-12-20 同一套主機的前後對照

採用 `v2-hn1a59ea` 中的 `v2-6b12dbec55250cb5`。下表只替換專案的學者資料，使用同一份測試與五個已核對的主機 DLL。各行各自新建角色，沒有讀回前一行的測試存檔。

| 外部資料與設定 | 在 `work/e27/suite/results/` 下的識別碼 | 結果 |
|---|---|---|
| 原設定 `b76fcfc3` | `scholar-host-8d8b95cdea1e463aa45abe2a780441a2` | 66633 已付獎，學者等級 30，技能符合資格，但 185 未出現在 137 的戰場清單 |
| 更新後 `ecbe7849`，僅轉職開關 | `scholar-host-371a6af9c15c40a2a382ff6c3dd9d01e` | 494 項通過 |
| 更新後 `ecbe7849`，正式 `systems` | `scholar-host-248446c5ff7f495aaa45bc2b301c5cfa` | 495 項通過，含共用選單實際開啟兩個所需開關 |

另以 `-Source -Systems` 直接建置正式來源，輸出 `scholar-host-51354f758c6d4c40b7449a3abf5e8dfc`。建置零警告、零錯誤，494 項通過。相較 `-Stage -Systems` 少一項封裝版本識別。三組成功驗收的 47 筆事件、角色結果與 5 個任務和技能檔案的雜湊完全相同。

30 級的角色領到的主機經驗為 547，35 級對照為 428。所有成功組均驗證只領一顆 4550，且換職及重登都未重複發獎。各組為相同流程的不同配置，通過項數不相加。主機 DLL 與專案資料的這組交叉驗證不代表先前部署的版本已經更新。

## 2026-12-20 第二批封裝複驗

建置目錄 `v2-d0sw5_99`，發行版本 `v2-03f1496dca856630`。封裝清單的 7 個檔案雜湊均相符，主機自測 1536/1536。兩次驗收分別從全新角色開始，實際載入的 5 個 DLL 均符合該版清單，兩次皆關閉任務授技豁免。

| 模式 | 在 `work/e27/suite/results/` 下的識別碼 | 結果 |
|---|---|---|
| `-Stage v2-d0sw5_99` | `scholar-host-c31110928ebf4c828be528e6d0093da3` | 494 項通過 |
| `-Stage v2-d0sw5_99 -Systems` | `scholar-host-81ff97f70fed4469a9a65f24a7ccb7d8` | 495 項通過 |

每組的 47 筆事件（含 14 次正確拒絕操作）、兩名領獎角色的結果與 5 個外部資料檔雜湊，都和第一批更新學者資料後相同。此結果涵蓋主機規則。下方列出的戰鬥 83 和客戶端畫面仍待驗證。

## 可驗證的範圍

- `OF_SOUL_CRYSTALS=1`、`OF_CLASS_CHANGE=1`、`OF_QUEST_LOCK_INTERIM=0`。主機檢查確實關閉未開放任務的授技豁免。
- 兩名巴術士分別為 30 與 35 級，測試準備只設定等級及 65997、66049 完成旗標。沿用現有任務表與場景編號，透過測試定位到 129、128、137 的對應互動點。由主機接取、處理三次對話並交件。錯誤對象、提早回報、重送與重開後再次回報都不能領獎。
- 任務獎勵為一顆 4550，未裝備時仍是巴術士。以 `inv-op` 手動裝到第 13 格後，核對 `class-change`、`zone`、`stats` 與背包，進入 137 再回 128。重開主機再次進入 137 仍為學者，戰場技能有 185。沒有完成 66634 的 35 級學者也沒有 186。卸下水晶後立刻恢復巴術士技能，重開後保持。兩職共用巴術士等級，召喚士保持未解鎖。
- 七個獨立反例涵蓋缺職業前置、缺主線、等級不足、職業不符、只有實物、實物加未付獎的完成旗標，以及未滿 30 級加未付獎旗標。後三例故意在測試準備階段給一顆 4550，皆不能轉職或取得 185。
- 另以 35 級已合格角色啟動舊模式的 `sch.foundation`，確認原來的 `sch.ruin` 與 `sch.physick` 不變。185 仍屬戰術技能，不占主動或被動格，也未加入隨機池。

## 仍待驗證

本次以正式主機的規則訊息和輔助定位測試授獎與轉職。任務來源雖有三個對話步驟，[第 1 段場景 3](../../../../data/original-client/quest-battles/83.json#L42)另指向戰鬥 83。[表中結果階段](../../../../data/original-client/quest-battles/83.json#L55)尚未確認，前端[逐任務判定](../../../original-client-run/event_flow.py#L673)仍要求可用的戰鬥入口。未驗證玩家能自然走完該戰、實際快捷列、客戶端提示或技能演出。測試不會把場景回傳充當擊殺，也沒有將這段列為完整通關。

## 重跑

在專案根目錄用 PowerShell 7 選一種方式。第二行需要指定實際待驗的建置目錄名。

```powershell
& work/codex/integration/scholar-host/check.ps1 -Source
& work/codex/integration/scholar-host/check.ps1 -Stage $Stage -Systems
```

加上 `-Systems` 會在驗收程序內呼叫與正式入口相同的 `LocalServiceProfile.Apply`。不加時僅開啟轉職所需的兩個設定。兩者都關閉授技豁免。

腳本使用本機 .NET 與離線套件來源。每輪只在 `work/e27/suite/results/scholar-host-<GUID>` 建立獨立輸出，包含 `build.log`、`check.log`，全部通過才寫入 `summary.json`。使用 `-Stage` 時會核對封裝的五個 DLL 及測試實際使用的副本。技能表為專案外部輸入，因此還需由整合發行流程核對版本。
