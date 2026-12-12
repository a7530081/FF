# 六版接取職業識別

**MEASURED-static。** 台服 42 種具名職業中，正式目錄與 QuestCatalog.ClassJobIds 都只有 19 種，缺 8–18 及 31–42。67087 與 69428 僅允許職業 8–18。兩案共 84 組合成角色，原判斷放行全部，補充規則攔下不符的 62 組。另 22 組符合原生資格，但正式 JobData 可受理的組合仍為 **0**。舊紀錄的 AcceptJob 0 保持未知，不補寫職業。

**驗證。** [replay.py](replay.py) 以 `e324d3ad29f81f07091389228ef2675d109e8c43` 建立獨立副本，套用新增檔 [identity.patch](identity.patch)，載入正式 JobData.LoadManifest、QuestCatalog 與 QuestRules。18,578 項檢查通過，零發獎。從根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/class-job-identity/replay.py` 可重跑。未讀取玩家存檔，未啟動服務或遊戲。

## 職業與任務資料

[identity.py](identity.py) 對照 R10 的 `modules/jobs/data/jobs.jsonl.gz`、`class_job_categories.jsonl.gz` 及 TC 原生欄位。ClassJob 全 46 列各 50 欄相符，0、43–45 無名稱或縮寫。ClassJobCategory 全 206 列各 47 欄相符，包含 8,652 個具名職業布林。第 162 列名稱以原始位元組比對，保留控制碼。完整對照、解鎖任務及職業資料檔存在情形見 [verified.json](verified.json)。

- ID 1–7、19–30 共 19 種有正式定義、生成技能、審核資料、kit 與策略，載入成功。這只證明資料可用，仍需核對角色解鎖與任務條件。
- ID 8–18 共 11 種屬能工巧匠與大地使者，正式目錄未收錄，也沒有同格式的 generated actions。
- ID 31–42 共 12 種有生成技能，正式目錄未收錄。不能只靠新增數字讓 MCH、DRK 或 AST 接取 67820。解鎖任務所屬版本直接保留 Quest.Expansion，例如 BLU 的 68728 為 0。
- 舊 [job-eligibility](../job-eligibility/README.md) 處理 153 筆新職業任務的原生分類。這次未替換它，補的是職業來源、正式可用性與分類 35 的條件。

按 Quest.Expansion 及第一職業分類計算。下表只描述原生分類和現有正式職業的交集，未計前置、解鎖及其他限制。分類 35 是「全缺」的子集。[primary-unavailable.ndjson](primary-unavailable.ndjson) 按版本與分類列出全缺者。

| 版本 | 具名任務 | 分類全部已載入 | 部分已載入 | 全缺 | 分類 35 |
|---|---:|---:|---:|---:|---:|
| 新生 | 1782 | 159 | 1443 | 180 | 1 |
| 蒼天 | 820 | 63 | 613 | 144 | 3 |
| 紅蓮 | 742 | 50 | 550 | 142 | 43 |
| 漆黑 | 727 | 11 | 586 | 130 | 18 |
| 曉月 | 672 | 0 | 528 | 144 | 31 |
| 黃金 | 496 | 0 | 411 | 85 | 6 |
| 合計 | 5239 | 283 | 4131 | 825 | 102 |

## 兩案的接取證據

兩案均依 TC Quest、Level、原生腳本及 R10 腳本綁定與回呼雜湊核對。指令位置從各函式的 0 起算，腳本相對路徑及 SHA-256 見 verified.json 的 proof。

| 任務 | 前置、等級 | 接取者、Level、區域 | 場景 0、1、2 指令 |
|---|---|---|---|
| 67087 熙洛・阿里亞珀的老主顧 | 67634，60 | 蓋姆隆娜 1012299，5881194，478 | 3 提示，60 接取，657 領獎，663 完成 |
| 69428 來者不善，善者不來 | 69385，80 | 內耶馬爾 1032898，8274203，418 | 3 提示，1237 接取，18 領獎，24 完成 |

69428 場景 1 的 GetClassJob 在 pc 7，pc 9–33 判斷八個能工巧匠，pc 997–1015 分別使用對話 018、019，隨即合流。不能因此排除三個大地使者。pc 833 的 69425 亦不列為前置。IsAcceptEvent 在 255 對 ACTOR1、ACTOR0 都回真，無據將兩者都設成回報者。67087 既有固定報酬五海雜燴湯、陷阱草沙拉各 3 個保留，未授予。

## INFERRED，給 Claude Code 的接線方式

1. [QuestJobIdentity.cs.in](QuestJobIdentity.cs.in) 生成獨立規則，方法預設關閉。Identify 只認原生縮寫。ForNewAcceptance 從角色當前選職核對正式目錄、kit 和解鎖。整合時保留 `src/Reimagined.Runs/RunService.Quests.cs` 第 61–73 行的所有角色、NPC、重複任務與前置檢查。確認可用後才傳給 Accept，缺資料時停止。不要改動用於出生職業及公會解鎖的既有對照。
2. `ClientQuests.cs` 第 85–87 行只列 19 種。第 424–428 行把傳入的職業存成 AcceptJob。ReadRecorded 僅解讀既有非零且具名的接取職業。沒有原始接取證據，0 不可用當前職業、母職、唯一候選或任務等級回填。無自動遷移。
3. MeetsCategory35 只驗原生職業與等級。102 筆均無第二職業分類、第二等級或 ClassJobRequired，4,284 組職業與任務配對中有 1,122 組通過，另驗低一級及 ID 與縮寫不符。不能直接當成接取許可。
4. [guarded.json](guarded.json) 是兩案的獨立測試冊，末步 unresolved，不註冊，不與既有同 ID 冊合併。[Check.cs](Check.cs) 的 Preview 用合成前置與職業，22 組可經純規則抵達 255，均無法一般交件。HostBlock 才額外考慮正式職業資料。19 個正式職業均被分類擋住，其他 23 個無可用正式職業資料。

**OPEN。** 先補齊職業與角色進度來源，再於正式服務確認接取、換職後讀取既有職業、斷線重登、原版選場與結算。沒有實機結果。
