# 配方與工序結算

Recipe 1、2、3 分別使用剛性配方與對應 RecipeLevelTable。extract.py 驗證 Recipe、RecipeLevelTable、CraftType、Item 四份本機 EXH 的 SHA256 及每個欄位的物理 offset/type，才使用 R10 schema 名稱。樣本的 id 是 Recipe row；craftType 是 CraftType row，不能當 ClassJob ID；level 是配方等級；materials 按原表八組 Ingredient／AmountIngredient 收錄用量非零者；result／quantity 是 ItemResult／AmountResult。例：鍛造配方 1 兩份銅礦 5106、一份錫礦 5107、一份火之碎晶 2，產一份 5056。表列數值是 MEASURED-static。

`CraftingRules.Start` 以可信配方目錄、角色實際工種與等級、現有 ClientInventory 驗證。含特殊門檻的配方返回 unsupported-recipe；範圍僅為一般 NQ 材料及正常品質完成。工序狀態 idle→working→completed 或 cancelled。開始時檢查材料，完成時重新檢查後在 inventory clone 扣完材料並呼叫現有 InventoryRules.Add。碎晶走 2001／item−2，一般材料只取隨身包；裝備中、兵裝庫或 HQ 材料均不代扣。空間不足時原材料與產物均不變。

接線時由伺服器依角色、recipe 及不可重用的工序 ID 保存 CraftAttempt，在同一次 SaveStore.Mutate 中序列化狀態與容器；本包沒有新增存檔欄位或網路入口。對同一已完成或已取消工序的再次完成不再給物。角色不得自行送出「成功」取得物品。離線正常完成入口只接可信成功結果；品質、耐久、CP、確率、職業經驗與取消成本未確認。現在取消不扣料是本包的交易策略，需實機校正，不應宣稱原服行為。其他並行操作須由存檔交易序列化。

封包方向與 payload layout 的實機證據不足。開始、技能工序、成功或取消、最終物品欄差異是待核對的語意，opcode、位移、型別及時序一律 OPEN；不提供封包修補。
