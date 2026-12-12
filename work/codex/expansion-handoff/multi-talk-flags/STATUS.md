# 多人對話原生旗標與提示

**MEASURED-static** 17 個任務的 18 個獨立目標階段共有 56 人。IsAnnounce 的 56 個分支都檢查 GetQuestBitFlag8 和對應 UI8 計數。IsAcceptEvent 其中 40 個也做這項檢查，另外 16 個在對象匹配後直接回傳真。**先前計數重播沒有驗到這些位元條件**，應在那些提案前加入本次 [flags.patch](flags.patch) 的觀察檢查。只有使用它的路徑才受保護。

## 原生證據

- [逐人判斷](evidence.json) 記錄任務、階段、NPC、原生 ACTOR、ToDo、計數欄、位元索引與兩支回呼的 PC。PC 從零開始。本機 Quest 的 ConditionBool 在 56 個監聽槽均為真。原始腳本雜湊逐任務對回 R10 的 `modules/quests/data/quest_script_bindings.jsonl.gz`。靜態檢查 EQ、跳轉、LOADBOOL、RETURN 的完整分支，不依賴已省略位元的解碼摘要。
- 例如 67159 第 1 階段五人的 IsAnnounce 與 IsAcceptEvent 都在 PC 19、40、61、82、103 分別讀位元 1–5。各自的 UI8 計數須小於 1，且位元讀值為布林假。69987 另要 [IsQuestEffect](../../ew-base/effect-talk/STATUS.md) 回傳真。
- 67189、67198、67698、68087、68089 和 68816 共 16 個目標可在 IsAcceptEvent 直接回傳真。這些人有可能重談或看到另一場景，不能因此再記一次或補發物品。
- **INFERRED** R10 的 `modules/quests/data/route_steps.jsonl.gz` 第六位元組若按位元 1 對 128、2 對 64 的順序解讀，52 筆有值的記錄全吻合。68816 有兩名角色、69987 有兩名角色未填。這個對照不能代替已觀察到的位元或計數，未證實旗標在伺服器的實際位置及寫入時間。

## 套用與驗證

1. 只新增 `src/Reimagined.Runs/TalkPredicate.cs`，沒有註冊。宿主以同一角色、同一版進度在對話開始前取得角色、任務、階段、對象、計數與指定的旗標值。已知效果條件需提供對應的原生查詢結果。
2. Observe 在預設關閉或證據不符時回傳未知。First 僅在互動與提示同時允許、尚未記入且旗標明確為假時，通過這一項預檢。核對成功回傳、擺位及其他條件仍由各提案負責。不得在使用者點擊時先加進度。未確認的寫入保留 OPEN。
3. 重跑 `py -3 -B -X utf8 work/codex/expansion-handoff/multi-talk-flags/verify.py`。基準 aa81544。驗證器重查 [原生證據](audit.py)，再將預設關閉的提案套入獨立副本。720 組條件、角色及版本不符等合計 [3,001 項檢查](verified.json)。未讀存檔、未啟動遊戲、未驗實機。
