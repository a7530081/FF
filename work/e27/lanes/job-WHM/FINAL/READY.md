# READY job-WHM

**Verdict: ready-data-only** (inert definitions + inventory; register `quests: []`; 0 quests become playable).

**Codex version chosen:** none (no work/codex/takeover2/job-WHM). Ours kept. No content changed.

**REVIEW.md was missing. Own review result:**
- **Applies cleanly.** `git apply --check` passes from the repo root at HEAD 26eea7f6.
- **New files only.** 11 files, no edits.
- **Inert.** Every quest file has `enabled/registered/live/registerEligible` false and register `enabled:false`. `git grep e27-job-WHM HEAD -- src tools tests work/original-client-run` gives 0 hits.
- **No network or process code.** The checker only imports its own builder via importlib.
- **Names verbatim.** See the spot-check below.
- **Tests assert something.** The checker parses FrontServedCapabilities from ClientQuests.cs and compares the files with class-CNJ-WHM.json, progression/CNJ.json and quest-battle files. It also requires each file to equal a fresh derive (parsed JSON, so CRLF-insensitive).

**Regenerated against current HEAD:** the checker's fresh-derive compare passes on a HEAD scratch tree, so the data equals what the builder produces at HEAD. FINAL/job-WHM.patch content equals the original job-WHM.patch.

**Files the patch adds** (FINAL/job-WHM.patch, 11 new files):
- data/original-client/quests/e27-job-WHM/{65977,66615,66616,66617,66618,66619,66620}.json, inventory.json, register.json
- tools/e27-job-WHM/build_whm_quests.py, tools/e27-job-WHM/check_whm_quests.py

**Hooks the integrator must add:** none. **Switch name:** none.

**Quests/duties/items it would make playable after integration: 0.** Each still needs:
- 65977: event-enemies + quest-battle 17 (t235). Prerequisites 65629/65976 are not served. See also the eobj note under conflicts.
- 66615 (job unlock, 白魔道士之證 / otherReward 15): quest-battle 75 (t319), a job-change rule, and prerequisite 66049, which is unreachable.
- 66616: event-enemies.
- 66617: event-enemies. BNpcBase 1938 is unnamed (OPEN).
- 66618: eobj-interact (墓碑 x3 + emote 祈禱). Order-dp scenes.
- 66619: event-enemies.
- 66620: eobj-interact + quest-battle 76 (t320).
- Out of this chain: relic 66660 and 67255.

Live measurements still needed:
- The quest-completed flag packet for 中療傷 135, 神速詠唱 136, 再生 137, 大療傷 131, 神聖 139 and 天賜祝福 140.
- QB 75 entry and win/lose.
- Order of the 66618 emote and hand-over.
- Displayed enemy names in the client for 66616/66617/66619.

**Checks run (scratch git tree from `git archive HEAD`, FINAL patch really applied):**
- From the repo root as cwd: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/e27-job-WHM/check_whm_quests.py` → `quests checked: 7, register quests: [] ... PASS`. Passed with both core.autocrlf=false and true.
- Negative test: renaming 66617 to 角尊的榮譽X → FAIL (2), rc=1.
- TC-sheet spot-check: 24 entries, 0 mismatches.
  - Quest: 65976 心為森所惑, 66049 青葉的思考, 66618 偉人的足跡, 66619 惡徒的報應, 66620 鎮撫的儀式, 67255 不淨之物.
  - ENpcResident: 1002965/1002966 希爾菲, 1007851/1007852 阿・盧恩・神納, 1007853 普庫諾・珀奇, 1007861 庫普恰・咕啪.
  - Action: 131 大療傷, 135 中療傷, 136 神速詠唱, 137 再生, 139 神聖, 140 天賜祝福.
  - BNpcName: 134 污濁的土元精, 2043/2045 慍怒元精, 2046/2047/2048 紅腹盜墓蜂兵.
  - The names match by id, but the kill bindings are Garland T3 INFERRED, not TC placements.
- Not run: dotnet, server, client, check_enemy_names.py (nothing registered). These are engineering checks only.

**Conflicts with other lanes defining the same ids:**
- No file-path collision.
- class-CNJ/FINAL also defines 65977 and 66615. Name, level and previous match.
- The capabilities differ: class-CNJ adds **eobj-interact** to both. This lane copies coverage-arr-e25d, which lists only event-enemies + quest-battle (65977) and quest-battle + scene-zone-move (66615).
  - class-CNJ measured EObj 2000899/2000901/2000906 (Levels 3796483/87/92, t153) as the spawn triggers of the 65977 kill steps. This lane's 65977.json carries the same EObj ids as step actors.
  - For 66615 class-CNJ keeps eobj-interact conservatively, for EObj 2002391.
  - Register 65977/66615 from class-CNJ, or add eobj-interact here before any registration. Both are held either way, so nothing becomes playable by mistake.
- c5-hw-jobs/FINAL lists 67255 as owned by gap-cap-4/gap-order-3. That is an external row here, with no definition in this lane.
- gap-cap-2, gap-cap-3, gap-data-2, gap-order-1, gap-order-4, gap-order-5 and gap-order-6 list WHM ids only as covered.
