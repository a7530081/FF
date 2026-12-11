# 原版用戶端路線：創角、選角與登入（charamake）

2026-12-06。範圍：原版 TC 用戶端自己的創角與選角畫面，接本機大廳（127.0.0.1），建立的角色就是進入世界的角色。
相關：[original-client-play.md](original-client-play.md)、[original-client-e1.md](original-client-e1.md)（stage C 大廳／選角）、[original-client-protocol.md](original-client-protocol.md)。

**證據層級**：`畫面已證實` = PrintWindow 畫格；`僅工程檢查` = 自動測試或重播，未經用戶端；`待擁有者實測`；`未做`。
**來源標記**：MEASURED = 從 TC exe 副本或已安裝 TC 表格讀出；REFERENCE = Kawari（AGPL-3.0，d6b7f9b／4d92fd3，只讀行為、程式自寫）；INFERRED = 本作推論；implementation_choice = 本作採用值。沒有任何一項是「官方」。

**本次狀態一句話**：大廳端（ReserveName、Create、清單、刪除、GameLogin 選角）已實作並以 68 項測試驗過；
區域端與規則端修補已在 E11 套到正式檔（§4），**選角清單（多筆、不同種族）與非咒術士新角色進起始城已有實機畫格**（§9 E11）。
用戶端自己的創角畫面（取名、建立、刪除）仍需真人操作，**待擁有者實測**（§10）。

## 1. 流程稽核（從正常入口走一遍）

| # | 步驟 | 用戶端送什麼 | 本機大廳現在回什麼 | 缺什麼 | 證據 |
|---|---|---|---|---|---|
| 1 | 標題 → 資料中心／伺服器 | ShandaLogin（op 6）、ServiceLogin | 不變（stage C） | — | 畫面已證實（e1，`evidence/original-client/c1-character-listed.jpg`） |
| 2 | 角色清單 | ServiceLogin（op 3 → 回 13） | `--chara-state` 時：每筆紀錄一個 CharacterDetails（外觀、職業／等級、所在地、生日、守護神），每回覆 2 筆、4 回覆共 8 格；未滿 8 格時 u16 `+0x3e` = 521 | 清單上的「建立新角色」按鈕是否依 bit0 開關：REFERENCE（Kawari 4d92fd3 名為 CAN_CREATE_NEW_CHARACTERS），未量測 | 畫面已證實（E11 e11-cm1：5 筆，`evidence/original-client/e11-cm1-select-list-5-records.png`；e11-cm2s：精靈族女 GLA，`e11-cm2s-select-elezen-gla-lv1-uldah.png`） |
| 3 | 建立新角色：種族／部族／性別 | 無封包（REFERENCE：Kawari 到取名前無請求） | — | 用戶端本地畫面，資料來自用戶端自己的表 | 待擁有者實測 |
| 4 | 外觀（臉、髮、膚色…） | 無封包（同上） | — | 同上 | 待擁有者實測 |
| 5 | 生日 | 無封包 | — | 同上；值在 Create 的 JSON（BirthMonth、Birthday） | 待擁有者實測 |
| 6 | 守護神 | 無封包 | — | 同上；值 = GuardianDeity 列 1–12 | 待擁有者實測 |
| 7 | 職業 | 無封包 | — | 可選 8 個起始職業（CharaMakeClassEquip，MEASURED）；ROG 不可建立 | 待擁有者實測 |
| 8 | 取名 | CharaMake op 11 action 1 ReserveName | 可用：CharaMakeReply（op 14，seq+1）；格式不符或重名：NackReply（op 2）0x0BDB／13004 → 用戶端自己的提示「無法使用指定的角色名。請嘗試使用其他名字。」（TC Error 13004，MEASURED 文字） | 名稱格式規則是 INFERRED（名＋姓各 2–15 字、總長 ≤ 21） | 僅工程檢查 |
| 9 | 確認建立 | CharaMake action 2 Create（名字＋CharaMake JSON） | 存入 `lobby-characters.json`，回 CharaMakeReply（含新 content id／actor id）；JSON 解析失敗、非起始職業、滿格：Nack 2002／13006「大廳伺服器發生了錯誤。」 | 真實 TC 的 CharaMake 請求從未被記錄過：佈局是 REFERENCE，處理器會先把原始 496 位元組寫進 `c<N>-charamake` 二進位紀錄再解析（先擷取） | 僅工程檢查（合成與 Kawari 向量） |
| 10 | 回清單 | ServiceLogin（INFERRED：用戶端重新要清單） | 每次從狀態檔重建 | — | 僅工程檢查 |
| 11 | 刪除 | CharaMake action 4 Delete | 軟刪除（移到 `deleted`），回 CharaMakeReply；規則端存檔不動 | — | 僅工程檢查 |
| 12 | 改名、重新設定外觀、轉服、雇員等 | action 3／5／6／7／14／15／21 | Nack 2002／13006（用戶端反應未驗證） | 記為缺口 | 僅工程檢查 |
| 13 | 設定上傳 | action 8／10／12／13 | 空的 CharaMakeReply（8／10／13 REFERENCE；12 INFERRED） | 上傳內容不保存 | 僅工程檢查 |
| 14 | 登入 | GameLogin（op 4，content id） | 依 content id 找紀錄 → `select_hooks` → GameLoginReply 用該紀錄的 actor id | e11-cm3：清單 slot 0 是 Local Tester，自動登入卻登入 Aera Glad（上一次登入的角色，MEASURED）；「用戶端記住上一次的 content id」是推論（INFERRED） | 畫面已證實（E11 e11-cm2 GLA、e11-cm3c Local Tester） |
| 15 | 進入世界：種族／性別／外觀 | — | PlayerSpawn customize、PlayerSetup race／tribe／gender | — | 選角畫面外觀畫面已證實；進世界後角色太遠，外觀細節未判讀 |
| 16 | 起始職業 1 級、起始裝備 | — | 規則端建立 career（該職業 StarterEquipmentId = TC ClassJob.ItemStartingWeapon），區域端穿上武器與種族初始服 | 飾品與指環不給（缺口 6）；熱鍵列空白（缺口 3） | 畫面已證實：選角畫面精靈族初始服＋腰間短劍；進世界後狀態列「劍術士 1級」 |
| 17 | 起始城與位置 | — | 新角色進 ClassJob.StartingTown 的城市，站在主水晶第一個 pop 點 | 不走開場區域（缺口 5） | 畫面已證實（e11-cm2：130 烏爾達哈主水晶旁，`e11-cm2-gla-uldah-aetheryte-lv1.png`） |
| 18 | 開場過場（新手劇情） | — | 未做 | 缺口 5 | 未做 |

