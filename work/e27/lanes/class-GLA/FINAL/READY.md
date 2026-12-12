# READY class-GLA

**Verdict: ready-data-only** (inert blocker inventory + independent checker; registers zero quests).

**Codex version chosen:** none (no work/codex/takeover2/class-GLA exists). Ours kept. Codex round2-fixes GLA entries were verified in STATUS.md; corrections are recorded there.

**Files the patch adds** (FINAL/class-GLA.patch, 4 new files, `git apply --check` passes from the repo root against HEAD f61df076):
- data/original-client/quests/e27-class-GLA/blockers.json
- data/original-client/quests/e27-class-GLA/register.json (`register: []`, one `held` reason per quest)
- tools/e27/class_gla.py (build / check)
- tools/e27/test_class_gla.py (17 checks)

**Fix applied (REVIEW Fix 1):** hard-coded TC sheet path in class_gla.py is now `E27_TC_EXD` env var or the existing `--exd` flag, default unchanged. Fix 2 (11 unplaced EObjs, 3 unbound 65801 enemy names stay OPEN, register stays empty): kept as honest gaps.

**Hooks the integrator must add:** none. Nothing reads the new folder.
**Switch name:** none (inert).

**Quests that would become playable:** 0 now. Held: 65792 (needs emote, event-enemies), 65797 / 65824 (eobj-interact, event-enemies, quest-battle), 65798 (event-enemies, quest-battle), 65799 (eobj-interact, quest-battle; hand-over needs OF_QUEST_ALLOW_HANDOVER=1), 65800 (event-enemies, quest-battle), 65801 (event-enemies, quest-battle; hand-over switch). Each also needs live measurement (STATUS.md "Questions only a live session can answer"): 65792 which interaction spawns which enemy and kill count; 65797/65824/65798 kill counter and quest-battle prompt scene; 65800 what Level row 3986472 spawns; 65801 enemy names (bases 1240/1241/1242 unbound; candidates 1304/929/974 NOT bound); quest battles 19-23 enemy names.

**Checks run (scratch tree = copy of read-only data inputs + FINAL patch applied for real, venv python -I -B -X utf8):**
- `class_gla.py check --root .`: 283 passed, 0 failed, 14 open (11 EObjs without any placement, 3 unbound enemy names).
- `test_class_gla.py` (E27_ROOT=scratch): 17 passed, 0 failed.
- Independent spot-check of 29 names straight from the TC sheets via tools/job_audit/local_excel (not the lane checker): Quest 65792/65797/65798/65799/65800/65801; BNpcName 1179 粗野的斧術士, 1178 疾風怒濤 法爾莫爾, 923 黑影之民傭兵, 1177 蜥蜴人破壞者, 1305 鉗蠍幫貞潔術士; ENpcResident 1003985 害怕的商人, 1002277 露露茨, 1001739/1004092 密拉, 1004142 納爾札爾教團的祭司; EventItem 2000524 運輸商品, 2000402 特製治療劑, 2000403 蠍紋戒指, 2000404 毒藥交易帳單, 2000411 拉爾戈的膽汁. All match the lane data verbatim.
- Not run: dotnet, front tests, client, server, check_enemy_names.py (no enemy source generated). Engineering checks only; nothing observed in the client.

**Conflicts with other lanes defining the same ids:**
- No file-path collision with any other lane patch (checked every `diff --git a/` path).
- Quest ids 65799 / 65800 / 65801 also have full definition files in job-PLD (e27-job-PLD/*.json, different folder). Here they are blocker rows only. Integrator registers each quest from one source only; job-PLD owns the definition.
- gap-order-4/register.json has a pinned order-gate result for 65824 and gap-order-6 lists 65792 (emote, event-enemies unserved, same blockers); gap-order-1 lists 65797 as covered by class-GLA. These can lift the "order-dp only" scene gates in STATUS.md but do not change capability blockers.
