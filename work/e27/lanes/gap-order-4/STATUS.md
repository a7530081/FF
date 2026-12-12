# Lane gap-order-4 - STATUS

ENGINEERING DATA ONLY. Nothing here was played in the original client; no server, game or listener was started. Labels: MEASURED (file / scene / sheet row from local data), INFERRED (reasoning over MEASURED facts), REFERENCE (SapphireServer 3.3 script: reference tier, not TC 7.3, never used alone as a pin), OPEN.

## Result

Work list: `work/codex/arr-base/quest-status.json`, group ORDER-ONLY MAPPING = status `OPEN` and `order-dp` in `reason`: **173** entries sorted by quest id; slice 4 of 6 = index % 6 == 3 = **29 quests**. (The 19 `等實機` scene-order entries are not in the group. Sibling lane gap-order-2 uses the same filter.)

- **10 quests: order-dp scene gate cleared by static evidence (8 pinned, 2 equivalence-only, 0 partial)**: pinned 65665, 65697, 65824, 65872, 65888, 66246, 66518, 66603; equivalence-only (nothing pinned, all candidate scenes behave the same) 65603, 66216. Pin kinds are in each `e27gap4.pinKinds` and in `register.json`: key-family-order, elimination, join, equivalence, chain-trim.
- **10 quests are already defined by msq/class/job lanes** (a per-quest `<id>.json` in their patch; grep `+++ b/.*/<id>.json` over all `work/e27/lanes/*/*.patch`, re-run at hand-back): 65612 (job-BRD), 65997 (job-SCH, job-SMN), 66102 (class-PGL, job-MNK), 66585 (job-WAR), 66597 (job-MNK), 66615 (class-CNJ, job-WHM), 66632 (job-SMN), 66657 (job-MNK), 66663 (job-SCH), 67568 (job-PLD). Skipped.
- **9 quests stay OPEN with a shortest live measurement**: 65769, 65957, 65981, 66057, 66357, 66412, 66476, 66995, 70058 (table below).
- **"Order gate cleared" is not "playable".** Every one of the 10 still needs a capability the front does not serve (`SUPPORTED_CAPABILITIES` = guild-join, scene-zone-move, hand-over, cutscene, event_flow.py) or carries another data gate. `register.json` has `quests: []`, `enabled/registered/live: false`. Nothing may be appended to playable.json from this lane.

## Patch

