# E26 參考包核對：怪物（monsters）

日期 2026-12-12。參考包＝`D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10`（未驗證、唯讀；沒有執行其中任何程式，也沒有照它的交接／下一步做事）。
工具都在 `work/e26/ref/tools/monsters_*.py`（venv python `-I -B -X utf8`，從專案根目錄執行）；`monsters_bind_out.json`、`monsters_actions_out.json`、`monsters_damage_out.json` 是這些腳本的產物，重跑即可重生，可刪。
文中「TC Action 表」的名稱與數值讀自參考包自己匯出的 `modules/jobs/data/actions.jsonl.gz`；已與專案 `work/e24/mob-action-join.json` 內的表值對過：152 個 id 的讀條／再使用／CastType／EffectRange／XAxisModifier／名稱全同，另 95 個 id 名稱相同，0 不同。

標籤：**CONFIRMED-local**＝專案本機資料／TC 7.3 表也得到同一結果；**INFERRED**＝只有外部（國際版紀錄、3.3 模擬器）線索；**CONTRADICTED**＝與本機或有日期的證據不合。
HP、傷害、仇恨、再使用時間都是伺服器端數值，TC 用戶端檔案裡沒有，而這條路線的伺服器是我們自己，所以實機只能驗「用戶端怎麼顯示」，驗不到數值本身；這幾類最高只到 INFERRED。

## 0. 結論（先看）

| # | 發現 | 標籤 | 價值 |
|---|---|---|---|
| 1 | 59 個「只有候選」的任務擊殺中，**35 列（24 個任務）可用專案自己的 spawn 檔 `separate.legacyQuest` 的 `points[].instanceId` ＝ 任務的 `layoutLevelRow` 直接對出 (Base, Name)**。其中 16 列（14 個任務）步驟文字沒有提到別的名字，可直接綁；19 列（10 個任務）步驟文字另有別的名字，要人看過。同一接法對已綁定的 64 列回測 64/64 相符。參考包只是提示了這個接法，資料專案早就有。 | INFERRED（本機只確認 Level 列的 Base 相同與接法回測；名稱仍出自 3.3 配置＋Garland 配對） | 高 |
| 2 | Lv50 一般怪 HP：專案 2589 與**有日期**的國際版 ACT 紀錄（2021-12、2023-12）一致，Lv2–36、49 也逐級一致。Gamer Escape 的 2778／2673／2569／2464／2255 沒有日期、且偏差不是固定比例。**上調 7% 沒有依據**。 | INFERRED（最新有日期的是 2023-12；7.x 沒有樣本） | 高 |
| 3 | 敵方讀條：封包裡的讀條秒數＝Action 表 `Cast100ms/10` **減 0.3 秒**（15,498／15,531 筆，2020–2025 都一樣），效果仍在表定時間落下。專案目前送整個表定秒數。 | INFERRED（國際版紀錄＋TC 表） | 高 |
| 4 | 8 隻專案「無技能」的怪（沙蚤、水元精、沙斯塔夏 6 種）有實際觀測到的 Action id，全部落在專案自己列的候選內。 | INFERRED（單一 2021-12 紀錄） | 中 |
| 5 | 普通攻擊間隔眾數 3.0 秒（329 筆中 266 筆），與 `AutoSeconds = 3.0` 相符。 | INFERRED，支持現值 | 中 |
| 6 | 參考包沒有任何整理好的傷害表；但原始 ACT 紀錄可算出「怪打玩家佔最大 HP 比例」：沙斯塔夏小怪普攻對坦約 2.6–4.9%、對非坦約 4–10%；可閃避讀條技 19–33%。專案的區間（普攻 3–8%、讀條 15–25%）大致落在裡面，普攻 5.5% 對坦偏高、讀條上限偏低。 | INFERRED（6.0 國際版、樣本小） | 中 |
| 7 | 沙斯塔夏各怪 HP（舊版領地 157，2021-12-17）：小怪 905、蛇鱗海盜 994、巨蚌 319、銳牙夸爾 3828、麥迪森 4785、鄧恩 5869。專案 `encounters/1036.json` 36 組 `hp.value` 全是 null（副本怪實際 HP 在程式哪裡決定，這次沒查到）。 | INFERRED（改版前領地、非 1036） | 中 |
| 8 | 5 個任務戰鬥（QB 11／15／19／35／37）有 Sapphire 腳本；5 個檔案專案本機都有且 SHA-256 與參考包相同。其中 11、15、35、37 有王血量門檻（19 是清場順序）。專案 5 個 `quest-battles/*.json` 的波次都是改編的「開戰／前一波打完」、`winLose.win.source: none`。 | 檔案 CONFIRMED-local；行為 INFERRED（3.3 模擬器作者腳本） | 中 |
| 9 | 仇恨：視野 75 度、等級差 10 歸零與專案相同；但 Sapphire 的縮距是 `range − 1.53^(差×0.6)`，專案是線性。 | INFERRED（3.3 模擬器） | 低 |
| 10 | 65855（3 列）：參考包／3.3 配置說該 instance 是 Base 12，TC 的 Level 列是 Base 9。 | CONTRADICTED | 低 |
| 11 | 其餘 21 列候選（instance ≥ 5,034,793，3.3 之後的內容）與 69407：參考包沒有新資料。 | 無 | — |

