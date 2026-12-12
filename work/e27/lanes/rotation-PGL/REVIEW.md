# REVIEW rotation-PGL (2026-12-12, HEAD cd242cec)

There was no earlier REVIEW.md, so this review was done for the integration pass.

## Patch application
- `git apply --check` passes from the repo root at HEAD cd242cec for 01 alone and for 02 alone.
- 01 and 02 are alternative full diffs against HEAD: 02 is a superset of 01. Apply exactly one.
- I tried to build an "02 on top of 01" increment. It cannot pass `git apply --check` at HEAD on its own, so FINAL keeps the two alternatives.

## Files touched
New files only: **no.**
- **01** edits these existing files:
  - pugilist-starter.json
  - curated/{pgl,mnk}.json
  - curated/{pgl,mnk}.kit.json
  - the generated spec-rotations/{pgl,mnk}.json
  - the shared golden tests/Reimagined.JobSim/starters-golden.txt
- **02** also edits four shared engine files, with one-line hooks: Casting.cs, Kit.cs, RoleRotation.cs and GameplayKeys.cs.
- **02** adds one new file, src/Reimagined.Combat/PugilistGauges.cs.

## Inert / default-off
**No.** Both patches are live on apply, and there is no switch; revert the patch to turn it off.
- The 疾風迅雷 trait GCD (`gcdSeconds` on the form weaponskills) acts even with `OF_SPEC_ROTATION=0`. That is why the starters golden changes: the 6 PGL/MNK sections, from 150 ticks to 142/135/128.
- The engine hooks in 02 have no effect for an ability that does not carry the three new keys, and only PGL/MNK data carries them.
- 02 is the same "activation edits existing files" shape as rotation-ACN 0002 and rotation-LNC 01.

## Generated files
They are real generator output.
- spec_rotations.py on HEAD reproduces HEAD.
- With 02 it reproduces the patch's pgl.json and mnk.json byte for byte.
- In the combined tree with GLA, MRD and LNC, all spec files still reproduce.

## Names verbatim
Checked against the TC sheets:
- **Action:** 53 連擊, 54 正拳, 56 崩拳, 61 雙掌打, 62 破壞神衝, 66 破碎拳, 74 雙龍腳, 70 地烈勁, 16473 四面腳, 25761 鐵山靠, 36940 鐵山鬥氣.
- **Status:** 793 鬥氣.
- **Trait:** 364 疾風迅雷, 365 疾風迅雷效果提高, 366 疾風迅雷效果提高II.
- **Quest:** 66094 鬥魂不再. The gate quests cited by id only are 66597 亡國的雷鳴 and 66600 脈輪的波紋.

盜龍功力 / 猛虎功力 / 魔猿功力 have no Status row, as the lane says. Their names occur verbatim in the generated pgl/mnk actions.json tooltip text.

## Values
Compared with the generated TC sheet data:
- **25761 鐵山靠:** unlockLevel 15, UnlockLink 66094, recast 1.0 s, oGCD, potency 180, icon 2530.
- **36940 鐵山鬥氣:** Lv15, 66094, recast 1.0 s, maxStacks 5, icon 218.
- **Traits 364 / 365 / 366:** 5% / 10% / 15%, which gives 2.375 / 2.25 / 2.125 s.

## What is invented, and what is INFERRED
Nothing invented that I found. These points are INFERRED and labelled so:
- The 功力 maxima 1 / 2 / 1.
- Spending one point per boosted hit.
- Tick rounding.

These are left OPEN rather than guessed:
- In-combat 鐵山鬥氣 gain.
- 鬥氣 from crits.
- 空鳴拳, 震腳, 輕身步法, 真言.
- The auto-attack part of 疾風迅雷.

## Tests
They assert something. There are 13 band checks, and they are mode-aware:
- With 01: 13/13.
- With 02: 13/13. These also check damage ratios: 460/180, 380|440/180 and 380/240.

## Must-fix
None.

## Choice for FINAL
02 is recommended. With 01 alone, the 功力 atoms of the derived rotation stay unmapped, so the original 7.x fury loop is not represented. 01 is the fallback if the integrator does not want the four shared engine hooks.

Before choosing 02, compare Combat.Checks on base and on the combined tree (results in FINAL/READY.md).
