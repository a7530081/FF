# 六版補冊的兩站任務

**MEASURED-static 六冊 3,828 筆中有 494 筆只含 0、255。蒼天 26 筆交由 [two-step-scenes](../../hw-base/two-step-scenes/STATUS.md) 另驗，這裡逐筆核對其餘 468 筆。INFERRED 只有 69428「來者不善，善者不來」通過本次全部篩選，能優先沿用 67747 的分段驗法。** 此任務要求職業 8–18，目前騎士驗例無法直接沿用。所有實機、宿主選場和結算仍 OPEN。未註冊、未載入、未重播任何任務。

## 證據範圍

版本欄對應原生 Quest.Expansion。兩站是既有提案的階段聯集僅有接取與回報，與場景數無關。雙 NPC 要求兩個 ENpcResident 的名稱、Level 類型 8、物件與區域吻合，接取方另核 IssuerLocation。雙標記再要求兩端原有 sceneMarker、sceneInstances 都對上該 Level 的 eventNpcs。沒有標記表示缺本機對照，無法據此判定遊戲內是否存在。目標欄要求 255 有一個數量 1 的 ToDo 對應單一回報 Level 與該 NPC 的唯一監聽索引，不接受其他未分配目標。場景欄要求四種角色各只有一次直接呼叫，分別位於 0、1、2、2。各證據欄獨立計數，不能相加。

| 版本 | 補冊 | 兩站 | 本次核對 | 雙 NPC | 雙標記 | 目標 | 場景 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 新生 | 1,263 | 245 | 245 | 214 | 114 | 139 | 71 |
| 蒼天 | 621 | 38 | 12 | 11 | 10 | 11 | 0 |
| 紅蓮 | 535 | 22 | 22 | 13 | 1 | 13 | 9 |
| 漆黑 | 545 | 81 | 81 | 65 | 6 | 44 | 23 |
| 曉月 | 505 | 52 | 52 | 45 | 1 | 44 | 6 |
| 黃金 | 359 | 56 | 56 | 51 | 0 | 51 | 3 |
| 合計 | 3,828 | 494 | 468 | 399 | 132 | 302 | 112 |

[核對程式](audit.py) 以六冊 `optional-quests/inventory.json` 的 new 為範圍，依 `hw-base/optional-talk-route/sources.json` 排除無物品呼叫的 26 筆。對 468 筆重讀台服 Quest、Level、ENpcResident 及本機 `data/story/quests/quests/{id}.json`、`data/story/scenes/{id}.json` 指向的原生腳本。解碼原始指令並核對已直接註冊的方法，不執行腳本。排除空的 OnInitialize，保留其他額外回呼。沒有直接呼叫的項目仍可能經繼承、間接呼叫或宿主觸發。

R10 僅作索引。468 筆均對上 `modules/quests/data/quest_script_bindings.jsonl.gz` 的原生名稱、腳本 SHA-256 及 `quest_callback_contracts.jsonl.gz` 的函式位置、參數數、指令數與指令雜湊。另以 `modules/quest_execution/data/quest_progress_execution.jsonl.gz` 對照 15 個監聽欄位與槽位。有 120 筆沒有 route steps；其餘 348 筆即使有步驟，也沒有官方伺服器推進已驗的證據。

## 風險分組

按表列優先序指定單一主因，並保留所有風險。主因數相加為 468。例如果同一任務缺位置又需交物，主因歸端點，各自命中仍計入兩欄。