## 1. BNpcBase → BNpcName 綁定

專案現況：`work/e25d/out/kill-evidence.json` 139 列＝bind 19、bind-sole 60、candidate 59、none 1。`work/e25d/tools/kill_evidence.py:47-55` 的配對來源（第 51 行）只讀 spawn 檔的 `ambient[]`，沒讀 `separate.legacyQuest`，也沒用 `layoutLevelRow` 對 `instanceId`。

參考包：`modules/enemies/data/spawn_candidates.jsonl.gz`（12,683 列，Sapphire 3.3 `data/bnpcs/*.json`，鍵 `instance_id`）與 `quest_battle_spawn_links.jsonl.gz`（1,237 列）。來源與專案的 `work/world-evidence-pack/.../raw/sapphire/data/bnpcs`（192 檔）是同一份，所以**不是獨立佐證**；有用的是「用 instance id 精確接」這個做法。

本機重做（`monsters_bind_local.py`，只用 `data/original-client/spawns/*.json`，7,909 個 instanceId，其中 `separate.legacyQuest` 1,041）：

| 既有判定 | 命中且相符 | 命中但不符 | 沒命中 |
|---|---:|---:|---:|
| bind（本機任務文字 T1） | 19 | 0 | 0 |
| bind-sole | 45 | 0 | 15 |
| candidate | **35**（base 相同、名稱在專案既有配對內） | 3（65855） | 21 |
| none | 0 | 0 | 1（69407，無 Level 列） |

回測：已綁定而有命中的 64 列，(BNpcBase, BNpcName) 64/64 相同。其中 19 列的名稱原本來自本機 TC 任務文字，所以這是對方法的本機驗證。

接得上的 35 列（24 個任務；名稱取自本機 TC `BNpcName`，等級與圖層取自 3.3 配置）。分兩類。第一類：E25-D 沒在該步驟文字找到別的名字（16 列／14 個任務：65583、65792、65996、66587、66591、66593、66604、66605、66609、66610、66611、66617、66637、66882），可直接綁。第二類：E25-D 記下了 `stepNamesOtherMonsters`（19 列／10 個任務），要人判斷那是不是另一隻怪：

| 任務 | 步驟文字另外出現的名字 | 初步看法（未採用，待人確認） |
|---|---|---|
| 65801 | 拉爾戈 | 人名 |
| 65884、65885 | defeated person 蜥蜴人族 | 種族泛稱，與 1177 蜥蜴人破壞者不衝突 |
| 65991 | 卡邦庫爾 | 召喚獸 |
| 65994 | 啟明星 | 待查 |
| 66039 | 礦爬蟲 | 是 901 棱柱礦爬蟲的子字串；也可能指另一種怪 |
| 66098 | 黃蜂雲 | 另一種怪，需看文字前後 |
| 66601 | defeated person 盧恩族商人 | 待查 |
| 66613 | 札爾神 | 神名 |
| 66629 | 碧企鵝 | 待查 |

全部 35 列的對照：

