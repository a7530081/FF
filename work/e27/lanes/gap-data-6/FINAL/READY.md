# gap-data-6 FINAL - READY

**Verdict: ready-data-only**

**Version chosen:** a merge of our lane build with Codex `work/codex/takeover2/gap-data-6/replacement.patch` (sha256 0ba5a772...).
- `finalize_gap_data_6.py` in this folder reproduces the merge from the applied lane patch.
- It also compares the kept files with Codex's. 4 of the 8 are byte-equal: 65798, 65884, 65993, 69398. The other 4 differ only by the extra `eobj-interact`.

**The patch:** `gap-data-6.patch`
- Regenerated against HEAD 5e744f74.
- sha256 9084d42ace4642f1001bfa6b4a52622f41ef5488d42e222f8e84a5a752bd4cfe, LF line endings.

## Per-fix decision (one line each)
| fix | chosen | reason |
|---|---|---|
| Absolute `D:/Download/nj4h96/...` ref | Codex | It was in 65624 (REVIEW.md said 65684; Codex is right). Now pack-relative `scripts_readable/...`. |
| Hard-coded EXD path in the checker | ours, fixed | Codex ships no checker. Now `--tables` / `E27_TC_TABLES`. |
| `eobj-interact` on 65798, 65993, 69398 | Codex | Verified: those definitions have interact-eobj interactions, matching Codex `objectTriggers`. gap-cap-4 carries the same capability. INFERRED, closing-only. |
| Same rule on 65624, 65684, 65904, 66519 | merge, ours | The checker's new rule found interact-eobj interactions without the capability there too. Applied for consistency with the gap-data-5 FINAL. It can only keep a quest closed. |
| 69398 `alsoIn` gap-data-4 | Codex (removed) | Verified: gap-data-4 now uses the 75-entry predicate (`selection.groupSize` 75, index%6==3) and ships no 69398.json. The 85-entry partition warning in STATUS.md is stale. |
| Retired 66060, 66211, 66718 | merge | No definition files, plus `outOfScope` (Codex), following WAVE3-SUMMARY item 4. The evidence is kept in `register.retired`, which Codex dropped, and the checker re-verifies it: receiver Level row, successor, ToDo notice, 1034221 facts. |
| Checker | ours | It is needed to verify the lane. It is adapted for retired entries, the capability rule, and a no-definition-file assertion. |

## Files the patch adds
All are new, under `data/original-client/quests/e27-gap-data-6/`:
- 8 corrected closed definitions: `65624.json`, `65684.json`, `65798.json`, `65884.json`, `65904.json`, `65993.json`, `66519.json`, `69398.json`.
- `register.json`, holding: quests (8), covered (66613 job-BLM), `retired` (3), `outOfScope`, `capabilityAddedFinal`, and `enabled`, `registered` and `live`, all false.
- `check_gap_data_6.py`.

`FINAL/register.json` is a copy of the patch register.

## Hooks the integrator must add
None for an inert merge: nothing reads this folder. If you later adopt the definitions, every step below is still to do; none was run here:
1. Replace each `definitions-e25d.json` entry with the file's `.definition`.
2. Regenerate or override `quests/scenes/<id>.json`. This lane did not regenerate the scene maps.
3. Run `tools/job_audit/check_enemy_names.py` after generation. Note that it writes into the tree.
4. Rerun `check_gap_data_6.py --root . --akutrack`. Its base sha check fails on any definitions-e25d drift.

## Switch name
None. Data only.

## Quests this would make playable
**0.** All 8 definitions stay closed:

