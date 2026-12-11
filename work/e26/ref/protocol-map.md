# protocol-map：R10 參考包的協定表 vs 本專案用到的 opcode（TC 7.3，build 2026.11.05）

日期 2026-12-12。只讀比對，沒有執行參考包內任何程式，沒有啟動遊戲或伺服器。
輔助腳本（全部只讀）：`work/e26/ref/tools/protocol-map_{logs,join,graph,exe,ac,ct,peek}.py`。

## 0. 結論（先看這裡）

1. **參考包的協定資料與本專案是同一個 EXE**（SHA256 D0A0673B…EAD10）。我把參考包 `s2c_dispatch_graphs.jsonl.gz` 內 2,985 條指令的 bytes 逐條對照本專案的 EXE 副本（`work/original-client-study/ffxiv_dx11.exe`）：**0 條不符**。ActorControl 跳表 1,853 項也逐項對照 EXE：**0 項不符**。所以它的「S2C 分派表／分支位址」可信度等同本專案自己的靜態分析。
2. **沒有發現真正的 opcode 衝突**。673 個非 default 的 S2C 分支位址與 `data/original-client/opcodes-tc-7.3.json` 完全一致；事件家族、任務四包、場景回傳、Yield、ClientTrigger 119、Lobby 7201、19 個混淆 opcode 清單全部相同。本專案在多數地方比參考包走得更遠（有實機封包、尺寸、名稱）。
3. **唯一有實際價值的新線索在副本搜尋器**：S2C **871**（FFCS 簽章 `HandleQueueUpdatePacket` 唯一命中 0x19107e0）與 S2C **388**（0x1910980，已知名 CFNotify）的讀取欄位，我用本機 EXE 反組譯確認（靜態）。388 讀 `u32 @0x1C`，與 FFCS `EnterContentInfoPacket.ContentFinderConditionId @0x1C`、Kawari `ContentFinderFound.content_id @0x1C` 位置一致。這是「開始訊息裡副本名稱是空的」（`docs/original-client-play.md:3107`）的一個**候選原因（INFERRED）**：InitZone @6 的 CFC 本專案早就有送（實機 log 見 §3.1），名稱仍是空的，所以剩下的線索是這兩包。**尚未實機驗證**，也可能另有原因。
4. **取得物品 toast、從任務日誌放棄任務**：參考包完全沒有對應的 TC opcode。四個直接呼叫 `ShowLogMessage` 的 S2C 分支（224／352／652／804）我都反組譯看過：只印不帶參數的 LogMessage，不是物品 toast。兩者都只能實機量。
5. 參考包自帶的 Kawari 是**國際版 7.58h1（2026.11.25）**，不是 TC：其結構只能當線索，且至少兩處與 TC 讀取不符（見 §4）。

## 1. 本專案實際用到的 opcode（來源：自己的 308 份 `logs/lobby-b-*.log`）

S2C 實際送出 62 種、C2S 實際收到 25 種（`protocol-map_logs.py`）。

- S2C：103 119 126 136 159 166 177 198 222 233 240 271 281 298 337 376 398 416 419 420 464 471 474 483 484 488 499 502 503 509 522 550 588 589 596 598 614 646 682 698 706 718 721 786 791 792 801 814 820 834 835 836 851 872 916 921 926 937 940 946 984 987。
- C2S：119 196 247 316 355 383 386 473 479 486 492 499 506 510 527 580 632 646 674 677 710 766 776 866 911。
- 程式裡有定義但 log 從未出現：S2C 388（CFNotify）、852、466／907／676、175／335／619／186（AoE）、221／647／764／349／626、Resume 家族 399…574；C2S 603、117、115、133、Yield 家族 147…385、895／775／454／639、351／352、994／434／364／280／953／246（後六個在程式標 INFERRED）。
- ClientTrigger（C2S 119）出現過的 command（未逐一分類的清單）：0–4、101、104、105、108、201、202、204、306、307、316、420、500、502、616、711、801、808、816、830、831、1002、1011、3201。其中 306、307、316、420、500、502、711、830、831、1002、1011、3201 我沒有查出用途；無法從這份清單判斷有沒有「放棄任務」。本專案文件沒有任何放棄任務的實機紀錄。
- 沒人處理的 C2S：196（8 B，全 0）、247（632 B）、776（8 B，`01000000 0000803f`）。參考包對這三個沒有說法。

