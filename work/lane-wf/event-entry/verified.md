# event-entry: verified findings (workflow 2026-12-08; independent re-check applied)

## Verdicts
全部為靜態複查（exe 副本 work/original-client-run/game/ffxiv_dx11.exe、TC 表），沒有啟動或連線。自己重建的 xref 與腳本在 D:\Download\remake\work\lane-wf\event-entry-verify\（x.py、sh2.py、tt.py、aeh.py、fate.py、*.asm）。

## 修補相關（最重要）
1. **A 的掛點與暫存器 — CONFIRMED（MS）**
   - 0xb68051 = `call 0xb726b0`（位元組 e85aa60000 相符）。此時 rbx=fw、r15d=handler id、r14=target u64、bpl=type。
   - 查不到時：type 7 直接到 0xb68775（安靜結束）；其他走 0xb75540 中止。
   - 查到時：0xb6807a 比 `r14 == 0xE0000000`（mov eax 零延伸，所以 u64 必須正好是 0x00000000E0000000）→ 0xb68765 → 0xb75540。
   - cave 43 位元組反組譯正確：堆疊對齊正確，只用非揮發暫存器，0xb45e00(fw, id, NULL) 的參數順序正確。
2. **A 依賴的 0xb45e00 行為 — CONFIRMED（MS）**
   - 先查樹（0xb47d60）；沒有就用 `id>>16` 查 fw+0x50 的工廠（node+0x28 建立、+0x30 銷毀），插入 fw+0x40（0xb978f0）。
   - 接著呼叫 vf+0x858(handler, obj)，新建的再呼叫 vf+0x10。沒有工廠時回傳 0，所以 cave 回 0 時走原本的中止路徑。
   - obj=NULL 的建立是原生用法：0xb478d0 的 19 個常數 id 全都這樣呼叫。
3. **A 建立的 handler 會留著 — CONFIRMED（MS，比原文強）**
   - InclusionShop 的 vf+0x858 = 0xb43870：obj 為 NULL 時只做 `[h+0x60]++`。vf+0x860 = 0xb43960 做 `[h+0x60]--` 並回傳新值。
   - 樹的刪除函式 0xb47e40 共 6 個呼叫點（0xb3e7c1、0xb43310、0xb460fb、0xb4624a、0xb46532、0xb62991），每一個都先呼叫 vf+0x860，回 0 才刪。
   - 換區函式 0xb6a680 → 0xb461c0 只釋放 fw+0x98／+0xa0 兩格；0xb464a0 只釋放 fw+0xa8 那一組。所以 A／D 多出來的那一個引用沒有人釋放，換區後仍在。原 UNKNOWN 4 可視為已解（整個模組拆除 0xb45730 除外）。
4. **B — CONFIRMED（MS）**
   - 0x75432c 位元組相符；ecx = movzx r14w。0x46f300 查不到時原生就回 −1，呼叫端 `test eax,eax; js 0x754378` 後回傳 al=1。cave 回 −1 安全。
   - 0xa6ed60 只取 5 個參數（第 5 個在 [rsp+0x20]），送 opcode 0x77（119）ClientTrigger，與現有 0xF100 cave 的呼叫方式相同。
   - 0x46f300 的另外三個呼叫點（0x754507、0xa513e3、0xa51437）只做可用性／UI 狀態更新，不會 Show agent，不是繞過路徑。
   - 仍為 INF：系統選單點擊是否一定經過 vtable slot 203。
5. **C — CONFIRMED（MS），補一個行為差異**
   - 0xde700 前 9 位元組相符，函式內沒有跳進 0xde705–0xde708 的分支。
   - 原函式在列不存在、字串為空、或 `[x+0x29e98]==0` 時不做事；C 的 cave 一律送 CT，包括空白列。
6. **D — CONFIRMED（MS），表的描述要修**
   - 0x215aaa0 起是 5 筆 × 16 位元組的紀錄：{id0, id1, id2, 4 字元標籤（"ps4"、"ps5"、"lys"、空、…）}。0xb478d0 以 [0x215aaa0 + 16k + 4i] 讀 i=0..2。
   - 0x215aae8 是第 5 筆的 id2 = 0x40388（位元組 88030400 相符）。
   - 另外 3 個使用者（0x16383d0 GilShop 建構式、0x16392c0、0x163a890）用同樣 5 個基底位址讀表。
   - 0xb478d0 是 vtable 0x206ff18 的 slot 6，由 0xb45b49 在 `[module+0x38]==0` 時呼叫一次。
