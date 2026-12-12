# READY c5-shb-optional

- **Verdict:** ready-data-only.
- **Version chosen:** ours. There is no `work/codex/takeover2/c5-shb-optional`. Codex `shb-base/optional-quests` stays a cross-check: it has the same 570 ids, and its 545 disabled definitions are not shipped.
- **Patch:** `FINAL/c5-shb-optional-final.patch` (sha256 87bcfd4e…), rebuilt with the fixed `build_shb_optional.py D:/Download/remake <scratch>`. `git apply --check` from the repo root passes at HEAD 147766fd.
- **Files added (9 new, all under `data/original-client/quests/e27-shb-optional/`):**
  - `register.json`
  - `inventory.json` (570 rows)
  - `drafts/69384.json`, `drafts/69385.json`, `drafts/69428.json`, `drafts/69429.json`, `drafts/69430.json`
  - `check_e27_shb_optional.py`
  - `test_e27_shb_optional.py`
- **Must-fix items applied:**
  1. **Overlap with c5-shb-jobs (WAVE5 0.4: the jobs lane wins).**
     - The 7 drafts 68746, 68752, 68761, 68762, 70309, 70310 and 70313 are removed.
     - All 59 job and role quests are marked `ownerLane: c5-shb-jobs`, with the blocker `owned-by-other-lane`. The rule is the same as the jobs lane: Expansion 3 and JournalGenre in the job genres from data/story/jobquests, or 214-217.
     - `register.ownedByOtherLanes` lists the ids. The checker re-derives them from the rule and from the e27-shb-jobs files when present.
  2. **The scene-map claim was wrong.** "0 of 570 have a scene-map entry" held only for `data/story/msq/scene-map.json`.
     - `data/story/quests/scene-map.json` has every one of the 570 (MEASURED):

       | State | Quests |
       |---|---|
       | complete=false | 235 |
       | complete, basis inferred-order | 156 |
       | complete, basis inferred-name | 49 |
       | complete, basis structure | 93 |
       | complete, basis speaker-join | 37 |

     - Inventory rows now carry the map source, basis, `unassignedScenes` and `noUnassignedContent`. Unassigned content scenes count as `scene-dispatch-open`, and inferred-name is treated as inferred.
     - The 5 remaining drafts have a complete structure map, but content scenes are unassigned: 69384 [2,4], 69385 [4,5], 69428 [3], 69429 [2,4], 69430 [2,4]. They therefore stay open.
  3. **The prerequisite gap is now a blocker.** `prerequisite-not-playable` (a previous quest not in playable.json) applies to 480 rows. The drafts listed it before but did not block on it.
  4. **The stale STATUS note is withdrawn.** It said the c5-shb-currents stage was empty. That lane ships 54 currents, and its 24 non-MSQ current quests appear only as inventory rows here.
- **Decisions now:** 接 0, 要改 5 (the 69384 chain), owned by c5-shb-jobs 59 (of which 7 were formerly 要改 here), 先留 506.

  Blocker counts (overlapping):

  | Blocker | Rows |
  |---|---|
  | territory-not-served | 543 |
  | prerequisite-not-playable | 480 |
  | scene-dispatch-open | 455 |
  | unserved-capability | 370 |
  | scene-dispatch-inferred | 94 |
  | instance-duty | 23 |
  | quest-battle | 16 |

- **Switch:** none. The lane is inert: `registered/enabled/live` are false, `quests` is empty, and the checker proves that no code in src/ or work/original-client-run names the folder.
- **Hooks:** none.
- **Playable after integration:** 0.
  - The closest are the 5 drafts, all in territory 418. Each still needs:
    - its predecessor quests playable (69208 etc., see each draft's `previousNotPlayable`);
    - scene dispatch for the unassigned scenes. The live check is in STATUS: test-grant the predecessor in 418 and log scene ids per actor and sequence.
  - The rest need NPC data for 80 territories, the closed capabilities listed above, and scene dispatch.
- **Checks run in scratch** (the FINAL patch was really applied onto a `git archive HEAD` tree with the c5-shb-jobs FINAL applied; gitignored `data/story/quests/scene-map.json` and `data/story/jobquests` were copied in; sheets passed through the new `E27_TABLES` env override, whose default is unchanged):
  - `check_e27_shb_optional.py`: `FAIL 0`.
  - `test_e27_shb_optional.py`: `passed 13 failed 0`. That is 10 old plus 3 new planted mistakes: a draft for a jobs-owned id, dropped ownership, and unmarked unassigned scenes.
  - Independent `local_excel` spot-check of 10 random inventory names: 10/10 verbatim. The U+E0BE/U+E0BF glyph prefixes are kept as they are in the sheet.
- **Conflicts with other lanes:**
  - **c5-shb-jobs:** resolved as above. Do not register the 59 ids from here.
  - **c5-shb-currents:** the 24 current quests are inventory only here and defined nowhere.
  - **c5-sys-beast-tribes:** 68980 and the ShB tribe dailies are inventory rows here. That lane's rule owns them.
  - **No other lane patch adds these paths** (scripted scan).
