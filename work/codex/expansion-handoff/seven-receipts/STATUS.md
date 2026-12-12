# 七件副本主線的同場紀錄核對

MEASURED　229ab6a5。七件共八場副本。重查 Quest、Level、ContentFinderCondition、AetherCurrent、場景指令與[交件回呼](../final-dispatch/STATUS.md)雜湊。13 種合成組合符合，1,930 個反例拒絕。未連遊戲。七件仍為 OPEN。

|任務|CFC 與副本區域|返區|交件區域|
|---|---|---|---|
|67170|39／1065|400|400|
|68043|240／1143|622|622|
|69210|692／884|813|813|
|69934|802／992|959|959|
|69973|787／974|961|961|
|69985|786／978 → 790／995|1030 → 956|962|
|70213|886／1095|957|957|

67170 的槽 5 與槽 11 分別在第 2、3 段。末段槽 12 的 1012746 對應 5860776。兩個回呼在 255 均無階段比較，預設假指令為 118、100。場景 14 指令 21、27 分別是領獎與完成。待核 5,000 Gil、12073 一件與風脈 2818093。只看到場景不能證明成功。

## 重跑

從儲存庫根目錄執行下列 PowerShell。工具只消費正規化後的事件摘要，不讀存檔與原始日誌。

```powershell
$d = 'work/codex/expansion-handoff/seven-receipts'
py -3 -B "$d/verify.py"
py -3 -B "$d/rollup.py"
Get-Content -Raw "$d/synthetic.json" | py -3 -B "$d/check.py" --check
```

[合成範例](synthetic.json) 僅示範欄位。每一列的 session、character、attempt 使用同場匿名代碼，order 為嚴格遞增的事件序號。enter、win、return 共用副本實例代碼，第二場需新代碼。slot 為回查監聽列，stage 為當時階段。dispatch 的 origin 按來源填 observed-host 或 observed-client，synthetic 限合成。缺實際派送證據不得填猜測值。result 需領獎成功與任務完成兩項。receipt 的 fixed 和 selected 按物品、數量、高品質布林列實收，無選項填空陣列。current 為確認取得的風脈編號，無關聯填 null。每站允許值見 [plans](verified.json)。

INFERRED　這是待核證據的順序模型。consistent-only 僅代表送入的欄位一致，未驗來源真偽、經驗值、隱藏條件或事件間其他步驟。未直接讀取宿主，無發獎能力。未指定 --check 不啟用。拒絕時顯示第一個不符項目。若實機順序不同，保留觀測另行核對。
