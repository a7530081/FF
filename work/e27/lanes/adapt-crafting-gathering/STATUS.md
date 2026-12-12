# adapt-crafting-gathering: STATUS

Date 2026-12-12, HEAD c8be4ac6. This is a patch lane: the only place written in the main tree is this folder.
Nothing was run in the game, on a server or on a listener. No client behaviour is claimed.

Labels:
- **MEASURED**: TC sheet row, file:line or decoded Lua.
- **INFERRED**: deduced, not measured.
- **OPEN**: unknown.

## Deliverables
- `DESIGN.md` (Traditional Chinese), decisions first. It includes:
  - the WAVE2 hold resolution;
  - 4 改編 items (IC-DOH-COND-1 / LOSS-1 / HQ-1 / LEVEL-1), each with the original behaviour it replaces;
  - the packet table (documented vs OPEN);
  - stages 0–3;
  - the public formula sources still to check.
- `adapt-crafting-gathering.patch` adds 6 NEW files and edits none. `git apply --check` from the repo root: **OK** (MEASURED). The files:
  - `data/original-client/systems/doh-stage1/stage1.json`: sheet-built data, 357 KB. It contains:
    - 11 classes;
    - 55 stage-1 quests (11 guild-join, 11 talk, 33 item hand-over), each with its Lua item requirements;
    - 26 recipes with RecipeLevelTable values;
    - 21 gathered items, with 379 placed GatheringPoint rows and ExportedGatheringPoint by base;
    - 5 CraftAction rows (Lv≤10, per-class ids) and 14 gathering actions;
    - GatheringExp and ParamGrow.ExpToNext;
    - item names;
    - GilShop rows for the leaves (copied from shops.json).
  - `tools/systems_pack/doh/build_stage1.py`: `build` / `check` against the TC sheets. Arguments `--repo` and `--tc`, or env `E27_REPO` / `E27_TC`; no hard-coded install path. Columns are used only when the local EXH offset and type equal the R10 schema clue.
  - `tools/systems_pack/doh/DohStage1Rules.cs`:
    - `DohData`, `CraftingStage1` (Start / Step / Cancel), `GatheringStage1` (Open / UseAction / Attempt), `DohHandOver` (Check / Take);
    - `IDohValues` with `OpenValues`, the default where every non-sheet number is null and the rule refuses with `value-open:*`;
    - switch `OF_DOH`.
  - `tools/systems_pack/doh/test_build_stage1.py`: 6 unittest cases (shape, the six WAVE2 quests, class gating, every tree item has a source except 海港鯡, level gap 65793, rebuild-equals-shipped).
  - `tests/Reimagined.Doh.Checks/{Program.cs,.csproj}`: the offline replay, 41 checks:
    - data facts;
    - switch off;
    - crafting validation;
    - OPEN refusals leave state unchanged;
    - a full 草線 synthesis replay with TEST VALUES (complete, CP, miss, 精修 cap, fail, cancel);
    - gathering at 30409 (type, territory, GP actions, attempts, close);
    - inventory hand-over 66135.
- `HOOKS.md`:
  - A1 and A2 are exact one-line replacements with unique anchors at HEAD and in the working tree. A-reg registers the six quests.
  - B1–B5 are the blocked stage-1 wiring.
- `stage/` holds the patch source tree, and is not part of the patch.

## Switches
| switch | default | effect |
|---|---|---|
| `OF_DOH=1` | unset = off | Every Doh entry answers `doh-disabled` and changes nothing. Nothing calls these files until HOOKS B. |
| A1 / A2 | not applied | Only dictionary entries. Lookups are by key, so no current result changes (grep of users in HOOKS.md). Scratch build OK. |

Even with the switch on, every crafting step and gathering attempt refuses `value-open:*` until a verified `IDohValues` exists. This is by design.

## Evidence
### MEASURED
- **Sheet headers.** All 18 sheet header SHA-256 values equal the R10 schema `header_sha256` (stage1.json `sheetHeaders`).
- **ClassJob 8–18.**
  - Names and abbreviations from the sheet.
  - Category 33 = crafter, 32 = gatherer.
  - DohDolJobIndex: crafters 0–7, which equals CraftType 0–7. Gatherers use 0–2 in the same column (collision).
- **ClassJobCategory 9–19 (+155).** Each row is a single-class category with the class name.
- **Quest requirements and parameters** come from data/story/scenes/<id>.json GetTodoArgs and data/story/quests/quests/<id>.json questParams and requirements. Examples:
  - 66135 銅礦 x10 NQ_OR_HQ;
  - 66125 草布 x12;
  - 66123 草布馬褲 x3 NQ_AND_HQ;
  - 66070 CLASSJOB 13;
  - the six WAVE2 quests are 所有職業 with no item.
- **Recipe 464 草線.**
  - Result x2; ingredients 莫柯草 x2 and 雷之碎晶 x1; CraftType 5; Lv1.
  - RecipeLevelTable 1: Difficulty 19, Quality 100, Durability 60, ConditionsFlag 15, ProgressDivider 50, QualityDivider 30, Modifiers 100/100.
  - Factors 50 / 80 / 67.
