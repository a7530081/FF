# Patch proposal: buy from 「幻想試穿」 with 戰利水晶 (Item 36656)

Scope: static analysis only. The byte checks come from `build_patch.py`. Run it with `work/original-client-study/venv/Scripts/python.exe -B build_patch.py --json patch.json`; all 17 checks pass. Runtime effects are inferred until measured live (§6). This flow is an adaptation (改編): the original button opens the official web store.

## 1. Ranking

| Rank | Option | Change | Risk | Server receives |
|---|---|---|---|---|
| 1 | **B: jump-table redirect** | 4 bytes at 0xdd6cf0, plus a 158-byte cave | Lowest. No instruction is overwritten. The redirect fires only on button value 0, in the same register and stack state as the original target. | ClientTrigger 119, cmd 0xF100, with the selection |
| 2 | A: inline hook | 10 bytes at 0xdd6b8b, plus the same cave | Low. It overwrites a 2-instruction case body whose only entry is the jump table (V). | same as B |
| 3 | Label (optional, adaptation) | 5 bytes at 0x1383b64, plus a 50-byte cave | Low to medium. It runs in OnSetup. If 0x642280 or the setter is mis-identified, the client crashes on window open. | nothing |
| 4 | A2: client Yes/No | second hook at 0xdd4b2e, plus a cave | Medium. More code, and the Yes value (0) is inferred. Not built. | same as B, after Yes |
| — | C: no patch | — | Not feasible. The client sends no selection (findings Q3.6). | nothing |
| — | Server EventPlay Yes/No during scene 3 | — | Unsafe. It clobbers the suspended OpenLuaUI handler (findings Q1.6). | — |

## 2. Exact bytes (launch_mem.py form `(rva, orig_hex, new_hex)`; write the cave first, then the redirect)

### Option B (recommended)
```
(0x1fcdd40, '00'*158,
 '488b472831d24531c04531c9c7442420000000004885c07476440fb748044183f920730c4d6bd170460fb74c1008eb034531c980b8481100000074530fb688491100004869c9880300004c8b90100e00004c8b98180e00004d29d34c39d9732f4901ca418b12440fb6804a1100004181f8ff0000007418453b8280030000730f418d4801c1e107418b0c0a894c2420b900f10000e8870faafee9f38ee0fe')
(0xdd6cf0, '8b6bdd00', '40ddfc01')
```
The table entry is an image-base-relative i32. Before: 0x00dd6b8b. After: 0x01fcdd40. The dispatcher at 0xdd6af2–0xdd6b04 adds the image base (V).

### Option A
Same cave. Then:
```
(0xdd6b8b, 'b913000000e86b7b30ff', 'e9b0711f019090909090')
```

### Cave logic (V by disassembly of the cave bytes; field meanings in findings Q3.5)
```
rax = [rdi+0x28]                          ; data (rdi = agent from 0xdd6ad2)
edx = p1 = 0; r8d = p2 = 0; r9d = p3 = 0; [rsp+0x20] = p4 = 0
if rax:
  slot = word[rax+4]; p3 = slot<0x20 ? word[rax+8+0x70*slot] : 0       ; FittingShopCategory row
  if byte[rax+0x1148]:                                                ; selected
    off = byte[rax+0x1149]*0x388; if off < [rax+0xe18]-[rax+0xe10]:
      e = [rax+0xe10]+off; p1 = dword[e]                              ; Item id or ItemSet id >= 1000000
      p2 = byte[rax+0x114a]                                           ; 0xff = whole set
      if p2 != 0xff and p2 < dword[e+0x380]: p4 = dword[e+0x80*(p2+1)]  ; piece item id
call 0xa6ed60(0xF100, p1, p2, p3, p4)      ; ClientTrigger, opcode 119
jmp 0xdd6cd1                               ; normal exit, al = 0
```
Stack: the function does `push rdi; sub rsp,0xb0`, so rsp is 16-byte aligned at the call. The shadow space and [rsp+0x20] lie inside its own frame (V, 0xdd6aca/0xdd6acb). The window stays open.

### Label (optional, adaptation 改編)
```
(0x1fcdde0, '00'*50, 'ba1b0000004889f1e8934467fe4885c0740f4889c1488d150f000000e82fd168feba04000000e95e5d3bffe8b3bce8b2b700')
(0x1383b64, 'ba04000000', 'e977a2c400')
```
Behaviour:
- `comp = 0x642280(rsi=addon, 0x1b)`. If comp is not null, call `0x65af30(comp, "購買")`.
- Then `mov edx,4` and `jmp 0x1383b69`.
- The text is a cave literal. Its wording matches Addon 3885/6956/9275, but those rows' owning windows are unverified, so the label is an adaptation.

### Revert
Write each `orig` back in reverse order: the redirect first, then the cave (zeros). Every original is stored in patch.json.
- B: `0xdd6cf0 ← 8b6bdd00`.
- A: `0xdd6b8b ← b913000000e86b7b30ff`.
- Label: `0x1383b64 ← ba04000000`.

### Guard
Before writing, launch_mem should compare `orig` with live memory, as it does for E3/E4/E5/E10, and skip the patch on a mismatch. The cave range 0x1fcdd40..0x1fcde11 must read as zero. Do not combine A and B.

