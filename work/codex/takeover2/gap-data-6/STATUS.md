# gap-data-6 第三波替代資料

**已修原審查列出的路徑和重疊問題，仍待整合複核。** 保留 65624、65684、65798、65884、65904、65993、66519、69398 共八份關閉定義。原線 11 份中的 66060、66211、66718 依第三波決定列為退役，不交付定義。66060 另見 gap-unlock-1，不以補齊接收者位置為重新開放理由。66613 原已交由 job-BLM。

### MEASURED-static

- 原 REVIEW.md 把絕對路徑歸在 65684，實際在原修補第 56 行 65624 的腳本參照，現改為素材包相對路徑 `scripts_readable/game_script/quest/000/gaiuse418_00088.txt`。第二處是原檢查器的固定 EXD 路徑，替代版不含原檢查器。
- 原本 75 筆分組按索引除以 6 餘 5 取出 12 筆。第三波摘要第 84 行稱 gap-data-4 使用 85 筆；目前該線 register.selection 已為 75 筆，索引餘 3 的 12 筆與本機分組吻合。69398 僅見該線 crossLane 註記，未另交定義。保留場景 6、8、9、10 及 order-dp 限制。
- 65798、65993、69398 在 gap-cap-4 另有定義。保留本線的互動及 gates，因三者都有 interact-eobj 觸發，再將另一線較嚴的 eobj-interact 需求寫回 definition、closedBecause 及 register 三欄。逐段物件與差異見 verified.json 的 objectTriggers 和 cap4Diff。沒有修改共用能力表。

**INFERRED**　新增能力要求只用來避免漏掉封閉條件。場景編號存在不證明順序，未改共用場景表。

**OPEN**　65684 的 2864、2865、2866 仍沒有可綁定的 BNpcName，名稱與 ID 都是空值。合併後仍需檢查敵名與場景派送，未跑 check_enemy_names.py。

### 離線複驗

只替代原線補丁，勿和原版同套。從儲存庫根目錄執行

```powershell
py -3 -I -B -X utf8 work/codex/takeover2/gap-data-6/verify.py
git apply --check --whitespace=error-all work/codex/takeover2/gap-data-6/replacement.patch
```

以上兩項、SHA256SUMS 實檔比對及帶 `--sources` 的完整來源核對均已通過。預設只讀本目錄及專案已追蹤的定義與可玩表，核對固定的 verified.json 摘要、修補 SHA-256（UTF-8 LF）、目標與資料門檻。加 `--sources` 才需原線補丁、本機場景和 Git 忽略的 arr-quest-status-v2.json，會重算來源差異。加 `--write` 須原始比對結果相符，才重產同目錄三個產物。未執行原線程式、套用修補、建置或實機驗證。
