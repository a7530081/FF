# c5-sys-glamour STATUS (幻化／投影／染色 system wiring; patch lane, main tree untouched)

Deliverable: `c5-sys-glamour-0001.patch` (5 NEW files, LF only, 58 KB; `git apply --check` from the repo root at HEAD f353b0fe: OK) + HOOKS.md (7 one-line front hooks).
- data/original-client/e27-sys-glamour/glamour-items.json: TC Item DyeCount / IsGlamorous / ItemGlamour for the 12,820 equipment ids items.json knows (3,015 dye-1, 2,201 dye-2, 128 not glamorous, 23 with ItemGlamour 0).
- data/original-client/e27-sys-glamour/register.json: inert (`readers: []`, `contentClosed: true`).
- work/original-client-run/e27_glamour_build.py: builder (TC_EXD required, no default path; `--check` = rebuild compare).
- work/original-client-run/e27_glamour_wire.py: display fields on 416/835/420 + labelled TEST AID `glamtest`; no rule.
- work/original-client-run/e27_glamour_test.py: offline replay test, 46 checks.
Switch: `OF_E27_GLAMOUR=1` (default off). Inert until HOOKS.md is applied; even then no output changes until a dict carries glamour/stains keys (none does) or `glamtest` is used.

## One version chosen
| Candidate | Where | Decision |
|---|---|---|
| Codex solo-round1/glamour `Dresser` (project + dye, receipt de-dup) | work/codex/systems/solo-round1/glamour/glamour.py | not adopted |
| Legacy wardrobe rule `RunService.ApplyAppearance` (slot, wardrobe-owned, AllowedJobs, level; re-checked on job change) | src/Reimagined.Runs/QuestRewards.cs:59-72, 89-91; only caller AuthorityHost.cs:555 (Godot-era authority host) | stays the ONLY appearance rule in the tree; not on the TC inventory path |
| open-dye Stain + StainTransient table | work/e27/lanes/open-dye dye-table.json | reused by reference, not duplicated |
| open-glamour quest / 投影台 dossier | work/e27/lanes/open-glamour glamour-dossier.json | reused by reference, not duplicated |
This lane ships no rule set at all, so there are never two. Which rule the TC route should get is an owner decision (below).

## Decisions
| Item | Decision | Reason |
|---|---|---|
| Codex Dresser rules | 要改 (not taken) | Patch targets proposals/systems/ (not a project path). `owned`, `compatible`, `dye_cost` are caller-supplied, so it holds no actual rule. It ignores the MEASURED prism requirement (Item src col 35 = 21800 幻象棱晶 on 27,523 equipment rows), the dispel item 驅幻晶 7621, DyeCount 0/1/2 (src col 28, a second stain channel) and IsGlamorous (src col 90). It would be a second rule set next to ApplyAppearance. |
| Codex sample.json Stain facts | 要改 | It says 128 rows; the local Stain EXH reads 129 (0 = 無染色 … 128 empty). Its column names come from a 9-field schema; the local EXH has 7 columns (read without schema here). |
| Display fields on 416/835/420 | 接 (default-off) | Layouts are MEASURED in docs/original-client-inventory-packets.md §2.1: 416/835 +0x28 glamour u32, +0x3b stain u8[2]; 420 gear u32 stain byte, +0x3c second stains, weapon dye<<48. Byte-identical output when off or keys absent (tested, plus existing test_inventory_flow 50/50 and test_inventory_packets 57/57 with hooks applied in scratch, switch 0 and 1). |
| TEST AID `glamtest <slot> <item|0> [s1 [s2]]` | 接 (default-off, labelled) | A server-initiated 835+420 push, the same pattern as the confirmed `invtest` server change (docs/original-client-inventory-packets.md:407, "confirmed in frame"). Display only: no prism/dye consumed, no rule, in memory, cleared at login, dropped when the slot item changes. |
| glamour-items.json data | 接 | Sheet values MEASURED; column names INFERRED (EXDSchema file tools/territory/npcs/schemas_expanded/Item.yml, source columns asserted by the builder). |
| Persistence (ItemStack/SlotChange/EquippedModel glamour + 2 stains) | 先留 → writer | Not a one-line hook (Copy()/Same() edits); exact fields listed in HOOKS.md. A container/slot side map would go stale on moves, so none is shipped. |
| Host .cs under src/Reimagined.OriginalFront/E27/ | 先留 | Nothing to host without persistence and without a client request; a new .cs compiles into everyone's build on apply. |
| Cast / dye / dispel client requests | 先留 (OPEN) | No packet doc describes them; PrepareCastGlamour 439 is a community name (docs/original-client-features.md:132). No decoder written. |
| 投影台 / OpenPrismBox, 投影櫃 (dresser), 投影範本 (plates), MirageStoreSetItem | 先留 (OPEN) | EObj 2009439 not placed (open-glamour); the window's packets are undocumented; MirageStoreSetItem's 11 columns are unnamed and mostly zero in the local read. |
| Unlock (UnlockLink 15 for GeneralAction 22/25; link 14 for dye 15) | 先留 | INFERRED by open-glamour/open-dye; no evidence that the client gates on it. |