## 2. 封包與結構

| 結構 | 大小／位置 | 來源 |
|---|---|---|
| CharaMake（用戶端 → 大廳，op 11） | 496 B：seq u64、content_id u64、8 pad、index u8 @24、action u8 @25、world u16 @26、name[32] @28、json[436] @60 | REFERENCE（Kawari chara_make.rs），TC 未量測 |
| CharaMakeReply（op 14） | 2568 B：seq、unk1=1、unk2=1、action @+10、36 pad、CharacterDetails @+0x30 | REFERENCE；本作 `lobby_b.p_chara_make_reply` |
| NackReply（op 2） | 536 B：seq u64、error u32、value u32、exd_error u16 | REFERENCE；錯誤文字 MEASURED（TC Error 13001／13004／13006） |
| ServiceLoginReply（op 13） | head 0x50 + 2×0x4a0；4 回覆計數 0／4／8／13；u16 +0x3c = 8；u16 +0x3e = 520（無 chara 模式）／521（chara 模式未滿） | 分頁 MEASURED（0x1bf37d0）；旗標 REFERENCE |
| CharacterDetails | 1184 B：player_id、content_id、index @0x10、world ids @0x18／0x1a、name @0x2c、ClientSelectData JSON 0x400 @0x8c | REFERENCE；欄位位置與 stage C 實機一致 |
| ClientSelectData JSON（classid 116） | 27 欄：DisplayName、CurrentClass、ClassLv[32]（依 ExpArrayIndex）、Race、Tribe、Sex、BirthMonth、Birthday、GuardianDeity、FirstClass、ZoneId、TerritoryType、CFC、Customize[26]、ModelMainWeapon、ModelSubWeapon、ModelEquip[10]、EquipStain1[10]、Glasses[2]、RemakeFlag、AdditionalTimeEndRemake、ConfigFlags、Voice、IsNewGame、WorldName、LoginStatus、IsOutTerritory | 欄位順序 MEASURED（exe 反射表 RVA 0x2745650）；編碼 REFERENCE |
| CharaMake JSON（classid 118） | Customize、Voice、GuardianDeity、BirthMonth、Birthday、Class、IsNewGame | 欄位順序 MEASURED（RVA 0x2745728）；另有 CharaRemake 表 @0x2745780 |
| Customize[26] | 0 Race、1 Gender、2 BodyType、3 Height、4 Tribe… | `data/original-client/appearance-tc.json` |
| PlayerSetup（區域） | 0x83 race、0x84 tribe、0x85 gender、0x86 ClassJob、0x87 exp index、0x88 守護神、0x89 生日月、0x8a 生日日、0x8b 城邦 | REFERENCE（Kawari 順序）；0x88–0x8b 修補後改用紀錄值 |
| PlayerSpawn（區域） | CommonSpawn @+0x20：main/off u64 @+0x10、gear u32×10 @+0x1fc、voice @+0x73、customize @+0x252 | MEASURED（stage E4 穿裝實機） |

