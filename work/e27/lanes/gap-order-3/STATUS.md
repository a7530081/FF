# Lane gap-order-3: ORDER-ONLY scene mapping, slice 3 of 6

Result: 0 quests resolved (every quest stays closed). 18 quests analysed, 11 already covered by other lanes. Static evidence cleared the order-dp gate (INFERRED, weak) for 1 quest (66050), partly for 4 more (10 of 142 order-dp rows pinned in total), and produced 1 conflict finding (65887). Nothing was run in the client or against any server; every pin is INFERRED from static data.

## Slice predicate (so the integrator can spot drift between the six gap-order lanes)
- Source: `work/codex/arr-base/quest-status.json` (521 entries). Group = entries whose `reason` contains `order-dp` or `order alone`: **173** entries. Sorted by quest id, `index % 6 == 2`: **29** entries.
- The 19 entries whose reason only says "場景排序" (scene order, no `order-dp` wording) are NOT in the 173 (`check_gap_order_3.py` prints this count).
- The checker recomputes the slice and requires `register.json` ids + covered ids to equal it.

## Covered by other lanes (a definition file for the quest exists there; not redone)
65592 class-LNC, 65799 job-PLD, 65975 class-LNC + job-DRG, 65996 job-SCH, 66091 class-PGL, 66596 job-PLD, 66602 job-MNK, 66613 job-BLM, 66625 job-BRD, 66656 job-PLD, 66662 job-SMN (MEASURED: `+++ b/.../<id>.json` lines in each lane patch or a staged `<id>.json`). Not counted as covered (a register row, an inventory row or a mention only, no definition): 65610, 65887, 66158, 66238, 66572, 67255, 70057, 65951, 66050, 66992.