- **CraftAction.**
  - 製作 100001: Lv1, CP0, 成功率100, efficiency macro-encoded.
  - 加工: Lv5, CP18, 效率100.
  - 精修: Lv7, CP88, 恢復30點耐久.
  - 倉促: Lv9, CP0, 效率100, 成功率60.
  - 高速製作: Lv9, 成功率50.
- **Gathering actions** (Action / ActionTransient): 敏銳視野 Lv4 GP50 +5%, II Lv5 GP100 +15%, III Lv10 GP250 +50%. 環境探知 is the same.
- **GatheringPoint 30409.** territory 141 無刺盆地, base 153, Type 1, Count 4, slot 0 = GatheringItem 75 = 銅礦 5106.
- **ExportedGatheringPoint** is keyed by base: row ids 10–1295, and base 153's type agrees.
- **Level gap.** 65793 (Lv10) needs 渡渡鳥烤肉; recipe 926 is Lv11.
- **Sources.** Every tree item has a recipe, a placed point or a GilShop row, except 海港鯡 4874. Crystals 2–7 have no GilShop row.
- **Code.** HandOver removes nothing (ClientQuests.cs:553). The guild join skips non-catalog jobs (RunService.Quests.cs:257).

### INFERRED
- Window maxima = table value × factor / 100.
- Step gain = base × efficiency / 100.
- MIN = 採掘 / 碎石, BTN = 採伐 / 割草.
- GatheringPoint.Count may be the attempt count (not used).
- GatheringExp is indexed by item level (not used).
- Hand-over filter meanings.
- GP bonuses add.
- Items bought from a shop satisfy the Lua count.

### OPEN
All of the following, with sources to check in DESIGN.md section 8:
- **Crafting values.** Base progress and quality formula; durability cost; macro efficiencies; HQ table; craft EXP; failure loss; conditions.
- **Gathering values.** Attempts; chance; yield; EXP; level gate; respawn.
- **Stats.** The DoH/DoL stat source.
- **Packets.** Every crafting and gathering packet beyond the event family, 835 and 488.
- **Hand-over.** The NpcTrade bag-item answer.
- **Class change.** The DoH tool class-change packets.
- **Fishing.**

## What I ran
All steps ran in scratch `C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/acg`, outside the repo.
- `build_stage1.py build`, using venv python `-I -B -X utf8`, reading the repo and the TC install read-only. Output went to scratch, then was copied into `stage/`.
- `git apply` of the patch into an empty scratch git repo. Then, in that repo:
  - `work/engine_route/dotnet` build of `tests/Reimagined.Doh.Checks`, with DOTNET_CLI_HOME, NUGET_PACKAGES, MSBuildEnableWorkloadResolver=false and a private `--artifacts-path`: 0 warnings, 0 errors (TreatWarningsAsErrors).
  - The checks: **DOH STAGE1 CHECKS 41/41**.
  - `unittest` with E27_TC set: **6/6 OK**, including the rebuild-equals-shipped test.
- Scratch `git archive HEAD` of src/Reimagined.Runs, Combat and Geometry, with A1 and A2 applied: Runs build 0 warnings, 0 errors.
- `git apply --check` from the repo root: OK.

Not run:
- work/e14/run-suites.sh;
- the Quests / Server suites with A1 and A2;
- the game, any server or listener;
- check_enemy_names.py (no monsters).

## Live measurements needed (shortest first)
1. **Crafting window values.** As 裁縫師 Lv1 with 莫柯草 x2 and 雷之碎晶, open 製作筆記 → 草線 → 開始製作. Then:
   - Read the window maxima (expect 9 / 80 / 40 if 3.2 holds).
   - Log every client IPC from the click.
   - Press 製作 once.

   Prerequisite: B1 (become WVR) and a server answer to the start request. The request itself is OPEN, so this first capture only records the client side.
2. **Gathering node packets.** As 採掘師 at 30409 / 無刺盆地 (territory 141), click the node with `OF_SCENE_PROBE=1`. Read 766 handler >> 16 and the target (wire-gathering O1).
3. **NpcTrade with a bag item.** Run 66135 with 10 銅礦 and capture the trade window's answer (M2).
4. **Guild join and intro quest.** Register 65725 → 66070 and check the reward scene and the class-change prompt (doh-WVR live question a).

## 2026-12-12 FINAL pass (HEAD f61df076)
REVIEW fixes 1–3 are applied in code, and fixes 4–5 are recorded as gates in `FINAL/HOOKS.md`.
- **Fix 1.** Added the per-point `DohNodeStates` and `IDohValues.NodeRespawnSeconds`. OPEN means the point stays depleted.
- **Fix 2.** `Finish` verifies before removing.
- **Fix 3.** `Attempt` has a `Hit` field.
- **Known simplification (fix 4).** 精修 is bounded only by CP.
- **New checks.** 7 were added, one of them for two visits of the same point open at once: `Attempt` now reads the shared count. The suite passes 48/48, and the unittests pass 6/6 including rebuild-equals-shipped.
- **Patch.** The final patch is `FINAL/adapt-crafting-gathering.patch`, and `stage/` was updated to match it. These are engineering checks only; nothing was run in the client.