7. **cave 位置 — CONFIRMED（MS）**
   - .text 虛擬結尾 0x1fcdba2、raw 結尾 0x1fcdc00、.rdata 起點 0x1fce000。0x1fcdf40–0x1fcdfd3 在同一頁的零填區。
   - 專案內已用的 cave 最高到 0x1fcdf3f（store_page_cave 的 CAVE_END=0x1fcdf40），不重疊。lane-wf 其他資料夾沒有用到這段。

## 第 1 節（註冊）
8. **「hash +0x1f8 / list +0x100 不正確」— CONFIRMED（MS）**。0xb726b0：id=0 回 0；先比 deque 尾端元素的 `[h+0x20]`；bit31 搜 fw+0x100..+0x108 比 `[[p]+0x338]`；0x3C0000、0x3E0000 是單例；其餘走 0xb47d60。0xb47d60 的固定欄位（+0x60／68／70／78／80／88／90）與紅黑樹 fw+0x40（key node+0x20、值 node+0x28）都相符。
9. **0xb45e00 有 31 個呼叫點 — CONFIRMED 數量；分類有錯與漏**
   - **REFUTED：「Director | 0xb6a6dd」。** 那是換區函式 0xb6a680(fw, territoryType)（呼叫者 0x820264）：寫 fw+0x3c54、呼叫 0xb461c0，再讀 TerritoryType（表 0x5e=94）列 **+8** 的 u32，直接丟給 0xb45e00，沒有型別檢查；值為 0xD008E 時另加 0xD08C3。結果存 fw+0x98／+0xa0。+8 是 EXH 來源欄 22（ArrayEventHandler）；TC 1234 列中 214 列非零，全部是 0xD 型。
   - **漏列**：
     - 0xb46130：同樣讀 TerritoryType+8，沒有直接呼叫者（應為間接呼叫）。
     - 0xb462a0（由 0xb64fe0 呼叫）：走訪版面實例類型 0x31，讀 Level（表 0xa8）列 +0x18 的事件 id，排除型別 1，存進 fw+0xa8 的集合。
     - 0xb52b60：Lua 函式，把 Lua 第 2 個引數當 id 建立，掛到 handler+0x1f8。
     - 0xb71fc0：跳到 0xb45e00 的 thunk，有 16 個呼叫點（實際上原文數的 31 已含這個 jmp）。
   - thunk 呼叫點中 id 來源是動態的有兩個，沒追完：
     - 0x165ab60：`[src+0x18]`。src 像 Fate 表的列（Fate 在位移 0x18 有 u32 欄、0x174 有 u8 欄；TC 的值全是 0xD 型 61 列）— INF。
     - 0xc801c0：`[[obj]+0x6e0]`。
10. **「沒有任何伺服器封包能直接註冊任意 handler」— UNVERIFIABLE（降級）**。讀過的路徑都是「表列驅動」或常數，沒有看到封包欄位直接進 0xb45e00。但 0xb431d0 的 70 個巢狀呼叫點、0xc801c0、0x165ab60 的上游沒有追完。
11. **物件生成取 handler（0xb62300）— CONFIRMED（MS）**。kind=[obj+0x90]、baseId=[obj+0x84]，跳躍表 0xb626d4：2→列+4；3→列的 32 個 u32；5→0x50000|base 加 0xD0024／6E／6F／779；6→0x30000|base；7→EObj（0x7f4430，表 0x6a=106）列+0；12→0x1922120。
12. **工廠 — CONFIRMED（MS）**。0x3A 的工廠是 0x197c910：配置 0x2c8、0xb3e200(id|0x3A0000)、vtable 0x22c2340，不查列。
13. **ObjectSpawn 786 kind 7 的欄位 — 大致 CONFIRMED（MS，0xa84570／0x1635f20），三處更正**
    - +2：bit2（&4）進 obj+0x9c bit5（原文對）；**另外 bit1（&2）進 obj+0x9c bit2**（原文漏）。
    - +3：0x856040 寫 obj+0x97。值非 0 **且不等於兩個全域位元組（0x2959e2e、0x2959e2f）**才走 vf+0x140，否則走 vf+0x130。所以「非 0 就隱藏」不成立；哪一支是隱藏也是 INF。
    - +0 索引：封包位元組直接使用，沒有上限檢查。該格已有物件時會先呼叫它的 vf+0x1d8 再覆蓋。
    - 其餘相符：+4 base、+8 entity id、+0xc → 第 5 參數、+0x10 → 0x855f30（obj+0xf4，並 `obj+0x9b |= 0xc`）、+0x14 → obj+0x88、+0x18／+0x1c 半徑、+0x22 旋轉、+0x34..+0x3c 位置。列檢查 0x1635f94（列+6 位元組≠0 或 列+4 u16≠0）相符。
