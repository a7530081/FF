# 裝備系統稽核（2026-12-08，唯讀）

來源層級：T1 本機遊戲資料（TC Item/EquipSlotCategory/BaseParam/ItemLevel/Materia/Stain 等表，經 data/original-client/items/items.json 或 work/item-data/_lib.py 讀取）、T2 官方、T3 社群（consolegameswiki，網頁內容視為未驗證資料）。INF = 推論。
數字全部由 work/lane-gear-audit/tools/analyze_gear.py 產出，原始輸出 data/audit_numbers.txt。

## 0. 摘要（先看這裡）
1. 伺服器的穿戴檢查只有：格位、ClassJobCategory（當前職業）、等級、被穿著物件封鎖的格位（ClientInventory.cs:244-268）。沒有：種族/性別（EquipRestriction）、國防聯軍、耐久度、PvP。商城的外觀品有查種族性別（ClientStore.cs:55-60），一般穿戴沒有，兩處不一致。
2. 能力值管線只認 16 種 BaseParam（PlayerStatPipeline.cs 的 ParamName 與 12/13）。耐久 0 的裝備仍然算數值（T3：0% 時裝備不再提供屬性）。套裝/特殊加成（ItemSpecialBonus）完全沒套用。沒有 ItemLevel/BaseParam 上限、沒有魔晶石。
3. 「hq 欄位」不等於 HQ。Item 表的 BaseParamSpecial 依 ItemSpecialBonus 決定語意：1 = HQ 加成（6709 件）；2 套裝效果 388、4 神應效果 135、6 等級限制套裝 94、8 一件。非 HQ 語意的 617 件（如牙兵/甲兵/鬥兵利劍 id 1618-1620，Lv22，series 1/2/3）其 hq 欄位實際是套裝加成。目前 items.json 把它們都放在 `hq`，若這些物件被標 HQ 會被誤加。
4. 沒有 CanHq 欄位進 ItemRow（ItemCatalog.cs:11-22），RulesAdd 不檢查 CanHq：任何物件都可以被 grant 成 HQ。起始武器 2055/1995/1749 的 CanHq 都是 false（T1）。
5. 外觀：換裝時 ModelEquip 會送，但染色（stain）和投影（glamour）永遠是 0（inventory_flow.py:143-147；ip.item_info 有 glamour/stains 欄位卻從未填）。同伴外觀為「冒險者通用外觀＋該職業武器」，companionLook 的 gear 在 THM Lv5 為空 `{}`（只有主副手），不隨等級穿防具；同伴不用自己的裝備數值（Companions.cs:27「mirror-leader」）。
6. 推薦裝備（IC-GEAR-1）有填滿配飾（耳頸腕戒×2，Lv1 起 11 格），但 Lv30 含 rarity 7（乙太…，任務獎勵不可交易）物件，且 Lv1/Lv10 用「新秀…」等 ilvl 5、全 1 點屬性的配飾（INT 皆為 1）。排序問題已在 work/lane-dmg-research/findings.txt。

## 1. 格位與 EquipSlotCategory
T1：EquipSlotCategory 25 列，表見 data/equip_slot_category.tsv（欄 0..13 = 主手、副手、頭、身、手、腰、腿、腳、耳、頸、腕、戒（右）、戒（左）、靈魂水晶）。
- 戒指（row 12）同時佔欄 11 與 12，數值 1/1：表示「兩個戒指格都可放」，不是兩格同時佔用。程式以 `row.Slots.Contains(eslot)` 判斷（ClientInventory.cs:248），測試 rings_go_to_either_ring_slot… 已有。
- 雙手武器 row 13：主手 1、副手 −1（封鎖副手）。row 14（主手＋副手皆 1，例如雙持類）本機只有少量；程式以 Blocked 表處理，TwoHanded 只看 slot0 + blocked1。
- 身體類封鎖：row 15 封頭；row 16 封手/腿/腳；row 19 封頭手腿腳；row 20 封手腿；row 21 封腿腳；row 22 封手；row 23 封腿（表 data/equip_slot_category.tsv）。程式行為（EquipInto:252-266）：穿封鎖別人的物件時，被封鎖格上的物件移到來源格/兵裝庫/背包（implementation_choice，原版行為未驗證）；已有 e13-i3 實機證據（陸行鳥套裝）。
- 腰帶：Item 表 0 件（slot 5 = 0 items），程式保留 slot 5 與 3204 容器，與 T3「Waist unobtainable」一致。
- 裝備格數量：本機 12820 件裝備，主手 3374、副手 584、頭 1667、身 1653、手 1168、腿 1316、腳 1320、耳 467、頸 406、腕 394、戒 449、靈魂水晶 22。
- 靈魂水晶：cjc 限定該職業，`lvEquip` 30（青魔 1）。程式靈魂水晶走一般 EquipInto（ClassJobCategory + 等級）。
缺口：無。待查：第二枚戒指的唯一性（見 4）。

