# E26 參考包核對：副本進出（duty）

範圍：Duty Finder 請求／配對封包、離開副本 ClientTrigger 819、副本名稱空白、通關橫幅、退出 EObj、導演、寶箱與取得提示、BoundByDuty。
參考包 R = `D:/Download/FINAL FANTASY XIV TC/FFXIV_TW73_R10_2026-12-10`（只讀，未執行其中任何程式）。
本機核對用：`work/original-client-study/ffxiv_dx11.exe`（靜態反組譯，未啟動）、TC 表（`素材提取/named_tables/exd`，經 `work/e24/tools/sheetq/logmsg_find.py`）、專案既有 `work/lane-instance-wire/*`、`work/e25a/research/duty-client.md`。
輔助腳本：`work/e26/ref/tools/duty_*.py`（symq、callers、roots、vtable、vtconst、scan、rawimm、gp、c2s、gz、cmp）。

標籤：CONFIRMED-local＝參考說法與本機 exe／表／專案量測一致；INFERRED＝線索；CONTRADICTED＝與本機不符。「靜態」一律指讀 exe 位元組，不是實機行為。

## 0. 先決：參考包的位址索引能不能用在我們的 exe

| 檢查 | 結果 |
|---|---|
| exe 雜湊 | 本機 `ffxiv_dx11.exe` sha256 `d0a0673b…1ead10` ＝ R `modules/native_index/README.zh-TW.md:5` 與 `modules/tw_protocol/data/interop_status.json:3`。同一個建置（2026.11.05）。 |
| 交叉點 1 | R symbol_index `EventFramework.LeaveCurrentContent`＝0x140a2a5c0；本機反組譯尾端 `jmp 0x140b570e0`，就是專案量到的 CT 819 送出點（`duty_director.py:53`）。 |
| 交叉點 2 | R `GetContentDirector`＝0x140b6de10，本機為 `mov rax,[rcx+0x158]`；rcx 來自 0x140b60ef0＝`mov rax,[0x14295b1a0]`（R 的 `EventFramework.Instance` 同址）；0x158＝DirectorModule(+0xC0)+0x98，等於專案 findings.md:12 的「content director（+0x98）」。 |
| 交叉點 3 | R `ContentsFinder.Instance`＝0x142953570、`GetQueueInfo`＝0x140a39950；等於專案 findings.md:24 的 CF 模組 0x2953570 與 asm_19105a0 的 `call a39950`。 |
| 交叉點 4 | R 收的 TC 版 FFCS（`ffxiv-tc-port/FFXIVClientStructs` 0752f3e）`Director`：+0x338 EventHandlerInfo、+0x340 ContentId、+0x348 Sequence；本機 `GetCurrentContentId` 讀 `[rax+0x340]`，專案量到 +0x340／+0x348／+0x349。一致。 |
| 反例 | 同一份 TC 版 FFCS 的 `EventFramework.LoadState` 寫 +0x3BF8，本機 exe 讀的是 `[rax+0x3c18] == 6`。欄位位移仍要逐項對 exe，不能整份照抄。 |

結論：`modules/native_index/data/symbol_index.sqlite`（1,764 個簽章位址）與 `native_index.sqlite`（呼叫者／RIP 引用）對這個 exe 有效，可當「找函式入口」的索引；語意仍要自己讀。CONFIRMED-local（限上面實際反組譯過的項目）。

注意：專案本機的 aers FFCS 副本（`work/world-evidence-pack/.../aers__FFXIVClientStructs`）是較新的國際版，`Director` 寫 +0x2E0／+0x2E8、`GameMain.CurrentContentFinderConditionId` 寫 +0x4114。`duty-client.md` 第 3 節引用的 +0x4114／+0x40F0 對 TC 不成立；TC 版 FFCS 給 +0x40AC／+0x4088（`Client/Game/GameMain.cs`）；+0x40AC 已在 exe 確認（0x1405d2a96 寫入、0x140b5b40c 讀取，見第 2 節）。

## 1. 離開副本（CT 819 從沒收到）

R 來源：`modules/native_index/source/ffcs/FFXIVClientStructs/FFXIV/Client/Game/Event/EventFramework.cs:83-87`（`CanLeaveCurrentContent`、`LeaveCurrentContent(bool forced=false)`）＋symbol_index 位址。
本機靜態（`combat-timing_disasm.py`）：

