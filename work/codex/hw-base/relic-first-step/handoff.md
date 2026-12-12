# 67748 交接與驗收

**先驗證兩次對話各自如何結束，再測水晶交付。** 接取、對話、交易、獎勵四段必須分開驗收。這一包驗過正式接取與附帶條件的對話推進。交易與獎勵只做靜態查核和顯示測試。沒有任何實機結果。

## 重播與接入

以 `90b6ccb9d3a2fac592daf33924579672d00aa626` 的 Runs 與資料做私有副本。由儲存庫根目錄執行下列命令。需要現有離線 SDK、台服提取檔和 R10，無須安裝、啟動服務或遊戲。

```powershell
py -3 -B -X utf8 work/codex/hw-base/relic-first-step/verify.py
```

1. `verify.py` 引用 `optional-quests`、`optional-objectives` 與 `optional-talk-route` 的現有讀表方式，並核對 `expansion-handoff/class-reward-preview/preview.patch`。R10 只讀資料。重播會建立自己的暫存目錄，僅在副本內檢查並套用兩份補丁，使用已清空套件來源的設定。正式規則的測試角色由前一包的 `FixtureVeteran` 建立，僅預置職業、等級與既往 67205。67747 先透過正式介面接取，再假設已收到正確回報，尚無遊戲端選場證據。
2. 本包 `relic.patch` 只新增 `src/Reimagined.Runs/RelicFirstStep.cs` 與 `data/original-client/quests/proposals/relic-first-step.json`。不修改其他任務、既有目錄索引或開關。顯示補丁僅用於交叉檢驗。接入時沿用先前 67747 的定義，67748 同一 ID 只用本包這一版，避免另一版末步仍為 report 而直接領獎。未驗前不可把此檔加入可玩清單。正式規則可以直接接取測試冊內的任務，僅靠 JSON 的關閉欄無法保護直接呼叫。
3. `Fixture.cs` 和 `Check.cs` 只供重播。若接入，由 Claude Code 在伺服器既有序列化操作內取得角色、接取識別、當前職業、可信位置及場景結束狀態，再呼叫 `AfterConversation`。同一操作的重送應沿用原回覆。不可讓用戶端自行指定 Completed、Acceptance 或道具數量。日誌中的 AcceptJob 要和當前職業一致。
4. `CanShowTrade` 只評估交付預覽。`DisplayAfterTrade` 的輸入假設宿主已驗證本次兩格交易成功，函式只列出應顯示的物品，沒有驗交易、消耗、發獎或完成任務的權限。交易識別、扣物與取消尚無可靠方案，兩個入口都保持關閉。

## MEASURED-static

台服 Quest 67748 的前置為 67747、等級 60、職業類別 107。原生 `game_script/quest/022/JobRel101_02212.luab` 的 SHA-256 記在 `verified.json`。R10 `modules/quest_execution/data/quest_progress_execution.jsonl.gz` 第 2213 列和原生腳本雜湊、監聽列相符，但 steps 空白，官方推進未驗證。下表列出本機 Quest、Level、ENpcResident 與原生場景方法的交叉結果。PC 從零計。

| 階段 | 監聽目標與位置 | 原生方法 | 仍缺的連接 |
|---|---|---|---|
| 1 | 羅薇娜 1001304，區域 156，Level 4374262 | 場景 2 有 7 個 ROWENA 文字鍵，PC 87 無值返回 | 宿主如何判定完成並進入 2 |
| 2 | 辛冬妮 1016289，區域 156，Level 6111977 | 場景 3 有 19 個 SYNDONY 及 8 個 SYSTEM 文字鍵，PC 717 無值返回 | 宿主如何判定完成並進入 255。ToDo 6149002 的 Type 51、Object 0 是範圍標記，不可當 NPC |
| 255 | 阿爾達希爾 1016135，區域 402，Level 6084431 | 場景 4 PC 37–46 以一般物品欄交易，只有結果 1 才返回該值。場景 5 PC 838–845 呼叫 QuestReward，肯定時 QuestCompleted，否定時 PC 878 CancelNpcTrade | 4 至 5 的實際選場、扣物及回滾時點 |

