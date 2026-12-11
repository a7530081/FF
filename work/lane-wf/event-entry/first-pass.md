# event-entry: first pass (unverified)

# 無 NPC 開啟事件／視窗與玩家入口：靜態分析（2026-12-08，未實機）

範圍：只分析 exe 副本 `work/original-client-run/game/ffxiv_dx11.exe`（image base 0x140000000，下列皆 RVA）與已安裝 TC 表。沒有啟動、輸入或連線。
標記：MS＝靜態量測；REF＝參考模擬器／ClientStructs；INF＝推論；UNK＝未知。
腳本與傾印都在 `D:\Download\remake\work\lane-wf\event-entry\`（`build_patch.py`、`patch.json`、`xref.py`、`*.asm`）。

## 0. 三項更正（先讀）
1. **「hash +0x1f8 / list +0x100」不正確（MS，0xb726b0、0xb47d60）。** 實際查找順序：
   - fw+0x1f8..+0x210 是 deque，只比對最後一個元素的 `[h+0x20]`（最近使用的快取）。
   - id 的 bit31 為 1（director）才搜 fw+0x100/+0x108 向量，比 `[[p]+0x338]`。
   - 0x3C0000、0x3E0000 是單例。
   - 固定欄位：0xA0001→+0x60、0xE0000→+0x68、0x150001→+0x70、0x140001→+0x78、0x230001→+0x80、0xB0129→+0x88、0xB0130→+0x90。
   - 其餘全部查 **fw+0x40 的紅黑樹**（key 在 node+0x20，handler 在 node+0x28）。這棵樹才是註冊表。
2. **HOOKS §8.4／§9.2 的未知已解（MS）。** MainCommand 90「官方網站」→ agent 221 → WebURL 列 1–5（細節見 §2）。
3. **client opcode 280 是「UI 發起事件」請求（MS）**，不是用途不明（細節見 §3）。

## 1. handler 如何註冊
### 1.1 建立函式與工廠（MS）
- `0xb45e00(fw, id, obj)` 是 get-or-create：
  - 先查樹；沒有就用 `id>>16` 查 fw+0x50 的工廠表，呼叫 `create(id & 0xffff)`，插入 fw+0x40（0xb978f0）。
  - 接著呼叫 handler vf+0x858（加引用，handler+0x60 計數加一；obj 可為 null），新建的再呼叫 vf+0x10（初始化）。
- 工廠表在建構式 0xb444f0 註冊，型別含 2–6、9–0x32、0x34–0x37、0x39、**0x3A**、0x3B、0x3D、0x3F–0x41。所以 0x04 GilShop、0x0B CustomTalk、0x1B SpecialShop、0x3A InclusionShop 都有工廠。
- InclusionShop 工廠 0x197c910 **不檢查表列是否存在**：配置 0x2c8、基底建構 0xb3e200(id)、vtable 0x22c2340。空白列 3801100 也能建。
- 移除走 `0xb46090`：vf+0x860 把計數減一，回傳 0 才從樹刪除。

### 1.2 誰會呼叫建立（MS，0xb45e00 的 31 個呼叫點）
| 來源 | 位置 | 說明 |
|---|---|---|
| 物件生成 | 0xb62300 ← 0x5d45c0 ← 0x859200(obj, 列指標) | 依 ObjectKind 分派，跳躍表 0xb626d4（見下表） |
| 啟動時一次 | 0xb478d0（EventHandlerModule vtable 0x206ff18 的 slot 6） | 由 0xb45b49 在 `[module+0x38]==0` 時呼叫一次，之後不再呼叫 |
| 任務清單 | 0xb69140 | 建 `0x10000\|questId`；由任務更新封包驅動，只限任務 |
| 巢狀 | 0xb431d0(handler, id) | 70 個呼叫點；某 handler 自己載入子 handler |
| Director | 0xb6a6dd | 已知的 InitDirector 路徑 |
| EventStart 內 | 0xb68730 | 事件**已開始後**替玩家加一個引用；不會替未註冊的 id 建立 |

**結論（MS）：** 沒有任何伺服器封包能直接註冊任意 handler。零修補只能靠生成物件。

物件生成時取 handler 的來源（0xb62300）：
| Kind | 取法 |
|---|---|
| 2 BattleNpc | BNpcBase（表 46）列 +4 的一個 id |
| 3 EventNpc | ENpcBase（表 97）列開頭 32 個 u32，全部註冊 |
| 5 Aetheryte | `0x50000\|baseId`，另加 0xD0024／0xD006E／0xD006F／0xD0779 |
| 6 GatheringPoint | `0x30000\|…` |
| **7 EventObj** | **EObj（表 106）列 +0 的 Data 欄**（經 0x7f4430） |
| 12 | 0x1922120(obj) |

- ObjectSpawn 786 的 +0x10 event id **不是註冊來源（MS）**：0x855f30 只寫入 obj+0xf4，用來掛到 director。
- 啟動時固定建立的 id（0xb478d0）：0xA0001、0x140001、0x150001、0xE0000、0x230001、0xB0129、0xB0130、0x390000–3，以及 .rdata 表 **0x215aaa0..0x215aaeb 的 15 個 GilShop**（0x40122–0x4012A、0x4020C–E、0x40386–8）。這 15 列在 TC 是空白列。

### 1.3 EventStart 的目標（MS）
- 目標 u64 等於 0xE0000000 → 中止（0xb6808a → 0xb75540）。
- 否則用 0x99b4e0 找物件，找不到也中止。
- **玩家自己可以當目標。** 0xb65c4f–0xb65c6f 把全域 0x2918af0（本機玩家，與 0xb68013 載入的是同一個）的 vf+8 id 傳進 0xb67ff0；0xb68694 也有 `target == localPlayer` 的專門分支。
- 型別 7 且 handler 不存在：直接跳 0xb68775 安靜結束，不是入口。

### 1.4 零修補的隱形註冊者
**EObj（最便宜，欄位已追）：** ObjectSpawn 786，kind 7（0xa8470e → 0x1635f20）。
| 位移 | 欄位 | 建議值 |
|---|---|---|
| +0 | 生成索引（< 0x28） | 空位 |
| +1 | kind | 7 |
| +2 | 旗標；`&4` 進 obj+0x9c bit5（對應「可選取」為 INF） | 0（A/B 4） |
| +3 | hidden → obj+0x97（0x856040） | 非 0 |
| +4 | EObj 列；列須存在，且列+6 位元組≠0 或列+4 u16≠0（0x1635f94） | 見下 |
| +8 | entity id（當 EventStart 目標） | 自訂 |
| +0xc | layout id | 0 |
| +0x10 | director 連結 | 0 |
| +0x18 | 為 0 時用 +0x1c 半徑 | 0 |
| +0x34 | 位置 | 玩家附近 |

- 目標 id（0x853760）：entity id≠0xE0000000 時就是 entity id；否則為 `layoutId | 1<<32`。
- TC EObj 的 Data 欄型別分佈（MS，`eobj_scan.py`）：0x0B 有 188 列、0x1E 82 列、0x2B 152 列、0x1B 1 列（2002555 → 0x1B000C）、0x09 2 列。**沒有 0x3A，也沒有 0x04。**
- EObj **2000088 的 Data = 0xB0014（CmnDefInnBed）**。生成它就能在任何地方註冊旅館床的 handler（幻想試穿用），不必真的站在床邊。

**ENpc：** ENpcBase 的 32 個 id 會全部註冊，沿用前人找到的 1005244（列 3801098）即可。**NpcSpawn 封包的隱藏／不可選取欄位這次沒有追（UNK）。**

**InclusionShop 3801100：** 沒有任何 TC 物件帶它。只能注入表列（EObj 或 ENpcBase），或用 patches 欄的 A／D。

### 1.5 生命週期
- 物件註冊的 handler 在物件消失、計數歸零時刪除（MS）。
- 啟動時建立與修補 A 建立的 handler 計數為 1，沒有對應的釋放。換區是否清掉沒有追到（INF／UNK）。

## 2. ExecuteMainCommand 與網頁選單（皆 MS）
- UIModule vtable = **0x204c090**（建構式 0x74e2e0；247 格）。對照點：slot 89 = 0x7508b0 EnterGPose、slot 92 = 0x750940 EnterIdleCam。
- **ExecuteMainCommand = slot 203 = 0x753e30(this, cmd)**：
  1. 0x7a0b80 記錄。
  2. vf+0x660（slot 204）檢查可用，否則 LogMessage 488「現在無法使用該指令。」。
  3. `cmd-1 ≤ 0x52` 走跳躍表（位元組索引 0x75441c、目標 0x7543b0）。
  4. **cmd > 83（含 90）與多數指令走預設 0x754328**：`0x46f300(cmd)` 查表 **0x271e320**（0x65 筆 × 0x10：u16 cmd、u32、u32 agentId、u32 旗標）→ `0x46f0e0(agentModule, agentId, 0)` → agent vf+0x18 Show。
- 查表結果：
  - **90「官方網站」→ agent 221**：vtable 0x20341d0、Show 0x5846c0、ReceiveEvent 0x584970。
  - 68「資訊中心」→ agent 220：vtable 0x2034150、ReceiveEvent 0x5844b0。
  - 37「許可證」→ agent 105。
- agent 221 的 ReceiveEvent：按鈕值 0..4 查表 **0x2035500 = {1, 2, 3, 4, 5}**，在 **0x5849d0 呼叫 0xde700(row)**。所以「官方網站」會先開一個五顆按鈕的視窗，各自開 WebURL 列 1–5（TC 值都是 `https://www.ffxiv.com.tw/link/…`）。URL 來自 WebURL 表，不是寫死。
- 0xde700 OpenWebURL(row)：0x7fa450 讀表 969 → 0xde76c `ShellExecuteA(0, "open", url, 0, 0, 5)`。
- 守門欄位 `[x+0x29e98]`：建構式 0xe3480 在 0xe4212 無條件配置一個 8 位元組物件並寫入，配置失敗才是 0；解構 0xe4260 釋放。**實務上恆非零（INF）**，不會擋 WebURL 改向。
- ShellExecuteA 只有一個匯入（IAT 0x1fce920），共三個呼叫點：
  - 0xde76c：WebURL 列，24 個呼叫者。
  - 0xde7e7：0xde790，原始字串；呼叫者 0xba5df0、0xba6560。
  - 0x907de6：在 0x8f3826 內，字串來源沒有追。