```
CanLeaveCurrentContent 0x140a2a570:
  EventFramework 存在 且 [+0x3c18]==6 且 ContentDirector([+0x158]) 非空 → 回傳 director->vf[+0xac8]()
LeaveCurrentContent(forced) 0x140a2a5c0:
  先找 type 0x8006（任務戰鬥）director：有 → 0x140c7f710 → ExecuteCommand(0x328=808, handler, 0x80000000, 0, 0)
  否則 ContentDirector 非空 → 0x140b570e0 → ExecuteCommand(0x333=819, forced, 0, 0, 0)
```

| 說法 | 狀態 | 依據 |
|---|---|---|
| 819 的 p1＝`forced`（介面按「退出任務」確認後傳 0） | CONFIRMED-local（靜態） | 0x140b570e0 `movzx edx,cl`；呼叫點 0x140da8576 之前 `xor ecx,ecx`。Kawari `AbandonContent.unk1`「1＝逾時」與此相容。 |
| 能不能按「退出」只看：EventFramework 就緒(6)、ContentDirector 存在、director vf[+0xac8]、以及 RaptureAtkModule(+0x82b2 word)≠8 | CONFIRMED-local（靜態） | 兩個呼叫者 0x140d630e0、0x140da96d0 都是 `CanLeave() && [UIModule->vf8()+0x82b2] != 8`。 |
| 已追的路徑（CanLeave、Leave、兩個呼叫者）沒有讀 Conditions（BoundByDuty 34／56）或 ContentsFinder 佇列狀態 | INFERRED | 同上。按鈕怎麼顯示、director vf[+0xac8] 實際是哪個函式都沒追，不能據此說 BoundByDuty 無關；位元照送。 |
| 含 0x1895300（DirectorUpdate 處理）的 vtable 0x1421c6280，其 vf[+0xac8]＝0x140b93350＝`mov al,1; ret` | INFERRED | 靜態找到，但沒有追 0x8003 工廠實際用哪個 vtable（另有 vtable 的同格是 `xor al,al`）。 |
| +0x82b2＝8 代表什麼 | 未知 | 沒有名稱。 |
| 任務戰鬥（0x8006）的「放棄」走 CT 808 p2=0x80000000，不是 819 | CONFIRMED-local（靜態） | 0x140c7f710、0x140b430b0。給任務戰鬥導演（docs E24 第 3022 行未實作段）用。 |

LeaveCurrentContent 的其他呼叫者（R native_index transfers）：0x1409757d0（3 處）、0x140da8510（副本資訊視窗事件）、0x141013770、0x1410158c0、0x141015940、0x141025f50、0x141026f50。0x140b570e0 另有呼叫者 0x140a0fee0（專案已知的返回／復活路徑）、0x140bdf900、0x140be0fe0、0x141674ad0、0x141909a90（未讀）。

專案可改：
- `work/original-client-run/duty_director.py:53` 與 `bridge_front.py:2407` 的註解「p1 meaning UNKNOWN」→ p1＝forced（靜態）；`bridge_front.py:2408` 的 log 加印 p1。
- `bridge_front.py:86-87`、`2388-2393`：BoundByDuty 照送不動；可在註解補「CanLeave 路徑未讀 Conditions（靜態），是否必要未定」。
- 任務戰鬥導演：`_duty_client_trigger` 目前只處理 819；0x8006 導演要接 CT 808 p2=0x80000000。
- `docs/original-client-play.md:3102、3128、3401`：補上 819 的靜態路徑與 p1 意義（前提仍待實機）。

仍要實機：擁有者在副本內開任務搜尋器按「退出任務」一次，看 `DIRECTOR client CT 819` 是否出現；若按鈕是灰的，量 CT 801 之後 director 是否建立、以及 +0x82b2。

## 2. 副本名稱空白（「「」任務開始。」）— 找到寫入點

R 提供的線索：`…/Component/Text/MacroDecoder.cs:67`（全域參數零起算 55＝Content Name）、`…/Client/Game/GameMain.cs`（TC 版位移 `CurrentContentFinderConditionId` +0x40AC）、`…/Client/Game/Object/GameObject.cs:44`（+0xF4 EventId）、`…/Client/Game/Event/Director.cs`（Title +0x358）、symbol_index 的 `Control.GetLocalPlayer` 靜態位址 0x142918af0、`GameMain.Instance` 0x14290d328。以下每一步都在本機 exe 讀過。

