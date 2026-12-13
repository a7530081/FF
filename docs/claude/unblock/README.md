# 卡住點整理（2026-12-13，對照主線 710c55cb）

這個資料夾是給接手整棵樹的工具（現在是 Codex）核對用的。內容全部是在儲存庫上靜態讀出來的，沒有建置 .NET、沒有啟動遊戲或伺服器。每一條都附檔案位置或指令，請逐條對照你電腦上的實際檔案和第三場實機的原始紀錄檔，不符的地方以實際檔案為準，並把不符之處寫回交接文件。

標籤沿用專案規則：MEASURED-live、MEASURED-static、INFERRED、OPEN。本資料夾裡我自己的推論一律是 INFERRED。

## 先講清楚哪些不是新發現

- `work/e28/plan.md` 和 `work/e28/capabilities.json`（12 月 12 日）已經寫明：場景物件、任務怪、表情、多人交付是「partial」，程式在、實機量過，只對試玩名單放行。
- `docs/claude/handover-2026-12-13.md` 已經寫明雙端能力清單是 7 項，任務戰鬥已宣告但逐場另判。
- 所以這裡不是要說「能力還沒做」。這裡補的是四件現有文件沒有的東西：
  1. 照主線連續性排的模擬（不是照任務數）：`unlock-sim.md`、`unlock-sim-tree.md`，工具 `tools/claude/unlock_sim.py`。
  2. 三座城主線前幾站在主線上的安裝現況（同一份模擬輸出的最後一節）。
  3. 第三場實機的畫格對照各任務資料裡的 order-dp 關卡：`live-evidence-ledger.md`。
  4. 照主線自然順序排、順便驗能力的實機清單：`live-plan-by-ability.md`，是 `work/codex/takeover3/next-live.md` 的補充，不取代它。

## 怎麼重跑

```
python tools/claude/unlock_sim.py --root . --md out.md --json out.json
python tools/claude/unlock_sim.py --root . --tree-overlay --md out-tree.md
python tools/claude/unlock_sim.py --root . --assume 66207,65643,66086
python -m unittest discover -s tools/claude/tests
```

工具只讀，標準函式庫，不寫入儲存庫。輸入是 `work/e27/lanes/arr-quest-status-v2.json`（Claude Code 12 月 12 日的分類表，早於第三場實機）和 `data/original-client/quests/playable.json`。`--assume` 是「假設這幾個任務已經升格」的試算，不代表它們可以升格。

## 現在主線停在哪裡（INFERRED-static）

嚴格算法是每一站的所有任務都要過；寬鬆算法把「等實機量測」和「等整合」也當成過。

| 情境 | 烏爾達哈 | 格里達尼亞 | 利姆薩 | 自然走得到 |
|---|---|---|---|---|
| 現況，嚴格 | 3 站，停在 66207 美味的慰勞品 | 4 站，停在 65981 追蹤可疑者 | 0 站，停在 65643 歡迎來到海洋之都 | 46（主線 11） |
| 現況，寬鬆 | 3，66207 | 4，65981 | 4，停在 66079 海詞石窟的潛伏者 | 53（主線 16） |
| 假設 66207 | 4，停在 66086 大霸王樹下 | 4 | 0 | 47（12） |
| 假設 65643 | 3 | 4 | 1，停在 65645 | 50（15） |
| 假設 66207、65643、66086 | 7，停在 65843 礦石狂 | 4 | 1 | 54（19） |
| 再加 66079、65981 | 7 | 6，停在 65711 | 嚴格 1，寬鬆 6（停在 66002） | 58（23） |

讀法：三座城的主線都停在很前面，而擋住的不是大量任務，是每城一到兩個任務。

## 卡住點，照對主線的影響排序

### K1 第三場實機量到的東西沒有寫回任務資料

- 66207、66003、65643 的基礎定義都還掛著 order-dp 關卡（「steps [...] are mapped by order alone (order-dp): measure in the client first」），但第三場實機已經量到這些場景，見 `work/e28/live3.md` 第 43 到 75 行和第 136 到 147 行。逐項對照在 `live-evidence-ledger.md`。
- `data/original-client/quests/trade-multi.json` 的 status 仍寫「nothing was played in the client」，三名衛兵的 confidence 仍是 order-dp；`data/original-client/quests/station-trial.json` 的 status 仍寫「no entry was played in the original client」。兩句都早於第三場實機。
- 能做的事（由你判斷）：對照你電腦上的 play-1797112400、play-1797112684、play-1797116599 三組 front 和 rules 紀錄檔，把帳本裡畫格對得上的互動從 order-dp 改標成量到的，再逐一決定是否升格。帳本裡標「未走到」的列不要跟著改。

### K2 烏爾達哈停在第 4 站 66207

