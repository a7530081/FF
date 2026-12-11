# FittingRoomStore「幻想試穿」: static reverse-engineering findings (TC 7.3, build 2026.11.05)

Scope: offline static analysis only of the exe copy (SHA-256 d0a0673b3869f208b786fdc4741174b8ea27e6604d441df82c6b5fcd2d1ead10, byte-identical to work/original-client-run/game/ffxiv_dx11.exe). Nothing was launched or connected. RVAs below are relative to image base 0x140000000.

Labels: **V** = verified in disassembly or local data at the address or file given. **I** = inferred, not checked. Nothing here is live behaviour. Every live question is listed in patch-proposal.md §6.

Helper scripts and dumps in this folder:
- strs.py, calls.py, imm.py, luareg.py, ct_cmds.py, reach.py, sheet_rows.py, find_logmsg.py, letter_rx.py, sends_scan.py
- re_*.asm disassembly dumps
- build_patch.py and patch.json

## Q1. How the window opens; can the server open it at will

1. Inn bed Lua (V, Lua AST)
   - Bed event: CustomTalk row 20 「CmnDefInnBed」, handler 0xB0014 (720916), file `game_script/custom/000/cmndefinnbed_00020.luab` (probe output: lua_probe_innbed.txt).
   - `OnScene00003` calls `PlayBGM(FITTINGSHOP_BGM)`, then `A0_3:OpenLuaUI(OPEN_LUA_UI_FITTING_SHOP)` (byte 9627), then FadeOut.
   - `OnScene00000` is the bed menu.
   - Constants: prefix string `OPEN_LUA_UI_` at 0x20695b8, used at 0xb45a54. Values come from sheet OpenLuaUI (id 970); row 9 is `FITTING_SHOP`.
2. Lua binding (V)
   - `OpenLuaUI` is registered in 0xb4fa90 (list in luareg_b4fa90.txt).
   - Its thunk 0x16c8400 jumps to `[fw+0x1e8]` vtable 0x2171bf8, slot +0x388, which holds 0x1699d30.
   - 0x1699d30 reads kind and params, stores the kind at handler+0x334, and calls UIModule OpenByKind 0xf5cf0(uiModule, kind, params, count).
   - Kind 9 reaches agent 0x18e vf3 Show (V): 0xf5d5c computes index = kind-1 into the table at 0xf62e4 (bounded by 0x27). Entry 8 = 0xf5e32, which does GetAgentByInternalId(0x18e) at 0xf5e39 and calls vf+0x18 at 0xf5e52. A 3-entry override table at 0x1fe7808 is checked first (0xf5d30).
   - Close counterpart: 0xf6390 kind 9 (0xf64ea), called from event end 0xb4b0a8 (re_f6390.asm).
3. Agent FittingShop
   - Id 0x18e (398) (I: from AgentModule ctor 0x467670, which stores the agent at +0xc90).
   - Ctor 0xdd4540, vtable 0x208e1f0 (V).
   - vf0 ReceiveEvent 0xdd4b00, vf3 Show 0xdd45e0, vf5 Hide 0xdd4920, vf6 IsActive 0x45d8b0 (`[+0x20]` addon id) (V).
   - Hide ends with 0xb67aa0(fw,0,0), which resumes the Lua coroutine suspended in OpenLuaUI (lua_resume 0x5be9e0 on handler+0x328) and clears handler+0x334 (V).
   - The bed scene therefore continues only after the window closes.
4. Show 0xdd45e0 (V)
   - Allocates 0x1360 bytes of data at `[agent+0x28]`.
   - Picks the FittingShop row from a UIModule config dword: 4/5→row 2, 6→3, 7→4, otherwise 1.
   - Writes data+2 = 1001/2001/3001 and requests sheet FittingShop (0x420 = 1056).
5. Server opening it at will (I)
   - The server can send EventStart for handler 0xB0014 on a present target, then EventPlay scene 3. This is the same event flow as the bed.
   - Not verified: whether the event works away from a bed, and which target it needs. This must be measured live.
6. Server-driven second scene while scene 3 is suspended (V on the client code; unsafe, not recommended)
   - The buffered scene (0xb67d90, fw+0x3d10/+0x3d18) is consumed in the fw update 0xb6bacd at 0xb6c030, after the pending queue drains, through 0xb747b0.
   - 0xb747b0 resets handler+0x78/+0x80/+0x90.
   - So a server EventPlay Yes/No inside this event would clobber the suspended OpenLuaUI state.

