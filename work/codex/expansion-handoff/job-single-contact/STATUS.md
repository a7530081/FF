# 單一交談對象的職業階段

MEASURED　基準 5a41b400。由 221 個缺規則階段選出 122 個單 NPC 階段。53 站的目標是對話、談話、報告或會合。逐站確認對象、監聽槽、唯一 Level、區域與定義吻合，兩個回呼均要求 UI8AL 未達 1 且旗標 1 未設。verified.json 的 identity 依序為任務、階段、槽、NPC、區域與位置，pc 為受理和提示的階段比較位置。

獨立副本套用 job-quests/job-quests.patch、job-interviews/contacts.patch、本目錄 single.patch。從根目錄依次用 py -3 -B 執行本目錄 verify.py、rollup.py。1,325 項檢查，包含 848 組欄位錯誤。逐站設定合成起點，普通 QuestTalk 不推進，可信回執前進一段，重開後重送不再前進。不發獎。累計差異表對照原 948 站，原缺規則 240 站中 19 + 53 站已有條件式提案，尚餘 168 站。

INFERRED　ObserveJobContact 預設停用。宿主必須自行查回同角色當次接取與操作的完整觀察。Completed 是本次互動成功，Pending 涵蓋尚待處理的戰鬥或其他條件。回呼可受理不代表互動成功。

OPEN　其餘 69 個單 NPC 階段含 27 個其他效果、17 個缺階段比較、12 個有其他監聽事件、11 個不同條件及 2 個缺定義位置。依首個不符項分類，詳見 gaps。未接入主程式，未驗實機。