## 2. 逐項比對（S2C）

`protocol-map_join.py`：參考 `legacy/r4/runtime_protocol/evidence/s2c_dispatch_slots.csv`（897 槽，224 default）對 `opcodes-tc-7.3.json`（746 項）。

| 項目 | 結果 |
|---|---|
| 非 default 分支位址（673 個） | 全部相同，0 不符（已排除本專案值為 null 的情況後再比一次） |
| 本專案有、參考標 default 的 73 個 | 都是本專案 `main_dispatch_case = null`（只有轉送表目標）的項目，例如 142、147、355、766。兩邊說法一致 |
| 本專案送過的 62 個 S2C | 全部不在 default 槽 |
| 有定義但沒送過的 S2C（852、920、335、175、619、186、466、907、676） | 也都不在 default 槽；335／175／619／186 各有獨立 handler 0xa73b80／0xa73c00／0xa73c80／0xa73d00，466／907／676 與 488／598 共用 0xa6d640 |
| 499 PingReply | 主分派是共用收尾 0x17c4df7（無動作）。與本專案「由 zone 迴圈 0x1bcbf96 先處理」相符（`e3_exp.py:30`） |
| 438、737（本專案標 Effect-family guess） | 主分派同樣是無動作收尾；142、147 是 default。本專案 json 已記「not handled by main dispatcher B」，一致 |
| 271、484（本專案 RawOp 測試） | 與 189、440、982 共用分支 → 0xa6d420；參考包沒有命名 |

handler 位址交叉（參考 `signature_matches.json`／graph ↔ 本專案程式註解）：

| opcode | 參考包 handler | 本專案 | 狀態 |
|---:|---|---|---|
| 198 NpcSpawn | 0xa71480 | `e3_exp.py:19` 同 | 一致，實機已用 |
| 166 ActorCast | 0xa73400 | `e3_exp.py:21` 同 | 一致，實機已用 |
| EventPlay 221/349/502/588/626/647/764/946 | 0xa6d130 | `event_packets.py:58` 同 | 一致；502／588／946 實機已用 |
| Resume 168/184/399/574/752/759/879/958 | 0xa6d220 | `event_packets.py:61` 同 | 一致；兩邊都說容量／長度未證明 |
| 398／718／503／419 任務 | 0xa8bbf0／0xa8be40／0xa8c070／0xa8c220 | `event_packets.py:237-240` 同 | 一致，實機已用 |
| 240 CreateTreasure | 0xa84920（FFCS `HandleSpawnTreasurePacket` 唯一命中） | `duty_director.py:49` 同 | 一致，名稱多一個旁證 |
| 509 SocialList | 0x18c2690（FFCS `HandleSocialPacket`） | `travel_packets.py:25` | 名稱多一個旁證 |
| 835 UpdateInventorySlot | 0xa833f0 | json verified | 一致 |
| 921 ActorControl | 0xa73d80，跳表 0xa811a4 | `store_flow.py:59` 同 | 一致 |
| 388 CFNotify | 0x1910980 | `duty_flow.py:40`（只有名稱，版面未知） | **新：版面，見 §3** |
| 871 | 0x19107e0（FFCS `HandleQueueUpdatePacket`） | json 無名稱 | **新，見 §3** |
| 137 | 0x18c14f0（FFCS `HandleInviteResultPacket`） | 無 | 組隊邀請結果；本專案不需要 |
| 990 | 0xa856e0（FFCS `HandleAchievementsPacket`） | 無 | 不需要 |
| 146／923 | 市場板 | json 已有 | 無關 |

