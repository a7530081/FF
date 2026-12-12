# E27 lane rotation-ACN: automatic rotation for ACN 巴術士 / SMN 召喚士, Lv1-50

Status 2026-12-12. This lane only produced patches; nothing in the main tree was changed. All three patches pass `git apply --check` against the current working tree (HEAD 70a50a6 plus the writer's uncommitted edits). Everything below comes from engineering checks of the rules engine; none of it is client behaviour.

## Deliverables (in this folder)

| file | content |
|---|---|
| `rotation-ACN-0001-new-files.patch` | New files only. They stay inert until 0003 and 0002 are applied. |
| `rotation-ACN-0003-manifest-line.patch` | One line in the shared `data/jobs/catalog-manifest.json`. It is a separate patch so that a collision with another lane's manifest line can be fixed by hand without rejecting the large patch. |
| `rotation-ACN-0002-activation-class-files.patch` | The activation edits. They touch ACN/SMN files only. |
| `build_acn_hooks.py` | Rebuilds the 0002 + 0003 edits in a COPY of the tree: `python -I -B -X utf8 build_acn_hooks.py <copy root>`. |

**Apply order: 0001, then 0003, then 0002.** I measured each combination on fresh `git archive HEAD` copies:
- 0001 alone: inert; the new check reports `FAIL hook`.
- 0001 + 0003: the catalog loads, and the new abilities are present but not allowed for any job, so behaviour is unchanged (4/21 checks pass).
- 0001 + 0002 without 0003: **the catalog refuses to load** (unknown ability ids in allowedSkillIds). Never apply 0002 without 0003.
- 0001 + 0003 + 0002: 21/21 pass.

If another lane also appends to the manifest, add the line `"arcanist-rotation.json"` after `"arcanist-starter.json"` by hand.

### 0001: new files
- `data/jobs/arcanist-rotation.json`: a catalog part with 16 abilities and no jobs.
- `tests/Reimagined.ArcanistRotation.Checks/`: 21 engine checks in three level bands. Run with `dotnet run -- <root>`.
- `tools/job_audit/check_acn_rotation_sheet.py`: compares every number in the new catalog with the TC Action / ActionTransient rows (read-only exd) and with the generated level brackets.

### 0002: activation (only this class's files)
1. `data/jobs/arcanist-starter.json`, ACN and SMN job blocks only (SCH untouched):
   - Adds 13 acn ids to `allowedSkillIds`, plus the 3 smn Egi summons for SMN.
   - Adds `acn.lucid_dreaming` to `requiredRoleAbilityIds`.
   - The jobs cannot be redefined in a second catalog file, because `Catalog.Validate` requires unique ids.
2. `data/jobs/curated/acn.kit.json` and `smn.kit.json`:
   - `projectAbilities` entries with `pool: false`, so these are not draft cards.
   - 7 gauges: `carbuncle` 1 (Lv2), `rubyFavour` 1 (Lv6), `topazFavour` 1 (Lv15, `requiresAbility acn.summon_topaz`), `emeraldFavour` 1 (Lv22), `fireAttunement` 2, `earthAttunement` 4, `windAttunement` 4.
3. `data/jobs/spec-rotations/acn.json` and `smn.json`:
   - The Lv1-51 brackets are rebuilt from one rule list, gated by level.
   - Bracket bounds, `oracle` and Lv52+ are unchanged.
   - Both files say "generated, do not edit by hand": `tools/job_audit/spec_rotations.py` would overwrite these brackets. After a regeneration, rerun `build_acn_hooks.py`, or teach the generator the new gauges (OPEN, integrator's choice).

Switches: none are new. Once applied, the rules run under the existing default `OF_SPEC_ROTATION` (on). With `OF_SPEC_ROTATION=0` (CombatRules.SpecRotations false), the E21 planner ignores the new actions. I measured this on my first test run without SpecRotations: every ACN check saw only 毀滅 / 吸取能量 / 潰爛爆發 / 迸裂, under rule `combo.start`. No C# engine file changes; every gameplay key used is already handled (GameplayKeys.cs).

## Rotation (first entry that holds, is owned and is ready)

**oGCD, in order:**
1. 卡邦庫爾召喚 when `carbuncle==0`.
2. 乙太蓄能 when every favour and attunement gauge is 0.
3. 吸取能量 when aetherflow is 0.
4. 痛苦火光 (SMN, quest 66629) when aetherflow ≥ 1 and at least 3 enemies are within 5 m.
5. 潰爛爆發 when aetherflow ≥ 1.
6. 醒夢 when MP ≤ 70%.

**Single-target GCD, in order:**
1. (中)毀滅 while 乙太蓄能 is active.
2. The attuned forms 黃寶石毀滅 → 綠寶石毀滅 → 紅寶石毀滅 (each is ready only while its attunement lasts).
3. With no attunement left, the summons, each Egi ahead of the gem summon it replaces: 土神召喚 → 黃寶石召喚 → 風神召喚 → 綠寶石召喚 → 火神召喚 → 紅寶石召喚.
4. 中毀滅, then 毀滅.

**AoE (Lv26+, at 3 or more targets):** 迸裂 under 乙太蓄能, then 黃/綠/紅寶石迸裂, then the summons, then 迸裂.

**Solo (alone, not against a boss):** 醫術 below 50% HP, then the single-target list.

**Gates:** these all come from ownership:
- 黃寶石召喚 needs quest 66639; 中毀滅 needs 65997.
- 火神/土神/風神召喚 need 66627 / 66628 / 66631 (sheet UnlockLink → RequiredQuestId); 痛苦火光 needs 66629.
- The favour gauges have level and quest gates as well.

**Engine trace (MEASURED, test run at Lv22 with quest 66639):**
- 毀滅
- 卡邦庫爾召喚 at 1.5 s
- 毀滅
- 乙太蓄能 at 4.0 s
- 毀滅 / 吸取能量 / 毀滅 / 潰爛爆發 / 毀滅 / 潰爛爆發 / 毀滅 ×3
- 黃寶石召喚 at 20.0 s, then 黃寶石毀滅 ×4
- 綠寶石召喚 at 32.5 s, then 綠寶石毀滅 at a 1.5 s GCD, and so on.

**Lv52 cliff:** the Lv52+ brackets are untouched. A Lv52+ ACN/SMN therefore drops back to the old generated lists (Ruin + Energy Drain, no Fester, no summons). That is outside this lane's Lv1-50 scope and remains OPEN.

## Evidence

### MEASURED
TC sheets read-only from `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` via `tools/job_audit/local_excel.py`:
- **Action rows** 163, 172, 181, 3578, 7562, 16230, 16508, 16511, 25798, 25800, 25802-25810, 25814-25816 and 25805-25807.
  - Read for each: name, ClassJobLevel, Cast100ms, Recast100ms, PrimaryCostType/Value, EffectRange, UnlockLink.
  - Cost types: 3 = MP ×100, 71 = favour, 72/73/74 = attunement, 30 = aetherflow.
  - UnlockLink values: 25803 → 66639, 172 and 25811-25813 → 65997, 25805 → 66627, 25806 → 66628, 3578 → 66629, 25807 → 66631, 25809 → 66639.
- **ActionTransient text:**
  - potencies;
  - 2 stacks of 火屬性乙太 and 4 stacks of 土/風屬性乙太;
  - attunement lasts 30 s; 乙太蓄能 lasts 15 s; 醒夢 lasts 21 s.
- **Generated level brackets** (`data/jobs/generated/smn/actions.json`): 火神召喚 and 土神召喚 are 500 at Lv30-49; 風神召喚 is 100 (AoE 5 m) at Lv45-49.
- **Traits** (`data/jobs/generated/{acn,smn}/traits.json`):
  - 466 (Lv15, quest 66639) adds 黃寶石的奧秘;
  - 467 (Lv22) adds 綠寶石的奧秘;
  - 217 (quest 65997) turns 毀滅 into 中毀滅;
  - 468 / 469 / 470 (quests 66627 / 66628 / 66631) replace the gem summons;
  - 471 (Lv50, quest 66632) upgrades the Egi attacks.
- **Status sheet:** all 4751 rows searched. There is no row named 乙太蓄能, 紅/黃/綠寶石的奧秘 or 火/土/風屬性乙太, so these are job-gauge states. Here they are kit gauges, and the 乙太蓄能 status has no sourceStatusId. The front only forwards statuses with SourceStatusId > 0 (`src/Reimagined.OriginalFront/Program.cs:3079/3083`), so this status is never sent to the client.
- **AoE breakpoints**, computed from sheet potencies: 100n > 270/240, 160n > 340, 110n > 240, 70n > 160 and 150n > 340 all first hold at n = 3.
- **Real grant path:** for ACN at Lv1/2/6/10/14/22/26/30/50 (no quests, interim lock off), RunService.EnterFieldRun with OriginalKitRuns gives exactly the kit the checks use (check `kit_matches_the_run_service_original_kit`).
- **Interim quest lock:** under the live default `OF_QUEST_LOCK_INTERIM=1`, RunService also granted 黃寶石召喚 at Lv22 without 66639. The rule `RunService.InterimSatisfied` counts a gate quest that cannot be played on the route as done, and 66639 is not reachable (see `work/e26/plan/class-ACN.md`). On the live host, ACN therefore gets the topaz phase from Lv15 until 66639 becomes playable. The same applies to 中毀滅 / 65997 and to the Egi quests.

### INFERRED
- **Priority order:** from `work/lane-rotations/derive/derived-rotations.json` ACN st_priority:
  1. 乙太蓄能 when ATTUNE==0 and ARC==0;
  2. Ruin under 乙太蓄能;
  3. Gemshine when ATTUNE ≥ 1;
  4. summon when ATTUNE==0;
  5. Ruin.
  That file is a simulator's output, not a guide.
- **Favour order** (topaz → emerald → ruby): my choice. Every phase is spent inside the 60 s cycle, so the total potency is the same in any order.
- **醒夢 at MP ≤ 70% and solo 醫術 below 50%:** implementation choices that reuse existing thresholds (healer Lucid rule; kit selfHealBelowFraction 0.5).
- **Egi kits:** the Egi keep the replaced gem summons as owned (`originalKeepsReplaced`), so the topaz favour gauge still exists. The spec order makes sure the replaced button is never chosen.

### OPEN (not modelled or not known)
1. **乙太蓄能 bonus:** +50 potency on 毀滅/中毀滅 and +20 on 迸裂 (TC 25800 text) is not modelled. The engine has only multiplicative status buffs filtered by weaponskill/spell, so this needs an engine key. ACN damage under 乙太蓄能 is understated.
2. **Expiry timers:** the 30 s attunement expiry is not modelled (gauges do not decay). How long favours last is not in the sheets.
3. **GCD vs utility:** on the sheet, 卡邦庫爾召喚 and 乙太蓄能 are GCD actions (cast 1.5 s / 0 s, CooldownGroup 58 / 10). The engine runs non-attack utilities as instant weaves:
   - they take a weave slot instead of a GCD;
   - the 1.5 s cast is carried in the data but not applied;
   - the 400 MP of 卡邦庫爾召喚 is not deducted (MP is spent only on cast completion, `Casting.cs:215`).
4. **Attuned 中毀滅 forms not added:** 25811 紅寶石中毀滅 380, 25812 黃寶石中毀滅 270 and 25813 綠寶石中毀滅 170 (UnlockLink 65997) are missing.
   - The engine quest lock reads only generated Action records, and these rows have none, so a hand quest gate fails E-quest-lock.
   - Lv30+ keeps the 毀滅 forms (340/240/160), which is 40/30/10 too low after 65997.
   - The same limit is why 25809 黃寶石毀滅 carries no quest gate (the sheet check accepts this difference). It still cannot be used without 66639, because only 黃寶石召喚 gives earth attunement.
5. **Lv50 trait 471** 內力迸發 (quest 66632) is not modelled: 600 potency, cone/AoE with 50% falloff. Lv50 SMN keeps the Lv30-49 values (500/500/100).
6. **Pet not modelled:** no pet position, hit timing or Carbuncle despawn. The summon potency lands as the player's own hit.
7. **Role actions not added:** 昏亂 7560, 催眠 25880, 即刻詠唱 7561, 沉穩詠唱 7559 and the pet shield 守護之光 25799. None of these is a damage action, and when the rotation should use them is unknown. Swift-raise is a healer-planner rule and is not wired for ACN.
8. **Client gauge wire:** `work/original-client-run/gauge_wire.py` (ClassJob 26/27) encodes only aetherflow and sends attunement, summon and timer fields as 0 (its own recorded gaps).
   - The front ignores the 7 new gauges in the packet.
   - They do change the gauge message key (`Program.cs` resKey), so more gauge messages are sent; I believe this is harmless.
   - The client's gauge shows no favour or attunement.
9. **Spec regeneration** would overwrite these brackets (see 0002 item 3).
10. **Not re-measured:** the `Reimagined.Server.Checks` pacing matrix (ACN at Lv1/10/20/30/40/50) and the quest-lock-interim evidence (`evidence/jobs/quest-lock-interim.json`, which now gains the new gated abilities). Neither was run, so ACN kill times under the new rules are unmeasured.

## Granted vs implemented, Lv1-50
- **ACN** (ClassJob 26): every class action up to Lv30 now has a rule, except the role and pet utilities in OPEN 7.
- **SMN** (27): 火神召喚, 土神召喚, 痛苦火光 and 風神召喚 have rules. 能量抽取 is Lv52, out of scope.
- **SCH** (28), the other job at 30, is NOT patched here; the job-SCH lane owns it. Listed so the gap is visible:
  - Not implemented in the catalog: 朝日召喚 17215 (Lv4), 沉靜 16560 (Lv8), 仙光的低語 16537 (Lv20), 中毀滅 17870 (Lv38), 異想的幻光 16538 (Lv40), 沉穩詠唱 7559 (Lv44), 吸取能量 167 (Lv45), 營救 7571 (Lv48) and 野戰治療陣 188 (Lv50, quest 66638).
  - Already implemented: 毀滅, 毒化, 醫術, 復原, 醒夢, 即刻詠唱, 中度毒化, 鼓舞激勵之策, 士氣高揚之策, 乙太超流, 生命活性法 and 破陣法.
- **Other lanes:** none of the patches in `work/e27/lanes/*` touches `catalog-manifest.json`, `arcanist-starter.json`, `acn/smn.kit.json` or the acn/smn spec files (checked by grep).

## What I ran
Everything ran in the scratch copy `C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/acn`, built from `git archive HEAD`; nothing ran under the repo.

- **Builds:** `dotnet build -m:1 --artifacts-path <scratch>` (work/engine_route/dotnet, with the given env) for the new check project, JobEngine.Checks and Combat.Checks, on base (HEAD) and on the patched copy. 0 warnings, 0 errors.
- **`Reimagined.ArcanistRotation.Checks <patched root>`: 21 passed, 0 failed.**
  - Band 1-15 (10 checks):
    - the catalog loads with the hooks;
    - Lv1: 毀滅 only;
    - Lv2: Carbuncle summoned once;
    - Lv5: no gem actions yet;
    - Lv6: ruby phase, with 乙太蓄能 ≥ 60 s apart;
    - Lv10: 吸取能量 + 潰爛爆發, at most 2 Fester per drain;
    - Lv15: topaz with and without 66639;
    - Lv15 solo field: topaz and ruby phases;
    - the kit equals the RunService grant;
    - Lv14: 醒夢.
  - Band 16-30 (5 checks):
    - Lv22 emerald phase;
    - Lv26 AoE forms only at 3 targets;
    - Lv26 solo emerald phase;
    - Lv30 中毀滅 with and without 65997;
    - SMN30: 火神召喚 replaces 紅寶石召喚.
  - Band 31-50 (6 checks):
    - SMN35: 土神召喚 with and without 66628;
    - SMN40: 痛苦火光 on packs only;
    - SMN45: 風神召喚 replaces 綠寶石召喚;
    - SMN45 solo: all three Egi phases;
    - ACN50 keeps the gem summons;
    - solo 醫術 below 50%, with at least 3 attacks afterwards.
- **Regression, patched vs base:**
  - `Reimagined.JobEngine.Checks`: 55 PASS / 0 FAIL on both.
  - `Reimagined.Combat.Checks`: 115 PASS / 1 FAIL on both, with an identical PASS/FAIL list. The one failure is `territory_totorak_pack_present`, which needs `state/conversion-cache`, deliberately not copied.
- **Sheet check:** `python -I -B -X utf8 tools/job_audit/check_acn_rotation_sheet.py` gives 113 values matching and 0 mismatches over 16 abilities. It allows one documented difference (OPEN 4).
- **Patch checks:**
  - `git apply --check` of 0001, 0002 and 0003 in the main tree: all OK.
  - All three applied to a fresh HEAD copy reproduce my scratch tree byte for byte, except line endings (the repo's autocrlf turns the new files into CRLF).

**Not run:** Server.Checks (pacing matrix, quest-lock interim), JobSim, Runs.Checks, the Python front tests, `work/e14/run-suites.sh` (forbidden), and nothing involving the game, a server or a client.

## Questions only a live session can answer
1. Does the TC client accept server-driven effects of 25798 / 25800 / 25802-25810 / 25814-25816 / 25805-25807 for an ACN/SMN actor (icons, pet VFX)? Or does the Carbuncle pet actor have to be spawned first?
2. Gauge packet: which bytes show favours, attunement stacks and the 乙太蓄能 timer on the 巴術士 / 召喚士 gauge? Does the client refuse a summon while its own gauge shows no favour?
3. Does 黃寶石召喚 stay greyed until the quest-complete flag for 66639 is sent (ACN.json clientGates: the packet is UNKNOWN)? Under the interim lock, the server already treats it as owned.
4. On the client hotbar, what is the live timing of 紅寶石毀滅 (2.8 s cast / 3.0 s recast) and 綠寶石毀滅 (1.5 s recast)?