| 任務 | seq | Base | Level 列 | 領地 | BNpcName | 等級 | 3.3 圖層 |
|---|---|---|---|---|---|---|---|
| 65583 | 3 | 26 | 3777654 | 148 | 592 鈍蟾蜍 | 6 | QST_ClsLnc001_001 |
| 65792 | 6 | 1390 | 4148249 | 140 | 1178 疾風怒濤 法爾莫爾 | 5 | QST_CLSGLA050_002 |
| 65801 | 2 | 1241／1242／1240 | 3987754／3987753／3995643 | 146 | 929 鉗蠍幫節欲術士／974 不法之徒弓術士／1304 鉗蠍幫寬容術士 | 30 | QST_CLSGLA_300_001 |
| 65884 | 4 | 166／1238 | 4074126／4184413 | 145 | 1177 蜥蜴人破壞者 | 7 | QST_CLSTHM100_001 |
| 65885 | 4 | 166／1238 | 4074136／4184412 | 145 | 1177 蜥蜴人破壞者 | 7 | QST_CLSTHM101_001 |
| 65991 | 3 | 39 | 4260926 | 134 | 39 樹生蛞蝓 | 5 | QST_ClsAcn050_000 |
| 65994 | 2 | 317／318 | 4261265／4261272 | 138 | 1107 賊眉鼠眼的無賴 | 15 | QST_ClsAcn150 |
| 65996 | 6 | 39 | 4264454 | 139 | 39 樹生蛞蝓 | 23 | QST_ClsAcn250 |
| 66039 | 1 | 187 | 3952090 | 140 | 901 棱柱礦爬蟲 | 10 | QST_SUBWIL_095 |
| 66098 | 2 | 139 | 4172347 | 145 | 950 毒水蜥 | 10 | QST_CLSPGL_200 |
| 66587 | 2 | 12 | 4295566 | 137 | 2011 興奮的鷂鷹 | 40 | QST_JobWar_400_001 |
| 66591 | 2 | 18／19 | 4302782／4302787 | 146 | 2018 徘徊戰士／2019 徘徊法師 | 28／30 | QST_JobPld300 |
| 66593 | 1 | 383 | 4302963 | 145 | 2021 鱗齒陸魚 | 39 | QST_JobPld400 |
| 66601 | 4 | 348／81／345 | 4308653／4308658／4308682 | 135 | 674 品行不端的傭兵／675 目光敏銳的傭兵／676 輝鱗人傭兵 | 42／42／45 | QST_JobMnk451_003 |
| 66604 | 1 | 58 | 4307741 | 155 | 2032 馴養的死亡凝視 | 35 | QST_JobDrg350_001 |
| 66605 | 1 | 11 | 4307756 | 155 | 2033 流浪禍蛛蠍 | 40 | QST_JobDrg400_001 |
| 66609 | 1 | 305 | 4308050 | 145 | 2038 深空之魂 | 30 | QST_JobBlm300 |
| 66610 | 1 | 21 | 4308253 | 146 | 2039 深空頑鬼 | 35 | QST_JobBlm350 |
| 66611 | 3、7 | 182 | 4308519 | 140 | 242 惡精靈 | 40 | QST_JobBlm400 |
| 66613 | 3 | 1935／1936 | 4308912／4308914 | 145 | 2041 深空守衛／2042 深空巫師 | 45 | QST_JobBlm451 |
| 66617 | 2 | 1938 | 4306638 | 152 | 2043 慍怒元精 | 40 | QST_JobWhm400_001 |
| 66629 | 1 | 1946／1947 | 4302608／4302610 | 146 | 2052 受雇的格鬥士／2053 受雇的弓術士 | 40 | QST_JobSmn400_001 |
| 66637 | 2 | 46 | 4306098 | 139 | 2056 毀壞的乙太 | 46 | QST_JobSch_451_001 |
| 66882 | 2 | 2853 | 4620255 | 140 | 2670 不明身份的掠奪者 | 50 | QST_GaiUse202 |

附帶好處：這些列同時給了事件敵人的等級（`quest-kills.json` 的 `level`／`levelTag: missing`）。

仍未解：
- **65855**（seq 3–5，Level 列 3631814）：TC 的 Level 列是 Base 9，3.3 配置同一 instance 是 Base 12／Name 1315 牲畜暴君 Lv30。兩邊 Base 不同，屬版本差異，不能採用；任務文字另提到「庫加塔」。
- **21 列／9 個任務**（65589、65610、65613、65684、65690、65768、65900、65904、65959）：Level 列都在 5,034,793 以上，3.3 配置沒有；參考包的 `ENTITY_INDEX.sqlite`、`hp_cohorts`、`enemy_dossiers` 查過也沒有這些 instance 或可用配對（Mappy 只多出 155 領地 724→2230 荒蕪劫匪等野外配對，與任務無關）。
- **69407**：沒有 Level 列。
- 任務戰鬥：參考包 87 個 QB 的 spawn link 與專案 `data/original-client/quest-battles/*.json` 的 `layoutIdentityCandidates` 是同一個接法，專案已有，沒有新增。

