# 漆黑 68832、68844 物件與交件

**離線重播通過，預設關閉。** 2,252 項檢查，1,468 次拒絕，8 次合成結算。

基準 bd0504e。Quest 監聽列、Type 45 物件、Type 9 敵人、IsAcceptEvent 與 IsTodoChecked 的核對見 verify.py 和 verified.json。

- 68832 三處依次 BL1、AL1、BH1，總計 AH。中間一處只驗旗標 2 與 AL1。前後兩敵同為 10876，實例必須各別符合 7926419 和 7926422。跑六種排列後核對固定獎 26825。
- 68844 兩處敵人同為 10840，實例為 7946146 和 7946156。跑正反兩序。GetEventItems 在第 1 段讀 BL，末段讀 BH。getNpcTradeItemInfo 第 11–19 指令限定末段向 1027655 交 2002535 兩件。場景 11 交易，12 取消或結算。錯欄、少交、取消皆拒絕。

物件和敵人相鄰只支持候選分組。每處一件為測試條件，尚須宿主提供物品數量、交易成功與擊倒歸屬。物品生成與扣除、實際場景、計數器變化及任意順序能否觸發均 OPEN。

依 [verified.json](verified.json) 內的順序套入全新副本。從儲存庫根目錄執行 `py -3 -B -X utf8 work/codex/shb-base/encounter-routes/verify.py`。測試僅用合成角色與宿主資料。未註冊、未啟動原版客戶端，實機 OPEN。