14. **表列 — CONFIRMED（MS，TC 表）**
    - EObj 2000088 列+0 = 0xB0014、列+6 = 3。帶 0xB0014 的 EObj 共 6 列（2000088、2001012、2001270、2005629、2007708、2010433）。
    - EObj 型別分佈與原文一致，沒有 0x3A、0x04 只出現在 ArrayEventHandler。
    - ENpcBase 1005244 帶 0x3A000A。InclusionShop 3801100 存在且全空。
15. **目標 — CONFIRMED（MS）**：0xE0000000 中止；0x99b4e0 找不到也中止；0xb65c4f–0xb65c6f 以本機玩家的 id 呼叫 0xb67ff0。0xb67ff0 一開始若 `[0x2918af0]`（本機玩家）為空就整個跳過（原文沒寫）。

## 第 2 節（MainCommand／網頁）— 全部 CONFIRMED（MS）
- UIModule vtable 0x204c090：slot 203=0x753e30、slot 204=0x754480、slot 89=0x7508b0、slot 92=0x750940。「247 格」我數到 252 個連續的 .text 指標，可能跨到下一張表，不影響結論。
- 0x753ebc `cmp eax,0x52` 之外走 0x754328。表 0x271e320：90→agent 221、68→220、37→105。
- agent 221：ctor 寫 [module+0x708]（(0x708−0x20)/8=221），vtable 0x20341d0，slot0=0x584970、slot3=0x5846c0。0x584970 取值 0..4，查表 0x2035500={1,2,3,4,5}，呼叫 0xde700。
- 0xde700 讀表 0x3c9=969（root.exl：WebURL），再呼叫 ShellExecuteA（IAT 0x1fce920，匯入名相符）。呼叫點正好三個：0xde76c、0xde7e7、0x907de6。0xde700 有 24 個呼叫／跳轉點；0xde790 有 2 個。
- TC WebURL 列 1–5 都是 `https://www.ffxiv.com.tw/link/…`。

## 第 3 節
- **0xb657b0 與 client opcode 0x118（280）— CONFIRMED（MS）**：條件、payload {u32 handler, u8 arg}、6 個呼叫點都相符。0xca3b20 傳 arg 1（預設 id 0x40122）。
- **待決型別由 INF 升為 MS**：0xb65a46 把 0x15 寫進佇列 0x2728c50 第 0 筆的 +0x28，也就是 0x2728c78；arg 在 0x2728c7c。
- **補充**：送 280 前還要 handler vf+0xc8(arg) 為真；另有一個全域旗標 bit2 為 1 時不送。
- OpenByKind 0xf5cf0 只有 1 個呼叫者（0x1699ec3）、0xb71640 有 3 個呼叫者 — CONFIRMED（限直接呼叫）。
- 「/gpose、/icam 會送 280 還是本機啟動」— 仍 UNVERIFIABLE（沒有解 CustomTalk 的 vf+0x658）。
- 「0xb67ff0 另外三個本機起始者（994／953／246）」— UNVERIFIABLE：0xb67ff0 共 10 個呼叫點，其中 0xa6d3a0 是 721 封包；其餘沒有逐一對應。

## 量測項
- fw 全域指標 0x295b1a0 — CONFIRMED（0xb43201 的 rip 參照）。
- fw+0x3ce8 在 EventStart 內確實有寫入（0xb682c8、0xb68366），但寫的是不是 handler id 沒有細讀 — 通過條件算 INF。
- 伺服器端：work/original-client-run 內沒有任何流程以 0xE0000000 當 721 的目標送出（只當「無效」常數用）；bridge_front.py 的 `_store_client` 確實已處理 CT 0xF101（OF_STORE_PAGE_MENU）。

## Corrected findings
# 無 NPC 開啟事件／視窗與玩家入口：複查後的結論（2026-12-08，純靜態，未實機）

