# 私人住宅的庭院雇員

基準 469c81c。**MEASURED-static** 台服物品 8837「僱員營業證書」直接限定各房型可安排人數。已將[成屋與進出](../round25-transition/STATUS.md)、[庭院安排](../estate-services/README.md)及[個人雇員名冊](../../solo-round2/retainers/README.md)接在同一個預設關閉的離線提案中。未註冊至主程式。室內商人、個人雇員背包與住宅倉庫各自保留原有授權。

|成屋房型|庭院人數上限|重播樣式|
|---|---:|---:|
|小型|1|15|
|中型|2|15|
|大型|3|15|

## 資料與邊界

- Item 8837 的 Description 有房型人數，AdditionalData 指向 HousingYardObject 131180，該列 Item 反向指到 8837。它是唯一 UsageType 6 的庭具，在 HousingFurniture 沒有對應物品。R10 的 item_tc.jsonl.gz 第 8838 行還原原始 Description 位元組，與本機台服 EXD 對照。庭具與姿勢另核對 R10 的原始欄位、表頭與列號。
- 台服 `custom/001/ComDefHousingOfficer_00136` 第 109–114 列要求把證書放在庭院、從自己的名冊安排，可以替換。解僱或退出公會不會自動撤離。Addon 6445 指出已使用的營業證書在離開時無法回收，6447、6448、8457 有安排、離開及使用庭具的文字。HousingYardObject.DestroyOnRemoval 為假，不能拿一般庭具欄位當成用過的證書可退還之依據。
- `custom/002/CmnDefHousingRetainer_00224` 第 5、6、18 列有姿勢設定與替換選單。HouseRetainerPose 列 0–5 依序指向 ActionTimeline 783、784、855、1013、1072、808，均有具名動作。LogMessage 4106、4177 說明安排與變更姿勢，4091 顯示另有服務限制，應由宿主確認資格。
- 管理人第 111 列及雇員選單第 1、2 列提及已在市場出售的商品與記錄，未提供成交或庫存轉移規則。沒有由此新增購買、雇員背包存取、派遣、住宅倉庫授權或[室內商店](../staff-shops/README.md)功能。

## 宿主使用與驗證

重跑 `py -3 -B -X utf8 work/codex/systems/housing/round25-staff/verify.py`。臨時副本依 [verified.json](verified.json) 所列順序套用前七層、雇員規則與 [yard-staff.patch](yard-staff.patch)。新增 YardWorld，宿主須明示開啟 enabled、construction_enabled、staff_enabled，並於同一把鎖下提供已核准的名冊、位置、庭具目錄、幾何與 authorize_yard。核准值與目前的職位紀錄只能由宿主取得。

- **INFERRED** 以一次確認合併安放證書與安排一名雇員。assign 先驗證成屋主人、庭院、容量與名冊，再沿用既有庭具安放扣一張 8837，轉為有人員的固定位置。幾何拒絕時撤回本次預留。不將用過的證書當作可收納、領回的庭具。change 保留原位置，換人和改姿勢均不另扣證書。remove 明示撤離才釋放名額，不退證。離線模型把證書庫存彙總為件數，實際 StackSize 為 1。
- 主工作線通過 2,370 項隔離檢查，涵蓋 45 個成屋樣式、滿額和超額、六姿勢、撤銷許可、失效名冊、錯誤位置、取消與重送。一般庭具仍可入倉取回，雇員背包與角色庫存守恆，模擬室內商人不占庭院名額。測試用地價 413 Gil 及庭院位置均為合成資料。
- **OPEN** 公會住宅、共享權限、房屋異動、派遣中可否安排、證書實際扣除時點、取消未完成的安放、原版視窗與跨重登保存。沒有推定雇員總雇用上限或當期證書價格。未啟動遊戲、未讀存檔。