大廳 opcode 不打亂；接收分派 0x1bf5760（op 14 → vtable +0x30）MEASURED，但實際回覆處理器沒追到（只找到基底 vtable 0x2333188／0x2334808 的 `ret 0`）——REFERENCE。

## 3. TC 來源（`data/original-client/charamake-tc.json`，由 `work/original-client-run/sheets/gen_charamake.py` 產生，記錄每個表的 sha256）

**起始職業（CharaMakeClassEquip 8 列，ClassJob 欄位）**

| ClassJob | 職業 | 起始武器（ClassJob.ItemStartingWeapon，源欄 31） | ExpArrayIndex | 起始城（StartingTown，源欄 34） | 規則端 StarterEquipmentId |
|---|---|---|---|---|---|
| 1 | GLA | 1601 風化短劍 | 1 | 3 烏爾達哈 | item.1601 |
| 2 | PGL | 1680 風化骨拳 | 0 | 3 烏爾達哈 | item.1680 |
| 3 | MRD | 1749 風化戰斧 | 2 | 1 利姆薩・羅敏薩 | starter.mrd.axe（= 1749） |
| 4 | LNC | 1819 風化長槍 | 4 | 2 格里達尼亞 | item.1819 |
| 5 | ARC | 1889 風化短弓 | 3 | 2 格里達尼亞 | item.1889 |
| 6 | CNJ | 1995 風化牧杖 | 6 | 2 格里達尼亞 | starter.cnj.cane（= 1995） |
| 7 | THM | 2055 風化咒杖 | 5 | 3 烏爾達哈 | starter.thm.staff（= 2055） |
| 26 | ACN | 2142 風化魔導書 | 18 | 1 利姆薩・羅敏薩 | item.2142 |

源欄 32（副手）全為 0：起始無副手。ROG（29）不在 CharaMakeClassEquip、ItemStartingWeapon 0、StartingTown 0：不可建立。
CharaMakeClassEquip 本身是創角畫面預覽用的模型（INFERRED），不是起始裝備（GLA 預覽武器 ≠ Item 1601 ModelMain）。

**種族初始服（Race RSEM／RSEF Body、Hands、Legs、Feet）**：例如人族男 2983 人族束腰衣、3520 人族手套、3296 人族馬褲、3750 人族長靴；人族女 2984 人族緊胸衣、3521 人族半指手套、3297 人族短裙、3751 人族高靴。8 族 × 2 性別全部在 json。

**起始城鏈**：ClassJob.StartingTown → Town → `*_opening` TerritoryType（物理欄 5 = Aetheryte）→ Aetheryte（物理欄 9 第一 pop、16 TerritoryType、21 Town；意義 INFERRED，三城一致）→ `data/territories/travel-index.json` 的 pop 座標。