## Evidence labels
- MEASURED: Item sheet (exh sha256 8e1c5cf4…): 2983 人族束腰衣 DyeCount 2, IsGlamorous true, ItemGlamour 21800; 3520 人族手套 DyeCount 1; ItemGlamour among equipment rows 21800 ×27,523, 0 ×32; DyeCount 0/1/2 = 16,162 / 6,866 / 4,527; IsGlamorous false ×421. Item 21800 幻象棱晶 description says it is the medium needed to project equipment; 7621 驅幻晶 description says it removes the projection and also the dye and crest. StainTransient row n → dye item (row 1 → 5729 素雪白染劑). Packet offsets: docs/original-client-inventory-packets.md:144,150,152; inventory_packets.py:117-127,194-208.
- INFERRED: that 420 carrying the glamour item's ModelMain makes the client draw it (420 model following is confirmed for real equips, docs/original-client-inventory-packets.md:406); weapon stain in bits 48..55 of the u64 (doc wording "dye<<48"); the sub-weapon stain follows the main weapon's first stain; one prism per cast (game knowledge, not local data).
- OPEN: client requests for cast/dye/dispel/plates; whether the tooltip/character window reads 835 +0x28/+0x3b; whose DyeCount limits the dye (base or glamour item); prism count per cast and whether plates consume prisms; the 23 items with ItemGlamour 0 (17726, 4542-4550, …: cannot be projected, or projected without a prism?).

## Ran (all in scratch C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/glam, project venv -I -B -X utf8)
- TC sheet probes (Item, Stain, StainTransient, MirageStoreSetItem) via tools/job_audit/local_excel.py, read-only.
- e27_glamour_build.py (wrote only into scratch via GLAMOUR_OUT), then a `git archive HEAD` subset tree + `git apply` of the patch: e27_glamour_test.py 46/46 including the TC_EXD rebuild compare.
- HOOKS I1-I4 inserted into the scratch inventory_flow.py: test_inventory_flow.py 50/50 and test_inventory_packets.py 57/57 with OF_E27_GLAMOUR=0 and =1.
- HOOKS B1-B3 inserted into scratch copies of bridge_front.py (HEAD and working tree): anchors unique, py_compile OK.
- `git apply --check` from the repo root: OK. Not run: .NET, any server/front, the game, run-suites.sh.

## Shortest live measurements
1. (settles display) Hooks applied, `OF_E27_GLAMOUR=1`, in town with the THM start gear: control-file `glamtest 3 <a body item id> 5 101`. Look at the model (body changes, colour?) and hover the equipped body in the character window (does the tooltip show the projected item / dye?). Then `glamtest 3 0` and re-zone.
2. (settles requests) With the 投影台 placed and UnlockLink 15 granted: open the glamour window, cast one item and dye one item; record the client→server opcodes and payloads (front recorder). Same for 驅幻晶 and for one dye item used from the bag.

## Owner decisions (conservative default taken)
- Rule model for the TC route: the original item-on-item projection with a 幻象棱晶 consumed (default, matches the sheet) vs. the legacy collect-and-apply wardrobe of ApplyAppearance. Nothing is implemented until the requests are measured.
- Whether dye/prism costs are kept or relaxed for single play: default keep the original costs.
- Whether glamour plates / dresser are in scope before 2.0 MSQ completion: default no (priority list).