```
InitZone 處理 0x14081fdf0：  0x1408200c0 movzx eax, word [封包+6] → 0x1405d2a50 → mov word [GameMain+0x40ac], ax（0x1405d2a96），非 0 時再載入 CFC 列
ContentDirector 建構 0x140b5afe0（ACS 100 觸發；+0x340=contentId、+0x344=flags）：
  0x140b5b40c  ebx = word [GameMain+0x40ac]            ; 目前 CFC id
  0x140b5b415  CFC 列複製到 director+0x4d0..+0x548
  ebx == 0 → 清 +0xd85 bit7，結束（沒有名稱）
  ebx != 0 → Title(+0x358) = CFC 名稱（0x141f4cdc0 → 0x140083610）
             若 LocalPlayer(0x142918af0) 非空 且 [LocalPlayer+0xf4] == director 的 handler id（[+0x338]->[0]）：
                 RaptureTextModule->GetGlobalParameters()（vf1）取第 0x37(55) 項 ← Title（0x14098f5f0）
```

| 說法 | 狀態 | 依據 |
|---|---|---|
| 1531／1532／1533／2609 的「」內是全域參數 55（Content Name） | CONFIRMED-local | 本機 TC LogMessage 原始位元組 `02 29 03 eb 39 03`（0x39−1＝56，零起算 55）；exe 0x140b5b4f6 `add r8, 0x37` 寫入同一格。 |
| 參數 55 在 ContentDirector 建構時寫入，值＝InitZone +6 的 CFC 列名稱 | CONFIRMED-local（靜態） | 上列位址。TC 版 FFCS 的 +0x40AC、+0x358 與 exe 相符。 |
| 這個建構函式屬於副本導演的繼承鏈 | CONFIRMED-local（靜態） | 0x14188b6a0（寫入 vtable 0x1421c6280，即含 DirectorUpdate 處理 0x1895300 的那張）→ 0x141896480 → 0x140b5afe0。0x8003 工廠是否就是呼叫 0x14188b6a0，沒有追。 |
| 寫入條件：當下 LocalPlayer 已存在，且 LocalPlayer+0xF4（EventId）＝導演 handler（沙斯塔夏 0x80030004） | CONFIRMED-local（靜態） | 0x140b5b4aa–0x140b5b4c5。Kawari `common_spawn.rs:209-211` 註解：handler_id「needs to be set on the local player for various bits of the UI to work」。 |
| 我們空白的原因：PlayerSpawn +0x40（director）固定送 0，而且 ACS 100 在 InitZone 之後、PlayerSpawn 之前送 | INFERRED（強） | `zone_c.py:171` `struct.pack_into('<III', b, o + 0x40, 0, INVALID, INVALID)   # director, spawner, parent`；`bridge_front.py:2365`「after the instance InitZone」；docs:2585「副本 ACS 100 移到 PlayerSpawn 之後…未做」。PlayerSpawn +0x40 對到 GameObject+0xF4 是專案 docs:3022 的記錄，本次沒有重讀。 |
| 副本資訊視窗的名稱走另一條路（director 類型＋Director+0x340 查表，0x140da8180），所以畫面 71 有名稱而聊天行沒有 | CONFIRMED-local（靜態＋專案畫面 docs:2882、3130） | 0x140da81dc–0x140da82b8。 |
| exe 裡另有 `mov eax,0x5fb; ret`（0x141673560） | 只記錄 | 沒有確認屬於 0x8003 導演；0x1421c6280 這張 vtable 的常數格只找到 1314、1626。 |
| `duty-client.md` 第 3 節候選 (a) InitZone CFC：有用到（建構時讀）；(c) ACS 100 contentId：只影響視窗；(b) ContentsFinder 佇列：這條寫入路徑不讀 | (a)(c) CONFIRMED-local（靜態）；(b) INFERRED | 同上。InitZone 額外旗標 0x20 無效（E25 實測）與此相容。 |

專案可改：
- `work/original-client-run/zone_c.py:171`：副本換區的 PlayerSpawn +0x40 改送導演 handler（`duty_director.handler_id(row)`），其餘情況維持 0。
- `work/original-client-run/bridge_front.py:2351-2365`（`_duty_zone_in`）：ACS 100 改到 PlayerSpawn 之後送（docs:2585 的未做項）。建構是在 ACS 100 被處理時發生，LocalPlayer 必須已存在。
- `work/original-client-run/duty_flow.py:199-206`、`duty_director.py:13`：順序註記改為 InitZone → PlayerSpawn(+0x40=handler) → ACS 100。
- `work/e25a/research/duty-client.md` 第 3 節、`docs/original-client-play.md:3107、3130、3403`：原因改寫。
- 任務戰鬥導演（0x8006）同一規則（docs:3022 已寫 PlayerSpawn +0x40＝0x8006xxxx）。