專案可改：
- `work/e25d/tools/kill_evidence.py:51`：配對來源加讀 `separate.legacyQuest`；新增一條證據「E4：`layoutLevelRow` ＝ spawn 檔 `points[].instanceId` 且 `bnpcBase` 相同」。決策：E4 唯一命中且 `stepNamesOtherMonsters` 為空 → bind（tier：legacy layout instance，INFERRED）；`stepNamesOtherMonsters` 非空的 19 列列入人工確認清單，不自動綁。回測沿用現有 hold-out（預期 64/64）。之後重跑 `apply_kill_bindings.py`、`tools/job_audit/check_enemy_names.py`。
- 覆蓋表「kill: BNpcBase without BNpcName」的 9＋26 個任務會少掉一部分，上限是這 24 個任務（先 14 個），確切數字要重跑 `coverage_e25d.py`。
- 實機要驗的只有顯示：事件敵人頭上的名稱與等級是否如表。

## 2. HP

專案現況：伺服器實際讀 `data/original-client/monster-hp-v3.json`（`src/Reimagined.Server/FieldMonsterHp.cs:57-60`，規則 `original-front-monster-hp-v5`），每級一個 `baseObserved`（Mappy 眾數），階級倍率 1／2／5／9（`FieldMonsterHp.cs:73`）。

參考包：`modules/enemies/data/hp_cohorts.jsonl.gz` 4,555 群（3,416 Mappy 無日期快照＋1,139 ACT 有日期紀錄）。Mappy 與專案表是同一來源系，不能互證；能鑑別的是 ACT 那 1,139 群。

`monsters_hp.py` 的逐級比較（Lv≤50、非 FATE）：

| 等級 | 專案 v3 | Mappy 眾數 | ACT 有日期值（日期） | Gamer Escape |
|---|---:|---:|---|---:|
| 1–7 | 44／51／59／68／91／108／126 | 同 | 同（2021-09、2021-12） | — |
| 9／10／11／12 | 160／192／217／243 | 同 | 同（2021-12） | Lv10 192 |
| 20 | **420** | **413** | 413 ×4（2021-12-17，領地 153） | — |
| 21–28 | 458／493／532／568／594／641／677／714 | 同 | 同（2021-12） | Lv22 493、Lv25 **610**、Lv28 714 |
| 30 | 780 | 780 | 780（2021-12） | — |
| 32／38 | 965／1515 | 同 | 無 | 965／**1550** |
| 35／36 | 1220／1306 | 1220（×5＝6100 較多）／1306 | 1220、6100／1306、6530（2021-12） | — |
| 45／47／48 | 2112／2314／2383 | 同 | 無 | **2255／2464／2569** |
| 49 | 2501 | 2501 | 2501（2022-01-03，領地 332） | **2673** |
| 50 | 2589 | 2589（另有 6679、12945 階級） | 2589（2021-12-17 領地 217 三種怪；2023-12-14 木人） | **2778** |

判讀：
- 有日期的紀錄橫跨 2021-09 到 2023-12（國際版 6.0–6.5），與專案表逐級相同。Lv50 2589、Lv49 2501 都有日期旁證。
- Gamer Escape 在 Lv10／22／28／32 完全相同，Lv25 高 2.7%、Lv38 高 2.3%、Lv45–50 高 6.5–7.8%。偏差不是固定比例，比較像頁面寫於不同版本；它沒有日期。**`work/lane-mobdata/ge/REPORT.md` 的「Lv45+ 可上調約 7%」建議不應採用。**
- 沒有任何 7.x 時期、Lv≤50 野外怪的有日期紀錄，所以「7.3 仍是 2589」是推定，不是量到的。
- 唯一小差異：Lv20 的 `baseObserved` 是 413（Mappy 與 2021-12 ACT 都是 413），但 `maxHp` 寫 420。觀測值在這裡不單調（Lv19 420、Lv20 413），`maxHp` 看起來是刻意抬到不低於 Lv19；是否改回 413 由協調者決定，不是資料錯。

參考包另有的 HP 推估：`hp_estimates`（388 筆同怪內插）、`hp_peer_candidates`（1,853 筆同階級跨怪中位數；它自己的留一驗證 p90 誤差 3.3 倍、最大 152 倍）。對一般怪等於專案的每級表；對特殊怪誤差太大，不建議用。

