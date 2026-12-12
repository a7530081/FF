# 八個單人系統的套用順序與驗收

提交與測試均為離線提案。第 3、4、5 包有兩種互斥版本，每包擇一，勿疊套。建議交給正式宿主的是 [default-off 三包](default-off/README.md)：原有方法維持舊行為，只有可信宿主呼叫明確 opt-in 的 overload 才使用新規則。執行 replay.py 時加 --variant default-off 可驗此組；--variant original 則重播原始三包直接變更行為的版本，供歷史比對。其餘五包、八包順序與下表相同。
replay.py 只在本目錄 local 的新子資料夾建立本機稀疏副本，依序套用八份原修補，不登錄功能或新增實機開關。從此處執行 `py -3 -B -X utf8 replay.py --base 6bd6413 --label review1`。將 base 改成待審提交、label 改成新名稱即可重播。套用失敗會停止，保留已驗的副本。Python 包的完整原生表現場重建；製作、採集使用原包提交的 TC 樣本。主線與原始存檔一律未寫入。

|順序／包|依賴與重播材料|Claude Code 整合與原版驗收|
|---|---|---|
|1 [房屋](../housing/live-checklist.md)|單獨；rules.patch、原生 HousingFurniture、HousingYardObject、HousingLandSet|以角色與地塊確認產權，再載入可進出的區域與室內／庭院物件。驗購買重試只取得一筆、拒絕非屋主、放置與收回的背包差量。|
|2 [金碟](../gold-saucer/live-checklist.md)|單獨；rules.patch、449 張普通牌、原生基礎規則|同一局保留手牌與九格盤面，結算使用一次性交易。分別驗兩方先手、翻牌方向、仙彩及微彩重領；實際賠率待測。|
|3 [商店](../shops/live-checklist.md)|單獨；shops.patch、Quests.Checks 店舖買回用例|將回購要求綁定當前有效店號。錯店號測餘額及買回列不變，有效交易對照物品與金額；特殊兌換欄位仍 OPEN。|
|4 [傳送](../teleport/live-checklist.md)|與第5包共改 Travel.cs 與 Travel.Checks；先套 teleport.patch|把以太之晶網目的地和來源區域一起送入規則。核對本區跨點與錯區拒絕，再看實際角色位置和費用。|
|5 [坐騎與寵物](../mounts/live-checklist.md)|mounts.patch 與第4包不同區塊；合併後跑完整 Travel 及四個寵物流程|綁定進水後的騎乘解除，區分坐騎與寵物的所有權和可見狀態。驗入水落座、搭乘者清理及未持有寵物拒絕。|
|6 [製作](../crafting/live-checklist.md)|單獨；crafting.patch、三份原生配方樣本|同一操作記錄工序、材料與產物。驗取消、缺料、滿包及成功只入帳一次；進度與品質公式待測。|
|7 [修理與魔晶石](../repair/live-checklist.md)|單獨；rules.patch、裝備耐久、黑暗物質及鑲嵌欄|將 NPC、自行修理和一般孔位分別驗收。以同一件裝備核價、職業、材料、耐久；禁忌鑲嵌成功率與扣費仍 OPEN。|
|8 [採集](../gathering/live-checklist.md)|單獨；gathering.patch、三處原生節點樣本|先對出實例、職業工具與節點格，再接受採集。驗成功只入帳一次、取消、枯竭與滿包；實際刷新與採集率待測。|

三個 Python 模組目前沒有產品端入口，商店與旅行包修改的是既有規則，正式套用會改變對應呼叫的行為。由 Claude Code 決定接入及預設關閉方式；此交接不把提案寫進主資料夾。檔名以各包的原始 patch 為準，重播記錄的雜湊以 LF 正規化。
