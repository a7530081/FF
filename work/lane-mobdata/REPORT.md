# lane-mobdata REPORT（2026-12-08）

## 結論（先看這裡）
1. **Garland 公開 mob 文件沒有怪物技能（Action）清單**，也沒有 HP。2735 份已抓文件的鍵集合只有：`name,id,zoneid,lvl`、選填 `quest,coords,drops`（`gt.js` 的 mob 範本也只讀這些加 `currency/instance`）。任務書中「Garland 的 Actions 清單覆蓋完整」在這個公開端點上**不成立**（可能存在於 garlandtools.cn 或其他端點，未驗證；該站不在本次允許清單，未抓取）。`mobs-arr.json` 的 `actionIds` 因此一律為 `null`＋原因，不是空陣列。
2. **Gamer Escape：0 頁取得。** 內建瀏覽器開 `ffxiv.gamerescape.com/wiki/Wild_Hog` 停在 Cloudflare「正在執行安全驗證」頁，等待約 30 秒仍為 403 驗證頁；依規定不點擊、不重試、不繞過，已停用該來源。（`docs/research-sources.md` 也記載此類站台要使用者先在內建瀏覽器通過驗證才可讀。）
3. **id 假設成立**：Garland mob id = `BNpcBase × 10^10 + BNpcName`。
4. **HP**：專案 v5 表與本機觀測基準值相差 ≤2%（Lv20/30/40 都吻合），所以 Lv20/30/40 殺得慢**不是 HP 表造成**。
5. **青魔法教學怪物：用 Action 清單解出的新增數 = 0**（資料不存在）。提供 Garland 名稱→id→TC 名稱的候選＋證據包同名 Action 施法者命中，皆標為候選。

## 1. id 假設驗證
方法：不靠翻譯判斷，用專案既有的 16 個野外領地 spawn 檔（`data/original-client/spawns/*.json`，BNpcBase／BNpcName 來自 Sapphire 舊配置，名稱取自 TC 表）共 501 個（base,name,領地）群組，檢查 `base×10^10+name` 是否在 Garland `mob.json`。
- **501/501 全部存在**（0 缺）；Garland 區域 id 與領地 PlaceName id 相同 422/501（84%）；等級區間重疊 460/501（92%）。不一致的 79 列幾乎都是同一 (base,name) 在多個區域出現，而 Garland 每個 id 只記一個區域（例：水元精 59/56 在 134 領地等級 10–13，Garland 只記 區域33 Lv44）。因此 **Garland 的 zone/level 僅是代表值，不可當完整分佈**。
- 全部 Garland 5139 列的 BNpcName／BNpcBase **皆存在於 TC 7.3 表**（版本漂移：名稱缺 0、基底缺 0，雖然 Garland 資料為 7.5）。
- 20 列抽樣（TC 顯示名取自本機 TC `BNpcName`，英文取自 Garland；語意皆吻合；詳見 `idtable.md`，完整 501 列在 `idcheck.json`）：

