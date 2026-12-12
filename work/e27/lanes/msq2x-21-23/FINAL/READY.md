# msq2x-21-23: READY

- **Verdict:** ready
- **Codex version:** none. There is no `work/codex/takeover2/msq2x-21-23/`.
  - Codex's arr-post view of 69415 and 66993 was "等實機 (scene order only)". c5-arr-post already decided to take this lane's version for both (接 lane msq2x-21-23).
- **Patch:** `0001-e27-msq2x-21-23.patch` (sha256 prefix da9084a0ab64fffb).
  - I regenerated the patch against the current tree. `build_msq2x.py <repo> <scratch>` was re-run at HEAD 39ef0c3f.
  - The 3 quest and scene files are identical to the lane patch.
  - `register.json` differs in 3 blocker texts, which now match HEAD:
    - the duty files for 真 利維坦殲滅戰 (CFC 72) and 真 拉姆殲滅戰 (CFC 77) are now "tracked in HEAD";
    - the 66996 deliver-item citation is now `ClientQuests.cs:561` (it was :545).
  - `git apply --check` passes from the repo root at HEAD 1ae7ebde (re-checked; 26eea7f6 earlier).
- **register.json:** a copy of the applied, rebuilt file. It has 2 `quests[]`, 21 `installed[]`, 15 `notRegistered[]`, 1 `proposals[]` (66996, not registered) and the `merge` steps.

## Files the patch adds (6 new, none modified)

- data/original-client/quests/e27-msq2x-21-23/{69415.json, 66993.json, scenes/66993.json, register.json}
- tools/original-client/quests/e27_msq2x_21_23/{check.py, test_check.py}

## Hooks the integrator must add

1. Append 69415.json and 66993.json to playable.json and set `order`: 69415 after 69414, 66993 after 66992.
2. **Replace** `quests/scenes/66993.json` with `e27-msq2x-21-23/scenes/66993.json`. 69415 uses the existing map.
3. Update `scenes/index.json` and `playable-blocked-e25d.json`.
4. Re-run `check.py <repo> --merged` and `test_check.py`.

Hazards:
- `speaker-pair` ranks 0, so live_list-type tools will list the 14 remapped talks as weak.
- `mappedForPlay: false` stays in the replacement map.
- Regenerating playable.json from definitions-e25d drops the merge.

## Switch name

`OF_SCENES_NEW=1`. The multi-target `scenes[]` are filled from `interactions[]` only in that mode. The patch adds no switch.

## Playable after integration: 2

Neither quest is naturally reachable.

- **69415 拂曉的使命** (Lv50)
  - Grant: `questgrant 69414`, or `questgrant 66728` and then 69414 with OF_QUEST_ALLOW_HANDOVER=1.
  - Live measurements still needed:
    - Does 弗弗魯帕 play scene 4?
    - Scenes 5 and 6 (cutscene 460) are not sent. Does reward scene 7, which starts with FadeIn, look right without them?
    - There are 4 choice rewards and no window path for them.
- **66993 先鋒組織** (Lv50)
  - Grant: `questgrant 66992`. Its predecessor depends on QB89.
  - Live measurements still needed:
    - Does each recruit play its remapped first scene?
    - Does the counter advance 1/5 to 5/5?
    - What do the repeat scenes do?
    - Is the scene 14 Menu answer returned?
    - Does the screen return after scene 35's FadeOut without cutscene 538?
  - The 12 name joins rely on romanisation only (INFERRED). They are grounded by the actor define order.

## Checks I ran (2026-12-12; scratch = session scratchpad/final)

- `git apply` of the FINAL patch into an empty scratch git repo: OK, 0 CR bytes.
- `check.py <repo> <applied folder>`: 2 registered, 21 installed, 15 OPEN, 0 problems. It printed 1 NOTE: 66993 has a Menu in scene 14.
- `test_check.py <repo> <applied folder>`: 17 checks, 0 failed.
- Independent name check against the TC sheets: 33 entries, 0 mismatches.
  - 2 quests.
  - 27 ENpc, for example 1002058 弗弗魯帕, 1003282 雷納, 1000915 卡爾瓦蘭, 1000918 羅絲溫, 1001000 赫・納恩薩, 1006263 于爾桑代爾, 1001691 耶蘿・姆恩.
  - Items 5825, 6237, 6238, 6239.
- Not run:
  - the lane's .NET smoke probe (src/Reimagined.Runs is unchanged since it ran);
  - the game, servers and suites.

## Conflicts with other lanes

1. **c5-arr-post**
   - Its register gives stations 142-179 to this lane and adopts both registrations.
   - Its merge step re-runs `arr_post.py check --merged --lanes ...` after this lane, msq2x-24-25 and msq2x-255.
2. **msq-c**
   - Its STATUS lists 69415 and 66993 as OPEN, because the report chain and cutscene 538 are unbound.
   - It has no file or register entry for them, so nothing collides. Its OPEN rows are superseded by this lane, which is the station owner.
3. **66992, the predecessor of 66993**, has definitions in gap-data-4 FINAL and gap-order-3 FINAL. c5-arr-post FINAL lists it as a double registration, and one version must be picked.
   - It is still behind the closed quest-battle capability (QB89).
   - If one of those versions is merged into playable.json, set 66993's `needsTestGrant` to [] and `prerequisitesInList` to true, then re-run `check.py --merged`. The chain check compares needsTestGrant against the previous quests that are missing from playable.json.
4. **The 66996 proposal** (per-NPC trade data) is not registered.
   - Stale text: the proposal says QuestTradeMulti.cs and trade-multi.json are "working-tree only". Both are now tracked in HEAD (`src/Reimagined.Runs/QuestTradeMulti.cs`, `data/original-client/quests/trade-multi.json`, behind `OF_QUEST_TRADE_MULTI`).
   - trade-multi.json has no 66996 row.
   - Making 66996 playable is a follow-up: add its row from `proposals[0]` to trade-multi.json, and bind cutscene scenes 30/39/41. It is not part of this patch.
