# Job data pipeline: generated TC skill definitions

Status as of 2026-12-04. This is an engineering data layer only. Nothing in it has been loaded by the engine, rendered in the client or playtested. Counts and checks show what the local sheets support. They do not show gameplay correctness.

## 1. Purpose and position

The curated catalogs (`data/jobs/*.json`) were written by hand from guide pages and partial sheet reads. The 2026-12-04 audit found potency values copied from Lv94 brackets into Lv1–26 skills, and two actions gated to the wrong class. This pipeline produces the machine-readable source layer that curated data must start from:

```
TC sheets (read-only exports)
  -> tools/job_audit/build_skill_defs.py           generated facts, every field tagged
  -> data/jobs/generated/<abbr>/{actions,traits,statuses}.json, resources.json, index.json
  -> data/jobs/generated/overrides/<job>.json      curated decisions (schema + validator)
  -> engine catalog (future merge; not implemented, no C# touched)
tools/job_audit/compare_skill_defs.py             diffs the current hand catalogs against the generated layer
```

Run (Python 3.12 with numpy; about 3 s plus 1 s):

```
python tools/job_audit/build_skill_defs.py        # exit 2 if any mapping/anchor check fails
python tools/job_audit/compare_skill_defs.py      # exit 2 if the known catalog errors are not classified catalog-error
python tools/job_audit/_skilldefs_overrides.py    # validates overrides/*.json and runs the rule self-test
```

Helpers: `_skilldefs_sheets.py` (EXH/EXD reads plus a subrow-sheet reader), `_skilldefs_sestr.py` (SeString evaluator), `_skilldefs_parse.py` (description grammar), `_skilldefs_resources.py` (gauge inventory) and `_skilldefs_overrides.py` (override validator). Scratch scripts are in `work/job_audit_2026-12-04/_skilldefs_*.py`.

Inputs are the exported tables in `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd` (`_tc` language) and the EXDSchema yml files at commit 83e965d. No archive scan or bridge read was needed: every required sheet was already exported. Sheets read: Action, ActionTransient, ActionCategory, ActionIndirection, ActionSetting, ActionProcStatus, ActionTimeline, ActionCastTimeline, ActionCastVFX, VFX, ClassJob, ClassJobCategory, ClassJobActionUI, ReplaceAction, Trait, TraitTransient and Status. Quest is read as well, but only for the referenced unlock-quest rows. The paths, sizes and sha256 hashes of all these EXH/EXD files, Quest included, are in `evidence/jobs/skill-defs-build.json` (`sourceFiles`).

## 2. Outputs

| File | Content |
|---|---|
| `data/jobs/generated/index.json` | 31 combat ClassJob rows (role 1–4) with file links and counts. Crafters and gatherers are listed as out of scope. BLU is flagged `limitedJob` (ClassJob Column49). |
| `<abbr>/actions.json` | One record per member action: `sheet` (verbatim sheet values), `inferred`, `parsed.levelBrackets`, `statuses`, `gaugeHints`, `replacements` and `traitLinks`. |
| `<abbr>/traits.json` | Trait rows for the job and base class: description, mentioned actions, modification clauses and ReplaceAction upgrades. |
| `<abbr>/statuses.json` | Status rows reachable from the job: name, icon, max stacks, category and ClassJobCategory, with links back to the actions. Durations are marked not derivable. |
| `resources.json` | Gauge and resource inventory per job (section 7). |
| `overrides/schema.json`, `overrides/war.example.json` | Curated-layer schema and an example proposal (section 8). |
| `evidence/jobs/skill-defs-build.json` | Column checks, mapping table, per-job coverage, unresolved items, not-derivable list and limits. |
| `evidence/jobs/skill-defs-compare.json` | Catalog diff (section 9). |
| `evidence/jobs/skill-defs-override-validation.json` | Override validation and self-test. |

Every value carries a provenance tag:

- `sheet`: copied from a verified column.
- `parsed-from-description`: from ActionTransient/TraitTransient text evaluated at a level, with `confidence` (high, medium or low) and the `sourceSpan` it came from.
- `inferred`: derived by a documented rule, for example CastType to shape, cost type to resource name, or a status candidate by name.

Description lines that the grammar does not fully consume appear in `unparsedFragments` with their residue. Nothing is silently dropped.

