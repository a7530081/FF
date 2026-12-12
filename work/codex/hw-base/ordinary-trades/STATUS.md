# 蒼天一般交易與烏蘭的查詢

**MEASURED-static。** 67820 與 67933 的目標量都寫 1，但交材料分別要 5 個亞拉戈絕靈油、15 個神秘結晶。67870 有自己的調整與兌換選單，不能當成直接交件的兩站任務。基準 `0c2cde75d94e167ade812500e3dd057645554293` 的物品目錄另缺 84 個相關裝備。提案預設關閉，753 項離線檢查通過，沒有實際發獎。

| Quest | NPC、Level、區域 | 原生依據 | 隔離重播 |
|---|---|---|---|
| 67820  人造聖靈的聲音 | 阿爾達希爾 1016135，6084431，402 | 場景 2 先按接取職業檢查舊裝，NpcTradeFake 在 pc 470 或 482，成功後 pc 519 的 NpcTrade 才交 14899 × 5。場景 3 在 2408、2414、2449 有領獎、完成、取消分支 | 13 種接取職業各驗一次，舊裝與材料完整才產生背包副本，副本包含新裝與 518 金幣 |
| 67933 製造新生魂石 | 加工系統 1018340，6532860，402 | 場景 2 在 pc 42 交 16933 × 15。場景 3 在 943、949、1003 分別領獎、完成、取消。Quest 固定獎勵為 16932 新生魂石 × 1 | 以騎士試首次交件，缺一件、已有唯一獎勵、背包滿均拒絕 |
| 67870 重新調整人造聖靈 | 烏蘭 1017108，6323247，478 | 只有場景 0。pc 17 檢查裝備，54 比對第一層選項 2，133–147 讀取水晶砂 15841 前後量，168 開專用兌換介面。末尾回傳 1、0，沒有 QuestOffer、QuestAccepted、QuestReward、QuestCompleted | 4 組騎士主副手與 48 件其他主手可查詢。讀取 13 筆報價，不扣物品、不完成任務 |

## 證據與產出

- [inspect_tc.py](inspect_tc.py) 以 R10 的 `modules/quests/data/quest_script_bindings.jsonl.gz` 及 `quest_callback_contracts.jsonl.gz` 對照本機 TC 的腳本雜湊、回呼註冊、指令雜湊及分支。指令位置以函式內從 0 起算。表格欄位先比對 R10 的 `legacy/r6/catalog/schema` 與 TC EXH 型別及偏移，再讀 TC EXD。三份腳本路徑、雜湊、任務及物品對照見 [verified.json](verified.json)。
- 兩筆一般交易的 `IsQualified` pc 15–25、`GetTodoArgs` pc 13–20 及 `getNpcTradeItemInfo` pc 13–16 的數量一致。雖然前兩者讀取 NQ 或 HQ，兩種材料的 Item.CanBeHq 都為 false，拒絕合成的 HQ 欄位。未把 UI 的目標次數當材料數。
- 67820 的 Quest.ItemRewardType 6 與 Reward[0] 6 對應 QuestClassJobReward 第 6 列。13 個子列依 ClassJobCategory 查職業，再比對場景 2 的裝備檢查及 AnimaWeaponItem 第 3、4 列。騎士要 13223、13236 換 14870、14883，其餘職業各一件。機工士 31 是子列 11，暗黑騎士 32 是子列 10。不能直接拿子列順序當職業順序。
- 67870 的 IsAnimaEquipCheck 對照 AnimaWeaponItem 第 5–8 列。場景 0 pc 137 是 0 ≤ 持有數，零個也能進入查詢。兌換資料來自 AnimaWeapon5TradeItem 第 1–13 列，每列取得 2 個水晶砂，保留原始順序與分類。此處只提供價目。
- [items-extra.json](items-extra.json) 是缺失的 28 件收付裝備與 56 件查詢裝備，使用原生 Item、EquipSlotCategory 欄位建立。只在隔離目錄將 rows 合併到物品冊，再交給正式 ItemCatalog.Load。其餘 35 個物品已有資料。裝備隨機屬性、附加值及實際換裝效果未測。

## INFERRED，預設關閉

[ordinary.patch](ordinary.patch) 僅新增 `src/Reimagined.Runs/AnimaJournal.cs`，由 [AnimaRules.cs.txt](AnimaRules.cs.txt) 和原生資料產生。[guarded.json](guarded.json) 含 67820、67933 的候選定義，末步 unresolved。67870 不註冊任務。整合時須依 ID 取代舊候選並排除 67870，防止其他同 ID 的 report 路徑保留。原服務 `ClientQuests.cs` 第 541–548 行只檢查階段與收件者，`RunService.Quests.cs` 第 194–199 行遇到未登記的獎勵會跳過，均無法代替這次核銷。

由儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/hw-base/ordinary-trades/replay.py`。測具 [Check.cs](Check.cs) 只在私有副本套用修補檔。預置合成角色的前置紀錄和背包後經過 QuestRules.AcceptBlock、Accept。14 組交易都自然到 255，原候選均能直接取到回報許可，防護版均拒絕普通交談、HandOver 或 CompleteBlock。收據不全、角色不符、擺位不符、重複格、金幣上限、取消、重送等反例均拒絕。成功的操作僅回傳候選副本與新日誌，捨棄後可重試，沿用新日誌重送則拒絕。未呼叫發獎或改動真實背包。

## 給 Claude Code 的下一步與 OPEN

1. 首先核對原生接取資格及首次場景，確認接取操作、職業及當次互動來自宿主。現有 `ClientQuests.cs` 第 85–87 行的 ClassJobIds 缺 MCH、DRK、AST 等，`RunService.Quests.cs` 接取可能記成 0。測具明示傳入 TC 職業 ID，這項主程式缺口仍在。67820 的試算按接取職業，換職後能否回報待實機。
2. 先驗 67820 的裝備選擇回覆及材料交易順序，再驗 67933。NpcTradeFake 僅作選擇證據。只有宿主提供同一接取、仍有效的交易收據及領獎肯定回覆才試算扣除。需確認取消、物品格、背包範圍、SEQ_0 及場景選擇。未證明前勿啟用。
3. 在同一序列化交易內讀取最新狀態，提交背包、金幣、完成旗標與新日誌。候選背包已含獎勵，不可再發一次。日誌未持久化，跨程序重送、斷線恢復與貨物實際核銷仍 OPEN。
4. 三筆 Quest.IsRepeatable 均為 true。原本的 AcceptBlock 會拒絕已完成 ID，提案保留首次限制。67870 不開真正 UI，不處理能力值重配或兌換成交。三筆都沒有原版實機證據。