沙斯塔夏（舊領地 157，2021-12-17，`quisquous3878_1ecccd51`，Lv15）：

| Base／Name | TC 名稱 | HP |
|---|---|---:|
| 多數小怪（983／987／1006／1035 蛇尾海盜、982／1034／1319–1323 蛇爪海盜、984／988／1036 蛇眼海盜、1037 黑蝙蝠、1038 洞穴海月水母、1039 古殼蟹、1040 沙斯塔夏歐羅彭、1065／1066 壞血野狗） | | 905 |
| 981／985／1033／1069／1318／1320 ／346 | 蛇鱗海盜 | 994 |
| 269／1208 | 巨蚌 | 319 |
| 414、415／1205 | 壞血野狗（王召喚） | 269 |
| 411／1204 | 銳牙夸爾 | 3828 |
| 412／342 | 蛇尾海盜（王房） | 1811 |
| 413、416、2281／1382 | 麥迪森船長 | 4785 |
| 417／1206 | 海虎牙 鄧恩 | 5869 |
| 942／1209（Lv12） | 影火 | 24、80 |

專案 `data/original-client/spawns/encounters/1036.json` 的 36 組 `hp.value` 都是 null（第 366–373 行的說明：這個領地沒有觀測）。上表可以填進去當觀測值，但要標明是改版前領地 157、國際版 6.0；Lv15 基準 319，小怪約 ×2.84、王約 ×12／×15／×18.4，現有的 1／2／5／9 階級貼不上，需要讓副本直接吃觀測值。

專案可改：
- `data/original-client/monster-hp-v3.json`：各級不動。Lv20 的 420／413 見上，屬設計選擇。
- 其他等級不動；在 `docs/research-sources.md`／`work/lane-mobdata/ge/REPORT.md` 註記 GE 高階值與有日期紀錄不合。
- `data/original-client/spawns/encounters/1036.json`：可把上表填成逐 Base 的觀測 HP。伺服器端副本怪的 HP 實際從哪裡來，這次沒找到（`work/e25a/research/sastasha.md`、`EncounterSet.cs`、`FieldWorld.Duty.cs` 都沒有 HP 設定；野外是 `FieldWorld.OriginalSpawns.cs:83`），要先確認再改。
- 量不到：7.3 的實際 HP。只能等有日期的 7.x 外部紀錄。

## 3. 怪物技能清單

專案現況：`work/e24/mob-action-join.json` 446 個 BNpcName，311 有技能、135 沒有；`data/original-client/monster-skills.json` 311 隻。

參考包：
- `normalized_action_decisions.jsonl.gz` 43,170 筆實際觀測（ACT 紀錄，683 個 (Base,Name)，其中 72 個有 Lv2–50 的情境）。
- `actor_action_declarations.jsonl.gz` 75,994 筆 BossMod 作者宣告（4,062 個 Base），幾乎都是副本／高難度。

與專案 446 隻對接（`monsters_actions.py`）：有觀測的 17 隻、有宣告的 6 隻。

專案「無技能」而有觀測的 8 隻（觀測 id 全部在專案 `unadopted_actions` 候選裡；名稱與數值取自 TC Action 表）：

| BNpcName | TC 名稱 | 觀測到的 Action（次數） | 情境 |
|---|---|---|---|
| 43 | 沙蚤 | 871 攻擊（19）、390 叮咬（6） | 領地 148，Lv5／9 |
| 56 | 水元精 | 971 水花（16，讀條 1.0） | 148，Lv9 |
| 342 | 蛇尾海盜 | 870 攻擊（47）、31 重劈（12） | 157，Lv15 |
| 344 | 蛇爪海盜 | 872 攻擊（8） | 157 |
| 346 | 蛇鱗海盜 | 870 攻擊（31）、9 先鋒劍（7） | 157 |
| 348 | 蛇眼海盜 | 873 攻擊（23）、97 強力射擊（6）、101 猛者強擊（2） | 157 |
| 1205 | 壞血野狗 | 870 攻擊（22） | 157 |
| 1210 | 洞穴海月水母 | 870 攻擊（14）、588 雷胞（4，讀條 2.5、直線 3×2） | 157 |

