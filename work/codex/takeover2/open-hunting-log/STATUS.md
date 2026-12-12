# 第二波狩獵筆記

**MEASURED｜靜態驗證通過，未註冊。** `open-hunting-log-0002.patch` 完整取代原線 0001，同時套用會新增重複檔案。補丁只在 `data/original-client/e27-open-hunting-log/` 新增兩份 JSON、兩份自寫 Python。沒有修改主程式、共用清單或原線。SHA-256（UTF-8 LF）為 `be845f5d5b08f7a82521e76d94db461d6ecdf5ee49ae5cff3bb21962d03f4b1f`，另見 `SHA256SUMS`。

## MEASURED｜空名與頁面

依原線 `REVIEW.md`、`STATUS.md` 及 `WAVE2-SUMMARY.md` 第 46、220 行提出的疑點，透過專案既有 `tools/job_audit/local_excel.py` 唯讀核對台服三表。未執行原線建表或檢查程式。

| 範圍 | 核對結果 |
| --- | --- |
| MonsterNoteTarget.Column1 → BNpcName.Column0 | 850 列中 209 列同時為 ID 0 和空名，含目標列 0。原修補已略過目標列 0，實際從 849 筆移除 208 筆，保留 641 筆。 |
| 複查抽樣 | 484、780、783、822 四筆確實都是空名且無引用。「3 筆」與列舉 ID 矛盾。原抽樣沒有完整 12 個 ID，其餘抽樣組成仍 OPEN。 |
| MonsterNote.Column2–5 | 全部 600 頁中 540 頁有目標，共 666 次引用、362 個不同目標。空名引用 0，斷鏈 0。其餘 279 個有名稱的未引用目標原樣保留。 |
| pagesFullySpawnable | 依原 JSON 的 spawnTerritories 線索重算，空頁不計。9 個職業各 50 頁不變。三組 rowBase 1000000／2000000／3000000 各有 30 頁有目標，原 42／42／41 改為 22／22／21。 |

`audit.json` 列全部排除 ID、各組計數和原版／新版雜湊。原靜態快照的解鎖、地名及生成點等欄位沿用，未逐項重新採集。新建表工具以隨附快照更新名稱和覆蓋計數，缺列或身分變更會中止。獨立檢查器必須讀到三表，並檢查每筆目標、頁面引用、原始欄值、解鎖資料結構和空頁計數。缺表不跳過。

## MEASURED｜重現方式

在儲存庫根目錄執行。第二行僅核對輸出。可指定環境變數 `EXD_ROOT` 指向本機 named_tables/exd，補丁內兩支工具均要求顯式指定此變數。

```powershell
py -3 -B -X utf8 work/codex/takeover2/open-hunting-log/verify.py --generate
py -3 -B -X utf8 work/codex/takeover2/open-hunting-log/verify.py
```

從原補丁只解讀 JSON，兩份程式由本目錄模板提供。通過 Git 補丁格式檢查（`git apply --no-index --check`）、四檔內容回讀、快照重算一致性、六項拒絕案例（零 ID、空白名稱、錯配 ID、無效引用、空名回填、空頁灌入覆蓋數）。沒有套用到主線、建置、啟動遊戲或服務。

## INFERRED 與 OPEN

- **INFERRED**　MonsterNote.Column1、Column6–9 所代表的經驗與擊殺需求仍待確認。保留原始數字和推定標籤，consumerPolicy 禁止發獎、採計、解鎖。軍隊映射與級別獎勵仍屬推定。
- **OPEN**　實際生成、角色進度、隊伍分享、頁面解鎖順序、客戶端呈現及獎勵條件均未實測。無新增擁有者決策。
