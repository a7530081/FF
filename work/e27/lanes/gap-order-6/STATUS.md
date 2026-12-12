# Lane gap-order-6 (ORDER-ONLY MAPPING, slice 6 of 6) - STATUS

Date 2026-12-12. Patch lane: nothing in the main tree was edited; everything is in this folder. Nothing was run in the game or any server; no client behaviour is claimed.
Labels: MEASURED = re-derived from a project file (decoded script scene/step/hook, definitions-e25d journal text) or an installed TC sheet row by `check_gap_order_6.py`; INFERRED = a rule over MEASURED facts (key gloss, semantic order, text-id adjacency, elimination, false-guard pair); EQUIV = all candidate handlers have identical decoded bodies (bare return or same body), so any is behaviour-equivalent; OPEN = needs a live observation.

## Selection (MEASURED, work/codex/arr-base/quest-status.json)
`status == OPEN` and `reason` contains `order-dp`: 173 entries, sorted by id, index % 6 == 5 -> 28 quests:
65605 65627 65682 65748 65792 65852 65884 65901 65962 65992 66003 66080 66121 66234 66318 66384 66446 66488 66522 66587 66599 66610 66618 66636 66659 66883 67096 69401.

## Result
- 28 in slice: **11 covered** by lanes named in the task or by gap-data-3 (65748): 65627 class-CNJ, 65852 class-MRD, 66121/66587 job-WAR, 66234 class-PGL, 66599 job-MNK, 66610/66659 job-BLM (+duty-2), 66618 job-WHM, 66636 job-SCH, 65748 gap-data-3 (same scene order as my own analysis: seq 3 1010607 -> scene 8, seq 4 1010611 -> cutscene 15; the DP map's 15 for 1010607 is shifted; its definition is theirs, not revived here). **17 analysed** here.
- 65682 (gap-cap-4, gap-data-5), 65792 and 65992 (gap-data-6) also ship definitions in sibling gap lanes, which are not in the task's skip list: their rows are emitted here (`alsoDefinedBy` in `register.json`); all three are order-open so no definition file is written. Not compared with those lanes in depth.
- Of the 17: **8 order-cleared** (every order-dp interaction MEASURED / INFERRED / EQUIV / CORRECTED, definition files shipped): 65605 65901 66003 66384 66446 66522 67096 69401. **9 order-open**: 65682 65792 65884 65962 65992 66080 66318 66488 66883.
- "order-cleared" means only that the order-only reason is gone; **0 servable now** (`register.json` `servable` is empty): every one still has an unserved capability (eobj-interact, event-enemies; the front serves cutscene, guild-join, hand-over, scene-zone-move per `event_flow.py` SUPPORTED_CAPABILITIES) and kill steps need BNpcName rows. Definition files keep every `confidence` as in definitions-e25d.json (promotion is the integrator's call) and drop only the order-dp gate (the checker enforces gates == source gates minus the order-dp gate); scenes/<id>.json is not changed; corrected heads are in each definition (`e27Basis.use`, `headScene`) and `register.json`.
- `git apply --check work/e27/lanes/gap-order-6/gap-order-6.patch` from the repo root: OK (10 new files under `data/original-client/quests/e27-gap-order-6/`: 8 definitions, `register.json`, `check_gap_order_6.py`).

## Method (static only)
1. Count/position is NOT a pin: scene numbers follow editor order, not IsAcceptEvent chain order (row-count hypotheses V0/V1 fit some quests and break others), so an order-dp head with no content tie is OPEN or EQUIV, never MEASURED.
2. Content pins: scene text vs journal text of the step (definitions-e25d), speaker key of the first speaker (= clicked NPC), `GetNpcTradeItemInfo` hook conditions, `define` values, sheet names (ENpcResident / EObjName).
3. EQUIV: candidate scenes whose normalised decoded bodies are identical (typically the bare `return` handler hash 2b9b5486). The same-body check ignores step index.
4. False-guard pairs: an `IsAcceptEvent` row returning false (e.g. `3 <= UI8AL`) never runs its handler; the content scene of the pair is the played one (INFERRED).
5. Reference tier: Sapphire 3.3 script (imported read-only from work/e25c/tools) is recorded per row as REFERENCE and never upgrades a label; a row supported only by the reference is REF-AGREES or OPEN. REF-AGREES = only the reference supports the head.
6. CONTRADICTED (INFERRED): the FIRST speaker key of the map head scene is glossed (name translation/transliteration) to a different actor; the glossed candidates are listed in `proposed`. If no candidate exists the row is OPEN.

## Per-quest result
| quest | Lv | unserved capabilities | order-dp rows | result |
|---|---|---|---|---|
| 65605 追蹤內鬼 | 50 | eobj-interact | INFERRED 8, EQUIV 2 | order-cleared. SYSTEM scenes 4/12/17 = 離開了/又離開了/再次離開了 (text ids 020/040/060) = seq 1/2/3; lancer scenes by text-id adjacency; seq 4 EObj 2004655 -> scene 22 by elimination. Existing DP heads kept. Also in msq2x-24-25 register (not inspected) |
| 65884 凋零之危 | 10 | eobj-interact, event-enemies | MEASURED 2, OPEN 2, EQUIV 3 | **open**: 1001710 seq1 -> 1 and seq3 -> 2 MEASURED (text vs journal); seq 4 two EObjs (2001511 裝甲運兵車, 2001759) vs handlers 3 (bare) / 4 (pop message "察覺到了敵人的氣息"): no script-internal rule, map gives 2001759 the message, Sapphire 2001511. Kill steps also blocked (BNpcBase 166/1238 no BNpcName) |
| 65901 收繳來的武器 | 50 | eobj-interact | EQUIV 3 | order-cleared (all EObj handlers are bare). Also in msq2x-24-25 register |
| 66003 芳香的陸上勇者 | 5 | eobj-interact | INFERRED 1, EQUIV 3 | order-cleared. 羅特威達 -> scene 1 (RHOTWYDA key gloss); three EObjs bare. Side finding (not order-dp, OPEN): scene 5 is a NpcTrade by PFREWAHL not bound to any interaction and there is no `GetNpcTradeItemInfo` hook for ACTOR2 |
| 66384 友情之果 | 33 | eobj-interact | EQUIV 3 | order-cleared (three 椰子酒 EObjs, bare). Reference differs for 2002060/2002061 (4/6 vs map 3/7) but all are bare, so equivalent |
| 66446 洗清嫌疑 | 38 | event-enemies | MEASURED 2, INFERRED 7 | order-cleared. Francel seq2 -> 12 (text "先、先救騎兵們" vs journal), seq3 -> 14; knights NPCA/B/C by tone + id order; DP heads unchanged and Sapphire agrees |
| 66522 變裝潛入作戰 | 44 | eobj-interact, event-enemies | MEASURED 1, INFERRED 1 | order-cleared. 2002202 -> 5 (echo through the pipe vs journal); 2002201 -> 3 pop message. Also mentioned by gap-cap-1/2 (not inspected) |
| 67096 培育陸行鳥的秘訣 | 30 | eobj-interact | EQUIV 5 | order-cleared (five 野菜渣 EObjs, bare). Also in open-chocobo lane |
| 69401 堅鋼龜的巨蛋 | 30 | eobj-interact, event-enemies | EQUIV 4, MEASURED 1 | order-cleared. 朗德內爾 seq3 -> 10 (hook GetNpcTradeItemInfo SEQ_3/ACTOR0 + NpcTrade). Seq 1/2 EObj rows are identical LogMessage / bare bodies |
| 65682 消逝之星 | 20 | event-enemies, quest-battle, use-action | OPEN 6, EQUIV 15, CONTRADICTED 10 | **open**: DP shifted (男性警備兵 on a YELLOWJACKETWOMAN scene, 黑市商人 and 佩利姆 on VKEBBE scenes); cargo EObj 2004903 scene unresolved; step 7 has no scene; gap-cap-4 / gap-data-5 define it |
| 65792 粉碎戰斧的劍風 | 5 | emote, event-enemies | EQUIV 16, REF-AGREES 3, OPEN 5 | **open**: seq 1 has eight quarrelling NPCs in four 3-scene groups (ONOA..ONOD: repeat, react, repeat); the actor-to-group mapping is not recoverable statically; gap-data-6 defines it |
| 65992 策劃戰術的關鍵 | 10 | quest-battle | OPEN 3, EQUIV 4 | **open**: 克・莉霞 1005200 -> 3 by key gloss; 1005202/1005203 (same key KLYHIA) position-only; steps 3 and 5 no scene; gap-data-6 defines it |
| 65962 廢棄月臺的偶遇 | 50 | eobj-interact | OPEN 4, EQUIV 2 | **open**: which cutscene (15 Laurentius or 16 short CUT_SCENE_N_01) belongs to 微弱的光芒 vs 2005071 |
| 66080 雨燕塔殖民地的黑暗 | 14 | quest-battle | CONTRADICTED 2, OPEN 3 | **open**: DP shifted by one (利斯弗洛 key RYSSFLOH is scene 4, map has 5); two 陸戰兵 same name, A/B position-only; EObj 2001739 scene unresolved |
| 66318 小阿拉米格的大麻煩 | 27 | eobj-interact, quest-battle | REF-AGREES 3, EQUIV 4, CORRECTED 1, OPEN 3 | **open**: map is self-contradicting (scene 12 head of two interactions, 21 of two actors); seq 3 rows beyond 威爾雷德 (-> 13 QB prompt) unresolved. In msq-b register (not inspected) |
| 66488 石衛塔霸主 | 41 | instance-duty | REF-AGREES 2, OPEN 1, CORRECTED 1 | **open**: duty entry has no scene; EObj 2002481 vs 納特朗 (scene 6) in seq 3. duty-1 lane has e27-1/11.json |
| 66883 異邦的來訪者 | 50 | eobj-interact | CONTRADICTED 4, OPEN 6 | **open**: seq 2/3 speaker keys (BARTHOLOMEW/YUGIRI/KASASAGI/KIKYOU) do not sit on the mapped actors; followers with the same name position-only; seq 8 keys on unused talk scenes 33/34. In msq2x-21-23 register (not inspected) |

Per-interaction rows (scene, label, rule, evidence items, proposed pool, measurement text) are in `register.json`; each definition file carries the same as `e27Basis` on the interaction.

## Shortest live measurements (OPEN items)
- 65962 seq 4: click 微弱的光芒 (2005072); note whether the Laurentius cutscene or the short CG plays; then 2005071 at seq 3.
- 66080 seq 2: click 利斯弗洛, 格拉斯雷爾, both 黃衫隊陸戰兵 and the EObj once; write down the text of each.
- 66318 seq 3: click 威爾雷德 (expect the quest-battle prompt, scene 13) and each remaining NPC/EObj once.
- 66488 seq 3: click 納特朗 and the entrance EObj 2002481; note text/cutscene.
- 66883 seq 2: click the four NPCs once; seq 8: click 喜鵲 and 桔梗.
- 65682 seq 1: click 佩利姆, 維・凱碧, 男性警備兵, 女性警備兵 and cargo EObj 2004903 once each; at seq 2 repeat the cargo EObj hidden and not hidden.
- 65792 seq 1: click each of the 8 NPCs once without an emote, then /cry on each named one; note text per NPC.
- 65884 seq 4: click 裝甲運兵車 first and note whether the pop message appears; then 2001759.
- 65992 seq 4: click 克・莉霞 1005200/1005202/1005203 and note text and the menu.
- 66318 seq 3: see above.
- Everything with an `eobj-interact` capability: whether the client sends the EObj event for a bare handler (the definitions assume clicking is enough) is unmeasured.

## What was run
- `build_gap_order6.py <stage>` (kept here, not in the patch): reads project data read-only, writes only into a scratch stage outside the repo.
- scratch readers (outside the repo): chain.py (IsAcceptEvent rows), facts.py, pools.py (body-hash pools), txt.py (journal vs scene text), sapref.py (Sapphire reference), hits.py (other-lane coverage). `check_gap_order_6.py D:/Download/remake` run from the applied data folder / scratch stage (the definition files exist only after the patch is applied) with the venv python (`-I -B -X utf8`): 28 quests, 0 errors; it re-derives the slice, every evidence item (scene text/speakers/text-keys/methods/bare/same-body/hook/journal/define/sheet names), definition == definitions-e25d except documented keys, capabilities vs `event_flow.py`. Mutation tests on a copy (false quote, wrongly cleared status, dropped gate, one non-bare head used twice) are reported as errors.
- Patch built with `git diff --no-index` from the stage; `git apply --check` from the repo root. No game, server, listener, run-suites, or port was touched. Sheets read via `tools/job_audit/local_excel.py` read-only.

## Not done / caveats
- Play order inside a multi-scene unit is OPEN everywhere. CONTRADICTED relies on my speaker-key glosses (name transliterations), INFERRED not MEASURED.
- The 14 covered quests (and the gap-lane overlaps) were not re-checked against those lanes' content.