四個修補的位元組都對得上，可以交給實作；原文有一處根因寫錯、四條建立路徑漏列、EObj「隱藏」欄位的說法不成立。標記：MS＝靜態量測；INF＝推論；UNK＝未知。位址都是 exe 副本的 RVA。

## 0. 與原文不同的地方（先讀）
1. **0xb6a6dd 不是 Director 路徑，是換區（MS）。** 0xb6a680(fw, territoryType) 讀 TerritoryType 列 +8（ArrayEventHandler 欄，u32），不檢查型別就交給 0xb45e00；存在 fw+0x98／+0xa0，下次換區由 0xb461c0 釋放。
2. **原文漏了四條建立路徑（MS）**：
   - 0xb46130：同樣讀 TerritoryType+8。
   - 0xb462a0：版面實例類型 0x31 → Level 列 +0x18 的事件 id，存 fw+0xa8，由 0xb464a0 釋放。
   - 0xb52b60：Lua 函式，把子 handler 掛到 handler+0x1f8。
   - 0xb71fc0：thunk，16 個呼叫點。其中兩個 id 是動態的：0x165ab60 取 `[src+0x18]`（INF 為 Fate 列）、0xc801c0 取 `[[obj]+0x6e0]`。
3. **「沒有伺服器封包能註冊任意 handler」降為未證實。** 讀過的路徑都是表列驅動或常數；巢狀的 70 個呼叫點與上面兩個動態 id 的上游沒有追完。
4. **A／D 建立的 handler 換區後仍在（MS，原為 UNK）。** NULL 物件的 vf+0x858 只做 `[h+0x60]++`；樹的 6 個刪除點都要 vf+0x860 回 0 才刪；換區只釋放 fw+0x98／a0／a8 自己的引用。所以引導封包整個連線送一次就夠。
5. **EObj 的 hidden 欄位不是「非 0 即隱藏」（MS）。** 0x856040：值非 0 且不等於全域位元組 0x2959e2e、0x2959e2f 才走 vf+0x140。那兩個位元組的執行期值不明。
6. **280 的待決型別是 0x15（21），MS**（0xb65a46 寫入 0x2728c78）。

## 1. handler 如何註冊
### 1.1 查找與建立（MS）
- 查找 0xb726b0(fw, id)：
  - id=0 回 0。
  - 先比 deque（fw+0x1f8..+0x210）尾端元素的 `[h+0x20]`。
  - bit31 為 1 搜 fw+0x100..+0x108，比 `[[p]+0x338]`。
  - 0x3C0000、0x3E0000 是單例。
  - 其餘走 0xb47d60：固定欄位（0xA0001→+0x60、0xE0000→+0x68、0x150001→+0x70、0x140001→+0x78、0x230001→+0x80、0xB0129→+0x88、0xB0130→+0x90），否則查 **fw+0x40 的紅黑樹**（head=[fw+0x40]、root=head+8；node：left+0、parent+8、right+0x10、isnil+0x19、key+0x20、handler+0x28）。
- 建立 0xb45e00(fw, id, obj)：
  - 查樹；沒有就用 `id>>16` 查 fw+0x50 的工廠樹（key node+0x20 u16、建立 +0x28、銷毀 +0x30），呼叫 `create(id & 0xffff)`，插入 fw+0x40。
  - 呼叫 vf+0x858(h, obj) 加引用；新建的再呼叫 vf+0x10。
  - 沒有工廠時回 0。
  - 已存在但 vf+0x18 為假且 vf+0x20 為假時，會重新呼叫 vf+0x10。
- handler 基本欄位：+0x20 id、+0x22 型別 u16、+0x24 bit0 就緒（vf+0x18 另要求所有子 handler 就緒）、+0x58 bit21 可由 UI 發起、+0x60 引用計數、+0x1f8..+0x200 子 handler。
- InclusionShop：
  - 工廠 0x197c910 不查列，vtable 0x22c2340。
  - vf+0x10 = 0x197c9f0：取表 0x39a（922，InclusionShop）的存取器，建立一個帶 handler 指標的回呼物件，以 `[h+0x20]` 當列 id 送出請求。**初始化是非同步的（INF）**，所以引導要先送、開店後送。
- fw 的全域指標在 0x295b1a0。

