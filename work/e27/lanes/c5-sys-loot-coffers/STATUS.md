# c5-sys-loot-coffers: STATUS (2026-12-12)

Lane: patch lane for the Codex system proposal 「掉落與寶箱」. Its row is `work/codex/systems/task25-coverage.md:23`, and its files are `work/codex/systems/solo-round2/loot/{README.md,rules.patch,check.py}`.

**Deliverables**
- `c5-sys-loot-coffers.patch` adds 4 new files and edits no existing file.
- `HOOKS.md` holds four one-line hooks: host H1–H3 and front F1, all behind one switch. W1–W3 below is the same text as H1–H3.
- `repro-coffer-consume/` holds the scratch repro (source and outputs). It is evidence only and is not in the patch.

## One rule set: which version

The main tree already has a coffer rule set (E24). It is made of:
- `DutySession.OpenCoffer` (`src/Reimagined.Runs/ClientDuties.cs:114`)
- the `coffer` case in `DutyHost` (`src/Reimagined.OriginalFront/DutyHost.cs:154`)
- `InventoryHost.OnCofferItem` (`InventoryHost.cs:90`)
- `InventoryRules.Add` (`src/Reimagined.Runs/ClientInventory.cs:322`)

Codex's `loot.py` (`Coffers.claim`) is a second, Python-only model. Its bag is a list of tuples, with no armoury routing, no HQ handling and no host persistence.

**Chosen: the main-tree host.** Codex's code is not adopted. Its requirements were checked against the host, and the one real gap (a full bag spends the coffer) is fixed in the host by H1–H3 (HOOKS.md). No other lane under `work/e27/lanes` implements coffer rules or uses this switch. duty-1, duty-2 and duty-3 only copy coffer markers, and c5-hw-duties keeps Codex's coffer candidates as clue data (grep of every lane, including the new c5-* folders, on 2026-12-12). c5-sys-treasure-hunt is the treasure-map system and leaves the 240/940/383 chest OPEN, as this lane does. The Codex treasure-map proposal (`solo-round2/treasure`, row 5) is a different system and is not covered here.

## Decisions