| Town | 開場區域（不服務） | 主水晶 | 實際進入 | 位置 |
|---|---|---|---|---|
| 1 利姆薩・羅敏薩 | 181 s1t1_opening | 8 | 129 | (-96.537, 18.546, 0.164) |
| 2 格里達尼亞 | 183 f1t1_opening | 2 | 132 | (40.177, 1.2, 33.549) |
| 3 烏爾達哈 | 182 w1t1_opening | 9 | 130 | (-144.305, -3.155, -163.06) |

**守護神**：GuardianDeity 1–12（1 戰爭神・哈羅妮 … 12 光陰神・阿爾基克）。
**OpeningSystemDefine**：ITEM_INITIAL_RING_A–D = 4423 堅韌指環、4424 忠誠指環、4425 幸運指環、4426 自由指環（開場中選擇，創角時不給）。

## 4. 實作

**大廳（已套用）**
- `work/original-client-run/chara_lobby.py`（新）：請求解析、CharaMake JSON、名稱檢查、`CharaStore`（狀態檔）、`CharaLobby`（清單、CharaMake 動作、GameLogin 選角）、`zone_chara`（給區域端的欄位）。
- `work/original-client-run/lobby_b.py`：`--chara-state PATH`、`--careers PATH`（預設同資料夾的 careers.json）、`--slr-flag4`。**不給 `--chara-state` 時與原本逐位元組相同**（測試以雜湊確認）。

**區域／規則／啟動腳本（E11 已套用；原本放在 `work/original-client-run/pending-charamake/`）**：
E11 套用方式：6 個 patch 依目標檔的換行（Program.cs LF，其餘 CRLF）正規化後放在 `work/e11/charamake-norm/`，用 `patch --binary -p1` 套上 zone_c.py、bridge_front.py、Program.cs、level_packets.py、run_e3.ps1；`Play-Original.ps1` 因 E10 已加 `-Roam`／`-MoveProbe` 而手動合併（param 結尾 `[switch]$Roam, [switch]$MoveProbe, [switch]$AutoLogin`）。套用前原檔備份在 `work/e11/premerge-charamake/`。E10 行為（`-Roam`、`-MoveProbe`、`E10_AUTOMOVE`）保留。

| 檔案 | 內容 |
|---|---|
| `zone_c.patch` | `ZoneServer.select(v)`：先讓規則端接受（有 `--bridge` 時），成功後才用選中紀錄更新 `chara`（名字、ids、ClassJob、exp index、race／tribe／gender、customize、voice、守護神、生日、城邦、武器與服裝）及 `a.char_class`／`a.exp_index`；在 `lobby_ready` 註冊到 `sh.chara.select_hooks`。沒有規則端時新角色直接用起始城位置。城鎮選角（規則端 hp 0）HP／MP 用預設 100／10000，不沿用上一個角色。PlayerSetup 0x88–0x8b 與 PlayerSpawn voice、穿裝改讀紀錄；未選角時 THM E4 穿裝不變 |
| `bridge_front.patch` | `Link.select(...)`：送 `{"type":"select", careerId, name, job, classJob, startTerritory, startPos, weaponItem}`，等新的 `entered`；規則端回 `select-failed` 時拋出例外並保留原本的 `entered`。`select_character(za, z)` 照 `start_link` 更新 territory／pos／rot／hp／mp／level。元素量譜（ActorGauge）只對 THM／BLM 送：原本 `gauge_packets.actor_gauge_blm` 對其他職業拋例外，非 THM 角色進區域時整段處理中斷（測試中實際觸發） |
| `Program.cs.patch` | 規則端 `select`：切換 CharacterId（先離開目前野外）；career 不存在就 `CreateCharacter(job, name)`、授與並裝備 `catalog.Job(job).StarterEquipmentId`。目標區域（implementation_choice）：有存檔位置用存檔；啟動時載入的角色沿用 `--territory`；其他沒有存檔位置的角色（新建或還沒移動過）進職業起始城、站主水晶 pop。失敗時回 `select-failed`、切回原角色 |
| `level_packets.patch`＋`thm-progression.json` | ClassJob 讀取列由 {7, 25} 擴為全部起始職業與其工作（1–7、19–30），重新產生的表放在這裡；原有 7／25 與其餘欄位逐值相同（已比對），只多了 classJobs。原本非 THM 角色的 PlayerStats 在 `base_attributes` 拋 KeyError（測試中實際觸發） |
| `Play-Original.ps1.patch` | 預設停在原生選角畫面（E3_AUTO_START=1、E3_AUTO_CHARA=0），帶 `--chara-state state\original-client\lobby-characters.json`；`-AutoLogin` 恢復舊的自動登入 |
| `run_e3.ps1.patch` | `-SelectOnly`（AUTO_START=1、AUTO_CHARA=0）；`-AutoLogin` 不變 |
| `test_charamake.py` | 選角整合測試（需要上面的修補與重建的規則端） |

