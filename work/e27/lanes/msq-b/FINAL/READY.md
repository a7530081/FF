# msq-b: READY

- **Verdict:** ready-data-only.
  - Merge the data and tools now, but do not register 66284 in playable.json until the shared qty-0 talk rule (hook 1) is fixed or the owner accepts an early end.
  - Under the current rules, `ClientQuests.cs:441`/`545` gives `Math.Min(st.Qty, …)` with Qty 0. The step therefore ends after the first of the three merchants. I checked HEAD 26eea7f6, and the problem is still there.
- **Codex version:** none. There is no `work/codex/takeover2/msq-b/`.
- **Patch:** `0001-e27-b-msq-definitions.patch` (sha256 prefix 82a60c5e41a6a930).
  - It was regenerated from the applied tree after the REVIEW fix. `git apply --check` passes from the repo root at HEAD 1ae7ebde (re-checked; 26eea7f6 earlier), and the patch has LF only.
- **register.json:** a copy of the applied file. It has 1 entry in `register[]`, 14 in `open[]` and a `merge` list. It is unchanged from the lane.

## REVIEW items

- **Fix 1 (absolute EXD path): applied.**
  - `check_e27b.py` now takes `--exd` and the `E27B_EXD` environment variable. The default is still the read-only install export.
  - It also takes `--quest-schema` and `E27B_QUEST_SCHEMA`. The pinned Quest.yml sits under `state/test-work/story-schemas/`, which git does not track, so a clean clone needs this override.
  - New test `test_exd_override_is_used`: a folder without sheets is used and makes the check raise, and the default stays `INSTALL_EXD`. The suite now has 18 tests.
- **Fix 2a (the 5/6/7 → 2/4/6 scene remap is INFERRED, speaker-pair): kept, and it needs a live check.**
  - The remap is grounded in the decoded script's speaker keys NPCA/NPCB/NPCC and the listener order. The generator's order-dp mapping gave two merchants the same speaker NPCC.
- **Fix 2b (shared qty-0 rule gap): cannot be fixed inside this lane.**
  - It is a shared rule in src/Reimagined.Runs. I found no lane patch that changes ClientQuests.cs to use `counterMax` (searched work/e27/lanes/*/*.patch and */*/*.patch).
  - This is why the verdict is ready-data-only rather than ready.

## Files the patch adds (6 new, none modified)

- data/original-client/quests/e27-b/66284.json
- data/original-client/quests/e27-b/register.json
- data/original-client/quests/e27-b/scenes/66284.json
- tools/quest_e27b/build_e27b.py
- tools/quest_e27b/check_e27b.py (changed by Fix 1)
- tools/quest_e27b/test_e27b.py (one test added)

## Hooks the integrator must add

1. **Shared rule (blocking for registration).** When a talk step has `qty` 0 and `todos[].counterMax` > 1 (client-lua-static GetTodoArgs; 3 for 66284), credit up to counterMax distinct targets instead of 1.
   - The same gap affects these installed quests, which must be re-run after the change: 66313 (engineering probe confirmed); 66379, 66474, 66496, 66499 and 66155 seq 2 (INFERRED from data); and 66711, which c5-arr-post lists.
2. After hook 1, append `e27-b/66284.json` to playable.json and set `order`.
3. **Replace** `quests/scenes/66284.json` with `e27-b/scenes/66284.json`. Otherwise the generated order-dp scenes 5/6/7 play.
4. Update `scenes/index.json` and `playable-blocked-e25d.json`.
5. Re-run `check_e27b.py --merged` and the tests with `E27B_MERGED=1`.
6. Regenerating playable.json from definitions-e25d drops this merge.

## Switch name

None in the patch. Playing it requires `OF_SCENES_NEW=1`, because the seq-1 multi-target scenes are filled from `interactions[]` only in that mode.

## Playable after integration: 0 now, 1 after hook 1

- **66284 橋上的證言** (Lv24). It is not naturally reachable: 66283 needs 66282 從森林歸來, which needs 66280 蠻神拉姆, and both have no definition. Trying it needs `questgrant 66283`.
- Still needs live measurement:
  1. Whether the merchants play scenes 2/4/6 with their own lines (NPCA/NPCB/NPCC).
  2. Whether the ToDo counter goes 0/3 → 3/3.
  3. What the repeat scenes 3/5/7 do on a second talk.
  4. Whether the per-merchant markers (UI8AL/UI8BH/UI8BL) clear.
  5. Whether the report scene 8 and the non-completing talks 9/10/11 behave as described.
- `expAmount` stays null because the formula was not recovered. Nothing was invented.

## Checks I ran (2026-12-12; scratch = session scratchpad/final)

- `git apply` of the FINAL patch into an empty scratch git repo: OK, 0 CR bytes.
- `check_e27b.py --defs <applied e27-b> --repo-root <repo>`: 0 errors (3 steps, 7 NPC placements). The same result with an explicit `--exd`.
- `test_e27b.py` (E27B_REPO_ROOT=repo, E27B_DEFS=applied): Ran 18 tests, OK.
- Independent name check against the TC sheets: 6 entries, 0 mismatches.
  - Quest 66284 橋上的證言.
  - ENpc 1006196 希希巴魯, 1006204 悠閒的商人, 1006205 散漫的商人, 1006206 多話的商人.
  - Item 5743 鮭魚粉染劑.
- Before the fix, at HEAD 39ef0c3f, the lane patch also gave 0 errors and 17 tests OK.
- Not run: the .NET probe (the lane ran it before; src/Reimagined.Runs is unchanged), the game, servers, suites.

## Conflicts with other lanes

- No other lane defines or registers 66284 (searched work/e27/lanes register.json and patches, and work/codex/takeover2).
- 66280, 66282 and 66053 remain the missing main-story definitions noted in WAVE3, and no lane supplies them.