### 1.2 誰會建立（MS，0xb45e00 的 31 個呼叫／跳轉點）
| 來源 | 位置 | id 來源 |
|---|---|---|
| 物件生成 | 0xb62300 ← 0x5d45c0 ← 0x859200 | 見下表 |
| 啟動一次 | 0xb478d0（vtable 0x206ff18 slot 6，0xb45b49） | 常數與 0x215aaa0 表 |
| 換區 | 0xb6a680（0xb6a6fb、0xb6a71e）、0xb46130 | TerritoryType 列 +8；0xD008E 另加 0xD08C3 |
| 版面 | 0xb462a0 ← 0xb64fe0 | Level 列 +0x18，排除型別 1 |
| 任務 | 0xb69140（0xb692a6） | `0x10000 \| questId` |
| 巢狀 | 0xb431d0（70 個呼叫點）、Lua 0xb52b60 | handler 自己指定 |
| thunk | 0xb71fc0（16 個呼叫點） | 多為常數（0x110001、0x3F0001、`0x10000\|x`、`0x400000\|x`、`0x410000\|x`）；動態的兩個見 §0 |
| EventStart 內 | 0xb68730 | 事件開始後替玩家加引用 |

物件生成（0xb62300；kind=[obj+0x90]、base=[obj+0x84]）：
| Kind | 取法 |
|---|---|
| 2 | 列 +4 的 u32 |
| 3 EventNpc | 列開頭 32 個 u32，全部建立 |
| 5 | `0x50000\|base`，另依 base 加 0xD0024／0xD006E／0xD006F／0xD0779 |
| 6 | `0x30000\|base` |
| 7 EventObj | EObj（表 106）列 +0 |
| 12 | 0x1922120(obj) |

- 啟動常數：0xA0001、0x140001、0x150001、0xE0000、0x230001、0xB0129、0xB0130、0x390000–3，加上 0x215aaa0 表的 15 個 GilShop id。
- 0x215aaa0 表是 5 筆 × 16 位元組：{id0, id1, id2, 4 字元標籤}。id 為 0x40122–4、0x40125–7、0x40128–A、0x4020C–E、0x40386–8。
- ArrayEventHandler（0xD 型）在 TC 的成員型別只有 0x01、0x02、0x04、0x09、0x0B、0x0F、0x11、0x13、0x1A、0x1D、0x23，沒有 0x3A。

### 1.3 EventStart 721（0xa6d360 → 0xb67ff0）（MS）
- 參數：handler、target u64、type、arg、flags。
- 本機玩家指標 `[0x2918af0]` 為空時整個封包略過。
- 0xb68051 查找失敗：type 7 安靜結束；其他走 0xb75540。0xb75540 只在 `[fw+0x3c88]≠0` 時清掉待決欄位。
- 查到後：target 等於 0x00000000E0000000，或 0x99b4e0 找不到物件，都走 0xb75540。
- 玩家自己可以當目標（0xb65c4f–0xb65c6f 就是這樣呼叫）。

### 1.4 零程式碼修補的註冊者
**EObj：ObjectSpawn 786，kind 7**（0xa84570 → 0x1635f20）。欄位：
| 位移 | 欄位 | 說明 |
|---|---|---|
| +0 | 索引 | 必須 < 0x28 且沒被其他生成使用。封包值不檢查上限；該格已有物件時會先被呼叫 vf+0x1d8 再覆蓋。 |
| +1 | kind | 7 |
| +2 | 旗標 | bit1（&2）→ obj+0x9c bit2；bit2（&4）→ obj+0x9c bit5。語意 UNK。 |
| +3 | hidden | 寫入 obj+0x97。見 §0 第 5 點，需實測（例如 1 對照 0xFF）。 |
| +4 | EObj 列 | 列須存在，且列+6 位元組≠0 或列+4 u16≠0。 |
| +8 | entity id | 當 EventStart 目標。 |
| +0xc | layout id | |
| +0x10 | director 連結 | 寫入 obj+0xf4，並把 obj+0x9b 的 0xc 位元設起來。建議 0。 |
| +0x14 | owner | 寫入 obj+0x88。 |
| +0x18／+0x1c | 半徑 | +0x18 為 0 時用 +0x1c。 |
| +0x22 | 旋轉 | |
| +0x34..+0x3c | 位置 | |