套用（等實機時段空出後）：
```
cd D:\Download\remake
patch --binary -p1 < work/original-client-run/pending-charamake/zone_c.patch        # 其餘 5 個 .patch 同樣方式
copy work\original-client-run\pending-charamake\test_charamake.py work\original-client-run\
copy work\original-client-run\pending-charamake\thm-progression.json data\original-client\
# 重建規則端（Play-Original 只在 dll 不存在時才建置）：
work\engine_route\dotnet\dotnet.exe build src\Reimagined.OriginalFront\Reimagined.OriginalFront.csproj -c Release --artifacts-path work\original-front-build -m:1 -p:BuildInParallel=false
```
patch 前原檔 sha256 開頭：zone_c.py bd0a312d、bridge_front.py b7a04a11、Program.cs a675f142、Play-Original.ps1 0f47fb30、run_e3.ps1 8e46ab4e、level_packets.py 83cd10eb、thm-progression.json de065322。若套用時雜湊已變（另一代理改過），先重新比對再套。

大廳端 GameLogin：任何 select hook（區域或規則端）失敗時回 NackReply 2002／13006，不送 GameLoginReply，避免畫面上的角色和規則端記帳的角色不同。

## 5. 狀態檔 `state/original-client/lobby-characters.json`

```
{ "schema": "original-client-lobby-characters/1", "note": "...",
  "nextContentId": "0x0040000000000002", "nextActorId": "0x10000002",
  "characters": [ { "contentId": "0x…", "actorId": "0x…", "slot": 0-7, "name": "名 姓", "worldId": 63, "worldName": "…",
                    "race", "tribe", "gender", "customize": [26], "voice", "birthMonth", "birthDay", "guardian",
                    "firstClass": ClassJob, "careerCharacterId": "oc-<content id>", "createdAt", "source", "charaMakeJson" } ],
  "deleted": [ …同上＋deletedAt ] }
```
- 原子寫入（tmp → replace），上一版留在 `.previous`。這個模組只寫它自己的檔；**careers.json 只讀**（等級、職業、所在地從那裡讀）。
- **舊存檔遷移**：新檔建立時放入 slot 0「Local Tester」，content id 0x0040000000000001（真實 GameLogin 記錄到的值）、careerCharacterId `local-tester`，所以擁有者目前 THM 6 級的進度照舊可登入。它的外觀從未在用戶端選過：customize 是 INFERRED 預設值（人族男）。
- 等級、經驗、位置只存在規則端 careers.json（`oc-…` 由規則端在第一次選角時建立）。

## 6. 職業戰鬥內容

規則目錄 8 個起始職業都有能力資料（約：THM 7、CNJ 8、MRD 6、ARC 8、GLA 6、PGL 8、LNC 7、ACN 5 個攻擊／治療能力），也都有 StarterEquipmentId 且與 TC 起始武器一致（測試逐一建立 8 職業並比對存檔武器）。原版用戶端路線上**只有 THM 以玩家身分實機驗過**；MRD／CNJ／ARC 以同伴身分驗過；GLA、PGL、LNC、ACN 作為玩家從未在用戶端跑過。