## 2. 配飾
- 配飾（耳頸腕戒）Lv≤50 本機：耳 323、頸 263、腕 251、戒 306 件；其中有主屬性（STR/DEX/INT/MND）者 178/184/189/210。**許多 ARR 配飾沒有主屬性**，只有耐力與副屬性，與 findings.txt 一致。
- 管線：Compute 對所有裝備走同一迴圈，配飾的 Params 與 DefPhys/DefMag 都計入（PlayerStatPipeline.cs 迴圈）；因此配飾有計入。注意配飾有防禦值（耳 201、頸 161、腕 157、戒 208 件）也被加進 Defense。
- 武器傷害只取 slot 0 的 phys/mag；副手盾的格擋率/格擋力（Item.BlockRate/Block）未用。
- 推薦裝備生成器（work/item-data/build_all.py）依 IC-GEAR-1 填滿 11–12 格：確認 THM Lv1/10/30/50 的耳頸腕戒×2 都有物件（輸出見對話稿，來自 starter-and-progression.json）。缺陷：排序不依主屬性（findings.txt 2）；Lv1 配飾來自「新秀」系列 ilvl 5。
- 未計入的 BaseParam（出現在裝備上）：70 作業精度 924、71 加工精度 1039、72 獲得力 404、73 鑑別力 418、10 GP 152、11 CP 202、68 裝備損耗耐性 32、各種異常耐性、55/56 主/副狀態修正（5 件）。生產採集屬性對戰鬥無效，可略；耐性類目前遊戲內也只有少數效果，待查；5 件 55/56 需查 BaseParam 56「副狀態修正」語意（待查，不要假設）。
- 起始物：Lv1 配飾不是遊戲起始給予（起始只有種族衣服＋職業武器，StarterGear.cs 註明「四個起始戒指」缺口）。

## 3. 品質與稀有度
- Rarity（T1，裝備）：1 白 8016、2 綠 2041、3 藍 1621、4 紫 654、7 粉（Item 表值 7）488。rarity 4 全為不可交易＋唯一；rarity 7 全為不可交易，ilvl 平均 35（多為任務/活動獎勵，如乙太…系列）。顏色對應為 INF（1 白、2 綠、3 藍、4 紫、7 粉），需用戶端畫面確認，伺服器不送顏色（由用戶端依 Item 表決定）。
- CanHq：裝備 6248/12820，其中 Lv≤50 的 3733/9299。有 hq 欄位但 CanHq=false 的 1079 件（多為套裝/其他特殊加成，見摘要 3）。CanHq=true 且沒有 hq 加成清單的：0。
- HQ 加成數值（T1）：Item.BaseParamSpecial0..5（欄 73-84），常見為 +HQ 的副屬性、物防/魔防、武器的 12/13（武器傷害 1770 件）、盾 17/18。HQ 加成與 NQ 合計對照 ItemLevel×百分比上限：12397 筆 OK，95 筆超過（舍入或特例）。樣本 data/hq_sample_rows.json。例：起始杖 2055 NQ WD8、HQ 額外 +1/+1，但 CanHq=false（表示遊戲裡不會出現 HQ 版）。
- 用戶端編碼（程式註記 REFERENCE/INF）：ItemInfo +0x10 item id + 1,000,000 為 HQ、+0x20 flags bit0（inventory_flow.py:23-24, 86-94）。TC 實測未確認，標示 INFERRED。
- 旗標：IsUnique 5000/12820（含大量白裝）、IsUntradable 7581、IsIndisposable 65。Add 對 Unique 已檢查（ClientInventory.cs:329，含已穿戴），丟棄對 Indisposable 已檢查（:204）。賣店/交易對 Untradable 已檢查（RunService.Quests.cs:247）。
- 未建模（僅記錄）：DyeCount（0:7604、1:3015、2:2201 件裝備）、IsCrestWorthy 2266、IsCollectable 4、AetherialReduce 0、Desynth 欄、ItemGlamour>0 12797、IsGlamorous 12692/12820、ItemSeries>0 635、MaterializeType>0 12765、SubStatCategory≠0 493（488 件 rarity 7 為 1）。
- 耐久/精神結合：Condition 預設 30000，陣亡 −600（2%），底限 0（RunService.Items.cs:166-185，T3 2%）。精神結合欄位恆 0（item_info 參數有但未用）。