| # | Garland id | base | name | TC 顯示名（TC 表） | Garland 英文名 | 專案領地(PlaceName) | Garland 區域 | 專案等級 | Garland 等級 |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 3470000000417 | 347 | 417 | 碼頭溝鼠 | Wharf Rat | 134(30) | 30 | 0–2 | 1 - 2 |
| 2 | 1180000000405 | 118 | 405 | 小曼德拉草 | Tiny Mandragora | 135(31) | 30 | 5–8 | 5 - 7 |
| 3 | 2010000001826 | 201 | 1826 | 第二大隊魔導先鋒 | 2nd Cohort Vanguard | 137(32) | 32 | 50–50 | 50 |
| 4 | 7730000002539 | 773 | 2539 | 海蛇強攻兵 | Drowned Raider | 138(33) | 33 | 48–48 | 48 |
| 5 | 360000000296 | 36 | 296 | 蜂甲蟲 | Bumble Beetle | 139(34) | 34 | 20–24 | 20 - 24 |
| 6 | 420000000227 | 42 | 227 | 清道盲頭蟹 | Yarzon Scavenger | 140(42) | 42 | 22–22 | 22 |
| 7 | 7350000000246 | 735 | 246 | 蜥蜴人刺殺者 | Amalj'aa Impaler | 141(43) | 43 | 6–6 | 6 |
| 8 | 210000001198 | 21 | 1198 | 破壞小頑童 | Vandalous Imp | 145(44) | 44 | 16–16 | 16 |
| 9 | 3630000000331 | 363 | 331 | 骸旅團鬥舞兵 | Corpse Brigade Knuckledancer | 146(45) | 45 | 28–28 | 28 |
| 10 | 2000000000269 | 200 | 269 | 魔導先鋒 | Magitek Vanguard | 147(46) | 46 | 49–49 | 49 |
| 11 | 200000000020 | 20 | 20 | 屍鬼 | Magicked Bones | 148(54) | 54 | 13–13 | 13 |
| 12 | 1330000000115 | 133 | 115 | 風元精 | Wind Sprite | 152(55) | 32 | 40–44 | 30 - 34 |
| 13 | 240000000024 | 24 | 24 | 樹妖 | Treant | 153(56) | 56 | 36–39 | 36 - 39 |
| 14 | 90000000009 | 9 | 9 | 靈蛛蠍 | Miteling | 154(57) | 57 | 3–4 | 2 - 4 |
| 15 | 1160000000663 | 116 | 663 | 鳥人恐懼術士 | Ixali Fearcaller | 155(63) | 63 | 30–37 | 30 - 37 |
| 16 | 7240000000650 | 724 | 650 | 魯莽異端者 | Daring Harrier | 156(67) | 67 | 45–45 | 45 |
| 17 | 7560000000562 | 756 | 562 | 地靈採石員 | Kobold Quarryman | 180(350) | 350 | 41–44 | 41 - 44 |
| 18 | 590000000056 | 59 | 56 | 水元精 | Water Sprite | 134(30) | 33 | 10–13 | 44 |
| 19 | 3060000000129 | 306 | 129 | 螢火蟲 | Firefly | 135(31) | 33 | 11–11 | 19 |
| 20 | 550000001821 | 55 | 1821 | 第二大隊劍鬥士 | 2nd Cohort Hoplomachus | 137(32) | 32 | 49–49 | 49 |

## 2. 覆蓋數字（`mobs-arr.json`，2735 列）
- 範圍：Garland 5139 列中，等級上限 ≤50 的 2558 列＋等級為「??」且區域屬 ARR 大區（拉諾西亞／黑衣森林／薩納蘭／古拉巴尼亞(25)／摩杜納）的 177 列；每列皆已抓到單獨文件（快取在 `raw/mobdocs/`，0 失敗、0 個 id 不符、0 壞 JSON）。
- 全部 2735 列 BNpcName、BNpcBase 都在 TC 7.3 表，`tcDisplayName` 一律取自 TC 表（不使用 Garland 名稱作顯示）。
- 區域→領地：Garland zone id 等於 PlaceName id（以 31/32/33/42/54/57/63/67/350 驗證）；一個 PlaceName 對多個 TerritoryType，全部列在 `territoryTypeCandidates`，並標 `hasSpawnFile`（專案有 spawn 檔者，例 PlaceName 33 → 138）。2735 列皆有至少一個候選，1578 列的區域有專案 spawn 檔，其中 1469 列有等級資料。
- 與專案現有 spawn 群組的交集：437 列（`inProjectSpawnFiles`）；其餘為專案尚未使用的 Garland 候選怪。
- 座標：334 列有 `coords`（**單一地圖標點** `[x,y,z?]`，第三值意義未驗證；不是重生點清單，勿當 spawn 位置，位置仍以專案 spawn／Level 資料為準）。掉落：523 列有 `drops`（物品 id；Garland 物品 id 未與 TC Item 表對過）。
- `quest:1` 出現在 2174 列：Garland 內部旗標（gt.js 排序時把有 quest 的同名項排後），語意未驗證，不要當「任務怪」使用。
- `actionIds`：全部 `null`（Garland 無此資料）。無 `instance` 欄位。

## 3. HP（細節見 `hp-by-level.md`／`hp-by-level.json`）
| 等級 | v5 表 | 觀測基準（眾數，野外領地，Mappy 系） | 差異 |
|---|---|---|---|
| 10 | 190 | 192 | +1% |
| 20 | 420 | 413 | −1.7% |
| 30 | 780 | 780 | 0% |
| 40 | 1600 | 1601 | 0% |
| 50 | 2590 | 2589 | 0% |
來源層級：本機社群觀測（Mappy 來源系，與專案現行表同一來源系，不獨立、非台服驗證）；Gamer Escape 參考 HP 未取得。另：Lv1 觀測 44（v5=40，+10%）。有些等級的眾數是倍率檔（例 Lv35 6100=1220×5），需依 BNpcBase 階級分群，倍率歸屬為推測。