仍要實機：改完後進沙斯塔夏，看「「天然要害沙斯塔夏溶洞」任務開始。」；同時確認 PlayerSpawn +0x40 非 0 沒有副作用（隊伍列、目標選取）。

## 3. Duty Finder 封包（M1／M2）

R 提供的是函式名稱與位址（`…/Client/Game/UI/ContentsFinder.cs:33-103`＋symbol_index）；opcode 與欄位是本機反組譯得到的。專案 `work/lane-instance-wire/s1_slot_table.txt:10-21` 已有「opcode → 處理函式」，名稱原本 UNK。

伺服器 → 用戶端（TC opcode，靜態）：

| opcode | 處理函式 | 進入的具名函式（R） | 欄位（本機讀到的） | 對應 Kawari 名稱 |
|---|---|---|---|---|
| 871 | 0x1419107e0 | SetQueuedJobAndRoulette 0x140a38dd0、SetQueuedContentFinderConditions(5, ids) 0x140a38e00、SetQueuedLanguages 0x140a382f0、UpdateQueueState(state, beganQueue) 0x140a38530 | +0 u8 state、+1 u8 classJob、+2 u8 languages、+8 u64 設定旗標、+0x10 u8 rouletteId、+0x13 bit0 beganQueue、+0x14 起 5×u32 CFC id（共 40 B） | ContentFinderUpdate（Kawari 寫 [u16;5]＋10 B，TC 讀成 5×u32：CONTRADICTED 於欄寬） |
| 388 | 0x141910980 | → 0x140a38ac0 | +0 u8 state、+2 u8、+8 u64 設定、+0x10 u64、+0x18 …、+0x1C u32 CFC id | ContentFinderFound／aers `ContentsFinderNotificationPacket`（CFC @0x1C 一致） |
| 241 | 0x141910940 | ProcessInfoState(state, QueueInfoState*) 0x140a38900 | +0 u8 state、+4 起 16 B（位置、T/H/D 已找到與需要數） | 佇列資訊更新 |
| 120 | 0x141910b20 | → 0x140a38cf0 | +0 u8 state；0＝整個佇列狀態清空 | ClearContentFinder 類 |
| 539 | 0x141910ad0 | → 0x140a38c20 | +0 u8、+2 u8、+4 …、+8 u32 | 未知 |
| 260 | 0x1419105a0 | → 0x140a38610 | +0 u64、+8 u32 | 未知 |
| 196 | 0x141910410 | switch(+4 的 u32，0..6) | +0 u32、+8 u32、+0xC u8 | 可能是 ContentFinderCommencing（Kawari 位元組 `04 00 00 00 01 00 00 00 04…` 合乎 +4=1 的 case；INFERRED） |

QueueStates（R ContentsFinder.cs:92-99）：0 None、1 Pending、2 Queued、3 Ready、4 Accepted、5 InContent；本機確認狀態存在 QueueInfo+0x55（UpdateQueueState `mov [rbx+0x55],dil`）。

用戶端 → 伺服器（本機靜態）。這幾個建構點呼叫的是 0x14045c3c0 → 0x141bc7a50 → `[rcx+0xa70]` → 0x141bccdd0，與專案 `docs/original-client-protocol.md:134` 記的三個 thunk（0x45c420／0x45c3e0／0x45c400）走到同一個送出函式 0x1bccdd0，但 0x45c3c0 是第四個 thunk，不在那份清單內（R native_index 的 transfers 至少有 60 個呼叫點，查詢上限為 60）。因此 `work/original-client-study/e2_client.json` 沒有 330／635／797／929（已查：皆不在表內，383／119／911 在）。封包格式同為 `{u32 opcode; u64 含 16 B 標頭的長度; 內文}`：