- EObj 2000088 的列+0 = 0xB0014（旅館床）、列+6 = 3，通過列檢查。另有 5 列也帶 0xB0014。
- 物件消失時引用歸零，handler 被刪；換區後要重新生成。
- TC 沒有任何 EObj、ENpcBase 或 ArrayEventHandler 帶 0x3A000C。ENpcBase 只有 1005244（0x3A000A）與 1005423 帶 0x3A 型。
- 要讓 0x3A000C 可啟動，三條路：
  - **A**（建議）。
  - **D**。
  - **表列注入**：EObj 列+0、ENpcBase 的 32 格之一，或某個 TerritoryType 列的 +8。最後一項是這次新找到的，只在該區有效，會取代該區原本的陣列 handler，不建議。

**ENpc**：ENpcBase 的 32 個 id 全部建立（MS）。NpcSpawn 的隱藏欄位沒有追（UNK）。

## 2. ExecuteMainCommand 與網頁（全部 MS，與原文一致）
- UIModule vtable 0x204c090。slot 203 = 0x753e30(this, cmd)；slot 204 = 0x754480（可用性）。
- cmd−1 > 0x52 走 0x754328：0x46f300(cmd) 查表 0x271e320（0x65 筆 × 16；查不到回 −1）→ 0x46f0e0(agentModule, agentId, 0)。
- 90「官方網站」→ agent 221（vtable 0x20341d0，Show 0x5846c0，ReceiveEvent 0x584970）→ 按鈕 0..4 查表 0x2035500={1..5} → 0xde700(row)。
- 68 → agent 220；37 → agent 105。
- 0xde700：讀 WebURL（表 969）→ 0xde76c 呼叫 ShellExecuteA(0,"open",url,0,0,5)。列不存在、字串為空、`[x+0x29e98]==0` 時不做事。
- ShellExecuteA（IAT 0x1fce920）只有三個呼叫點：0xde76c、0xde7e7（0xde790，原始字串，2 個呼叫者）、0x907de6（字串來源未追）。
- 0x46f300 的其他呼叫點只做可用性與 UI 狀態，不會開 agent。

## 3. 直接入口
- **UI 發起事件 0xb657b0(fw, handlerId, arg)（MS）**：
  - 條件：沒有進行中或待決事件、handler 已註冊、`[h+0x58]` bit21、vf+0x18 為真、vf+0xc8(arg) 為真。
  - 以型別 0x15 排進佇列 0x2728c50。
  - vf+0x658 回傳 bit1 為 1 時在本機呼叫 0xb67ff0（目標是玩家）；否則送 **client opcode 0x118（280）{u32 handler, u8 arg}**。
- 6 個呼叫點：
  | 呼叫點 | handler | arg |
  |---|---|---|
  | 0x9a6101（EnterGPose） | 0xB0129 | 2 |
  | 0x9b0856（EnterIdleCam） | 0xB0130 | 3 |
  | 0xca3b20 | 常駐 GilShop（預設 0x40122） | 1 |
  | 0x190ce3f | 動態 | 4 |
  | 0xb6c67f、0xb73ab6 | fw 內部 | — |
- OpenByKind 0xf5cf0 只有 Lua 一個呼叫者。沒有找到聊天指令或物品使用直接開店的路徑（限直接呼叫）。
- 沒有做：TextCommand／ItemAction 逐列掃描、vtable 間接呼叫。
- 結論（INF）：handler 可註冊後，任何伺服器認得的封包（`/s 商城`、物品使用、CT）都能當入口。

## Corrected patches
# 修補（全部未套用；位元組與 work/lane-wf/event-entry/patch.json 相同，複查後不需改）

格式 (rva, orig, new)，先寫 cave 再寫 hook。cave 在 0x1fcdf40–0x1fcdfd3，這段在 .text 的 raw data 之外，執行期要斷言為零。它不與現有 cave 重疊（現有最高到 0x1fcdf3f），也在 .rdata 起點 0x1fce000 之前。

## A. EventStart「只註冊」引導封包（建議）
```
(0x1fcdf40, '00'*43, '4883ec28e86747bafe4885c07518b9000000e04939ce750e4889d94489fa4531c0e89a7eb7fe4883c428c3')
(0xb68051, 'e85aa60000', 'e8ea5e4601')
```
- cave：先做原本的 0xb726b0 查找；只有查不到且 r14 等於 0xE0000000 時才呼叫 0xb45e00(rbx=fw, r15d=id, 0)。之後原流程在 0xb6808a 因目標是 0xE0000000 走 0xb75540，不開始事件。
- 用法：
  1. 玩家物件存在後（進圖完成），送 721 {target u64 = 0x00000000E0000000, handler = 0x3A000C, type 1, flags 0, arg 0}。
  2. 之後以玩家 entity id 為目標送 721 + EventPlay。