非 THM 玩家原本無法進區域（兩個實際觸發的例外，修補已備妥）：PlayerStats 的職業係數表只有 THM／BLM；元素量譜封包對其他職業拋例外。修補後 GLA／ACN 在測試中走完 PlayerSetup → InitZone → PlayerSpawn，規則端模式也無錯誤；但其他職業的量譜（劍術士、格鬥士等的 gauge）仍未製作，熱鍵列與自動施法的呈現待實機。

## 7. 缺口（依影響排序）

1. **選角路徑上的舊角色不會自動施法**（MEASURED e11-cm3b／e11-cm3c）：經 `--chara-state` 選 Local Tester 進 140 後，用戶端對排入的動作一次都沒請求（0／8、0／10），畫面出現紅字「無法指定目標。」（`evidence/original-client/e11-cm3c-legacy-local-tester-140-cannot-target.png`）；不經選角路徑的 e11-mv1 同領地 55／55。規則端紀錄選角時位置是 (0,0,0)，可能有關（未查證）。歸因於選角路徑是推論（INFERRED）：e11-mv1 另有 Lv5 對 Lv1、`--roam`、不同起點等差異。**`Play-Original` 預設走選角路徑，且沒有略過的開關；擁有者照預設遊玩很可能沒有自動戰鬥。** 下一步：e11-mv1 參數＋`--chara-state` 跑一次分離原因，再比對 PlayerSetup／PlayerSpawn／規則端玩家位置。
2. **用戶端自己的創角流程未實機**：取名回饋、建立、刪除都要真人在畫面上操作（不做合成輸入）；真實 CharaMake 請求的佈局從未被記錄（處理器會先擷取原始位元組）。**待擁有者實測**（§10）。
3. **非咒術士職業的熱鍵列是空的**（畫面已證實 e11-cm2：GLA 1 級進城，熱鍵列 1／2 全空）：區域端只為 THM／BLM 送熱鍵與量譜；GLA 等職業的技能列、量譜、自動戰鬥在原版用戶端上都沒有呈現。
4. **自動登入不是選第一筆**（MEASURED e11-cm3：登入 Aera Glad，上一次登入的角色）：推論 `E3_AUTO_CHARA` 用的是用戶端上一次登入的 content id（INFERRED）。只影響 `-AutoLogin`／`run_e3 -AutoLogin`；預設的選角畫面由擁有者自己點。用另一份清單測試時，要讓清單裡沒有上一次的 content id（例：e11-cm3 只放 Local Tester）。
5. **開場過場**：TC 有 181／182／183 `*_opening` 區域；REFERENCE（Kawari）是在 EnterTerritory 後送 EventStart／EventPlay scene 0（opcode 在 opcodes-tc-7.3.json）。本作不服務這三個區域、沒有開場事件；新角色直接站在起始城主水晶。未編造。
6. **飾品與指環**：OpeningSystemDefine 四枚指環在開場中選擇；Kawari 寫死的「新秀」飾品 15130–15132 找不到 TC 綁定。全部不給，ModelEquip 飾品欄為 0。
7. **新角色的 HP／MP 顯示**：城鎮選角時規則端回 hp 0、mp 0，區域端用預設 100／10000（畫面已證實：HP 100、MP 10000）。不是依職業與等級算出的值。
8. **建立按鈕旗標**：u16 +0x3e bit0 的意義只是 REFERENCE。
9. **回覆處理器未追蹤**：op 14 實際處理函式未找到；Create 回覆裡哪些欄位用戶端真的會讀，未量測。
10. **其他動作**：改名、重設外觀、轉服、雇員等回 Nack，用戶端反應未驗證。
11. **登出回選角**：區域端沒有處理 Logout（opcodes-tc-7.3.json 有這個名稱，但 zone_c／e3／bridge 都沒接）。換角色要關掉遊戲重開。
12. **IsNewGame、ConfigFlags**：ClientSelectData 固定 0；與 Kawari 退役期向量只有 ModelEquip（飾品）和 ConfigFlags 不同。
13. **名稱規則**：只做格式與重名（不分大小寫）；用戶端自己的格式檢查先於 ReserveName（INFERRED）。

