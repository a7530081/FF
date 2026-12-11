# 修理與魔晶石

**MEASURED-static 資料**。Item 49,201 列。原始欄 34（偏移 128）對應 ItemRepairResource，再取其欄 0 的物品 ID；欄 33（偏移 158）對 ClassJob；欄 86（偏移 103）提供一般魔晶石槽數。27,524 個非零資源聯結均連至實際物品與職業，例如黃銅手半劍需鍛造師及 2級黑暗物質，有一槽。Materia 1,410 列，前 16 個 int32 依序列出等級物品，234 個非零格連到 Item。ItemRepairPrice 101 列只有一個 uint16，R10 legacy/r6/catalog/schema/ItemRepairPrice.json 的 fields 亦標 Unknown0。對照同資料夾下 ItemRepairResource、Materia 的 original_index、offset 與 sample.json 的 EXH hash。價格索引與算法 OPEN。

|途徑|已確認的行為|模型與留待確認的部位|
|---|---|---|
|NPC 修理|HowToPage 1690 說修理工恢復到 100%，LogMessage 1396 顯示 Gil|給定已驗證的報價後才計算扣款與 condition=30000；已滿或超過 100% 不降級。NPC 批次費用、費率、地點與折扣 OPEN。|
|自行修理|HowToPage 761、1690、1691，LogMessage 1392：特定職業與等級、黑暗物質，可超過 100%，不用切換目前職業|按已習得職業等級和材料查核，要求另傳已驗證的門檻與目標值。本包只處理低於 100% 的來源，沒有推定固定增加量、最高耐久或高級物質替代政策。|
|一般鑲嵌|Item.MateriaSlotCount、Materia 的有效列連結|只挑未使用的一般孔位，不會把表格中所有物品視作可鑲嵌；能力上限、裝備相容性、職業與解鎖另驗，資料不足時不得提交。|
|禁忌鑲嵌|HowToPage 980–981、Addon 4480、4654：失敗會損失素材，部分魔晶石不可用|成功率、階級限制與整體上限 OPEN。滿槽時回報，不轉用禁忌鑲嵌。|
|精製|HowToPage 961：精煉度到 100% 後可精製，變回 1%|獎品分布 OPEN，未實作抽取。|

**MEASURED-static 接點**。src/Reimagined.Runs/ClientInventory.cs:34–46 的 ItemStack/SlotChange 保留 condition；RunService.Items.cs:178–181 對死亡損耗寫回該堆疊。OriginalFront/Program.cs:2725 排除耐久度 0 的裝備。work/original-client-run/inventory_packets.py:116–126 的 ItemInfo 寫 +0x22 u16 condition、+0x24 u16 spiritbond。不可把這兩欄混用。此佈局證實既有回報，沒有證實修理／鑲嵌的請求、回應或回報順序。

**INFERRED 整合**。選擇容器與槽→取得報價或驗證材料→交易中重新核對裝備身分、耐久、餘額與素材→成功才回傳 SlotChange。修理費接既有 ChangeGil，材料扣除與堆疊修改共用交易；失敗或同一請求重送不得再扣。保存現有 condition，若新增鑲嵌則需每槽保存魔晶石與階級、同步複製與回購。RunService.Quests.cs:370 已記錄回購可能把耐久重設為新的缺口。自行修理可超過現有模型註解中的 30000，需要逐一走過序列化與裝備效力回報，暫未接主服務。

**OPEN 封包**。NPC 與自行修理、一般與禁忌鑲嵌的用戶端請求與確認回應 opcode、偏移、寬度、批次數量及失敗碼未確認。實機補齊前沒有可套用的前端修補檔。
