# 68040 狩獵與交件

**離線重播通過，預設關閉。** 25,926 項檢查，16,685 次拒絕，五處取三處的 60 種排列輪用五個選獎。測試檔重試一次。

基準 3d40859。MEASURED-static，待辦數量與 IsTodoChecked 均指向 AH3。五組依序 CL3、BH3、BL2、CH2、AL2。IsEventItemUsable 對物件查各自旗標，對敵人按實例判定，ITEM0 2002199。場景 44 依 ITEM1 2002196 持有量分支，場景 45、46 的末段交易要求 2002197 一件。

INFERRED，重播另要求宿主確認雙槽、道具使用對象、分組擊倒、AH 前後值與場景分支。每處加一及任意三處可完成均待實機。ITEM1 數量獨立觀察，不從擊倒數推算。ITEM2 生成、物品轉換與扣除、角色及場景派發 OPEN。

依 [verified.json](verified.json) 內的順序套入全新副本。從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/sb-base/68040-hunt/verify.py`。測試僅用合成角色與宿主資料。未註冊、未啟動原版客戶端，實機 OPEN。
