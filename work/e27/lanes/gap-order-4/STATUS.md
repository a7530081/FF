# Lane gap-order-4 - STATUS

ENGINEERING DATA ONLY. Nothing here was played in the original client; no server, game or listener was started. Labels: MEASURED (file / scene / sheet row from local data), INFERRED (reasoning over MEASURED facts), REFERENCE (SapphireServer 3.3 script: reference tier, not TC 7.3, never used alone as a pin), OPEN.

## Result

Work list: `work/codex/arr-base/quest-status.json`, group ORDER-ONLY MAPPING = status `OPEN` and `order-dp` in `reason`: **173** entries sorted by quest id; slice 4 of 6 = index % 6 == 3 = **29 quests**. (The 19 `等實機` scene-order entries are not in the group. Sibling lane gap-order-2 uses the same filter.)

- **10 quests: order-dp scene gate cleared by static evidence** (65603, 65665, 65824, 65872, 65888, 66216, 66246, 66518, 66603 fully; 65697 partly: steps 1, 2, 4 cleared, step 3 and the quest battle 14 entry stay gated).
- **10 quests are already defined by other lanes** (a per-quest `<id>.json` in their patch): 65612 (job-BRD), 65997 (job-SCH, job-SMN), 66102 (class-PGL, job-MNK), 66585 (job-WAR), 66597 (job-MNK), 66615 (class-CNJ, job-WHM), 66632 (job-SMN), 66657 (job-MNK), 66663 (job-SCH), 67568 (job-PLD). Skipped.
- **9 quests stay OPEN with a shortest live measurement**: 65769, 65957, 65981, 66057, 66357, 66412, 66476, 66995, 70058 (table below).
- **"Order gate cleared" is not "playable".** Every one of the 10 still needs a capability the front does not serve (`SUPPORTED_CAPABILITIES` = guild-join, scene-zone-move, hand-over, cutscene, event_flow.py) or carries another data gate. `register.json` has `quests: []`, `enabled/registered/live: false`. Nothing may be appended to playable.json from this lane.

## Patch