ActorControl 類別（`protocol-map_ac.py`）：本專案用的 7、10、15、16、41、100、101、109、130、131、200、203、257、270、271、276、507、508、509、521、700、702、854、903、915、919、928、930、944、945 在參考表內都有非 default 目標，位址與本專案註解相同（例：928→0xa7f2b9、270→0xa745be、944→0xa7ff25、521→0xa7dd72）。132（Sapphire 的 ItemObtainIcon）是 default，與 `docs/original-client-inventory-packets.md:351` 相同。0x750–0x752 在表外（本專案自己的 cave），正常。

其他一致項（不需動作）：

| 主題 | 參考包 | 本專案 |
|---|---|---|
| 封包框 40／segment 16／IPC 16；Setup／Init 56、KeepAlive 24 | `modules/tw_protocol/README.zh-TW.md:27-40` | `zone_c.py:47`、`lobby_b.py` |
| Lobby key 版本 7201、MD5 44 bytes | 同上 §3 | 實機 log「KEY OK v7201/u32/trim」 |
| 19 個混淆 opcode | `modules/protocol_predispatch/README.zh-TW.md:32` | `zone_c.py:40` 清單完全相同；本專案 InitZone 禁止 0xFA（`zone_c.py:87`），從不送 944 → 不需要前置轉換層 |
| 場景回傳 710／486／702／921／522／791／589／872＋512 | `legacy/r4/runtime_protocol/README.zh-TW.md:68-78` | `event_packets.py:139-141` 相同；710、486 實機有樣本 |
| Yield 147／335／175／619／186／737／438／385；字串 895／775／454；639 | `legacy/r7/protocol/README.zh-TW.md:25-58` | `event_packets.py:143-147` 相同 |
| ClientTrigger = C2S 119，32 B | 同上 §5 | 實機 8,130 筆 |
| 任務記錄 16 B、變數在 +10..15、完成位元 MSB-first、換任務要先清槽 | `modules/tw_protocol/README.zh-TW.md:75-90` | `event_packets.py:247-279`、`event_flow.py:867-872` 已照做 |
| NpcSpawn：BNpcBase @0x40、MaxHP @0x5c、HP @0x60、ModelChara @0x70、等級 @0x86、Customize @0x262 | `legacy/r4/runtime_protocol/README.zh-TW.md:97-107` | `e3_exp.py:80-90` 相同 |
| 928 坐騎速度不除以 100 | `modules/protocol_predispatch/README.zh-TW.md:85` | `travel_flow.py:43-47`、`:193` 相同 |

## 3. 參考包有、本專案缺、而且對得上已知缺口的

### 3.1 副本搜尋器（對應 `docs/original-client-play.md:3107`、`docs/original-client-features.md:209,284`）

以下欄位是我用本機 EXE 反組譯讀到的（`protocol-map_exe.py dis 1910980`／`19107e0`），屬**靜態確認**；欄位意義借 FFCS／Kawari 的名稱，屬線索。

**S2C 388（0x1910980）** — 參考包內兩份 FFCS 對同一個簽章取了不同名字：`HandleContentsFinderNotificationPacket`（`legacy/r4/runtime_protocol/source/ffcs_PacketDispatcher.cs:90-91`）與 `PublicContentDirector.HandleEnterContentInfoPacket`（`modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/InstanceContent/PublicContentDirector.cs:32-43`，結構大小 0x28）。

| payload 位移 | 讀法（TC 指令） | 線索名稱 |
|---:|---|---|
| +0 | u8 → 傳給 0xa38ac0 的第 2 參數 | NotifyType（Kawari 送 3） |
| +2 | u8 | 未知 |
| +8 | u64，逐位元取 3、7、13、14、15、21、22、28、32 | Kawari `DutyFinderSetting` |
| +0x10 | u64 | 未知 |
| +0x18 | 取位址傳入 | 未知 |
| +0x1C | **u32** | ContentFinderCondition 列號（FFCS／Kawari 都寫 u16 @0x1C） |

**S2C 871（0x19107e0）** — FFCS `HandleQueueUpdatePacket`；對應 Kawari `ContentFinderUpdate`。