| 主因 | 主因數 | 含重疊 | 核對重點 |
|---|---:|---:|---|
| SOURCE | 0 | 0 | 原生方法、R10 指令雜湊或監聽列不符 |
| ENDPOINT | 380 | 380 | 雙 NPC、雙標記、ACTOR 對應或唯一數量 1 目標未齊 |
| TRADE | 49 | 213 | Item、NpcTrade、EquipCheck 類呼叫或回呼，含僅查物品的情況 |
| CONTENT | 4 | 39 | 副本、任務戰、外部過場宣告或 PlayCutScene |
| GATE | 24 | 365 | 額外資格、時段、節慶、聲望、重複、特殊監聽條件、附加回呼等，詳見 gates |
| SCENE | 7 | 367 | 角色分配或直接肯定分支不合。另有場景 0 已接取、場景 1 回報等變體 |
| REWARD | 3 | 335 | 額外物品、貨幣、解鎖或系統報酬，不能只驗金錢和經驗 |
| DIRECT | 1 | — | 僅通過此靜態篩選 |

場景 0 需對 QuestOffer 結果分支，肯定返回 1、否定返回 0。場景 1 要有直接 QuestAccepted 呼叫。場景 2 要在 QuestReward 後測試其返回值，否定分支跳過 QuestCompleted。另查對話方與主角參數順序。未限制場景編號時，分別有 310、305、267 筆具上述局部結構，三項可能重疊，不能用來自動決定宿主選場。一般前置、等級與職業照原值保留。CanCancel 與經驗係數另列，皆不構成已驗的取消或發獎能力。

## 優先順序與下一步

1. **先補 69428 所需的職業資格。** [records.ndjson](records.ndjson) 第 325 行。任務要求完成 69385，等級 80、ClassJobCategory 35「能工巧匠 大地使者」。原生類別只含 8–18，`src/Reimagined.Runs/ClientQuests.cs` 的 QuestCatalog.ClassJobIds 未包含這些 ID。不可用 PLD 代替。區域 418 內耶馬爾 1032898、Level 8274203 接取，妮米 1032899、Level 8274204 回報。場景 0 PC 3、場景 1 PC 1237、場景 2 PC 18 和 24 分別為四個呼叫。場景 1 PC 833–837 依 QST_SUBCTS650（69425）分支到對話，不據此加新前置。IsAcceptEvent PC 5–18 在 255 可接受 ACTOR1 與 ACTOR0 互動，只有前者是目標。回話許可本身沒有場景編號。R10 綁定第 5324 行、回呼第 133656–133658 行、進度第 3893 行提供 0 與 255 線索。下一步要核對符合職業的正式角色和原版事件。
2. **要沿用現有角色可先另驗 66543。** 新生 66458、66482、66526、66543、66551、66561、66583、66688 都有雙標記、唯一回報者、相同四個場景角色及肯定分支，但 ToDoQty 為 0，不能改成 1。僅 66543「黑衣森林的傳說」有 IsAcceptEvent、IsAnnounce 且目標 VisibleBool 與 ConditionBool 為真，前置 66058、等級 46、類別 1。其餘七筆這兩旗標均為假，未見這兩個直接註冊回呼。只有 66583 可取消且經驗係數 0，其餘七筆不可取消、經驗係數 100。66526 沒有前置且同區域，須先驗監聽與實際目標推進。這些差異都保留 OPEN。
3. **補端點與獎勵。** 66101、67929、69137、69320、69573 有雙 NPC、數量 1 目標和相同場景結構，兩端缺場景標記。66443 同時缺雙標記且數量為 0。65688、66999、69501 已符合端點與場景，仍需額外解鎖或一般動作證據。不可將原生獎勵欄清空來套用既有驗例。

## 重查

由儲存庫根目錄執行下列命令，僅寫本目錄的三份靜態索引。

```powershell
py -3 -B -X utf8 work/codex/expansion-handoff/two-step-scope/audit.py
```

[summary.json](summary.json) 提供各主因 ID、版本統計及另案 26 筆 ID。[candidates.md](candidates.md) 列出嚴格候選。[records.ndjson](records.ndjson) 每行一個任務，依版本與 ID 排序，roles 中三欄依序為原生方法、零起算指令位置、R10 回呼檔行號。source.binding 與 progress 為對應檔案的一起算行號。
