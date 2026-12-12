# gap-data-4 FINAL

- **Verdict:** ready-data-only. The patch holds 6 corrected quest records, all closed. No quest becomes playable.
- **Codex version:** none. `work/codex/takeover2/gap-data-4/` does not exist, so ours is used. The only change is the REVIEW nit: the checker now takes `--exd`, with the install path as its default.
- **Review:** `../REVIEW.md`, verdict integrate.
- **Source tree:** the patch is built from `stage2/` only. `stage/` is the superseded first build, which used the 85-entry predicate. Do not merge it.

## Patch

`gap-data-4.patch` (sha256 `cc4c854301ab11ad77dbba88a227e0cfed1911b03dcbe86c43a39ea479ef7f9b`) was regenerated:
- `build_gap_data_4.py --out stage2` followed by `make_patch.py` reproduced the old patch byte-identically before the checker edit.
- After the edit, only 3 checker lines differ.

It adds 8 new files, all under `data/original-client/quests/e27-gap-data-4/`:

`65680.json 65751.json 65991.json 66047.json 66412.json 66992.json check_gap_data_4.py register.json`

`register.json` here is a copy of the one in `stage2/`.

## Switch

None. The folder is inert; no loader reads it.

## Hooks the integrator must add

See `HOOKS.md`:
- `quest-battles/index.json` entries for QB 89 and QB 97;
- `scenes/<id>.json` edits for all 6 quests;
- the 65991 kill binding.

## Quests it would make playable

**0.**

| Quest | Needs | Live measurement still needed |
|---|---|---|
| 65680 | eobj-interact, quest-battle, scene-zone-move | seq 3: which of handlers 12/13/14 is requested; 賈可 handler 18; 19 with the QB91 prompt |
| 65751 | eobj-interact, quest-battle | 朧 handler 23 with the QB97 prompt |
| 65991 | eobj-interact, event-enemies | nameplate 海岸蛞蝓 at T134 (~1, 24.5, 195) |
| 66047 | eobj-interact | 贊特海爾 handlers 10 → 11; EObj handlers 6 → 7 and 8 → 9 |
| 66412 | hand-over (served with `OF_QUEST_ALLOW_HANDOVER=1`); closed by 2 gates only | which handler of a corpse unit is requested (e.g. 11 or 12) |
| 66992 | quest-battle | 赫利・博爾達 handler 4 with the QB89 prompt |

66412 is closed only by its gates. `ClientQuests.Reachable()` does not read gates. Do not copy it into `playable.json` before the live check.

65610 is OPEN and has no file.

## Checks run

HEAD moved from 5e744f74 to cd242cec during the pass.
- **Scratch apply:** the patch was really applied into an empty scratch git repo outside the repo. The other three gap-data FINAL patches went into the same repo: 37 files, no collision.
- **Checker:** `check_gap_data_4.py --repo-root D:/Download/remake` on the applied copy gives `0 error(s)`.
- **Mutations:** `test_mutations.py` on the applied copy gives 18/18 PASS.
- **Names:** an independent sheet read of every name next to an id gives 0 mismatches. The 6 quest names match the Quest sheet.
- **Kill rows:** each has a counter or an `eventEnemy.levelRow`, so there is no loader throw.
- **Not run:** the game, servers, `run-suites.sh`, and `check_enemy_names.py` (no encounter exists).

## Conflicts with other lanes (same ids)

- **66992, gap-order-3:** gap-order-3 ships `e27-gap-order-3/66992.json` with the old proximity mapping:
  - 敏菲利亞 1008969 at seq 1 gets scenes [3, 4] and starts QB89;
  - its gates still read `steps [2] have no scene mapping`.

  Ours puts 敏菲利亞 at seq 1 → 3 and 赫利・博爾達 1009282 at seq 2 → 4 with QB89. gap-order-3's FINAL/READY says to take the gap-data definition, so choose ours.
- **66047 and 66412:** listed only in `gap-order-4/register.json`; that lane has no definition file for them.
- **Group predicate:** the WAVE3 note about 85 vs 75 entries applied to the superseded `stage/`. `stage2` uses the shared 75-entry predicate, index % 6 == 3.
- **crossLane clues** in `register.json` (65888, 66005, 66260, 66726, 69398) are owned by gap-data-3 / -2 / -1 / -6. They agree with those lanes' files and ship nothing here.

## Final apply check

See the line at the bottom.
- Final `git apply --check FINAL/gap-data-4.patch` from the repo root at HEAD 26eea7f6: exit 0 (8 new files).
