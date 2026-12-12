# E27 五版服務整合

在儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/expansion-handoff/e27-service-order/verify.py`。使用 63e94e35 的獨立副本。[實測順序](apply-order.md) 共 172 份，逐份檢查並套用後合編通過。verified.json 記錄來源、替代、LF SHA-256 與結果。sourceChain 只保留舊測試引用，不能當作各份獨立安裝順序。

- 用 sky-compat 及 lunar-compat 取代兩份曉月同名服務。紅蓮 hospitality 私有欄位改名，67989 改採 receipt 版。最後追加 68089 停用保護。
- 68017 優先第 99 項、68040 優先第 104 項。同任務的新舊服務不可雙重註冊。70211 優先 bindings。未註冊至主程式。
- 目錄可查 5239 件。反射範圍限 RunService 自行宣告的公開實例方法。568 個方法中查到 276 個 bool enabled 參數，272 個預設 false，4 個必填。其餘方法未推定安全。
- 合編未驗證所有任務行為、宿主切換或停用持久化。個別重播見 [天空](../../ew-base/sky-compat/STATUS.md)、[物件](../../ew-base/lunar-compat/STATUS.md)、[停用保護](../../sb-base/68089-off-guard/STATUS.md)。實機 OPEN。