## Q2. Where the product list comes from

All products come from local sheets (V). There is no product-list packet.

1. Categories (V)
   - FittingShop 1056 has up to 32 u16 category ids. Load callback 0xdd4e00 writes them to data+8+0x70*i (re_dd4e00.asm).
   - FittingShopCategory row byte +4 is a display id, checked at 0xdd5300 against the lists at agent+0x44.
   - Every TC row has 0, so no category is gated (V, local sheet).
2. Items (V)
   - Selecting a category (0xdd53c0) requests FittingShopCategoryItem (0x40f = 1039) at 0xdd5431, with callback 0xdd5510 (re_dd53c0.asm, re_dd5510.asm).
   - Entries are 0x388 bytes in the vector data+0xe10..+0xe18:
     - +0: dword id from subrow column 0 (0xdd58dc). This is an Item row, or a FittingShopItemSet row when ≥ 1,000,000.
     - +0x80*k: set pieces, with the item id at +0 and the slot at +8.
     - +0x380: piece count.
3. Server opcode 281 (0x119): display-id lists (V chain)
   - Chain: dispatch 0x17c40bf → 0xa89050 → UIModule vf+0x130 → agent[0xc90] → 0xdd4c10 → 0xdd6de0(agent, 10 bytes, 0) (re_dd6de0.asm).
   - Bytes before the first zero go to all three lists (+0x30, +0x3a, +0x44). Bytes after it go only to the later lists.
   - The raw bytes are also stored at +0x4e and +0x58.
   - If the window is open, it prints LogMessage 5771.
   - Payload length is not measured; the handler reads 10 bytes.
4. Item gating (V)
   - Subrow byte +4 is the item display id. It is compared at 0xdd55b1–0xdd5630 against list +0x30, +0x3a or +0x44, depending on whether the category equals data+2.
   - A match in list +0x30 also sets the 「新品」 flag (0xdd58f1).
   - Category 1 「推薦商品」 uses display ids 4–9, and about 51 other items use 4 or 6 (V, work/lane-store/fsci.pkl).
   - Consequence (I): without packet 281, category 1 and the gated items are probably empty. The server should send 281 with e.g. `04 05 06 07 08 09 00 00 00 00` before or while opening the window. Measure live.
5. A debug "set/reset displayId" command exists at 0xdd4d17 (V, string reference). It is not used.

## Q3. The button handler and the reachable selection state

1. Addon (V)
   - FittingRoomStore vtable 0x2102af8. The ULD loader vf46 0x1383a80 uses the string 0x2101f60.
   - OnSetup 0x1383aa0 (re_1383aa0.asm):
     - 0x642280(addon, 0x1b) returns the component of node 27, the button with Addon 14643 「前往官網商城」 (I: 0x642280 returns the component, not the node).
     - `[comp+0xa8]` is its owner node.
     - 0x62d840 registers AddEvent(type 0x19 ButtonClick, param 0) on that node, at 0x1383b30–0x1383b5f.
2. Addon ReceiveEvent 0x1384540, case 0x19 at 0x1384964 (V)
   - param 0 → FireCallbackInt(0) (0x63d940, at 0x1384984).
   - param 1 (settings icon) → value 3.
3. Agent ReceiveEvent 0xdd4b00 (V)
   - kind 0 → 0xdd6ac0(this, values, count).
   - kind 1 → data+0x114c.
   - kind 2 with value 0 → Hide.