| quest | still needs | live measurement |
|---|---|---|
| 65624 大鬥將的末路 | order-dp [2,3]; cutscene, quest-battle, scene-zone-move, eobj-interact | seq 2 伊爾伯德 1010533 should play scene 5; seq 3 1010046 should play scene 6 (QB 101) |
| 65684 不動搖的決意 | 3 kill-name gates (BNpcBase 2864/2865/2866 have no BNpcName, still OPEN), order-dp [2,4,5]; event-enemies, hand-over, quest-battle, eobj-interact | guard names at 廢棄小屋 t135; seq 5 維・凱碧 should play scene 40 (QB 94) |
| 65798 箭雨中的勝機 | QB 20 entry gate, order-dp [2,3,4]; event-enemies, quest-battle, eobj-interact | seq 4 阿爾迪斯 should play scene 40 |
| 65884 凋零之危 | kill name inferred, spawn unverified; order-dp [1,3,5]; eobj-interact, event-enemies, hand-over | 裝甲運兵車 2001511 spawn names |
| 65904 帝國軍迎擊作戰 | kill name inferred; order-dp [2]; event-enemies, eobj-interact | seq 2 尤尤哈塞 should play scene 17; ENEMY1 name |
| 65993 策劃戰術的關鍵 | QB 50 entry gate, order-dp [3,4,5]; quest-battle, scene-zone-move, eobj-interact | seq 3/4/5 scenes 3/4/12 |
| 66519 重振旗鼓 | order-dp [1,2], EVENTRANGE0 4330077 → scene 14 OPEN; quest-battle, scene-zone-move, eobj-interact | seq 1 scene 2; source of the QB 62 prompt |
| 69398 浮出水面的犯人 | QB 13 entry gate, K2, order-dp [3,4]; event-enemies, quest-battle, scene-zone-move, eobj-interact | seq 4 勞倫修斯 should play scene 8 |

66060, 66211 and 66718 are retired. They are never offered. Their successors are 70058 and 65781; 66718 has no successor (OPEN).

## Checks run (2026-12-12)
- **Apply check:** `git apply --check work/e27/lanes/gap-data-6/FINAL/gap-data-6.patch` from the repo root passes with 10 new files. The patch contains no `D:/Download/nj4h96` path.
- **Applied tree:** the patch was applied into an empty scratch git directory outside the repo. There, `check_gap_data_6.py --root D:/Download/remake --akutrack` gives `RESULT PASS`, covering:
  - base sha unchanged against today's definitions-e25d.json;
  - slice partition, 8 quests + 1 covered + 3 retired;
  - AkuTrack records re-read.
- **Mutation run:** four planted faults were each caught, giving `RESULT FAIL 6` (6 error lines):
  - a retired file present;
  - eobj-interact removed from 65684;
  - a retired receiver row shifted by 1;
  - a retired gatesInBase emptied.

  The scene, kill and receiver paths for kept definitions use the lane build's checker code unchanged; they were mutation-tested in the lane (STATUS.md).
- **Bad tables path:** `--tables C:/nonexistent` fails loudly.
- **Codex comparison:** per-file equality as stated at the top.
- **Earlier review:** the REVIEW.md spot-check of 11 quests and 17 actors matched; I did not repeat it.
- **Not run:** .NET, run-suites.sh, check_enemy_names.py, the game, any server. No client behaviour is claimed.

## Conflicts with other lanes on the same ids
- **gap-cap-4, for 65798, 65993 and 69398:** its lane patch ships them. `gap-cap-4/FINAL/gap-cap-4.patch`, checked today, no longer does, so this lane owns them. Integrate gap-cap-4's FINAL, not its lane patch.
- **gap-unlock-1, for 66060:** its FINAL still ships a closed `e27-gap-unlock-1/66060.json`. Its READY says "merge only gap-data-6's record". This FINAL now ships no 66060 file; the evidence, including receiver 敏菲利亞 1006692 at Level 4259227, is in `register.retired`. Under WAVE3 item 4 the quest is never offered whichever file is kept. Tell the gap-unlock-1 integrator that the gap-data-6 record moved to the register.
- **gap-unlock-2, for 66211 and 66718:** it has them as retired with no definition, which agrees.
- **gap-order-2, for 65684 and 65798:** its measurement rows cover other steps (65684 step 2/4, 65798 step 2) and do not contradict these edits.
- **gap-order-6, for 65884:** register only, listing gap-data-6 as `alsoDefinedBy`. No file.
- **gap-data-4, for 69398:** crossLane clue only. It agrees on heads 6/8/9/10, but rates them order-exact where this lane keeps order-dp. It ships no file.
- **66613** is covered by job-BLM. **gap-data-3** lists only the group ids, so it is not a conflict.
