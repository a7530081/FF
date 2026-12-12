# c5-hw-optional FINAL (2026-12-12, rebuilt at HEAD 39ef0c3f)

## Verdict
ready-data-only. The review verdict was integrate-after-fix. The fix is done here: the mirror files 67645, 67646 and 67659 were dropped.
FINAL/ supersedes the lane-root patch; apply only FINAL/c5-hw-optional.patch.

## Version chosen
Merge. I took Codex's `work/codex/takeover2/c5-hw-optional/replacement.patch` with two changes (owner label; line-ending-tolerant rebuild comparison, see Checks run).

What I took from Codex (claims verified locally):
- It drops the three mirror files.
- It adds the three ids to `OWNED_ELSEWHERE_IDS` in the builder, so a rebuild cannot recreate them.
- It removes them from inventory.json, register.json and the territory lists.
- Its claims match local data:
  - 141 definitions, 106 先留, 35 要改, 2 `candidatesSceneOnly` (69493, 67924), register [] and enabled/live false;
  - 146 files;
  - the patch applies at HEAD;
  - checker 0 errors and the 22-case test pass (I ran both on Codex's version before changing it).

What I changed:
- The owner label is now `'c5-hw-jobs'` instead of `'job-quests'`.
  - Reason: c5-hw-jobs/FINAL ships these three as job-chain lead-ins.
  - Codex job-quests `proposals/new-job-definitions.json` is not in HEAD's data tree, and c5-hw-jobs/FINAL says not to merge it for these ids.
  - The register key is now `owned:c5-hw-jobs: 3`.
- The builder was rerun with `--head 39ef0c3f`. Only register.json and inventory.json changed: the head string and that key. The 141 quest files are byte-identical to Codex's version and to the reviewed patch.

## Files the patch adds (FINAL/c5-hw-optional.patch, LF, 146 new files under data/original-client/quests/e27-hw-optional/, modifies nothing)
- 141 quest definitions `<id>.json` (e27-hw-optional-definition/1)
- register.json (copy in FINAL/)
- inventory.json
- build_hw_optional.py
- check_hw_optional.py
- test_check_hw_optional.py

## Hooks the integrator must add
None. This is a data lane with no HOOKS.md.

## Switch
None. Nothing under src/, tools/ or work/original-client-run reads the folder, and the checker asserts this.

## Playable after integration
0. `register[]` is empty because the strict rules leave nothing registrable.

The 35 要改 quests are listed in ../STATUS.md. What they still need:
- **Territory NPC data:** 33 of the 35 need it. 69493 and 67924 are the exceptions. The served set is 17 territories; 419, 886, 478, 397-402 and 427 are missing.
- **Scene dispatch evidence (live):** 67924 is the shortest measurement.
  - Grant 67093, accept and report, and record which scenes play.
  - That settles the 60-quest `scene-unassigned` class.
- **69493 and 67924 (scene only):** each still needs its test grant (69492 and 67093) and a front scene plan file.
- **The 106 先留 quests:**
  - capabilities: eobj-interact 84, instance-duty 35, emote, quest-battle 67824 (QuestBattle 5002 has no sheet row);
  - unresolved steps, unbound enemies, unexpanded relic rewards;
  - the crafter/gatherer model;
  - the raid/alliance/relic/重建伊修加爾德 systems.

## Checks run
- Re-check at HEAD 26eea7f6 and 54c880c4: `git apply --check FINAL/c5-hw-optional.patch` from the repo root: OK. HEAD moved during this work; since 39ef0c3f only tools/suite/ changed (new suite files); none of them mentions these lane folders (git grep at HEAD), and data/, src/ and work/original-client-run are unchanged.
- `git apply --check FINAL/c5-hw-optional.patch` from the repo root: OK.
- Scratch: `git archive HEAD` of data/ tools/ src/ plus copies of the untracked story folders.
- Line-ending fix in this FINAL: `check_hw_optional.py` now compares the rebuild ignoring CRLF/LF. The reviewed and Codex versions compared raw bytes. Under this machine's `core.autocrlf=true`, `git apply` writes CRLF, and the old checker then reported 143 rebuild errors on a correct tree. With the fix, the FINAL patch applied under autocrlf=true gives 0 errors and 22/22. The hand-edit mutation is still caught.
  - The FINAL patch was really applied there: 146 files.
- `check_hw_optional.py --repo-root <real repo, read-only> --defs <scratch folder> --exd <TC exd>`: 141 quests, 0 errors.
  - The rebuild writes only to a TemporaryDirectory.
  - The real repo is used because the Quest/InstanceContent yml lives in untracked `state/test-work/story-schemas`. It is read, never copied.
  - With the scratch root, the check prints the yml NOTE (those re-reads are skipped), and only register.json differs on rebuild. I diffed it: the cause is the `codexClue` block (rowsInClue, clueGenreNotTaken), which the builder derives from work/codex/hw-base clue files absent in scratch. In the integrator's tree, work/codex must stay present, or the rebuild comparison fails.
- `test_check_hw_optional.py --repo-root <real repo> --exd <TC exd>`: 22 cases passed, including the 21 mutations.
- My spot-check: 10 random quest names equal Quest Column0 verbatim (69264, 69375, 69508, 67748, 67747, 69535, 69377, 67647, 69263, 67872). The checker re-reads names, ENpcResident, Level, Item, EventItem and CFC on every run.
- Not run: .NET, game, server, run-suites.sh, check_enemy_names.py (no enemy name is bound).

## Conflicts with other lanes
I scanned every lane patch and FINAL patch for quest-definition files.
- **67645, 67646, 67659:** the only overlaps were these three, shared with c5-hw-jobs. They are resolved by this FINAL dropping them.
  - The reviewed lane patch c5-hw-optional.patch must NOT be applied. Use FINAL only.
  - Codex's replacement.patch should not be applied either; it is superseded by this FINAL, which has the same 141 quest files.
- **Aether-current ownership: the AetherCurrent sheet and the data/story projection disagree.** OPEN; neither lane defines the eight quests.
  - The builder excludes 19 zone side quests as "風脈泉-only, owner c5-hw-currents", based on otherReward 風脈泉 in the TC-derived projection data/story/quests (the raw Quest column was not re-read).
  - 4 of them are not AetherCurrent quests in the 7.3 AetherCurrent sheet (MEASURED): 67326 軍火小偷, 67333 棘手的大傢伙, 67364 這藏著一隻莫古利！ and 67410 戰旗所述的夕陽.
  - The AetherCurrent-sheet quests 67328 天然驅龍香, 67334 驅逐巨鳥, 67365 忙碌的園藝家們 and 67437 在廢村等待的人 carry no 風脈泉 otherReward. They fall into the 250 "no signal" quests.
  - Which quest really grants the current in 7.3 is OPEN; a live check would settle it.
- **67647 冰雪廢堡暮衛塔:** defined here as a duty-unlock quest. It is also a set-1 quest current in the c5-hw-currents table, which only references it. Compatible.
- **Register scan:** a Python pass over every other lane's register.json and every `questId` in other lane patches found one more mention: 67633 生命、精選，另一個答案. In open-materia it is only an NPC-service `target` reference, and its STATUS lists it as out of lane. Compatible.
- **Other owners:** 67642 belongs to c5-sys-leves, beast-tribe genres 49-54 to c5-sys-beast-tribes, and the job/craft chains to the job and doh lanes. None is duplicated here.