| payload 位移 | 讀法 | 線索名稱 |
|---:|---|---|
| +0 | u8 | state（Kawari：1 預約中、3 準備完成、4 確認成員） |
| +1 | u8 | 登記的 ClassJob |
| +2 | u8 | 未知 |
| +8 | u64（位元 5、15 等） | DutyFinderSetting |
| +0x10、+0x13 | u8；+0x13 bit0 成立時印 LogMessage 0x1D38（7480） | 未知 |
| +0x14..+0x27 | **5 個 u32**（下游 0xa38e00 以 4 bytes 間距逐一讀 dword，非 0 才收） | 登記的 CFC 列號（Kawari 國際版寫成 5 個 u16＋10 bytes 未知：**與 TC 不符**） |

兩包最少都讀到 0x28（40 bytes）。Kawari 國際版的流程是：登記 → 871(state 1) → 388(type 3, cfc)。

參考包出處：`legacy/r4/runtime_protocol/evidence/signature_matches.json:224`（HandleQueueUpdatePacket，1 hit，0x1419107e0）、`:244`（HandleContentsFinderNotificationPacket，1 hit，0x141910980）；`modules/protocol_predispatch/data/s2c_dispatch_graphs.jsonl.gz` 第 245 列（分支 0x1417c37b9，opcode 871）、第 247 列（分支 0x1417c37d5，opcode 388）；Kawari `modules/tw_protocol/source/kawari/core/src/ipc/zone/server/mod.rs:396-419`、`servers/world/src/zone_connection/mod.rs:348-380`。

已排除的另一個原因：InitZone 的 CFC 欄。本專案的副本 InitZone 已帶 CFC（`duty_flow.py:96-103`；實機 `logs/lobby-b-1796765863-e25-dsasdir4.log` 的 InitZone 開頭 `0000 0c04 0100 0400 … flags 0x0080` ＝ 領地 1036、instance 1、CFC 4），名稱仍是空的。

附帶線索（別的版本，INFERRED）：Kawari 國際版 `zone_init.rs:18-48` 把 InitZone flags 0x002 叫 INSTANCED_CONTENT（「副本內才出現，其他旗標要靠它才生效」）、0x020／0x040 也是副本用；本專案量到的 0x0002 是登入時的黑名單載入位元（`zone_c.py:63-69`），副本 InitZone 只送 0x80。兩種說法不一定互斥，可在實機加做一組 flags 0x82 的對照。

可以做的事：
- `data/original-client/opcodes-tc-7.3.json`：871 補名稱（QueueUpdate，likely）與 handler；388 補版面。
- `work/original-client-run/duty_flow.py:40`：註解「layout NOT documented」可改成上表；加 871 常數。
- `work/original-client-run/bridge_front.py:2351`（`_duty_zone_in`）之前加一個可關的實驗：進沙斯塔夏前送 871＋388（cfc 4），看開始訊息是否帶出副本名稱。
- **必須實機量**：正確的 NotifyType／state 值、388 是否會彈出「任務準備完成」視窗（單人作品可能不想要）、實際封包長度、名稱是否因此出現。
- 仍然未知：玩家在副本搜尋器按「登記」時的 C2S opcode（Kawari 稱 QueueDuties／ContentFinderAction，沒有 TC 編號）、DawnContent／Trust 清單的 S2C opcode。參考包都沒有。要開一次視窗、看 log 的 `UNHANDLED client op`。

### 3.2 取得物品 toast（`docs/original-client-play.md:3108`）

參考包**沒有**。它的分派圖標出四個分支直接呼叫 `RaptureLogModule.ShowLogMessage`（0x96bca0）：224、352、652、804。我讀了 224／352／652 的指令：
- 352：`u8 count @0`＋`u32 列號[] @4`，逐一印 LogMessage（無參數）。
- 224／652：印一個無參數 LogMessage 後轉給 UIModule（HandlePacket 0x13／0x14／0xF／0x1C）。
- 804：`u32 列號 @0` 印一個無參數 LogMessage，再依狀態轉給 UIModule（0x13／0x14／0x15／0x1a／0x1b）。

