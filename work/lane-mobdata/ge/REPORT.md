# Gamer Escape 資料收集（2026-12-08，第一輪；由主線依蒐集線回報存檔）

來源：ffxiv.gamerescape.com（英文社群 Wiki，T3）。使用者通過安全驗證後，以內建瀏覽器同源讀取，一次一頁、間隔約 1.7 秒，約 330 頁；未登入、未下載。raw/ 是壓縮後的結構化抽取（非整頁文字，長欄位有截斷）。

## 產出
- blu-teachers-ge.json／.md：57 個青魔法（原本只有候選或無候選者）。
- mob-actions.json：以 BNpcName id 為鍵，194 個 id、151 個英文名；TC 名取自 ../mobs-arr.json。
- coverage.json：404、空頁、同名歧義、未對應技能名、未抓清單（overlapNotFetched）。
- tools/build_ge.py：整合腳本。

## 青魔法教學怪（57）
| 結果 | 數量 | 意義 |
|---|---|---|
| high | 17 | 法術頁列出該怪，且該怪 Actions 表有此技能 |
| medium | 28 | 法術頁列出教學怪，但怪物頁無此技能名／無 Actions 表／未抓 |
| duty-only | 11 | 只列副本未指名首領：火炎放射、狂亂、苦悶之歌、飛彈、火投槍、防禦指示、類星體、掀地板之術、玄結界、水脈詛咒、大掃除 |
| 未解 | 1 | 油性分泌物（Toad Oil）：法術頁無取得表；Giggling Gigantoad 頁只有 Labored Leap、Lap、Sticky Tongue |

- 陸行鳥隕石：Courser Chocobo（Dravanian Forelands）＋The Royal City of Rabanastre。刺陣：Long-tailed Armadillo Lv77（Amh Araeng）、Vajrakumara Lv90（Thavnair）。水脈詛咒：The Swallow's Compass。
- 英文名對本機 id 只是查找輔助（GE 無 id）。多對一：Blasting Cap、Manor Sentry、Shrapnel、Puk Hatchling、Northern Vulture。部分怪在 mobs-arr.json 無列（no local join）。

## 野外怪
- 專案重疊 429 個英文名中抓到 151 個；未抓 278 個（佇列由低等到高等，高等怪未抓）。另抓 117 個青魔相關名稱。
- 404：Apanda。空頁／消歧頁：Azulmagia、Cherry Bomb、Enkidu、Genbu、Guardian、Phantom Knight、Seeker of Solitude、Yeti、Lost Lamb、Bomb。含撇號名稱網址要用 %27。
- 技能 328 筆；66 筆有本機 Action id，但僅因名稱等於青魔法術名（玩家側列，敵方版 id 可能不同）。118 個技能名未對應（本機無英文 Action 表，未猜）。欄位：C=詠唱、R=射程、尾端數字=半徑。

## HP
GE 的 Statistics 區塊偶爾有 HP／HP Range，多數頁面沒有。範例：Angry Sow Lv1–5 154–318；Attic Bat Lv28 2,528；Blasting Cap Lv17 73–1,239；Flowering Sabotender Lv24–28 568–714；Goldvine Lv47 11,605；Miser's Mistress Lv47 67,513；ADS Lv50 111,064–221,823。範圍可能混了不同出現情境（FATE、副本），只能當參考。

## 缺口
278 個重疊怪未抓；11 個只有副本資訊的法術與油性分泌物；敵方技能對 Action id 的對應（需要英文 Action 名來源）；Courser Chocobo、Ebisu Catfish 等級空白；部分多地點怪的地點列被截（locationsOmitted）。

---
# 第二輪（2026-12-08）