## 8. 測試

| 測試 | 結果 | 層級 |
|---|---|---|
| `test_lobby_b.py`（新增真實 GameLogin／ServiceLogin 記錄、Kawari CharaMake 與 ClientSelectData 向量、預設路徑雜湊、chara 情境） | 68/68（原 32） | 僅工程檢查 |
| E11 套用後正式目錄：`test_zone_c` 42/42、`test_bridge` 56/56、`test_e3` 75/75、`test_gauge_packets` 25/25、`test_level_packets` 68/68、`test_inventory_packets` 72/72、`test_lobby_b` 68/68 | 全過（最終程式，`work/e11/final-py/`） | 僅工程檢查 |
| `test_charamake.py`（正式目錄；自己啟動規則端於隨機 loopback 埠與暫存存檔） | 45/45：8 職業逐一建立（Lv1、起始城、主水晶 pop、存檔武器 = StarterEquipmentId）；ROG 紀錄選角失敗時區域與規則端都不切換；真實 socket 的大廳清單＋GameLogin＋區域連線驗 PlayerSetup ClassJob／exp index、InitZone 區域、PlayerSpawn 名字／customize／武器；舊角色外觀 = E4 畫格中的 THM 穿裝；新角色第二次登入仍回起始城；城鎮選角 HP／MP 不沿用 | 僅工程檢查 |

E11 注意：`test_charamake.py` 在 cp950 主控台印職業名會 UnicodeEncodeError（不是檢查失敗）；`work/e11/run-suites.sh` 設 `PYTHONIOENCODING=utf-8`。

## 9. 實機（E11，2026-12-06；PrintWindow 畫格與紀錄，不是真人試玩）

測試輔助（標示）：`work/e11/inject_lobby.py <資料夾> select|gla-first|lnc-first` 經真實 `chara_lobby` 的 ReserveName＋Create 建立紀錄，customize 取自 `appearance-tc.json` companionCandidates 的 ENpcBase 列（1010357 精靈族女、1010358 拉拉菲爾族男、1008798 人族高地之民男、1010356 人族中原之民女），名字是測試名，紀錄的 `source` 標 `E11 TEST AID injected record`。每次都用自己的 `state/original-client-runs/<run>`；`state/original-client` 未碰。

| run | 指令重點 | 結果 | 層級 |
|---|---|---|---|
| e11-cm1-1796575109 | `run_e3.ps1 -SelectOnly -Bridge -BridgeState state\original-client-runs\e11-cm1 -ServerArgs '--chara-state …\e11-cm1\lobby-characters.json'` | 原生選角畫面列出 5 筆（Local Tester、Aera Glad、Bryn Lance、Cael Tome、Dara Axe，5/8），選中的 Local Tester 顯示人族男、1 級咒術士、西薩納蘭。大廳紀錄每個用戶端封包都有原始十六進位（`raw hex=`） | 畫面已證實 `evidence/original-client/e11-cm1-select-list-5-records.png` |
| e11-cm2s-1796575362 | 同上，`-SelectOnly`，清單只有 Aera Glad | 精靈族女、黑影之民、1 級劍術士、烏爾達哈現世回廊、精靈族初始服與腰間短劍 | 畫面已證實 `e11-cm2s-select-elezen-gla-lv1-uldah.png` |
| e11-cm2-1796575221 | `-AutoLogin`，同一清單 | 規則端 `CHARAMAKE created career oc-0040000000000002 GLA 'Aera Glad' weapon item.1601`、`selected … territory 130 … new`；畫面：130 主水晶旁、狀態列「劍術士 1級」、HP 100／MP 10000、熱鍵列空白 | 畫面已證實 `e11-cm2-gla-uldah-aetheryte-lv1.png` |
| e11-cm3-1796575446 | `-AutoLogin`，e11-cm1 的 5 筆清單 | 用戶端登入的是 Aera Glad（上一次的 content id），不是 slot 0 → 缺口 4 | 紀錄 |
| e11-cm3b-1796575579 | `-AutoLogin`，只有 Local Tester 的清單（e11-cm3） | `CHARAMAKE selected local-tester THM Lv1 territory 140 existing`，用戶端 FinishZoning、自動施法開始；最後一張畫格停在載入畫面；用戶端 0／8 個排入動作有請求 | 紀錄 |
| e11-cm3c | 同 e11-cm3b，較長、較晚擷圖 | 進入 140 (398.416, 87.163, 175.019)：咒術士 1 級、熱鍵列完整、被怪攻擊；0／10 個排入動作有請求，紅字「無法指定目標。」→ 缺口 1 | 畫面已證實 `e11-cm3c-legacy-local-tester-140-cannot-target.png` |