都不帶物品參數，不是物品 toast。這條缺口維持 OPEN，只能實機或再做靜態追蹤（從 toast 的 UI 函式往回找呼叫者）。

### 3.3 從任務日誌放棄任務

參考包只有伺服器端的 `abandon` 交易設計（`modules/quest_execution/API.md:56`），**沒有 C2S opcode**；自帶的 Kawari 只有 GM 用的 CancelQuest 與 CT 819 AbandonContent（副本，本專案已接）。本專案 log 也沒有樣本。做法：實機在任務日誌按一次放棄，讀 `UNHANDLED client op` 或新的 ClientTrigger command（front 兩種都會記）。伺服器端回覆已有現成材料：718 清槽（`event_packets.py:268`）。

### 3.4 其他可順手記下的（低優先）

- S2C 352 可當「一次印多個無參數 LogMessage」的簡單包（本專案已有 488 家族，非必要）。
- Resume 之外的事件回覆家族：112／276／439／517／529／551／593／779（callback37）、223／612（callback38）、441（callback39）——`legacy/r5/event_reply/README.zh-TW.md:14-17`。本專案 json 只把 112 標成「UpdateEventScene 家族」。目前沒有用到；若某個場景卡在等待回覆，可回頭查這裡。
- NpcSpawn +0x0b／+0x0c／+0x0d（MaxLinks／LinkFamily／LinkRange → Character+0x1e1..0x1e4）：本專案沒填。仇恨連動由伺服器決定，用戶端欄位的可見效果未知。

## 4. 明顯屬於別的版本／不能直接用的參考表

| 參考內容 | 版本 | 判斷依據 |
|---|---|---|
| `modules/tw_protocol/source/kawari/**`（148 檔） | 國際版 7.58h1，build 2026.11.25，commit 8075425 | 其 README；包內沒有 opcode 表。結構與 TC 不符的實例：`ActiveQuest` 變數在 +5（TC 在 +10，參考包自己也指出）；`ContentFinderUpdate.content_ids` 5×u16（TC 讀 5×u32）；Lobby key 版本 7500（TC 7201）。本專案引用的是另一個 commit d6b7f9b |
| `modules/tw_protocol/source/ffcs/**`、`legacy/r4/runtime_protocol/source/ffcs_*.cs`、`modules/native_index/source/ffcs/**` | FFXIVClientStructs 國際版（commit 72cb175 等） | 只有簽章命中可用（25 個簽章 24 個在 TC 唯一命中）；結構位移不保證。同一個函式在兩份 FFCS 裡名稱不同（388 的 handler） |
| `modules/tw_protocol/source/ffcs_tw/PlayerState.cs` | ffxiv-tc-port 分支（commit 0752f3e） | 是 TC 分支，但只有 PlayerState 一檔，不是協定表 |
| `legacy/r4/runtime_protocol/source/cactbot_*` | ACT log 行型別 | 不是 opcode |
| `modules/tw_protocol/patches/tw73.rs` | 只有 398／718／503／419 四個是 TC | 其餘沿用 Kawari |
| 參考 README 提到的 Sapphire | 3.3（2016） | 參考包自己排除 |
| 位移基準不同 | `legacy/r4/runtime_protocol` 從 payload 起算；`modules/protocol_predispatch` 從 IPC header 起算（多 16） | 混用會差 16 |

參考包內所有「N 個原碼案例通過」都是在 CPU 模擬器跑合成輸入，沒有任何原版用戶端連線（`modules/tw_protocol/data/interop_status.json`：`retail_client_connections: 0`）。實機證據只有本專案自己的 log。

## 5. 還需要實機量的清單

1. 871＋388 送出後，副本開始訊息是否帶出副本名稱；NotifyType／state 的正確值；是否彈窗。對照組：只改副本 InitZone flags（0x80 → 0x82），不送 871／388。
2. 副本搜尋器／協力器視窗：開視窗、登記時用戶端送的 C2S opcode。
3. 任務日誌「放棄」的 C2S。
4. 物品 toast：仍無 opcode 線索。
5. C2S 196、247、776 的用途（log 有樣本，兩邊都沒解）。
