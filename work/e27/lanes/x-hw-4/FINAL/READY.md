# x-hw-4 READY

**Verdict: ready** (2 quests, scene-map based, inert until merged). The other 32 stay OPEN (data only, no definition files).

**Version chosen:** ours. work/codex/takeover2/x-hw-4 holds only STATUS.md, SHA256SUMS and verify.py (documentation, no alternative patch). Its claims were checked: the patch is 8 new files (true, re-counted); `msq:heavensward` is used by both x-hw-4 and x-hw-2 and appears in data/original-client/quests/proposals/hw-300-definitions.json, while playable/definitions-e25d use `msq:gridania|limsa|uldah` (so it follows the existing `msq:<name>` pattern, but is not an established group; integrator confirms). Codex's note that core_hook.py/core_scene.py deletions are not in the patch: `git status` now shows the lane folder clean, so nothing to do.

**Fix applied (one, found by re-running the checker at HEAD 1ae7ebde):** register.json `notRegistered` 67881 recorded `duty file data/original-client/duties/cfc-60.json absent at HEAD`; since the original lane build that file became tracked (commit 3f535ad8), so check.py reported 1 problem. Text changed to `tracked` (blocker kind `instance-duty` unchanged: the duty still needs a capability, the file existing does not resolve it). Other 0 problems.

**Files FINAL/0001-e27-x-hw-4.patch adds (8, all new, `git apply --check` OK at HEAD 1ae7ebde):**
- data/original-client/quests/e27-x-hw-4/67886.json, 67891.json (definitions, playable-entry shape, groups `msq:heavensward`)
- data/original-client/quests/e27-x-hw-4/scenes/67886.json, 67891.json (scene maps, dispatch INFERRED from data/story scripts)
- data/original-client/quests/e27-x-hw-4/register.json (34 quests: 2 registered, 32 notRegistered with blockers)
- tools/original-client/quests/e27_x_hw_4/core.py, check.py, test_check.py

**Hooks the integrator must add:** append the two definition objects (minus the `e27` key is optional; check.py `--merged` compares) to data/original-client/quests/playable.json; copy the two scene maps to data/original-client/quests/scenes/<id>.json. Nothing in src/ needs a code edit. After merge run `check.py <root> --merged`.
**Switch:** no new switch. Needs `OF_SCENES_NEW=1` like the other post-2.0 quests (multi-target steps fill `scenes[]` from `interactions[]` only in that mode, per STATUS).

**Playable after integration: 2** (67886 靈魂繼承者, Lv60, 阿爾菲諾 territory 146 -> 阿爾菲諾; reward 1420 gil + 迷你穆恩布瑞達 item 16927. 67891 路易索瓦的得意門生, Lv60, 阿爾菲諾 territory 152 -> 阿莉塞; 848 gil + 管弦樂琴樂譜：永遠的離別 item 17631). Previous quests 67885 / 67890 are not in playable.json, so each needs a grant (test grant) or the chain before it. Each still needs a live measurement in the original client (scene dispatch, speakers, fade-out/in, reward) and the item-reward path for 16927/17631; nothing here was played.
**OPEN (not playable):** 32 quests. Blockers: scene dispatch 27x, closed capability 21x, unserved territory 19x (17 TerritoryType rows, 397 alone blocks 8), duty 5x, quest battle 3x, scene feature 4x, objective 1x.

**Checks run (scratch apply of FINAL patch into an empty git dir, tools run against root D:/Download/remake read-only):**
- `git apply --check` from repo root: OK; real apply in scratch: OK, no CR in files.
- check.py (core.py recompute from data/story + TC sheets): 0 problems (before the fix: 1 problem, 67881 text).
- test_check.py: 20 checks, 0 failed (includes negative mutations, overlap scan, inertness).
- Spot check of names against sheets: done by the reviewer (20 strings) and by check.py (all 34 Quest names/levels re-read from the TC sheets); reward items 16927/17631 names come from the Item sheet via the generator.
**Conflicts with other lanes:** none. No other lane register.json mentions 67886 or 67891; the slice overlap scan in test_check passes. No other lane writes e27-x-hw-4 paths.
**Note:** check/test depend on the TC sheet location (parent of the repo) and on `git ls-files` of the duty/npc folders, so blocker text can drift when other lanes land (as 67881 did); rerun check.py after each merge.