## 4. 穿戴限制
| 規則 | 原版（來源） | 本機資料 | 伺服器現況 | 缺口 |
|---|---|---|---|---|
| ClassJobCategory | T1 Item.ClassJobCategory | ClassJobCategory 206 列；items.json cjc | EquipInto:250 對當前職業 UsableBy | 已做（只看「目前職業」；同職業類別含基礎職與進階職） |
| 等級 | T1 Item.LevelEquip | lvEquip | EquipInto:251 | 已做；等級同步時 LevelEquip 的判斷（以同步後等級還是原等級）未查 |
| 種族/性別 | T1 Item.EquipRestriction → EquipRaceCategory（20 列，10 欄=8 族＋男＋女；row2 無女=男限定 150 件、row3 女限定 149 件，row4-19 為各族性別限定，各 4 件） | 有 | 只有商城（ClientStore.CanEquip）；EquipInto 沒有 | 缺：穿戴時應拒絕（用戶端會自己擋，但伺服器不得依賴） |
| 國防聯軍 | T1 Item.GrandCompany（0:12279、1:180、2:180、3:181） | gc | 未檢查 | 缺（需 GC 隸屬資料；目前專案無聯軍狀態，待查是否要做） |
| PvP | Item.IsPvP / RequiredPvpRank | 本機裝備皆為 0 | — | 無需處理（0 件） |
| 唯一 | IsUnique | 有 | Add 層擋（持有即拒絕），所以不會有兩個同戒指 | 已涵蓋；任務獎勵遇到重複時的行為待查（RunService.Quests.cs:125 取 Add 結果，需確認拒絕後提示） |
| 職業水晶/武器改職 | 武器決定職業 | 有 | WeaponClassChangeTarget（只切已解鎖職業） | 已做（CNJ→THM 待擁有者點擊） |
| 耐久 0 | T3：屬性失效 | Condition 已存 | 管線不看 Condition | 缺 |
| 戰鬥/副本中換裝 | 原版戰鬥中不可換裝（T3，INF） | — | 只有 career-change-during-run 擋非 field run | 待查：戰鬥中換裝是否要擋 |
| 用戶端自己的檢查 | 用戶端會依 Item 表灰掉不可穿物件（INF，未量測） | — | — | 實機確認（見點擊清單） |

## 5. 加成與上限
- 上限公式（T1 資料＋INF 對應）：上限 = ItemLevel 表（欄 = BaseParam id − 1）× BaseParam 各部位百分比 / 1000。部位欄：4 單手、5 副手、6 頭、7 身、8 手、9 腰、10 腿、11 腳、12 耳、13 頸、14 腕、15 戒、16 雙手；組合欄（身＋頭 220、身＋手腿腳 440、腿＋腳 220、頭身手腿腳 525 等）由加總驗證（INF）。表：data/stat_cap_by_ilvl_1_130.tsv、data/stat_cap_secondary_by_ilvl_1_130.tsv、data/baseparam_slot_percent.tsv。
- 驗證：以上公式對 NQ 數值，頭/身/手/腿/腳類 0 件超過，配飾 1-5 件超過（舍入），單手/副手/雙手武器有少量超過（盾與小數值；武器 max ratio 1.10-2.00，數值小所致，INF）。HQ 合計 12397 OK/95 超。
- 管線不套用上限（PlayerStatPipeline.cs 註解承認）。對 ARR 裝備影響小；魔晶石實作時才需要。
- 魔晶石（T1/T3）：Item.MateriaSlotCount：0 槽 8279、1 槽 1446、2 槽 3022、3 槽 57、4 槽 16；IsAdvancedMeldingPermitted 4182。Materia 表 1410 列（欄 0-9 為 grade 對應 Item id 例 Materia 1 = 5724-5727 前四級）、MateriaGrade 12 列（價/成功率欄）、MateriaJoinRate 10 列（一般品質 80/40/20/10，HQ 90/48/28/16 等，T1）。Overmeld（T3）：高階合成需任務，失敗銷毀魔晶石；副屬性受部位上限限制；基礎屬性 STR/VIT/DEX/INT/MND 不能用魔晶石增加（T3，現行）。伺服器：無任何魔晶石資料結構（ItemStack 無槽資料）。
- 食物/藥水：已實作（FoodOf），略。
- 套裝/特殊加成：ItemSpecialBonus 11 列（2 套裝效果、4 神應效果、6 套裝（等級限制）、7 優雷卡、8 天佑女王、9 新月島）。本機 618 件非 HQ 語意（ARR 等級≤50 的有 4811 件列 setBonus，但絕大多數是 kind 1=HQ）。規則（需幾件、與 ItemSeries 的關係）未查證，待查：官方指南/灰機維基；不要假設。
- 等級同步：管線以場上角色等級計算（Program.cs:2470-2482），沒有裝備 ilvl 同步（T3：副本內超過副本最大 ilvl 的裝備魔晶石停用）。對 ARR 內容多半 N/A，需查 ItemLevel sync 的屬性縮放規則（待查）。
- 耐久 0：T3 屬性失效；管線缺。