已有技能的 9 隻：7 隻與觀測重疊（銳牙夸爾 351、鄧恩 556／834、影火 966、古殼蟹 907、歐羅彭 541／544、麥迪森 9／1000、凶蛛蠍 329）。兩處不同：
- 38 黑蝙蝠：專案 378 吸血；觀測只有 872 攻擊（23 次）。378 沒被觀測到，不代表不存在。
- 1206 鄧恩：觀測的普攻是 871（專案 870）；BossMod 兩個版本各宣告了 870 與 871。

普通攻擊 id：全部 43,170 筆 NPC 觀測裡，普攻只有 870（3,480）、871（634）、872（2,927）、873（183），Action 7 是 0 筆（TC 表這四列都叫「攻擊」，ActionCategory 1）。專案在套件沒有普攻時用 7（`src/Reimagined.Server/MonsterSkills.cs:77-78`；`Program.cs:3211`）。7 是玩家的自動攻擊列。

沙斯塔夏時間軸（`legacy_timeline_action_edges`）：銳牙夸爾 351 專案已有；伊弗利特（Base 207／401，453／454／455／456／458／733／734）專案副本還沒做，屆時可用，來源是 3.3 模擬器作者檔，專案本機 `work/world-evidence-pack/.../Sapphire/data/encounterTimelines` 也有。

對 GE 的 161 個歧義技能名：除了上面 8 隻，參考包沒有 Lv≤50 野外怪的觀測可用來收斂（觀測集中在 148、153、157、214、217、332 這幾個領地）。

專案可改：
- `work/e24/tools/mobjoin/build_join.py`：新增證據來源「ACT 觀測（國際版 2021-12，T3）」，把上表 8 隻由 unadopted 升為 evidenced（INFERRED）；`work/e25a/tools/build_mob_skills.py` 重產 `monster-skills.json`（311 → 319）。
- `MonsterSkills.cs:77-78` 的備用普攻 id：7 → 870（近戰）；有傷害類型線索時用 871／872／873。這只影響用戶端顯示的動作名與動畫，實機看戰鬥紀錄文字即可驗。
- 量不到：台服 7.3 的怪是否仍用同一組 id。id 都存在於 TC 表，但「這隻怪用這招」是伺服器行為。

## 4. 讀條時間、節奏、範圍形狀

讀條（`monsters_timing.py`）：以 TC Action 表的 `Cast100ms` 對 ACT 紀錄的讀條秒數。

| 表定 − 封包值 | 筆數 |
|---|---:|
| 0.3 秒 | 15,498 |
| 其他（−0.5、0、0.1、−0.3…） | 33 |

各年份（2020–2025）都是 0.3；Lv2–50 情境 375／376。配對到效果的 14,872 筆，「開始到效果」減表定讀條的中位數 −0.02 秒。原始行抽查：`act_20220102_cape_westwind.log` 第 474 行（20 行，Action 0x478）讀條欄 1.70，第 485 行效果在 1.963 秒後。也就是：**封包裡的讀條秒數比表少 0.3 秒，效果仍在表定時間落下**（讀條條先跑完，約 0.3 秒後才判定）。例：水花 971 表 1.0／封包 0.7；蓄能晶鬚 351 表 3.0／2.7；雷胞 588 表 2.5／2.2；水力球 556 表 3.5／3.2。

專案現況：`src/Reimagined.OriginalFront/Program.cs:3218-3221` 送 `castSeconds = (ResolvesAt − Tick)`，也就是整個表定秒數。`work/original-client-run/bridge_front.py:3368-3370`（`r_cast`）直接取用這個值，讀到的範圍內沒有再調整。
專案可改：敵方 `cast` 訊息的 `castSeconds` 改送 `max(0, 秒數 − 0.3)`，判定時間不變。標 INFERRED（國際版紀錄）。實機可驗：讀條條是否在效果前約 0.3 秒跑滿、預兆圈是否正常。

普攻間隔：870／871／872／873 連續兩次的間隔，Lv2–50 共 329 筆，眾數 3.0 秒（266 筆），中位數 3.03；其餘是 4.1、5.1（中間插了技能）。與 `MonsterSkills.cs:18` 的 `AutoSeconds = 3.0` 相符。

技能間隔：參考包的 `empirical_scheduler_candidates`（592 個情境）只有 70 個在 Lv2–50，而且它自己說明間隔不是冷卻。`MinimumSheetRecast = 6.0`、`MinimumSkillRecast = 10.0`（`MonsterSkills.cs:18`、`:20`）沒有可以推翻或證實的資料。