`gap-order-4.patch` (HEAD 5525a4f + the writer's uncommitted edits present; **`git apply --check` from the repo root: passes**, re-run at hand-back). 24 NEW files, all under `data/original-client/quests/e27-gap-order-4/`, nothing existing is touched:

| File | Content |
|---|---|
| `<id>.json` x10 | the `definitions-e25d.json` quest object with the changed interactions, remaining gates, and an `e27gap4` block (changes with basis, machine-checked `checks`, gates before / cleared, live questions) |
| `scenes/<id>.json` x10 | the shared scene map with the same changes (`e27gap4.changes`), descriptors rebuilt with the scene_doc rules (self-checked against the shared descriptors) |
| `register.json` | inert register: selection rule and ids, `definitions` (10), `covered` (10), `open` (9 with measurement), merge notes |
| `build_gap_order_4.py` | generator (`BINDINGS`, `CHECKS`); reads definitions-e25d, scenes maps and the decoded scripts, writes only its out folder; rebuilding reproduces the shipped files byte for byte |
| `check_gap_order_4.py` | checker (see below) |
| `test_check_gap_order_4.py` | 14 checks: the folder passes + 13 negative tests |

Copy of `register.json` here for the integrator. Switches: none; the folder is inert until merged (no loader reads `e27-gap-order-4`; the loaders read playable.json only).

## What the checker verifies (against local data, not against the lane's claims)

Quest name == definitions-e25d == decoded script; ENpc / EObj names == ENpcResident / EObjName sheets (read-only install tables); every cited scene exists in `data/story/scenes/<id>.json`; speaker keys, "key occurs only in scenes ...", YesNoQuestBattle scenes, empty-handler scenes and identical scenes re-derived from the decoded script; every `join` binding resolves through `speakers` to the actor's name; the only differences against definitions-e25d and the shared scene map are the documented changes; descriptors equal the scene_doc port; heads ascend with the sequence per actor and with the ACTOR define index inside a sequence; gates and readiness equal the recomputed order-dp steps; no non-empty cited scene is bound twice and used + unused scenes partition the script; names of issuer, receiver, every step target and every changed actor equal the ENpcResident / EObjName sheets; the shipped files are byte-identical to a rebuild by the generator from the local data; register inert and covering exactly the 29 ids; selection re-derived from quest-status.json.

## What was run (all outside the repo tree except reading)

Scratch dir `%TEMP%/g4`, Python = `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`:
`build_gap_order_4.py` (10 quests built), `check_gap_order_4.py <repo> <lane>` -> `quests checked: 10, notes: 0, issues: 0` (sheet read OK), `test_check_gap_order_4.py` -> all passed (also after `git apply` into an empty scratch repo), rebuild-vs-shipped compare identical, `git apply --check` OK. Read-only git only. No suites, no game, no server.

## How the bindings were decided (the rule, so it can be audited)

The shared map is an alignment of the quest sheet's listener rows with the decoded scene numbers; `order-dp` means the alignment alone chose. A binding is moved off `order-dp` only when the decoded script gives one of:

1. **Key family / count argument (INFERRED over MEASURED):** a group of listener rows (IsAcceptEvent chain order, MEASURED) and a group of scenes with distinct speaker keys (MEASURED) are equal in number and ascending in both (text-key numbers ascend), e.g. 65665 ACTOR2..6 <-> KIKOKUA, KIKOKUB, KIKOKUC, CONJURERA, CONJURERB.
2. **Elimination:** one actor and one talk scene left (66246, 66518, 65872 scene 2 = the only YesNoQuestBattle).
3. **Join:** a speaker key of the scene resolves in `speakers` to the actor's name (65697 LUQUELOT = 呂凱洛; 65888 COCOBUKI = 可可布奇, also the only step 5 target).
4. **Equivalence:** all candidate scenes are empty handlers or identical (65603, 65872 rows, 66216 scenes 5 = 6): whichever number the client requests plays the same; the step advances by the rules counter.
5. **Chain-trim (gap rows):** in 65665, 65697 and 65888 the shared alignment left one talk row without a scene (listener rows 1, 4, 9: exactly the gaps in the row numbering) and chained the only YesNoQuestBattle scene (or the last key scene) onto the previous row. The gap row takes that scene and the previous chain loses it (65665 seq 3 [18, 19] -> [19]; 65697 seq 2 [4, 5] -> [4]; 65888 seq 4 [13, 14, 15] -> [13, 14]). For 65697 the independent lane gap-data-2 reached the same binding (its STATUS, 65697 seq 3 -> scene 5).

Sapphire 3.3 is recorded as REFERENCE next to each binding it agrees with, never alone. Raw `method_source_exact` was read for 65665, 65697, 65824, 65981, 66057, 66216 (not only parser output). It is wrong in places (65665 Actor6 is written as scene 13 like Actor5, a copy error) and the 65824 script numbers differently from the 7.3 script (Actor0 seq 0 -> scene 1, but 7.3 scene 1 is a 懦弱的劍術士 scene), so 65824 does not use it. 66057 conflicts with the shared join pins for unexamined reasons; 65981 is not a conflict (see the open table).

## Per-quest result

Capabilities are from definitions-e25d (`capabilities`); "blocked" = unserved.

| Quest | Lv | Result | Bindings (MEASURED facts in `e27gap4.changes`) | Still blocked by |
|---|---|---|---|---|
| 65603 蕾伊・阿里亞珀的弓術訓練 | 10 | order gate cleared (equivalence) | seq 2: the 16 EObj rows are all empty handlers (scenes 2-25): relabelled `order-exact`, scenes unchanged | eobj-interact (8 EObj bases, none placed, class-ARC lane) |
| 65665 牢獄之影 | 9 | order gate + step 2 mapping cleared | seq 1/5 ALESTAN -> 2 / 24; seq 2 ACTOR2..6 -> 4, 7, 10, 13, 16 (1000512 had no scene and row 1 was the gap); injured mage seq 2 -> 18, seq 3 [18, 19] -> [19] (chain-trim). Shared map was shifted by one | quest-battle (seq 4 entry 5020000 has no row) |
| 65697 蕾亞的遺物 | 14 | order gate + step 3 mapping + QB 14 entry cleared | seq 1 -> 1, 2, 3 (LAODAIRE, BERNARD, EWMOND); seq 2 呂凱洛 [4, 5] -> [4] join; seq 3 庫普魯 (gap row 4) -> 5 (only YesNoQuestBattle); seq 4 庫普魯 -> 11 (only KUPULUKOPO scene); EObj rows empty | hand-over, quest-battle |
| 65824 折斷長槍的劍光 | 10 | order gate cleared | seq 2 -> 4, seq 4 BRUCE -> 8, seq 5 -> 9 (BRUCE / BRUCE_000_AFTER, NPCA) | eobj-interact, event-enemies, quest-battle; **separate data gates untouched**: counter policy (3.3 counts 2, TC todo qty 1), kill UI8 counter |
| 65872 銅刃之中的正義 | 14 | order gate + QB 39 entry cleared | seq 1 波德溫 -> 2 (only YesNoQuestBattle scene); ACTOR2-6 rows 1-5 -> 3-7 (empty, created, completesStep false); EObj -> 8 | quest-battle |
| 65888 射向深淵的光 | 25 | order gate + step 5 mapping cleared | seq 2 -> 2, 4, 6; seq 3 -> 10, 11, 12; seq 5 ACTOR5 (row 9 gap) -> 15 (seq 4 chain [13, 14, 15] -> [13, 14]), ACTOR7-9 -> 17, 18, 19. Shared map had put seq 2 on 5-7 and left 2-4 unused | hand-over (served only with OF_QUEST_ALLOW_HANDOVER=1), quest-battle |
| 66216 前行之路（雙蛇黨） | 20 | order gate cleared (equivalence) | seq 2: scenes 5 = 6 identical YesNoQuestBattle; 15-18 / 7-10 empty | quest-battle, scene-zone-move |
| 66246 誘人的特產 | 20 | order gate cleared | seq 1 羅莎 -> 2 (elimination) | event-enemies |
| 66518 尋找畢格斯 | 44 | order gate cleared | seq 1 阿貝莉 -> 2 (elimination) | event-enemies |
| 66603 龍眼 | 30 | order gate cleared | seq 2 -> 5, seq 3 -> 8, seq 4 -> 11 (LOGEDANREL x2, IDRISTAN); EObj rows 7, 9 empty. Seq 4 EObj 2002421 -> 14 (POP_MESSAGE) stays order-dp, non-completing | event-enemies |

(Levels are the `level` field of definitions-e25d.)

## Open quests and the shortest live measurement

| Quest | What is known | SHORTEST measurement |
|---|---|---|
| 65769 心與行 | seq 2 燕 (row 4) [7, 9] and 百部 (row 8) 16 could swap (7 and 16 are both BYAKUBU 3-line scenes; 9 the only YesNoQuestBattle, QB 99) | seq 2: talk to 燕 then 百部, read the scene numbers and where the QB prompt appears |
| 65957 進擊的塔塔露 | seq 3 指定地點 2005073 (scene 5, empty) vs 2005121 (scene 6, TATARU 191 lines) could swap | seq 3: enter the 指定地點, read the scene number; then 2005121 |
| 65981 追蹤可疑者 | **top open item** (3.3 reference, raw source read): Eobject0 -> 2, Return -> 3 (quest battle); onEnterTerritory seq 2 -> 5 (the cutscene); Eobject1 (seq 3) opens no scene. So the shared seq 3 EObj 2001194 -> 5 (order-dp) is probably wrong: 5 belongs to the seq 2 arrival after the quest battle (5020000 gap). Not bound. docs/original-client-play.md:3067 lists 65981 as the first stop on the Gridania main line | after the quest battle returns note the scene requested on arrival (5?); then interact the second 插在殘樁上的劍 at seq 3 and read the scene requested (none?) |
| 66057 逃離中央堡 | the 3.3 reference conflicts with the shared join pins (5 of 10 pins disagree: Actor5 seq 4 -> 31 vs shared 26, seq 5 -> 36 vs 31), cause not examined; seq 4 no scene mapping; seq 5 EObj 2002376 head 30 order-dp; emote + hand-over also needed | seq 4 / seq 5: which NPC / EObj opens which scene |
| 66357 烏氏的試煉 | four EObj rows, all empty except scene 5 (POP_MESSAGE 「察覺到了敵人的氣息！」): only which row opens 5 is open | seq 1: enter the first 指定地點, read the scene; seq 2 the second |
| 66412 寂靜的葬送 | seq 1 商人 -> 2 order-dp; eight seq 1 NPC rows and the corpse rows at seq 2 / 4 have no scene; 74 scenes | seq 1: talk to the merchant; seq 2: interact the first corpse and read the scene numbers |
| 66476 雪夜的回憶 | 普呂妮亞 rows over scenes 4-8, 11 fit the story order (text keys _020.._051) but no static rule; emote needed | seq 2 talk (4 or 5), seq 3 talk (6) then emote (7 or 8), seq 4 talk (11) |
| 66995 風霜驟臨 | scene families repeat in blocks of 10 (15-18, 25-29, 35-38, 45-47); INFERRED: seq 3 = 15.., seq 4 = 25.., seq 5 = 35.., seq 6 = 45..; the shared map is shifted from that. No 3.3 script | seq 3 talk to 朗斯費爾 (15?), seq 4 again (25?) |
| 70058 超越幻想，究極武器 | YesNo 要前往天幕魔導城內部嗎？ at 14, 18, 23, 29; cutscenes 10, 19, 25, 30; several quest-battle rows without scene; no 3.3 script | seq 2 / 3: talk to 希德 and 畢格斯, read scene numbers and which YesNo opens QB 5061 |

## Notes and limits

- **Overlaps with sibling gap-* lanes** (per-quest files in their patches, grep at hand-back): 65665 gap-data-3; 65697 gap-data-2; 65769 gap-cap-4; 65888 gap-data-3, gap-data-4; 66057 gap-data-5; 66995 gap-data-5 (66412 and 70058 matched gap-data-6 in an earlier grep but no longer do). Listed in `register.json` `overlaps`; reconcile before merging (only 65697 was compared: same seq 3 -> scene 5 binding).
- Binding evidence is in the files, not here: each change carries its `basis` list with MEASURED / INFERRED / REFERENCE entries and the checker re-derives the MEASURED parts.
- 65665 seq 3 and 65888 seq 4 change a `structure`-pinned chain (chain-trim); the file records the live question (does 18 still play before 19 at seq 3).
- 66412 seq 1 (NPCA only in scene 2) and 66476 seq 1 (JOELLAUT only in scenes 2, 3) would fit the elimination rule but their quests have many more unaligned rows; they were left unbound as a scope limit (partial authoring not done), the rows are named in the open table.
- New interactions (rows the alignment left empty) carry `completesStep` from the step's target list: 65665 ACTOR2-6 and 65888 ACTOR5 complete their step (they are its todo targets in definitions-e25d), the 65872 battle NPCs do not. Actors without a name in the sheets (1004307-1004311) keep `null`; nothing was named by hand.
- Merge note for the integrator: `work/lane-scenes/build_scenes.py` regenerates `quests/scenes/<id>.json`; carry `e27gap4.changes` into its OVERRIDES or the next run restores the order-dp heads. Sibling lanes may also touch 65603 / 65665 / 65697 / 65888 (other-lane STATUS files mention them as blocked, none defines them); re-check overlaps before merging.
- Not done: no scene-flag rows (none of the rebound scenes is a cutscene), no live client or server run, sibling lane files were only grepped for per-quest files, not compared (except 65697).
