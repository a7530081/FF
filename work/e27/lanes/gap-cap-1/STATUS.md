# E27 lane gap-cap-1: 2.0 quests waiting for a capability (slice 1 of 4)

Engineering data only. Nothing was played, no server or game was started, nothing in the main tree was touched (only `work/e27/lanes/gap-cap-1/`). HEAD at the last check: dda6e22.
Deliverable: `gap-cap-1.patch` (15 new files under `data/original-client/quests/e27-gap-cap-1/`; `git apply --check` from the repo root: exit 0), `register.json` (copy of the one inside the patch), `check-output.txt` (last checker run: 0 errors).

## Selection

`work/codex/arr-base/quest-status.json`: 521 entries. Group "waiting for a capability" = status OPEN and (reason contains "等待前端能力" or "前端及規則能力清單缺", or `blockedCapabilities` non-empty): 84 quests, sorted by id, index mod 4 == 0 gives 21 quests (INFERRED grouping rule: the file has no explicit group field).

| Class | Quests |
|---|---|
| Covered by another lane (a definition file exists under `data/original-client/quests/e27-*/<id>.json` in that lane's patch): 7 | 65571, 65679 (class-LNC); 65977 (class-CNJ, job-WHM); 66592 (job-PLD); 66608 (job-DRG); 66623 (job-BRD); 66631 (job-SMN) |
| Already in `playable.json`, closed by token `attune`: 2 (no second definition written) | 65644, 66104 |
| Registered closed here: 12 | 65618, 65770, 65879, 65915, 65954, 66055, 66255, 66336, 66368, 66537, 66895, 69406 |

Mentioned only (no definition file) by other lanes: 65879 and 66255 in msq-a / msq-b STATUS, 65618/65954 in msq2x-24-25, 65770 qb-4, 66055/66368 duty-1. They are not "handled" in the sense of the brief, so they are registered here; the integrator should drop a duplicate if one of those lanes later ships a definition.

## What the patch contains

| File | Purpose |
|---|---|
| `<id>.json` x12 | `definitions-e25d.json` record (playable.json shape, unchanged steps) with `capabilities` = the exact closed tokens it needs, plus an `e27gc1` block: token evidence per token, client-layout EObj placements, layout-resolved NPC placements, the quest's own `Quest.QuestParams` (ENEMYn rows resolved against the Level sheet, EOBJECTn, EVENTRANGEn), kill rows, kill bindings, SEQ_ define scene bindings of the decoded script, previous-quest status |
| `register.json` | `register: []` (nothing opens), `held[]` per quest: `requiresCapabilities`, `closedTokens`, `requiresSwitches`, `open[]` items with MEASURED/INFERRED/OPEN labels, `shortestMeasurement[]`; `alreadyListed[]` for 65644/66104; merge steps |
| `build_gap_cap_1.py` | rebuilds all of the above from repo data (writes only to `--out`) |
| `check_gap_cap_1.py` | validator against the local TC sheets (see below) |

Nothing reads the folder; no shared list was edited.

## Exactly what was run

- `python -I -B -X utf8 build_gap_cap_1.py --repo-root D:/Download/remake --out <scratch>`; patch made in a scratch git repo outside the project; `git apply --check` from the repo root.
- `python -I -B -X utf8 check_gap_cap_1.py --repo-root D:/Download/remake` (reads the sheets through `tools/story/_msq_schema.py`; needs `state/test-work/story-schemas/04c6c...Quest.yml`, as the msq-b checker does): **0 errors, 14 quests**. It checks: Quest sheet (Name, Id, level, previous/join, IssuerStart/IssuerLocation, TargetEnd, rewards incl. Item names, ClassJobCategory), ENpcResident names verbatim, Level rows (Object, Territory, position) of every NPC, QuestListenerParams listeners, ToDo/journal text rows, scene ids in the decoded scripts and agreement with `scenes/<id>.json`, EObjName verbatim, EObj Level rows and layout copies, `Quest.QuestParams` equals the recorded copy, every kill Level row is an ENEMYn of the quest and type 9 with the recorded BNpcBase, BNpcName text verbatim for every kill and every ENEMYn row, EventItem names of trade items, ContentFinderCondition names, QuestBattle rows, token re-derivation, none of the quests already in playable.json.
- Negative test (mutated copies in a scratch dir): 8 mutations (level, NPC name, kill name, ENEMY position, EObj name, event item name, CFC name, tokens) were each reported. This found and fixed a real checker hole (duplicate EObj / trade-item entries were overwritten by a dict).
- Not run: `work/e14/run-suites.sh`, game, servers, `tools/job_audit/check_enemy_names.py` (it regenerates evidence files; the BNpcName text check above covers the displayed names of these 12 quests), any front/rules test suite.

## Per-quest result

Token column = `requiresCapabilities`; closed = not in both served sets (host `FrontServedCapabilities` = guild-join, scene-zone-move, hand-over, cutscene; front `SUPPORTED_CAPABILITIES` same). All 12 stay closed. "Data" = everything except the live behaviour.

| Quest | Lv | Tokens (closed ones in bold) | Data result | Open items |
|---|---|---|---|---|
| 65618 賢人穆恩布瑞達 | 50 | **eobj-interact** | NPCs, Level row 5035253 (EObj 2004661 指定地點, territory 156, type 45) MEASURED; layer QST_GaiUse414 | order-dp: seq 1 EObj scene 3 (cutscene) |
| 65770 師與徒 | 50 | **eobj-interact, quest-battle**, scene-zone-move | NPCs MEASURED; 朧 1010633 had no Level row in the definition: resolved to territory 139, Level row 5327278 (client layout, quest layer, checked against the Level sheet; matches the journal "拉諾西亞高地的愚者瀑布"); EObj 2004935 Level row 5327302 | none in data; QB 100 (YesNoQuestBattle at 扎爾梅爾 1002515, seq 4) and the wait point (seq 5) are live-only |
| 65879 凶猛火神伊弗利特 | 20 | **eobj-interact, instance-duty, quest-battle**, cutscene, scene-zone-move | NPCs; 阿達拉 1005018 resolved to territory 145, Level row 4154838 (layer QST_MANFST_209); EObj 2001592 Level row 4092602; CFC 56 伊弗利特討伐戰 and QB 45 rows exist | order-dp: 10 interactions (step 3, 4 NPC scenes); duty entry path |
| 65915 潛入牧場的黑影 | 10 | **eobj-interact**, hand-over (gated by OF_QUEST_ALLOW_HANDOVER, served set already lists it) | EObj 2000688 / 2000689: no Level row, but client-layout instances on the quest layer QST_SubFst058, territory 148 (MEASURED client layout) | scene-map-vs-define: report talk 洛茲琳 is scene 94 in the generated map, the decoded script defines SEQ_3_ACTOR1 = 5 (NpcTrade of ITEM0 2000191, TRADENO 93 / TRADEOK 94) and the campfire at report = 6 (91/92). Seq 0-2 agree with the defines. order-dp: report EObj 97 |
| 65954 交錯的思緒 | 50 | **eobj-interact, event-enemies** | 12 ENEMYn Level rows (type 9, territory 155) with BNpcBase, BNpcName 637 蜻蜓飛蜥 / 3339 突擊雙足飛龍 / 1849 丘崗龍鳥 / 3337 部落之首 (text MEASURED); EObj 2005062/2005061 layout on QST_GaiUse606 | order-dp (2: EObj scenes 10, 28); kill count qty 0; BNpcBase to BNpcName link INFERRED (legacy layout / Garland) |
| 66055 暴虐風神迦樓羅 | 44 | **instance-duty** | NPCs; CFC 58 迦樓羅討伐戰 (territory 1047) verbatim; seq 3 is the `5020000` duty-entry content result | none in data (duty path live-only). `data/original-client/duties/cfc-58.json` is untracked in the working tree (duty lane), cfc-56 is tracked |
| 66255 陌生人 | 21 | **eobj-interact, event-enemies**, hand-over | 4 ENEMYn rows (第三大隊繩鬥士 58 / 騎士 59 / 拳鬥士 60 / 旗手 61, territory 152); EObj 2001918, 2002280 layout on QST_GaiUsa105; trade 補給品清單 2000578 | order-dp (3); kill count; name link INFERRED (pack-reference); the 4-NPC talk counter (seq 1, max 4) is plain talk |
| 66336 白百合的秘密 | 28 | **eobj-interact** (generator only), hand-over | all NPCs, four trades of 白百合紐扣 2000630 with scenes mapped order-exact / join | token-generator-only: no EObj in any step (steps are "investigate" = hand the item over at a Level-type-8 point); what the step needs is OPEN |
| 66368 布雷福洛克斯的乳酪 | 32 | **instance-duty**, hand-over | NPCs; CFC 8 休養勝地布雷福洛克斯野營地 (territory 1041); trade 哥布林乳酪 2000864 | none in data |
| 66537 帝國頻道阻塞干擾 | 45 | **eobj-interact, event-enemies**, hand-over | 5 EObj 調查地點 Level rows 4300103..4300107 (territory 156, type 45); 4 ENEMYn rows of 離子電 (BNpcName 46); trade 雷波測量儀 2000766 | order-dp (10: two scenes per EObj); kill count; name link INFERRED |
| 66895 超越之力與不滅之人 | 50 | **eobj-interact, event-enemies** | 15 ENEMYn rows (礁鱗護衛 2678, 礁爪護衛 2679, 礁棘護衛 2680, 礁齒護衛 2681, 海蛇阻礙者 2682; territory 138); 5 unnamed EObjs 2003591..95 on layer QST_GaiUse215 (names empty in EObjName, MEASURED) | order-dp (10); kill count; name link INFERRED (pack-reference) |
| 69406 最後的偏屬性水晶 | 43 | **eobj-interact, event-enemies**, hand-over | EObj 2002195 指定地點 Level row 4300667; ENEMY0 4300668 水晶守護者 1982; trade 偏屬性水晶 2003020 | kill count; name link INFERRED |

Resolved with no data-level open item: 65770, 66055, 66336 (but see its token item), 66368 (data complete; still closed). Registered with open data items: the other eight.

Evidence labels used in `register.json`: MEASURED = sheet row / project data file read by the checker (Quest, Level, ENpcResident, BNpcName, EObjName, EventItem, ContentFinderCondition, QuestBattle, client-layout files, decoded script defines); INFERRED = BNpcBase-to-BNpcName links (pack-reference, legacy layout, Garland), the capability tokens that rest on step types (wait-at-location and trade count as eobj-interact / hand-over by the same rule the other lanes use), the define-scene preference for 65915; OPEN = anything about client behaviour.

## Not resolved here (and why)

1. order-dp scene mappings (8 quests): no SEQ_ defines exist in those decoded scripts except 65915, so the scene a client plays for an EObj / NPC click cannot be derived from data. Left as generated, listed with speaker keys in `register.json`.
2. Event-enemy rules: kill quantity is 0 in every definition (counter max from `GetTodoArgs`); spawn trigger, respawn and per-instance credit are not data. ENEMYn rows are complete (the data-ready group lists were partial: e.g. 65954 shows 2 of 12).
3. 66336's `eobj-interact` token is unexplained (see table).
4. Duty entry for 66055 / 66368 / 65879 and quest-battle entry for 65770 / 65879 follow other specs (wp-quest-battle.md, duty-packets.md); not re-derived here.

## Shortest live measurement per quest (full text per step in `register.json` `held[].shortestMeasurement`)

- 65915 (cheapest, 3 EObjs + 1 NPC, no enemies): after 65913, at seq 2 click 陌生的皮袋 2000689 then 篝火的殘跡 2000688, record EventStart handler/target and whether scene 3 / 4 answers; at report talk 洛茲琳 and record whether scene 5 (trade) then 94 (ret==1) or scene 94 directly is the right answer (decides the scene-map-vs-define item).
- 65618: stand on Level row 5035253 (territory 156) at seq 1; record the EObj 2004661 event and what scene follows.
- 66336: hand 白百合紐扣 to 繆恩 (seq 1) and watch NpcTrade ret values; check whether any EObj event fires (token item).
- 69406 / 66537 / 66255: use the first EObj, watch whether the client creates the ENEMYn actors of the listed Level rows and what it sends on death.
- 66895 / 65954: same, with several groups; first group only is enough to settle the spawn trigger.
- 66055 / 66368 / 65879: at the step with `instance-entry` or YesNoQuestBattle, record the packets the client sends to enter CFC 58 / 8 / 56 (QB 45) and on clear.
- 65770: at seq 4 answer the QB 100 prompt; at seq 5 stand on Level row 5327302.

## Integrator notes

- Registering any quest requires every token in `closedTokens` to be served on both sides; the checker prints "NOW SERVABLE" when that happens (it re-reads `FrontServedCapabilities` and `SUPPORTED_CAPABILITIES`).
- The quest files contain an extra `e27gc1` key; drop it on merge if the loader rejects unknown keys (the front reads `capabilities`, `sceneMapFile`, `nativeId`).
- 65644 / 66104 are untouched (already listed); their seq-1 interactions are order-dp and are owned by `work/e26/specs/adventurer-intro.md`.