- 66207 不在 `playable.json`，只有試玩檔 `data/original-client/quests/trial/66207.json`。`Play-Trial.cmd` 沒有設 `OF_QUEST_TRIAL` 和 `OF_QUEST_TRADE_MULTI`，所以照啟動檔玩，帕帕夏恩不會給這個任務。`work/e28/live-checklist.md` 的 Q10 也寫了同一件事。
- 下一站 66086 大霸王樹下已在 `playable.json`，QB37 在 `data/original-client/quest-battles/instance-bindings.json` 是資料層 bound（7 列，nameplateCheck OPEN）。也就是說第一場主線任務戰鬥已經備好，卻因為前一站沒安裝而自然走不到，只能用 questgrant 測試輔助。
- 66207 還留著兩個實機缺陷（live3.md 第 64 到 75 行、缺陷表第 222 行起）：各衛兵的標記沒有清掉、交過的衛兵再對話沒有反應。
- 試算：66207 和 66086 都過的話，烏爾達哈從 3 站到 7 站。
- 第 8 站 65843 礦石狂不是好的第一個任務怪驗證點：它的關卡寫著計數規則 OPEN、連鎖生怪、UI8AL 到 4，要先補資料。任務怪的機制在 69389 已量到（live3.md 第 89 到 98 行）。

### K3 利姆薩停在第 1 站 65643

- 第三場實機用試玩走完了（live3.md 第 136 到 147 行）：接受、古雷海法爾場景 5、巴德龍場景 11 和 12。
- 還缺的：場景 11 沒有旗標列所以介面沒隱藏；開場動畫沒有播；古雷海法爾 seq 255 的場景 13 是 order-dp 而且沒走到。
- 第 2 站的 65645 只有巧術師走，資料在 `e27-gap-data-2`，等 intro-tour 掛鉤。用「任一條過就算」的算法第 2 站已經過（65644 在清單上）。

### K4 格里達尼亞第 5 站 65981、利姆薩第 5 站 66079：任務戰鬥沒有綁定列

- 你在第 61 到 64 步已經把四組任務戰鬥資料放進 `data/original-client/quest-battles/e27-1..4`，第 65 步（敵人綁定）因衝突跳過；`instance-bindings.json` 沒有變，仍是 4 場（QB37、QB18、QB15、QB29）。
- 伺服器只讀 `instance-bindings.json`（`src/Reimagined.Runs/ClientQuests.cs` 第 154 行的 `Battles.Served`、`src/Reimagined.OriginalFront/QuestBattleInstanceHost.cs`、`work/original-client-run/qb_prompt.py`），不讀 e27 的 register。所以 65981 的 QB11（13 個敵人、2 個友方）和 66079 的 QB35（7 個敵人、1 個劇情友方）現在有資料但不會被服務。
- 請核對一處不一致：`e27-2/register.json` 把 QB37 和 QB29 記成 `closed: true, closedReason: enemies-unbound, bound: 0`，而 `instance-bindings.json` 把同兩場記成 7 列和 1 列 bound（bindingLevel data）。兩邊的規則不同，但後來的人會看不出哪個算數。建議在 register 或交接文件註明以哪個為準。
- 兩個任務都同時要場景物件能力；66079 的石碑 2001582 場景 3 在第三場實機量到是戰鬥提示（live3.md 第 77 到 87 行），當時用戶端卡在提示視窗，之後的提示修正（CT 9003）沒有再上過實機。

### K5 任務戰鬥的提示和進場從來沒有在實機過關

- `work/e28/live-checklist.md` 的 Q1 到 Q9 全部待驗。狀態表裡有 77 個任務等任務戰鬥這個能力，它也是烏爾達哈第 5、9 站，格里達尼亞第 5、9 站，利姆薩第 5、10 站。
- 所以下一場實機裡，Q1 到 Q5 的價值最高，而且要先讓 66207 可以自然走到，或明講用 questgrant。

### K6 其餘

- 69391（格里達尼亞第 8 站）、69394 等還是 order-dp，要實機量。
- 狀態表落後主線：`playable.json` 現在 189 筆，表上 187 筆（66086、66284 是後來加的）；66280、66282、66053、65610 的定義已在 `e27-blk-msq-missing`，register 是 inert。用 `--tree-overlay` 可以把這些算進去。
- 副本：主線第一個副本任務 65781 在第 25 站，任務搜尋器視窗在用戶端被擋（live3.md 第 117 行）。

## 我沒辦法查的

- 這裡不能建置 .NET，也不能跑遊戲，所有「會不會被提供」的判斷都是讀程式和資料推出來的。
- 帳本的畫格編號取自 `work/e28/live3.md` 的文字，沒有對過原始紀錄檔，原始檔只在擁有者的電腦上。
- 模擬把狀態表的分類當成輸入，表本身是 Claude Code 的分類，我沒有逐筆重驗。
