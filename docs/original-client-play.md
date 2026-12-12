# 原版用戶端路線 E4：.NET 規則橋接、自動戰鬥與原生詠唱條

2026-12-06。這是實機畫面與紀錄證據，**不是真人試玩**。全程沒有操作滑鼠或鍵盤，也沒有對遊戲視窗送出任何訊息。所有連線只走 127.0.0.1，每次實機執行不超過 180 秒。

標記說明：MEASURED 指以 exe 位元組、封包紀錄或擷圖量測；REFERENCE 指外部參考（Kawari、Sapphire、ClientStructs，只看行為，程式為原創）；INFERRED 指推論。

創角、選角與登入（原生畫面接本機大廳、狀態檔、起始職業／裝備／起始城、擁有者實測清單）：見 [original-client-charamake.md](original-client-charamake.md)。

## 架構

```
ffxiv_dx11（未修改的副本，啟動時套用記憶體修補）
   │ 127.0.0.1:54994 大廳 / 54995 區域
zone_c.py + bridge_front.py（Python 前端：只負責把事件轉成封包）
   │ 127.0.0.1:54996，JSON lines
Reimagined.OriginalFront（新 .NET 主機）→ FieldWorlds / RunService / CombatWorld（既有規則）
```

- **規則主機：** `src/Reimagined.OriginalFront/Program.cs`。
  - 存檔放在 `state/original-client/careers.json`；實驗執行用 `state/original-client-runs/`。兩者都不碰 `state/server-v31/careers.json`。
  - 角色 `local-tester` 為 THM，配起始法杖 `starter.thm.staff`。
  - 怪物來自伺服器的領地生成資料（名稱逐字取自 BNpcName）。
  - 玩家輪轉由職業引擎決定，同伴由 companion AI 決定，傷害、HP 與死亡由 Reimagined.Combat 決定。
  - 自檢：`--self-test` 13/13。
- **前端：** `work/original-client-run/bridge_front.py`，由 `zone_c.py --bridge 54996` 啟用。
  - 規則事件對應的封包：
    - spawn → NpcSpawn；怪物用 `data/original-client/bnpc-models.json` 的 ModelChara，同伴穿上外觀；
    - move → ActorMove；
    - cast → ActorCast，玩家則走佇列；
    - effect → Effect；
    - death → HP 0 加上 AC 6/14/2；
    - party → 幫手列（slot 0 為玩家，同伴放在 1..n）；
    - combat → AC 4 加上仇恨清單。
  - 用戶端送來的事件：位置 911 以 10 Hz 轉給規則；ZoneJump 527；/say 674 的指令；ActionRequest 473。
- **指令：** 在 /say 輸入 `recruit`、`disband`、`auto on`、`auto off`、`manual` 或 `engage`，也可以把同樣的字附加到 `work\original-client-run\logs\play-control.txt`。

## 原生詠唱條（擁有者要求）：已用「伺服器要求用戶端自己施放」的方式做到

**結論（MEASURED，擷圖 `evidence/original-client/e4-central-castbar-blizzard.png`）：**
- 自動施放時，畫面中央出現用戶端原生的詠唱條：「暴雪 發動中 00.65」。
- 同時可見腳下的詠唱法陣與施法動作（`e4-cast-circle-after-bar.png`）、快捷列第 1 格的 GCD 轉圈、命中特效與傷害數字「暴雪 259」。

**運作方式：**
1. 規則主機決定施放暴雪，前端送 ActorControlSelf 類別 `0x750`（p1=1，p2=動作 id，p3=目標）。
2. 記憶體修補 `E4_CAST_QUEUE=1`（`launch_mem.py`；hook 位於 `0xa73e25`，81 位元組的 stub 放在 `0x1fcdbb0`，先核對原始位元組，由環境變數守門）把這筆寫進 ActionManager 的動作佇列。
3. 用戶端自己執行 UseAction：詠唱條、動畫與冷卻都在本機產生，並送出 473。實測每次都在約 15 ms 內送出，seq 從 2 遞增。
4. 前端把這筆 473 對應回規則的施放，回送 ActorCast（REFERENCE：伺服器對施法者本人也會廣播）。用戶端只用它重新校正長度（MEASURED `0xa7352d` 本機分支只會改時間，不會開啟詠唱條），因此詠唱條長度與規則的 1.7 s 一致。
5. 規則結算後送出 Effect，帶上用戶端的 seq。

**關鍵修正（MEASURED，exe `0x895180` / `0xa72d60` 與本地 `BaseParam.exd`）：**
- 用戶端的施法時間公式為 `base × (1000 + 130 × (sub − 詠唱速度) / div) / 1000 × 加速 / 100`，屬性取自 PlayerStats（337）封包。
- 我們原本送出的加速（index 25）是 0，用戶端因此把所有魔法都當成瞬發：GCD 照轉、473 照送，但不會進入詠唱區塊（`0x899a94`–`0x899c35`，經 `0x8abd60` 開啟 `_CastBar`）。
- e4c、e4d 的擷圖完全沒有詠唱條（`e4-no-castbar-haste0.png`）。
- `zone_c.p_player_stats` 改為：加速 100；詠唱速度、技能速度、信念、暴擊、直擊、堅韌設為 Lv1 的 ParamGrow sub 值 56。
- 改完後的 e4e 有詠唱條。

**附帶結果：**
- 單靠伺服器送 ActorCast 不可能開啟本機玩家的詠唱條（MEASURED）。
- Action 142 的 Cast100ms 為 20，即 2.0 s。`original-client-e3.md` 記為 25，那是另一欄。
- 規則端的施法時間是 1.7 s，與用戶端原本的 2.0 s 不一致，目前靠 ActorCast 重新校正。這兩個數值應該統一，列為待辦。

**瞬發動作與冷卻：**
- GCD 轉圈由用戶端自己的 UseAction 產生（MEASURED，擷圖）。
- 瞬發動作走同一條佇列路徑，`castSeconds = 0` 時不回送 ActorCast。這一點**尚未實機驗證**：本輪 Lv1 的 THM 只施放暴雪。

## 各步驟結果

1. **呈現：**
   - 怪物模型：花甲蟲、星點栗鼠。
   - 施法動作、命中特效、傷害數字：有。
   - 死亡：AC 14，怪物 3 s 後消失。
   - 中央詠唱條：有。
   - 隊伍清單 4 列（玩家加 3 名同伴，`e4-allies-party-rows.png`）。
   - 三名同伴的外觀以 ENpcBase 列為「通用冒險者外觀」：1002296 給 MRD、1010356 給 CNJ、1010357 給 ARC，皆已標明不是劇情角色。
   - 玩家：THM 起始武器（Item 2055）與 RSE 起始裝備。
   - **缺口：**
     - 同伴在隊伍清單與名牌上沒有名字，只顯示「13 級」。名字取自幫手 DataId 列，不是 spawn 封包中的名字。
     - 第 1 列玩家的文字重疊。
     - 同伴攻擊動作在擷圖中尚未確認。
2. **進入原野：**
   - 登入後直接進入領地 140（LOADWAIT 1.0–1.2 s）。`--start-near-monster` 會挑一個開闊、有視線的站位。
   - e4b 曾被城門柱擋住，用戶端回報「看不到目標」（`e4-los-refused-gate.png`）；現改為需滿足碰撞視線，且周圍 12 m 開闊。
   - 位置 911 已同步到規則端。
   - **修正：** `FieldWorld.SyncClientPosition` 只在實際移動超過 0.15 m（或高度差超過 0.5 m）時才重新放置角色。原本每次位置更新都會以「relocated」打斷詠唱；e4c 之後取消數為 0 或 1。
   - 130→140 的 ZoneJump 路徑已寫好，並以 loopback 測試；實機需要玩家走路，**未驗證**。
3. **.NET 橋接：** 完成，已實機運作；e4e 約 40 次施放全部對應到用戶端的 473。
4. **手動施放：**
   - 不是規則主動要求的 473，會轉成規則端的 `request`；被拒絕時回送 ACS 700。
   - 已以 loopback 測試；實機需要按鍵，**未驗證**。
   - 自動戰鬥預設開啟，可用 `auto off` 關閉。
5. **一鍵執行：**
   - `Play-Original.cmd` 或 `Play-Original.ps1`（參數 `-Seconds`、`-NoCastQueue`、`-StartNearMonster`）。
   - 實測 `-Seconds 100`：進入世界，31 次原生施放；結束後 54994–54996 沒有殘留監聽。

## 安全紀錄

**e4a 的外部連線（MEASURED）：**
- 遊戲啟動後 4 秒，連線監看偵測到程序連往 `23.11.38.161:80`，隨即終止遊戲，處理正確。
- 原因：CryptnetUrlCache 的 Content 項目記錄的 URL 是 `ocsp.digicert.com`。這是 Windows Authenticode 在程序內做的憑證撤銷檢查，不是遊戲、登入或更新伺服器。
- 該結果已快取，之後各次執行都沒有再出現外部連線。

## 執行方式

```
sh work/original-front-build.sh test      # 建置到 work/original-front-build 並自檢（13/13）
cd work/original-client-run
.\run_e3.ps1 -Name e4e -AutoLogin -Bridge -CastQueue -Seconds 150 -ShotEvery 0.8 -Shots 150 -ServerArgs '--e3-load all --e3-move --e3-allies --e3-party helpers --e3-script 45:recruit'
# 或從專案根目錄：Play-Original.cmd
```

## 測試

- Python：`test_bridge` 20/20、`test_zone_c` 40/40、`test_e3` 73/73、`test_lobby_b` 32/32。
- .NET：OriginalFront 自檢 13/13；Combat.Checks 95 通過、0 失敗；Runs.Checks 37 通過、0 失敗；Server.Checks（行程內，`SKIP_WALK`，輸出到 `work/e4-checks-build`）跑滿 1500 s 的時間上限被中止，已完成的部分為 55 通過、1 失敗。失敗的是 `story_route_names_the_lift_…`，屬於另一個代理正在修改的路由與 NpcInteraction 區域。`SyncClientPosition` 只有 OriginalFront 會呼叫，INFERRED 這次失敗與本次變更無關；仍需在那邊的工作完成後重跑。

## 待辦（E4 時的清單；E5 的處理結果見下一節）

1. ~~統一施法時間、依等級的 PlayerStats~~（E5 完成，見下）。
2. ~~同伴名字~~（E5 完成）。
3. 實機驗證手動按鍵（473）與 ZoneJump 130→140：需要擁有者自己操作。瞬發動作：E5 有實測，見下。
4. ~~ActorMove 數量~~（E5 限速）。
5. ~~等 `ready` 後才接戰~~（E5 完成）。

---

# E5（2026-12-06）：對外連線、生成資料集、按需組隊、等級成長

實機畫面與紀錄證據，**不是真人試玩**；全程無輸入、無視窗訊息、不搶前景。共 5 次實機（e5a–e5e），每次 ≤ 175 s。另有一次（e5b 第一次）因我的指令管線提早結束了 run_e1 的監看迴圈，遊戲在無監看下跑了約 60 秒後被我手動結束；該次沒有連線紀錄可查，之後各次都完整監看。證據：`evidence/original-client/e5-*.png`。

## 1. 對外連線（OCSP）

**靜態結果（MEASURED，`work/original-client-study/e5_verifytrust_check.py`：ALL ORIGINAL BYTES MATCH）：**
- exe 只有兩處 WinVerifyTrust：
  - A `0x1c7044b`：Logitech LED SDK 載入器，驗證登錄 `{A6519E67…}\ServerBinary` 指的 DLL；本機沒有這個登錄鍵，A 不會執行。同函式內有唯一的 CryptVerifyMessageSignature 呼叫（`0x1c70574`）。
  - B `0x1f2d432`：NVIDIA NGX（DLSS）載入器，WinVerifyTrust 以 GetProcAddress 動態取得；`fdwRevocationChecks=1`，`dwProvFlags |= 0x1000`（已是只用快取）。
- exe 不驗證自己的簽章。CryptnetUrlCache 中 2026-12-06 02:33:46 的 OCSP 請求問的是「DigiCert Trusted G4 TimeStamping RSA4096 SHA256 2025 CA1」，即 exe 自身 Authenticode 簽章裡的時間戳記中繼憑證。INFERRED：請求來自同程序內其他元件（例如 NVIDIA 驅動端 DLL）或 Windows 未完全遵守 B 的 cache-only；**未證實是 exe 程式碼發出**。
- **修補**（`launch_mem.py`，`E5_NO_NET_VERIFY`，預設 1）：A、B 兩處都改成 `fdwRevocationChecks=0`、`dwProvFlags=0x1010`（不檢查撤銷、只用快取），並各加一個命中計數（`.data` 尾端 `0x2df0f80`/`0x2df0f84`）。程式碼洞在 `.text` 頁尾（`0x1fcdc20`、`0x1fcdc60`），不與 E4 洞重疊；簽章、鏈與簽署者名稱檢查不變。`read_marker.py <pid>` 只讀記憶體。
- **實測：** e5a–e5e（5 次，另含 e5b 首次的前 25 s）`conn-watch.log` 只有 `0.0.0.0:0 Bound`、`127.0.0.1:54994/54995`；每次 25 s 與結束時 A=0、B=1（NGX 檢查走過修補路徑）。注意：OCSP 結果已在系統快取中，所以「沒有外連」本身不能證明修補有效；能證明的只有 B 的路徑確實帶著新旗標執行。若日後仍出現外連且 A=B=0，來源就不在 exe 程式碼內，唯一確定的手段是防火牆規則（需擁有者同意，本輪未做）。
- **監看器**（`run_e1.ps1`）：發現非 loopback 時先結束遊戲，再記錄 remote、state、local 埠與本機 DNS 快取中對應的項目（`Get-DnsClientCache`，不做任何查詢）；並在 25 s 與結束時記錄兩個計數。

## 2. 生成資料集

- `FieldWorlds` 新增可選參數 `spawnDataset`（預設 null，舊伺服器不變）；`FieldTerritory.ReadDatasetSpawns`（`src/Reimagined.Server/FieldWorld.OriginalSpawns.cs`）讀 `data/original-client/spawns/<id>.json` 的 `ambient[]`（只用野外組，`candidateClusters` 與 `separate` 一律不生成）。OriginalFront 對 140/141/145 啟用（`--conversion-spawns` 可改回）。
- 解讀（implementation_choice，與資料檔 `interpreted` 相同規則）：popIntervalRaw 當秒數重生、wanderingRangeRaw 當公尺、activeType 1 為被動，否則第一個 sense（1 視覺、2 聽覺）。最大 HP：該（base, name, level）只有一個觀測值時用觀測值（observation_cluster），否則用專案基準 `field-level-baseline-v1`。傷害與 EXP 仍是專案規則（用戶端不含怪物 AI 與數值；證據包第二版亦確認），標為 implementation_choice。
- 每個 placement 的 `StatSource` 寫明來源層級；140 啟動：384 placements，issues 0。`check_spawns.py` 16 張 0 問題。
- `bnpc-models.json` 擴充為資料集所有 ambient base（323 個）。**缺口：** ModelChara 0 的人形怪（140 第四大隊×5、141 屈伊伯龍家×2、145 山賊×3、腐屍×2）需要 NpcEquip/BNpcCustomize，目前會以預設人形顯示；未驗證。
- **抽查（MEASURED，擷圖小地圖座標；換算 `41*(x+1024)/2048+1`，Map 20 SizeFactor 100、偏移 0 為 INFERRED）：**

| 名稱（逐字） | 等級（資料集／畫面） | 站位 (x, z) | 預期座標 | 小地圖 | 擷圖 |
|---|---|---|---|---|---|
| 巨龜 | 12 / 12級 | 261.5, 132.3 | 26.7, 24.2 | 26.7, 24.1 | e5-spot-giant-tortoise-lv12.png |
| 土元精 | 6 / 6級 | 28.6, 336.5 | 22.1, 28.2 | 22.0, 28.2 | e5-spot-earth-sprite-lv6.png |
| 擬仙人掌怪 | 3 / 3級 | 325.7, 179.6 | 28.0, 25.1 | 27.9, 25.0 | e5-spot-cactuar-lv3.png |
| 錘喙魔鳥 | 5 / 5級 | 27.7, 211.7 | 22.1, 25.7 | 22.0, 25.7 | e5-spot-cockatrice-lv5.png |
| 土狗 | 10 / 10級（主動，接戰） | 75.4, 43.3 | 23.0, 22.4 | 22.9, 22.3 | e5-spot-coeurl-lv10-aggro-hit.png |
| 沙漠毒蜥蜴 | 10 / 10級（主動） | 123.0, -28.8 | 24.0, 20.9 | 23.9, 20.9 | e5-spot-desert-lizard-lv10-player-hp0.png |

  站位是怪物生成點外 8 m（控制指令 `goto <instance>`，ActorSetPos 傳送）；名稱與等級讀自名牌。
- **修正：** 傳送幾次後生成索引超過約 130，這些 NpcSpawn 與同伴的隊伍列都不顯示（e5b）。前端改為永遠取最小的空閒索引（≥100 時記錄警告）；e5c 起正常。用戶端的實際上限未量測。

## 3. 按需組隊

- OriginalFront 啟動時沒有同伴（`wantAllies` 預設 false，自檢「no allies before recruit」）；`recruit` 後才加入，`disband` 或離開原野（換區、進城）時離開，並清掉隊伍列（前端 `clear_party_rows`）。舊的 Godot 用伺服器預設不變。
- 實測：e5a/e5c/e5e 招募前畫面沒有同伴；招募後 3 人加入。換區離隊只有 loopback 測試，未實機。

## 4. 剩餘缺口

- **(a) 施法時間：** 規則端的基準值本來就等於 TC Action 表（暴雪 2.0 s、GCD 2.5 s）；主機載入 `data/original-client/thm-progression.json`（Cast100ms @0x14、Recast100ms @0x16），16 個動作與規則資料 0 筆不一致，並在 cast 訊息附上 `sheetCastSeconds`。1.7 s 來自 V3.1 的 Lv1 被動「快速詠唱」×0.85（專案原創修正，不改），仍靠 ActorCast 回送讓用戶端條長一致。
- **(b) PlayerStats：** 改用 `level_packets.player_stats(level, …)`（ParamGrow/ClassJob；索引依 BaseParam.PacketIndex 量測：暴擊是 18，E4 錯放在 20）。各速度屬性 = 該等級 BaseSpeed、加速 100，用戶端施法係數恆為 1000。
- **(c) 同伴名字：** 名字與等級都讀自生成的角色本身（MEASURED `0x889d69`、`0xe41085`、`0x88a02e`），DataId 列只提供職業圖示。同伴改用子類 3、bnpc_name 0、帶自己的名字字串；隊伍列 DataId 改成與同伴職業相符的 DawnMember 列（MRD 10000、CNJ 10003、ARC 10047、THM 10002；implementation_choice，只取其職業位元組，不代表任何劇情角色）；276 的送出順序修正（先清空、最後寫有效列，因每筆 276 都會覆寫全域 HasHelpers，MEASURED `0xa239f5`）。實測：隊伍列與名牌顯示「璃奈／蘇恩／梅爾」、職業圖示與同伴自己的等級（`e5-ally-names-party-rows.png`、`e5-party-names-castbar-levelup.png`）。名牌下方多了「<Local Tester>」稱號（子類 3 的擁有者稱號）。**未解：** 第 1 列玩家文字仍重疊。
- **(d) 等待 `ready`：** 前端在 PlayerSpawn 後送 `sync`（重送可見物），用戶端 FinishZoning 時送 `ready`（逾時 15 s）；規則主機收到 `ready` 前不自動接戰，換區時重新等待。e5a（舊行為）第一發施法在載入前排入，之後 49 發中只有 21 發有用戶端 473；e5c 起 `BRIDGE ready -> rules (client FinishZoning)` 後才開打。
- **(e) ActorMove：** 每個角色最多 5 Hz，只在位置改變時送；停下後的最後位置會在下一次比較時補送。自檢 40 s 內單一角色最多 96 筆。**同伴攻擊動作：** 擷圖中同伴站在玩家身旁，但沒有可確定的攻擊動作畫面；**未確認**。
- **(f) 怪物反擊：** 主動怪（土狗、沙漠毒蜥蜴）接戰、靠近、出手，玩家頭上出現傷害數字、HP 條下降（1000→928→856→…→0；`e5-spot-coeurl-lv10-aggro-hit.png`）。攻擊數值是專案規則 `field-level-baseline-v1`（implementation_choice）。HP 0 時用戶端沒有進入死亡狀態，也沒有跳出需要輸入的對話框；規則在脫戰 5 s 後復活，主機再把角色送回起點（implementation_choice，`warp` → ActorSetPos），實測 HP 1000、小地圖回到 29.4/24.9（`e5-revived-start-point.png`）。

## 5. 等級成長

- EXP：沿用規則值（每擊殺 40 職業 EXP，`RunService.CareerExperienceToNext = 100×等級`；專案規則，implementation_choice）。用戶端 EXP 條以 TC ParamGrow ExpToNext 等比例換算（例：規則 40/100 → 用戶端 120/300）；用戶端顯示的數字不是規則的數字。
- 封包順序（MEASURED handler，`level_packets.py`）：獲得 EXP = ACS 7 + UpdateClassInfo；升級 = UpdateClassInfo → ACS 10（LevelUpEffect）→ PlayerStats。實測：畫面「Level Up!」、聊天「等級提升了！ Local Tester升到了3級」、EXP 條 126/630、職業量譜解鎖提示（`e5-levelup-lv3-exp-bar.png`），Lv2 時用戶端自己顯示「學會了「火焰」技能」（`e5-learned-fire-lv2-hp352.png`）。
- **新技能：** V3.1 規則把選技資格固定在 run 進入時的等級（`PermanentLevelAtEntry`），所以同一個原野 run 裡升級不會出現火焰。處理（implementation_choice）：主機啟動時若續接的原野 run 進入等級低於目前等級，就結束它（擊殺 EXP 早已入帳、位置保留）並在原處開新 run；此路線沒有選技 UI，人類玩家的選項由主機代選：先選尚未擁有的 TC 動作，其次依構築偏好（與 AI 同伴相同），每次都寫入紀錄。
- **實測：** e5d（續用 e5c 存檔，Lv3）新 run 第一個選項就拿到火焰，整場火焰 32 發、暴雪 14 發，前 22 發全部有用戶端 473 與原生詠唱條。e5e（續用 e5d 存檔，Lv7）火焰 34、暴雪 13、雷電 8；火焰與暴雪 47/47 有原生 473（`e5-fire-native-castbar-lv8-party.png`：「火焰 發動中」、MP 3420、Lv8 經驗值 1372/3920）。**雷電（144，瞬發）8/8 沒有用戶端 473**：用戶端沒有執行排入的瞬發動作，原因未查（可能是 GCD 尚未結束時被下一筆覆寫，INFERRED）；效果仍以 seq 0 顯示。
- **前端修正：** e5d 後段（約 109 s 起）用戶端不再送 473。原因是舊的「1 s 內沒有 473 就補送 ActorCast + 冷卻」：用戶端的 473 隨 GCD 漂移晚到 0.93–1.01 s，補送讓本機玩家進入伺服器詠唱狀態，之後的排入全部被略過。現改為 2.0 s 內等待、不再補送 ActorCast/冷卻；e5e 0 次逾時。
- **存檔：** `state/original-client/careers.json`（Play-Original）；實驗用 `state/original-client-runs/<name>/`。e5c→e5d→e5e 依序沿用，等級 1→3→7→8 都保留。從未碰 `state/server-v31/careers.json`。

## E5 執行方式

```
sh work/original-front-build.sh test          # 自檢 19/19
cd work/original-client-run
.\run_e3.ps1 -Name e5c -AutoLogin -Bridge -CastQueue -Seconds 175 -ShotEvery 2 -Shots 88 -BridgeState 'state\original-client-runs\e5c' -ServerArgs '--e3-load all --e3-move --e3-allies --e3-party helpers --e3-script "5:auto off,10:goto 3927149,26:goto 3928013,42:goto 3927890,128:recruit,130:auto on"'
.\read_marker.py <pid>                         # E5 計數（只讀）
# 擁有者：Play-Original.cmd；/say 或 play-control.txt：recruit、disband、auto on、auto off、goto <instance>
```

## E5 測試

- Python：test_bridge 22/22、test_zone_c 40/40、test_e3 73/73、test_lobby_b 32/32、test_level_packets 68/68（study venv）。
- .NET：OriginalFront 自檢 19/19（E6 後 24/24）；Combat 95/0、Runs 37/0、Domain 19/0、JobEngine 36/0、JobQuests 23、Server.Checks 56/0/1 略過（E6 重跑：Combat 98/0，其餘相同）。
- 安裝目錄 232 檔、使用者資料 77 檔，與 install-before.xml / userdata-before.xml 比對 0 變動、0 缺少；結束後沒有遊戲、python、dotnet 殘留，54994–54996 無監聽。

## E5 剩餘缺口（依優先順序）

1. 瞬發動作（雷電）經佇列不會被用戶端執行：查 UseAction 對 0x750 佇列中瞬發 GCD 的處理，或改在用戶端 GCD 結束後才排入。
2. 規則與用戶端的節奏仍各自計時（用戶端 473 晚 0.1–1.0 s）：讓規則以用戶端的 473 為施法起點。
3. 人形怪（ModelChara 0）的外觀：NpcEquip/BNpcCustomize。
4. 同伴攻擊動作未在擷圖確認；同伴站位與玩家重疊。
5. 第 1 列玩家文字重疊；同伴名牌多出擁有者稱號。
6. 換區時同伴離隊只有 loopback 測試；手動按鍵、130→140 步行需擁有者操作。
7. 外連來源未定（見第 1 節）；若再出現，需擁有者決定是否加防火牆規則。
8. Scathe（Lv15）與 Manaward（Lv30）需 UnlockLink（65886/65889），封包未知。

---

# E6（2026-12-06）：擁有者回饋——同伴實際參戰、元素量譜、升級呈現來源、隊伍列 MP、能力技

實機證據為擷圖與紀錄，**不是真人試玩**。5 次實機（e6a–e6e，各 175 s；另有一次 e6c 在遊戲啟動前因 zone_c.py 語法錯誤中止，留下的規則主機已由我結束）。每次只看 loopback（conn-watch：127.0.0.1:54994/54995；計數 A=0、B=1）。最後一次後安裝目錄 232 檔、使用者資料 77 檔 0 變動，無殘留程序與監聽。證據：`evidence/original-client/e6-*.png`。

**證據包第二版的提醒仍適用**：用戶端不含怪物 AI、數值或 EXP；下列同伴站位、開打時機、怪物反擊與 EXP 都是專案規則（implementation_choice），不是官方行為。

## 1. 同伴實際參戰

- **原因（量測，self-test）：** 規則端沒有給同伴出手的機會，前端並沒有漏送。`field-companion-hold-v1` 讓同伴等到玩家第一擊命中才開打；1–10 級的野外怪常被那一擊打死，所以 MRD 一次都沒出手。開打後同伴改由戰鬥 autopilot 移動，三人會走到同一點。e5e 的紀錄也一致：MRD 0 次效果，ARC、CNJ 各 4–5 次。
- **修正（implementation_choice，只在 OriginalFront 開啟；預設關閉，其他主機不受影響）：**
  - `FieldWorlds.CompanionOpenOnPlayerCast`：玩家對已接戰怪物「開始」施法時，同伴就開打。
  - `FieldWorlds.CompanionFormation`（`original-front-formation-v1`）：
    - 每個同伴以玩家的目標（否則取最近的接戰怪）為自己的目標，由規則端 `SetTarget` 設定。
    - 近戰職業站在目標身邊 2.2 m 處，依隊伍位置錯開 ±0.6 rad。
    - 遠程與治療站在玩家那一側距目標 9–12 m、每人錯開 30°；若離玩家不到 3 m，再往側邊移 3.5 m。
    - 移動用同伴自己的步行（`SetMoveInput`，速度與碰撞不變），並面向目標。
  - OriginalFront 在同伴戰鬥時把朝向改為朝自己的目標。
- **規則端到用戶端：** 同伴的施法送 ActorCast，命中送 Effect，兩者都以同伴自己的 actor id 送出，動作 id 為規則端的 TC 動作。紀錄每一筆，例如 `CAST ally '蘇恩' id 0x4000002a action 119 1.50s`、`EFFECT ally '梅爾' id 0x4000002b action 97 -> 0x4000002e amount 160`。
- **實機：**
  - `e6-gauge-astral-fire-ally-hit-party-hp-e6a20.png`：怪物頭上的 160 傷害數字，對應同一秒的 `EFFECT ally '梅爾' … amount 160`；隊伍列第 3 列顯示蘇恩的「巨岩」詠唱條。
  - `e6-levelup-exp-line-first-ally-hit140-fire-gauge-e6c26.png`：沙漠毒蜥蜴上的 140，對應 `EFFECT ally '蘇恩' id 0x40000077 action 119 … amount 140`（e6c +65.3 s）。
  - `e6-allies-own-positions-e6b29.png`：三人分開站。
  - `e6-melee-ally-at-monster-healer-cure-e6b78.png`：璃奈貼在土狗身邊，隊伍列 HP 944，土狗在打她；蘇恩在後方詠唱；Cure 治療玩家 282，紀錄 `EFFECT ally '蘇恩' … action 120 … amount 282 heal`。
  - `e6-partylist-names-masked-mp-formation-e6e17.png`：遠程與治療離開玩家。
  - self-test：每個同伴都有自己的傷害或治療效果；同伴每次命中時，兩兩最近距離的中位數為 1.8 m。
- **未完成：**
  - 擷圖間隔 2 s，抓不到同伴揮武器或拉弓的瞬間。目前能證明的是傷害數字、隊伍列詠唱條和站位，**攻擊動作本身仍未在擷圖中確認**。
  - 1–3 級的怪物常在玩家 2 s 詠唱落地前就被同伴打死，玩家的施法被取消（`target-removed`）。這是規則平衡問題，見待辦。
  - e6b 在 `goto 3928013`（懸崖邊）約 120 s 處於戰鬥中卻沒有人出手；推測是目標在峽谷內、射程或視線不通（INFERRED，未查）。

## 2. 元素量譜

- **靜態分析（MEASURED，`gauge_packets.py` 檔頭；子代理以 Opus 完成）：**
  - ActorGauge 987（16 B）由 handler `0x8b4bd0` 寫入 JobGaugeManager：@0 ClassJob（THM 填 7）、@2 u16 計時（只用於天語）、@4 i8（+n 星極火、−n 靈極冰）、@5 靈極心、@6 通曉、@7 旗標。
  - HUD 在 manager 的 ClassJob 等於本地角色的 ClassJob 時開啟。不需要任何解鎖封包。
  - 這個版本沒有星極火／靈極冰的計時器。
  - 參考：karashiiro FFXIVOpcodes `ca02b50` Ipcs_tw.cs（ActorGauge 0x3DB）、machina `d8ab5a3`、ClientStructs `296b9cb` JobGauges.cs。
- **接線：**
  - 前端在每次 PlayerSpawn 後送一個空的量譜。
  - 規則主機把玩家實際的 `AstralFire`、`UmbralIce`、`UmbralHearts`、`Polyglot`、`Paradox`、`EnochianActive`（`ActorSnapshot`，即傷害與 MP 計算所用的同一份狀態）在改變時送成 `gauge` 訊息；前端轉成 987（紀錄 `GAUGE class 7 stance -1 … (rules AF0/UI1)`）。
- **實機：**
  - 靈極冰（藍）：`e6-gauge-umbral-ice-e6a12.png`（e6a +34.8 s `stance -1`）。
  - 星極火（紅）：`e6-gauge-astral-fire-ally-hit-party-hp-e6a20.png`（+37.3 s `stance +1`），另見 `e6-levelup-exp-line-first-ally-hit140-fire-gauge-e6c26.png`。
  - 量譜出現後，暴雪仍有原生 473（e6b +34.4 s），所以量譜本身不會擋住佇列。
- **未驗證：**
  - 等級 20 以上才有的 2 層、3 層。
  - 新規則循環（Fire、Thunder、Fire×5、Blizzard×3）中途切換到冰：e6e 的戰鬥太短，MP 從未用完。
  - 子代理提醒：用戶端的施法時間函式會讀量譜，3 層時可能改變用戶端的詠唱時間，尚未測。

## 3. 升級呈現的來源

**我們只送四種封包**（`level_packets.levelup_packets`，順序依實測 handler）：
1. ActorControlSelf 7（獲得 EXP）
2. UpdateClassInfo（等級、EXP）
3. ActorControlSelf 10（LevelUpEffect）
4. PlayerStats

前端與規則端都不畫任何圖、不送文字或音效。畫面上的內容都由用戶端依封包自行產生：

| 畫面元素 | 觸發封包 | 來源層級 |
|---|---|---|
| 「Local Tester獲得了N點經驗值」聊天行 | ACS 7 → LogMessage 588 | MEASURED case `0xa741a6` |
| 頭上的「N 經驗值」浮字 | ACS 7 | INFERRED（只在 ACS 7 後出現，未追程式） |
| 「等級提升了！ Local Tester升到了N級」 | ACS 10 → 每升一級 LogMessage 590 | MEASURED `0xa742cf` |
| 角色身上的升級特效 | ACS 10 → effect 0x74（`0x8128b0`） | MEASURED |
| 「Level Up!」大字 | 只在 ACS 10 後出現 | INFERRED（同一 handler 的逐級迴圈 `0x196cda0`，未追到繪製呼叫） |
| 升級音效 | — | **未驗證**：擷圖沒有聲音，也沒有錄音工具 |
| 「學會了「火焰」技能」與快捷列圖示 | 等級改變後由用戶端判斷 | INFERRED（`0x196cda0` 逐級迴圈；我們沒有送任何技能封包） |
| 「「元素量譜」開放了！」與新手指南條目（星極火與靈極冰、戰鬥、職能技能、加入小隊、極限爆發） | 用戶端自己的 JobHudManual／指南表 | MEASURED 表列（JobHudManual 39 → Hud 46，由 Action 141 火焰、2 級解鎖）；觸發時機 INFERRED |

- **與真實升級的差異：**
  - 已修正：造成升級的那一擊原本沒有 EXP 行（`gained_exp=0`）。現在先送 ACS 7，再送升級封包；e6c 實測聊天依序為「獲得了288點經驗值」→「等級提升了！…升到了13級」（`e6-levelup-exp-line-first-ally-hit140-fire-gauge-e6c26.png`）。
  - 擁有者提到 e5 擷圖裡兩行「獲得了90點經驗值」：這**不是重複**，是兩次擊殺。e5c 紀錄 425.36 s 玩家擊殺、425.86 s 同伴（`0x400000d1`）擊殺，各送一次 ACS 7。
  - 仍不同：
    - 用戶端顯示的 EXP 數字是規則 EXP 依比例換算的值（implementation_choice）。
    - 音效未驗證。
    - 真實伺服器的封包順序無錄包可比，目前順序依 handler 推得。

## 4. 隊伍列的 MP

- **靜態分析（MEASURED，`e5_party_mp.py` 檔頭；子代理以 Opus 完成）：**
  - 「helper」隊伍列（ACS 276/257，`0xe3cfc0`）只寫 HP 與最大 HP，資料來自 Buddy 表，**從不寫 MP 欄**。不論送什麼封包，helper 列都不會出現 MP（推測與真實 Trust 一致）。
  - 只有真正的隊伍（PartyList 136 → GroupManager → `0xe3fc30`）才顯示 MP。
  - 另一個發現：ACS 257 會把 Buddy 的 HP 與最大 HP 歸零，這就是 e5 同伴列 HP 有時顯示 0 的原因。
- **修正：**
  - helper 模式（預設）：每個同伴加入後送 StatusEffectList 851（HP、最大 HP、MP、最大 MP）。e6a 起同伴列 HP 正確顯示 1000（`e6-gauge-astral-fire-ally-hit-party-hp-e6a20.png`）。
  - 同伴的 MP 與最大 MP 改用規則值（NpcSpawn +0x5a/+0x5c、UpdateHpMpTp），不再固定為 10000。
  - 新增 `--e3-party partylist`：送 PartyList（玩家加同伴 4 人）。
- **實機（partylist）：**
  - 第 2–4 列出現 MP 條與數字：`e6-partylist-ally-mp-rows-e6d19.png`。
  - 數字會隨同伴花費改變：CNJ 施放巨岩後第 3 列從 10000 變成 9800（`e6-partylist-ally-mp-9800-after-stone-e6d40.png`；施法前為 10000，見 `…-e6d74.png`）。紀錄中 UpdateHpMpTp 的 MP 在 0x2710 與 0x2648 之間交替。
- **partylist 的副作用（量測）：**
  - 第 2–4 列的名字顯示為「其他遊戲角色」；e6e 改送本機非零 content id 仍然一樣。
  - 用戶端多次拒絕排入的施法（「目前狀態無法使用」「目標在射程之外」）：原生 473 在 e6d 為 6/10、e6e 為 4/13，helper 模式的 e6c 為 7/9。原因未查。
  - 因此**預設維持 helper**（名字正確、HP 正確、沒有 MP）；partylist 是可選模式（有 MP，但名字被遮、佇列較差）。

## 5. 能力技（utility-used）

- **規則到前端：**
  - OriginalFront 把 `utility-used` 轉成沒有數值的 `effect`（`utility=true`）。
  - 同伴的能力技以自己的 id 送 Effect，例如 e6b `EFFECT ally '璃奈' id 0x4000003e action 7531 … utility`（鐵壁）。
- **玩家的能力技（量測）：**
  - e6a 把玩家的醒夢（7560）送成伺服器 Effect（seq 0）後，用戶端拒絕之後所有排入的火焰（「目前狀態無法使用」，整場只剩 1 次原生 473）。
  - e6c 不顯示能力技時，火焰仍有 7/9 原生。
  - 改成交給用戶端的原生佇列（ACS 0x750）後，e6e 的醒夢在用戶端火焰詠唱中途排入（+34.9 s），用戶端沒有執行；下一發火焰仍正常（+36.5 s 原生）。
  - 現在預設為 `--bridge-player-utility queue`（無害，但玩家能力技仍看不到），另有 `effect` 與 `off` 兩個選項。
- **未完成：**
  - 玩家能力技的動畫與快捷列冷卻都沒顯示出來。
  - 用戶端自己的動作鎖對下一個 GCD 的延遲**無法量測**，因為能力技從未由用戶端執行。下一步：在用戶端 GCD 結束、下一個 GCD 排入前送出能力技。
  - 狀態圖示（醒夢、鐵壁的 buff）未送：StatusEffectList 會整份取代，要等規則端提供狀態清單後再一起送。
  - e6b-74 的擷圖中玩家周圍有藍色特效（醒夢 Effect 模式，+171.6 s），但無法和同時間的鐵壁區分，不算證據。

## E6 檔案

- `src/Reimagined.Server/FieldWorld.cs`：`CompanionOpenOnPlayerCast`、`CompanionFormation`、`FightTarget`、`FormationPoint`。預設關閉。
- `src/Reimagined.OriginalFront/Program.cs`：
  - 開啟上述兩項；同伴朝向；`gauge` 訊息；hp 與 spawn 訊息帶 `mpMax`；`utility-used` 轉換。
  - self-test 新增：獨自施放到靈極冰、每個同伴都有效果、同伴分開站、MP。結果 24/24。
- `work/original-client-run/`：
  - `bridge_front.py`：ActorGauge、StatusEffectList、PartyList 模式、同伴 MP、能力技模式、升級時的 EXP 行、同伴施法與效果紀錄。
  - `zone_c.py`：`--bridge-gauge`、`--bridge-player-utility`。
  - `test_bridge.py`：25/25。
  - 新增 `gauge_packets.py`、`test_gauge_packets.py`（25/25）、`e5_party_mp.py`（自檢通過）。

## E6 待辦（依優先順序）

1. 玩家的能力技：改在用戶端 GCD 結束後才排入，量測用戶端動作鎖的延遲；同伴與玩家的狀態圖示。
2. 低等怪物被同伴秒殺，玩家施法落空（規則平衡）：例如同伴改在玩家施法落地後才出手、只用在等級接近的怪，或降低同伴傷害。需要擁有者決定。
3. partylist 模式的名字遮蔽與佇列拒絕（查 `0xa83a80` 的名字分支與 ActionManager 的拒絕條件）；在那之前維持 helper（沒有 MP）。
4. 同伴攻擊動作的擷圖：提高擷圖頻率，或在 Effect 送出時立即擷圖。
5. e6b 懸崖邊的戰鬥停滯（射程或視線）。
6. 2、3 層量譜與新循環的冰火切換畫面；3 層時用戶端施法時間的變化。
7. 升級音效的驗證需要錄音，或由擁有者確認。

---

# E7（2026-12-06）：原生能力技與鎖定時間、雷電、隊伍列名字、狀態圖示、同伴動作、拒絕與停滯、量譜提示、等級相符的怪物

實機證據為擷圖與紀錄，**不是真人試玩**。共 5 次實機：e7a、e7b（Lv13–15）、e7c、e7d、e7e（測試等級 35）。每次都開著 conn-watch，只連 loopback。證據：`evidence/original-client/e7*.png`。用戶端的機制分析由兩個 Opus 子代理完成（腳本：`work/original-client-study/e7_*.py`）。數值或行為若取自模擬器，標為 implementation_choice 或 REFERENCE。

**動作 id 更正（MEASURED）：** 7560 是「昏亂」（Lv8，對敵），醒夢是 7562（Lv14），即刻詠唱 7561，魔泉 158 只屬 BLM，星靈移位 149。E6 文件把 7560 誤標為醒夢；規則資料本身是對的。

## 1. 玩家能力技：原生執行，並量測鎖定時間

- **用戶端佇列（MEASURED）：**
  - ActionManager 只有一格佇列（+0x68..+0x88）。用戶端施法中（[AM+0x24]）或動作鎖定中（[AM+8]）時，這一格保留不動。
  - `0x8a5de0`：若該動作所屬的冷卻群組還剩超過 0.5 s（float `0x1fdbfa8`），用戶端會**默默丟棄**佇列。
  - 其餘情況下 UseAction(mode 1) 只執行一次，然後清空這一格。
  - 自身類的動作，目標會被換成玩家（`0x8aaa10`）。
- **前端佇列（`bridge_front.py` `_q_submit`/`_q_pump`）：**
  - 同時只有一個 0x750 在途；收到用戶端 473 才放下一個。
  - GCD 要等到用戶端 GCD 剩 ≤ 0.45 s 才送；能力技可在用戶端詠唱途中送（用戶端會保留到詠唱結束）。
  - 1.6 s 沒有 473 就釋放這一格。
- **實機（e7a）：**
  - 昏亂 7560 原生執行（seq 2），快捷列顯示冷卻 89，同時火焰在詠唱。見 `e7-addle-native-hotbar-recast89-fire-castbar-no-gauge-notice-e7a12.png`。
  - 59 次送出中 58 次有原生 473。
- **鎖定時間（MEASURED，實機）：** 能力技的 473 到下一個 GCD 的 473 相隔 **0.608 s**（`LOCK oGCD 7560 request -> GCD 141 request 0.608 s`；GCD 在能力技要求後 0.404 s 就已排入）。
  - 解讀：前端隨 Effect 送出的鎖定 0.6 s（Effect +0x10），加上約 8 ms 往返。
  - 用戶端對瞬發 473 自己設的 0.5 s（`0x899e22`）會被 Effect 的 +0x10 取代；所以實際鎖定由伺服器決定。規則用的 0.6 + 0.1 s 與此一致。
  - e7d 另有一筆 0.884 s，但那次 GCD 在 0.758 s 才排入（被前端的 GCD 閘門擋住），不能當作鎖定時間。

## 2. 瞬發 GCD（雷電）

- **原因（MEASURED）：** 雷電 144 的 PrimaryCostType 為 10、值 3870（雲砧）。用戶端要求玩家身上有狀態 3870，否則顯示 LogMessage 572 並且不送要求（`0x89cffc`）。
- **修正：** 排入雷電前，先送一份含 3870 的玩家 StatusEffectList（`REQUIRED_STATUS`）。
- **實機：** e7a 雷電原生 seq 10；`e7a-thunder-native-floating-text-e7a-20.png` 顯示原生浮字「雷電 100」。同一場稍後另一發雷電（:17）沒有 473，原因未查。
- **持續傷害跳數：** 改成由目標送 ActorControl 23（0, 3, 數值）（REFERENCE Sapphire HPFloatingText），不再重播玩家的雷電 Effect。浮字**尚未在擷圖中確認**。

## 3. 隊伍列的名字與 MP

- **原因（MEASURED）：** 「其他遊戲角色」是 Addon 14831，是黑名單的名字覆寫（`0x17c6600 → 0x91fa00`）。黑名單 InfoProxy 的 +0x19f6 bit0 未設時就會套用。這個位元只由「第一次 InitZone 的 u16 @0x12 bit 0x0002」設定（`0x755cd9`）。
- **修正：**
  - 登入時的 InitZone 帶旗標 0x0002（`--initzone-flags`）。
  - PartyList 每列的寵物 id 填 INVALID；MP 與最大 MP 分開填。
  - 每列 @0x5c 寫入該成員的狀態（30 × 12 B）。
- **實機：** 名字與 MP 同時顯示，見 `e7-partylist-own-names-and-mp-e7a-t02.png`。
- **預設改為 partylist**（`Play-Original.ps1`）。
- **拒絕次數：** 改動後的拒絕都另有原因（射程、視線、目標，見第 6 節），沒有觀察到因 partylist 而增加。**這不是同條件的 helper 與 partylist 對照**：那次對照沒做。

## 4. 狀態圖示

- **規則到前端：** OriginalFront 送出 `status` 訊息，內容包括：
  - 規則的資料狀態（`EffectStatuses`，具 TC SourceStatusId）；
  - Thunderhead → 3870；LucidUntil → 1204；
  - 由事件推得的狀態：昏亂 1203（在目標）、醒夢 1204、即刻詠唱 167、沉穩詠唱 160、鐵壁 1191，以及雷電 161、中雷電 162、勁風 143、中勁風 144 等 DoT。秒數用規則自己的值。
- **前端：**
  - 玩家、怪物：送 StatusEffectList 851（整份取代；怪物保留 HP）。
  - 同伴：送 helper 列的 851，partylist 模式下另重送 PartyList（@0x5c）。
- **狀態 id 來源（INFERRED）：** 依 TC Status 與 Action 名稱相同比對，尚未找到其他來源佐證。
- **實機：**
  - 雷電能通過 3870 檢查，證明玩家身上的 851 有被用戶端套用。
  - **但任何擷圖都看不到玩家的狀態圖示**。
  - 怪物的減益：e7f 用戶端自己選中巨人時，目標列顯示原生的雷電 DoT 圖示與剩餘秒數（`e7f-target-thunder-dot-icon-21s-gauge-af2-fire-castbar-e7f-24.png`）。
  - 同伴列的狀態：所有實機都沒有送出同伴狀態（規則端在這些戰鬥中沒有產生同伴的狀態），所以沒有實機證據。
  - **玩家自己的狀態圖示與同伴列的狀態仍未完成。**

## 5. 同伴攻擊動作

- **觸發擷圖：** 同伴 Effect 送出時，前端寫入觸發檔（`--bridge-shot-trigger`）；`capture_window.py --trigger` 立刻連拍 4 張，間隔 0.15 s。
- **實機（e7b）：** 弓箭手「強力射擊」：Effect 在 420.141 送出，420.607 的擷圖拍到拉弓中的動作。見：
  - `e7-ally-arc-heavy-shot-mid-animation-e7b-t03-1.png`
  - `e7-ally-arc-heavy-shot-crop-e7b-t03-1.png`
  - `e7-ally-arc-heavy-shot-trails-e7b-t03-2.png`（另見 MRD 的軌跡）
- **自動攻擊：** 規則端沒有同伴的自動攻擊事件，所以前端無從呈現。這是規則缺口。

## 6. 戰鬥停滯與拒絕

- **原因（MEASURED，`0x894aa0`）：**
  - 「目標在射程之外」（566）：射程 = 動作射程 + 雙方的命中半徑（`0x894b67`），另有垂直檢查（`0x894c1b`）。
  - 「看不到目標。」（562）：視線檢查。
  - 「目前狀態無法使用」（579）：條件檢查 `0x8a16d1`。若在用戶端詠唱時送 seq 0 的玩家 Effect，會清掉 cast-info（`0x8b9bc5`）；用戶端的 Conditions 0x1b/0x57 就不再清除，之後每個要求都會得到 579。
- **e6b 的懸崖停滯：** 原因是目標在不同高度、看不到。
- **修正：**
  - `FieldWorld.EngageSameGround`（只有 OriginalFront 開啟）：自動接戰與周邊的接戰只限高度差 ≤ 6 m 且視線通的怪。
  - OriginalFront 的 `EngageChoice`：選最近、還活著、等級 ≥ L−3、高度差 ≤ 6 m、24 m 內且規則碰撞視線通的怪。
  - 用戶端詠唱中不送 seq 0 的玩家 Effect。
  - **新增（e7e 後）：** 佇列中還有已送出、尚未回應的要求時，也不送 seq 0 的玩家 Effect。
    - e7d 與 e7e 的 579 都發生在同一個時序：上一個沒有回應的 GCD 的補送 Effect（seq 0），在下一個佇列送出後 2–6 ms 才送出，而用戶端正好在那一刻開始那次詠唱。時間點為 e7d 380.671 佇列、380.673 Effect、380.680 用戶端 473；e7e 751.645、751.651、751.657。
    - 之後整場都得到 579：`e7d-579-after-seq0-race-e7d-85.png`、`e7e-579-after-seq0-race-fire3-319-e7e-26.png`。
    - 前一個推論「有 seq 的 Effect 比用戶端詠唱結束早 8 ms 送達」**已被推翻**：e7e 已把那個 Effect 延後（755.259 送出），但 579 仍然出現。
  - 「延後到用戶端詠唱結束」改為選項 `--bridge-effect-hold 1`，預設關閉，原因有二：
    - 用表格詠唱時間估的結束點晚了約 0.37 s。
    - 延後會把能力技到 GCD 的鎖定拉長到 0.975 s（0.37 s 延後加 0.6 s 鎖定，與「鎖定由 Effect 到達起算」一致）。
    - 若開啟：用戶端的下一個 473 證明上一個詠唱已結束，延後中的 Effect 會立即送出。
- **實機：**
  - e7b（修正 EngageChoice 之前）：視線拒絕（`e7-los-refusal-thunder-e7b14.png`），以及對 30 m 外目標的射程拒絕（`e7-out-of-range-refusal-target-30m-e7b-t01-0.png`）。
  - e7e（Lv35，EngageChoice 修正後）：
    - 沒有射程或視線拒絕。
    - 7/12 原生；其餘 5 次中，4 次是目標在用戶端執行前已被打死（規則的上一發或同伴），1 次是上述 579。
    - 招募後，同伴擊殺 Lv24 巨人的速度快於玩家的詠唱（`target-removed`）。
  - e7f 的驗證結果見本節最後。
- **規則與用戶端的時間差（規則端，只描述不修改）：**
  - 規則的施法在佇列送出時開始；用戶端的詠唱慢約 1–1.4 s，因為要等上一次詠唱與 GCD 結束。
  - 結果是規則的下一發（例如暴雪）常在用戶端還在詠唱大火焰時就打死目標；用戶端保留的佇列之後會打到已死的目標。
  - 根本解法是讓規則在收到用戶端 473 時才開始施法，需要修改 Combat，本次未做。
- **未處理（規則端）：** 規則沒有在施法前檢查射程與視線，所以仍會對打不到的目標開始施法；前端只能讓用戶端拒絕。

## 7. 「元素量譜」開放了！ 提示

- **用戶端行為（MEASURED）：**
  - PlayerSetup byte 0x866 bit 0x80（PlayerStateFlag 15）會壓下這個提示，並默默標記為已看過。
  - 真正關閉提示只有兩種情況：點擊（`0xeab3e0`），或換職業（vf12）。
  - 已看過的狀態存在用戶端的 FlagStatusModule（使用者檔案）。
- **處理：** 預設 `--tutorial-seen 1`，提示不出現，見 `e7-addle-…-no-gauge-notice-e7a12.png`。
- **與要求的差異：** 這是「不出現」，不是「出現一次後自動消失」。只靠封包做不到後者。

## 8. 等級相符的怪物與量譜 3 層

- **規則端：**
  - `--test-career-level N`：只限 `state/original-client-runs/` 下的狀態，在兩場之間提升職業等級（測試輔助，會寫入紀錄）。
  - `MoveNearMonster`：從生成資料集選等級在 L−2..L+1 的地點。
  - e7c 的紀錄：「TEST LEVEL THM 16 -> 35」。
- **e7c 的問題：** 每個要求都得到「無法指定目標。」（`e7c-lv35-giant-invisible-cannot-target-refusal-e7c-13.png`），畫面上也看不到怪物。
  - **原因（MEASURED，TC 表）：** 月滴巨人的 BNpcBase 109–111 用 ModelChara 12，它是 Type 2（亞人，d1009），外觀部件來自 NpcEquip 356–358。前端的 NpcSpawn 沒有帶裝備，所以模型不顯示，也無法選為目標。
  - **修正：** `gen_bnpc_models.py` 從 TC 表加入 NpcEquip、ModelChara.Type 與 BNpcCustomize；前端對敵人寫入裝備欄（CommonSpawn +0x10 武器、+0x1fc 裝備）。服務的 323 種 BNpcBase 中有 136 種有 NpcEquip，之前都可能是隱形的。73 種有 BNpcCustomize（Type 1 人形），目前只記錄、還沒送出。
- **e7d（修正後）：**
  - 巨人顯示並可選取（名牌「24級 月滴打樁巨人」），大火焰原生詠唱：`e7d-giant-npcequip-visible-native-fire3-castbar-e7d-14.png`。
  - **星極火 3 層**原生顯示，同畫面還有大火焰與 EXP 浮字：`e7d-gauge-astral-fire-3-native-fire3-exp-e7d-18.png`。
  - 17 次送出中有 7 次原生；其餘都在第 6 節的 579 之後。
- **仍未達成：**
  - 「MP 耗盡後轉冰」的畫面：140 號地區（西薩納蘭）最高只有約 24 級的怪；Lv35 時一兩發就打死，擷圖所見的 MP 最低為 6800。規則在每隻怪之間切到靈極冰 1（`stance -1`），那不是耗盡 MP 後的轉冰。
  - 140 號地區沒有 Lv33 以上的怪，所以 Lv35 時「等級相符」做不到；需要到其他地區（生成資料集另有地區，但前端目前只服務 140/141）。

## 9. 規則端新事件（協調者通知：RoleRotation 治療與坦克）

- **OriginalFront：**
  - `healed` 若 Detail 為 `hot:<status>`，`effect` 訊息帶 `tick:"hot"`。
  - `raised` 轉成 `raise` 訊息（id、hp）。
  - `status-cleansed` 與同伴的 `strategy-rule` 轉成 `log`（紀錄如 `strategy-rule companion-… ranged.uptime -> mrd.tomahawk`）。
  - 有 TC `sourceStatusId` 的狀態走既有的 `EffectStatuses` 路徑，包括再生 158、醫濟 150 與坦克減傷；鐵壁由 `utility-used` 加上持續時間產生。
- **前端：**
  - HoT 與 DoT 的跳數（任何來源）改為由目標送 ActorControl 23，參數為 4（治療）或 3（傷害）。
  - `raise`：刪除倒地的同伴，以規則的 HP 立刻重新生成（站著），再重送隊伍列。這是 implementation_choice：目前沒有量測到 NPC 的復活封包。**用戶端是否正常顯示尚未驗證。**
- **實機：** e7e、e7f 的同伴對 Lv24 巨人沒有受到需要治療的傷害，沒有觸發治療、HoT、復活或坦克減傷。**這些呈現都只有自檢，沒有實機證據。**

## E7 驗證：e7f（Lv24，對等級相符的月滴巨人）

- **條件：** `--test-career-level 24`，狀態目錄全新。單人到 130 s，之後招募。預設設定（不延後 Effect，有 seq 0 閘門）。
- **原生比例：** 21 次送出中 19 次有原生 473。
  - 釋放紀錄有 3 次，但其中一個 473（437.556）其實是 `:20` 的回應，被舊的比對規則（取最舊的同動作項）算成 `:19`。
  - `:19` 在怪物 NpcSpawn 的同一毫秒送出，用戶端顯示「無法指定目標。」（`e7f-cannot-target-queue-same-ms-as-spawn-e7f-66.png`），因為那時用戶端還沒有這個角色。
  - 能力技 `utility:21` 的目標在 0.4 s 後被打死。
  - 整場沒有 579。
  - **修正（實機前）：** 對生成不到 0.6 s 的目標不送佇列（`SPAWN_SETTLE_S`）；473 改為對應最新送出的同動作項（用戶端只有一格佇列，後送的會取代先送的）。
  - 但 seq 0 閘門在這場**一次都沒有觸發**，所以「閘門修好了 579」只是推論，還沒有實機證明。
- **目標狀態圖示（第 4 項）：** 用戶端自己選中巨人，目標列顯示原生的「雷電」DoT 圖示和剩餘 21 秒。畫面上同時有星極火 2 層、火焰詠唱條與傷害浮字：`e7f-target-thunder-dot-icon-21s-gauge-af2-fire-castbar-e7f-24.png`。紀錄 `STATUS enemy '月滴運石巨人' [(161, 23.9)]`，`DOT tick … amount 45 (ActorControl 23 from the target)`。
- **靈極冰 2 層：** 開場時規則的元素狀態是 UI2，原生顯示為藍色加兩個冰標記，同時有暴雪詠唱與巨人打玩家的 164：`e7f-gauge-umbral-ice-2-native-blizzard-giant-hits-e7f-16.png`。
- **MP 耗盡後轉冰：仍未取得。** 每隻巨人在 10 s 內死亡；紀錄中只有 3 筆量譜變化（UI2、AF1、AF2），之後一直是星極火 2 層，從未轉冰；擷圖所見的 MP 最低為 8400。
- **最終程式的隊伍列：** 招募後的隊伍列顯示同伴名字（璃奈、梅爾；詠唱中的列改顯示技能名）、HP 與 MP（8400/10000/9800/10000）；同伴頭上有名牌，圍著巨人作戰。見 `e7f-partylist-names-mp-allies-fighting-fire-castbar-e7f-93.png`。
- **Lv24 單人時玩家 HP 一度降到 16**（e7f-24），規則端的怪物傷害對單人偏高。這只記錄，不調整數值。

## E7 檔案

- `work/original-client-run/bridge_front.py`：
  - 佇列與節奏：`_q_*`、`_client_request` 的 LOCK 紀錄。
  - 雷電前補 3870；seq 0 閘門（用戶端詠唱中、佇列尚有未回應的要求時都不送）；可選的 Effect 延後與提前釋放。
  - 狀態清單：玩家、同伴、怪物；PartyList 的狀態欄。
  - DoT 與 HoT 改用 ActorControl 23；`r_raise`。
  - 敵人帶 NpcEquip 裝備；觸發擷圖 `_shot`。
- `work/original-client-run/zone_c.py`：InitZone 登入旗標，PlayerSetup 0x866 bit 0x80，以及選項 `--initzone-flags`、`--tutorial-seen`、`--bridge-shot-trigger`、`--bridge-effect-hold`。
- `work/original-client-run/e3_exp.py`：PartyList 的寵物 id、MP、狀態欄。
- `work/original-client-run/capture_window.py`、`run_e3.ps1`：觸發連拍（`-ShotTrigger`）。
- `work/original-client-run/sheets/gen_bnpc_models.py`、`data/original-client/bnpc-models.json`：NpcEquip、ModelChara.Type、BNpcCustomize。
- `Play-Original.ps1`：預設 partylist。
- `src/Reimagined.OriginalFront/Program.cs`：
  - `--test-career-level`、依等級挑選起點、`EngageChoice`、狀態訊息、新事件的轉換。
  - self-test 28 項。
- `src/Reimagined.Server/FieldWorld.cs`：`EngageSameGround`、`EngageVerticalLimit`，預設關閉。
- 測試：
  - `test_bridge.py` 42/42、`test_zone_c.py` 42/42、`test_e3.py` 75/75。
  - 其餘 Python 測試照舊通過。

## E7 待辦（依優先順序）

1. **規則施法與用戶端詠唱的時間差（Combat，只描述）：** 規則在佇列送出時就開始施法，比用戶端早約 1–1.4 s，規則的下一發會在用戶端詠唱途中打死目標。應改為收到用戶端 473 才開始施法，並在施法前檢查射程與視線。
2. **玩家狀態圖示：** 851 已被用戶端套用（雷電能通過 3870 檢查），但擷圖中看不到圖示。要查 StatusEffectList 在本地玩家身上的顯示條件（需要 Opus 靜態分析）。
3. **實機證明：** 需要一場讓 seq 0 閘門觸發的實機，並確認之後沒有 579。`SPAWN_SETTLE_S` 與「對應最新送出項」也是 e7f 之後才加，尚未實機驗證。
4. **MP 耗盡後轉冰的畫面：** 需要更耐打的怪，或在 141 以外的地區提供等級相符的生成。
5. **復活、HoT、坦克減傷的實機呈現：** 需要同伴會受傷的戰鬥。`r_raise` 的刪除後重生尚未驗證。
6. **人形怪的 BNpcCustomize（73 種）：** 目前沒送，外觀可能不對。
7. **「元素量譜」提示：** 目前是不出現，不是出現後自動消失。
8. **同伴的自動攻擊：** 規則端沒有這種事件。
9. **雜項：**
   - e7a 有一發雷電沒有 473。
   - OriginalFront self-test 的 E6 隊形檢查不穩定，5 次中失敗 1 次（中位數 1.5 m，等於門檻）。

# E8（2026-12-06）：用戶端計時的施法、MP 循環、同伴自動攻擊、狀態圖示、人形怪、載入保護

實機證據為擷圖（PrintWindow，無輸入）與紀錄，**不是真人試玩**。四次實機 e8a–e8d，conn-watch 全程只有 127.0.0.1；安裝目錄（install-before.xml 232 檔）與使用者資料（userdata-before.xml 77 檔）比對 0 變動、0 缺少。MEASURED／INFERRED 標記同前。

## 1. 玩家施法以用戶端的 473 為準（第 1 項）：計時完成；「零取消」未達成

- **規則（`src/Reimagined.Combat/ClientTimed.cs`，新檔；`Casting.cs`、`CombatWorld.cs`、`StrategyRunner.cs`、`State.cs` 加法式修改）：**
  - `SetClientTimed(actor)` 後，自動決策不再開始施法，而是發出 `cast-intent`（射程、視線、資源、MP 檢查都在 `Intend` 之前）。
  - 前端把 intent 放進用戶端佇列（0x750）；用戶端的 473 到達時送 `confirm`，`ConfirmIntent` 在**當下的 tick** 開始施法（`BeginAbility` 再檢查一次射程與視線），GCD 與動作鎖從這一刻起算；與規則剩餘的 GCD/鎖相差 ≤ 12 tick 時對齊用戶端（`cast-confirmed` 的 amount 記錄對齊的 tick 數）。
  - intent 逾時 3 s、目標消失、確認被拒或前端回報 `intent-failed` 時作廢（`cast-intent-expired`）。同伴仍由伺服器計時。
  - **e8a 發現並修正：** 施法中確認的能力技（e8a seq 2 昏亂）回傳了正在詠唱的大火焰 instance，使大火焰的 Effect 用了 seq 2。改為只取這次確認新開始的 instance（`StartedInstance`）。修正後的實機：e8d 47 次確認、47 個不同 instance；但 e8d seq 2 昏亂確認時規則已是 MP 8000、星極火 3（大火焰在容許差內已結算），**不是**施法中確認的情況，所以這個修正唯一的實機發生點仍是修正前的 e8a seq 2。自檢新增「每次確認都是新 instance」，但沒有證明自檢會走到「施法中確認能力技」這條路徑。
- **前端（`bridge_front.py`）：** `r_intent` 排入佇列；`on_action` 對應 intent 後送 `confirm`；`r_confirmed` 送 ActorCast（規則的詠唱秒數），被拒則 ACS 700；釋放、過期、無人回應時送 `intent-failed`。同一次施法的所有 Effect（範圍技每個目標）都用請求的 seq。
- **e8d 時間線（Lv35，153 黑衣森林南部林區，單人；時間以 seq 1 的用戶端請求為 0；「請求→效果」= 前端送出 Effect 的時間減用戶端請求時間）：**

| seq | 動作 | 用戶端請求 s | 規則開始 s | 延遲 ms | 規則詠唱 s | 效果送出 s | 請求→效果 s | 傷害 | 開始時 MP | 量譜 |
|---|---|---|---|---|---|---|---|---|---|---|
| 24 | 152 大火焰 | 76.801 | 76.815 | 2 | 1.75 | 78.548 | 1.75 | 319 | 10000 | UI3 |
| 25 | 147 中火焰 | 79.535 | 79.547 | 3 | 3.00 | 82.549 | 3.01 | 158 | 10000 | AF3 |
| 26 | 147 中火焰 | 83.152 | 83.179 | 2 | 3.00 | 86.151 | 3.00 | 158 | 7000 | AF3 |
| 27 | 147 中火焰 | 86.753 | 86.781 | 2 | 3.00 | 89.750 | 3.00 | 158 | 4000 | AF3 |
| 28 | 142 暴雪 | 90.361 | 90.381 | 4 | 1.00 | 91.348 | 0.99 | 198 | 1000 | AF3 |
| 29 | 142 暴雪 | 92.862 | 92.882 | 3 | 2.00 | 94.884 | 2.02 | 198 | 3500 | UI1 |
| 30 | 7560 昏亂 | 94.871 | — | 1 | 0 | 94.885 | 0.01 | — | 8500 | UI2 |
| 31 | 142 暴雪 | 95.496 | 95.513 | 2 | 2.00 | 97.482 | 1.99 | 198 | 8500 | UI2 |
| 32 | 152 大火焰 | 98.096 | 98.115 | 3 | 1.75 | 99.848 | 1.75 | 319 | 10000 | UI3 |
| 33 | 147 中火焰 | 100.630 | 100.649 | 2 | 3.00 | 103.648 | 3.02 | 158 | 10000 | AF3 |
| 34 | 147 中火焰 | 104.264 | 104.281 | 2 | 3.00 | 107.282 | 3.02 | 158 | 7000 | AF3 |
| 35 | 147 中火焰 | 108.032 | 108.049 | 2 | 3.00 | 111.048 | 3.02 | 158 | 4000 | AF3 |

  - 全部 47 次確認：請求到規則開始 1–6 ms，請求到效果等於規則詠唱時間 ±0.03 s；0 個 seq 0 Effect。
  - **取消：** e8d 3 次（seq 8、23、44），全部是 `actor-downed`，即玩家被打倒（Lv33 亡魂群每下 224，玩家 2370 HP，175 s 內倒 3 次）。**沒有因計時造成的取消**；但「2 分鐘戰鬥零取消」這個條件在 e8d 沒有達成，原因是單人時怪物壓力（規則數值，implementation_choice，未調整）。e8a 同樣 1 次 `actor-downed`。
  - e8a 的連續火炎（seq 15–20，6 發，MP 10000→400，每發 2.00 s）同樣對齊：`e8a-montage-frames55-67-six-fire-casts-af3-mp10000-to-400.png`、`e8a-fire-af3-castbar-mp5200-matches-rules-seq18-e8a-62.png`。
  - **差異（MEASURED，只記錄）：** 星極火 3 時規則的暴雪詠唱 1.0 s，前端紀錄的用戶端表值 2.0 s；用戶端詠唱條仍走 2 s，傷害在 1 s 時出現。**（E9 更正：判讀錯誤。「用戶端表值」只是 Action 表的基本值；用戶端在星極火 3 也把冰系詠唱減半，e8d-91 詠唱條剩 00.92、e8d-92 已無詠唱條，見 E9 第 1b 節。）**大火焰在靈極冰 3 時兩邊都是 1.75 s（e8a-73 詠唱條剩 1.01 s）。
- **未回應的佇列（MEASURED，擷圖紅字）：** e8b intent 28 與 e8c seq 31/32 用戶端顯示「目標在射程之外。」（`e8b-client-refusal-target-out-of-range-intent28-e8b-76.png`、`e8c-client-refusal-target-out-of-range-party-full-hp-e8c-120.png`）。規則用中心距離 ≤ 25 m 且判定可達；用戶端認為不可達。原因未查（可能是怪物位置不同步或高度差），列為待辦。e8b intent 26 送出時用戶端仍在詠唱（剩 1.01 s），用戶端丟棄。
- **MP 不足（MEASURED，擷圖紅字）：** e8b 最後 7 個 intent（38–41、43–46，大火焰 152，星極火 3，規則 MP 3600）用戶端都沒有送請求，畫面顯示「MP不足。」（`e8b-client-refusal-mp-insufficient-fire3-af3-mp3600-e8b-153.png`，裁切 `…-crop-e8b-153.png`）。規則認為 MP 足夠並一直重排大火焰直到場次結束（每次 1.6 s 後 `intent-failed no-request`）。原因 INFERRED：用戶端在星極火時的大火焰 MP 消耗高於規則的消耗（未查表）。這是規則與用戶端資源規則不一致，列為待辦；另外規則在連續被拒時沒有改選其他技能。

## 2. 足夠長的戰鬥與 MP 循環（第 2 項）：完成

- **HP（implementation_choice，`data/original-client/level-health.json`，`sheets/gen_level_health.py`，規則 `original-front-level-hp-v1`）：** 玩家與同伴最大 HP = max(1000, round(10 ×（12 + 6.625 ×（L−1））× ClassJob HP 修正 / 100))。THM Lv35 = 2370、Lv44 = 2970。理由：與規則的怪物傷害同一斜率（每下約 1/10 HP）。MP 上限 10000（ParamGrow MpModifier）。
- **怪物 HP：** 生成資料集有單一觀測值時用 observation_cluster，否則 `FieldMonsterRules.Health`（field-level-baseline-v1）；傷害由規則計算，用戶端顯示的數字就是規則的數字。
- **地區：** 153（387 個生成點，check_spawns 0 問題），Lv35 對 Lv33 亡魂。
- **畫面（e8d，與規則紀錄逐格對應）：** 星極火 3、MP 1000、暴雪詠唱（seq 28）→ 靈極冰 1、MP 3500（seq 29）→ 靈極冰 2、8500 → 靈極冰 3、10000、大火焰（seq 32）→ 星極火 3、中火焰（seq 33）：`e8d-montage-frames89-101-af3-mp1000-ui1-ui2-ui3-fire3-af3-fire2.png`、`e8d-af3-mp1000-blizzard-castbar-e8d-91.png`、`e8d-umbral-ice1-mp3500-blizzard-castbar-e8d-93.png`、`e8d-umbral-ice3-mp10000-fire3-castbar-e8d-98.png`、`e8d-astral-fire3-fire2-castbar-back-to-fire-e8d-100.png`。e8a 另有 `e8a-umbral-ice1-mp2900-…-e8a-69.png`、`e8a-umbral-ice3-mp10000-fire3-castbar-back-to-fire-e8a-73.png`。
- 規則的冰系施法在同一次結算中回 MP，所以「靈極冰 3 且 MP 很低」不會同時出現；畫面上的低 MP 是靈極冰 1 的 2900/3500。

## 3. 同伴的自動攻擊（第 3 項）：完成

- **規則（`src/Reimagined.Combat/AutoAttack.cs`，新檔）：** `CombatWorld.AutoAttacks`（預設關，OriginalFront 開）。物理職業（GLA/PLD、MRD/WAR、PGL/MNK、LNC/DRG、ROG/NIN、ARC/BRD 等）在有仇恨的目標於 3.5 m（遠程 25 m 且有視線）內、未詠唱時，每 3.0 s 一擊（implementation_choice，未取武器延遲），威力 90（近戰）/80（遠程）乘武器倍率；事件為 `auto-attack`／`auto-shot`，SourceAction 7「攻擊」/8「射擊」（TC Action）。
- **前端：** Effect 由同伴送出，action 7/8、動畫 7/8、傷害浮字。
- **實機 e8b：** WAR「璃奈」13 次 action 7（90），BRD「梅爾」25 次 action 8（80）。`e8b-war-ally-auto-attack-90-flytext-human-monster-e8b-140.png`（裁切 `…-crop-e8b-140.png`）：璃奈貼著「第五大隊劍鬥士」，浮字 90；紀錄 `471.157 EFFECT ally '璃奈' action 7 -> 0x4000000f amount 90`，擷圖在 1.4 s 後（浮字仍在）。揮擊動作本身在 `e8b-war-ally-melee-swing-crop-e8b-42.png`（同畫面的 80 是弓箭手的射擊，90 被快捷列遮住）。
- JobSim：自動攻擊預設關，golden 不受影響（見工程檢查）。

## 4. 狀態圖示（第 4 項）：玩家部分完成；同伴與復活未取得

- **玩家圖示：E7 的「看不到」是判讀錯誤。** 靜態分析（`work/original-client-study/e8_findings.txt`）沒有找到擋本地玩家的條件：851 → 0xa71a00 → Character+0x23a0 的 StatusManager，HUD 讀同一份。唯讀記憶體探針（`e8_status_probe.py`，`run_e3.ps1 -StatusProbe`）在 e8a 讀到 3870 與 1204（醒夢 20.7 s 遞減），畫面左上的狀態列同時顯示兩個圖示與 20 秒：`e8a-player-status-icons-lucid-20s-thunderhead-crop-e8a-69.png`。回頭看 E7，e7a 第 13 張左上也有雲砧圖示：`e7a-player-status-icon-thunderhead-present-top-left-e7a-13.png`。沒有修改程式。
- **同伴狀態與復活：未取得。** e8b（Lv44 對 Lv46 人形群）與 e8c（Lv30 對 Lv34 地靈群）兩場隊伍實機中，同伴幾乎沒有受傷（MEASURED：e8b WAR 沒有任何 HP 更新、WHM 一直 3118 滿；e8c WAR 最低 2496，BRD／WHM 一直滿），治療只用攻擊技，坦克沒有用減傷，沒有人倒下；離線再試 6 種設定（137/140/153/156，等級 22–44，包括低 10 級對群怪）也沒有任何同伴狀態或 `raised`。所以隊伍列的同伴狀態與「倒下→復活→站起」仍只有自檢。阻塞：規則端在這些戰鬥中同伴受傷不足以觸發治療門檻（「怪物仇恨幾乎都在玩家身上」是 INFERRED，未逐筆核對仇恨表），需要規則端安排會打同伴的怪，或專門的測試場景。

## 5. E7 修正的實機證明（第 5 項）：以用戶端計時取代，未證明

- seq 0 閘門與「對應最新送出項」只在伺服器計時（`--server-timed`）時會走到。E8 預設用戶端計時：所有玩家 Effect 都帶請求的 seq，e8a–e8d 送出的 seq 0 玩家 Effect 為 **0**（`seq0_sent` 計數與紀錄）。因此這兩項是「被取代」，不是「已證明」；沒有做伺服器計時的實機。
- **0.6 s 生成等待** 在新路徑仍有效（`_q_pump`），但這幾場沒有剛生成的目標被排入，沒有觸發。
- 579 類訊息：紀錄裡看不到用戶端的 LogMessage，只能看擷圖。e8b 第 19 張的「目前狀態無法使用。」是載入完成前送出佇列造成的（見第 9 節，已修）；其他場次在檢視過的擷圖中沒有看到，這不是完整證明。
- **e7a `:17` 雷電沒有 473 的原因（MEASURED，紀錄）：** 伺服器計時下，規則決定瞬發雷電的同時就結算了；903.803 送出佇列，903.805 目標 0x40000027（花甲蟲）的 UpdateHpMpTp 已是 HP 0，903.806 `DEATH … killer 0x10000001`。用戶端佇列裡的雷電目標已死，所以沒有 473；前端 2.1 s 後送了 seq 0 Effect。用戶端計時下不會發生：規則要等 473 才結算。

## 6. 人形怪的外觀（第 6 項）：完成

- `sheets/gen_bnpc_models.py` 從 TC BNpcCustomize 取 26 個位元組（Column0..25，順序假定與 CharaMake customize 相同，INFERRED）寫入 `customize26`；73 種 ModelChara 0（Type 1）的 BNpcBase 全部有值。前端對 ModelChara 0 的敵人把它寫到 CommonSpawn +0x252，加上 NpcEquip 裝備。紀錄例：`SPAWN enemy m156.4296055 '第五大隊拳鬥士' BNpcName 1812 BNpcBase 63 ModelChara 0 NpcEquip 382 customize 39`。
- 畫面：`e8b-human-monster-fifth-cohort-laquearius-crop-e8b-19.png`（46級 第五大隊繩鬥士，穿裝備的人形）、`e8b-war-ally-auto-attack-90-flytext-human-monster-e8b-140.png`。畫面中的黑色尖刺物是場景擺設，不是怪物（沒有名牌）。
- `check_enemy_names.py`：1902 個名稱 0 問題；`check_spawns.py`：0 問題。

## 7. Runs 失敗與隊形自檢（第 7 項）

- **`deferred_writer_survives_process_kills_mid_write_and_replays_operations_once`（`PersistenceChecks.cs:246`）：** 測試在第 0 輪就可能在延遲寫入第一次存檔前殺掉子程序，此時 career.json 還不存在，`new FileInfo(...).Length` 拋例外。這是測試假設錯誤，不是持久化錯誤（尚未存檔時沒有東西可以遺失）。**原因是 INFERRED：** 修正後的執行結果 `killsBeforeFirstSave` 為 0，新分支沒有被走到，失敗也沒有重現。修正：檔案不存在時斷言「之前沒有任何持久化的操作」（`lastDurable == 0`）並繼續，計數寫入結果 `killsBeforeFirstSave`。E6、E7 的二進位在空閒機器上都 37/0，所以這是時序相關。另一種理論上的原因（File.Replace 的空窗）未觀察到。
- **E6 隊形自檢不穩定：** 原因是自檢每次都用新的場次種子（FieldWorld nonce 決定遊走、暴擊、敵人選擇，因此決定有多少次命中落在同伴移動途中）。改為：`FieldWorlds.NonceSource` 可注入，OriginalFront 只在 `of-selftest-*` 狀態目錄使用固定種子（`SelfTestNonce = "e8seed1"`，可用 `OF_FIELD_NONCE` 覆寫）。判定條件與 E6 相同（中位數 > 1.5 m），沒有放寬。30 個固定種子（e8seed1..30）全部通過，中位數 1.7–5.8 m（`work/e8-formation-seeds.txt`）；同一種子連跑結果完全相同。曾試過改近戰站位（固定方位），30 種子沒有顯示差異，已還原，規則仍是 `original-front-formation-v1`。**E7 那次失敗沒有在固定種子下重現。** 結論：自檢變成確定性，隊形間距本身沒有改變（30 種子中位數最低 1.7 m，仍接近門檻）。

## 8. 「元素量譜」開放提示（第 8 項）：只記錄

- PlayerSetup byte 0x866 bit 0x80 = PlayerStateFlag 15（MEASURED，處理函式 0x9ddf90 把 0x865..0x867 寫到 PlayerState +0x50d..+0x50f）。設定時，職業手冊提示路徑 0xeeb00 只把下一個手冊 id 標成已看過（0x97e3d0），不開視窗。`zone_c.py --tutorial-seen 1`（預設）設定此位元；`--tutorial-seen 0` 清除。
- 清除時，量譜開放時會出現真正的提示（「「元素量譜」開放了！」，agent 0x116 → 0xeab020），只有點擊（0xeab3e0）或換職業會關閉。「真正開放時只出現一次」是 INFERRED（已看過狀態存在 FlagStatusModule），沒有擷圖證據。除此之外沒有改動。

## 9. 載入保護（e8b/e8c 發現）

- e8b：抵達點旁的怪在用戶端載入時就打玩家（FinishZoning 後 1.6 s 只剩 490/2970），第一次佇列在 FinishZoning 前送出，用戶端顯示「目前狀態無法使用。」（`e8b-human-monsters-fifth-cohort-customize-gear-579-before-finishzoning-e8b-19.png`）。e8c：用戶端載入 46 s，前端 15 s 的後備 ready 讓規則在看不見時打完了整場。
- **修正：** OriginalFront 在收到 ready 前**凍結該場地**（不呼叫 `fields.Tick`；生成與隊伍照送，紀錄 `HOLD field until the client is ready` / `HOLD released`），implementation_choice；前端只在用戶端自己的 FinishZoning 後送佇列，後備 ready 改為 120 s。e8d：`HOLD released: client ready`，載入期間 0 個 intent。自檢新增「載入時場地凍結」。
- test_bridge 的假用戶端現在也送 FinishZoning；並且持續讀取規則主機的輸出（TIMELINE 紀錄量大，管線塞滿曾讓主機停住）。

## E8 檔案

- `src/Reimagined.Combat/ClientTimed.cs`、`AutoAttack.cs`（新）；`State.cs`、`Casting.cs`、`CombatWorld.cs`、`StrategyRunner.cs`（加法式，預設行為不變）。
- `src/Reimagined.Server/FieldWorld.cs`：`AutoAttacks`、`LevelHealth`、`NonceSource`（皆預設關）。
- `src/Reimagined.OriginalFront/Program.cs`：`--server-timed`、`--no-auto-attacks`、`--flat-hp`；confirm/intent-failed；TIMELINE 紀錄；載入凍結；自檢 35/35（固定種子 `e8seed1`）。
- `Play-Original.ps1`：`-NoCastQueue` 時對規則主機加 `--server-timed`。
- `work/original-client-run/bridge_front.py`、`test_bridge.py`、`run_e3.ps1`（`-StatusProbe`）、`e8_status_probe.py`（新，唯讀）、`sheets/gen_level_health.py`（新）、`sheets/gen_bnpc_models.py`；`data/original-client/level-health.json`（新）、`bnpc-models.json`（重新產生）。
- `tests/Reimagined.Runs.Checks/PersistenceChecks.cs`；`work/e8-jobsim.sh`。

## E8 待辦（依優先順序）

1. **同伴狀態與復活的實機呈現：** 需要規則端讓同伴受傷的戰鬥（第 4 節）。
2. **射程與 MP 判定不一致：** 規則判定可達、用戶端顯示「目標在射程之外。」；規則判定 MP 足夠、用戶端顯示「MP不足。」（星極火 3 大火焰，MP 3600，e8b 7 次）（第 1 節）。要比對雙方的位置／距離算法與 MP 消耗表，並讓規則在用戶端連續拒絕時改選。
3. **單人怪物壓力：** Lv35 單人在 153 每 50–60 s 被打倒一次，造成唯一的施法取消；數值屬規則端。
4. **暴雪詠唱時間：** 規則在星極火 3 時為 1.0 s，用戶端詠唱條 2.0 s。
5. seq 0 閘門等 E7 修正只在 `--server-timed` 下有意義，沒有實機證明。
6. 「元素量譜」提示「只出現一次」沒有擷圖證據。

# E9（2026-12-06）：讓規則與用戶端的拒絕條件一致、隊伍生存、仍欠的實機畫面

MEASURED／INFERRED 標記同前。靜態分析的位址都是 TC 7.3 用戶端複本 `work/original-client-study/ffxiv_dx11.exe` 的 RVA（capstone 反組譯，`e7_d.py`），反組譯輸出在 `work/e9/*.asm`。調整的數值都是 implementation_choice，附規則 id。

## 1. 用戶端拒絕（第 1 項）

### 1a.「MP不足。」（e8b intent 38–46，星極火 3 大火焰 MP 3600）：原因已找到並修正

- **用戶端的 MP 消耗函式 0x8966a0（MEASURED，`work/e9/cost_8966a0.asm`）：** 基本消耗 = Action.PrimaryCostValue × 100。
  - 動作 152（大火焰）且玩家身上有 **Status 165「火苗」** 時消耗 0（`HasStatus` 0x864be0，0x89679c）；同樣的配對還有 135 中療 ↔ 155（0x89678f）。
  - 職業 7/25（THM/BLM）且 ActionCategory 2（魔法）：Aspect 1 火 → 量譜元素位元組 `[gauge+0xa]` < 0（靈極冰）消耗 0，> 0（星極火）且靈極之心 `[gauge+0xb]` == 0 時 ×2；Aspect 2 冰 → 量譜不為 0 時消耗 0。這部分與規則一致。
- **原因（MEASURED，e8b 規則紀錄）：** 規則的「火苗」（火炎 40% 觸發，Lv42 起）讓大火焰免費且瞬發（e8b seq 22 `cast=0.00s`，MP 6800 不變），但前端**從未把 Status 165 送給用戶端**。用戶端因此以 2000 × 2 = 4000 > 3600 判定 MP 不足（LogMessage 568），一直沒送請求；規則一直重排同一招。
- **修正：** `Program.cs` `FirestarterStatus = 165`，`EmitStatuses` 在規則持有火苗時送出（與 E7 的雲砧 3870 同一做法）。TC Status 165 說明：「下次詠唱大火焰時不需要詠唱時間也不會消耗MP」。
- 實機：見第 4 節（E9 實機）。

### 1b. 星極火 3 時的暴雪詠唱：E8 的「用戶端 2.0 s」是判讀錯誤，規則 1.0 s 正確

- 用戶端詠唱函式 0x895180：0x895ade 起，火系在量譜 == 0xfd（靈極冰 3）時減半，冰系在量譜 == 3（星極火 3）時減半（0x895b04／0x895b2b）；大火焰有 165 時詠唱 0（0x8952ee）。MEASURED（`work/e9/cast_895268.asm`）。TC Status 175「星極火III」、178「靈極冰III」說明也寫了詠唱時間減半。
- E8 前端紀錄的「(client 2.00s)」只是 Action 表的基本值，不是用戶端實際的詠唱時間（記錄文字誤導）。e8d seq 28 請求後 0.07 s 的畫面（e8d-91）詠唱條剩 00.92，約 1.0 s；請求後 1.31 s 的畫面（e8d-92）已沒有詠唱條、MP 3500（`evidence/original-client/e9-e8d-blizzard-af3-no-castbar-1.31s-after-request-mp3500-crop-e8d-92.png`）。**E8 第 1 節「用戶端詠唱條仍走 2 s」是錯的，予以更正。** 規則不需修改。

### 1c.「目標在射程之外。」（e8b intent 28；e8c seq 31/32）

- **用戶端射程函式 0x894aa0（MEASURED，`work/e9/range_fn.asm`）：** 2D 中心距離 > 射程（0x894630）+ 施法者模型半徑 + 目標模型半徑 → LogMessage 566「目標在射程之外。」；|高度差| > max(目標半徑, 射程) 也是 566；另有 565「目標在範圍之外。」與 562「看不到目標。」（視線）。
- **用戶端看到的距離（MEASURED，`work/e9/range_lag.py`，以前端最後送出的 ActorMove 與用戶端最後回報的 POS 計算）：** 被拒的佇列送出時為 25.1–25.45 m（e8b intent 28 25.34；e8c 26 25.26、31 25.45、43 25.11），規則當時的中心距離 ≤ 25；被接受的最大 24.17 m。原因 INFERRED：怪物正在接近，用戶端的怪物位置比規則落後。
- **e8c seq 32 不是射程：** 該次是 15.31 m，畫面為「看不到目標。」（LoS，562，`evidence/original-client/e9-e8c-client-refusal-los-cannot-see-target-wagon-prop-e8c-122.png`）：怪物在一台貨車擺設後面，規則的地形沒有這個擺設。**這是幾何缺口，未修**，由下面的安全網處理。
- e8c 13–24 的拒絕發生在 46 s 的載入期間（E8 載入保護之前）。
- **修正（規則 `client-range-margin-v1`）：** 用戶端計時的 intent 只在中心距離 ≤ 射程 − min(1.5 m, 射程 × 10%) 時發出（25 m 的法術為 23.5 m）；伺服器計時與同伴不受影響。

### 1d. 安全網（規則 `client-refusal-lockout-v1`）

- 同一招連續 2 次被用戶端拒絕（前端 `intent-failed no-request*` 或 intent 逾時）→ 鎖 6 s，規劃器改選下一個合法招式；發出 `client-refused` 事件，前端紀錄 `TIMELINE client-refused …` 與聊天訊息。被確認時清除計數。目標消失等不算拒絕。
- 只在規則端存在、用戶端沒有的減 MP 被動（例如 `thm.frugal_formula` 0.8）：intent 以未打折的消耗檢查 MP（`client-insufficient-mana`），避免送出用戶端會拒絕的請求。
- `src/Reimagined.Combat/ClientTimed.cs`、`Casting.cs`、`State.cs`；Combat.Checks 新增 2 項（`ClientTimedChecks.cs`）。

### 1e. 全部 kit 動作與 TC Action 表比對（`tools/job_audit/check_kit_action_sheet.py`，工程檢查）

- 16 個 curated 職業、169 個招式／列；比較詠唱、復唱（含是否共用 GCD）、射程、MP（PrimaryCostType 3 × 100）、狀態消耗（type 10）。報告 `work/e9/kit-action-sheet.json`。
- **資料錯誤 5 項，已修：** `caster.sleep`（25880）、`healer.repose`（16560）射程 25 → 30（`blackmage-v31.json`、`conjurer-starter.json`）；`brd.pitch_perfect`（7404）、`brd.empyreal_arrow`（3558）、`brd.sidewinder`（3562）是 oGCD 攻擊卻沒有 `castSeconds`，規則預設 2 s 詠唱 → 改 0（`job-promotions.json`）。修正後 0 資料錯誤。
- **規則修正項 43 項（只列出，不改）：** 星極火／靈極冰的詠唱與 MP 修正、火苗；雷電的 Status 3870 消耗；量譜消耗；催眠／沉靜在規則是瞬發無 MP 的工具技（TC 2.5 s 魔法）；康復／再生等 GCD 工具技不在規則的共用 GCD 上、MP 不扣；魔泉等依等級變動的冷卻；吟遊詩人的充能。

## 2. 玩家生存（第 2 項）

- **怪物傷害（規則 `original-front-monster-damage-v1`，implementation_choice）：** 欄位怪物沒有觀測值時用 `FieldMonsterRules.Damage(L) = 12 + 6.625 × (L − 1)`（Lv33 = 224，THM Lv35 HP 2370 的 1/10）。原版用戶端路線（OriginalFront）乘 0.6（`OriginalFrontStrike`）。其他路線不變。
- **怪物 HP 不調整：** 有觀測值時是 observation_cluster 的實際值，沒有才用 field-level-baseline-v1。
- **坦克站位（`original-front-formation-v2`）：** 坦克站在目標 1.0 m（v1 為 2.2 m，在怪物的打擊圓 1.85 m／近戰距離 1.15 m 之外，坦克每次被追近就退開，所以從不挨打）。其他近戰 2.2 m 不變。
- **同伴保留目標：** 正在戰鬥的同伴保留自己仍存活且已交戰的目標，不再跟著玩家每次換目標（否則全隊秒殺玩家正在長詠唱的目標）。
- **規則 `elemental-overkill-guard-v1`（ElementalRotation）：** 硬詠唱前估計目標在詠唱結束前會被其他人（各自最近一擊 × 每 1.25 s）與 DoT 打死時，改打沒人在打的交戰目標；沒有就不開始，往下一條規則。（曾試 v2「沒有其他目標就等待」，離線最長停頓由 3 s 變 7 s，已還原。實機 e9b 開場大火焰與暴雪交替不是這條規則造成的：那時 Roguelike 構築裡還沒有火炎，星極火中沒有火系填充技，規則正確地以暴雪轉冰；見第 4 節。）
- **離線研究（OriginalFront `--self-test` 的 `OF_STUDY_SECONDS` 模式，規則同實機，無用戶端；工程檢查）：**

| 設定 | 怪物命中（對誰） | 治療 | 倒下 | 玩家取消 |
|---|---|---|---|---|
| 153 Lv35 單人，修正前（E8 數值） | 3785 傷害 | — | 2 次／180 s | — |
| 153 Lv35 單人，0.6 | 17 下 2266 | — | 1 次／180 s | — |
| 153 Lv35 隊伍（最終） | WAR 1 下 134 | 玩家 1 次 495、WAR 1 次 134 | 0 | 2（都是目標被其他人打死） |
| 156 Lv44 隊伍（最終） | 0 | 玩家 1 次 585 | 0 | 1（目標被打死） |

  - 仇恨：隊伍時取樣的仇恨持有者 WAR 28、BRD 17、玩家 12（153）；WAR 17／17（156）。坦克確實拿住仇恨。
  - **限制（MEASURED）：** 隊伍對這些地區的怪物（Lv33 約 1055 HP）2–3 s 就打死，坦克幾乎不挨打，治療很少，沒有人倒下，所以同伴狀態、復活、坦克減傷仍無法自然出現。這不是用戶端拒絕；玩家的剩餘取消都是「目標被其他人打死」，與用戶端拒絕分開計算。

## 5. e8b 第 153 張同伴閒置（第 5 項）

- **MEASURED（e8b 前端紀錄）：** 483.43 打倒第五大隊繩鬥士後，到 495.43 之前沒有任何同伴的 Effect（12.0 s）；第 153 張在 488.52。玩家在這段期間只有大火焰的 intent，用戶端全部以「MP不足。」拒絕。
- **原因 INFERRED（讀程式）：** `field-companion-hold-v1`（`FieldWorld.CompanionsMayFight`）在新一場戰鬥開始時讓同伴等待，直到玩家對交戰目標「開始施法」（原版用戶端路線 `CompanionOpenOnPlayerCast`）、有人 HP < 70% 或經過 `CompanionHoldSeconds` 10 s。用戶端拒絕了每一次大火焰，規則端沒有 `cast-started`，所以同伴一直等到 10 s 逾時（483.4 + 約 12 s，包含新怪交戰的時間）。這是拒絕迴圈造成的，不是「玩家沒有目標時同伴就停」：`FightTarget` 在玩家沒有目標時會改打最近的交戰怪。修好第 1 項後不會再發生；實機見第 4 節。

## 4. 實機驗收（第 4 項）：e9c（138 拉諾西亞西部，THM Lv44，WAR／WHM／BRD 招募），無測試輔助

前置：e9a 沒有指定 `-BridgeState`，`--test-career-level` 被拒，實際是 Lv14 對 Lv44 毛爾波爾（作廢，只作為行程與連線檢查）。e9b（156 Lv44）起點附近只有 2 隻毛爾波爾，戰鬥 25 s 後 120 s 沒有目標（作廢為驗收，但結果與 e9c 一致：0 次用戶端拒絕）。離線比較 146/138/152/156 後選 138（150 s 內 11 隻、最長停頓 3 s）。

- **狀態檔：** e9a 未指定 `-BridgeState`，寫入了共用的測試狀態 `state/original-client-runs/careers.json`（revision 601 → 602，Lv14 角色；`.previous` 為寫入前）。使用者自己遊玩的 `Play-Original.ps1` 用 `state/original-client`，不受影響；`state/server-v31/careers.json` 沒有碰。沒有還原或修改該檔。
- **紀錄：** `work/original-client-run/logs/e9c-1796553018-*`（rules、stdout、status-probe、150 張擷圖）；摘要 `work/e9/timeline.py logs e9c-1796553018`。conn-watch 只有 127.0.0.1:54994／54995；結束後 0 個監聽。
- **結果（MEASURED）：**

| 條件 | 結果 |
|---|---|
| 用戶端拒絕（MP不足／射程／視線） | 擷圖與紀錄中 **0 次 MP／射程／視線拒絕**。38 個 intent：36 個有用戶端請求（33 個被規則接受，3 個是作廢後殘留的昏亂，被規則拒絕，見下）；**1 個沒有請求**（intent 34 昏亂 7560：送出佇列時用戶端火炎詠唱還剩 1.44 s，1.6 s 保留時間到時詠唱剛結束 0.18 s；第 112 張詠唱條剩 00.17、沒有紅字。原因 INFERRED：前端佇列保留時間短於詠唱剩餘加上用戶端的織入時機，不是用戶端的拒絕訊息）；`client-refused` 鎖定 0 次 |
| 火苗 | 3 次大火焰 cast 0、MP 不變（seq 20 MP 10000、seq 22 MP 8400、seq 36 MP 6800，都在星極火 3）；唯讀探針在用戶端記憶體讀到 Status 165（3 次）；畫面見下。**限制：** e9c／e9d 8 次中最低 MP 5200；e8b 失敗的條件（星極火 3、MP < 4000）沒有在實機重現，那個區間的「有 165 時消耗 0」只由反組譯（0x89679c）支持 |
| 玩家施法取消 | **2**（seq 10 中火焰、seq 25 火炎），都是 `target-removed`：目標被同伴先打死，不是用戶端拒絕。「零取消」**未達成** |
| 星極火→靈極冰→星極火 | seq 12 暴雪（星極火 3，1.0 s）→ seq 13 雷電 → 14 暴雪（靈極冰 1）→ 15 暴雪（靈極冰 2）→ 16 大火焰（靈極冰 3，1.75 s）→ 星極火 3 |
| 同伴戰鬥 | WAR 璃奈（7 自動攻擊 21、重劈 31 等）、BRD 梅爾（射擊 33、強力射擊 27…）、WHM 蘇恩（飛石 119 ×28、治療 120 對玩家 585） |
| 戰鬥長度 | 第一次確認到最後效果 270.6 s；但地區怪物密度不足，`no-target-nearby` 18 次，最長連續交戰約 75 s（105–180 s），**沒有單次 ≥ 2 分鐘的連續戰鬥** |

- **畫面：**
  - `evidence/original-client/e9c-firestarter-165-icon-af3-mp8400-before-fire3-seq22-e9c-75.png`：請求前 0.32 s，玩家狀態列與隊伍列有火苗圖示，星極火 3，MP 8400。
  - `evidence/original-client/e9c-fire3-instant-flytext-685-mp8400-unchanged-165-gone-seq22-e9c-76.png`：請求後 1.97 s，「大火焰 685」浮字，MP 仍 8400，火苗圖示消失，沒有詠唱條。
  - `evidence/original-client/e9c-montage-frames27-33-umbral-ice1-ice2-ice3-to-astral-fire3-gauge-mp.png`：量譜靈極冰 1（MP 9500）→ 靈極冰 2 → 靈極冰 3（MP 10000）→ 星極火 3（火炎 1600）。
- **證據層級：** `client-refusal-lockout-v1` 在實機**沒有觸發過**（只有 Combat.Checks）；`client-range-margin-v1` 的實機證據是「沒有射程拒絕」，以及 `range_lag.py` 對 e9c 的量測：38 次佇列送出時用戶端看到的距離最大 23.88 m（E8 被拒的是 25.1–25.45 m）；單人生存只有離線研究。以上都是工程檢查。
- **新發現（MEASURED，未修；E8 的 4 份規則紀錄中 0 次 `invalid-role-target`，是否由 E9 的改動引起未查）：** 昏亂（7560）的 intent 在用戶端送出請求前，目標已被打死，規則以 `target-gone` 作廢；用戶端佇列裡的昏亂之後仍送出請求，規則以 `invalid-role-target` 拒絕（seq 19、25、30）。這是規則拒絕用戶端的請求，不是用戶端拒絕；需要在作廢時清掉用戶端佇列，或在確認時改用目前目標。
- **開場的大火焰／暴雪交替（e9b、e9c 前 20 s，MEASURED 離線除錯）：** 那時 Roguelike 構築裡還沒有火炎（`Filler("fire")` 為 null），星極火中沒有火系填充技，規則依 `af.to-ice` 用暴雪轉冰；取得火炎後就是正常的火炎連發。這是構築內容，不是錯誤。

## 3. 仍欠的實機畫面（第 3 項）：e9d（138，Lv44，隊伍），**使用標示的測試輔助**

- **測試輔助（只為取得畫面，不是戰鬥規則，驗收 e9c 沒有使用）：** OriginalFront 指令 `test hurt <JOB>`（同伴 HP 設為 35%）與 `test down <JOB>`（HP 0，與怪物打倒相同的取消與 `actor-downed`），`CombatWorld.SetHealthForTestAid`；`e3_exp.py` 的 `--e3-script` 接受 `test`。e9d 腳本：62 s `test hurt WAR`、100 s `test down BRD`、140 s `test hurt BRD`。紀錄 `TIMELINE test-aid …`。
- **治療落在受傷同伴（擷圖確認）：** 700.68 WAR 4306 → 1507；WHM 702.7 中療傷 910、704.7 療傷 585。隊伍列依序：WAR 1507 → WHM 詠唱「中療傷」→ 2417 → 詠唱「療傷」→ 3002，WHM MP 100 → 92 → 90：`evidence/original-client/e9d-TESTAID-war-hurt-4306-to-1507-whm-cure2-cure-castbar-2417-3002-partylist-frames56-60.png`。
- **同伴狀態（擷圖確認；是測試輔助的後續，不是自然發生）：** WAR 仍在 `test hurt` 之後的 3002/4306 時被上再生，WHM 的醒夢接在測試輔助引起的治療與復活之後；無測試輔助的 e9c 同伴狀態 0 筆，**無輔助的同伴狀態仍未取得**。 WHM 對 WAR 再生（Status 158，18 s）、WHM 自己醒夢（1204，20 s）；隊伍列右側圖示 18 → 16 → 15 遞減，WAR HP 3002 → 3202（持續回復）：`evidence/original-client/e9d-ally-status-regen-158-on-war-18s-lucid-1204-on-whm-20s-firestarter-player-frames94-97.png`。
- **復活（擷圖確認隊伍列與名牌；原生復活動畫未確認）：** 738.68 BRD 倒下（HP 0，名牌變灰）→ 741.7 WHM `heal.raise-hardcast` → 隊伍列顯示 WHM 詠唱「復活」→ 749.7 BRD 以 HP 311 站起（前端以重新生成的方式呈現，id 0x40000018）→ WHM 接著中療傷：`…-brd-down-0-whm-raise-castbar-revived-311-partylist-frames82-90.png`、`…-brd-downed-grey-nameplate-during-raise-cast-crop-e9d-86.png`、`…-brd-revived-green-nameplate-hp-bar-crop-e9d-90.png`。用戶端自己的倒地／復活動作與特效沒有確認（重新生成是 E5 起的呈現方式）。
- **坦克減傷：未取得。** WAR 在 35% HP 時沒有用減傷技（MEASURED）；整場只有挑釁 7533、插言 7538、下踢 7540。原因 INFERRED：`test hurt WAR`（700.7）落在兩場戰鬥之間（690.2 到 765.0 沒有怪物死亡、WAR 沒有任何 Effect），而 `PlanTankDuties` 的減傷階梯只在戰鬥中（`inCombat`）依預測 HP < 0.6／0.8 使用。下次要在交戰中觸發。
- e9d 同時的驗收數字：29 個 intent 全部確認，0 個 intent-failed，`client-refused` 0；火苗大火焰 5 次（cast 0）；取消 2 次，都是 `target-removed`。

## E9 檔案

- `src/Reimagined.Combat/ClientTimed.cs`（拒絕鎖定、射程餘量、未打折 MP 檢查）、`Casting.cs`、`State.cs`、`ElementalRotation.cs`（`elemental-overkill-guard-v1`）、`CombatWorld.Territory.cs`（`SetHealthForTestAid`，只給測試輔助）。
- `src/Reimagined.Server/FieldWorld.cs`（`original-front-monster-damage-v1`、`original-front-formation-v2`：坦克 1.0 m、同伴保留目標）、`FieldWorld.OriginalSpawns.cs`。
- `src/Reimagined.OriginalFront/Program.cs`：Status 165 火苗、intent 排在同一 tick 的 HP／量譜／狀態之後、`client-refused`、`test hurt|down`、`OF_STUDY_SECONDS` 研究模式（`OF_STUDY_SOLO`）；自檢 36/36（新增「intent 在狀態之後」）。
- `tests/Reimagined.Combat.Checks/ClientTimedChecks.cs`（新，2 項）。
- `tools/job_audit/check_kit_action_sheet.py`（新）；資料：`data/jobs/blackmage-v31.json`、`conjurer-starter.json`、`job-promotions.json`。
- `work/original-client-run/bridge_front.py`（CONFIRM 紀錄改標「TC sheet base」）、`e3_exp.py`（`test` 指令）；`work/e9/`（`timeline.py`、`range_lag.py`、`peek.py`、`*.asm`、study 輸出）；`work/e9-jobsim.sh`。
- 證據：`evidence/original-client/e9-*`、`e9c-*`、`e9d-*`（10 張）。

## E9 待辦（依優先順序）

1. **同伴搶先打死玩家的目標：** 驗收 e9c／e9d 各 2 次 `target-removed` 取消，是「零取消」唯一沒達成的原因。可選：同伴分散目標（坦克以外不集中）、或讓玩家的長詠唱被打斷時改為「詠唱完成但目標已死」的呈現。
2. **作廢的昏亂仍在用戶端佇列：** 目標死亡作廢 intent 後，用戶端仍送出請求，被規則以 `invalid-role-target` 拒絕（e9c 3 次）。
3. **連續 2 分鐘的戰鬥：** 現有地區在 Lv44 起點附近的怪物密度不足（e9c 最長連續 75 s）；需要移動到下一群怪的規則（或驗收時用 `goto level`）。
4. **坦克減傷的實機：** 在交戰中觸發（第 3 節）。
5. **視線：** 規則地形缺少場景擺設（e8c 貨車），用戶端「看不到目標。」只靠安全網處理。
6. **復活的原生呈現：** 目前是重新生成；用戶端的倒地／復活動作與特效沒有確認。
7. kit 比對的 43 項規則差異（第 1e 節）中，催眠／沉靜在規則為瞬發無 MP，與用戶端 2.5 s 詠唱不一致；若自動使用，用戶端會走詠唱條。


# E10（2026-12-06）：零取消的連續隊伍戰鬥、自動前往下一群、原生倒地／復活、自動移動不再卡頓

證據層級：**畫面確認**＝擷圖可見；**MEASURED**＝紀錄或反組譯量到；**INFERRED**＝推論；**工程檢查**＝自檢／測試，不是用戶端證據。所有採用值都是 implementation_choice（附規則編號），沒有一項是官方值。測試輔助一律在檔名與文字標 `TESTAID`。

## 0. 工作流程工具（協調者追加）

- **驗收檢查器** `work/original-client-run/accept_run.py <logs> <name-stamp> [--json]`：每項印 PASS/FAIL/INFO 與定義；本節所有數字都是它的輸出（JSON 在 `work/e10/accept-<run>.json`）。
- **離線重現**：OriginalFront 自檢的研究模式（`OF_STUDY_SECONDS`、`OF_STUDY_STALLS=1`、`OF_FIELD_NONCE`；假用戶端會在自己的詠唱期間保留佇列項目、intent 作廢時丟掉，`OF_SELFTEST_NO_QUEUE_CLEAR=1` 回到 e9c 行為）。研究輸出 `work/e10/study*.txt`。
- **固定情境 `E10-S152`**：領地 152（黑衣森林東部林區），`--start-near-instance 3729746`（Lv43 毛爾波爾附近），`--test-career-level 44`，`OF_FIELD_NONCE=e8seed2`，`--roam`，`--e3-script 20:recruit`（WAR／WHM／BRD）。選它而不是 138 的原因（MEASURED，study19/20/21/22）：138 魚人區的怪物會卡在 25 m 外走不過來（最長停頓 26–78 s）；152 停頓 6–16 s、無取消、無規則拒絕；但 152 在 110 s 左右會把 150 m 內的怪打光，要靠 120 s 重生，所以把漫遊半徑放到 300 m。
- **規則端測試輔助**（只為取得畫面）：`test hurt-engaged <JOB>`、`test fire3low`、`test refuse-target`、`test down-player`；舊的 `test hurt|down <JOB>` 保留。

## 1. 零取消（第 1 項）：實機達成（e10d，無測試輔助）

e10d（`E10-S152`，420 s，`work/original-client-run/logs/e10d-1796568756-*`）`accept_run.py` 輸出：

| 條件 | 結果 |
|---|---|
| 測試輔助 | 0 |
| 玩家施法取消 | **PASS {}**（0；ACS 700 也是 0） |
| 用戶端拒絕（沒有請求） | **PASS**（0） |
| 規則拒絕用戶端請求 | **PASS**（0） |
| 作廢後殘留的佇列項目 | 0（佇列清除 0 次，沒有需要清的） |
| 最長連續戰鬥 | **FAIL 104.2 s**（< 120 s；各段 104.2／95.6／64.1 s…） |
| 戰鬥中最長 GCD 停頓 | 6.18 s（E9 基準 3.6 s，**未達**） |
| GCD／oGCD 確認 | 95／6 |
| 星極火→靈極冰→星極火 | **PASS** |
| 同伴行動 | 璃奈 WAR 205、蘇恩 WHM 97、梅爾 BRD 256 |
| 隊伍死亡 | 0 |
| 坦克減傷 | 0（無輔助時沒有出現） |

達成零取消前的過程（都是 MEASURED，同一情境）：
- e10a 作廢：`-BridgeState state\e10-runs\e10a` 不在 `state/original-client-runs/` 下，`--test-career-level` 被拒，Lv1 對 Lv43，玩家死亡；已刪除該資料夾。
- e10b：取消 4 次（`relocated`）、沒有請求 2 次。`relocated` 是漫遊結束後 0.3 s 用戶端回報的位置與規則端差 > 0.15 m，`SyncClientPosition` 重新放置角色而取消詠唱；2 次沒有請求的畫面原因：intent 1「無法指定目標。」（剛生成 0.6 s 的怪，`e10b-client-refusal-cannot-target-fresh-spawn-intent1-e10b-13.png`），intent 32「目標在射程之外。」（前端算 23.43 m，`e10b-client-refusal-out-of-range-thunder-intent32-23.4m-e10b-51.png`）。修正：漫遊結束後 1.5 s 不採用用戶端位置；`SPAWN_SETTLE_S` 0.6 → 1.5 s；`client-range-margin-v2`（2.5 m）。
- e10c：取消 8 次，全部是漫遊結束後 1.6–2.9 s 的 `relocated`。修正：用戶端詠唱中（無輸入，角色不會走），2 m 內的位置差是最後一次 ActorSetPos 的落地差，延到詠唱後再套用（`castPosDeferred`）。
- e10d：0。

## 2. 連續戰鬥（第 2 項）：選用的漫遊與連拉；2 分鐘**未達成**

- 規則：`original-front-roam-v1`、`original-front-chain-pull-v1`（見下表）。**選用**：`Play-Original.ps1 -Roam`（傳 `--roam`），預設關閉。
- 實機最長連續戰鬥：e10b 103.4 s、e10c 101.6 s、e10d 104.2 s、e10e 97.5 s。每段結束都是附近的怪打完，要走 30–60 m 到下一群（MEASURED：`TIMELINE roam-start` 與 COMBAT False 的間隔）。離線研究也一樣（study21/22 最長 89–104 s）。要達到 120 s，需要更密的區域或在戰鬥中就先走向下一群；這次沒有做。
- 同伴隊形 `original-front-formation-v3` 保留坦克目標，非坦克分散；e10d 同伴行動數見上表。

## 3. Fire III 在星極火 3、MP < 4000、有 Status 165（第 3 項）：**自然發生，畫面確認**（e10b，無測試輔助）

- e10b seq 45：`confirm action=152 cast=0.00s mp=3600 AF3`；唯讀探針 186.523 讀到 Status 165，187.524 消失；請求在 186.998。
- 畫面：`evidence/original-client/e10b-firestarter-165-icon-af3-mp3600-before-fire3-seq45-e10b-83.png`（請求前 0.6 s，狀態列火苗圖示，MP 3600）→ `e10b-fire3-instant-mp3600-unchanged-165-gone-seq45-e10b-84.png`（請求後 1.6 s，MP 仍 3600，火苗消失，怪物上有火焰浮字）。
- 同一 run 另有 MP 800（seq 14）、1040（seq 48）的瞬發大火焰（規則紀錄；探針沒有在那兩次的取樣時間抓到 165，不算畫面證據）。e10c／e10d 也有 600、800、2320、3600 等多次。`test fire3low` 因此只做了工程檢查，沒有用在實機。

## 4. 坦克減傷（第 4 項）：**畫面確認，使用測試輔助**（e10g-TESTAID）

- 無輔助的 e10b–e10e 減傷 0 次（MEASURED；Lv43 怪物對 Lv44 WAR 的傷害沒有讓預測 HP 低於門檻）。同伴沒有被削弱。
- e10g：`test hurt-engaged WAR` 在交戰中把 WAR 設為 1507/4208（35%），0.6 s 後 WAR 使用 action 44（TC Action 44，`EFFECT ally '璃奈' action 44 utility`），accept_run「tank mitigation effects 1」。畫面：`evidence/original-client/e10g-TESTAID-war-hurt-engaged-vengeance-44-frames57-60.png`（隊伍列 WAR 1507 → 2967，WHM 詠唱治療）。

## 5. 原生倒地／復活（第 5 項）

研究（靜態分析，`work/e10/deathraise/findings.txt`；世界證據包的 Sapphire／Kawari 只作 REFERENCE）：AC 2 SetMode（2 = 倒地）、14 Kill（倒地動作）、81 播 ActionTimeline 77 `normal/revive`、200（p2≠0 播 77 並顯示 LogMessage 560，p4 = 特效 id，113 是 REFERENCE）。`SetMode 1` 太早會切掉起身動作，所以 a／b 等 2.2 s（INFERRED 長度）再送。

前端：`zone_c.py --bridge-native-raise off|a|b|c|cycle`（預設 off＝E7 的重新生成）、`--bridge-native-player-death 0|1`（預設 0）。

| 順序 | 實機（e10g-TESTAID，`--bridge-native-raise cycle`） |
|---|---|
| a：AC 200 (0,1,0,113) → 2.2 s → SetMode 1 | **畫面確認**：BRD 倒地、名牌灰 → 紫色復活特效 → 金色起身效果 → 名牌變綠、站立、HP 311，同一個 actor（0x40000015），沒有重新生成。`e10g-TESTAID-brd-native-raise-order-a-crop-frames85-88.png`、全畫面 `…-order-a-ac200-frames84-89.png` |
| b：AC 81 → 2.2 s → SetMode 1 | 紀錄 MEASURED（596.2 開始，598.4 完成，同一 actor）；畫面 `…-order-b-ac81-frames163-166.png`，起身動作在 1 s 一張的擷圖中沒有判讀到 |
| c：SetMode 1 → AC 81 | 用在玩家：`test down-player` → 原生倒地（AC 14＋SetMode 2）→ 5 s 後規則的原地復活 → 順序 c 起身，HP 2970。畫面 `e10g-TESTAID-player-down-native-fall-revive-order-c-frames205-210.png`。用戶端 3 s 後會出現返回返回點的對話框（需要點擊）：**玩家部分保持選用** |

- 第二次 `test down BRD`（543.7）沒有被復活：WHM 沒有施放復活（規則端，原因未查）。
- 建議預設：同伴用順序 a（只有 a 畫面確認完整）。目前預設仍是 off，等使用者確認後再改。

## 6. 較小項目（第 6 項）

- **催眠／沉靜**：`role-sleep-cast-v1`。`check_kit_action_sheet.py`：43 → 37 項規則差異，0 資料差異。
- **「看不到目標。」**：用戶端拒絕時不送請求，由 `client-refusal-lockout-v2` 逐目標計數處理；規則地形缺少場景擺設（e8c 貨車）是已知缺口，實機沒有重現。
- **`story_route_names_the_lift…`**：只診斷，見下方小節。

## 7. 自動移動卡頓（使用者回報，協調者追加）

- **原因（MEASURED，e10c）：** 漫遊時規則端自己走，前端每 0.104 s（平均；最大 0.587 s）送一次 ActorSetPos，每次 0.34 m（最大 0.64 m），共 853 次。ActorSetPos 對本機玩家一律瞬移（反組譯 0x8209a0 → 0x1706370，每次也呼叫原生停止 0x1704b00），所以沒有跑步動作，畫面與鏡頭一格一格跳。ActorMove 222 對本機玩家無效（0x16feab0 直接返回）。
- **修正：用戶端自己的 MoveTo。** `launch_mem.py` `E10_AUTOMOVE`（預設開）把 AC 分派器 0xa73e3d 的 `ja` 導到 0x1fcdc80 的洞：ACS 0x751 呼叫 `Character::MoveTo` 0x8c1ed0（本機玩家 → MoveController.MoveTo 0x1717020，跑步、到點即停），ACS 0x752 呼叫原生停止。位元組由 `work/e10/automove/build_patch.py` 產生並以 capstone 檢查。規則端在漫遊開始時只送一次 `moveto`（終點以規則碰撞 `FieldTerritory.Stand` 落地），之後採用用戶端自己的 UpdatePosition；結束時 `movestop`；前端送出施法佇列前也先停止。`--warp-move` 回到舊方式。
- **實機（e10e，MEASURED）：** 22 次 MoveTo、25 次停止；移動中用戶端自己的位置回報 377 筆、平均 0.16 s、最大 0.95 s、每筆最大 2.39 m；第一次 MoveTo 終點 (118.57, -51.38)，用戶端停在 (118.569, -51.381)。剩下 62 次 ActorSetPos 是找不到落地點時的舊方式（2 次漫遊）。畫面 `e10e-native-moveto-run-frames97-100-roam1.png`：鏡頭隨角色連續前進；森林很暗，**跑步動作在 1 s 一張的擷圖中無法判讀**，要請使用者實際看。
- **新的缺口：** 用戶端 MoveTo 走直線，e10e 有 13 次「stuck」（3 s 沒進展）後換目標，這是 e10e 停頓 11.47 s 的主因。下一步：用規則端導航路徑分段送 MoveTo。
- **MoveTo 進行中用戶端不讀鍵盤**（MEASURED 0x17151c2）。漫遊是選用；`auto off` 會停止；超時 40 s。
- **NPC 的移動：** e10d ActorMove 7053 筆，每個角色平均 0.37 s 一筆；用戶端會自己內插 NPC（不是本機玩家），沒有改。
- **Nagle：** zone 連線與前端到規則端的連線加上 `TCP_NODELAY`（規則端原本就有 `NoDelay`）。改動後沒有另外量測畫面時間。
- **只在自動測試才有的負擔：** PrintWindow 擷圖（1–2 s 一張）與唯讀探針，正常遊玩沒有。用戶端畫格時間沒有讀到，所以沒有畫格時間的數字。

## 8. 按 WASD 只轉鏡頭（使用者回報，協調者追加）

- **使用者那次的紀錄（`logs/play-1796526565-front.log`，E8 以前的版本，MEASURED）：** 260 筆用戶端位置回報全部停在 (398.416, 87.163, 175.019)，只有面向在變（1.571、0.596、-0.694…）。面向的變化和自動施法時的「面向目標」相符（下方探針 MC+0x3d 在每次詠唱時切換），所以不能證明使用者的按鍵有傳到移動程式。
- **靜態分析（`work/e10/automove/findings.txt` FOLLOW-UP，MEASURED）：** 移動檢查 0x1718180 失敗而轉向檢查 0x1718310 通過時，角色只轉不走。只有四種東西會擋走路但不擋轉向：Condition 72、Condition 88、AC 61 的移動鎖（[0x272941c]／[0x2729420]）、mover+0xd0 = 2..4。施法（Condition 27）、E4 佇列（AM+0x68）、動畫鎖都不在檢查裡；我們沒有送 AC 61，`--e3-load` 也不送 EventStart。
- **e10f 唯讀探針（`logs/e10f-move-probe.txt`，200 s，與 Play-Original 相同的非漫遊設定，MEASURED）：** 進場時短暫 Condition 45／51（切換區域），之後只有 1（一般）、26（戰鬥）、27（詠唱）；`deny_walk98` 為空、AC 61 鎖為 0、mover+0xd0 為 0、MC+0x3e 為 0。**這個版本在自動施法中沒有任何擋走路的條件。** 因為不能按鍵，按鍵本身的路徑（輸入方向 MC+0x114）沒有量到。
- **修正與工具：** `Play-Original.ps1 -MoveProbe` 在遊玩時寫 `logs\play-<stamp>-move-probe.txt`。手動移動優先：用戶端回報的位置一律採用；只有自動移動時才忽略，詠唱中 2 m 內的落地差延到詠唱後。依原版，手動移動會打斷詠唱（`relocated`），停下後自動施法繼續。
- **請使用者確認：** `.\Play-Original.ps1 -MoveProbe`，進場後在不打怪時按住 W 3 秒，再在詠唱中按住 W 3 秒，關掉遊戲，把探針檔交回。判讀：`in_fwd+114` 有變而 `pos` 不變 → 被擋，看當時的 `deny_walk98`／`lock61_*`／`mv+d0`；`in_fwd` 一直是 0 → 按鍵沒有到移動程式（視窗焦點、按鍵設定或移動模式 [0x2918a81]，這次自動施法時為 2）。

## E10 規則與前端的改動（規則編號；全部是 implementation_choice，不是官方值）

| 規則 | 檔案 | 內容 |
|---|---|---|
| `client-cast-retarget-v1` | `Combat/ClientTimed.cs`、`CombatWorld.Territory.cs`（`RemoveEnemy`） | 用戶端計時的施法進行中目標被移除：改打仍可及的最佳目標（`cast-retargeted`），沒有就標記為落空（`cast-fizzling`），詠唱照常結束（不送 ACS 700），結算時 `cast-fizzled`，不扣 MP |
| `client-confirm-retarget-v1` | `ClientTimed.cs` `ConfirmIntent` | 用戶端送來的請求指名的目標已死或不可及：改用最佳目標（`confirm-retargeted`）或接受後落空（`confirm-fizzled`，回覆 accepted、reason `fizzled`）；GCD 落空仍佔 2.5 s 與詠唱長度的動畫鎖 |
| `client-cast-resolve-v1` | `Casting.cs` `ResolveCast` | 用戶端計時的敵對施法結算時目標已不存在 → `cast-fizzled`（no-target-at-resolve）；目標走出射程不再取消（用戶端開始詠唱時已檢查過） |
| `client-refusal-lockout-v2` | `ClientTimed.cs` `NoteClientRefusal` | 用戶端沒有送出請求（MP不足／射程／「看不到目標。」都不會送 473）時，除了每個動作的鎖定，也按目標計數；達到上限發 `client-refused-target` 並換目標 |
| （同上）工具目標 | `ClientUtilityRestriction` | 昏亂等工具：目標 TTK < 2.5 s（`client-target-dying`）或超出射程餘量／無視線（`client-target-unreachable`）時不排入用戶端佇列 |
| `elemental-overkill-guard-v2` | `ElementalRotation.cs` | 只對用戶端計時的角色：詠唱窗口多 0.5 s（請求延遲）。第一版另把同伴傷害乘 1.5，自檢 140 Lv24 隊伍中玩家完全不施法（`player auto-cast from the rules` FAIL），已拿掉 |
| `role-sleep-cast-v1` | `Casting.cs` `CastRole`、`data/jobs/blackmage-v31.json`、`conjurer-starter.json`、`tools/job_audit/check_kit_action_sheet.py` | 催眠 25880／沉靜 16560 依 TC Action 表為 2.5 s 詠唱、GCD 2.5 s、MP 800／600：走施法路徑，睡眠在詠唱結算時生效（原本是瞬發工具、30 s 冷卻、不扣 MP） |
| 佇列清除 | `launch_mem.py` `E10_STUB`、`bridge_front.py` `_q_clear` | 0x750 type 0 → 用戶端佇列旗標 `[AM+0x68] = 0`（MEASURED 0x8a0206 `cmp byte [rbx+0x68],1`），intent 在規則端作廢、或佇列保留時間到時清掉尚未請求的動作；`E10_QUEUE_CLEAR=0` 回到 E4 stub。保留時間改為 `1.6 s + 用戶端詠唱剩餘` |
| `original-front-formation-v3` | `Server/FieldWorld.cs` `SpreadTarget` | 非坦克同伴優先打玩家焦點以外最近的交戰怪（坦克仍保留目標） |
| `original-front-roam-v1` | `OriginalFront/Program.cs` `RoamStep`／`Approach` | **選用（`--roam`；`Play-Original.ps1 -Roam`）**：自動戰鬥、無戰鬥 0.5 s 後走向 300 m 內最近的 L-3 以上閒置怪（整張放置表，`FieldWorlds.NearestIdleMonster`），停在 18 m；戰鬥中 2 s 沒有 20 m 內有視線的交戰怪時走近到 16 m（玩家詠唱或有 intent 時不走）；12 s 沒掉血也沒靠近的交戰怪放掉（`disengage-unreachable`），3 分鐘內不再拉 |
| `original-front-chain-pull-v1` | `Program.cs` `ChainPull`、`FieldWorlds.EngageFar` | 同上開關：只剩一隻可打的交戰怪時，拉 50 m 內最近、有視線的下一隻（遠於 24 m 立刻拉，近的等到最後一隻 < 50% HP）；4 s 沒被打到的交戰怪不算「可打」；最多同時 3 隻 |

測試輔助（OriginalFront 指令，**只為取得畫面，不是戰鬥規則**，紀錄 `TIMELINE test-aid`）：`test hurt-engaged <JOB>`（交戰中同伴 35% HP）、`test fire3low`（星極火 3 時 MP 3200＋火苗）、`test refuse-target`（下 2 個同一目標的 intent 當作用戶端沒有請求，`client:no-request-testaid`；這是「視線被擋」的替代，規則地形沒有可重現的遮擋物）、`test down-player`（玩家 HP 0）。

## `story_route_names_the_lift…` 時好時壞的原因（只診斷，沒改檢查也沒改規則）

- 檢查最後的「沒有多餘的升降機」步驟把角色放在嚮導目標 2 m 處再 `Tick(3)`（`tests/Reimagined.Server.Checks/StoryChecks.cs:1324-1328`）。
- `StoryQuestHost.Tick` 只在 `tick % 6 == 0` 時呼叫 `Arrive`（`StoryQuestHost.cs:13, 53-54`）；抵達 4 m 內就完成 66064 todo 1（`StoryQuests.cs:622-635`），嚮導換到另一個行走區的 todo 2，`Goto` 回傳 unreachable（`NpcInteraction.cs:297-311`）。
- tick 計數器由前面的檢查共用（`StoryChecks.cs:45`），前面的檢查數量決定起點；`tickBefore % 6 ∈ {3,4,5}` 時那 3 個 tick 跨過 6 的倍數 → 失敗。量測：單獨跑 20/20 通過；整套 6 過 6 敗；tickBefore 62005 PASS、62061 FAIL、67860 PASS、62210 PASS。
- 正確修法（未套用）：最後一步不要 tick（Place 後直接 Command），或先對齊 tick；斷言保持不變。
- 子代理留下的暫存：`state/server-checks/<guid>`（212 個）、`work/e10/story-check-build`、`story-check-build2`、`story-check/`。

## 已知缺口：視線

- 規則地形只有地形碰撞，沒有場景擺設（e8c 貨車）：用戶端可能以「看不到目標。」拒絕而規則認為看得到。用戶端拒絕時不送請求，所以由 `client-refusal-lockout-v2` 的逐目標計數處理（換目標）；沒有在實機重現（規則端無法造出遮擋），只有 `test refuse-target` 與 Combat.Checks。

## E10 實機紀錄一覽（`work/original-client-run/logs/<run>-*`；狀態檔都在 `state/original-client-runs/<run>`）

| run | 內容 | 測試輔助 | accept_run 重點 |
|---|---|---|---|
| e10a | 作廢（state 路徑讓 `--test-career-level` 被拒） | 無 | — |
| e10b-1796567786 | E10-S152，330 s | 無 | 取消 4（relocated）、無請求 2、規則拒絕 0、連續 103.4 s、停頓 4.53 s、Fire III MP 3600 有 165（畫面） |
| e10c-1796568293 | 同上，420 s | 無 | 取消 8（relocated）、規則拒絕 0、連續 101.6 s、停頓 6.0 s |
| e10d-1796568756 | 同上，420 s | 無 | **取消 0、ACS 700 0、無請求 0、規則拒絕 0**、連續 104.2 s、停頓 6.18 s |
| e10e-1796570545 | 同上＋原生 MoveTo，300 s | 無 | 取消 0、規則拒絕 0、連續 97.5 s、停頓 11.47 s（直線 MoveTo 卡住 13 次） |
| e10f-1796570922 | 140，非漫遊（Play-Original 設定），200 s＋唯讀移動探針 | 無 | 探針：沒有擋走路的條件 |
| e10g-TESTAID-1796571179 | E10-S152＋`--bridge-native-raise cycle --bridge-native-player-death 1`，290 s | hurt-engaged WAR、down BRD ×3、down-player | 取消 0、減傷 1（action 44）、原生復活 a／b、玩家倒地與起身 |

每次結束後 conn-watch 只看到 127.0.0.1，監聽 0（run_e3 的最後一行）。

## E10 檔案

- `src/Reimagined.Combat/ClientTimed.cs`、`Casting.cs`、`State.cs`、`CombatWorld.cs`、`CombatWorld.Territory.cs`、`ElementalRotation.cs`
- `src/Reimagined.Server/FieldWorld.cs`（`SpreadTarget`、`NearestIdleMonster`、`EngageFar`、`DisengageUnreachable`）
- `src/Reimagined.OriginalFront/Program.cs`（漫遊、連拉、原生移動、測試輔助、研究模式、位置延後套用）
- `data/jobs/blackmage-v31.json`、`data/jobs/conjurer-starter.json`（催眠／沉靜）
- `tests/Reimagined.Combat.Checks/ClientTimedChecks.cs`（新增 1 項、修改 1 項）、`tests/Reimagined.Combat.Checks/Program.cs`（睡眠改為詠唱後檢查）
- `tools/job_audit/check_kit_action_sheet.py`
- `work/original-client-run/`：`accept_run.py`（新）、`bridge_front.py`、`launch_mem.py`（E10_STUB、E10_AUTOMOVE）、`zone_c.py`（新參數、TCP_NODELAY）、`test_bridge.py`
- `Play-Original.ps1`（`-Roam`、`-MoveProbe`）
- `work/e10/`：`density.py`、`study*.txt`、`accept-*.json`、`deathraise/`（研究）、`automove/`（研究、`build_patch.py`、`move_probe.py`）
- 證據：`evidence/original-client/e10b-*`（4）、`e10e-*`（1）、`e10g-TESTAID-*`（5）

## E10 待辦（依優先順序）

1. **連續 2 分鐘：** 三次無輔助實機都停在 97–104 s；需要在戰鬥中先走向下一群，或選更密的區域。
2. **GCD 停頓：** e10d 6.18 s、e10e 11.47 s，未回到 E9 的 3.6 s。e10e 的主因是用戶端 MoveTo 走直線被地形擋住：改用規則端的導航路徑分段送 MoveTo。
3. **使用者確認：** 自動移動是否順（跑步動作、鏡頭），以及 `-MoveProbe` 下按 W 的結果（第 8 節）。
4. **原生復活預設：** 順序 a 畫面確認；確認後把 `--bridge-native-raise a` 設為預設。玩家的返回點對話框仍需處理。
5. 第二次 `test down BRD` 沒有被 WHM 復活（規則端，未查）。
6. `story_route_names_the_lift…`：依診斷修檢查（不 tick 或對齊 tick）。
7. 視線：規則地形缺少場景擺設。

# E11（2026-12-06）：規則線合併、創角修補上線、導航分段 MoveTo、手動移動優先、WHM 復活修正、PLD／SCH／NIN 隊伍

證據層級同 E10：**畫面確認**／**紀錄**（MEASURED）／**工程檢查**／**待擁有者實測**／**未做**。採用值都是 implementation_choice（附規則編號），沒有官方值。測試輔助在檔名與文字標 `TESTAID`／「測試輔助」。數字都是 `accept_run.py` 輸出（JSON 在 `work/e11/accept-<run>.json`）。

## 1A. 規則線（job-rules lane）合併

- 來源 `work/lane-rules/changed/`（31 檔）＋`baseline.sha256`。逐檔比對基準雜湊：**26 檔與基準相同 → 直接覆蓋**（覆蓋前備份 `work/e11/premerge/`）；**3 檔是新檔**（`src/Reimagined.Combat/ActorStatusEffects.cs`、`tests/Reimagined.Combat.Checks/EngineEffectChecks.cs`、`work/engine_jobs/golden.txt`）；**2 檔已被 E9／E10 改過 → 手動三方合併**：
  - `src/Reimagined.Combat/Casting.cs`：保留 E10 的 `client-cast-resolve-v1` 等，只加入規則線的兩個掛點：`ManaCost` 的火苗行後 `if (FreeNextSpell(actor, ability)) return (0, false);`，結算 `ConsumeStacks` 後 `AfterAttackResolved(actor, ability, enemy, cast.Id);`。
  - `tests/Reimagined.Combat.Checks/Program.cs`（CRLF）：在 `AutoRotationChecks.Register` 後加 `EngineEffectChecks.Register(catalog,Check);`，E10 的睡眠詠唱檢查保留。
- 新事件 `gap-closed`：OriginalFront `Translate` 接受並寫一行紀錄（距離 m），不送其他訊息；自檢「E11 gap-closed event tolerated and logged」。同伴追上的 PlaceActor 只在非戰鬥時，不影響突進。
- **JobSim golden（工程檢查）**：合併後的 legacy golden 與規則線產生的 `work/engine_jobs/golden.txt` **逐位元組相同**；規則線的基準 golden 又等於 E10 的 `work/e10-jobsim/logs/golden.txt`，所以 E10 → E11 的差異正好是規則線記錄的差異：736/736 情境同鍵，**239 變動（174 只有 loadout 行、65 行為變動）、497 相同**，新增 11 個支援 id。差異摘要 `work/e11/golden-diff-e10-to-e11.txt`。rotation／roles／starters 三個 golden 用規則線已重設的基準，全部 0 失敗；**沒有另外重產 golden**。

## 1B. 創角修補上線

詳見 [original-client-charamake.md](original-client-charamake.md) §4、§9、§10。6 個修補套上（換行正規化後 `patch --binary`；`Play-Original.ps1` 手動合併保留 `-Roam`／`-MoveProbe`／`E10_AUTOMOVE`）。實機：
- **選角畫面（畫面確認）**：e11-cm1 5 筆清單；e11-cm2s 精靈族女劍術士 1 級、初始服與短劍。
- **非咒術士登入（畫面確認）**：e11-cm2 GLA 進 130 烏爾達哈主水晶旁、狀態列「劍術士 1級」；規則端 `CHARAMAKE created … GLA … item.1601`。熱鍵列空白（缺口）。
- **舊角色（紀錄）**：e11-cm3b `CHARAMAKE selected local-tester THM … existing`。
- 自動登入（`E3_AUTO_CHARA`）在 e11-cm3 登入了 Aera Glad（slot 1，上一次 e11-cm2 登入的角色），不是 slot 0 的 Local Tester（MEASURED）；「用戶端記住上一次的角色」是推論（INFERRED）。
- **選角路徑上的舊角色無法自動施法（MEASURED，最嚴重的新缺口）**：e11-cm3b／e11-cm3c（`--chara-state`、只有 Local Tester、自動登入、140）進入世界（畫面確認 `evidence/original-client/e11-cm3c-legacy-local-tester-140-cannot-target.png`：咒術士 1 級、熱鍵列完整、被怪打），但用戶端對 8／10 個排入的動作一次都沒有請求，畫面出現「無法指定目標。」；同一個領地不經選角路徑的 e11-mv1 為 55／55。原因未查。**歸因於選角路徑是推論（INFERRED）**：e11-mv1（55／55）與 e11-cm3c 除了路徑還有其他差異——THM Lv5 對 Lv1、mv1 有 `--roam`、起點不同（mv1 用起點參數，cm3c 用存檔位置）。下一步：用 e11-mv1 完全相同的參數只加 `--chara-state` 跑一次以分離原因，再比對 PlayerSetup／PlayerSpawn／規則端位置（選角時規則端記 (0,0,0)）。`Play-Original.ps1` 沒有略過 `--chara-state` 的開關。**Play-Original 預設就是選角路徑，所以擁有者照預設遊玩時很可能無法自動戰鬥。****（E12 更正：原因是這兩次測試沒帶 `--e3-load`，Play-Original 有帶；見 E12 第 1 節。）**
- `Play-Original.ps1` 手動合併後只做了語法剖析（0 錯誤）；沒有實際執行（它用擁有者的狀態）。「預設停在選角畫面」是由同一組環境變數的 `run_e3 -SelectOnly`（e11-cm1）推論，**待擁有者確認**。
- 大廳紀錄中每個用戶端封包都有原始十六進位（`raw hex=`）。
- `Play-Original.ps1` 預設：停在原生選角畫面（`E3_AUTO_CHARA=0`）、不漫遊（`-Roam` 才開）、帶 `--chara-state state\original-client\lobby-characters.json`；`-AutoLogin` 回到自動登入。

協調者追加（起始城，MEASURED 自 e11-cm2 畫格）：主水晶看得到；一名綠名牌 NPC「奈奈巴露」看得到；衛兵、市場布告板、有標記的門沒看到；伺服器沒有送任何 NPC 生成封包，用戶端沒有送 766（Talk）。

## 2. 自動移動：沿規則端導航路徑分段 MoveTo（`original-front-native-path-v1`）

- 規則見下表。主機規劃規則端路線，一段一段送 MoveTo，偵測「沒有進展」就側移再重新規劃；漫遊目標既沒有路徑也不能直走就立即略過。
- 實機（E10-S152，MEASURED，accept_run）：

| run | MoveTo | 停止 | 卡住（move-stuck） | 有路徑／直線退回 | 漫遊結束原因 |
|---|---|---|---|---|---|
| e10e（E10 直線） | 22 | 25 | 13 次「stuck」 | — | stuck 12 |
| e11-c1（分段，第一版） | 46 | 29 | **16**（兩次 67／94 m 的漫遊沒有路徑，直線撞地形各 10–20 s） | 3／18 | stuck 5 |
| e11-c2（＋無路徑即略過） | 19 | 21 | **0** | 5／3（略過 3 次 `roam-skip`） | arrived 2、fight 6、casting 9 |
| e11-c3 | 13 | 15 | **0** | 1／2 | — |
| e11-c4 | 12 | 15 | **0** | 1／3 | fight 4、casting 7 |
| e11-c5（＋`chainSkip`、轉送修正、0.6 s 規則） | 34 | 31 | **0** | 8／35 | casting 9、fight 10、in 3、arrived 3、stuck 3（漫遊自己的「沒有進展」結束，沒有 move-stuck 事件：三次都走向 66 m 外的同一隻 m152.1162479，在 (114–126, −33–−39) 附近停住，roam-start 到 roam-end 4.5／4.6／3.2 s） |

- **最長卡住時間**：e11-c1 兩次漫遊各在第 4 次卡住後結束：8.6 s（tick 17037–17552）與 10.5 s（17582–18212），最長 10.5 s；c2–c4 與 e11-p1 沒有 move-stuck 也沒有 `roam-end stuck`；**e11-c5 move-stuck 0、`roam-end stuck` 3（最長 4.6 s，同一個 66 m 目標重試三次——卡住後沒有把目標放進略過表）**。e11-c5 MoveTo 期間位置回報 217 筆、平均 4.67 m/s、最大間隔 0.335 s。
- **為什麼找不到路徑**：`FindWalkPath` 用的是起點所在的行走圖區塊（`Regions.For(from)`），67–94 m 外的目標在別的區塊時就沒有路徑（INFERRED，沒有再查行走圖的邊界）。現在的做法是略過這種目標，不是修好遠距離尋路。
- **明亮區域的連拍（e11-mv1，140 西薩納蘭沙地，THM Lv5，`--roam`，`-ShotTrigger -Burst 12 -BurstEvery 0.1 --bridge-shot-on move`）**：PrintWindow 實際每張約 0.33 s（12 張間隔 0.326–0.335 s；0.1 s 達不到）。用戶端在這次 2.0 s 的 MoveTo 中的位置回報（MEASURED）：每 0.333 s 一對（間隔誤差 ±0.001 s），每對前進 0.65＋1.30＝1.95 m，換算 **約 5.85 m/s，每對之間幾乎不變**；accept_run 的 speed_cv 0.67 是因為把起步與停止算進去。畫面 `evidence/original-client/e11-mv1-native-moveto-burst-12-frames-0.33s.png`：第 0–6 張地面與遠景穩定向前推移，沒有跳動；第 7 張開始詠唱。角色身體被新手指南「?」圖示擋住，**跑步動作無法從畫格判讀**——要請擁有者實際看。這次漫遊只有 1 次 MoveTo（附近就有怪）。

## 3. 手動移動優先（`original-front-manual-move-v1`）：程式與測試完成，**待擁有者實測**

- `Play-Original.ps1` 預設不漫遊；不漫遊時伺服器**從不移動玩家**（不送 moveto／warp；倒地後原地復活，不再傳回起點——只有 `--roam` 時才傳回）。
- 用戶端回報的位置：在主機自己的 MoveTo 期間、停止後 1.0 s、主機傳送／進場後 3 s 之外，真的移動（用戶端連續兩筆回報相差 ≥ 0.3 m）就是人在走：**一律採用，不拉回**；規則端 `NoteClientWalk`：
  - 正在詠唱且剩 > 0.5 s（INFERRED 滑步窗口）→ 取消，原因 `movement`（原版移動會打斷詠唱）；
  - 尚未送出的硬詠唱 intent 作廢（`client-walking`，不算用戶端拒絕，不鎖技能）；
  - 之後 1.0 s 規劃器視為移動中（只出瞬發）；停下後自動施法繼續；
  - 自動移動（漫遊、走近）暫停 8 s。
- 實機發現並修正的誤判（都是沒有人操作時被當成手動）：
  1. e11-c1：MoveTo 停止後規則位置落後，用戶端站著回報同一點 → 被當成手動，取消 3 次。改為「用戶端自己的回報有變化」才算走（`ClientStillMeters`）。
  2. e11-c2：`bridge_front` 每 0.1 s 只轉送一筆位置，用戶端成對回報（相隔 1 ms）的第二筆（停止點）被丟掉 → 之後的靜止回報差 0.15 m。門檻改 0.3 m（走路每對回報約 2 m），並想改成「位置有變一律轉送」——**但第一版和 `self.pos` 比較，而基底處理器已先把 `self.pos` 設成這筆，所以從未生效**（e11-p1 同樣症狀）。e11-p1 之後改為和「上一筆已轉送的位置」比較（`_forward_pos`），test_bridge 新增「相隔 1 ms 的兩筆都轉送、相同的重複筆仍節流」。
  3. e11-c3：漫遊結束後 1.5 s 的忽略窗口在更新「上一筆」之前就返回 → 停止點沒有記住。改為先更新再忽略。
  4. e11-p1：停止點仍沒有到規則端（第 2 點的轉送錯誤），1.2 s 後的靜止回報差 0.95 m。另加主機端通用規則：**上一筆回報超過 0.6 s 以前時，位置改變不算走路**（走路時用戶端每 0.333 s 回報一次，MEASURED e11-mv1）；第一步因此晚一筆（0.33 s）才判成手動。自檢「a changed point 0.33 s after the previous report is a manual walk」。
- 工程檢查：Combat.Checks `client_timed_manual_walk_interrupts_the_cast_holds_hardcast_intents_and_resumes_after_stopping`；自檢「E11 manual walk taken as truth…」「…repeated still client report… is adopted, not a manual walk」「…changed point 0.33 s after the previous report is a manual walk」；test_bridge「both reports of a 1 ms client pair reach the rules」。
- 實機上「沒有人操作卻判成手動」：e11-c1 3、c2 1、c3 1、**c4 0**、p1 1（c4 與 p1 是同一個版本，所以 c4 的 0 不夠穩）；第 2、4 點修正後的 **e11-c5：0**（34 次 MoveTo、31 次停止，只有一次實機，不是充分證明）。
- **沒有人按鍵就無法實機驗證**（不做合成輸入）。

**擁有者清單：WASD 與手動優先**（`.\Play-Original.ps1 -MoveProbe`）
注意：Play-Original 走選角路徑，E11 實機在這條路徑上自動施法完全沒有動（e11-cm3c）。若第 2 步打怪時沒有任何詠唱，請記下時間——這是已知缺口，不是手動移動的問題；目前沒有略過選角路徑的開關。
1. 進場後不打怪時按住 W 3 秒：角色應往前跑，放開就停，不會被拉回原處。
2. 打怪時（`auto on`），在詠唱中按住 W：詠唱條應中斷；放開後 1 秒內自動施法應繼續，不會被拉回。
3. 不按鍵時，角色不應自己走（沒有加 `-Roam` 時伺服器不移動角色）。
4. 關掉遊戲，交回 `work\original-client-run\logs\play-<時間>-move-probe.txt` 與 `play-<時間>-front.log`；判讀方式見 E10 第 8 節。

**擁有者清單：自動移動是否順**（`.\Play-Original.ps1 -Roam`，打完一群後會自動走向下一群）
注意：同上，選角路徑上可能完全不打怪；若角色一直不動或不施法，請記下時間。
1. 角色是用跑步動作前進（不是一格一格瞬移），鏡頭跟著平順移動。
2. 轉彎處是順著地形繞過，而不是撞牆後原地踏步；若卡住，記下時間與位置（小地圖座標）。
3. 到點後停下、開始施法；施法中不會滑動。
4. 回報：哪裡卡頓（時間）、是否有瞬移或倒退。

## 4. 連續戰鬥 ≥ 2 分鐘、GCD 停頓 ≤ 3.6 s、零取消零拒絕

固定情境 E10-S152（同 E10），所有 run 都**沒有測試輔助**：

| run | 取消 | ACS 700 | 用戶端拒絕 | 規則拒絕 | 最長連續 | 最長 GCD 停頓 | 誤判手動 | 同伴行動 WAR／WHM／BRD |
|---|---|---|---|---|---|---|---|---|
| e10d（E10 最佳） | 0 | 0 | 0 | 0 | 104.2 s | 6.18 s | — | 205／97／256 |
| e11-c1 | 3（movement） | 3 | 0 | 0 | **118.1 s** | 7.76 s | 3 | 197／95／246 |
| e11-c2 | **0** | 0 | 0 | 0 | 100.0 s | 6.23 s | 1（無取消） | 211／100／253 |
| e11-c3 | 1（movement） | 1 | 1（同一 diff 作廢的 intent） | 0 | 94.3 s | **5.8 s** | 1 | 192／89／232 |
| e11-c4（c4 時的全部修正） | **0** | **0** | **0** | **0** | 94.3 s | 5.87 s | **0** | 192／89／227 |
| e11-p1（同 c4 版本，PLD／SCH／NIN） | 1（movement） | 1 | 0 | 0 | 100.1 s | **5.13 s** | 1 | PLD 219／SCH 89／NIN 160 |
| e11-c5（最終版本） | **0** | **0** | 1（no-request） | **0** | 93.1 s | 5.33 s | **0** | 201／97／244 |

- **連續 2 分鐘：未達成。** e11-c1 的 118.1 s 是 109 s 的戰鬥加上 4 s 後接上的一小段。之後各次在 93–100 s 結束。已量到的現象（MEASURED）與推論：
  1. 50／75 m 連拉半徑內的怪，有一部分「家」離玩家超過 leash 範圍（LeashRange＋10 m），拉了下一個 tick 就被 leash（e11-c2：57.4 m 的怪拉了就沒來，戰鬥在 5 s 後結束）。現在 `EngageFar` 不拉這種怪，所以實際可拉範圍約 45 m。
  2. e11-c3 戰鬥結束後 37 s 才開始走向下一群：這段時間每 10 s 一次的漫遊搜尋（tick 7800／8400／9000／9600，共 4 次）都回報 300 m 內沒有可走的 Lv41 以上閒置怪。**但連拉在 leash 或視線不符時把怪放進與漫遊共用的略過表 60 s**（`roamSkip`），所以這些怪也被漫遊略過了；e11-c2–c4（加了 leash 檢查後）都比 e11-c1 短（94–100 s 對 118 s），符合這個解釋（INFERRED）。修正：連拉改用自己的略過表（`chainSkip`），漫遊不受影響。**e11-c5 仍只有 93.1 s**（之後兩段各 77 s；「no idle monster」7 次），所以共用略過表不是主因，或不是唯一原因（INFERRED）。e11-c5 漫遊有 35 次 `roam-skip … no route`（目標多在 85–280 m，一次 16.4 m），近處的怪打完後，下一群多半在起點的行走圖區塊之外（MEASURED 略過次數；「因此戰鬥中斷」是 INFERRED）——遠距離尋路（待辦 7）很可能才是連續 2 分鐘的主要阻礙。
  - 結論（INFERRED）：怪物密度與 leash 範圍是限制之一，共用略過表是另一個；要穩定超過 2 分鐘，可能還需要在戰鬥中先把隊伍往下一群移動（目前施法優先，沒有做），或換更密的場景。
- **GCD 停頓 ≤ 3.6 s：未達成**（最好 5.13 s，e11-p1；e11-c5 5.33 s）；沒有再細查停頓的原因（E10 記錄：多是等連拉來的怪跑到，或元素過量保護讓硬詠唱暫停）。
- **零取消：e11-c4 與 e11-c5 達成，e11-p1（與 c4 同版本）沒有**；c1／c3／p1 的取消都是「沒有人操作卻被當成手動移動」，修正見第 3 節。**零拒絕：只有 e11-c4**；e11-c5 有 1 次用戶端沒有請求（intent 96，action 144，目標正在移動的怪 0x40000042；1.6 s 內沒有請求，原因從紀錄看不出來，畫面文字未擷取）。

## 5. 第二次倒地的 BRD 沒有被 WHM 復活：原因與修正

- **原因（MEASURED，e10g 紀錄）**：BRD 在戰鬥外倒地。WHM 開始 8 s 的復活詠唱（543.858），但野外的脫戰休息（`FieldWorld`，脫戰 3 s 後）對隊伍 `RestoreActor`，把倒地的 BRD 直接回滿（`actor-revived`，前端忽略這個事件，畫面上 BRD 仍倒著）；WHM 的復活在結算時因目標已不是倒地而取消，前端送 ACS 15 CancelCast（action 125，551.858）。
- **修正**：`field-rest-keeps-raise-v1`：休息時跳過正被復活的隊員（`CombatWorld.RaiseInProgress`）；前端把 `actor-revived`（非玩家、畫面上是倒地的）轉成 `raise` 訊息（`ability field-rest`），畫面不再停在倒地。
- 層級：**只有程式**（既有套件通過，但沒有檢查直接觸發「休息時正在復活」）；**沒有再跑一次實機倒地測試**（需要測試輔助 `test down BRD`）。

## 6. 不同隊伍組合：PLD＋SCH＋NIN

- 指令：`--e3-script "20:recruit pld sch nin"`（規則 `field-companion-choice-v1`）。紀錄：`RULES recruit PLD,SCH,NIN: allies join`，璃奈 PLD、蘇恩 SCH、梅爾 NIN 都是 Lv44（e11-p1-1796578214，E10-S152，無測試輔助）。
- accept_run：同伴行動 PLD 219、SCH 89、NIN 160；隊伍死亡 0；取消 1（`movement`，又一次沒有人操作卻判成手動，修正見下）；最長連續 100.1 s；停頓 5.13 s。
- 同伴使用的動作（MEASURED，前端 `EFFECT ally`，名稱取自 `data/jobs/curated/*.json`）：PLD 9／15／21 連擊、16、29 深奧之靈、20、24、3542 盾陣、7533 挑釁、7538 插言、7540 下踢；SCH 17869 毀滅（施法條 56 次）、17865 中度毒化、17864 毒化、7562；NIN 2240／2242／2255 連擊、2247 飛刀、2246 斷絕、2248 奪取、7863 掃腿。
- **呈現缺口（只列出，未修）**：

| # | 現象 | 證據 | 層級 |
|---|---|---|---|
| 1 | 隊伍列表 SCH、NIN 的 HP 顯示 1000（PLD 4158），左側沒有職業圖示（PLD 有盾牌圖示） | `evidence/original-client/e11-p1-party-pld-sch-nin-partylist-hp1000-noicon-sch-swordsman-look.png` | 畫面確認 |
| 2 | SCH 與 NIN 都用 ENpcBase 1002296「懦弱的劍術士」的外觀（紀錄 `look ENpcBase 1002296 … generic adventurer look`），SCH 沒有魔導書、NIN 沒有雙劍 | 同上、`e11-p1-party-sch-swordsman-look-no-fairy-nin-near-player.png` | 畫面確認＋紀錄 |
| 3 | SCH 沒有小仙女（寵物）：規則端沒有召喚，畫面也沒有 | 同上 | 畫面確認（不存在） |
| 4 | SCH 17865 中度毒化 44 次、NIN 2247 飛刀 38 次：數量偏多，可能是持續傷害每跳也記成同一個 action 的 EFFECT，或規劃器重複使用；未查 | 紀錄 | 紀錄 |
| 5 | 各職業的動作特效（PLD 盾陣、NIN 忍術等）在 0.5 s 一張的連拍中沒有逐一判讀 | `logs/e11-p1-1796578214-t*.png`（149 張） | 未做 |

- e11-p1 的誤判手動移動：停止點沒有轉到規則端（`bridge_front` 第一版轉送修正無效），見第 3 節第 2、4 點；修正後 e11-c5 誤判 0（一次實機）。

## E11 規則與前端的改動（implementation_choice）

| 規則 | 檔案 | 內容 |
|---|---|---|
| `original-front-native-path-v1` | `OriginalFront/Program.cs`（`StartNativeMove`、`PlanNativeRoute`、`SendNextSegment`、`NativeWalkStep`）、`Server/FieldWorld.cs`（`FindWalkPath`、`DirectlyWalkable`） | 規則端行走圖 A* 轉折點；每段送到「從目前位置能直線走到的最遠路徑點」（最多看 10 點、80 m），離段終點 2 m 就送下一段（不停）；1.5 s 沒有 0.5 m 進展＝卡住：側移 3 m（左右交替）再重新規劃，3 次後結束並略過該怪 60 s；漫遊目標**沒有路徑也不能直走**時立即略過 60 s（`roam-skip`） |
| `original-front-manual-move-v1` | `Program.cs`、`Combat/CombatWorld.Territory.cs`（`NoteClientWalk`）、`Decision.cs`、`Planning.cs`、`RoleRotation.cs`、`Casting.cs`、`State.cs`、`FieldWorld.SyncClientWalk`、`bridge_front.py`（`_forward_pos`） | 見第 3 節：主機 MoveTo 中、停止後 1.0 s、傳送／進場後 3 s 以外，用戶端連續回報相差 ≥ 0.3 m（`ClientStillMeters`）且上一筆在 0.6 s 內（`ClientReportGapSeconds`）才算手動走路；滑步窗口 0.5 s（INFERRED）；手動後 1.0 s 視為移動、自動移動暫停 8 s。`MovementInterruptsHardcasts` 仍為 false（只對用戶端計時的玩家用 `NoteClientWalk`） |
| `original-front-chain-pull-v1` v2 | `Program.cs` `ChainPull`、`FieldWorld.EngageFar` | 半徑 50 → 75 m；但 `EngageFar` 不拉「主人離牠的家超過 LeashRange＋LeashMargin−5 m」的怪（e11-c2：57 m 的怪下一個 tick 就被 leash，戰鬥結束）。實際可拉距離受 leash 限制（預設 senseTerritoryRange 或 40 m）。連拉拒絕的怪放進自己的 `chainSkip`（60 s），不再放進漫遊共用的 `roamSkip` |
| `field-rest-keeps-raise-v1` | `FieldWorld`（休息迴圈）、`CombatWorld.RaiseInProgress` | 見第 5 節 |
| `field-companion-choice-v1` | `FieldWorld.ChosenPlans`／`AddCompanions`、`Program.cs` `recruit <jobs>` | `recruit pld sch nin`：最多 3 名；同伴等級不足以使用進階職業時用基本職業；不招募玩家自己的職業線；選擇的招募用自己的操作 id（`-chosen-<job>`），避免與預設招募重用 id |
| 同一 diff 作廢的 intent 不送 | `Program.cs` `deferredIntents` | e11-c3 intent 64：intent 建立與作廢在同一次 diff，以前仍在作廢之後送到用戶端佇列，1.6 s 後變成「沒有請求」。**只有程式，沒有檢查直接觸發它** |
| `gap-closed` | `Program.cs` `Translate` | 規則線新事件，前端只記錄 |

## E11 實機紀錄一覽（`work/original-client-run/logs/<run>-*`；狀態檔 `state/original-client-runs/<run>`）

| run | 內容 | 測試輔助 | 重點 |
|---|---|---|---|
| e11-cm1-1796575109 | 選角畫面，5 筆注入紀錄 | 注入紀錄 | 畫面確認 5 筆清單 |
| e11-cm2s-1796575362 | 選角畫面，只有 GLA | 注入紀錄 | 畫面確認精靈族女劍術士 |
| e11-cm2-1796575221 | GLA 自動登入 | 注入紀錄 | 畫面確認 130 主水晶、劍術士 1 級；熱鍵列空白 |
| e11-cm3-1796575446 | 5 筆清單自動登入 | 注入紀錄 | 用戶端選了上一次的 Aera Glad |
| e11-cm3b-1796575579 | 只有 Local Tester 的清單自動登入 | 無 | 紀錄：舊角色 existing、進入 140；0／8 動作有請求 |
| e11-cm3c | 同上，較晚擷圖 | 無 | 畫面確認咒術士 1 級、熱鍵列完整；0／10 動作有請求、「無法指定目標。」 |
| e11-c1-1796575725 | E10-S152，分段 MoveTo 第一版 | 無 | 取消 3（誤判手動）、連續 118.1 s、停頓 7.76 s、卡住 16 |
| e11-c2-1796576240 | ＋靜止判斷、無路徑略過、連拉 75 m | 無 | 取消 0、連續 100.0 s、停頓 6.23 s、卡住 0 |
| e11-c3-1796576829 | ＋位置轉送、leash 檢查 | 無 | 取消 1、拒絕 1、連續 94.3 s、停頓 5.8 s |
| e11-mv1-1796577488 | 140 明亮區域，移動連拍 | 無 | 位置回報 0.333 s／1.95 m 一對；12 張連拍 |
| e11-c4-1796577773 | 全部修正 | 無 | **取消 0、ACS 700 0、拒絕 0、誤判手動 0、卡住 0**、連續 94.3 s、停頓 5.87 s |
| e11-p1-1796578214 | E10-S152，招募 PLD／SCH／NIN | 無 | 同伴 PLD 219／SCH 89／NIN 160、取消 1（誤判手動）、連續 100.1 s、停頓 5.13 s；呈現缺口 5 項 |
| e11-c5-1796579799 | E10-S152，最終版本 | 無 | 取消 0、ACS 700 0、用戶端拒絕 1、誤判手動 0、move-stuck 0、roam-end stuck 3（最長 4.6 s）、連續 93.1 s、停頓 5.33 s |

每次結束後 run_e3 最後一行都是 `listeners left: 0`；只連 127.0.0.1。

## E11 工程檢查

- .NET（`work/e11/run-suites.sh work/e11/suites-final all`，Release，`work/e11/suites-final/logs/`）：Combat.Checks 115/115、Runs.Checks 37/37、Domain.Checks 19/19、JobEngine.Checks 55/55、JobQuests.Checks 23/23；JobSim golden 與 `work/engine_jobs/golden.txt` 逐位元組相同（未重產）、rotation 12、roles 26、starters 27 情境 0 失敗。
- Server.Checks（`FFXIV_SERVER_CHECKS_SKIP_WALK=1`，略過 30 分鐘以上的城鎮故事長走；`work/e11/suites-server/logs/run-Server.log`，最後一次 `FieldWorld.cs` 修改之後重建）：91 通過、0 失敗、1 略過。**更正**：suites1 與 suites-final 第一次 Server.Checks 都失敗 3／2 項——`story_route…`（tick 對齊，已改測試）以及 HTTP 主機的 `field_world_http_failure`／`integration_failure`：檢查預設啟動 `src/Reimagined.Server/bin/Release` 的舊 Server（12-05，合併前，不認得 `mitigationTier`）。這是測試環境問題；`run-suites.sh` 現在設 `FFXIV_SERVER_TEST_DLL` 指向同次建置。
- OriginalFront 自檢（實機用的 `work/original-front-build`，含 `chainSkip`）：40/40（`work/e11/selftest-final.txt`）；suites-final 裡的 39/39 是加 `chainSkip` 前的建置。
- Python（最終程式，`work/e11/final-py/`）：test_bridge 56/56、test_charamake 45/45、test_e3 75/75、test_gauge_packets 25/25、test_inventory_packets 72/72、test_level_packets 68/68、test_lobby_b 68/68、test_zone_c 42/42。
- `Play-Original.ps1`、`run_e3.ps1` PowerShell 語法剖析 0 錯誤（沒有實際執行 Play-Original）。
- 以上都是工程檢查，不是用戶端或真人試玩證據。

## E11 檔案

- 合併：`src/Reimagined.Combat/ActorStatusEffects.cs`（新）、規則線 26 檔、`Casting.cs`、`tests/Reimagined.Combat.Checks/EngineEffectChecks.cs`（新）、`Program.cs`、`work/engine_jobs/golden.txt`（新）
- 創角：`work/original-client-run/zone_c.py`、`bridge_front.py`、`level_packets.py`、`run_e3.ps1`、`test_charamake.py`（新）、`data/original-client/thm-progression.json`、`Play-Original.ps1`、`src/Reimagined.OriginalFront/Program.cs`
- E11 第 2 部分：`src/Reimagined.OriginalFront/Program.cs`、`src/Reimagined.Server/FieldWorld.cs`、`src/Reimagined.Combat/CombatWorld.Territory.cs`、`State.cs`、`Casting.cs`、`Decision.cs`、`Planning.cs`、`RoleRotation.cs`、`tests/Reimagined.Combat.Checks/ClientTimedChecks.cs`、`tests/Reimagined.Server.Checks/StoryChecks.cs`（`story_route…` 依 E10 診斷先對齊 tick，斷言不變）、`work/original-client-run/accept_run.py`（移動列）、`bridge_front.py`（位置轉送、`--bridge-shot-on`）、`zone_c.py`、`run_e3.ps1`（`-Burst`／`-BurstEvery`）
- 套件副作用：`evidence/jobs/rotation-golden-*.txt`（與規則線相同）、`evidence/server-checks-v31.json`（SKIP_WALK 91／0／1）被重寫
- `work/e11/`：`run-suites.sh`（`FFXIV_SERVER_TEST_DLL`）、`inject_lobby.py`（測試輔助）、`study*.txt`、`accept-*.json`、`golden-diff-e10-to-e11.txt`、`premerge*/`、`charamake-norm/`
- 證據：`evidence/original-client/e11-*`

## E11 待辦（依優先順序）

0. **e11-cm3b／cm3c 的舊角色不自動施法**（0／8、0／10 請求與「無法指定目標。」MEASURED；歸因於選角路徑 INFERRED）：`Play-Original` 預設走這條路徑，且沒有略過的開關。先用 e11-mv1 參數＋`--chara-state` 分離原因。
1. **擁有者實測**：創角（charamake §10）、`-MoveProbe` 的 WASD 與手動移動打斷詠唱、自動移動是否順（`-Roam`）。
2. **連續 2 分鐘**：e11-c5 的紀錄指向遠目標沒有路徑（35 次 `roam-skip`、同一個 66 m 目標卡住 3 次）而不只是怪物密度與 leash（INFERRED）；先做遠距離尋路（第 7 項）與卡住目標的略過，再考慮戰鬥中移向下一群或換場景。
3. **GCD 停頓 ≤ 3.6 s**：最好 5.13–5.87 s；逐一查最長停頓的原因（等怪跑到、過量保護）。
4. **手動移動判斷**：e11-c5 誤判 0，只有一次；要多跑幾次並由擁有者實測真的手動走路。e11-c5 的 1 次 no-request 原因未查。
5. **非咒術士玩家**：熱鍵列、量譜、自動戰鬥在原版用戶端上的呈現（GLA 進城熱鍵列空白）。
6. **同伴呈現**：隊伍列表 HP／職業圖示、SCH／NIN 外觀與武器、SCH 小仙女、動作數量偏多的原因。
7. **遠距離尋路**：`FindWalkPath` 只在起點所在區塊找路；現在是略過，不是修好。
8. **第二次倒地復活**：修正後沒有再用 `test down BRD` 實機驗證。
9. **自動登入**：`E3_AUTO_CHARA` 沒有登入 slot 0（e11-cm3 登入上一次的角色；記住機制是推論）。

# E12（2026-12-06）：選角路徑不施法的真正原因、漫遊跨區尋路與連續戰鬥、自動登入選 slot 0、登入雜訊回覆

證據層級同 E11：**畫面確認**／**紀錄**（MEASURED）／**工程檢查**／**INFERRED**／**待擁有者實測**。數字都是 `accept_run.py` 輸出（JSON 在 `work/e12/accept-<run>.json`），停頓逐筆分析用新工具 `work/e12/stalls.py`（輸出 `work/e12/stalls-<run>.txt`）。所有 run 都沒有測試輔助；每次 run 的規則端狀態都在 `state/original-client-runs/<run>`（擁有者的 `state/original-client` 只被複製、沒被寫入）。「選角路徑」在本輪的實機都是 `-AutoLogin`＋`--chara-state`（用記憶體修補代替滑鼠選同一筆大廳紀錄）；**擁有者親手在選角畫面點選仍待實測**。

## 1. 選角路徑不施法：原因是測試指令少了載入閘門封包，不是選角路徑（MEASURED）

E11 的 e11-cm3b／cm3c 與 e11-mv1 除了 `--chara-state`，還差了 `--e3-load all --e3-move --e3-allies --e3-party partylist`（cm3c 的 `e3_load=set()`）。cm3b／cm3c 的 `LOADWAIT` 是 45.8／45.5 s（mv1 1.0 s）。一次只改一個變數：

| run | 與 E11 的差別 | LOADWAIT | 473 請求／排入 | 結果 |
|---|---|---|---|---|
| e12-a1 | mv1 原參數（Lv5、`--roam`、起點參數）＋`--chara-state` | 1.1 s | 28／28 | 施法正常 → 選角紀錄本身不是原因 |
| e12-a2 | cm3c 原參數（Lv1、存檔位置、無漫遊）＋`--e3-load all` | 1.1 s | 33／33 | 施法正常 → 等級、漫遊、起點都不是原因 |
| e12-a3 | cm3c＋只有 `pong` | 45.9 s | 0／8 | 失敗 |
| e12-a4 | cm3c＋只有 `quests` | 45.9 s | 0／8 | 失敗 |
| e12-a5 | cm3c＋只有 `zonein` | 46.0 s | 0／8 | 失敗 |
| e12-a6 | cm3c＋`daily,itemlevel` | 45.8 s | 0／8 | 失敗 |
| e12-a7 | cm3c＋`quests,daily` | 1.1 s | 29／29 | 施法正常 |

- **原因（MEASURED）**：沒有任務清單四個封包（398 QuestActiveList、503 QuestCompleteList、682 DailyQuests、698 DailyQuestRepeatFlags；E3 已量到它們是載入等待的閘門）時，用戶端在載入畫面等約 46 s，進場後對伺服器排入的動作一次都不請求（畫面紅字「無法指定目標。」，E11 畫面）。只送其中一半（a4 或 a6）也不行。
- **為什麼 E11 歸因錯**：cm3b／cm3c 是用 `run_e3` 臨時組的參數，沒有帶 `--e3-load`；`Play-Original.ps1` 一直都有帶 `--e3-load all`。所以 **E11「擁有者照預設遊玩很可能無法自動戰鬥」的推論不成立**（Play-Original 本身仍沒有實機執行，因為它寫擁有者的狀態；以下用同參數的 run_e3 鏡像）。
- **修正**：`zone_c.py` 在 bridge 模式（有 `--bridge`）一律補上 `quests,daily`（`BRIDGE_LOAD_GATE`，紀錄一行 `LOAD GATE …`），不再依賴測試旗標。e12-b1（cm3c 原參數、**沒有** `--e3-load`、修正後）：`LOAD GATE bridge mode adds ['daily', 'quests']`、LOADWAIT 1.1 s、29 次請求、0 拒絕。test_zone_c 新增 3 項。
- **畫面確認**：
  - Lv1：`evidence/original-client/e12-b1-select-record-lv1-castbar-blizzard-after-loadgate-fix.png`（咒術士 1 級、暴雪詠唱條 00.25、周圍 1 級花甲蟲／星點栗鼠）。
  - 存檔等級 Lv6：e12-b3（擁有者存檔副本＋Play-Original 的前端參數＋`--start-near-monster`）`evidence/original-client/e12-b3-select-record-lv6-castbar-blizzard.png`（咒術士 6 級、暴雪詠唱條 00.94）。accept：0 取消、0 拒絕、24 GCD、最長連續 86.2 s、停頓 5.3 s（沒漫遊）。
- **另一個缺口（MEASURED，e12-b2）**：Play-Original 預設（不漫遊、不帶 `--start-near-monster`）用擁有者存檔位置 (461.6, 95.9, 158.4) 進場，整場 `ENGAGE … no-target-nearby`，0 次施法。最近的怪在 47.7 m（`data/original-client/spawns/140.json`），自動交戰半徑 30 m（`FieldWorld.TargetRadius`），而不漫遊時伺服器依 E11 規則不移動玩家。這不是選角路徑的問題：同位置自動登入也一樣。擁有者要往西（x 減少方向，最近的 1 級怪在正西 47.7 m）走約 20 m，或用 `-Roam`（見第 2 節，r1 之後已能從這個位置走到怪群）。

## 2. 選角路徑＋`-Roam` 的連續戰鬥

情境：擁有者存檔副本（THM Lv6，(461.6, 95.9, 158.4)，140）、Play-Original 的前端參數、`--roam`、單人、220 s。

| run | 版本 | 取消 | ACS 700 | 拒絕 | 最長連續 | 最長 GCD 停頓 | GCD | MoveTo | > 3.6 s 停頓 |
|---|---|---|---|---|---|---|---|---|---|
| e12-r1 | E11 程式（只加載入閘門） | 0 | 0 | 0 | 0（沒有戰鬥） | — | 0 | 0 | — |
| e12-r2 | ＋跨區尋路、等待建圖、漫遊高度 35 m | 0 | 0 | 0 | **159.2 s** | 3.50 s | 52 | 39 | 0 |
| e12-r3 | 同 r2（等待建圖 10 s） | 0 | 0 | 0 | 119.7 s | 4.03 s | 50 | 30 | 2 |
| e12-r4 | ＋`original-front-continuity-v1` | 0 | 0 | 0 | **183.0 s**（整場） | **2.46 s** | 67 | 4 | **0** |
| e12-f1 | ＋`--client-replies on` | 0 | 0 | 0 | 171.6 s | 13.97 s | 59 | 6 | 1 |
| e12-f2 | ＋看不到的怪 5 s 放棄 | 0 | 0 | 0 | **182.1 s**（整場） | 4.49 s | 63 | 7 | 2 |
| e12-g1 | 最終版本（＋交戰失敗紀錄）；f2 的存檔副本（Lv10，從 f2 結束位置開始） | 0 | 0 | 0 | **196.9 s**（整場） | **0.43 s** | 74 | **0**（怪就在身邊，沒有漫遊） | 0 |

- **r4 同時達到 ≥ 120 s、≤ 3.6 s、0 取消、0 拒絕（MEASURED，一次）；f2 達到 ≥ 120 s、0 取消、0 拒絕，但停頓 4.49 s 未達；g1（最終版本）四項都達到，但整場沒有走路（從 f2 結束的位置開始，怪群就在 30 m 內），所以它沒有驗證到漫遊走路後的停頓。** 不能說已穩定達成：有實際走路的最終版本只有 f2 一次，未達。g1 畫面確認 `evidence/original-client/e12-g1-final-build-roam-lv11-castbar-fire-197s-fight.png`（咒術士 11 級、火焰詠唱條 00.47、聊天欄連續「獲得了 270 點經驗值」）。g1 的 75 次交戰全部 accepted，擊殺 → 下一個 intent 0.5–0.8 s（`work/e12/stalls-e12-g1.txt`，門檻 0.3 s 列出全部）。所有連續時間都是 accept_run 的定義（COMBAT True..False，間隔 ≤ 5 s 合併；r4 原始 41 段）。單人 Lv6 打 Lv1–4 的怪，每隻 1–2 發就死，和 E11 的 152 Lv44 隊伍不是同一情境。
- **畫面確認**：`evidence/original-client/e12-r4-select-record-roam-lv9-castbar-fire-183s-fight.png`（r4 第 150 張，咒術士 9 級——這次 run 的副本存檔從 6 升到 9；火焰詠唱條 00.51，聊天欄連續「獲得了 220 點經驗值」）。
- r1 沒有戰鬥的原因（MEASURED）：存檔位置在高處（y 95.9），300 m 內 Lv3 以上的怪都低 20–29 m，而漫遊搜尋用的是交戰高度限制 6 m → 200 s 都是 `no idle monster of Lv3+ within 300 m`。

### 2a. 改動（全部 implementation_choice）

| 規則 | 檔案 | 內容 | 依據 |
|---|---|---|---|
| `original-front-native-path-v2` | `Combat/PcbCombatGeometry.cs`（`TryFindPathToward`）、`Server/FieldWorld.cs`（`FindWalkPathToward`）、`OriginalFront/Program.cs`（`PlanNativeRoute`、`NativeWalkStep`、`RoamStep`） | 目標不在起點區塊的行走圖上時，走到該圖上「可到達且最接近目標」的點（至少近 8 m），到了再從新的區塊重新規劃；起點區塊的圖還在背景建立時回報「pending」，漫遊等最多 10 s（每 0.5 s 重試），不再立刻略過 | e11-c5：35 次 `roam-skip … no route` 在連續的 tick 發生（剛走進新區塊、圖還沒建好就把所有目標都略過，MEASURED）；e12-r2 第一個區塊圖建了 6.0 s（tick 2111→2472） |
| 漫遊高度 `RoamVerticalLimit` 35 m | `Program.cs` | 只放寬漫遊找目標；交戰仍是同地面 6 m | e12-r1 |
| `original-front-continuity-v1` | `Program.cs`（Tick 交戰、`NoLivingTarget`、`Approach`） | ① 最後一隻交戰的怪死時立刻嘗試交戰（原本等 2 s 週期）；② 戰鬥中玩家沒有活著的目標、沒在詠唱、沒有待送 intent 時每 0.5 s 選目標；③ 走近交戰怪的等待 2 s → 0.7 s；④ 「12 s 沒被打到就放棄」不適用於玩家射程內（20 m）看得到的怪（它只是在排隊）；⑤ 玩家看不到、且沒有其他可打的怪時 5 s 就放棄（原 12 s） | e12-r3 停頓 1–4；e12-f1 停頓 1 |
| 卡住目標的略過 | 已存在 | `NativeWalkStep` 卡住 3 次、`WalkStep` 逾時／無進展都已放進 `roamSkip` 60 s；E11 c5「同一目標 3 次」是非原生（ActorSetPos）路徑的紀錄格式，本輪各 run `move-stuck` 0 | e11-c5 走向 m152.1162479 的三次 roam-start 在 tick 8413／16800／24283，彼此相隔 > 3600 tick（60 s），也就是略過到期後才重試，不是略過失效（MEASURED） |
| 交戰失敗紀錄 | `Program.cs` Tick | 交戰失敗原本只在 `tick % 600 < 120` 時印出；改成戰鬥結束後 8 s 內與戰鬥中（沒有活著的目標）每次失敗都印 `ENGAGE tick …: <code>`，用來查 f2 的 4.0 s | f2 停頓的原因看不到 |

工程檢查：OriginalFront 自檢新增「E12 far route crosses regional graphs: 121.6 m → 0.3 m over hops [Partial,Partial,Full]」，41/41。

### 2b. 每次 > 3.6 s 停頓的原因（`work/e12/stalls-<run>.txt`）

| run | 停頓 | 位置 | 原因（MEASURED 自紀錄） | 處理 |
|---|---|---|---|---|
| e12-r3 | 3.84 s | +40.1 s | 擊殺前 0.02 s，下一隻要打的怪（12.6 m、滿血）被「12 s 沒被打到」放棄；之後漫遊、被怪纏上，intent 在 6.0 s 後 | 規則 ④ |
| e12-r3 | 4.03 s | +48.9 s | 擊殺後唯一交戰中的怪在 25.8 m；走近要先等 2 s 沒有可打的怪，加上交戰 2 s 週期 | 規則 ①③ |
| e12-r3 | 3.78 s | +0.0 s（第一段 8.4 s 戰鬥，不計入最長連續） | 擊殺後 4 s 才交戰下一隻 | 規則 ① |
| e12-f1 | 13.97 s | +25.5 s | 一隻滿血的怪在平面 1.1 m 但規則端視線不通（INFERRED：不同高度的地面），是唯一交戰的怪；玩家沒有目標可打，走近無效，12 s 後才放棄 | 規則 ⑤ |
| e12-f2 | 3.54 s | +2.8 s | 擊殺後 4.0 s 才有下一個 intent；這段時間仍「戰鬥中」（另有 10 m 外滿血、打不到的交戰怪，後來 `disengage-unreachable`），30 m 內沒有可交戰的新怪，漫遊在戰鬥中不啟動 | **未修** |
| e12-f2 | 4.49 s | +11.5 s | 同上（4.0 s＋排入 1.0 s） | **未修** |

**f2 兩列的 4.0 s 未查明（INFERRED）**：r3、f2 共 7 次擊殺後的下一個 intent 都在 4.00 ± 0.03 s，常數這麼穩，比較像某個計時（例如交戰失敗後的 2 s 週期跑兩次），而不是距離；但 f2 當時交戰失敗只在 `tick % 600 < 120` 才印出，原因碼看不到。已加上失敗紀錄（上表），g1 沒有重現（沒有走路、75 次交戰全部成功、擊殺後 0.5–0.8 s），所以還要一次有走路的 `-Roam` run 才能看到原因碼。

r2 的 4 次 3.4–3.5 s 停頓都在 3.6 s 內，原因相同（擊殺 → 打不到的交戰怪 `disengage-unreachable` → 漫遊 → 被纏上）。r4 0 次。**剩餘原因（INFERRED）**：打不到的交戰怪讓規則端維持「戰鬥中」，漫遊與「戰鬥結束立即交戰」都不會啟動；要再改得更快，需要在「戰鬥中但沒有可打的怪」時讓漫遊也能走向下一群，或更早放棄看不到的怪（會影響隊伍戰，未做）。

## 3. 自動登入選 slot 0（MEASURED）

- 用戶端自己的設定 `work/original-client-run/userdata/FFXIV.cfg` 有 `LastLogin0`（content id 低 32 位）與 `LastLogin1`（高 32 位），例：1／4194304 = 0x0040000000000001。e11-cm3 登入 Aera Glad 時，前一次 run（e11-cm2）登入的正是 Aera Glad。
- 新增 `work/original-client-run/set_last_login.py`：只改這兩行為大廳檔 slot 0 的 content id（大廳檔還不存在時用舊種子 0x0040000000000001），其他位元組不變（CRLF 保留）。`run_e3.ps1 -AutoLogin` 與 `Play-Original.ps1 -AutoLogin` 在啟動遊戲前呼叫。
- 實機 e12-l1：先把 `LastLogin0` 設成 2（Aera Glad，slot 1），5 筆清單（e11-cm1 的副本）、`-AutoLogin` → 指令輸出 `LASTLOGIN 0x0040000000000002 -> 0x0040000000000001`，大廳紀錄 `GameLogin seq=3 content_id=0x40000000000001 rest=…00000000 07000000`（e11-cm3 是 `…01000000…`、content id 0x…02）→ 登入 Local Tester。
- 「列表游標是用戶端從 LastLogin 還原的」是由這兩次 run 推論（INFERRED）；exe 在 0x4b3656 把 `[agent+0x1179]` 設成 0／−1，沒有再追後續的還原位置。
- 不帶 `-AutoLogin`（擁有者預設）時不改這個檔：選角畫面的游標仍停在上一次登入的角色，這是原版行為。

## 4. 登入雜訊（Stage 0）

- `zone_c.py`：前端沒有處理的用戶端 opcode，每種第一次出現時記一行 `UNHANDLED client op=… len=…`（已處理清單 `CLIENT_HANDLED`）。
- `--client-replies on`（預設 off）：依 `docs/original-client-travel-packets.md` 用 `travel_packets.py` 的建構函式回覆 677→509（1136 B）、386→471（968 B）、580→376（448 B）、510→646（216 B，result 0xFFFFFFFF）、646→119（80 B）、479→614 `{0xa2, TerritoryType.Map}`（Map 取自本機 TC TerritoryType：140→20 等 14 個領地，表在 `zone_c.TERRITORY_MAP`）。
- 實機：
  - e12-s1 第一版有錯：回覆函式插入時把 `on_segment` 的 `else` 分支接到了錯的地方，`HANDLER ERROR NameError` 讓同一包裡後面的封包（677／386／580／646）沒被處理；用戶端仍進場施法。已修。
  - **e12-s2（修正後）**：7 個請求全部回覆，**479 只送了 1 次**（e11-mv1 沒有回覆時 20 次，每 10 s 重送）→ 614 停止重送（MEASURED）；沒有 `UNHANDLED`；LOADWAIT 1.3 s；23 次施法請求。畫面 `evidence/original-client/e12-s2-client-replies-on-castbar-fire-logmessage88.png`：火焰詠唱條、聊天欄「拓展開了未知的土地！」（614 的 LogMessage 88，預期的副作用；每次登入會出現一次），沒有「個人資訊已更新。」。
  - e12-f1／f2（`-Roam` 長 run）也開著，登入與 220 s 戰鬥沒有問題。
- `Play-Original.ps1` 因此預設加上 `--client-replies on`。只驗證過 140 的登入（3 次）；城鎮、換區後的 479 未實機。
- 測試：test_zone_c 新增「6 種回覆的 opcode／大小／欄位」「off 時不送、未知 opcode 只記一次」。

## E12 擁有者清單（取代 E11 第 3 節兩份清單開頭的「注意」）

> **已由 E15 第 8 節的擁有者清單取代**；以下保留為歷史紀錄。

E11 寫的「Play-Original 走選角路徑時自動施法完全沒有動」已查明是測試指令少帶載入封包（第 1 節），Play-Original 不受影響。
1. 執行 `Play-Original.cmd`，在選角畫面點「Local Tester」登入。載入畫面應在幾秒內結束（不是約 45 秒）。
2. 進場後若 30 m 內沒有怪（存檔位置 x≈461、z≈158 就是這樣），角色不會自己動，也不會施法：往西走約 20 m 到花甲蟲／星點栗鼠附近，應自動出現詠唱條。
3. 用 `.\Play-Original.ps1 -Roam` 時，角色應自己走下坡到怪群並連續作戰；記下停下來超過 4 秒沒施法的時間。
4. 進場時聊天欄出現一次「拓展開了未知的土地！」是預期的（地圖探索回覆）。
5. `-AutoLogin` 一律登入清單第一個角色（slot 0）。
6. 交回 `work\original-client-run\logs\play-<時間>-front.log` 與 `play-<時間>-rules.log`。

## E12 實機紀錄一覽（`work/original-client-run/logs/<run>-*`）

| run | 內容 | 重點 |
|---|---|---|
| e12-a1-1796583365 | mv1 參數＋chara-state | 28／28 請求 |
| e12-a2-1796583499 | cm3c＋load all | 33／33 |
| e12-a3…a6 | cm3c＋單項載入封包 | 各 0／8、LOADWAIT ~46 s |
| e12-a7-1796584120 | cm3c＋quests,daily | 29／29、LOADWAIT 1.1 s |
| e12-b1-1796584313 | 修正後 cm3c 原參數 Lv1 | 畫面確認詠唱條 |
| e12-b2-1796584433 | Play-Original 鏡像、存檔位置 Lv6 | 0 施法（30 m 內沒有怪） |
| e12-b3-1796584610 | 同上＋start-near-monster | 畫面確認 Lv6 詠唱條 |
| e12-r1-1796584766 | ＋`--roam`（E11 漫遊） | 0 戰鬥（高度限制） |
| e12-r2-1796585147／r3-1796585452／r4-1796585787 | 漫遊修正各版本 | 見第 2 節 |
| e12-l1-1796586065 | 自動登入 slot 0 | GameLogin 0x…01；accept：19 GCD、0 取消、0 拒絕、最長 51.6 s、停頓 0.28 s；畫面 `evidence/original-client/e12-l1-autologin-slot0-local-tester-lv3-levelup.png`（Local Tester 升到 3 級，沒有詠唱條） |
| e12-s1-1796586165／s2-1796586315 | client replies | s1 有錯已修；s2 畫面確認；s2 accept：23 GCD、0 取消、0 拒絕、最長 77.0 s、停頓 3.49 s |
| e12-f1-1796586458／f2-1796586769 | 最終組合＋`-Roam` | 見第 2 節 |
| e12-g1-1796587553 | 最終版本＋`-Roam`＋`--client-replies on` | 196.9 s、0.43 s、74 GCD、沒有走路；8 次回覆、0 次 UNHANDLED |

每次結束 `listeners left: 0`；只連 127.0.0.1。

## E12 檔案

- `work/original-client-run/zone_c.py`（載入閘門、UNHANDLED、`--client-replies`、`TERRITORY_MAP`）、`set_last_login.py`（新）、`run_e3.ps1`、`test_zone_c.py`、`test_charamake.py`（LastLogin 3 項）
- `Play-Original.ps1`（`-AutoLogin` 設 LastLogin、`--client-replies on`）
- `src/Reimagined.Combat/PcbCombatGeometry.cs`、`src/Reimagined.Server/FieldWorld.cs`、`src/Reimagined.OriginalFront/Program.cs`
- `work/e12/`：`stalls.py`、`accept-*.json`（a1–a7、b1–b3、r1–r4、f1、f2、g1、s2、l1）、`stalls-*.txt`、`selftest-final.txt`、`suites/`、`FFXIV.cfg.before-e12-l1`
- 證據：`evidence/original-client/e12-*`

## E12 待辦（依優先順序）

1. **擁有者實測**：在選角畫面親手點 Local Tester（本輪都是記憶體修補代點）；存檔位置附近 30 m 內沒有怪（往西走約 20 m，或用 `-Roam`）。
2. **停頓 ≤ 3.6 s 不穩**：r4、g1（沒走路）達成，f2 4.49 s。f2 擊殺後固定 4.0 s 才有 intent，原因未查明（第 2b 節）；交戰失敗紀錄已加，下一次有走路的 `-Roam` run 會印出原因碼。
3. **不漫遊時的起點**：Play-Original 預設用存檔位置，附近沒有怪就什麼都不發生；是否要提示（伺服器目前不能送系統訊息到聊天欄）待擁有者決定。
4. **其他情境**：E10-S152 Lv44 隊伍情境沒有用新版重跑；新規則 ④⑤ 對隊伍戰的影響未實機。
5. E11 待辦 1、5–8（擁有者實測 WASD、非咒術士、同伴呈現、復活再驗證）不變。

# E13（2026-12-06）：物品線與事件線合併、真實背包與換裝、怪物掉落、城鎮 NPC 與第一個任務循環、漫遊與隊伍回歸

證據層級：**畫面確認**（PrintWindow 擷圖，`evidence/original-client/e13-*`）／**紀錄**（MEASURED，`work/original-client-run/logs/<run>-*`）／**工程檢查**／**INFERRED**／**待擁有者實測**。標 `TESTAID`／「測試輔助」的是伺服器端輔助（控制檔 `grant`、`gil`、`invtest`、`questop`、`questgrant`，環境 `OF_INV_TEST_KIT`、`OF_TEST_TERRITORY`、`OF_TEST_TOWN_POS`、`OF_NPC_TEST_OFFSET`、`OF_QUEST_TEST_AID=1`），**不是驗收遊玩**。所有 run 都沒有鍵盤／滑鼠輸入；狀態在 `state/original-client-runs/e13-*`（擁有者的 `state/original-client` 只被複製）。新角色用 `work/e13/inject_thm.py` 寫入 per-run 大廳檔。

## 0. 本輪的兩個環境問題（MEASURED）

- **黑畫面**：螢幕進入省電關閉時 PrintWindow 全黑（e13-i1）。`work/e13/display_on.py` 在 run 期間呼叫 `SetThreadExecutionState(ES_CONTINUOUS|ES_DISPLAY_REQUIRED|ES_SYSTEM_REQUIRED)`，e13-i1b 起正常。
- **對外連線**：第一次 e13-i1 遊戲在 4 s 連到 162.159.142.9:80；CryptnetUrlCache 同時寫入對 `ocsp.digicert.com` 的 OCSP 查詢（Windows 憑證撤銷檢查，與 E5 相同）。run_e1 的看門狗立刻結束遊戲。重試沒有對外連線（快取已更新）。不是官方遊戲伺服器，但仍記錄。
- **「?」快速選單導覽圖示**擋住 Lalafell 角色：`zone_c.py --howto-seen 1` 把 PlayerSetup 0x5e6..0x609（36 bytes）設為 0xff 後圖示消失（畫面確認，e13-i2b）。位置是依 Kawari howto[36] 推定（INFERRED：TC 的 discovery 止於 0x5e6、minions 從 0x60b 開始）。

## 1. 合併

- **物品線**（`work/lane-items/PATCH.md`）：合併前副本在 `work/e13/premerge/`。`Program.cs.patch` 以 offset 30／89 套用並逐段核對位置；`bridge_front.py.patch` 乾淨套用；`zone_c.py` 第 1 段因 `travel_packets` import 移動而失敗，用 `work/e13/merge_zone_items.py` 手動合併 3 段。新檔：`ItemCatalog.cs`、`ClientInventory.cs`、`StarterGear.cs`、`RunService.Items.cs`、`InventoryHost.cs`、`State.cs`（clientInventory）、`tests/Reimagined.Items.Checks`、`inventory_flow.py` 與兩個測試。
- **事件線**（after-items 版本）：`Program.cs` 手動合併（`QuestHost`、quest-sync／quest-op／shop-op／aetheryte-op／quest-grant、擊殺計數掛鉤）；`bridge_front.py`、`zone_c.py` 的 after-items 修補乾淨套用；`State.cs` 用事件線版本（clientInventory＋clientQuests 兩個屬性都在）。新檔：`ClientQuests.cs`、`RunService.Quests.cs`、`ShopCatalog.cs`、`QuestHost.cs`、`tests/Reimagined.Quests.Checks`、`event_flow.py` 與兩個測試、`data/original-client/npcs/*.json`（22）、`data/original-client/quests/playable.json`／`playable-blocked.json`。合併前副本 `work/e13/premerge/*.before-events`。
- `tests/Reimagined.Quests.Checks` 原本找 `work/lane-events`，改為只在沒設 `REIMAGINED_QUESTS_TMP` 時找，任務資料改讀 `data/original-client/quests/playable.json`。

## 2. 物品（實機）

| 步驟 | run | 結果 | 層級／證據 |
|---|---|---|---|
| 登入裝備與背包 | e13-i1b、i2（新 THM，`OF_INV_TEST_KIT=1` 測試輔助） | 103／416 送出裝備 0／3／4／6／7、兵裝庫、背包、金幣 2000；用戶端進場、無錯誤；LOADWAIT 6.0／3.8 s（城鎮） | MEASURED |
| `grant` 聊天行 | e13-i2（TESTAID `grant 4728 5`） | 聊天欄「Mira Ember獲得了「葡萄乾」×5。」 | 畫面確認 `e13-i2-grant-testaid-chat-obtained-raisin-x5.png` |
| 伺服器端換裝 | e13-i2、i3（TESTAID `invtest`） | 脫下身體 → 裸上身 → 2983 → 手 3520 → 腳 3296；穿上 陸行鳥套裝（封鎖手腳，手腳移到兵裝庫）；拒絕的移動（目的地占用）不送任何封包，用戶端存活 | 畫面確認 `e13-i3-testaid-server-equip-sequence-strip.png`、`e13-i3-testaid-server-equip-starter-body-hands-legs.png`（手腳變化較細微） |
| 重登保存 | e13-i2b | 陸行鳥套裝仍穿著、HUD 金幣 500 | 畫面確認 `e13-i2b-relogin-persisted-chocobo-body-gil500-no-guide-icon.png` |
| 怪物掉落 | e13-l1、l2、l3（擁有者存檔副本，140，`--roam`，無測試輔助） | l1：擬仙人掌怪／花甲蟲／巨龜沒有掉落關聯，0 掉落（正確）。l2：星點栗鼠 25 殺 0 掉落 → **錯誤**：擊殺掛鉤在 `v.Monsters` 找屍體，而 view 會排除本 tick 被殺的怪。修正 `Defeated()` 也讀 `RecentKills`。l3：24 殺 16 次掉落訊息，聊天欄「栗鼠肉」「柔軟的粗皮」；存檔背包 28／36 一致 | MEASURED＋畫面確認 `e13-l3-kill-loot-chat-squirrel-meat-soft-hide.png` |
| 舊存檔遷移 | e13-l1 | 擁有者存檔 `Career.Inventory` 的 4758 ×16、5291 ×26 在第一次登入出現在背包 ItemInfo | MEASURED |
| 596 未知容器當機 | 全部 | 未發生 | MEASURED |

- **缺口（MEASURED）**：舊的 `FieldWorld.Reward` 仍把擊殺掉落另外加到 `Career.Inventory`（l3 存檔 `item.4758`:37、`item.5291`:75），是用戶端看不到的第二份庫存；未修。
- 背包、角色、兵裝庫視窗的顯示，與用戶端主動的 355（移動、拆分、丟棄、使用）都要擁有者點擊，見擁有者清單。

## 3. NPC 與任務（實機）

| 項目 | run | 結果 | 層級／證據 |
|---|---|---|---|
| **U1**：用戶端自己放置 NPC？ | e13-n1（130 咒術士行會，`OF_NPC_SPAWN=0`、`OF_TEST_TOWN_POS` 測試輔助） | **是**：沒有任何 NpcSpawn，畫面仍有 雅雅羅庫、瑪瑪涅、伊拉斯馬斯 «行會接待員» 與用戶端自己的金色「!」任務標記 | 畫面確認 `e13-n1-no-server-npc-spawn-thm-guild-client-placed-npcs-quest-marker.png` |
| **U2**：kind 3 NpcSpawn 被接受？ | e13-n2（60 個 NpcSpawn，同位置）、e13-q3（`OF_NPC_TEST_OFFSET=1.5`） | **是，會畫出來**：n2 與原 NPC 完全重疊所以看不出；q3 偏移 1.5 m 後 可可巴尼、可可比格 各出現兩個 | 畫面確認 `e13-q3-u2-server-spawned-npc-copies-offset-1.5m-crop.png` |
| 結論 | — | 伺服器預設**不再送** ENpc NpcSpawn（`bridge_front._events_spawn`；`OF_NPC_SPAWN=1` 可開回） | code |
| 接任 65881「瀕臨深淵的咒術士」 | e13-n2（TESTAID `questop accept 65881 1002279`） | 718＋820；追蹤欄「和可可比格對話」 | 畫面確認 `e13-n2-testaid-quest-accept-65881-tracker-talk-to-kokobigu.png` |
| 對話步驟 | e13-n2（TESTAID `questop talk 65881 1001709`） | 追蹤欄換成三個擊殺計數 0/3 | 畫面確認 `e13-n2-testaid-quest-talk-65881-tracker-kill-counters-0of3.png` |
| **G7**：PlayerSpawn 之後送的任務封包 | e13-q2 重登（有進行中任務） | 398／820 在 PlayerSpawn 後送出，+1.9 s 追蹤欄顯示 0/3 ×3 | 畫面確認 `e13-q2-tracker-strip-relogin-0of3-progress-report.png` |
| 擊殺計數 | e13-q2（`OF_TEST_TERRITORY=141` 起點測試輔助、`--roam`；擊殺本身無輔助） | 大黃蜂 8、星點栗鼠 3、猛烈鼩鼱 21 → 9 個 UpdateQuest；追蹤欄 1/3、1/3、2/3 → 「向咒術士行會的可可布奇報告」 | 畫面確認 `e13-q2-141-kill-credit-tracker-1of3-1of3-2of3.png`、`e13-q2-141-kills-done-tracker-report-to-kokobuchi.png` |
| 交付與獎勵 | e13-q3（TESTAID `questop complete 65881 1001708`） | 718 清除、419、835 ×2、488 ×2、820；聊天欄「獲得了「葡萄乾」×5。」「獲得了「楓木方盾」。」，追蹤欄消失；存檔 `completed [65881]`、`rewardedQuestIds [65881]`、背包有 4728 ×5 | 畫面確認 `e13-q3-testaid-turnin-65881-reward-chat-npc-duplicates-offset1.5.png`、`e13-q3-reward-chat-crop.png`；MEASURED 存檔 |

- **Talk 沒有實機**：用戶端放置的 NPC 被點擊時是否送 766、事件 id 是否對到我們的處理，需要擁有者點一次（清單 N 段）。本輪所有任務步驟都由伺服器端測試輔助推進，**沒有一次是玩家對話驅動**；`event_flow` 記「quest-result ctx matches no open session」是測試輔助的預期結果。
- **G8（新，INFERRED）**：交付時沒有送任務經驗封包，用戶端沒有經驗值訊息；存檔的 THM 等級 6／經驗 60 來自擊殺。
- 商店、以太之光、傳送都沒有做（依指示）。

## 4. 回歸：`-Roam` 與 E10-S152

### 4a. `-Roam`（擁有者存檔副本、140、220 s、無測試輔助）

| run | 版本 | 取消 | ACS 700 | 拒絕 | 最長連續 | 最長 GCD 停頓 | GCD | MoveTo | > 2.0 s 停頓 |
|---|---|---|---|---|---|---|---|---|---|
| e13-r1-1796592948 | 合併後 | 0 | 0 | 0 | 174.4 s | 2.67 s | 64 | 4 | 2 |
| e13-r2-1796593295 | ＋交戰立即重試 | 0 | 0 | 0 | 178.1 s | 2.50 s | 66 | 6 | 1 |

- **擊殺後空檔的機制（MEASURED，e13-r1 停頓 1，`work/e13/stalls-e13-r1.txt`）**：同一個 tick 5459 裡，擊殺、交戰嘗試（`ENGAGE … accepted`）、接著 `Approach` 把一隻 22 m 外、滿血、打不到的交戰怪 `disengage-unreachable`。這一 tick 的交戰已經用掉，玩家不在戰鬥中時交戰週期是 2 s，所以下一次交戰在 tick 5579（+2.0 s）。E12 f2 的 4.0 s 是這種情況連續兩次，這一點是 **INFERRED**（本輪只量到一次 2.0 s，沒有重現 4.0 s）。
- **修正**（implementation_choice，`Program.cs`）：`disengage-unreachable` 之後下一個 tick 立即重試交戰；自動交戰的選擇也排除 `roamSkip` 裡剛被放棄的怪。r2：每次 drop 之後下一 tick（+1）就再交戰（5371→5372、6483→6484、7624→7625、12152→12153），r2 唯一 > 2 s 的停頓是 2.50 s（三隻打不到的怪被放棄、30 m 內沒有怪，漫遊 1.5 s 才接戰）。
- 兩次都達到 ≥ 120 s、≤ 3.6 s、0 取消、0 拒絕，**都有走路**。r1 是修正前（停頓 2.67 s），r2 是修正後；仍只是 2 次 run，不能說穩定。
- 畫面確認 `evidence/original-client/e13-r1-roam-owner-save-copy-lv8-castbar-fire-loot-chat.png`（咒術士 8 級、火焰詠唱條、聊天欄「栗鼠肉」「柔軟的粗皮」與經驗值）。
- 同一隻打不到的怪（m140.3926372）在 r2 的 180 s 略過期間內仍被放棄 4 次：`EngageChoice` 排除 `roamSkip` 只管我們自己的選擇，沒有選到時規則端的「最近怪」後備仍可能選它，或它自己仇恨上來（INFERRED）。排除 `roamSkip` 是 code only，效果沒有單獨驗證；停頓的改善來自「下一 tick 重試」。

### 4b. E10-S152 隊伍情境（152、Lv44 測試等級、`OF_FIELD_NONCE=e8seed2`、`--roam`、20 s 招募 WAR／WHM／BRD、300 s）

| run | 取消 | ACS 700 | 拒絕 | 最長連續 | 最長 GCD 停頓 | GCD／oGCD | 同伴行動 | 死亡 | move-stuck |
|---|---|---|---|---|---|---|---|---|---|
| e11-c5-1796579799（E11 最終） | 0 | 0 | 0 | 93.1 s | 5.33 s | — | — | — | 0 |
| **e13-s152-1796593556** | 0 | 0 | 0 | **97.4 s（未達 120 s）** | **6.23 s（未達 3.6 s）** | 62／5 | 璃奈 WAR 151、蘇恩 WHM 65、梅爾 BRD 168 | 0 | 1 |

- 唯一 > 3.6 s 的停頓（`work/e13/stalls-e13-s152.txt`）：同伴在玩家詠唱後擊殺最後一隻，30 m 內已經沒有怪，漫遊走 44 m 到下一群，8.0 s 後 chain-pull 才接戰。原因是**走路距離**，不是計時器。152 這片在 100 s 左右被打空（E10 已記錄），8 段戰鬥（97.4、9.9、3.4、38.6、31.4、3.8、9.2、5.4 s）也是同一原因。一次 run 裡沒有看到 E13 交戰修正造成的退步（0 拒絕、0 取消），但兩項門檻都沒達到，不算驗證通過。
- 畫面確認 `evidence/original-client/e13-s152-party-war-whm-brd-lv44-loot-chat-maulbolg-tendril.png`（輕型隊伍 4 人、44 級、聊天欄經驗值與毛爾波爾掉落行）。
- 測試等級 `--test-career-level 44` 是 E10 起固定情境的一部分（紀錄 `TEST LEVEL`），accept_run 的「test aids」計數只算交戰中的輔助，為 0。

## 5. 改動

| 檔案 | 內容 |
|---|---|
| `src/Reimagined.OriginalFront/Program.cs` | 兩線合併；`Defeated()`（掉落與任務擊殺都讀 `RecentKills`）；`OF_TEST_TERRITORY`／`OF_TEST_TOWN_POS`（測試輔助，會 Say 一行 TEST AID）；`disengage-unreachable` 後下一 tick 重試交戰、自動交戰排除 `roamSkip` |
| `src/Reimagined.Runs/*`、`InventoryHost.cs`、`QuestHost.cs` 等 | 兩線新增檔（第 1 節） |
| `work/original-client-run/inventory_flow.py` | `reply_to_server_change`（伺服器主動換裝：835＋420＋521，沒有 836） |
| `work/original-client-run/bridge_front.py` | `invtest`、`questop`、`questgrant` 測試輔助；ENpc NpcSpawn 預設關（`OF_NPC_SPAWN=1` 開） |
| `work/original-client-run/zone_c.py` | 兩線合併；`--howto-seen` |
| `work/original-client-run/event_flow.py` | `OF_NPC_TEST_OFFSET`（U2 測試輔助） |
| `work/original-client-run/run_e3.ps1` | 前端提早結束時也停止規則端 |
| `Play-Original.ps1` | 加上 `--howto-seen 1`（擁有者預設改變：「?」導覽圖示不再出現；位置 INFERRED，最後一次實機之後才改，Play-Original 本身未實機） |
| `work/original-client-run/test_e13_aids.py`（新）、`test_event_hooks.py` | 9 項；hooks 測試設 `OF_NPC_SPAWN=1` |
| `tests/Reimagined.Quests.Checks/Program.cs` | 不再依賴 `work/lane-events` |
| `work/e13/` | `run-suites.sh`、`inject_thm.py`、`drive.py`、`display_on.py`、`live.ps1`、`merge_zone_items.py`、`premerge/`、`accept-*.json`、`stalls-*.txt`、`suites*/` |

## 6. 工程檢查

- .NET（`sh work/e13/run-suites.sh work/e13/suites-final all`，最後一次程式修改之後；`work/e13/suites-final/logs/`）：Combat.Checks 115/115、Runs.Checks 37/37、Domain.Checks 19/19、JobEngine.Checks 55/55、JobQuests.Checks 23/23、**Items.Checks 53/53、Quests.Checks 19/19**；JobSim golden 736 情境與 `work/engine_jobs/golden.txt` 逐位元組相同；rotation 12、roles 26、starters 27 情境 0 失敗；OriginalFront 自檢 41/41。
- **Server.Checks（`FFXIV_SERVER_CHECKS_SKIP_WALK=1`）：89 通過、1 失敗、1 略過——未通過。** 失敗的是 HTTP 整合檢查 `integration_failure`（`tests/Reimagined.Server.Checks/Program.cs:543`：重啟後開新 run，55 s 內等不到 intermission）。單獨重跑一次仍失敗（`run-Server-rerun.log`）。同一時段用**事件線合併前**的建置（`work/e13/suites-items/bin`，物品線合併後）重跑：91/0 通過（`work/e13/suites-items/logs/run-Server-recheck.log`）。所以這是事件線合併後才出現的（MEASURED 2：0 vs 0：2）。事件線對 Runs 只加了 `ClientQuests.cs`、`RunService.Quests.cs`、`ShopCatalog.cs` 和 `Career.ClientQuests` 屬性，Server 本身不呼叫它們；伺服器紀錄裡通過與失敗的 run 都有 30–56 s 的單一 tick（`state/server-checks/<guid>/server.log` 的 Slow tick），55 s 期限本來就很緊。**原因未查明**（INFERRED：時間邊緣＋合併後稍慢，未隔離）。這一項沒有修。
- Python：test_bridge 56/56、test_charamake 48/48、test_e13_aids 9/9（新）、test_e3 75/75、test_event_flow 33/33、test_event_hooks 18/18、test_event_packets 91/91、test_gauge_packets 25/25、test_inventory_flow 49/49、test_inventory_hooks 13/13、test_inventory_packets 72/72、test_level_packets 68/68、test_lobby_b 68/68、test_travel_packets OK、test_zone_c 47/47。
- `Play-Original.ps1`、`run_e3.ps1`、`work/e13/live.ps1` PowerShell 語法剖析 0 錯誤。
- 套件副作用：`evidence/jobs/rotation-golden-{thm-blm,roles,starters}.txt` 與 `evidence/server-checks-v31.json` 被重寫（同 E12）。

以上是工程檢查，不是用戶端或真人試玩證據。

## 7. E13 擁有者清單（取代物品線 8 步與事件線清單；按順序做一次即可）

> **已由 E15 第 8 節的擁有者清單取代**；以下保留為歷史紀錄。

開始前：用 `Play-Original.cmd`（或 `.\Play-Original.ps1`）照常進場。伺服器預設**不送** NPC 生成（避免重複 NPC）；若要比對，加環境變數 `OF_NPC_SPAWN=1`。每步截圖，最後交回 `work\original-client-run\logs\play-<時間>-front.log` 與 `-rules.log`。

物品（I1–I11）
1. 進場後按 C 開角色視窗、再開兵裝庫與背包，截圖：裝備、物品等級、背包物品是否顯示，有沒有錯誤訊息。
2. 在兵裝庫雙擊一件身體裝備穿上，再雙擊已穿的那件脫下，各等 5 秒：格子是否留著「…」、角色外觀是否改變。
3. 背包裡把一件物品拖到空格，再拖到有物品的格子；Shift＋拖曳拆一疊，再合回去。
4. 丟棄一件物品（右鍵 → 捨棄 → 確認）：物品是否消失，聊天欄是否只出現一行「捨棄了」。
5. （本輪沒有）強制拒絕旗標還不存在，這一步略過；改為把一件身體裝備拖到手部裝備格，記下是否被擋、有沒有留下「…」。
6. 從背包使用一瓶藥，再從快捷列使用一次。
7. 在野外打一隻有掉落的怪（例如 星點栗鼠）：聊天欄掉落行與背包數量是否增加。
8. 存一組套裝（Gear Set）再切換過去。

NPC／任務／商店
9. 在烏爾達哈咒術士行會：Tab 或點選 雅雅凱，看能否選中、名字是否顯示；按「對話」，記下是否出現對話或接任務視窗（伺服器紀錄應有 C→S 766）。這一步做兩次：第一次照預設；第二次先在 PowerShell 執行 `$env:OF_NPC_SPAWN='1'; .\Play-Original.ps1`（會出現重疊的伺服器 NPC），兩次都記下結果。前端對 766 的解析：目標類型 1 時用 ENpcBase id 對 `data/original-client/npcs/130.json`，類型 0 時對伺服器生成的 actor（code only；用戶端對自己放置的 NPC 送哪一種，是 REFERENCE，未實機）。
10. 若出現任務視窗，接下「瀕臨深淵的咒術士」：任務追蹤欄應顯示「和可可比格對話」，日誌（J）裡應有這個任務。對話結束後確認角色能移動。
11. 和 可可比格 對話，追蹤欄應換成三個擊殺計數；到野外打 星點栗鼠、大黃蜂、猛烈鼩鼱 各 3 隻，看計數是否增加。
12. 回去找 可可布奇 交付：聊天欄應有「葡萄乾」×5 與「楓木方盾」，追蹤欄消失；記下是否有任務經驗值訊息（目前預期沒有，G8）。
13. 點選以太之光（不要傳送），記下能否選中、按互動時有沒有反應。
14. 找一個雜貨商 NPC 對話，打開商店視窗後買 1 件最便宜的物品：記下是否成功、金幣與背包是否變化。
15. 登出再登入：任務狀態、裝備、背包、金幣是否保留。

## 8. E13 實機紀錄一覽（`work/original-client-run/logs/<run>-*`）

| run | 內容 | 測試輔助 |
|---|---|---|
| e13-i1-1796590316／1796590371 | 第一次：畫面全黑（螢幕省電）；第二次對外 OCSP 連線被看門狗結束 | INV_TEST_KIT |
| e13-i1b-1796590621 | 新 Lalafell THM 登入裝備 | INV_TEST_KIT |
| e13-i2-1796590764、i2b-1796590962／1796591020 | grant、gil、invtest；重登 | 是 |
| e13-i3-1796591162 | 伺服器端換裝序列、拒絕 | 是 |
| e13-l1-1796591318、l2-1796591505、l3-1796591700 | 擁有者存檔副本漫遊、掉落（l2 錯誤、l3 修正後） | 否 |
| e13-n1-1796592186 | U1（不送 NpcSpawn） | TOWN_POS |
| e13-n2-1796592296 | NpcSpawn 60、接任與對話步驟 | 是 |
| e13-q2-1796592465 | G7、141 擊殺計數 | TEST_TERRITORY |
| e13-q3-1796592670 | U2 偏移、交付與獎勵 | 是 |
| e13-r1-1796592948、r2-1796593295 | `-Roam` 回歸（修正前／後） | 否 |
| e13-s152-1796593556 | E10-S152 隊伍 | 否（固定情境的測試等級） |

每次結束 `listeners left: 0`；除了 e13-i1 第一次的 OCSP（已結束），只連 127.0.0.1。

## 9. E13 待辦（依優先順序）

1. **Server.Checks `integration_failure`**：事件線合併後重啟整合檢查等不到 intermission（第 6 節）；先查這個。
2. **玩家點擊 NPC 的 Talk**：766 → EventStart／EventPlay → 177 的整段沒有實機；擁有者清單 9–12。依實際 766 的目標類型決定是否需要伺服器生成 NPC。
3. **用戶端主動的背包操作**（355）與背包／角色視窗顯示：擁有者清單 1–8。
4. **任務經驗值（G8）**：交付時沒有送經驗封包。
5. **`FieldWorld.Reward` 第二份庫存**：擊殺掉落仍另存到 `Career.Inventory`。
6. **S152 隊伍情境**：97.4 s／6.23 s 未達；150 m 內打空後要走遠路。
7. howto 位元位置是 INFERRED；Play-Original 加了 `--howto-seen 1`，擁有者第一次進場時確認沒有其他教學被跳過造成的問題。
8. 城鎮 LOADWAIT 4–6 s（野外 2.8–4.0 s）。

# E14（2026-12-07）：對外連線、Server.Checks、舊掉落第二份庫存、旅行線合併與實機旅行、背包倒數兩排（Bug A）、以太之晶卡住（Bug B）

證據層級：**畫面確認**（PrintWindow 擷圖，`evidence/original-client/e14-*`）／**MEASURED**（紀錄 `work/original-client-run/logs/<run>-*`、`lobby-b-*-<run>.log`）／**工程檢查**／**INFERRED**／**code only**。檔名有 `TESTAID` 的是控制檔測試輔助（`travel …`）推動的步驟，**不是驗收遊玩**；檔名有 `OWNER` 的推定是擁有者自己在我啟動的遊戲視窗裡操作（INFERRED：e14-t2、e14-t3 期間視窗被放大、出現我沒有送出的 355／766，見第 5–7 節）。狀態都在 `state/original-client-runs/e14-*`（擁有者 `state/original-client` 只被複製）。

## 0. 對外連線（任務 0）

- **原因（MEASURED）**：NVIDIA 在遊戲行程裡載入的 DLL（`_nvngx.dll`、`nvspcap64.dll`、`nvdiagclt64.dll`、`NvTelemetryAPI64.dll`）呼叫 WinVerifyTrust 做憑證撤銷檢查，CryptRetrieveObjectByUrlW 再去 `ocsp.digicert.com`／`crl*.digicert.com`／`ocsp.entrust.net`（`work/e14/netguard-e14-n2-correlation.txt`）。真正發出連線的是 `nvspcap64` 為 INFERRED。
- **處理**：`work/original-client-run/net_guard.py`，在記憶體裡對 WinHttpConnect（非迴路位址回 12007）、WinVerifyTrust（強制只用快取／不查撤銷）、CryptRetrieveObjectByUrlW（強制只用快取）掛 x64 inline hook，經 exe 入口的等待樁安裝；`launch_mem.py` 與 `run_e1.ps1` 預設開（`E14_NET_GUARD`）。自我測試 `work/e14/netguard-selftest.txt` 7/7。看門狗照舊開著。
- **證明**：`work/e14/netguard-table.txt`（`netguard_table.py` 由 `conn-watch.log` 產生，每次啟動一行）——見第 9 節的數字。

## 1. Server.Checks `integration_failure`（任務 1）

- **原因（MEASURED）**：`StoryQuestHost.Tick` 的路線預熱 `RouteReach.Prewarm` 在領地閘門上阻塞，整個 tick 停 30–56 s，重啟後的新 run 在 55 s 內等不到 intermission。事件線合併只是讓預熱多了工作，不是規則錯。
- **修正**：`src/Reimagined.Server/RouteReach.cs` 預熱改用 `Monitor.TryEnter`，閘門被占用或已有待處理時直接略過；`AuthorityHost.cs`／`TickClock.cs` 加上慢 tick 分段紀錄（診斷用）。
- **結果**：Server.Checks 91 通過 0 失敗（`FFXIV_SERVER_CHECKS_SKIP_WALK=1`），沒有慢 tick（工程檢查）。

## 2. 舊 `FieldWorld.Reward` 第二份庫存（任務 2）

- `FieldWorld.LegacyFieldLoot`（預設 true，其他宿主不變）；原版用戶端宿主 `OriginalFront/Program.cs` 設 false，掉落只進用戶端背包。
- MEASURED（per-run 存檔）：擁有者副本 `Career.Inventory` {4758:16, 5291:26}；E13 r2 長到 32／62；E14 z2 停在 16／26，而 clientInventory 容器 0 有 4758×17、5291×29。

## 3. 旅行線合併（任務 3）

- 依 `work/lane-travel/PATCH.md` 手動合併，合併前副本在 `work/e14/premerge/`（`*.before-travel`、`*.before-travel-front`）。.NET：`State.cs`、`ClientTravel.cs`、`RunService.Travel.cs`（優先用宿主所在領地）、`TravelHost.cs`、`tests/Reimagined.Travel.Checks`；資料 `data/original-client/travel/*.json`；Python `travel_flow.py`、`test_travel_flow.py`、`tools/original-client/travel/*`。
- 前端（`bridge_front.py`）：`travel-op`／`travel-result`／`travel-state`／`travel-attuned`；119 CT 202／204／101 與 473 傳送／返回／坐騎在戰鬥路徑之前攔下；CT 201 之後送 ACS 200＋614。
- 規則端（`Program.cs`）：`travel-sync`／`travel-op`／`teleport`；移動類結果（zone-line、teleport-commit、aethernet、return）走 `ArriveTravel`（野外 `FieldWorlds.ArriveByClient`、城鎮存位置）；用戶端 527 若不是野外／城鎮規則認得的出口，改交旅行線（`TravelZoneJump`）；`travel …` 測試輔助。
- 合併時修的錯：JsonObject 的 `ctx = 0` 是 Int32，規則端轉 Int64 失敗（e14-z1），改 `0L`；每次換區 `after_spawn` 都多開一個控制檔輪詢，同一行指令被執行兩次（e14-z2 MEASURED），改為每個連線只開一次（`e3_exp.py`）。

## 4. 實機旅行（任務 4；全部 TESTAID 推動，沒有輸入）

| 步驟 | run | 結果 | 層級／證據 |
|---|---|---|---|
| a 換區 140→141→130→140 | e14-z2 | 出口 2376981→141、2372269→130、2377075→140 都載入；141 出現 錘喙魔鳥（BNpcName 282）、飛蠅雲（201），17 隻；離開時 DeleteActor 29／17；回 140 有 花甲蟲、星點栗鼠；抵達後「拓展開了未知的土地！」 | 畫面確認 `e14-z2-TESTAID-zoneline-140-to-141-*`、`*-141-to-uldah-130-*`、`*-130-to-140-*` |
| U-Z1 | e14-z2、t4 | PrepareZoning `00000000 8d00 0000 0000 01 01 01 08 0000`（warp 1、hide 1、fade 1、flags 8），InitZone flags 0，都被接受 | MEASURED |
| 詠唱中換區 | e14-z2 → t2 | z2：Fire 詠唱 1.3 s 時換區，之後 12 次 579「目前狀態無法使用。」；修正：換區前先送 ACS 700；t2 換區後 6 次請求 0 拒絕（1 次樣本） | MEASURED、畫面確認 `e14-t2-TESTAID-zoneline-midcast-*` |
| b 登錄以太之光 | e14-t1 | ACS 509 ×3（9、17、53） | MEASURED |
| b 金幣不足 | e14-t1 | ACS 203 code 2 → 用戶端自己的「無法發動傳送，所持Gil不足。」 | 畫面確認 `e14-t1-TESTAID-teleport-query-refused-*` |
| b 傳送 | e14-t2 | ACS 203 code 0 → 用戶端試 UseAction(1,5) 失敗「該技能還沒有學會。」→ 15 ms 內 CT 204；**用戶端沒有學會傳送（Action 5）** | 畫面確認 `e14-t2-TESTAID-acs203-ok-client-useaction-teleport-not-learned-ct204.png` |
| b 傳送抵達 | e14-t4 | 收到 CT 204 後由伺服器直接提交（TESTAID）：黑塵驛站（141）、烏爾達哈 乙太之光（130）、地平關（140）都到達 | 畫面確認 `e14-t4-TESTAID-teleport-*` 三張 |
| b 傳送費顯示 | e14-t4 | 規則端扣款 2780→2562→2383，用戶端仍顯示 3,000；改為抵達時送金幣格（835），e14-b2 顯示 2,000 → 1,782 | 畫面確認（錯誤）；修正後畫面確認 `e14-b2-TESTAID-teleport-fee-*` |
| c 坐騎 | e14-t1 | 814 單獨就讓角色騎上陸行鳥（看到鳥頭，用戶端導覽加「專屬陸行鳥的下鳥方法」）；坐騎 151（Regalia）也顯示 | 畫面確認 `e14-t1-TESTAID-mount-*` |
| c 下坐騎 | e14-t1 | AC 930＋ACS 915，坐騎消失 | 畫面確認 `e14-t1-TESTAID-dismount-*` |
| c 同乘 U-P1 | e14-t1 | 招募 WAR／WHM／BRD 後送 AC 89／400（座位 1／2／3），隊伍列表顯示；畫面看不出是否坐上 | 無法判定 |
| c 飛行、潛水 | — | 沒有測 | — |
| d MoveTo 能否跨區 | e14-t3 | TESTAID `travel walkto 476.35 96.5 160.37`（用戶端 MoveTo）→ 用戶端自己送 527（出口 2369965）→ 既有 ZoneJump → 130 娜娜莫門 | 畫面確認 `e14-t3-TESTAID-walkto-*`、MEASURED |

## 5. Bug A：背包／兵裝庫倒數兩排

- **擁有者看到的現象（e14-t2；操作者推定是擁有者，INFERRED；封包與畫面 MEASURED＋畫面確認）**：把穿著的腿部裝備（1000/6）拖到兵裝庫「腿部」第 7 排（3205/31、3205/27）和頭部第 6 排（3203/26）都被規則端以 `slot-out-of-range` 拒絕，裝備仍穿著；拖到 3202/21、3206/15 則成功。畫面 `e14-t2-OWNER-bugA-before-legs-dropped-on-armoury-legs-row7-refused-still-equipped.png`。
- **原因（MEASURED）**：規則端與前端的容量表是 25 格；用戶端在容器初始化 0x8270e0（+0x14 容量，vtable 0x2054098、容器 id 表 0x2053e20）用的是：背包 0–3 各 35、兵裝庫 3200–3209 各 35、主手 3500 50、戒指 3300 50、靈魂水晶 3400 25、裝備 1000 14、水晶 2001 18、貨幣 2000 11。兵裝庫一排 5 格，第 26–35 格就是「倒數兩排」。拒絕時只送得出範圍內那一格的真實內容，所以範圍外那一格會留著用戶端自己畫的「幽靈」，看起來兩邊都有。
- **修正**：`src/Reimagined.Runs/ClientInventory.cs`（`InvContainers.Capacity` 用上面的值）與 `work/original-client-run/inventory_flow.py`（`ARMOURY_SIZE_BY_CONTAINER`）；任何被拒絕的操作都送來源與目的兩格的真實內容（835）加 836 確認。
- **檢查（工程檢查）**：Items.Checks 新增 3 項——容量等於用戶端值；每個裝備格（腰 3204 除外）卸到每個背包與對應兵裝庫的每一格都成功、第 35／50 格拒絕；每一種拒絕（目的地占用、容器不收、來源空、同格）都帶兩格真實內容。test_inventory_flow 新增：對背包 0、3205、3500 每一格的拒絕都是 2×835＋836。
- **實機驗證（修正後）**：見第 7 節 e14-b1；卸到最後兩排、移到最後兩排、重登後沒有重複，需要點擊。

## 6. Bug B：點以太之晶沒有反應、角色不能動

- **擁有者的紀錄**：`logs/play-1796526565-*`（12-06 03:11）早於物品線與事件線，裡面沒有 766 也沒有 355，所以那次的現象沒有紀錄可查（MEASURED）。那時前端根本不回應 766 → 用戶端一直等 EventStart，角色鎖住（INFERRED，與現象一致）。
- **E14 期間的操作（e14-t3；操作者推定是擁有者，INFERRED；封包與畫面 MEASURED＋畫面確認）**：有人在我啟動的視窗裡點了城內以太之晶「咒術士行會前」：766 `{目標 0x1003f9ac0, handler 0x50022（Aetheryte 34）}` ×6；伺服器回 EventStart、ACS 509（登錄 34）、EventPlay 場景 0（flags 0x2000、參數 [0]），用戶端打開「都市傳送網」視窗（`e14-t3-OWNER-bugB-before-aethernet-shard-34-menu-opened-scene0.png`）。710 回傳值 `[4, 0]`、`[]`（關閉）、`[4, 9]`（乙太之光廣場）；伺服器每次都只回 EventFinish，不傳送。第一次互動之後的 55 s 用戶端**沒有送任何位置更新**，鏡頭在轉、角色站在原地（`e14-t3-OWNER-bugB-before-after-aethernet-choice-no-warp-standing-at-shard.png`）——與「卡住不能動」一致。**但**第一次回傳是 `[4, 0]`、之後還有 `[]`（關閉），這兩種回傳之後同樣沒有位置更新；「選了目的地後用戶端在等傳送」（Kawari `AethernetShard.lua` 註解）只能解釋 `[4, 9]`，解釋不了前兩次。也可能只是操作者沒有試著走動。**「關閉或取消以太之光選單之後能不能動」仍未查明**（第 10 節第 1 項）。
- **改動（工程檢查通過；點擊路徑未實機，相關的伺服器端部分見第 7 節 e14-b2）**：
  - `event_flow.py`：以太之光選單回傳 `[4, 目的地]` → 先送 EventFinish，再交旅行線 `travel-op aethernet {from, to}`（規則端 `RunService.Aethernet`：同一傳送網、雙方已登錄、有抵達點 → 換區訊息）；`[1]` → 設定返回點（`set-home`）；其他值照舊結束。
  - **安全網**：用戶端發起的其他事件開始（994／434／364／506／280／953／246，opcode 為 INFERRED）一律回 EventStart＋EventFinish 並記 `unhandled-event handler …`；沒有事件流程的領地（沒有 `npcs/<t>.json`、`OF_EVENTS=0` 或 quest-sync 還沒回）收到 766 也一樣；等待規則端超過 5 s 的事件以 result 0 結束。沒有開啟中事件的 710 照舊忽略（已結束的事件不再送第二次 Finish）。
  - 測試：test_event_flow 新增 5 項（38/38）、test_travel_front 新增 2 項（15/15）。

## 7. 修正後的實機與回歸（任務 5）

| run | 內容 | 結果 | 層級／證據 |
|---|---|---|---|
| e14-b1-1796604516 | 130、t3 存檔副本，900 s；TESTAID `travel walkto` 走向以太之晶 34；嘗試輸入 | walkto 停在 X7.9 Y11.1（沒到以太之晶）。輸入：標題列雙擊放大成功；在遊戲畫面裡點 米米秀 兩次（沒有先移動滑鼠、點完立刻再點），沒有產生 ClientTrigger（沒有選中）；第三次點擊時 walkto 已讓鏡頭轉開，NPC 不在那裡。F1 **沒有送出**（工具在 0/1 次時以「user interrupt」中止）。整段沒有 766／355／710。不能據此說「輸入進不了遊戲」，只能說兩次點擊沒有選中 | MEASURED（紀錄） |
| **e14-b2-1796606245** | 130、t3 存檔副本，420 s，無輸入（只有標題列雙擊一次，被前景的 LINE 視窗擋下而失敗） | ① TESTAID `travel evpair`：送出安全網用的同一對 EventStart＋EventFinish（handler 0x50022、目標＝玩家）；接著 walkto，用戶端送出 37 次位置更新並走到目的地 → **只有開始＋結束的事件不會鎖住角色**（MEASURED）。② TESTAID `travel aethernet 34 9`：規則端接受，同領地換區，抵達乙太之光廣場；`aethernet 9 34` 回到 咒術士行會前 的以太之晶（**同領地的 `ArriveTravel` 第一次實機**）。③ `aethernet 34 35`：規則端拒絕 `not-attuned`（35 未登錄；131 是否可抵達沒有測到）。④ TESTAID 傳送到 黑塵驛站：金幣顯示 2,000 → **1,782**（傳送費 218，修正生效） | 畫面確認 `e14-b2-TESTAID-evpair-*`、`e14-b2-TESTAID-aethernet-34-to-9-*`、`*-9-to-34-*`、`e14-b2-TESTAID-teleport-fee-gil-display-*`（兩張） |
| e14-r1-1796605440 | `-Roam`，擁有者存檔副本，140，220 s，無測試輔助 | 取消 0、ACS 700 0、拒絕 0、最長連續 **183.0 s**、最長 GCD 停頓 **0.53 s**、GCD 70、MoveTo 6、卡住 0 | MEASURED `work/e14/accept-e14-r1.json`；畫面確認 `e14-r1-roam-owner-save-copy-140-fire-cast-loot-chat-levelup.png` |
| e14-s152-1796605686 | E10-S152（152、Lv44 測試等級、`OF_FIELD_NONCE=e8seed2`、`--roam`、20 s 招募），300 s | 取消 0、ACS 700 0、拒絕 0；最長連續 **95.7 s（未達 120）**、最長 GCD 停頓 **8.63 s（未達 3.6，比 E13 的 6.23 s 差）**；WAR 134／WHM 75／BRD 177、死亡 0、卡住 0。8.63 s 停頓（`work/e14/stalls-e14-s152.txt` 停頓 2）：同伴殺掉最後兩隻毛爾波爾，30 m 內沒有怪，漫遊走向 47.4 m 外的目標 3.5 s 後 chain-pull 才接戰——與 E13 同一機制（走路距離），MEASURED；其餘兩次 4.77／5.04 s 也是擊殺後走 44–47 m | MEASURED `work/e14/accept-e14-s152.json`；畫面確認 `e14-s152-party-war-whm-brd-lv44-regression.png` |

- 安全網在一般遊玩沒有觸發：e14-b1、r1、s152 的紀錄裡 `unhandled-event` 0 次，r1／s152 也沒有任何 766／994／434／364／506／280／953／246（MEASURED）。
- **使用輸入的步驟**：只有 e14-b1（標題列雙擊、遊戲畫面內點兩次、一次被中止的 F1）與 e14-b2（一次被擋下的標題列雙擊）。輸入工具還有多次在「等待」與批次動作時被「user interrupt」中止（b1 等待 4 次、批次 2 次、按鍵 1 次），b2 時 LINE 視窗在前景。我沒有再嘗試，Bug A／B 的點擊驗證留給擁有者清單。
- e14-t2／t3 裡的 355／766 推定是擁有者的操作（INFERRED：我沒有送任何輸入、視窗被放大到 3876×2052、封包像人在操作）；檔名中的 `OWNER` 是同一個推定。

## 8. E14 擁有者清單（接在 E13 第 7 節之後；每步截圖，交回 `play-<時間>-front.log` 與 `-rules.log`）

> **已由 E15 第 8 節的擁有者清單取代**；以下保留為歷史紀錄。

旅行／坐騎／以太之光
16. 在烏爾達哈點城內以太之晶「咒術士行會前」，打開「都市傳送網」後選「乙太之光廣場」：應該先關閉視窗、讀取畫面、出現在乙太之光廣場；到了以後按 W 走幾步，確認角色能動。紀錄應有 `aethernet 34 -> 9 requested` 與 `TRAVEL result aethernet accepted=True`。
17. 再點一次城內以太之晶，這次按「取消」或關閉視窗：確認角色能動。
18. 點大以太之光（乙太之光廣場那顆），看選單內容；選「設為返回點」（如果有），記下聊天欄訊息；再確認角色能動。
19. 隨便點一個沒有任務、沒有商店的 NPC（例如 米米秀）按對話：不管有沒有對話框，結束後角色都要能動。紀錄若有 `unhandled-event handler …`，把那一行連同 handler 一起交回。
20. 對一個 NPC 做表情（例如 /bow）與 /say 一句話：角色都要能動（伺服器對這類事件只回開始＋結束）。
21. 打開地圖的傳送清單選一個已登錄的以太之光：**目前預期會出現「該技能還沒有學會。」**（傳送技能沒有解鎖，E14 缺口）；記下是否如此、角色能否動。
22. 野外（中薩納蘭 141 或西薩納蘭 140）從坐騎選單叫出陸行鳥：記下是否騎上、能否移動、下坐騎（再按一次或 X）是否正常。若有招募隊友，記下他們是否一起坐上或跟著跑。
23. 走過一條區域邊界（例如烏爾達哈 娜娜莫門 → 中薩納蘭）：讀取是否完成、怪物是否出現、回到原區是否正常。

背包（Bug A）
24. 按 C 開角色視窗與兵裝庫「腿部」：把穿著的腿部裝備拖到兵裝庫**最後一排**（第 7 排）的空格：裝備應卸下並出現在那一格。
25. 再把它從那一格拖到同一頁**倒數第二排**的另一空格：只應該剩一件，舊格子變空。
26. 背包（I）也做一次：把一件物品拖到第 7 排、再拖到第 6 排。
27. 登出再登入：兵裝庫與背包裡同一件物品只出現一次，位置是最後放的格子。

## 9. 工程檢查（`sh work/e14/run-suites.sh work/e14/suites-final all`，最後一次 .NET 修改之後；`work/e14/suites-final/logs/`）

- .NET：Combat 115/115、**Runs 37/37**（E14 中途一次 36/1 是 `PersistenceChecks.CrashKills` 在三個實機 run 同時進行時失敗，閒置時重跑通過，INFERRED 為負載下的時序問題）、Domain 19/19、JobEngine 55/55、JobQuests 結束碼 0、**Server 91 通過 0 失敗 1 略過**（`SKIP_WALK=1`）、**Items 56/56**（+3）、Quests 19/19、**Travel 24/24**；golden 736 情境與 `work/engine_jobs/golden.txt` 逐位元組相同；rotation 12、roles 26、starters 27 情境 0 失敗；OriginalFront 自檢 41/41。
- Python（venv）：17 個測試全部結束碼 0——含 test_event_flow 38/38（+5）、test_inventory_flow 51/51（+2）、test_travel_front 15/15（新）、test_bridge 56/56、test_inventory_hooks 13/13、test_inventory_packets 72/72、test_travel_flow／test_travel_packets OK；`check_travel_data` 20/20。`bridge_front.py` 在 e14-b2 之前又加了 `travel aethernet`／`travel evpair` 兩個測試輔助（實機用過，見第 7 節）。
- 對外連線：`work/e14/netguard-table.txt`，E14 共 12 次啟動，非迴路連線或看門狗結束 **0** 次；每次 WinHttpConnect 0、CryptRetrieveObjectByUrlW 0。
- 怪物名稱：生成來源沒有改，`check_enemy_names.py`（E14 早先跑過）1902 名稱 0 問題。
- 套件副作用：`evidence/jobs/rotation-golden-*.txt`、`evidence/server-checks-v31.json` 被重寫（同 E12、E13）。

以上是工程檢查，不是用戶端或真人試玩證據。

## 10. 待辦與缺口（依優先順序）

1. **關閉／取消以太之光選單之後能不能動**：e14-t3 的 `[4, 0]`、`[]` 之後也沒有位置更新；本輪只證明「單純開始＋結束」不會鎖住（e14-b2）。需要擁有者清單 16–17，若仍卡住再查 EventPlay 選單場景後的結束條件（EventFinish result、場景旗標 0x2000）。
2. **Bug A／B 的點擊驗證**：修正後的卸裝到最後兩排、移動、重登、點以太之晶、點一般 NPC 都沒有實機（清單 16–27）。輸入工具在本機這兩次沒能完成這些步驟。
3. **選單後被拒絕的都市傳送**（例如目的地未登錄）：事件已先結束，用戶端收不到任何東西，可能就是卡住的狀態（INFERRED）。需要一個拒絕時的回應（例如 LogMessage 或重新播放選單）。
4. **傳送技能沒有學會**：用戶端自己的傳送（地圖、傳送視窗）一定失敗；要找出 PlayerSetup 的解鎖位元或對應任務完成（Action 5／6）。目前只能靠 TESTAID 伺服器提交。
5. **U-P1 同乘座位**：畫面看不出隊友是否坐上；飛行、潛水沒有測。
6. **S152 隊伍情境**：95.7 s／8.63 s 未達；停頓全部是擊殺後走 44–47 m 到下一群。
7. 安全網的其他事件開始 opcode（994／434／364／506／280／953／246）是 INFERRED，一般遊玩沒有出現；看到 `unhandled-event` 時再接真正的處理。
8. 都市傳送到 131（35、36）沒有測；131 是否由本宿主服務未確認。

## 11. 改動的檔案

| 檔案 | 內容 |
|---|---|
| `work/original-client-run/net_guard.py`、`net_guard_read.py`（新）、`launch_mem.py`、`run_e1.ps1` | 任務 0 |
| `src/Reimagined.Server/RouteReach.cs`、`AuthorityHost.cs`、`TickClock.cs` | 任務 1 |
| `src/Reimagined.Server/FieldWorld.cs`、`src/Reimagined.OriginalFront/Program.cs` | 任務 2（`LegacyFieldLoot`） |
| 旅行線各檔（第 3 節）、`Program.cs`（旅行、`TravelZoneJump`、`ctx = 0L`、傳送費金幣格） | 任務 3、4 |
| `work/original-client-run/bridge_front.py` | 旅行前端、詠唱中換區先送 ACS 700、事件安全網、`travel aethernet`／`evpair` 測試輔助 |
| `work/original-client-run/e3_exp.py` | 每個連線只開一次腳本／控制檔輪詢 |
| `work/original-client-run/event_flow.py`、`event_packets.py` | 以太之光選單回傳、`Step.travel`、`unhandled_start_step`、`expire`、`CLIENT_START_KINDS` |
| `src/Reimagined.Runs/ClientInventory.cs`、`work/original-client-run/inventory_flow.py` | Bug A 容量 |
| `tests/Reimagined.Items.Checks/Program.cs`、`test_inventory_flow.py`、`test_event_flow.py`、`test_travel_front.py`（新） | 檢查 |
| `work/e14/` | `run-suites.sh`、`netguard_*.py`、`netguard-table.txt`、`premerge/`（合併前與 E14 修改前副本）、`accept-e14-*.json`、`stalls-e14-s152.txt`、`suites*/` |

# E15（2026-12-07）：不會卡住的保證、傳送與返回解鎖、職業線合併（近戰站位、per-job 外觀）、S152 預拉、劇情線資料合併

證據層級：**畫面確認**（PrintWindow 擷圖，`evidence/original-client/e15-*`）／**MEASURED**（`work/original-client-run/logs/<run>-*`、`lobby-b-*-<run>.log`，`move_probe.py` 唯讀記憶體紀錄）／**工程檢查**／**INFERRED**／**code only**。檔名或指令有 `travel …`／`acs …` 的是控制檔測試輔助（TESTAID），**不是驗收遊玩**。每次 run 的狀態在 `state/original-client-runs/e15-*`（擁有者 `state/original-client` 只被複製）。靜態分析來源：`work/lane-e15-re/FINDINGS.txt`（Conditions 792、解鎖位元、EventFinish 旗標）。

## 0. 本輪的環境問題（MEASURED）

- e15-a1／a2／a3 的擷圖全黑（螢幕已在省電關閉；`display_on.py` 只能讓「開著的」螢幕不關）。所以 a1–a3 的證據是紀錄與記憶體探針，不是畫面。
- 為了取得畫面，我在 02:34:58 用 `work/e15/wake_display.py nudge` 送了**一次零位移滑鼠移動（合成輸入，全桌面，不在遊戲視窗內）**加 SC_MONITORPOWER 廣播。系統紀錄 Kernel-Power 566（原因 InputHid）證實螢幕被喚醒。之後連續四次啟動（e15-a4 兩次、e15-a4c、e15-p1）用戶端都停在 74 MB，彈出「DirectX 出現異常錯誤。(10000000)」對話框（MEASURED：列舉 pid 的視窗，`#32770` 對話框靜態文字），沒有連到大廳。顯示卡狀態 OK、FFXIV.cfg 未改；`Screen.AllScreens` 只剩虛擬顯示器 `WinDisc 1280×720`（MEASURED，03:0x 與交回前各讀一次）。**原因 INFERRED：喚醒後的顯示輸出（LG TV）狀態讓 D3D11 建立裝置失敗。**我沒有再送任何輸入，也沒有按那個對話框（run 結束時由 run_e3 結束我啟動的遊戲）。

## 1. 不會卡住的保證（任務 1）

機制（lane-e15-re 靜態分析，`work/lane-e15-re/FINDINGS.txt`）：用戶端自己送 Talk（766）時在本機設 condition 32「OccupiedInQuestEvent」（0xb7183a）；EventFinish（0xb6ba40）只有在 EventStart 旗標位元組 +0xd 的 bit 1 有設時才清掉它；許可表 98（走路）、99（轉向）都擋 32。伺服器的 Conditions 封包 792（16 B，LSB 起算）會**整個覆寫** 72 個伺服器控制的條件，bit 7 = 32、bit 1 = 戰鬥中、bit 2 = 詠唱中、bit 20 = 換區中 45。

改動（`bridge_front.py`，implementation_choice）：
- `_conditions_release`：送一個 792，byte0 只保留戰鬥中（有仇恨）與詠唱中（用戶端詠唱未結束），其餘清掉。換區中、未進場、或 `OF_EVENT_COND_RELEASE=0` 時不送（792 會蓋掉換區條件 45）。
- 觸發點：①每次送出 EventFinish 且沒有其他事件仍開著（重複 Talk 時不提早釋放）；②都市傳送、傳送提交、返回被規則拒絕（先送 ACS 203 拒絕碼，碼 2／4／5／6，其他用 4）；③新的 `travel-failed`（規則端 `ArriveTravel` 失敗時 `Program.cs` 發出）：傳送／返回先送 ACS 700 取消詠唱，再 ACS 203 碼 4，再 792（**code only**：這條路徑在 e15-a1–a3 跑的舊 DLL 裡不存在，從未在實機執行；e15-a2 的到達被拒時用戶端沒有收到任何東西）。
- CT 202（地圖傳送詢問）在旅行線開著時一律交給旅行線（舊的「交給事件流程」分支移除）。
- 測試輔助：`travel cond <byte0>`、`travel evmenu [h] [target]`、`travel evfinish`、`travel evscene <handler> <scene> [flags] [target]`。

實機（e15-a3，130，`state/original-client-runs/e15-a3` 取自 e14-b1，全部 TESTAID，**沒有任何輸入**，`work/original-client-run/logs/e15-a3-move-probe.txt`）：
- **MEASURED**：`travel cond 0x80` 後探針讀到 `cond [1, 32]`、`deny_walk98 [32]`、`deny_turn99 [32]`；`travel cond 0x00` 後 `cond [1]`、兩張許可表都空。也就是 792 能設、也能清 condition 32——釋放路徑對的是正確的位元。
- **MEASURED，但削弱舊方法**：condition 32 設著時 `travel walkto`（用戶端 MoveTo，ACS 0x751）照樣走了 11 次位置更新。用戶端 MoveTo 不看許可表 98，所以「walkto 後有沒有移動」**不能**證明釋放；改以探針的 cond／deny 清單為準。
- **MEASURED**：`travel evmenu 0x50022 0x1003f9ac0`（以太之晶目標）後沒有 710、探針也沒有任何條件變化（只有這一次、沒有畫面，不推廣成「伺服器開始的事件都不會設 32」）。所以 evmenu／evfinish **沒有**走到「玩家點以太之晶後關閉／取消選單」那條路。
- **MEASURED**：被拒絕的都市傳送（34→35，not-attuned）送出 ACS 203 碼 4 與 792，之後 walkto 17 次位置更新，探針沒有 32。
- **INFERRED（待擁有者點擊）**：玩家自己 Talk 以太之晶／NPC 後，選單關閉或取消時的 EventFinish＋792 會清掉用戶端設的 32。需要擁有者清單第 3–5 步。

## 2. 傳送與返回解鎖（任務 2）

- 解鎖（lane-e15-re Q3，MEASURED 靜態）：Action 5 傳送 = UnlockLink 4，Action 6 返回 = UnlockLink 1；PlayerSetup 0x363 起 92 B 位元組陣列 → UIState+0x19e2c；`GetActionStatus` 0x8a0f20 檢查，未設時 LogMessage 573「該技能還沒有學會。」執行中可用 ACS 41 {link, 1} 補設。
- 改動：`zone_c.py` PlayerSetup 依 `--unlock-links`（預設 `1,4`）設位元；`test_e15.py` 檢查 0x363 = 0x12。
- **MEASURED（e15-a1、a2、a3）**：伺服器回 ACS 203 OK（碼 0、以太之光 53）後 0.1 s，用戶端**自己**送出 473 type 1 id 5（傳送），沒有「該技能還沒有學會。」、沒有 CT 204。e15-a3：5.0 s 後 teleport-commit 被接受（費用 218），PrepareZoning＋InitZone，到達 141（-16.15, -1.88, -163.14）；探針在詠唱期間讀到 cond 27（詠唱）與 `am+24 = 5`（動作 5），持續 5.0 s，接著換區條件 45／51。
- **MEASURED（e15-a3）**：`travel sethome 9`＋`acs 507 9` 之後，`acs 0x750 1 6 0x10000001`（原生佇列）讓用戶端送出自己的 473 type 1 id 6（返回）；探針 cond 27＋`am+24 = 6` 5.0 s；規則接受，回到 130（-144.31, -3.16, -163.06）。
- **畫面：沒有。**e15-a3 的 175 張擷圖都是黑的（第 0 節），e15-a4 的用戶端起不來。**傳送詠唱條的畫面證據仍缺。**
- 缺口：①到達被拒（例如存檔有進行中的原野 run，`field-unavailable 請先結束目前的戰鬥。`，e15-a2）時費用已扣（1782→1564），沒有退費；現在會送 ACS 700＋ACS 203＋792 釋放用戶端，但費用照扣。②玩家移動打斷用戶端傳送詠唱時，伺服器 5 s 提交計時沒有取消（沒有勾到用戶端的取消封包，code 未做）。

## 3. 職業線（lane-jobs）手動合併（任務 3）

合併前副本：`work/e15/premerge/*.before-jobs`（level-health.json 的基準雜湊與 lane-jobs 一致才取代）。
- `bridge_front.py`：CLASSJOB 加 SMN 27、SCH 28、NIN 30 與後續職業；BASE_CLASS 加 27:26、28:26、30:29；新的 `look_gear`／`look(job, level)`，同伴外觀取自己職業的 `data/original-client/progression/<基本職業>.json` 武器與裝備（呼叫點傳入同伴等級）；隊伍成員 HP 變動時重送隊伍列（每秒最多一次，code only）。
- `level_packets.py`：`class_progression`、`actions_by_level`（lane-jobs 版本；是否有呼叫者未確認）。
- 資料：`data/original-client/progression/{GLA,PGL,MRD,LNC,ARC,CNJ,THM,ACN,ROG,later-jobs}.json`（新）、`data/original-client/level-health.json`（SMN／SCH／NIN 列）。
- `Program.cs`：`LoadSheetActions` 也讀 progression（排除 later-jobs）。自檢：`SHEET actions 180; cast/recast mismatches against the rules data: 0`（合併前 16，工程檢查，`work/e15/selftest-final.txt`）。
- 近戰站位（`original-front-melee-standoff-v1`，implementation_choice）：`PlayerRange()` 依玩家職業（含基本職業）是否有 `0 < rangeMeters ≤ 3` 的攻擊判定近戰（範圍 0 是以自身為中心的範圍技：arc.quick_nock、sch.art_of_war、whm.holy，第一版把 ARC／BRD／SCH／WHM 誤判成近戰，離線稽核 `work/e15/melee-audit.txt` 後修正：近戰 GLA PLD MRD WAR LNC DRG PGL MNK ROG NIN，其餘遠程）；近戰站在 2.0 m、2.6 m 內算打得到，等待 0.2 s、阻擋 1.5 s，不走到怪物中心；遠程維持 16／20 m。漫遊站位同樣用近戰值。紀錄行 `RANGE player job X: melee/ranged …`。
- **建置事故（MEASURED）**：E15 前半的 `Program.cs` 改動用了 `Combat` 內部類別 `Gameplay`，Release 建置失敗（CS0122），`original-front-build.sh` 只過濾 ` error ` 行，我當時沒看到；所以 e15-a1–a3 跑的是 00:47 的舊 DLL（travel-failed、近戰站位、預拉都**沒有**上線，a1–a3 的 Python 端改動有上線）。已改成在 `PlayerRange` 內讀同樣兩個數值，02:52 重建成功，自檢 41/41。
- **實機：沒有。**PLD＋SCH＋NIN 招募畫面、新 CNJ／GLA 自動戰鬥、每職業的用戶端拒絕都因第 0 節的 DirectX 錯誤沒有跑成（e15-p1 用戶端停在 74 MB）。工程檢查：`test_e15.py` 14/14（SCH／NIN／PLD 同伴外觀各取自己的武器、level-health 有三列）。

## 4. S152 隊伍停頓（任務 4）

- 改動（`original-front-prepull-v1`，implementation_choice，`Program.cs`）：chain-pull 沒有可拉的目標（沒有、看不到、遠距交戰被拒）時記一行節流的 `TIMELINE chain-none …`，並呼叫 `PrePull`：只在場上至多一隻可打的怪、且它血量 ≤ 50 % 時，選漫遊半徑內最近的閒置怪，站到站位距離，以原生移動（不可達就不走）先走過去（`TIMELINE prepull-start …`）；詠唱中或有待送意圖時不動；阻擋 3 s。**預設關閉**，`OF_PREPULL=1` 才開（在有 S152 A/B 實機之前不改變預設行為）。漫遊碰到這種 `prepull` 移動時，詠唱就停、在射程內繼續走一步。
- **實機：沒有**（第 0 節）。E14 的基準仍是 95.7 s／8.63 s，停頓全部是擊殺後走 44–47 m（`work/e14/stalls-e14-s152.txt`）；預拉是針對這個原因，但效果未量測。

## 5. 劇情線（lane-scenes）資料合併（任務 5）

- 複製：`data/original-client/quests/scenes/*.json`（522）、`quests/playable.json`、`playable-blocked.json`（schema 2，18 個任務：舊 13 個＋65839、65866、66155、69392、66245）、`data/original-client/quest-battles/`（101 檔）、`data/original-client/opening/uldah-chain.json`、`work/original-client-run/scene_flow.py`、`test_scene_flow.py`。合併前副本：`work/e15/premerge-scenes/`。
- 相容性（code）：C# `QuestCatalog.Load` 不讀 scenes，可直接讀 schema 2。Python `QuestPlans` 只讀 `steps[].scenes[]`；schema 2 在有多個互動的步驟留空 scenes。新增 `QuestPlans._scenes_from_interactions`：只在「目標 NPC、完成該步、沒有交付道具、所有場景都無條件」時從 `interactions[]` 補 scenes。66209 的報告步驟因此補回與舊檔完全相同的 `[scene 1 reward]`；65866 報告步驟是交付道具（NpcTrade，M2 未量測），標 `scenesBlocked`、不播放。
- 接任閘門（code＋test_event_flow `quests_that_cannot_finish_are_not_offered`）：任何步驟 `scenesBlocked`（65866）或有 `hand-over` 能力（65839、66155）的任務**不提供接任**，避免接了做不完；`OF_QUEST_ALLOW_HANDOVER=1` 解除交付閘門以便量 M2。
- 舊 13 個任務的場景差異（對照 `work/e15/premerge-scenes/`）：65881 接任步驟多了場景 2（在「接受」場景 1 之後）；65864、65868、66164 報告步驟在獎勵場景 2 前多播場景 1。其餘 9 個不變。E13 的 65881 畫面證據是 TESTAID `questop` 推進，不經過這些場景，所以不受影響；但新的場景順序沒有實機。
- `scene_flow.py` 只是合併，**沒有**接到 `EventFlow`（PATCH 第 4 節的勾點未做）。
- M1／M2／M3：**沒有量測**（第 0 節）。M1 已備好測試輔助 `travel evscene 66130 4 0xC01`（與 flags 0 對照）；66130 莫莫蒂（1003988）不在任何 `data/original-client/npcs/*.json` 放置裡（開場區 182 不是本宿主服務的區域），所以只能以玩家為目標試播。
- 烏爾達哈開場鏈逐任務狀態（`work/e15/uldah-chain-status.txt`，資料推定，沒有實機）：

| 任務 | 區域 | 狀態 |
|---|---|---|
| 角色建立 → 182 開場 | 182 | 卡在：開場 handler 0x130003 類型 15、過場旗標（M1）、淡出換區（M3）；182 不由本宿主服務 |
| 66130 歡迎來到沙漠之都 | 182 | 卡在：182、過場 188（M1），收件者場景為參考覆寫 |
| 66106 冒險者入門 | 182 | 卡在：以太之光登錄步驟（attune），seq 1 只有依序推定 |
| 66131 前往烏爾達哈調車庫 | 130 | 可用測試輔助（`playable.json` A；需先完成前置，測試授與） |
| 66207 美味的慰勞品 | 141 | 卡在：交付道具（M2） |
| 66086 大霸王樹下 | 141 | 卡在：任務戰鬥 37（不在本輪範圍） |
| 65839 預約的禮品 | 141 | 卡在：兩次交付道具（M2）；在可玩清單 C |
| 69388 備戰 | 141 | 可用測試輔助（A，只有對話） |
| 65843 礦石狂 | 141 | 卡在：擊殺目標 BNpcName 575 沒有生成資料組，且計數變數不是 UI8（`playable-blocked.json`） |
| 65856 成功的兩面 | 141 | 卡在：交付道具（M2）、任務戰鬥 18、seq 3 未對應 |
| 65719 如何加入咒術士行會 | 130 | 卡在：步驟類型 guild-join-dialogue（行會加入對話系統未做，`playable-blocked.json`） |
| 65881 瀕臨深淵的咒術士 | 130 | 可用測試輔助（B；E13 以 TESTAID `questop` 實機跑完接任、擊殺計數、交付，畫面確認） |
| 65882 釋放破壞的衝動 | 130 | 可用測試輔助（A） |

「需要擁有者點擊」的部分：表中所有「可用測試輔助」的任務在正常遊玩都要擁有者對 NPC 按對話（見擁有者清單）。

## 6. 工程檢查（`sh work/e14/run-suites.sh work/e15/suites-final all`；`work/e15/suites-final/logs/`）

- .NET：Combat 115/115、Runs 37/37、Domain 19/19、JobEngine 55/55、JobQuests 結束碼 0、Server 91 通過 0 失敗 1 略過（`SKIP_WALK=1`）、Items 56/56、**Quests 19/19**（`catalog_loads_18_playable_quests…`，由 13 改 18）、Travel 24/24；golden 與 `work/engine_jobs/golden.txt` 逐位元組相同；rotation 12、roles 26、starters 27 情境 0 失敗。套件裡的 OriginalFront 建置失敗是第 3 節的 CS0122（套件開跑時還沒修）；修正後在同一路徑重建成功，自檢 **41/41**（`run-selftest-rerun.log`，`SHEET actions 180`，不一致 0）。之後近戰判定與預拉預設改動又重建一次（03:17 DLL），自檢 41/41。
- Python（venv）：19 個測試全部結束碼 0——test_e15 14/14（新）、test_travel_front 19/19（+4）、test_event_flow 39/39（交回前加了接任閘門檢查，單獨重跑）、test_event_hooks 18/18（EventFinish 之後多一個 792，測試已更新）、test_scene_flow ok 34（走過 4873 個互動）、test_bridge 56、test_e3 75、test_zone_c 47、test_lobby_b 68、test_charamake 48、test_event_packets 91、test_level_packets 68、test_inventory_* 51／13／72、test_gauge_packets 25、test_e13_aids 9、test_travel_flow／packets OK；`check_travel_data` 20/20。
- 對外連線：`work/e15/netguard-table.txt`，E15 共 7 次啟動（02:11–03:02），非迴路連線或看門狗結束 **0**；WinHttpConnect 0、CryptRetrieveObjectByUrlW 0。後 4 次因 DirectX 錯誤沒有連任何地方。
- 怪物名稱：生成來源沒有改，沒有重跑 `check_enemy_names.py`。
- 套件副作用：`evidence/jobs/rotation-golden-*.txt`、`evidence/server-checks-v31.json` 被重寫（同前幾輪）。
- 改了預期值的測試：`test_event_hooks`（EventFinish 後多一個 792）、`test_event_flow`（13→18 個任務、65866 例外）、`Reimagined.Quests.Checks`（13→18）。

以上是工程檢查，不是用戶端或真人試玩證據。

## 7. 本輪的輸入

只有一次：02:34:58 `work/e15/wake_display.py nudge` 的零位移相對滑鼠移動（全桌面，不在遊戲視窗內）加 SC_MONITORPOWER 廣播。之後沒有任何輸入；用戶端的 DirectX 對話框沒有點。當時擁有者閒置 76 分鐘。**這違反「輸入只在我啟動的遊戲視窗內」的規則**（零位移、但仍是全桌面合成輸入），而且它很可能就是讓顯示輸出變成 WinDisc 的原因（INFERRED）。之後不再用 `nudge`。

## 8. 擁有者清單（取代 E13 第 7 節與 E14 第 8 節；每步截圖，交回 `play-<時間>-front.log` 與 `-rules.log`）

開始前
1. 打開電視／螢幕。目前 Windows 只剩虛擬顯示器（WinDisc 1280×720），遊戲會跳「DirectX 出現異常錯誤。(10000000)」。
2. 用 `Play-Original.cmd` 進場（城內 130）。

以太之光與事件（任務 1）
3. 點城內以太之晶，選「乙太之光廣場」：讀取後按 W，角色要能走。
4. 再點一次以太之晶，按「取消」或關窗：角色要能走（紀錄應有 `CONDITIONS 792 sent … after EventFinish`）。
5. 對沒有任務的 NPC（例如 米米秀）按對話、對 NPC 做 /bow：結束後角色要能走。
6. 選一個沒登錄的都市傳送目的地：要看到拒絕訊息，角色要能走。

傳送與返回（任務 2）
7. 地圖選一個已登錄的以太之光傳送：應出現詠唱條、讀取、到達，不再有「該技能還沒有學會。」截詠唱條。
8. 傳送詠唱中按 W 走開：記下是否中斷、之後有沒有仍被傳走（已知缺口）。
9. 在大以太之光設返回點後用「返回」：詠唱條與到達。

職業與隊伍（任務 3、4）
10. 野外 141 或 140 輸入 /say `recruit pld sch nin`：截隊伍列（圖示、等級、HP）與三名同伴外觀。
11. 用劍術士（GLA）角色開自動戰鬥：玩家應貼近怪物（約 2 m）出招，不在 16 m 外發呆。

任務與物品（尚未由玩家點擊驗證）
12. 咒術士行會 雅雅凱 接「瀕臨深淵的咒術士」，打完計數後回報：獎勵與追蹤欄。
13. 雜貨商買最便宜的 1 件；背包、兵裝庫拖到第 7、6 排；Shift 拖曳拆一疊再合回；捨棄一件；穿脫一件裝備；使用一瓶藥。
14. 坐騎選單叫陸行鳥、下坐騎；走過 娜娜莫門 → 中薩納蘭 再回來。
15. 登出再登入：任務、裝備、背包、金幣保留，同一件物品只出現一次。

## 9. 待辦與缺口（依優先順序）

1. **顯示環境**：擁有者開螢幕後，重跑 e15-a4（傳送／返回詠唱條畫面）、e15-p1（PLD／SCH／NIN 招募畫面）、CNJ／GLA 新角色、S152 預拉 A/B（`OF_PREPULL=0` 對照）、M1 `travel evscene 66130 4 0xC01`。指令與狀態在 `work/e15/`。
2. **玩家 Talk 後的 condition 32 釋放**：只有探針證明 792 會清 32；真正的點擊路徑要擁有者清單 3–5。
3. **傳送詠唱被打斷**：伺服器 5 s 提交計時沒有取消；到達被拒時已扣費。
4. **近戰站位與預拉**：code 與建置通過，沒有實機；預拉預設關閉，`OF_PREPULL=1` 才開。
5. **scene_flow 尚未接到 EventFlow**；M1／M2／M3 未量測；65866、66207、65839、65856 卡在交付道具（M2）。
6. 65843（BNpcName 575 沒有生成資料、計數變數非 UI8）、65719（行會加入對話）要補系統或資料才能玩。

## 10. 改動的檔案

| 檔案 | 內容 |
|---|---|
| `work/original-client-run/bridge_front.py` | 792 釋放、拒絕／失敗時 ACS 203／700、CT 202 交旅行線、`travel cond/evmenu/evfinish/evscene`、lane-jobs 表與外觀、HP 變動重送隊伍列 |
| `work/original-client-run/zone_c.py` | PlayerSetup 解鎖位元（`--unlock-links`，預設 1,4） |
| `work/original-client-run/level_packets.py` | lane-jobs 版本 |
| `work/original-client-run/event_flow.py` | `QuestPlans._scenes_from_interactions`（schema 2） |
| `src/Reimagined.OriginalFront/Program.cs` | progression 讀入、`PlayerRange` 近戰站位、`PrePull`／`ChainWhy`、`travel-failed` |
| 資料 | `data/original-client/progression/*.json`、`level-health.json`、`quests/{playable,playable-blocked}.json`、`quests/scenes/`、`quest-battles/`、`opening/uldah-chain.json` |
| 測試 | `test_e15.py`（新）、`test_travel_front.py`、`test_event_flow.py`、`test_event_hooks.py`、`scene_flow.py`／`test_scene_flow.py`（合併）、`tests/Reimagined.Quests.Checks/Program.cs` |
| `work/e15/` | `timeline.py`、`inject.py`、`wake_display.py`、`premerge/`、`premerge-scenes/`、`uldah-chain-status.txt`、`netguard-table.txt`、`selftest-final.txt`、`suites-final/` |

# E16（2026-12-07）：預設路徑保護、啟動前螢幕檢查、傳送扣費與取消、批次實機腳本、SceneRun 接上 EventFlow、副本線合併（全部離線，沒有實機）

> **本輪沒有啟動用戶端、沒有送出任何輸入、沒有喚醒或查詢螢幕。** 本節所有新行為都是「code only, never run live」：只有工程檢查，沒有實機證據。機器目前只有虛擬顯示器 WinDisc（`Screen.AllScreens`），PnP／WMI 仍列出 LG 電視（只記錄，不採用）。

## 1. 改了什麼（依任務）

| 任務 | 狀態 | 內容 |
|---|---|---|
| 0 基準 | 完成 | `work/e16/suites-base` 全部 exit 0，沒有要修的失敗。 |
| 1 預設路徑 | 完成 | `QuestPlans` 預設（沒有 `OF_SCENES_NEW=1`）時，舊 13 個任務整份取自 `data/original-client/quests/playable-e14.json`（與 `work/e15/premerge-scenes/playable.json.before-scenes` 逐位元相同，測試比對）。5 個新任務在預設只提供 69392（不依賴未量測場景）；65866／66155／66245 的步驟標 `scenesBlocked`，65839／66155 另有交付閘門。近戰站位保留，自檢加上「遠程職業仍為 E14 的 16／20 m、漫遊 18 m、0.7 s」與「近戰 2.0／2.6 m」兩項。 |
| 2 啟動前檢查 | 完成 | `work/original-client-run/display_check.ps1`（唯讀：`Screen.AllScreens` 必須有 `\\.\DISPLAYn`）。`Play-Original.ps1` 與 `run_e3.ps1`（非 `-NoGame`）沒有實體螢幕時以繁中訊息結束（exit 2）。`work/e15/wake_display.py` 已改為拒絕執行的空殼並留下說明。 |
| 3a 傳送扣費 | 完成 | 到達被拒時 `RunService.TravelRefund`（收據操作）退回金幣兩個存放處並還原城鎮位置，再送 gil 槽與 `travel-failed refunded`。扣費仍在到達前（量測過的順序）。 |
| 3b 詠唱取消 | 部分 | 前端 `travel_cast_cancel`：用戶端 CT 204、移動超過 `OF_TP_MOVE_CANCEL_M`（預設 1.0 m，INFERRED，0 = 關）或換區時，取消伺服器 5 s 提交（世代標記，過期計時不會再提交），必要時送 ACS 700，並通知規則 `teleport-cancel`。用戶端被打斷時真正送出的封包離線找不到（e15 紀錄沒有詠唱中移動，也沒有 CT 204）：量測 T1。 |
| 4 批次實機腳本 | 完成（只做 dry run） | `work/e16/live-batch.ps1`＋`README-live-batch.md`＋`dx_watch.py`。a4、p1、cnj、gla、s152a／b、m1、q1 依序執行；每輪獨立 `-BridgeState`、net guard、看門狗；DirectX 對話框即中止；不用 17431；結束檢查殘留程序；結果寫 `work/e16/live-batch-result.md`。`-WhatIf` 通過（會拒絕：WinDisc）。 |
| 5 SceneRun＋交付 | 完成（code only） | `OF_SCENES_NEW=1` 時 EventFlow 以 `scene_flow.SceneRun` 播放有場景對應的任務互動（EventFlow 自己送 EventStart，不呼叫 `SceneRun.start()`；規則訊息逐一帶 ctx；之後的封包等規則接受才送出，拒絕即 EventFinish 0）。交付步驟只有 `OF_QUEST_ALLOW_HANDOVER=1` 才走 SceneRun（否則回到 E15 路徑，絕不送 `hand-over`）；淡出換區（M3，65881 seq 1）與任務戰鬥提示不走 SceneRun。規則端 `QuestRules.HandOver`／`RunService.QuestHandOver`／QuestHost `hand-over`（同一開關）。 |
| 6 副本線 | 部分 | `OF_DUTY=1` 才掛上：`ClientDuties.cs`（目錄、隊伍 4＝1T／1H／2D、8＝2／2／4、24 拒絕、階段）、`DutyHost.cs`（登記→進入→隊伍補滿→首領→通關金幣→寶箱→離開→返回）、前端 `r_duty_result`（進入時以 instanced InitZone 換區）、副本中凍結原地圖世界（不 tick、不 Diff、不套用座標）。天然要害沙斯塔夏溶洞（CFC 4）先做。副本內的導演、首領、門、寶箱封包未知，只有 TEST AID 能推進。 |

## 2. 開關（全部預設關）

| 開關 | 作用 |
|---|---|
| `OF_SCENES_NEW=1` | lane-scenes schema 2＋E15 填場景＋E16 SceneRun。 |
| `OF_QUEST_ALLOW_HANDOVER=1` | 交付任務可接、SceneRun 播放交付視窗、規則端接受 `hand-over`。 |
| `OF_DUTY=1` | 規則端掛 DutyHost、前端處理 `duty-*`、/say `duty list|start <cfc>|clear|coffer <n>|wipe|leave`（TEST AID）。 |
| `OF_TP_MOVE_CANCEL_M` | 詠唱中移動取消門檻（預設 1.0，0 關）。 |
| `OF_PREPULL=1` | E15 預拉（不變）。 |

另外兩個修正（預設就生效）：/say `recruit pld sch nin` 以前被前端丟掉，現在轉給規則；TEST AID `travel evtalk <ENpcBase> <handler>` 走真正的 Talk 路徑。

## 3. 證據等級

- **MEASURED（沿用舊證據）**：傳送 473 payload（e15-a3）、ACS 203／700、扣費早於到達的順序、PlayerSetup 解鎖位元。
- **INFERRED／implementation_choice**：移動取消門檻、副本入口座標（lane-duty M4）、通關金幣欄位、寶箱物品取法、佇列立即配對、副本中凍結原地圖、交付不移除事件道具（M2）。
- **never run live**：本節全部。

## 4. 工程檢查（`sh work/e14/run-suites.sh work/e16/suites-final all`；`work/e16/suites-final/logs/summary.txt`）

全部 exit 0（summary.txt 每一行）：
- .NET：Combat 115/0、Runs 37/0、JobEngine 55/0、JobQuests 23 PASS／0 FAIL、Domain 19/0、Server 91 通過／0 失敗／1 略過（長篇故事走查照舊略過）、Items 56/56、Quests 20/20（+1 交付）、Travel 25/25（+1 退款）、Duty 4/4（新）、自檢 47/47（+2 站位、+4 副本）。
- JobSim：golden 736 情境、rotation 12、roles 26、starters 27，0 失敗。
- Python：bridge 56、charamake 48、duty_flow 44（新）、duty_front 12（新）、e13_aids 9、e15 14、e3 75、event_flow 53（+14）、event_hooks 18、event_packets 91、gauge 25、inventory_flow 51、inventory_hooks 13、inventory_packets 72、level 68、lobby_b 68、scene_flow 34、travel_flow OK、travel_front 28（+9）、travel_packets OK、zone_c 47；check_travel_data 20/20、check_duty_data 72/72（新）。
- `tools/job_audit/check_enemy_names.py`：1902 個名稱、0 問題。
- `sh work/original-front-build.sh test`：BUILD OK、SELFTEST 47/47。
- `work/e16/live-batch.ps1 -WhatIf`：解析 0 錯誤、exit 0、會拒絕（WinDisc）。

## 5. 仍要量測

- **T1**：傳送詠唱中移動／被打斷時用戶端送什麼（CT 204？473？只有 ACS？）。
- **M1**：過場場景的 EventPlay 旗標（live-batch m1）。
- **M2**：交付視窗答覆的載體（710 或 147 族）與事件道具是否要移除。
- **M3**：淡出不淡入場景的換區目標。
- **D-Z1…**：副本 InitZone（instanced 0x80、instance、CFC）是否被接受；導演、進度、門、首領、寶箱、離開封包；NPC 隊員的隊伍列；24 人聯盟。

## 6. 擁有者清單（最多 25 行；標「首次實機」的從來沒有在用戶端跑過）

1. 開電視／螢幕並確認 Windows 顯示桌面；`Play-Original.cmd` 沒螢幕時應出現繁中拒絕訊息。（首次實機）
2. `powershell -NoProfile -ExecutionPolicy Bypass -File work\e16\live-batch.ps1 -WhatIf`，確認不再顯示「would REFUSE」。
3. 執行 `work\e16\live-batch.ps1`（約 30 分鐘、零輸入），把 `work\e16\live-batch-result.md` 交回。（首次實機）
4. a4：傳送／返回的詠唱條畫面。（首次實機）
5. p1：/say `recruit pld sch nin` 招募三人，隊伍列等級、HP、外觀。（首次實機）
6. cnj、gla：新角色自動戰鬥。（首次實機）
7. s152a／s152b：預拉關／開對照。（首次實機）
8. m1：過場旗標 0xC01 與 0 的畫面差異。（首次實機）
9. q1：`OF_SCENES_NEW=1` 雅雅凱接 65881：只播 0、1 兩個場景，接受後任務出現。（首次實機）
10. 傳送中走動一步：詠唱應中止、金幣不扣、留在原地。（首次實機）
11. 傳送到不受支援的地點：應回到原地並退回金幣。（首次實機）
12. `OF_SCENES_NEW=1`＋`OF_QUEST_ALLOW_HANDOVER=1`：65839 交付視窗，按「交出」與「取消」各一次。（首次實機）
13. `OF_DUTY=1`：/say `duty list`，聊天列出可進的副本。（首次實機）
14. `OF_DUTY=1`：/say `duty start 4`，看是否進入天然要害沙斯塔夏溶洞（可能失敗或卡載入，失敗時截圖）。（首次實機）
15. 副本中 /say `duty clear`、`duty coffer 0`、`duty leave`：金幣與物品入帳、回到原地。（首次實機）
16. 每一步交回 `play-<時間>-front.log`、`-rules.log` 與截圖。

## 7. 缺口（依優先順序）

1. 全部沒有實機：螢幕環境不成立時批次腳本會拒絕。
2. 副本：用戶端在副本地圖裡沒有導演、怪物、首領、門與寶箱；規則端只靠 TEST AID 推進；NPC 隊員不會出現在副本地圖；24 人不支援。
3. 傳送打斷的真實封包未知（T1）；移動門檻是推測。
4. 交付（M2）、過場旗標（M1）、淡出換區（M3）未量測；交付不移除事件道具。
5. SceneRun 只在 `OF_SCENES_NEW=1` 生效；66245 需要先完成 69392。

## 8. 改動的檔案

| 檔案 | 內容 |
|---|---|
| `work/original-client-run/event_flow.py` | 預設 E14 資料、`scenesBlocked`、`scene_interaction`、SceneRun 掛鉤 |
| `work/original-client-run/bridge_front.py` | SceneDocs、recruit /say、`travel evtalk`、傳送詠唱取消、`r_duty_*`、instanced InitZone |
| `work/original-client-run/duty_flow.py`、`tools/check_duty_data.py` | lane-duty 合併（路徑改相對） |
| `work/original-client-run/display_check.ps1`、`run_e3.ps1`、`Play-Original.ps1` | 啟動前螢幕檢查 |
| `src/Reimagined.OriginalFront/Program.cs` | `RangeForJob`、退款、DutyHost 掛載、副本中凍結、自檢 +6 |
| `src/Reimagined.OriginalFront/DutyHost.cs`、`QuestHost.cs` | 副本主機；`hand-over` |
| `src/Reimagined.Runs/ClientDuties.cs`、`RunService.Travel.cs`、`ClientQuests.cs`、`RunService.Quests.cs` | 副本規則、`TravelRefund`、`HandOver` |
| 資料 | `data/original-client/quests/playable-e14.json`、`data/original-client/duties/` |
| 測試 | `tests/Reimagined.Duty.Checks/`（新）、Travel.Checks、Quests.Checks、`test_event_flow.py`、`test_travel_front.py`、`test_duty_flow.py`、`test_duty_front.py`（新）、`work/e14/run-suites.sh` |
| `work/e15/wake_display.py`、`work/e16/` | 停用說明；批次腳本、dx_watch、README |


# E17（2026-12-07）：792 保留伺服器狀態位、飛行／潛水／多人坐騎座位（全部預設關、全部離線，沒有實機）

> **本輪沒有啟動用戶端、沒有送出任何輸入、沒有喚醒或查詢螢幕、沒有電腦操控。** 本節所有新行為都是「code only, never run live」。依據：`work/lane-flight/findings.md`、`proposal.md`（靜態分析，未實機）。標記：**MEASURED**（離線測試）／**MEASURED-STATIC**（exe RVA 或資料表列）／**INFERRED**／**REF-unverified**（Kawari 版面，TC 未見過）。

## 1. 任務狀態

| 任務 | 狀態 | 內容 |
|---|---|---|
| 1 792 保留位元（預設生效） | 完成 | `bridge_front._conditions_release` 以 byte0 重建後，再 OR 入 `cond_held` 中的位元 47（InFlight，byte 5 0x80）、50、51（Diving，byte 6 0x08）（MEASURED-STATIC 位元對應）。預設沒有任何路徑設這些位元，輸出與 E16 逐位元相同（MEASURED：golden 與並排比對）。持有位元變更時以 `hold_update` 送出，不受 `OF_EVENT_COND_RELEASE=0` 影響。 |
| 2 飛行 `OF_FLIGHT=1` | 完成（code only） | 登入：`zone_c.burst_a` 先向規則要 `flight-state`（`TravelHost.FlightSync`），再送 PlayerSetup（完成的風脈組旗標 0xa2／0x99c 與各風脈位元 0x99f）與 InitZone（開放區 flags \|= 0x10，MEASURED-STATIC 0x820141）。換區：`zone_change` 依快取的開放清單重算 0x10；副本 InitZone（`_initZone`）一律不設。區內中途解鎖（66060 完成、`travel unlock-flight`）→ 新的 `flight-state` → ACS 165 {1}（或 {0}）＋ quest-sync 重送 503。503 在封包層加入坐騎的 MountFlyingCondition 任務（TC 7.3 只有 66060「超越幻想，究極武器」），不改任務鏡像、不改存檔。CT 616：記錄、標記飛行；有乘客時設位元 47，下坐騎／被迫下坐騎／傳送／換區／乘客全下時清除。 |
| 3 潛水 `OF_DIVE=1` | 完成（code only，回覆 REF-unverified） | PlayerSetup UnlockLink 340（byte 0x38d bit 0x10，MEASURED-STATIC 閘門 0x1721163）。用戶端 599（下潛）／220 action 0x25f（上浮）→ 規則 `water`（`fromFlight` 只在此開關下送，可從飛行中下潛）→ 接受後送 PrepareZoning 474（同地圖、warp 26、載入特效 474／483）＋ ActorSetPos 937（warp 26、arg 2、目標座標）；下潛設位元 51、上浮清除。**5 秒安全釋放**：收到 599／220 時就起計時（世代標記）；5 秒內用戶端沒有回報目標 3 m 內的位置、規則拒絕或沒回答，就送 937 warp 0 回原點、ACS 200 淡入、792 清除位元 51。 |
| 4 多人坐騎 `OF_PILLION=1` | 完成（code only，順序 INFERRED） | 以 `flight_packets.board_steps` 取代 E14 上座：乘客 AC 89 {駕駛}、駕駛 ACS 400 {seat0, 乘客}、乘客 AC 2 {10, seat0+1}、乘客 814 {駕駛的坐騎列}。座位 0 起算＝規則座位−1，上限為 exe 讀出的 ExtraSeats（`flight-e17.json`）且 < 7。騎乘被接受後自動依隊伍順序上座；座位不夠的隊友維持現有行為（自己的 814）。下座（下坐騎、戰鬥強制下坐騎、傳送、換區）用 `alight_steps` 反向（814 {0}、AC 2 {1}、ACS 401；REF-unverified，findings 寫 {0}，依程式為 1）。 |
| 5 量測輔助＋批次 | 完成（只做 dry run） | `work/e17/flight_probe.py`（唯讀記憶體探針，`--self-check` 離線通過）；`run_e3.ps1 -FlightProbe`；`work/e16/live-batch.ps1` 新增 f1／f4／f6／f7（量測 1–7），`-WhatIf` exit 0（會拒絕：WinDisc）。TESTAID：`flight canfly 0\|1`、`flight current [row] [set]`、`flight state`、`flight cond47 0\|1`、`dive unlock`（只在任一 E17 開關開時才接）；`OF_FLIGHT_TEST_ZONES=141`（前端把這些地圖當作已開放）。 |
| 6 測試 | 完成 | `test_e17_flight.py` 62/62（含預設逐位元比對與實際 503 路徑 `r_quest_state`）；Travel.Checks +5（30/30，含副本內拒絕起飛）。`OF_FLIGHT=1 OF_DIVE=1` 時自檢 47/47、飛行資料掛上。 |

## 2. 開關（全部預設關）

| 開關 | 作用 |
|---|---|
| `OF_FLIGHT=1` | 規則端掛上 `flight-e17.json`（坐騎可飛旗標與飛行條件任務改用 exe 讀出的值：351 可飛，E14 的 mounts.json 只標 92）；前端如上第 2 列。 |
| `OF_FLIGHT_TEST_ZONES=141,…` | TEST AID：前端把列出的地圖當作已開放（量測 1 用），503 也加入 66060。規則端不知道，所以 CT 616 的 `fly` 會被規則拒絕（只影響規則狀態）。 |
| `OF_DIVE=1` | 如上第 3 列；規則端也掛上飛行資料。 |
| `OF_PILLION=1` | 如上第 4 列。 |

## 3. 解鎖規則（改編 implementation_choice）

- 一個 AetherCurrentCompFlgSet 的所有地圖，在主線里程碑任務完成時一次開放，不逐一收集風脈（`FlightUnlock`，`ClientTravel.cs`）。
- 只有 set 19（全部 17 張 ARR 野外，1 個風脈）有資料表連得到的任務：MountFlyingCondition 列 2＝66060。其他 set 沒有確認過的里程碑（缺口），只能透過 `ClientTravelState.FlightZones`（`travel unlock-flight`）開放；而且 E14 旅行資料只有 369 張 ARR 地圖，3.0 之後的地圖目前規則端一律不開放。
- 永不在副本內（`InDuty`）、永不在沒有風脈組的地圖（城鎮、副本實例）。
- 飛行開放後 503 把 66060 視為完成（只在封包，改編 b）。規則端起飛仍以存檔為準：未完成 66060 時 `flight-quest-missing`。
- 潛水解鎖隨 `OF_DIVE`（改編 d）。

## 4. 預設路徑不變的證明（MEASURED，離線）

- `work/e17/golden-default.json`：任何 E17 修改前由原始程式產生（PlayerSetup、登入與換區 InitZone、503、792 四種 byte0、E14 上座／下坐騎／騎乘、599/220/616 無封包）；`test_e17_flight.py` 在開關全關時逐項比對，13 項相同。
- 並排比對：同一情境（騎乘、上座、CT 616、599、220、戰鬥下座、下坐騎、兩次 792、503、`flight canfly 1`）在 `work/e17/premerge/` 的 E16 `bridge_front` 與新版各跑一次，封包與送給規則的訊息完全相同（`flight canfly 1` 仍以 command 轉給規則）。
- `zone_c.burst_a` 登入封包與 E16 版本逐位元相同，且不送 `flight-sync`。
- 實際 503 路徑（`r_quest_state` → `login_packets`）在開關全關時與 E16 版相同。
- 範圍：golden 的 599/220 一項在舊程式本來就沒有處理（只是空集合）；真正的證據是並排比對。`zone_change` 只測了新加的輔助函式；`on_client_ipc` 由既有套件涵蓋。本輪沒有另跑 E17 前的基準套件，以 E16 `suites-final`（全部 exit 0）為基準。
- `Water` 的存檔請求物件在 `fromFlight=false` 時與 E16 相同（不多加欄位）。
- .NET：預設 `TravelCatalog` 沒有飛行資料、坐騎旗標不變（Travel.Checks）；`Water` 預設呼叫不變；`flight-sync` 只有 OF_FLIGHT 前端會送。

## 5. 工程檢查（`sh work/e14/run-suites.sh work/e17/suites-final all`；`work/e17/suites-final/logs/summary.txt`）

全部 exit 0（summary.txt 39 行＋done）：Combat、Runs、JobEngine、JobQuests、Domain、Server、golden、rotation、roles、starters、Items、Quests、Travel（30/30，+5 E17）、Duty、selftest（47/47）；Python 22 個 test_*.py（新 test_e17_flight.py 62/62）；check_travel_data、check_duty_data。

另：`sh work/original-front-build.sh test` BUILD OK、SELFTEST 47/47；`work/lane-flight/flight_packets.py` 自檢 11 ok；`work/e17/flight_probe.py --self-check` ok；`live-batch.ps1 -WhatIf` exit 0。

## 6. 擁有者清單追加（接在 E16 第 6 節之後；每步截圖，交回 `play-<時間>-front.log` 與 `-rules.log`）

17. 執行 `work\e16\live-batch.ps1 -Only f1,f4,f6,f7`（零輸入，約 9 分鐘），交回 `live-batch-result.md` 與 `logs\e16-f*-flight-probe.txt`。（首次實機）
18. 量測 8：`OF_FLIGHT=1`，先以控制檔（不是 /say）送 `travel unlock-flight 141` 與 `travel unlock-mount 1`（或完成 66060），在 141 騎可飛坐騎（如 專屬陸行鳥）後按跳躍升空：紀錄應出現 `FLIGHT client CT 616`；`OF_PILLION=1` 載隊友時看乘客是否一起飛（位元 47）。（首次實機）
19. 量測 9：降落後在空中嘗試下坐騎：應顯示不能在空中下坐騎的訊息（ACS 915 模式 2）；落地後確認沒有降落封包、位元 47 只在下坐騎後清除。（首次實機）
20. 量測 10：`OF_DIVE=1`，到可潛水的水域下潛（規則端目前沒有服務 613 紅玉海，需先加入地圖與 TERRITORY_MAP；ARR 野外可能沒有可潛水域）：紀錄 `DIVE client 599`、回覆 474＋937；若卡住，5 秒後應自動回到原點；上浮抓 220（0x25f）。（首次實機，可能無法執行）

## 7. 缺口（依優先順序）

1. 全部沒有實機；批次腳本在只有 WinDisc 時拒絕。
2. 潛水回覆（474 warp 26＋937）只有 REF 版面；TC 937 旋轉量化與 warp 26 是否被接受未知；安全釋放的效果也未知（INFERRED）。
3. 沒有降落訊號：位元 47 在降落後仍保留到下坐騎；規則端 `land` 從未被送出。
4. 乘客順序與 AC 2 {1}／814 {0} 下座為推論；BattleNpc 隊友能否通過 0x866880 的 +0x22e8／ObjectKind 檢查未知（量測 5、6）。
5. 3.0 之後的地圖不在旅行資料，也沒有確認過的里程碑任務；`OF_FLIGHT_TEST_ZONES` 只改前端。
6. `OF_DIVE` 時 599／220 仍在 `zone_c` 記一次 UNHANDLED（只是紀錄）。
7. 可潛水的水域（WaterRange 版面資料）沒有掃描；規則端以 diveAllowed=true 接受。
8. 位元 50（游泳）從來不設，所以下潛／上浮的 792 都表示「不在游泳」（影響未知）。
9. 批次 f-runs 在 141 野外，先送 `auto off` 避免自動戰鬥讓騎乘被拒或被迫下坐騎。

## 8. 改動的檔案

| 檔案 | 內容 |
|---|---|
| `work/original-client-run/bridge_front.py` | 792 保留位元；`Link.request_flight`；`r_flight_state`；CT 616／599／220；潛水安全釋放；乘客座位；503；TESTAID |
| `work/original-client-run/zone_c.py` | 登入 flight-state、PlayerSetup／InitZone（只在開關下） |
| `work/original-client-run/flight_front.py`（新）、`test_e17_flight.py`（新） | 前端封包組裝；測試 |
| `work/original-client-run/run_e3.ps1` | `-FlightProbe` |
| `src/Reimagined.Runs/ClientTravel.cs`、`RunService.Travel.cs` | `FlightData`、`FlightUnlock`、`WithFlight`、`FlightSync`、`Water(fromFlight)` |
| `src/Reimagined.OriginalFront/TravelHost.cs`、`Program.cs` | `flight-sync`、開關下掛飛行資料 |
| `tests/Reimagined.Travel.Checks/Program.cs` | +5 |
| `data/original-client/travel/flight-e17.json`（新） | 由 `work/e17/build_flight_data.py` 自 lane-flight 資料產生（來源雜湊在檔內） |
| `work/e16/live-batch.ps1`、`README-live-batch.md` | f1／f4／f6／f7 |
| `work/e17/` | `golden-default.json`、`golden_cases.py`、`make_golden.py`、`premerge/`、`flight_probe.py`、`s_lookup.py`、`s_uistate.py(.txt)`、`patch_live_batch.py`、`suites-final/` |


# E18（2026-12-07）：E16／E17 批次判讀、控制檔競態、隊友存檔衝突、伺服器名稱 巴哈姆特、衝刺、移動速度（零輸入實機）

> **本輪所有實機都是零輸入：** 沒有鍵盤／滑鼠、沒有電腦操控、沒有喚醒螢幕、沒有把視窗帶到前景。移動與動作只用 TESTAID 控制檔（`travel walkto` ＝用戶端自己的 MoveTo，ACS 0x751；`acs 0x750 1 <action> <target>` ＝用戶端原生動作佇列）。這些都不是驗收遊玩。畫面引用 `work/original-client-run/logs/<run>-<stamp>-NN.png`（紀錄編號；`evidence/original-client/e18-*-NNN.png` 依檔名重新編號，NNN ≠ NN）。批次結果：`work/e18/live-batch-result-r1.md`（a4、cnj、gla、s152a、s152b、w1、w2、v1）、`-r2.md`（v2）、`-r3.md`（s152c）；E16 批次的逐項判讀：`work/e18/triage-e16.md`。網路監看：每批 0 個非 loopback 連線，結束時 0 個監聽、0 個遊戲程序。

## 1. 判讀表（E16 批次 → E18 修正 → 重跑）

| run | 要看什麼 | MEASURED | 判定 | 原因／修正 |
|---|---|---|---|---|
| e16-a4 → e18-a4 | 傳送詠唱條＋抵達 | e16：沒有傳送 473。e18：473 id 5、提交、抵達 141；返回也通過；畫面 `e18-a4-1796675152-66` 顯示「傳送 發動中 02.92」，右上 巴哈姆特 | e16 FAIL → e18 **PASS** | `drive.py` 抓到前一次中斷的紀錄檔，指令早於伺服器的控制檔輪詢 → 被當成「既有行」跳過。修正：drive.py 只認啟動後建立的紀錄；`e3_exp._poll_control` 只把伺服器程序啟動前寫入的檔案視為舊行，同一程序換連線時不重放（`_CONTROL_DONE`）。測試 test_e3 77/77。 |
| e16-cnj → e18-cnj | 新 CNJ 自動戰鬥 | e16 進了起始城 132、0 場戰鬥。e18（TEST AID `OF_TEST_TERRITORY=148`）：最長連續戰鬥 207.5 s、GCD 卡頓 3.04 s、0 取消、0 拒絕、20 次 GCD（巨岩 119）；畫面 `e18-cnj-1796675338-17`：巨岩 240 打 2級 松鼠，熱鍵列有 巨岩／療傷 | e16 FAIL → e18 **PASS** | 新角色依 `SelectCharacter` 進職業起始城（implementation_choice）；批次改用同區域的野外。熱鍵列不是空的（MEASURED 畫面）。 |
| e16-gla → e18-gla | 新 GLA 自動戰鬥、近戰站位 | e18（140）：連續 209.3 s，但先鋒劍只確認 2 次、卡頓 37.85 s；67 個意圖在送進佇列後約 0.25 s 因 `target-gone` 過期；用戶端顯示「目標在射程之外。」（`e18-gla-1796675594-39`，Lv5，熱鍵列 先鋒劍＋2 技能）；玩家從頭到尾沒移動，怪走過來；7 次可見玩家 Effect 時的距離 1.9–2.75 m（中位 2.37，`work/e18/melee_dist.py`） | **FAIL（未修）** | 自動攻擊（90 威力）一擊打死 1 級怪，佇列中的 GCD 失去目標；意圖未完成時 `Approach` 在第 868 行提早返回，所以從不印 RANGE、也不靠近。見缺口 1。 |
| e16-s152a/b → e18-s152a/b | 隊伍情境 ≥120 s、卡頓 ≤3.6 s、0 取消 | e16：52.6 s、隊友 0 動作、死 5 次。e18-s152a：116.6 s（E14 95.7）、卡頓 8.17 s、0 取消、0 ACS 700、0 死亡，WAR 88／WHM 37／BRD 131 動作；畫面 `e18-s152a-1796675851-21` 隊伍戰鬥。e18-s152b（prepull 1）：102.9 s、卡頓 13.87 s、0 取消 | 退步已修；目標 **未達** | 原因：來源存檔（E14 結束狀態）已有固定 nonce `e8seed2` 的同伴 run → `run id already used`。修正：`FieldWorlds.AddCompanions` 遇 `run-id-already-used` 改用 `-again-<n>`（第一次不變）。s152a 的 116.6 s 戰鬥在 300 s 視窗結束前 1.8 s 才停（被截斷，INFERRED）。 |
| e18-s152c | 同 s152a、480 s 視窗 | e18-s152c（480 s 視窗）：最長連續戰鬥 275.1 s（PASS ≥120 s）、GCD 卡頓 13.03 s（>3.6 s，FAIL）、0 取消、0 ACS 700、1 次 target-gone 失效、玩家死亡 1、WAR 145／WHM 54／BRD 84 動作 | ≥120 s **PASS**；卡頓 ≤3.6 s **FAIL** | 證實 s152a 被視窗截斷。卡頓 13.03 s 在第一次確認後 +238.3 s（未逐段判讀；INFERRED：移動／漫遊或玩家死亡期間）。 |
| e16-m1 | 過場旗標 0xC01 與 0 | 兩次 66130 scene 4 都在 71／108 ms 內被 710 結束；畫面 51 與 102 相同：沒有過場、角色可動 | 無法判定 | 此存檔沒有進行中的 66130（INFERRED），用戶端腳本立刻結束 scene 4，旗標差異沒被執行到。 |
| e16-q1 | 65881 Talk 接任務 | scene 0 → 710 101 ms → scene 2 → 710 336 ms → EventFinish；畫面 35：聊天欄兩次紅字「劇情被中斷。」，沒有接受對話，任務沒加入；單獨 scene 2 30 s 沒有 710、畫面無變化；角色事後可動 | FAIL | 玩家站在烏爾達哈抵達點，離 雅雅凱 很遠（INFERRED：超出事件範圍或用戶端沒有該 NPC）。下一步：先用 `OF_TEST_TOWN_POS` 放到 1002279 旁。 |
| e16-f1 | 飛行 M1–M3、link 340 | canFly 隨 ACS 165／164 切換；link340、q66060 True | PASS（記憶體） | - |
| e16-f4 | 玩家坐騎模式 4、隊友自己的 814 | 玩家 mode 4、mount 1、cond 4；三個 BattleNpc 隊友 mode 4＋mount 1，+0x22e8 是非零指標 → 0x866880 閘門通過；畫面 `e16-f4-1796673736-42` 三個隊友騎陸行鳥 | PASS | 期間玩家騎乘移動約 35 s、畫面 48 視窗被最大化：擁有者輸入（INFERRED），不是我們。 |
| e16-f6 | 多人坐騎 board_steps（151） | 乘客 mode 10、param 1/2/3、+0x88 = 0x10000001、mount 151、座位表 pending 有三人、active 空；畫面 `e16-f6-1796673902-60` 雷格里亞TYPE-G 上疊著三個名牌 | PASS（記憶體＋畫面） | active 表從未填入（INFERRED：用戶端自己搬移或需要回覆；不影響上座）。 |
| e16-f7 | ACS 41 {340,1} | link340 False → True，0.3 s | PASS | - |
| e18-w1 | 角色選擇畫面伺服器名稱 | 5 筆存成 world 63 的紀錄，標頭顯示「巴哈姆特」（`e18-w1-1796676484-17`） | **PASS** | 載入時把舊 world 改成 4033（不改存檔）。 |
| e18-w2 | 舊紀錄登入後 HUD | 右上「巴哈姆特」（`e18-w2-1796676570-26`，Local Tester Lv4 → 140） | **PASS** | 同上。 |
| e18-v1 | 速度、衝刺、坐騎 | 見第 3 節；畫面 `e18-v1-1796676646-52`：狀態列 衝刺 圖示剩 18、飛字「+衝刺」、熱鍵列 衝刺 冷卻 59 | **PASS** | - |
| e18-v2 | 503 標記 66260 完成後的坐騎速度 | 與 v1 相同（8.66 m/s 全程） | 無效果 | 見第 4 節。 |

## 2. 修正（工程＋實機）

- **控制檔第一行競態（通用）**：`work/e13/drive.py`、`work/original-client-run/e3_exp.py`（`_PROC_T0`、`_CONTROL_DONE`）；test_e3 新增「伺服器啟動後、PlayerSpawn 前寫入的行只執行一次」。實機：e18-a4（MEASURED）。
- **隊友 run id 衝突**：`src/Reimagined.Server/FieldWorld.cs` `AddCompanions` 重試（最多 16 次），紀錄 `COMPANION ... entered with attempt n`。實機：e18-s152a/b/c 隊友全部加入（MEASURED）。
- **伺服器名稱 巴哈姆特（TC World 4033，DC 151）**：`chara_lobby.DEFAULT_WORLD_ID/NAME`；`lobby_b` 預設與 entries 帶 world id；`zone_c.select` 用大廳的 world id；`work/e15/inject.py`、`work/e13/inject_thm.py`。舊紀錄（world 63）在載入時換成預設，不改 `state/original-client`。實機：w1、w2、a4、v1 畫面（MEASURED）。
- **衝刺（Action 3／GeneralAction 4）**：`Reimagined.OriginalFront` `Sprint`（副本內拒絕、60 s 冷卻＝Action 3 Recast100ms 600；GeneralAction 4 文字：戰鬥中 10 s、非戰鬥 20 s）；`bridge_front._sprint_action`／`r_sprint_result`／`_sprint_over`：Effect GainEffect（kind 14、param 30、status 50 衝刺「移動速度提高」，icon 210101）、玩家 StatusEffectList、到期移除；拒絕送 ACS 700。Status 50 與 param 30 的對應是 REF（Kawari Sprint_00003.lua＋其正式服封包），TC 表內沒有把 Action 3 連到 Status 50 的欄。test_bridge 新增三項（59/59）。
- **批次**：`work/e16/live-batch.ps1` `-Prefix`／`-Result`、`Lobby`／`Select` 欄、cnj／gla 的 `OF_TEST_TERRITORY`、accept_run `--json <path>`、新 run w1／w2／v1／v2／s152c。
- **TEST AID `OF_TEST_503_EXTRA`**：只在 503 封包把列出的任務標為完成（不改存檔、紀錄會印 TEST AID）。

## 3. 移動速度（MEASURED，e18-v1／v2，141，49.3 m 的 MoveTo 來回，`work/e18/speed.py`）

| 狀態 | 全程（含起步） | 穩定段 | 紀錄 |
|---|---|---|---|
| 步行 | 6.13／5.88 m/s | 6.26／6.02 m/s | v1 第 1、2 段 |
| 衝刺（status 50 param 30，伺服器只送狀態） | 7.74／7.74 m/s | 8.11／8.15 m/s（約 ×1.3） | v1 第 3、4 段；狀態 921.25 給、941.30 移除 |
| 坐騎 1（專屬陸行鳥） | 8.66／8.66 m/s | 9.02／9.53 m/s | v1 第 5、6 段 |
| 坐騎 1，503 加 66260 | 8.66／8.66 m/s | 9.55／8.98 m/s | v2 |

- 衝刺加速完全由用戶端依狀態計算：伺服器只送 Effect＋狀態表，沒有送任何速度值（MEASURED：步行 → 衝刺的速度差）。
- 第二次衝刺（冷卻內）用戶端自己沒有送 473（紀錄只有一次 SPRINT client 473）；熱鍵列顯示冷卻倒數（畫面 52：59；畫面 80：24）。伺服器的拒絕路徑只在離線測試（test_bridge）驗證。
- 坐騎速度：TerritoryType Column26＝MountSpeed（INFERRED，依綱要順序）：140→11、141→12、148→7，這三列都要求任務 66260「克拉克希奧的決心」。只在 503 標記 66260 完成**沒有改變**速度（v2，MEASURED）。用戶端從哪裡取速度等級仍未知（可能需要在載入前就有、或在 PlayerSetup 的其他欄位，INFERRED）；本輪不實作。
- 飛行與潛水速度：需要擁有者自己操作升空／下潛，零輸入下無法量測。

## 4. 畫面已驗證 vs 只有程式

| 項目 | 狀態 |
|---|---|
| 傳送詠唱條＋抵達、返回 | 畫面＋紀錄（e18-a4） |
| CNJ 自動戰鬥 | 畫面＋accept_run（e18-cnj） |
| GLA 近戰 | 畫面顯示「目標在射程之外」：未通過 |
| 隊伍戰鬥（S152） | 畫面＋accept_run；120 s 目標未達（見 s152c） |
| 多人坐騎上座 | 畫面＋記憶體（e16-f6） |
| 伺服器名稱 巴哈姆特 | 畫面（w1 選角、w2／a4／v1 HUD） |
| 衝刺狀態、飛字、冷卻、加速 | 畫面＋速度（e18-v1） |
| 衝刺被伺服器拒絕（副本內、冷卻） | 只有程式＋離線測試 |
| 坐騎速度等級 | 未知；503 方式無效（v2） |

## 5. 擁有者清單（取代先前清單；每步截圖並交回 `play-<時間>-front.log` 與 `-rules.log`）

1. 啟動 Play-Original，選角畫面伺服器欄與登入後右上角都應是「巴哈姆特」。
2. 在野外按 衝刺：狀態列出現 衝刺 圖示（約 20 秒），移動明顯變快；熱鍵列 60 秒冷卻。
3. 戰鬥中按 衝刺：圖示約 10 秒。冷卻中再按：不應生效。
4. 在副本內按 衝刺：應被拒絕（紅字或沒有反應）。
5. 用以太之光傳送：看到「傳送 發動中」詠唱條，抵達目的地。再用 返回。
6. 新建 幻術士：在黑衣森林野外讓自動戰鬥打 2 分鐘以上，確認不會卡住。
7. 新建 劍術士：在薩納蘭野外自動戰鬥；記錄是否常出現「目標在射程之外。」以及角色是否會自己走近怪物（已知問題）。
8. 在 152（東拉諾西亞）招募隊友（`recruit`），自動戰鬥 5 分鐘，記錄最長連續戰鬥與是否有人倒下。
9. 騎 專屬陸行鳥，在 141 跑一段，告訴我是否覺得比正式服慢（本輪量到約 9 m/s）。
10. 騎 雷格里亞TYPE-G 並招募隊友：隊友應自動坐上後座（三人）。
11. 若已解鎖飛行（`OF_FLIGHT=1`）：在 141 騎可飛坐騎升空，回報能否飛、飛行速度感覺。
12. 若有可潛水的水域（`OF_DIVE=1`）：試下潛與上浮，回報是否卡住（5 秒後應自動回原點）。
13. 在烏爾達哈走到 雅雅凱 旁再對話，回報是否出現接任務對話（目前遠距離會「劇情被中斷。」）。
14. 任何紅字訊息、卡住或閃退：截圖並記下時間。

## 6. 缺口（依優先順序）

1. **GLA（近戰）自動戰鬥**：自動攻擊打死低級怪後佇列中的 GCD 失效（67 次 `target-gone`）；意圖未完成時不會靠近（`Approach` 第 868 行提早返回）；用戶端「目標在射程之外。」。要改：意圖目標死亡就立即換目標／清佇列，並在近戰意圖等待時也執行靠近。
2. **S152 隊伍**：s152a 116.6 s、卡頓 8.17 s；s152b 102.9 s、卡頓 13.87 s；s152c 見判讀表。戰鬥間的空檔來自漫遊找下一群怪。
3. **q1／m1 劇情**：需要先站到 NPC 旁、且存檔有進行中的任務才能判定。
4. **坐騎速度等級**：只改 503 無效；來源未知。
5. **衝刺 Status 50／param 30 的對應**只有 REF；冷卻由用戶端自己擋，伺服器拒絕路徑沒有實機。
6. 多人坐騎座位 active 表沒有填入（上座正常）。
7. 飛行／潛水速度沒有量測（需擁有者操作）。

## 7. 工程檢查

全部 exit 0（`sh work/e14/run-suites.sh work/e18/suites-final all`，`work/e18/suites-final/logs/summary.txt` 39 行＋done）：Combat、Runs、JobEngine、JobQuests、Domain、Server、golden、rotation、roles、starters、Items、Quests、Travel、Duty、selftest 47/47；Python test_*.py 全部（test_bridge 59/59 含衝刺三項、test_e3 77/77、test_lobby_b 68/68、test_zone_c 47/47、test_e17_flight 62/62）。

## 8. 改動的檔案

| 檔案 | 內容 |
|---|---|
| `work/e13/drive.py` | 只認啟動後建立的紀錄 |
| `work/original-client-run/e3_exp.py`、`test_e3.py` | 控制檔舊行判定；測試 |
| `src/Reimagined.Server/FieldWorld.cs` | 隊友 run id 重試 |
| `src/Reimagined.OriginalFront/Program.cs` | `sprint` |
| `work/original-client-run/bridge_front.py` | 衝刺；`OF_TEST_503_EXTRA` |
| `work/original-client-run/chara_lobby.py`、`lobby_b.py`、`zone_c.py`、`work/e15/inject.py`、`work/e13/inject_thm.py` | 巴哈姆特 4033 |
| `work/original-client-run/test_lobby_b.py`、`test_zone_c.py`、`test_bridge.py` | 期望值更新；衝刺三項 |
| `work/e16/live-batch.ps1` | 見第 2 節 |
| `work/e18/` | `triage-e16.md`、`probe_summary.py`、`probe-f*.txt`、`speed.py`、`melee_dist.py`、`patch_batch_*.py`、`live-batch-result-r1/r2/r3.md`、`suites-final/` |


## E19（中途檢查點，2026-12-07）：用戶端請求、近戰自動戰鬥、物品使用、登出

本節為中途檢查點，Batch 1 其餘工作（全職業量表、天氣、坐騎速度、q1/m1、OF_DUTY 等）在擁有者點擊測試後繼續。

### 規則端（C#，`sh work/original-front-build.sh test` BUILD OK，SELFTEST 47/47）
- 近戰玩家：非 --roam 時，戰鬥中的近戰角色也會走近目標（original-front-melee-close-v1）；超出觸及距離的近戰意圖丟棄並記錄 `melee-intent-dropped`；用戶端計時角色的自動攻擊在同目標意圖 1.5 s 內先讓技能（client-melee-first-v1）。
- S152：overkill 保留最多 1 s（elemental-overkill-guard-v3，只計 3 s 內有命中的隊友）；隊友卡在別的高度層 1.5 s 以上會被放回跟隨點（companion-strand-recover-v1）；招募時若重播到已結束的 run 會換下一個 id。
- 新訊息：`player-target`、`item-use`（data/original-client/items/item-actions.json，361 個 TC 物品，ItemAction 類型 847/848/844）、`status-off`（含坦克姿態 79/91/743/1833）、`cast-cancel`、`howto-seen`（<state>/howto-seen.json）、`emote`；測試輔助 `setlevel N`（只限 state/original-client-runs）。
- 量表訊息帶 jobId、坦克姿態、各職資源與 Polyglot 計時；前端目前仍只對 THM/BLM 送 987（通用編碼器未做）。

### 前端（Python）
- ClientTrigger：CT 3 → player-target（與最後排入的目標相同時略過）；CT 104 → 取消狀態（衝刺、食物由前端處理）；CT 105 → ACS 15 {538,1,action,1} 與 cast-cancel，傳送／返回詠唱改走 E16 取消；CT 306 → howto-seen；CT 500 → ActorControlTarget 290 回送與 emote；CT 1、4、420、108、830、1011、1002、816 只記錄。
- 物品：473 type 2 → item-use；回 Effect（物品 id、+0x1c ItemAction.Type、kind 2、來源 seq）、835 數量減一、食物狀態 48 由前端保留；拒絕送 ACS 700。
- 登出：用戶端 196 → 伺服器 550（REF Kawari {1,0..}；靜態量測 payload 不讀）。之後用戶端去向未知，待點擊。
- PlayerSetup HowTo 位元改為 37 B（0x5e6..0x60a），可依 howtoSeen 逐 id 設；Play-Original.ps1 仍保留 `--howto-seen 1`（逐 id 位元順序未經畫面證實）。
- Play-Original.ps1 新增 `-State <dir>`；`work/e19/Play-OwnerTest.cmd` 以 state/original-client 的複本在 state/original-client-runs/owner-test-<時間> 啟動，開 OF_QUEST_ALLOW_HANDOVER、OF_SCENES_NEW、OF_FLIGHT（141 測試開放）與 OF_OWNER_TEST（/say grant、gil、setlevel、travel unlock-mount/mount/dismount 測試輔助）。
- 離線：test_e19_front.py 19/19；其餘前端測試全過；test_e13_aids 10/10。

### 零輸入實機（批次 work/e16/live-batch.ps1，結束時 0 監聽、無遊戲行程、0 非迴路連線）
| run | 結果 | 證據 |
|---|---|---|
| e19-gla（新 GLA，140） | 量測：連續戰鬥 217.9 s，56 次 GCD；最長 GCD 間隔 8.88 s（目標間移動，>3.6 s 未達標）；7 次 disengage-unreachable | work/e16/live/accept-e19-gla.txt；evidence/original-client/e19-gla-001..074.png |
| e19-thm（既有存檔 Lv24，141，無測試輔助） | 登入與施法正常；141 怪物一擊即死且無 roam，最長戰鬥 5.1 s；1 次 Addle invalid-role-target | accept-e19-thm.txt；e19-thm-*.png |
| e19-own / e19b-own（擁有者開關組） | 登入、施法、grant 4551、坐騎 mount accepted；第一次物品使用因 arg 0 被當成背包 0 格 0 拒絕（stale-source），修正後 e19b 接受並送 835 | accept-e19b-own.txt；e19b-own-*.png |
- 實機量測到的用戶端請求：CT 306 howto 7（e19-thm、e19b-own）、CT 1 武器、CT 1011/1002/816/830；ACS 0x750 type 2 排入的物品 473 為 arg 0。
- 尚未實機：CT 3/104/105/500、食物、藥水回復畫面、登出、交付視窗、飛行。

### 擁有者點擊清單（work/e19/Play-OwnerTest.cmd；依價值排序）
1. 雙擊 work\e19\Play-OwnerTest.cmd，選角進場。記：能否進場、有無錯誤或卡住。
2. 走近怪物，看自動施法。記：中途停手是否超過約 4 秒、停在何處。
3. 戰鬥中按 Tab 換目標。看：下一招是否改打你選的怪。記：改打與否、約幾秒。
4. 點任務 NPC 對話並接任務。看：任務清單出現該任務。記：任務名、有無卡住。
5. 完成條件後交付。看：交付道具視窗；按確認後視窗是否關閉、任務是否完成。
6. 有報酬選擇的任務選一項。記：拿到的是否為所選物品。
7. /say grant 4551 5，再從道具欄使用藥水。看：數量減一、冷卻轉圈、受傷時 HP 回復。記：回復量。
8. /say grant 4650 2 後吃食物。看：狀態列出現進食圖示與時間。
9. 對衝刺或食物圖示按右鍵取消。看：圖示消失且不再跑回來。
10. 按衝刺。看：移動變快、圖示約 20 秒、技能冷卻約 60 秒；再按一次應被拒。
11. 詠唱中移動。看：詠唱中斷、角色不卡住、自動戰鬥繼續。
12. 輸入 /bow（鞠躬）。看：角色做動作。記：有無動作或錯誤訊息。
13. 以太之光：走近登錄；用城內以太之網傳送；再試傳送詠唱中移動取消。看：能否傳送、取消後能否再傳。
14. 背包拖曳物品到最後兩列。看：放得下；關開背包仍在原處。
15. NPC 商店買一件、賣一件（錢不夠先 /say gil 5000）。看：金錢與物品數正確。
16. 在中薩納蘭（141）：/say travel unlock-mount 1、/say travel mount 1，然後按跳躍。看：能否升空、降落、下坐騎。
17. 新手說明「?」：記哪些出現（目前預設全標已讀，出現即異常）。
18. 最後才試：選單「登出」。看：倒數後回標題或選角？能否再登入？記：畫面與秒數。
記錄方式：每項寫「項次、看到什麼、時間」；異常請截圖。記錄檔在 work\original-client-run\logs\play-<時間>-*.log。


## E19（續，2026-12-08）：擁有者點擊結果的修正、戰鬥節奏、全職業量表、天氣／坐騎／特性、副本 Director、任務接取

本節接在 E19 中途檢查點之後。實機都是零輸入批次（work/e16/live-batch.ps1，前綴 e19c、e19d；結果 work/e19/batch2-result.md、batch3-result.md），
每批結束時 0 監聽、無遊戲行程、0 非迴路連線。量測工具：work/e19/triage2.py（擊殺時間＝第一次玩家 Effect 到 DEATH，前端記錄）。

### 擁有者回報的 8 項
| # | 回報 | 原因（記錄行） | 修正 | 狀態 |
|---|---|---|---|---|
| 1 | Tab 選怪無效 | CT 3 有到，10 次都被規則以 invalid-living-target 拒絕：選的是未交戰的怪（play-1796683808-rules.log 23 起） | PlayerTarget 改走 territory-target（先交戰再設目標），保存玩家選擇，自動交戰優先選它（player-choice-target-v1，implementation_choice） | 程式與離線檢查；需點擊重測 |
| 2 | 賣東西錯格 | 商店 EventReturn 486 的賣出參數是 [2, 容器, 格]，舊碼當成 [2, 索引, 數量]；武器在兵裝庫 3500 被拒 | event_flow 依容器＋格賣出整疊（INFERRED），允許背包 0-3 與兵裝庫；RunService.ShopSell(容器, 格) | 離線（Quests.Checks 22/22）；需點擊重測 |
| 3 | 點任務只開雅雅凱且選了就關 | 沒有計畫的任務在同一毫秒 EventStart＋EventFinish；用戶端提供的是 65719（如何加入咒術士行會），不在 playable.json；Talk 目標是 layout instanceId | 65719／65880 納入；入會對話回傳 [7] 時完成 65719（不給報酬）；instanceId 解析；SwitchTalk 0x1F 走預設對話；無計畫任務改顯示 LogMessage 5784「無法顯示，尚未開放。」 | 實機量測：e19d-xq1 雅雅凱入會對話開啟並停在等待點擊（evidence/original-client/e19d-xq1-075.png）；選項與後續待點擊 |
| 4 | 以太之光共鳴沒有動作與詠唱條、城內傳送瞬間 | EventAction 19「共鳴」5 s（SHEET）；開啟本機詠唱條的封包未知（伺服器 ActorCast 對本機玩家無效，MEASURED） | 未修；列為缺口（需追 exe 的 EventAction 讀取點） | 未完成 |
| 5 | 藥水／食物瞬間生效 | Item 4551／4650 CastTimeSeconds 0（SHEET）：原版也是瞬發；藥水 Cooldowns 25 s；食物參數原本送 0 | 食物狀態 48 帶 ItemFood 列 173 為參數；藥水回復 = min(最大 HP 32%, 160)（ItemAction 1，SHEET） | 實機：e19b-own／e19d-own 物品使用被接受並送 835（滿血，回復 0） |
| 6 | 右鍵取消狀態不確定 | CT 104 有到（食物 48），前端只刪自己那份就返回，規則那份又補回 | 一律通知規則並先刪本地規則副本 | 離線檢查；需點擊重測 |
| 7 | 飛行後下不了坐騎 | 前端開了 141 飛行但規則 FlightZones 沒有，起飛被拒；自動交戰在騎乘中拉怪，規則強制下坐騎卻沒送封包給騎手；之後 CT 101 都回 not-mounted 只送 915 | 測試區也送 travel unlock-flight 給規則；not-mounted 視同已下馬並送 AC 930＋ACS 915；travel-update mounted 0 時送 AC 930；騎乘中不自動交戰 | 離線檢查；需點擊重測 |
| 8 | 怪一兩下就死 | 怪物 HP 用社群觀測值（Lv5 91）而玩家傷害約等於威力 | 新規則 original-front-monster-hp-v2（implementation_choice）：HP＝15 s × 模擬的同級單人 DPS（data/original-client/monster-hp-v2.json，Lv1-19 1111） | 實機量測（下表） |

同級單人擊殺時間（新角色 Lv1 對 140 星點栗鼠／花甲蟲，中位數）：before 為 e19-gla 與 E18 記錄（一擊或兩擊，約 0–2 s）。
| 職業 | run | 擊殺數 | 中位數 s | 範圍 |
|---|---|---|---|---|
| GLA | e19c-xgla | 13 | 12.2 | 11.8–21.8 |
| PGL | e19c-xpgl | 16 | 12.0 | 10.1–12.0 |
| THM | e19c-xthm | 13 | 10.6 | 10.0–28.9 |
| CNJ | e19c-xcnj | 10 | 12.7 | 10.0–35.2 |
| MRD | e19c-xmrd | 17 | 8.9 | 7.7–12.0（低於 10 s） |
| ACN | e19c-xacn | 13 | 10.1 | 10.0–10.5 |
| ARC | e19c-xarc | 16 | 9.6 | 9.5–12.0（略低於 10 s） |
HP 表幾乎不隨等級變化，高等級帶完整技能時會變快（模擬 Lv50 THM 約 7 s）；EXP 每分鐘約降為 1/8；群怪時 THM 偏危險。這些是後續 v3 的工作。

### 全職業量表（ActorGauge 987，gauge_wire.py 依 work/lane-gauges/gauge_wire.json 表驅動）
| 職業 | 已編碼欄位 | 實機（e19c，setlevel 階段） |
|---|---|---|
| THM/BLM | 計時 u16、星極/靈極、靈魂之心、通曉、旗標 | THM Lv1→35：靈極 ff、星極 01→03 實機送出；畫面 e19c-xthm-072.png 量表與大火焰詠唱 |
| GLA/PLD | 忠義 @2 | GLA Lv1-35 全零（職業前沒有資源） |
| MRD/WAR | 獸魂 @2 | MRD 全零 |
| CNJ/WHM | 百合計時、百合、血百合 | CNJ 全零 |
| ACN/SMN | 以太超流 @9 | ACN Lv15：@9 = 02 → 01（實機送出） |
| SCH | 以太超流 @2、妖精 @3 | 未實機 |
| ARC/BRD | 詩心 @6、靈魂之聲 @7 | ARC 全零 |
| 其他 14 職 | 零量表（缺口） | 未實機 |
登入後對所有有量表的職業送零量表（BLU、生產採集不送）。工作與特職階段（PLD/WAR/WHM/SMN/SCH/BRD）需要轉職任務，未實機。

### 其他（零輸入實機）
- 近戰：e19c-xgla 連續戰鬥 216.7 s，最長間隔 7.53 s 發生在 setlevel 測試輔助（離場再入）；e19c-xpgl 同類。
- S152：e19c-xs152 最長戰鬥 66.4 s（怪物 HP v2 之後一群很快清完，移動間隔 > 5 s 被切開），最長 GCD 間隔 10.2 s，隊友卡層回位 3 次，玩家與隊友 0 死亡；OF_PREPULL=1（e19c-xpre）最長間隔 4.1 s、prepull 6 次。
- 副本 Director（OF_DUTY=1，duty_director.py）：e19d-xdir 進沙斯塔夏溶洞 1036，用戶端回 CT 808 與 CT 801 p1 0（director 建立），聊天出現「任務開始」與副本區、畫面出現「開始！」橫幅與任務情報（e19d-xdir-090.png）；計時器、通關演出、寶箱未在已看的畫面確認。
- 天氣：預設開，InitZone 依 TC WeatherRate、每 1400 s 邊界送 233（e19c-xwea WEATHER 7 行）。
- 坐騎：解鎖清單（PlayerSetup 0x2cc＋ACS 903）、速度階段連結改編（任務完成→UnlockLink）預設開，ACS 928 實際速度選用（OF_MOUNT_SPEED）；e19c-xmnt mount accepted、MOUNTSPEED 8 行。
- 飛行：改為預設開，區域由規則的飛行狀態決定（OF_FLIGHT=0 關）；e19c-xwea 登入 flight state、ACS 165。
- 特性任務：達到等級時把 Trait.Quest 標在 503（改編），之後重送 UpdateClassInfo。
- 多人坐騎座位（OF_PILLION，e19c-f6）：auto-seat 2、seat accepted 1、dismount 2。

### 仍為選用與原因
- OF_SCENES_NEW、OF_QUEST_ALLOW_HANDOVER：入會對話已開啟，但選項回傳與交付視窗尚未經點擊證實。
- OF_DUTY：Director 開場已證實，通關／寶箱／離開畫面未確認。
- OF_DIVE、OF_PILLION、OF_PREPULL、OF_MOUNT_SPEED：數值或畫面未證實。

### 擁有者點擊清單（work/e19/Play-OwnerTest.cmd；依價值排序）
1. 咒術士行會找雅雅凱，選加入。看：是否出現完成訊息、之後能接 65880。記：選項文字與結果。
2. 接 65880 後交給可可比格。看：交付視窗按確認後是否關閉、任務是否完成、報酬是否可選。
3. 其他任務 NPC（伊拉斯馬斯、加加庫塔）：看是否出現「無法顯示，尚未開放。」而不是無聲關閉。
4. 戰鬥中按 Tab 換一隻還沒打的怪。看：下一招是否打你選的怪。記：幾秒內改打。
5. 同等級怪自動戰鬥。記：一隻怪大約幾秒打死、自己剩多少血；拉到兩三隻時是否危險。
6. 商店：賣栗鼠肉、賣柔軟毛皮、賣剛買的武器。看：賣掉的是你點的那格、整疊賣出、金錢正確。
7. 吃水煮蛋，再右鍵取消進食狀態。看：狀態有無數值、取消後不再跑回來。
8. 受傷時喝藥。看：回復量（應為最大 HP 32%，上限 160）與 25 秒冷卻。
9. 141 召喚坐騎起飛後降落，再按坐騎鍵或「下坐騎」。看：能否下坐騎；騎乘中角色不再自動拉怪。
10. 登錄新的以太之光。記：有無動作與詠唱條（目前已知沒有，記錄原版應有的樣子即可）。
11. 天氣：記錄進場時天氣與在遊戲中等待 20 分鐘左右是否變化。
12. 登出再登入。看：仍回選角、角色回到原地。
記錄方式同前：項次、看到什麼、時間；異常請截圖。

## E20（2026-12-08）：擁有者第二次點擊回報與 Batch 2

標記：MEASURED＝零輸入實機的畫面或記錄；INFERRED＝只有測試；OPEN＝未完成。所有實機都用 `work/e16/live-batch.ps1`（TESTAID 控制行，不操作鍵盤滑鼠）與每次複製的存檔。

### 擁有者八項
1. **雅雅凱交談／接任務**。原因有兩個。第一，PlayerSetup +0x87 放錯了值：該欄是首職，我們送的是經驗索引（THM 5＝ARC），用戶端因此把咒術士當成弓術士，給的是 65719 而不是 65881，Lua 走進「其他職業」分支。現在改送首職（zone_c.py、bridge_front.py、Program.cs startingJobId）。第二，SwitchTalk 現在依 Kawari 做法巢狀開啟 DefaultTalk（EventStart type 7、arg 5，scene 0 flags 0x2001）。
   - MEASURED：e20-eq1-050.png 顯示「歡迎來到咒術士行會。…」對話，雅雅凱頭上出現藍色「!」。
   - 未證實：接任務按鈕需要點擊，零輸入看不到選項結果。用戶端未點掉的對話框會擋住後面的 65881 場景。
   - MEASURED（e20-eq2-040.png、e20-eq2-078.png）：以 OF_TEST_TOWN_POS 放在雅雅凱旁（x −196, z 62.5），開關與 E20 啟動檔相同（OF_SCENES_NEW=1、OF_QUEST_ALLOW_HANDOVER=1）。送出 65881 場景 0（EventStart 721＋EventPlay 502）後，用戶端顯示雅雅凱的 65881 台詞「考慮得如何？Local Tester大人。…」，並停在等待點擊。之後的「接受」選項與加入任務日誌需要點擊，未證實。
   - 對照 e20-q1：玩家站在抵達點、離 NPC 很遠，用戶端回 710「劇情被中斷。」。
2. **狀態移除**。依 Status 表判斷（data/original-client/status-flags.json，共 4380 列）：CanStatusOff 為真，或「有益且非永久」才可移除，衰弱、瀕死等會被拒絕並重送狀態。INFERRED（bridge 煙霧測試：50/48/49/79 可移除，43/44/161 拒絕）。
3. **換區保留狀態**。FinishZoning 後強制重送狀態列表。MEASURED：e20-est-026.png 在 140 仍顯示衝刺（1m）與進食（29m）。坐騎、姿態、量表沒有另外測。
4. **商店回購**。規則端（RunService.ShopBuyback、BuybackLine）保留本次登入最近賣出的 10 疊，依賣價買回，換區時清空。窗口參數依 Kawari 格式（每列 22 個 u32），請求格式為 [3, index]，記錄行 LogMessage 1689。INFERRED（Quests.Checks e20_shop_buyback…、test_event_flow e20_gil_shop_buyback…）。MEASURED（e20-ebb-040.png）：以 TESTAID bbfake 放一列回購後，扎吉爾斯維爾德的商店窗口以 221 參數 EventPlay（op 946、1048 B）開啟，有「回購物品列表」分頁；分頁內容與實際買回需要擁有者點擊確認。這一列是前端 bbfake 直接放的，「真的賣出 → 伺服器清單 → 窗口」整條路徑只有測試（INFERRED）。
5. **飛行**。原因判定為範圍設定（INFERRED）：擁有者這次只在 140／130 遊玩，而 E19 的測試開關只開了 141。E20 啟動檔 `work/e20/Play-OwnerTest.cmd` 把 OF_FLIGHT_TEST_ZONES 擴大到全部 ARR 野外（改編，TEST AID）。MEASURED：e20-efp 換區到 140 時「FLIGHT InitZone 140 flag 0x10 SET」，open-here True。實際起飛要按跳躍，待擁有者確認。
6. **HP v3／經驗**。最大 HP 依怪物等級與 rank（1/2/5/9），玩家對有等級的怪物傷害乘 g(等級)；強擊改為 v2；經驗依怪物等級×等級差（clamp 1+0.1d，0～1.3），進食中再加 ItemFood 經驗％。離線 PacingChecks（首擊到死亡）：
   - THM 17.5 s；GLA、MRD、ARC 皆 12.5 s（都 ≥10 s）。
   - CNJ 22.5 s，超過 20 s。實機也一致（見下），所以這不是離線與實機的差異。離線檢查暫時對 CNJ 放寬到 24 s，這是標明的暫代，應改回 20 s。
   - MEASURED 實機（前端記錄，每次擊殺從上一次死亡後的第一擊算到死亡；只列玩家 Lv1 對 Lv1 怪，也就是 140 星點栗鼠／花甲蟲）：
     - THM（e20-xthm）18.4、15.7、15.7、13.4、13.1 s，全部在 10–20 s。
     - MRD（e20-xmrd）13.1、13.8、12.0、12.0、11.4 s，全部 ≥10 s。
     - ARC（e20-xarc）13.1、14.6、12.0、10.1、12.2 s，全部 ≥10 s。
     - CNJ（e20-xcnj）23.2、20.1、20.2、15.1、15.4 s。**未達標**：5 次中 3 次超過 20 s。
   - 同一等級的擊殺越來越快，因為每發傷害逐步上升（MEASURED：CNJ 巨岩 140 → 168 → 204 → 240，THM 冰結 180 → 259）。原因未查明（OPEN）：rules 記錄沒有局內技能選擇的行，MonsterLevelScale 也不看經驗值。所以最慢的是每次的第一隻。
   - CNJ 的原因：巨岩 140 對 1400 HP 要 10 發，每發約 2.6 s；THM 冰結 180，只要 8 發。下一步要在 CNJ 的輸出規則改一次（例如 Lv1 基礎輸出或 HP 依職業分配），然後重跑 PacingChecks、xcnj，並把離線上限改回 20 s。
   - 玩家升到 Lv2 後打 Lv1 怪：MRD 9.0–10.0 s。這是高於怪物等級，不在 ≥10 s 規則內。
7. **自然回復與脫戰**。
   - MEASURED（e20-erg）：脫戰後每 3 s HP +297（2970 的 10%），594 → 2970 共 8 次。MP 8400 → 9400 → 10000。戰鬥中 HP +1%（INFERRED，PacingChecks）。擁有者要求的戰鬥中 MP +200 沒有另加：MP 仍照職業規則（例如 THM 的星極火／靈極冰），以免和職業資源重複計算。這是 implementation_choice，列為缺口，等擁有者決定。
   - MEASURED：進出戰鬥兩邊都送 Conditions 792（byte0 0x02 → 0x00），並清空仇恨列表。
   - INFERRED（沒有實機畫面）：怪物脫離後回原位並回滿 HP（沿用 Disengage），戰鬥音樂隨 792 停止。
8. **死亡**。
   - MEASURED：倒下用 AC 14＋SetMode 2；3 s 後出現用戶端自己的「陷入無法戰鬥狀態。要傳送到返回點嗎？」（e20-edr）。
   - MEASURED：設定返回點後送 ACS 507（REFERENCE），對話框顯示「目前返回點：烏爾達哈現世回廊」（e20b-edh-048）。
   - MEASURED：用戶端「確定」＝CT 200 arg 8，零輸入時用 TESTAID `test death-return` 代替。之後回到烏爾達哈以太之光，HP 2970 滿、衰弱 43 圖示（e20c-edh-087）。
   - MEASURED（e20-erz）：隊友白魔 11 s 內施放復活（cnj.raise），玩家站起並得到衰弱 43（改編：自動接受復活，沒有出現接受對話框）。
   - INFERRED：玩家倒下時怪物脫離（沿用 Disengage），沒有單獨的實機畫面。
   - 衰弱期間再次倒下會改成瀕死 44。衰弱長度 100 s 為 INFERRED，能力值懲罰未實作。
   - MEASURED（e20b-edr）：沒有設定返回點時，確定後原地站起（暫代；原版的預設返回點未實作）。
   - OPEN：耐久損失（改編）、副本內死亡回到起點、無返回點時的預設返回點（Kawari 依起始城給 8/2/9）。

### Batch 範圍 A–H
- **A**：物品冷卻改送 ACS 16 {58, 0, 2500}（藥水 25 s，HQ −10%），INFERRED。藥水回復量為 min(32% 最大 HP, 160)，已與 ItemAction 一致。食物 4650（ItemFood 173）：重複進食時延長，上限為從現在起兩倍時長；EXP +3% 已計入規則。暴擊／耐力／直擊 +1 沒有對應的戰鬥數值，屬缺口。登錄以太之光的詠唱、碎片 scene 3、以太網 VFX 為 OPEN。
- **B**：見第 6 項。
- **C**：已合併 lane-batch2-prep：npcs 181/182/183、playable.json 增至 24 筆、guild-join-results、quest-kills、territories-supplement、corrections；check_enemy_names 檢查 1902 個名稱，0 問題。181–183 的服務（TERRITORY_MAP、碰撞）與新角色開場城為 OPEN。
- **D**：`_available` 不再提供需要未支援能力的任務（SUPPORTED_CAPABILITIES）。其餘能力（領取物品、報酬選擇、任務戰鬥、表情等）為 OPEN。
- **E**：用武器換職為 OPEN（ClientInventory.EquipInto 仍拒絕他職武器）。
- **F**：副本名稱空白、計時器、寶箱為 OPEN。
- **G**：S152 卡頓為 OPEN（沿用 E19 的 10.2 s）。
- **H**：本次發現並修正的缺口：
  - 返回點欄位空白：補送 ACS 507。
  - 死亡返回時 Int32/Int64 例外：已修正，並改為不會卡住。
  - 返回後 HP 顯示 0。
  - 回城後衰弱圖示消失：改由前端暫存顯示。

### 仍是選用開關與原因
- OF_SCENES_NEW、OF_QUEST_ALLOW_HANDOVER：接任務與交付的按鈕結果需要點擊確認。
- OF_FLIGHT_TEST_ZONES：TEST AID，正式開放要依飛行任務。
- OF_DUTY：通關與寶箱畫面未確認。
- OF_DIVE、OF_PILLION、OF_PREPULL、OF_MOUNT_SPEED：同 E19。
- 新增的預設開功能都可關閉：OF_NATURAL_REGEN、OF_DEATH_RETURN、OF_NATIVE_DEATH、OF_COMBAT_COND、OF_HOMEPOINT_ACS、OF_STATUS_OFF_GATE、OF_ITEM_RECAST、OF_SWITCHTALK_NEST、OF_MONSTER_HP=v2。

### 擁有者點擊清單（啟動 `work/e20/Play-OwnerTest.cmd`；一次遊玩依序做完）
1. 咒術士行會找雅雅凱。看：頭上是否有「!」、交談是否顯示接待台詞、能否接「咒術士」任務（65881）並在任務日誌看到。記：選項文字。
2. 接著完成 65881 回報。看：完成訊息、報酬、等級經驗。
3. 開衝刺、吃水煮蛋或 4650 後走出城或換區。看：圖示是否保留、剩餘時間是否連續。
4. 再吃一次同一種食物。看：時間是否延長，且最多 60 分鐘。右鍵取消衝刺或進食：本作允許（有益且非永久的狀態）；右鍵取消衰弱：本作拒絕。請記下原版是否相同。
5. 喝藥（4551）。看：冷卻 25 秒是否顯示在物品上、回復量是否為 min(32%, 160)。
6. 商店：賣一疊物品，再打開「回購」分頁買回。看：清單、價格（與賣價相同）、金錢與背包。換區後清單應清空。
7. 在 140 西薩納蘭召喚坐騎後按跳躍起飛（E20 啟動檔已開放所有 ARR 野外）。看：能否飛、能否降落。
8. 同等級怪：記錄一隻打多久（目標 10–20 秒），斧術士、弓術士也請各打一次（目標 ≥10 秒）。
9. 打完一場後站著不動。看：HP/MP 每 3 秒回 10%、戰鬥音樂是否停止、怪物是否回原位並回滿。
10. 在以太之光選「設為返回點」，然後讓自己被怪打倒。看：對話框顯示的返回點名稱；按「確定」後是否回到該以太之光、HP 是否滿、是否有「衰弱」。
11. 招募有治療職的隊友（白魔或幻術士）再被打倒。看：隊友是否復活你、你是否站起、是否有衰弱；如果原版會出現接受復活的對話框，請記下差異。
12. 不在戰鬥中時，衰弱期間再倒一次。看：是否變成「瀕死」。
13. E19 仍待點擊：交付視窗（65880 → 可可比格）、其他任務 NPC 的「尚未開放」訊息、Tab 換目標、登出再登入回原地、天氣變化。

記錄方式同前：項次、看到什麼、時間；有異常請截圖。

### 證據
- 結果頁：work/e20/live-batch-result*.md。
- 畫面：evidence/original-client/e20-eq1-*、e20-eq2-*、e20-q1-*、e20-est-*、e20-erg-*、e20-edr-*、e20-erz-*、e20-efp-*、e20-ebb-*、e20-x{thm,cnj,mrd,arc}-*、e20b-edr/edh-*、e20c-edh-*。
- 批次結果：live-batch-result.md、-b、-c、-d、-2（ebb、q1、x 四職）、-3（eq2）；每批結束 0 監聽、0 遊戲行程、0 非迴路連線。
- 記錄：work/original-client-run/logs/e20*-stdout.log 與 *-rules.log。
- 離線節奏：work/e20/pace/run2.log。
- 套件：work/e20/suites2/logs/summary.txt（程式凍結後重跑，同時沒有其他實機或建置在跑）。
  - .NET 全部 exit 0：Combat、Runs、JobEngine、JobQuests、Domain、Server、golden、rotation、roles、starters、Items、Travel、Duty、selftest。
  - Quests 原本 exit 1：只有 catalog 筆數檢查仍寫 20，合併後是 24。改成 24 後重跑為 23/23（run-Quests-2.log），其中 e20_shop_buyback… 以名稱 PASS。
  - Python 有 5 個檔案失敗，原因都是 E20 的刻意改動，不是程式錯誤：
    - test_zone_c、test_charamake、test_e17_flight：PlayerSetup +0x87 改成首職。golden 只允許這一個位元組不同。
    - test_event_hooks：SwitchTalk 改成巢狀開啟。
    - test_bridge：預設改成原地站起，E7 的重新生成路徑改在 OF_NATIVE_DEATH=0 下測。
  - 更新後重跑：zone_c 47/47、charamake 48/48、flight 63/63、event_hooks 22/22、bridge 60/60、event_flow 62/62、e20_front 22/22。
  - `sh work/original-front-build.sh test`：BUILD OK、SELFTEST 50/50（work/e20/front-build-final.log）。

# E21（2026-12-08）：E20 未完項、擁有者 2026-12-08 指示（原版 HP 公式、查證優先）、換職、任務零點擊、點擊路線

標記：MEASURED＝零輸入實機的畫面或記錄；INFERRED＝只有離線測試；OPEN＝未完成；改編＝查過來源仍找不到，自行決定。所有實機都用 `work/e16/live-batch.ps1`（TESTAID 控制行，不操作鍵盤滑鼠），每次複製存檔。查證來源見 `work/lane-research/answers.md`（研究線；T1 本機表／exe、T3 社群公式、T4 模擬器）。

## E21.1 結果一覽（MEASURED／INFERRED／OPEN）

### 零輸入實機證據

實機批次的結果在 work/e21/live-batch-result-1.md 至 -4.md（批次 1–4）。以下 MEASURED 指零輸入實機的記錄或畫面，不是擁有者遊玩。

批次腳本曾有一個缺陷：只清除固定清單裡的環境變數。所以同一批次中，後面的 run 繼承了前面設的 OF_STORE*／OF_AETHERNET_FX：
- 批次 2：eat 之後的 run；
- 批次 3：estore 之後的 ecc、xthm。

這個缺陷已修正，現在每個 run 前會清掉所有 OF_*。上列 run 的結論不受影響，因為它們量的項目和這些開關無關。

| 項目 | 結果 | 證據 |
|---|---|---|
| 65881 任務追蹤 | 接受、seq1、三種討伐目標、seq255 都出現在追蹤欄 | e21-eq3 frames、front `UpdateQuest` |
| 65881 回報場景 4 | 先 setpos 到可可布奇旁，對話正常播放（「看來你已經消滅所有敵人了。…歡迎你加入咒術士行會。」），沒有被 0x39 中斷。之後注入的 710（scene 4 [1]）只讓前端送出 EventFinish，規則沒有收到 quest-op complete，任務沒有完成（OPEN：報酬選擇要點擊） | e21-eq4-1796727864 frame 44 |
| 城內 HP | Lv6 咒術士城內與野外同為原版公式值。舊表 129，新表 106。100／1000 佔位已消失 | e21-eq4 frame 35；e21-est-1796726815（商城 run）frame 96 顯示 HP 106 |
| 行會入會 → 換職 | 雅雅凱入會（questop 測試輔助）→ 419；兵裝庫換幻術士武器 → THM→CNJ，原地重載 | e21-ecc rules `TIMELINE class-change CNJ Lv1 (weapon)`。只量到 THM→CNJ 方向。換回 THM 時，測試輔助 `invtest equip 2055` 找不到物品，因為背包鏡像不含兵裝庫 3500。這是測試輔助的缺口，CNJ→THM 由擁有者點擊（C2） |
| 以太之光共鳴 | 詠唱條「共鳴」出現；484 通知 → 「習得'傳送'」與「到達了乙太之光！」 | e21-eat frame 29、58 |
| 傳送網 | 9→35 到 131，有出發／抵達橫幅 | e21-eat frame 90 |
| 陣亡耐久 | 倒地時已裝備的裝備耐久 −2% | e21-edr rules `TIMELINE ko durability -2% on equipped gear` |
| 衰弱 | 返回後掛上衰弱 43（100 s） | e21-edr rules `death weakness status=43` |
| 商城購買（chat 測試輔助） | 5000 戰利水晶入包；`store buy` 四件成功，收據 1946 的參數順序正確（「用戰利水晶×200交換了凱特西娃娃×1」） | e21-est-1796726815（商城 run）frame 96 聊天欄 |
| 商城解鎖 | 使用物品後，用戶端自己印出解鎖訊息（ACS 271／945／41／903）。第二份被拒，物品留在背包 | 同上：「學會了呼叫寵物的技能「凱特西娃娃」」「學會了經典眼鏡」「學會了新的情感動作「對拳」」「學會了呼叫坐騎的技能「古卜」」、紅字「已習得，無法再次獲得。」 |
| 寵物召喚 | CT 102 → AC 270，寵物出現在角色旁 | e21-est-1796726815（商城 run）frame 96 |
| 寵物換區重送（E21 補的缺口） | 傳送網到 131 後，FinishZoning 時重送 AC 270，寵物仍在 | e21-est-1796726815（商城 run）frame 116、front `STORE minion 4 re-sent after FinishZoning` |
| 樂譜購買 | 被規則拒絕：「held: no orchestrion player object on this route」 | front `STORE buy 23333 -> refused` |
| `store open`（M2） | **否**：用戶端以 710 回 handler 0xB0014 scene 3、錯誤 0x40，立即結束，試穿視窗沒有開。原因「不在床邊」是推測（INFERRED） | e21-est-1796726815 front `IPC#38 op=710 hex=14000b0003004000…` |
| 選項 B 修補（M1） | 啟動時寫入 | `launch-patches.log` |

### 離線檢查（INFERRED，沒有在實機量過的部分）

**原版 HP v3**
- 規則 original-front-player-hp-v3，資料在 data/original-client/level-health.json。
- 擁有者提供的官方攻略截圖（Lv90 白魔：HP 3538、VIT 406）重現了 xiv-gear-planner 那一套數值：floor(3000×105/100) + floor((406−390)×24.3) = 3538。
- 因此採用 planner 的 Lv50 LevelHP 1400。akhmorning 的 Lv50 是 1700，與已驗證的那套在唯一重疊的等級上不一致。所以 Lv1–49 保留 akhmorning 的曲線形狀，整體乘 1400/1700。這一步是 INFERRED，理由寫在 level-health.json `disagreement`。
- 錨點：THM Lv1 70、Lv6 106、Lv10 129、Lv44 987、Lv50 1276；GLA Lv1 92、Lv50 1820。
- 檢查：e21_player_hp_lv90_whm_official_screenshot_vector_3538 PASS。
- 截圖的 STR／DEX／INT 減去「等級 MAIN×職業係數」後，每個種族都還剩正的餘數（3–20），無法只靠種族解釋。可能是魔晶石，或 7.x 的基礎值不同。這項列 OPEN。
- 這項屬性檢查對 16 個種族都成立，所以分不出種族，只證明基礎值沒有超過截圖。

**能力值管線（擁有者 2026-12-08「裝備加成什麼的記得也要確認」）**
- 規則 original-front-player-stats-v1，程式在 src/Reimagined.Server/PlayerStatPipeline.cs。輸入：
  - 等級 MAIN×ClassJob 係數 + 種族差值（TC 表）；
  - 已裝備物品的 BaseParam，HQ 加上 BaseParamSpecial；
  - 武器傷害、物理／魔法防禦；
  - 食物（比例與上限，HQ 欄）。
- 輸出：
  - 最大 HP：以裸裝參考 HP 縮放受到的傷害，所以裝備或食物的耐力是真的增加存活力；
  - 輸出倍率：原版 fATK×fWD×fDET×暴擊直擊期望值，除以該等級最佳武器的參考值；
  - 物理／魔法受傷倍率：1−floor(15×防禦/DIV)%；
  - GCD 係數（只回報）。
- 結果以 `stats` 訊息送到前端，換成 PlayerStats 337，角色視窗顯示規則的數字。換裝（inv-op）、食物、等級變化都會即時重算。
- 檢查 e21_player_stat_pipeline_starter_gear_equip_hq_and_food PASS。內容：
  - Lv6 THM 起始杖（魔法傷害 8）+ 人族上衣：HP 106、防禦 11／魔防 20、輸出 ×0.855（低於「Lv6 最佳武器」）；
  - 耐力裝備使 HP 上升，參考 HP 不變；
  - 更好的武器使輸出上升，HQ 加傷害；
  - 食物 173：耐力 +1、暴擊 +2、直擊 +1。
- 起始裝備來自本機 TC 資料，沒有自造：ClassJob.ItemStartingWeapon 加上種族的 starterClothes（StarterGear.cs）。
- 實機（MEASURED）：
  - 批次 3：store read 回傳 tuple 被拒，錯誤 `Store reads must return a class`。已修正為回傳物品 id。
  - 批次 4（e21-est2 rules）：`TIMELINE player-stats ... THM/44/1/2055/2983/3520/3296/3750 HP 987 WD 8 output x0.4874 taken phys x0.98 mag x0.97`。這個存檔是 Lv44 咒術士，仍拿 Lv1 起始杖，所以輸出只有參考值的 49%。這是原版公式的直接結果：等級高但沒換武器，傷害就低。擁有者的存檔若也是這樣，戰鬥會比 E20 慢一倍。
  - 同批次的 PlayerStats 封包仍是只看等級的值：stats 在區域建立前送到，前端當時沒送出。已改成 FinishZoning 時送出，實機見 E21.3。
- 詠唱速度在封包裡維持基準值：用戶端自己用它算詠唱時間，而規則的 GCD 不讀它。

**怪物 HP v5**
- 擁有者指示「既然有觀測到的數值那就使用吧」：F = 1，直接使用觀測值，不再乘改編係數。
- 舊的 F 保留在 `e20F` 欄。

**擊殺時間（目標 (a)）**
- 計算（PacingChecks `e21_owner_target_a_kill_time_estimate…`）：以 E20 實機量測換算，觀測 HP（F = 1），能力值管線，裝備用 starter-and-progression recommended 套裝（IC），計入特性 技能效果提高（TC Trait：Lv20 +10%、Lv40 +30%）。

  | 等級 | THM | CNJ |
  |---|---|---|
  | Lv1 | 3.8 s | 4.2 s |
  | Lv10 | 10.0 s | 10.7 s |
  | Lv20 | 10.8 s | 11.3 s |
  | Lv30 | 16.4 s | 17.3 s |
  | Lv40 | 20.9 s | 21.0 s |
  | Lv50 | 13.3 s | 14.1 s |

- 對照擁有者「約 10 秒、別差太多」：
  - Lv10–20 符合；
  - Lv1 偏快（觀測 HP 只有 44）；
  - Lv30–40 偏慢（16–21 s）；
  - 裝備落後時更慢（Lv44 拿起始杖，輸出只有 ×0.49）。
- 擁有者指示直接使用觀測值，所以沒有加 HP 改編係數。
- **上表已由 E21.3 取代**：擁有者 2026-12-08 說明了校準基準，怪物 HP 也拿掉了 E20 的 kit 係數。見 E21.3。
- 實機（MEASURED，e21-xthm 批次 3，F = 1，當時管線未生效）：Lv1–2 每隻（含走位）5.3–6.3 s。
- 離線 pacing：

  | 等級 | 怪物 HP | THM | CNJ | GLA／MRD／ARC |
  |---|---|---|---|---|
  | Lv5 | 90 | 7.5 s | 7.5 s | 6.5 s |
  | Lv10 | 190 | 12.5 s | 15.0 s | 10.0 s |

- pacing 視窗：E21.3 改為只校準咒術士（3–6 次詠唱），其他職業只標示不合理的結果。

**2.0 主線結束等級（目標 (b)）**
- 計算檔：work/e21/msq-exp/msq_exp.py、gap.py。
- 任務經驗公式：floor(ExpFactor × ParamGrow.ScaledQuestXP × QuestExpModifier / 100)。
  - 欄位是 TC ParamGrow 第 6、14 欄（T1）。
  - 用兩個公開數值驗證，完全相符（T3 consolegameswiki，Quests.Checks `e21_quest_exp_original_formula_matches_published_rewards`）：
    - 65564「前往烤餅練兵所」Lv4：1,040；
    - 66057「逃離中央堡」Lv46：25,300。
- 計算結果：

  | 項目 | 經驗值 |
  |---|---|
  | 三城路線到 70058「超越幻想，究極武器」的任務經驗 | 約 2.03M |
  | 必經的 12 個副本／討伐戰 | 0.59M |
  | 主線本身要求的 54–60 隻討伐 | 0.046M |
  | 合計 | 約 2.66M |

  - 副本經驗取 InstanceContent.InstanceClearExp（T1）。BossExp 各欄加總正好等於它，所以視為它的拆分，不再另加（INFERRED）。

- 結果 **Lv46**，未達擁有者「約 50、不低於 50」的目標。缺約 925k 原版經驗，等於 660 隻同級怪（倍率 1）。
- 依擁有者規則加入改編 **original-front-mob-exp-factor-v1：怪物經驗 ×3**（FieldMonsterHpV3.MobExpFactor，OF_MOB_EXP_FACTOR 可改）。計算（gap.py 3 N）：

  | 每任務順路打的怪 | 結束等級 |
  |---|---|
  | 1 隻 | Lv48 |
  | 2 隻（全程約 390 隻） | Lv50 |
  | 3 隻 | Lv51 |
  | 4 隻 | Lv53 |

  擁有者的上限是「最多高 2–3 級」，所以每任務最多約打 4 隻。
- 本作伺服器的 DutyHost 目前不發副本通關經驗。在補上之前，實際結束等級會比上表低約 1 級（OPEN）。
- 規則端的任務經驗改成同一公式，換算成本作經驗單位（original-front-quest-exp-v1，data/original-client/quests/quest-exp.json）。OF_QUEST_EXP_V0=1 可回到舊的 IC-QEXP-1。
- 實機沒有走完整個主線，所以「實際結束等級」是 OPEN。

**其他離線項目**

| 項目 | 規則或結果 |
|---|---|
| Return | 900 s 冷卻；陣亡返回不受影響。OF_RETURN_RECAST=0 關閉 |
| 食物 | 走同一條能力值管線 |
| OF_PREGRANT | 只在 state/original-client-runs 副本生效 |
| 陣亡耐久 | 每次倒地 −2%，OF_KO_DURABILITY=0 關閉 |
| 商城合併 | ClientStore／RunService.Store／StoreHost、tests/Reimagined.Store.Checks、store_flow.py、前端掛鉤 |
| 商城檢查 | Store.Checks 23/23、test_store_flow 60/60、test_store_hooks 26/26 |
| 商城擊殺階級 | 現在由怪物最大 HP ÷ 該等級 hp-v3 基準取得（1–9），原本固定 1 |

### OPEN（照影響排序）

| # | 項目 | 狀態 |
|---|---|---|
| 1 | 任務對話零輸入 | 注入 EventReturn 後的場景會被用戶端以 0x35 立即結束。e21-eq4 在 seq255 回報場景得到 0x39（距離太遠），因為存檔位置蓋過了 OF_TEST_TOWN_POS，setpos 也沒有執行。報酬選擇、過場、任務戰、情感動作、交付都要擁有者點擊（click-session B 節） |
| 2 | 開場 181／182／183 | 規則沒有這三張地圖的城鎮資料：`territory not served: 182`（e21-eop）。要先補城鎮 pops／exits 資料 |
| 3 | 旅館（三城旅館房間＋床、衣櫥、鈴） | 原版試穿是從旅館床進入。本路線不在床邊時用戶端拒絕（0x40）。要提供三個旅館房間與床／衣櫥／鈴事件，美容師髮型與樂譜播放也靠這個 |
| 4 | 副本名稱、計時、寶箱實機（F） | 未量 |
| 5 | S152 卡頓（G） | 未量 |
| 6 | 復活確認封包 | 沒找到，仍是自動接受（改編） |
| 7 | GCD 依詠唱速度 | 規則 GCD 未讀；封包維持基準值 |
| 8 | 物理職業的傷害特性 | TC Trait 沒有同名列，未建模 |
| 8b | 副本通關經驗 | DutyHost 未發 |
| 9 | ItemLevel／BaseParam 上限 | 未套用 |
| 10 | 商城的擁有者點擊與量測 | 貨幣視窗是否列出戰利水晶（M4）、試穿視窗按購買送出 0xF100（C1）、髮型（需要美容師）、樂譜（需要播放物件）、郵件顯示（沒找到 TC 封包） |
| 11 | Lv90 截圖的 STR／DEX／INT 餘數 | 無法解釋（見上） |

## E21.3 批次 4–9 結果、擁有者說明、商城網頁、坐騎技能

實機批次結果在 work/e21/live-batch-result-4.md 至 -9.md。以下 MEASURED 一律是零輸入實機，不是擁有者遊玩。

### 擁有者說明（2026-12-08）與傷害、HP 校準

擁有者的說明：
- 「約 10 秒」的記憶來自咒術士：同級怪大約 4 次詠唱（每次約 2.5 s，加上冷卻略多）。
- 其他職業在原版可能更快，這沒有問題。
- 裝備或技能加成造成的傷害上升是正常的，不要調掉。

依此做的改動：
- **怪物 HP v5 去掉 E20 的 kit 係數。** 原本 Lv20–39 乘 1.1、Lv40 以上乘 1.3，是 E20 為了讓擊殺時間持平的暫時係數（work/lane-batch2-prep/out/hp-v3.md 第 6 節）。
  - 現在直接用觀測值：Lv20 420、Lv30 780、Lv40 1600、Lv50 2590。
  - 舊值保留在 `e20Kit` 欄，產生器是 work/e21/gen_original_scale.py。
- **PacingChecks 的判準改了：**
  - 咒術士用原版公式校準。次數 = ceil(觀測 HP ÷ (威力 × 原版每威力傷害 k))，接受 3–6 次，Lv1 接受 2 次。
    - 威力：Lv34 以下 180；Lv35 起以星極火 3 的 180×1.8 計。這是現行職業指南的數值，舊版本是 INFERRED。
  - 其他職業只回報，判準是「不能一擊、不能 10 次以上」。
  - 實測 pacing 中，咒術士要 4.5–13.5 s，其他職業要 1–30 s。CNJ 24 s 的暫時上限已經移除。
- 公式結果（離線，裝備為 starter-and-progression recommended 套裝）：

  | 等級 | 怪物 HP | THM 次數 | CNJ 次數（Stone 140） |
  |---|---|---|---|
  | 1 | 40 | 2 | 3 |
  | 10 | 190 | 5 | 7 |
  | 20 | 420 | 6 | 8 |
  | 30 | 780 | **9** | **11** |
  | 40 | 1600 | 6 | **14** |
  | 50 | 2590 | 4 | **10** |

  - HP 欄是 Health() 四捨五入到 10 之後的值（觀測 44 → 40、192 → 190）。
  - **E21.4 取代本表**：抽選取消後改用原版技能組重算（THM 火焰在星極火中、CNJ Lv18 起 Stone II 190），見 E21.4。
  - 標記（當時檢查 `e21_owner_target_a…` FAIL；E21.4 重算後 THM 全部在 2–6 次內，檢查通過）：
    - THM Lv30 要 9 次，看起來不對。原版每威力傷害 k 在 Lv20→30 只增加 1.24 倍，HP 卻增加 1.86 倍。Lv1–49 的 LevelMain／DIV 和 recommended 裝備都是 INFERRED，是第一嫌疑。
    - CNJ Lv30–50 要 10–14 次，也看起來不對。只算了 Stone 140，沒有算 Stone II、Aero 持續傷害與幻術士的特性。
  - 這兩項列為 OPEN，沒有用係數蓋掉。
- **實機 Lv1 傷害與公式相符（MEASURED e21-xthm-1796728137）**：
  - 公式是 Blizzard 180 × k 0.115 = 20.7，實機第一發 21。
  - 每隻 2 次詠唱，從第一擊到擊殺約 2.5 s。
- **同一場傷害逐步上升，是正當來源，不是缺陷。**
  - 實機傷害序列是 21→23→25→30。
  - 原因是 Roguelike 抽選：`draft offer … took thm.blizzard`（兩次），之後是 frost_prism、frugal_formula、quick_incantation（rules 記錄）。
  - 期間戰鬥角色的等級固定在進場等級：CombatWorld 的 PermanentLevel 只在進場時設定。

### 能力值（PlayerStats）實機

- 換職時（MEASURED e21-ecc-1796729175）：`STATS PlayerStats sent (FinishZoning): CNJ Lv1 HP=70 STR=12 … Defense=38 MagicDefense=68`。
- 登入時：
  - 修正前，stats 在 zone 連線建立前就到了，被丟掉。
  - 修正內容：Link 保留最後一筆 stats，zone 連線接上時交給它；規則收到 `ready` 時也重新送出。
  - 修正後（MEASURED e21-estore2 批次 9）：`STATS held until FinishZoning` → `PlayerStats sent (FinishZoning): THM Lv6 HP=106 STR=12 DEX=24 VIT=25 INT=31 MND=17 …`。
- 角色畫面的 HP 106 與管線一致（e21-store-page frame 21）。

### 商城（store lane 第 8、9 節合併）

| 項目 | 結果 |
|---|---|
| 第 8 節：InclusionShop 頁面注入 P0 | **MEASURED**：launch-patches.log 列出 0x1fcdec0 與 0x1f561bf；5 個頁面由 build_store_pages.py 產生，map 與頁面 hash 相符 |
| 第 8 節：開啟視窗 P2 | **MEASURED 失敗**：EventStart＋EventPlay（handler 0x3A000C）送出後 17 ms，用戶端回 710「scene 1 error 0x40」，視窗沒有開（e21-store-page frame 21）。<br>原因與 store lane 的靜態分析一致（INFERRED）：handler 沒有註冊。 |
| 第 8 節：兩個候選修法 | 都沒有量。<br>(i) 隱藏的 EventNpc：本前端目前不能生成伺服器端 EventNpc（沒有 objKind 3 的生成封包）。<br>列 3801098 的 TC ENpcBase 有 7 列，例如 1005244、1003964 安古斯特。我們提供的地圖裡只有 1003964，在 145 的任務圖層，平常不會載入。<br>(ii) 註冊路徑：未找到。 |
| 第 8 節：副作用 | 狼印戰績 3801098 的分頁 63–67 會顯示我們的分頁（OF_STORE_PAGE=1 時）。要避免，需改用沒有商店使用的分類列；改產生器時一併處理 |
| 第 9 節：網頁商城 W0 | **MEASURED**：`STORE web on http://127.0.0.1:17480/s/<token>/`，只綁 127.0.0.1；跑完後 17480 沒有監聽 |
| 第 9 節：W3 購買（真的 HTTP 請求，經同一套檢查；測試輔助 webbuy，沒有開瀏覽器） | **MEASURED**（e21-store-web）：<br>• 12066 → 「用戰利水晶×200交換了卡邦庫爾-橄欖石×1。」，背包 835、遊戲聊天欄同樣的收據（frame 55），餘額 3300→3100；<br>• 已有的 6165／6002 → 1269；<br>• 三隻 1000 的坐騎成功；<br>• 第四隻 → 5282「無法進行交換，所持道具不足。」，餘額 100 |
| 1269 的物品名 | 遊戲聊天欄顯示「已習得 ，無法再次獲得。」，沒有物品名。<br>已修正：store_flow 為 1268／1269 補上物品參數。未實機確認 |
| W1（官方網站／資訊中心選單）、W2（`store web` 開瀏覽器）、W4（登出） | 零輸入不做：會在擁有者桌面開瀏覽器。列入點擊清單 J14–J16 |
| 物品 12066 名稱 | 讀表沒有錯：TC Item 12066 第 9 欄 Name 本身是「」。<換行>人工製作的卡邦庫爾…」，第 8 欄說明則停在「…卡邦庫爾-橄欖石」。這是 TC 文字資料本身的錯位。<br>修正：build_web_data.py 遇到 Name 含 SeString 巨集時改用第 0 欄 Singular「卡邦庫爾-橄欖石」，並在 catalogue.json 記錄來源 |
| 檢查 | test_store_page ALL PASS、test_store_web ALL PASS、test_store_flow 0 failed、test_store_hooks 26/26。<br>check_page_hooks：**更正**，先前寫的「21 PASS、2 FAIL」不對。lane 已把檢查改成接受已合併的檔案，E21.4 在目前的樹上重跑：31 PASS、ALL PASS |

**第 10 節：遊戲內覆蓋層（OF_STORE_OVERLAY，預設關）**
- 做法：系統 Edge 以 app 模式開啟，放在 Job 物件裡，owner 設為遊戲視窗。overlay-ping.exe 是本機用 Windows 內建 csc 編出來的（新製，6656 B，不進 Git），WebURL 列改成指向它。
- 檢查：
  - test_store_overlay 25/26；
  - 失敗的一項是「Edge 標題列被量到並裁掉」：這次量到的邊距是 (0,0,0,0)，dpi 288，屬外觀問題，記為 OPEN；
  - test_store_web ALL PASS、test_store_page ALL PASS；
  - check_page_hooks：E21.4 重跑 31 PASS、ALL PASS（見上表更正）。
- 實機：沒有做（零輸入下覆蓋層不會出現在前景）。見 E21.4 的 OPEN。

開關（預設全關）：OF_STORE、OF_STORE_FITTING_PATCH、OF_STORE_CURRENCY、OF_STORE_PAGE、OF_STORE_PAGE_MENU、OF_STORE_WEB、OF_STORE_OVERLAY、OF_STORE_MAIL。
- 網頁商城不受 P2 影響，在 P2 解決前是商城的主要入口。
- MainCommand 改名沒有出貨，因為 cave 沒找到。

### 坐騎技能（擁有者 2026-12-08）

- **資料**：data/original-client/mounts/mount-actions.json，產生器 work/e21/mounts/gen_mount_actions.py，說明 work/e21/mounts/NOTES.md。
  - 欄位都對到 EXH index：Mount 第 38 欄 → MountAction Action0–5 → Action。
  - TC 名稱照錄。
  - 另含 RideBGM（BGM 路徑）、ExtraSeats、旗標、取得來源與證據。
- **數量**：
  - 324 個有名稱的坐騎，60 個有技能（其中 52 個可取得），共 117 個不同的 Action。
  - 大多是 ActionCategory 12 坐騎；103／128 是 4，147／149 是 8。
- **取得來源**：

  | 坐騎 | 來源 |
  |---|---|
  | 1 專屬陸行鳥 | 任務 66236–66238 → 物品 6001 → ItemAction 1322 |
  | 4 古卜（噴嚏） | 商城 |
  | 6 魔導裝甲 | 主線 70058 → 物品 6008 |
  | 233 真月魔導鯨 | 8 人座 |

  有 196 個坐騎的取得途徑未查明，其中 29 個有技能可取得。
- **實作**：bridge `_mount_action`。
  - 騎乘時，473 type 1 且是坐騎技能的請求，不送去戰鬥規則。
  - 回應是騎手發出的 Effect：動畫 = action id、無效果項、0.6 s 鎖定。有詠唱時間的先送 ActorCast。
  - 冷卻依 cooldown group 與 Recast100ms。
  - 不屬於目前坐騎的技能、冷卻中的技能，回 ACS 700。
  - OF_MOUNT_ACTIONS=0 可關閉。
  - 請求形狀是 INFERRED（Sapphire／Kawari 都走一般 action 路徑），回應形狀是 REFERENCE。
- **檢查**：test_mount_actions.py 12/12。
- **實機（MEASURED e21-emact；畫面在 E21.4 看過）**：
  - 「MEASURED」只指封包與規則記錄。技能動畫在取樣畫面中沒有看到（見 E21.4）。
  - 坐騎 1、4、233、6 都能騎上、下來，Mount 814 送出。
  - 古卜 2437 噴嚏 → Effect；2 s 後再按 → 冷卻拒絕。
  - 魔導裝甲 2434 魔導加農砲、2435 魔導光子砲 → Effect。
  - 騎魔導裝甲時用 2437 → 拒絕。
  - mountact 是測試輔助，等同解碼後的 473。真正按坐騎熱鍵列時用戶端送什麼，列入點擊清單 G5。
- **沒有驗證的部分**：
  - 坐騎音樂：沒有送任何封包，推測由用戶端依 RideBGM 自己播放，見點擊清單 G6。
  - 騎乘中可用的情感動作：Emote 的旗標是參考值，見 G7。
  - 地面目標技能（2434 等）可能走 117，目前也接受。
  - travel/mounts.json 的 canFly 取自 IsAirborne，是錯的。E21.4 已改成 FlyingCondition ≠ 0（見 E21.4）。

### OPEN 更新（照影響排序，取代 E21.1 的表）

| # | 項目 |
|---|---|
| 1 | 任務場景 0x35／0x39 與報酬完成（零輸入無法完成） |
| 2 | 開場 181–183 的城鎮資料 |
| 3 | 三城旅館房間＋床／衣櫥／鈴事件（試穿、美容師、樂譜都靠它） |
| 4 | 商城 InclusionShop 的 handler 註冊（P2），以及 3801098 的副作用 |
| 5 | THM Lv30／CNJ Lv30–50 的公式次數偏多：LevelMain／DIV（Lv1–49 INFERRED）、recommended 裝備、CNJ 技能組 |
| 6 | 副本實機與 DutyHost 通關經驗 |
| 7 | S152 卡頓 |
| 8 | 復活確認封包 |
| 9 | GCD 依詠唱速度 |
| 10 | 物理職業的傷害特性 |
| 11 | ItemLevel／BaseParam 上限 |
| 12 | 商城：貨幣視窗、0xF100、髮型、樂譜、郵件、W1 選單列號 |
| 13 | 坐騎技能：實際請求形狀、坐騎音樂、可飛旗標、196 個未查明來源 |
| 14 | Lv90 截圖屬性餘數 |


## E21.4 Roguelike 抽選取消、原版技能組、quest-wire、商城定價、坐騎資料（2026-12-08）

以下 MEASURED 是零輸入實機或離線檢查，不是擁有者遊玩。

### 擁有者設計變更：抽選取消，只剩自動循環（AGENTS.md 2026-12-08）

做法：
- `RunService.OriginalKitRuns`（原版用戶端路線預設開；`OF_FIELD_DRAFT=1` 只供參考 run 回到舊抽選）。開啟時，野外與 Roguelike run 一律帶「原版技能組」：
  - 該職業在目前等級、已完成職業任務下擁有的技能：資料庫中有 Action 來源的 Active／Evolution 技能（等級＝MinPermanentLevel，任務＝RequiredQuestId），加上原本就自動給的核心與職能技能。
  - 不給 Passive／Relic／Enhancement（抽選專用），等級一律 1，沒有欄位上限。
  - Evolution 只在原版也會取代時移除前一招（例：Thunder → Thunder III、Stone → Stone II）。火炎 IV／冰結 IV 在原版不取代，資料加 `originalKeepsReplaced: true`。
  - 沒有抽選：不產生 offer、不自動選、王與中場不加抽選次數。
- 場內升級立刻學會新技能（`RefreshOriginalKit`）：提高 run 的等級與任務集合後重給技能組；`CombatWorld.SyncLoadout` 允許原版技能組的角色等級上升。
- 完成職業任務後（quest-op complete）也重給一次，例如 65886 崩潰。
- 聊天欄：每次升級若有新技能，顯示 `original kit at LvN: … learned (no draft)`。
- AI 隊友走同一個 RunService，所以同樣是原版技能組、同樣不抽選。

保留但停用（歷史參考，不刪）：
- 抽選程式（GenerateOffers、SelectAbility、PlayerDownAndProgress 的自動選取迴圈、FieldWorlds 隊友的自動選取迴圈）仍在，只是原版技能組的 run 不會有 offer，迴圈不執行。
- 抽選相關的檢查（Runs.Checks、Combat.Checks、JobSim golden 等）仍在預設關閉的路徑上執行，沒有標成停用：它們測的是 `OriginalKitRuns=false` 的歷史行為。
- 抽選被動（frost_prism、frugal_formula、quick_incantation 等）資料仍在，但原版技能組不會給。

檢查：
- Server.Checks 新增 `e21_original_kit_by_level_and_quest_no_draft_offers_level_up_teaches_at_once`：THM Lv1 只有冰結；Lv10 有火炎、雷電、移轉、Addle、Sleep，沒有冰結 II／崩潰；沒有被動與等級 >1；CNJ Lv20 Stone II 取代 Stone；場內 EXP 不產生 offer；跨過 Lv12 立即學會冰結 II；Lv2 立即學會火炎。PASS。
- 技能組與 TC 表比對（MEASURED-static，data/jobs/generated/<job>/actions.json，Lv1–50 本職／基礎職／職能、玩家技能）：
  - THM：表 16 個、技能組 16 個，完全一致（等級與解鎖任務 65886 崩潰、65889 魔法護盾都相同）。
  - CNJ：表 15 個、技能組 14 個；缺 7571 營救（Lv48 職能）。列為 OPEN。
- 實機 e21-ekit-1796734626（MEASURED，work/e21/live-batch-result-10.md）：
  - `RULES kit mode: original kit (no draft)`；`draft offer` 0 行。
  - 場內升級：`level 1 -> 2 (THM)` → `original kit at Lv2: thm.fire learned`，之後實際施放 action 141 火炎；Lv4 學會移轉；setlevel 12 後學會 Addle、Sleep、冰結 II、雷電。
  - 傷害不再一發比一發高：冰結 20–21、星極火中的火炎 28–29（= ×1.4），之後雷電 9–13。
  - 每隻怪（ENGAGE 分段，Lv1–5 怪 HP 40–90）：2–4 次詠唱。
  - 每次升級後 PlayerStats 隨即送出，等級相符（`THM Lv2 HP=81` … `Lv5 HP=99`）。E21 待辦 3（場內升級的 STAT_OVERRIDE）因此已解決：MEASURED。
- 自我測試 50/50。原本「單人時量表出現靈極冰」改為「出現星極火或靈極冰」，因為現在火炎與冰結都有、開場可能先進星極火。以 40 秒單人跑一次（診斷用）：AF1 → AF2 → UI2 → AF2，也就是有回到靈極冰回魔。

### 自動循環（最佳輸出）

- 現在的規劃器只會選角色擁有的技能：`Decision.cs` 以 `actor.Abilities.ContainsKey` 且等級足夠為前提。原版技能組之後，可選的就是原版技能。
- 協調者交來的循環規格：physical-dps 與 tanks-healers 兩組（work/lane-rotations/*/rotations.json＋notes.md）已收到，**還沒有接進規劃器**。casters 組尚未到。這是下一步，列為 OPEN。

### 和原版不同之處（逐項）

| 項目 | 處理 |
|---|---|
| 抽選、抽選被動、技能等級 | 原版路線移除（上節） |
| 詠唱中移動以 45% 速度繼續（thm.elemental_aspects movementPolicy「V3.1 Roguelike adaptation … not native」） | 原版路線改為移動中斷詠唱、移動中不能開始詠唱（`FieldWorlds.OriginalCastMovement`，`OF_MOVING_HARDCAST=1` 可回復）。自我測試中隊友照常施放（PASS）。隊友實戰中因移動被中斷的次數未量：OPEN |
| CNJ 輸出 ×1.25（field-output-parity.json，E21 為了 10–20 s 擊殺加的 implementation_choice） | 原版路線改為預設關（`OF_CLASS_PARITY=1` 才開）；PacingChecks 同步關閉 |
| 星極火火炎 ×1.4／1.6／1.8、靈極冰、Maim and Mend +10%／+30%（thm.damage_mastery Lv20／40）、Firestarter 40% | 與原版相同，保留 |
| 可能重複計算：PlayerStatPipeline 的 k 含特性（trait-damage.json），Casting 又乘 damage_mastery | 未查證，OPEN（Lv20 以上才有影響） |
| 怪物經驗 ×3、衰弱 ×0.75、商城、Return 冷卻 | 擁有者同意的改編，保留 |
| 戰鬥中 MP +200／3 s（沒有自己 MP 規則的職業） | 原版也有戰鬥中回魔，數值 INFERRED，保留 |
| 過殺保留（elemental-overkill-guard-v1） | AI 行為 implementation_choice，保留 |

### 擊殺次數（抽選關閉後）

- PacingChecks 的 FieldWorlds 設定與主機相同（原版技能組、移動中斷詠唱、CNJ 係數關閉），並逐場數玩家自己的技能命中（不含自動攻擊與 DoT 跳傷）。
- MEASURED（離線規則模擬，Western Thanalan 140 的真實配置）：THM Lv5 3 次、4.98 s；THM Lv10 5 次、11.5 s；CNJ（×1.25 關閉後，全套件）Lv5 4 次、11.5 s；Lv10 7 次、19.0 s。THM 檢查：2–6 次。
- 公式（INFERRED，只到 Lv50 的估算）：THM 用火炎在星極火中的威力（AF1 ×1.4、Lv20 起 AF2 ×1.6、Lv35 起 AF3 ×1.8），CNJ Lv18 起 Stone II 190：

  | 等級 | 怪物 HP | THM 次數 | CNJ 次數 |
  |---|---|---|---|
  | 1 | 40 | 2 | 3 |
  | 10 | 190 | 4 | 7 |
  | 20 | 420 | 4 | 6 |
  | 30 | 780 | 6 | 9 |
  | 40 | 1600 | 6 | **11** |
  | 50 | 2590 | 4 | 7 |

  - Lv20 以上沒有實測，不算校準通過。CNJ Lv40 11 次列為 OPEN（非 THM 只回報）。

### quest-wire（work/lane-wf/quest-wire/verified.md）

- P1：guild join 的答案是 YesNo 的布林 1；`result 7` 是呼叫序號。guild-join-results.json 加上 `resultMeaning` 與說明。
- P2：先看 status（≠0 一律結束、不送規則），再去掉 Quest handler 回傳尾端兩個值。
- P3：測試輔助 `travel evreturn` 對 Quest handler 補兩個 0，並依數量選 710／486。
- P4：一般對話場景的回傳非空時，只有 Yes（[1]）才前進（event_flow 與 SceneRun 都改）。
- P5：報酬場景 params[0]==1 才完成、params[1] 是選擇：原本就是這樣，未改。
- P6（城內顯示任務經驗）：沒有做，OPEN。
- E21.1 e21-eq3 的推進應改標為「0x35 假推進」：本文件未重寫該表，在此更正。
- 測試資料改成真實封包形狀：test_event_flow 62/62、test_scene_flow 55/55、test_e3 77/77、test_e19_front 20/20、test_event_packets 92/92、test_event_hooks 23/23。

### 商城定價（work/e21/pricing/REPORT.md）

- 產生器：tools/store/build_catalogue.py（由 store-impl 版本改出）。換算：水晶 = round(USD×41.67/10)×10，最低 10，錨點 $24 坐騎 = 1000（implementation_choice）。服裝以套裝價 ÷ 件數。
- 移出販售（正常遊玩可得）65 件：ingame-reward 52、pvp-reward 13（寵物 37、坐騎 18、情感動作 3、臉部配件 7）。臉部配件因此沒有商品。
- 宣傳、典藏版、序號、合作活動等非商城物品：照分類平均價販售，標 `sell-gift`。
- 無法對到價格的 15 件以分類平均價販售並標 `priceUnresolved`（服裝 11：2633、2637、2962、3279、3743、3744、14983、15935、17470、21033、21034；情感動作 24225、28610；寵物 47960；坐騎 6002）。
- 40384 Garlond GL-IS：$37 → 1540。永結同心三件：8701 $10 → 420、8702 $10 → 420、23999 $20 → 830。
- 12066 名稱：產生器在 Name 欄錯位時改用 Singular「卡邦庫爾-橄欖石」，記在 `nameFallbacks`。
- 結果：販售 638（上架 551，髮型 15＋樂譜 72 仍保留不賣），套裝 214，全目錄 152220 → 163710。中位數：服裝 150、坐騎 1000、寵物 250、情感動作 290。
- 重建：store-pages（分頁 63 服裝 7 頁、64 坐騎、65 寵物 2 頁、66 情感動作）與 store-web/data.json（--no-icons，沿用已匯出的圖示）。
- 檢查：Store.Checks 23/23（數量改成新值；臉部配件不再有商品，相關項目改為有商品時才檢查；報價改比對該坐騎的實價；12066 依 nameFallbacks 檢查）、test_store_page ALL PASS（預設頁面目錄改為 store-pages 優先）、test_store_web ALL PASS、test_store_flow 0 failed、test_store_hooks 26/26、test_store_host ALL PASS、test_store_overlay 25/26（Edge 標題列邊距，OPEN）。
- check_page_hooks 31 PASS：它的沙盒複製的是 lane 舊的 drop catalogue，所以**不涵蓋新價格**。

### 坐騎

- travel/mounts.json 的 canFly 改為 FlyingCondition ≠ 0（exe Mount+0x44；verified.md MS）。可取得坐騎 316 個都可飛（原值是 IsAirborne 的 92 個，保留成 `isAirborne`）。產生器 tools/original-client/travel/build_travel_data.py 同步修正。實機路線原本就用 flight-e17.json（同一規則），所以只影響 `OF_FLIGHT=0` 時的 TravelCatalog。
- 座位：表上 305／11／7／1，與檔案一致（未改）。
- 坐騎技能 id（69 個）與職業技能組的 Action id（170 個）沒有交集（MEASURED-static）。
- e21-emact 畫面：
  - frame 50（古卜，2437 噴嚏之後）：熱鍵列換成坐騎列（「特」一格）。
  - frame 88（魔導裝甲，2434 之後）：仍是職業熱鍵列，沒有換成坐騎列。OPEN。
  - 兩者都沒看到技能動畫。

### 仍未做（明確列為缺口）

| 項目 | 狀態 |
|---|---|
| event-entry cave（0xb68051 → 0xb45e00）：商城 P2 與系統選單 | 未做 |
| 副本 ACS 100 移到 PlayerSpawn 之後、寶箱封包欄位 | 未做 |
| store-host 的 proxy sink 與非 loopback 量測；V1–V5／H1–H2 實機 | 未做。覆蓋層與 store-host 不放進擁有者點擊路線（J17–J19 標「非 loopback 未量」） |
| 復活提示（status 148、CT 200／205）、S152 導航修補 | 未做 |
| quest P6 | 未做 |
| 循環規格接入規劃器 | 未做 |
| CNJ 7571 營救 | 技能組缺 |


### 全套件（work/e21/suites，沒有任何實機程序時執行）

- 48 項 exit 0：Combat、Runs、JobEngine、JobQuests、Domain、Server（含原版技能組與 pacing）、golden、rotation、roles、starters、Items、Quests、Duty、Store、OriginalFront 自我測試，以及各 python 測試、check_travel_data、check_duty_data。
- 3 項非 0，處理後：
  - Travel 29/30 → 30/30。三項是 canFly 修正後舊預期（「34 不能飛」「地面坐騎 mount-cannot-fly」）改成表上的值；另一項「沒有返回點」是 E20/E21 的預設返回點（起始城市）之後就過時的預期，改成接受（換回舊 mounts.json 重跑確認這項本來就失敗）。
  - test_charamake 47/48 → 48/48：城內 HP 改為該角色等級表的值（E21 原版 HP）後，舊預期「預設值」過時。
  - test_store_overlay 25/26：Edge 標題列邊距，OPEN（同 E21.3）。
- 新增欄位 `RunState.OriginalKit` 為 false 時不寫入存檔：Runs 的「真實存檔遷移」檢查一度因此失敗，改為省略後通過，既有存檔、收據與 golden 不變。
- 主機重建：BUILD OK、自我測試 50/50。

## E22 循環規格接入規劃器、原版極限技規則、S152 導航修補、quest P6（2026-12-08）

標示：MEASURED＝零輸入實機記錄；MEASURED-static＝離線規則模擬或靜態比對；INFERRED＝推論；OPEN＝未完成。沒有擁有者點擊，沒有任何項目算「可玩」。

### 1. 循環規格驅動自動循環（玩家與 AI 相同）

- 來源：work/lane-rotations/derive/derived-rotations.json（derive lane；完整模擬職業 GLA、PLD、MRD、CNJ、PGL、LNC、ARC、THM、BLM，其餘 partial）。
- 轉換層：`tools/job_audit/spec_rotations.py` → `data/jobs/spec-rotations/<job>.json`（19 個引擎職業），丟棄項目逐條記在 `evidence/jobs/spec-rotation-coverage.json`。
  - 條件轉成引擎詞彙：gauge（星極火、靈極冰、靈極心、通曉、悖論、星靈）、proc（雷雲、火苗、猛者）、afford、DoT 剩餘秒數、mp、target.ttk、enemies.near；認不得的條件整條丟棄並記錄。
  - 可用性與 `JobDefinition.CanUseClassSkill` 相同（基礎職業的技能要在 allowedSkillIds 裡）。基礎職業 Lv30 起帶進階職業的區間（ACN 固定對 SMN）。
  - 2026-12-08 14:08 derive 更新後重新產生（ACN／SMN／ARC／BRD／MRD／WAR 等條目數變動）。
  - derive v2（version 2.0.0，15:20，630 區間，職業模組依技能說明與特性文字建出）：轉換層新增
    - PGL／MNK 的 gauge:FORM（0 無、1 魔猿、2 盜龍、3 猛虎）轉成引擎的身形狀態（==2 → 盜龍身形 present；<=1 → 盜龍與猛虎都 absent）。
    - 引擎沒有模擬的模組量表與狀態（ACN 以太超流 AETHERFLOW、PGL 震腳 PB、盜龍功力等）一律當 0／不存在：在 0 時成立的條件拿掉，需要非 0 的條目丟棄。逐職業列在 coverage 的 `assumedZeroGauges`。
    - 以行動名命名的 DoT（毒咬箭）對到施放它的引擎技能；鷹眼（status 3861）對到引擎的 HawksEye。
    - 結果（≤Lv50 只剩「技能不在引擎資料裡」與 LNC／DRG 的 `combo.step.hitN`（未支援）兩類丟棄）：PGL 保留 368、ARC 348、ACN 91（v2 的 ACN 以召喚獸與以太超流為主，引擎沒有，所以多數條目丟棄，回到 E21 規劃器）。
    - BLM 的 `ui_order_variants`（靈極冰回魔先後）：沒有選，用預設清單；我們的伺服器決定 MP，實機量不到（INFERRED）。
    - v2 在批次 2 執行中途裝上（15:3x）：批次 2 的 pacn／plnc／prog 用 v2，之前的用 v1。Server pacing 0 failed（含 PGL 身形循環）。
- 規劃器：`src/Reimagined.Combat/SpecRotation.cs`。每個區間依情況選清單：周圍 5 m 敵人數達 aoeMinTargets 用 AoE；單人打非首領用 solo；其他用 st。條目要「擁有（等級＋職業任務）、就緒、射程內、條件成立」才會施放。GCD 沒有可用條目時，允許一個能力技插入（derive 模擬的同一規則），再沒有才回到 E21 規劃器。治療的補血／復活、坦克的職責、內丹仍然優先。
- 開關：`OF_SPEC_ROTATION=0` 回到 E21 規劃器。預設開，記錄 `RULES rotation mode: spec rotations (data/jobs/spec-rotations)`。
- 修正：
  - CNJ 7571 營救（healer.rescue，Lv48，icon 890，把 30 m 內一名隊友拉到身邊，冷卻 120 秒）。MEASURED-static：CNJ Lv48 技能組含此技。用戶端動作是否同步：OPEN（點擊清單 L2）。
  - 特性重複計算：PlayerStatPipeline 的 k 已含 THM／BLM 特性，Casting 又乘 damage_mastery。改為輸出係數去掉特性（只算一次）。MEASURED-static（檢查 e22_spec…）。
  - 同一 Action 對應多個技能（7538 插言＝tank.interject／gla.interject，7531 鐵壁同理）：用戶端的請求改為對到角色自己擁有的那一個。e22-pgla2 實測（MEASURED）：Lv30 GLA 的 8 次插言被規則端回「ability-not-acquired」，每次卡住 GCD 5.5 秒。修正後離線檢查通過；實機待批次 2。
- 未照協調者原文做的部分：partial 職業（SCH、ROG、NIN、ACN、SMN 的部分區間）沿用 derive 的 partial 清單，沒有改用攻略規格＋guide-differences。理由：引擎技能資料同樣沒有那些未模擬的機制，換成攻略清單也無法執行。DRG、DRK、MCH 的攻略缺陷因此不影響（使用 derive 清單）。
- 星極火／靈極冰回魔順序：引擎先給靈極冰層數再回 MP（Casting.cs）。TC 特性 296 說明文字無法判斷先後；我們的伺服器決定 MP，實機無法量。INFERRED，保留。
- 動畫鎖 0.6 s、連擊 30 s：引擎預設值，未另外量。INFERRED。

### 2. 擊殺節奏

離線矩陣（MEASURED-static，`Server.Checks matrix` → work/e22/pacing/matrix-spec.tsv；每級裝 starter-and-progression.json 的推薦裝；怪物 HP v5：40／190／420／780／1600／2590；技能命中次數／首擊到死亡秒數）：

| 職業 | Lv1 | Lv10 | Lv20 | Lv30 | Lv40 | Lv50 |
|---|---|---|---|---|---|---|
| THM | 2／2.5 | 4／9.5 | 4／7.5 | 6／12.5 | 6／12.0 | 4／7.0 |
| CNJ | 3／5.0 | 7／16.5 | 5／10.0 | 8／17.5 | 8／17.5 | 6／14.0 |
| GLA | 2／2.5 | 4／7.5 | 4／7.5 | 4／9.5 | 7／15.0 | 4／5.0 |
| MRD | 2／2.5 | 4／7.5 | 4／7.5 | 5／10.0 | 7／15.5 | 4／9.5 |
| PGL | 2／2.5 | 3／6.5 | 3／6.5 | 5／10.0 | 7／15.0 | 4／7.5 |
| LNC | 2／2.5 | 4／7.5 | 4／7.5 | 5／10.0 | 7／15.5 | 5／12.5 |
| ARC | 2／2.5 | 4／9.5 | 6／7.5 | 7／12.5 | 11／17.5 | 8／12.5 |
| ACN | 2／2.5 | 4／5.0 | 4／5.0 | 5／10.0 | 6／12.5 | 4／5.0 |
| ROG | 2／2.5 | 4／7.5 | 4／6.5 | 6／10.0 | 8／17.5 | 6／10.0 |

- 校準（協調者）：THM Lv1–4 2–3 次、Lv5–7 4 次（9.5 s）、Lv8–15 5–6 次（12–14.5 s）。矩陣 THM 符合；CNJ Lv10／30／40 偏慢（7–8 次），非 THM 只回報。
- 公式估計（E21 表）仍說 CNJ Lv40 要 11 次；模擬（含自動攻擊與 DoT）是 8 次。
- 實機批次 1（MEASURED，work/e22/live-batch-result-1.md，零輸入；**起始武器，沒有換推薦裝**）：
  - THM：Lv1–4 每隻 2 次冰結、2.6–2.9 s（13 隻）；Lv10 打 Lv9 土元精 6 次、13.4 s（冰結、雷電、火炎 ×3…）。
  - CNJ：Lv1–3 每隻 3 次飛石、5.3–5.6 s（9 隻）；Lv10 11 次、27.5 s。
  - GLA：Lv1–4 1.5–2 次、1.9–2.6 s（16 隻）；Lv10 5–6 次、10.5–13.7 s（先鋒劍／暴亂劍交替）。
  - 153 的 Lv20／30／40／50（setlevel＋goto level）：每段只有 0–1 隻擊殺，起始武器 WD 8 時 THM Lv20 11–12 次／28–31 s、CNJ Lv20 15 次／37 s、GLA Lv20 9 次／38 s。這是「起始武器」的情況，不是校準條件。
  - 所有畫面都是黑的（螢幕關閉、`-NoKeepDisplayOn`，依零輸入規則不喚醒）。證據只有記錄。
- 測試輔助 `OF_TEST_GEAR=level`（只限 state/original-client-runs）：setlevel 之後能力值改用該等級推薦裝計算（用戶端裝備畫面不變），記錄 `TEST AID OF_TEST_GEAR level: …`。live-batch 的 18 個 p* 執行都加上。批次 2 結果見下方 2b。
- Lv2–4 的 THM 只用冰結：規格的 Lv2–3 區間只在「沒有星極火也沒有靈極冰」時開火炎，冰結會一直維持靈極冰。與 derive 模擬相同（oracle 2 次），不是錯誤。

- 怪物重生到剛釋放的生成索引：e22-pthm1（批次 2，MEASURED）在 goto level 後，m140.3927737 從索引 49 刪除、0.48 s 後以新 id 再生成到索引 49，之後用戶端對這個目標一次請求都沒送（47 個 intent 逾時，70 s 沒有傷害）。前端改為剛釋放的索引休息 3 s 才再用（INDEX_COOL_S，implementation_choice；原因 INFERRED）。test_bridge 61/61。
- 用戶端不肯對某個目標送請求（e22-pcnj2 MEASURED：m153.2299756 花蠅群，38 s 內 8 次 client-refused-target，唯一的交戰怪，沒有傷害；原因未知，可能是用戶端的視線或距離）：同一隻 40 s 內被拒 3 次就解除交戰並 3 分鐘不再拉（`TIMELINE disengage-client-refused`，implementation_choice）。自我測試檢查。
- 為避免這個測試輔助造成的問題，批次 3 改成每個等級一次執行（OF_PREGRANT setlevel N，進野外前就設定），不在執行中 setlevel。

### 3. 極限技（原版規則；擁有者 2026-12-08：只在副本內）

- `CombatRules.OriginalLimitBreak`：未滿 4 人 0 條（derive lb-pets「Availability rule」：量表要 4 人以上，T1 HowToPage 240–243＋T3）、4–7 人 2 條、8 人 3 條；量表只隨時間增加（每 3 秒輕型 180、滿編 220，T3），不從傷害增加。
- 原版用戶端路線的野外（`OriginalCastMovement` 或 spec 開啟時）`LimitBreakArea=false`：沒有量表、不能用極限技。
- 依副本類型的條數（迷宮：打最終首領時加第 2 條；討伐／大型任務：一開始 3 條；聯盟：每個首領加第 3 條）、檢查點歸零、LB1／LB2 依職能共用、LB3 每職業不同、Action id 決定動畫與鏡頭：都需要副本戰鬥世界，OPEN。量表顯示可能是 ActorControl 505（靜態推測，未測）。
- 副本內極限技：OPEN。原因：DutyHost 沒有副本的戰鬥世界（怪物與首領未生成），也沒有已知的量表封包（work/e22/lb-pet-wire/findings.md：exe 有 `_LimitBreak`、`LimitBreakGaugeDisp` addon 字串，opcode 未知）。
- 每職業極限技 Action id（MEASURED-static，limit-breaks.json 對 ClassJob 28–30 欄）：引擎目前只有 THM／BLM 的 203／204（BLM 另有 205）有效果資料；其他職業的極限技沒有處理器（`limit-break-effect-unimplemented`）。等 derive 的 availability rule 到了再實作。

### 4. S152 導航（work/lane-wf/our-code-review/verified.md）

| 修補 | 做法 | 狀態 |
|---|---|---|
| P1 記住走不過的段 | 卡住的段（起點 2.5 m、終點 1.5 m 內）記 120 s；側移失敗且重新規劃又是同一段時立即停止；漫遊目標第一段是已知卡住段時拒絕 | 已做；自我測試 SegmentMatches；實機未量 |
| P1b 直走判定比高度 | DirectlyWalkable 抵達時高度差 ≤0.8 m | 已做 |
| P2 部分路徑用 3D 距離 | TryFindPathToward 的最近點改 3D；沒有加高度門檻 | 已做（maxEdgeDrop 未做） |
| P3 接近冷卻只對同一隻 | 10 s 只擋同一隻怪；換怪不等；施法或進入射程時清除 | 已做；自我測試 ApproachAllowed |
| P6 預熱 | 漫遊目標 40 m 以上時，以落地點預熱該格地圖 | 已做 |
| P7 隊友不掉落 | SetMoveInput 加 noDrop（只在兩個隊友呼叫點），一步掉超過 3 m 就拒絕並停步（事件 `move-drop-refused`） | 已做；未量 |
| P16 untouched 清理 | 每次 Approach 清掉已不在交戰中的；脫戰時全部清空 | 已做 |
| P4、P5、P8–P15、P17–P19 | 未做 | OPEN |

目標（連續 ≥120 s、停頓 ≤3.6 s）需要 152 的組隊實機重跑：OPEN。

### 5. quest P6（城內顯示任務經驗）

- quest-op complete 後立即送 `level` 訊息（城內也送），記錄 `TIMELINE level-shown after quest: …`。實機未量（點擊清單 B4）。

### 6. 其他項目（未做，照原優先序）

| 項目 | 狀態 |
|---|---|
| 0x35 場景串接、換區場景、報酬選擇、交付、行會答覆、attune 步驟、跳過過場、任務戰鬥、情感動作 | OPEN |
| 各城前 10 個主線＋Lv1–15 職業任務、181／182／183 開場 | OPEN |
| event-entry cave（商城 P2、系統選單）、商城 W0–W4／V1–V5／H1／H2、旅館 | OPEN |
| 副本通關經驗 | 已做（工程）：InstanceContent（T1）的 InstanceClearExp 每次通關給目前職業（沙斯塔夏 23500、塔姆・塔拉 24500、銅鈴 30300；討伐戰只有 FinalBossExp 174／1170）。data/original-client/duties/clear-exp.json，work/e22/duty-exp/findings.md。攻略站列出的是表值的 4/3 倍，來源不明（INF），未套用。自我測試檢查 23500 與 level 訊息；實機未量（OF_DUTY=1，點擊清單 I2） |
| 復活提示（OF_RAISE_PROMPT=1，預設關） | 已做（前端）：隊友復活倒下的玩家時，不再立刻站起；給玩家狀態 148 復活（來源＝施法隊友），用戶端應顯示「要接受〈名字〉的救助嗎？」（exe 解析 MS，work/lane-wf/attune-raise/first-pass.md (7)）。CT 200 {5} 接受 → 原生站起；CT 205 拒絕或 60 s 到期（INF）→ 拿掉 148，回到返回對話框。test_e19_front 23/23。零輸入實機 eraise 只能證明 148 有送出（畫面黑、無點擊）；接受／拒絕要擁有者點擊（點擊清單 F6b）。規則端在接受前已讓玩家站起（不同步），列為 OPEN |
| 副本 ACS 100、寶箱、計時、離開、全滅、副本陣亡返回 | OPEN |
| 寵物（14 種機制、陸行鳥、Trust） | OPEN（pets.json 已收到，未接） |
| attune 詠唱／訊息／水晶場景 3、坐騎熱鍵列（魔導裝甲）、坐騎音樂、MountSpeed | OPEN |
| 前 30 分鐘巡查 | OPEN |

### 2b. 實機批次 2（MEASURED 記錄；零輸入；`OF_TEST_GEAR=level`；work/e22/live-batch-result-2.md）

每隻：技能命中次數（不含自動攻擊與 DoT）／首擊到死亡秒數（rules 記錄＋lobby 的 E3 DEATH；分析 scratchpad pace.py）。畫面全黑（螢幕關閉），證據只有記錄。

| 職業 | Lv1–4 | Lv10 | Lv20 | Lv30 | Lv40 |
|---|---|---|---|---|---|
| THM | 2／2.7–2.8 | —（索引重用，見上） | 5／11.8 | 6／16.7 | — |
| CNJ | — | 6／14.6 | 6.5／14.5 | — | 7.5／18.4 |
| GLA | — | 2.3／3.5 | 4／7.9 | 4／8.7 | 6／14.0 |
| MRD | — | 3.2／6.4 | 4／9.0 | 5／11.0 | 6／13.4 |
| PGL | — | 3.3／9.8 | 4／13.0 | 5.5／18.6 | 7／26.5 |
| LNC | 1–1.8／0.9–2.5 | — | 5／10.5 | 6／13.2* | 6.5／14.8* |
| ARC | — | 3.7／7.6 | 6／14.5 | 7.5／16.2 | 11.5／26.4 |
| ACN | — | 4.3／9.8 | 5／9.6 | 5.5／11.1* | 5.7／14.2* |
| ROG | OPEN | OPEN | OPEN | OPEN | OPEN |

- \* 這兩格在任務鎖（下面第 7 節）之前量的：當時 lnc.lance_charge（65975）、acn.ruin_ii（65997）不需要任務。現在的建置沒完成任務就不會有這些技能，所以數字只代表鎖之前。
- pacn1／plnc1／prog 以外的批次 1 執行用 derive v1，之後的用 v2（批次 2 中途換上；只跑節奏檢查驗證過，0 失敗）。
- ROG 沒有實機資料：TESTAID 建角被規則拒絕（`ClassJob 29 is not a starting class (CharaMakeClassEquip)`，符合原版：ROG 不能在建角時選），兩次執行都以 THM 進場、EFFECT player=0。結果表上 e22-prog1／prog2 兩列**不是 ROG 的執行**。ROG 只有離線矩陣。要量 ROG 需要先用其他職業加入雙劍師行會再換武器（OPEN）。

### 7. 任務才給的技能（original-quest-lock-v1；協調者 2026-12-08，例：忍者天地人由「影隱忍法帖」取得）

- 規則：TC Action 表有 UnlockLink（Quest 列）的技能，只有那個任務完成後才擁有。來源是已安裝 TC 的 Action.UnlockLink（data/jobs/generated/&lt;job&gt;/actions.json `sheet.unlockLink`），每個職業都用同一條規則，不是手寫清單。
- `JobData.ApplyQuestLocks`：載入時，每個目錄技能用第一個來源 Action 查表，有 UnlockLink 就填入 RequiredQuestId；手寫資料和表不同、或手寫了表上沒有的任務鎖，就拒絕載入。原本手寫的 38 個全部和表一致，新增 20 個（war.equilibrium、war.raw_intuition、whm.tetragrammaton、whm.asylum、whm.assize、whm.thin_air、mnk.rockbreaker、mnk.four_point_fury、lnc.piercing_talon、lnc.lance_charge、drg.jump、drg.doom_spike、drg.dragonfire_dive、rog.throwing_dagger、rog.mug、acn.ruin_ii、smn.painflare、sch.adloquium、sch.succor、sch.lustrate）。
- 交叉核對：work/lane-jobquests/out/unlock-rules.json 的 questGrantedActions（Action.UnlockLink＋Quest.ActionReward，非 BLU 151 個）全部與表的任務相同，沒有不一致。表上有、lane 檔沒列的 30 個（忍術的各遁術、技巧舞步結束等衍生動作）也都解析到 Quest 列（status ok）。
- 任務完成的來源：原本只認規則端職業任務鏈（UnlockFlags `jobquest.N`）。原版用戶端路線完成的任務在 ClientQuests.Completed，以前不算數（所以原版路線上完成任務也學不到）；現在兩者都算。
- 循環規格：derive 的清單和 oracle 數字假設技能都已擁有（derived-rotations.json 沒有任務欄位）。鎖由翻譯器加：tools/job_audit/spec_rotations.py 在每個任務鎖技能的條目加 `questLock`，載入時檢查它等於能力的 RequiredQuestId（`E-spec-quest-lock`）。規劃器照常跳過沒擁有的條目，下一條或舊策略接手。
- 清單（每職業 Lv1–100）：evidence/jobs/quest-locked-actions.json（197 列、181 個不同 Action；其中 58 個目錄能力已被鎖，其餘列為「目錄裡還沒有這個技能」）。天地人 7403（Lv70，68488 影隱忍法帖）在清單上，但目錄還沒有天地人能力，所以目前只是記錄、沒有可擋的對象。值得注意：龍炎昇 Lv92 連到 Lv50 任務 66608、魔紋重置 Lv96 連到 Lv52 任務 67215、腐穢黑暗 Lv86 連到 Lv52 任務 67596（表上如此）。
- 檢查（Server.Checks pacing，`e22_quest_locked_actions_every_job_sheet_unlocklink_owned_only_after_quest`）：列舉全部任務鎖動作；每個可用職業在 Lv100 沒有任務時不合格、有任務時合格（70 組）；每個規則能建立的職業做出真的原版技能組，沒有任務時一個鎖住的技能都沒有，QuestGrant 全部任務後重新整理就有；ROG Lv20 奪取；ACN Lv30 規格只列中毀滅，沒任務時跳過、改用毀滅，有任務後用中毀滅。
- **缺口（排第一）**：57 個擋住目錄技能的任務，原版路線可玩的任務資料（data/original-client/quests/playable.json）一個都沒有；44 個在 class-*.json（只有資料，沒有接上），13 個（BLM 58／60／70、BRD 52–60、WHM 52–60、WAR 56／58）兩處都沒有。也就是說在原版路線上，這些技能目前拿不到；測試只能用 `OF_QUEST_TEST_AID=1` 的 quest-grant。JobQuests.cs 的「鎖住技能」列表仍只看 UnlockFlags。

### 8. 青魔道士（BLU）：暫緩

- 協調者 2026-12-08：研究線正在寫 work/lane-blu/blu-spec.md；在那之前不實作也不開放。BLU 不在目錄裡（JobData 對 limited job 報錯），所以不能被選為職業、換武器也換不到（WeaponClassChangeTarget 只認目錄職業）、也不能被招募為隊友。檢查有斷言目錄沒有 BLU。任務鎖清單排除 BLU 的 125 個動作。
- work/lane-blu/blu-spec.md 已完成（124 法術、假面狂歡 T1 敵人表、10.3 節通用的怪物狀態免疫模型）。本批不實作 BLU。擁有者決定（改編）：AI 隊友在青魔的模仿與人數條件上算玩家；青魔紀錄之後以一般職業隊友做。BLU 依賴 2.0 主線完成（解鎖任務 68728 在 70058 之後），排在主線與副本之後。實作順序照 blu-spec 第 12 節：解除 JobData 限制（上限 80）→ 法術表與學習狀態 → 狀態／免疫層（10.3，所有職業的控制技也要）→ 教學掛鉤（74/124 教學怪未放置）→ 技能組儲存與介面 → 法術效果 → 圖騰商店與成就 → 假面狂歡 → 青魔紀錄 → 自動化。
- 本批沒有改動任何控制技（睡眠、沉靜、掃腿、下踢、插言、止步）的規劃；之後碰到時要套用 10.3 的免疫模型（每怪免疫旗標、首領／FATE 首領／S 怪對即死、暈眩、睡眠、止步、加重、減速免疫，T3/INF；等級規則 T1）。目前的 ControlImmuneUntil（暈眩時間 ×4）是標記過的改編。

### 9. 副本通關經驗修正

- 自我測試發現 E22 的通關經驗其實沒有發出：原版路線進副本時野外的 run 仍開著，GrantCareerExperience 因 `career-change-during-run` 拒絕。改用新的 `RunService.GrantDutyClearExperience`（允許野外 run 中，升級時重新整理原版技能組）。`level` 訊息改在 award 結果時送出（用戶端操作與測試輔助都會走到）。SELFTEST 54/54。實機未量。

### 2c. 實機批次 3（MEASURED 記錄；零輸入；每個等級一次執行，OF_PREGRANT setlevel N＋OF_TEST_GEAR=level；work/e22/live-batch-result-3.md）

| 職業 | Lv10 | Lv20 | Lv30 | Lv40 | Lv50 |
|---|---|---|---|---|---|
| THM | 3.8／8.5（6 隻） | 5.5／13.0（2） | 7／17.7（1） | 6.5／17.3（2） | 4／7.9（2） |
| CNJ | 6／14.9（5） | 6.5／14.6（2） | 9／21.9（1） | 7.3／18.8（3） | 6／14.8（4） |
| GLA | 3／5.3（6） | 4／7.9（1） | 5／10.6（1） | 6.5／15.0（4） | 3.6／12.4（5） |

- 中止 0、非迴路連線 0、結束時監聽 0、遊戲程序 0。畫面全黑（螢幕關閉）。
- 和離線矩陣相比：THM Lv10 4／9.5 → 實機 3.8／8.5；Lv50 4／7.0 → 4／7.9，相符。Lv20–40 實機多 1 次、慢 4–5 s（上線的往返與移動）。CNJ 都比較慢，Lv30 9 次／21.9 s 超過 20 s 範圍（只 1 隻）。GLA 接近矩陣。部分格子只有 1–2 隻，數字不穩。
- eraise（OF_RAISE_PROMPT=1）：MEASURED 記錄：test down-player 後，CNJ 隊友施放 cnj.raise，前端送出 `RAISE offer to the player from 0x4000000f (cnj.raise): status 148 for 60 s`，玩家狀態列表出現 (148, 60.0)。執行在 60 s 到期前結束，到期沒有量到；接受／拒絕要擁有者點擊（F6b）。用戶端是否顯示對話框：畫面黑，未知。

### 2d. 離線矩陣重算（任務鎖＋derive v2 之後；work/e22/pacing/matrix-spec.tsv，舊的存為 matrix-spec.pre-questlock.tsv）

| 職業 | Lv1 | Lv10 | Lv20 | Lv30 | Lv40 | Lv50 |
|---|---|---|---|---|---|---|
| THM | 2／2.5 | 4／9.5 | 4／7.5 | 6／12.5 | 6／12.0 | 4／7.0 |
| CNJ | 3／5.0 | 7／16.5 | 5／10.0 | 8／17.5 | 8／17.5 | 6／14.0 |
| GLA | 2／2.5 | 4／7.5 | 4／7.5 | 4／9.5 | 7／15.0 | 4／5.0 |
| MRD | 2／2.5 | 3／5.0 | 3／6.5 | 4／7.5 | 6／12.5 | 3／6.5 |
| PGL | 2／2.5 | 3／5.0 | 4／7.5 | 5／10.0 | 7／15.0 | 4／7.5 |
| LNC | 2／2.5 | 4／7.5 | 4／9.5 | 6／12.5 | 7／15.5 | 5／10.0 |
| ARC | 2／2.5 | 4／9.5 | 6／7.5 | 7／12.5 | 8／12.5 | 6／7.5 |
| ACN | 2／2.5 | 4／5.0 | 4／5.0 | 6／12.1 | 7／14.6 | 5／9.6 |
| ROG | 2／2.5 | 4／7.5 | 4／7.5 | 5／10.0 | 8／17.5 | 6／12.5 |

- 第 2 節的表是 derive v1 時的。差異來自 v2（MRD、PGL、ARC Lv40／50）與任務鎖（ACN Lv30 以上沒有中毀滅改用毀滅；LNC 沒有貫穿尖、猛槍；ROG 沒有飛刀、奪取）。LNC Lv20 開頭只用直刺（規格 v2 的條件），未查原因，列為待查。

### 10. 全套件（work/e22/suites，沒有任何實機程序時執行）

- 全部通過，除了：test_store_overlay 1 項（Edge 標題列量測 (0,0,0,0)；E21 已知的視窗量測問題，與本批無關）。
- 第一次執行 JobEngine 1 失敗：舊檢查要求每個任務鎖都在規則端的職業任務鏈裡。改為：表上的 UnlockLink 可以不在鏈裡，但要列出（缺口）：war.equilibrium 66134、war.raw_intuition 66132、whm.tetragrammaton 67261、whm.asylum 67256、whm.assize 67258、whm.thin_air 67259、mnk.four_point_fury 66600、drg.doom_spike 66605、drg.dragonfire_dive 66608、smn.painflare 66629、sch.succor 66634、sch.lustrate 66637。重跑 55/55。
- 第一次 Server 1 失敗：任務鎖檢查本身的錯誤（RunService 提前關閉）。修正後只跑節奏檢查：0 失敗。
- golden 736 情境；和 E21 只差 healer.rescue（E22 CNJ 營救）。SELFTEST 54/54。

## E23 任務鎖過渡規則、極限技條數、復活提示規則端、LNC 連擊、節奏原因（2026-12-08）

### 1. 任務才給的技能：過渡規則與現況

- 現況（MEASURED-static，tools/job_audit/quest_lock_interim.py → evidence/jobs/quest-lock-interim.json）：57 個擋住目錄技能的任務，**沒有一個在原版路線可玩**。44 個有本機任務記錄（work/quest-data/cache/records.json），但都不是 stepListComplete：22 個要任務戰鬥（敵人技能、波次、勝敗、計時都沒有來源），很多要 interact-eobj／wait-at-location／enter-area（還沒有系統），場景分派大多是 incomplete 或 inferred。13 個（Lv52 以上）沒有本機記錄，要從 TC Quest 表與任務 Lua 研究（未做）。
- 所以本批**沒有**把任務接成可玩。協調者要求的「先接 Lv1–30 職業任務」需要任務戰鬥、物件互動與場景分派三個系統，是下一批的工作。
- 過渡規則 `OF_QUEST_LOCK_INTERIM`（**改編／implementation_choice**，預設開，`0` 關閉；只在原版技能組 run）：任務鎖的任務若不在 data/original-client/quests/playable.json，就當作已完成，所以擁有者不會因為路線還不能做任務而失去技能。某個任務一加入 playable.json，它的鎖就自動恢復（不用改程式）。啟動記錄印出 `QUEST LOCK interim (OF_QUEST_LOCK_INTERIM, adaptation): 57 gate quests …`（記錄只用 ASCII：主控台輸出不是 UTF-8，test_bridge 讀取時會出錯）。清單與每個任務擋住的原因：evidence/jobs/quest-lock-interim.json。**任務都可玩之後要刪掉這條規則。**
- JobQuests.cs 的「鎖住技能」列表改為兩種完成來源都看（規則端 UnlockFlags、原版路線 ClientQuests）。
- 檢查：Server pacing 任務鎖檢查新增過渡規則（沒有任務資料時 ROG Lv20 有奪取、清單含 65681；附上 playable.json 時，可玩的任務仍然要完成）。鎖本身的檢查以 QuestLockInterim=false 執行。

### 2. 極限技條數（修正 E22）

- 依 work/lane-rotations/derive/lb-pets/limit-breaks-notes.md「Availability rule」（T1 HowToPage 240–243＋T3）：未滿 4 人 0；輕型小隊（4–7）**1 條，打最終首領時加第 2 條**（最多 2）；滿編（8）一開始 3 條。E22 給輕型 2 條是錯的。
- `OriginalLimitBarsFor(n, finalBoss)`、`CombatWorld.LimitFinalBoss`（由副本主持設定；副本還沒有戰鬥世界，所以目前沒有人設它：OPEN）。檢查已更新。

### 3. 復活提示：規則端等玩家回答（OF_RAISE_PROMPT 預設開，`0` 關閉）

- 規則：隊友對玩家施放復活時，規則端不再立刻讓玩家站起，而是記下「待接受」（`raise-offered` 事件），補師也不會重複施放。玩家接受（CT 200 {5}）→ 前端送 `raise-answer accepted` → 規則站起（`raised`）→ 前端原生站起；拒絕（CT 205）或 60 s 到期（INF）→ `raise-declined`，玩家留在地上，用戶端的返回對話框是出口；補師之後可以再施放。
- AI 隊友被復活仍立即站起。
- 檢查：Server pacing（提供→拒絕→再提供→接受，HP 與事件）；test_e19_front 24/24（E23 流程）；SELFTEST 54/54。實機：見第 6 節 eraise2。

### 4. LNC Lv20 只用直刺的原因（已修正）

- 原因：derive v2 的條件 `combo.step.hit2` 翻譯器不支援，連擊第 2 擊的條目全部被丟掉（LNC Lv18–29 只剩直刺；DRG 也有）。
- 修正：`combo.step.hitN` 在動作 X 上 = 上一個戰技是 X 在 TC 表的連擊前置（Action.ActionCombo）→ `combo.last:<前置>`。LNC Lv20 現在：開膛槍（直刺之後且沒有龍槍）→ 貫通刺（直刺之後）→ 直刺。LNC 保留條目 283→308、DRG 350→375。

### 5. 擊殺節奏 Lv20–40 的原因（調查，未調整）

- 怪物 HP 不是原因（mob-data lane：v5 與觀測差 ≤2%）。
- 每點威力傷害（k，含特性與推薦裝）與怪物 HP 的比（＝擊殺所需威力），THM：Lv10 889、Lv20 987、Lv30 1478、Lv40 1889、Lv50 1210。參考 k（level-health.json originalDamagePerPotency，gen_original_scale.py）本身也一樣：Lv10 1075、Lv20 1090、Lv30 1533、Lv40 2373、Lv50 2347。也就是說，**Lv30–40 的玩家傷害成長（k 從 Lv20 到 Lv40 ×2）跟不上怪物 HP（×3.8）**；Lv50 的推薦裝很強，又回到範圍內。
- 推薦裝的武器 WD 在 Lv20／30／40 是 25／31／38，低於參考表的 30／37／47；照 fWD 算只解釋約 14%。其餘來自攻擊力曲線：gen_original_scale.py 對所有等級都用 `fATK = floor(75×(AP−MAIN)/MAIN)+100`（斜率 75 是 Lv50 附近的值，T3 結構；50 以下的斜率與 LevelHP／K 都是 INFERRED）。
- 結論：原因在傷害端的低等級攻擊力斜率與推薦裝主屬性／WD（INFERRED，尚未證實）。下一步：從本機 ParamGrow 或可靠來源找 50 以下的攻擊力斜率，再查推薦裝 INT 的實際數值。沒有加任何修正倍率。
- 協調者 E23 補充（GE HP，T3）：Lv45–50 一般野外怪 2255–2778，v5 低約 7%；Lv50 的 Mappy 2589 與 GE 2778 不一致，要先查是否不同等級／階級（OPEN，未改表）。Lv20–40 的 HP 兩邊一致，所以不影響上面的結論。

### 6. 實機（MEASURED 記錄；零輸入；畫面全黑：螢幕關閉，依規則不喚醒；work/e23/live-batch-result-1.md）

每個等級一次 300 s 執行（OF_PREGRANT setlevel N、OF_TEST_GEAR=level、153）。每格：擊殺數、技能命中次數／首擊到死亡秒數。

| 職業 | Lv20 | Lv30 | Lv40 |
|---|---|---|---|
| THM | 4 隻：5.0／10.9 | 4 隻：6.2／14.8 | 6 隻：6.7／16.9 |
| CNJ | 4 隻：6.5／14.0 | 4 隻：9.0／20.4 | 13 隻：7.5／17.6 |
| GLA | 6 隻：4.0／8.1 | 4 隻：5.0／10.2 | 14 隻：6.2／14.1 |
| LNC | 3 隻：4.0／7.6（直刺→開膛槍→直刺→貫通刺；連擊修正 MEASURED） | | |

- THM Lv30–40 仍比擁有者目標（約 4 下、約 10 s）多 2–3 下，原因見第 5 節（未調整）。CNJ 另列：Lv30 9 下／20.4 s（4 隻），比 THM 更慢；CNJ 的規格只用飛石 II，沒有 DoT 以外的加成。
- 300 s 的執行中有 4 格少於 5 隻（等待重生與移動）；離 5 隻差一點，不再加跑。
- eraise2（規則端復活提示，預設開）：MEASURED 記錄：`raise-offered` → 前端 `RAISE offer … status 148` → 60 s 到期 → `RAISE answer from the client: decline (offer expired)` → `raise-declined`，玩家留在地上 → 補師再次施放、再次提示。規則與前端同步。接受要擁有者點擊（M1）。
- 中止 0、非迴路連線 0、結束時監聽 0、遊戲程序 0。

### 7. 未做（照協調者順序）

| 項目 | 狀態 |
|---|---|
| 44 個職業任務接成可玩（任務戰鬥、物件互動、場景分派） | OPEN；過渡規則代替 |
| 13 個 Lv52+ 任務的本機研究 | OPEN |
| ROG 實機節奏（行會＋換武器，或標示的測試輔助） | OPEN |
| 索引重用與用戶端拒絕目標的根本原因（4a／4b） | OPEN；繞過方法保留 |
| 副本戰鬥世界（沙斯塔夏）、寵物、任務場景鏈、開場、event-entry、attune、坐騎熱鍵列、旅館 | OPEN |

### 8. 全套件（work/e23/suites）

- 全部通過，除了：test_store_overlay（E21 已知的 Edge 標題列量測，加上一次視窗跟隨量測）。test_store_host 視窗跟隨量測一次失敗，重跑通過。
- test_bridge 第一次失敗：E23 新加的啟動記錄含中文，主控台不是 UTF-8，測試讀取出錯。記錄改成 ASCII 後重跑通過。
- JobEngine 55/55，Server 0 失敗，SELFTEST 54/54，golden 與 E22 相同。


## E24 副本戰鬥世界（沙斯塔夏）、傷害資料修正、任務研究與規則（2026-12-08）

標籤：MEASURED（實機記錄）、MEASURED-static（程式或資料靜態量測）、INFERRED（推論）、OPEN（未知）。零輸入。前段批次螢幕關閉（只有記錄）；批次 3 之後螢幕開著，畫面是渲染證據（見各節）。

### 1. 狀態總表

| 項目 | 狀態 | 證據標籤 | 檔案 |
|---|---|---|---|
| 1 任務系統：任務戰鬥、物件互動、到點等待、場景分派 | 部分：研究完成；規則端 interact 操作與通用職業類別門檻完成；前端路由、任務戰鬥導演、0x35 修正未做 | MEASURED-static | work/e24/gate-closure.json、work/e24/research/、src/Reimagined.Runs/ClientQuests.cs |
| 1／使用者指示 通用任務機制（全部 2.0 主線＋職業任務，資料驅動） | 產生器＋合併完成：playable.json 32 → 123 條（主線 71、職業 29 被前端提供）；覆蓋表完成；新角色可達 0（開場 cutscene／attune），職業鏈都停在 Lv1 之後 | MEASURED-static | 第 5b 節、work/e24/quest-coverage.tsv |
| 1 Lv52+ 13 個任務研究 | 完成（研究，不改編） | MEASURED-static | work/e24/research/lv52/records.json |
| 2 沙斯塔夏副本戰鬥世界 | 完成（規則端）；實機零輸入見第 5 節 | SELFTEST＋MEASURED 記錄 | src/Reimagined.Server/FieldWorld.Duty.cs、Territories.cs、Program.cs |
| 3 INDEX_COOL_S、用戶端拒絕目標的根本原因 | 原因查明（靜態），修正未做；繞過保留 | MEASURED-static | 第 4 節 |
| 4 ROG 實機節奏 | 見第 5 節 | MEASURED | work/e24/pacing/live-matrix.tsv |
| 5 event-entry、attune、坐騎熱鍵列、開場 181–183 | 未做 | — | — |
| 協調者插入項：傷害資料修正 1–5 | 完成；實測見第 3 節 | MEASURED／MEASURED-static | 第 3 節 |
| 協調者插入項：裝備稽核 (a)1–6、(b)7–8、(c) | 完成，套裝效果與大國防聯軍 OPEN；Lv70 學者向量依使用者指示忽略 | T1／T3／INFERRED | 第 3b 節 |

### 2. 沙斯塔夏副本戰鬥世界（duty-instance-map-v1，改編／implementation_choice）

- 以前（E16）：進副本後規則端凍結，副本裡沒有怪物、沒有戰鬥。現在 `OF_DUTY=1` 時規則端自己模擬副本（`OF_DUTY_COMBAT=0` 回到舊的凍結）。
- 地圖：TerritoryCatalog.RegisterInstance 把 1036（bg s1d1）的碰撞與場景標記登記為 Kind "instance" 的私人地圖；沒有出口（離開只能用副本的返回）。
- 怪物：data/original-client/spawns/encounters/1036.json（36 組、100 個位置，BNpcName 綁定；名稱來源 tc_sheet:BNpcName；位置等級 legacy_layout_candidate＝Sapphire 3.3 舊配置，與 cfc-4.json 的 AkuTrack 觀測交叉一致）。15 個名稱：古殼蟹、壞血野狗、巨蚌、影火、沙斯塔夏歐羅彭、洞穴海月水母、海虎牙 鄧恩、蛇尾海盜、蛇爪海盜、蛇眼海盜、蛇鱗海盜、鄧恩的護衛、銳牙夸爾、麥迪森船長、黑蝙蝠。副本內不重生；位置不存檔（存檔留在出發地）；極限技量表開啟（副本是唯一有極限技的地方），打到最終首領（鄧恩 1206）時 LimitFinalBoss（輕型小隊第 2 條）。
- 隊伍：DutyHost.FillParty 的 3 個職業（例如 GLA、CNJ、ARC）以野外招募隊友的規則加入（同一技能池、自動施放）；離開副本時解散。
- 首領：怪物死亡事件中 BNpcName 屬於 cfc-4 首領（1204 mid、1382 mid、1206 final）→ duty-op event boss-down；鄧恩倒下 → clear award（經驗 23500、金幣 400）。
- 全滅：整隊倒下且有交戰中的怪 → duty-op wipe；6 秒後（OF_DUTY_WIPE_RESTART_S，與前端導演的 restart 同步）全隊在入口站起，怪物已依野外規則回原位滿血（改編：原版的全滅回到起點）。只有玩家倒下時用戶端的「返回」→ 在副本入口站起（不是回城）。
- 時限：90 分（InstanceContent，client_sheet）到了 → abandon 返回出發地。
- 測試輔助（標示）：`duty next bosses|all`、`OF_DUTY_AUTOWALK=bosses|all`（脫戰 5 秒後把隊伍瞬移到下一個首領／最近的怪；不是原版的走路）、`duty world`（狀態）。
- 自檢（SELFTEST 60/60）：Lv24 角色 `duty start 4` → 在 1036、隊伍 4 人、100 個活的位置、名稱全在上述 TC 清單；用 `duty next bosses` 打倒 1204（tick 1378）、1382（5874）、1206（8398）→ award exp 23500；leave → 回到 140 出發點、招募隊員解散。
- 入口位置：cfc-4 entrance（373.248, 46.7292, −225.0198）是 INFERRED（停用的 EventRange 標記），規則端貼地為 y 46.66。
- 沒有證據、沒有做的（記錄缺口）：首領技能時間軸（cfc-4 只有 BossMod 技能名，沒有時間與傷害：首領只用一般攻擊）；首領 HP 用野外 v3 規則，不是首領數值（OPEN）；門、珊瑚機關、鑰匙、捷徑 EObj 狀態（OPEN：可能直接穿過）；等級同步 Lv18 沒有做（角色以原等級進場，OPEN）；麥迪森船長有 3 個位置（逃走再出現的劇本未知，目前第一隻倒下就算 boss-down）；副本內寶箱只由 `duty coffer` 與 clear 後的導演寶箱出現，沒有放在 9 個寶箱標記上。
- tools/job_audit/check_enemy_names.py：1902 個名稱 0 問題（work/e24/check-enemy-names.log）。注意：這個工具不讀 data/original-client/spawns（OPEN：工具擴充），1036 的名稱由自檢對 TC 清單檢查。

### 2b. 沙斯塔夏實機（批次 3 e24-dsas；這次螢幕開著，擁有者在看，畫面 work/original-client-run/logs/e24-dsas-1796766411-NN.png 是真的渲染證據）

- MEASURED（記錄）：進 1036、輕型小隊 4 人（GLA、CNJ、ARC）、100 個位置；三個首領依序倒下（1204、1382、1206）→ clear award（經驗 23500、金幣 400、寶箱 7）；測試輔助 `duty coffer 1` 給出物品 2683；離開。conn-watch 非本機連線 0、結束時 listener 0。
- MEASURED（畫面 71）：副本名「天然要害沙斯塔夏溶洞」、計時 83:29、隊伍列表 4 人、寶箱可選取。
- 擁有者點寶箱沒反應：記錄有 23 次用戶端 op 383（8 B，payload `0100f040 00000000`＝u32 0x40f00001，就是 clear 時 240 CreateTreasure 給的寶箱 entity；MEASURED），前端沒處理（只記第一次 UNHANDLED）。E24 已接上：op 383 → 每個寶箱只處理一次：送 940 OpenTreasure（開箱）＋規則 `duty-op coffer`（不帶 index＝下一個沒開的寶箱列）→ award 回來後照舊 6 s 後送 926 淡出；重複點擊與不認得的 entity 只記錄。副本中（OF_DUTY=1）之後每次未處理的 op 都記錄 payload。開箱動畫與物品進背包的畫面：待擁有者再點一次（click-session I 節）。物品是否出現在背包：規則端 GrantItem 已入帳；用戶端背包顯示未確認（OPEN）。
- 等級 44→49：通關 EXP 只給了一次（記錄只有一行 award），但給的是 TC 單位（InstanceContent 23500），直接加到專案曲線（CareerExperienceToNext＝100×等級，Lv44 只需 4400）上，所以跳 5 級。用戶端的經驗條用 ParamGrow（Lv49 需 259,000）。E24 修正：通關 EXP 和任務 EXP 一樣換算（round(23500 × 4400 ／ ParamGrow ExpToNext(44)＝187000)≈553）。打怪 EXP 與整條曲線要不要改用 ParamGrow：待決定（缺口）。
- 隊友疊在玩家身上：來自測試輔助 OF_DUTY_AUTOWALK 的瞬移（FieldWorld.Relocate，全隊同一點；INFERRED，正常遊玩不會用到）。
- 聊天「」任務開始的名稱是空的：導演封包缺內容名稱欄位或 ID（OPEN，還沒查）。
- 職能技能等新手指南彈窗：用戶端自己的新手指南，在 Lv 跳升時出現（INFERRED）。
- 等級同步 Lv18 沒做：用戶端顯示 Lv49（OPEN，原本就列為缺口）。

### 2c. 擁有者回報（寶箱開了沒有物品、副本人形怪沒穿衣服）與修正

- **寶箱物品進背包**：批次 4 擁有者點了寶箱，940 開箱已送出，規則端 award 給了物品 31423，但前端沒有收到任何背包訊息（規則的 GrantItem 只寫入 career，沒有走 InventoryHost）。修正：DutyHost.CofferGrant 接到 InventoryHost.OnCofferItem（GrantItem＋`Gain("coffer", …)`，key `coffer/<寶箱>`），發出 inv-loot 訊息，記錄 `DUTY coffer item … -> inventory lane`；背包的實際格子變化走與任務報酬相同的 InventoryHost 路徑（MEASURED-static；實機畫面見第 2d 節）。
- **原版的寶箱流程**：多人時物品進入戰利品分配視窗（需求／貪婪擲骰）。本作是單人＋AI 隊友：物品直接給玩家，隊友不擲骰，沒有分配視窗（**改編**，implementation_choice IC-LOOT-1）。
- **寶箱內容的來源**：沙斯塔夏的寶箱池取自 observation_cluster 表（work/world-evidence-pack 的觀測聚合，第 93 列：候選池，不是掉落率），來源等級 T3（社群觀測），INFERRED；機率均等是 implementation_choice。
- **通關 EXP**：改為和任務 EXP 同樣換算（RunService.GrantDutyClearExperience originalUnits）：round(23500 × CareerToNext(L) ／ ParamGrow ExpToNext(L))。
- **人形怪沒穿衣服**：原因是 data/original-client/bnpc-models.json 只涵蓋野外的 BNpcBase；encounters/（副本、任務戰鬥）的 base 沒有列，前端就用 ModelChara 0 生成，那是一個沒有裝備的人形（連蝙蝠都會變成人形）。修正：gen_bnpc_models.py 掃過 spawns/*.json 與 encounters/*.json 的每個 bnpcBase，依 TC BNpcBase→ModelChara、NpcEquip、BNpcCustomize 填入（舊條目不變）：1647 個 base，其中 803 個有 NpcEquip。修正前 1324 個 base 缺（work/e24/check-bnpc-models-before.txt）。
- 檢查 work/e24/tools/check_bnpc_models.py：每個放置的 base 都在表內；每個有 NpcEquip 的人形 base 都有裝備；PASS（work/e24/check-bnpc-models.txt）。缺口（TC 表 NpcEquip 為 0 的人形）：BNpcBase 0、439、470、3112（3112 在 134／135／141／145／148／154 區），照表生成不穿裝備，OPEN。
- 前端遇到表內沒有的 base 會記 `MODEL missing`（之前沒有記錄）。
- ENpcBase（事件 NPC）裝備：隊友外觀走 bf.look()；一般事件 NPC 由用戶端依 ENpcBase 自己畫，前端不送裝備（INFERRED，未逐一核對），列缺口。
- tools/job_audit/check_enemy_names.py：1902 個名稱 0 問題（work/e24/check-enemy-names-5.log）。

### 3. 協調者插入項：傷害資料修正（只改資料忠實度，沒有修正倍率、沒有改威力或怪物 HP）

| # | 修正 | 來源等級 | 檔案 | 驗證 |
|---|---|---|---|---|
| 1 | 推薦裝規則 IC-GEAR-2：依職業主屬性（STR／DEX／INT／MND）→ 物品等級 → 防禦；武器先比 WD；填滿每格（含副手、飾品）。來源：商店、任務報酬、副本掉落（協調者決定：副本裝算一般裝備，標示 `dungeon:LvN`）。沒有來源的更好裝備列在 `unverifiedBetter`（例如 Lv40 的 乙太綠金咒杖） | T1 物品表＋本機商店／任務；副本來源是社群資料（LuminaSupplemental，本機副本，REFERENCE） | work/item-data/build_all.py → data/original-client/items/starter-and-progression.json | THM 主屬性合計：Lv20 13→31、Lv30 11→47、Lv40 26→72、Lv50 192→358（work/e24/tools/gear_totals.py） |
| 1b | 實際能不能拿到（協調者要求核對）：多數推薦裝的唯一來源是副本首領掉落（社群資料），本作目前只有沙斯塔夏有戰鬥世界，寶箱池只含少數 Lv15 裝備。THM 125 格中 74 格只有副本來源，65 格目前**拿不到**；其他職業相同量級 | MEASURED-static | work/e24/gear-acquisition.tsv（work/e24/tools/gear_acquisition.py） | **OPEN**：OF_TEST_GEAR=level 的節奏量測穿的是目前拿不到的裝備 |
| 2 | f(WD) = floor(LevelMAIN × JobMod / 1000) + WD，JobMod 用 TC ClassJob 該職業主屬性係數（THM 105、BLM 115、CNJ 105、WHM 115、GLA 95、PLD 100…），不再是常數 115 | T1 ClassJob | src/Reimagined.Server/PlayerStatPipeline.cs、work/e21/gen_original_scale.py（k 表重算：level-health.json 只改 originalDamagePerPotency；monster-hp-v3.json 只改 g/e20F，maxHp 不變） | Lv90 WHM 截圖向量 3538 仍通過；Pacing checks 與管線同一路徑（0 失敗，work/e24/pacing-checks.log） |
| 3 | f(DET) 斜率 140（7.x）；坦克 Lv50 起 f(ATK) 斜率 56；Lv1–49 坦克斜率沒有來源，保留 75，INFERRED | T3（planner） | PlayerStatPipeline.cs、gen_original_scale.py | 同上 |
| 4 | Roguelike 倍率（potencyPerRank、frost_prism、astral_focus、被動槽）不能進入傷害路徑：新檢查 `e24_original_kit_has_no_roguelike_damage_multipliers`（MatrixJobs × MatrixLevels） | MEASURED-static | tests/Reimagined.Server.Checks/PacingChecks.cs | 通過 |
| 5 | 規則記錄每發技能：`TIMELINE damage <actor> <ability> action=<id> amount=<n> … target=<id>` | — | src/Reimagined.OriginalFront/Program.cs | 實機記錄有 target（第 5 節） |

離線矩陣（work/e24/pacing/matrix-spec.tsv，每隻命中次數／秒）：THM Lv1 2/2.5、Lv10 4/7.5、Lv20 3/5.0、Lv30 5/10.0、Lv40 5/9.5、Lv50 3/4.5；CNJ 3/5、7/16.5、4/7.5、6/12.5、6/12.5、4/9；GLA 2/2.5、4/7.5、3/6.5、4/7.5、6/12.5、4/6.5（其他職業在 tsv）。

OPEN（不調整）：Lv50 隱含 k 差 10–15%；種族 INT 差；Lv40 4 發在忠實資料下到不了（照實報告，不調）。

**實機零輸入重量（MEASURED，規則記錄；batch work/e24/live-batch-result-1.md，15 格，0 個非本機連線、結束時 0 個監聽）**：work/e24/pacing/live-matrix.tsv、live-cast-sequences.txt（work/e24/tools/pacing_from_logs.py）。「一隻」是同一目標的連續命中（間隔 < 20 s）的近似分組，不是死亡事件；範圍技打到旁邊的怪會多出 1 下的分組。每格：隻數／常見每隻命中數（含自動攻擊）／平均首末命中秒。

| 職業 | Lv10 | Lv20 | Lv30 | Lv40 | Lv50 |
|---|---|---|---|---|---|
| THM | 21／3／7.5 | 6／4／6.0 | 4／5／11.2 | 2／4（4、6）／10.8 | 16／3／7.2 |
| CNJ | 18／10／13.8 | 8／5／8.2 | 4／7／15.8 | 16／6／12.6 | 16／7／9.3 |
| GLA | 23／5／4.7 | 3／7／7.7 | 4／9／10.2 | 15／11／13.9 | 8（4 個是範圍技分組）／7–8／7.7 |

- 每格 ≥5 隻：Lv20／30（THM、CNJ、GLA）與 THM Lv40 沒達到（153 起點附近怪少、重生約 60 s）。
- THM Lv20–40 只用火炎；Lv50 才有雷電、冰結、轉換（例如 thunder 315＋49×n、fire 1023）。
- GLA Lv50 第 8 隻：圓形斬之後 33.8 s 只有自動攻擊（12 下），連擊停住，原因未查（OPEN）。
- CNJ Lv10 每隻 10 下、13.8 s：比 THM／GLA 慢很多（E20 已記錄 CNJ 偏慢），沒有調整。
- Lv20–40 的格子沿用 E23 的格子定義（OF_TEST_GEAR=level），規則與前端是同一個 E24 建置。
- ROG（項目 4）：batch 2 的 pkrog20／pkrog30 沒有量到。測試用角色注入被用戶端協定拒絕：「ClassJob 29 is not a starting class (CharaMakeClassEquip)」（work/e16/live/e24-pkrog20-inject.txt，MEASURED），角色清單是空的，pkrog20 以預設咒術士 Lv1 跑完、沒有交戰。要改走「先建起始職業 → 行會加入 → 換成雙劍士」的路線（OPEN）。

### 3b. 協調者插入項：裝備稽核（work/lane-gear-audit/audit.md）與使用者 12-08 指示

| # | 項目 | 結果 | 來源等級 | 檔案 |
|---|---|---|---|---|
| (a)1 | 種族／性別限制（EquipRestriction → EquipRaceCategory）、大國防聯軍裝備 | EquipInto 回 `race-gender-restricted`（與商城 ClientStore.CanEquip 同一判斷）；大國防聯軍裝備回 `grand-company-restricted` 並記錄（大國防聯軍系統沒做，OPEN） | T1 表 | ItemCatalog.cs、ClientInventory.cs、RunService.Items.cs |
| (a)2 | 耐久 0 的裝備不給屬性 | CurrentStats 只算 Condition > 0 的裝備 | T3（consolegameswiki），INFERRED | Program.cs CurrentStats |
| (a)3 | HQ 與特殊加成分開 | build_all.py：只有 ItemSpecialBonus == 1 寫成 hq，其他寫成 `special {kind, param, values}`；CanHq=false 的裝備取得時一律 NQ | T1 表 | work/item-data/build_all.py、ClientInventory.Add |
| (a)4 | 套裝效果 | ItemSpecialBonus／ItemSeries 只有標籤，沒有規則：OPEN，沒做 | — | — |
| (a)5 | 每格屬性上限 | cap = round(ItemLevel[ilvl][param] × BaseParam 百分比[slot] / 1000)；HQ 加成夾在上限內，NQ 不減 | T1 數值；欄位對應與取整 INFERRED | data/original-client/items/stat-caps.json（work/e24/tools/build_stat_caps.py）、PlayerStatPipeline.cs |
| (a)6 | Lv70 學者向量 | 使用者 12-08：**完全忽略**（舊版本截圖），不加檢查、不調整，標「版本未確認」 | — | — |
| C | 治療職攻擊魔法威力 = MND | `AttackMagicPotency = 主屬性`（治療職 MND、法系 INT）；傷害路徑本來就用主屬性。依使用者指示核對：Lv90 WHM 截圖向量沒有攻擊魔法威力值，無法用它驗證；現行來源 consolegameswiki Attributes 頁「Mind … also affects attack magic potency when role is Healer」→ 保留修正，標 T3 | T3（現行社群資料） | PlayerStatPipeline.cs；自檢 E24 gear audit |
| C | DEX 職的物理攻擊力 | 沒有來源前不改，維持 STR（OPEN） | — | — |
| C | 平均物品等級 | 12 格、雙手武器算兩次、空格 0、下取整：保留為 implementation_choice，加擁有者點擊 N8 | INFERRED | ClientInventory.cs |
| (b)7 | 隊友穿推薦裝 | companionLook 依推薦裝重寫（外觀）；數值仍跟隨隊長規則（部分） | — | data/original-client/progression/*.json（work/e24/tools/companion_look_from_recommended.py） |
| (b)8 | 染色／投影 | 一律 0（記錄）；頭盔／武器顯示切換封包沒找（OPEN） | — | — |
| (c) | 之後的系統 | 只記在 docs/tasks.md | — | — |

自檢（E24 gear audit 區塊）：物品 2970 種族限制 3 被拒、新手武器 CanHq=false、1618 special kind 2、2055 以 HQ 加入變 NQ、攻擊魔法威力＝主屬性、上限表載入。

### 3c. 協調者插入項：職業量表稽核（work/lane-gauge-audit/audit.md，依其修正順序）

| # | 項目 | 結果 | 證據 | 檔案 |
|---|---|---|---|---|
| 1 | 格鬥士身形 | 盜龍身形 108、猛虎身形 109、魔猿身形 107 綁到 9 個招式的 applyStatus（Status 表描述「擺出○○身形」對技能說明的「○○身形」） | T1 | data/jobs/pugilist-starter.json |
| 2 | 狀態送出 | EmitStatuses 也送 CombatWorld.ActorStatuses 裡有 TC id 的狀態：歌 2216–2218、鷹眼 3861、猛者強擊 125 | MEASURED-static | Program.cs EmitStatuses |
| 2 | 歌的量表計時與旗標 p2／p9 | 沒做（前端 gauge_wire） | — | — |
| 3 | 火焰在靈極冰／暴雪在星極火 | 只解除相反元素（不給星極火／靈極冰、不給雲砧）。核對各等級說明：火焰 [2-41] 與 [42-100]、暴雪 [1-100] 都寫「只會解除」；中火焰／中暴雪、大火焰寫「同時解除」（照舊轉換）。資料旗標 `oppositeElementOnlyClears` | T1 | Casting.cs、blackmage-v31.json、GameplayKeys.cs；Combat.Checks `e24_fire_in_umbral_ice_only_clears_and_astral_fire_stops_mana_regen` |
| 3 | 靈極魂 | 戰鬥中可用：靈極冰 +1、Lv58 起靈極心 +1、依層數回 2500/5000/10000 MP（以 +1 之後的層數，前後未說明 OPEN）；脫戰：最大層、靈極心最大、MP 不滿回 10000 | T1 16506 [35-57]/[58-100] | Casting.cs |
| 3 | 星極火期間 MP | 不自然回復 | T1 特性 296 | CombatWorld.UpdateResources |
| 3 | 冰火減傷 | 星極火時冰系 −10/20/30%、靈極冰時火系 −10/20/30% | T1 特性 296/458/459 | Casting.cs |
| 3 | THM 節奏重量 | 見下（batch 3） | MEASURED | — |
| 4 | 沒有狀態 id 的 buff／DoT | 綁定：戰逃反應 76、預警 74、壁壘 77、復仇 89、死鬥 409（說明「HP 無法減少到 1 以下」）、戰慄 87、風蝕箭 129、毒化 179、中度毒化 189、鼓舞 297（只給鼓舞激勵之策）、猛槍 1864、原初的直覺 735、無中生有 1217、節制 1872、奪取 638（受傷加重有多列，638 為 INFERRED）。士氣高揚之策（說明只寫「防護罩」，沒有名稱）與庇護所（739／1911 兩列）不綁，OPEN | T1 名稱＋說明；同名多列者 INFERRED | data/jobs/*-starter.json、job-promotions.json（備份 work/e24/backup-jobs/） |
| 5 | 騎士忠義 | 每次自動攻擊命中 +5（本作現在有自動攻擊），拿掉每 3 秒 +5 的替代 | T1 特性 209 | AutoAttack.cs、JobData.cs、pld.kit.json |
| 5 | 白魔百合計時、療傷效果提高 155；學者以太超流限戰鬥中與 167/188/3583；召喚寶石／卡邦庫爾；格鬥士鬥氣；忍者結印 496；吟遊詩人詩心 | 沒做（OPEN，依稽核順序是下一步） | — | — |
| 6 | 量表 HUD 依職業任務開關（68128、67217、67256、66586、66592） | 沒做（OPEN）：資源目前只看等級 | — | — |
| 7 | 元素球 | 使用者確認是原版記憶。新開關 `OF_BLM_ELEMENT_STATUS=1`（預設關）：每個顯示中的咒術士／黑魔（玩家與隊友）依層數送 173–175／176–178，歸 0 移除；測試指令 `/say blmstatus on|off`（前端已轉送）。兩種都列入點擊清單 O0a／O0b | T1（Status→StatusLoopVFX 11–16→VFX 140–145） | Program.cs、bridge_front.py |
| — | 連擊高亮機制、靈極冰回 MP 的層數時點 | OPEN | — | — |

**本批的一個錯誤（已修，已記錄）**：batch 2 執行中我改了 data/jobs（加 `oppositeElementOnlyClears`），而實機用的規則建置還沒有這個鍵的處理，dsas 與 pkrog30 兩格在啟動時就因 SkillCatalog.Validate 例外結束（6 秒）。資料檔是實機共用的，之後只在批次之間改。重建 work/original-front-build 後在 batch 3 重跑 dsas。

### 3c-2. 量表對規格的逐職業差異檢查（協調者 d.3：以 gauge-rules.json 為規格）

工具 work/e24/tools/gauge_engine_diff.py（輸出 work/e24/gauge-engine-diff.txt）：對 work/lane-gauge-audit/data/gauge-rules.json 每個職業組的每個量表元素，比對引擎的表示（data/jobs/curated/<job>.kit.json 的 resources，或引擎寫死的黑魔欄位）、上限與解鎖等級，以及每個「獲得／消耗」技能在規則資料裡有沒有對應的量表鍵。上限／解鎖不符算失敗；沒有引擎表示的元素列為 OPEN。

| 結果 | 內容 |
|---|---|
| 上限／解鎖不符 | 0（之前 2）。學者以太超流是工具的分組錯（把 SCH 組對到 ACN 套件），已修。詩心（repertoire）：規格 Lv30 是賢者的敘事謠／軍神的讚美歌的詩心效果（沒有計數，cap None）；引擎 Lv52 起算的是放浪神的小步舞曲（完美音調）層數，標為已檢視（INFERRED，待畫面） |
| 這次修的技能鍵 | 秘銀暴風連擊 Lv74 起 +20 獸魂（T1 說明 16462 [74-100]「獲得20點獸魂」；新鍵 comboGaugeGainFromLevel）；連珠箭 Lv25 起 20% 鷹眼 30 s（T1 106 [25-100]；新鍵 hawksEyeFromLevel）；開膛槍的龍槍綁定 Status 2720（T1 drg 說明連結）；療傷 Lv32 起 15% 給「中療傷效果提高」155，15 s，下一次中療傷不耗 MP 並消耗（T1 120 [32-100]、Status 155 說明；procStatus.freeNextSpellFor） |
| 誤報（引擎有，工具沒認出來） | 黑魔的星靈移位、大暴雪／中暴雪／中火焰／大火焰的元素轉換、靈極魂、魔泉的雲砧與悖論、雷雲（Thunderhead）、火苗（Firestarter）、守護姿態、鷹眼、歌、猛者強擊、格鬥士身形：引擎用 element／swapElement／useOutsideCombat／restoreManaFraction 等分支處理。工具已加對照表 |
| 仍是 OPEN（引擎沒有） | 騎士 安魂祈禱／悔罪（Lv68）；武僧 鬥氣（15）、氣息（18）、必殺技能量（60）；龍騎士 紅蓮龍血（60）、龍眼（90）；吟遊詩人 靈魂之聲（80）；忍者 結印（30，技能本身不在規則資料）、風刃（54）、忍氣（62）；召喚 召喚寶石（6）、卡邦庫爾（2）；學者 異想量表（70）、小仙女（4） |

Combat 檢查新增 `e24_gauge_diff_mythril_tempest_beast_gain_from_74_and_freecure_frees_cure2`：119／119（work/e24/run-combat-gauge2.log）。

騎士忠義（d.2）：規則端是原版規則，每次自動攻擊命中 +5、上限 100、Lv35 特性 209 解鎖，**只有 PLD**（209 是 PLD 的特性；GLA 沒有忠義量表）。Combat `e24_pld_oath_gains_5_per_auto_attack_and_gla_class_has_none` 通過。批次 4 的 GLA 實機只送了一次 ActorGauge 0，符合 GLA 沒有量表。擁有者看到「只有空和滿」推測是以前每 3 秒 +5 的替代規則時的 PLD 畫面（INFERRED）。資源只從角色自己的職業套件讀（JobResources.KitResources），GLA 不會借用 PLD 的定義。

### 3d. 協調者插入項：出手時序（work/lane-timing-audit/audit.md；擁有者回報「技能還沒打到 HP 就先降」）

依稽核修正清單的順序處理：

| # | 修正 | 狀態 | 標籤 | 位置 |
|---|---|---|---|---|
| 1 | HP 跟著命中走 | 主機在 Diff 一開始先讀本次事件。命中（damage 非 DoT、healed 非 HoT、enemy-hit）造成的 HP 變化，送出時帶 `reason=effect` 與 `inst`。前端把它延到「Effect 實際送出時間＋HIT_DELAY_S」才送；同一角色後到的 HP 排在後面，不會插隊。MP 不延後：玩家與隊友的 MP 立刻送出，HP 仍是畫面上的舊值。StatusEffectList 沿用畫面上的 HP（a['hp']／player_hp 在命中時才更新）。Effect 晚送或送不出時，HP 跟著往後延 | 封包順序：前端單元檢查＋實機（見下）；HP 條實際何時動：OPEN（擁有者 P1） | Program.cs Diff/Show；bridge_front.py r_hp/_hp_release/_note_hit/_push_hp |
| 1 | EffectResult 0x3E2／EffectResultBasic 0x118 | 沒試。「用戶端只靠 Effect 會不會降 HP 條」也沒測 | OPEN | — |
| 2 | 擊倒在命中之後 | r_death 依時間判斷：等到 max(延遲中的最後一筆 HP, 最後一次對它送出 Effect＋HIT_DELAY_S) 才送。原因：本次 tick 被打死的怪已不在 view 裡，死亡前不會有 hp 訊息。主機屍體留場改為 3 s＋HIT_DELAY_S | 同上 | bridge_front.py r_death/_death_release；Program.cs Diff |
| 3 | 命中延遲的來源 | 本機查過：FFXIVClientStructs ActionEffectHandler（work/world-evidence-pack/v2/research_completion/combat_stats/repositories/aers__FFXIVClientStructs/.../ActionEffectHandler.cs；只讀，沒執行）。用戶端把每個 Effect 放進 32 格佇列，收到該技能／目標的 EffectResult 時才標記 TargetConfirmed（REFERENCE）。逐技能命中幀在 ActionTimeline .tmb 裡，沒解析。在找到之前，延遲統一用 `OF_HIT_DELAY_S`（預設 0.6 s，implementation_choice，不是原版值；設 0 就是舊行為） | implementation_choice | bridge_front.py HIT_DELAY_S；Program.HitDelaySeconds |
| 4 | 自動攻擊的專門分支 | 玩家的自動攻擊（Action 7/8）不再走 _seq0_effect。用戶端沒有詠唱、也沒有排入中的請求時，送 seq 0 Effect；否則每 0.1 s 重試，最多 1.5 s；仍送不出時，在 HP 落下那刻從目標送 ActorControl 23 飄字。其他送不出的玩家 Effect（seq-0 競態）也改成送飄字。HP 不會在沒有任何顯示的情況下下降 | 前端單元檢查；實機見下 | bridge_front.py _player_auto_effect/_hit_text_only |
| 5 | 規則詠唱＝用戶端詠唱 | 原版職業路線（ActorState.OriginalKit，由 run.OriginalKit 複製；隊友由同一個 RunService.EnterFieldRun 建立，也是原版職業路線，MEASURED-static）不套 Roguelike 的 castTimeMultiplier 被動。詠速／技速係數（PlayerStatPipeline）實際套用到 GcdTicks 與 CastDuration，截到 10 ms（截斷步驟是 implementation_choice）。前端每次玩家詠唱記 `CLIENTCAST`；規則詠唱比所有狀態調整後的預期都短時，記 `TIMELINE cast-shorter-than-client`。隊友沒有收到屬性，係數固定 1（缺口） | Combat 檢查；實機 CLIENTCAST 見下 | Casting.cs、Kit.cs、CombatWorld.cs、State.cs、Program.cs |
| 6 | 隊友詠唱中不插能力技 | BeginAbility：原版職業路線、非 client-timed 的角色，詠唱中一律回 actor-busy（極限技除外）。ProtectAgainstWarnings 也走 BeginAbility，同樣被擋。舊的 Roguelike 檢查（詠唱中用 Surecast／魔泉）保留在非原版路線。另加 `TIMELINE ally-cast/ally-damage/ally-utility/ally-heal` | Combat 117/117（新增 e24_timing_original_kit_…） | Casting.cs |
| 7 | 冷卻與次數比對 | LoadSheetActions 加上 cooldownSeconds（以表定解鎖等級的 cooldownByPermanentLevel）與次數（arrowChargeGroup 的 baseCharges，或 maxCharges／chargesByPermanentLevel）對 Action 表比對：0 不符。稽核列的 3 項是誤報：魔泉在 Lv30 依等級表為 120 s（Lv84 才 100），失血箭／死亡箭雨用 baseCharges 2 | MEASURED-static（SHEET 行） | Program.cs LoadSheetActions |
| 8 | 記錄 | `CLIENTCAST`、`HPSEND … reason inst held/released`、`HIT`、`AUTO shown/suppressed`、`TIMELINE auto`、`TIMELINE ally-*` | — | — |

閘門：work/e24/tools/hit_timing_gate.py（每筆延後送出的命中 HP 前面都要有同目標的 HIT，間隔 ≥ 延遲；每次擊倒都在最後一次 HIT 之後 ≥ 延遲）。GCD、能力技與動作鎖的違規數用 work/lane-timing-audit/tools/timing_audit.py。實機結果見 TIMING 區塊。

TIMING 區塊（批次 4，零輸入；MEASURED 封包順序，不代表畫面已正確）：

| 格 | 延後送出的命中 HP | 擊倒 | 自動攻擊 | 規則詠唱－用戶端詠唱 | GCD 間隔－需要 | 能力技間隔－冷卻 |
|---|---|---|---|---|---|---|
| e24-pkthm30-1796767249 | 27／27 在 HIT 後 ≥0.6 s | 4／4 在最後一次 HIT 後 ≥0.6 s | —（THM） | 20 次全部 +0.006 s（CLIENTCAST：係數 0.982，規則 1.967 對預期 1.964；0 次 cast-shorter-than-client） | 最小 −0.003 s | 最小 +0.019 s |
| e24-pkgla40-1796767566 | 189／189 | 15／15 | 82 次 seq-0 顯示、0 次只剩飄字（之前 E24 批次 1 的 pkgla40 有 24 次 NOT shown） | — | 同上（兩格合計） | 同上 |

- hit_timing_gate.py：GATE PASS（0 違規）。
- timing_audit.py 的「HP 在 Effect 當刻或之前」：4 筆。這是配對方式造成的誤判：它把每筆 UpdateHpMpTp 配到最近的 Effect；HP 現在延後 0.6 s，上一下的 HP 剛好落在下一個 Effect 前 0.26 s，而立刻送出的 MP（帶舊 HP）也算成一筆 HP。這個工具的 HP 欄已不適用，HP 改用 hit_timing_gate（依 instance 與目標配對）。
- 沒量到：用戶端畫面的 HP 條與飄字何時動（螢幕關閉；擁有者 P1–P3）；EffectResult 0x3E2／0x118；隊友時序（本批的沙斯塔夏格有隊友，`TIMELINE ally-*` 見第 2b 節後的補記）。

### 4. 研究結果（MEASURED-static，用戶端執行檔與本機資料；沒有實機）

**任務鏈的阻擋點（work/e24/gate-closure.json，work/e24/tools/gate_closure.py）**：57 個鎖技能任務的前置閉包。每條職業鏈在 Lv5–15 就遇到第一個任務戰鬥：MRD 65849 Lv5；CNJ 65627、ROG 65662、GLA 65797、ACN 65992 Lv10；THM 65886、LNC 65591、ARC 65604、PGL 66094 Lv15。鏈中還需要 interact-eobj、deliver-item（M2）、wait-at-location、investigate、use-emote、use-action-at-location。多數 Lv30+ 的門檻還需要主線 66049（不在職業檔裡）。所以本批沒有任何職業任務能完整可玩，過渡規則 OF_QUEST_LOCK_INTERIM 繼續有效。

**任務戰鬥綁定（work/e24/research/qb/binding.json）**：Lv≤30 共 48 場。沒有任何 TC 用戶端的敵人配置；39 場 bound-reference（Sapphire 舊配置同 instance/base/位置，AkuTrack 一致，0 衝突）、7 場只有 AkuTrack（ROG QB90–96）、QB22 部分（base 639 無名）、QB53 沒有用戶端配置。有劇本的戰鬥：THM 15（睡眠＋藥）、ROG 10（潛行）、PGL 30、ROG 30。沒有敵人技能時間表；時限 30（單位分，INFERRED）。**慣例衝突（請協調者決定）**：野外怪已接受同一 Sapphire legacy_layout_candidate 等級，但 work/lane-scenes 把 Sapphire 接合只當 nameCandidate。

**任務戰鬥的導演流程（用戶端靜態）**：director 0x8006 在 0xb48cf0 註冊（factory 0xc7ed20）；QB 列來自目前區域 TerritoryType +0x28；開始 vf 0x910 送 CT 801 p1=0；DirectorUpdate 0x4000000x 對 QB 無作用；計時來自 Notice id 0 count 2（開始、長度）；DirectorVars seq 0xFE = 失敗。順序：InitZone → PlayerSpawn（+0x40 = 0x8006xxxx）→ ACS 100 → 等 CT 801 → Notice＋DirectorVars；GameProgress type 13 scene 60000 開始；通關 = scene 60001 再 6。（未實作）

**0x35（e21-eq3）**：EventFinish 0xb6ba40 不碰 fw+0x3c50；槽位在 marshal 0xb4f560 對每個狀態都會釋放。收到回覆就證明槽位已空，所以 e21-eq3 的 0x35 是零輸入造成的（沒人點對話）。修正方向：同時只有一個未回覆的 EventPlay；收到 0x35 重送該場景，不前進。（未實作）

**索引重用（INDEX_COOL_S）**：DeleteActor 0xa71670 以索引同步清除，0.48 s 重用不是原因。風險是「重用後才到的舊 DeleteActor 會刪掉新的角色」；目前前端是先送 DeleteActor 再釋放索引（bridge_front.py r_despawn），所以這個風險在現行順序下不會發生（MEASURED-static）。INDEX_COOL_S 保留。E22 的「用戶端沒送請求」要另找原因（見下）。

**用戶端拒絕目標 m153.2299756**：拒絕檢查有距離／判定圈（566）、高度（566）、面向（565）、視線從 y+2（562）、地面射線 12 m（563）；IsTargetable 需要模型已載入。花蠅群 BNpcBase 41 → ModelChara 59 是飛行群，y 範圍 −0.17..11.03。修正方向：y 貼地、新角色出現後延遲施放、記錄用戶端訊息 id。（未實作；繞過保留）

**Lv52+ 13 個任務（work/e24/research/lv52/records.json，以 work/quest-data/build_quest_steps.py 建）**：只有 67215 是純對話鏈；任務戰鬥 114／115／126／133／134／168 未改編；討伐步驟只有 BNpcBase（未綁 BNpcName）；use-emote 不支援。66134 的前置任務列為黑魔 67213，需再查（疑點）。

### 5a. 任務規則（本批完成的部分）

- AcceptBlock 一般化：TC ClassJobCategory 名稱（class-*.json 原文）→ 允許的職業（劍術士 GLA/PLD、格鬥士 PGL/MNK、斧術士 MRD/WAR、槍術士 LNC/DRG、弓術士 ARC/BRD、幻術士 CNJ/WHM、咒術士 THM/BLM、巴術士 ACN/SMN/SCH、雙劍士 ROG/NIN，各特職名稱只允許該特職）。成員關係 INFERRED（同 E14 咒術士規則；沒有重讀 ClassJobCategory 的每職業欄）。
- 新規則操作 `quest-op interact {questId, eobj}`：interact-eobj／wait-at-location／investigate／enter-area 步驟，EObj 必須是該步驟目標（playable.json 步驟的選用欄 `targetEobj`）。前端的路由（EObj 的 EventStart、到點判定 IC-QAREA-1）OPEN。
- 自檢：劍術士類別只允許 GLA/PLD；65797 的 wait-at-location 只接受 EObj 2001426（指定地點）。

### 5b. 通用任務機制與 2.0 覆蓋表（使用者 2026-12-08 指示：整個 2.0 主線＋Lv1–50 職業／特職任務，資料驅動，不手接）

**產生器（IC-QGEN-1，implementation_choice）**：work/e24/quest-tools/build_playable_general.py（E19 產生器的一般化副本；E19 原檔不變）。輸入同 E19：work/quest-data/cache/records.json（Quest 表＋Lua 靜態）、data/original-client/quests/scenes/<id>.json（場景對照）、NPC／怪物配置。改動：
- 路線門檻：任何 msq:* 或 class:* 成員（原本只限咒術士＋烏爾達哈）；三條主線路線都給 routeOrder。
- 職業類別：全部；接任務時規則端依職業檢查（ClientQuests.CategoryJobs）；每個職業的起始職業變體都保留。
- 等級上限 50（原本 20）。
- 物件／地點步驟（interact-eobj、wait-at-location、investigate、enter-area）不再排除：標 capability `eobj-interact`，步驟輸出 `targetEobj`（EObj id、名稱、區域、Level 列、座標、半徑）與 `areaRows`；use-emote → `emote`；attune-aetheryte → `attune`。
- 討伐數量規則同 batch-2（Quest 表 ToDoQty，沒有就用 Lua 計數器上限，`qtySource` 標示）。
- 不變的門檻：場景對照（不可有未對照步驟、不可只有 order-dp 對照）、NPC 配置、討伐目標要有 BNpcName 與怪物配置、計數器是 UI8、副本進場、大國防聯軍。
- 合併（work/e24/quest-tools/merge_install.py）：已安裝的 32 個條目原樣保留（含 batch-2 討伐數、E21 行會加入、66069 場景修正），新增 91 個，依前置任務重新排序並重算 needsTestGrant（只有前端會提供的任務能滿足後續任務的前置）。結果 123 個條目；安裝前的檔案存在 work/e24/quest-tools/out/playable.installed-before-e24.json。
- 前端不改：E20 D 的 capability 門檻（event_flow.SUPPORTED_CAPABILITIES = guild-join、scene-zone-move、hand-over）讓有 cutscene／attune／eobj-interact／emote／quest-battle 的任務留在清單但不會被提供，所以不會接了卡住。

**技能鎖過渡規則同步修正**：E23 的 OF_QUEST_LOCK_INTERIM 以「在 playable.json 裡」判斷鎖技能任務是否可玩；一般化清單會放進前端還不提供的任務（66608、66620、66633 是鎖技能任務，都被 capability 擋住），會把技能永久鎖住。改為 `QuestCatalog.Reachable`：在清單內、capability 都由前端提供、前置任務（all/any、別名）也同樣可達，才算可玩（src/Reimagined.Runs/ClientQuests.cs、RunService.QuestPlayable）。`targetEobj` 讀取同時接受 `eobjId`（產生器輸出）與 `eobjBaseId`。報酬選擇（optionalItems，合併後 41 條）沿用 IC-Q-CHOICE-1（規則端）與 scene_flow 的 choice，舊清單已有 8 條，不另設 capability。

**前端提供與否用前端自己的門檻判斷**：work/e24/tools/front_offer_check.py 只 import event_flow／scene_flow（不改檔、不連線），以 Lv50、前置全完成的鏡像呼叫 `_available`。實機批次模式（OF_SCENES_NEW=1、交物開啟）123 條中提供 100 條；預設模式 70 條（多出的是 scenesBlocked 與交物關閉）。結果 work/e24/front-offer.tsv。

**覆蓋表**：work/e24/quest-coverage.tsv（每個任務：步驟類型、狀態、阻擋原因、新角色可達、開場後可達、需要的 capability），彙總 work/e24/quest-coverage-summary.json，工具 work/e24/tools/quest_coverage.py。狀態只是 playable.json 成員＋前端門檻（MEASURED-static），本批沒有在用戶端跑完任何新任務。

| | 總數 | 前端會提供 | 在清單但被擋 | 擋住（產生器門檻） | 新角色可達 | Lv1 主線視為完成後可達 |
|---|---|---|---|---|---|---|
| 2.0 主線（msq-arr.json） | 298 | 71 | 16（cutscene 6、attune 7、emote 1、quest-battle 1、eobj＋QB 1） | 211 | 0 | 5（最高 Lv4） |
| 職業／特職 Lv1–50（class-*.json） | 183 | 29 | 7（eobj-interact 1、quest-battle 1、eobj＋QB 5） | 147 | 26（行會加入等 Lv1） | 26 |

全部 481 個任務需要的 capability（不論是否被擋）：eobj-interact 140、quest-battle 99、hand-over 65、scene-zone-move 64、cutscene 62、emote 10、guild-join 9、attune 7。被擋住的 358 個裡，91 個也需要任務戰鬥；只因場景對照被擋的 102 個。

擋住的原因（一個任務可有多個）：主線 場景只有 order-dp 對照 124、NPC 配置 87、討伐計數器不是 UI8 54、未對照步驟 46、討伐目標沒有怪物配置 31、副本進場 20、BNpcBase 沒有 BNpcName 19；職業 order-dp 100、BNpcBase 沒有 BNpcName 84、計數器 65、未對照步驟 55、副本進場 13。計數器一項多數是討伐目標的 ToDo 索引沒解出（255）。

**安裝時抓到的兩個規則端載入錯誤（已修）**：自檢第一次跑時 QuestCatalog.Load 例外，實機前端也會在啟動時同樣當掉：(1) 任務戰鬥的放置紀錄在 records 裡是沒有 seq 的「步驟」，產生器現在跳過並寫到任務的 `questBattles`；(2) 66335、66537 的討伐目標 ToDo 沒有 UI8 計數器，產生器新增門檻「討伐目標自己的 ToDo 必須有 UI8 計數器」。修正後 SELFTEST 67/67、test_event_flow 62/62。

每條主線第一個停下的任務：烏爾達哈 66207 美味的慰勞品（Lv4，order-dp）；格里達尼亞 65981 追蹤可疑者（Lv5，order-dp）；利姆薩 66079 海詞石窟的潛伏者（Lv5，eobj＋任務戰鬥）。新角色連開場都過不了：三城的歡迎任務需要 cutscene（開場區 181–183），冒險者入門需要 attune。

結論：整個 2.0 主線有兩類阻擋，規模相當：(1) 資料：場景對照（order-dp 只靠順序推定、未對照；需在用戶端量測每個 NPC 互動的場景號）、NPC 配置、討伐綁定；(2) 前端機制：EObj 互動（140 個任務）、任務戰鬥（99）、cutscene（62）、開場與 attune。

**主線需要的副本與任務戰鬥**：work/e24/quest-coverage-duties.tsv。主線與職業任務引用 26 個副本／討伐戰（沙斯塔夏 cfc 4 只有規則端戰鬥世界；其他 25 個沒做）與 100 場任務戰鬥（全部沒做：需要 director 0x8006；入口對照 order-dp 51、join 23、structure 13、order-exact 6、沒有 7）。

### 6. 偏離任務說明的地方

- 任務項目 1：規則端與資料產生器完成，playable.json 一般化擴充（第 5b 節）；前端（EObj 路由、到點、0x35 重送、任務戰鬥導演、emote）沒改，因為實機批次執行期間不能改前端 Python。依說明先做項目 2，再依使用者指示做通用機制。
- 副本：首領機制只用一般攻擊（沒有時間軸證據）；門與機關沒做；等級同步在第 8、10、11 節完成（前段時尚未做）。
- 推薦裝的副本來源是社群資料（LuminaSupplemental），不是 TC 驗證；而且實際遊玩大多拿不到（1b）。
- 節奏量測沒有每格都到 5 隻（見第 5 節）：起點附近只有少數怪，等重生約 60 s。

### 7. 剩下的缺口（依重要性）

1. 場景對照：224 個任務（主線 124、職業 100）只有 order-dp、101 個有未對照步驟；整個 2.0 主線的主要阻擋。需要每個 NPC 互動的場景號量測（或可靠的靜態規則）。
2. 開場：三城歡迎任務的 cutscene（開場區 181–183）與冒險者入門的 attune；沒有這兩個，新角色一個主線任務都接不到。
3. 任務戰鬥導演（0x8006）＋任務戰鬥規則接到原版路線（100 場）；之後才能接 Lv1–30 職業任務。
4. 討伐綁定：BNpcBase 沒有 BNpcName（職業 84、主線 19）、沒有怪物配置（主線 31）、計數器不是 UI8（46）。
5. 任務 EObj／到點的前端路由；0x35 重送修正；P9 自動前進測試輔助。
6. 副本（25 個沒有戰鬥世界）與沙斯塔夏：門／機關、首領時間軸、首領 HP、等級同步、寶箱標記位置、其他副本的戰鬥世界。
7. 推薦裝與實際取得一致（副本掉落）；節奏量測改用拿得到的裝備再量一次。
8. 用戶端拒絕目標修正（貼地、延遲）；check_enemy_names.py 擴充到 data/original-client/spawns。
9. event-entry、坐騎熱鍵列。

### 8. 副本物件／導演基礎（協調者 2026-12-08：擁有者「畫面上只有寶箱，沒有可以點的離開」）

依據（全部 REF，沒有官方伺服器封包）：EObj 位置 data/original-client/duties/cfc-4.json eventObjects（client_layout，LGB）；EObj Data 欄（事件處理器，0xF0000|列號＝GimmickAccessor）與 GimmickAccessor 第 6 欄類型由 TC 表產生到 data/original-client/duties/eobj-gimmicks.json（work/e24/tools/sheetq/gen_duty_eobjs.py；108 個 EObj、48 個 GimmickAccessor，MEASURED-static）；流程 REF Kawari events/gimmick.rs、server/director.rs、server/main.rs PlayInitialCutscene、zone_connection/zone.rs。

| 項目 | 做法 | 標籤 |
|---|---|---|
| 退出點 2000139（layout 3281180，(-314.3, 5.6, 348.7)，處理器 0xF0005，GimmickAccessor 類型 6 DutyExit）、捷徑 2000700（layout 4033735，處理器 0xF004A，類型 5 Shortcut） | FinishZoning 後以 ObjectSpawn EventObj 生成（OF_DUTY=1）；門、鑰匙、珊瑚、開關、漣漪、首領牆等其他 EObj 要等沙斯塔夏導演流程（REF Kawari content/s1d1_re.lua）才生成，避免關著的門擋路；OF_DUTY_EOBJS=all 全部生成看外觀 | MEASURED-static 資料；實機見下 |
| 點退出點 | Talk → EventStart(Talk)＋EventPlay scene 1（HIDE_HOTBAR）；回傳「只有一個結果且為 0」才算「是」（Kawari GimmickRectEventHandler.on_return）→ 規則 duty-op leave；其他回傳只結束事件。真實回傳樣本（e24-q1 op 710）是兩個結果，不會被誤判成離開 | 引擎檢查；用戶端的是／否畫面見下 |
| 捷徑 | 對話流程同上；傳送（pop range 參數未讀）OPEN | OPEN |
| 進場導演開場 | 用戶端 op 506（導演 EnterTerritory，真實樣本 0400038000000000）→ EventStart type 15＋EventPlay scene 1，flags 0xC53A401，參數 [0,0,0,5,14400,0,0,0,0,0,時限秒,0]；回傳後 EventFinish＋DutyCommence。8 s 沒回傳就自己 EventFinish、放開狀態並開始（避免玩家卡在事件裡）；OF_DUTY_INTRO=0 回到 E20 的 FinishZoning 立即開始 | REF Kawari；實機見下 |
| 副本中狀態（Duty Finder「退出任務」、ClientTrigger 819） | 原因：我們的 Conditions 792 是整包覆寫，從來沒有設 BoundByDuty（伺服器位元 9＝byte1 0x02）與 BoundByDuty56（28＝byte3 0x10）。現在進副本後保持這兩個位元（OF_DUTY_BOUND=0 關），換區時清掉。這是線索，還要實機確認 819 會不會出現 | REF Kawari condition.rs、zone.rs |
| 等級同步 | 規則端：FieldWorld.LevelSync[副本區]＝ClassJobLevelSync（沙斯塔夏 18，TC 表），在該區開始的 run（玩家與隊友）以 min(等級, 同步) 取技能、推薦裝規則、HP；高於同步的裝備不穿（原版是保留並壓物品等級，implementation_choice）。用戶端：UpdateClassInfo 126 u16 @6 synced（MEASURED-static：非 0 且低於職業等級時印 LogMessage 618 並顯示同步圖示），離開後下一次 FinishZoning 送 0 解除（619）。等級不超過同步就不送 | 規則端引擎檢查；用戶端畫面見下 |
| 通關 EXP 只給一次 | 同一次副本中最終首領重複倒下會被拒（Phase 已是 Cleared），不再給 EXP；離開保留獎勵；通關前離開＝放棄，不給任何東西、回到進場前位置。45→49 是 E24 前段 TC 數值直接加到專案曲線的舊錯（已改成 ParamGrow 換算，批次 5 Lv44 通關後仍是 44） | Duty checks 5/5 |
| 通關畫面與音樂 | 已有：ACS 109 0x40000002 {WinBGM 18}、ACS 130、ACS 131（E20） | 批次 5 實機記錄 |
| 通關後自動離開倒數 | 沒有找到原版副本通關後強制離場倒數的證據（副本計時照常走，玩家自行離開）；不做 | INFERRED／OPEN |
| 開始訊息裡的副本名稱是空的 | ACS 100 InitDirector 的 content id 送 4（InstanceContent 列，與 Kawari 相同），所以名稱不是從這裡來；推測用戶端從 Duty Finder 排隊／配對封包（我們沒送）取 ContentFinderCondition 名稱 | OPEN（線索） |
| 取得物品提示（toast） | ItemObtainedLogMessage opcode 本機未知（Kawari 也列 TODO） | OPEN |

單元檢查：test_e24_timing.py 25/25（真實封包樣本當 fixture：506、766 版面、710）、test_duty_director.py 51/51（E20 契約改設 OF_DUTY_INTRO=0；送出封包計數排除 ObjectSpawn 與 Conditions）、test_duty_front.py 12/12、test_bridge.py 61/61；規則端 Reimagined.Duty.Checks 5/5（新增 e24_clear_exp_once_per_run_leave_keeps_rewards_abandon_before_clear_returns）、自檢 68/68、戰鬥檢查 119/119。

### 9. 怪物技能對照表（研究，尚未接上引擎）

work/e24/mob-action-join.json 與 .md（work/e24/tools/mobjoin/）：446 個生成中的 BNpcName（野外 432、沙斯塔夏 15），311 個至少有一個有證據的技能、135 個沒有；514 列怪物×技能、152 個技能 id；56 個與舊資料衝突（33 個舊 id 是玩家技能列）。名稱全部與 TC BNpcName 一致。沙斯塔夏首領（BossMod／Sapphire／Kawari，社群，INFERRED）：銳牙夸爾 蓄能晶鬚 351（3.0 s，自身圓形，effect 3，omen 1）；麥迪森船長 第一戰 50% 以下撤退、第二戰 揚沙 1000＋50% 以下叫出四隻壞血野狗；海虎牙 鄧恩 水力球 556（3.5 s，90° 扇形，effect 6，omen 4 gl_fan090_1bf）、精準刺 722、跳衝刺 834，護衛 水槍 555、奇襲 835。沒有任何來源有威力；傷害百分比只能用 work/lane-mobdata/monster-damage-reference.md（implementation_choice）。

### 10. 批次 6／7 實機結果與擁有者回報的修正（2026-12-09）

批次 6（work/e24/live-batch-result-6.md，零輸入，螢幕開著）與批次 7（live-batch-result-7.md；擁有者在 dsas6 時看著）。衛生：0 個非本機連線、結束時 0 個監聽、0 個遊戲程序。

| 項目 | 結果 | 證據 | 標籤 |
|---|---|---|---|
| 「目前狀態無法使用」792 Casting 位元修正 | pkthm50：300 s 內 57 個意圖、57 個確認、0 個拒絕（批次 5 退步時 150 s 只出手 3 次） | e24-pkthm50 rules log | MEASURED |
| 退出點、捷徑 EObj 生成 | 兩個都送出（index 4／5）；OF_DUTY_EOBJS=all（40 個）時用戶端停在載入畫面（23:55 時鐘不動），不能用 | e24-dsas6 stdout `DUTY EOBJ spawn`；e24-dsasexit-1796774099-21／24／30.png | MEASURED |
| 開場與「開始！」 | 「開始！」橫幅、任務情報「天然要害沙斯塔夏溶洞」89:59、「打開珊瑚機關 0/1」 | e24-dsas6-1796773382-08.png | MEASURED（畫面） |
| 開場過場長度 | 不提早結束時，用戶端在 29.2 s 後回傳 scene 1（沒有參數）→ EventFinish＋開始；8 s 的保底在過場中途就結束事件，過場播完後畫面停在黑色（擁有者回報） | e24-dsasexit-1796775213 stdout `DIRECTOR intro returned` | MEASURED |
| 等級同步（用戶端） | 聊天「等級被同步到了18級。」、經驗條旁「18級」同步圖示、HP 218（Lv18） | e24-dsas6-1796773382-08.png | MEASURED（畫面） |
| 等級同步被打怪 EXP 解除 | 批次 7：打怪得 EXP 後顯示回到「44級」（UpdateClassInfo 沒帶同步），規則端也被 RefreshOriginalKit 拉回 Lv44（Lv35 的火炎 III 意圖） | e24-dsas6-1796774715-10.png；rules log `blm.fire_shift` | MEASURED → 已修 |
| BoundByDuty 792 | 進副本後送出 held {1:0x02, 3:0x10}；CT 819 沒有出現（沒有人按「退出任務」） | stdout `CONDITIONS 792 … held` | MEASURED；819 OPEN（要擁有者按） |
| 退出點是／否 | 測試輔助代按：用戶端 10 ms 內回傳 scene 1、沒有結果 → 只結束事件、不離開（正確，不是「是」）；沒有出現是／否視窗。可能原因：玩家離物件很遠（約 900 m）或物件類型 id 不對；要擁有者實際走到退出點點一次（click-session I10） | e24-dsasexit-1796775213 stdout `DUTY EOBJ return … params []` | MEASURED；是／否視窗 OPEN |
| 副本名稱空白 | 聊天「「」任務開始。」仍空白 | e24-dsas6-1796773382-08.png | OPEN |
| 戰鬥狀態閃爍 | 792 byte0 在打完一群、下一群開打時 30 ms 內 0x00↔0x02 | stdout `combat end` / `combat start` | MEASURED → 已修 |

擁有者回報後的修正（批次 8 驗證）：
1. 開場保底從 8 s 改為 150 s（OF_DUTY_INTRO_FALLBACK_S，implementation_choice），只在用戶端回傳 scene 1 時才 EventFinish（REF Kawari：導演 on_return 才結束）；45 s 還沒回傳時記 `SCENE watchdog`。
2. 過場期間整個世界暫停：前端在開場 EventPlay 時送規則 `scene on`、回傳（或保底）時送 `scene off`；規則端 Tick 在 InScene 時不推進世界（怪物 AI、仇恨、隊友與玩家出手、自動攻擊、DoT、GCD／冷卻與狀態計時都停），副本計時是用戶端自己的照走。implementation_choice（單人，整個世界停）。自檢新增「8 s 內沒有 cast／effect／intent／命中 HP／死亡」；閘門工具 work/e24/tools/scene_hold_gate.py 掃規則記錄 `SCENE hold on/off` 之間的 TIMELINE 出手行。
3. 戰鬥結束延後 1.5 s（OF_COMBAT_END_GRACE_S，implementation_choice）：期間又開打就維持戰鬥中，不再送 792 閃爍。
4. 等級同步：RunState.LevelCap，RefreshOriginalKit 不會超過同步；前端打怪 EXP 的 UpdateClassInfo 帶同步等級。Duty checks 6/6（新增 e24_level_sync_caps_the_run_and_survives_a_level_up_refresh）。

偏離：批次 7 執行中我改了前端 Python（bridge_front.py：場景暫停、開場保底、戰鬥結束延後、EXP 同步）；第二格 e24-dsasexit 啟動時已載入新程式碼（記錄裡有 `SCENE hold`），但規則端仍是舊版（不認得 `scene on`）。該格只用來看開場回傳與退出點，結果照上表標示。

### 11. 批次 8（擁有者在看）與之後的修正

work/e24/live-batch-result-8.md（e24-dsas6，規則端與前端都是新版）。衛生：0 個非本機連線、0 個監聽、0 個遊戲程序。

| 項目 | 結果 | 標籤 |
|---|---|---|
| 開場過場 | 擁有者可以照常跳過（18.5 s 後用戶端回傳 scene 1 → EventFinish＋開始），之後沒有黑畫面 | MEASURED（擁有者回報＋記錄） |
| 過場期間世界暫停 | scene_hold_gate：ticks 2886..3999（1113 ticks）之間 0 個出手行 → PASS | MEASURED |
| 戰鬥狀態閃爍 | 6 次「結束後 1.5 s 內又開打」不再送 792；剩下 5 次真正的戰鬥結束 | MEASURED |
| 拒絕 | client-refused 0（批次 7 為 67） | MEASURED |
| 等級同步 | 規則端整場沒有 Lv35 火炎 III 意圖（批次 7 有）；前端 EXP 的 UpdateClassInfo 帶同步 18 | MEASURED（記錄）；畫面待看 |
| 退出點 | 擁有者走到退出圈 (-314.3, 5.6, 348.8) 站上去並點擊：用戶端沒有送 Talk 766 或任何範圍事件，只有 UpdatePosition 與一個 op 492（04000000 49010000，再來 0）。所以沒有是／否視窗、不能離開 | MEASURED；根因 OPEN |

之後的修正（前端，單元檢查 test_e24_timing 31/31；尚未實機）：
- 退出圈：玩家站在 DutyExit EObj 2 m 內（OF_DUTY_EXIT_RADIUS，implementation_choice）時，伺服器播放該物件的 GimmickAccessor scene 1（每次進圈一次）；「是」的判斷改成 Kawari director.rs DutyExit 的 params[0]==0（沒有結果＝否）。用戶端為什麼不送 Talk 仍 OPEN：候選原因是我們的 ObjectSpawn 帶了事件處理器 id（Kawari 生成 LGB EObj 時 handler 留 0、radius＝LGB 縮放、bind_layout_id＝LGB 綁定）、物件可選取旗標（EObj 額外資料）或 op 492 的意義。
- 寶箱訊息：每個寶箱物品先送 TC LogMessage 1254「獲得了新的戰利品<物品>×<數量>。」再送原本的 750「獲得了「<物品>」。」（OF_COFFER_LOOT_LINE=0 關）。原版 Duty Support 寶箱會出哪幾行，本機沒有證據（INFERRED）；金幣行 1798「獲得了<n>Gil。」已登記 id，但沙斯塔夏寶箱只有物品，所以沒有用到；取得物品的 toast 仍 OPEN（opcode 未知）。

偏離：批次 8 執行中我又改了前端 Python（退出圈、寶箱訊息）；執行中的前端程序在開始時已載入舊版，不受影響，結果只代表上表的版本。

### 12. 套件與衛生（E24 收尾）

`sh work/e14/run-suites.sh work/e24/suites all`：50 項 exit 0；test_store_host.py、test_store_overlay.py 失敗（E23 起就失敗，未變）。第一次跑另有 5 項失敗，處理如下：
- Runs RealSaveMigration：新的 RunState.LevelCap 被寫進舊存檔 → 改成值為 0 時不寫（JsonIgnore WhenWritingDefault），舊存檔位元組不變。
- Quests：「32 個可玩任務」的斷言是 E24 IC-QGEN-1（32 → 123）之前的值，改成 123。
- JobSim rotation／roles／starters 金樣本：差異來自 E24 有意的規則改動（THM 星極火期間不回魔、秘銀暴風 Lv74 才加獸魂、騎士忠義量表讓聖盾陣時機改變），新樣本由 evidence/jobs/rotation-golden-*.txt 複製到 tests/Reimagined.JobSim/*-golden.txt。差異逐行歸因沒有做完（只看了舊的一側），歸因標 INFERRED；這是工程檢查，不代表輸出循環正確。
衛生：0 個 ffxiv_dx11／store-host 程序；54994–54996、17480 沒有監聽；所有批次 0 個非本機連線。

### 13. 收尾前的補強（顧問複查後）

- 退出圈點不到的線索（MEASURED，批次 8）：擁有者點擊期間 ClientTrigger 3（選目標）只選過寶箱 0x40f00001、清除（0xE0000000）與 0x4000000e，從沒有選到退出點 0x40000010；表示物件不能被選取。REF Kawari SpawnObject 的第 2 位元組是 not_targetable，我們一直送 1。副本 EObj 改送 0（OF_DUTY_EOBJ_BYTE2 可改回）；INFERRED，要擁有者再點一次。
- 對話沒回傳的保護：伺服器播放的物件對話 60 s 沒回傳就 EventFinish＋放開狀態（OF_DUTY_GIMMICK_TIMEOUT_S，implementation_choice），不會讓快捷列一直隱藏。單元檢查 32/32。
- 過場暫停一定會解除：前端換區時送 scene off，規則端換區時 InScene=false。
- 等級同步不會拿掉武器：裝備過濾在同步時用角色等級（原版保留裝備、壓物品等級；物品等級壓制沒做，OPEN）。
- 寶箱 1254 行改為預設關閉（OF_COFFER_LOOT_LINE=1 才送），因為沒有 Duty Support 會印這行的來源；只列為候選。
- 現在能用的離開方法：聊天輸入 `/say duty leave`（規則端 duty leave 測試輔助，回到進場前位置）。
- 沒有實機驗證：退出圈 2 m 觸發與可選取位元、對話逾時、同步下保留武器、打怪後畫面仍顯示 18 級。過場暫停只接了副本開場，首領與任務過場沒有。元素球畫面只有星極火 3 與靈極冰 1–3，角色周圍的球不清楚。首領仍只有一般攻擊；B 只有研究表。


## E25-B 離線寫手：裝備／數值（F）與 2.0 任務機制（G）（2026-12-09）

標籤：MEASURED-static（程式或資料的靜態量測）、INFERRED（推論）、OPEN（未知）、改編／implementation_choice（沒有來源，自己定的規則）。這一批沒有啟動遊戲、前端或任何監聽；以下全部是工程檢查，不代表可以玩。實機驗證項目在 work/e25b/click-items.md，前端要接的東西在 work/e25b/for-A.md。

### 1. 狀態總表

| 項目 | 狀態 | 標籤 | 證據 |
|---|---|---|---|
| F1 推薦裝規則（主屬性 → 物品等級 → 防禦，填滿每格，來源已驗證） | E24 已完成（IC-GEAR-2）；本批加「不含副本掉落」一層 `recommendedShopQuest`（其他輸出位元組相同，已比對） | T1 物品表＋本機商店／任務；副本來源 T3 | work/item-data/build_all.py、starter-and-progression.json |
| F2 f(WD) 用 ClassJob 係數 | E24 已完成；本批確認 work/e21/gen_original_scale.py（任務說明寫的 tools/job_audit/ 路徑不存在）重算的 k 與 level-health.json 一致，Lv90 白魔向量 3538 仍成立 | T1 | 乾跑輸出 |
| F3 f(DET) 140、坦克 Lv50 斜率 56 | E24 已改；本批對照本機 xivmath.ts:184（`140 * (det − baseMainStat) / levelDiv`）與 xivconstants.ts Lv50 `mainStatPowerMod {Tank 56, other 75}`：一致。Lv1–49 坦克斜率沒有來源，維持 75，INFERRED | T3（planner，本機副本） | work/lane-dmg-research/xivmath.ts、xivconstants.ts |
| F4 攻擊魔法威力＝主屬性；傷害路徑用主屬性 | E24 已完成（`ap = v[mainName]`）。DEX 職的「物理攻擊力」顯示值：consolegameswiki Attack Power 頁與 Attributes 頁都沒有寫角色視窗顯示 DEX 或 STR → 不改，OPEN | T3 查過、無答案 | PlayerStatPipeline.cs |
| F5 種族／性別、大國防聯軍、耐久 0、HQ／特殊加成、CanHq、每格上限 | E24 已完成；耐久 0 不計屬性的規則仍只有 T3（INFERRED），KO 磨損與修理後由 15 tick 重算（stats key 改變）；套裝效果（ItemSeries／ItemSpecialBonusParam）沒查，OPEN | T1／T3 | E24 §3b |
| F6 隊友裝備 | 規則端 API 完成：`RecommendedGear`（每職業×等級的套裝、物品列、數值）；外觀與數值接線請求 R8 給 A | implementation_choice IC-GEAR-COMP-1 | PlayerStatPipeline.cs、Server.Checks `e25b_companion_recommended_set_per_job_and_level_with_stats` |
| F7 Roguelike 倍率不進傷害路徑 | E24 已有檢查 `e24_original_kit_has_no_roguelike_damage_multipliers`，本批重跑通過 | MEASURED-static | PacingChecks.cs |
| F8 離線節奏矩陣 | 重跑兩層裝備（見第 2 節） | MEASURED-static（引擎模擬） | work/e25b/pacing/ |
| G1 覆蓋表 | 完成，可重跑 | MEASURED-static | data/original-client/quests/coverage-arr.json、evidence/quests/coverage-arr.md、work/e25b/tools/quest_coverage_arr.py |
| G2 通用步驟機制 | 部分：規則端每種步驟類型都有處理（多目標計數、情感動作、任務戰鬥結果、副本通關、attune 前置、use-action-at-location）；清單內 123 個任務的規則走查 113 個從接任走到交付（9 個行會加入另測、67636 調查步驟沒有 EObj 目標）；清單外 358 個任務沒有可載入的步驟定義（被資料擋）。解鎖連結與前置鏈沿用 E23／E24（沒有新做）。前端接線請求 R1–R7 | 引擎檢查 | ClientQuests.cs、RunService.Quests.cs、QuestHost.cs |
| G3 任務戰鬥 | 規則端資料與狀態完成（QuestBattleDef／QuestBattleRun）；22 個門檻任務對照表（19 個資料完整、3 個缺）；導演 0x8006 請求 R5 | 改編（波次、勝負）；名稱 reference | data/original-client/quest-battles/gating-class-quests.json、QuestBattles.cs |
| G4 playable.json | 只做加法（步驟 emoteIds 等、任務 instances）；沒有新任務能放進「前端提供」：被擋的原因是資料（場景對照、配置、討伐綁定）與前端機制，不是規則端 | MEASURED-static | 第 3 節 |
| G4 Lv52+ 13 個任務 | E24 已研究（work/e24/research/lv52/records.json），本批沒有新增 | — | — |

### 2. 離線節奏矩陣（Server.Checks `matrix`，9 職業 × Lv1/10/20/30/40/50；修正後的公式；沒有調整倍率、威力或怪物 HP）

每格「動作命中數／首擊到死亡秒數」。A＝推薦裝（含副本掉落，IC-GEAR-2）；S＝不含副本掉落（商店＋任務＋起始武器）。Lv30 以上仍用職業（THM／CNJ…）的 ClassJob 係數（矩陣角色沒有做特職任務），套裝本身是依特職選的（equipAs）。

| 職業 | Lv1 | Lv10 | Lv20 A／S | Lv30 A／S | Lv40 A／S | Lv50 A／S |
|---|---|---|---|---|---|---|
| THM | 2/2.5 | 4/7.5 | 3/5.0 ／ 4/7.5 | 5/10.0 ／ 5/10.0 | 5/9.5 ／ 6/12.0 | 3/4.5 ／ 4/7.0 |
| CNJ | 3/5.0 | 7/16.5 | 4/7.5 ／ 5/10.0 | 6/12.5 ／ 7/15.0 | 6/12.5 ／ 7/15.0 | 4/9.0 ／ 5/11.5 |
| GLA | 2/2.5 | 4/7.5 | 3/6.5 ／ 4/7.5 | 4/7.5 ／ 4/7.5 | 6/12.5 ／ 6/12.5 | 4/6.5 ／ 5/7.5 |
| MRD | 2/2.5 | 3/5.0 | 3/5.0 ／ 3/6.5 | 3/5.0 ／ 3/6.5 | 5/10.0 ／ 6/12.5 | 3/5.0 ／ 4/7.5 |
| PGL | 2/2.5 | 3/5.0 | 3/5.0 ／ 3/6.5 | 4/7.5 ／ 5/10.0 | 6/12.5 ／ 7/15.0 | 3/5.0 ／ 4/7.5 |
| ARC | 2/2.5 | 4/9.5 | 5/6.2 ／ 6/8.7 | 6/9.5 ／ 7/11.2 | 7/11.2 ／ 8/13.7 | 4/3.7 ／ 5/6.2 |
| ACN | 2/2.5 | 4/5.0 | 3/2.5 ／ 4/5.0 | 4/5.0 ／ 5/7.5 | 5/7.5 ／ 5/7.5 | 3/2.5 ／ 4/5.0 |
| LNC | 2/2.5 | 4/7.5 | 3/6.5 ／ 4/7.5 | 4/7.5 ／ 4/9.5 | 6/12.5 ／ 7/15.0 | 4/7.5 ／ 5/10.0 |
| ROG | 2/2.5 | 4/7.5 | 3/6.5 ／ 4/7.5 | 5/7.5 ／ 5/7.5 | 7/12.5 ／ 8/15.0 | 4/6.5 ／ 5/7.5 |

- 對擁有者目標（THM 約 4 發、約 10 秒）：A 層 Lv10 4/7.5、Lv30 5/10.0、Lv40 5/9.5 接近；Lv20 與 Lv50 比目標快（3 發）。S 層 Lv20 4/7.5 剛好，Lv40 6/12.0 偏慢。照實報告，沒有補正。
- A 層與 E24 的 work/e24/pacing/matrix-spec.tsv 相同，只有 ARC Lv20／40／50 不同（5/6.2 對 5/5.0、7/11.2 對 7/10.0、4/3.7 對 5/5.5）。用 E25-B 改動之前建置的 Server.Checks（work/e25b/suites-baseline）重跑，結果與本批位元組相同（work/e25b/pacing-baseline/）：差異在 E25-B 之前就有，來自 E24 矩陣之後的某個改動，原因未查。
- CNJ Lv10 7 發 16.5 s 仍明顯偏慢（E20 起已知），沒有調整。
- 矩陣角色種族 1（`Compute(job, level, 1, …)`）；自動攻擊有模擬（AutoAttacks=true）但不算進命中數；詠速、HQ 與魔晶石不在模型裡。
- THM 的 k（每威力傷害）A／S：Lv20 0.599／0.478、Lv30 0.734／0.639、Lv40 1.138／0.949、Lv50 3.155／2.546。

### 3. 2.0 任務覆蓋（G1；工具會重跑，數字是 2026-12-09 的值）

三欄分開：規則端支援（每個步驟「類型」都有規則；不是逐任務走查，走查見第 4 節）、前端提供（在 playable.json 且 capability 都在 event_flow SUPPORTED_CAPABILITIES＝guild-join、hand-over、scene-zone-move；這是實機批次模式 OF_SCENES_NEW=1、OF_QUEST_ALLOW_HANDOVER=1 的數字，預設模式 E24 量到 70）、實機驗證（只有記錄過的：65881 E13 測試輔助、65719 行會加入）。

| | 總數 | 前端提供（＝可玩） | 在清單但被前端擋 | 被資料擋 | 規則端支援 | 實機驗證 | 新角色可達 | 開場視為完成後另外可達 |
|---|---|---|---|---|---|---|---|---|
| 2.0 主線 | 298 | 71 | 16（attune 7、cutscene 6、emote 1、quest-battle 1、eobj＋QB 1） | 211 | 295（3 個是 unknown 步驟） | 0 | 0 | 5（開場 11 個 Lv1 任務視為完成） |
| 職業／特職 Lv1–50 | 183 | 29 | 7（eobj＋QB 5、eobj 1、QB 1） | 147 | 183 | 2 | 26 | 26 |

被資料擋的原因（一個任務可有多個）：主線 場景只有 order-dp 124、NPC 配置 87、討伐計數器不是 UI8 54、未對照步驟 46、討伐目標沒有怪物配置 31、副本進場 20、BNpcBase 沒有 BNpcName 19；職業 order-dp 100、BNpcBase 沒有 BNpcName 84、計數器 65、未對照步驟 55、副本進場 13。最多的單一原因組合：只因 order-dp 59、只因 NPC 配置 39、只因 BNpcBase 沒有名稱（含計數器）38。

主線與職業任務需要 126 個副本／討伐戰／任務戰鬥（coverage-arr.json `duties`）：沙斯塔夏（cfc 4）有規則端戰鬥世界，任務推進走新的 duty-cleared（前端呼叫待 R6）；任務戰鬥有資料檔的列為「規則資料就緒、導演未接」；其他沒有做。order-dp 場景量測清單 2359 筆（`sceneMeasurements`）給 A／擁有者量測。

### 4. 通用步驟機制（G2，規則端；Quests.Checks 35/35，新增 10 個 e25b_*，含清單內任務走查與全部 101 個任務戰鬥檔載入）

| 步驟類型 | 規則 | 前端需要（for-A.md） |
|---|---|---|
| talk（ToDo 數量 > 1） | 不同 NPC 各算一次，計數在 ToDo 的 UI8 計數器，到數量才前進（之前第一個就前進；受影響的只有 66094，目前前端不提供）。IC-QSTEP-1 | 不用改 |
| interact-eobj／investigate／wait-at-location／enter-area | 目標 EObj；數量 > 1 時用前端給的 instance 區分；同一個 instance 只算一次 | R1、R2 |
| use-action-at-location | 再檢查 action 在步驟的 actionIds；沒資料＝拒絕 | R1 |
| use-emote | NPC＋emote id（記錄的 emoteIds；69393 已補進 playable.json）；數量 > 1 要不同 NPC | R4 |
| quest-battle | `battle-result`：勝利前進；失敗留在原步（改編） | R5 |
| instance-entry | `duty-cleared {cfcId}` 推進所有等這個副本的任務 | R6 |
| attune-aetheryte | 步驟最後的對話要先有任何一個 attune（哪一個以太之光不在步驟資料，INFERRED） | 前端的 attune capability |
| accept／report／kill／deliver-item／guild-join | 不變 | — |

存檔：新的 `Credited`（多目標步驟已算過的目標）是 null 時不寫，舊存檔位元組不變（檢查 e25b_credit_set_is_not_written_for_older_save_shapes）。

**技能鎖的約束**：QuestCatalog.FrontServedCapabilities 必須和 event_flow 的 SUPPORTED_CAPABILITIES 一樣；B 沒有加任何 capability（先加會把技能鎖在前端不提供的任務後面）。

### 5. 任務戰鬥（G3）

- 資料：data/original-client/quest-battles/<id>.json（QuestBattle 表＝client-sheet：時限、等級同步、區域；敵人配置＝pack-reference Level 列；名稱＝Sapphire 舊配置的 BNpcName id，顯示名稱從 TC 表讀；波次與勝負＝改編）。E24 的協調者問題（Sapphire 舊配置算不算任務戰鬥的綁定）仍未決，每個敵人保留 tier。
- 規則：QuestBattleRun——開始給第 1 波，一波全倒才出下一波，首領波倒下＝勝；玩家倒下或超過時限（表值 30，單位分，INFERRED）＝敗。QB 7（65591）檢查：12 波、首領最後、時限 1800 s、等級同步 19。
- 名稱：gating 檔 397 個敵人／盟友的 nameTC 逐一對 TC BNpcName 表（tools/job_audit 的 read_sheet）0 不符；check_enemy_names.py 1902 個 0 問題（work/e25b/check-enemy-names.log）。QB 91／92／10 有敵人只有 E24 綁定研究的名稱（AkuTrack 觀測），`QuestBattleDef.Load(path, GatingNames(dir)[id])` 會用上，檢查保證 Complete 與 gating 狀態一致。
- 22 個門檻任務（gating-class-quests.json）：19 個任務的戰鬥資料完整（rules-data-complete）；缺的 3 場：QB 53（65997 巴術士 Lv30，沒有用戶端配置）、QB 72（66608 龍騎士 Lv50）、QB 76（66620 白魔 Lv50）有敵人沒有 BNpcName。Lv45／50 的戰鬥多數沒有 E24 綁定研究（E24 只做 Lv≤30；只有 reference 候選）。全部的進場場景只有 order-dp 或未對齊（量測項）。
- 沒有任何任務戰鬥在用戶端跑過；導演 0x8006 沒接（R5）。

### 6. 安裝的資料（全部是加法，已驗證去掉新鍵後與舊檔相同）

- playable.json：步驟 `emoteIds`（1 個）、任務 `instances`（work/e25b/tools/enrich_playable.py；備份 work/e25b/out/playable.installed-before-e25b.json）；產生器 build_playable_general.py 也會輸出這些鍵。
- starter-and-progression.json：每職業 `recommendedShopQuest`。
- 新檔：quest-battles/gating-class-quests.json、quests/coverage-arr.json、evidence/quests/coverage-arr.md。

### 6b. 偏離與注意

- 物品資料是原地重建（work/item-data/build_all.py 直接寫 data/original-client/items/，非原子寫入），時間 2026-12-09 02:53:04–02:53:06；items／loot／quest-rewards／shops 位元組相同，只有 starter-and-progression.json 多了新鍵。A 當時若正在啟動批次，可能讀到寫到一半的檔（已在 for-A.md 告知）。
- 改了 tests/Reimagined.Server.Checks/PacingChecks.cs（PACING_GEAR、隊友套裝檢查）與 PlayerStatPipeline.cs（RecommendedGear、過時註解）。
- 最後一次 `sh work/original-front-build.sh` 失敗：A 的實機程序鎖住 work/original-front-build 的 DLL（MSB3027）；該資料夾的 DLL 是舊的、沒有被部分覆蓋的證據未查。同一份原始碼建置到 work/e25b/suites 成功（樹可以編譯）。
- QuestHost：`quest-result` 多了 `updated`；OnEmote（Program.cs:784 已有的 CT 500 掛鉤）在 target 是數字 ENpcBase id 時把情感動作交給規則。
- 沒做：套裝效果規則研究、F4 的本機搜尋（只查了 consolegameswiki 兩頁）、66134 前置 67213 的疑點、討伐綁定的資料研究。

### 7. 要實機確認的（擁有者／A；都要等 A 接上請求）

work/e25b/click-items.md：B-G1 EObj、B-G2 到點、B-G3 情感動作 69393、B-G4 任務戰鬥 65886、B-G5 副本推進任務、B-F6 隊友套裝、B-F8 不含副本裝的節奏。

### 8. 剩下的缺口（依重要性）

1. 前端機制（A）：EObj 互動與到點（140 個任務）、任務戰鬥導演（99 個任務、22 個技能門檻）、過場（62）、情感動作、attune、0x35 重送。沒有這些，覆蓋表的「前端提供」不會變。
2. 場景對照：224 個任務只有 order-dp（2359 筆量測清單已產生）。
3. 討伐綁定：BNpcBase 沒有 BNpcName（112 個目標）、討伐 ToDo 索引沒解出（79 個是 ToDo 255）、沒有怪物配置。同一個 BNpcBase 在野外資料會對到多個名稱（例如 769 → 367／3099），所以不能直接用 base 推名稱；要從任務 Lua 或 Level 列找證據。
4. NPC 配置：19 個對話目標與約 30 個任務的接任／交付 NPC 不在配置檔。
5. 隊友裝備接線（R8）；DEX 職物理攻擊力顯示（OPEN）；套裝效果規則（OPEN）；耐久 0 規則只有 T3。
6. 節奏：A／S 兩層對擁有者目標都有偏差（THM Lv20／50 偏快、S 層 Lv40 偏慢、CNJ Lv10 偏慢），照實報告；要實機重量。

### 9. 改動的檔案

src/Reimagined.Runs/ClientQuests.cs、src/Reimagined.Runs/QuestBattles.cs（新）、src/Reimagined.Runs/RunService.Quests.cs、src/Reimagined.OriginalFront/QuestHost.cs、src/Reimagined.Server/PlayerStatPipeline.cs、tests/Reimagined.Quests.Checks/Program.cs、tests/Reimagined.Server.Checks/PacingChecks.cs、work/item-data/build_all.py、work/e24/quest-tools/build_playable_general.py、work/e25b/tools/（enrich_playable.py、build_gating_qb.py、quest_coverage_arr.py）、上面第 6 節的資料檔。

### 10. 套件（E25-B）

`sh work/e14/run-suites.sh work/e25b/suites dotnet`：16 項中 15 項 exit 0（Combat、JobEngine、JobQuests、Domain、Server、golden、rotation、roles、starters、Items、Quests 35/35（之後追加兩項，單獨重跑）、Travel、Duty、Store、selftest）。Runs 第一次 exit 1：`deferred_writer_survives_process_kills_mid_write_and_replays_operations_once`（殺程序時序檢查，當時另一組套件同時在跑）；單獨重跑 0 失敗（work/e25b/suites/logs/run-Runs-rerun.log）。同時跑的基準組（work/e25b/suites-baseline，前段在 E25-B 改動之前建置）全部 exit 0。Python 套件（需要埠）屬於 A，沒有跑。

## E25-C 離線寫手：2.0 主線與職業任務的資料卡點（2026-12-09）

標籤：MEASURED-static（程式或資料的靜態量測）、INFERRED（推論）、OPEN（未知）。這一批沒有啟動遊戲、前端或任何監聽，也沒有改 A 的檔案；以下全部是工程檢查，沒有一項在用戶端實際玩過。安裝時間與給前端的請求在 work/e25c/for-A.md，點擊檢查在 work/e25c/click-items.md。

### 1. 覆蓋前後（quest_coverage_e25c.py；data/original-client/quests/coverage-arr-e25c.json、evidence/quests/coverage-arr-e25c.md）

| | 主線 298：可玩／資料完整等前端／卡住 | 職業 Lv1–50 183：可玩／資料完整等前端／卡住 |
|---|---|---|
| E25-B coverage-arr | 71／0／211（含 listed-held） | 29／0／147 |
| E25-C（已安裝） | 102／58／122（含 16 個 listed-held） | 39／12／125（含 7 個 listed-held） |

- playable.json 從 123 增為 164（R0：前端已提供全部所需能力的新任務才列入），原本 123 個保留。
- data-ready-e25c.json 有 70 個資料完整、等前端能力的任務：cutscene 29、event-enemies 18、eobj-interact 14、instance-duty 14、quest-battle 13。其中 event-enemies 的 18 個還要等規則端：討伐沒有 ToDo 計數器，QuestCatalog 目前不收（`waitsForRules`）。

各類卡點前→後（主線／職業）：

| 卡點 | 主線 | 職業 |
|---|---|---|
| order-dp | 124 → 92 | 101 → 92 |
| 步驟沒對照到場景 | 46 → 26 | 55 → 23 |
| NPC 配置 | 87 → 3 | 4 → 2 |
| 計數器不是 UI8 | 54 → 3 | 65 → 2 |
| 沒有出生群組 | 31 → 0 | 1 → 1 |
| 缺 BNpcName | 19 → 14 | 84 → 65 |
| 步驟類型未處理 | 16 → 0 | 12 → 0 |

新標籤：K2 OPEN 主線 13／職業 15；K1 無計數器 主線 12／職業 17。

### 2. 方法與標籤

**場景對照**（work/e25c/tools/scene_event_order.py）
- IsAcceptEvent 事件表與 Quest 表的 listener 順序合併。
- 定義 `SEQ_s_ACTORk = scene` 直接採用（MEASURED-static）。
- 錨點之間用規則 F2：單元數等於事件數時，依序一對一配對（INFERRED）。留一驗證 all 336/336、ae 46/46；與 Sapphire 3.3 對照 confirmed 100 一致／4 不一致。
- 升級規則 IC-E25C-SCENE-2：define、以及沒有不一致的 confirmed 升為 order-exact；changed／created 只有 Sapphire 一致才升級。
- 進副本的步驟不受場景門檻管，以 DutyCleared 推進（IC-E25C-SCENE-1）。
- 精修 212 個檔、安裝 207 個；清單內 5 個任務沒有替換（見 for-A）。

**討伐綁定**（kill_bindings.py → kill-bindings.json）
- BNpcName 來源：GetBattleNpcNameId hook（client-lua-static）、舊版配置出生群組、素材包候選。只有剩下唯一候選才綁定：綁定 98、沒有候選 220、多個候選 11（列在 work/e25c/out/kill-bindings-report.json）。
- 名稱逐字檢查：work/e25c/tools/check_e25c_names.py 對 kill-bindings、spawn-groups-e25c 與 playable.json 的討伐名稱共 256 筆，0 個問題。tools/job_audit/check_enemy_names.py 也跑了（1902 筆、0 問題），但它只讀 enemy-bindings.json，不涵蓋本批檔案。

**事件敵人**
- ToDo-255 listener 是任務自己生成的敵人，位置在 Level 表 Type 9（Object = BNpcBase）。整理在 spawn-groups-e25c.json：96 群、178 個位置、230 個沒有名稱。
- K1（步驟沒有對話目標）：殺完就完成步驟，INFERRED（Sapphire 66054）。
- K2（步驟另有對話目標）：是否必須先殺完是 OPEN。

**NPC 配置**（npc_placements.py）
- 新裝 12 個區域檔：lane-world-data 的建置，加上 351 與 395。
- npc-placements-e25c.json：69 個配置、3 個仍缺（134、137、140）、3669 個 Quest 表出現區間。

**步驟類型**
- instance-entry 與 use-action-at-location 現在會產生定義，步驟類型缺口為 0。
- definitions-e25c.json 有 518 個任務定義（卡住的任務保留缺口）。

**66134 → 67213**（MEASURED-static）
- 兩者都是戰士 Lv56–58 任務（JobWar580／JobWar561），不是黑魔任務，也不在 Lv1–50 範圍內。

### 3. 依賴檢視（dependency_view.py → dependency-e25c.json、evidence/quests/dependency-e25c.md）

新角色各路線的第一個卡點：
- 烏爾達哈：66130（listed-held：cutscene）
- 格里達尼亞：65575（listed-held：cutscene）
- 利姆薩：65643（order-dp）

職業鏈第一個卡點（都是 Lv5）：

| 職業鏈 | 任務 | 卡在 |
|---|---|---|
| ACN | 65991 | BNpcName、K1、order-dp |
| ARC | 65582 | order-dp |
| CNJ | 65584 | BNpcName |
| GLA | 65792 | BNpcName、order-dp |
| LNC | 65583 | BNpcName、步驟沒對照 |
| MRD | 65849 | order-dp |
| PGL | 66090 | order-dp |
| ROG | 65646 | 沒有出生群組 |
| THM | 65883 | BNpcName、NPC 配置、order-dp |

### 4. 還需要實機量測

- R7 最小清單：work/e25c/live-scene-list.md，103 個任務、344 個互動。只列唯一卡點是 order-dp 的任務；先量首卡 65643、65582、65849、66090。
- K2：28 個任務。
- EVENTACTION 播放順序：6 個案例。

### 5. 測試

- tests/Reimagined.Quests.Checks 新增 3 項 E25-C 檢查（R0、definitions／data-ready、討伐名稱），任務數改為 164。單獨建置執行 38/38 通過（work/e25c/suites-q/run.log）。
- 完整套件結果：`sh work/e14/run-suites.sh work/e25c/suites dotnet` 全部 exit 0（Combat、Runs、JobEngine、JobQuests、Domain、Server、golden、rotation、roles、starters、Items、Quests 38/38、Travel、Duty、Store、selftest；Quests 在測試修正後 04:58 建置）。
- A 的 work/original-client-run/test_event_flow.py:863 斷言 123 個任務，現在會失敗；已在 for-A 第 6 節請求更新。

## E25-A 副本導演（沙斯塔夏）、怪物技能、退出與返回、隊友同步（2026-12-09，實機寫手）

標籤：MEASURED（實機畫面或用戶端封包）、MEASURED-static（資料或程式的靜態量測）、INFERRED、OPEN、改編／implementation_choice。所有實機批次都是**零輸入**（TEST AID 驅動，`accept_run=False`），不是擁有者遊玩；擁有者點擊項目在 work/e25/click-session.md 的 P 節（E25 新項 P1–P19），啟動器 work/e25/Play-ClickTest.cmd。

### 1. 狀態總表

| 項目 | 狀態 | 標籤 | 證據 |
|---|---|---|---|
| 退出點 EObj＋是／否視窗 | 完成（視窗出現） | MEASURED | evidence/original-client/e25-dsas25-111.png（「確定要退出任務嗎？ 是/否」） |
| 退出後回到進場前位置 | 完成（零輸入路徑）；擁有者按「是」的路徑待點 | MEASURED（log＋畫面） | e25-dret1/2/3 與 e25-dsasdir2：FinishLoading、ZoneInitAck、之後的 POS ping 都在出發點 (-113.49, 17.63, 329.06)；e25-dsasdir2-353.png 畫面在中薩納蘭 |
| 返回凍結的原因 | 修正方向確定：不是 TerminateDirector、也不是 BoundByDuty（dret1/2/3 三種組合都回得去）；先前卡住的 dsas25 是 TEST AID「代答是」後用戶端是／否視窗沒關 | MEASURED（dsasdir 畫面 019–030：代答後視窗仍在，之後每次 EventPlay 立刻回 -1）；凍結與開著的視窗相關 INFERRED | e25-dsasdir-019.png、e25-dsasdir-030.png、e25-dsasdir-*-stdout.log |
| 返回後副本 HUD 殘留 | 已修（batch 4）：不送 TerminateDirector 時回到野外仍顯示「任務情報／天然要害沙斯塔夏溶洞／時間」；改為返回區域載入 3 秒後送 ACS 101（OF_DUTY_TERMINATE=after，預設） | 殘留 MEASURED（e25-dsasdir2-353.png）；修正 INFERRED，見第 5 節 batch 4 | bridge_front.py `_director_on_result` |
| 退出離開時機 | 按「是」後 EventFinish，1.5 秒後才離開（OF_DUTY_EXIT_DELAY_S，implementation_choice） | INFERRED | bridge_front.py |
| 捷徑 2000700 | 規則完成（Kawari pop range，首領倒下後換點；是 → 2 秒後傳送）；零輸入沒驗（捷徑不在導演步驟內） | MEASURED-static | director-4.json shortcutPopRanges；click-session P16 |
| Duty Finder「退出任務」CT 819 | 已接（E24）：CT 819 → leave；本輪沒有零輸入驗證 | INFERRED | click-session P15 |
| 通關畫面／音樂／自動離場 | 通關結算 ACS（E24）；勝利 BGM 由 InstanceContent WinBGM 18；自動離場沒有原版證據，不做 | OPEN（自動離場） | E24 §8 |
| 副本名稱「「」任務開始。」空白 | 未解：InitZone extra 0x20 無效 | MEASURED（e25-dsasname）／OPEN | e25-dsasname-* |
| EObj 載入凍結 | 修正：EObj 用獨立 object index 39..8，32 個同時生成不凍結；PopType 1 中 8 列無名、無 Kawari／Sapphire 用途者不生成（implementation_choice） | MEASURED（e25-dsasall） | e25-dsasall-026.png（「打開珊瑚機關：0/1」） |
| 沙斯塔夏導演流程（Kawari s1d1_re.lua） | 完成並全程跑通：錯珊瑚（2035 哇！毒液！＋中毒＋水母）→ 對珊瑚（2034）→ 隱藏開關 → 銳牙夸爾（2012/2014）→ 開關第二次 → 麥迪森 #1＋手下 → 鑰匙在屍體處 → 船長室門 → 蛇尾海盜 → 海人門鑰匙 → 海人門 → 麥迪森 #2（50% 時 2038 麥迪森船長放出了壞血野狗＋4 隻）→ 鄧恩（2012/2013/2014）→ 通關 → 退出 → 返回 | MEASURED（聊天訊息畫面＋log） | e25-dsasdir2-048.png 聊天欄、e25-dsasdir2-*-stdout.log `DIRECTOR log ...` |
| 過場 175／176 | 不播（記錄 `DIRECTOR cutscene N not played`） | OPEN | — |
| 怪物技能（野外） | 完成：TC 動作 ActorCast、範圍、詠唱結束判定位置、狀態 | MEASURED（e25-mob153：MOBSKILL 24、MOBCAST 11、狀態 7；目標列「怨念」與橘圈） | e25-mob153-013.png |
| 怪物技能（副本首領） | 完成：HP ×1 後銳牙夸爾 351（圓）、鄧恩 556（扇）有詠唱條與預兆，詠唱結束判定位置 | MEASURED（e25-dsasdir4 畫面 32／94 與 rules log）；麥迪森 1000 只在 dsasdir3 出現一次 | 第 5b 節 |
| 隊友等級同步 | 完成：隊友數值改用副本同步等級（Lv18 推薦套裝；之前 Lv44 套裝＋out 1.47） | MEASURED（dsasdir3／4 `COMPANION gear ... Lv18 set15`） | Program.ApplyCompanionStats |
| 隊友離開範圍、LB | E24 已有（隊友依 footprint 走出範圍；終頭目 2 條 LB）；本輪首領太快沒有量到 | INFERRED | — |
| 副本配置 HP | Kawari planmap HP 原樣（×1；E25 前段 ×0.35 已撤回） | MEASURED-static（92 列 0 不符） | data/original-client/spawns/encounters/1036.hp.json |
| R6 副本通關推進任務 | 完成：通關 award 時 quest-op duty-cleared | 引擎（self-test `DUTY quests duty-cleared cfc 4`） | selftest-8.log |
| R8 隊友數值 | 完成（推薦套裝數值）；外觀未接 | 引擎 | work/e25a/for-B.md |
| 量表（lane-gauge-audit） | 本輪沒有新做（E24 已做的不變；其餘見 tasks.md） | — | work/lane-gauge-audit/audit.md |
| 時序（lane-timing-audit） | 本輪沒有新做；timing_audit.py 沒重跑 | — | — |
| 寶箱訊息、物品 toast | 沒做（toast opcode OPEN） | OPEN | — |
| ROG 節奏、寵物 | 沒做 | — | — |

### 2. 返回 A/B（e25-dret1/2/3，各 120 s，duty start 15 s、duty leave 60 s，控制指令離開＝沒有開著的視窗）

| run | TerminateDirector | BoundByDuty | 返回後用戶端 |
|---|---|---|---|
| dret1 | 不送 | 清除 | FinishLoading＋ZoneInitAck＋Ping，位置＝出發點 |
| dret2 | ACS 101 在換區前（E20–E24 行為） | 清除 | 同上 |
| dret3 | 不送 | 保留 | 同上 |

結論：E24 以來的「返回凍結」不是這兩項造成。dsas25（凍結）與這三個的差別是：dsas25 用 TEST AID 代答退出點的「是」，用戶端的視窗沒有關。

### 3. TEST AID 改成 silent（預設）

dsasdir（25 分鐘）卡在第一步之後：代答藍珊瑚「是」後，用戶端的 GimmickYesNo 視窗一直開著（畫面 019–030），紅珊瑚的 EventPlay 每次在 20–50 ms 內回 -1。改成 OF_DUTY_DIRECTOR_AUTO_MODE=silent（預設）：不開用戶端視窗，直接以「是」回答導演；視窗本身已由 e25-dsas25-111、e25-dsasdir-019 量到。舊模式 `prompt` 保留（只適合拍一張視窗畫面）。

### 4. 導演流程全程（e25-dsasdir2，silent，HP ×0.35，隊友未同步）

約 195 秒走完全程（log 時間 1796762860 進場 → 1796763055 返回）。聊天欄（e25-dsasdir2-048.png，MEASURED）：「哇！毒液！」「別的地方好像有什麼動靜。」「距豹子窩被封鎖還有15秒。」「豹子窩的封鎖解除了……」「距第一舷梯門被封鎖還有15秒。」「麥迪森船長放出了壞血野狗！」「第二舷梯門已被封鎖！」「霧鬚暗道已被封鎖！」等。返回後畫面在中薩納蘭，但副本 HUD 仍在（e25-dsasdir2-353.png）。銳牙夸爾 13 秒倒下，比 15 秒封鎖早，所以第一段沒有 2013。

### 5. batch 4（e25-dsasdir3）：隊友同步與返回後 TerminateDirector

零輸入，1200 s，HP ×0.35，silent TEST AID。

- 隊友同步：`COMPANION gear CNJ/GLA/ARC Lv18 set15`（MEASURED，rules log）；之前是 Lv44 set40。
- 首領存活秒數（從 2012「距…被封鎖還有15秒」到 2014「…封鎖解除了」，MEASURED）：銳牙夸爾 14.6 s、麥迪森 #1 7.5 s（50% 撤退）、麥迪森 #2 18.3 s、鄧恩 18.6 s。隊友同步後輸出幾乎沒變（out 1.47 → 1.27），self-test 估的 11 點／秒不成立：實機隊伍約 90 點／秒。
- 首領技能：只有麥迪森 #2 的 1000（狀態 28，15 s）一次（rules `MOBSKILL status m1036.4035056 action 1000`）；銳牙夸爾的 351 首次 16 s，打不到就倒。因此預設 HP 縮放改為 1（Kawari 值原樣），batch 5（e25-dsasdir4）量測。
- 返回：`DIRECTOR TerminateDirector scheduled 3.0 s` → 換區 → 3 s 後送 ACS 101；用戶端 FinishLoading＋ZoneInitAck＋Ping。讀取畫面約 46 s（dsasdir2 也是約 45 s，兩者相同，原因 OPEN），之後畫面在中薩納蘭，**副本 HUD（任務情報／時間）已消失**（work/original-client-run/logs/e25-dsasdir3-1796793318-68.png，MEASURED；dsasdir2 同位置仍有 HUD）。
- 衛生：非 loopback 連線 0、結束時監聽 0、遊戲程序 0。

### 5b. batch 5（e25-dsasdir4）：Kawari HP ×1

零輸入，1200 s，HP ×1（新預設），隊友 Lv18 同步，silent TEST AID，沒有故意走錯珊瑚。

- 首領存活秒數（2012 → 2014，MEASURED）：銳牙夸爾 30.7 s、麥迪森 #1 19.0 s（50% 撤退）、麥迪森 #2 37.6 s（50% 時 2038 放狗）、鄧恩 47.7 s。
- 首領技能（rules log `MOBSKILL`，MEASURED）：銳牙夸爾 351 詠唱 3.0 s 圓形 r6.2 兩次（狀態 17，15 s；第一次玩家在範圍內 dist 3.9）；鄧恩 556 詠唱 3.5 s 扇形一次（玩家在範圍外 dist 4.2）。前端 `MOBCAST ... action 351 3.00s circle`、`action 556 3.50s cone` 送 ActorCast。麥迪森的 9／722／834 是瞬發（不記 MOBSKILL），1000 這次沒放出。
- 畫面（MEASURED）：work/original-client-run/logs/e25-dsasdir4-1796794659-32.png 銳牙夸爾腳下橘色圓形預兆、目標列「15級 銳牙夸爾」、聊天「豹子窩已被封鎖！」、右上任務情報「打開珊瑚機關：1/1 ✓」「開放暗門：0/1」——導演 var0 對應 InstanceContentTextData 的推論由此量到；work/original-client-run/logs/e25-dsasdir4-1796794659-94.png 鄧恩的扇形預兆、任務情報前四項全打勾、「打倒海虎牙 鄧恩：0/1」。
- 隊友名牌仍顯示「44級」（用戶端名牌沒有同步，OPEN；數值已同步）。
- 自動玩家站著不動，所以「躲開」只在隊友身上發生；玩家躲避要擁有者 P12。

### 6. 偏離與理由

- 副本配置 HP：E25 前段用 ×0.35（implementation_choice）；batch 4 量到實機隊伍約 90 點／秒、首領 7–19 秒倒下，改回 ×1（Kawari 值，INFERRED 為正式服觀測）。
- TerminateDirector 改到返回區域載入後（INFERRED；E24 之前在換區前送）。
- 用戶端拒絕目標時的脫戰重置在副本內不做（E24 在副本內每 40 秒重置銳牙夸爾）。
- 綠色錯珊瑚沒有水母（Kawari lua:62 也缺 layout id，OPEN）。
- TEST AID 改 silent：零輸入批次不再驗證用戶端視窗的回答路徑；那是擁有者 P14／P19。

## E25-D 離線寫手：K1 事件敵人規則、討伐名稱綁定、小缺口（2026-12-09）

標籤：MEASURED-static（程式或資料的靜態量測）、INFERRED（推論）、OPEN（未知）、implementation_choice（沒有來源，自己定的規則）。
- 這一批沒有啟動遊戲、前端或任何監聽，也沒有改 A 的檔案（work/original-client-run 的 Python、src/Reimagined.OriginalFront）。
- 以下全部是工程檢查，沒有一項在用戶端玩過。
- 給前端的請求：work/e25d/for-A.md。點擊檢查：work/e25d/click-items.md。
- 整套重跑：`sh work/e25d/tools/run_e25d.sh`。

### 1. 結果

| | 主線 298：可玩／在清單但被擋／資料完整等前端／卡住 | 職業 Lv1–50 183：同左 |
|---|---|---|
| E25-C | 102／16／58／122 | 39／7／12／125 |
| E25-D | 102／16／64／116 | 39／7／27／110 |

- **新增可玩：0**。playable.json 沒有改（164 個；產生器輸出與安裝檔逐鍵相同）。
  - 新變成資料完整的 21 個任務都需要前端還沒提供的能力，依 R0 不列入。
  - 這 21 個全部都需要 `event-enemies`（另有 cutscene／eobj-interact／quest-battle 的組合）。
- **規則端就緒（rules-ready）**：
  - E25-C 的 18 個事件敵人任務不再等規則（K1）。
  - data-ready 70 → 91（data-ready-e25d.json），其中 39 個需要 event-enemies。
  - **只差 event-enemies** 的有 34 個（主線 21、職業 13）：A 接上 R9 後重跑產生器，這 34 個就會列入。
- 卡點前後（主線／職業；一個任務可有多個卡點）：

| 卡點 | 主線 | 職業 |
|---|---|---|
| BNpcBase 沒有 BNpcName | 14 → 9 | 65 → 26 |
| K1 事件敵人沒有計數器 | 12 → 0 | 17 → 0 |
| 計數器不是 UI8 | 3 → 1 | 2 → 1 |
| NPC 配置 | 3 → 2 | 2 → 1 |
| 沒有出生群組 | 0 → 0 | 1 → 0 |
| order-dp／未對照步驟／K2／步驟沒有類型／任務戰鬥入口 | 不變（92／26／13／3／1） | 不變（92／23／15／0／6） |

- 職業鏈第一個卡點（E25-D）：

| 職業 | 任務 | 狀態 |
|---|---|---|
| CNJ | 65584 | 資料完整，等 cutscene＋event-enemies |
| ROG | 65646 | 資料完整，等 eobj-interact＋event-enemies |
| THM | 65883 | 只剩 seq 2 order-dp（名稱與 NPC 配置已解） |
| GLA | 65792 | BNpcBase 1390 名稱，以及 order-dp |
| LNC | 65583 | BNpcBase 26 名稱，以及未對照步驟 |
| ACN | 65991 | BNpcBase 39 名稱，以及 order-dp |
| ARC／MRD／PGL | 65582／65849／66090 | order-dp |

- 三城開場第一個卡點不變：66130、65575 是 cutscene，65643 是 order-dp。
- 詳表：evidence/quests/coverage-arr-e25d.md、data/original-client/quests/coverage-arr-e25d.json。

### 2. K1 規則（規則端，IC-E25D-K1-1）

src/Reimagined.Runs/ClientQuests.cs、RunService.Quests.cs。

**規則**
- 事件敵人：Quest listener ToDo 255，任務在 TC Level 列（Type 9）生成的敵人。
- 載入：
  - 載入為 `QuestKillDef { EventLevelRow }`：沒有計數器、每個不同的 Level 列一隻。
  - 同一 Level 列重複列出時，只算一次。
  - 沒有計數器也沒有 Level 列的討伐，仍是資料錯誤。
- 完成：
  - 步驟有事件敵人且沒有 ENpc 目標（K1）時，群組全部死亡、而且同步驟的計數討伐都滿，才前進。INFERRED：依 Sapphire 3.3 ManFst401 的 onBNpcKill（依 layout id 設定 UI8 再 setSeq），reference。
  - K2（另有對話目標）只記錄擊殺、不前進，仍是 OPEN。
- 計入方式：
  - **只依 Level 列計入**。同名野外怪由 `Kill(bnpcNameId)` 計算時，不算進事件敵人。
  - 步驟有 ToDo 計數器時，顯示已倒的數量（INFERRED）。
- 存檔：
  - 進度記在 E25-B 的 `Credited`，前進時清空。
  - 舊形狀的存檔位元組不變。

**API**
- `QuestRules.EventEnemyKilled`、`EventEnemyGroup`、`IsK1Step`。
- `RunService.QuestEventEnemyKill(op, questId, levelRow, bnpcNameId)`、`QuestEventEnemies`。
- 前端路由與生成：for-A.md R9。

**能力**
- 沒有把 `event-enemies` 加進 `FrontServedCapabilities`。

### 3. 討伐名稱綁定（工具 work/e25d/tools/kill_evidence.py、apply_kill_bindings.py；規則 IC-E25D-KILL-1）

E25-C 的 220 筆沒有候選＋11 筆多個候選，去重後是 139 個（任務、步驟、BNpcBase、Level 列）。

- 綁定：**79 個**。kill-bindings.json 追加，原 98 列不變；另存 kill-bindings-e25d.json。
  - **T1 本機 19 個**（MEASURED-static 文字比對）：
    - 比對範圍：任務自己的 TC 文字表（exd/quest/<sub>/<nativeId>）中，該步驟的 TODO 列與日誌 SEQ_n（沒有命中才看 SEQ_n+1）。
    - 條件：逐字出現**恰好一個**與此 BNpcBase 有配對證據的 BNpcName。
    - 比對時先遮掉較長的名稱。例：65883 SEQ_03「盤旋兀鷲」對「兀鷲胸肉」。
  - **T3 社群 60 個**（INFERRED）：Garland mob 清單（id＝BNpcBase×10^10＋BNpcName，lane-mobdata 已驗證 501/501）對這個 BNpcBase 只知道一個 BNpcName。
    - 留一驗證：所有已有名稱的討伐（records＋E25-C 綁定）中，有唯一配對的 74 個全部一致，0 個不一致。
    - 排除條件：步驟文字提到另一個怪物名（排除人名、物件名與同物種詞），或寫「擊敗了〈人名〉」。
    - 例：65768 擊敗了形跡可疑的農婦，那是 ENpcResident，沒有同名 BNpcName。此規則同一任務、同一 BNpcBase 的其他步驟一起排除。
- 只當佐證、不單獨決定：
  - Sapphire 註解（英文物種名）：65991 的註解與區域互相矛盾。
  - Garland 區域：只是代表值。
- 不綁定：候選 59 個，沒有候選 1 個（69407）。重要的未綁定：
  - GLA 65792 base 1390：908／1178。
  - LNC 65583 base 26。
  - ACN 65991 base 39。
  - ROG 65768（形跡可疑的…）。
- 名稱檢查：
  - work/e25d/tools/check_e25d_names.py：770 筆、0 問題。
  - work/e25c/tools/check_e25c_names.py：335 筆、0 問題。
  - tools/job_audit/check_enemy_names.py：1902 筆、0 問題（work/e25d/out/check-enemy-names.log）。
- 出生群組：spawn-groups-e25d.json 有 172 群，沒有名稱的位置 230 → 92。

### 4. 小缺口（work/e25d/tools/small_gaps_e25d.py → work/e25d/out/small-gaps.json）

**ROG 65646 哥布林賭徒（3099）**
- 加一個「任務期間的野外群組」：Mappy 觀測 6 點（中拉諾西亞，Lv7，T3）。Sapphire 舊配置在同一位置是 367 哥布林漁師，所以讀成任務期間的名稱（INFERRED）。
- 前端要生成它，所以這個任務標 event-enemies。

**NPC 配置**
- 加 2 個只有 Level 列的 ENpc：1002027 法法弗諾（140）、1006676 雅・修朵拉（137）。
- 前端不讀這種配置，所以標新能力 `event-npc`（R10）。
- 2004932 是 EObj（65768 的回報對象），不是配置缺口。
- 65900 的接任者 1010849 沒有 Level 列，OPEN。

**計數器**（Sapphire 3.3 onBNpcKill，reference，INFERRED；只在門檻與 TC 表 ToDo 數量一致時採用）
- 採用：65797 UI8AL×2、65917 UI8AL×2、66358 UI8BH×1。
- OPEN：65824 表 1 對 Sapphire 2；65843 是連鎖生成。

**沒有類型的主線步驟（66053、66280、66282）**
- 都是 content-result 特殊演員（5020000／5010000：進入砂之家、在印記上情感動作）。
- 沒有規則步驟類型可對應，OPEN，沒有亂定。

**任務戰鬥入口（7 個）**
- 65592、65975、66103 的第二場（QB 55／10／34）：Lua 入口場景落在 order-dp 互動。
- 65612、65662、65886、70127：入口場景不在任何已對照的互動。
- 都要量測；場景檔沒有改（前端正在讀）。

**E25-C 留下的 5 個 order-dp 精修**
- 靜態已經沒有可做的。

### 5. 測試

tests/Reimagined.Quests.Checks 新增 4 項：
- e25d_k1_event_enemy_group_completes_its_step_by_level_row_only
- e25d_k2_event_enemies_with_a_talk_target_never_complete_by_kills_and_mixed_steps_need_both
- e25d_playable_json_shape_event_enemy_loads_once_per_level_row_and_bare_counterless_kill_is_refused
- e25d_rules_ready_event_enemy_quests_load_and_walk_to_report：data-ready-e25d 的定義全部載入，K1 任務以規則走到回報。

其他改動：
- 清單走查加上事件敵人。
- 任務數 164 不變。work/original-client-run/test_event_flow.py:863 已經是 164，不用改。

### 5b. 套件結果（engineering checks，不是實機）

以 `sh work/e14/run-suites.sh work/e25d/suites… dotnet` 跑兩次（MEASURED-static）。

- 第 1 次（work/e25d/suites）：
  - Quests 41/42，失敗在 K1 走查停在 66728 seq 2（area-only 步驟）。檢查已放寬，只在 K1 步驟或沒有回報時才失敗。
  - Server exit 0。
  - Runs exit 1，原因是已知不穩定的 deferred_writer_survives_process_kills_mid_write_and_replays_operations_once。
- 第 2 次（work/e25d/suites2）：
  - Quests 42/42 通過。
  - Combat、JobEngine、JobQuests、Domain、golden、rotation、roles、starters、Items、Travel、Duty、Store 都是 exit 0。
  - Runs exit 1，同一項不穩定測試（E25-B 也遇過）。
  - Server exit 1：只有 field_world_http_failure，`/api/state` 回 401（A valid bearer token is required）。地點是 tests/Reimagined.Server.Checks/Program.cs:146，在 40 秒野外走路迴圈中。
  - 第 2 次通過 105 項，第 1 次是 112/112。所以失敗之後約有 6 項沒有執行。
  - Server.Checks 固定使用連接埠 17449（FFXIV_SERVER_TEST_PORT 沒有設定，Program.cs:27）。推測原因是另一個同時執行的 Server.Checks 也用 17449，請求打到別的伺服器行程，token 因此失效（INFERRED，沒有直接證據）。
  - 支持的證據：第 1 次用相同的產品程式碼，Server 全數通過。
- E25-D 也重新跑了兩個名稱檢查，都是 0 問題：
  - work/e25c/tools/check_e25c_names.py：335 個名稱（work/e25d/out/check-e25c-names.log）。
  - check_e25d_names.py：770 個名稱。
- 已知弱點：K1 規則走查允許「最多 1 個其他停點」，只按數量算。如果停下的是別的任務，也會通過，沒有限定 66728 seq 2。


### 6. 剩下的缺口（依重要性）

1. 前端能力：event-enemies（R9，可解開 34 個只差這一項的任務）、cutscene、eobj-interact、instance-duty、quest-battle、event-npc。
2. order-dp 場景量測：主線 92、職業 92；THM／ARC／MRD／PGL 首卡都卡在這裡。
3. 剩下的名稱：候選 59 個。最快的方法是在實機看名牌（click-items D-8）。
4. K2 的 28 個任務：擊殺是否必要，OPEN。
5. 沒有類型的 3 個步驟、2 個計數器、7 個任務戰鬥入口、65900 的接任者。
6. 規則端缺口（不是 K1）：66728 seq 2 enter-area 只有 Level 列區域（4502966，Type 51，半徑 202），沒有 EObj id。`QuestRules.Interact` 需要 EObj id，所以規則走查停在這一步。和已列任務 67636 的 investigate 是同一類問題。
   - 需要的是「到達區域」的規則與前端 R2。
   - 66728 在 data-ready 裡，A 接上 event-enemies 後它仍會停在這一步。

## E26 套用 Codex 接手修補（01–03）與審查修正（2026-12-12）

工程檢查，未開遊戲。來源：work/codex/takeover/patches 01-offline-01、02-cutscene、03-event-enemy（04 未套）。審查結果在 work/e26/review/result.json（8 個唯讀審查員＋3 個驗證）。

- 能力清單兩邊一致：cutscene、guild-join、hand-over、scene-zone-move（tools/claude/check_capabilities.py）。playable.json 164 → 187。event-enemies 能力未開，03 的新路徑在能力關閉時不作用。
- 審查後的修正（E26 review fix）：
  1. event_flow.py：過場的 EventReturn 計時只算 isCutscene 場景；150 秒只記 watchdog，不送 EventFinish；硬上限 `OF_QUEST_CUTSCENE_TIMEOUT_S`（預設 1800，0＝停用）。implementation_choice，旗標與時長仍 OPEN。
  2. bridge_front.py close()：斷線時若仍在 scene hold 就送 `scene off`。
  3. event_flow.py `_available`：沒有 SceneRun（OF_SCENES_NEW≠1）時不發放帶 cutscene 的任務。
  4. FieldWorld.QuestSpawns.cs：事件敵人沿用本路線的 monsterHpV3 與 OriginalFrontStrikeV2。
- 測試（work/e26/s1）：.NET 16 組全過（Quests 47/47）；前端 37 支中 test_store_host、test_store_overlay 失敗，與套用前基準（work/e26/base）相同；test_event_hooks 於移除一項修正後 23/23。
- 已知未解：
  - 181／182／183 開場區未服務，66130／65575／65643 實機走不到（OPEN，下一項）。
  - 新增 23 個任務中 21 個含室內房間（212、351、198、205、395）步驟，沒有進入路徑。
  - 69412 的交付是 hand-over 卻只標 cutscene；69420 兩個目標無位置；66711 seq 1 五個對話目標 qty 0。
  - 規則端 InScene 在 hello／select 不清除（前端 close 已補，C# 端待補）。
  - event-enemies 開啟前：K1 無法放置時無訊息、credit 失敗後怪物殘留、換職業與 setlevel 兩條重建路徑不刷新任務怪。

## E26-opening 開場區 181／182／183 服務（預設關閉的開關 OF_OPENING=1）（2026-12-12）

工程檢查，未開遊戲、未啟動前端或規則端。設計來源：work/e26/review/result.json 的 territory 調查（方案 a）。擁有者的實機步驟、預期與還原方式在 work/e26/opening-live-steps.md。

### 做了什麼

開關：環境變數 `OF_OPENING=1`，規則端（Bridge 建構時讀一次）與前端（chara_lobby.opening_on）讀同一個變數，預設關。關閉時 TerritoryCatalog.Load、select 訊息、TravelHost、接任務流程都走原本路徑。

1. **資料**：新增 data/original-client/opening/territories.json（產生器 tools/original-client/opening/build_opening_territories.py，只讀專案內檔案）。每個城市記錄開場區 TerritoryType、同一 bg 的主城 TerritoryType、新角色出生點與來源。開場區的認定用明確資料而不是程式裡的 6：產生器從 served-index.json 的 siblingUses 取 TerritoryIntendedUse 6 的那一列，並與 Opening 表定義（data/story/opening/*.json）及 charamake-tc.json 交叉核對。MEASURED-static：182→130（w1t1）、183→132（f1t1）、181→128（s1t1）。
2. **地圖註冊**：TerritoryCatalog.RegisterOpening（src/Reimagined.Server/Territories.cs）把開場區加成獨立地圖，Kind 為 "opening"，共用主城的碰撞與 PopRange，Exits 為空。只由 OF_OPENING=1 的 OriginalFront Bridge 呼叫，Load 本身不註冊，所以其他主機與預設路徑的地圖清單不變。Maps／Kind 的使用者已逐一核對：TownPresence 只取 Kind "town"；FieldWorld 與 TerritoryTravel 只走 Exits；StoryQuestHost.Battles 依 BgName 取第一張，主城先註冊所以不變；NpcInteraction、RouteReach、StoryQuestHost 屬另一個主機，不會遇到這張地圖。
3. **不能離開**（規則 opening-no-exit-v1，implementation_choice）：TravelHost 多一個 isOpening 委派，只在開關開啟時傳入。所在區域是開場區時，zone-line、teleport-query（含舊 teleport 訊息）、teleport-commit、return、aethernet 一律回 `accepted:false, reason:"opening-territory", code:4`，並送一行 `travel: <op> refused in the opening territory <id>: ...`。原因：zone-lines.json 每個主城出口的 territoryCandidates 都含開場區，不擋的話角色會走到 141／131／140 等處而回不來（Travel.Checks 以資料重現了這個陷阱）。
4. **新角色出生在開場區**：前端只在開關開啟、且該大廳記錄還沒有對應 career 時，在 select 訊息多帶 `openingTerritory`（其他欄位與順序不變）。規則端只在「這次 select 才建立 career」、該區已註冊、且屬於該 career 的起始城市時，把存檔位置設為開場區出生點，之後照既有的「存檔位置優先」規則進場，所以重登回同一點。既有 career（包括從未存過位置的）不變。
   - 出生點（INFERRED，採用為 implementation_choice）：Opening 表定義 `POS_SEQ_1_CLOSED_RETURN_1` 的 Level 列，即開場腳本在接第一個任務前把角色拉回的位置。烏爾達哈 Level 4101691 (40.211, 4.0, -151.389)、格里達尼亞 Level 2351921 (124.678, -12.832, 144.758)、利姆薩 Level 4101797 (-46.982, 20.0, -0.063)。面向發任務 NPC（ENPC_QUEST_OFFER）為 implementation_choice。原版首次登入位置不在資料裡（docs/opening-flow.md）。
   - 調查報告列的 PopRange 候選（w1t1 4101669、s1t1 4101800，層 EVT_OP_ONLY_BOX）記在資料檔 alternates，未採用：三城只有兩城有，且利姆薩那一點比「永遠封閉」範圍的拉回點更靠外。這是與調查建議不同之處。
5. **開場區→主城**（規則 opening-exit-on-accept-v1，implementation_choice）：OpeningRules.ExitCity 從任務資料判斷（QuestDef 新增 IssuerTerritory／ReceiverTerritory，讀 playable.json 的 issuer.territoryId／receiver.territoryId）。在開場區接受一個「發任務者在該開場區、交任務者在同 bg 主城」的任務時，先送出 quest-result，再用既有的 ArriveTravel 換到主城同一座標（INFERRED：兩區是同一套場景，且這些任務的發／交 NPC 兩個 Level 列在同一點）。程式裡沒有任務編號。
   - 靜態驗證：playable.json 187 個任務中恰好 7 個觸發：66104／66105／66106（烏爾達哈，莫莫蒂 1003988@182→1001353@130）、65621／65659／65660（格里達尼亞，繆恩 1001140@183→1000100@132）、65644（利姆薩，巴德龍 1002697@181→1000972@128）。對 definitions-e25d.json 全部 518 個定義則是 8 個，多出的 65645（利姆薩巴術士變體）不在 playable.json。全部是「冒險者入門」的起始職業變體；第一個任務（發／交都在開場區）不觸發。
   - 登入修復：若存檔位置還在開場區、但任務日誌已持有（進行中或已完成）上述任務，select 時直接放到主城同一點（換區當下被拒或中斷時不會卡住）。
6. **還原分支**（implementation_choice，唯一在開關關閉時新增的行為）：存檔位置在開場區的 career 只可能來自開過開關的場次。開關關閉時該區不服務，原本會落到主機的 `--territory`（Play-Original 預設 140）；現在改為**只在這一場**進同 bg 的主城同一座標與面向，**不改存檔位置**（仍是 181／182／183），記錄 `OPENING rollback (session only, save kept in <區>)`。其他 career 不會走到這個分支。
   - 審查修正（work/e26/s3）：原本這個分支會把存檔位置改成主城。第一個任務的交任務 NPC 與「冒險者入門」的發任務 NPC（莫莫蒂 1003988、繆恩 1001140）只在 npcs/182.json、183.json，npcs/130.json、132.json 沒有（MEASURED-static），而 OpeningSelect 只安置當次新建的 career，所以存成主城後已接的第一個任務無法交、後續主線也接不到，重新開啟開關也救不回來。改為不存檔後，下次 `OF_OPENING=1` 登入照「存檔位置優先」回到開場區原點。
   - 仍存在的限制（未改，記錄）：在關閉開關的那一場裡若實際移動（走換區線、傳送、返回、副本進出），既有的 ArriveTravel／FieldWorld.Leave／TravelFares 會照常存下目的地，存檔位置就離開開場區，之後開關再開也不會回去（OPEN：是否要在這種場次擋下離開主城，或提供正式的放回方式，未決定）。
   - 存檔區（182）與當場所在區（130）不同的狀態，其他讀取 TownLocation 的地方已逐一核對（MEASURED-static）：EnterTerritory 不同區時用第一個 PopRange（本分支之後覆寫為存檔點）；RunService.Travel 的費用與所在區以主機傳入的 territory 為先（E14 merge）；TravelSync／travel-result 回報的 territory 欄位是存檔區，前端只在 `zone` 訊息與 InitZone 用 territory；TravelMove 只改座標不改區；DutyWho 的所在區取主機的 territory。角色在野外時存檔區本來就與所在區不同，屬既有的正常狀態。

### 前端需要的 181／182／183 資料（第 5 項的核對）

MEASURED-static，全部已存在，沒有新增或修改：data/original-client/npcs/181.json、182.json、183.json（mode opening，三個第一任務的發／交 NPC 名稱與任務定義逐字相同）；travel/territories.json 有三列（intendedUse 6，map 與主城相同）；zone_c.TERRITORY_MAP 有三區；weather/weather-rates.json 有三區的 WeatherRate（與主城不是同一個 rate：同一時間 182 為晴朗、130 為碧空）。

### 檢查

- tests/Reimagined.Server.Checks/TerritoryChecks.cs `territory_opening_maps_exist_only_after_register_opening`：Load 不含開場區；RegisterOpening 後 Kind、bg、碰撞共用、無出口、主城仍是該 bg 的第一張地圖；三個出生點在碰撞上可站立且離發任務 NPC 15 公尺內；錯誤的註冊被拒。
- tests/Reimagined.Travel.Checks `opening_territory_zone_lines_are_a_trap_without_the_refusal_and_refused_with_it`。
- tests/Reimagined.Quests.Checks `opening_exit_rule_fires_only_for_the_second_main_quests`。
- OriginalFront 自我測試新增 E26-opening 一組（開關關：新角色仍在 130、182 不服務；開關開：新角色在 182 出生點、重登回原處、既有角色不變、別城的開場區被拒、七種離開方式全被拒、66130 在 182 內接受並完成、接受 66106 後先 quest-result 再恰好一個 zone 到 130 同座標、之後任務仍在 seq 1；再關：存在 182 的角色進 130 同座標同面向、連續兩次登入相同；再開：同一角色回到 182；在 182 接第一個任務→關開關登入一次（進 130）→再開，回到 182 並在交任務 NPC 完成任務）。
- work/original-client-run/test_opening.py（33 項，無 socket）：資料檔與產生器一致、開關關閉時 zone_chara 與 select 訊息逐位元組相同、前端資料齊備、今天前端在開場區會發哪些任務，以及 66130（182）與 65575（183）在前端事件流程的靜態走查（對發任務者接受、對交任務者完成，各一個 EventStart 與一個 EventFinish）。
- tests/Reimagined.Quests.Checks 的專案檔多編入 src/Reimagined.OriginalFront/OpeningData.cs（只依賴 Runs），用來直接檢查載入與規則。

結果（work/e26/s2，`sh work/e14/run-suites.sh work/e26/s2 dotnet|python`）：

- .NET：16 項全部 exit 0（logs/summary-dotnet.txt）。Server 67 項通過、Quests 48/48、Travel 31/31、自我測試 91/91（原 72）。第一次執行 Quests.Checks 建置失敗（檢查用到 OpeningData／OpeningRules，但專案檔未編入該檔；logs/summary-dotnet-run1.txt），補上專案檔後整組重跑通過。
- 前端：40 項中 38 項 exit 0（logs/summary-python.txt），失敗的只有 test_store_host.py 與 test_store_overlay.py，與基準相同。test_opening.py 33/33。
- 審查修正後重跑（work/e26/s3）：結果見本節末「s3 重跑」。
- 以上都是工程檢查。沒有任何一項在客戶端執行過。

### OPEN 與已知缺口

- **OPEN（最重要）**：第二個主線「冒險者入門」帶 `attune` 能力，前端未提供（event_flow.SUPPORTED_CAPABILITIES），所以不會發放，第 5 點的換區這一輪從客戶端觸發不到；新角色做完第一個任務後留在開場區；還原分支只是讓它在開關關閉的場次暫時站在主城，不會把它搬出開場區。開 `attune` 會改變 Reachable 與技能鎖，屬下一批。
- OPEN：利姆薩 65643 不在 playable.json（中段場景只有 order-dp），181 這一輪只能驗進場與 NPC。65645 也未列入。
- OPEN／MEASURE-LIVE：客戶端是否接受以 181／182／183 的 InitZone 進場、開場層與主城層的顯示、被拒的 527 之後客戶端的表現、出生點是否合適、換區是否在接任務的 EventFinish 之後才到（規則端順序已檢查，前端依訊息順序處理為 INFERRED）。
- OPEN：開場腳本（type 15 handler、三段 NCUT、封閉範圍、操作教學）未接；接任務場景 50（FadeOut）未串在換區之前。
- 既有行為（未改，記錄）：65575 的接受場景含淡出，前端走舊的場景清單路徑；場景 2 回傳 [1] 時會再要求一次 accept，規則端以 already-active 拒絕後事件結束，任務維持已接（test_opening.py 靜態走查；客戶端實際回傳值 INFERRED）。
- OPEN：183 的 EObj 2001659／2001660（65575 scene 4、9）不在已烘焙的 f1t1 標記內。
- 未處理（範圍外）：開場區內的副本登記（OF_DUTY=1）與測試輔助 `travel to` 不經過 TravelHost 的拒絕；`travel to <主城> x y z` 可作為標示過的測試輔助把卡住的角色移走。
- charamake-tc.json 的 towns[*].openingTerritory.served 仍為 false（該檔由安裝目錄的表重新產生，本次不重跑）。

### s3 重跑（審查修正：還原分支不寫存檔）

`sh work/e14/run-suites.sh work/e26/s3 dotnet|python`，工程檢查，未開遊戲。

- .NET 第二次執行：16 項全部 exit 0（work/e26/s3/logs/summary-dotnet.txt）。Server 67 項通過、0 失敗（另有既有的 1 項 SKIP：長程劇情走查）；自我測試 95/95（原 91，新增 4 項：關開關連續第二次登入位置相同、再開開關回到 182、已接第一個任務時關開關登入進 130、之後回 182 在交任務 NPC 完成 66130）。
- .NET 第一次執行：Server.Checks 有 1 項失敗 `story_quest_layer_enemies_spawn_on_their_step_and_their_kills_count`（`Killed 2 quest 銀礦爬蟲, counted 3`；記錄留在 logs/run-Server-run1.log），其餘 66 項通過，自我測試同樣 95/95（logs/run-selftest-run1.log）。該次的 summary 檔被之後的 python 執行覆寫（run-suites.sh 兩種模式共用 summary.txt），各項結果是從 run-*.log 讀回的。未改任何程式碼直接重跑即通過。Server.Checks 不參考 OriginalFront，且自 s2 起 src／tests／data／tools 只有 OriginalFront/Program.cs 有變動（MEASURED-static：檔案時間）。這一項在 work/e26/s1、s2 是 PASS，work 下其他現存的 run-Server.log 也都沒有這項失敗，屬間歇性失敗，原因 OPEN（規則端計了 3 次擊殺，檢查只觀察到 2 隻處於 Dead）。
- 前端：40 項中 38 項 exit 0（logs/summary-python.txt），失敗的只有 test_store_host.py 與 test_store_overlay.py，與基準相同。test_opening.py 33/33。

## E26-intro

**E26-fix 更正**：商人交道具場景收到 yield 時不再永遠等待（計時結束事件，或在測試輔助開著時當作已交出）。見文末「E26-fix」。

範圍：七個「冒險者入門」（66104／66105／66106 烏爾達哈、65621／65659／65660 格里達尼亞、65644 利姆薩）在開關 `OF_QUEST_INTRO=1`（預設關）之後可以由客戶端接取、分別完成三個目標、報告。**全部只有工程檢查，沒有在客戶端執行過**；代理人沒有啟動遊戲、規則端或前端服務。實機步驟：work/e26/live/intro.md。規格與評審：work/e26/specs/adventurer-intro.md、work/e26/specs/trial-caps.md（評審的更正優先於規格）。

### 做了什麼

- **資料**：data/original-client/quests/intro-tour.json（由 work/e26/tools/build_intro_tour.py 從 data/story/scenes/<id>.json、playable.json、npcs/*.json 產生；`--check` 比對）。每個任務記錄：乙太之光（Aetheryte id、配置 instance、區域、ToDo 計數器）、行會 NPC、商人 NPC、任務道具與其計數器、各場景編號。MEASURED-static：計數器因城市而異——烏爾達哈 乙太之光 UI8BL／行會 UI8AL／商人 UI8BH；格里達尼亞 UI8AL／UI8BH／UI8BL；利姆薩 UI8BL／UI8AL／UI8BH；任務道具數量計數器都是 UI8CH。場景：烏 接受 0→50、乙太之光 [1,2]、行會 [3]、交道具 4→[5]、報告 8；格 0→50、[51,1]、[2]、3→[100]（取消 [99]）、報告 5；利 0→1、[2,3]、[6]、4→[5]、報告 7。
- **規則端**（新檔 src/Reimagined.Runs/IntroTour.cs、RunService.IntroTour.cs）：
  - `QuestIntroAccept`：一次有收據的變更（kind `quest-intro-accept`），檢查與一般 accept 相同，接受時同時把道具計數器設為 1；回覆的 op 仍是 `accept`，所以 Program.cs 的 `OpeningExitOnAccept` 照原樣在回覆之後送出開場區→主城換區（只有一個 quest-result）。
  - `QuestIntroTodo(kind=aetheryte|guild|merchant)`：各自只設自己的計數器；乙太之光必須是該任務的那一座而且已共鳴（`attune-first`／`wrong-aetheryte`），NPC 必須是表裡的那一位（`wrong-npc`），重複（`already-credited`）；道具計數器＝商人完成前 1、完成後 0；三個都完成才把 seq 設成 255 並清空計數器。
  - 舊的 `talk` 規則對這七個任務是「任何一座乙太之光共鳴過＋任一目標 NPC 就直接到 255」；表掛上之後 `talk` 對這七個任務回 `intro-uses-todo-op`。
  - 開關在 Bridge 建構時讀進 instance 欄位 `introOn`（與 `openingOn` 相同做法），開啟才載入資料並 `AttachIntroTour`。QuestHost 不讀環境變數，只問 `runs.IntroHandles(q)`。自我測試進入時清掉這個變數、結束時還原，所以不受 shell 影響。
- **前端**（新檔 work/original-client-run/intro_tour.py）：`install` 在開關開啟時把這七個任務的 `attune` 能力與 seq 1 的 `scenesBlocked` 只在記憶體中拿掉（`SUPPORTED_CAPABILITIES`、`FrontServedCapabilities`、playable.json 都沒改；tools/claude/check_capabilities.py 仍為 4 項一致）。資料檔在第一次需要時才讀；讀不到就不放行。流程：
  - 接任務：scene 0 → 回傳 1 → 接任務場景 → 場景回傳後才送 `accept`（INFERRED：場景順序來自腳本定義，旗標 0）。
  - 乙太之光：任務 handler 進來時 `aetheryte-op attune` → 說明場景 → `intro-todo`；若客戶端送的是乙太之光自己的 0x5000x，改為共鳴＋`intro-todo`（略過說明場景）再開一般選單。已共鳴過也照樣計入。
  - 行會：場景 → `intro-todo`。商人：交道具場景，回傳第一個值 1（去掉任務回傳的兩個尾值之後）＝已交出 → 後續場景 → `intro-todo`；否則播取消場景（只有格里達尼亞有）並結束，狀態不變。
  - `on_rules` 是獨立分支（`mode == 'intro'` 時不進原本的 quest-result 分支）；`on_yield` 只記錄一行、不回應、session 繼續等（M2 未量）。
  - 報告（seq 255）完全走原本的流程，本模組不介入。
- **啟動行**（trial-caps.md 評審後唯一保留的項目）：兩邊各在程序啟動時印一行 `QUEST switches: OF_QUEST_INTRO=… OF_OPENING=… OF_SCENES_NEW=… OF_QUEST_ALLOW_HANDOVER=… OF_QUEST_CUTSCENE_FLAGS=… OF_QUEST_TEST_AID=… OF_QUEST_LOCK_INTERIM=… OF_QUEST_EXP_V0=… OF_NO_QUESTS=… OF_EVENTS=…`（未設為 `-`）。規則端在 Program.Main（自我測試不印），前端在 zone_c.py 的 START 行之後。這是開關關閉時唯一多出來的輸出。trial-caps.md 的通用「試驗能力」機制沒有做（評審認為是空殼）。
- **備用開關**（都只讀前端、預設關、只在 `OF_QUEST_INTRO=1` 時有作用）：`OF_QUEST_INTRO_FADE_FLAGS=<整數>` 只改「最後一個淡入淡出是淡出」的場景的 EventPlay flags（INFERRED，數值未量）；`OF_QUEST_INTRO_TRADE_AID=1` 是標明的測試輔助，把沒有交出的交道具回傳也當作已交出（任務道具能否由客戶端放入交易視窗是 OPEN，這個開關只為了讓實機場次不卡在商人，不算驗收；不在原始要求內）。兩者的值會印在每次進區的 `intro: OF_QUEST_INTRO=1 serves …` 記錄行。

### 既有檔案的改動（都是受開關保護的掛點）

| 檔案 | 改動 |
| --- | --- |
| work/original-client-run/event_flow.py | +17／-1 行：import（失敗則 `intro = None`）、`EventFlow.__init__` 末尾 `install`、`_route_Quest`／`_route_Aetheryte`／`_on_return`／`on_rules`／`on_yield` 各一個 `intro is not None and …` 判斷；`on_rules` 原本的 `if t == 'quest-result'` 變成 `elif`。`SUPPORTED_CAPABILITIES` 區段沒有動 |
| work/original-client-run/zone_c.py | +4 行：啟動行 |
| src/Reimagined.OriginalFront/QuestHost.cs | +4 行：`accept`／`intro-todo`／`talk` 三個 `when runs.IntroHandles(q)` 分支（放在原分支之前） |
| src/Reimagined.OriginalFront/Program.cs | +16 行：Main 的啟動行、`introOn` 欄位、`Bridge.Load` 掛表、自我測試清除／還原環境變數並呼叫 IntroSelfTest |
| work/e14/run-suites.sh | 開頭 `unset OF_QUEST_INTRO OF_QUEST_INTRO_FADE_FLAGS OF_QUEST_INTRO_TRADE_AID`；專案清單加 IntroTour；加一行執行 |

沒有改：ClientQuests.cs、tests/Reimagined.Quests.Checks/Program.cs、test_event_flow.py、test_scene_flow.py、scene_flow.py、work/codex。

### 檢查

工程檢查（work/e26/w-intro，`sh work/e14/run-suites.sh work/e26/w-intro all`）：

| 檢查 | 結果 |
| --- | --- |
| work/original-client-run/test_intro_tour.py（新） | 62/62 |
| tests/Reimagined.IntroTour.Checks（新，已登記在 run-suites.sh） | 14/14 |
| OriginalFront 自我測試（新增 8 項，IntroSelfTest.cs：Bridge 層的接任務＋開場區換區只有一個 quest-result 與一次換區、三個目標、報告、下一站被等級擋住） | 103/103（原 95） |
| tools/claude/check_capabilities.py | 4 項一致，未變 |
| work/e26/tools/build_intro_tour.py --check | up to date |
| .NET 全部 | 17 項全部 exit 0（Combat、Runs、JobEngine、JobQuests、Domain、Server、golden、rotation、roles、starters、Items、Quests、Travel、Duty、Store、IntroTour、selftest） |
| 前端全部 | 41 項中 39 項 exit 0；失敗的只有 test_store_host.py（1 項）與 test_store_overlay.py（2 項），失敗的檢查名稱與 work/e26/s4 相同（視窗跟隨／Edge 標題列），與基準相同（這次 test_store_overlay.py 的記錄另有一段 ConnectionResetError 追蹤，s1 也出現過、s2–s4 沒有，屬間歇性，失敗的檢查項目不變）。test_opening.py 33/33、test_event_flow.py 67/67 |

沒有執行 tools/job_audit/check_enemy_names.py：沒有改動怪物生成來源。

關閉等同的證明：
- 前端：開關未設時，對三個城市各一個任務重播「未發放的接任務、seq 1 的行會／商人／乙太之光（兩種 handler）、yield、報告」加上一個非入門任務的接取與報告，比較「模組存在」與「`event_flow.intro = None`」兩種情況的封包（逐位元組）、規則訊息、記錄與結束事件：OF_SCENES_NEW=1 模式 133 項、預設模式 121 項，完全相同。另有子程序檢查：只設 `OF_QUEST_INTRO=1` 並 import，不會讀資料檔、能力字面值不變。
- 規則端：沒掛表的 RunService 與「掛了又卸下」的 RunService，經 QuestHost 對 accept／talk／hand-over／intro-todo 的 JSON 回覆逐字相同（`intro-todo` → `unknown-op`，accept 的 vars 全 0）。自我測試在 shell 匯出 `OF_QUEST_INTRO=1` 的情況下仍全數通過。
- 整套測試是在呼叫端 shell 匯出 `OF_QUEST_INTRO=1` 的情況下執行的（run-suites.sh 自己 unset）。

### 接下來的站（靜態檢查＋規則端量測）

| 站 | 任務 | 等級 | 前置 | 能力 | 入門任務之後被什麼擋住 |
| --- | --- | --- | --- | --- | --- |
| 烏 3 | 66131 前往烏爾達哈調車庫 | 4 | 66104／66105／66106 任一 | 無 | **等級**：66130＋入門任務之後是等級 3、金幣 210（規則端實測，自我測試與 IntroTour 檢查；accept 回 `level`）。升到 4 即可接；發任務的是 130 的莫莫蒂（standing） |
| 格 3 | 65564 前往烤餅練兵所 | 4 | 65621／65659／65660 任一 | 無 | 等級（同上，LNC 實測等級 3）。另外發任務的 132 繆恩 1000100 是任務圖層 NPC（quest-gated）：預設不由伺服器生成，客戶端是否自己顯示是 OPEN |
| 利 3 | 65998 前往盛夏農莊 | 4 | 65644／65645 任一 | 無 | **上游**：65644 需要 65643，而 65643 不在 playable.json；65645 也未列入。等級同樣要 4 |
| 烏 4 | 66207 | — | — | — | 不在 playable.json |
| 格 4 | 65737 傭兵之道 | 4 | 65564 | 無 | 任務腳本裡有 `checkEquippedItemLevel`（裝備品級檢查，在客戶端場景內判斷；門檻與部位未解讀，INFERRED 為五個防具部位品級 5）。規則端不檢查。旁邊的商店 262227（@148「購買戰鬥防具」）有五個部位的全職業品級 5 防具，最便宜一套 588 金幣；到這一站的任務獎勵累計 210＋127＝337 金幣（MEASURED-static：playable.json rewards），不夠買整套，要靠打怪掉落的金幣或裝備。起始裝備是否已達門檻：OPEN |
| 利 4 | 65999 猛者的風度 | 4 | 65998 | 無 | 同上（商店 262292 @134，588 金幣；65998 的金幣獎勵是 0，累計 210） |

### 已知缺口

- 交道具（NpcTrade）回傳的載體與形狀未量（M2）：若走 yield，前端只記錄、視窗不會被回應。
- 任務道具：只設了計數器 UI8CH，沒有送任何道具容器封包；客戶端是否顯示道具、能否放入交易視窗是 OPEN。
- 本模組播的長場景走舊的場景清單路徑：flags 0、沒有世界暫停與過場旗標；「最後是淡出」的場景結束後畫面是否恢復是 OPEN（M3）。報告場景同樣以淡出結束，走原本流程，旗標重試不涵蓋。
- 沒有共鳴的詠唱條與 EventNotice；乙太之光走 0x5000x 時略過說明場景。
- 接任務場景會在規則端確認前播出任務接受的演出；若規則端之後拒絕，畫面與狀態會不一致（已先用 `_available` 擋掉等級／前置／職業）。
- 開關關閉時，停在 seq 1 的角色無法推進（前端回 `nothing to do`），再開即可；規則端的舊 `talk` 規則在關閉時仍是原樣。
- 65645（巴術士變體）與 65643 未列入，利姆薩這條線在遊戲中到不了；65644 的檢查用測試用的前置授予。
- seq 1 在開場區再找發任務者時腳本有一段場景，未提供（直接結束）。
- 格里達尼亞的報告 NPC 是任務圖層（見上表）。

## E26-testplay

**E26-fix 更正**：65643 升降梯的移動改由規則端執行並存檔（前端送指令 `trial move 65643`）。見文末「E26-fix」。

範圍：(A) 受控的「場景試播」測試輔助，開關 `OF_SCENE_PROBE=1`（預設關，只讀前端）；(B) 利姆薩第一個任務 65643「歡迎來到海洋之都」只在開關 `OF_QUEST_TRIAL=65643`（預設關，前端與規則端都要）之下以**試驗**身分發出，中段場景順序標為 INFERRED。**全部只有工程檢查，沒有在客戶端執行過**；代理人沒有啟動遊戲、規則端或前端服務。實機步驟：work/e26/live/testplay.md。規格與評審：work/e26/specs/limsa-65643-testplay.md（評審的更正優先於規格）。

### 做了什麼

**(A) 場景試播（新檔 work/original-client-run/scene_probe.py）**

- 指令 `scenetest`，由 /say 或控制檔輸入：
  - `scenetest play <handler｜任務編號> <scene[,scene…]> [flags=…] [target=<ENpcBase｜0x物件 id｜player>] [type=<事件類型>] [hold]`：EventStart＋第一個 EventPlay；客戶端每個回傳播下一個；最後一個 EventFinish。有事件開啟時拒絕。ENpcBase 會換成客戶端自己的配置 instance（instanceId｜1<<32，E19 MEASURED）；本區沒有配置的 base 直接拒絕，不猜。`hold` 在試播期間暫停規則端世界（`scene on/off`），試播結束後的下一個客戶端封包或 `scenetest finish` 釋放。
  - `scenetest journal <任務> <seq> [slot]`／`journal clear [slot]`：只送 UpdateQuest 718（預設第 29 格），規則端不知道；任務真的在進行中、或該格被規則端的任務佔用時拒絕。
  - `scenetest goto <x> <y> <z> [rot]`：ActorSetPos（與 `travel setpos` 同一個封包）。`scenetest finish [all]`、`scenetest status`。
- 試播的 session 種類是 TESTAID，**不會送任何規則端操作**：試播報酬或接受場景不改變任務狀態。
- 記錄：開關開啟時，客戶端**每一個**事件開始（Talk 與範圍／進區等）、場景回傳、yield 都記一行 `SCENEPROBE …`，含去掉任務尾值之前的原始參數、狀態位元、距離 EventPlay 的秒數；事件開始會標出目標是哪個 NPC 或事件物件（含無名的 EVT_OP_ONLY_BOX 物件）。只記錄，不吃掉也不改封包；整段包在 try/except 裡。規格裡的 scene-probe.jsonl 沒有做（前端沒有公開記錄資料夾），只寫前端記錄。
- 「關閉時不可能觸發」的精確範圍：`scenetest` 這個字只有本模組認得；bridge_front.py 的三個入口（聊天、控制檔、封包記錄）都先判斷 `spr is not None and spr.on()`，模組的 `command()`／`tap()` 再判斷一次；開關每次呼叫都讀環境變數。關閉時聊天行被丟掉（與任何不認得的聊天相同）、控制檔的行照舊當成不認得的指令轉給規則端。**既有的 `travel evscene／evtalk／evopen／evreturn／evfinish` 是另一條早就存在、只走控制檔、沒有開發開關的路徑，本次沒有改動**（評審指出的但書）。

**(B) 65643 試驗**

- 資料（產生器 work/e26/tools/build_quest_trial.py，`--check` 比對；只讀專案內檔案，只寫 `data/original-client/quests/trial/`）：
  - `trial/65643.json`：definitions-e25d.json 的 65643 物件（以 questId 查），去掉 `gates`、補上 `needsTestGrant`／`order`／`prerequisitesInList`，鍵集合與 playable.json 的 66130 相同，另加 `trial` 區塊（開關名、`order: INFERRED`、來源、未驗證項目、after-step）。seq 1 只留古雷海法爾 scene 5（confidence `reference`）；seq 255 巴德龍 scene 11→12（`reference`），古雷海法爾 scene 13 維持不完成步驟。`capabilities: ["cutscene"]`。
  - `trial/scenes/65643.json`：scenes/65643.json 的副本，場景記錄不變；兩個事件物件的互動移到 `unverifiedEobj`；scene 5 加上 `trialRequireYes`。
  - **playable.json、scenes/65643.json、build_scenes.py 的 OVERRIDES 都沒有改**（三個既有檢查斷言 65643 不在產生的資料裡，照樣通過）。
- 前端（新檔 work/original-client-run/quest_trial.py）：
  - `apply`：在 `_events_build` 載入計畫之後，把試驗任務加進記憶體裡的計畫；沒有 `OF_SCENES_NEW=1` 時拒絕並記一行。`QuestPlans.load` 與 `SceneDocs` 本身不讀試驗資料夾。
  - `scene_docs`：試驗編號讀 `trial/scenes/<id>.json`，其他任務照舊。
  - `before_client`（防護，評審指出的風險）：scene 5 是「乘坐／不乘坐」。SceneRun 對 talk 場景的**空回傳**會推進步驟；防護在流程處理回傳之前，把這次 run 的互動換成一份 `completesStep=False` 的副本（快取的場景圖不動），並記 `TRIAL guard …`。有檢查證明：拿掉防護時同一個空回傳會送出 `quest-op talk`。
  - `after_rules`：規則端接受 `talk`、且回覆的 entry 到達 seq 255 時，在 EventFinish 之後以 ActorSetPos 把角色放到 PopRange 4127803（10.234, 40.000, 14.455）。
- 規則端（新檔 src/Reimagined.OriginalFront/QuestTrial.cs）：`Resolve` 在有試驗編號時，把 playable.json 加上試驗任務寫成 `<StateDir>/quest-trial/playable.json`（每次啟動重寫，quest-exp.json 複製在旁邊），規則端載入這一份；沒有編號時回傳原路徑、不寫檔、不輸出。環境變數只在 `Program.Main` 讀一次，經 `Bridge.QuestTrialIds`（init 屬性，預設空）傳入，所以自我測試建立的 Bridge 不受 shell 影響，也不必在自我測試裡清變數。

### 標記

| 項目 | 標記 |
| --- | --- |
| 場景內容、NPC id 與名稱（利斯弗洛／古雷海法爾／巴德龍，取自 npcs/181.json）、scene 5 與 13 步驟相同、PopRange 4127803 的位置（與本機 markers.json 比對） | MEASURED-static |
| seq 1＝古雷海法爾 scene 5、seq 255＝巴德龍 scene 11→12 的順序（參考等級：SapphireServer 3.3 ManSea001 onTalk，只當文字讀） | INFERRED |
| scene 11 由誰觸發（產生器：seq 1 的事件物件 2001680；參考：seq 255 的巴德龍）。**實機 11→12 播放成功也不能解決**，只有「客戶端在 seq 1 對事件物件送出事件開始」能反駁 | INFERRED |
| 乘坐＝回傳第一個值 1；空回傳不算乘坐（試驗防護） | INFERRED |
| 升降梯以原地 ActorSetPos 移動（參考實作是對 181 的換區請求） | INFERRED／OPEN |
| 不乘坐的回傳形狀；scene 1 淡出後畫面；scene 11 的旗標；開場封閉範圍是否把角色拉回；不在日誌裡的任務場景是否回 status 0x40 | OPEN |
| 試播的封包配置沿用既有建構函式（EventStart／EventPlay／EventFinish／UpdateQuest）；`flags` 的各個數值（0x2、0xC01、0xC02…）來自參考資料 | INFERRED，待實機 |

### 既有檔案的改動（都是受開關保護的掛點）

| 檔案 | 改動 |
| --- | --- |
| work/original-client-run/bridge_front.py | +22 行：兩個 import（失敗則 `qtr`／`spr` 為 None）；聊天鏈最後多一個 `elif`（scenetest）；`_events_build` 兩處（`qtr.apply`、`qtr.scene_docs`）；`_events_client` 開頭 `spr.tap`、`on_client` 之前 `qtr.before_client`；`_events_rules` 一處 `qtr.after_rules`；`command()` 轉給規則端之前一處（scenetest）。每一處都先判斷模組存在與開關 |
| src/Reimagined.OriginalFront/Program.cs | 3 處共 +4／-1 行：Main 建立 Bridge 時帶入 `QuestTrialIds`；Bridge 多一個 init 屬性；`Load` 在 `questData` 之後一行 `if (QuestTrialIds.Count > 0) …Resolve(…)` |
| work/e14/run-suites.sh | `unset OF_QUEST_TRIAL OF_SCENE_PROBE`；專案清單加 QuestTrial；加一行執行 |

沒有改：ClientQuests.cs、tests/Reimagined.Quests.Checks/Program.cs、test_event_flow.py、test_scene_flow.py、scene_flow.py、event_flow.py（含 `SUPPORTED_CAPABILITIES`）、`FrontServedCapabilities`、intro 階段的檔案、work/codex。

### 檢查

工程檢查（`sh work/e14/run-suites.sh work/e26/w-testplay all`，在呼叫端 shell 匯出 `OF_QUEST_TRIAL=65643 OF_SCENE_PROBE=1` 的情況下執行，run-suites.sh 自己 unset）：

| 檢查 | 結果 |
| --- | --- |
| work/original-client-run/test_scene_probe.py（新） | 55/55 |
| work/original-client-run/test_quest_trial.py（新） | 58/58 |
| tests/Reimagined.QuestTrial.Checks（新，已登記在 run-suites.sh） | 13/13 |
| work/e26/tools/build_quest_trial.py --check | 兩個檔案 up to date |
| tools/claude/check_capabilities.py | 4 項一致，未變 |
| OriginalFront 自我測試 | 103/103（未變；沒有新增自我測試，Bridge 不讀這個開關）。另以 `OF_QUEST_TRIAL=65643 OF_SCENE_PROBE=1` 匯出的情況直接執行同一個自我測試：103/103，輸出沒有任何 `QUEST TRIAL` 行（work/e26/w-testplay/logs/run-selftest-trial-env.log） |
| .NET 全部 | 18 項中 17 項 exit 0（Combat、JobEngine、JobQuests、Domain、Server、golden、rotation、roles、starters、Items、Quests、Travel、Duty、Store、IntroTour、QuestTrial、selftest）。**Runs 在這次整套執行中 exit 1**：36/37，失敗的是 `deferred_writer_survives_process_kills_mid_write_and_replays_operations_once`（以計時砍子程序的存檔檢查；本階段沒有改 Reimagined.Runs 或它的測試）。同一個建置單獨重跑兩次都是 37/37（work/e26/w-testplay/logs/run-Runs-rerun1.log、rerun2.log）；同一項在 work/e25b/suites、work/e25d/suites、suites2 的記錄裡也失敗過，判斷為與機器負載有關的間歇性失敗，不是本次改動造成 |
| 前端全部 | 43 項中 41 項 exit 0；失敗的只有 test_store_host.py（1 項）與 test_store_overlay.py（2 項），失敗的檢查名稱與 work/e26/w-intro 相同（視窗跟隨／Edge 標題列），與基準相同。test_intro_tour.py 62/62、test_opening.py 33/33、test_event_flow.py 67/67、test_scene_flow.py 61/61、test_event_hooks.py 23/23 |

沒有執行 tools/job_audit/check_enemy_names.py：沒有改動怪物生成來源。

關閉等同的證明：
- 前端：兩個開關都未設時，重播客戶端流程（test_scene_probe.py：控制檔的 scenetest 行、聊天的 scenetest 行（走真的 `on_client_ipc`）、對利斯弗洛的 65643 對話與回傳、DefaultTalk、一個多餘的回傳；test_quest_trial.py：65643 對話與回傳、DefaultTalk、65644 對話、一個 65643 的 `quest-result`），比較「模組存在」與「`bridge_front.spr = qtr = None`」兩種情況的封包（逐位元組）、規則訊息與記錄行，完全相同（前者一組；後者在 OF_SCENES_NEW=1 與預設模式各一組）。另外：只設 `OF_QUEST_TRIAL` 時 `QuestPlans.load` 沒有 65643、`SceneDocs.get(65643)` 仍是產生的場景圖；playable.json 與 scenes/65643.json 的雜湊在測試前後相同。
- 規則端：沒有編號時 `Resolve` 回傳原路徑、不寫檔、不輸出；只設環境變數而不傳編號也一樣；合併清單對 playable.json 的每個任務定義與 `Reachable` 結果相同，別名相同；`QuestLockInterimList` 相同（65643 不擋任何技能）。Program.cs 只有 Main 一處讀環境變數（檢查以原始碼計數）。

規則端走查（QuestTrial.Checks，斧術士與巴術士各一次）：沒有開關時 accept 回 `unknown-quest`；有合併清單時 接任務（利斯弗洛）→ seq 1 → talk 古雷海法爾 → seq 255（seq 1 殘留的 `targetEobj` 不擋步驟）→ 巴德龍 complete，103 金幣只入帳一次；錯的 NPC、重複操作都被拒絕；65644 仍不可達。用開關接了任務的存檔拿到沒有開關的規則端：任務留在記錄裡，`talk` 回 `unknown-quest`。

前端走查（test_quest_trial.py，客戶端回傳與規則端回覆都是合成的）：接任務 0→1→2、一個 EventFinish；seq 1 不乘坐（[0]）、空回傳、無參數、非零狀態都不推進；乘坐 → `quest-op talk` → 規則端接受後先 EventFinish 再 ActorSetPos；規則端拒絕時不移動；seq 255 scene 11（旗標取自既有的 `OF_QUEST_CUTSCENE_FLAGS`）→ 12 → `complete`；之後 65644 回 `not available`。

### 已知缺口

- 以上順序與移動方式全部未經實機；實機要先做試播（A 場）再做試驗（B 場），A 場的 scene 5 回傳值決定 B 場 seq 1 是否可信。
- 完成 65643 後接不到 65644（`attune`，屬 E26-intro 的開關；`OF_QUEST_INTRO=1` 與 `OF_QUEST_TRIAL` 一起開的組合沒有任何檢查，實機步驟要求先清掉前者；65645 未列入），角色留在 181。
- seq 255 的升降梯（scene 13）沒有提供；從上層掉下去只能用 `scenetest goto`。
- 兩個事件物件（2001679／2001680）沒有處理；seq 1 的 `targetEobj` 留在試驗資料裡（規則端不受影響）。
- scene 1 以 flags 0 播放（結尾淡出）；`OF_QUEST_CUTSCENE_FLAGS` 只接受 0 或 0xC01，若實機顯示 scene 11 需要 0xC02，要另外加每場景旗標。
- ActorSetPos 之後規則端要等客戶端下一次移動才知道新位置。
- 試驗任務會寫進存檔；關掉開關後接了沒交的角色推不動該任務（再開即可）。請用測試角色與存檔副本。
- 試播的 `hold` 是在「試播結束後的下一個客戶端封包」才釋放，不是同一瞬間；試播 session 沒有逾時，卡住時用 `scenetest finish` 或重登。
- 既有的 `travel ev*` 控制檔輔助沒有開發開關（本次未動）。

## E26-cutflags

範圍：(A) 任務場景的 EventPlay 旗標改由「每個任務每個場景」的表決定，開關 `OF_QUEST_SCENE_FLAGS`（預設關，只讀前端）；(B) 開場區→主城的換區改到任務自己的 PopRange，並等接任務事件的 EventFinish 送出後才進行，開關 `OF_OPENING_EXIT=1`（預設關，前端與規則端都要，另需 `OF_OPENING=1`）。**全部只有工程檢查，沒有在客戶端執行過**；代理人沒有啟動遊戲、規則端或前端服務。實機步驟：work/e26/live/cutflags.md。規格與評審：work/e26/specs/cutscene-flags-arrival.md（評審的更正優先於規格）。

### A. 每場景過場旗標

- **資料**：data/original-client/quests/scene-flags.json，由 tools/original-client/quests/build_scene_flags.py 產生（`--check` 比對；`tools/original-client/quests/` 是新目錄）。84 列：
  - class `cutscene` 36 列（30 個任務；MEASURED-static：playable.json 的任務中 scenes/<id>.json 標 `isCutscene` 的全部場景）。11 列的值取自本機 Sapphire 3.3 腳本（來源 `ref-sapphire-3.3`：10 列 0xC02、65575/4 為 0x2C02），25 列沒有腳本，用參考腳本的多數值 0xC02（來源 `ref-majority-default`）。
  - class `other` 48 列：台服場景不是過場、但 3.3 腳本用了 CONDITION_CUTSCENE 的場景（41 列有值：0xC02 或 0x80C02），以及 7 列 `ref-literal-or-composite`（腳本用數字或 SET_BASE／SET_EOBJ_BASE 組合常數；不帶值、任何模式都不套用）。
  - 其餘腳本旗標（一般場景上的 HIDE_HOTBAR 298 處、NONE 39 處等）只在檔案的 `informationOnly` 記次數，沒有列、不套用。
  - `flagBits`：34 個單一位元的名稱→數值，MEASURED-static（台服 7.3 執行檔副本，work/e26/ref/cutscene.md 第 3 節）。與 event_packets.SCENE_FLAGS 既有的 5 個值一致（沒有改 event_packets.py）。
  - `reachable` 由產生器用前端自己的規則計算（`event_flow.scene_interaction` 逐步驟、逐目標 NPC；預設開關）。36 個過場場景中 29 個播得到，7 個播不到：65575/4、66056/4、66079/4、66899/4、66978/6、66989/14、69418/17（與評審的靜態重算相同）。「冒險者入門」七個任務的 seq 0／1 由 intro_tour.py 接手，表列為播不到並註明那邊的旗標開關是 `OF_QUEST_INTRO_FADE_FLAGS`。
- **載入**（新檔 work/original-client-run/scene_flag_table.py）：`mode()` 每次呼叫讀環境變數（`1`、`2` 以外一律視為關，不丟例外）；關閉時 `for_interaction` 直接回 None、不開檔。套用條件：`reachable`、值是整數、來源是 `ref-sapphire-3.3` 或 `ref-majority-default`；模式 1 只套 class `cutscene`（29 列），模式 2 再加 class `other` 中來源為 `ref-sapphire-3.3` 的列（共 49 列）。檔案遺失或損壞＝None。
- **掛點**（work/original-client-run/event_flow.py，+10／-1 行）：`scene_flow` 的 import 旁邊多一個 `try: import scene_flag_table as sft`；`EventFlow._scene_begin` 把 `sft.for_interaction(...)` 的結果傳給 `SceneRun(scene_flags=…)`（scene_flow.py 原本就支援、沒有改），有套用時多記一行 `sceneflags: quest <id> table flags {...}`。`cutscene_flags()` 與它的白名單（0／0xC01）沒有動。bridge_front.py 在建立事件流程時多記一行 `EVENTS sceneflags: OF_QUEST_SCENE_FLAGS=<n> applies <k> of 84 table rows …`（只在開關開啟時）。
- **優先順序**：有套用的列蓋過 `OF_QUEST_CUTSCENE_FLAGS`（scene_flow.SceneRun._play 的既有行為）；沒有套用的過場場景仍用 `OF_QUEST_CUTSCENE_FLAGS`。因此 test_codex_cutscene.py（斷言 66130/4 送 0 或 0xC01）在 shell 設了 `OF_QUEST_SCENE_FLAGS` 時會不成立，這是設計結果；run-suites.sh 開頭已 unset。

### B. 開場區離開：抵達點與時機

先說與規格不同的地方（依評審與 E26-intro 的現況）：

- **沒有在 `_scene_begin` 加 scene 50 的掛點**。規格寫作時「冒險者入門」還不能接；E26-intro 之後，這七個任務只在 `OF_QUEST_INTRO=1` 時發出，由 intro_tour.py 播 scene 0 →（接受）→ 接任務場景（烏、格 50；利 1）→ 場景回傳後才送 accept。不開 intro 時任務帶 `attune`、不會發出。所以 SceneRun 上的 scene 50 追加在任何設定下都走不到，沒有做；評審指出的第 1 個缺陷（掛點讓 test_codex_cutscene.py 失敗）也就不存在。event_flow.py 沒有任何開場離開的掛點（test_opening_exit.py 有檢查）。
- 評審第 3 點（65644 的 scene 1 會被接任務當下的換區切斷）：只發生在「accept 在 scene 0 回傳時送出」的路徑；E26-intro 的路徑是 scene 1 回傳後才送 accept，而不開 intro 時 65644 不會發出，所以目前從客戶端走不到這個衝突。E26-opening 的行為（開關關）沒有改。
- 評審第 2 點（7 個播不到）與第 4 點（兩邊開關不一致）見下。

做了什麼：

- **資料**：data/original-client/opening/exits.json，由 tools/original-client/opening/build_opening_exits.py 產生（`--check`）。列的選取與 `OpeningRules.ExitCity` 相同（發任務者在開場區、交任務者在同一套場景的主城），沒有手寫任務編號；只記編號，不記座標與面向。
  - 66104／66105／66106：182→130，PopRange 4110794，`afterAcceptScene` 50。65621／65659／65660：183→132，PopRange 2280858，50。MEASURED-static：任務 Lua 的 `POPRANGE0`、`TERRITORYTYPE0`、`SEQ_0_ACTOR0_LQ` 定義。INFERRED：伺服器在接任務場景後把角色移到 `POPRANGE0`（沒有任何場景步驟引用這些定義）。
  - 65644：181→128，PopRange 4127823，標 `INFERRED candidate (layer QST_ManSea002_001)`：任務 Lua 沒有這類定義，取主城場景中「以任務腳本命名的圖層」上唯一的 PopRange。哪一步用它、利姆薩接任務時是否換區，都不知道。
  - 規則端從主城地圖的 PopRange 解出位置與面向（Territories.cs：面向＝atan2(m8, m10)，不是 rotation[1]）。MEASURED-static：4110794＝(22.201, 7.000, -82.878) 面向 -0.2569；2280858＝(28.854, -8.000, 115.084) 面向 -1.5686；4127823＝(14.826, 40.145, -4.458) 面向 1.9067。
- **規則端**（新檔 src/Reimagined.OriginalFront/OpeningExit.cs；狀態、解點、登入修復都在這個檔）：
  - 開關讀進 Bridge 的 instance 欄位（`openingExit`，`OF_OPENING=1` 且 `OF_OPENING_EXIT=1` 才建立），不放 static。
  - 抵達點：有列、主城相符、PopRange 在地圖裡 → PopRange 的位置與面向；否則維持 E26-opening 的「同一座標」。
  - 時機：只有當**前端在那一次 accept 上帶了 `"deferExit": true`** 才延後。延後時規則端在 quest-result 之後送一則 `{"type":"opening-exit","state":"pending","questId","city","popRange"}`，不送 `zone`；收到指令 `opening exit ready` 才走原本的 `ArriveTravel`（存檔、城鎮、`zone`）。前端沒帶那個鍵（前端沒有開關）→ 照舊在接任務當下換區，只是抵達點換成 PopRange，不會有人卡住。
  - `opening exit ready` 在沒有待辦、角色已不在該開場區、或換了角色時不做事，只在規則端主控台記一行，不對玩家說話。規則端沒有開關時這個指令仍是「unknown command」，但前端只在收到 pending 訊息之後才會送，所以不會發生。
  - 登入修復（`OpeningSelect`）：開關開啟時把「已接該任務但仍存檔在開場區」的角色存到 PopRange 點（原本是同一座標），並清掉該角色的待辦。這是前端沒有回報（斷線、場景沒回傳）時的保底。
- **前端**（新檔 work/original-client-run/opening_exit.py，不讀任何資料檔）：
  - `tag_rules`：開關開啟時，前端送出的每個 quest-op accept 多帶 `deferExit: true`（複製後加，不改原訊息）。
  - `on_host`（bridge 的 `r_opening_exit`）：收到 pending 訊息時，若該任務的事件已經結束（intro 路徑：EventFinish 與 quest-result 在同一步）就立刻送 `opening exit ready`；否則把任務編號記在 EventFlow 物件上，由 `after_step`（`_events_apply` 結尾，封包已送出之後）在事件結束時送出，只送一次。標記放在 EventFlow 物件上，換區（`_events_reset`）自然消失。
  - 拒絕接受（scene 0 回 0）、規則端拒絕、規則端沒有開關：都收不到 pending，所以不會送指令（評審指出規格的 `after_step` 會在這些情況誤送）。
- **兩邊開關不一致**（評審第 4 點）：前端開、規則端關＝accept 多一個被忽略的鍵，其餘與 E26-opening 相同；規則端開、前端關＝接任務當下換區、抵達 PopRange；兩邊都開＝延後。三種都有檢查。
- InitZone 的 PopRange 欄位仍送 0（OPEN）。

### 既有檔案的改動（都是受開關保護的掛點）

| 檔案 | 改動 |
| --- | --- |
| work/original-client-run/event_flow.py | +10／-1 行（A）：import、`_scene_begin` 的 `scene_flags=` 參數與一行記錄。`SUPPORTED_CAPABILITIES` 區段沒有動 |
| work/original-client-run/bridge_front.py | +17 行：import；建立事件流程後兩行開關記錄；`_events_apply` 送規則訊息前 `oex.tag_rules(step)`、結尾 `oex.after_step(self)`（都在 `oex is not None and oex.on()` 之下）；新方法 `r_opening_exit` |
| src/Reimagined.OriginalFront/Program.cs | +15／-2 行：`openingExit` 欄位；`Load` 一行；指令 `opening exit ready` 一個 case（`when openingExit is not null`，放在 `scene on/off` 之前，遠離死亡處理）；`OpeningSelect` 登入修復改成 `openingExit?.Repair(...) ?? at with { TerritoryId = city }`（關閉時結果與記錄文字相同）；`OpeningExitOnAccept` 多兩行（開啟時交給 OpeningExit.Accepted 後 return）；自我測試清除／還原 `OF_OPENING_EXIT` 並呼叫 OpeningExitChecks。既有的 E26-opening 與 E26-intro 自我測試區塊沒有動 |
| work/e14/run-suites.sh | 開頭 `unset OF_QUEST_SCENE_FLAGS OF_OPENING_EXIT`。新的 test_*.py 由既有的 `for t in test_*.py` 迴圈自動執行，不需登記 |

沒有改：ClientQuests.cs、tests/Reimagined.Quests.Checks/Program.cs、test_event_flow.py、test_scene_flow.py、scene_flow.py、test_codex_cutscene.py、event_packets.py、playable.json、scenes/*.json、work/codex。

### 檢查

工程檢查（work/e26/w-cutflags，`sh work/e14/run-suites.sh work/e26/w-cutflags all`，呼叫端 shell 匯出了 `OF_OPENING_EXIT=1`、`OF_QUEST_SCENE_FLAGS=2`、`OF_OPENING=1`）：

| 檢查 | 結果 |
| --- | --- |
| work/original-client-run/test_scene_flag_table.py（新，A） | 38/38 |
| work/original-client-run/test_opening_exit.py（新，B 前端） | 30/30 |
| OriginalFront 自我測試（新增 15 項，OpeningExitChecks.cs：資料與三個抵達點、四種退回同一座標的情況、無待辦／已在主城／換角色時不動作、拒絕抵達、登入修復點、關閉時帶不帶 `deferExit` 逐行相同、延後→ready→一次換區、第二次 ready 無聲、重登、前端沒開關時當下換區、待辦未釋放後重登、與 `OF_QUEST_INTRO=1` 併用、格里達尼亞、利姆薩） | 118/118（原 103） |
| tools/original-client/quests/build_scene_flags.py --check、tools/original-client/opening/build_opening_exits.py --check | up to date（兩者都由上面的 Python 檢查執行） |
| tools/claude/check_capabilities.py | 4 項一致，未變 |
| test_codex_cutscene.py（既有，未改） | 12/12 |
| test_intro_tour.py／test_opening.py／test_event_flow.py／test_scene_flow.py（既有，未改） | 62/62、33/33、exit 0、exit 0 |
| .NET 全部（18 項） | 17 項 exit 0；**Combat exit 1**：`territory_totorak_four_player_tick_stays_well_under_two_ms`（單次 A* 搜尋 2.209 ms，門檻 2 ms，牆鐘時間檢查；119/120）。Combat 專案與其資料這一輪沒有改動；整套跑完後用同一份建置單獨重跑 Combat＝120/120 exit 0（work/e26/w-cutflags/logs/rerun-Combat.log）。判定為機器負載造成的計時波動，不是這次改動造成；summary.txt 保留原始的 exit 1 |
| 前端全部（45 項含兩個資料檢查） | 43 項 exit 0；失敗的只有 test_store_host.py（1 項）與 test_store_overlay.py（2 項），失敗的檢查名稱與 work/e26/w-testplay 相同（視窗跟隨／Edge 標題列），與基準相同 |

沒有執行 tools/job_audit/check_enemy_names.py：沒有改動怪物生成來源。

注意（再產生）：test_scene_flag_table.py 內含 `build_scene_flags.py --check`，而表依賴 playable.json、scenes/*.json、intro-tour.json 與前端的 `scene_interaction` 規則。這些檔案之後有變動（例如 Codex 的資料修補）時，這個檢查會失敗，直到重新產生：`work/original-client-study/venv/Scripts/python.exe -B tools/original-client/quests/build_scene_flags.py`（exits.json 同理：`... -B tools/original-client/opening/build_opening_exits.py`）。重新產生後 `reachable` 與列數可能改變，請看差異。

關閉等同的證明：
- A（前端）：開關未設時，對 477 個互動（每個任務每個步驟 SceneRun 會播的互動，加上全部含過場場景的互動）各跑一次 `_scene_begin`，比較「模組存在」與「`event_flow.sft = None`」的封包（逐位元組）、記錄、規則訊息與結束事件，`OF_QUEST_CUTSCENE_FLAGS` 未設與 0xC01 兩種情況都完全相同；36 個過場場景的 EventPlay 等於 `event_play(..., flags=cutscene_flags())`；資料檔在關閉時從未被開啟。
- B（前端）：四種開關組合（只開 `OF_OPENING`＋intro＋SceneRun、同前但舊場景模式、只設 `OF_OPENING_EXIT` 不設 `OF_OPENING`、全部不設）重播「intro 接 66106」與「SceneRun 接 66130」，比較「模組存在」與「`bridge_front.oex = None`」的封包、規則訊息與記錄，完全相同，且沒有訊息帶 `deferExit`。
- B（規則端）：`OF_OPENING=1`、`OF_OPENING_EXIT` 未設時，帶與不帶 `deferExit` 的 accept 在兩個全新 Bridge 上的輸出逐行相同（quest-result，接著一個到 130 同一座標的 `zone`），沒有 `opening-exit` 訊息。自我測試在 shell 匯出 `OF_OPENING_EXIT=1` 的情況下全數通過（進入時清除、結束時還原）。

### 標記

| 項目 | 標記 |
| --- | --- |
| 旗標名稱→位元（34 個） | MEASURED-static（台服 7.3 執行檔副本） |
| 場景編號、isCutscene、過場編號、hasFade、role | MEASURED-static（客戶端 Lua） |
| 表裡每一個旗標值；3.3 腳本場景編號對應台服同編號場景 | INFERRED（Sapphire 3.3；cutscene.md 抽樣 5 個場景只有 3 個種類相符） |
| reachable | MEASURED-static（前端選取規則，預設開關） |
| PopRange 編號（烏、格）、位置、面向 | MEASURED-static（任務 Lua 定義；markers.json） |
| 「接任務場景後移到 POPRANGE0」；利姆薩 4127823 | INFERRED（利姆薩是候選） |
| `deferExit`／`opening-exit`／`opening exit ready` | implementation_choice（本專案前端與規則端之間的內部訊息，不是遊戲封包） |
| 客戶端是否接受任何一個表值；0xC02 的 FADE_OUT 之後畫面是否恢復；模式 2 的報酬視窗；抵達點與面向是否正確；黑畫面多久；InitZone 是否需要 PopRange | OPEN（work/e26/live/cutflags.md） |

### 已知缺口

- 表的值沒有任何一個經台服客戶端驗證；25 列過場只是參考多數值。
- 7 個過場場景目前播不到（上列）；其中 65575/4（0x2C02）是唯一帶 HIDE_HOTBAR 的過場列，要等事件物件觸發的場景接上才試得到。
- 66079 有過場場景（scene 4）但 playable.json 沒有 `cutscene` 能力（30 個有過場場景的任務對 29 個有能力的任務）；它另有 `eobj-interact`、`quest-battle`，目前不會發出。是否補上能力屬能力產生器的範圍，沒有動。
- 模式 2 會把 0xC02（含 HIDE_UI）放到 18 個報酬場景；報酬視窗是否仍顯示未知，實機步驟要求先只驗 66130 的 scene 1。
- 世界暫停與長逾時只看 `isCutscene`，不看旗標；模式 2 的一般場景帶 0x400 但沒有世界暫停。過場條件期間的 Conditions 792 會清掉 condition 35（cutscene.md 第 9 點），沒有處理。
- intro_tour.py 播的場景（含 scene 50）不讀這張表；它的旗標開關是 `OF_QUEST_INTRO_FADE_FLAGS`。兩套旗標來源尚未合併。
- scenes 產生器把 66104 的 scene 50、65644 的 scene 1 標成 `fadeOutWithoutFadeIn: false`（場景前段有 FadeIn，結尾是 FadeOut）；產生器屬 Codex 的範圍，沒有動。
- 接任務場景不是過場，沒有長逾時；場景永遠不回傳時事件不會結束、前端不會送 `opening exit ready`，要靠重登的登入修復。
- 延後期間（pending 到 ready 之間）規則端仍認為角色在開場區；這段時間只有一次往返，沒有另外擋操作。
- 利姆薩：65643 不在 playable.json、65645 未列入（exits.json 也沒有它的列），從客戶端走不到；規則端檢查用測試輔助授予前置。
- Level 表中這三個 PopRange 所屬的 TerritoryType、圖層集與 TerritoryType 的對應（128／181 等）沒有查（docs/gap-ledger.md T03）。
- 兩邊啟動時的 `QUEST switches:` 行沒有加入這兩個新開關（加了會改變關閉時的輸出）；改由各自的開關記錄行確認（見實機步驟）。

## E26-ranges

範圍事件（A）與室內房間的門（B）。規格與評審：work/e26/specs/range-packets-rooms.md（評審的更正優先）。實機步驟：work/e26/live/ranges.md。
**以下全部是工程檢查；沒有任何一項在客戶端跑過。** 代理人沒有啟動遊戲、前端或規則端。

### 開關（全部預設關閉）

| 開關 | 誰讀 | 作用 |
| --- | --- | --- |
| `OF_QUEST_RANGE=1` | 前端（每次呼叫讀取）與規則端（`Load()` 時讀進實例欄位 `rangeOn`） | A：解讀 C2S 434／364，記錄量測行；有計數器條件的範圍送規則操作 `quest-op range` |
| `OF_QUEST_RANGE_FALLBACK=0` | 前端 | 關掉位置代送（主開關開時預設開；寬限 1.0 秒） |
| `OF_ROOM_WARP=1` | 前端與規則端（實例欄位 `roomWarpOn`） | B：點門→內部訊息 `room-warp`→規則端移動角色 |
| `OF_ROOM_WARP_COND=0` | 規則端 | 不檢查門的任務條件（預設檢查） |
| `OF_ROOM_WARP_SPAWN=1`、`OF_ROOM_WARP_SPAWN_HANDLER=1` | 前端 | 由伺服器送出門的 ObjectSpawn（byte 2＝0；事件編號預設 0，第二個開關改帶門自己的編號） |
| `OF_NPC_EOBJ_BYTE2=0`／`1` | 前端 | 既有任務事件物件生成的 byte 2 改寫（未設＝維持 1，與之前相同） |

兩邊啟動時的 `QUEST switches:` 行沒有加入新開關（加了會改變關閉時的輸出）；開啟時各自多一行 `RANGE switch on`／`ROOM WARP switch on`（規則端）與 `EVENTS ranges:`／`EVENTS rooms:`（前端）。自我測試進入時清除 `OF_QUEST_RANGE`、`OF_ROOM_WARP` 並在結束時還原。

### A：範圍事件

資料（新產生器 tools/original-client/quests/build_range_triggers.py → data/original-client/quests/range-triggers.json，支援 `--check`）：

| 項目 | 數量 | 標記 |
| --- | --- | --- |
| 範圍列（任務 Lua 的監聽列：監聽者 5000000、條件種類 3、事件 10／11，對到 Level 列種類 49） | 91（進入 90、離開 1） | MEASURED-static |
| 步驟／任務 | 70／55 | MEASURED-static |
| 有計數器條件（`isAcceptEvent` 以計數器比較門檻）的列 | 21 列、19 個步驟（UI8AL 14、UI8BH 6、UI8BL 1）。規格寫 20，評審更正為 21 | MEASURED-static |
| 會接受但沒有計數器條件／沒有接受分支 | 53（規格寫 54）／17 | MEASURED-static |
| 形狀：圓柱／盒／只有 Level 半徑 | 73／10／8 | MEASURED-static |
| 步驟種類 | kill 47、enter-area 10、talk 10、use-action-at-location 2、interact-eobj 1；10 個 enter-area 步驟全部有計數器條件 | MEASURED-static |
| 在 playable.json 的任務 | 只有 66608「蒼天之龍騎士」（seq 1，Level 列 4307802，盒形，條件計數器 UI8AL） | MEASURED-static |
| 原始監聽檔的任務數／任務定義數／沒有原始監聽列的定義 | 481／518／40（另有 3 個任務只有監聽列、沒有定義） | MEASURED-static |

做法：
- 前端新模組 work/original-client-run/range_flow.py。434／364 仍由既有的安全網回覆（EventStart 種類 10／11＋EventFinish），**回覆的位元組不變**；模組只多記錄與規則操作。每個 434／364 記一行 `RANGE client <op> (...INFERRED layout): arg … handler … pos …`，並記下紀錄是由 arg 還是由位置對上的（arg 不是必要條件：推論的欄位若不對，仍可由封包位置或前端位置落在已啟用的範圍內對上）。
- 啟用條件：任務在前端的任務鏡像裡進行中、seq 相同、區域相同。包含判定：圓柱與盒用配置矩陣的單位體積（與 TerritoryExit.Contains 相同的慣例），只有 Level 列的用 Level 半徑且高度差 3 公尺內。
- 規則操作只在「進入列、有計數器條件、該計數器不是步驟自己的擊殺或多數量 ToDo 計數器」時送（21 列）；每個（任務、seq、Level 列）只送一次；鏡像裡計數器已達門檻、或該任務有事件開著時不送。
- 位置代送：角色在已啟用的範圍內連續 1.0 秒而客戶端沒有送 434 時，以 `source: server-pos` 送同一個操作（由位置回報與一個計時器觸發）。客戶端的 434 先到就不代送。
- 規則端 src/Reimagined.Runs/RunService.QuestRange.cs：`QuestRange` 把該計數器設成門檻值，**不改 seq、不完成任務**；拒絕原因 range-not-attached、unknown-range、unknown-quest、not-active、wrong-seq、no-server-effect、counter-in-use、already-credited。QuestHost.cs 多一個分支：`"range" when runs.RangeAttached`（未附掛時仍落到原本的 unknown-op）。

| 項目 | 標記 |
| --- | --- |
| 434／364 的欄位配置（arg u32、handler u32、座標 3×f32） | INFERRED（從未出現在記錄） |
| 伺服器對範圍事件的效果＝設條件計數器 | INFERRED／implementation_choice（試驗；原版行為 OPEN） |
| 回覆（EventStart 10＋EventFinish）是否足夠、客戶端是否重送、arg 與 handler 的實際內容 | OPEN（work/e26/live/ranges.md A 場） |
| `quest-op range`、`source` 欄位 | implementation_choice（內部訊息） |

### B：室內房間的門

資料（新產生器 tools/original-client/travel/build_room_warps.py → data/original-client/travel/room-warps.json，支援 `--check`；來源：EObj 的事件編號→ArrayEventHandler 成員→Warp 列，目的地取自已烘焙的地圖 PopRange，沒有時取 Level 列）：

| 項目 | 內容 | 標記 |
| --- | --- | --- |
| 紀錄 | 16（事件物件 15、NPC 1）：入口 3、房內門 6、出口 7；目的地來自地圖標記 14、Level 列 2（131075→132、131076→133） | MEASURED-static |
| 入口 | 131088「進入砂之家」EObj 2001711（140，配置 4148333，事件鏈 0xD0095→0x1A0001→0x20010）→212 PopRange 4107477；131144「進入石之家」EObj 2002881（156）→351；131166「福爾唐家的衛兵」ENpc 1009973（155）→395 | MEASURED-static |
| 出口 | 131089（212→140）、131145（351→156）、131167（395→155）、131123（198→129）、131075（204→132）、131076（205→133）、131085（210→131） | MEASURED-static |
| 房內門 | 212：131090／131091（拂曉之間）；351：131142／131143（拂曉之間）、131366／131367（未明之間） | MEASURED-static |
| 條件 | 131090 的 WarpCondition 21 要求 66045＋65879；65879 不在 playable.json，只強制 66045 | MEASURED-static／implementation_choice |
| 房間 | 8 個室內區（198、204、205、210、212、351、395、433）；入口 OPEN：198、204、205、210、433（線索列 131122、131074、131121、131098、131192 記在資料檔） | MEASURED-static／OPEN |
| 需要房間的可玩任務 | 187 個中 43 個（212：20、351：19、205：4、198：2、395：2、210：1、204：1；有重複計入） | MEASURED-static |
| 每個目的地都站在該地圖的碰撞上 | 16／16（RoomWarp 檢查逐一列出） | MEASURED-static（碰撞資料） |

做法：
- 前端新模組 work/original-client-run/room_warp.py：Talk 766 的目標是門的配置實例編號（任何目標種類）或本前端生成的門實體時，送內部訊息 `room-warp {warpRow, instance, handler, targetType}`。客戶端收到的封包不變（原本的事件開始＋結束）。事件編號是任務種類時不移動；NPC 持有者只在事件編號就是 Warp 列時移動；沒列入的事件編號仍移動並在記錄註明。
- 規則端 src/Reimagined.OriginalFront/RoomWarpHost.cs：`Resolve` 依序檢查 unknown-door、zone-change-pending、in-duty、death-return、in-combat、mounted、wrong-territory、too-far（8 公尺）、quest-required-<編號>、no-floor-at-destination、destination-not-served。拒絕只在聊天欄說明原因，不移動。跨區走既有的抵達流程（`ArriveTravel`）；同區的門送既有的 `warp` 訊息並更新主城位置與存檔。
- 室內區本來就在已服務的地圖目錄裡，這一輪沒有新增地圖資料。
- ObjectSpawn byte 2：參考資料指它是「不可選取」（0＝可點）。門的生成（子開關）用 0；既有任務物件的生成預設仍是 1，由 `OF_NPC_EOBJ_BYTE2` 改寫。

| 項目 | 標記 |
| --- | --- |
| 門的點擊是 Talk 766、帶哪個事件編號、目標種類 | INFERRED（只對 NPC 與以太之光量過） |
| 客戶端是否自己放門、門是否可點 | OPEN |
| ObjectSpawn byte 2＝0 可點；物件索引從 39 往下 | INFERRED |
| 點門→移到 Warp 列的 PopRange（沒有確認視窗、沒有場景） | implementation_choice（原版有確認） |
| `room-warp` 訊息 | implementation_choice（內部訊息） |

### 既有檔案的改動（都以開關或模組存在與否保護）

| 檔案 | 改動 |
| --- | --- |
| work/original-client-run/bridge_front.py | 匯入兩個模組（try／except）；`_forward_pos` 一行（位置代送）；`_events_client` 兩處（門的點擊、範圍事件，後者在鎖內、事件流程存在時）；`_events_build` 兩行記錄；`_events_spawn` 的 byte 2 改寫；`r_quest_state` 的門生成 |
| src/Reimagined.OriginalFront/Program.cs | 實例欄位 `rangeOn`、`roomWarpOn`、`roomWarps`；`Load()` 兩段；訊息 `room-warp` 一個 case（`when roomWarps is not null`）；`RoomWarpNow`／`RoomWarpInside`；自我測試的清除／還原與 `RangeRoomChecks.Run` |
| src/Reimagined.OriginalFront/QuestHost.cs | 一個分支 `"range" when runs.RangeAttached` |
| work/e14/run-suites.sh | `unset` 一行、建置清單加 QuestRange、RoomWarp、兩行執行 |

沒有改動：ClientQuests.cs、tests/Reimagined.Quests.Checks、event_flow.py、scene_flow.py、event_packets.py、zone_c.py、test_event_flow.py、test_scene_flow.py、FrontServedCapabilities、work/codex。

### 檢查

| 檢查 | 結果 |
| --- | --- |
| tests/Reimagined.QuestRange.Checks（新）：表 91／70／55／21；缺檔或壞資料＝空表＋問題；開關每次讀取；未附掛時 `range`＝unknown-op 且快照不變；附掛但沒送時接受與快照相同；設計數器一次、seq 不變、第二次 already-credited；計數器不擋步驟並在推進時清除；五種拒絕；counter-in-use（治具）；主機回覆的 JSON | 10/10 |
| tests/Reimagined.RoomWarp.Checks（新）：16 筆與事件鏈；房間清單與 OPEN；16 個目的地站在碰撞上；持有者區域已服務；三組來回（140↔212、156↔351、155↔395）；四個主城出口；拒絕順序；任務條件與子開關；目的地未服務／沒有地板；Handle 的埠與拒絕文字；開關與缺檔 | 11/11 |
| work/original-client-run/test_range_flow.py（新）：開關；表與 `--check`；圓柱／盒／旋轉圓柱／Level 半徑的包含判定；關閉等同；434 回覆位元組與安全網相同；一個操作；錯的 seq／區域／沒有任務／重登後計數器已設／事件開著／沒有事件流程；位置代送（寬限、一次、停住、離開重計、客戶端優先、事件開著時延後、沒有效果的範圍、換區中、子開關 0）；規則端拒絕（unknown-op，即規則端沒重建）時不重送；真的計時器（寬限縮短）與換區後才到期的計時器；追蹤器壽命；掛鉤出錯被吞掉 | 47/47 |
| work/original-client-run/test_room_warp.py（新）：開關；表與 `--check`；各種事件編號與目標種類的查找；關閉等同；開啟時封包相同＋一個訊息；任務編號不移動；別區；沒有事件流程；換區中；NPC 持有者；212 的三個門；門生成（3 個 786、byte 2＝0、索引 39／38／37、不重複、點生成的實體、換區後重來、帶事件編號、NPC 不生成）；`OF_NPC_EOBJ_BYTE2` 未設＝不變、0＝只改 byte 2 | 41/41 |
| 自我測試新增 7 項（RangeRoomChecks.cs）：兩個開關都關＝`range` 回 unknown-op、`room-warp` 沒有任何輸出；只開範圍；只開房間的四種拒絕；入口 140→212；房內門條件；重登在 212＋條件關閉時兩個房內門；出口 212→140 | 125/125（先前 118/118＋7） |
| tools/claude/check_capabilities.py | OK：兩份清單相同（4 項能力），沒有改動 |
| 整套 `sh work/e14/run-suites.sh work/e26/w-ranges all` | .NET 20 項全部 exit 0（原 18 項＋QuestRange、RoomWarp；Combat 這次 exit 0）；前端 47 項（45 個測試檔＋2 個資料檢查）中 45 項 exit 0，失敗的只有 test_store_host.py 與 test_store_overlay.py（與基準相同的檢查）。摘要：work/e26/w-ranges/logs/summary.txt |

沒有執行 tools/job_audit/check_enemy_names.py：沒有改動怪物生成來源。

關閉等同的證明：
- 前端（範圍）：開關未設、以及只設 `OF_QUEST_RANGE_FALLBACK=1` 兩種情況，重播 434、364、未知 arg 的 434 與六個範圍內的位置回報，比較「模組存在」與「`bridge_front.rgf = None`」的封包（逐位元組）、規則訊息與記錄，完全相同（9 個封包、6 個訊息、8 行記錄），沒有 quest-op。
- 前端（門）：開關未設、以及只設 `OF_ROOM_WARP_SPAWN=1` 兩種情況，對四個門重播 Talk 766，比較「模組存在」與「`bridge_front.rwp = None`」，完全相同（24 個封包、23 行記錄），沒有 `room-warp`、沒有 ObjectSpawn。`OF_NPC_EOBJ_BYTE2` 未設或無效值時任務物件的生成封包與之前相同。
- 規則端：兩個開關都關時，`quest-op range` 的回覆與之前相同（unknown-op），`room-warp` 訊息落到 default，零輸出；附掛範圍表但沒有收到操作時，接受任務與快照的 JSON 相同。自我測試在 shell 匯出兩個開關為 1 的情況下通過（進入時清除）。

### 已知缺口

- 範圍的伺服器效果是試驗，原版行為未知；今天只有 66608（D 級）用得到，沒有任何任務因此可玩。計數器會留在存檔的任務項目裡（步驟推進時清除），關掉開關不會移除。
- 規則端不檢查角色是否真的在範圍內（信任前端的包含判定）；`source` 欄位只記錄不驗證。
- 「離開範圍」（364／事件 11）只記錄，沒有效果；47 個擊殺步驟的範圍（多半用來生怪）沒有接到任何生怪邏輯。
- 沒有原始監聽列的 40 個任務定義不在表裡。
- 198／204／205／210／433 的入口未實作（`OF_ROOM_WARP_NPC` 只是保留的名稱，沒有程式讀它）；只能用 `travel to` 測試輔助進去。
- 門沒有確認視窗、沒有場景；395 的衛兵在原版有選項對話，目前只認 Warp 事件編號。
- 進出房間等同換區：招募的隊友離開。
- 前端 zone_c 的地圖對照表沒有加入房間（小地圖／地名可能不對）；任務場景要求的換區（scene-zone-move）仍在前端丟棄，與這一輪無關。
- 門的生成用固定的物件索引 39～30，沒有與副本的事件物件索引協調（房間與副本不會同時存在）。
- 室內區在 TerritoryType 表的若干欄位未建（資料檔的 `unbuiltSheetRow`）；沒有動。
- 產生器的 `--check` 依賴 playable.json、地圖標記與本機表格；這些檔案之後變動時檢查會失敗，直到重新產生：`work/original-client-study/venv/Scripts/python.exe -B tools/original-client/quests/build_range_triggers.py` 與 `... tools/original-client/travel/build_room_warps.py`。

## E26-stations

主線第 5–16 站被擋住的四種能力（任務事件物件、任務戰鬥的進場詢問、任務專屬敵人 K1、表情）在前端與封包這一側的試驗實作。規格與評審：work/e26/specs/stations-5-16.md（評審更正優先）。實機步驟：work/e26/live/stations.md。交給 Codex 的資料與規則缺口：work/e26/live/stations-codex-requests.md。
**只有工程檢查，沒有任何一項在遊戲裡跑過。** 代理人沒有啟動遊戲、前端或規則端，沒有送出輸入。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論或參考等級；OPEN＝未知；implementation_choice＝本專案的做法。

### 做了什麼

| 能力 | 開關（預設全關） | 做法 | 標記 |
| --- | --- | --- | --- |
| 任務事件物件 | `OF_QUEST_EOBJ=1`（前端） | Talk 766 的目標解析不到 NPC 時，改用該區的事件物件擺放表（實例編號，不看型別位元組）或目前步驟的 `targetEobj` Level 列解析；事件編號是任務時，取 scenes 資料中該物件在目前步驟的互動，走 SceneRun 播場景；場景結束後把原本的 `talk` 改寫成規則操作 `interact {questId, seq, eobj, instance}`，等規則端回覆才送 EventFinish。不完成步驟的物件只播場景。非任務事件編號、沒有互動資料、任務未進行、帶淡出不淡入旗標的場景：照舊（開始後立即結束） | 載體（766、目標＝實例編號、事件＝任務編號）INFERRED；物件與場景對應 MEASURED-static |
| 施法條 | `OF_QUEST_EOBJ_CAST=<秒>[:<列>]`（前端，子開關） | 播場景前送 ActorControl 類別 3 {1, EventAction 列, 0x4000004E}，計時結束送 {0, 列} 再播場景。列號取任務腳本的 `EVENT_ACTION_*` 定義；沒有定義就不送。詢問場景不加施法條 | 封包 INFERRED（參考資料，見 docs/claude/research/05-eobj-range-enpc.md）；秒數由擁有者給（EventAction 時間欄 OPEN）；不處理中斷 |
| 物件生成 | `OF_QUEST_EOBJ_SPAWN=1`、`OF_QUEST_EOBJ_SPAWN_HANDLER=0`（前端，子開關） | 只對名單任務「目前步驟」的物件送 ObjectSpawn 786（byte 2＝0、事件編號＝任務編號或 0、配置編號＝實例）。客戶端自己不顯示物件時的後備。不會在步驟結束時移除 | 數值 INFERRED；客戶端是否自己顯示 OPEN |
| 任務戰鬥進場詢問 | `OF_QUEST_BATTLE=prompt｜aid-win`（前端＋規則端） | 物件互動帶 `startsQuestBattle` 時播詢問場景；回傳第一個參數＝1 時送 `battle-enter {questBattleId, eobj, instance}`（既有 SceneRun 角色 `quest-battle-prompt`）。規則端：`prompt` 一律拒絕（`quest-battle-entry-not-served`，任務不變）；`aid-win` 是標示清楚的**測試輔助**：先通過詢問所在步驟（物件用 `QuestInteract`、NPC 用 `QuestTalk`），再呼叫 `QuestBattleResult(won: true)`。**沒有任何戰鬥、沒有進場** | 回傳值 INFERRED；戰鬥本體 OPEN |
| 任務專屬敵人 K1 | `OF_QUEST_EVENT_ENEMIES=1`（前端＋規則端） | 規則端沿用既有的 K1 生成與記入（`RefreshSpawns`、`OnEnemyDefeated`、`abandon`），條件由「能力在清單內」改成「能力在清單內，或本開關」。前端不需要新封包：敵人走一般的 `spawn`→NpcSpawn，記入走 `quest-update`→UpdateQuest | 名稱與位置 MEASURED-static（定義的 eventEnemy＋Level 列）；出現時機 implementation_choice；數值 INFERRED |
| 表情 | `OF_QUEST_EMOTE=1`（前端） | CT 500 的目標若是客戶端擺放的 NPC（實例編號），規則訊息 `emote` 的 `target` 改送 ENpcBase 編號字串（`QuestHost.OnEmote` 以整數解析）。規則端的角色照舊送規則編號 | 目標形式 INFERRED |

能力清單**沒有改**：`event_flow.SUPPORTED_CAPABILITIES` 與 `QuestCatalog.FrontServedCapabilities` 仍是 guild-join、scene-zone-move、hand-over、cutscene。開放方式是前端在記憶體內、只對名單任務、只在該任務**每一個**未開放能力的開關都開著時，把那些能力從該場的任務副本移除（記在 `stationTrial`），並解除對應步驟的 `scenesBlocked`。trial 檔保留原本的 capabilities，所以規則端的 `Reachable` 與過渡技能鎖不變。需要 `OF_SCENES_NEW=1`。

試驗名單 `data/original-client/quests/station-trial.json`（`work/e26/tools/build_station_trials.py` 產生，支援 `--check`）：

| 任務 | 站 | 能力 | 在 playable.json | 內容（MEASURED-static） |
| --- | --- | --- | --- | --- |
| 66079 海詞石窟的潛伏者 | 利姆薩 5 | eobj-interact、quest-battle | 是 | 物件「海詞石碑」2001582（134，實例 4081044）場景 3＝QB 35 詢問 |
| 65913 蒼月茸的威脅 | 格里達尼亞 12 | eobj-interact | 否（trial） | 四個「蒼月茸」2000748–751（148），UI8AL 4，`EVENT_ACTION_SEARCH`＝1 |
| 65915 潛入牧場的黑影 | 格里達尼亞 13 | eobj-interact | 否（trial） | 「陌生的皮袋」2000689 完成 seq 2；「篝火的殘跡」只播場景 |
| 66003 芳香的陸上勇者 | 利姆薩 8 | eobj-interact | 否（trial） | 三個「潮濕的黑土」2001237–39（134），UI8AH 3 |
| 69389 其名為屈伊伯龍男爵 | 烏爾達哈 15 | event-enemies | 否（trial） | K1「屈伊伯龍男爵三世」BNpcName 328，Level 4142933（141） |
| 65938 土地的希望 | 利姆薩 12 | event-enemies | 否（trial） | K1「海岸蛞蝓」BNpcName 962，Level 3927183（134） |
| 65951 不見蹤影的造船師 | 利姆薩 16 | event-enemies（另需 `OF_QUEST_ALLOW_HANDOVER=1`） | 否（trial） | K1「盧恩族拍岸手」BNpcName 570，Level 3781826（135），seq 2 |
| 69393 輕快的問候 | （非站內，表情試點） | emote | 是 | 表情 11 對 1000563／1000576／1000587（152），UI8AL 3 |

名單的 `notListed` 記錄 12 個沒有納入的站內任務與原因（65981、65711、69391、65665、65917、66002、66005、65939、66086、65843、65856、66039）；細節在 stations-codex-requests.md。trial 任務的安裝沿用 E26-testplay 的 `OF_QUEST_TRIAL`。

### 改動的既有檔案（全部是有條件的掛點）

| 檔案 | 改動 |
| --- | --- |
| work/original-client-run/event_flow.py | ＋10 行，都不在 355–365 的能力清單區：有防護的 `import station_flow as stn`；`on_talk` 兩處（`resolve_target` 回 None 且開關開著才解析物件；解析為物件且開關開著才改路由）；`_scene_apply` 一處（只有場次帶 `eobj` 才改寫規則操作）。`scene_interaction` 沒有動 |
| work/original-client-run/bridge_front.py | 有防護的 import；`_events_build` 兩處（`stn.any_on()` 才套用名單、才掛計時與記錄）；`_events_spawn` 一處（兩個開關都開才送物件）；CT 500 一行（開關開著才換目標） |
| src/Reimagined.OriginalFront/QuestHost.cs | 新增 `StationEventEnemies`（bool）與 `StationBattleEnter`（委派）兩個實例成員，預設 false／null；四處 `EventEnemiesEnabled` 改成 `EventEnemiesOn`（＝原靜態屬性 或 實例旗標）；新增一個 `"battle-enter" when StationBattleEnter is not null` 分支。沒有引用 StationTrial 型別（Quests／IntroTour／QuestRange 的檢查專案直接編入 QuestHost.cs） |
| src/Reimagined.OriginalFront/Program.cs | `Main` 一行 `bridge.StationSwitches = StationTrial.FromEnvironment();`（環境變數只在這裡讀，自我測試的 Bridge 不經過這裡，保持 Off）；Bridge 一個屬性；建立 QuestHost 之後一段 `if (StationSwitches.Any) {...}` |
| work/e14/run-suites.sh | `unset` 一行（七個開關）；建置清單加 `StationTrial`；執行一行 |

沒有動 Codex 接下來會改的檔案：`ClientQuests.cs`、`tests/Reimagined.Quests.Checks/Program.cs`、`test_event_flow.py`、`test_scene_flow.py`、`scene_flow.py`、`SUPPORTED_CAPABILITIES` 的字面區、`FrontServedCapabilities`。

新檔：`work/original-client-run/station_flow.py`、`work/original-client-run/test_station_flow.py`、`src/Reimagined.OriginalFront/StationTrial.cs`、`tests/Reimagined.StationTrial.Checks/`、`work/e26/tools/build_station_trials.py`、`data/original-client/quests/station-trial.json`、`data/original-client/quests/trial/{65913,65915,65938,65951,66003,69389}.json`。

### 檢查

| 檢查 | 結果 |
| --- | --- |
| work/original-client-run/test_station_flow.py（新）：資料與產生器一致、能力清單未變；開關解析；關閉等同（四種環境）；開放條件（66079 要兩個開關、名單外的 quest-battle 任務不受影響、沒有 `OF_SCENES_NEW` 不生效、等級與前置仍檢查、65951 另需交付開關）；65913 四個物件的完整流程、拒絕、型別位元組、別的物件、任務未進行、非任務事件、NPC 仍走 NPC；65915 非完成物件；Level 列後備；伺服器生成的物件；物件生成子開關；66079 詢問（沒開關、是／否／空回傳／中止、prompt 拒絕、aid-win 前進）；施法條封包位元組、指定列、沒有定義不送、真實計時器、流程消失後不送；表情目標四種情況；K1 敵人的 NpcSpawn 與一般怪逐位元組相同、記入；例外不會讓事件卡住 | 92／92 |
| tests/Reimagined.StationTrial.Checks（新）：開關解析；環境變數只在 `Main` 讀；能力清單、目錄、`Reachable`、過渡技能鎖不變；關閉時 `battle-enter`＝unknown-op、沒有生成與記入、`abandon`＝unknown-op；開啟時 65938／69389／65951 的生成身分（Level 列、BNpcName、TC 名稱）與記入、同名野怪不算、同一擊殺不重複；開關不影響其他任務與操作；65913／65915／66003 的物件規則流程；prompt 模式；aid-win；NPC 詢問（合成任務）；69393 表情記入 | 11／11 |
| work/e26/tools/build_station_trials.py --check | 7 個檔案都是最新 |
| tools/claude/check_capabilities.py | OK：兩份清單相同（4 項能力），沒有改動 |
| 自我測試（Reimagined.OriginalFront --self-test）在 shell 匯出六個開關的情況下執行 | SELFTEST 125／125、exit 0，輸出沒有 `STATION TRIAL` 行（與整套裡沒有開關的那次相同：125／125）。記錄：work/e26/w-stations-dev/selftest-switches-exported.log |
| 整套 `sh work/e14/run-suites.sh work/e26/w-stations all`（腳本會 `unset` 七個開關） | .NET 21 項全部 exit 0（原 20 項＋StationTrial；含自我測試 125／125；Runs 這次 exit 0）；前端 48 項（46 個測試檔＋2 個資料檢查）中 46 項 exit 0，失敗的只有 test_store_host.py 與 test_store_overlay.py（既有基準失敗）。 |

沒有執行 tools/job_audit/check_enemy_names.py：沒有改動怪物生成來源；K1 的名稱來自既有任務定義（definitions-e25d.json 的 eventEnemy），本階段只是讓既有的生成路徑在開關下啟用。

關閉等同的證明：

- 前端：四種環境（預設、`OF_SCENES_NEW=1`、再加只有施法條與生成子開關、再加 `OF_QUEST_BATTLE=1` 這個無效值）下，重播物件目標的 Talk 766（型別 1 與 0）、發任務 NPC 的 766、非任務事件編號、CT 500 表情（有／無目標）、生成路徑、`quest-update`、`battle-enter` 的拒絕回覆，比較「模組存在」與「`bridge_front.stn = event_flow.stn = None`」的封包（逐位元組）、規則訊息與記錄行，完全相同；沒有 `quest-op`、沒有 EventPlay。
- 規則端：開關都關時 `battle-enter` 與 `abandon` 回 unknown-op、K1 步驟沒有生成也不記入（與之前相同）；`Switches.Off` 時不建立 StationTrial、不輸出任何一行。靜態屬性 `EventEnemiesEnabled` 沒有改。

### 已知缺口

- **沒有任務戰鬥**：不進場、不戰鬥。原野內改編戰鬥沒有做（敵人名稱只有參考等級的候選，不符怪物命名規範；沒有等級來源；QB 15、29 沒有起點）；副本式進場全是 OPEN。`aid-win` 只是跳過戰鬥的測試輔助，不能當成通關。66079 戰鬥後的場景 4 不播。
- 物件點擊的載體、詢問的回傳值、施法條封包、表情目標形式、ObjectSpawn 的數值全部 INFERRED，要靠 work/e26/live/stations.md 的四場實機回答。C2S 994 沒有路由。
- 施法條不處理移動中斷；秒數不是資料值。
- 生成的任務物件不會在步驟結束時移除；與既有的 `OF_NPC_SPAWN`＋`OF_NPC_EOBJ` 批次同時開時，已由批次送出的物件不重複送。
- K1 敵人在步驟一開始就出現（原版多半要先調查物件）；65951 的 seq 2 有三個物件目標，規則端擊殺後即前進。開 `OF_QUEST_EVENT_ENEMIES` 同時開放 `abandon` 操作（既有條件）。
- 任務擺放的一般怪（65917、65939 的 spawn-groups 列）沒有做，屬規則端。
- 回報時交付任務道具（事件道具）沒有資料；表情後 NPC 的回應場景沒有接。
- trial 任務接下或完成後留在存檔；關掉 `OF_QUEST_TRIAL` 後規則端不認得（E26-testplay 的既有限制）。
- 產生器的 `--check` 依賴 playable.json、definitions-e25d.json、scenes 與 npcs 資料；這些檔案變動後要重新產生：`work/original-client-study/venv/Scripts/python.exe -B work/e26/tools/build_station_trials.py`。

## E26-duty

**E26-fix 更正**：下文「開場區不能登記副本／不能用 `travel to`」兩個防護，現在要同時開 `OF_OPENING=1` 與新開關 `OF_OPENING_NO_EXIT=1` 才生效；只開 `OF_OPENING=1` 時行為與 c7c326c 相同。見文末「E26-fix」。

副本的封包側與開場區缺口。規格與評審：work/e26/specs/duty-packets.md（評審的更正優先）。實機步驟：work/e26/live/duty.md。
**只有工程檢查，沒有任何一項在遊戲裡跑過。** 代理人沒有啟動遊戲、前端或規則端，沒有送出輸入。
標記：MEASURED-static＝讀本機資料或既有的 exe 筆記得到；INFERRED＝推論或參考等級；OPEN＝未知，要靠實機回答；implementation_choice＝本專案的做法。

前提更正：規格與評審寫的行號是舊的（旅行委派在 Program.cs:239、`_duty_zone_in` 在 bridge_front.py 2430 附近）；本階段每一處都以文字定位。工作指示說 main 在 c7c326c 且樹是乾淨的，實際上 HEAD 是 ce3589b，E26 前幾個階段的改動都還沒提交；評審說 DutyHost.cs 與 Duty.Checks/Program.cs 有 Codex 未提交的改動，現在已經提交。

### 做了什麼

| 項目 | 開關（預設全關） | 做法 | 標記 |
| --- | --- | --- | --- |
| 評審指出的建置問題 | — | 規格要 DutyHost 引用 `TravelHost.OpeningRefusal`，但 tests/Reimagined.Duty.Checks 只編入 DutyHost.cs，沒有 TravelHost.cs，會建置失敗。改成 DutyHost 自己的常數 `DutyHost.OpeningRefusal`（"opening-territory"），自我測試檢查兩個常數相同 | MEASURED-static |
| 開場區不能登記副本 | `OF_OPENING=1`（既有開關，規則端） | DutyHost 新增 `Func<bool>? InOpening`（預設 null＝不變）。`register` 在查到副本之後、建立場次之前檢查，拒絕理由 `opening-territory`。一個檢查同時擋住客戶端操作、之後的任務搜尋器路徑與測試輔助 `duty start`（`skipUnlock` 不會跳過）。Bridge 只在 `openingOn` 時接上 `() => IsOpeningTerritory(territory)`，不呼叫 DutyWho | implementation_choice（規則 opening-no-exit-v1 的延伸） |
| 開場區不能用 `travel to` | `OF_OPENING=1`；例外 `OF_OPENING_TESTAID_EXIT=1`（每次呼叫時讀） | TravelTestAid 的 `to` 開頭加一個檢查：所在區是開場區就回一行 `travel to <區> refused in the opening territory <區>: opening-territory (test aid; set OF_OPENING_TESTAID_EXIT=1 to use it as a rescue)`。設了例外開關才照舊移動（保留 E26-opening 記錄的救援用途）。Program.cs:239 的旅行委派沒有動；新的私有方法 `IsOpeningTerritory` 重複同一個判斷 | implementation_choice |
| 副本名稱空白：PlayerSpawn 帶導演編號 | `OF_DUTY_WIRE=spawnid`（前端，需 `OF_DUTY=1`） | 副本換區的 PlayerSpawn 在 CommonSpawn+0x40 送導演 handler（(0x8003<<16)｜InstanceContent 列，沙斯塔夏＝0x80030004）。InitZone 不變。handler 只對這一次換區有效：下一次換區與斷線都會從伺服器的角色資料移除，所以回城與重登的 PlayerSpawn 是 0。查不到副本檔時照常進場、送 0 | 寫入條件（LocalPlayer+0xF4＝handler 時才寫入全域參數 55）MEASURED-static（work/e26/ref/duty.md 第 2 節）；「PlayerSpawn +0x40 就是那個欄位」INFERRED（本機 Kawari 副本的欄位順序相符，客戶端側沒有重讀） |
| ACS 100 的時機 | `OF_DUTY_WIRE=acs-late`（前端） | InitDirector 改在副本的 PlayerSpawn 之後送（原本緊接 InitZone）。兩個送出點在同一把鎖下只會有一個送：建立導演時 PlayerSpawn 已經送過就立刻送，否則等 after_spawn | 需不需要是 OPEN（findings.md 說客戶端會排隊）；順序 INFERRED |
| CT 819（客戶端自己的「退出任務」） | — | 處理早就有（E20：副本內收到 819 → 規則 `duty-op leave mode=alone`，p1 已記錄）。本階段只補：兩處註解由「p1 意義未知」改為「p1＝forced，介面確認送 0」（MEASURED-static，duty.md 第 1 節），並加上 p1＝0、p1＝1、不在副本三種情況的檢查 | 從來沒有在實機收到過（沒人按過那個按鈕）：OPEN |
| 任務搜尋器：只記錄 | `OF_DUTY_WIRE=finder-log` | 解析並記錄 C2S 330／635／797／929（欄位與原始位元組），不送任何東西 | opcode 與位移 MEASURED-static，沒有任何實機封包 |
| 任務搜尋器：最小路徑 | `OF_DUTY_WIRE=finder` | 330 → 取 +0x1A 第一個非零 CFC → 規則 `duty-op register`（ctx 0x4446，用來和 `duty start` 的 ctx 0 區分）→ 規則回 `ready` → 送 S2C 871 {state 1, ClassJob, 設定, +0x13 bit0, CFC} 再送 388 {type 3, CFC} → 等待。`enter` 結果不攔截，走既有的進場路徑 | 871／388 的位移 MEASURED-static、欄位名稱 INFERRED；數值 1→3 是參考資料（Kawari 國際版）的順序，可用 `OF_DUTY_FINDER_STATES=a,b[,c]` 改 |
| 等待怎麼結束 | `finder-auto`、`finder-929`、`finder-797`（都要搭配 `finder`） | `finder-auto`：收到 `ready` 立刻 commence（不等客戶端）。`finder-929`：等待中收到 929 視為出發。`finder-797`：等待中收到 797 視為取消。後兩個預設關，因為 797 可能是客戶端收到 871 後自己送的、929 有四個未命名的呼叫點 | 929／797 的意義 INFERRED |
| 登記後沒進場的狀態 | （`finder` 內建） | 規則端的 withdraw 沒有階段檢查，所以前端只在「登記中／等待中」送 withdraw：逾時（`OF_DUTY_FINDER_TIMEOUT_S`，預設 45 秒）、任何不是進副本的換區、斷線。送出 withdraw 時就重設本地狀態（換區中規則端的回覆會被前端丟掉）。已送 commence 之後不再 withdraw。等待中用 `duty start` 會直接進這一筆登記 | implementation_choice |

沒有做（與規格不同之處）：

- `forced` 代號沒有做（評審：規則端的 `timeout` 是它自己逾時放棄用的字，混用會讓記錄分不清；價值低）。CT 819 一律送 `mode=alone`，p1 只記錄。
- `finder-unlock` 代號沒有做（評審：前端沒有已解鎖清單，原設計不成立）。既有的測試輔助 `director clearflag` 可以對目前的導演送 ACS 130＋131，足夠做那個實驗；客戶端把「副本已解鎖」存在哪裡仍是 OPEN。
- S2C 120（清空佇列狀態）沒有送：長度未知。取消或被拒時送的是 871 state 0（INFERRED）。
- .NET 檢查沒有放在 tests/Reimagined.Duty.Checks（評審：該專案是頂層敘述，`travel to` 只能從自我測試碰到）。全部放在新檔 src/Reimagined.OriginalFront/DutyOpeningChecks.cs，SelfTest.Run 多一行呼叫；Duty.Checks/Program.cs 沒有動。

### 改動的既有檔案（全部是有條件的掛點）

| 檔案 | 改動 |
| --- | --- |
| src/Reimagined.OriginalFront/DutyHost.cs | ＋7 行：`InOpening` 屬性、`OpeningRefusal` 常數、`register` 內一行檢查 |
| src/Reimagined.OriginalFront/Program.cs | ＋8 行：建立 dutyHost 後一行 `if (openingOn) dutyHost.InOpening = ...`；私有方法 `IsOpeningTerritory`；`travel to` 開頭一行檢查；SelfTest.Run 一行呼叫 |
| work/original-client-run/zone_c.py | 1 行：PlayerSpawn 的 director 由常數 0 改成 `c.get('director', 0)`（鍵不存在時位元組相同） |
| work/original-client-run/bridge_front.py | ＋11 行：有防護的 `import duty_wire as dwr`；after_spawn、close、on_client_ipc、r_duty_result、_duty_zone_in（兩處）、zone_change 各一行 `if dwr is not None ...`；一行註解更正 |
| work/original-client-run/duty_director.py | 1 行註解（CT 819 的 p1） |
| work/e14/run-suites.sh | `unset OF_DUTY_WIRE OF_DUTY_FINDER_STATES OF_DUTY_FINDER_TIMEOUT_S OF_OPENING_TESTAID_EXIT` 一行 |

沒有動 Codex 接下來會改的檔案（ClientQuests.cs、Quests.Checks/Program.cs、test_event_flow.py、test_scene_flow.py、scene_flow.py、event_flow.py 的能力清單區、FrontServedCapabilities），也沒有動 duty_flow.py（test_duty_flow 要求至少 8 個 unknown 步驟）。

新檔：work/original-client-run/duty_wire.py、duty_finder.py、duty_test_kit.py（兩個測試共用的假連線，不是測試）、test_duty_wire.py、test_duty_finder.py；src/Reimagined.OriginalFront/DutyOpeningChecks.cs。

### 檢查

| 檢查 | 結果 |
| --- | --- |
| work/original-client-run/test_duty_wire.py（新）：代號解析；關閉等同（四種環境）；`p_player_spawn` 只差 4 個位元組；spawnid（三次 PlayerSpawn 為 0／handler／0、整段重播只有一個封包不同、重生路徑、斷線後重登為 0、缺副本檔、掛點不丟例外、未知代號）；acs-late（InitZone 後不送、PlayerSpawn 後恰好一個、重生不重送、801→834 與 commence 照舊、866 早到的競爭、進場前離開、斷線、與 spawnid 併用）；CT 819 三種情況；掛點行存在 | 34／34 |
| work/original-client-run/test_duty_finder.py（新）：330／797／929／635 解析、871／388 建構（長度、位移、其餘為 0）、預設值與覆寫、opcode 不與既有集合衝突；沒有代號時四個操作碼與結果都不動作；finder-log 只記錄；finder（330→一個 register、ready→871 再 388、929／797 只記錄、`enter` 不攔截、ctx 0 不處理、拒絕、過期的 ready）；finder-929、finder-797、finder-auto；逾時、換區、斷線的 withdraw 與「已 commence 不 withdraw」 | 46／46 |
| 自我測試新增 E26-duty 一組（DutyOpeningChecks.cs）：兩個常數相同；`InOpening` 為 null 時照舊登記；為 true 時拒絕且沒有場次（含 skipUnlock）；離開開場區後照常；登記後 withdraw，下一次登記被接受；182 內 `duty start 4`、客戶端 register、三種 `travel to` 都被拒且沒有換區；例外開關 =0 仍拒絕、=1 放行；到 130 後兩個檢查都不觸發、`duty start 4` 進沙斯塔夏；`OF_OPENING` 關閉時照舊 | 11 項，自我測試 136／136（原 125） |
| 自我測試在 shell 匯出 `OF_OPENING_TESTAID_EXIT=1` 的情況下執行 | 136／136（work/e26/w-duty-dev/selftest.log） |
| 既有的九個前端測試在 shell 匯出 `OF_DUTY_WIRE=spawnid,acs-late,finder` 的情況下執行（test_duty_director、test_duty_front、test_duty_flow、test_duty_sastasha、test_zone_c、test_world_e19、test_opening 與兩個新測試） | 全部 exit 0 |
| tests/Reimagined.Duty.Checks（未改，確認 DutyHost.cs 仍可單獨編入） | 11／11 |
| tools/claude/check_capabilities.py | OK：兩份清單相同（4 項能力），沒有改動 |
| 整套 `sh work/e14/run-suites.sh work/e26/w-duty all` | .NET 21 項全部 exit 0（含自我測試 136／136、Duty 11／11）；前端 50 項（48 個測試檔＋2 個資料檢查）中 48 項 exit 0，失敗的只有 test_store_host.py 與 test_store_overlay.py（既有基準失敗）。test_duty_wire.py 34／34、test_duty_finder.py 46／46。記錄：work/e26/w-duty/logs/summary.txt |

沒有執行 tools/job_audit/check_enemy_names.py：沒有改動怪物生成來源。

關閉等同的證明：

- 前端：在 `OF_DUTY=1` 不設 `OF_DUTY_WIRE`、設成空字串、只設子代號（沒有 finder／finder-log）、以及 `OF_DUTY` 沒開但設了代號，這四種環境下重播同一段流程（原野換區、兩種 ctx 的副本結果、四個任務搜尋器操作碼、進副本、PlayerSpawn、CT 801、FinishZoning、CT 819 兩次、離開、回程換區、斷線），比較「模組存在」與「`bridge_front.dwr = None`」的封包（逐位元組）、規則訊息、記錄行與角色資料，完全相同。重播時關掉沙斯塔夏導演（`OF_DUTY_DIRECTOR=0`），因為它會隨機抽珊瑚顏色，兩次重播本來就不同。
- 規則端：`InOpening` 預設 null；`IsOpeningTerritory` 在 `OF_OPENING` 關閉時恆為 false（沒有 Kind 為 opening 的地圖）。`OF_OPENING_TESTAID_EXIT` 只在「開關開著且人在開場區」時才會被讀到。

### 已知缺口與 OPEN

- **OPEN（第一個要回答）**：任務搜尋器視窗能不能從主選單打開（可能被 PlayerSetup 的解鎖連結擋住，現在只送連結 1 與 4），打開時客戶端會送哪些沒人處理的操作碼。打不開或清單裡沒有副本的話，330 永遠不會來，`finder` 無從驗起。
- OPEN：客戶端把「副本已解鎖」存在哪裡；871／388 的 state／type 正確值；388 會不會開「任務已就緒」視窗；按「出發」或「取消」時客戶端送什麼（929 是候選）；+0x13 bit0 的意義（會印 LogMessage 7480）；換區後佇列狀態是否乾淨（InitZone +0x12 哪個位元會重設佇列狀態沒有讀清楚，現在副本只送 0x80）；S2C 120 與 196 的版面。
- OPEN：`spawnid` 會不會讓聊天行帶出副本名稱；PlayerSpawn +0x40 非零對隊伍列、目標選取、進場說明有沒有副作用。第一場只能開 `spawnid` 一個代號，否則結果無法歸因。
- `acs-late` 的風險：如果客戶端在 PlayerSpawn 之前就送 FinishZoning，前端的「FinishZoning 時導演已初始化」條件不成立，會跳過進場說明與開始計時。順序 866 → PlayerSpawn → FinishZoning 是 INFERRED。
- 登記時記下的出發點在等待期間可能過時（玩家在同一區走動）；換區會 withdraw，所以最多差同區內的距離。
- 規則端的 `commence answer=withdraw` 沒有階段檢查（既有行為，未改）；由前端只在登記中／等待中送出來避開。
- 隨機任務（635）沒有規則模型，只記錄。任務戰鬥導演（0x8006）需要同樣的 PlayerSpawn 欄位與 CT 808 的放棄，不在本階段。
- `OF_OPENING` 關閉的場次裡，存檔在開場區的角色仍然可以移動並存到別處（E26-opening 已記錄），本階段沒有處理。
- 影響既有步驟：開著 `OF_OPENING=1` 且人在 181／182／183 時，work/e26/live/ranges.md 與 stations.md 裡的 `travel to ...` 會被拒絕，要加 `OF_OPENING_TESTAID_EXIT=1`（那兩份步驟本身沒有要求開 `OF_OPENING`）。
- OPEN（不在本階段的改動範圍，只記錄）：寫自我測試時的第一版情境裡，同一個存檔資料夾先有一個角色在副本內結束場次，再以 `OF_OPENING=1` 新建第二個角色（落在 182、沒有送 ready），接著 `OF_OPENING` 關閉、`OF_DUTY=1` 重新選它，規則端記的是 `CHARAMAKE selected dc-off THM Lv1 territory 140 at (0.00,0.00,0.00) existing`，不是 E26-opening 記錄的「這一場進主城同一點」。既有的 E26-opening 還原檢查仍然通過，所以差別在這個情境的某個條件（原因未查）。該情境已從檢查移除。實機上請不要把 E 場的開場區角色帶進只開 `OF_DUTY=1` 的場次。
- 重播提醒：DutyHost.cs、Program.cs 的新行與 Codex 的修補鏈沒有文字重疊，但會讓行號位移；apply-order 重播時以文字定位。

## E26-hittiming

命中後 HP 落下的時間、落下時的確認封包、怪物讀條長度。規格與評審：work/e26/specs/combat-timing.md（評審的更正優先）。實機步驟：work/e26/live/hittiming.md。
**只有工程檢查，沒有任何一項在遊戲裡跑過。** 代理人沒有啟動遊戲、前端或規則端，沒有送出輸入。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論或參考等級；OPEN＝未知，要靠實機回答；implementation_choice＝本專案的做法。

前提更正：工作指示說 main 在 c7c326c 且樹是乾淨的；實際 HEAD 是 e324d3a，E26 前幾個階段的改動都還沒提交（bridge_front.py 開始時已有 88 行未提交的差異）。規格的行號是舊的，每一處都以文字定位。

### 做了什麼

三個彼此獨立的開關，全部只有前端讀（hit_timing.py 匯入時讀一次，與既有的 `OF_HIT_DELAY_S` 相同），預設全關。分開是因為三者的依據不同（本機資料／OPEN／INFERRED），實機出問題時才分得出是哪一個。

| 項目 | 開關 | 做法 | 標記 |
| --- | --- | --- | --- |
| 每個技能自己的命中延遲 | `OF_HIT_TMB=1`；`OF_HIT_TMB_CAP_S`（2.0）、`OF_HIT_TMB_MIN_S`（0.10） | 命中的 HP 由「Effect 送出後固定 0.6 秒」改成「該技能 TMB 的 C011 幀數 ÷ 30」，夾在上下限內。表裡沒有的技能、幀數 0 的技能照舊用 `OF_HIT_DELAY_S` | 幀數與 30 fps：MEASURED-static。「C011＝用戶端顯示傷害數字的時刻，從收到 Effect 起算」：INFERRED。本機玩家自己的瞬發技是從請求還是從 Effect 起算：OPEN |
| 命中延遲表 | — | data/original-client/action-hit-frames.json，127 列，由 tools/original-client/build_action_hit_frames.py 從本機轉換快取產生。每列有技能編號、TC 名稱、TMB 遊戲路徑、本機原始檔路徑、sha256、C011 幀數、秒數。產生器只讀 state/conversion-cache/vfx/actions/presentation.json 與它列出的原始檔，逐檔核對 sha256，並要求每個 TMB 恰好一個 C011（否則失敗，不會默默取第一個）。**沒有讀安裝資料夾，也沒有讀未驗證的參考資料夾** | MEASURED-static |
| 命中確認封包 | `OF_HIT_RESULT=1` | HP 真正送出時，在 UpdateHpMpTp **之前**多送 EffectResultBasic（opcode 280，24 位元組：+0 筆數 1、+4 該 Effect 的全域序號、+8 目標 actor id、+0xc HP、+0x10 目標索引 0；IPC 來源＝被打的角色）。每個帶數值的 Effect 一個。透過 `self.c.ipc(..., opcode=280, src=...)` 送，沒有改 opcode 表 | **整個封包 INFERRED，從未在實機出現過**。版面取自 work/e26/ref/combat-timing.md 對本機 exe 的靜態筆記（本階段沒有重新反組譯）；+8＝actor id 是社群格式（handler 不讀）；目標索引 0 是假設。用戶端收不收、畫面上有沒有東西在等它：OPEN |
| 診斷模式 | `OF_HIT_RESULT=2` | 只對怪物：確實送出 280 時，省略那一個 UpdateHpMpTp。用來回答「280 自己會不會動血條」。一般 HP、持續傷害、文字傷害（沒有 280）仍送 UpdateHpMpTp；倒地仍送 UpdateHpMpTp(0) | 同上 |
| 怪物讀條 | `OF_MOB_CASTBAR=1`；`OF_MOB_CASTBAR_CUT_S`（0.3） | 敵方 ActorCast 的秒數送「規則秒數 − 0.3」，判定時間不變。只在「規則秒數＝data/original-client/monster-skills.json 的表定讀條（差 ≤ 0.05 秒）且 ≥ 0.5 秒」時才減；隊友與玩家的讀條不變。`MOBCAST` 記錄仍印規則秒數，另有一行 `MOBCASTBAR` | INFERRED（國際版 ACT 紀錄，work/e26/ref/monsters.md；沒有 TC 實測）。0.5 秒下限是 implementation_choice |

評審列出的開啟狀態缺陷，處理如下：

| 評審指出 | 處理 |
| --- | --- |
| 280 會在沒有 HP 封包的情況下送出（等待復活、原生倒地、分段復活） | 280 改在 `_apply_hp` 裡三個真正送 UpdateHpMpTp 的位置前面送；那幾條提早返回的路徑根本到不了。檢查：玩家「等待復活」「原生倒地」兩種情況都沒有 280 |
| 同一目標兩個不同批次的命中，會在第一次放行時全部用同一個 HP 確認 | 每筆扣住的 HP 蓋上「該目標的世代編號」，每個 Effect 記在它所屬的那一筆上；放行時只確認屬於這一筆的。檢查：兩批命中依序得到 280(101, 900)、HP 900、280(102, 800)、HP 800 |
| 文字傷害（沒有 Effect、數字已立刻顯示）會被套上技能的 TMB 延遲 | `_note_hit` 多一個預設為 False 的參數，`_hit_text_only` 傳 True；文字傷害維持 `OF_HIT_DELAY_S`。檢查：戰女神之怒的文字傷害 HP 在 0.6 秒而不是 1.43 秒 |
| 只開 `OF_HIT_TMB` 時，玩家當目標（Effect 先到、HP 後到）會退回 0.6 秒 | 命中的編號與送出時間在 `OF_HIT_TMB` 自己的路徑就記錄，不依賴 `OF_HIT_RESULT`。檢查：不開 RESULT 時玩家被打的 HP 落在技能延遲 |
| 同一批次兩個 Effect 打同一目標時，HP 會落在「最後一個命中者」的延遲（火焰＋先鋒劍會在 0.47 秒一起扣） | 同一筆 HP 取各 Effect 落點的**最大值**，只會往後不會往前。檢查：兩種順序都落在 0.87 秒 |
| Program.cs 的改動沒有檢查、且與實機觀察的說法矛盾 | **沒有改 Program.cs，本階段沒有任何 .NET 改動。** 屍體停留時間因此是 3.6 − 延遲 秒（上限 2.0 秒的技能為 1.6 秒）；實機步驟已照這個數字寫 |
| `OF_HIT_DELAY_S=0` 會讓 `OF_HIT_TMB` 無聲失效 | 沒有改這個行為（0 仍代表 E24 之前的舊行為）；hit_timing.py 的說明與實機步驟都寫明：此時 `OF_HIT_TMB` 與 `OF_HIT_RESULT` 都不生效 |
| 新狀態沒有清除 | 所有新狀態放在連線的單一屬性 `ht`；`r_despawn` 與換區重設的既有清單各加一個鍵（屬性不存在時無作用） |
| 產生器用位元組搜尋取第一個 C011 | 改成要求恰好一個，否則失敗（127 個目前都符合） |
| 怪物技能沒有涵蓋 | 已記錄：怪物技能表 152 個技能編號中只有 6 個（9、20、97、100、101、364）在表內。presentation.json 的 `enemyAttacks` 32 筆，13 筆有 sourceActionId 且都已在 127 列內，19 筆沒有編號 |
| 「1,652 個路徑」不是矛盾 | 同意：那是參考資料路徑數，不是本機檔案數，本階段沒有重跑。只有 presentation.json 的 127 個技能能由本機資料重現，也只有它們進資料檔 |
| 讀條 −0.3 是對 Action 表的讀條定義的 | 前端只在「規則秒數等於 monster-skills.json 的 castSeconds」時才減。靜態檢查：monster-skills.json 的 castSeconds 與 work/e24/mob-action-join.json 記錄的 TC Action 表值逐列相同。**限制**：monster-skills.json 本來就是由那份 join 檔產生的，所以這只證明兩者沒有漂移，不是獨立的表值證據 |

另外兩點是實作時加的：

- 自動攻擊重試期間，既有程式會把扣住的 HP 往後推（`_push_hp`）。隊友的短延遲命中不會把它拉回來（保留被推過的時間當下限）。檢查：重試中隊友的 0.47 秒命中不會讓 HP 早於文字傷害。
- 280 送不出去（例外）時只記一行 `ERB ... not sent`，後面的 UpdateHpMpTp 照送。

### 改動的既有檔案（全部是有條件的掛點）

| 檔案 | 改動 |
| --- | --- |
| work/original-client-run/bridge_front.py | 15 處差異、淨增 10 行：`import hit_timing as ht`；`r_hp` 的延遲運算式；`_hp_release` 與 `r_death` 的倒地時間運算式；`_apply_hp` 三個送出點前各一行；`_apply_death` 一行；`r_cast` 兩個 ActorCast 的秒數運算式；`_note_hit`（多一個預設參數，原本兩行移到 else 分支，記錄行印變數 d）；`_hit_text_only` 傳 True；`r_despawn` 與換區重設的鍵清單各加 `'ht'`。每個呼叫都在 `if ht.ACTIVE／ON／RESULT／CASTBAR` 之後，else 分支是原本的運算式 |
| work/e14/run-suites.sh | `unset OF_HIT_TMB OF_HIT_TMB_CAP_S OF_HIT_TMB_MIN_S OF_HIT_RESULT OF_MOB_CASTBAR OF_MOB_CASTBAR_CUT_S` 一行 |

沒有動：Program.cs 與任何 .NET 檔、e3_exp.py、zone_c.py、opcode 表、Codex 接下來會改的檔案（ClientQuests.cs、Quests.Checks/Program.cs、test_event_flow.py、test_scene_flow.py、scene_flow.py、event_flow.py 的能力清單區、FrontServedCapabilities）、test_e24_timing.py、work/e24/tools/hit_timing_gate.py。

新檔：

| 檔案 | 內容 |
| --- | --- |
| work/original-client-run/hit_timing.py | 三個開關的全部邏輯。開關全關時 bridge_front 不會呼叫它、不讀任何檔、不在連線上建立任何屬性 |
| work/original-client-run/hit_timing_kit.py | 測試用：假時鐘、假 Timer、記錄用的假連線，以及 20 個情境的關閉腳本（不是測試檔） |
| work/original-client-run/hit_timing_golden.py | 關閉狀態的基準（自動產生）。**與規格不同**：規格寫 golden/hit-timing-off.json，但 `/work/**/*.json` 與 `*.txt` 被 .gitignore 排除，所以存成 .py |
| work/original-client-run/test_hit_timing.py | 新檢查（run-suites.sh 以 `test_*.py` 自動收錄，不需另外登記） |
| data/original-client/action-hit-frames.json、tools/original-client/build_action_hit_frames.py | 資料與產生器（`--check` 會在記憶體重產並比對） |
| work/e26/tools/hit_timing_gate2.py | 記錄閘門：延遲取自每一行 `HIT ... HP due +X s`（舊閘門只接受單一延遲），並配對 `ERB` 行與放行的 HP |
| work/e26/live/hittiming.md | 實機步驟 |

### 檢查

| 檢查 | 結果 |
| --- | --- |
| test_hit_timing.py（新，假時鐘，不開連線） | 93／93 |
| 其中「關閉等同」 | 20 個情境、144 筆記錄（每個封包的名稱、內容位元組、來源角色、opcode、每一行記錄、順序與時間）與基準完全相同；hit_timing 沒有開任何檔；20 個假連線上都沒有 `ht` 屬性或世代戳記；bridge_front.py 裡 11 處 `ht.` 呼叫全部在開關判斷之後；另以子行程確認環境變數未設時三個旗標為關、只有值恰為 1（RESULT 另有 2）才開、匯入時不讀檔。開啟狀態跑完後再重播一次，仍與基準相同 |
| 其中「RESULT=1 是純增加」 | 整份 20 情境腳本只開 `OF_HIT_RESULT=1` 重播，去掉 280 封包與 `ERB` 記錄行後與基準完全相同 |
| 其中「CASTBAR=1 只動敵方 ActorCast」 | 19 個情境與基準相同；`casts` 情境只有符合條件的那一筆敵方讀條不同 |
| 其中資料 | 127 列；抽查 141＝26、142＝21、144＝27、119＝30、121＝30、9＝14、152＝34、21＝43、45＝45、139＝60、97＝40、158＝0、7561＝0、204＝108、205＝131；沒有 7、8；產生器 `--check` 乾淨；每列 sha256 與清單及磁碟上的原始檔相同（state/conversion-cache 不在時這三項會略過並印 SKIP） |
| 其中 `OF_HIT_TMB=1` | 先鋒劍 0.47 秒（比 0.6 早，證明可以往前）、戰女神之怒 1.43 秒、表外技能與幀數 0 與技能 7 為 0.6 秒、上限 2.0（神聖、極限技）、上下限開關；玩家當目標（不開 RESULT）；玩家同批次被兩下打中取較晚；先長後短不超車、先短後長各自落下；同批次兩個 Effect 兩種順序都取較晚；文字傷害維持 0.6；自動攻擊重試的下限；倒地等到致命一擊落下（1.43／0.47／有 HP 訊息／同批次兩下取較晚）；移除角色時清狀態；持續傷害與一般 HP 不受影響；MP 仍立刻送 |
| 其中 `OF_HIT_RESULT` | 每個帶數值的 Effect 恰好一個 24 位元組、opcode 280 的封包；來源＝目標；+4＝該 Effect 的序號；+0xc＝緊接其後的 UpdateHpMpTp 的 HP；位元組與 `<B3xIIIB7x` 完全相同；順序 280→UpdateHpMpTp；Effect 封包本身不變；玩家當目標、隊友被治療；文字傷害、持續傷害、一般 HP、無數值的能力技、忙碌中的自動攻擊都沒有 280；致命一擊沒有 HP 訊息時 280 帶 HP 0 且在倒地封包之前，有 HP 0 訊息時只有一個；兩批次各自確認；同批次兩個 Effect 各一個 280 帶最後的 HP；等待復活與原生倒地沒有 280；HP 已放行後才送出的 Effect 不會被掛到下一筆；280 送不出去時 HP 照送；模式 2 四項；TMB＋RESULT 同時開兩項 |
| 其中 `OF_MOB_CASTBAR=1` | 有預兆與沒預兆兩條路徑的敵方 ActorCast +8 為 2.7（規則 3.0）；只有那個 f32 不同；規則秒數與表不同、表裡沒有、短於 0.5 秒都不動；隊友與玩家讀條不動；`MOBCAST` 仍印規則秒數；減量開關；只開 CASTBAR 不影響命中時間也不送 280；monster-skills.json 與 join 檔的讀條逐列相同（514 列、152 個技能編號，其中 92 個讀條 ≥ 0.5 秒） |
| 其中閘門工具 | 對 TMB＋RESULT＋CASTBAR 的一段記錄通過；把延遲改大、拿掉放行的 HP 兩種竄改都會被判違規。另外對既有的實機記錄 work/original-client-run/logs/e25-dsasdir4-1796794659-stdout.log（全關時錄的）執行：放行的命中 HP 481 筆全部通過、倒地 10 筆全部通過、延遲只有 0.60，與舊閘門（0.6）的結論相同 |
| test_e24_timing.py（未改） | 32／32；在 shell 匯出三個開關的情況下也是 32／32 |
| 既有前端測試在 shell 匯出 `OF_HIT_TMB=1 OF_HIT_RESULT=1 OF_MOB_CASTBAR=1` 的情況下執行 | 全部 49 個 test_*.py 依序執行：48 個 exit 0，唯一失敗的是 test_store_overlay.py（既有基準失敗；test_store_host.py 這一次單獨執行時通過）。記錄：work/e26/w-hittiming/exported/summary.txt |
| tools/claude/check_capabilities.py | OK：兩份清單相同（4 項能力），沒有改動 |
| 整套 `sh work/e14/run-suites.sh work/e26/w-hittiming all` | 前端 51 項（49 個測試檔＋2 個資料檢查）中 49 項 exit 0，失敗的只有 test_store_host.py 與 test_store_overlay.py（既有基準失敗）；test_hit_timing.py 93／93、test_e24_timing.py 32／32。.NET 21 項中 20 項 exit 0（含自我測試 136／136），**Runs exit 1**：36／37，失敗的是 `deferred_writer_survives_process_kills_mid_write_and_replays_operations_once`（PersistenceChecks.CrashKills，第 252 行：行程被砍之後存檔不存在但已有確認過的寫入）。這不是本階段造成的：本階段沒有改任何 .NET 檔，Runs 與其檢查的原始檔在上一階段（w-duty）建置之後都沒有變動；同一個檢查單獨重跑，本次建置 9 次中 4 次通過、5 次失敗，上一階段（w-duty）留下的執行檔在同一台機器上 9 次中 4 次通過、5 次失敗。它是用固定亂數種子在 150–900 毫秒後砍子行程的時序檢查，E14 也記錄過一次負載下的失敗；現在沒有其他測試在跑時也會間歇失敗（當時機器上另有兩個不是本階段啟動的 python.exe，整體負載沒有量），原因沒有查（OPEN，屬於 Runs 的存檔寫入或檢查本身，不在本階段範圍）。記錄：work/e26/w-hittiming/logs/summary.txt、run-Runs.log、run-Runs-rerun-idle*.log、duty-binary/ |

沒有執行 tools/job_audit/check_enemy_names.py：沒有改動怪物生成來源。

關閉等同的證明方式：基準是在**加入任何掛點與 import 之前**的樹上錄的（當時 bridge_front.py 的 sha256 為 2755b8d2fbbabf478b376e5a02238be800e3d1422e75bc47981b5effb526d6bd，記在 hit_timing_golden.py 內；錄製時 `hit_timing` 不是已匯入的模組）。錄製用的是暫存腳本，沒有留在樹裡；重錄只能在沒有掛點的樹上做。腳本涵蓋：玩家讀條技與瞬發技命中怪物（序號 > 0）、隊友命中、長時間軸與表外技能、怪物打玩家（Effect 先於 HP）、怪物打隊友、致命一擊（有／沒有 HP 訊息）與倒地、自動攻擊（閒置／忙碌轉文字）、序號 0 競爭轉文字、持續傷害、一般 HP（怪物／隊友／玩家）、兩批次加跟隨的一般 HP、同批次兩個 Effect、隊友治療、玩家等待復活與原生倒地、扣住期間移除角色、敵方讀條（有／沒有預兆、短讀條、表外技能）、隊友讀條、玩家 ActorCast。時間用假時鐘，所以結果可重現、整套執行時不受機器負載影響。

### 已知缺口與 OPEN

- **OPEN（最先要回答）**：C011 是不是用戶端顯示傷害數字的時刻、是不是從收到 Effect 起算。實機步驟第 3 節的基準場（全關、錄影數幀）就能回答；不成立的話這張表不能用。
- OPEN：本機玩家自己按的瞬發技（序號 > 0），用戶端可能從自己送出請求時就開始跑時間軸。若是，延遲要扣掉「請求到 Effect」那一段。
- OPEN：用戶端收不收我們送的 280；數字或命中反應會不會等它；280 單獨能不能更新 HP（模式 2）。前端從來沒送過 280，目前「不確認」的狀態才是實機驗證過的；這是三項裡風險最高的。
- INFERRED：怪物讀條 −0.3 秒；用戶端會不會用讀條秒數決定預兆圈長度或動作結束是 OPEN。
- 涵蓋缺口：PGL／MNK、LNC／DRG、ROG／NIN、ACN／SMN／SCH 的技能、自動攻擊 7／8、絕大多數怪物技能沒有本機 TMB，照舊 0.6 秒。補齊要用既有的 tools/engine_route/prepare_action_library.py `--only`（不在本階段範圍）；自動攻擊需要武器時間軸的來源或實測值。
- 設計限制：同一目標的 HP 佇列維持先進先出，短延遲的命中排在長延遲後面時要等。規則端一個目標一個批次只送一筆 HP，所以同批次多個 Effect 一起扣、都用最後的 HP 確認。
- 配對限制：對怪物與隊友，Effect 的編號不是 HP 訊息所記的那一個時，會掛到最新一筆扣住的 HP。這對「同批次不是最後一下的 Effect」是對的；但「晚到的 Effect」（等用戶端請求而延後、自己的 HP 已經放行）會掛到下一筆上，時間與 280 都跟著那一筆。沒有扣住的 HP 時則不確認。
- 既有行為未改：玩家的 Effect 在等用戶端請求時，暫定 0.6 秒的 HP 可能先於 Effect 落下。
- 延遲最長到 2.0 秒，擊殺計數與掉落訊息沒有跟著延後，任務計數可能比怪物倒地早（0.6 秒時就有，會更明顯）。屍體停留 3.6 − 延遲 秒。
- `OF_HIT_DELAY_S=0` 時 `OF_HIT_TMB` 與 `OF_HIT_RESULT` 都不生效，沒有提示。
- 之後可做：狀態改由 EffectResult 994 帶（不在本階段）；Program.cs 的屍體停留若要補回 3 秒，需要自己的開關與檢查。

## E26-fix

評審後的單一修正階段。評審的八項發現逐項對照程式後都成立，全部已修；另外用新的檢查多找到一處同類錯誤（intro.md 的兩個區名）。實機合併清單：work/e26/live/00-merged-checklist.md。
**只有工程檢查，沒有任何一項在遊戲裡跑過。** 代理人沒有啟動遊戲、前端或規則端，沒有送出輸入。
標記：MEASURED-static＝讀本機資料得到；INFERRED＝推論；OPEN＝未知，要靠實機回答；implementation_choice＝本專案的做法。

### 做了什麼

| # | 發現 | 修正 | 標記 |
| --- | --- | --- | --- |
| 1 | E26-duty 的兩個防護（開場區內不能登記副本、不能用 `travel to`）直接掛在既有的 `OF_OPENING=1` 之下，改變了已驗證開關的行為 | 兩個防護移到新開關 `OF_OPENING_NO_EXIT=1` 之後（預設關，要和 `OF_OPENING=1` 一起開）。只開 `OF_OPENING=1` 時回到 c7c326c 的行為。開關只由 Program.Main 讀一次後交給 Bridge（`OpeningNoExit`），自我測試的 Bridge 不讀環境變數。開著時規則端啟動多印一行 `OPENING no-exit guard on`。`OF_OPENING_TESTAID_EXIT=1` 仍是防護之下的救援開關 | implementation_choice |
| 2 | 試驗任務 65643 的升降梯只由前端送 ActorSetPos，規則端不知道；在 seq 255 重登會回到下層，沒有路上去 | 前端在對話被接受後改送指令 `trial move 65643`。規則端（只在有 `OF_QUEST_TRIAL` 編號時有這個分支）從試驗檔讀目的地，核對任務目前的階段與所在區，移動自己的城鎮位置、存檔，再回 `warp`，由前端送出唯一的一個 ActorSetPos。任務還在 seq 255 時重送指令會再移一次（從控制檔下，可當掉落後的救援） | 目的地 MEASURED-static；原地 ActorSetPos 這個做法仍是 INFERRED |
| 3 | 冒險者入門的交道具若由 EventYield 回覆，事件永遠不結束，`OF_QUEST_INTRO_TRADE_AID` 也救不了 | 只針對商人的交道具場景：開著輔助時，yield 當作已交出（直接記入目標並結束事件，不播後續場景）；沒開輔助時啟動計時（前端 `_events_apply` 看到這一步帶的秒數後排一個計時器去呼叫 `EventFlow.expire`；原本的 `expire` 只在過場與等規則端時才會被排程），30 秒內沒有場景回傳就以結果 0 結束事件，不記入目標。秒數可用 `OF_QUEST_INTRO_YIELD_RELEASE_S` 調整（每次讀）。兩種結果都有記錄行供 M2 量測 | INFERRED；yield 的載體仍是 OPEN |
| 4 | E26-hittiming 改寫了 Codex 待套用修補（work/codex/pack11/fifo-gauge.patch）當作上下文的一行 | 該行還原成原樣（逐位元組），`ht` 的清除改成迴圈後獨立的一行 | — |
| 5 | ranges.md 叫擁有者在聊天欄輸入 `/say travel to ...`，前端不會轉送 | 全部改成控制檔寫法，並寫明聊天欄無效 | MEASURED-static（bridge_front.py 的聊天分派） |
| 6 | ranges.md 的「威斯柏灣」不是專案資料裡的名稱 | 改成「黃昏灣」（npcs/140.json、warps.json） | MEASURED-static |
| 7 | stations.md 的「黑衫森林」 | 改成 territories.json 的「黑衣森林中央林區」「黑衣森林東部林區」 | MEASURED-static |
| 8 | stations-codex-requests.md 把 66079 寫成「尋找莉莉菈大小姐」 | 改成「海詞石窟的潛伏者」（playable.json、definitions-e25d.json） | MEASURED-static |
| 另 | 新檢查找到：intro.md 把 130 寫成烏爾達哈來生回廊、131 寫成現世回廊；四份步驟檔把「乙太之光」寫成「以太之光」 | 依 territories.json 更正（130＝烏爾達哈現世回廊，131＝烏爾達哈來生回廊）；依任務目標文字改成「乙太之光」 | MEASURED-static |

### 開關

| 開關 | 誰讀 | 預設 |
| --- | --- | --- |
| `OF_OPENING_NO_EXIT=1` | 規則端，Program.Main 啟動時讀一次；沒有 `OF_OPENING=1` 時無作用 | 關 |
| `OF_QUEST_INTRO_YIELD_RELEASE_S` | 前端，每次用到時讀；只有 `OF_QUEST_INTRO=1` 時有作用 | 30 |

升降梯的移動沒有新開關：它在既有的 `OF_QUEST_TRIAL` 之下，規則端與前端要用同一版（舊的規則端會回 `unknown command trial move 65643`，不移動）。

### 改動的檔案

| 檔案 | 改動 |
| --- | --- |
| src/Reimagined.OriginalFront/Program.cs | Main 多一行讀開關；Bridge 多 `OpeningNoExitSwitch`／`OpeningNoExit`；兩個防護各加一個條件；啟動多一行記錄（只在開著時）；指令 `trial move` 的分支與 `TrialMoveInside`；自我測試多呼叫一行 |
| src/Reimagined.OriginalFront/QuestTrial.cs | `LiftCommand`、`Move`、`AfterStepMove`（每次從試驗檔讀，不讀環境） |
| src/Reimagined.OriginalFront/DutyHost.cs | 只改註解 |
| src/Reimagined.OriginalFront/DutyOpeningChecks.cs | 原有檢查改用 `OpeningNoExit = true`；新增兩項「只開 OF_OPENING 時不拒絕」 |
| src/Reimagined.OriginalFront/TrialMoveChecks.cs（新） | 升降梯移動與重登的自我測試 |
| work/original-client-run/quest_trial.py | `after_rules` 改送指令，不再自己送 ActorSetPos |
| work/original-client-run/intro_tour.py | `on_yield` 的兩種處理、`expire`、`yield_release_s` |
| work/original-client-run/event_flow.py | `expire` 結尾加兩行掛點（`if intro is not None and intro.enabled(): intro.expire(...)`）。這個檔是 Codex 會動的檔，掛點離 `SUPPORTED_CAPABILITIES` 很遠，待套用的修補仍可套用（見下） |
| work/original-client-run/bridge_front.py | `r_despawn` 還原一行、加一行；`_events_apply` 加兩行（步驟帶 `intro_release_s` 時排計時器，只有 `OF_QUEST_INTRO=1` 的 yield 會帶） |
| work/original-client-run/test_quest_trial.py、test_intro_tour.py | 配合第 2、3 項調整四項既有檢查的預期 |
| work/original-client-run/test_e26_fix.py（新） | 本階段的前端檢查 |
| work/e14/run-suites.sh | 多 unset 兩個新開關 |
| work/e26/live/ranges.md、stations.md、stations-codex-requests.md、intro.md、duty.md、testplay.md | 上表第 5–8 項與「另」，以及配合第 1–3 項更新步驟 |
| work/e26/live/00-merged-checklist.md（新） | 合併實機清單 |
| work/e26/tools/fix_edit.py、to_crlf.py（新） | 本階段用的編輯小工具（保留換行格式） |

沒有動 ClientQuests.cs、Quests.Checks、test_event_flow.py、test_scene_flow.py、scene_flow.py、`SUPPORTED_CAPABILITIES` 與 `FrontServedCapabilities`。

### 檢查

| 檢查 | 結果 |
| --- | --- |
| test_e26_fix.py（新，39 項）：交道具 yield 的兩種處理（三城各 7 項）、其他場景的 yield 不受影響、秒數開關、用真的 BridgeConn 與真的計時器（0.2 秒）走一次「yield → 計時器 → EventFinish」、`OF_QUEST_INTRO` 關閉時 `expire` 不呼叫掛點、升降梯指令、兩端指令字串相同、防護在新開關之後、`r_despawn` 那一行逐位元組相同、fifo-gauge.patch 可套用、實機步驟檔的任務名稱（28 組）與區名（7 組）等於專案資料、沒有 `/say travel to` | 39／39 |
| test_quest_trial.py（調整 3 項預期） | 58／58 |
| test_intro_tour.py（調整 1 項預期） | 62／62 |
| 規則端自我測試：E26-duty 一組加 2 項（只開 `OF_OPENING=1` 時 `travel to 130` 照常換區、`duty start 4` 照常進場；環境變數有匯出也不影響 Bridge）；新的 E26-fix 一組 6 項（試驗檔的移動資料；接任務前與 seq 1 不移動；seq 255 恰好一個 `warp` 且不換區；重送再移一次；第二個規則端用同一份存檔登入會在上層；沒有試驗編號時是 unknown command） | SELFTEST 144／144（前一階段 136 項，加 8 項） |
| work/codex 底下所有 .patch 對工作樹跑 `git apply --check`（唯讀），修正前後比較 | 修正前 303 個可套用、327 個不可；修正後 311 個可套用、323 個不可。沒有任何一個由可套用變成不可。fifo-gauge.patch 的四份都由不可變成可套用（工作樹與 `--cached` 都通過）；另外四個變成可套用的是 Codex 在本階段進行中自己更新的檔案。清單在 work/e26/w-final/patch-check-before.txt 與 patch-check-after.txt |
| tools/claude/check_capabilities.py | OK：兩份清單相同（4 項能力） |
| tools/job_audit/check_enemy_names.py | 1902 個名稱，0 個問題 |
| 整套 `sh work/e14/run-suites.sh work/e26/w-final all` | 沒有 BUILD FAIL；.NET 20 組與自我測試全部 exit 0；前端 52 項（50 個測試檔＋2 個資料檢查）中 50 項 exit 0，失敗的只有 test_store_host.py 與 test_store_overlay.py（既有基準失敗）。記錄在 work/e26/w-final/logs |

關閉等同：`OF_OPENING_NO_EXIT` 沒設時兩個防護的條件為假，`OF_OPENING=1` 的路徑與 c7c326c 相同（自我測試 2 項）。沒有 `OF_QUEST_TRIAL` 編號時 `trial move` 不成立，落到原本的 unknown command（自我測試 1 項）。`OF_QUEST_INTRO` 沒設時 `expire` 的掛點不執行（test_e26_fix 1 項）；test_intro_tour.py 原有的「開關關閉＝模組不存在」比對照舊通過。`r_despawn` 新增的那一行在 `ht` 不存在時不做事（test_hit_timing.py 的關閉等同照舊通過）。

### 已知缺口與 OPEN

- OPEN：升降梯用原地 ActorSetPos 夠不夠（參考實作是對 181 的換區請求）。本階段只修了「規則端不知道位置」。
- OPEN：NpcTrade 的回覆載體（M2）。yield 的處理是為了不卡住玩家與留下量測記錄，不是對載體的結論；開著輔助時跳過後續場景是 implementation_choice。
- yield 之後 30 秒內玩家仍在事件中；客戶端在事件被結束後視窗會不會自己關，未知。
- 試驗任務（`OF_QUEST_TRIAL=65643`）與冒險者入門（`OF_QUEST_INTRO=1`）兩個開關一起開，沒有在同一個 Bridge 上做過工程檢查；合併清單第 2 場把它列為 OPEN。
- seq 255 在升降梯 NPC 重播搭乘（scene 13）仍沒有提供；掉落後用控制檔的 `trial move 65643`。
- 實機步驟檔的名稱檢查只涵蓋「任務編號＋「名稱」」、任務欄的表格格、以及緊接在區域編號前的區名；NPC 名稱與其他地名沒有自動核對。

## E26-live1 第一場實機（2026-12-12，擁有者操作，烏爾達哈劍術士「緋色」）

開關：OF_OPENING=1、OF_SCENES_NEW=1、OF_QUEST_CUTSCENE_FLAGS=0、OF_QUEST_INTRO=1。記錄：work/original-client-run/logs/play-1797085638、play-1797087318（忘了帶開關）、play-1797087540。

實機看到（MEASURED-live）：
- 新角色進 182，位置與維蒙德相對位置正確；換區線與「返回」離不開開場區。
- 66130 場景 0→1→2 接取、場景 4（過場 188，旗標 0）→5 回報、報酬與升級正常。**但對話是用測試輔助 `travel evtalk` 從伺服器觸發的**：在 182 內點 NPC，客戶端只送選取（CT3），不送 Talk 766。原因 OPEN。
- 66104 接取（場景 0→50）後 OpeningExit 換到 130 成功。
- 130 的乙太之光：客戶端對任務 handler 送 Talk，共鳴後計入 UI8BL。
- 131 露露茨（場景 3）計入；塞塞羅加交付視窗（場景 4）：取消回傳 `[]`、交出回傳 `[1]`，載體是場景回傳（M2 已量到）；莫莫蒂回報（場景 8）完成，Lv2→3。
- 主城內點 NPC 送 Talk 正常。

實機找到並修正：
- 角色名：繁中版只送單段名字，大廳端的「名 姓」規則擋掉（chara_lobby.name_problem 已放寬；長度上限 implementation_choice）。
- 130→131 走換區線黑畫面：TownExit 只處理主城→野外，主城→主城回「destination not served」且不通知客戶端。已改走 TravelZoneJump；重開後實機通過。

未解（OPEN）：
- 182 內客戶端不送 Talk。補播開場場景 30 無效。
- 第一場中空白鍵停在「自動對話」（事件模式未結束），換區後仍在；重登後恢復。該場用了多個測試輔助，原因未分離。
- 被拒絕的換區線沒有讓客戶端復原（黑畫面只能重開）。
- 過場以旗標 0 播放，HUD 不隱藏；下一場用 OF_QUEST_SCENE_FLAGS=1（Play-Trial.cmd）驗 0xC02。

## E26-enter 開場 506 的回答模式與換區救援（2026-12-12，工程檢查；沒有實機）

依據：work/e26/specs/opening-talk-diagnosis.md 第 2 節 F0–F3（F4 不需程式）。只改前端 Python（bridge_front.py、event_flow.py），沒有改 .NET。實機步驟：work/e26/live/enter.md。

做了什麼：
- `OF_OPENING_ENTER`（預設關，506 當下讀取）：`off`／未設／不認得的值＝今天的位元組；`arg`＝EnterTerritory 的 EventStart 與 EventFinish 的 arg 改成區域編號（182）；`scene40`／`scene0`＝只對開場 handler（0x13xxxx）在 EventFlow 內開一個 type 15 事件，送 EventStart＋EventPlay（場景 40 params [OF_OPENING_SEQ，預設 0]；或場景 0 flags 0x4BAC05 params [0]，再接場景 1 flags OF_OPENING_SCENE1_FLAGS，預設 0），每次回傳走既有的 on_scene_return → _on_return → _play_next，最後一次回傳後才送 EventFinish（同一 arg）與 792。不是 0x13 的 handler 在場景模式下仍用 arg 回答。
- 控制檔測試輔助（TEST AID，只能從控制檔的 `travel ...` 路徑用）：`travel openmode <off|arg|scene40|scene0>`（設定本前端的 OF_OPENING_ENTER，記錄 `TRAVEL TESTAID openmode <v>`）；`travel rezone`（`_rezone_here`：同區、同點的 zone_change，記錄 `REZONE same territory …`）。兩者不需要旅行通道或規則連線，所以放在 `_travel_test` 的旅行通道檢查之前。
- `OF_ZONELINE_RESCUE=1`（預設關）：客戶端 527 之後記下 (時間, 出口, 位置) 並開 daemon 計時器（OF_ZONELINE_RESCUE_S，預設 3 秒）；zone_change 的第一行取消它；規則端回 zone-line 拒絕（且有等待中的 527）就立刻救援。救援模式 OF_ZONELINE_RESCUE_MODE：預設 `rezone`（退回到距 527 點至少 12 碼的最後一個位置樣本、面向反轉，走 zone_change）；`release`（792＋ActorSetPos＋ACS 203 code 4，3 秒內沒有 UpdatePosition（ping 不算）就升級成 rezone）。同一出口連續救援上限 3 次。記錄 `ZONELINE rescue <mode> exit <id>: <why>`。位置樣本只在開關開啟時收集，每 1 碼以上才留一筆，最多 48 筆。

標記：
- arg＝區域編號、場景 40／0／1、0x4BAC05、OPENING_SEQ 預設 0、場景 1 旗標預設 0：全部 INFERRED（FFXIVClientStructs、R10 retail 擷取、解出的 Opening Lua 只當線索），程式註解已標明。
- 12 碼、1 碼、48 筆、3 次、3 秒、預設模式 rezone：implementation_choice。什麼能讓客戶端離開 BetweenAreas 仍 OPEN。

與規格不同處：
- 規格寫在 `_travel_test` 內處理兩個新動詞；實作把它們放在旅行通道檢查之前（否則 OF_TRAVEL=0 或沒有規則連線時會被拒絕）。
- 規格 F1 只寫 on_client 與 bridge_front:960 傳區域；另外處理了「場景模式但 EventFlow 尚未建好」的情況：該次 506 只得到 arg 回答，並記錄 `opening-enter scene mode … not applied: no event flow yet`。
- 拒絕分支沒有加進既有的 aethernet/teleport-commit/return tuple（那會在開關關閉時也送 ACS 203 與 792），而是另開一個只在開關開啟且有等待中 527 時才動作的分支。
- 行號：event_flow 570/1215-1220、bridge_front 720-724/960/1080/1494/1604/1680/4339 與修改前的檔案一致；evopen 的 `arg=0` 在 1687（規格寫 1689）。

檢查（工程檢查，不代表客戶端行為）：
- 新增 work/original-client-run/test_opening_enter.py：77/77 通過。內容：關閉時（未設、off、空字串、1、on、亂值）對 0x130003 與非開場 handler，unhandled_start_step 與 EventFlow.on_client 的輸出和 `git show HEAD` 的舊 event_flow.py 完全相同，BridgeConn 送出的封包與記錄行也與 log1 的形狀相同；arg 模式兩個封包都是 182（EventFinish hex 含 `030013000f010000b6000000`）；scene40／scene0 的封包順序、回傳後才結束、中止回傳、重複 506、`travel evfinish` 逃生；兩個動詞；救援的計時器路徑（0.2 秒）、拒絕路徑、zone_change 取消、接受時不救援、連續上限、release 與升級、換區後樣本清空（不會退回到上一張地圖的座標）、非數字的環境值；527 透過真正的 on_client_ipc（duty_test_kit 的假連線）在開關未設時不建立任何救援狀態、開啟時有 daemon 計時器；`travel rezone` 載入中拒絕、事件未結束時警告；rezone → quest-sync 回答重建 182 的流程 → scene40 的 506 播出場景 40。
- test_e26_fix.py 39/39、test_event_hooks.py 23/23（含新的 live 檔名稱檢查）。
- 套件：`sh work/e14/run-suites.sh work/e26/w-enter python`（修正後重跑）：51 個 Python 測試＋2 個資料檢查，51 個 exit 0，失敗的只有 test_store_host.py、test_store_overlay.py（既有、可接受）。第一次執行時 test_e3.py 曾因隨機迴環埠撞到大廳／記錄埠而失敗（「zone port collides with a lobby/log-only port」），重跑通過。

已知缺口：
- rezone 不送區域變更給規則端（規則端的區域不變）；客戶端 FinishZoning 後前端照常再送 `ready`（Program.cs:718：重設落地校正並重送能力值）。前端清掉 actors，規則端不知道；主城內沒有怪物，在野外用可能讓怪物不重新出現（OPEN，未測）。
- 場景模式的開場事件沒有回傳逾時（不是 SceneRun 過場）；卡住時只能 `travel evfinish`。
- 進場到 66130 接取之後，範圍事件會一直開著直到開場場景 30 播放；自動播放場景 30 沒有做（規格列為後續）。開場進度（0/1/2）存到規則端也沒有做（需要 .NET）。
- 182 內的救援 rezone 會再觸發 506：若 OF_OPENING_ENTER 仍是 scene0，每次救援都會重播開場；實機步驟要求先設回 off。

## E26-live2 第二場實機（2026-12-12，擁有者操作，烏爾達哈格鬥士「測試」）

記錄：work/original-client-run/logs/play-1797094550-front.log 與 -rules.log。啟動為 `$env:OF_ZONELINE_RESCUE='1'` ＋ `.\Play-Trial.cmd`（記錄的開關行：OF_QUEST_INTRO=1、OF_OPENING=1、OF_SCENES_NEW=1、OF_QUEST_CUTSCENE_FLAGS=0；sceneflags 行顯示 OF_QUEST_SCENE_FLAGS=1）。步驟：work/e26/live/enter.md。下列行號指前端記錄。
標記：MEASURED-live＝本場記錄或擁有者畫面證實；owner＝擁有者口述，記錄無法直接證明；OPEN＝未解。

1. 基準（舊答法 arg 0）：新角色進 182（規則端 `OPENING start ... -> territory 182`），506 回 0x130003 type 15、EventFinish arg 0（行 281）。之後選取三個不同 NPC（CT3 0x3e96a4、0x3c9267、0x3fde88），客戶端沒有送任何 Talk 766（行 1833 之前 0 筆）。空白鍵會跳（owner）。結論：182 全區沒有交談，不限單一 NPC。MEASURED-live。
2. 測試輔助 `travel openmode arg`（行 1833）＋`travel rezone`（行 1835）：同區重讀，506 的回答改成 EventStart＋EventFinish 帶 arg 182（行 1894 `opening-enter mode arg: arg 182`；EventFinish 位元組 `030013000f010000b6000000`，行 1891。EventStart 的 arg 在記錄的十六進位截斷之後，同一變數）。之後客戶端自己對維蒙德（0x3c9267）送出 Talk 766（行 2083），66130 接下（UpdateQuest 行 2535）、交給莫莫蒂（QuestCompleteFlag 行 3238），全程沒有伺服器主動開的對話。**「182 不送交談」的原因＝EnterTerritory 的 arg 必須是區域編號。MEASURED-live。** scene40／scene0 兩個模式不需要，也沒有跑。
3. 拒絕接任務：在 66130 的接受詢問按 Esc 兩次，場景 0 的 486 回傳 `...0000000300000000...`＝結果 [0]（行 2105、2396）；第三次接受為 [1]（行 2533）。格式：event u32、scene u16、u8、數量 u8、結果。兩次拒絕後前端仍播了場景 1、2 才 EventFinish（沒有 accept、沒有 UpdateQuest）。**BUG（MEASURED-live）**：已在 E26-live2-fix 修正（拒絕即結束）。
4. 交 66130 的場景 4：過場 188，旗標取自旗標表 `{4: '0xc02'}`（行 3049–3051）。擁有者看到 HUD 隱藏、正常返回、報酬、Lv2（行 3248），之後空白鍵仍會跳（owner）。這是 0xC02 的第一個實機樣本；支持「第一場卡在自動對話來自旗標 0 及／或測試輔助」的推論（支持，未分離）。MEASURED-live。
5. 66105「冒險者入門」格鬥士線完整走完：接受詢問（行 3616，[1] 行 3633）→ 離開開場區到 130，座標與在 182 站的位置相同 (21.54, 7.00, -80.79)，人在建築物內（OF_OPENING_EXIT 未設；規則端 `OPENING exit: quest 66105 ...`）→ 乙太之光 9 共鳴（行 5573–5688）→ 公會伽伽魯納（行 6467–6487）→ 131 塞塞羅加的 NpcTrade 回 [1]（行 10156）→ 回 130 報告（行 12875）→ Lv3（行 12923）。另外接了公會任務 66069（行 6509、6862）。MEASURED-live。
6. 換區線：130→140（出口 2377075）、140→130（2369965）、130→131（2377064）、131→141（2376287）、141→131（2372279）都換區成功；131→130 是走乙太之網 125→9（行 11671），不是換區線。OF_ZONELINE_RESCUE 五次啟動、五次因換區取消，從未觸發；救援本身仍只有工程檢查（OPEN）。只有 130→131 有規則端 `zone-line accepted`；2377075 前端已換到 140 後規則端才回 `unknown-exit`（「not an exit of 140」），各換區由哪一條路徑處理仍 OPEN。
7. 擁有者意見：一般 NPC 對話也應該像原版一樣隱藏 HUD。旗標表模式 2（含 HIDE_UI 的對話場景）尚未實機試過；報酬視窗被一併隱藏的風險 OPEN。

## E26-live2-fix EnterTerritory 預設 arg＝區域編號、拒絕接任務即結束（2026-12-12，工程檢查）

- `OF_OPENING_ENTER` 未設或空字串時改為 `arg`（arg＝區域編號，MEASURED-live 2026-12-12，見 E26-live2 第 2 點）；明確設 `off` 才送舊的 arg 0 位元組；不認得的值也當 `off`（不讓未知值打開模式）。scene40／scene0 不變。
- 副本 director 的 506（handler 0x8003xxxx，bridge_front `_duty_event`）仍送 arg 0（未量測，不改預設）。新增預設關的 `OF_DUTY_ENTER_ARG=1`：該處 EventStart 與兩個 EventFinish 都帶區域編號。仍 OPEN 的「副本出口圓圈不送 Talk」可能是同一原因，是下一場的候選。director 的 506 若掉到 unhandled 安全網（OF_DUTY_INTRO=0 或 handler 不符），也只在 `OF_DUTY_ENTER_ARG=1` 時帶區域編號。
- SceneRun 的接受詢問（role offer）回 [1] 以外：不送 accept，不播 `any`（無條件）的後續場景，立即 EventFinish；計畫裡明確以「拒絕」條件（`!=` 1）接上的場景（65847、65881 的 declined 場景）照播。舊的平面路徑（s.scenes=[]）與 intro_tour（_finish）本來就是拒絕即結束。
- 檢查：work/original-client-run/test_e26_live2.py（以真實 66130.json 與本場記錄的 486 回傳重播）。

## E26-live2 Codex 實機支援修補套用（2026-12-12，工程檢查）

依 work/codex/live-support/handoff/STATUS.md 的順序套用八份預設關閉的修補（CRLF 安全的 `git apply`，同 work/e26/apply_stack.py 的做法；LF 雜湊與 verified.json 相符；八份都嚴格套用成功，lighthouse 不需要忽略空白）：targets、turn-in、objectives、catalog/filter、field、station-battles、report-trades、lighthouse。審查：只動到預期檔案，沒有私人資料或使用者絕對路徑，沒有網路或行程程式；新增入口（LoadStationReview、AttachStationField、station_battle_support）都要明確 enabled 才動作，提案檔 enabled=false；65939 不在 playable.json（station-trial.json 只列為排除）。所有實機結論仍 OPEN。

## E27 Codex round2-fixes 套用（2026-12-12，工程檢查）

依 work/codex/arr-base/round2-fixes/combined.json 的順序，以一般 `git apply`（CRLF 安全、不忽略空白，腳本 work/e27/apply_round2.py，記錄 work/e27/codex-round2-apply-log.json）套入 30 份：25 份新版（17 份 cfc 副本資料＋result-contracts、result-rule、bindings 的 modern-6／modern-8／final-binding、k2、emote、event_npc、hw-300 定義）、offline-tests、jobs/starter、jobs/advance、stations/66039、stations/65856。30 份 SHA-256 與 combined.json 相符，全部嚴格套用成功，沒有跳過。historical 第 19–21 份未套用。全部是新增檔案，沒有修改任何既有檔。
- 預設關閉：cfc 檔不在 duties/index.json；result-contracts 皆 registered:false、finalDeathBinding:null；duty-candidates 6/8/57 皆 enabled:false、候選 OPEN（57 的 246／434 都 OPEN，cfc-57 bosses 空）；quest-trials 列全 enabled:false；StarterClass／ClassAdvance 只在 enabled=true 時回傳規則，DutyQuestResults／DutyFinalBindings／StarterClass／ClassAdvance 在 src 內沒有呼叫者；proposals/ 與 quest-trials/ 沒有載入器讀取（grep）。
- 受保護檔案套用前後雜湊不變（MEASURED）：duties/index.json、spawns/encounters/1040.json、1041.json、quests/definitions-e25d.json、quests/playable.json。encounters 未被修改（新版 modern-6／8 只新增 tools/quest-trials/duty-candidates/）。
- tests/ArrRound2/check.py：通過 k2 2、emote 13、event_npc 3、replay 17、result-rule 17、definitions 94、bindings「6/8/57 blocked, 11 synthetic once PASS」。它內建的 main() 會把暫存樹建在 work/codex 下，所以改用 work/e27/run_arrround2_check.py 在暫存資料夾呼叫 check()；definitions-e25d.json 自 6523c97 起只在 b6b1cf8 改過任務 65939（不在 14 個契約任務內），該檔的預期雜湊只在記憶體中改為現值，expected.json 未改。
- .NET：Runs.Checks、Duty.Checks、JobQuests.Checks、QuestTrial.Checks、StationTrial.Checks 與 OriginalFront 建置成功（只建置，未執行前端）。Duty 11/11、QuestTrial 13/13、StationTrial 11/11、JobQuests 23 PASS 0 FAIL、Runs 37/37（第一次執行有 1 項程序強制結束的時序檢查 deferred_writer_survives_process_kills… 失敗，重跑通過；判定為不穩定，與新增檔案無關，INFERRED）。Python：test_duty_flow 44/44、test_duty_director 53/53、test_duty_finder 46/46。
- 敵名：tools/job_audit/check_enemy_names.py 1902 筆 0 問題（spawns 未改；這支工具不掃 duties/）。另外對新 cfc 檔與 duty-candidates 的 443 筆 bnpcNameId／tcName 對照 TC BNpcName：非空名稱全數一致；16 筆 tcName 為 null 的是表內名稱空白的 id（0、108），不是推測的名稱。
- 未跑：Codex 自己的 clear/verify.py、jobs/verify.py、jobs/advance/advance.py、stations/verify.py（會重產修補並寫入 work/codex）。全部實機結論 OPEN：沒有任何副本、職業起始任務或站點因此可玩。

## E27 small-aids 換區拒絕測試輔助、商城視窗測試、對話隱藏 HUD 第 3 段（2026-12-12，工程檢查）

- `travel refusezone <silent|refuse|off> [次數]`（bridge_front.py，控制檔專用 TEST AID，規格 work/e26/plan/refuse-zoneline-aid.md）：接下來的 527 不轉給規則端；silent＝不回答（由 OF_ZONELINE_RESCUE 計時器救援），refuse＝0.1 秒後前端自己餵一個 `zone-line accepted=False reason=TESTAID refusezone`（走拒絕救援分支）。未使用時不建立任何狀態、不寫記錄；OF_ZONELINE_RESCUE 未設時仍可用（基準，記錄 WARNING）。規則端不動。檢查：test_opening_enter.py 第 5b 節 10 項（87/87）。實機救援仍 OPEN，步驟見 work/e26/live/small-aids.md A。
- 商城視窗測試 test_store_host.py／test_store_overlay.py（兩檔在 .gitignore 內）：先核對診斷——store-host `Follow` 與 store_overlay `_follow` 只在遊戲（假視窗）在前景時定位與量測，否則隱藏後返回（MEASURED-static，Program.cs 207–218、store_overlay.py 320–345）；舊失敗的矩形等於移動前的位置。產品程式沒有錯，未修改。套用 work/e26/plan/store-tests.md 的修補：測試先把假視窗拉到前景並斷言成功，再以最多 8 秒輪詢取代固定 0.4 秒；overlay 的上邊界檢查等量測完成。重現：以暫存腳本先讓另一個視窗取得前景並 LockSetForegroundWindow(LSFW_LOCK) 再執行測試，未修補的 host 測試重現舊失敗（follows ... (155,167,2565,1480) vs (246,221,2128,1125)，MEASURED），修補後 host 與 overlay 在同條件下 ALL PASS；一般執行也 ALL PASS。前景仍取不到時「dummy is foreground」會明確 FAIL，而不是誤判跟隨（INFERRED：Windows 前景規則可能另有例外）。
- 旗標表第 3 段 `OF_QUEST_SCENE_FLAGS=3`（scene_flag_table.py，預設關；1、2 不變）：模式 1 的過場列＋對話規則——role offer／talk／accepted 且非過場、無淡入淡出（hasFade／fadeOutWithoutFadeIn）、非空場景、非報酬、非交付物品、非戰鬥詢問的場景，沒有套用列時送 `OF_QUEST_TALK_FLAGS`（預設 0x800 HIDE_UI；只收 0x800／0x2000，其他值用 0x800 並在 describe 註明）。模式 3 不套用 class other 列（多為報酬場景）。intro_tour.py 的 offer／talk 場景經 `talk_flag_intro()` 依 TC 場景文件同一判斷套用；lastFadeIsFadeOut 的場景仍歸 `OF_QUEST_INTRO_FADE_FLAGS`。商店、乙太之光選單、SwitchTalk、平面 DefaultTalk／接受／報告路徑未改（平面 DefaultTalk 要另開開關，未做）。資料統計：3,275 個場景位置會被套用（offer 512、talk 2,463、accepted 300）。Play-Trial.cmd 新增：預先設 `OF_TRIAL_SCENE_FLAGS` 時取代其 `OF_QUEST_SCENE_FLAGS=1`（未設＝原樣）。檢查：test_scene_flag_table.py 51/51（新增第 10 節 13 項，含模式 1／2 在全部 5,000+ 場景與 E27 前規則逐一相同）、test_intro_tour.py 66/66（新增 4 項，含開關未設／1／2／4 時 intro 旗標不變）；相關 test_live_replay 39/39、test_e26_live2 22/22、test_opening_exit 30/30。所有數值 INFERRED；HUD 實際效果 OPEN，步驟見 work/e26/live/small-aids.md B。

## E27 handover 多人交付物品（WP-A，2026-12-12，工程檢查）

規格：work/e26/specs/wp-handover-eobj.md 的 WP-A。新開關 `OF_QUEST_TRADE_MULTI=1`（前端與規則端每次呼叫都讀，不快取；預設關），還要 `OF_QUEST_ALLOW_HANDOVER=1`，前端另需 `OF_SCENES_NEW=1`。只設 TRADE_MULTI 時前端記錄 `TRADE-MULTI ignored: needs OF_QUEST_ALLOW_HANDOVER=1 and OF_SCENES_NEW=1`，什麼都不改。
- 資料（MEASURED-static，產生器 work/e26/tools/build_trade_multi.py，`--check` 可驗）：data/original-client/quests/trade-multi.json。真正的多人交付只有 66207「美味的慰勞品」seq 1（三名衛兵 1004599／1004600／1004601，交付場景 1／4／7、後續 2／5／8，ToDo UI8AH 3）與 65856「成功的兩面」seq 2（四名孩子，場景 3／6／9／12 與 4／7／10／13，UI8AH 4）。66003（潮濕的黑土 ×3 交給 1002631，5→94）與 65938（多實玉米幼苗 ×1 交給 1003244，6→90）是單人回報交付；66039 不產生資料（QuestCatalog.Load 會失敗，列在 blocked）。事件道具是任務變數的半位元組（eventItemVars，client-lua-static）；每次交 1 個、各段的初始數量（66207 seq 1 UI8CH 3、seq 255 UI8CL 0；65856 seq 1 UI8BH 4、seq 2 UI8CL 4；66003 seq 255 UI8BH 3；65938 seq 255 UI8BH 1）都是 INFERRED，改用資料中寫明的數值，不在執行時計算延續。
- 試驗檔：trial/66207.json、trial/65856.json（OF_QUEST_TRIAL 路徑），capabilities 多了封閉代號 `hand-over-multi`。它不在任何一份能力清單裡（tools/claude/check_capabilities.py 仍通過），所以開關關閉時前端不提供、規則端 Reachable 為 false，下游任務的可達性與暫行技能鎖不變（已檢查）。66003／65938 的試驗檔屬 WP-B，沒有改、也沒有代號：關閉時靠「場景覆蓋不生效＋舊的回報交付不會提早完成」保持原樣。
- 規則端：新檔 src/Reimagined.Runs/QuestTradeMulti.cs。ClientQuests.cs：QuestDef.Trade（由 Load 讀 trade-multi.json；試驗合併檔在狀態資料夾，所以往上層找專案內的檔案，找不到＝空表）；開關開時 HandOver 改走逐人交付（not-a-hand-over-step／wrong-npc／already-credited／no-item 拒絕且不改任何狀態；接受時記入 Credited、ToDo 計數＝已交人數、道具半位元組扣一；per-npc 到最後一人才前進；single 不前進，由報酬場景的 complete 結束），Accept／Advance 之後寫入各段初始值，CompleteBlock 對尚未交付的單人回報回 `trade-first`。Advance 改為 internal。QuestOutcome 多一個只在開關開時才寫的 TradeDone（null 不寫入，回條與存檔位元組不變）。QuestHost.cs：在舊 hand-over 分支之前新增 `trade-multi-off`（per-npc 任務在開關關閉時一律拒絕，包含測試輔助硬接的情況）；quest-result 只在 TradeDone 有值時多一個 `tradeDone` 欄位。RunService.Quests.cs：QuestHandOver 附上 TradeDone，新增 TradeMultiHandles。
- 前端：新檔 work/original-client-run/trade_multi.py，event_flow.py 加三個有防護的掛點（`__init__` 的 install、`_route_Quest` 的 pre_route、`_apply_quest_msg` 的 note）。install 在記憶體中去掉代號，並包一層場景文件覆蓋（66003 seq 255 改為 [5, 94]、65938 seq 255 NPC 1003244 改為 [6, 90]，其他互動是同一個物件、雜湊相同；開關關掉時回傳原文件）。已交付的 NPC 再交談時由前端直接結束，不開視窗；這份清單隨區域重建而消失，此時以規則端的 already-credited 拒絕為準（結果 0）。取消（[] ）沿用 SceneRun：不送規則端操作、EventFinish 結果 1；確定（[1]）送 hand-over 後才播後續場景；交付後永不送 talk。
- 檢查：work/original-client-run/test_trade_multi.py 35/35（含開關關閉時 65839／66155／65864 四段交付流程與移除模組時的封包、規則訊息、記錄逐一相同；三名衛兵 6 種順序；取消、重複、中止、錯誤場景、no-item 拒絕都只有一個 EventFinish）；tests/Reimagined.TradeMulti.Checks 11/11（66207 的 6 種與 65856 的 24 種順序、各拒絕、半位元組位元組值、Credited 的 JSON 與存檔重開、65839 舊流程開關開關一致、主機回答欄位與舊的完全相同、三次交付後報酬）。相關重跑：test_event_flow 67/67、test_scene_flow 61/61、test_station_flow 92/92、test_quest_trial 58/58、test_intro_tour 66/66、test_e26_fix 39/39、StationTrial.Checks 11/11、QuestTrial.Checks 13/13、Quests.Checks 56/56，OriginalFront 建置 0 警告（只建置，未執行）。work/e14/run-suites.sh 已登記 TradeMulti.Checks。
- 全部實機結論 OPEN：這些任務的交付視窗載體（只有 66104 的 [] ／[1] 是 MEASURED-live）、事件道具是否依半位元組顯示、65938 由誰開啟交付。實機步驟：work/e26/live/trade-multi.md。

## E27 eobj 事件物件點擊與試驗任務一起安裝（WP-B，2026-12-12，工程檢查）

規格：work/e26/specs/wp-handover-eobj.md 的 WP-B。所有新行為都在既有的預設關閉開關之後；開關未設時封包、規則訊息與記錄逐一相同（已檢查）。
- 規則端每檔隔離載入（QuestTrial.cs，只在 `OF_QUEST_TRIAL` 有值時）：每個可讀的試驗檔先以「playable.json＋該任務」單獨給 QuestCatalog.Load 載入（暫存於 `<state>/quest-trial/isolation-probe`，用完刪除）；會讓載入器丟例外的檔（例如 66039 的定義列：kill 沒有計數）記 `QUEST TRIAL: <id> rejected: ...; not added`，其他試驗任務照常載入。合併檔再完整載入一次，失敗就退回 playable.json。全部是好檔時，合併檔位元組與記錄行與修改前相同。
- 安裝組（station-trial.json 新的 `installSets`，產生器 build_station_trials.py 由試驗名單推導）：S1＝`OF_QUEST_TRIAL=65913,66003`＋`OF_QUEST_EOBJ=1`；S2＝`65913,66003,65938`＋`OF_QUEST_EVENT_ENEMIES=1`（兩端都讀）；S3（65711、69391、65981）列為 deferred，沒有試驗檔。`OF_QUEST_TRIAL`／`OF_QUEST_EOBJ` 的值格式沒有改（本來就收逗號清單；`OF_QUEST_EOBJ` 仍只認 1）。新工具 work/e26/tools/check_trial_install.py `<S1|S2|S3|id,...>`：列出每個任務的試驗檔、封閉能力、要開的開關、前置任務與需要的 `/say setlevel`／`/say questgrant`、以及 playable.json 中前置是這些任務的下游任務（S1／S2 都是 66004；Reachable 不變，因為試驗檔保留封閉能力，已檢查）；缺檔、同一編號兩個檔、deferred 成員時結束碼 1。
- 物件位置後備（Level 列）：產生器對不在任何 npcs 表的互動物件，改由定義的 targetEobj Level 列（區域、實例＝Level 列、位置）產生配置，標明 evidence；station_flow.resolve_eobj 第 3 個來源、spawn_objects（`OF_QUEST_EOBJ_SPAWN=1`，yaw 0，Level 列沒有朝向）都會用它。現有 8 個試驗任務都不需要，所以資料只多了 installSets。
- 量測記錄（新檔 work/original-client-run/eobj_probe.py，`OF_SCENE_PROBE=1` 時才動作，只寫記錄、不改不吃封包）：規格 B-3 每一種候選載體各一行 `EOBJPROBE C1..C7 ...`——C1 Talk 766（任務事件編號）、C2 Talk 766（其他事件編號）、C3 953、C4 994、C6 434／364（任務事件編號）、C7 ClientTrigger 3 選取任務物件後 5 秒內的追蹤（後面接了哪種事件開始；含物件或任務編號的未解碼封包；或「5 秒內沒有事件開始」＝C7 只選取或 C8 什麼都沒送）。C5（事件道具）找不到客戶端送出位置，只在第一行說明。每行寫出物件來源、目前步驟是哪個任務、以及前端在當下開關下會怎麼處理。
- 載體路由（新子開關 `OF_QUEST_EOBJ_CARRIER=<953,994,handler-any,select|all>`（`all`＝953、994、handler-any，不含測試輔助 select），只有前端讀，沒有 `OF_QUEST_EOBJ=1` 完全不起作用）：都導向同一個 route_quest_eobj（播物件場景，完成時送 `interact {questId, seq, eobj, instance}`）。953／994：以封包自己的事件類型（18／2）與 arg 開事件，EventFinish 照樣回應（event_flow.on_client 在安全網之前多一行）；handler-any：Talk 的事件編號不是任務時，先結束那個事件，再由伺服器開「目前步驟有此物件互動」的試驗任務事件（953／994 帶非任務事件編號時，先對客戶端自己的開始回 EventStart＋EventFinish）；select（TEST AID，`travel evtalk` 前例）：選取任務物件時由伺服器開事件，有事件開著時不動作，同一物件 3 秒內不重複（bridge_front._events_client 一行）。C5／C6／C8 沒有可路由的封包。
- 檢查：work/original-client-run/test_eobj_install.py 58/58（新；含 S1／S2 一起裝、未列入的 65915／65938／65951／69389／66207／65856 不在名單、S2 的 65938 沒有 EVENT_ENEMIES 時不開放、66207 在全部物件開關下仍關閉、65913×4 與 66003×3 物件型別位元組 1／0 的解析與 interact、Level 列後備的解析與生成、四種載體開與關（953＋handler-any 時先回應客戶端自己的開始）、探測記錄每種一行且不改封包）；tests/Reimagined.QuestTrial.Checks 20/20（新增 7 項：66039 定義列被拒絕而 65913／66003 照常載入、只有壞檔時回原路徑且不留檔、好檔時位元組相同、S1／S2 Reachable 與暫行技能鎖不變、`questgrant 66002` 後 Lv5 可向 1002627 接 66003、未列入的 65915 規則端回 unknown-quest）；tools/claude/check_capabilities.py 通過。相關重跑：test_station_flow 92/92、test_scene_probe 55/55、test_quest_trial 58/58、test_event_flow 67/67、test_trade_multi 35/35、test_e26_fix 39/39、StationTrial.Checks 11/11、TradeMulti.Checks 11/11；OriginalFront 建置成功（只建置，未執行）。build_station_trials.py `--check` 一致。
- 全部實機結論 OPEN：任務物件的點擊載體、客戶端是否自己畫出並允許選取、伺服器自行開事件（select／handler-any）是否被接受、953／994 的事件類型。實機步驟：work/e26/live/eobj-install.md（合併清單第 4 場 E 組）。


## E27 quest-battle 單人任務戰鬥副本（OF_QUEST_BATTLE=instance，2026-12-12，工程檢查）

規格：work/e26/specs/wp-quest-battle.md；敵人證據：work/e26/plan/questbattle-enemies.md。新模式 `OF_QUEST_BATTLE=instance`（預設關；`prompt`、`aid-win` 與未設時行為不變，已檢查），還要 `OF_DUTY=1`，建議 `OF_DUTY_WIRE=spawnid,acs-late`。子開關 `OF_QB_WIRE`（規則端：`names=candidate`、`noenemies`、`seq=early`、`companions`；前端：`intro=scene1|progress|none`、`cid=qb`、`bound`、`result=progress`），`OF_QB_TIME_LIMIT_S`（測試用時限）。
- 資料（MEASURED-static，產生器 work/e26/tools/build_qb_bindings.py，`--check` 可驗）：data/original-client/quest-battles/instance-bindings.json。四場：QB37（66086，TerritoryType 270，CFC 335，同步 8，起點 PopRange 4077155）、QB18（65856，248／312／13）、QB15（65665，225／297／13）、QB29（66005，272／333／13）。區域、CFC、等級同步、時限 30 分、起點 Level 列都由 TC 表讀出並和 quest-battles/<id>.json 交叉比對。提示演員候選（EObj／NPC）只是候選，要實機記錄。
- 綁定閘門：七名 QB37 敵人與 QB15/18/29 各一名都只是 candidate（名稱照 TC BNpcName 原文，例如 945「布蘭伽」；QB15/18/29 候選 30「泥土魔像」與 750「？？？？」並列），沒有一名 bound，所以沒有測試代號時一律拒絕 `quest-battle-enemies-unbound`，內容維持關閉。`noenemies`＝不放敵人只測進出；`names=candidate`＝放候選名並在記錄每名寫 `QB NAME UNBOUND (candidate)`。
- 規則端：新檔 src/Reimagined.OriginalFront/QuestBattleInstanceHost.cs（拒絕順序、進場、時限、結果、返回）、src/Reimagined.Server/FieldWorld.QuestBattleInstance.cs；StationTrial.cs 加 instance 模式委派；QuestHost.cs 加 ResultMessage；FieldWorld.QuestBattle.cs 加零波次防護（沒有敵人不會算贏）；Program.cs 只在 instance 模式掛上主機、tick、`quest-battle-op`、TEST AID `qb win|lose|leave|timeout|state`（控制檔）。seq=late：按「是」不改任務；只有勝利才依序套用提示步驟與戰鬥結果；輸、逾時、放棄、僵局都回到原步驟可重來。
- 前端：新檔 work/original-client-run/qb_front.py、qb_director.py（導演 0x8006<<16|QB，ACS 100 contentId 0xFFFF，不送 ACS 109，失敗＝834 序列 0xFE）；bridge_front.py 五個有防護的掛點（r_quest_battle_enter／r_quest_battle_state、_duty_zone_in 導演、_duty_client_trigger、_duty_event）沿用副本進場路徑（實例化 InitZone、PlayerSpawn +0x40、acs-late、EnterTerritory 回應，參數用既有 `OF_DUTY_ENTER_ARG=1`＝區域 id）與返回（TerminateDirector after）；CT 808 p2 0x80000000＝離開。station_flow.py 加 instance 模式與 instance_prompt；event_flow.scene_interaction 一行掛點讓 instance 任務的戰鬥提示（含 NPC）也能送出：已用真實場景表檢查 QB15（65665 第 3 段 NPC 1000740）、QB18（65856 第 4 段 NPC 1002952）、QB37（EObj 2001853）；QB29 場景表的提示在第 3 段 NPC 1002648，步驟表是第 4 段，不會送出（OPEN，待查）。
- 檢查：tests/Reimagined.StationTrial.Checks（新 QuestBattleInstanceChecks.cs 9 項，總計 20/20）；work/original-client-run/test_qb_instance.py 56/56（含四種關閉狀態與移除模組時封包、規則訊息、記錄逐一相同）；相關回測 test_duty_wire 34/34、test_duty_director 53/53、test_duty_front 12/12、test_station_flow 92/92、test_event_flow 67/67；OriginalFront、Server.Checks、IntroTour／QuestRange／Quests／TradeMulti.Checks、ReplayHost、RouteRotation 建置成功。未跑全套。
- 未做：四個任務都沒安裝（66086／65665／66005 沒有試驗檔；65856 第 3 段沒有場景），所以實機到不了提示；世界端（StartQuestBattleInstance／EndQuestBattle、零波次防護、Program.cs 的 QuestBattleWorldEnter／Tick／Return）只有建置與原始碼比對，.NET 檢查用的是假的 EnterWorld，沒有在真的 FieldWorlds 上跑過；零波次防護只對 instance 啟動的戰鬥生效；KO 後在戰鬥區的處理、斷線清理、計時 Notice 封包（opcode OPEN）；check_enemy_names.py 未擴充（候選名沒有進任何可玩配置）。全部實機結論 OPEN。實機步驟：work/e26/live/quest-battle.md。

## E27 verify 本輪五階段合併全套測試（2026-12-12，工程檢查）

- 範圍：codex-round2、small-aids、handover、eobj、quest-battle 合併後，`sh work/e14/run-suites.sh work/e27/w-final all` 全部通過且沒有重跑：.NET 各套（Server 完整 113、Combat 120、JobEngine 55、Store 23、StationTrial 20、TradeMulti 11 等）、JobSim golden／rotation／roles／starters、OriginalFront self-test 144/144、56 個 Python 測試檔（含 test_store_host／test_store_overlay）、check_travel_data、check_duty_data；另 check_capabilities、check_enemy_names（1902，0 issues）、tests/ArrRound2 皆通過。沒有已接受的基準失敗；舊轉換快取移除沒有造成失敗。逐套表：work/e27/verify.md；提交清單：work/e27/all-paths.txt。產品程式本階段未修改。客戶端行為全部未經本階段量測（OPEN，依各 live 檔）。

## E28 build-1 quest-var-sync 任務變數逐目標同步（2026-12-13，工程檢查）

- 內容：伺服器依客戶端任務腳本（IsAnnounce／IsAcceptEvent 的 `T <= GetQuestUI8xx` 條件，client-lua-static）替每個目標 NPC／事件物件寫入它自己的任務變數半位元組；多目標步驟要等每個目標都完成才前進（規則 8），共用計數的步驟（66379、66496、66499、66155 第 2 段）要等計數達到目標數；已完成的 NPC 再對話時播放其重複台詞（66207 第 3／6／9 場、66284 第 3／5／7 場）或直接結束；交付物品的半位元組依表預置（INFERRED）。開關 `OF_QUEST_VARS=1`（程式預設關，Play-Trial.cmd 已設；Play-Original.cmd 不變），變體 `OF_QUEST_VARS_COMPLETE=first`、`OF_QUEST_VARS_RETALK=silent`、`OF_QUEST_VARS_SEED=off`、`OF_QUEST_VARS_ADVANCE=keep`。Play-Trial 另設 `OF_QUEST_ALLOW_HANDOVER=1`（live3 項目 2 實測於 66003＋trade-multi；playable.json 的 15 個交付任務因此在試玩中出現，走舊交付路徑，該路徑的 702 確認未實測，見 checklist L10）。capabilities.json 第 18 項 `qty0-multi-talk`（66284、66711、66313、66379、66474、66496、66499、66155）已由本能力的規則 8 與共用計數規則涵蓋，後續階段不必另做。
- 資料：`data/original-client/quests/quest-vars.json`（產生器 `tools/story/build_quest_vars.py --check`，輸入 sha256 全記錄）：377 個任務、35 個可用的逐目標段、10 個可用的共用計數段、38 段拒用（原因逐條記錄）；規格第 12 節數字（A 組 65＝62＋3、共用 37）完全重現。
- 規則端：`src/Reimagined.Runs/QuestVars.cs`；ClientQuests.cs 的 Credit（規則 8 自己的分支）、Advance／Accept（Seed）、舊交付路徑 HandOver（66297 等三人交付）、QuestTradeMulti.HandOverMulti（MarkTarget）。能力標記 `quest-var-sync` 加入兩邊清單，只有開關開著才算「已提供」（QuestCatalog.Served／event_flow.served_capabilities，check_capabilities 通過）。啟動行 `QUEST switches:` 兩端都加上五個開關。
- 前端：`work/original-client-run/quest_vars.py`；`_route_Quest`（trade-multi 之前）、`_on_return` 的 retalk 分支、`station_flow.route_quest_eobj` 的同一防護、每個 718 一行 `QUESTVARS ...` 紀錄、`EVENTS quest-vars ...` 啟動行。
- 新登錄：66284 橋上的證言（msq-b 車道 FINAL 補丁以 git apply 套用，hook 2-4 由 `work/e28/tools/merge_e27b_66284.py` 完成；能力 `quest-var-sync`，所以只在開關開著時出現；需要 66283 完成，66283 的前置 66282／66280 沒有定義，自然流程到不了，測試用 `questgrant 66283`）。關著開關時已登錄任務的位元組與加入前逐位元組相同（tests/Reimagined.QuestVars.Checks/golden-off.json，15 個流程）。
- 測試：Reimagined.QuestVars.Checks 25/25、test_quest_vars.py 30/30（11 個有逐目標／共用列的已登錄任務在真實場景表、Play-Trial 開關組合下全部重播：每個 NPC 有配置、各送一次 talk／hand-over、再對話不重複記功、最後一位才前進）、check_e27b --merged 0 錯、test_e27b（E27B_MERGED=1）18 項 OK（3 項因合併而略過）、check_enemy_names 1902／0。快速層 `work/e28/w-build1b`：75 項中 74 項 exit 0；唯一失敗是 Runs.Checks 的 crash_kill_rounds（PersistenceChecks.cs:252，存檔子程序被殺的計時測試），與本變更無關：未修改的 HEAD 程式碼在同一台機器上也交替失敗（base 2/3 失敗、本變更版 2/2 通過，機器同時有 Codex 工作負載），列為既有的計時不穩定。
- 未做／OPEN：客戶端行為全部未量測（標記是否消失、重複台詞、物品數量顯示），逐條見 work/e28/live-checklist.md L1-L9；BitFlag8（第 2 階段）未實作；規格更正見 work/e28/specs/quest-var-sync.md 第 13 節。

## E28 build-2 qb-entry-ct9003 任務戰鬥詢問的 CT 9003 回覆（2026-12-13，工程檢查）

- 依據：live3 第 3 項（MEASURED-live F54781）：客戶端在任務戰鬥詢問場景送出 CT 0x232b `[p1 槽位, p2 種類 10, p3 QuestBattle, p4 1]` 後一直等伺服器回覆，沒有回覆就卡住。規格 work/e28/specs/qb-entry-ct9003.md；本階段已依程式核對並更正規格三處（§4.3 S3 的出發點要在 Leave 之後讀；§4.6 能力清單要兩端加入；§8 只開 OF_QB_PROMPT 量不到詢問，因為沒有 OF_QUEST_BATTLE 就不會播放詢問場景）。
- 前端：新模組 `work/original-client-run/qb_prompt.py`（開關 `OF_QB_PROMPT=1`，程式預設關）。CT 9003 種類 10／11 且有開著的詢問場景時，先問規則端 `battle-check`（不改任何狀態），再以 ActorControlSelf 925 `{slot, kind, qb, 1, 0, 0}` 回覆（載體 INFERRED；變體 `OF_QB_PROMPT_WIRE=reply=ac921|ipc748|ipc206|ipc845`、`dialog=0`、`refuse=dialog|ff|finish`、`unlock=finish-then-recipe|recipe`、`yes=return|ct823`、`check=rules|none`）。另有規則逾時、600 秒上限、換區前解鎖（EventFinish，2 秒內沒回覆再用 live3 L5 的 EventStart＋EventPlay scene 1 配方，收到 0x39 後 EventFinish＋Conditions）。bridge_front 只加單行防護掛點（C_TRIGGER、r_quest_result 前後、zone_change、on_client_ipc、_events_expire）；BridgeConn 的鎖不可重入，掛點只在呼叫端未持鎖處取鎖。開關關閉時，封包位元組、規則訊息與記錄行都和移除模組時相同（test_qb_prompt.py 第 1 節）。
- 能力閘：`quest-battle` 加入兩端清單（tools/claude/check_capabilities.py OK，6 項）。三個開關 `OF_QB_PROMPT=1`＋`OF_QUEST_BATTLE=instance`＋`OF_DUTY=1` 都開才算服務；因為清單是全域的，另外逐任務判斷：該任務的戰鬥在 instance-bindings.json、沒有 `waive:false`、敵人閘門通過（前端 `qb_prompt.quest_served`，規則端 `QuestCatalog.ServedFor`／`QuestBattlePrompt.BattleTable`，Reachable 也用它，所以技能鎖不變）。
- 規則端：quest-op `battle-check`（QuestHost → StationTrial.BattleCheck；instance 模式 = QuestBattleInstanceHost.Check，即 Enter 的所有拒絕但不進世界）。E27 審查修正：S1（PromptPassable 在 Check 與 Enter 開頭；勝利後提示步驟被拒時回報 lost／prompt-step-refused，不再回報勝利但日誌不變）、S3（Program.cs 進場前先確認出發點）、S5（前端不在 instance 模式時收到 quest-battle-enter 立即送 `quest-battle-op leave front-off`）、S7（65856／QB18 寫入 `waive:false`，兩端都不豁免）。instance-bindings 載入器讀選用欄位 promptScene／requestKind／waive。
- 敵人名稱（整合決定）：套用 blk-qb-enemies 車道（新檔 enemy-bindings.json＋檢查器），`work/e26/tools/build_qb_bindings.py` 依 (questBattleId, levelRow, param) 疊加；該車道標 bound 的列（TC Level 配置＋同底座同 NameId 的獨立觀測＋TC BNpcName 文字，名稱在產生器內重讀 TC 表核對）寫成 `status: bound`、`bindingLevel: data`、`nameplateCheck: OPEN`。接受理由：三個來源互相獨立且一致；客戶端名牌核對列入實機清單 Q4。`OF_QB_BIND=strict` 恢復舊閘門（資料層級的列不算 bound）。QB37＝布蘭伽（945）與布蘭伽的隨從（942）×6，QB15／18／29＝泥土魔像（30）。`tools/job_audit/check_enemy_names.py` 新增 instance-bindings 段：1912 個名稱，0 個問題。測試代號 `noenemies` 現在優先於 bound 表（量測用）。
- 新登錄：66086 大霸王樹下（Lv4，烏爾達哈主線，QB37）。gap-data-1 FINAL 補丁以 git apply 套用（新檔，惰性），HOOKS 1／2 由 `work/e28/tools/merge_qb_66086.py` 完成：QB37 詢問場景 2 從 EObj 2001853 移到 NPC 穿袍子的少女 1003996（listener 0、ToDo 位置、場景說話者顯示名，INFERRED），playable.json 加入（能力 cutscene＋quest-battle），scenes/index.json 與 playable-blocked-e25d.json 跟著更新。車道 HOOKS 7 原寫「不要加入 playable.json」；本階段因為讓它關閉的能力已存在而登錄。重新產生的衍生檔：station-trial.json（66086 理由文字）、quest-vars.json（掃到新的 e27-gap-data-1／2 資料夾）、room-warps.json 與 scene-flags.json（playable 數 189）。
- 66086 的可達性：前置 66207 美味的慰勞品不在 playable.json（多人交付，hand-over-multi 階段），所以新角色的正常流程還到不了；測試用 `questgrant 66207`。已知缺口：第 255 段 1003997 的過場（場景 5，cutscenes 141／56／142）只有 order-dp 對應，SceneRun 不會播放；回報場景 6 會播放。
- 也套用：gap-data-2 FINAL 補丁（新檔，惰性；66005 等的定義），但沒有登錄任何任務。
- 仍關閉（原因）：65665（前置 69391 未登錄、自身 order-dp）；66005（第 1／2／3／5 段只有 order-dp，選取規則排除）；66218（前置 66047 需 eobj-interact，QB47 未轉入 instance-bindings）；66260（前置 66255 需 event-enemies，QB57 未轉入）；66347（前置 66346 需 event-enemies，QB59 未轉入）；66633（前置 65997 有 order-dp，QB83 未轉入）；66635（前置 66634 需 eobj-interact，QB84 未轉入）；其餘 16 個唯一卡 quest-battle 的任務都有 order-dp 或無場景的段落。qb-1..4 車道的戰鬥檔沒有套用：沒有可登錄的任務會用到它們，轉入 instance-bindings 留給前置鏈可達時。
- Play-Trial.cmd：`OF_QB_PROMPT=1`、`OF_QUEST_BATTLE=instance`、`OF_DUTY=1`、`OF_DUTY_WIRE=spawnid,acs-late`（若未事先設定），每行附關閉方式；Play-Original.cmd 不變。實機清單 work/e28/live-checklist.md Q1–Q9。
- 測試（快速層 work/e28/w-qb-entry 全部 exit 0）：test_qb_prompt.py 75/75（規格 §7 第 1–12 項＋位元組對照 L2／L5＋Play-Trial 開關下 66086 的詢問到 battle-enter＋其他已登錄任務的封閉能力與一般對話位元組不受影響）、StationTrial.Checks（含 QB instance 13 項：battle-check 各模式、S1 行為測試、S7、66086 在真實目錄與 Play-Trial 開關下接受→詢問檢查→進場（bound 名稱、無測試代號）→勝利→回報完成、Reachable 集合不變）、check_capabilities OK、check_blk_qb_enemies --selftest OK、check_e27b --merged 0 錯、build_qb_bindings --check up to date。這些都是工程檢查，沒有任何一項證明客戶端行為。
- 補強（同日，顧問審查後）：只把 Play-Trial.cmd 的 `set OF_QB_PROMPT=1` 一行 REM 掉、其餘兩行仍開時，三處都不會播放詢問場景（否則就是 live3 第 3 項的卡死）：`station_flow.apply` 的 instance 豁免、`station_flow.instance_prompt`、舊對話路徑新函式 `event_flow.battle_prompt_unanswered`（已接受的任務遇到沒人回覆的詢問 → 直接 EventFinish 並記錄；E26 的 OF_QUEST_BATTLE=prompt／aid-win 維持原路徑）。test_qb_prompt.py 78/78 涵蓋此狀態（不豁免、不播放場景 2、帕帕夏恩不提供 66086）。規則端新增前後端一致性檢查：Play-Trial 開關下 `BattleTable.ServedQuests()` = [65665, 66005, 66086]，與前端 `qb_prompt.served_quests()` 相同。
- 車道來源：gap-data-1、gap-data-2 用 FINAL（READY.md 存在，FINAL 已處理各自 REVIEW.md 的必修項）；blk-qb-enemies 用原車道補丁（READY.md 存在，車道沒有 REVIEW.md）。work/codex/takeover2/ 沒有這三條車道的對應資料夾，所以沒有替代版本可比較。
- 可達性結論：Play-Trial.cmd 沒有設定 OF_QUEST_TRIAL／OF_QUEST_TRADE_MULTI，所以 66207 不會安裝，66086 在試玩啟動器的正常流程中仍無法到達，只能用 `questgrant 66207` 測試。快速層 work/e28/w-qb-entry（補強後重跑）全部 exit 0。

## E28 build-3 event-abort-cleanup 前端丟下的事件一律收尾（2026-12-13，工程檢查）

- 依據：live3 第 4 項（MEASURED-live）。換區時前端把 EventFlow 整個丟掉，沒有送 EventFinish；客戶端在新 InitZone 後自行中斷場景，回傳 status 0x38 被新流程忽略（F55756），之後不送 FinishZoning，規則端一直 HOLD，玩家卡在「事件中」。L5 的救回順序（EventStart 目標低 32 位元、類型位元組 0 ＋ EventPlay 場景 1 → 客戶端回 0x39 → EventFinish 結果 0 ＋ Conditions 792）是唯一實測有效的解法（F59742-F59753）。規格 work/e28/specs/event-abort-cleanup.md 已依程式核對並更正（§3.5 看門狗改看 qb_prompt 的 phase、不看掛點回傳值；§3.6 計時器必須在 zoning 時也能跑；§10 重新計算可解鎖任務；新增 §11 行號與實作說明）。
- 前端：新模組 `work/original-client-run/event_abort.py`，開關 `OF_EVENT_ABORT`（逗號清單，程式預設關；未設、空白或 0 = 關，所有掛點立即返回、封包位元組不變）。字詞：`late`（舊事件的回傳 → EventFinish 回聲＋792；`late=once`）、`late-any`、`pre`（換區前先結束所有開著的事件，子事件先，792 在 PrepareZoning 之前）、`reopen`（FinishZoning 後對仍是 dropped 的紀錄跑 L5 順序；`reopen=all`）、`retry=<s>`（沒有 FinishZoning 時再送一次 EventFinish，不送 EventStart）、`death`（玩家倒下後結束開著的事件）、`prompt=<s>`／`prompt-noct=<s>`（任務戰鬥詢問無人回覆的看門狗；qb_prompt 已接手的詢問不動）、`cmd`（聊天 `unstick`、控制檔 `event unstick`）。變體 `OF_EVENT_ABORT_REOPEN_TARGET=orig`、`OF_EVENT_ABORT_REOPEN_SCENE=<n>`。中止紀錄放在連線物件上（最多 8 筆、300 秒過期、斷線清除），不隨流程重建消失。event_flow 新增 `EventFlow.abort_all`。bridge_front 只加單行防護掛點（zone_change、_events_client 最前、FinishZoning、CT、_apply_death、_events_apply 結尾、_events_expire、close、聊天與 command），鎖只在呼叫端未持鎖處取。
- 與 qb_prompt 的分工：zone_change 先跑 `qbp.before_zone`，它自己收尾的詢問事件不會再被 event_abort 記錄或重開；看門狗遇到 phase checking／replied／unlocking 的詢問就放手。
- 規則端：`event-abort` 訊息（Program.cs `EventAbortReport`）只記錄；reason 為 death／prompt-timeout／command 時結束過場暫停（InScene）；未知 reason 記錄後忽略；任務日誌一律不動。HOLD 超過 30 秒起每 60 秒印一行診斷（只記錄）。新檔 `src/Reimagined.Runs/EventAbort.cs`。
- 能力閘：`event-abort-cleanup` 加入兩端清單（tools/claude/check_capabilities.py OK，7 項），只有 OF_EVENT_ABORT 開著才算服務，兩端解析相同。沒有任何任務定義帶這個代號，所以提供清單與 Reachable 不變；刻意不加到任務戰鬥任務上（否則 REM 掉這一行會連 66086 一起關掉）。
- 新登錄任務：0。依 v2 重新計算：99 個任務戰鬥任務中，在 playable.json 的 9 個只有 66086 無封閉能力，其餘仍缺 eobj-interact 或戰鬥未服務；未登錄且只缺 quest-battle 的 21 個中，戰鬥已服務的只有 65665、66005，仍因 build-2 記錄的原因關閉（65665 前置 69391 未登錄且自身 order-dp；66005 第 1/2/3/5 段只有 order-dp）。本能力移除的是「卡死」這個風險，不是這些任務關閉的原因；沒有套用任何車道補丁。
- Play-Trial.cmd：`set OF_EVENT_ABORT=late,pre,reopen,retry=10,death,prompt=15,cmd`，附關閉方式 `set OF_EVENT_ABORT=0`；Play-Original.cmd 不變。實機清單 work/e28/live-checklist.md A1–A7（L5 順序為 MEASURED-live，其餘 INFERRED）。
- 測試：test_event_abort.py 64/64（規格 T0–T11：關閉時與移除模組逐位元組相同、開著但無事件時換區位元組不變、abort_all 順序、pre／late／late=once／zoning 中延後 792／reopen 位元組對照 F59744／F59750／F59751／F59753、3 秒無回傳、retry、death、詢問看門狗含 qb_prompt 接手與過場不啟動、unstick、紀錄上限與過期、late-any，以及 Play-Trial 全開關下 66086 詢問開著時換區只有一個 EventFinish 且不重開）；規則端自我測試新增 event-abort 檢查（T13）；QuestVars.Checks 新增開關解析檢查；七個釘住能力清單的測試已更新。這些都是工程檢查，沒有任何一項證明客戶端行為。
- 快速層 `work/e28/w-event-abort`：77 項全部 exit 0（包括 OriginalFront 自我測試 145/145 與新的 E28 event-abort 檢查）。第一次執行發現自我測試在 EventAbortReport 讀 handler 時當掉（程序內建立的 JsonObject 是 int 值，不能轉成 long），已改成從 JSON 文字解析數字，重跑全部通過。run-suites.sh 在每個套件開始前清除 OF_EVENT_ABORT*（和其他 Play-Trial 開關相同的做法）。
- 補強（顧問審查後）：Play-Trial 開著 qb_prompt 時，live3 實測的情境（石碑詢問開著時換區）由 qb_prompt 先送 EventFinish；event_abort 現在把它記錄為 finished-pre（不另送封包），所以客戶端換區後的 0x38 回傳由 `late` 回覆、`retry` 也涵蓋，`reopen` 不重複 qb_prompt 的配方（test_event_abort.py 65/65）。另以 Play-Trial 的 OF_EVENT_ABORT 值跑 32 個走過 zone_change／死亡／_events_apply 的 Python 測試：31 個通過；test_opening_enter.py 1 項失敗屬預期：它檢查開關關閉時 `travel rezone` 的「events still open」警告，開關開著時 pre 已先收尾，記錄行改成「closed before the rezone」。實機清單補 A8（retry）與 A1 的過場中換區。
