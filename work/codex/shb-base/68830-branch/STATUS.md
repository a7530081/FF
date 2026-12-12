# 68830 救援與職業選項

**離線重播通過，預設關閉。** 5,759 項檢查，3,847 次拒絕，16 次合成結算，測試檔替換重試兩次。

基準 3d40859。MEASURED-static，第 2 段 7925885 需 EVENT_STATE_MOUNT_LIGHT、AL1。第 4 段 7925897 查 AL2。場景 23 的 GetClassJob 和指令 463–491 共同決定選項數量。白魔法師、學者、占星術士、幻術師、秘術師三選，其餘二選。

INFERRED，合成角色 GLA、CNJ、ACN，各驗兩種擊倒順序與所有可選回答。其他職業僅檢查分支寬度。實際角色切換、選項後果、觸發與擊倒歸屬 OPEN。

依 [verified.json](verified.json) 內的順序套入全新副本。從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/shb-base/68830-branch/verify.py`。測試僅用合成角色與宿主資料。未註冊、未啟動原版客戶端，實機 OPEN。