## 3. Packet the server receives (ClientTrigger, client opcode 119; layout V at 0xa6edbd)

| Offset | Size | Field | Value |
|---|---|---|---|
| +0x00 | u32 | cmd | 0xF100 (61696). Custom; no direct-immediate client site uses it. |
| +0x04 | u32 | p1 | entry id. Item row, or FittingShopItemSet row ≥ 1,000,000. 0 = nothing selected. |
| +0x08 | u32 | p2 | sub index (0..7) or 0xff = whole set. 0 when nothing is selected. |
| +0x0c | u32 | p3 | FittingShopCategory row id, or 0. |
| +0x10 | u32 | p4 | piece item id when p2 selects one piece, else 0. |
| +0x18 | u64 | — | 0 |

## 4. Server flow (adaptation 改編)

1. **Open**
   - Bed menu: EventStart 0xB0014, then EventPlay scene 3. The Lua calls `OpenLuaUI(FITTING_SHOP)`.
   - Send **281** with display ids `04 05 06 07 08 09 00 00 00 00` so that 推薦商品 and the gated items appear (I; measure).
2. **Press 購買 → 0xF100**
   - p1 = 0: nothing selected. Send SystemLogMessage with a "select an item" row. The row is still to be chosen; this is a gap.
   - Resolve the product: p4 if it is non-zero, otherwise p1.
   - For a set (p1 ≥ 1,000,000 and p2 = 0xff), expand FittingShopItemSet, or sell the set as one catalogue entry.
   - Price comes from the store catalogue (docs/original-client-store.md prices; work/lane-store/store-catalogue.json).
   - Reject products that are not listed for sale.
3. **Confirm** (server two-press; no client patch needed)
   - First press: remember (product, price) for about 10 s. Send a SystemLogMessage that shows the price in 戰利水晶. Row choice: a "需要 Item ×n" style row is still to be picked; 1946 is used for the receipt.
   - Second press of the same product within the window: buy.
   - A2 (client Yes/No) can replace this later.
4. **Check and deduct**
   - If 戰利水晶 36656 is below the price, send SystemLogMessage row 5282 and stop.
   - Otherwise subtract with the existing inventory update packets used for currency items. Whether that is CurrencyCrystalInfo 298 or the normal slot update is an open gap from docs/original-client-store.md.
5. **Deliver**
   - First step: straight to the bag with the existing ItemInfo/UpdateInventorySlot flow.
   - Target: the 「特典與商城道具郵件」 mailbox. The client claims with opcode 352 (8 B zero) after a native Yes/No (Addon 1811) and requests with 351 (I). The server reply layouts for both are not decoded, so this is a recorded gap.
6. **Receipt**
   - SystemLogMessage 598 with row 1946 and params [36656, price, item, 1]: 「用「戰利水晶」×price 交換了「item」×1」.
   - Optionally LogMessage 750/751 「獲得了」.
7. **Window state**
   - The window stays open after a purchase. The preview and categories are unchanged.
   - Closing it resumes the bed Lua (Hide → 0xb67aa0); the server handles EventFinish as for any bed scene.

## 5. Risks

- **Cmd collision.** 73 ClientTrigger call sites take the command from a register (ct_cmds.txt). Another feature could already use 0xF100.
  - The server should only treat 0xF100 as a purchase while the FittingShop event (0xB0014, scene 3) is active.
  - Live logging of every 119 cmd will show whether 0xF100 ever appears otherwise.
- **Selection after category change.** Not a risk: 0xdd53c0 clears +0x1148/+0x1149/+0x114a at 0xdd5436-0xdd544c (V). After a switch, p1 = 0 until a new item is picked.
- **Cave reservation is point-in-time.** Other lanes run concurrently. Reconcile 0x1fcdd40..0x1fcde11 against launch_mem.py and the other lanes before merging.
- **Cave memory.** The .text tail page must be RX and zero-filled at runtime. Previous caves rely on the same page (E4/E5/E10, measured live by those lanes).
- **Label.** It depends on 0x642280 returning a component and on 0x65af30 being the button text setter (I from 3 call patterns). A wrong guess crashes the client on window open. The label is optional, so test it separately from B.

## 6. Must be measured live

1. Pressing the button with B sends opcode 119 cmd 0xF100 with p1..p4 matching the selected entry, for a single item, a whole set and one set piece.
2. Whether 0xF100 appears from any other client action.
3. Whether EventStart 0xB0014 plus scene 3 opens the window away from a bed, and which target and actor it needs.
4. Whether category 1 and the gated items are empty without 281, and whether the suggested display-id bytes reveal them. The 281 payload size also needs measuring.
5. (Resolved statically: category change clears the selection, 0xdd5436.)
6. Whether the label shows and persists across category switches and reopening. Statically, no client code rewrites node 27's text (findings Q5.1).
7. Whether currency deduction by the chosen packet updates the 戰利水晶 count shown in the client.
8. For A2 later: the Yes value and the listener kind returned to 0xdd4b00.
9. Mail: layouts of the server replies to 351/352 before mail delivery can be used.