| # | Item | Decision | Reason / evidence |
|---|---|---|---|
| 1 | Coffer pool source: `cfc-4.json` `coffers.observedLootTables` joined to the layout markers and the Treasure rows | 接 | Already loaded by `ClientDuties.cs:39`. Re-checked by the new checker: 7 pools, 48 entries, 0 problems. Every pool row has a marker and a Treasure row with col 8 ≠ 0. All 48 items exist in the TC Item sheet, and the names (col 9) match `items.json` verbatim. MEASURED. The pool tier is observation_cluster. The marker → Treasure row link is INFERRED (from the duty builder's note). |
| 2 | Unique restriction | 接 (exists) | `ClientInventory.cs:334` returns `unique-already-owned`. 45 of the 48 pool entries are unique (Item col 21; column use as in `work/item-data/build_all.py:110`). MEASURED. |
| 3 | Stacking | 接 (exists) | `ClientInventory.cs:338-355` (stack size from Item col 20, `build_all.py:95`). Codex's "stackable choice" in pool 93 is 36374 「管弦樂琴樂譜：昏暗的深處」, stack 999, not unique. MEASURED. |
| 4 | A full bag must not spend the coffer (「滿包不消耗」) | 要改 | Defect MEASURED offline (repro case A, details below). The fix is host hooks H1–H3 plus front hook F1 (HOOKS.md), all behind `OF_E27_LOOT_COFFERS=1`. |
| 5 | No double claim | 接 (exists) | `DutySession.CoffersOpened` + `InventoryHost.lootKeys` (`coffer/<cfc>-<instance>-<index>`). W3 only frees the key after a room refusal. |
| 6 | Codex `Coffers` class as code | 要改 (not adopted) | It would be a second rule set. Its checks (`check.py`) target a toy bag and were not run. Its pass claim is Codex's own. |
| 7 | Pool chosen by the clicked chest's Treasure row | 先留 | The front's chest (240 at the clear) takes `base` from the marker nearest the player (`duty_director.py:268-279`). The rules award by "next unopened index", which starts at row 93 (`DutyHost.cs:159`). The two can differ (INFERRED from code). Fixing it needs `t['base']` sent with the `duty-op` and an index-by-row lookup, both edits to existing code, and the marker → row binding is itself INFERRED. Owner/writer decision. |
| 8 | Skip uniques the player already owns and give the next pool item | 先留 (owner decision) | Repro case B (MEASURED): on a 2nd Sastasha run the clear coffer gives nothing, because 31423 is unique and already owned. In the original game you cannot obtain a unique you hold. Skipping to another item would be an adaptation. Conservative default: unchanged (refused, chest fades). |
| 9 | Drop rates, items per coffer, need/greed window | 先留 | No local source: the Treasure rows have no item columns (MEASURED by reading `Treasure` rows 93–101: no string column is filled), and see `docs/gap-ledger.md` I02. Single-player direct award with no roll is the existing adaptation IC-LOOT-1 (`docs/tasks.md:53`). |
| 10 | Chat line for "bag full" at a coffer | 先留 | TC LogMessage candidates (MEASURED text, use OPEN): 460, 1081, 1240, 1288, 1473 (「背包已滿…」). Nothing is sent. |
| 12 | Content permission (Codex: the host picks the pool by character, content permission and coffer instance) | 接 (exists) | A coffer op is only answered inside the active duty session (`DutyHost.cs:156`). Registration is refused while the duty is locked (`duty-locked`, the MSQ unlock quest 65781 for cfc 4), covered by an existing Duty check (`tests/Reimagined.Duty.Checks/Program.cs:82`; not run here). There is one human character (project rule), and AI companions have no bag (`InventoryHost.cs` comment). |
| 13 | The claim is persisted in the same transaction as the item; re-entry after leaving (離場重入) | 先留 | The item grant is a receipted store operation (`RunService.GrantItem`, `store.Mutate`). `CoffersOpened` and `lootKeys` live in memory, as does the whole duty session (`DutyHost` summary: "persistence is a gap"). Re-entering gives a new instance with fresh coffers, the same as a new run. A host restart mid-duty loses the session itself, not only the claim. Persisting duty sessions is a separate host decision. |
| 11 | The 6 non-final coffers (markers at their layout positions) | 先留 | Only one chest spawns, at the clear. Spawning the others needs the 240 layout per marker and a decision on which are active. Rows 96 and 97 are layout-only (`cfc-4.json` `observed: layout-only`). |

Counts: 接 5 (items 1, 2, 3, 5, 12), 要改 2 (items 4, 6), 先留 6 (items 7–11, 13).

## The defect (item 4), MEASURED offline

The scratch repro is `repro-coffer-consume/Program.cs`. It compiles the real `src/Reimagined.Runs`, `DutyHost.cs` and `InventoryHost.cs` unchanged, with a fresh THM character in a temporary careers file. Output: `out-unchanged-host.txt`.

**Case A** (bag 140/140 and main-hand armoury 50/50 full, clear, coffer click with no index as op 383 sends it):
1. `grant 31423 key 4-1-0 -> False bag-full`, and the result is `{op coffer, accepted false, reason bag-full, action award}`.
2. One slot is freed, then the retry gives **2683 from coffer index 1** (the row 94 pool). Index 0 now answers `already-opened`.
3. Item 31423 from that coffer is lost.

The front makes it worse. `bridge_front.py` `elif op == 'coffer' and act == 'award'` (HEAD line 3100) does not read `accepted`, so it marks the chest faded and schedules 926 after 6 s (INFERRED from reading the code; not run). What the client shows is OPEN.

**Case B**: described in item 8.

## Switches

All are default-off. The patch's files are inert until hooked.
- `OF_E27_LOOT_COFFERS=1` enables front hook F1 (re-arms the chest, no 926) and, after the writer applies them, W2 and W3.
- With the switch off, W1–W3 behave like the unchanged host. MEASURED: `out-with-W1-W3-switch-off.txt` equals `out-unchanged-host.txt` apart from the registration log lines.
- `OF_COFFER_LOOT_LINE` (existing) is untouched. The test clears it.

## W1–W3 = HOOKS.md H1–H3 (existing files; CRLF; apply only together with F1)

The exact one-line form with anchors and counts is in HOOKS.md. The form below is the first compiled version; H1 in HOOKS.md is the same method on one line, also compiled, with identical outputs.

W1, `src/Reimagined.Runs/ClientDuties.cs`. In `DutySession`, BEFORE the line `    /// <summary>Wipe (implementation_choice)…` add:
```
    /// <summary>E27 c5-sys-loot-coffers: undo an OpenCoffer whose item the inventory refused for lack of room (bag-full / stack-full); the coffer stays closed.</summary>
    public void ReturnCoffer(int index, int item) { CoffersOpened.Remove(index); given.Remove(item); }

```
W2, `src/Reimagined.OriginalFront/DutyHost.cs`. AFTER the line `                        var (ok, reason) = grant(item, $"{s.Duty.Cfc}-{s.Instance}-{index}");` add:
```
                        if (!ok && reason is "bag-full" or "stack-full" && Environment.GetEnvironmentVariable("OF_E27_LOOT_COFFERS") == "1") s.ReturnCoffer(index, item);   // E27 c5-sys-loot-coffers W2: a full bag does not spend the coffer
```
W3, `src/Reimagined.OriginalFront/InventoryHost.cs`. In `OnCofferItem`, AFTER the line `            var o = runs.GrantItem(op("inv-coffer"), itemId, 1);` add:
```
            if (!o.Result.Accepted && o.Result.Reason is "bag-full" or "stack-full" && Environment.GetEnvironmentVariable("OF_E27_LOOT_COFFERS") == "1") lootKeys.Remove("coffer/" + cofferKey);   // E27 c5-sys-loot-coffers W3
```
These are the exact edits I compiled in a scratch copy (warnings as errors on, 0 errors).
- With the switch on, case A's retry gives **31423 from coffer 0** into the freed bag slot 0/0, and index 0 is then `already-opened` (`out-with-W1-W3-switch-on.txt`, MEASURED).
- Case B is unchanged, as intended (item 8).
- The non-test `runs.GrantItem` fallback in `DutyHost` (no inventory lane) is not touched.
- `tests/Reimagined.Duty.Checks` compiles `DutyHost.cs`. Its existing checks were not run here.

## Evidence labels
- **MEASURED**
  - TC sheets: Item col 9/20/21 for the 48 pool ids, Treasure rows 93–101 (col 8 = 1598/1597/1596, no string column filled), LogMessage candidate texts.
  - Code lines cited above.
  - Offline host outputs (scratch repro).
  - Anchor counts for F1 (1 in HEAD c8be4ac6, 1 in the working tree).
- **INFERRED**: marker → Treasure row (NonpopInitZone), the clicked chest's row vs. the award index, and the front marking the chest faded and scheduling 926 on a refused award (code reading).
- **OPEN**
  - Coffer rates and counts.
  - Packets 240 CreateTreasure, 940 OpenTreasure, 926 TreasureFadeOut and client op 383. They are not in `docs/original-client-*-packets.md`: their layouts are in `duty_director.py` and `docs/original-client-play.md:2883`. The replay test does not build or decode them.
  - Whether the client resends 383 for a chest whose lid is already open.
  - The bag-full chat row.
  - Whether the coffer item shows in the client bag. Already listed OPEN in `docs/original-client-play.md:2883`.

## What I ran (all read-only on the main tree)
1. Python `-I -B -X utf8`: readers for `cfc-4.json`, `items.json`, and the `Treasure`/`LogMessage` exd through `tools/store/exdio.py`.
2. Scratch `C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/loot-repro`: `dotnet build/run --artifacts-path <scratch>/art` (DOTNET_CLI_HOME, NUGET_PACKAGES and MSBuildEnableWorkloadResolver as required). This gave case A/B on the unchanged host.
3. Scratch `.../scratchpad/w-test`: copies of `src/Reimagined.Runs`, `DutyHost.cs` and `InventoryHost.cs` with W1–W3, built with warnings as errors and run with the switch on and off.
4. Staged files: `e27_loot_coffers_check.py --write --out <stage>` generated the evidence JSON. A second run without --write printed `PASS coffer pools 7, pool entries 48 (unique 45), problems 0`.
5. `git apply --check work/e27/lanes/c5-sys-loot-coffers/c5-sys-loot-coffers.patch` from the repo root: OK, nothing written.
6. The patch applied in an empty scratch git repo (`.../scratchpad/apply-test`):
   - `e27_loot_coffers_test.py` (with `E27_LOOT_ROOT`/`E27_LOOT_RUN` pointing at the read-only repo): 21 PASS, 0 failed. Rerun in `.../scratchpad/apply-test2` after the last front change: same result.
   - The checker against the applied JSON: PASS.

No game, server, listener or `run-suites.sh` was used, and nothing was installed.

## Offline replay test (in the patch): `work/original-client-run/e27_loot_coffers_test.py`
- It feeds the host's own inv-loot messages from the repro into the existing `inventory_flow.loot_packets_from`.
- Accepted: 835 with the host's container and slot (3500/0 and 3201/0), then 488 with LogMessage row 750 and `[item]`. These are the packets of `docs/original-client-inventory-packets.md` §4.5.
- Refused (bag-full or unique): no packet.
- The F1 decision table is checked for: off, bag-full, unique, accepted, other op, no director, and no standing chest. The last case is the `duty coffer <n>` test aid: a refusal still skips the spawn and the 926.
- It also rebuilds the pool evidence.

## Shortest live measurement (one owner session, OF_DUTY=1 OF_E27_LOOT_COFFERS=1, after F1 + W1–W3)
1. Fill the bags with test aid `grant 1479 1`, repeated until it is refused (`bag-full`). Do the same for the main-hand armoury with `grant 100 1`; 31423 goes to the armoury first. A single `grant 1479 140` is all-or-nothing and fails on a used save. Then use the duty test aids `duty start 4`, then `duty clear`.
2. Click the chest. The log should show `coffer refused (bag-full) … kept standing` and no 926.
3. Discard one bag item and click the same chest again. Note whether op 383 is logged a second time (the top OPEN item).
4. If it is, check for 835 + 「獲得了「掠奪戰戈」。」 (or the item of the chest's pool) and the item in the bag.
5. Also note which `base` the 240 chest carried: the TREASURE log line. This settles item 7.

## Owner decisions (conservative default taken)
- Skip owned uniques to the next pool item (item 8). Default: no, which is the original-game behaviour (nothing obtainable).
- Pool by the clicked chest's row instead of index order (item 7). Default: unchanged.
- Which "bag full" chat row to print (item 10). Default: none.
- Whether the 6 other coffers stand in the duty (item 11). Default: only the clear chest.
