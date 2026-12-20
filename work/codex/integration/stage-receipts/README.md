# 70057 戰果與回區核對

**目前的 [70057 實際主機](../archon-live-host/README.md)已接上戰果。** 模擬事件與真實伺服器戰鬥的差別見[新版驗收](../host-routes.md)。以下是先前的規則層測試。

**離線試驗通過，實機仍為 OPEN。** 既有試驗會接受一整批合成事件。新增的 `BattleStageReceipt` 先核對每筆事件的場次、角色和演員，再由 `SettleCastrum5060` 於推進任務的同一筆交易內重驗角色、任務與場次。預設關閉，沒有新增客戶端指令、一般任務登錄或副本登錄。原有的整批重播仍只適合作為測試工具。

## 2026-12-20 實際入口與合成驗證的界線

[離線主機驗證](../arr-continuation/finale-host/Program.cs)在進入合成戰果測試前，使用專案實際載入的 `instance-bindings.json` 和第 3 段入口 2002252／4301817。八個合成職業都得到相同結果。

| 檢查 | 結果 |
|---|---|
| `StationTrial.BattleCheck`、`BattleEnter` | `not-in-allow-list`，沒有建立場次或待送入場事件 |
| 前端要求直接勝利 | `instance-result-required` |
| 呼叫規則層直接勝利 | `phase-replay-required` |
| 重開合成進度 | 保留第 3 段，沒有支付報酬，物品與金幣不變 |

`FieldWorld.QuestBattle.cs` 有玩家生命、敵人死亡和一般勝負。現有正式流程未把 5060 的演員代次、導演切換、轉場確認與結尾存活串到 `Begin5060`。八職試驗後半才由測試供給這些事件。只要正式戰鬥尚未產生完整事件，便不可把合成結果計入可玩場次。

[官方 6.1 變更](https://na.finalfantasyxiv.com/lodestone/topics/detail/c73cd284013587066d8f9e697fab1db9f007372c)確認西風岬改為單人戰。[任務資料](https://ffxiv.consolegameswiki.com/wiki/Operation_Archon)列出四個增援，並與[另一份攻略](https://www.ginx.tv/en/beat-rhitahtyn-sas-arvina)同樣描述終段受束縛時仍須攻擊。兩份資料都不足以支持「連點按鍵解綁」為必要條件。這些敘述不能證明台服場次事件的識別碼、時序、演員或實際血量。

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
- `Replay` 重查存活、身分及當次試驗資格。成功只從第 3 段推到第 4 段，沒有獎勵。回區後才能向 1006578 選獎。測試含四路同時結算、放棄後重接相同階段、重讀合成資料後再次交任，獎勵只計一次。
- 僅限明確啟用的 `Begin5060`。伺服器在 `UpdateUntracked` 內把 `Ticket.Id` 記入該角色 70057 第 3 段的 `Trial5060Attempt`。每個新場次覆蓋前一場。放棄任務會移除該進度，重接至同一段也無法沿用舊場次。推進時清空欄位，預設值省略於 JSON，既有資料無須遷移。
- `CastrumPhaseRules.cs` 在 `Mutate` 內核對目前場次及資格。過期時回滾，不產生拒絕收據，也不增加存檔版本。查背包、查任務和同帳其他角色的試驗會更新整份存檔的版本，仍可結算原角色的有效場次。測試包含同一票四路並發登錄、舊場次遭取代後新場次失敗、兩個服務共用一份全新合成資料，以及 `AtomicChecks.Stale` 對過期交易的回滾檢查。
- 本次沒有把合成演員或戰果接進正式伺服器。實機仍須取得可信的演員、存活與導演訊號。

## 九份既有來源的離線整合

`QuestCatalog.LoadOfflineContinuation` 在記憶體中合併指定來源，交給 `RunService.AttachQuests`。正常的 `QuestCatalog.Load` 維持原清單。測試各自提供前置任務，沒有從 70057 連續走到 65899。測試開關只在隔離子程序中生效。主機和原版客戶端沒有啟用這些試驗。

| 任務 | 已通過的合成情境 | 實機缺口 |
| --- | --- | --- |
| 70057 | 66058 和 66236、66237、66238 任一；同一交易檢查角色和場次，過期不寫收據；戰果、返回、選獎 | 真實演員、場景 8 與轉場事件 |
| 66726 | 進入範圍、交談、護送失敗重試、互動、八人 CFC 66、返回 152 | 跟隨移動與存活訊號、現場通關來源 |
| 66897 | 八人 CFC 72、錯場與舊結果拒絕、單次交件 | 現場通關來源 |
| 69421 | 三次對話、範圍、八人 CFC 77、回區 | 真實導演訊號 |
| 66992 | QB89 兩波重播、選獎 | 戰鬥入口及出場順序 |
| 65611、65620 | CFC 27 四人及 CFC 79 八人，登錄、結算、回區、交件 | 真實導演訊號與回區場景 |
| 65624 | QB101、回報前置場景 11 接 12 | 演員與實際演出 |
| 65899 | 缺紀錄拒絕、重複紀錄無效、合成 59、60、61 歷史齊備才可接交 | 三個討伐戰的真實通關歷史 |

[官方前置公告](https://na.finalfantasyxiv.com/lodestone/topics/detail/3707bac4274c4afcf278b368a8212c93764795da)搭配本機 `quests/unlocks.json` 核對陸行鳥編號。66726 依據本機 `e27-gap-data-1/66726.json` 第 3、4 段日誌與[護送流程](https://www.thonky.com/final-fantasy-xiv/quests/you-have-selected-regicide)修正試驗中的擊殺分類。範圍使用 `range-triggers.json` 的 4500856。護送抵達、存活和副本導演結果由測試輸入，尚無正式遊戲端事件。

## 離線重跑

在專案根目錄執行下列命令。只使用現有工具、本機套件與本目錄下 `.scratch` 的全新合成角色。

```powershell
& work/original-client-study/venv/Scripts/python.exe -B work/codex/integration/stage-receipts/verify.py
```

這輪合併驗證建置無警告或錯誤，530 項檢查通過。這是條件檢查次數，沒有進行遊戲實測。

新增測試先重現兩個錯誤，再測修正。第一個是檢查場次的函式回呼時，同一執行緒可能再次送入中斷訊號，外層原本仍會結算。現在拒絕遞迴結算，檢查期間的中斷與例外會關閉該場。另一個是已登記場次的角色仍能使用舊式整批重播推進。現在在寫入進度的同一筆交易內阻擋，保持同一份已完成收據重送時的原結果，且變造的重送仍回報衝突。未登記的獨立批次測試仍可用。

## 日後一次實測

先由伺服器補足實際敵人生成與可信戰鬥事件。屆時保留同一場從場景 7、進入 1049、增援出現與清空、強化及束縛觸發、最後一擊、結尾存活、收到 5060 結果、回到 140 至交任的先後次序。

[Thonky 攻略](https://www.thonky.com/final-fantasy-xiv/quests/operation-archon)與[社群維基](https://ffxiv.consolegameswiki.com/wiki/Operation_Archon)均描述最後一段持續束縛，玩家承受灼傷並輸出至首領倒下。沒有查到需靠連按解除的依據。現有 `CastrumPhaseRules` 在 Bound 階段接受傷害，歸零後等待結束確認，無須另加按鍵條件。這項比對不證明台服的演出時序、回復比例與傷害數值。實機保留場景 8 時點與最後一擊後的存活確認。
