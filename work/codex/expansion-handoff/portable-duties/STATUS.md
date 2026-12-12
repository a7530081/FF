# E27 五版副本資料攜帶版

**離線資料驗證通過。** 74 份派生修補共新增 150 份 JSON，其中 74 份副本資料、76 份結果契約。72 個 `layout.source` 去除機器路徑，從 `scenes/lgb/` 起算並統一使用正斜線。CFC 59、60 兩份未經改寫，LF 雜湊相同。另有 CFC 656 的兩項變更。原始修補、資料註冊及主程式都未改動。沒有執行建置、重播戰鬥或實機驗收。

| 版 | 修補 | JSON | 路徑改寫 |
| --- | ---: | ---: | ---: |
| 蒼天 hw | 14 | 28 | 13 |
| 紅蓮 sb | 13 | 28 | 12 |
| 漆黑 shb | 15 | 30 | 15 |
| 曉月 ew | 18 | 36 | 18 |
| 黃金 dt | 14 | 28 | 14 |

## 套用及限制

依 `manifest.json` 的 `patches` 陣列取 `portable` 路徑，相對於本目錄。每份都完整取代其 `original` 指向的原修補（相對於 `work/codex`）。兩者會新增相同目的檔，僅選一份。清單另列目的檔、變動的 JSON 欄位及原始、派生 UTF-8 文字的 SHA-256，計算前將 CRLF 正規化為 LF。相對路徑作為來源記錄，此處沒有複製或驗證對應素材。

**CFC 656 首領身分仍為 OPEN。** 原修補 `shb-base/duty-results/cfc-656.patch` 第 66、71–76 行的推定名稱 ID 257 不在該副本 20 筆觀察中。派生資料將 `instanceContent.bossNameLink` 的 `bnpcNameId`、`tcName` 同時設為 null，保留物件和 INFERRED 標示。保留原始 `inferredColumns.BNpcBaseBoss` 只供核對，不得用它回填名稱或判定勝利。頂層 `bosses` 仍為空，數量 0。任務 69157、區域 836、序列 2 及僅憑權威 Cleared 的未註冊契約不變。

`src/Reimagined.Runs/ClientDuties.cs` 第 35–37 行從頂層 bosses 建立追蹤名單。`expansion-handoff/duty-identity/collect_identity.py` 第 74、109、126 行核對原始欄位，應繼續透過 `reference/r10-duty-settings/verify.py` 第 23–35 行讀原修補。派生資料不取代原始證據。

## 重現

在儲存庫根目錄執行。第一行生成副本，第二行只驗證既有輸出。兩者均已通過。

```powershell
py -3 -B -X utf8 work/codex/expansion-handoff/portable-duties/verify.py --generate
py -3 -B -X utf8 work/codex/expansion-handoff/portable-duties/verify.py
```

程式只讀五版指定目錄的 cfc-*.patch，核對新增檔的名稱、區塊行數、JSON 唯一鍵、路徑及欄位白名單。在本目錄下建立一次性空目錄，阻止 Git 向上探索主儲存庫，先執行 `git apply --no-index --check` 再執行 `git apply --no-index`。完整比對輸出檔名與每份 JSON，確認除核准欄位外的內容不變，最後重算原始修補雜湊。