## 3. Membership rule

An action belongs to job J when all of the following hold:

- it is not PvP and `IsPlayerAction` is set;
- `ClassJobLevel > 0` and the name is present;
- J's flag is set in the action's ClassJobCategory row.

That set yields own-job, base-class and role actions. The following are added and tagged in `membership`:

- the job's limit breaks (ClassJob Column28–30);
- conditional members reached via ReplaceAction targets, ActionIndirection follow-ups and ActionSetting follow-ups. These are flagged `conditionalOnly` when they are not ClassJobCategory members.

Owner class and level come from Action.ClassJob and ClassJobLevel. `owner.ownedByBaseClass` marks actions a job inherits; for example 135 療傷II belongs to CNJ at Lv30 and 42 暴風斬 to MRD at Lv26. An isolation check asserts that no SMN-owned action appears in SCH and no SCH-owned action appears in SMN.

## 4. Column mappings and how each was verified

Unschema'd columns use their physical order (`ColumnN`) with `sourceColumn` kept. Every mapping below is asserted by `build_skill_defs.py`; the run exits with code 2 on failure. The latest run had 79 checks and 0 failures.

| Sheet / column | Meaning | Verification |
|---|---|---|
| Action.ClassJob, ClassJobLevel, IsPvP, IsRoleAction, UnlockLink, PrimaryCostType/Value, ActionCombo, Cast100ms (schema) | as named | Known rows: 141 Fire (THM, Lv2, MP type 3 value 8, cast 35); 3577 Lv60; 29649 PvP; 7560 role; 3561 unlock link → Quest 66622; 37→31 and 42→37 combos; 152 cast 35 |
| Action.CooldownGroup / AdditionalCooldownGroup 58 | GCD | 440 of 442 spell/weaponskill rows (99.5%) |
| Action.CastType | 1 single, 2 circle, 3 cone, 4 line, 7 ground, 10 variant | Agreement with description wording (`castTypeEvidence`): type 3 → cone 33 of 34 attack clauses, type 4 → line 38 of 38. Inferred, not schema. |
| Action.PrimaryCostType 3 / 4 | MP (value ×100) / all MP | 141 Fire 8 → 800 MP |
| Action.SecondaryCostType 62 / 63 | trait gate, not a cost: the value is a Trait id of the owning class or its job | 129 of 129 player rows. Examples: 144 雷電 type 63 → Trait 171; 36986 高階雷電 type 62 → Trait 613. Reading: 62 is the trait that grants the action and 63 the trait that upgrades it. That reading is inferred from these examples. Listed per job as `traitGatedCostSlots`. |
| Action.PrimaryCostType 11 | observed on limit-break rows (197/198, 203–208, 4248) and 17105 | Observation only; it is presumably the party LB gauge, which is not verified. |
| Other cost types | gauge or required status | The type number is named when the action's own requirement text states the same amount (e.g. WAR type 22 = 獸魂 50). Types 10/100/101 and many secondary types hold a Status id (e.g. 144 type 10 = Status 3870 雲砧). Unnamed types are listed per job. |
| ClassJob Column0 / 1 / 4 | name / abbreviation / English name | 25 = 黑魔道士 / BLM; 19 = PLD |
| ClassJob Column6 | unlock quest | 25 → 66609, which matches blackmage-v31 `jobquest.66609` |
| ClassJob Column28–30 | limit breaks 1–3 | BLM 203/204/205 (the catalog's LBs), PLD 197 |
| ClassJob Column34 | ReplaceAction row index | 19→1, 25→7, 40→19, BLU 36→0. Every one of 218 ReplaceAction base actions is a member of the keyed job. Column33 includes BLU and misaligns from row 16 (70%), so it was rejected. |
| ClassJob Column37 / 38 / 42 / 49 | parent / role (1 tank, 2 melee, 3 ranged, 4 healer) / starting level / IsLimitedJob | BLM parent 7, PLD parent 1; roles of PLD, WHM and DRG; Viper 40 → 70 and Pictomancer 41 → 80; only BLU limited; 31 combat rows. Column10 is not ClassJobCategory. |
| Status Column0 / 1 / 2 / 7 / 8 / 9 | name / description / icon / max stacks / ClassJobCategory / category (1 beneficial, 2 detrimental) | 161 雷電 (icon 210457, detrimental); 1211 and 1177 = 3 stacks, 1368 = 4 stacks; 1368 → category 20 騎士, 2217 → 24 吟遊詩人; 76 beneficial. The sheet has no duration column. |
| ActionIndirection Name / PreviousComboAction | follow-up and predecessor | 25748 → 16459 |
| ActionSetting Column0 → Column1 | base action enables follow-up | (3573, 36988) and (136, 37009) |
| ReplaceAction Column0 / 1–4 / 5–8 / 9–12 | base / replacements / params / types | Read raw: the subrow sheet has 15 columns and the schema 12, so the schema does not fit. Type 3 param = Trait id (85 of 85). Types 2, 7 and 12 param = Status id; the builder's rule needs 95% of non-zero params to name a status in the action text, and the observed rates are 51 of 52, 4 of 4 and 1 of 1. Example: 25753 → 36925 type 2 param 3834 = 盡毀預備. Type 4 = status or 0. Types 8/9 = small index (unresolved). Types 0/1 always have param 0 (condition stated only in text). |
| ClassJobActionUI (subrow) | row = ClassJob, Column0 = action in the job's list UI | 819 of 903 (90.7%) are job members. The rest are UI-only rows. |
| ActionProcStatus Column0 | status that lights the action | 57 of 67 (85%) name a status that appears in the action's own text |
| ActionCategory | 2 魔法, 3 戰技, 4 能力, 9/15 極限爆發 | names read back |
| Quest Column0 | name | 66622 has a name |

Rejected or unusable: ActionComboRoute holds PvE placeholders (17355), so Action.ActionCombo is used. JobHudManual is a HUD tutorial table, not a gauge definition.

### Description evaluation and level brackets

ActionTransient text is SeString. The evaluator handles If (0x08), Switch, NewLine (0x10), number expressions, the colour macros 0x48/0x49 and packed integers 0xF0–0xFE. A census shows that only If, NewLine and colour macros occur, and the run reported no unknown macros. Player parameters: 68 = ClassJob id, 72 = level. Parameter 69 appears three times and is unidentified; it is evaluated as 0 and recorded.

Each action is evaluated for (job, level) for every level from its unlock to 100. Identical texts collapse into `levelBrackets` with fromLevel and toLevel. The first-level candidates of each bracket are listed under `bracketStartTraitCandidates` (traits of that level). Text with no level parameter gives a single bracket. Base classes are evaluated to Lv100 as well, because the class level cap is not in the sheets.

### Anchors (asserted)

| Anchor | Result |
|---|---|
| MRD 31 重劈 | Lv1 potency 150; WAR Lv84 200; Lv94 240 |
| MRD 37 凶殘裂 Lv4 | 100 / combo 250 |
| WAR 42 暴風斬 | Lv26 100 / combo 380; still 380 at Lv83 |
| CNJ 120 療傷 Lv2 | heal 450 |
| THM 144 Lv6 | potency 100, DoT 45 |
| DRG 88 Lv80 | DoT 40 |
| Gating | Action 135 = CNJ Lv30, Action 42 = MRD Lv26 |

## 5. Description grammar (parsed items)

`_skilldefs_parse.py` splits text into lines and consumes known clauses. Each item records its kind, value, confidence and sourceSpan.

- **Attack and heal descriptors:** attack (damageType, element, shape, hits), healDescriptor, comboPredecessor, procChance.
- **Potency family:** potency, dotPotency, comboPotency, positionalPotency (rear/flank), comboPositionalPotency, perStackPotency, conditionalPotency (high confidence when the condition names a status, or for a numbered step such as 成功N次).
- **Heal family:** healPotency, hotPotency, conditionalHealPotency, shield.
- **Durations and stacks:** duration (with subject), durationCap, durationExtension, charges, maxStacks, secondaryTargetFalloff.
- **Resources and conditions:** gaugeGain, gaugeSpend, gaugeDrain, potencyScalesWith; requirement (resourceAtLeast, resourceBelow, statusPresent, statusAbsent, inCombat, text).
- **Effects and recasts:** grantsEffect, effectText, sharedRecast, globalRecastInteraction, replacementText, percentEffect, percentRestore, movement, tieredValues, tieredPercent, effectAmount, exclusiveWith, effectEndsOn.
- **Fixed clauses:** notHotbarAssignable, cannotUseWhileBound, stopsAutoAttack, guaranteedCritical, raise, interrupt, separateRecast, exclusiveDot and others.

Status links work as follows:
- A granted effect name is matched to Status rows by exact name. Candidates are restricted to the job's ClassJobCategory when possible.
- `allNameMatches` counts every row with that name.
- Confidence is high only when exactly one row in the whole sheet carries the name and the effect is over-time. Otherwise the candidates are listed (for example 雷電 and 中毒 are shared by many rows).
- An effect with stacks and no Status row is kept as a gauge hint (for example 星極魂).

## 6. Coverage (latest run)

The totals over the 31 jobs are:
- 1330 action records, 455 trait records, 1274 status records and 2100 level brackets;
- description lines: 86.8% fully parsed, 90.5% full or partial, 850 lines with no parse (all kept as fragments);
- parsed values: 3565, of which 89.5% are high confidence (the rest medium).

| Job | Actions | Traits | Statuses | Brackets | Lines fully parsed | High-conf values |
|---|---|---|---|---|---|---|
| GLA | 20 | 3 | 24 | 22 | 0.854 | 0.880 |
| PGL | 19 | 4 | 17 | 24 | 0.931 | 0.711 |
| MRD | 21 | 3 | 19 | 23 | 0.796 | 0.852 |
| LNC | 17 | 2 | 24 | 18 | 0.857 | 0.931 |
| ARC | 19 | 5 | 29 | 20 | 0.861 | 0.815 |
| CNJ | 18 | 6 | 13 | 19 | 0.771 | 0.950 |
| THM | 19 | 8 | 16 | 23 | 0.809 | 0.917 |
| PLD | 49 | 22 | 56 | 87 | 0.930 | 0.912 |
| MNK | 50 | 21 | 40 | 78 | 0.890 | 0.724 |
| WAR | 43 | 21 | 52 | 74 | 0.888 | 0.892 |
| DRG | 42 | 15 | 45 | 76 | 0.930 | 0.973 |
| BRD | 43 | 23 | 51 | 69 | 0.824 | 0.771 |
| WHM | 46 | 22 | 48 | 66 | 0.808 | 0.884 |
| BLM | 42 | 25 | 26 | 52 | 0.823 | 0.881 |
| ACN | 23 | 7 | 13 | 25 | 0.756 | 0.833 |
| SMN | 66 | 27 | 36 | 105 | 0.835 | 0.956 |
| SCH | 51 | 17 | 36 | 71 | 0.718 | 0.966 |
| ROG | 18 | 4 | 44 | 19 | 0.767 | 0.929 |
| NIN | 51 | 21 | 75 | 91 | 0.822 | 0.912 |
| MCH | 44 | 22 | 37 | 71 | 0.825 | 0.960 |
| DRK | 45 | 15 | 37 | 65 | 0.897 | 0.878 |
| AST | 57 | 21 | 64 | 75 | 0.740 | 0.839 |
| SAM | 48 | 17 | 45 | 108 | 0.920 | 0.966 |
| RDM | 50 | 19 | 39 | 102 | 0.935 | 0.846 |
| BLU (limited) | 130 | 6 | 91 | 131 | 0.756 | 0.819 |
| GNB | 48 | 16 | 66 | 77 | 0.916 | 0.935 |
| DNC | 50 | 17 | 51 | 107 | 0.913 | 0.912 |
| RPR | 47 | 16 | 46 | 101 | 0.840 | 0.855 |
| SGE | 49 | 17 | 47 | 81 | 0.904 | 0.936 |
| VPR | 54 | 15 | 41 | 91 | 0.877 | 0.933 |
| PCT | 51 | 18 | 46 | 129 | 0.948 | 0.952 |

Action counts include role actions, limit breaks and conditional follow-ups. Base-class rows such as MRD hold only the class's own actions and role actions, so job folders contain their base class actions too. A parse rate is coverage of the grammar, not correctness of the values. The anchors and the catalog comparison are the correctness checks.

## 7. Gauge and resource inventory (`resources.json`)

For each job, resources are collected from three sources:
1. the cost type and value, named through the action's own requirement text when the amounts agree;
2. gain, spend and drain clauses (獲得N點X / 消耗N點X / 消耗全部的X);
3. requirement clauses (發動條件：X N點) and cap clauses (最大階數 / 最多可以累積N階).

Each named cost row is also a sheet-proven spend: the action id and the cost value are recorded with `kind: sheetCost`.

Each job entry also carries:
- `statusStacks`: job-specific Status rows linked to the job's actions with MaxStacks > 1. This cap is proven by the sheet.
- `traitGatedCostSlots`: cost slots of type 62/63, which are trait gates and not resources.
- `unnamedCostTypes`: cost types with their action lists that could not be named.
- `rejectedNames`: long phrases that are not names.

Joint phrasing is split, so 黑魔元、白魔元各 becomes 黑魔元 and 白魔元, and 鬥氣不足 is normalised to 鬥氣.

`provenBy` uses these evidence kinds: cost-type, gain-text, spend-sheet, spend-text, requirement-text and cap-text. `needsGuide` always lists decay, out-of-combat behaviour and passive gain sources. It also lists the cap unless the text states one.

In the table, "cost+spend" means a named cost type plus sheet-proven spends.

| Job | Headline resources (evidence) | Status stack caps (sheet) | Unnamed cost types |
|---|---|---|---|
| GLA / MRD / LNC / ARC / ROG | none named | none | 2–5 |
| PGL | 鬥氣 (cost+spend, gain, requirement); 猛虎功力 (gain) | none | 6 |
| CNJ / THM / AST / SGE / BLU | MP (cost type 3/4) only | SGE 拯救 4 | 1–7 |
| WHM | MP | 禮儀之鈴 5, 閃颯預備 3 | 5 |
| PLD | MP; 忠義 (cost+spend, requirement) | 安魂祈禱 4 | 3 |
| MNK | 鬥氣 (cost+spend, gain, requirement); 脈輪 (cost+spend, requirement) | none | 11 |
| WAR | 獸魂 (cost type 22 + spends, gain, requirement) | 原初的搏動 3 | 2 |
| DRG | 天龍眼 (cost+spend, requirement) | none | 3 |
| BRD | 靈魂吟唱 (cost+spend, spend text, requirement); 詩心 (cost+spend, requirement; text cap 3/4) | none | 4 |
| BLM | MP; 靈極心 (gain, spend text); 星極魂 (stack gain, no Status row) | none | 9 |
| ACN / SMN | MP; 火/土/風屬性乙太 (gain) | none | 10 / 22 |
| SCH | MP; 異想乙太 (cost+spend, gain, spend text, requirement) | none | 8 |
| NIN | 忍氣 (cost+spend, gain, requirement); 風纏 (text cap 5) | 月影雷獸預備 3 | 9 |
| MCH | 電能, 槍管熱度 (cost+spend, gain, requirement) | 過熱 5 | 4 |
| DRK | MP; 暗血 (cost+spend, gain, requirement) | 血亂 3 | 3 |
| SAM | 劍氣 (cost+spend, gain, requirement); 劍壓 (cost+spend; text cap 3) | 劍壓 3 / 5 (two rows) | 7 |
| RDM | MP; 黑魔元, 白魔元 (cost+spend, gain, requirement); 魔元集 (requirement) | 魔元化 6, 魔法劍術 3 | 5 |
| GNB | none named | none | 4 |
| DNC | 伶俐 (cost+spend, gain, requirement) | 舞動的熱情 4 | 7 |
| RPR | 靈魂, 魂衣 (cost+spend, gain, requirement); 虛無魂, 夜遊魂鐮刀 (cost+spend, requirement) | 妖異之鐮 2, 夜遊魂 5, 處刑人 2 | 5 |
| VPR | 靈力值, 祖靈力 (cost+spend, gain, requirement); 飛蛇之魂 (text cap 2/3) | none | 10 |
| PCT | MP; 調色值 (cost+spend, gain, requirement); 白色顏料 (text cap 5) | 減色混合 3, 重錘連擊 3, 繪靈幻景 5 | 9 |

What the data does not prove, for any job:
- gauge maxima unless the text states them;
- decay and out-of-combat loss;
- passive generation (timers, auto-attacks);
- exact BLM element timers.

THM/BLM: the fire/ice element stacks have Status rows (星極火 173/3212, 靈極冰 176/3214; 通曉 3169), but every one of them has Status.MaxStacks 0. So the sheets do not prove the element stack caps, MP regeneration, Umbral Heart counts or the Polyglot cap; these need the official guide. Some of BLM's 9 unnamed cost slots hold small values:
- primary type 23 = 1 on 7422 穢濁 and 16507 異言;
- primary type 76 = 16 on 25797 悖論;
- secondary type 48 on 冰寒, 超暴雪 and 靈極魂;
- secondary type 49 on 魔泉, 火光, 超火焰 and 絕望.

The resource each of these consumes or requires is not proven by local data, so the type numbers and actions are listed for a guide lookup and not named here. The same applies to the unnamed WHM slots (types 56/57 on 苦難之心, 安慰之心 and 狂喜之心), GNB (type 55 on 爆發擊, 烈牙, 命運之環 and 倍攻) and AST (type 33 on the six card actions).

## 8. Override layer (curated decisions)

Schema: `data/jobs/generated/overrides/schema.json`. Validator: `tools/job_audit/_skilldefs_overrides.py`. Example: `overrides/war.example.json` (`curationStatus: example-proposal`; it has not been reviewed and must not be loaded).

The file has six sections:

1. **dispositions:** exactly one entry per generated action (base-class, role, LB and conditional rows included). Each has a verbatim name, a disposition and a reason:
   - keep: offered or used with source behaviour;
   - evolve: upgrade or follow-up of `evolvesFrom`, never offered alone;
   - replace: superseded by the curated ability in `replacedBy`;
   - innate: granted on job entry;
   - passive: turned into a passive effect;
   - tactical: manual or situational control;
   - not-applicable: excluded, with the reason.
2. **draftPool.entries:** an explicit allow-list, each entry with a reason and an optional minPermanentLevel, weight and recommendedBuilds.
3. **adaptedValues:** deliberate departures from generated values. `adaptationReason` is mandatory.
4. **externalValues:** values local sheets cannot give (combo window, gauge caps, status durations). Each names its source; status `pending` keeps the value unusable.
5. **strategyBrackets:** contiguous level brackets pointing at reference-rotation strategies, which another agent records.
6. **curationStatus:** only `reviewed` files may be loaded.

Validation errors:

| Code | Rule |
|---|---|
| E-pool-empty | draftPool.entries is empty. An empty list is an error and never means "allow all". RunService currently treats `AllowedSkillIds.Count == 0` as allow-all; this rule exists so the curated layer cannot reach that path. |
| E-pool-all | The pool contains every generated action. |
| E-pool-id, E-pool-cond, E-pool-level | Pool ids must be known and keep/replace, must not be an LB or a conditional-only row, and must not be offered before the sheet unlock without an adaptedValues entry. |
| E-disp-missing, E-disp-dup, E-disp-unknown, E-name, E-disp-field | Disposition coverage, uniqueness and field requirements. |
| E-adapt-reason, E-adapt-id | adaptedValues entries need a reason and a known id. |
| E-handler | adaptedValues keys and verified externalValues keys need an engine handler, checked as a string literal in `src/Reimagined.Combat` or `src/Reimagined.Runs`. A literal is necessary but not sufficient evidence of a handler. |
| E-bracket | Strategy brackets must be contiguous from the job's first level to 100. |
| E-job | The job has no generated folder, or it is the limited job (BLU), which is out of draft scope. |

Warnings:
- W-evolve-link: `evolvesFrom` is backed by none of these links: ReplaceAction, ActionIndirection, combo, or a status-grant link (the evolved row requires a status that the source action's text grants);
- W-pending;
- W-handler: a pending key without a handler;
- W-status.

`schema.json` documents the shape. The validator implements its rules in code and does not execute the JSON Schema.

The self-test mutates the example to trigger eight rules: empty pool, pool containing every action, missing reason, unknown key, missing disposition, renamed action, bracket gap and limited job. All eight fire.

Result for the WAR example: 0 errors and 11 warnings.
- **Counts:** 43 dispositions (keep 18, evolve 10, innate 6, tactical 5, not-applicable 4) and a pool of 18.
- **Links:** every evolve link is backed by generated data. The link for 25753 蠻荒崩裂 → 7389 原初的解放 resolves through the status grant: 蠻荒崩裂 has PrimaryCostType 10 = Status 2624 蠻荒崩裂預備, and that name appears in 原初的解放's text.
- **Handlers:** `comboWindowSeconds` and `beastGaugeMax` have no engine handler yet.
- **Pending:** all strategy brackets are pending, and the external values are pending.

Each reason in the example was checked against the generated bracket text, castType and statuses. This check corrected several first-draft errors that had come from memory:
- 戮罪 is the trait-567 upgrade of 44 復仇, not 猛攻;
- 動亂 is single-target and 群山隆起 is the area attack (the draft had them reversed);
- 泰然自若 is a heal plus HoT with no gauge cost;
- 混沌旋風 and 狂魂 depend on 原初的混沌 from 戰嚎, not on 原初的解放;
- 擺脫 does not cleanse;
- 蠻荒崩裂 comes from 原初的解放, not 戰嚎.

The example remains a proposal and has not been reviewed against the official guide.

## 9. Catalog comparison (`compare_skill_defs.py`)

Method:
- Every catalog ability with `sourceActionIds` is compared, per job in its `jobIds`, against that job's generated record. The comparison level is the catalog's minPermanentLevel, else sourceUnlockLevel, else the sheet unlock level.
- The grant level is compared too. It is the job's entry level when the ability is in `requiredRoleAbilityIds` (1, or promotionLevel for promotion jobs), else minPermanentLevel, else sourceUnlockLevel. It is checked against the sheet unlock level:
  - an earlier grant is a finding;
  - a later grant is recorded as `later-than-source`, curation gating that is not an error.
- Fields compared: name, unlock level, icon, gating (TC owner class vs catalog job), cast, cooldown (including `cooldownByPermanentLevel` checked against trait text), MP, range, radius (EffectRange or "N米" in the text), charges, combo predecessor, potency, comboPotency, dotPotency, healPotency, dotSeconds and durationSeconds.
- When a potency differs, the other brackets and jobs where the catalog value occurs are listed in `catalogValueFoundIn`.

Classification:
- **documented-adaptation:** the ability's adaptationReason, provenance or movementPolicy, or a catalog scope sentence, names the field. Keywords match on word boundaries. A scope sentence also has to name the ability (action id, TC name, or the English id tail such as "defiance") or call the value a project/adaptation value. A blanket sentence such as "rank bonuses are project balance values" does not excuse a potency.
- **catalog-error:** the generated value is sheet or parsed-high and nothing documents the difference.
- **unexplained:** the generated value is missing or below high confidence, or the semantics differ. An undocumented early grant is also reported here: the sheet level is certain, but an early grant can be a deliberate V3.1 kit choice.

Results (5 catalogs; 79 ability×job entries; 365 matched fields):
- 9 catalog-error;
- 3 documented-adaptation;
- 19 unexplained.

| Class | Ability | Field | Catalog | TC at the catalog level | Note |
|---|---|---|---|---|---|
| catalog-error | mrd.heavy_swing | potency | 240 | 150 (Lv1) | 240 is WAR Lv94–100 |
| catalog-error | mrd.maim | potency / combo | 190 / 340 | 100 / 250 (Lv4) | WAR Lv94–100 values |
| catalog-error | war.storm_path | potency / combo | 220 / 500 | 100 / 380 (Lv26) | WAR Lv94–100 values |
| catalog-error | war.storm_path | gating | WAR Lv26 | MRD Lv26 | TC grants it to the base class |
| catalog-error | cnj.cure | healPotency | 500 | 450 (Lv2) | 500 is the WHM Lv85–100 value |
| catalog-error | whm.cure2 | healPotency | 800 | 700 (Lv30) | 800 is the WHM Lv85–100 value |
| catalog-error | whm.cure2 | gating | WHM Lv30 | CNJ Lv30 | TC grants it to the base class |
| unexplained | caster.sleep (THM, BLM) | cooldownSeconds | 30 | GCD 2.5 | a project lockout on a GCD spell with no stated reason |
| unexplained | arc.venomous_bite | dotPotency | 15 | not in TC text | the TC text grants 中毒 without a DoT potency; dotSeconds 45 matches the 中毒 duration (medium) |
| documented-adaptation | cnj.cure | grantLevel | 1 (role kit) | 2 | conjurer scope: "Action 120 is granted one level earlier" |
| documented-adaptation | mrd.defiance, tank.rampart | grantLevel | 1 | 10, 8 | marauder scope: "The role kit grants Defiance, Rampart and Tomahawk at entry" |
| unexplained | mrd.overpower | grantLevel | 1 (role kit) | 10 | not named in the scope sentence |
| unexplained | brd.wardens_paean | grantLevel | 30 | 35 | promotion role ability granted before its TC unlock |
| unexplained | 14 THM/BLM entries | grantLevel | 1 or 30 | 4–96 | thm.transpose 4; thm.manaward 30; thm.aetherial_manipulation 50 (THM and BLM); blm.between_lines 62; blm.triplecast 66; blm.amplifier 86; blm.retrace 96; caster.addle 8; caster.sleep 10; caster.lucid_dreaming 14; caster.swiftcast 18; caster.surecast 44 (THM and BLM). The catalog gives no reason for these early grants. |

The marauder scope names Defiance, Rampart and Tomahawk as the entry kit. The MRD `requiredRoleAbilityIds`, however, lists defiance, rampart and overpower. So Tomahawk keeps its TC level 15, while Overpower is granted at entry with no scope sentence. The scope sentence and the data disagree, and that is for the catalog owner to settle.

The script asserts two things, and the run passed both:
- the eight known errors are classified catalog-error;
- the conjurer grant-level case is classified documented-adaptation, which is the positive control for that path. One check now resolves through trait text: blm.manafont `cooldownByPermanentLevel` {30: 120, 84: 100} matches Action recast 120 and Trait 463 魔泉效果提高 ("縮短到100秒"). One resolves through description text: brd.mages_ballad radius 50 is EffectRange 0 in the sheet but "周圍50米" in the text. Range -1 rows are `consistent-inferred`, meaning the weapon's auto-attack range; the metres are not stored.

Engine-handler check (read-only grep of string literals): 27 catalog gameplay keys have no literal in `src/Reimagined.Combat` or `src/Reimagined.Runs`. Most are BLM keys, for example astralFireMaxStacks, iceManaRecoveryByStacks, movementPolicy, notRandomPool, refreshOnlyWhenRemainingBelow, requiresEnochian, triggerActionIds and umbralIceMaxStacks. They may be read through typed models or not at all; another agent is editing that code now, so this is a snapshot.

## 10. What local data cannot provide

- **Status durations:** Status rows have none. Only durations stated in action text are parsed, under `duration.<subject>`.
- **Combo window length.**
- **Gauge behaviour:** caps, decay and passive generation, unless the text states them.
- **Proc rates** beyond the percentages printed in text.
- **Damage and enmity:** the damage formula, potency-to-damage scaling and enmity values.
- **Class level cap:** base classes are evaluated to Lv100 because the text is only level-conditioned.
- **Animation, VFX and sound timing:** keys are recorded (cast timeline, cast VFX, animation end, hit timeline, omen), always with `playbackVerified: false`.
- **Gauge HUD names and layout:** the ULD was not read in this task. Resource names come from description text.
- **Unresolved data:**
  - Player parameter 69 occurs 3 times in the whole-sheet census (`work/job_audit_2026-12-04/_skilldefs_census.py`), but never in a member action or trait text. The evaluator would record it as `unknownPlayerParameter:69` in `seStringIssues`, which is empty.
  - ReplaceAction types 8, 9, 0 and 1.
  - The cost types listed per job in `unnamedCostTypes`.
- **Recommended rotations per level bracket:** these come from reference rotations recorded by another agent, and the overrides only point at them.

## 11. Limits and next work

- This is engineering evidence only. No generated data has been merged into the engine, and no client or playtest behaviour has been observed.
- The catalog errors above are reported, not fixed. Fixing them belongs to the catalog owner, after the C# work in progress lands.
- Parser gaps: 850 unparsed lines (mostly long effect explanations and job-specific state text) and medium-confidence status candidates for names shared by many Status rows.
- The generated tree is 10.6 MB of JSON in 97 files and is untracked by Git. Regenerate it with the builder.
- Progress for this work belongs in `docs/progress.md` and `docs/tasks.md`; this task's write scope did not include them.
- Next work:
  - write reviewed override files for THM/BLM first, then a tank and a healer;
  - fill externalValues from the official TC guide;
  - make the engine load generated data plus reviewed overrides, and reject empty pools at load;
  - rerun the comparison after catalog fixes.
