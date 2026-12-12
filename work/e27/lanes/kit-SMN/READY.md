# kit-SMN READY

**Verdict:** READY for integration after rotation-ACN, as an engineering check only. The SMN kit was not run in the client or on the server. The claims below are rules-engine checks in scratch (STATUS.md).

## Patch
- `kit-SMN.patch` adds 12 NEW files and edits none. `git apply --check` from the repo root (main 021a8c61) passes: MEASURED, CHECK-OK.
- sha256 `b9b1a177f33da9d2467483cc7322a7c92bf86a1926e2710d04db605aad7e4ccd`.
- Fresh apply: in a clean worktree of the scratch tree (rotation-ACN applied), applying this patch and `apply_smn_hooks.py` gives files identical to the tested tree (MEASURED, 11 files compared).

## Install order
1. rotation-ACN `FINAL/` 0001, then 0003, then 0002. Check with `git apply --check`. In a scratch copy with CRLF working files and `core.autocrlf=false`, 0002 and 0003 needed `--ignore-whitespace`; in a copy with default git settings they did not.
2. `git apply work/e27/lanes/kit-SMN/kit-SMN.patch`
3. `python -I -B -X utf8 data/jobs/e28-kits/SMN/apply_smn_hooks.py . --check`, then the same command without `--check`. This applies hooks H1-H4 and D1-D3 (HOOKS.md).
4. Build `tests/Reimagined.SmnKit.Checks` and run it with the repo root as argument (expect `SMN KIT 100/100`). Also run `python -I -B -X utf8 tools/job_audit/check_smn_kit_sheet.py .`.

## Switch
- There is no runtime flag. The kit is live when D1-D3 are applied. Without D1-D3 the code hooks are inert, because no kit has `summonerRules`.
- To roll back, revert D1-D3. That restores rotation-ACN's SMN files and leaves H1-H4 as no-ops.

## What it unblocks
- SMN automatic combat from Lv30 to Lv100 (sync brackets Lv1-29 come from rotation-ACN), for the player and for AI companions on the same planner. Covered:
  - the full sheet kit: 50 owned abilities at Lv100;
  - demi phases: Dreadwyrm Trance, Bahamut, Phoenix and the Solar cycle;
  - primals I/II with attunement and favour accounting;
  - the Lv86 follow-ups;
  - Searing Light and Searing Flash;
  - aetherflow and Ruin IV;
  - quest-locked fallback (only 66627 done: the Lv50 kit plus Aethercharge).
- Dungeon content (C5 duties) that needs an SMN companion or a player at Lv50-100.

## Engine gaps (what the rules engine lacks for this job)
| id | gap | effect now |
|---|---|---|
| G1 | **Pets**: there is no pet actor, so Carbuncle, Egi and demi autos and pet actions are missing (Bahamut 真龍波 and 死亡輪迴 7449, Phoenix 赤焰, Solar 光芒). | Pet damage is missing. The Enkindles carry their sheet potency on the player. |
| G2 | **Ground zones placed by players**: Slipstream's 15 s zone. | Modelled as a DoT on the enemies hit. |
| G3 | **Dash presentation**: Crimson Cyclone uses the existing `gapCloser` (rules move only). | The client display of the dash is unverified. |
| G4 | **Triggered HoT**: Rekindle's 蘇生之炎 is a delayed or threshold heal. | The status is applied, but the trigger is not. |
| G5 | **Party buffs**: Searing Light uses the party-radius status. | Radius 30 m from the sheet. Uptime and alignment with other jobs' raid buffs are not modelled. |
| G6 | **Potency-less sheet-GCD actions are fired off the GCD**: `SpecOffGlobal`/`UseUtility` treat 乙太蓄能 25800 and 卡邦庫爾召喚 25798 as oGCDs. | The route_rotation R4 check fails for ACN L10/30/50 with rotation-ACN alone. The same happens for SMN 30-57. This lane fixes the demi summons only (`gcdUtility` plus H4), because H4 is ability-only and marking the acn.* ids would drop them from ACN's oGCD spec lists. Fix proposal: an actor-aware SpecOffGlobal, or rotation-ACN moving those two into its GCD lists together with `gcdUtility`. |
| G7 | **Demi status without a Status row** (烈日龍神附體). | An internal status; no client status icon. |
| G8 | **Quest-gated traits applied by level only**: trait 471 q66632 (Egi potency 600). | It applies from Lv50 even if 66632 is open. |
| G9 | **Healer/tank role logic** | Not applicable: SMN is a caster DPS. Raise (acn.resurrection) and Physick are the existing role/heal paths. |
| G10 | **Physical/magical split and enmity of a pet summon** | Not modelled. |

## Conflicts with other lanes
- **rotation-ACN 0002**: this lane supersedes 0002's versions of curated/smn.json, curated/smn.kit.json and spec-rotations/smn.json (D3). The new files contain 0002's SMN content verbatim: the 15 project abilities, the 7 gauges and the Lv1-49 brackets. The lane depends on rotation-ACN 0001 and 0003 and must be installed after them.
- **arcanist-starter.json**: D2 rewrites only the SMN job's two lists. kit-SCH also edits this file (the SCH job and the ACN lists). Apply D2 after kit-SCH, or rerun `apply_smn_hooks.py --data-only`. D2 refuses to drop ids already in the tree's SMN lists, and it rewrites the whole JSON with indent=1, which matches the current format.
- **catalog-manifest.json**: D1 inserts after `"arcanist-rotation.json"`. Other kit lanes (AST, VPR, ...) add lines near `"arcanist-starter.json"`. The insertions are independent, so the apply order does not matter.
- **SpecRotation.cs SpecOffGlobal**: kit-DNC H2 edits the body line (33). This H4 renames only the signature line (32), so both apply in either order. MEASURED: `apply_smn_hooks.py --code-only` was applied to a copy whose line 33 carries kit-DNC's `!DancerGcdAction(a) &&` prefix. The combined build was not run.
- **Kit.cs GaugeRestriction / GaugeTransactions / UpdateKit**: kit-SAM, kit-GNB and others insert at the same methods. H1-H3 anchor on distinct existing lines and insert one line each. Neighbouring insertions do not conflict, but a lane that rewrites the anchor line itself would need the anchor updated.
- **GameplayKeys.cs**: no new key. The SMN rules sit in kit `summonerRules` (JsonExtensionData), so the lane has no conflict with kit-SAM's `forbidsStatus` or `levelStatuses` rows.
- **job-SMN lane** (quest inventory 65995-67636): no file overlap. Its quests are the UnlockLink gates listed in STATUS.md.