`gap-order-4.patch` (HEAD 5525a4f + the writer's uncommitted edits present; **`git apply --check` from the repo root: passes**, run again at hand-back). 24 NEW files, all under `data/original-client/quests/e27-gap-order-4/`, nothing existing is touched:

| File | Content |
|---|---|
| `<id>.json` x10 | the `definitions-e25d.json` quest object with the changed interactions, remaining gates, and an `e27gap4` block (changes with basis, machine-checked `checks`, gates before / cleared, live questions) |
| `scenes/<id>.json` x10 | the shared scene map with the same changes (`e27gap4.changes`), descriptors rebuilt with the scene_doc rules (self-checked against the shared descriptors) |
| `register.json` | inert register: selection rule and ids, `definitions` (10), `covered` (10), `open` (9 with measurement), merge notes |
| `build_gap_order_4.py` | generator (`BINDINGS`, `CHECKS`); reads definitions-e25d, scenes maps and the decoded scripts, writes only its out folder; rebuilding reproduces the shipped files byte for byte |
| `check_gap_order_4.py` | checker (see below) |
| `test_check_gap_order_4.py` | 11 checks: the folder passes + 10 negative tests |

Copy of `register.json` here for the integrator. Switches: none; the folder is inert until merged (no loader reads `e27-gap-order-4`; the loaders read playable.json only).

## What the checker verifies (against local data, not against the lane's claims)

Quest name == definitions-e25d == decoded script; ENpc / EObj names == ENpcResident / EObjName sheets (read-only install tables); every cited scene exists in `data/story/scenes/<id>.json`; speaker keys, "key occurs only in scenes ...", YesNoQuestBattle scenes, empty-handler scenes and identical scenes re-derived from the decoded script; every `join` binding resolves through `speakers` to the actor's name; the only differences against definitions-e25d and the shared scene map are the documented changes; descriptors equal the scene_doc port; heads ascend with the sequence per actor and with the ACTOR define index inside a sequence; gates and readiness equal the recomputed order-dp steps; register inert and covering exactly the 29 ids; selection re-derived from quest-status.json.

## What was run (all outside the repo tree except reading)

Scratch dir `%TEMP%/g4`, Python = `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`:
`build_gap_order_4.py` (10 quests built), `check_gap_order_4.py <repo> <lane>` -> `quests checked: 10, notes: 0, issues: 0` (sheet read OK), `test_check_gap_order_4.py` -> all passed (also after `git apply` into an empty scratch repo), rebuild-vs-shipped compare identical, `git apply --check` OK. Read-only git only. No suites, no game, no server.

## How the bindings were decided (the rule, so it can be audited)

The shared map is an alignment of the quest sheet's listener rows with the decoded scene numbers; `order-dp` means the alignment alone chose. A binding is moved off `order-dp` only when the decoded script gives one of:

1. **Key family / count argument (INFERRED over MEASURED):** a group of listener rows (IsAcceptEvent chain order, MEASURED) and a group of scenes with distinct speaker keys (MEASURED) are equal in number and ascending in both (text-key numbers ascend), e.g. 65665 ACTOR2..6 <-> KIKOKUA, KIKOKUB, KIKOKUC, CONJURERA, CONJURERB.
2. **Elimination:** one actor and one talk scene left (66246, 66518, 65872 scene 2 = the only YesNoQuestBattle).
3. **Join:** a speaker key of the scene resolves in `speakers` to the actor's name (65697 LUQUELOT = 呂凱洛; 65888 COCOBUKI = 可可布奇, also the only step 5 target).
4. **Equivalence:** all candidate scenes are empty handlers or identical (65603, 65872 rows, 66216 scenes 5 = 6): whichever number the client requests plays the same; the step advances by the rules counter.

Sapphire 3.3 is recorded as REFERENCE next to each binding it agrees with, never alone. It is also wrong in places (65665 Actor6 is written as scene 13 like Actor5, a copy error) and drifts from the 7.3 numbering in 65824, 65981, 66057 (its pins disagree with the structure pins), so those quests do not use it.

## Per-quest result

Capabilities are from definitions-e25d (`capabilities`); "blocked" = unserved.

| Quest | Lv | Result | Bindings (MEASURED facts in `e27gap4.changes`) | Still blocked by |
|---|---|---|---|---|
| 65603 蕾伊・阿里亞珀的弓術訓練 | 10 | order gate cleared (equivalence) | seq 2: the 16 EObj rows are all empty handlers (scenes 2-25): relabelled `order-exact`, scenes unchanged | eobj-interact (8 EObj bases, none placed, class-ARC lane) |
| 65665 牢獄之影 | 9 | order gate + step 2 mapping cleared | seq 1/5 ALESTAN -> 2 / 24; seq 2 ACTOR2..6 -> 4, 7, 10, 13, 16 (1000512 had no scene and row 1 was the gap); injured mage seq 2 -> 18. Shared map was shifted by one. Seq 3 [18, 19] (structure) left as is | quest-battle (seq 4 entry 5020000 has no row) |
| 65697 蕾亞的遺物 | 14 | partial: steps 1, 2, 4 cleared | seq 1 -> 1, 2, 3 (LAODAIRE, BERNARD, EWMOND); seq 2 呂凱洛 [4, 5] join; seq 4 庫普魯 -> 11 (only KUPULUKOPO scene); EObj rows empty | hand-over, quest-battle; **step 3 (ACTOR4 talk, row 4) and QB 14 entry stay OPEN** (see below) |
| 65824 折斷長槍的劍光 | 10 | order gate cleared | seq 2 -> 4, seq 4 BRUCE -> 8, seq 5 -> 9 (BRUCE / BRUCE_000_AFTER, NPCA) | eobj-interact, event-enemies, quest-battle; **separate data gates untouched**: counter policy (3.3 counts 2, TC todo qty 1), kill UI8 counter |
| 65872 銅刃之中的正義 | 14 | order gate + QB 39 entry cleared | seq 1 波德溫 -> 2 (only YesNoQuestBattle scene); ACTOR2-6 rows 1-5 -> 3-7 (empty, created, completesStep false); EObj -> 8 | quest-battle |
| 65888 射向深淵的光 | 25 | order gate + step 5 mapping cleared | seq 2 -> 2, 4, 6; seq 3 -> 10, 11, 12; seq 5 ACTOR5 (row 9 gap) -> 15, ACTOR7-9 -> 17, 18, 19. Shared map had put seq 2 on 5-7 and left 2-4 unused | hand-over (served only with OF_QUEST_ALLOW_HANDOVER=1), quest-battle |
| 66216 前行之路（雙蛇黨） | 20 | order gate cleared (equivalence) | seq 2: scenes 5 = 6 identical YesNoQuestBattle; 15-18 / 7-10 empty | quest-battle, scene-zone-move |
| 66246 誘人的特產 | 20 | order gate cleared | seq 1 羅莎 -> 2 (elimination) | event-enemies |
| 66518 尋找畢格斯 | 44 | order gate cleared | seq 1 阿貝莉 -> 2 (elimination) | event-enemies |
| 66603 龍眼 | 30 | order gate cleared | seq 2 -> 5, seq 3 -> 8, seq 4 -> 11 (LOGEDANREL x2, IDRISTAN); EObj rows 7, 9 empty. Seq 4 EObj 2002421 -> 14 (POP_MESSAGE) stays order-dp, non-completing | event-enemies |

(Levels are the `level` field of definitions-e25d.)

## Open quests and the shortest live measurement

| Quest | What is known | SHORTEST measurement |
|---|---|---|
| 65697 (rest) | ACTOR4 庫普魯・叩波 has listener row 4 (seq 3 talk) with no scene; the only unbound non-empty scene is 5 (YesNoQuestBattle) which the shared map chains after scene 4. The 3.3 reference puts 5 on Actor4 seq 3 | seq 3: talk to 庫普魯・叩波, read the scene number (5?); and where QB 14 is entered |
| 65769 心與行 | seq 2 燕 (row 4) [7, 9] and 百部 (row 8) 16 could swap (7 and 16 are both BYAKUBU 3-line scenes; 9 the only YesNoQuestBattle, QB 99) | seq 2: talk to 燕 then 百部, read the scene numbers and where the QB prompt appears |
| 65957 進擊的塔塔露 | seq 3 指定地點 2005073 (scene 5, empty) vs 2005121 (scene 6, TATARU 191 lines) could swap | seq 3: enter the 指定地點, read the scene number; then 2005121 |
| 65981 追蹤可疑者 | 3.3 reference disagrees with the shared structure pins (drift); seq 3 EObj 2001194 -> 5 is the only cutscene scene but not pinned; QB 5020000 entry has no row | seq 3: interact the second 插在殘樁上的劍, read the scene and cutscene id |
| 66057 逃離中央堡 | 3.3 reference disagrees with 5 of 10 shared pins; seq 4 no mapping; seq 5 EObj 2002376 head 30 order-dp; emote + hand-over also needed | seq 4 / seq 5: which NPC / EObj opens which scene |
| 66357 烏氏的試煉 | four EObj rows, all empty except scene 5 (POP_MESSAGE 「察覺到了敵人的氣息！」): only which row opens 5 is open | seq 1: enter the first 指定地點, read the scene; seq 2 the second |
| 66412 寂靜的葬送 | seq 1 商人 -> 2 order-dp; eight seq 1 NPC rows and the corpse rows at seq 2 / 4 have no scene; 74 scenes | seq 1: talk to the merchant; seq 2: interact the first corpse and read the scene numbers |
| 66476 雪夜的回憶 | 普呂妮亞 rows over scenes 4-8, 11 fit the story order (text keys _020.._051) but no static rule; emote needed | seq 2 talk (4 or 5), seq 3 talk (6) then emote (7 or 8), seq 4 talk (11) |
| 66995 風霜驟臨 | scene families repeat in blocks of 10 (15-18, 25-29, 35-38, 45-47); INFERRED: seq 3 = 15.., seq 4 = 25.., seq 5 = 35.., seq 6 = 45..; the shared map is shifted from that. No 3.3 script | seq 3 talk to 朗斯費爾 (15?), seq 4 again (25?) |
| 70058 超越幻想，究極武器 | YesNo 要前往天幕魔導城內部嗎？ at 14, 18, 23, 29; cutscenes 10, 19, 25, 30; several quest-battle rows without scene; no 3.3 script | seq 2 / 3: talk to 希德 and 畢格斯, read scene numbers and which YesNo opens QB 5061 |

## Notes and limits

- Binding evidence is in the files, not here: each change carries its `basis` list with MEASURED / INFERRED / REFERENCE entries and the checker re-derives the MEASURED parts.
- 65665 seq 3 `[18, 19]` (structure) and seq 2 injured mage `[18]` both use scene 18; which of 18 / 19 plays at seq 3 is a live question (`liveQuestions` in the file).
- 65888 seq 4 chain `[13, 14, 15]` (structure) is left as is although scene 15 is now also bound to 可可布奇 at seq 5; live question recorded.
- New interactions (rows the alignment left empty) carry `completesStep` from the step's target list: 65665 ACTOR2-6 and 65888 ACTOR5 complete their step (they are its todo targets in definitions-e25d), the 65872 battle NPCs do not. Actors without a name in the sheets (1004307-1004311) keep `null`; nothing was named by hand.
- Merge note for the integrator: `work/lane-scenes/build_scenes.py` regenerates `quests/scenes/<id>.json`; carry `e27gap4.changes` into its OVERRIDES or the next run restores the order-dp heads. Sibling lanes may also touch 65603 / 65665 / 65697 / 65888 (other-lane STATUS files mention them as blocked, none defines them); re-check overlaps before merging.
- Not done: no scene-flag rows (none of the rebound scenes is a cutscene), no live client or server run, no check of sibling lane files beyond the "defined per-quest file" test (re-run just before hand-back: unchanged).
