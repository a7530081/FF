# 蒼天三職 30 至 50 級數值提案

**本機估算，預設關閉。** `estimates.json` 有三職共 63 組等級資料。模組 `src/Reimagined.Server/OptionalJobStats.cs` 只提供核對和查詢，主機沒有註冊或啟用它。無職業解鎖、補發、寫角色或替換共用表的操作。

## 離線重播

在專案根目錄以 PowerShell 執行 `& ./work/codex/integration/optional-stats/Run-Checks.ps1`。只用本地 SDK 和套件，建置與結果放在新的 `work/e27/suite/results/optional-stats-<GUID>/`。既有的 `estimates.json` 會和新計算的資料比對，腳本不改寫本目錄的提案。

2026-12-17 重播通過，建置 0 警告、0 錯誤。既有 19 職共 950 個等級的基準生命值、武器傷害、每威力傷害係數 K 全部相符。另通過 240 個檢查，拒絕 25 種缺欄、混用、竄改和誤啟用案例。兩次產出的 JSON 與本目錄提案逐位元相同，SHA-256 為 `7692f62e221e216c3be4301d6285dc053238ff03188a4bf48e111284ffeee736`。

## 估算口徑

| 職業 | ClassJob | 主屬性 | 30 級 HP／K | 40 級 HP／K | 50 級 HP／K |
|---|---|---|---|---|---|
| 暗黑騎士 DRK | 32 | STR | 777／0.5076 | 1,306／0.6372 | 2,270／1.0266 |
| 機工士 MCH | 31 | DEX | 544／0.5568 | 882／0.6960 | 1,470／1.1659 |
| 占星術師 AST | 33 | MND | 544／0.5568 | 882／0.6960 | 1,470／1.1659 |

- `data/original-client/e27-level-cap/classjob.json` 提供實際職業編號、起始等級、經驗欄、職能和八項修正值，交叉核對 `data/jobs/job-quests.json`、`quest-rewards.json` 與 `data/original-client/items/items.json` 的任務、水晶及武器。取得資格需 50 級，三職各從 30 級開始，與[官方 3.0 說明](https://na.finalfantasyxiv.com/lodestone/topics/detail/464263b3ce6026cdf98a49bf8f98c204c6199e5a)一致。
- 沿用 `work/e21/gen_original_scale.py` 第 72–110 行的專案模型，`level-health.json`、`thm-progression.json` 和 `e27-level-cap/level-mods.json` 互相核對。HP 為沒有裝備及種族加成的參考值，按各職 HP、VIT 修正與該級每點體力的生命值估算。DRK 使用坦克係數。低於 50 級每點體力對生命值的影響和坦克攻擊斜率沿用既有估算。
- K 以該級可用之最高基礎武器傷害和武器主屬性計算。物理職取物理傷害，AST 取魔法傷害。同傷害採用原表首列，保留截至該級的最大 K。三職只從 30 級開始計入。30 級的基準武器為 10419、10481、10543，傷害 37。轉職獎勵武器 10400、10462、10524 的傷害為 32。基準武器不發放給角色。
- 以上數字只表示本機規則對齊，尚未量測實際穿裝、同步、食物、暴擊和特性影響。高等級曲線仍有缺欄，低等級同步需要另外校準。本提案沒有推算 30 級以下或 50 級以上的數值。

## 採用邊界

將 `OptionalJobStats.Verify(projectRoot, proposalBytes)` 作為顯式檢查。它會重讀本機來源，校準全部 950 組基準，拒絕錯誤提案，只回傳重算出的資料。查詢 `Find(job, classJobId, level)` 需要縮寫、編號及等級全部吻合，超出範圍即回傳空值。未通過驗證時應保持該路徑關閉，不借用其他職業的數值。

輸出保留現有 `thmProgression.classJobs`、`levelHealth.maxHp`、`levelHealth.originalDamagePerPotency.k` 和 `weaponDamage` 對應結構。所有等級陣列沿用 `level - 1` 索引，首 29 格為空值，50 級後沒有資料。坦克名單僅列新增的 DRK。這是供獨立讀取的增量，整表覆寫會遺失原 19 職。正式接線仍需另行驗證資格、裝備、等級同步與客戶端呈現。