協調者追加（起始城畫面，MEASURED 自 e11-cm2 畫格 08／09）：主水晶**看得到**；一名 NPC（綠色名牌「奈奈巴露」）在左側看得到；衛兵、市場布告板、有標記的門**都沒看到**（畫面是主水晶廣場室內一角，視野有限）。伺服器紀錄中沒有送出任何 NPC 生成封包，用戶端也沒有送 766（Talk）。所以至少這名 NPC 是用戶端自己放的（INFERRED，只有一名、一個角度）。

尚未做：用戶端自己的取名／建立／刪除（需要真人，§10）；之後讀 `c<N>-charamake` 擷取檔，把真實請求加進 `test_lobby_b.py` 已知答案向量。

## 10. 擁有者實測清單（E11 版）

1. 執行 `Play-Original.cmd`。遊戲應停在選角畫面（不自動登入、不自動走路；E11 只以 `run_e3 -SelectOnly` 推論，Play-Original 本身未實機）。看得到「Local Tester」。
2. 按「建立新角色」，選種族、部族、性別、外觀、生日、守護神、職業。卡在哪一步請記下。
3. 取名：先打「Local Tester」，應出現「無法使用指定的角色名。」；再打新名字（名＋空格＋姓）。
4. 確認建立。清單出現新角色：1 級、起始城、初始服＋起始武器。若出現「大廳伺服器發生了錯誤。」，保留 `work\original-client-run\logs` 最新的 `lobby-b-*-play.log` 與 `c*-charamake` 檔。
5. 用新角色登入：在起始城主水晶旁（劍術士／格鬥士／咒術士 → 烏爾達哈；斧術士／秘術士 → 利姆薩・羅敏薩；槍術士／弓箭手／幻術士 → 格里達尼亞）。沒有開場劇情。非咒術士的熱鍵列目前是空的（已知）。
6. 關掉遊戲再開，選「Local Tester」登入，確認舊進度還在。已知缺口：這條路徑上自動施法可能完全不動、出現「無法指定目標。」（§7 缺口 1）；若是如此請記下時間。
7. 刪除測試角色：清單上消失（資料留在 `lobby-characters.json` 的 `deleted`）。

請回報：每一步成功與否、畫面上的文字、異常時間。

## E12 更新（2026-12-06）

- 缺口 1（選角路徑上的舊角色不自動施法）：**原因不是選角路徑**。e11-cm3b／cm3c 的測試指令沒有帶 `--e3-load`，用戶端缺任務清單四個封包（398／503／682／698）而在載入畫面等約 46 s，之後不請求任何排入的動作；e12-a1…a7 一次改一個變數量到（MEASURED）。`zone_c.py` 在 bridge 模式一律補送；修正後選角紀錄路徑 Lv1／Lv6 都有詠唱條（畫面確認）。`Play-Original.ps1` 一直帶 `--e3-load all`，不受影響。詳見 [original-client-play.md](original-client-play.md) E12 第 1 節。
- 缺口 4（自動登入不是第一筆）：用戶端從自己的 `userdata\FFXIV.cfg` 的 `LastLogin0／LastLogin1` 記住上一次的 content id（MEASURED 值；游標還原機制 INFERRED）。`-AutoLogin` 現在先用 `set_last_login.py` 把它設成 slot 0；e12-l1 從 Aera Glad 改成登入 Local Tester（MEASURED）。不帶 `-AutoLogin` 時不改。
- 本輪所有「選角路徑」實機都是記憶體修補代點同一筆大廳紀錄；擁有者親手點選仍待實測。