## 3. 聊天指令、物品使用等直接入口
- **UI 發起事件 `0xb657b0(fw, handlerId, arg)`（MS）：**
  - 條件：handler 已註冊、`[h+0x58]` bit21 為 1、vf+0x18 為真、沒有進行中或待決事件。
  - vf+0x658 回傳 bit1 為 1 時在本機直接呼叫 0xb67ff0；否則送 **client opcode 280：{+0 u32 handler, +4 u8 arg}**，並以玩家自己為目標寫入待決欄位。
  - 預檢時傳給 vf+0x720 的型別是 0x15（21）；真正寫入待決的型別來自全域 0x2728c78，數值 INF 為 21。
- 0xb657b0 的 6 個呼叫點：
  | 呼叫點 | handler | 說明 |
  |---|---|---|
  | 0x9a6040（EnterGPose） | 0xB0129 PERMISSION_GROUP_POSE，arg 2 | `/gpose` |
  | 0x9b07a0（EnterIdleCam） | 0xB0130 PERMISSION_IDLE_CAMERA，arg 3 | `/icam` |
  | 0xca3a29 | 15 個常駐 GilShop 之一 | 房屋相關；須在所有地範圍內（LogMessage 3331） |
  | 0x190cc80 | `[x+0x50fc]`，arg 4 | 來源未追 |
  | 0xb6c409、0xb73a62 | — | fw 內部重送 |
