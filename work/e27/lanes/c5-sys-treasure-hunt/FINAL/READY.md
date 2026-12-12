# READY: c5-sys-treasure-hunt (2026-12-12)

**Verdict: ready** (inert and default-off; nothing becomes playable until hooks + switch + a map source + chest content exist, see below).

**Version chosen:** ours (C# `TreasureHuntHost`). Codex `solo-round2/treasure` `MapHunt` is not adopted (caller picks the spot, exact Level id, no unlock check, no abandon).
Codex takeover2 (`work/codex/takeover2/c5-sys-treasure-hunt`, a HOOKS.md-only patch `hooks-review.patch`): verified against the lane.
- H2 catch `RuleException` only and return false: **taken** (same as our REVIEW fix 1; matches the existing Program.cs duty-who pattern; applied in FINAL/HOOKS.md). Reason: a refused snapshot must read "not unlocked", never "completed".
- Line-number/HEAD note: **taken in spirit, own wording** (anchors re-counted at HEAD f61df076, each once). Codex's d1e77a40 wording is stale.
- Codex's claims (10 page hashes, Item 6688, 45 distinct Level coordinates, 66747, 19/20 -> 1694/1695) re-checked by `e27_treasure_hunt_check_data.py` 18/18 on the TC sheets. Not trusted by count.

## Files in FINAL
`c5-sys-treasure-hunt.patch` (unchanged content; `git apply --check` OK at HEAD f61df076), `HOOKS.md` (fixed), `register.json`, `STATUS.md`, `build_treasure_data.py`, `build_fixture.py` (lane-only generators, not in the patch).

## Files the patch adds (6, no existing file edited)
- `src/Reimagined.OriginalFront/E27/TreasureHuntHost.cs`
- `work/original-client-run/e27_treasure_hunt_front.py`
- `work/original-client-run/e27_treasure_hunt_replay.json`
- `work/original-client-run/e27_treasure_hunt_test.py`
- `work/original-client-run/e27_treasure_hunt_check_data.py`
- `data/original-client/e27-sys-treasure-hunt/treasure-g1.json`

## Hooks the integrator must add (HOOKS.md; all inert while `OF_TREASURE_HUNT` unset)
H1 field, H2 construction (with the RuleException catch), H3 message case, H4 self-test in `Program.cs`; F1 import, F2 `on_action` line, F3 `on_rules` line in `bridge_front.py`; optional two lines in the suite runner. Switch: **`OF_TREASURE_HUNT=1`** (add to the suite unset list).

## What it would make playable
- Items/key items: 陳舊的地圖G1 6688 -> 寶物地圖G1 2001087 (TreasureHuntRank 1); 45 buried spots (TreasureSpot row 1) in 15 territories; general actions 解讀 19 / 挖掘 20 (Actions 1694/1695); quest 66747 浪漫的寶藏獵人 as unlock.
- Playable-after-integration count: **0** (a dig can answer "found" but the chest is `open`: no spawn/contents/enemies in local data; no map source because gathering is library-only; decipher is refused `inventory-unbound`).
- Capability / measurement each still needs: dig 473 type/id (1/1695 vs 5/20) and ActionEffect wait; 挖掘 usability without the UnlockLink 25 bit; decipher wire and key item into container 2004; chest spawn 240/940/383 for treasure chests; chest content table (gap-ledger I02, none locally). Four short owner-session steps are in STATUS.

## Checks run (scratch only)
- `git apply --check` repo root: OK. Real apply in empty scratch git repo: OK.
- `e27_treasure_hunt_test.py`: PASS 42/42. `e27_treasure_hunt_check_data.py`: PASS 18/18 (reads TC EXD through tools/store/exdio.py, not SKIP).
- C#: `git archive HEAD src` + new file + H1-H4 (extracted from the FINAL HOOKS.md text) -> `Reimagined.OriginalFront.csproj` Release build: 0 warnings 0 errors. `TreasureHuntChecks` in a scratch console (file alone, TreatWarningsAsErrors): 23 pass 0 fail.
- Not run: main-tree build, OriginalFront SelfTest, suite runner, game, any server.

## Conflicts with other lanes
- Quest **66747**: lane `side-lanoscea` (patch + `quests/e27-side-lanoscea/register.json`) adds quest 66747 to the quest data. If that lane is integrated and 66747 becomes completable/playable, this lane's unlock opens by design (that is the intended link; no id clash in code). Integrate order: side-lanoscea first is fine.
- `2001087` also appears in `gap-cap-3.patch` as an eobj/actor id (different id space from this lane's EventItem 2001087); no shared file or switch. Not a conflict, noted only.
- No other lane uses `OF_TREASURE_HUNT`, `TreasureHuntHost` or TreasureSpot/TreasureHuntRank (grep of lane patches/registers/HOOKS/STATUS).
