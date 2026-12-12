# gap-order-1 FINAL - READY

**Verdict: ready-data-only**

**Version chosen:** ours. `work/codex/takeover2/gap-order-1/` does not exist, so there was no Codex version to compare.

**Patch:** `gap-order-1.patch`
- Regenerated against HEAD 5e744f74.
- sha256 3129a9dbf207089012f05e520b6b89a58ca6ca3ea8d0cd271f3778a46ca5b207, LF endings.
- Content is the lane patch plus one fix: the checker's hard-coded TC path becomes overridable with `--tables` or `E27_TC_TABLES`. That item was minor in REVIEW.md.

## Files the patch adds
All are new and sit under `data/original-client/quests/e27-gap-order-1/`:
- `65965.json` and `66236.json`: held definitions, `enabled:false`, status held. Each is a verbatim copy of the definitions-e25d entry plus an `e27` block.
- `register.json`: the slice, the covered quests, and 14 analysed quests, with row verdicts and live measurements.
- `check_gap_order_1.py`: the checker.
- `test_check_gap_order_1.py`: 6 unit tests.

`FINAL/register.json` is the integrator copy of the lane register. Its `patch` field now points here, and `enabled`, `registered` and `live` are all false.

## Hooks the integrator must add
None. No loader reads this folder: the C# loaders read named files, `JobEngine.Checks` recurses only into `data/jobs`, and no tools glob recurses into `quests/`.

To use the findings later, these steps are needed, and none of them were run here:
1. Copy the scene pins (66236 seq1→3, seq2→4/5; 65965 seq1→6) into `data/original-client/quests/scenes/<id>.json` as `order-exact`.
2. Feed the 13 reference-tier corrections (66540, 66391) to the scene-map generator.
3. Rerun `check_gap_order_1.py`. It fails if definitions-e25d or the register drift.

## Switch name
None. The lane is data only, and both definitions stay `enabled:false`.

## Quests this would make playable
**0.** Each quest below still needs capabilities or a live measurement:

| quest | still needs |
|---|---|
| 65965 犧牲與誓言 | order-dp fully pinned; still needs capabilities eobj-interact and scene-zone-move. Live: step on 指定地點 EObj 2005045 and log whether scenes 6 then 7 play, or only 7. |
| 66236 我的專屬陸行鳥（雙蛇黨） | order-dp fully pinned; still needs grand-company state (雙蛇黨, questLock 66237/66238), a NameMyChocobo text prompt, hand-over (OF_QUEST_ALLOW_HANDOVER), and the mount reward and unlock:mounts. |
| 12 others (65749 65902 66005 66323 66391 66447 66492 66540 66660 66888 67115 69408) | order-dp still OPEN, plus a closed capability each. The live steps are in the patch `register.json` `analysed[].liveMeasurement`. |

## Checks run (2026-12-12)
Each check, with its result:
1. `git apply --check work/e27/lanes/gap-order-1/FINAL/gap-order-1.patch` from the repo root: OK, 5 new files.
2. Applied the patch with `git -c core.autocrlf=false apply` into an empty scratch git dir outside the repo.
3. Ran `check_gap_order_1.py --root D:/Download/remake` on that applied tree: "rows 150: pinned 15, corrected 13; closed quests: [65965, 66236]; errors: 0". ENpcResident names were verified for 45 actors.
   - This is the freshness proof against today's definitions-e25d.json and scene maps: the checker regenerates the register and requires the definitions to be verbatim.
4. Ran `test_check_gap_order_1.py` with `E27_ROOT=D:/Download/remake`: 6 tests OK.
5. Ran the checker with `--tables C:/nonexistent`: the option is honoured and the sheet step reports "sheets skipped".
   - Caveat: sheet verification is optional by design. A missing TC path gives a note, not a failure, so always read the "ENpcResident names verified" note.

Not run: .NET, run-suites.sh, the game, any server. No client behaviour is claimed.

## Conflicts with other lanes on the same ids
- **66236.** `side-shroud.patch` adds `e27-side-shroud/66236.json`.
  - That file uses a different schema (side-content record) and carries no interactions or head scenes, so the scene pins here do not contradict it.
  - Merge both files, but take the scene mapping from this lane.
  - `gap-unlock-2` lists 66236 only as covered by open-chocobo and gap-order-1.
  - `c5-sys-chocobo-companion/FINAL` mentions it only as a route dependency.
- **66540 and 65749.** Both `gap-cap-4.patch` and `gap-cap-4/FINAL/gap-cap-4.patch` (checked today) ship `e27-gap-cap-4/66540.json` and `65749.json` with the base order-dp heads. For 66540 those are seq1 1006553→3, 1006706→4, 1006707→5, 1006708→6, 1006705→8, and seq2 11/13/14/15/16.
  - This lane's register flags those 66540 heads as violating the one-speaker-key invariant, and gives Sapphire-backed replacements: 5/6/7/8/10 and 13/14/15/16/17/18.
  - The replacements are reference tier, INFERRED. If gap-cap-4's 66540 definition is merged, its heads must not be treated as confirmed, and the live check in register row 1 decides.
  - For 65749 this lane flags the actor 1010616 key violation, but makes no correction.
- **66391.** The gap-data-5 clue (from its superseded first pass) gives the same seq3 remap: 1006318→57/58, 1006319→59/61. The two agree, and no file conflicts.
- **15 covered quests** are carried by the class-/job-/msq-a lanes and get no file here. The list is in `register.json` `covered`.
- No other lane's `register.json` defines 65965.