- **整個連線送一次就夠**：這個引用沒有人釋放，換區後仍在。重送無害（查得到就不會再建立）。
- 限制：
  - 只送有工廠的型別（0x3A 已確認不查列；其他型別的工廠沒有逐一檢查）。
  - 用戶端有待決事件時不要送，0xb75540 會把它清掉。
  - 初始化是非同步的列請求，引導與第一次開店之間要留間隔（M3c 量）。
- 現有伺服器沒有任何流程以 0xE0000000 當 721 的目標，所以一般 EventStart 的行為不變。

## D. 純資料替代（4 位元組）
```
(0x215aae8, '88030400', '0c003a00')
```
- 把表第 5 筆的 id2（0x40388）換成 0x3A000C，啟動時由 0xb478d0 建立一次。要在 ResumeThread 前寫入，.rdata 需先改保護。
- 代價：GilShop 0x40388 不再常駐。同表另有 3 個使用者（0x16383d0、0x16392c0、0x163a890）；INF 為不受影響，因為它們只處理 GilShop。
- 一次只能換固定的 id。可與 A 並存。

## B. 系統選單「官方網站」（MainCommand 90）→ ClientTrigger 0xF101 {p1=90}
```
(0x1fcdf70, '00'*54, '6683f95a7405e985134afe4883ec38b901f10000ba5a0000004531c04531c9c744242000000000e8c40daafe4883c438b8ffffffffc3')
(0x75432c, 'e8cfafd1ff', 'e83f9c8701')
```
- cmd 等於 90 時送 CT 並回 −1（等同原生的「查不到」，呼叫端直接結束）；其他 cmd 原樣跳到 0x46f300。
- 伺服器端 0xF101 已存在（`_store_client`，開關 OF_STORE_PAGE_MENU）。
- 與 OF_STORE_WEB 的「官方網站 → 迴路網頁」互斥。
- 可用性檢查（slot 204）仍在 B 之前生效。

## C. OpenWebURL(row) → ClientTrigger 0xF102 {p1=row}（選用，不建議與 OF_STORE_WEB 同開）
```
(0x1fcdfb0, '00'*35, '4883ec3889cab902f100004531c04531c9c744242000000000e8920daafe4883c438c3')
(0xde700, '4883ec38e847bd7100', 'e9abf8ee0190909090')
```
- 24 個呼叫點全部改送 CT。
- **行為差異**：原函式在列不存在、空字串或守門欄位為 0 時不做事；C 一律送 CT，包括空白列。伺服器要自己忽略不認得的列。
- 0xF102 的伺服器端尚未實作。
- 0xde790 與 0x907de6 的 ShellExecute 不受影響。

## 建議組合
- **商城頁（InclusionShop 0x3A000C）**：A + 現有表列注入。入口先用現有的聊天指令，再加 B。D 只當 A 的備援。
- **網頁商城**：不需修補；WebURL 全列改寫已涵蓋「官方網站」的五顆按鈕（列 1–5）。不套 C。
- **幻想試穿（0xB0014）**：零修補。生成 EObj 2000088（或另外 5 列之一）註冊，再對它或玩家送 721。也可以用 A 的引導直接註冊 0xB0014，省掉 EObj 的隱藏與索引問題；0x0B 的工廠存在，但 CustomTalk 工廠是否檢查列沒有讀。

