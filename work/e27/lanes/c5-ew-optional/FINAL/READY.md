# READY: c5-ew-optional

- **Verdict:** ready-data-only. The 3 candidates also need an integrator registration step and a predecessor test grant; see below.
- **Version chosen:** this lane, with the role quests removed. There is no `work/codex/takeover2/c5-ew-optional`. Codex `work/codex/ew-base/optional-quests` (505 clue ids) is clue data only. All 505 ids fall inside Expansion 4; I did not use its rules or pass counts.
  - For the 34 role quests, c5-ew-jobs is used instead of this lane (the jobs lane wins; see REVIEW.md).
- **Files the patch adds** (`FINAL/c5-ew-optional.patch`, 140 new files under `data/original-client/quests/e27-ew-optional/`):
  - 136 `<id>.json` definitions;
  - `register.json` and `inventory.json`;
  - `build_ew_optional.py` and `check_ew_optional.py`, the FINAL versions, whose sources are in `../src/`.
  - The old 0001 patch had 174 files and must not be applied.
- **Hooks the integrator must add:** none in the patch. To open the 3 candidates later, add 70200, 70201 and 70185 to the playable list through the existing quest-registration path. Their predecessors 70199 and 70182 are 先留, so normal play cannot reach them; each needs a test grant (`needsTestGrant`) or the predecessor served first. 70200 also has `pendingEffects` UNLOCK_IMAGE_DD3_630_SHINSO 1161, whose meaning is OPEN and which is not applied.
- **Switch name:** none. `enabled:false live:false`, and every definition is `enabled:false`.
- **Playable after integration:** 0 as delivered. The 3 candidates can become playable only after registration and a predecessor test grant. Each still needs a live check:
  - 70200 強梁霸道終滅亡 at 珂爾・拉布恩塔 1044501, territory 156: which of scenes 0/1 plays on accept, and whether the turn-in plays scene 3;
  - 70201 優雷卡的真相: scenes 2-4 per speaker, and turn-in scene 6 at receiver 1044508;
  - 70185 為了民眾與近鄰 from 珂珂蘇 1043777 (territory 130) to 1043778 (territory 131): accept scene 0/1, step scene 2, turn-in scene 4.

  For the other quests:
  - 59 要改 need NPC data for their territories, mainly 962 舊薩雷安, 963 拉札漢, 957 薩維奈島, 819 and 956 迷津, plus a scene-dispatch decision.
  - 74 先留 need eobj-interact, instance-duty, event-enemies or quest-battle, or have unbound enemy names.
- **Checks run** (scratch, outside the repo):
  - `git apply --check FINAL/c5-ew-optional.patch` from the repo root: OK.
  - Applied in an empty git repo, `check_ew_optional.py --selftest` (EWO_ROOT = repo, read-only): `0 failures, 12 selftests caught`, exit 0.
  - Planted role quest 69638 back in: 2 FAIL (id set, owned-genre check).
  - The builder was rerun at HEAD 5e744f74, and the 136 definitions are byte-identical to the lane's (ignoring CRLF).
  - Independent spot-check: 12 definitions, 0 mismatches.
- **Conflicts:**
  - 34 ids were shared with c5-ew-jobs; this is resolved, and they are now only in c5-ew-jobs.
  - Beast-tribe genres 67-72 (102 quests) belong to c5-sys-beast-tribes and are not defined here.
  - Of the 233 zone side quests (summary only), some grant aether currents. c5-ew-currents lists them as mentions, but they are not defined anywhere.
  - My scan of every lane patch found no other quest id that another lane also defines.

- **Recheck at a later HEAD:** `git apply --check` passed again at HEAD 39ef0c3f, the newest HEAD seen during this pass.
- **Codex tables checked:** `work/codex/takeover2/{wave2,wave3,waves45}/STATUS.md` have no row for this lane. No takeover2 folder carries this lane's name.
- **Full register scan:** I parsed every other `work/e27/lanes/*/register.json` and `*/FINAL/register.json` (JSON walk, not filenames) against this lane's ids. The only numeric hits are territory ids in blocker text, such as 796 天青鬥場 in c5-shb-jobs and 886 蒼天街 in c5-hw-optional. They are coincidences, not definitions, so there is no conflict.