## 6. 外觀
- 模型：Item.ModelMain/ModelSub（u64）。武器 ModelEquip 原樣送 u64；防具/配飾用 `raw & 0xFFFF | variant<<16 | stain<<24`（inventory_flow.py:143-160；packet 解包 0x86b0bb 為 MEASURED，變體對應為 INFERRED）。
- 換裝送 ModelEquip（420，72 B，含 10 個防具 u32 與 10 個第二染色位元組）；PlayerSpawn 由 zone_c 在登入時用 inventory.equipped 穿衣（zone_c.py:501）。e13-i3 有畫面證據（身體/手/腳換裝）。
- 染色：Stain 表 129 列（RGB、名稱）；ItemInfo +0x3b 有 2 個 stain 欄，ModelEquip 有第二染色陣列，皆恆 0。裝備 DyeCount 0/1/2 → 7604/3015/2201 件。不做：缺資料結構。
- 投影：ItemInfo +0x28 glamour u32 恆 0。MirageStoreSetItem 528 列、MirageStoreSetItemLookup 1766 列（投影衣櫃套組）、Cabinet（時尚衣櫃相關）1048 列、Glasses 481（面飾，T3：面飾屬時尚配飾、不給屬性）、Ornament 52（背部時尚配飾）。T3：投影需要稜鏡、同格位、武器要同職業可用、7.4 起多數裝備放寬等級與職業。
- 可見性：沒有頭部顯示切換（visor/頭盔隱藏）、收納武器（sheathe）控制封包的實作（grep 無）。待查：這些對應的用戶端 ClientTrigger。
- 商城外觀（data/original-client/store/catalogue.json，638 項）：購買走 Inventory.Add（Hq 預設 false），種族性別限制已檢查，外觀品大多是防具（身/腿/腳/頭/手）且 CanHq 為 false（樣本統計）。這些外觀品穿上後同時也是有屬性的真裝備；商城設計若只想給外觀，需決定是否改為投影用途（待設計，非資料問題）。
- 同伴：外觀為通用冒險者＋職業武器（bridge_front.py:187-224，Companions.cs:27）。等級升高不換防具；玩家換裝不影響同伴。

## 7. 取得一致性
- 商店：shops.json 只給 NQ（無 HQ）。商店物件的 Rarity/Unique 旗標在 Add 檢查。
- 任務獎勵：quest-rewards.json 的 1538 筆裝備獎勵 `hq` 旗標全為 false（本機 ARR），RunService.Quests.cs:125 使用 `Add(inv, id, count)` 沒傳 hq，一致。可選獎勵（OptionalItemReward）要玩家選一件，伺服器是否做選擇 UI：待查（任務系統另有文件）。
- 副本寶箱/怪物掉落：loot.json（社群資料，無機率），IC-DROP-1 預設機率；掉出的裝備走 Add 進對應兵裝庫（ClientInventory.cs:318-346，implementation_choice）。
- 兵裝庫容器：已量測大小（35/50/25）。
- 儲存套裝（GearSet）：本機未見實作（grep 無）；待查：用戶端裝備套裝視窗的封包。

