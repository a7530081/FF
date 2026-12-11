# 擊殺與交談同階段

28 個任務共 38 個階段、46 個交談目標。逐階段比對本地 Quest 監聽列與 E25d 定義，敵人的 BNpcBase／Level 組合及交談 ENpc 一致。46 個目標都有符合 actor 與 seq 的 IsAcceptEvent 分支，其中只有六個目標有數值門檻。66002 的三個目標共用 UI8AL 的門檻 3；66154 的三個目標分別讀 UI8BL、UI8AL、UI8BH，門檻皆為 1。這六個分支在條件成立時回傳 false。直接將門檻當成擊殺後准許對話會顛倒這些分支的傳回值；實際計數寫入者及其他分支仍需查證。

生成器 work/e25d/tools/build_playable_e25d.py 在同一步兼有 event enemy 與交談目標時留下 K2 gate。規則端 ClientQuests.cs 的 IsK1Step 要求沒有交談目標，KillStepDone 排除 event enemy。28 個任務都被生成器排除在 playable.json 之外。前端沒有足夠的本機證據決定何時傳遞「最後一隻擊殺後交談」的結果。維持 OPEN，保留現有閘門。本層交付可重跑的逐目標校核，不調整正式程式。

audit.py 接受一個已套前層的獨立副本路徑。它用本機原生 Quest 欄位先前保存的逐列紀錄 work/codex/lookups/08-kill-talk.json 對該副本逐一比對，並檢查每個任務仍有 K2 gate 且未進可玩清單。audit.json 的 placements 是 BNpcBase、Level 配對。此處的交談與擊殺同階段是解析結果；伺服器處理死亡所寫入的變數仍缺證據。

## 原生 Lua 的六個回傳分支

直接在唯讀素材包解析兩個 Lua 5.1 檔。資料來源為 data/story/scenes/{66002,66154}.json 的 source.raw 所指向的 nj4h96 檔。以 tools/story/luab_decode.py 的 parse、iter_protos 和 disassemble 解讀，兩者父函式 0.1 的 PC 6 建立 closure、PC 7 將其設為 IsAcceptEvent，該函式編號均為 0.1.1。下表 PC 從 0 起算。

| 任務／seq | 交談 ENpc | 計數讀取與閾值 | 閾值成立即返回 false 的 PC | 未達時讀取的 GetQuestBitFlag8 參數／最終 RETURN PC |
|---|---|---|---|---|
| 66002／2 | ACTOR2 1002641 | UI8AL ≥ 3 | 44–47 | 1／56 |
| 66002／2 | ACTOR3 1002642 | UI8AL ≥ 3 | 65–68 | 2／77 |
| 66002／2 | ACTOR4 1002643 | UI8AL ≥ 3 | 86–89 | 3／98 |
| 66154／1 | ACTOR1 1003942 | UI8BL ≥ 1 | 15–18 | 1／27 |
| 66154／1 | ACTOR2 1003943 | UI8AL ≥ 1 | 36–39 | 2／48 |
| 66154／1 | ACTOR3 1003944 | UI8BH ≥ 1 | 57–60 | 3／69 |

以 66002 首列為例：PC 44 的 LE 比較常數 3 與讀出的 UI8AL；達標即跳過 PC 45 的 JMP，經 LOADBOOL false、RETURN 結束。未達時跳至 PC 48，讀 bit 1，再用 EQ、JMP、兩個 LOADBOOL、RETURN 計算該 bit 是否等於 false。其餘五列具有相同控制流。因此只有「低於閾值、對應 bit 為 false」才接受該 NPC 事件。scenes JSON 在否決分支後直接列出 actor 對應的 true，遺漏了 bit 條件。兩個原始檔 SHA-256 依表中任務順序為 29212fdc6f3d941ded51ec1807f9eb3f2bc44426afeaa4b9dcd0f7f46cdb939e、8762b06a8c72cd33c3859b1b4e26971800450b36506c1a6889f8f0d66e7ecfce。

這兩個 IsAcceptEvent 只讀狀態。R10 的 modules/quest_dispatch/source/sapphire/src/scripts/quest/subquest/thanalan_east/SubWil110.cpp 第 113–125 行對兩種擊殺均直接 break，第 142–143 行用另組狀態做完成判定，第 185–186、200–201、215–216 行由場景回呼增加 CH／AH。這是另一版實作的線索；本地台服資料未證明伺服器在敵人死亡時應改哪個計數或 bit。暫不給予 K2 死亡進度。

重跑順序（兩步都只讀來源並輸出 JSON 到標準輸出）：

1. 以 Python -X utf8 -B 執行本層 native_branches.py。可用 --pack 指定 nj4h96 根目錄。結果應與 native-branches.json 完全相同。工具核對兩檔 SHA-256、IsAcceptEvent 的註冊與六個分支各 20 條指令的操作碼和運算元，不執行 Lua。
2. 以 Python -X utf8 -B 執行本層 audit.py，位置參數為已疊前置層的獨立副本。工具比對六組計數名稱、閾值與達標回傳，並將未達時的 bit 條件與指令位置寫入每個對應目標的 nativeBranch；nativeOpcodeBranches 應為 6。原有其他 40 個交談目標沒有此次原生指令覆核。