## Files (patch `gap-order-3.patch`, 9 new files, `git apply --check` from repo root: OK)
All under `data/original-client/quests/e27-gap-order-3/`: `register.json` (per-quest status, other gates, live measurements; also copied next to this file), `65887.json 65951.json 66050.json 66572.json 66992.json 67255.json` (each: `enabled/registered/live` all false, the `definitions-e25d.json` entry embedded verbatim except the pinned interactions' `confidence`/`basis`/`e27GapOrder3`, the rows with evidence, key links, refused groups, conflicts), `build_gap_order_3.py` (generator, read-only on repo data), `check_gap_order_3.py` (checker). Nothing is merged into `playable.json`, `scenes/<id>.json` or any shared list. 12 quests have no definition file (nothing pinned, no conflict).

## Per-quest result
Columns: dp = order-dp interaction rows in `scenes/<id>.json`; pin = rows pinned here; "order-dp gate" is NOT "resolved": the capability gates in the last column keep each quest closed.

| quest | name | dp | pin | conflict | order-dp gate | other gates that stay (from quest-status) |
|---|---|---|---|---|---|---|
| 65610 | 剿滅特別行動隊 | 2 | 0 | 0 | open | event enemies, BNpcName missing (724/725/726) |
| 65662 | 中飽私腹 | 8 | 0 | 0 | open | quest battle 90 entry |
| 65690 | 黑市商人之死 | 5 | 0 | 0 | open | BNpcName missing (3569-3571) |
| 65768 | 攻與守 | 20 | 0 | 0 | open | receiver 2004932 placement, BNpcName missing, K2 |
| 65856 | 成功的兩面 | 3 | 0 | 0 | open (SP group refused, see below) | step 3 has no scene mapping |
| 65887 | 圍困之危 | 5 | 0 | 1 | open | step 3 no scene mapping, quest battle 41 |
| 65951 | 不見蹤影的造船師 | 8 | 2 | 0 | partial (rows 0 and 7) | event enemies / eobj (trial-only) |
| 66050 | 千獄深處的響聲 | 3 | 3 | 0 | all pinned, INFERRED, weak | instance-duty |
| 66158 | 空虛的財富 | 1 | 0 | 0 | open | eobj-interact |
| 66238 | 我的專屬陸行鳥（不滅隊） | 2 | 0 | 0 | open | grand company requirement |
| 66348 | 維斯凱特的考驗 | 5 | 0 | 0 | open | eobj, event enemies |
| 66393 | 憤怒土神泰坦 | 2 | 0 | 0 | open | eobj, instance-duty |
| 66475 | 埋藏在雪中的真相 | 3 | 0 | 0 | open | eobj, event enemies |
| 66517 | 雪中的腳印 | 41 | 0 | 0 | open | eobj |
| 66572 | 賢者行軍行動 | 3 | 2 | 0 | partial (rows 6 and 11; eobj row 5 open) | issuer/receiver placement, instance-duty |
| 66992 | 絕不倒下 | 17 | 2 | 0 | partial (rows 13 and 21) | step 2 no scene mapping, quest battle |
| 67255 | 不淨之物 | 8 | 1 | 0 | partial (row 8) | K2 event enemies |
| 70057 | 賢者行軍行動 | 6 | 0 | 0 | open | quest battle 5060 entry |

## What the pins are (rules in `build_gap_order_3.py`)
- SP (speaker-pair, the msq-b 66284 method): dp talk rows of one speaker vs the single-speaker, non-empty, unassigned scenes of that speaker's key. Applied only when the count is equal (monotone one-to-one), every row's current head is a keyed talk scene, and no unmapped same-name row (`noScene`) competes. The key-to-actor link comes from (a) anchored rows of this quest with exactly one scene (`quest-linked`), (b) a unique unresolved key/actor pair (`elimination`), (c) a name that all other decoded scripts agree on (`global-unique-name`).
  - 65951 rows 0/7 菲利爾斯密德 -> scenes 1/20 (elimination), 66050 rows 0/2 布盧瓦西朗 -> scenes 2/3 (elimination), 66572 row 6 阿達爾伯特 -> scene 9 (quest-linked), 67255 row 8 阿・盧恩・神納 -> scene 13 (quest-linked), 66992 rows 13/21 帕帕力莫/緋桐 -> scenes 15/23 (global-unique-name).
- IV (interval, content fit only): one dp row between two anchored rows with exactly one free non-empty scene AND the scene content fits the trigger (duty entry -> cutscene; object -> yes/no battle prompt, Inventory UI or hand-over). Pins: 66050 row 3 -> scene 4 (cutscene), 66572 row 11 -> scene 13 (cutscene). Pure position is NOT accepted: the listener-row count does not line up with scene numbers (65610 seq 1 has listener rows 0-11 for scenes 2-13, and empty handlers are real targets elsewhere, e.g. 66348), so "only free scene in the gap" without a content fit was dropped. The earlier 14 pins of that kind were removed.
- Every pin equals the existing `headScene` (the DP result). So these pins add corroboration and a reason, they do not change a number. They do not upgrade the E25-C verdict that the Lua event table has more scene units than events.
- Refused on purpose: 65856 (the unmapped step 3 talk 維斯坦 competes for the same WYSTAN scenes 15/27), 66992 赫利・博爾達 (unmapped step 2 row competes), 70057 (阿達爾伯特 row 1's head is a cutscene, no keyed scene), 65662/65768/65610 (speaker keys have no link to the actors).

## Finding: 65887 head scene 4 looks wrong (INFERRED, `conflicts` in `65887.json`)
- MEASURED (data/story/scenes/65887.json): scenes 4, 15, 18 and 21 hold the identical line "收錢辦事，是這個小不點委託我來的…" spoken by key GLADIATOR. Scenes 15 and 21 are assigned (order-exact, e25c-confirmed) to 強壯的劍術士 1002306.
- MEASURED (scenes/65887.json): the DP gave row 4 (咒術士的屍體 1002323, seq 3 investigate) head scene 4. Rows for 1002306 at seq 2 (talk) and seq 4 (deliver-item) are in `noScene`; `IsAcceptEvent` lists (SEQ_2, ACTOR3) and (SEQ_4, ACTOR3).
- INFERRED: scene 4 belongs to the 強壯的劍術士 seq 2 row, and the corpses (rows 3/4/5, scenes 5-13 are nine empty handlers) have empty scenes. A corpse cannot speak that line. Same shape for the other repeats: 18 would be the seq 4 gladiator row (e25c candidate 18/20), which may be why row 7 (eobj 指定地點, QB entry) with head 18 is also suspect.
- Shortest live check: at seq 2 talk 強壯的劍術士, at seq 3 investigate each of the three corpses once; record the first OnScene number each time (expect 4 for the gladiator, not for the corpse).

## Evidence labels
- MEASURED (file:line/sheet row): scene texts and speaker keys (`data/story/scenes/<id>.json`), scene map rows (`data/original-client/quests/scenes/<id>.json`), `work/codex/arr-base/quest-status.json` reasons, Quest sheet listener rows and ENpcResident/EObjName names (checker run, TC export read-only, see below), absence of scene numbers in `scene-flags.json`, `trial/*.json`, `work/e26/live/*.md` for these ids (those only hold definitions or enemy notes, no measured scene numbers).
- INFERRED: every pin, every key link, the 65887 correction, and the assumption that a dp row owns a non-empty scene (an empty handler is a legal target, so a missing scene is never proof).
- OPEN: all unpinned rows; the real OnScene numbers called by the client for any of these rows (nothing here observed live).

## What I ran
- `build_gap_order_3.py --root . --out <scratch>` (reads only repo data), then copied into the lane stage; patch text generated by script (LF, `/dev/null`, new-file entries).
- `python -I -B -X utf8 data/original-client/quests/e27-gap-order-3/check_gap_order_3.py --root <repo> --selftest` from the stage folder: 6 definition files, 18 quests, 0 errors; slice check (173 -> 29), Quest Name verbatim, `QuestListenerParams[row].Listener == actorId`, ENpcResident `Singular` and EObjName names, scene exists/non-empty/not claimed twice/keys within claim, definition equals e25d except pinned interactions, byte-for-byte regeneration; self-test: tampered scene and tampered actor are rejected (3 and 4 errors). Quest schema path is `state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml` (untracked, passed by default path or `--quest-schema`; the checker prints SKIPPED, never passed, when it is absent).
- `git apply --check work/e27/lanes/gap-order-3/gap-order-3.patch` from the repo root: OK.
- Not run: .NET build/tests (no C# touched), game, servers, anything live.

## Shortest live measurements for the open quests (record the first OnScene number called and the sequence after it)
Full per-row list with `observationKeys` is in `register.json` -> `quests[].liveMeasurement`.
- 66050: talk 布盧瓦西朗 at seq 1 (expect 2) and again at seq 2 (expect 3); duty entry -> cutscene 4. Confirms the only fully pinned quest.
- 66572 / 70057 (sibling scripts): at seq 3 use the 指定地點 object (2002252) once, then talk 阿達爾伯特 and the 同盟軍聯絡軍官; 66572 expects 8, 9, 10; 70057 has rows 2-4 and 6-7 open (the 阿達爾伯特 seq 2 row has a cutscene head 3).
- 65951: at seq 2 touch 勝利號的舵輪/纜索/帆布 and wait for the 盧恩族拍岸手 pop-up; the six identical popup scenes (3,6,9,12,15,18) cannot be told apart statically.
- 66348: use the event item at 指定地點 (seq 1), expect the Inventory scene 2 then a popup 5 (INFERRED from scene content only).
- Others: one walk through the quest at the first dp seq in `register.json`; for 66517 and 66992 sample one row per sequence first (41 and 17 rows).

## Top open item
Static analysis cannot separate scene numbers from listener rows beyond what E25-C already did; the 65887 conflict (scene 4 / gladiator vs corpse) is the one result that may change a number.