## 抓取
- 方法：內建瀏覽器同分頁同源 fetch（間隔 1.7 秒、一次一頁）＋ DOMParser 抽取；批次邏輯在頁面內非同步執行，結果以 `ge/raw/mobs2-01..07.json` 存檔。工具 `tools/build_ge.py` 已擴充讀取 mobs2-*（舊檔不動；同名頁以 round 2 覆蓋）。
- 本輪 290 頁：278 個未抓重疊名＋12 個前輪 locationsOmitted 重抓（地點列不截斷、掉落全留）＋Amalj'aa 系 12 個一併成功。GE 頁面載入約 315 次（含首次逾時中斷的約 20 次與 4 次測試），預算 400 內；全程未出現 Cloudflare／CAPTCHA。
- 重疊 429 個英文名現況：內容完整 409、GE 只有空殼頁 13（5th Cohort Eques/Hoplomachus/Laquearius/Secutor/Signifer、Coeurlclaw Poacher、Dead Man's Moan、Dragonfly、Lost Duchess Deckhand、Prototype Bomb Incubator、Redbelly Sharpeye 等）、404 共 7（Banestool、Bronze Tortoise、Flaming Beacon、Giant Banestool、Greater Banestool、Shoalclaw Sahagin、Shoalscale Sahagin）。未抓＝0。
- mob-actions.json：現 456 個 BNpcName id（448 英文名）；round 2 新增 275 id（223 有技能表）。名稱多對一新增：Amalj'aa Halberdier、Lesser Kalong、Lightning Sprite（已標 AMBIGUOUS）。
- 動作列格式（round 2）：stats 欄為「DT:類型 ; C=詠唱 ; R=射程 ; [範圍形狀]半徑」。部分範圍形狀字串在前段被截短（如 `[Self: Ability targ]`），只供參考。
- 抽取限制：GE 的 Actions 表是各怪共用的「技能詞條」，常含近似但不同版本的描述；同一技能名在多隻怪重複出現時 raw 內以 rN 參照，build 時展開。

## 技能名→Action id（`ge/action-id-map.json`）
- 來源：Garland `db/doc/browse/en/2/action.json`（51,733 筆，含敵方技能，icon 405）＋本機 TC Action 表（46,501 具名列）。逐筆 `db/doc/action/en/2/<id>.json`（852 筆，快取於 `../raw/garland-actions/doc/`）只有 name/patch/category/range/cast/recast/size，**沒有敵方使用者**。
- 197 個不同的 GE 技能名：mapped-unique 15（只有一個 Garland id 且本機有 TC 列）；narrowed-unique-statmatch 19（多個候選，僅因 cast/range/size 與 GE 列相同而剩一個，**屬候選不屬確認**）；ambiguous 161（其中 41 個候選數 >12，未抓逐筆文件）；Garland 無此英文名 2（Diry Cannons、Earth Break）。
- 注意：mapped-unique 多為早期同名單列（如 Enfire 426、Devastate 490、Celeris 404），但同名技能在不同怪身上仍可能是別的列；ambiguous 的候選清單（最多 20 個，含 TC 名與 Garland patch/cast/range/size）已保留，供之後用 BNpcBase→技能（BossMod／cactbot 證據包）反查，本輪不使用。
- Garland 的 cast/range/size 與 GE 數值常不一致（例：Cursed Gaze 512 Garland 詠唱 2.5s／半徑 6，GE 無詠唱／半徑 5），所以統計比對只當輔助。

## HP（`ge/hp-ge.json`，63 筆 Statistics HP，含兩輪）
- 欄位：怪名、等級（單一或範圍）、HP（單值或範圍）、地點背景（前 3 個區域）、是否有 FATE 列、是否在專案重疊名單。
- 一般野外怪判定：英文名在專案重疊（429）、第一個地點不是副本區（Zone）、排除 Beacon 物件；唯一 HP＋單一等級＝exact。
- exact 取樣（一般野外）：Lv1–9 0、Lv10–19 0、Lv20–29 0、Lv30–39 1、Lv40–49 22、Lv50 1；範圍型（等級與 HP 都是範圍）另有 5／6／7／2／2／0 筆，只能以「最低等級配最低 HP、最高等級配最高 HP」的假設取兩端點。
- 對照我方場表（Lv1 40、10 190、20 420、30 780、40 1600、50 2590，段間線性內插）：
  - Lv40–49 exact 22 筆比值中位 1.07（範圍 1.07–1.12）：Lv45 2255、Lv47 2464、Lv48 2569、Lv49 2673、Lv50 2778；每級約 +104，我方內插在 Lv45–50 偏低約 7%。高等級一般怪 HP 只由等級決定（同級值完全相同）。
  - Lv30–39：Vodoriga Lv38 1550（比值 1.08）；端點 Coeurlclaw Hunter Lv32 965（1.02）。
  - Lv10–29 端點 12 筆比值中位約 1.0（Lv10 192／190、Lv22 493／492、Lv28 714／708、Lv25 610／600），吻合我方表；Lv1–9 端點 6 筆中位 1.1（Ground Squirrel Lv1 64、Lv2 75 偏高；Bee Cloud Lv4 68 偏低）。
  - 極端值（Syrphid Cloud Lv1–27 44–143、2nd Cohort Signifer Lv49 4305–8010）顯然混了多個情境，已排除出比較。
- 結論：1–50 的場表整體合理，高階（Lv45+）可上調約 7%（Lv50 2590→約 2778）；Lv1–9 樣本最薄，GE 資料不足以改動。