## 零輸入實機量測
| 編號 | 做法 | 通過條件 |
|---|---|---|
| M0 | 啟動後讀 0x1fcdf40、0xb68051、0x75432c、0x215aae8 | 與修補位元組相符 |
| M1（基線） | 走訪 `[[0x295b1a0]+0x40]` 的樹（root=head+8，key node+0x20，值 node+0x28，nil 旗標 +0x19） | 15 個 GilShop、0xB0129、0xB0130、0x390000–3、0xA0001 等都在；0x3A000C 不在；目前區域的 TerritoryType+8（0xD 型）在 |
| M2 | 送 786 kind 7、base 2000088、索引用未使用的格子；hidden 分別用 0、1、0xFF 做 A/B | 樹出現 0xB0014，`[h+0x60]`=1；記錄哪個 hidden 值看不到物件（截圖）；despawn 後節點消失 |
| M2b | 以該 EObj、再以玩家為目標送 721 + scene | 記錄 fw+0x3c88 與 fw+0x3ce8 的變化；視窗開啟（截圖） |
| M3（A） | 送引導 721 {0xE0000000, 0x3A000C} | 樹出現 0x3A000C，`[h+0x60]`=1，fw+0x3c88 不變。同時讀 `[h+0x24]` bit0 何時變 1（初始化耗時） |
| M3b | 以玩家為目標送 721 + EventPlay | InclusionShop 視窗開啟（截圖；需表列） |
| M3c | 引導與開店同批送，對照隔 1 秒 | 記錄兩者結果 |
| M4（D） | 只套 D | 啟動後樹就有 0x3A000C |
| M5 | 換區後再走訪樹 | 預期 A／D 的節點仍在、`[h+0x60]` 仍為 1；舊區的 0xD 型節點換成新區的 |
| M6 | 對 0x40122 以玩家為目標送 721 | 記錄玩家當目標與空白列 handler 是否可開始 |

## 需擁有者輸入的量測
- O1（B）：點「官方網站」→ 前端記錄 CT 0xF101，沒有開瀏覽器。
- O2（OF_STORE_WEB，不套 B／C）：點「官方網站」→ 五顆按鈕各自開迴路頁，記錄 from=1..5。
- O3：`/gpose`、`/icam` → 是否收到 client opcode 280 {0xB0129, 2}／{0xB0130, 3}。若有，回 721（玩家為目標，**type 21**）+ 177。

## Remaining unknowns
1. **是否有封包能直接註冊任意 handler**：未證實也未否定。沒追完的有：
   - 0xb431d0 的 70 個巢狀呼叫點。
   - 0xc801c0（id 取自 `[[obj]+0x6e0]`）的上游。
   - 0x165ab60（id 取自 `[src+0x18]`）的上游；src 推測是 Fate 表列（INF）。
   - 0xb46130 的間接呼叫者。
2. **EObj 隱藏**：0x856040 比較的兩個全域位元組（0x2959e2e、0x2959e2f）執行期值不明；vf+0x140 與 vf+0x130 哪個是隱藏也是 INF。封包 +2 旗標兩個位元（→ obj+0x9c bit2、bit5）的語意不明，「可否選取」沒有靜態結論。現有伺服器已用掉哪些 EObj 索引，沒有逐一盤點。
3. **初始化競態**：InclusionShop 的 vf+0x10 送出列請求後多久 `[h+0x24]` bit0 才為 1；EventStart／EventPlay 是否等 vf+0x18。靜態未判定（M3、M3c）。
4. **B 的涵蓋範圍**：系統選單點擊與快捷列是否都經 UIModule slot 203，為 INF；有沒有別處直接 Show agent 221 沒有全域搜尋（O1）。
5. **`/gpose`、`/icam`** 會送 280 還是本機啟動：CustomTalk 的 vf+0x658 沒有解。
6. **0xb67ff0 的 10 個呼叫點**只確認了 0xa6d3a0（721 封包）與 0xb65c6f（UI 發起）；其餘 8 個的觸發來源沒有對應。原文說的「994／953／246」無法查證。
7. **fw+0x3ce8 的語意**：只確認 EventStart 會寫（0xb682c8、0xb68366），沒有確認寫的是 handler id。量測時連同 fw+0x3c88 一起記錄。
8. **其他型別的工廠是否檢查列存在**：只讀了 0x3A。用 A 註冊 0x0B、0x04、0x1B 之前要先讀各自的工廠與 vf+0x10。
9. **第 3 題仍未做完**：
   - TextCommand／ItemAction 逐列掃描。
   - vtable 間接呼叫。
   - 0x190cc80 的 handler 來源。
   - 0x907de6 的 ShellExecute 字串來源。
10. **CT 0xF101／0xF102** 與用戶端既有 ClientTrigger 指令值是否衝突，沒有複查（原文說無法靜態排除）。
11. **InclusionShop 開啟後的流程**（scene 參數、購買 yield）沒有複查。
12. **D 的副作用**：0x16392c0、0x163a890 兩個讀表函式沒有細讀。
13. **UIModule vtable 的格數**（原文 247，我數到 252 個連續指標）沒有對到確切邊界；slot 203／204 的位置已確認，不受影響。
14. 沒有任何實機觀察；所有執行期結論待 M0–M6、O1–O3。