## 8. 修正清單（優先序）
### (a) 影響擁有者現在看到的數字
1. EquipInto 增加 EquipRestriction（種族/性別，用 EquipRaceCategory 表，ClientStore.CanEquip 已有實作可共用）。
2. 能力值管線依 Condition：耐久 0 的裝備不計屬性（含防禦與武器傷害）；EquippedPiece 補 Condition 欄；陣亡扣耐久後重算。
3. 區分 HQ 與其他特殊加成：build_all.py 依 ItemSpecialBonus 把 BaseParamSpecial 拆成 `hq`（kind 1）與 `special`（kind 2/4/6/7/8/9）；ItemRow 補 CanHq；Add/Grant 對 CanHq=false 的物件強制 Hq=false。
4. 套裝效果（kind 2、6，約 482 件，含 GC 武器防具）：先查規則（官方指南/灰機）再做，查不到才標待查，不要假設件數與數值。
5. 能力值套用 ItemLevel×部位百分比上限（為魔晶石做準備；ARR 裝備可先只做檢查，不改數值）。
6. 重算 IC-GEAR-1 推薦裝備：依職業主屬性排序（已有 findings），排除 rarity 7 任務獎勵（或標明來源），配飾優先有主屬性者。
### (b) 影響擁有者看到的外觀
1. 同伴穿與等級對應的防具（companionLook gear 目前為空，Lv5 以上只有武器）；資料來源用推薦裝備的模型（ModelMain u32，打包規則已 MEASURED 解包端）。
2. 染色：ItemStack 存 2 個 stain id，送 ItemInfo +0x3b 與 ModelEquip 第二染色；先決定是否要做染劑物品。
3. 頭部/武器顯示切換：先找 ClientTrigger（待查）。
### (c) 之後的系統
- 魔晶石鑲嵌（Materia/MateriaGrade/MateriaJoinRate 表齊備；需 ItemStack 槽資料、用戶端視窗封包）。
- 投影衣櫃/投影塑板（MirageStoreSetItem、Lookup 表齊備；需稜鏡與用戶端封包）。
- 國防聯軍裝備限制、儲存套裝、精神結合、等級同步 ilvl 縮放、時尚配飾（Glasses/Ornament）。

## 9. 擁有者點擊檢查
1. 開角色視窗，確認左下「物品等級」數字與穿戴的 12 格平均相符（雙手武器算兩格；程式為 implementation_choice，原版算法未讀）。
2. 把一件有「種族/性別限制」的裝備（例如 EquipRestriction 為 2 或 3 的 牙兵/甲兵/鬥兵 類以外的活動品，若手上沒有可略）放進兵裝庫並嘗試穿戴：用戶端應灰掉；若能穿上，記為缺口 (a)1。
3. 穿上雙手武器（牧杖 1995 類），確認副手格被清空且副手物件回到兵裝庫；再把盾拖到副手格，應被擋。
4. 穿上陸行鳥套裝（身體封鎖手腿腳）：手/腿/腳格應被清空，物件進兵裝庫（e13-i3 已實證）。
5. 兩枚不同戒指分別拖到兩個戒指格都能穿；試著拖第二枚同一件（Unique）：背包應不可能有兩件（取得就被拒）。
6. 穿上 Lv30 推薦裝備後看 INT/耐力/物防是否與裝備說明加總一致（配飾也要算）。
7. 陣亡一次：裝備耐久 −2%；若讓某件到 0%（測試輔助），確認屬性應減少（目前不會，缺口 (a)2）。
8. 換身體裝備後看自己角色外觀與（隊友/同伴）外觀：自己會變、同伴不會（缺口 (b)1）。
9. 穿上有 HQ 標記的物件（若有），看屬性是否多出 HQ 加成；非 HQ 物件不應有。
10. 商城買一套外觀：確認種族性別不符的件被拒，符合的能穿，名稱/顏色與 TC 表一致。