## 4. 青魔法教學怪物（`blu-teachers.json`／`blu-teachers.md`）
- 124 法術中：n/a（起始／圖騰）14、lane-blu 已有 medium/high 解出 53、僅候選 53、無候選 4（油性分泌物 Giggling Gigantoad、水脈詛咒 Sai Taisui、陸行鳥隕石 Courser Chocobo、刺陣 Long-tailed Armadillo——其英文名在 Garland mob 清單找不到完全相同的列，原因未查明（其中油性分泌物為 ARR 西薩納蘭 Lv24））。
- **本次以「怪物 Action 清單」新解出的教學怪物：0**。新增的是候選對照：每個英文教學怪名稱 → Garland id（拆出 BNpcBase／BNpcName）→ TC 顯示名、區域、等級（例：怒髮衝冠 Wild Boar → `150000000016` 狂野疣豬 Lv18–21 黑衣森林東部林區，與法術的 E. Shroud 教學地相符；懸賞專屬 Angry Sow 不在 Garland 清單）。
- 證據包（BossMod／cactbot／Aho 三表）中，對尚未解出法術的「同名 Action id」（取自 lane-blu 的 action-name-matches.json）共 367 筆命中（多屬 Masked Carnivale 的施法者，噪音高），僅供人工核對，未採用。

## 5. 缺口與下一步
- 怪物技能清單：Garland 公開端點沒有；需另找來源（garlandtools.cn、Gamer Escape 需使用者先在內建瀏覽器通過驗證、ff14.huijiwiki 需同樣驗證、或 BossMod／cactbot 證據包）。
- 官方 HP：未取得；本機觀測 Lv1–50 已足夠對表。
- Garland 區域／等級僅單一代表值；多區域怪的完整分佈仍須用專案 spawn 檔。
- 掉落物品 id 未對 TC Item 表驗證。

## 6. 端點（皆為 GET JSON，無需帳號）
- `https://www.garlandtools.org/db/doc/browse/en/2/mob.json`（5139 列：`i,n,l,z`）
- `https://www.garlandtools.org/db/doc/mob/en/2/<id>.json`（`mob{name,id,zoneid,lvl,quest?,coords?,drops?}`＋`partials` 物品）
- `https://www.garlandtools.org/db/doc/action/en/2/<id>.json`（單一技能：名稱、說明、等級、施法／冷卻、職業；**不含使用者怪物**）
- `https://www.garlandtools.org/db/doc/browse/en/2/action.json`（技能索引）
- `https://www.garlandtools.org/db/doc/core/en/3/data.json`（`locationIndex`：區域 id→名稱／父區／weatherRate；無座標邊界）
- 不存在：`doc/zone/...`、`doc/mob/en/3/...`（404）。檔案路徑規則見站台 `js/gt.js` 第 487 行 `doc/<type>/<lang>/<version>/<id>.json`。

## 7. 建議加入 docs/research-sources.md 的段落
> **Garland Tools 怪物清單（2026-12-08 取得，lane-mobdata）。** `https://www.garlandtools.org/db/doc/browse/en/2/mob.json` 與逐筆 `doc/mob/en/2/<id>.json` 為公開 JSON（資料為國際版 7.5）。mob id = `BNpcBase×10^10 + BNpcName`，已用專案 16 個野外領地 501 個群組驗證 501/501，且 Garland 5139 列的 BNpcName／BNpcBase 皆存在於台服 7.3 表（顯示名仍只取 TC 表，Garland 英文／簡中名不得顯示）。每筆只有一個代表區域（zone id = PlaceName id）、一個等級區間、可能一個地圖標點與掉落物品 id；**沒有怪物技能清單、HP 或完整重生點**。整理後資料在 `work/lane-mobdata/mobs-arr.json`（2735 列，ARR 野外等級 ≤50）。Gamer Escape 仍被 Cloudflare 驗證擋住（內建瀏覽器未通過），參考 HP 以本機 Mappy 系觀測代替：Lv10/20/30/40/50 = 192/413/780/1601/2589，與 monster HP v5 相差 ≤2%。

## 檔案
`mobs-arr.json`、`idcheck.json`（501 列）、`idtable.md`、`hp-by-level.md/json`、`blu-teachers.md/json`、`drift-all-browse.json`、`stats.json`、`raw/`（含 gt.js、index.html、core_data.json、mob.json、mobdocs/；視為不受信資料）、`tools/`（`fetch_mobs.py build_mobs.py hp_levels.py hp_md.py blu_teachers.py blu_md.py idtable.py` 等；用法見各檔頭，路徑以參數傳入；需用 `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`）。