4. 0xdd6ac0 dispatch (V, re_dd6ac0.asm)
   - Prologue: `rdi = agent` (0xdd6ad2).
   - Value v → jump table 0xdd6ce8 index v+2. The entries are i32 image-base-relative: `lea rcx,[image base]; mov r10d,[rcx+r9*4+0xdd6ce8]; add r10,rcx; jmp r10` at 0xdd6af2–0xdd6b04.
   - Entries by value:
     - −2 → Hide.
     - −1 → close confirmation Yes/No (Addon 14649), built at 0xdd6b07–0xdd6b72:
       - text from 0x45de60(agent, 0x3939)
       - struct at rsp+0x50; listener at +0x90 = agent, kind at +0x98 = 2, parent addon id at +0xa2
       - opened through UIModule vf+0x40 → 0xe65c0; the dialog id is stored at data+0x1154
     - **0 → 0xdd6b8b `mov ecx,0x13 ; call 0xde700`, then jmp to exit 0xdd6cd1.** 0xde700 resolves the WebURL row (sheet 969, via 0x7fa450) and calls ShellExecuteA. WebURL 19 = `https://www.ffxiv.com.tw/link/Store` (V, local sheet; never contacted).
     - 1 → category select 0xdd53c0.
     - 2 → item select: the packed value is split into data+0x1148 (selected flag), +0x1149 (entry index) and +0x114a (sub index); then preview 0xdd7010 and 0xdd6100.
     - Category select 0xdd53c0 clears all three selection bytes (0xdd5436 +0x1148 = 0, 0xdd5441 +0x1149 = 0, 0xdd544c +0x114a = 0) (V). A stale selection therefore cannot survive a category change.
     - 3 → opens addon 0x31f (settings).
5. State reachable at 0xdd6b8b, through `rdi` = agent and `[rdi+0x28]` = data (V; field uses cited)

| Field | Meaning | Evidence |
|---|---|---|
| word data+4 | current category slot (< 0x20) | 0xdd53d4/0xdd53e3 |
| word data+8+0x70*slot | FittingShopCategory row id | 0xdd54d9 |
| byte data+0x1148 | an entry is selected | 0xdd6bff |
| byte data+0x1149 | entry index into vector +0xe10 (stride 0x388) | 0xdd709a/0xdd70a9 |
| byte data+0x114a | sub index; 0xff = whole set | 0xdd70c5 |
| dword entry+0 | Item id, or FittingShopItemSet id ≥ 1,000,000 | 0xdd70b5 |
| dword entry+0x380 | piece count | 0xdd70e2 |
| dword entry+0x80*(sub+1) | piece item id | 0xdd713f |

6. Option C, no code patch (V for direct calls; indirect calls not followed)
   - The client never reports the selection to the server.
   - A direct-call walk of depth 6 (reach.py) from 0xdd7010, 0xdd6100, 0xdd53c0, 0xdd5510, 0xdd5300 and 0xdd4e00 reaches no packet sender.
   - Positive control: the same walk from 0xdd6ac0 finds the OpenWebURL path.
   - The button itself only calls ShellExecute. The server sees nothing.

## Q4. Patch options

See patch-proposal.md. Summary (V on bytes, I on runtime):
- **B (recommended).** Repoint the jump-table entry for value 0 at 0xdd6cf0 (`8b6bdd00` → `40ddfc01`) to a 158-byte cave at 0x1fcdd40. The cave sends ClientTrigger cmd 0xF100 with the selection, then jumps to the normal exit.
- **A.** Same cave, reached by overwriting 0xdd6b8b with `jmp cave` plus 5 nops.
- **A2.** A client-local native Yes/No modelled on 0xdd6b07. It is not built because it needs a second hook at the kind default branch 0xdd4b2e.
- **C.** Not feasible: the client sends no selection.

ClientTrigger (opcode 119) is sent by 0xa6ed60(ecx cmd, edx p1, r8d p2, r9d p3, 5th arg p4). The payload layout was verified at 0xa6edbd: +0 cmd, +4 p1, +8 p2, +0xc p3, +0x10 p4, +0x18 u64 0.

Command collision check:
- No direct-immediate call site uses 0xF100 (ct_cmds.txt, V).
- 73 call sites load the command from a register. They are unresolved, so a collision cannot be fully excluded (I).

## Q5. Text: button label and where a price can be shown

1. Label (V for the pattern, I for runtime persistence)
   - Setter: 0x65af30 (component, utf8*) reads the text node at `[comp+0xc8]` and calls 0x62fe40.
   - Verified call pattern: `GetAddonText 0x95e0c0(textModule, id) → 0x65af30(component, text)` at 0x1079bae/0x1079bb9, and at 0x104ece2, where it is applied directly to a 0x642280 result.
   - The optional label cave at 0x1fcdde0 is hooked at OnSetup 0x1383b64 (`mov edx,4`). It does: GetComponent(addon, 0x1b), then SetText(comp, "購買"), then replays `mov edx,4` and jumps back to 0x1383b69.
   - Addon rows whose text is exactly 「購買」 exist (3885, 6956, 9275), but their owning window was not identified. The label is therefore an **adaptation (改編)**.
   - Persistence (V within the stated scope): the immediate 0x3923 (Addon 14643) occurs nowhere in .text, so the label text comes only from the ULD. No function in the FittingRoomStore vtable range 0x1383000-0x1385190 calls 0x65af30. The nearby callers 0x1385a4e/0x1385adb/0x1385b8a belong to 0x13858a0, which is referenced from a different vtable at 0x2103120. Inherited base-class slots were not examined. Live confirmation is still listed.