- `/gpose`、`/icam` 的 handler 啟動時就已註冊。**它們會送 280 還是本機啟動，靜態沒有判定（UNK）。**
- OpenByKind 0xf5cf0 只有一個呼叫者（Lua `OpenLuaUI`，0x1699ec3）；0xb71640 的 3 個呼叫者都在 fw 內。**沒有找到聊天指令或物品使用直接開商店或 LuaUI 的路徑（MS，限直接呼叫）。**
- 沒有做的（UNK）：
  - TextCommand 510 列與 ItemAction 型別的逐列掃描。
  - 0xb67ff0 另外三個本機起始者（994、953、246）的觸發來源。
- 結論（INF）：§1 解決後，任何會送出可辨識封包的動作（現有的 `/s 商城`、物品使用、CT）都足以當入口，不需要用戶端有「直接開店」的路徑。

## Patches
# 修補提案（全部未套用；`work/lane-wf/event-entry/patch.json`，格式同 launch_mem 的 `(rva, orig, new)`，先寫 cave 再寫 hook）

原始位元組已對 exe 副本斷言，cave 反組譯已用 capstone 核對（`build_patch.py`）。cave 位於 .text 尾端 0x1fcdf40–0x1fcdfd3：避開 store_page_cave 保留的 0x1fcdec0–0x1fcdf3f，且在 0x1fce000 之前。cave 區超出檔案 raw data，需在執行期斷言為零。若要搬位置，`build_patch.py` 會重算 rel32。

