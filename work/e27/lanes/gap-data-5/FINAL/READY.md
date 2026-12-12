# gap-data-5 FINAL - READY

**Verdict: ready-data-only**

**Version chosen:** ours. There is no Codex version: `work/codex/takeover2/gap-data-5/` does not exist. Two rules are adopted from the gap-data-6 decision, for consistency across the slices:
- retired variants get no definition file;
- interact-eobj interactions imply the `eobj-interact` capability. This rule comes from Codex takeover2/gap-data-6 and gap-cap-4.

**Patch:** `gap-data-5.patch`
- Regenerated against HEAD 5e744f74: sha256 5459b7e47c36659f2dab8b880efe5d77b120a4ab811eb6e0aac7cfdccd79492a, LF.
- How it was built: the lane patch was applied in scratch, then `finalize_gap_data_5.py` was run on it. That script is in this folder and reproduces the FINAL edits; the lane builder does not.
- The review is `../REVIEW.md`, written today because the lane had none.

## Files the patch adds
17 new files, all under `data/original-client/quests/e27-gap-data-5/`:

| file(s) | count | what it is |
|---|---|---|
| `65613.json` `65682.json` `65768.json` `65856.json` `65900.json` `66057.json` `66196.json` `66448.json` `66995.json` | 9 | Held corrected definitions, in definitions-e25d shape plus an `e27` block. |
| `scenes/65682.json` `65856` `66057` `66196` `66448` `66995` | 6 | Corrected scene maps. |
| `register.json` | 1 | `held` (9), `retired` (66672), `covered` (65992 class-ACN, 66611 job-BLM), `capabilityAddedFinal`, `register: []`. |
| `check_gap_data_5.py` | 1 | The checker. |

`66672.json` from the lane patch is dropped: it is a retired variant, and its evidence now sits in `register.retired`.

`FINAL/register.json` is a copy of the patch register.

## Hooks the integrator must add
None for an inert merge. When a quest becomes registerable, which none is today:
1. Append `e27-gap-data-5/<id>.json` to `playable.json`.
2. Replace `quests/scenes/<id>.json` with `e27-gap-data-5/scenes/<id>.json`.
3. Carry `e27.corrections` into the definitions-e25d and lane-scenes generator overrides. Otherwise a regeneration restores the old mappings.
4. After generation, run `tools/job_audit/check_enemy_names.py` (not run here), then rerun `check_gap_data_5.py --root .`.

## Switch name
None. This is data only.

## Quests this would make playable
**0.** Every record stays closed. Remaining gates, capabilities and the live check for each:

| quest | still needs | live check |
|---|---|---|
| 65613 雪原追擊 | order-dp [3]; eobj-interact, event-enemies, cutscene | nameplate at Level 5040708 (expected 憎恨異端者) |
| 65682 消逝之星 | order-dp [1,3,5], K2; event-enemies, quest-battle, use-action, eobj-interact | 賈可 at seq 7 → scene 48 / QB 93 |
| 65768 攻與守 | order-dp [4,6,8,10], K2; eobj-interact, event-enemies | nameplates at Level 5330180 and 5330175 |
| 65856 成功的兩面 | order-dp [6]; quest-battle, hand-over, eobj-interact | seq 3 維斯坦 → scene 16 |
| 65900 黑市交易 | K2; eobj-interact, event-enemies | nameplates at Level 5589283-86 |
| 66057 逃離中央堡 | emote, eobj-interact, hand-over, quest-battle | seq 4 畢格斯 trade → 29, then 30 |
| 66196 消失在銅鈴中的夢 | order-dp [4]; instance-duty, quest-battle, eobj-interact | seq 4: is it scene 11 or 12? |
| 66448 異端審問 | quest-battle, scene-zone-move, eobj-interact | 烏爾利內 → scene 4 / QB 60 |
| 66995 風霜驟臨 | event-enemies, cutscene, eobj-interact | 狄蘭達爾家的騎兵 twice → 18 (+19), then 29 |

66672 is retired and never offered. The playable 南方堡死戰 is 69409, which waits for instance-duty.

## Checks run (2026-12-12)
**Patch application**
- `git apply --check` of the FINAL patch from the repo root: OK.
- Applied into an empty scratch git directory outside the repo.

**Checker on the applied tree** (`check_gap_data_5.py --root D:/Download/remake --self-test --aku`)
- Result: "checked 9 records, 6 scene maps: OK".
- Self-test: 3 of 3 mutations caught.
- The AkuTrack rows match.

**Mutation runs for the new checks** (all caught)
- Untouched todo changed.
- Untouched scene-map interaction changed.
- Retired successor changed.
- eobj-interact removed.
- An extra capability added.

**Independent checks**
- Spot-check with `local_excel.py`: 23 names and 8 Level rows, all verbatim (see REVIEW.md).
- Drift check against today's `definitions-e25d.json` and `quests/scenes`: clean.

**Not run:** .NET, run-suites.sh, check_enemy_names.py, the game, any server. No client behaviour is claimed.

## Conflicts with other lanes on the same ids
**65682 — gap-cap-4.** The lane patch `gap-cap-4.patch` ships `e27-gap-cap-4/65682.json`. It keeps the base mapping:
- seq 6 黑市商人 1010242 → 43 with QB 93;
- seq 7 has no scene, with the "steps [7] have no scene mapping" and QB 93 order-dp gates.

This lane maps seq 7 賈可 1010237 → 48 (QB 93) and removes QB 93 from 1010242. **`gap-cap-4/FINAL/gap-cap-4.patch` no longer ships 65682**: I checked its numstat today, and it removed the file as a duplicate. So this lane owns 65682. Integrate the FINAL of gap-cap-4, not its lane patch. Both versions carry eobj-interact. gap-order-6's register lists 65682 as analysed, with no file.

**66057 and 66995 — gap-order-4.** gap-order-4's register (no files) holds competing INFERRED readings.
- **66057:** Sapphire 3.3 gives seq 4 Actor5 → 31 and seq 5 → 36. gap-order-4 says this disagrees with the shared pins, and does not use it. This lane gives seq 4 畢格斯 → 29 (NpcTrade) and seq 5 EObj 2002376 → 34/35.
- **66995:** gap-order-4 reads one block of 10 scenes per sequence: seq 3 = 15-24, seq 4 = 25-34, seq 5 = 35-44. This lane maps seq 4 → 18..28 and seq 5 → 29..38.
  - The journal favours this lane. Seq 4 is "和狄蘭達爾家的騎兵對話", which matches the cavalryman's first-meeting line in scene 18. Seq 5 is "再次…對話", which matches scene 29.
  - Under the 35-44 block, seq 5 would have no cavalryman scene at all: 39 is 德里耶蒙.
  - Still INFERRED. The live step settles it.

**65768 and 65856 — gap-order-3.** Register-only order-dp analyses there, with no file. There is no file conflict, but gap-order-3's open rows predate this lane's corrections.

**66672 — gap-unlock-2.** That lane has it as retired with no definition. This matches FINAL.

**Covered by other lanes.** 65992 (class-ACN) and 66611 (job-BLM) have no file here.

**gap-data-3.** Its register lists only the 75-id group, so it is not a conflict.
