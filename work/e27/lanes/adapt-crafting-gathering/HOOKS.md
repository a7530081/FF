# HOOKS for adapt-crafting-gathering (integrator)

Apply order:
1. `git apply work/e27/lanes/adapt-crafting-gathering/adapt-crafting-gathering.patch`
   - The patch adds 6 new files and edits none.
   - Nothing compiles into a shipping project: `tests/Reimagined.Doh.Checks` links `tools/systems_pack/doh/DohStage1Rules.cs`, the same layout as sys-crafting.
2. Then add the hooks below.
   - Anchors are the text at HEAD c8be4ac6. Re-check them against the writer's working tree, because ClientQuests.cs and RunService.Quests.cs both have uncommitted edits.

## Part A: Stage 0. Safe now; resolves the WAVE2 hold for the six quests

**A1** `src/Reimagined.Runs/ClientQuests.cs`, in `ClassJobIds`. Replace the anchor `["ROG"] = 29, ["NIN"] = 30 };` with:
```
["ROG"] = 29, ["NIN"] = 30, ["CRP"] = 8, ["BSM"] = 9, ["ARM"] = 10, ["GSM"] = 11, ["LTW"] = 12, ["WVR"] = 13, ["ALC"] = 14, ["CUL"] = 15, ["MIN"] = 16, ["BTN"] = 17, ["FSH"] = 18 };
```
- Source: the ClassJob sheet (MEASURED, stage1.json `classes`).
- Every user looks up by key (grep: RunService.Quests.cs:50,54,74,257; RunService.IntroTour.cs:33; StarterClass.cs:29), so no existing result changes.
- At :257 the guild join still skips these classes, because `catalog.Jobs` has no DoH/DoL job.

**A2** `src/Reimagined.Runs/ClientQuests.cs`, in `CategoryJobs`. Replace the anchor `["忍者"] = ["NIN"]` with:
```
["忍者"] = ["NIN"], ["木工師"] = ["CRP"], ["鍛造師"] = ["BSM"], ["甲冑師"] = ["ARM"], ["金工師"] = ["GSM"], ["皮革師"] = ["LTW"], ["裁縫師"] = ["WVR"], ["鍊金術師"] = ["ALC"], ["烹調師"] = ["CUL"], ["採掘師"] = ["MIN"], ["園藝師"] = ["BTN"], ["漁師"] = ["FSH"]
```
- Source: ClassJobCategory 9–19 and 155. Each row names exactly one class (MEASURED).
- Effect: the DoH/DoL item quests can be accepted only by their own class, instead of by any job. The 6 quests are `所有職業` and are unaffected.

**A-reg** Register the six quests: 65725 and 66070 (doh-WVR), 65728 and 66133 (doh-MIN), 66670 and 66643 (doh-FSH).
- Use each lane's `register.json` merge steps, after the fixes listed for those lanes in WAVE2-SUMMARY.md section 2, group 4.
- The other 8 classes' guild-join and intro-talk pairs can follow the same route:
  - CRP 65720 / 65674
  - BSM 65721 / 65827
  - ARM 65722 / 65809
  - GSM 65723 / 66144
  - LTW 65724 / 65641
  - ALC 65726 / 66111
  - CUL 65727 / 65807
  - BTN 65729 / 65539
- Their definitions are in the doh-* lanes; regenerate them if they are stale.
- Do NOT register any `item-hand-over` quest (stage1.json `kind`) before B2.

## Part B: Stage 1. Blocked; listed so the order is fixed

- **B1**: Career DoH/DoL levels and experience.
  - On completing a quest whose questParams has `CLASSJOB` 8–18 (stage1.json `classJobParam`), unlock that class.
  - Equipping that class's main tool switches to it.
  - Needs: a Career field plus a SaveStore migration (the writer's design), and live capture of the gear-change packets.
- **B2**: Inventory hand-over.
  - In `RunService.Quests.cs`, on the report or hand-over step of a quest present in `DohData.Quests` with requirements, call `DohHandOver.Take(data, questId, bag)` inside the same `store.Mutate`. A non-null answer refuses.
  - Needs: an `IDohBag` adapter over `ClientInventory` (Count by item and HQ, Remove, CanAdd, Add, using `InventoryRules`).
  - Needs: the NpcTrade answer carrier (M2, live).
- **B3**: Move `tools/systems_pack/doh/DohStage1Rules.cs` into `src/Reimagined.Runs`. Add `Doh` to the run-suites.sh project list (`for p in Items Quests ... TradeMulti Doh; do`). The writer runs the suites; this lane never did.
- **B4**: Crafting.
  - wire-crafting `ICraftingWirePort` → `CraftingStage1.Start/Step/Cancel`, with a verified `IDohValues`.
  - Blocked on the crafting packets and the formulas: DESIGN.md sections 3.3, 6 and 8.
- **B5**: Gathering.
  - wire-gathering `RemainingSource` / `YieldSource` → `GatheringStage1.Open/Attempt`, with a verified `IDohValues`.
  - Blocked on O1 / O5 / O6 and the formulas.
- **Switch**: `OF_DOH=1`, read on every call. Unset means every entry answers `doh-disabled`. Like the other `OF_*` switches, keep it unset in run-suites.sh.
