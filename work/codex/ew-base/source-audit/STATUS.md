# 曉月與黃金待重播資料核對

MEASURED　基準 a4441d5f。從 sb-base/last-coverage/queue.json 的 69894 起取 144 站，對照 terminal-69596 的 queued 總數及 delta 排除重複。曉月 84、黃金 60。執行 `py -3 -B -X utf8 work/codex/ew-base/source-audit/verify.py` 會重讀原表、比對腳本雜湊與 [audit.json](audit.json)，加 --export 才覆寫本表。未執行遊戲腳本。

## MEASURED

- 三站 PreviousQuest 依序為 69894 ← 69893、69896 ← 69895、69897 ← 69896。不能以佇列相鄰代替前置。
- 核對 1,349 筆目標引用與 1,305 筆區域引用。56 站有標記。issues 按引用計次，含重複引用。區域列只檢查存在性。
- 175 筆目標沒有 levelRow 和可用的 territoryId。依 Object、Type 在全表查找，163 筆只有一列，12 筆找不到。single、missing、multiple 的欄位依序為種類、段、物件、原列、區域、類型、候選數、前五列。
- 69991 第 255 段的 2012429 同列於 targetEnpc、targetEobj。Level 8961513 是 960 區 Type 45，參數 EOBJECT1 一致。Type 欄依序列出段、列、預期、實際。
- 70282 的五個可選物品 38076 至 38080 皆存在原始 Item 表，本地 items.json 缺列。

## OPEN

單一候選仍缺區域佐證。未回填定位、修改 69991 或補發物品。這份核對未驗證實際送達、選項、領獎或任務連續性。維持 144 站待重播。