## A. EventStart「只註冊」引導封包（建議，解 §8 的阻塞）
```
(0x1fcdf40, '00'*43, '4883ec28e86747bafe4885c07518b9000000e04939ce750e4889d94489fa4531c0e89a7eb7fe4883c428c3')
(0xb68051, 'e85aa60000', 'e8ea5e4601')
```
- 作法：把 0xb68051 的 `call 0xb726b0` 改成呼叫 cave。cave 先做原查找；**只有在查不到且目標等於 0xE0000000 時**才呼叫 `0xb45e00(rbx=fw, r15d=id, 0)` 建立。
- 之後原流程因目標是 0xE0000000 而走 0xb68765 中止，所以這個封包只註冊、不開始事件。
- 一般 EventStart（含型別 7 的安靜結束、未知 id 的中止）行為不變；目前沒有任何流程會送 0xE0000000 目標。
- 伺服器用法：進圖後送一次 EventStart 721 {target=0x00000000E0000000, handler=0x3A000C（或任意有工廠的 id）, type 1, arg 0}；之後照常以**玩家 entity id 為目標**送 721 + EventPlay。
- 風險：
  - 只能送有工廠的型別。其他型別的工廠可能解參考不存在的列，沒有逐一檢查。
  - 0xb75540 會清掉待決事件欄位，所以引導封包要在沒有用戶端請求待決時送（進圖時）。
  - 初始化（vf+0x10 載入腳本）是否非同步、場景播放是否等 vf+0x18，沒有判定（UNK）。先送引導封包再開店可以避開這個競態。

## D. 純資料替代（4 位元組，無程式碼）
```
(0x215aae8, '88030400', '0c003a00')
```
- 把常駐表最後一格 0x40388 換成 0x3A000C，啟動時由 0xb478d0 建立一次。launch_mem 在 ResumeThread 前寫入，時序成立。
- 代價：房屋用的 GilShop 0x40388 不再註冊（房屋不在範圍內）。同一張表也被 0x16383d0、0x16392c0、0x163a890 當成員判斷用；它們只處理 GilShop，影響 INF 為無。
- 只能固定少數 id（最多 15 格），不如 A 通用。A、D 可並存。

## B. 系統選單「官方網站」（MainCommand 90）→ ClientTrigger 0xF101
```
(0x1fcdf70, '00'*54, '6683f95a7405e985134afe4883ec38b901f10000ba5a0000004531c04531c9c744242000000000e8c40daafe4883c438b8ffffffffc3')
(0x75432c, 'e8cfafd1ff', 'e83f9c8701')
```
- ExecuteMainCommand 預設分支的 `call 0x46f300` 改成 cave：cmd 等於 90 時送 CT 0xF101 {p1=90} 並回傳 −1（不開 agent 221）；其他 cmd 原樣跳到 0x46f300。
- 伺服器端 0xF101 已存在（`store_page.CT_STORE_OPEN`，bridge_front.py:1958，開關 OF_STORE_PAGE_MENU）。
- 可搭配已做好的 `--main-command` 把列 90 改名為「商城」。
- **與 OF_STORE_WEB 的「官方網站 → 迴路網頁」互斥**：B 會在 agent 221 開啟前攔截。

## C. OpenWebURL(row) → ClientTrigger 0xF102 {p1=row}（選用）
```
(0x1fcdfb0, '00'*35, '4883ec3889cab902f100004531c04531c9c744242000000000e8920daafe4883c438c3')
(0xde700, '4883ec38e847bd7100', 'e9abf8ee0190909090')
```
- 24 個 WebURL 連結都不再呼叫 ShellExecute，改由伺服器決定動作。
- **與 OF_STORE_WEB 互斥**（該路線需要 ShellExecute 開迴路 URL）。伺服器端 0xF102 尚未實作。
- 0xde790 與 0x907de6 兩個原始字串的 ShellExecute 不受影響。
- 0xF101、0xF102 不在 ct_cmds.txt 的直接立即數清單內；73 個暫存器載入的呼叫點未解，無法完全排除衝突（同 0xF100 的結論）。

## 建議組合
- **商城頁（InclusionShop）**：A（或 D）加現有 §8 表列注入，入口先用 `/s 商城`，再加 B。
- **網頁商城**：不需修補。HOOKS §9 的 WebURL 全列改寫已涵蓋官方網站的五顆按鈕（列 1–5）；建議保留這條，不套 C。
- **幻想試穿**：零修補即可。生成隱藏 EObj 2000088 註冊 0xB0014，再對它（或玩家）送 EventStart 與 scene 3。

