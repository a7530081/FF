# gap-order-2 FINAL - READY

**Verdict:** ready-data-only

**Version chosen:** ours. There is no Codex version: `work/codex/takeover2/gap-order-2/` does not exist.

**The patch: `gap-order-2.patch`**
- Regenerated against HEAD 5e744f74.
- sha256 a4fc999e5d3ab5cd67e1c46c906d469f89358e7ef30afa429816f82f1de308af, LF line endings.
- It is the lane patch plus one change: `check_gap_order_2.py` gains `--tables` and `E27_TC_TABLES`, replacing the hard-coded TC path. The review for this lane is in `../REVIEW.md`, written today.

## Files the patch adds
All are new, under `data/original-client/quests/e27-gap-order-2/`:
- `scenes/65637.json`, `scenes/66337.json`: copies of the repo scene maps with the pins applied.
- `register.json`: 29 entries.
- `build_gap_order_2.py`
- `check_gap_order_2.py`

`FINAL/register.json` is the integrator summary. Its `patch` field points here, and `enabled`, `registered` and `live` are all false.

## Hooks the integrator must add
None for inert merging, because nothing reads this folder.

To adopt the pins later (not done here), the steps are:
1. Replace `data/original-client/quests/scenes/65637.json` and `66337.json` with the lane copies, or apply just the pin fields.
2. Clear the order-dp gate text in `definitions-e25d.json`: 65637 step [0], and 66337 step [4] only.
3. Rerun `check_gap_order_2.py --repo .`. It fails if the repo maps drift.

## Switch name
None. The lane is data only.

## Quests this would make playable
**0 new.**
- **65637 如何加入雙劍士行會** is already in `playable.json`. Its only capability is guild-join, which is served. The SOLE pin confirms head scene 0, so the order-dp gate text could be dropped. The talk to 隆沃爾德 1009944 still needs a live client check.
- **66337 達爾坦庫爾家的悲劇** still has step 1 order-dp open: 莊園大門 2001999, scene 3 (ScreenImage) vs scene 2. It also needs eobj-interact and instance-duty.
- **66392 口哨隨風**: the scene choice does not matter (all candidates 2-7 are return-only), but the head is OPEN. It needs eobj-interact.
- **15 open quests**: the per-step live measurement is in the patch `register.json` `liveMeasurement`, and in STATUS.md.
- **11 quests** are covered by other lanes and have no file here.

## Checks run (2026-12-12)
- `git apply --check work/e27/lanes/gap-order-2/FINAL/gap-order-2.patch` from the repo root: OK.
- Applied with `git -c core.autocrlf=false apply` into an empty scratch git directory outside the repo.
- `check_gap_order_2.py --repo D:/Download/remake` on that tree: "2 scene file(s), 29 register entries, 0 error(s)". This also proves the scene files equal today's repo maps outside the e27 fields.
- Mutation test with one actor name and one quest name changed: 7 errors.
- `--tables C:/nonexistent`: fails loudly.
- Independent spot-check of 15 names against the TC sheets: all verbatim (see REVIEW.md).
- Normalised diff of both scene files vs current `quests/scenes/`: only the pin fields and readiness differ.
- Not run: .NET, run-suites.sh, the game, any server. No client behaviour is claimed.

## Conflicts with other lanes defining the same ids
No other lane ships `scenes/65637.json` or `scenes/66337.json`. The register-only entries below overlap with other lanes' files. Read each `liveMeasurement` against whichever definition gets merged.

**gap-cap-4.** Its lane patch ships 65589 and 69419. Its FINAL ships only 69419, with the base heads, which are the same DP heads listed here.

**gap-data-6.** It ships 65684 and 65798 and edits their heads:
- 65684: seq4 賈可 [39,40] -> [39]; seq5 維・凱碧 -> 40.
- 65798: seq3 1004224 [27,40] -> [27]; seq4 阿爾迪斯 -> 40.

This lane's measurement rows are for other steps, so they do not contradict those edits: 65684 steps 2/4 (DP 18/19, 38) and 65798 step 2 (DP 15).

**gap-data-4.** It ships 65751. This lane only lists the step 1/3 東方木人 rows to measure.

**gap-unlock-1.** It ships 66237 and 66457. This lane only gives measurement rows.

**job-MNK.** 66601 seq 5 盧恩族商人 -> scene 18 (NAMEORD) is a finding for that lane. It is not written here.

**doh-WVR/FINAL/register.json.** Its "65637" hit is a ClassJobUnlock note (ROG 65637 has 29), not a definition. No conflict.