`IsQualified` PC 5–44 僅在 SEQ_FINISH 且 ACTOR0 逐一查詢 RITEM0、RITEM1。每項 `GetNumOfItems` 參數為物品 ID、NUM_OF_ITEMS_FILTER_NQ_OR_HQ、false、true。任一低於 1 回傳 false 與 QUALIFICATION_ITEM，否則 true 與 0。提案將缺查詢、查詢方式不符或負數標為未知。職業一致另據任務日誌與場景 5 PC 8 的 GetQuestAcceptClassJob，並非 IsQualified 自己查核的條件。

`getNpcTradeItemInfo` PC 3–54 先略過 SEQ_0、SEQ_1、SEQ_2，之後才在終點建立兩格，各 1 個。QuestSystemDefine 找得到 SEQ_OFFER 0、SEQ_1 1、SEQ_2 2、SEQ_FINISH 255，未見 SEQ_0。重播只在合成的已知值條件下測正例，未知及 255 都拒絕預覽。日誌 `data/story/quests/quests/67748.json` 的 journal[3].rawHex 物品鍵可回對 Item 表。

| 交易格 | 需求 | 日誌中的交換素材，每種各 1 |
|---|---|---|
| 1 | 星極水晶 13575 | 流光火之水晶 13571、流光風之水晶 13570、流光雷之水晶 13573 |
| 2 | 靈極水晶 13576 | 流光冰之水晶 13569、流光土之水晶 13572、流光水之水晶 13574 |

Quest 的 ItemRewardType 6 指向 QuestClassJobReward 第 3 列。全部 42 種職業與 ClassJobCategory 107 比對，13 種符合，有 14 格。騎士子列 0 顯示高潔之劍・聖靈 13611 和聖女盾・聖靈 13624 各一。機工士 31 對子列 11，暗黑騎士 32 對子列 10，不能用職業順序猜。完整對應見 `verified.json` 的 rewardDisplay.slots。該表 RequiredItem 欄沒有兩顆水晶，交付依據來自原生交易方法。

## INFERRED 與隔離結果

同一合成騎士接取後確實得到 Seq 1、AcceptJob 19。兩段對話的完成由測試提供可信事件，沒有把原生無值返回解讀為數字 1。規則只在當次驗證通過時投影成 talk，呼叫正式 QuestRules.Talk 後依序到 2、255。一般 QuestTalk 無法跳過這兩步，錯誤事件 20 組均無推進，同操作重送不重複前進。另測 25 組水晶查詢及錯誤篩選，末步原有 QuestHandOver、QuestComplete 均拒絕，該任務新增金錢 0。42 種職業的顯示對照使用合成日誌，只有騎士實際走過上述接取流程。

## OPEN 實機驗收

- [ ] 同一角色、同一輪接取先驗 67747 回報與 67748 接取，記錄職業、階段、NPC、場景及結果。確認換職和離開後重進的行為。
- [ ] 核對兩段對話是否依次選場 2、3，以及跳過、取消和重送的結束語意。`IsTodoChecked` 前兩列讀 UI8AL，第三列為 false，不能只憑畫面勾選推進。
- [ ] 核對辛冬妮的實際交換入口、流光水晶來源、替代交換及 SEQ_0 的執行期值。缺任一顆、兩顆都有、交易取消和領獎取消都要對照前後物品數量。未取得憑據前不得利用一般手交直接結算。
- [ ] 核對同一輪場景 4→5、滿背包、重送及重連，只能扣一次、發一次。騎士要驗兩格。現有 `src/Reimagined.Runs/ClientQuests.cs` 的 QuestCatalog.ClassJobIds 未含 31–33，這三職的正式接取、重複任務與跨次識別也仍 OPEN。