## 零輸入實機量測
| 編號 | 做法 | 通過條件 |
|---|---|---|
| M0 | 啟動後讀記憶體 0x1fcdf40、0xb68051（以及 D 的 0x215aae8） | 與 patch.json 相符 |
| M1（基線，無修補） | 走訪 `[0x295b1a0]+0x40` 的樹（node+0x20 key） | 15 個 GilShop、0xB0129、0xB0130、0x390000–3 都在；3801100 不在 |
| M2（零修補註冊） | 送 ObjectSpawn 786 kind 7、base 2000088、hidden≠0 | 樹出現 0xB0014；despawn 後消失 |
| M2b | 以該 EObj 為目標送 721 + scene 3 | fw+0x3ce8 = 0xB0014，幻想試穿視窗開啟（截圖）。再以玩家為目標做 A/B |
| M3（A） | 送引導 721 {E0000000, 0x3A000C} | 樹出現 0x3A000C，fw+0x3ce8 仍為 0 |
| M3b | 再以玩家為目標送 721 + EventPlay scene 1 | fw+0x3ce8 = 0x3A000C，InclusionShop 視窗開啟（截圖；需 §8 表列） |
| M3c | A/B：引導、721、EventPlay 同一批送，對照引導後隔 1 秒再送 | 記錄兩者是否都成功（量初始化競態） |
| M4（D） | 只套 D，不送引導 | 啟動後樹就有 0x3A000C |
| M5 | 換區後重新走訪樹 | 記錄 A／D 建立的 handler 是否還在 |
| M6 | 對 0x40122（常駐、空白列）以玩家為目標送 721 | fw+0x3ce8 設定；驗證玩家可當目標、空白列的 handler 可開始 |

## 需擁有者輸入的量測
- O1（B）：點系統選單「官方網站」→ 前端記錄 CT 0xF101、商城頁開啟、沒有開瀏覽器。
- O2（OF_STORE_WEB，不套 B／C）：點「官方網站」→ 出現五顆按鈕的視窗，各自開迴路頁並記錄 `from=1..5`；「資訊中心」記錄列 7 或其他。
- O3：輸入 `/gpose`、`/icam` → 記錄是否收到 client opcode 280 {0xB0129, 2}／{0xB0130, 3}。若有，回 721（玩家為目標，型別先試 21）+ 177，確認用戶端不卡住。

## Unknowns
1. **初始化競態**：handler 的 vf+0x10 是否非同步載入腳本，以及場景消費端（0xb747b0、0xb6c030）是否等 vf+0x18，沒有判定。M3c 量測。
2. **NpcSpawn 的隱藏／不可選取欄位**這次沒有追；EventNpc 路線只確認了「ENpcBase 的 32 個 id 會全部註冊」。EObj 的 +2 旗標哪個位元對應「可選取」也是 INF。
3. **`/gpose`、`/icam` 會送 opcode 280 還是本機啟動**：取決於 handler vf+0x658 的 bit1，靜態未解。280 待決的事件型別（全域 0x2728c78）INF 為 21。
4. **A／D 建立的 handler 換區後是否還在**：0xb461c0、0xb464a0（由 0xb45730、0xb6a693、0xb64fe0 呼叫）沒有讀。
5. **0x3A 以外各型別的工廠是否檢查列存在**：只讀了 InclusionShop。
6. **第 (3) 題沒有做完**：
   - TextCommand 510 列與 ItemAction 型別沒有逐列掃描。
   - 0xb67ff0 另外三個本機起始者（Emote 994、ActionResult 953、Say 246）的觸發來源沒有追。
   - 0x190cc80 傳入的 handler 來源、0x907de6（在 0x8f3826 內）ShellExecute 的字串來源不明。
   - 間接呼叫（vtable）沒有跟。
7. **InclusionShop 開啟後的流程**：handler vf+0x718 固定回 0x1F、vf+0x7a8 等的後果沒有分析。scene 1 的參數與購買 yield 仍只有 Kawari REF。
8. **`[x+0x29e98]` 物件的實際用途不明**，只知道建構時無條件配置。
9. **ExecuteMainCommand 的 slot 編號**（203）與 ClientStructs 的 206 不同，是本版量測值。系統選單點擊與快捷列是否都經這個 vfunc 為 INF（REF ClientStructs），O1 量測。
10. **CT 0xF101／0xF102** 與暫存器載入的 73 個 CT 呼叫點是否衝突，無法靜態排除。
11. 沒有任何實機觀察。所有執行期結論都待 M0–M6、O1–O3。