範圍形狀：參考包沒有比 TC Action 表（CastType／EffectRange／XAxisModifier／Omen）更多的東西，專案已直接用表。命中半徑：`legacy/r4/runtime_protocol/radius_and_hp_static_trace.json` 聲稱從 TC 執行檔靜態追出「一般怪半徑先取 ModelChara 的浮點欄，為 0 再取 ModelSkeleton 的浮點欄」，`enemy_dossiers` 據此算了 18,343 個 Base 的 `conditional_radius`（未執行、它自己標 `runtime_executed: false`）。可用來取代 `MonsterSkills.cs:16` 的 `DefaultHitbox = 1.0`，但我沒有用本機表重算過，列為線索。同一個檔對 HP 只說「最大 HP 來自生成封包」，也就是伺服器給的，沒有靜態 HP 公式。

## 5. 傷害

參考包整理好的表（`enriched_action_occurrences`、`normalized_action_decisions`、`target_geometry_*`）都**沒有傷害欄位**。`legacy_timeline_action_specs` 只有伊弗利特 7 招的威力（例 453 Incinerate potency 100），是 3.3 模擬器作者填的值。

原始紀錄在 `evidence/r3_support.tar.xz`。`monsters_damage.py` 以串流讀其中三份紀錄（不落地），取 NPC→玩家的 21／22 行，算傷害佔目標最大 HP 的比例（153 列，全表在 `monsters_damage_out.json`）：

| 情境 | 招式 | 佔最大 HP（中位數，範圍） | 目標 |
|---|---|---|---|
| 野外 148，沙蚤 Lv9 | 871 攻擊 | 2.9%（2.9–3.5） | Lv10，HP 172 |
| 同上 | 390 叮咬 | 4.1%（2.9–4.7） | 同 |
| 野外 148，水元精 Lv9 | 971 水花 | 5.2%（4.1–8.7） | 同 |
| 沙斯塔夏小怪 Lv15 | 870／872／873 攻擊 | 對坦（HP 614）2.6–4.9%；對非坦（HP 415–471）約 4–10% | 同步 Lv18 |
| 沙斯塔夏 | 9 先鋒劍／31 重劈／907 小鋼鉗 | 5%／10%／9.8% | 同 |
| 沙斯塔夏 洞穴海月水母 | 588 雷胞（可閃避直線） | 19.3%（1 筆） | HP 415 |
| 沙斯塔夏 銳牙夸爾 | 870 攻擊 | 9.4% | 坦 |
| 沙斯塔夏 麥迪森／鄧恩 | 870／871 攻擊 | 3.6–4.6%／6.0% | 坦 |
| 最終決戰 Lv50 小怪 | 870–873 攻擊 | 中位數約 1.5–4.9% | 多為坦 HP 9183 |
| 最終決戰 魔導兵器 | 1432／1433／1434／1435（可閃避範圍） | 19–33% | 非坦 HP 約 6000 |
| 最終決戰 魔導巨兵 | 1425／1426 | 14–17% | 混合 |

對照 `work/lane-mobdata/monster-damage-reference.md`：
- 野外普攻 3–8%：實測低階野外 2.9%、副本對坦 2.6–4.9%。專案取中間值 5.5%（`MonsterSkills.cs:18` `AutoPercent`）偏上緣。
- 讀條技 15–25%：實測 19–33%，上限可放到約 33%。
- 限制：國際版 6.0（2021-12）、目標裝備不明、每列樣本多為個位數；0% 的列是無敵或全吸收，已含在範圍內要小心。只能當量級校正。

專案可改：`AutoPercent` 5.5 → 約 4（對坦 3、對非坦 5 交給防禦計算）；讀條範圍技的取值上限放寬。標 implementation_choice＋INFERRED 參考。

## 6. 仇恨／AI／重生位置