2. Price display
   - Native price text inside this window: none. No node takes a price (layout: work/lane-store/uld/fittingroomstore/fittingroomstore-layout.json).
   - Recommended: SystemLogMessage from the server.
     - Before the purchase: a server two-press confirmation, using row 1946 「用「Item p2」×p3 交換了「Item p4」×p5」 as the receipt after the purchase.
     - Insufficient funds: row 5282.
     - Use opcode 598 (4 params, 32 B) with params [36656, price, item, 1] (layout from docs/original-client-inventory-packets.md).
   - Addon 8894 is an exchange Yes/No text with parameters, but no path to format it from this agent was found (I).
   - A client-local Yes/No (A2) could show a fixed string. Showing a per-item price there would need the price in client memory, which the server cannot supply without another patch.

## Q6. Delivery: 「特典與商城道具郵件」 mailbox (Addon 1808–1811)

1. Client claim flow (V, re_4fc900.asm, re_4fd630.asm)
   - Mail agent ReceiveEvent 0x4fc900, kind 3 → Yes/No with Addon 1811 text (0x713) and buttons 0x714/0x715.
   - Callback kind 9 → 0x4fd4a1, where Yes = 0.
   - A 10 s cooldown is kept at [r14+0x48].
   - Then 0x925560 sends **client opcode 0x160 (352)** with an 8-byte zero payload, through 0x45c3e0.
2. Client opcode 0x15f (351) is sent by 0x924280/0x924370 (V).
   - These are slots 3 and 11 of vtable 0x205cd70, an InfoProxy class (V); vtable refs at 0x90e257, 0x923a96, 0x953c76 and 0x954e6a.
   - Inferred: this is the request for the list of mail items.
   - Mail list entries are 0xe8 bytes (0x925280, V).
3. Server → client (partly read, layouts unknown)
   - 847 → 0x18c5480 (kind at payload+0x8c compared with 0x29e/0x2a4; item ids mod 500000).
   - 641 → 0x18c5400 → InfoProxy 9 0x925a70. Because LogMessage 81 「搜尋結果已更新」 is used there, this is probably search, not mail (I).
   - 376 → 0x18c5390 (InfoProxy 3).
   - The server-side dispatch entries numbered 351/352 belong to the other direction. Do not confuse them with the client opcodes.
4. Conclusion
   - Mail delivery needs the server reply layouts for the list (answer to 351) and the claim (answer to 352). These are not decoded.
   - Delivering straight to the bag with the existing inventory packets is the dependable first step. Record mail delivery as a gap.

## Cave reservation

- Purchase cave: 0x1fcdd40..0x1fcdddd.
- Label cave: 0x1fcdde0..0x1fcde11.
- Both are in the .text page tail. VirtualSize ends at 0x1fcdba2 and raw data ends at 0x1fcdc00; the rest up to 0x1fce000 is loader zero-filled. The page is RX like the other caves.
- Existing users:
  - launch_mem E4 0x1fcdbb0..
  - E5 0x1fcdc20 and 0x1fcdc60
  - E10/automove 0x1fcdc80..0x1fcdd1b
- Two searches for `0x0?1fc[de]xxx` (2026-12-06): ripgrep over all non-ignored files, and grep -rI over work/, src/, tools/, config/, state/ and docs/ (py, json, md, cs, ps1, cmd, txt, toml, yaml, asm; excluding world-evidence-pack and this folder). Neither found anything between 0x1fcdd1c and 0x1fcdfff. Addresses above that are only the page end 0x1fce000 and IAT slots 0x1fce098/0x1fcec60.
- This is a point-in-time check: other lanes run concurrently, so reconcile before merging into launch_mem.py.
- The region 0x1fcde12..0x1fcdfff remains free.
