# 蒼天其餘具名任務交接

台服原生 Quest 有 820 個具名蒼天任務，ID 集合與 hw-base/quest-status.json 一致。**既有定義覆蓋 199 個，本次新增 621 個未註冊定義。** 正式載入器已在離線副本整冊讀取這 621 個。合併既有六版 1,258 個任務及十二條新職鏈 153 個任務後，2,032 個 ID 均唯一且可載入。621 個新任務在正式 Reachable 判斷全部仍為 false，可玩性與實機通關維持 OPEN。

| 原盤點分組 | 原生具名 | 已有定義 | 本次新增 |
|---|---:|---:|---:|
| 主線 | 138 | 138 | 0 |
| 職業 | 166 | 58 | 108 |
| 其他 | 516 | 3 | 513 |
| 合計 | 820 | 199 | 621 |

**逐任務核對。** project.py 讀取本機原生 Quest 頁與既有 story 投影，核對名稱、腳本識別、前置任務與 all／any、職業與等級、鎖定任務、軍團條件、接取條件、接取與回報對象。621 個新增任務中 619 個使用 all、2 個使用 any。逐列核對 64 個監聽槽、24 個 ToDo 槽的階段、目標數、Level 列及屬於該階段的監聽物件。接取和回報的 NPC 依既有蒼天定義生成器投影；以物件或其他型態作為端點時保留原生種類、識別及 OPEN。例如 69208 的接取與 67015 的回報均未改填為 NPC。

**過早推進防護。** project.py 第 127 行將各中間階段保留為 unresolved，只有可辨識的接取或回報 NPC 端點才改寫類型。共 1,657 個中間階段、13 個非 NPC 端點、619 個接取與 610 個回報標記。在單冊與跨包兩種正式 QuestRules.Talk 重播中，共 3,314 次普通交談全數遭拒，階段及完成清單不變。正式 Interact 的類型白名單也排除 unresolved（src/Reimagined.Runs/ClientQuests.cs 第 330 行起，靜態核對）。第 137 行的 enabled=false、clientEvidenceComplete=false、未支援能力標記，配合未註冊目錄維持停用。仍缺場景選擇、實際互動條件、戰鬥結果、交付與任務推進的逐場證據。

**獎勵。** 核對 Gil、ExpFactor、固定及選擇槽編號與數量、原生品質位、染色、系統與動作獎勵、額外貨幣、軍團與副本解鎖編號。直接物品另逐件比對 Item 的名稱。583 個任務使用直接獎勵類型 1；另有 8 個類型 6、30 個類型 7。這 38 個的固定連結與數量保留在 nativeRewardSlots，條件物品解析維持 OPEN，正式物品清單僅納入可證的直接物品。原生品質位及染色不會進入只有 ID、數量的正式 QuestRewardItemDef。未發獎、未讀存檔。

**重播與產出。** 從專案根目錄執行 `py -3 -B -X utf8 work/codex/hw-base/optional-quests/verify.py`。需要未註冊 JSON 時，加上 `--export work/codex/hw-base/optional-quests/optional.json`，指定名稱必須尚未存在。inventory.json 列出 199 個排除 ID 與已有來源，以及每個新增 ID 的分組、階段數及 OPEN 原因。verified.json 記錄固定基準、重播結果與完整輸出 SHA-256。Git 提案僅收錄生成工具、索引及驗證紀錄；重播使用本機原生資料與 .NET SDK，NuGet 來源清單為空，無需 AWS 或網路。
