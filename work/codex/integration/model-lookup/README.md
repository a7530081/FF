# 397、401 野外任務的數字模型核對

[查詢](../../../original-client-run/field_model_lookup.py)只補既有表缺少的列。呼叫 `FieldModelLookup().lookup(known, territory, base, name)`，同一個前端可重用一個查詢物件。傳入整份整數鍵的模型字典和三個整數。已有整數或字串鍵、未選取、未登錄、代號不符、來源缺失或雜湊改變時均回傳空字典。每次重新檢查選取與檔案資訊，快取內容只在檔案身分、長度、修改時間與建立時間都相同時重用。模型結果不寫回全域表。

## 證據與限制

以下模型數字取自 [enemy-bindings](../../../../data/story/msq/enemy-bindings.json) 的 `identityEvidence`，五種的 `scale` 都是 1。區域與名稱分開核對。查詢只用既有資料表，沒有執行時的外部依賴。

| 區域／任務 | Base／Name | ModelChara／類型 | 本機證據與限制 |
|---|---|---|---|
| 397／67121 | 4803／3471 | 841／3 | 第 12874 行。[67121](../../../../data/original-client/quests/e28-xdef-hw-1/67121.json) 第 367–390 行，名稱宏與監聽條件同為 3471。無固定 Level 列。[397](../../../../data/original-client/e27-xter-hw/spawns/397.json) 的 `397.ambient.3471.4803` 有 14 組 50 級觀測點，點號為合成編號。 |
| 397／67120 | 4376／3893 | 382／3 | 第 12517–12835 行。[67120](../../../../data/original-client/quests/e28-xdef-hw-1/67120.json) 第 657 行起，七筆 Level 5856610–5856616，名稱只靠任務文字宏。保留未登錄，無查詢結果。 |
| 401／67128 | 4380／3896 **推定** | 1101／2 | 第 13199 行。[67128](../../../../data/original-client/quests/e28-xdef-hw-1/67128.json) 第 626–639 行，Level 5857535。 |
| 401／67128 | 4381／3895 **推定** | 1101／2 | 第 13095 行。67128 第 527–540 行，Level 5857532。 |
| 401／67128 | 4382／3897 **推定** | 1101／2 | 第 13147、13251 行。67128 第 569–597 行，Level 5857533 與 5857536。 |

401 的三個本機 `names` 都空白。[任務攻略](https://www.thonky.com/final-fantasy-xiv/quests/meeting-the-neighbors)所述兩組遭遇，對上 2005409 附近的 4381、4382 與 2005410 附近的 4380、4382。2005411 位在兩組之間，沒有鄰近敵人列。比對[名稱編號表](https://finalfantasy.fandom.com/wiki/Final_Fantasy_XIV_enemies/Spoken)，兩組共通者為 3897。其餘各一筆由所在位置推定。三筆的台服繁中顯示名與實機對應仍待確認。401 常駐資料裡的「袞杜那臘義」「袞杜蘭臘義」「袞杜烏臘義」屬於其他編號，不能套用。

R10 的 `modules/enemies/data/enemy_dossiers.jsonl.gz` 第 4377、4381–4383、4804 行可重核模型編號，其中只有 4803 的歷史名稱和區域可對上。4380、4381、4382 的 NpcEquip 候選按序為 934、935、936。[401 的本機外觀表](../../../../data/original-client/npcs/401.json) 中 1014846、1014128、1015033 等列各有相符編號、同為 1101 且標示完整。每種來源的所有列都須同意武器與十格裝備，才回傳 `main`、`off`、`gear`。這可核對裝備數字，仍缺這三個戰鬥個體的實機可見性與可選取證據。

4803 的 R10 動作、目標觀測都是零筆。397 觀測點的被動模式、遊走半徑 6 公尺及重生 60 秒是估計值。該表無從確認警戒視野、技能或施法範圍。查詢不處理這些行為。

## 啟用與隔離測試

必須由 `expansion_quests.ids()` 選中已登錄的任務，`OF_EXPANSION_QUEST_TRIAL` 明列該 ID，且 `OF_SCENES_NEW`、`OF_E27_EXPANSION_NPCS`、`OF_QUEST_VARS` 皆為 `1`。另外遵守 [expansion_fields](../../../original-client-run/expansion_fields.py) 的條件。

- 67121 需要 `OF_HW_SUPPLY_397`、`OF_QUEST_ITEM_RECEIPTS`、`OF_QUEST_ALLOW_HANDOVER` 皆為 `1`，`OF_QUEST_VARS_SEED` 不能是 `off`。
- 67128 需要 `OF_HW_PATROL_401`、`OF_QUEST_EOBJ`、`OF_QUEST_EOBJ_SPAWN`、`OF_QUEST_EVENT_ENEMIES` 皆為 `1`，`OF_QUEST_VARS_COMPLETE` 不能是 `first`。
- 67120 只有保留測試。單開 `OF_HW_PATROL_397` 不會登錄任務。

從專案根目錄執行[隔離測試](../../../original-client-run/test_field_model_lookup.py)。

```powershell
& work/original-client-study/venv/Scripts/python.exe -I -S -B -X utf8 work/original-client-run/test_field_model_lookup.py
```

9 項通過。測試只提供隔離的開關設定，67121、67128 使用專案實際登錄清單、選取條件與本機資料。67120 只在專用測試中模擬登錄。未啟動遊戲或服務。實機只需在正常任務流程確認 397 深瞳與 401 的兩組敵人能看見、選取，並記錄各組名稱和武器是否相符。