| client opcode | 長度（內文） | 建構點 | 由誰呼叫 | 意義 |
|---|---|---|---|---|
| 330 | 0x38（40 B） | 0x141910182 | `ContentsFinderQueueInfo.QueueDuties` 0x140a37160 | 一般副本報名。內文 +0 u8、+8 u64 設定旗標、+0x1A 起 5×u16 CFC id、+0x24 u8。與 Kawari `QueueDuties`（R `modules/tw_protocol/source/kawari/core/src/ipc/zone/client/queue_duties.rs:44-58`）逐欄相同。 |
| 635 | 0x28（24 B） | 0x14191022e | `QueueRoulette` 0x140a37520 | 隨機任務報名 |
| 797 | 0x18（8 B） | 0x1419102b1（函式 0x141910280，帶 1 個 u8） | `CancelQueue` 0x140a38090、UpdateQueueState | 取消／退出佇列 |
| 929 | 0x18（8 B） | 0x141910339（函式 0x141910300） | 0x140a38120、0x140a38170、0x140a38430、0x140a39460 | 未命名；可能是「出發／放棄」回覆（INFERRED） |
| 241 | 0x18（8 B） | 0x1419103b8 | 未追 | 未知 |

設定旗標位元：0x14190ffa0 組出 0x2、0x2000、0x4000、bit 15、0x200000、0x400000、0x10000000、0x100000000，與 Kawari `DutyFinderSetting`（同檔 :10-34）數值相同。CONFIRMED-local（靜態）。

狀態：S2C 欄位位移與 C2S opcode／長度 CONFIRMED-local（靜態；C2S 以「同一送出函式」為據，未有實機封包）；Kawari 的國際版 opcode 編號（784／819／440）不適用 TC（版本差異）。專案紀錄裡沒有 op 330 的實機封包（沒人用過任務搜尋器報名）。

專案可改：
- `work/original-client-run/duty_flow.py:167-179`：register／commence 兩步由 UNKNOWN 改為「靜態已知」，填 opcode 330／797／929、871／388／196。`MEASUREMENT_LIST` M1、M2（:274-275）改寫成剩餘項：929 與 196 的語意、需要哪個 state 序列。
- `work/original-client-run/bridge_front.py`：新增 client op 330 處理（解析 +0x1A 的 CFC id → 規則 `duty-op register`），回 871／388；目前 330 只會落到 UNHANDLED。
- `work/lane-instance-wire/opcodes.json:27`（ContentFinder_module_slots）與 `findings.md:24、72`：補上名稱。
- `docs/original-client-features.md:209、284`：Duty Finder 列更新。
- `work/original-client-study/e2_client.py`：把 thunk 0x45c3c0 加進掃描，補齊其餘用戶端 opcode（不限副本）。
- 解鎖位元（duty_flow.py:163 的 UNKNOWN）這次沒有查到。

仍要實機：擁有者用任務搜尋器報名一次，確認收到 330 與其內文；再試 871→388→（用戶端回覆）→196→InitZone 的順序，畫面是否出現「任務已就緒」視窗。注意 InitZone 處理在 0x1408203c3 依封包 +0x12 的 bit 2 呼叫 0x140a38f40 重設佇列狀態（專案 findings.md:24 同記），871／388 的狀態可能在換區時被清掉。

## 4. 導演、通關橫幅、退出 EObj

| 項目 | 參考包 | 狀態 |
|---|---|---|
| Director／ContentDirector 欄位 | TC 版 FFCS `Client/Game/Event/Director.cs`（+0x340、+0x348、Title +0x358、Objective +0x3C0、起訖時間 +0x490／+0x498）、`InstanceContent/ContentDirector.cs`（ContentTimeLeft +0xD48）、`InstanceContentDirector.cs`（InstanceContent 列內嵌在 +0xD88） | +0x340／+0x348 CONFIRMED-local；其餘 INFERRED（給之後讀記憶體或追計時用） |
| ACS 100／109／130／131、834、CT 801／808 | 只有 Kawari 國際版原始碼（`modules/tw_protocol/source/kawari`，commit 8075425） | 專案已有 Kawari 全套副本且已靜態對過 TC。與專案副本比對 `actor_control.rs`：副本相關的新增只有 ACS 123 `ShowScreenImage {ScreenImage 列, 目標 actor}`（:332-338），其餘是房屋類。TC 的 ActorControl switch 有 123（`s2_ac_switch.txt:221` case 0xa7d41a）：編號存在 CONFIRMED-local，語意 INFERRED。ACS 130 的參數沒有新資料 |
| 通關橫幅、勝利音樂 | 無 | 沒有新東西 |
| 退出 EObj、SetEventState 106、物件索引池 | 無（R 的 Kawari 副本缺 director.rs／instance.rs） | 沒有新東西 |
| CFC↔區域↔同步等級↔DawnContent 列 | `modules/duties/data/required_cfc_evidence.jsonl.gz`、`legacy/r6/encounters/data/dawn_content_joins.jsonl.gz` | CFC 2／3／4／56 的區域（1037／1038／1036／1045）與 DawnContent 列（201／202／200／203）和專案 `data/original-client/duties/cfc-*.json` 一致；同步等級只比了 CFC 2（19）與 4（18），一致。CONFIRMED-local，不必改 |

