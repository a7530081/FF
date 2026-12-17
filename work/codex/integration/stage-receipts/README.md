# 70057 戰果與回區核對

**離線試驗通過，實機仍為 OPEN。** 既有試驗會接受一整批合成事件。新增的 `BattleStageReceipt` 先核對每筆事件的場次、角色和演員，再交回原有的 `ReplayCastrum5060`。預設關閉，沒有新增客戶端指令、一般任務登錄或副本登錄。原有的整批重播仍只適合作為測試工具。

## 依據與衝突

| 檢查點 | 專案內可核對的依據 |
| --- | --- |
| 進場 | `data/story/scenes/70057.json` 的 `hooks.IsAcceptEvent.steps` 第 5、6 筆索引表示第 3 段點擊 EOBJECT0，UI8AL 達 1 會先拒絕。場景 7 顯示戰鬥確認。另由 `data/original-client/npcs/140.json` 的 `eobjs` 核對物件 2002252、擺放 4301817、任務 70057 第 3 段與座標。 |
| 衝突 | `data/original-client/quest-battles/5060.json` 第 34 至 55 行將第 2 段的 1006713 標為推測入口，第 73、77 行沒有有效擺位。此項未採用。 |
| 戰果 | 場景檔的 `hooks.IsAcceptDirectorResult.steps[0]` 接受第 3 段的 InstanceContent 5060。`data/original-client/duties/e27-2x-b/865.json` 第 4 至 27 行將未登錄的 CFC 865 對到區域 1049 與內容 5060。CFC、點擊、原始勝負值或場景 8 均無法單獨證明通關。 |
| 回區、交任 | 場景檔 `hooks.IsAcceptEvent.steps[9]` 對應第 4 段玩家回到 TERRITORYTYPE1 即 140。`work/codex/takeover3/arr-city-rules/70057-isolated.json` 第 323、352、417 至 447 行與 `src/Reimagined.Runs/RunService.Quests.cs` 的 `QuestRoomArrival`、`QuestComplete` 分開驗證。 |

## 伺服器可驗證的部分

- `src/Reimagined.Runs/BattleStageReceipt.cs` 的 `Begin5060` 要求試驗目錄、前置與等級、未完成的第 3 段、正確入口、六個不重複的合成演員，以及伺服器提供的存活與身分。每場只可啟用一次。相同演員編號但不同生成代次不能替代。
- `Observe` 從血量前後值推導階段與傷害，四個增援席位各需一次由正數歸零。轉場開始、轉場確認及結尾僅接受該場導演。沿用 `CastrumPhaseRules.cs` 的 100 單位與四個席位，這些是假設值。遺漏事件、衝突重送、提前結尾、死亡、放棄與逾時會使當次試驗失效。
- `Replay` 重查存活、身分及試驗版本。成功只從第 3 段推到第 4 段，沒有獎勵。回區後才能向 1006578 選獎。測試含四路同時結算、放棄後重接相同階段、重讀合成資料後再次交任，獎勵只計一次。
- 僅供獨立單寫入者試驗。此處採保守的全域版本檢查，期間有任何儲存交易都會使試驗失效。接入多人服務前須將角色的場次世代與任務推進放入同一交易，並從實際伺服器事件取得可信演員、存活與導演訊號。

## 離線重跑

在專案根目錄執行下列命令。只使用現有工具、本機套件與本目錄下 `.scratch` 的全新合成角色。

```powershell
& work/original-client-study/venv/Scripts/python.exe -B work/codex/integration/stage-receipts/verify.py
```

建置無警告或錯誤，275 項檢查通過。這是條件檢查次數，沒有進行遊戲實測。

## 日後一次實測

先由伺服器補足實際敵人生成與可信戰鬥事件。屆時保留同一場從場景 7、進入 1049、增援出現與清空、強化及束縛觸發、最後一擊、結尾存活、收到 5060 結果、回到 140 至交任的先後次序。記錄束縛時畫面是否要求額外輸入，以及場景 8 的播放時點。這些資訊仍不足以從本機資料推定。
