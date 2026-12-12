# READY job-SMN

**Verdict: ready-data-only** (inert inventory + definitions; `register: []`; 0 quests become playable).

**Codex version chosen:** none (no work/codex/takeover2/job-SMN). Ours kept.

**Must-fix applied (found in this pass):** the checker's "builder regenerates the same bytes" compare used `filecmp`. This machine's system gitconfig sets `core.autocrlf=true` and the repo has no .gitattributes, so `git apply` writes CRLF. The old checker then reported 13 "regenerated ... differs" failures in a scratch tree with autocrlf=true. The compare now normalises CRLF to LF (`same_text()` in tests/e27-job-SMN/check_job_smn.py). The data and builder are unchanged, and `work/e27/lanes/job-SMN/build_job_smn.py` is still byte-identical to the patched builder.

**Files the patch adds** (FINAL/job-SMN.patch, 15 new files, no edits; `git apply --check` from the repo root OK at HEAD 26eea7f6):
- data/original-client/quests/e27-job-SMN/{65995,65996,65997,66627,66628,66629,66630,66631,66632,66662,67636}.json, index.json, register.json
- tools/e27-job-SMN/build_job_smn.py
- tests/e27-job-SMN/check_job_smn.py

**Hooks the integrator must add:** none. **Switch name:** none. Nothing reads the folder (`git grep e27-job-SMN HEAD -- src tools tests work/original-client-run` gives 0 hits). register.json has `register: []` and holds all 11 quests.

**Quests/duties/items it would make playable after integration: 0.** What each still needs:
- 65995: eobj-interact + quest-battle (QB 52).
- 65996: emote, eobj-interact, event-enemies. BNpcBase 39 kill has no BNpcName. Scene order is order-dp only.
- 65997: quest-battle QB 53. Order-dp scenes.
- 66627 (job unlock, 召喚士之證): quest-battle QB 79 + instance-duty cfc 56. Step 3 has no scene mapping. Also needs a job-change rule.
- 66628: QB 80 + cfc 57.
- 66629: event-enemies. BNpcBase 1946/1947 are unnamed (OPEN).
- 66630: eobj-interact + event-enemies.
- 66631: QB 81 + cfc 58.
- 66632: eobj-interact + QB 82.
- 66662 (relic 綠瞳列傳): eobj-interact + duties 74/14/75/59/61/60, plus prerequisite 66241 (no definition).
- 67636: already in playable.json through another route (`needsTestGrant [66632]`). It is not counted.

Live measurements still needed:
- QB 79/80/81/82 entry scene.
- Which of cfc 56/57/58 is entered during the quest versus unlocked by it.
- Event-enemy spawn and kill-credit (K2) for 66629/66630.
- The packet that sets the client quest-completed flag for 中毀滅 172, 火神召喚 25805, 土神召喚 25806, 痛苦火光 3578 and 風神召喚 25807.

QB enemy names are reference candidates only.

**Checks run (scratch git trees built from `git archive HEAD`, FINAL patch really applied):**
- `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tests/e27-job-SMN/check_job_smn.py .` → `OK: 11 quest files, 11 held, 0 registrable`. Passed with both core.autocrlf=false and core.autocrlf=true; the old checker failed under true.
- Negative test: renaming 66628 to 大地的召喚X → FAIL (2), rc=1.
- TC-sheet spot-check: 17 entries, 0 mismatches.
  - Quest: 65995 固執的夾擊戰術, 65997 巴術最高級命題的證明, 66628 大地的召喚, 66629 黑色召喚士的暗影, 66630 亞拉戈裝束, 66631 烈風的召喚.
  - ENpcResident: 1003075 蓋羅爾特, 1005217 圖比爾蓋姆, 1005249 梅梅盧恩, 1006725 拉姆布魯斯, 1000938 金奈德, 1006195 塔恩嘉・托恩嘉.
  - BNpcName: 39 樹生蛞蝓, 67/68/69 風精靈 rows, 2054 亞拉戈魔鏡騎士.
  - Action sheet: 172 中毀滅, 25805 火神召喚, 25806 土神召喚, 3578 痛苦火光, 25807 風神召喚. All verbatim.
- Not run: dotnet, server, client, check_enemy_names.py (no enemy binding registered). These are engineering checks only.

**Caveat for the integrator:** the regeneration compare depends on which data/original-client/duties/cfc-*.json exist. cfc-14, cfc-74 and cfc-75 are absent at HEAD and recorded as OPEN. If a duty lane adds them, this checker reports drift until the data is regenerated with tools/e27-job-SMN/build_job_smn.py.

**Conflicts with other lanes defining the same ids:**
- No file-path collision.
- job-SCH (stage/e27-job-SCH, not yet FINAL) also defines 65995/65996/65997. Name, level, previous, capabilities, unserved capabilities and reward action (65997 中毀滅 172) are identical.
  - Register each id from one lane only. Suggestion: the lane that integrates first; class-ACN/FINAL also references these ids.
- 67636 is listed by c5-hw-jobs/FINAL as `ownedElsewhere: job-SMN`.
- gap-data-3, gap-order-4, gap-cap-3, gap-cap-4, gap-data-4 and gap-data-6 list ids of this lane only as `covered` or group members. They are not competing definitions.