## 10. 協調者追加：Lv70 學者向量（work/lane-research/stat-vector-lv70-sch-il350.md）
### 10.1 HP 38680 能否由 VIT 2487 重現
- 管線目前**做不到**：`levels` 表只有 Lv1-50 加 referenceLevels 的 50、90（level-health.json），`Knows("SCH",70)` 為 false，CurrentStats 回 null；且 Program.cs:2470 把等級夾在 1..50。Lv70 沒有輸入值。
- 用 T3 planner 的 Lv70 列（MAIN 292、SUB 364、DIV 900、LevelHP 1700、K 其他 14.0，work/lane-research/answers.md 第 30 行）代入 SCH（HP 係數 105）：floor(1700×1.05)=1785，floor((2487−292)×14.0)=30730，合計 **32515，不等於 38680**（差 6165）。
- 若要剛好得 38680，需要：LevelHP 1700 時 K≈16.81（落在 planner 14.0 與 Akh Morning 4.x 21.5 之間，不等於任何已知來源）；或沿用管線的比例規則 K=11.2×LevelHP/1400 時 LevelHP≈2078（K≈16.6）。兩者都無來源，不要硬湊。
- 解釋候選（INF，未驗證）：截圖版本與 planner 的 7.x 不同（陸服/較舊版 Lv70，裝備屬性尺度不同；向量檔也標「版本不明」），或 VIT 含未列出的加成。要先確認截圖的版本，才能決定它是不是 7.3 的檢查點。
- Lv90 WHM 檢查點不受影響：floor(3000×1.05)+floor((406−390)×24.3)=3150+388=3538，維持成立。
- 結論：在查清版本前，Lv70 列不要寫進 level-health.json；把這個向量標為「版本待確認的反例」。
### 10.2 平均品級
- 截圖：11 個裝備格（主手、頭、身、手、腿、腳、耳、頸、腕、戒×2）＋靈魂水晶，無副手、無腰帶；平均 350 只給了總和結果，無法從截圖反推各格。
- 原版算法（T3 慣例，INF，未在 TC 用戶端讀取）：所有裝備格（含副手）品級總和除以 12，不含靈魂水晶與腰帶；主手為雙手武器（EquipSlotCategory 欄 1 = −1，即封鎖副手）時主手算兩次。學者的魔導書屬此類：本機 ui 分類 96/97/98 的主手（共 270 件）全部 `blocked` 含副手，所以學者「無副手」仍以兩倍主手計。
- 我們的實作（RunService/ClientInventory.cs:120-130）：12 格 [0,1,2,3,4,6,7,8,9,10,11,12]，雙手主手加一次、空格算 0、下取整、/12，經 ActorControlSelf 521 送出。與上述慣例一致，但程式註解已標 implementation_choice，原版算法沒有量測。
- 差異點待查：下取整 vs 四捨五入；無雙手武器且副手空的職業（例如單手劍無盾）是否把副手算 0（我們算 0）。可驗證法：請擁有者在學者截圖處用同一組 ilvl 列出 12 格數字，或在遊戲裡只脫下一件裝備看平均如何變。
### 10.3 AP/魔法威力規則
- 管線（PlayerStatPipeline.cs 結尾）：AttackPower=STR、AttackMagicPotency=INT、HealingMagicPotency=MND，三者**對所有職業固定**，與截圖不符：治療職的「攻擊魔法威力」在截圖為 2604 = MND，我們會送 INT（309）。
- 截圖：物理攻擊力 264 = STR（力量 264）；攻擊魔法威力 2604 = 治療魔法威力 = MND（治療職）。所以規則應為：AP = 職業主屬性中的物理者；攻擊魔法威力 = 該職業的主屬性（INT 職＝INT、治療職＝MND）；治療魔法威力 = MND。伺服器需改：`AttackMagicPotency = v[MainOf[job]]`（MainOf 已有 CNJ/WHM/SCH=MND，ACN/SMN=INT）。注意截圖的物理攻擊力 264 = STR 而 STR 非 SCH 主屬性，截圖只證明學者的 AP=STR；弓手/忍者等 DEX 職的 AP 是否為 DEX 需另查，目前管線對所有職業都送 AttackPower=STR（INF 缺口）。
- 其餘截圖衍生：直擊/技能速度/堅韌 364 = Lv70 SUB（符合管線的 SUB 起始值規則）；信念 1347、暴擊 1693 高於 SUB 表示含裝備；精神 2604 相對 INT 309 顯示治療職的主屬性模型正確；信仰 795 對應 PIE 欄位（管線有 PIE）。
