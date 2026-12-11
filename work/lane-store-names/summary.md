# lane-store-names：278 列無名稱商城項目

由 `build.py` 產生（唯讀；可重跑）。名稱一律為「新製作」，非原版文字。

## 結論

- 列數：278；TC Item 列存在但**全部欄位為 0／空白**：278 列（無名稱、圖示、EquipSlotCategory、模型、UICategory、ItemAction）。→ 以現狀 **可直接使用：0**；不可直接使用：278。
- 全部 278 列仍被 FittingShopItemSet／FittingShopCategoryItem 引用（類別 1101–1105 生活 50–90 級時裝＋2251；其中 6 列在類別 2051）。MirageStoreSetItem／Lookup 命中：{'MirageStoreSetItem': 0, 'MirageStoreSetItemLookup': 0}。
- 套裝名稱（TC 表）均為「○○套裝複製品」：272 列可由套裝名稱推得原版系列。
- 可命名：272（high 272、medium 0）；缺口：6。
- 其中原版對應件的圖示＋模型都在本機索引：272 / 272（`usableViaOriginalClone`；代表若伺服器／記憶體補表把空白列填成原版件的圖示、部位與模型即可顯示，**尚未在用戶端驗證**）。

## 推導規則

1. 套裝名「{系列}套裝複製品」（FittingShopItemSet col6）→ 系列前綴；套裝欄位 0–4 依 TC 已命名的 5 件套主流順序（頭／身／手／腿／腳，124 套驗證）對應部位。
2. 在 TC Item 表找前綴相同、同部位、名稱不含 大師／時尚／改良型／賜福／專家／複製 的基礎件＝原版件。
3. 名稱＝原版件名＋「（複製品）」，沿用 TC 對複製品的命名（TC 已有 804 件，例：無鋒劍柯塔納（複製品））。標示 新製作。
4. 其他語言名稱：證據包沒有任何其他語言的物品名稱表（見 names.json evidencePack），故來源語言＝TC 原版系列名，未使用外部資料。

## 類別

- life 50-90 / 生活50級時裝：53
- life 50-90 / 生活60級時裝：55
- life 50-90 / 生活70級時裝：54
- life 50-90 / 生活80級時裝：55
- life 50-90 / 生活90級時裝：55
- unnamed-category-only / -：6

## 範例

- 14984 → 木匠頭巾帽（複製品）（Replica set '木匠套裝複製品' (TC) -> original series prefix '木匠'；原版件 2920 木匠頭巾帽；high）
- 14985 → 木匠長外衣（複製品）（Replica set '木匠套裝複製品' (TC) -> original series prefix '木匠'；原版件 3229 木匠長外衣；high）
- 14986 → 木匠手套（複製品）（Replica set '木匠套裝複製品' (TC) -> original series prefix '木匠'；原版件 3706 木匠手套；high）
- 15086 → 園野護手（複製品）（Replica set '園野套裝複製品' (TC) -> original series prefix '園野'；原版件 10277 園野護手；high）
- 15087 → 園野工作褲（複製品）（Replica set '園野套裝複製品' (TC) -> original series prefix '園野'；原版件 10278 園野工作褲；high）
- 15088 → 園野護膝靴（複製品）（Replica set '園野套裝複製品' (TC) -> original series prefix '園野'；原版件 10279 園野護膝靴；high）
- 43466 → 海洋專業專用工作手套（複製品）（Replica set '海洋專業套裝複製品' (TC) -> original series prefix '海洋專業'；原版件 35531 海洋專業專用工作手套；high）
- 43467 → 海洋專業專用工作褲（複製品）（Replica set '海洋專業套裝複製品' (TC) -> original series prefix '海洋專業'；原版件 35532 海洋專業專用工作褲；high）
- 43468 → 海洋專業專用工作靴（複製品）（Replica set '海洋專業套裝複製品' (TC) -> original series prefix '海洋專業'；原版件 35533 海洋專業專用工作靴；high）

## 缺口

- 21036：blank Item, only in unnamed 3-piece fitting sets [(1000406, '')] in category 2051 (Carbuncle gem set category); sibling sets 1000271/1000272/1000286 are 卡邦庫爾-綠/黃/紅寶石 (髮箍/外套/長靴/耳墜) but nothing in the checked tables names these six ids
- 21037：blank Item, only in unnamed 3-piece fitting sets [(1000406, '')] in category 2051 (Carbuncle gem set category); sibling sets 1000271/1000272/1000286 are 卡邦庫爾-綠/黃/紅寶石 (髮箍/外套/長靴/耳墜) but nothing in the checked tables names these six ids
- 21038：blank Item, only in unnamed 3-piece fitting sets [(1000406, '')] in category 2051 (Carbuncle gem set category); sibling sets 1000271/1000272/1000286 are 卡邦庫爾-綠/黃/紅寶石 (髮箍/外套/長靴/耳墜) but nothing in the checked tables names these six ids
- 21039：blank Item, only in unnamed 3-piece fitting sets [(1000407, '')] in category 2051 (Carbuncle gem set category); sibling sets 1000271/1000272/1000286 are 卡邦庫爾-綠/黃/紅寶石 (髮箍/外套/長靴/耳墜) but nothing in the checked tables names these six ids
- 21040：blank Item, only in unnamed 3-piece fitting sets [(1000407, '')] in category 2051 (Carbuncle gem set category); sibling sets 1000271/1000272/1000286 are 卡邦庫爾-綠/黃/紅寶石 (髮箍/外套/長靴/耳墜) but nothing in the checked tables names these six ids
- 21041：blank Item, only in unnamed 3-piece fitting sets [(1000407, '')] in category 2051 (Carbuncle gem set category); sibling sets 1000271/1000272/1000286 are 卡邦庫爾-綠/黃/紅寶石 (髮箍/外套/長靴/耳墜) but nothing in the checked tables names these six ids

## 提醒

- 名稱空白的是 Item 列本身；用戶端要顯示名稱／圖示／裝備需在記憶體補 Item 列（未驗證，亦未決定欄位來源是否直接複製原版件）。
- 此 278 列同時存在 15000／15025／28021 三個空白列，因另有副本掉落來源已判定 keep-original-source，不在本批。
- 套裝的選取（原版件 vs 時尚版）有歧義時用基礎件；若實機核對發現複製品其實對應「時尚」版外觀，僅需改 MOD 規則重跑。