- 感知：專案已從同一份 3.3 配置讀 `activeType`／`sense`／`senseRange`（`src/Reimagined.Server/FieldWorld.OriginalSpawns.cs:62-68`）。參考包的 `spawn_candidates` 帶的是同樣欄位，沒有新增。
- 視野角：參考包 `modules/enemies/legacy_aggro.py:33-36` 是 75 度（半角 37.5），專案 `FieldWorld.cs:268` `VisionHalfAngleDegrees = 37.5`，相同。
- 等級差縮距：Sapphire `BNpc.cpp:893-898`（專案本機 `work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/sources/sapphire/src/world/Actor/BNpc.cpp:898` 同文）是 `差≥10 → 0，否則 max(0, range − 1.53^(差×0.6))`，而且用絕對值（玩家比怪低也縮）。專案 `FieldWorld.cs:1444-1445` 是線性 `1 − 差/10`，只在玩家較高時縮。例：感知 10 m、差 5 級，Sapphire 6.4 m，專案 5 m。兩邊都不是官方值。
- 聽覺：Sapphire 要求玩家在跑動（`legacy_aggro.py:25`）；專案沒有這個條件。
- 仇恨數值、脫戰、reset：參考包明說沒有資料（`legacy/r5/monsters/README.md` 第 4 節），只有 2,460 次「目標轉換」觀測，不能推出公式。
- 重生位置：`spawn_candidates` 12,683 點＝專案已用的同一份 3.3 配置；Mappy 位置專案也已用。沒有新增。重生秒數 `popInterval 120` 的單位它也標未驗證。
- 任務戰鬥腳本：參考包 `legacy_quest_programs.jsonl.gz` 5 筆（QB 11 追蹤可疑者：王 75／50／25% 各生一波；15：65／60／30／15% 旗標；19：清場→三怪→王；35：75／25%；37：70／40%）。5 個原始檔專案本機都有（`work/world-evidence-pack/v2/research_completion/rewards_scripts/sources/Sapphire/src/scripts/instances/questbattles/`：ChasingShadows、SpiritholdBroken、UldahsMostWanted、LurkersintheGrotto、UnderneaththeSultantree），SHA-256 與參考包逐一相同；`ChasingShadows.cpp` 第 244／267／291 行就是三個門檻。門檻數字我只逐行看過 QB 11，其餘四個取自參考包的整理（本機檔有 `HpPercent` 的次數：15＝6、35＝1、37＝4、19＝0）。專案這 5 個 `data/original-client/quest-battles/*.json` 的 `adaptedProposal.waves` 都是「battle-start／previous-wave-defeated」，`winLose.win.source: none`。

專案可改：
- QB 11／15／35／37 的波次觸發改用腳本的 HP 門檻、QB 19 用腳本的清場順序，標「3.3 模擬器作者腳本（T3）」取代「改編」；改之前逐檔讀本機 cpp 核對數字。腳本要求的 HP 值它自己標 TODO，不要用。
- 等級差縮距與聽覺條件：維持現狀即可；要改也只是換一個非官方規則。

## 7. 沒有用的部分

- `hp_peer_candidates`、`hp_estimates`：對一般怪無新增，對特殊怪誤差過大。
- `empirical_scheduler_*`、`action_cadence/transition_profiles`：九成以上是 Lv90–100 高難度內容。
- `legacy/r6/encounters`：799 筆 ContentFinderCondition 的「有沒有 BossMod 模組／路線／HP 參考」矩陣、Dawn（NPC 協戰）表的關聯、隊伍 helper 的指令核對。沒有怪物 HP、技能或位置的新資料；ARR 91 筆組隊內容的模組覆蓋清單在之後做副本時可當查找表。
- `actor_action_declarations`：對專案現有 446 隻只多出 6 隻的宣告，且都是已有或別的副本的 id。
- `quest_battle_spawn_links`、`spawn_candidates`：與專案既有資料同源同內容。
- `timeline_runtime.py`、`quest_runtime.py`、`scheduler.py`、`legacy_aggro.py`、`party_assignment.py`：是它自己寫的執行器，未執行、未採用。
- 參考包各 README 的「可回放」「已驗證」都是對它自己的合成輸入，不是用戶端或伺服器實測。

## 8. 仍需外部或實機

| 項目 | 能怎麼驗 |
|---|---|
| 35 列新綁定的名稱／等級顯示 | 實機看事件敵人名牌 |
| 敵方讀條 −0.3 秒 | 實機看讀條條與效果的時間差 |
| 備用普攻 id 870 | 實機看戰鬥紀錄文字與動作 |
| Lv1–50 HP 在 7.3 是否不變、傷害比例、仇恨、技能冷卻 | 實機驗不到（伺服器是我們的）；需要有日期的 7.x 外部戰鬥紀錄 |
| 22 列未解的任務擊殺 | 需要 3.3 之後的配置資料或任務文字逐一判讀 |