`modules/duties` 本體是 BossMod Reborn（國際 7.3）135 個機制契約＋自訂仇恨／分配規則，不含任何封包。對本主題無用；沙斯塔夏首領技能時間軸的缺口（docs:2876）可由怪物主題去看 `data/mechanic_contracts.json`。

## 5. 寶箱、戰利品訊息、取得提示

| 項目 | 參考包 | 狀態 |
|---|---|---|
| CreateTreasure 240 欄位 | Kawari `spawn_treasure.rs`（與專案本機 Kawari 副本逐位元組相同）；TC 版 FFCS `Treasure.cs` 與 aers 只差欄位命名 | 沒有新東西；`duty_director.p_create_treasure` 不必改 |
| Loot 結構 | TC 版 FFCS `Client/Game/UI/Loot.cs` 大小 0x6A0（aers 0x6E0）、`Loot.Instance`＝0x142944528 | INFERRED；只有要讀用戶端戰利品清單時才用得到 |
| 取得物品的畫面提示 | 整包只有 Sapphire 舊列舉（`modules/quest_dispatch/source/sapphire/src/common/Common.h:1575` LootMessage）與 `IsItemObtainable` | 沒有新東西；專案結論（ACS 132 不在 TC switch）維持，仍 OPEN |
| 寶箱聊天行 1254／750／751 | 無 | 沒有新東西（本機表文字已確認） |
| 官方掉落規則 | `legacy/r5/loot/data/official_rules.json`：`ARR_53_direct_nonduplicate_gear`（5.3 起 12 個 ARR 迷宮通關直接給目前職業可用、未持有的武器或防具，含沙斯塔夏、塔姆・塔拉、銅鈴）、`53_obsolete_dungeon_coffer_contents`（5.3 移除寶箱內舊乙太裝與素材） | INFERRED：來源是國際服官方公告網址，本機無法核對（無網路），台服適用性該檔自己標 `TW_runtime_verified: false` |

專案可改（規則設計，非封包）：`DutyHost` 通關獎勵可依上列官方規則加「通關直接給一件目前職業可用裝備」，並檢查寶箱池（world-evidence-pack observation_cluster 第 93 列）有沒有 5.3 已移除的品項；先由有網路的工作核對公告原文。

## 6. BoundByDuty

R `…/Client/Game/Conditions.cs:45、68、109`：34 BoundByDuty、56 BoundByDuty56、95 BoundByDuty95；Kawari `condition.rs:22、42、80` 伺服器位元 9、28、65。與專案 `COND_BOUND_BY_DUTY`（位元 9、28）一致，沒有新東西。TC 版 FFCS 的 Conditions 是 104 個旗標（aers 112），第 95 項存在。BoundByDuty95（伺服器位元 65）專案沒送；第 1 節顯示它不是 819 的條件，其他用途未知。

## 7. 沒有用的部分

- `modules/tw_protocol`：`patches/tw73.rs` 只有任務 opcode（398／718／503／419）；`data/interop_status.json` 自己列出 duty 未提供；全包沒有 CFNotify 字樣。沒有 TC 的副本 opcode。
- `modules/tw_protocol/source/kawari`：國際版 7.58h1 的片段（148 檔，無 director.rs）；專案已有完整副本（`mod.rs:963` 的 bonus_loot_item_id 屬 DeepDungeonSetup，與一般副本無關）。
- `legacy/r6/encounters`：CFC 覆蓋表與 Duty Support 表連結，欄位多為「schema Unknown0 候選」，沒有封包或導演行為。
- `legacy/r5/loot`：深層迷宮掉箱統計與候選池稽核，與 2.0 副本進出無關（除第 5 節兩條官方規則）。

## 8. 仍須實機量測（彙整）

1. 副本內按「退出任務」→ 是否收到 CT 819、p1 值。
2. 任務搜尋器報名 → client op 330 內文；871／388／196 的 state 序列與「已就緒」視窗。
3. PlayerSpawn +0x40＝導演 handler、ACS 100 移到 PlayerSpawn 之後，「「」任務開始。」是否帶名稱（第 2 節）。
4. 取得物品提示（仍無來源）。
5. 任務戰鬥內「放棄」→ CT 808 p2=0x80000000。
